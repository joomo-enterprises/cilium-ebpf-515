---
title: "The First and Most Fundamental Flaw: the kernel is part of your CNI"
slug: cilium-part-07-the-first-and-most-fundamental-flaw
topic: cloud-virtualization
part: 7
status: published
---

# Part 7 — The First and Most Fundamental Flaw: the kernel is part of your CNI

![The kernel is part of your CNI](images/part7-verifier.jpg)

*The corpus states it in one line: "the CNI is not an add-on to the network — it is the network." Everything else follows, including why the regression has no safe failure mode.*

## The flaw in one paragraph

An eBPF CNI does not call the kernel through a stable interface. It *is* kernel code, generated at runtime, validated by a verifier whose limits and behaviour differ between versions, and attached to hooks whose semantics change. CO-RE and BTF make the same compiled object run on many kernels, but they do not make the kernel's capabilities uniform. When a release depends on a helper, a verifier relaxation or a program-size budget an older kernel lacks, the fallback path is the only thing between the cluster and a dead dataplane — and it is the least-exercised code, because almost all CI runs on modern kernels.

## What the record actually says

The corpus carries the 5.15 item as part of a "3.33 regression" and files it under Cilium. Cilium's releases are 1.x; **3.33 is Calico's version number**. The regression is Calico's.

The primary record is `projectcalico/calico` issue **#10911**, "[v3.30 eBPF] verifier regression on 5.15 kernels (Ubuntu 22.04)", opened 2 September 2025 and closed 8 October 2025:

> Ubuntu 5.15 kernels (22.04) (and perhaps other distros) fail to load some of calico 3.30 programs. That would break networking after upgrade to 3.30. As far as we know, the issue will most likely manifest itself only if `bpfLogLevel: Debug` … Newer Ubuntu 22.04 builds come with 6.8 kernel and that works well.

Minutes earlier, maintainer Tomas Hruby had merged PR **#9417**, "[BPF] printk gets fmt from .rodata instead of stack", whose body references #10911; he cross-referenced it and closed the issue. It removes the per-call stack setup behind every `CALI_DEBUG` printk. It is an ancestor of v3.32.0 and v3.33.0 — but **not v3.31.0, and not the 3.30 line it was filed against**. The fix existed; it never shipped to the branch that reported the problem.

A third-party report says 3.33 still fails on 5.15 and the workaround is 6.8+ or staying on 3.32. Calico's 3.33.0 and 3.33.1 notes do not corroborate it; treat the version as **unverified**, while the two later fixes in Part 8 are documented.

## Why the failure is worse than an outage

The corpus consequence:

> **Network policy silently stops being enforced.** This is the security consequence, and it is worse than the availability consequence: pods keep talking, just without the rules that were supposed to restrict them. A cluster that believes it has zero-trust segmentation has none.

A rejected program usually fails loudly: the agent logs a verifier error, the node never becomes ready. That is the good case. The bad case is a partial load — forwarding attached, policy tail absent — or a policy program that loads but is never consulted because the endpoint's map entry was not written.

Nothing in Kubernetes reports this. `kubectl get pods` is green. `kubectl get networkpolicy` lists the objects. The only honest test is to attempt a connection that policy should deny and assert that it fails.

## Why it cannot be fixed by a patch alone

A patch fixes a program. The flaw is that the program's correctness depends on the kernel, which is outside the CNI's release cadence. Three consequences follow:

- **Every feature adds verifier cost.** More policy expressiveness means more branches, more states, more processed instructions. The budget does not grow with the feature.
- **Every kernel is a new proof obligation.** A program that verifies on 6.8 is not proven on 5.15; it is merely untested there.
- **The fallback is the first casualty.** When a product removes legacy object files and runtime fallbacks — as Calico 3.33 did when it moved to 5.10+ with BTF — the floor gets cleaner and failures at it get harder.

That is why the remediation in Part 10 is mostly operating discipline: know the kernel, pin the pair, test the deny path, and keep an exit.

**Next: Part 8 — every fix lives on the newest branch: the kernel and CNI matrix nobody owns, and the branch evidence that proves it.**
