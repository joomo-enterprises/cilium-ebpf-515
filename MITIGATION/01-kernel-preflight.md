# 01 — Kernel preflight: the 5.10+ / 6.8+ matrix

The CNI's supported kernel range and your fleet's actual range are two
documents maintained by two teams. This check makes them one gate.

## The matrix

| Kernel | Cilium 1.20.x | Calico 3.32 (eBPF) | Calico 3.33 (eBPF) | Notes |
|---|---|---|---|---|
| < 5.10 | unsupported | unsupported | unsupported | Calico 3.33 refuses to load; Cilium below floor |
| 4.18 (RHEL 8.10) | supported equivalent | not the supported form | no | Cilium treats RHEL 8.10 as 5.10-equivalent |
| 5.10 – 5.14 | supported | supported | supported | Calico 3.33 floor is 5.10 + BTF |
| **5.15 (Ubuntu 22.04 GA)** | supported floor | **3.32.2+ fixed**; 3.32.0/1 not | **validate before rollout** | #10911 filed here; 3.31.7/3.32.2/3.33.0 carry the fixes |
| 5.16 – 6.7 | supported | supported | supported | feature floors vary |
| **6.8+** | supported; netkit needs 6.8 | supported | supported | Ubuntu 22.04 HWE kernel |
| 6.8+ with `bpfLogLevel: Debug` | n/a | pre-#13204: verifier cost high | fixed by #13155/#13204 | the two packaged fixes |

Two independent requirements:

1. **Floor:** kernel >= 5.10, with BTF at `/sys/kernel/btf/vmlinux` for Calico
   3.33's eBPF mode.
2. **Feature:** a kernel new enough for the specific feature you enabled —
   netkit on Cilium needs 6.8; BIG TCP needs 5.19 (IPv6) or 6.3 (IPv4).

Do not treat "5.15 is >= 5.10" as a pass. It is the exact kernel where the
Calico verifier regression was reported. 3.33 requires BTF and carries the two
debug-program fixes; 3.31.7 and 3.32.2 carry them as backports.

## What `preflight-kernel-guard.sh` checks

- `uname -r` parsed to major.minor.
- `/sys/kernel/btf/vmlinux` presence (BTF/CO-RE).
- Optional environment: `CNI=calico|cilium`, `CNI_VERSION=3.32.0`, and
  `ALLOW_515=1` to downgrade the 5.15 warning.
- Exit codes: `0` pass, `2` warn (5.15 with a 3.33+ Calico or unknown CNI),
  `1` fail (below 5.10, no BTF for Calico 3.33, or malformed input).

Run it as a DaemonSet init container, a pre-upgrade Job on each node pool, or a
one-off over SSH. It is read-only.

```sh
CNI=calico CNI_VERSION=3.33.0 ./preflight-kernel-guard.sh
# kernel=5.15.0-... cni=calico/3.33.0 btf=yes
# WARN: 5.15 + Calico >=3.33 - validate with deny-path test before rollout
```

## Ubuntu 22.04: 5.15 or 6.8

- **GA kernel:** `linux-image-generic` = 5.15. Stable, and the kernel the
  regression was reported against.
- **HWE kernel:** `linux-image-generic-hwe-22.04` = 6.8. Same distribution,
  newer kernel, and the documented escape for the 5.15 failure.
- Moving to HWE is a fleet-wide kernel change: check out-of-tree modules,
  NIC/GPU drivers and any eBPF agent that pins helper availability.
- Do not move a node to 6.8 and a Calico 3.33 agent in the same maintenance
  window. Change one variable, run the deny-path test, then the other.

## Managed clusters

The provider chooses the node image. On AKS/GKE, "upgrade the kernel" means
"move the node pool to an image with a 6.8 kernel", which is a pool
replacement, not an in-place upgrade. Check the provider's image matrix for the
Kubernetes minor before promising a date.

## References

- Cilium 1.20 system requirements:
  <https://docs.cilium.io/en/v1.20/operations/system_requirements/>
- Calico 3.33 CO-RE floor (PR #12128):
  <https://github.com/projectcalico/calico/pull/12128>
- kernel.org release data (5.15.227 EOL):
  <https://www.kernel.org/releases.json>
