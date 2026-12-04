---
title: "The Network You Can't See: What Cilium and Calico Actually Are"
slug: cilium-part-01-the-network-you-cant-see
topic: cloud-virtualization
part: 1
status: published
---

# Part 1 — The Network You Can't See: What Cilium and Calico Actually Are

![The network you can't see](images/part1-hero.jpg)

*Every pod gets its address, routes and firewall from the CNI. Calico's eBPF dataplane failed to load on Linux 5.15 — the kernel Ubuntu 22.04 LTS ships — and the escape was kernel 6.8 or newer. The 2025 report still shapes 2026 upgrades.*

## Two products, one job

Cilium is the eBPF-based CNI for Kubernetes: pod networking, network policy, service load balancing and flow observability, executed by programs compiled into the kernel instead of rules stacked in iptables. It began at Isovalent, graduated from the CNCF in 2023, and is now part of Cisco.

Calico is Tigera's networking and policy product. Felix, the per-node agent, computes policy from Kubernetes labels and Calico's CRDs, then programs it into whichever dataplane the cluster selected: iptables, nftables, eBPF, VPP or Windows. BGP peering with the physical fabric has always been Calico's signature.

Cilium is an eBPF dataplane with a policy model on top. Calico is a policy model with several dataplanes underneath. Every difference in this series follows from that sentence.

## What a CNI actually owns

A Container Network Interface plugin is not an add-on to the cluster network. It owns four things at once:

- **Address management** — the pod's range, and whether it routes outside the cluster.
- **Connectivity** — overlay, native routing, or BGP to the top-of-rack switch.
- **Policy** — NetworkPolicy and vendor CRDs turned into packet decisions on every node.
- **Service load balancing** — optionally replacing kube-proxy, so ClusterIP translation happens in the CNI's datapath.

There is no second path for pod-to-pod traffic. If the CNI's programs do not load, the cluster does not have a degraded network; it has no network. That is why a kernel compatibility regression is an availability event, not a packaging annoyance.

## A plain-language analogy

Think of a building's mailroom: the sorting room, the address scheme and the security desk, all at once. Every envelope between tenants passes the desk. If its rulebook fails to load, the sensible failure is that nothing moves. The dangerous failure is that everything moves and the desk stops checking badges. eBPF CNIs fail both ways: a rejected program usually stops traffic loudly, while a program that loads without its policy tail lets pods keep talking with no segmentation at all.

## One tiny example

A policy that should deny everything except DNS looks ordinary:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: default-deny-egress
spec:
  endpointSelector: {}
  egress:
  - toEndpoints:
    - matchLabels:
        k8s:io.kubernetes.pod.namespace: kube-system
    toPorts:
    - ports:
      - port: "53"
        protocol: UDP
```

Whether that policy is real is not decided by the YAML. It is decided by whether the endpoint's policy program is attached in the kernel. `cilium bpf policy get <endpoint-id>` shows the map contents; an endpoint with no policy entries is a pod with no rules, whatever the API server says.

## Why it is in the corpus

The corpus scores this entry at **5.77 — rank 16 of 26**, product coverage **C=0**, uncovered **5.77**, category **AVAIL (and policy bypass)**, with **no backport**. It carries three items: an eBPF dataplane failure on Linux kernel 5.15 whose workaround requires 6.8+; `cilium/cilium` issue **#17540**, an XDP attachment failure; and `kubernetes` issue **#87884**, incomplete cleanup when Cilium is removed. None is a CVE.

One correction belongs up front. The corpus calls the 5.15 item a **"3.33 regression"** and files it under Cilium. Cilium's releases are 1.x; 3.33 is **Calico's** version number. Part 7 carries the evidence in full. The lesson survives the correction: the kernel is part of the CNI, and the CNI is the network.

## The shape of the series

Part 2 places both products in the installed base; Part 3 walks what a CNI does all day; Part 4 compares them with Flannel, Antrea and kube-proxy. Part 5 opens the datapath and the verifier, Part 6 marks the smaller failures, Part 7 is the fundamental flaw, Part 8 the version matrix, Part 9 the chains, and Part 10 the remediation ladder with the two upstream fixes this series verified.

**Next: Part 2 — sixty percent of clusters and one LTS kernel: who runs an eBPF CNI, and why the kernel you did not choose decides whether it works.**
