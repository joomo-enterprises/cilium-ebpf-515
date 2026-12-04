---
title: "Every Fix Lands on the Newest Patch: the kernel and CNI matrix nobody owns"
slug: cilium-part-08-every-fix-lives-on-the-newest-branch
topic: cloud-virtualization
part: 8
status: published
---

# Part 8 — Every Fix Lands on the Newest Patch: the kernel and CNI matrix nobody owns

![Every fix lands on the newest patch](images/part8-versions.jpg)

*Four version numbers decide whether your cluster has a network: the CNI release, the kernel, the distribution's kernel, and the managed node image. They are maintained by four different groups, and nothing reconciles them.*

## The supported floors, as published

**Cilium 1.20.5** requires Linux **5.10+**, or **4.18 on RHEL 8.10**, with clang/LLVM 18.1 for a native agent. Its feature table climbs from 5.19 (IPv6 BIG TCP) through 6.3 (IPv4 BIG TCP) to **6.8** for netkit. A kernel below 5.10 is unsupported; a kernel at 5.15 is squarely inside the floor.

**Calico 3.33** requires **5.10 or later with BTF/CO-RE** for its eBPF dataplane. Release note #12128 is explicit: "Remove legacy BPF object files, runtime fallback paths, and conditional compilation. Report a clear health message when the kernel is too old." That is a deliberate narrowing: cleaner code, less to test. It also makes a 5.15 failure a supported-configuration failure, not an old-kernel edge case.

**Ubuntu 22.04 LTS** ships 5.15 as its GA kernel and offers 6.8 through the hardware-enablement stack. **RHEL 8.10** is treated as 4.18-equivalent by Cilium. **AKS** node images in the 1.25–1.34 window were Ubuntu 22.04-based, so managed customers inherited 5.15 without choosing it.

And upstream: kernel.org marks 5.15.227, released 1 December 2026, **end-of-life**, while distributions continue to support it. "Supported" depends entirely on who is asked.

## The branch evidence

The two fixes described in Part 6 are single-file changes to `felix/bpf-gpl/parsing6.h` (three insertions, three deletions). Their branch footprint is measurable.

| Ref | `parsing6.h` SHA-256 (first 16) | Lines | `CALI_DEBUG` calls | Has the fixes |
|---|---|---|---|---|
| v3.30.0 | `f85dddad6d8cd444` | 180 | 12 | no |
| v3.31.0 | `8545a770bc6a0f8c` | 181 | 12 | no |
| v3.32.0 | `8545a770bc6a0f8c` | 181 | 12 | no |
| v3.33.0 | `ad7480f9380c78c2` | 181 | 10 | yes |
| master | `ced4f9a864662a01` | 191 | 10 | yes, plus later work |

The `.0` tags predate the July 2026 merges, so they still carry the 12-debug-call file. The backports landed in v3.31.7 (21 Aug 2026) and v3.32.2 (30 Aug 2026); v3.33.0 (1 Oct 2026) shipped them from master. The 3.30 branch ended at v3.30.7 (19 Mar 2026) and never received them.

Applying both patches to **v3.31.0** or **v3.32.0** reproduces **v3.33.0**'s file byte-for-byte (`ad7480f9…`, 181 lines). On **v3.33.0** they are rejected as already applied; on **v3.30.0** they apply but leave one unrelated `#include "counters.h"` difference.

The sprawl claim needs narrowing: the fix reached the 3.31 and 3.32 branches, but only in their last patch releases, and never reached 3.30. An operator on 3.31.0 or 3.32.0 stays vulnerable until they take 3.31.7 or 3.32.2. The 3.33.0 notes do not mention the backports.

The 3.30 issue's own fix was a third change: PR **#9417** moved `CALI_DEBUG` format strings into `.rodata`. It is an ancestor of v3.32.0, but not of v3.31.0 or the 3.30 line.

## What the release notes say

**3.33.0** (1 October 2026) lists both verifier fixes among its bug fixes, alongside a much larger batch of roughly thirty other corrections.

**3.33.1** (12 November 2026) adds another thirty-odd, including #14354 — a policy program rejected with `unreachable insn` when a workload needed more than one program, which had been making nodes report not ready. Neither release note mentions kernel 5.15. If the 3.33 regression is real, it is not documented as fixed in either.

## The four clocks

- **CNI clock:** a minor release every few months, with a supported-branches policy measured in releases, not years.
- **Kernel clock:** mainline every nine to ten weeks; longterm measured in years, and now past 5.15.
- **Distribution clock:** Ubuntu 22.04 standard support to 2027, ESM to 2032.
- **Managed-image clock:** whatever the provider publishes for that Kubernetes minor.

A cluster is the intersection of all four. The CNI's compatibility matrix usually names the kernel, occasionally names the distribution, and never names the managed image. The provider's image notes name Kubernetes, not the CNI. The gap between those documents is where this failure lives.

**Next: Part 9 — three ways a cluster loses its network: upgrade, XDP, and the uninstall that never finished.**