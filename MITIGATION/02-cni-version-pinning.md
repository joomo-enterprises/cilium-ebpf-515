# 02 — CNI version pinning on a 5.15 fleet

The failure is a property of a **pair**, not a product. Pinning one half and
floating the other is how a known-good cluster becomes the regression report.

## What to pin for this incident

| Kernel | Calico eBPF | Cilium eBPF | Why |
|---|---|---|---|
| 5.15 (Ubuntu 22.04 GA) | **3.32.2+** until 6.8 or a validated 3.33.x | a 1.20.x patch you have tested | 3.32.0 has #9417; 3.32.2 adds #13155/#13204. 3.31.7 also carries both backports. 3.33's 5.15 behaviour is not vendor-confirmed |
| 6.8+ (HWE) | 3.33.0+ | 1.20.x; 6.8 for netkit | 3.33 is the fixed line for the debug-program verifier cost |
| 5.10–5.14 | 3.32.2+ (3.33 requires 5.10+ with BTF; validate) | 1.20.x | floor, not a guarantee |
| < 5.10 | iptables/nftables dataplane, or upgrade | unsupported | eBPF mode is not an option |

"3.32.2+" means 3.32.2 or later (3.32.4 at the time of writing); 3.32.0 and
3.32.1 predate the verifier backports. Patch releases carry unrelated fixes; pin the branch and
take its patches deliberately.

## Calico: pin the operator installation

The operator reconciles `calico-node` from the Installation resource. Set the
image tag explicitly; a floating tag silently defeats the pin.

```yaml
apiVersion: operator.tigera.io/v1
kind: Installation
metadata:
  name: default
spec:
  variant: Calico
  calicoNetwork:
    linuxDataplane: BPF
  # image/tag are set by the operator release you installed.
```

```sh
# Record what is actually running before and after:
kubectl get installation default -o jsonpath='{.spec.variant}{"\n"}'
kubectl get ds calico-node -n kube-system \
  -o jsonpath='{range .spec.template.spec.containers[*]}{.name}={.image}{"\n"}{end}'
kubectl get pods -n kube-system -l k8s-app=calico-node \
  -o jsonpath='{range .items[*]}{.metadata.name}={.spec.containers[0].image}{"\n"}{end}'
```

Pin the **operator** and the **component images** to the same branch. For a
manifest install, the `calico.yaml` you apply is the pin; keep the file under
version control and record its SHA-256.

```sh
kubectl apply -f calico-v3.32.4.yaml
kubectl rollout status ds/calico-node -n kube-system --timeout=10m
```

## Cilium: pin the chart and the image

```sh
helm upgrade cilium cilium/cilium \
  --namespace kube-system \
  --version 1.20.5 \
  --reuse-values \
  --set image.tag=v1.20.5
kubectl -n kube-system rollout status ds/cilium --timeout=10m
```

`--version` pins the chart; `image.tag` pins the agent. Set both. Record:

```sh
helm -n kube-system list --all
cilium version
cilium status --verbose | sed -n '1,40p'
```

## Upgrade rules

1. **One variable per change.** Kernel or CNI, never both in the same window.
2. **One node first.** Cordon/taint a canary, upgrade it, run the deny-path
   test, then continue. A DaemonSet rolling update is not a canary.
3. **Watch the verifier log, not just pod phase.** A node can be Ready while a
   program failed to attach.
4. **Freeze during incidents.** An unplanned CNI upgrade in the middle of a
   network incident removes the baseline you are debugging against.
5. **Record the pair.** Node name, kernel `uname -r`, CNI image, chart version,
   and the date the deny-path test last passed.

## Drift detection

Run nightly and alert on change:

```sh
kubectl get nodes -o custom-columns=NAME:.metadata.name,KERNEL:.status.nodeInfo.kernelVersion
kubectl get ds -n kube-system -o custom-columns=NAME:.metadata.name,IMAGE:.spec.template.spec.containers[*].image
```

A kernel change on a managed node pool can arrive without a CNI change. That is
exactly the combination this pin is meant to catch.

## What pinning does not do

- It does not make an unsupported kernel supported.
- It does not fix a program that is already too large for the verifier.
- It does not replace the deny-path test: a pinned pair can still be silently
  broken if a policy program failed to attach.

Use `../PATCH/` only when you are pinned to Calico 3.30–3.32 and cannot move
either half. The patches are upstream's, and applying them to a production
image is a vendor-unsupported rebuild.
