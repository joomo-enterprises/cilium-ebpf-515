# Cilium / Calico eBPF on Linux 5.15 — documentation set

Ten-part OwlMan disclosure on the eBPF dataplane regression that broke Calico
on the Ubuntu 22.04 LTS kernel, the two Cilium issues that were not Cilium
defects, and the operator controls that make the class survivable.

- **Impact:** 5.77 — rank 16 of 26; product coverage **C=0**; uncovered 5.77;
  category **AVAIL (and policy bypass)**; corpus says **no backport** — true for
  the 3.30 branch, not for 3.31.7/3.32.2.
- **Products:** Cilium (eBPF CNI) and Calico (policy model with several
  dataplanes). The 5.15 defect is **Calico's**, not Cilium's.
- **Record:** `projectcalico/calico` issue **#10911** (opened 2025-09-02,
  closed 2025-10-08); `cilium/cilium` **#17540**; `kubernetes` **#87884**.
  No CVE.
- **Fix:** the two verifier fixes (#13155, #13204) ship in Calico **v3.31.7,
  v3.32.2 and v3.33.0**; the 3.30 line never received them. #10911's own fix
  (#9417) first shipped in **v3.32.0**.
- **Patch status:** `PATCH/` contains **upstream Calico commits**, not an
  OwlMan patch and not a Cilium patch. `MITIGATION/` is the operator bundle.

## The corrections this series carries

| Corpus claim | Verified record |
|---|---|
| "Cilium 3.33 regression on 5.15" | Cilium's releases are 1.x. **3.33 is Calico's version**; the report is Calico #10911. A third-party claim that 3.33 still fails on 5.15 is **unverified** — Calico's 3.33.0/3.33.1 notes do not mention it. |
| `cilium/cilium` #17540 is a Cilium XDP defect | Reporter ran Cilium 1.10.4 beside Calico; **Calico's Felix removed Cilium's XDP program** from the interface. Maintainer: "Sounds like a bug in Calico." Closed next day after Calico removal. |
| `kubernetes` #87884 was eBPF map debris | Stale `/opt/cni/bin/cilium-cni` and `cilium-cni.old` plus `/etc/cni/net.d/05-cilium.conf` survived an uninstall (Cilium 1.6.6, k8s 1.17.2). Cilium 1.7.1 removes the binaries; the conflist is the fatal leftover. |
| #10911 closed with no linked fix | The public timeline shows a cross-reference to **PR #9417** at closure; that change is an ancestor of v3.32.0, **not** v3.31.0 or the 3.30 line. Recorded in Part 7 and `PATCH/BUILD.md`. |

## The series

| Part | Headline | Slug |
|---|---|---|
| 1 | The network you can't see | `cilium-part-01-the-network-you-cant-see` |
| 2 | Sixty percent of clusters, one LTS kernel | `cilium-part-02-sixty-percent-of-clusters` |
| 3 | Six jobs, one datapath | `cilium-part-03-six-jobs-one-datapath` |
| 4 | No fallback | `cilium-part-04-no-fallback` |
| 5 | The verifier is the gatekeeper | `cilium-part-05-the-verifier-is-the-gatekeeper` |
| 6 | The failures that look like something else | `cilium-part-06-the-failures-that-look-like-something-else` |
| 7 | The first and most fundamental flaw | `cilium-part-07-the-first-and-most-fundamental-flaw` |
| 8 | Every fix lands on the newest patch | `cilium-part-08-every-fix-lives-on-the-newest-branch` |
| 9 | Three ways a cluster loses its network | `cilium-part-09-three-ways-a-cluster-loses-its-network` |
| 10 | Pin, test, clean | `cilium-part-10-pin-test-clean` |

### Part 1 — The network you can't see

Cilium is the eBPF CNI; Calico is a policy model with several dataplanes.
Calico's eBPF dataplane failed to load on Linux 5.15 — the kernel Ubuntu 22.04
LTS ships — and the escape was 6.8 or newer. The 2025 report still shapes 2026
upgrades.

### Part 2 — Sixty percent of clusters

Survey data puts Cilium at ~60% of Kubernetes users and Calico at ~25%. The
most exposed estates are the ones that never chose a kernel: managed node
images on Ubuntu 22.04 and self-managed fleets standardised on 5.15.

### Part 3 — Six jobs, one datapath

Addresses, policy, service load balancing, observability, encryption and edge
networking all run through one program set. That is the advantage, and why one
verifier rejection is not a feature outage.

### Part 4 — No fallback

Cilium wins on L7 policy, Hubble flows and one-traversal service translation.
Calico wins on having somewhere to go: iptables, nftables, eBPF, VPP or
Windows. The trade is that Cilium's advantage and exposure are the same
decision.

### Part 5 — The verifier is the gatekeeper

The processed-instruction budget is 1,000,000. Calico's IPv6 debug path hit it.
Two upstream commits in `parsing6.h` cut the heaviest program from over a
million instructions to 810,522, then 426,491 to 139,718.

### Part 6 — The failures that look like something else

#17540 was Calico removing Cilium's XDP program; #87884 was a stale binary and
conflist. The real code changes are #13155 and #13204, backported in Calico 3.31.7 and
3.32.2 and first released in 3.33.0.

### Part 7 — The first and most fundamental flaw

The CNI is not an add-on to the network — it is the network. An eBPF CNI is
kernel code validated by a version-specific verifier, so a compatibility
regression has no safe failure mode. #10911 documents the 5.15 report; its fix
first shipped in 3.32.0.

### Part 8 — Every fix lands on the newest patch

Four clocks decide whether a cluster has a network: CNI release, kernel,
distribution kernel, managed node image. The two `parsing6.h` fixes are absent
from the 3.31.0/3.32.0 tags, backported in 3.31.7 and 3.32.2, and present in
3.33.0; applying both to 3.31.0 or 3.32.0 reproduces 3.33.0's file
byte-for-byte.

### Part 9 — Three ways a cluster loses its network

An upgrade that verifies on the wrong kernel, an XDP program another agent
removes, and an uninstall that leaves a binary and conflist behind. None is an
algorithm bug; all live below Kubernetes.

### Part 10 — Pin, test, clean

Inventory the pair, pin the CNI to a kernel matrix, canary one node, assert the
deny path continuously. The download carries the verified diffs, the preflight,
XDP diagnostics, the uninstall checklist and the rollback procedure.

## PATCH/ — upstream Calico fixes, not OwlMan patches

| File | Upstream commit | Change | Effect |
|---|---|---|---|
| `calico-13155-parsing6-verifier-complexity.patch` | `d3963324f234d4598aa380c8bd23d4d8c41a3828` (PR #13155, merge `3810dfb1…`) | move the per-iteration debug log after the packet load | `calico_tc_main` in `from_hep_debug_v6.o`: **>1,000,000 → 810,522** |
| `calico-13204-drop-inloop-ipv6-debug-logs.patch` | `4d2c6fd363468a3b8e9259fd2f9d0d87a5ab324b` (PR #13204, merge `d03662ab…`) | delete the two in-loop debug calls | `calico_tc_main`: **426,491 → 139,718** (−67%) |

Verification: each patch applies to its exact parent and reproduces the fix
commit's `parsing6.h` byte-for-byte. Both applied to **v3.31.0** or **v3.32.0**
produce SHA-256 `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df`,
identical to v3.33.0's file. **v3.31.7** and **v3.32.2** already carry that
file; **v3.30.7** does not. Both are rejected on v3.33.0 (already applied);
both apply to v3.30.0 and leave one unrelated `#include "counters.h"`
difference. `PATCH/BUILD.md` carries the full record and `build-patched.sh`
reproduces it.

## MITIGATION/

| File | Purpose |
|---|---|
| `README.md` | Labels, documented-vs-unverified table, order of operations |
| `01-kernel-preflight.md` | 5.10+ / 6.8+ matrix, Ubuntu GA vs HWE |
| `preflight-kernel-guard.sh` | Read-only kernel/CNI pair gate (exit 0/1/2) |
| `02-cni-version-pinning.md` | Calico/Cilium pinning, upgrade rules, drift checks |
| `03-policy-conformance.md` | Deny-path test design and interpretation |
| `deny-path-test.yaml` | Two namespaces, server/client, default-deny |
| `verify-policy-enforcement.sh` | Asserts deny, optionally asserts allow |
| `04-xdp-diagnostics.md` | `bpftool net`, pins, ownership conflicts |
| `xdp-diagnostics.sh` | Per-interface XDP/tc and bpffs inventory |
| `05-uninstall-cleanup.md` | Cilium uninstall and stale-binary checklist |
| `06-rollback.md` | Calico 3.33→3.32, kernel 6.8→5.15, Cilium rollback |

## Images

- Labeled heroes in `images/`: `part1-hero.jpg`, `part2-userbase.jpg`,
  `part3-uses.jpg`, `part4-alternatives.jpg`, `part5-engine.jpg`,
  `part6-edges.jpg`, `part7-verifier.jpg`, `part8-versions.jpg`,
  `part9-chain.jpg`, `part10-fix.jpg`, plus `cover-banner.jpg`.
- Pure-graphics companions in `other_images/`: `part1.jpg` … `part10.jpg`,
  1200×675, no text.
- Generators: `make-images.py` (labeled) and `make-other-images.py`
  (pure graphics; imports no font module).

## Publication notes

- Topic: `cloud-virtualization` (`6b05f6dcdb3012c767d50e72`); category 413;
  author **Site Admin**; user `20662f7bd5163d58b8a8cc15`.
- Stories: upsert by slug; BSON `published_at` / `created_at` / `updated_at`;
  `comments_enabled: 1`; `language: en`; `legacy_id: null`.
- Two figures per article: labeled hero at the top (absolute
  `https://owlman.info/assets/img/cilium/<hero>`) and the unlabeled companion
  immediately before the closing Next (relative `/assets/img/cilium/v1/partN.jpg`).
- GitHub: `joomo-enterprises/cilium-ebpf-515`, branch `main`, release
  **v1.0.0** with `cilium-ebpf-515-documentation-set.zip`.
- Download item: `6b12d3843ab4f2d05418242b`, kind `download`, series
  `cilium-part-`, version `v1.0.0`.
- Live: ten articles under
  `https://owlman.info/article/cloud-virtualization/cilium-part-0N-*`.

## Verification record

- 10/10 canonical article URLs return 200.
- Exactly 2 `article-fig` blocks per article; hero first (absolute), companion
  before Next (relative).
- 11 hero images and 10 `v1/` companions return 200 by real filename.
- Slugs present in the sitemap; topic pages walked to the last page.
- Exactly one `/downloads/item/` id per article, matching `cilium-part-`.
- 0 donation markers on articles; item page carries `id="support"` and the
  coffee widget.
- 0 `/mnt/` paths in any article body.
- Release asset re-downloaded and SHA-256 matched against the local zip.

## Scope

No cluster was built for this series. The verifier counts are upstream's
measurements; the byte-identity checks are local. The 3.33-on-5.15 recurrence
is labelled unverified because the vendor notes do not corroborate it. The
mitigation scripts are read-only except `verify-policy-enforcement.sh`, which
creates and deletes its own test namespaces.
