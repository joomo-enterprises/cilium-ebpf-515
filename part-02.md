---
title: "Sixty Percent of Clusters, One LTS Kernel: the installed base behind the 5.15 failure"
slug: cilium-part-02-sixty-percent-of-clusters
topic: cloud-virtualization
part: 2
status: published
---

# Part 2 — Sixty Percent of Clusters, One LTS Kernel: the installed base behind the 5.15 failure

![Sixty percent of clusters](images/part2-userbase.jpg)

*eBPF CNIs are now the majority choice, and the most common enterprise base kernel is the one that regressed. The people most exposed often never picked a kernel at all.*

## The share numbers

Survey data cited in the corpus puts **Cilium at roughly 60% of Kubernetes users** and **Calico at about 25%**, with Cilium around **41% of new deployments**. Those are survey figures, not telemetry — they measure who answered — but the direction is not in dispute. The eBPF CNIs are where new clusters land.

The managed offerings explain much of it. Google's GKE Dataplane V2 is Cilium. Azure's CNI powered by Cilium puts the same datapath under AKS. Amazon's VPC CNI remains the only CNI AWS supports on EC2 nodes. OpenShift ships OVN-Kubernetes. RKE2 lets you choose a CNI at first start and does not support changing it afterwards.

## Two populations, one kernel

The 5.15 problem divides the installed base cleanly.

**Managed clusters.** The provider chooses the node image, and therefore the kernel. Ubuntu 22.04 LTS ships 5.15 as its GA base; its hardware-enablement stack offers 6.8. A platform team on AKS or GKE did not choose 5.15 and cannot simply choose 6.8; it arrives when the provider's image does.

**Self-managed clusters.** Here the kernel is a deliberate decision, usually made once, years ago, on a distribution lifecycle rather than a CNI compatibility matrix. Ubuntu 22.04 standard support runs to 2027 and ESM to 2032. Upstream is a different clock: **5.15.227, released 1 December 2026, is marked end-of-life in kernel.org's release data**. Distribution support and upstream support are not the same promise, and the CNI has to work against the distribution clock.

Both populations share a property: the kernel version is uniform across the fleet. During a dataplane regression, that uniformity is a blast radius.

## Why uniformity hurts

A CNI runs as a DaemonSet — one agent per node. Upgrades roll through it the way any DaemonSet does, and the default is a rolling update across the cluster with a surge limit, not a canary that proves the dataplane works. If the new agent's programs are rejected by the verifier on that kernel, every node reaches the same conclusion within minutes.

Compare that with an application rollout. A bad application image breaks one service; the blast radius is the workload. A bad CNI image breaks the path between all workloads, including the one you would use to debug it. The failure is not adjacent to the change; it is underneath it.

The second-order effect matters in regulated estates: the policy model assumes a boundary the dataplane enforces. If the programs attached but the policy tail did not, dashboards stay green and the segmentation that justified the architecture is absent.

## What the population actually looks like

Three groups, with different paths out:

- **Cloud-managed, recent node images.** Moving the node pool to a 6.8-based image is a node-pool replacement, not a kernel upgrade. Feasible, but a maintenance window.
- **Cloud-managed, older node images.** The provider may not offer 6.8 on that Kubernetes minor yet. Pinning the CNI release — staying on 3.32 rather than taking 3.33 — is the realistic control.
- **Self-managed on Ubuntu 22.04.** The HWE stack provides 6.8 on the same distribution. The cleanest path, but a fleet-wide kernel change with its own driver and module risk.

The uncomfortable conclusion: the CNI's supported kernel range and the estate's actual kernel range are two documents maintained by two teams, and nothing in the cluster checks that they agree. Part 8 builds the matrix; Part 10 turns it into a preflight check that fails a rollout instead of a cluster.

## The number that matters

Sixty percent adoption is not the risk by itself. The risk is sixty percent adoption multiplied by a kernel that is common, long-supported and rarely inventoried. A regression on an exotic kernel is a bug report. A regression on the Ubuntu 22.04 LTS kernel is a fleet event.

**Next: Part 3 — six jobs, one datapath: everything a CNI does after the pod gets an address, and why one program set carries all of it.**
