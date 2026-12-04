# 05 — Clean Cilium uninstall and stale-binary checklist

The Kubernetes issue that produced the "#87884 incomplete cleanup" label was not
eBPF map debris. It was a **CNI binary and a conflist that survived an
uninstall**, plus the kubelet doing exactly what the directory told it.

## What happened in #87884

Kubernetes 1.17.2, CentOS 7, kernel 3.10, Cilium 1.6.6, Calico 3.12.0. Cilium
was installed, removed, then Calico was installed. CoreDNS stuck in
`ContainerCreating`:

```
failed to create pod sandbox: ... unable to connect to Cilium daemon:
failed to dial /var/run/cilium/cilium.sock: no such file or directory
```

`/opt/cni/bin/` still held `cilium-cni` and `cilium-cni.old`. They were
installed by Cilium, not by the `kubernetes-cni` package, so reinstalling the
package did not remove them. The kubelet reads `/etc/cni/net.d` in sort order;
`05-cilium.conf` sorted before `10-calico.conflist` and kept invoking the stale
binary. A cluster reset and an etcd wipe did not help — neither touches
`/opt/cni/bin` or `/etc/cni/net.d`.

The issue was closed as a Cilium bug. Cilium 1.7.1 removes the binaries on
uninstall. The conflist is the part to verify yourself.

## Order of operations

Do not start by deleting files. Capture state first; a half-removed CNI is
harder to recover than a running one.

### 1. Capture

```sh
kubectl -n kube-system get ds,pods -o wide | grep -i cilium
helm -n kube-system list --all | grep -i cilium
sudo bpftool net > /tmp/before-bpftool-net.txt
sudo find /sys/fs/bpf -maxdepth 4 -type f | sort > /tmp/before-bpf-pins.txt
ip -o link show > /tmp/before-links.txt
ip route show > /tmp/before-routes.txt
sudo iptables-save > /tmp/before-iptables.txt 2>/dev/null || true
```

### 2. Drain deliberately

Cordoning and draining is the safe path; on a single-node lab, accept that pod
networking will drop. Do not remove the CNI while the kubelet is still creating
pods on the node.

### 3. Uninstall the agent

```sh
helm uninstall cilium -n kube-system
# or, for a manifest install:
kubectl delete -f cilium.yaml
kubectl -n kube-system delete ds cilium --ignore-not-found
```

Wait for the DaemonSet and pods to disappear before touching the filesystem.

### 4. Stale-binary and conflist checklist

| Path | What to check | Action |
|---|---|---|
| `/opt/cni/bin/cilium-cni` | still present after uninstall | remove only after the agent is gone |
| `/opt/cni/bin/cilium-cni.old` | backup left by an upgrade | remove |
| `/opt/cni/bin/cilium*` | any other Cilium binary | inspect before removing |
| `/etc/cni/net.d/*cilium*` | `05-cilium.conf`, `05-cilium.conflist` | **remove; this is the fatal leftover** |
| `/etc/cni/net.d/` | another CNI's conflist must sort first | verify with `ls -1` |
| `/var/run/cilium/` | socket and state dir | remove after agent stop |
| `/var/lib/cilium/` | endpoint state | remove after agent stop |
| `/sys/fs/bpf/tc/globals/cilium_*` | pinned maps/programs | remove with `bpftool`/`rm` after agent stop |
| `/sys/fs/bpf/cilium/` | Cilium pins (if present) | inspect then remove |

Commands:

```sh
sudo ls -la /opt/cni/bin | grep -i cilium
sudo ls -la /etc/cni/net.d
sudo rm -f /opt/cni/bin/cilium-cni /opt/cni/bin/cilium-cni.old
sudo rm -f /etc/cni/net.d/05-cilium.conf /etc/cni/net.d/05-cilium.conflist
sudo rm -rf /var/run/cilium /var/lib/cilium
```

`rm -rf` is used here on Cilium-owned runtime directories only. Confirm the
paths before running; never wildcard `/etc/cni/net.d` or `/opt/cni/bin`.

### 5. Kernel state

```sh
sudo bpftool net
sudo ip link show cilium_host 2>/dev/null
sudo ip link show cilium_net 2>/dev/null
sudo ip link show type veth | grep -E 'lxc|cilium'
sudo ip route show | grep -E 'cilium|10\.|192\.168\.'   # know your pod CIDR
sudo iptables-save | grep -i cilium
sudo nft list ruleset 2>/dev/null | grep -i cilium
```

Remove links only after the agent is stopped:

```sh
sudo ip link del cilium_host 2>/dev/null || true
sudo ip link del cilium_net 2>/dev/null || true
```

Do not delete routes or iptables chains you cannot identify. Capture them in
step 1 and remove only entries whose name or comment names Cilium.

### 6. Verify before installing the next CNI

```sh
ls /opt/cni/bin | grep -i cilium          # must be empty
ls /etc/cni/net.d                          # must contain only the new CNI
sudo bpftool net                           # no cilium_* tc programs
sudo find /sys/fs/bpf -maxdepth 4 -type f | grep -i cilium   # empty
```

Then install the new CNI and create a test pod. If the sandbox fails with a
Cilium socket error on a cluster with no Cilium, the stale binary or conflist
is still there.

## If you are replacing one CNI with another

1. Remove the old CNI completely (this document).
2. Confirm the kubelet's CNI directory has exactly one conflist.
3. Install the new CNI.
4. Run the deny-path test (`03-policy-conformance.md`).
5. Check `bpftool net` for programs from the old product (`04-xdp-diagnostics.md`).

A node that has run two CNIs is not a supported configuration. Rebuild it if
you cannot account for every program and pin.
