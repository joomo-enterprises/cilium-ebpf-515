---
title: "No Fallback: what you gain by putting policy in the kernel, and what you give up when it says no"
slug: cilium-part-04-no-fallback
topic: cloud-virtualization
part: 4
status: published
---

# Part 4 — No Fallback: what you gain by putting policy in the kernel, and what you give up when it says no

![No fallback](images/part4-alternatives.jpg)

*Cilium and Calico are usually compared as rivals. The more useful comparison is architectural: how many ways each product has to move a packet, and what happens when the preferred way stops working.*

## The honest table

| Product | Dataplane | Wins | Trades |
|---|---|---|---|
| **Cilium** | eBPF only | L7 and DNS-aware policy, Hubble flows, kube-proxy replacement, Gateway API, Cluster Mesh | No non-eBPF fallback; kernel version is a hard dependency |
| **Calico** | iptables, nftables, eBPF, VPP, Windows | A fallback that works on old kernels, mature BGP, tiers, host endpoints, VMs | More moving parts; eBPF mode still has verifier limits |
| **Flannel** | VXLAN / host-gw | Smallest thing that works; trivial to operate | No network policy of its own; usually paired with Calico (Canal) |
| **Antrea** | Open vSwitch | NetworkPolicy plus Antrea CRDs, Windows support, OVS tooling | Smaller ecosystem; OVS is another daemon and datapath to tune |
| **kube-proxy** | iptables / IPVS / nftables | Universal, no extra CNI, well understood | L4 only; no pod networking, no policy; large rulesets get slow |

The comparison matters because teams pick a CNI for its best feature and then live with its worst failure mode.

**Where Cilium wins**

**Policy that understands the application.** Cilium enforces HTTP method and path rules, gRPC and Kafka policy, and DNS-aware egress (`toFQDNs`) in open source. Calico's equivalent application-layer policy is a commercial feature, and its open-source model is L3/L4 plus tiers. If the requirement is "finance may call this API's read endpoints and nothing else", Cilium expresses it natively.

**Observability at the datapath.** Hubble sees the same decision the kernel made, including the identity pair and the verdict, without a sidecar. That is different from log correlation.

**One traversal.** Service translation and policy happen in the same pass, so east-west traffic does not hairpin through netfilter. At scale that is a real latency and CPU argument.

**Where Calico wins**

**It has somewhere to go.** When the eBPF datapath does not load, Calico can run the same policy model on iptables or nftables. That is not a legacy feature; it is an operational exit. In a fleet with mixed kernels, old Windows nodes, or appliances that cannot take a 6.x kernel, it is the difference between a degraded cluster and a dead one.

**BGP and the physical network.** Calico peers with top-of-rack switches and has done so for a decade. Cilium speaks BGP through GoBGP now, but Calico's fabric integration is the more mature story, and 3.33's L2 reachability work removes the need for BGP in some designs entirely.

**Policy governance.** Tiers with explicit precedence, staged policies, and host endpoints that apply policy to the node itself are what large platform teams ask for.

## The trade nobody puts in the table

Cilium's advantage and its exposure are the same design decision: the kernel is the dataplane.

There is no userspace proxy to fall back to, no iptables chain to leave in place, no alternate engine selected by a configuration flag. If the verifier rejects a program on kernel 5.15, the product does not degrade to a slower path. It stops, or worse, it loads a partial path.

Calico's eBPF mode shares that property, but Calico as a product does not: an operator can switch Felix back to iptables. That escape hatch is why the 2026 5.15 regression is a Calico incident with a workaround rather than a Cilium outage with none.

## What this means for the choice

Pick Cilium when the policy model and observability are the product you need, and when you can control the kernel across the fleet. Pick Calico when the fleet is heterogeneous, when BGP to the fabric is a requirement, or when you need a dataplane that runs where eBPF does not.

Pick either knowing you are choosing a failure mode, not just a feature set. The rest of this series is about that failure mode and the discipline that makes it survivable.

**Next: Part 5 — the verifier is the gatekeeper: eBPF, XDP, CNI and identity, and the one-million-instruction ceiling that decides whether your network exists.**
