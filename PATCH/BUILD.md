# Calico eBPF IPv6 verifier fixes — two upstream commits

**This is upstream's fix, not an OwlMan patch, and it is not a Cilium patch.**
Both `.patch` files are byte-for-byte exports of commits in Tigera's
`projectcalico/calico` repository. Nothing was hand-written, re-implemented or
"improved". They are published for provenance and reproducibility; the
supported remediation is Calico **v3.31.7+, v3.32.2+ or v3.33.0+**, not a
hand-applied diff on a production cluster.

The defect class is the one the corpus attributed to "Cilium 3.33": eBPF
programs whose verifier cost grows past the kernel's 1,000,000 processed
instruction budget. Cilium's releases are 1.x; **3.33 is Calico's version**.
The 5.15 report in the corpus is `projectcalico/calico` issue **#10911**; these
two commits are the later fixes for the same class on newer kernels. They first
shipped in **v3.33.0** and were backported to **v3.31.7** and **v3.32.2**; the
3.30 line never received them.

## The two fixes

| PR | Title | Author | Head commit | Merge commit | Merged | Diffstat |
|---|---|---|---|---|---|---|
| #13155 | felix: reduce IPv6 ext-header parse verifier complexity | sridhartigera | `d3963324f234d4598aa380c8bd23d4d8c41a3828` | `3810dfb1c77abe9db28cc192153683c98e5041c9` | 2026-07-07 | 1 file, +1 −1 |
| #13204 | felix BPF: drop in-loop IPv6 ext-header debug logs | fasaxc | `4d2c6fd363468a3b8e9259fd2f9d0d87a5ab324b` | `d03662abc0b959f4c81c842bde68a41ba75f7201` | 2026-07-13 | 1 file, +2 −2 |

Both touch only `felix/bpf-gpl/parsing6.h`.

- **#13155** moves the per-iteration `CALI_DEBUG("loading extension at offset
  …")` from *before* `bpf_load_bytes()` to *after* the load and length check.
  A helper call before the load forces a verifier checkpoint across it; with
  the loop unrolled 8× and walked under many downstream policy states, the
  cost fanned out. On `6.8.0-1063-gcp`, `calico_tc_main` in
  `from_hep_debug_v6.o` went from **>1,000,000 processed instructions
  (rejected, `-E2BIG`)** to **810,522**.
- **#13204** deletes the two remaining in-loop debug calls and leaves a comment.
  On `test_from_hep_debug_v6`, `calico_tc_main` went from **426,491 to
  139,718** processed instructions (−67%; total states 22,564 → 8,829).

Neither changes `no_log` builds or dataplane behaviour.

## Provenance

| Item | URL |
|---|---|
| Repository | <https://github.com/projectcalico/calico> |
| PR #13155 | <https://github.com/projectcalico/calico/pull/13155> |
| Commit #13155 | <https://github.com/projectcalico/calico/commit/d3963324f234d4598aa380c8bd23d4d8c41a3828> |
| PR #13204 | <https://github.com/projectcalico/calico/pull/13204> |
| Commit #13204 | <https://github.com/projectcalico/calico/commit/4d2c6fd363468a3b8e9259fd2f9d0d87a5ab324b> |
| First release | <https://github.com/projectcalico/calico/releases/tag/v3.33.0> — published 2026-10-01 |
| Backports | v3.31.7 (2026-08-21), v3.32.2 (2026-08-30) |

Release notes in v3.33.0 name both PRs:

> eBPF: fix state explosion in the BPF verifier (resulting in programs not
> loading) caused by debug logs on a certain path. [calico 13204]

> Fix BPF IPv6 debug programs exceeding the kernel verifier's complexity limit
> on newer kernels. [calico 13155]

## Affected and fixed branches

`parsing6.h` at each release tag (downloaded from
`raw.githubusercontent.com/projectcalico/calico/<tag>/felix/bpf-gpl/parsing6.h`
on 2026-12-05):

| Tag | SHA-256 | Lines | `CALI_DEBUG` calls | Has both fixes |
|---|---|---|---|---|
| v3.30.0 | `f85dddad6d8cd4442fdf9fd8a64523fd8c764cd599a734a3dd2b12a1d6aaa1c3` | 180 | 12 | no |
| v3.31.0 | `8545a770bc6a0f8c6d11a78776751a0fb83808cce6854de89b7cade7ab3a8cbb` | 181 | 12 | no |
| v3.32.0 | `8545a770bc6a0f8c6d11a78776751a0fb83808cce6854de89b7cade7ab3a8cbb` | 181 | 12 | no |
| v3.33.0 | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | 181 | 10 | yes |
| v3.30.7 | `f85dddad6d8cd4442fdf9fd8a64523fd8c764cd599a734a3dd2b12a1d6aaa1c3` | 180 | 12 | no |
| v3.31.7 | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | 181 | 10 | yes (backport) |
| v3.32.2 | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | 181 | 10 | yes (backport) |

