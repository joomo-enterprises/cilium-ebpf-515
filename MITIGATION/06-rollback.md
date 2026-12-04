# 06 — Rollback without the network

A CNI rollback is different from an application rollback: if the dataplane is
down, you cannot pull the previous image through the cluster network, and you
may not be able to reach the API server from a pod. The rollback path must be
pre-staged.

## Pre-stage, before the upgrade

| Item | Why |
|---|---|
| Previous CNI manifest / Helm values | redeploy without reconstructing config |
| Previous agent image on every node | `crictl pull` or a pre-pull DaemonSet |
| Previous kernel package (or known-good boot entry) | HWE rollback is a boot change |
| Node image / pool revision | managed clusters roll back by pool, not in place |
| A working out-of-band shell (SSH/serial) | the API may be unreachable when the CNI is broken |

Pre-pull example:

```sh
# On each node, with the exact previous tag:
sudo crictl pull docker.io/calico/node:v3.32.4
sudo crictl pull quay.io/cilium/cilium:v1.20.5
```

Verify the image is present before you need it:

```sh
sudo crictl images | grep -E 'calico/node|cilium/cilium'
```

## Calico 3.33 → 3.32

The operator reconciles component images from the operator release. A downgrade
is therefore an operator downgrade plus an Installation reconcile.

1. Record the current state:
   ```sh
   kubectl get installation default -o yaml > /tmp/installation-3.33.yaml
   kubectl get ds calico-node -n kube-system -o yaml > /tmp/calico-node-3.33.yaml
   ```
2. Confirm the previous operator manifest and images are available locally.
3. Apply the 3.32 operator manifest (the same file you used to install 3.32):
   ```sh
   kubectl apply -f calico-v3.32.4.yaml
   kubectl rollout status ds/calico-node -n kube-system --timeout=15m
   ```
4. Verify the image actually changed:
   ```sh
   kubectl -n kube-system get pods -l k8s-app=calico-node \
     -o jsonpath='{range .items[*]}{.metadata.name}={.spec.containers[0].image}{"\n"}{end}'
   ```
5. Run the deny-path test before uncordoning the rest of the fleet.

Caveats:

- CRDs created by 3.33 may carry fields 3.32 does not understand. The operator
  normally tolerates unknown fields, but a downgrade across a minor is not a
  supported production path — test it on a canary cluster.
- If 3.33 removed legacy BPF object files, a 3.32 agent will rebuild its own
  objects on start. That is expected; watch the init container and Felix log.

## Kernel 6.8 → 5.15 (Ubuntu 22.04)

This is a boot change, not a live operation.

```sh
# List installed kernels:
dpkg -l 'linux-image-*' | awk '/^ii/{print $2}'
# Boot the previous kernel once via GRUB "Advanced options", then pin it:
sudo sed -i 's/^GRUB_DEFAULT=.*/GRUB_DEFAULT="1>2"/' /etc/default/grub  # example only
sudo update-grub
sudo reboot
# After reboot:
uname -r
```

`GRUB_DEFAULT="1>2"` is an example submenu index, not a universal value. Read
the GRUB menu on the node and record the exact entry; a wrong index can make
the node unbootable. For a fleet, use your configuration management rather than
hand-editing GRUB.

Managed clusters: create/replace the node pool with the previous image. Do not
attempt an in-place kernel downgrade on a managed node.

## Cilium minor rollback

```sh
helm -n kube-system history cilium
helm -n kube-system rollback cilium <revision> --wait --timeout 15m
kubectl -n kube-system rollout status ds/cilium --timeout=15m
cilium status
```

If Helm history is unavailable, redeploy the previous chart and image tag:

```sh
helm upgrade cilium cilium/cilium -n kube-system \
  --version 1.20.4 --reuse-values --set image.tag=v1.20.4 --wait
```

Cilium's CRDs and BPF map schemas change between minors. A downgrade across a
minor may require the documented upgrade/downgrade path or a cluster rebuild;
treat a one-minor rollback as the supported case and test it.

## The sequence that matters

1. Cordon the canary node.
2. Drain workloads (or accept the outage on a lab node).
3. Apply the previous CNI/kernel.
4. Confirm the agent is Ready **and** the verifier log is clean.
5. Run the deny-path test.
6. Uncordon one node, observe, then continue.

A node that is `Ready` but has no policy program is not rolled back
successfully. The deny-path test is the acceptance criterion.

## Triggers

| Signal | Action |
|---|---|
| `calico-node`/`cilium` CrashLoopBackOff after upgrade | roll back the agent first, kernel second |
| verifier `-E2BIG` / `unreachable insn` in the agent log | roll back the agent; capture the log and program name |
| pods fail sandbox creation with a missing CNI socket | check stale binary/conflist (`05-uninstall-cleanup.md`) |
| deny-path test succeeds when it must fail | treat as a security incident; roll back and isolate |
| intermittent service access with empty `xdp:` | XDP ownership conflict; remove the second CNI |

## After the rollback

- Record the kernel, CNI image, chart revision and deny-path result.
- Keep the failed manifest and logs; do not "clean up" the evidence.
- File the upstream issue with the exact kernel, CNI version, program name and
  verifier log. The two packaged Calico fixes are examples of what a useful
  report looks like.
