# 04 — XDP attachment diagnostics

XDP attachment is node-global mutable state. Two CNI agents on one node, or a
leftover Felix reconciling its own prefilter, can remove a program that belongs
to another product. The kernel exposes the result; Kubernetes does not.

## The #17540 signature

Cilium 1.10.4 on Linux 5.14.8 with `loadBalancer.acceleration=native` showed:

```
xdp:
ens6f0np0(6) driver id 5445
```

Ten minutes later the `xdp:` section was empty while every tc program was
still attached. Calico's Felix logged:

```
Applying BPF actions did not succeed. Queueing XDP resync.
error=failed to remove XDP program from ens6f0np0:
[remove /sys/fs/bpf/calico/xdp/prefilter_v1_ens6f0np0: no such file or directory ...]
```

Felix was reconciling its own pin, found nothing under its own path, and
removed the XDP program from the interface — which was Cilium's. The reporter
removed Calico and Cilium's program stayed loaded. A Cilium maintainer's
verdict: "Sounds like a bug in Calico."

The lesson is not "Cilium XDP breaks". It is: **never run two CNIs on one
node**, and after any migration verify which agent owns each hook.

## What to collect

```sh
sudo ./xdp-diagnostics.sh
```

It prints:

- kernel and driver per interface,
- `bpftool net` (xdp, tc, flow_dissector),
- `bpftool prog show` entries for `xdp` and `sched_cls`,
- counts of XDP and tc attachments,
- every file under `/sys/fs/bpf` (pins),
- whether `cilium-agent`, `calico-node` and `felix` are running,
- a dual-CNI warning when both agents are present.

Use `--strict` in automation to exit non-zero on dual-CNI evidence.

## Reading the output

| Observation | Meaning |
|---|---|
| `xdp:` empty on an interface configured for native acceleration | program detached, or never attached; check the agent log around the timestamp |
| `xdp:` present, no `/sys/fs/bpf/calico/xdp/*` pin | program is not Calico's prefilter; likely Cilium or another loader |
| `/sys/fs/bpf/calico/xdp/*` pins, zero `xdp:` entries | Felix reconciled and removed/never attached; look for "Queueing XDP resync" |
| tc programs missing on a pod veth | endpoint did not regenerate; check `cilium endpoint list` / Calico workload endpoint state |
| both `cilium-agent` and `calico-node` running | unsupported dual-CNI node; remove one before debugging further |

## Per-program detail

```sh
sudo bpftool prog show | grep -E 'xdp|sched_cls'
sudo bpftool prog show id <id> --pretty
sudo bpftool net -j | jq .
```

`bpftool net -j` is the machine-readable form; feed it to your monitoring
rather than scraping text. The `devname` and `id` fields tie an attachment to
an interface and a program.

Pins:

```sh
sudo find /sys/fs/bpf -maxdepth 4 -type f | sort
sudo ls -l /sys/fs/bpf/calico/xdp 2>/dev/null
sudo ls -l /sys/fs/bpf/tc/globals 2>/dev/null | grep -i cilium
```

## If a program is missing

1. Confirm the feature is enabled (`loadBalancer.acceleration=native` for
   Cilium; `bpfEnabled` + `xdpEnabled` for Calico).
2. Check the agent log for the attach window:
   `kubectl -n kube-system logs ds/cilium --since=30m | grep -i xdp` or
   `kubectl -n kube-system logs ds/calico-node --since=30m | grep -i xdp`.
3. Look for a second CNI or a leftover DaemonSet.
4. Restart **one** agent only after you know which product owns the hook; a
   restart of the wrong agent re-creates the race.
5. Re-check `bpftool net` after the restart and run the deny-path test.

## What this does not tell you

- Which controller *should* own a hook — that is configuration, not kernel
  state.
- Whether the datapath is correct — an attached program can still be the wrong
  version. Compare the program tag/id with the agent's expected object.
- Why a program was removed — the kernel does not keep an audit log. The agent
  logs are the only trail.