v3.31.0 and v3.32.0 are byte-identical for this file. The fixes reached the
3.31 and 3.32 branches in their last patch releases; 3.30.7 still has the
unfixed 180-line file.

## Verification performed (2026-12-05)

Method: download each tag's `parsing6.h` into a clean directory, apply the two
patches in order with `git apply -p1`, and hash the result. Independently,
apply each patch to the `parsing6.h` blob at its own commit's parent and
compare the result with the file at the fix commit.

| Tree | #13155 | #13204 | Resulting SHA-256 | Outcome |
|---|---|---|---|---|
| exact parent `36d7319a…` | applied | — | `4511d4db1f999fa6ca125b6380aa8f166517bf9d64906ccb1467aaeaa72c3111` | byte-identical to `d3963324…` |
| exact parent `064e6118…` | — | applied | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | byte-identical to `4d2c6fd3…` |
| v3.30.0 | applied | applied | `49dba32c766a6c0c5c814fb7a06c48bc337f1dfc058dd8602069029097c6b327` | applies clean; differs from v3.33.0 by one unrelated line |
| v3.30.7 | applied | applied | `49dba32c766a6c0c5c814fb7a06c48bc337f1dfc058dd8602069029097c6b327` | applies clean; still unfixed on the 3.30 branch |
| v3.31.7 | rejected | rejected | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | already fixed (backport) |
| v3.32.2 | rejected | rejected | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | already fixed (backport) |
| v3.31.0 | applied | applied | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | **byte-identical to v3.33.0** |
| v3.32.0 | applied | applied | `ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df` | **byte-identical to v3.33.0** |
| v3.33.0 | rejected | rejected | unchanged | `patch does not apply` — change already present |

The v3.30.0 result differs from v3.33.0 by exactly one line:
`+#include "counters.h"` near the top of the file. That include is unrelated to
either patch and arrived between 3.30 and 3.33.

`git apply --check` reports on v3.33.0:

```
error: patch failed: felix/bpf-gpl/parsing6.h:125
error: felix/bpf-gpl/parsing6.h: patch does not apply      (#13155)
error: patch failed: felix/bpf-gpl/parsing6.h:130
error: felix/bpf-gpl/parsing6.h: patch does not apply      (#13204)
```

## What this does not prove

- It does not prove that every 3.33-on-5.15 failure report is fixed, nor that
  the backports cover every 5.15 configuration. A
  third-party report says 3.33 still fails on 5.15; Calico's v3.33.0 and
  v3.33.1 release notes do not corroborate it. The version is unverified.
- It does not prove a compiled Calico dataplane loads on 5.15. No cluster was
  built and no BPF object was loaded in preparing this bundle; the evidence is
  source byte-identity plus the instruction counts measured upstream.
- It is not a substitute for a fixed release. Applying patches to a production
  `calico-node` image is a vendor-unsupported rebuild.

## The 5.15 issue's own fix

Issue #10911 (opened 2025-09-02, closed 2025-10-08) was closed minutes after
maintainer Tomas Hruby merged PR **#9417**, "[BPF] printk gets fmt from .rodata
instead of stack" (body references #10911; merge commit
`0e7eb5618c372a5d0c3ae6060b5ee4ae9544e391`). That change is an ancestor of
v3.32.0 and v3.33.0, but **not** v3.31.0 or the v3.30 line it was filed
against. An earlier research note said the issue closed "with no linked fix";
the public timeline and PR body contradict that, so the linked fix is recorded
here and in Part 7.

## Applying

```
./build-patched.sh --verify v3.31.0
./build-patched.sh --verify v3.32.0
./build-patched.sh --verify v3.31.7     # already fixed (backport)
./build-patched.sh --verify v3.32.2     # already fixed (backport)
./build-patched.sh --apply  v3.32.0 ./out
```

`--verify` downloads the tag's `parsing6.h`, applies both patches, and compares
the SHA-256 with v3.33.0. `--apply` writes the patched file under `./out`.
The script expects `curl`, `git` (for `git apply`) or `patch`, and
`sha256sum`. It does not build Calico.

## Files

| File | Purpose |
|---|---|
| `calico-13155-parsing6-verifier-complexity.patch` | upstream commit `d3963324…` |
| `calico-13204-drop-inloop-ipv6-debug-logs.patch` | upstream commit `4d2c6fd3…` |
| `BUILD.md` | this document |
| `SHA256SUMS` | hashes of the patch files and this document |
| `build-patched.sh` | reproduce the tag-level verification |
