# 03 — Policy conformance: test the deny path, not the ping

Connectivity checks answer "can these pods talk?" A CNI with no policy
programs attached answers yes to that and yes to everything else. The only
control that catches silent policy loss is an assertion that a connection
which **must fail** does fail.

## Why a connectivity test misses this

A failed eBPF load has two shapes:

| Shape | Pod phase | Traffic | What a ping test says |
|---|---|---|---|
| Loud | `NotReady` / sandbox failures | none | fails — you notice |
| Quiet | `Running` | forwards | passes — you do not notice |
| Partial | `Running` | forwards, policy tail absent | passes — you do not notice |

The quiet and partial shapes are why "the cluster is up" is not evidence that
segmentation works.

## The fixture

`deny-path-test.yaml` creates two namespaces (`deny-path-src`,
`deny-path-dst`), a busybox HTTP server, a sleeping client, and a
default-deny-all NetworkPolicy in each namespace. It uses pod IPs, so the test
does not depend on DNS being allowed.

Then:

```sh
./verify-policy-enforcement.sh                 # deny must fail
./verify-policy-enforcement.sh --expect-allow  # deny fails, explicit allow passes
```

`--expect-allow` adds an ingress/egress rule scoped by the
`purpose=deny-path-test` namespace label, retries, and expects success. That
second half distinguishes "policy is enforced" from "the network is broken".

## Reading the result

| Deny probe | Allow probe | Interpretation |
|---|---|---|
| fails | succeeds | policy path works |
| succeeds | succeeds | **policy is not enforced** — the security finding |
| fails | fails | traffic is broken independently; check CNI health, routes, XDP |
| succeeds | fails | contradictory; usually a stale policy or a partial rollout |

For the first row's failure, check in this order:

1. **Policy enforcement mode.** Cilium can run in `audit` mode, where policy
   is evaluated but not enforced. `cilium config get policy-enforcement-mode`
   must be `default`.
2. **Endpoint policy map.** `cilium bpf policy get <endpoint-id>` must show the
   deny entries; an empty map on a selected endpoint means the program is not
   consulting policy.
3. **Program attachment.** `bpftool net` must show the tc programs on the
   host-side veth and the node interface. Missing programs mean a load/attach
   failure, not a policy bug.
4. **Selector match.** `kubectl get networkpolicy -A -o yaml` and the CNI's
   own policy objects; a label typo produces a valid policy that selects
   nothing.
5. **Namespace labels.** The allow rule in the fixture uses
   `purpose=deny-path-test`; if that label is stripped by admission policy, the
   allow half will fail while the deny half still passes.

## Schedule it

Run after every CNI upgrade, kernel change, node-pool replacement and policy
controller change. A daily CronJob per node pool is a reasonable floor:

```yaml
apiVersion: batch/v1
kind: CronJob
metadata:
  name: deny-path-conformance
  namespace: kube-system
spec:
  schedule: "17 3 * * *"
  jobTemplate:
    spec:
      template:
        spec:
          serviceAccountName: deny-path-runner
          restartPolicy: Never
          containers:
          - name: check
            image: bitnami/kubectl:1.31
            command: ["/bin/sh", "-c"]
            args:
            - >-
              kubectl apply -f /fixture/deny-path-test.yaml &&
              kubectl -n deny-path-dst rollout status deploy/echo --timeout=180s &&
              kubectl -n deny-path-src rollout status deploy/client --timeout=180s &&
              IP=$(kubectl -n deny-path-dst get pod -l app=deny-path-echo -o jsonpath='{.items[0].status.podIP}') &&
              ! kubectl -n deny-path-src exec deploy/client -- wget -T 5 -q -O - http://$IP:8080/
            volumeMounts:
            - { name: fixture, mountPath: /fixture }
          volumes:
          - name: fixture
            configMap: { name: deny-path-fixture }
```

The service account needs namespace-scoped create/delete on the fixture
objects. Keep the fixture in its own namespaces so a cleanup bug cannot touch
production workloads.

## Limits

- The test proves the dataplane on the node where the client and server pods
  land. Use node affinity or a DaemonSet-style probe if you need every node.
- It tests L3/L4 NetworkPolicy. It does not test Cilium L7 (`CiliumNetworkPolicy`
  HTTP rules) or Calico tiers; add a product-specific case if those are load-
  bearing.
- A passing test is a point-in-time assertion. The control is the schedule, not
  the one-off run.
