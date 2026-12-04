# Cilium / Calico eBPF on kernel 5.15 — operator mitigation bundle

**Labels:** `DOCUMENTED` · `VENDOR FIX (Calico 3.31.7+ / 3.32.2+ / 3.33.0+)` · `MITIGATION` ·
`NO CILIUM PATCH` · `HEURISTIC` (diagnostics)

This bundle accompanies a ten-part documentation series. It is **not** a Cilium
patch and **not** an OwlMan-authored fix. The only code changes referenced are
The only code changes referenced are Tigera's upstream Calico commits in `../PATCH/` (PRs #13155 and #13204, first
released in Calico v3.33.0 and backported to v3.31.7 / v3.32.2).

## What is documented, and what is not

| Claim | Status |
|---|---|
| The 5.15 verifier regression is Calico issue #10911, not Cilium 3.33 | **Documented** — issue title/body, opened 2025-09-02, closed 2025-10-08 |
| #10911's linked fix is PR #9417 (`.rodata` printk strings), first in v3.32.0 | **Documented** — PR body references #10911; commit is an ancestor of v3.32.0, not v3.31.0 |
| Two later one-file fixes (#13155, #13204) ship in Calico v3.31.7, v3.32.2 and v3.33.0 | **Documented** — release notes, tag blobs, byte-identity in `../PATCH/BUILD.md` |
| A third-party report says Calico 3.33 still fails on 5.15 | **Unverified** — not in Calico's 3.33.0/3.33.1 notes |
| Cilium `#17540` is a Cilium defect | **False** — Calico Felix removed Cilium's XDP program; maintainer: "Sounds like a bug in Calico" |
| Kubernetes `#87884` was eBPF-map debris | **False** — stale `/opt/cni/bin/cilium-cni{,.old}` and `/etc/cni/net.d/05-cilium.conf` after uninstall |
| Silent policy loss is the main security consequence | **Inferred** from the dataplane architecture; no published PoC for this specific regression |

## The two products, two floors

| Product | eBPF dataplane floor | Higher feature floors | Source |
|---|---|---|---|
| Cilium 1.20.x | Linux **5.10+**, or 4.18 on RHEL 8.10 | 5.19 IPv6 BIG TCP, 6.0 multicast on AArch64, 6.3 IPv4 BIG TCP, **6.8 netkit** | Cilium 1.20 system requirements |
| Calico 3.33 | Linux **5.10+ with BTF/CO-RE** | — | PR #12128 release note |

Ubuntu 22.04 LTS ships **5.15** as its GA kernel and offers **6.8** through the
hardware-enablement stack. Upstream, 5.15.227 (1 December 2026) is marked
end-of-life, while Ubuntu supports the distribution kernel to 2027 (standard)
and 2032 (ESM).

## Order of operations

1. **Inventory** every node's kernel and CNI version — `preflight-kernel-guard.sh`.
2. **Freeze** CNI upgrades on any 5.15 pool until the pair has passed the
   deny-path test — `02-cni-version-pinning.md`.
3. **Prove policy** with a deny-path assertion, not a connectivity check —
   `03-policy-conformance.md`.
4. **Inspect XDP/tc attachments** after any CNI change or migration —
   `04-xdp-diagnostics.md`.
5. **Remove cleanly** if changing CNI; check binaries *and* conflists —
   `05-uninstall-cleanup.md`.
6. **Keep an exit** that does not depend on the cluster network —
   `06-rollback.md`.

## Files

| File | Purpose |
|---|---|
| `01-kernel-preflight.md` | Kernel/CNI matrix, how to read it, HWE guidance |
| `preflight-kernel-guard.sh` | Read-only node check; exit 1 on unsupported pair |
| `02-cni-version-pinning.md` | Which versions to pin, how to pin with Helm/operator |
| `03-policy-conformance.md` | Deny-path test design and failure interpretation |
| `deny-path-test.yaml` | Namespaces, server, client and default-deny policies |
| `verify-policy-enforcement.sh` | Applies the fixture, asserts deny, optionally asserts allow |
| `04-xdp-diagnostics.md` | Reading `bpftool net`, pins and program ownership |
| `xdp-diagnostics.sh` | Per-interface XDP/tc and pin inventory |
| `05-uninstall-cleanup.md` | Cilium uninstall and stale-binary/conflist checklist |
| `06-rollback.md` | Calico 3.33→3.32, kernel 6.8→5.15, Cilium minor rollback |

## Limits

- No cluster was built for this bundle. The scripts are read-only except
  `verify-policy-enforcement.sh`, which creates and (by default) deletes its own
  test namespaces.
- The deny-path test proves the policy path on the node it runs against. It is
  not a substitute for a CNI vendor's conformance suite.
- `xdp-diagnostics.sh` reports what the kernel shows. It cannot tell you which
  controller *should* own a program; that is a configuration question.
