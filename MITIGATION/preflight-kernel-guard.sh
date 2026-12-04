#!/usr/bin/env bash
# preflight-kernel-guard.sh — read-only kernel/CNI compatibility gate.
#
#   CNI=calico CNI_VERSION=3.33.0 ./preflight-kernel-guard.sh
#   CNI=cilium CNI_VERSION=1.20.5 ./preflight-kernel-guard.sh
#   ALLOW_515=1 ./preflight-kernel-guard.sh
#
# Exit: 0 pass, 1 fail, 2 warn. Nothing is changed on the host.
set -u

CNI="${CNI:-unknown}"
CNI_VERSION="${CNI_VERSION:-unknown}"
CNI_VERSION="${CNI_VERSION#v}"
ALLOW_515="${ALLOW_515:-0}"

fail=0
warn=0
note() { printf '%s\n' "$*"; }
bad()  { printf 'FAIL: %s\n' "$*" >&2; fail=1; }
soft() { printf 'WARN: %s\n' "$*" >&2; warn=1; }

KREL="$(uname -r)"
KMAJ="${KREL%%.*}"
rest="${KREL#*.}"
KMIN="${rest%%.*}"
case "$KMAJ" in ''|*[!0-9]*) bad "cannot parse kernel release '$KREL'"; KMAJ=0; KMIN=0 ;; esac
case "$KMIN" in ''|*[!0-9]*) bad "cannot parse kernel release '$KREL'"; KMIN=0 ;; esac

BTF="no"
[ -r /sys/kernel/btf/vmlinux ] && BTF="yes"

note "kernel=$KREL (major=$KMAJ minor=$KMIN) cni=$CNI/$CNI_VERSION btf=$BTF"

# --- floor: 5.10, or 4.18 on RHEL 8.10 -------------------------------------
floor_ok=0
if [ "$KMAJ" -gt 5 ]; then
    floor_ok=1
elif [ "$KMAJ" -eq 5 ] && [ "$KMIN" -ge 10 ]; then
    floor_ok=1
elif [ "$KMAJ" -eq 4 ] && [ "$KMIN" -eq 18 ] && grep -qi 'rhel\|red hat' /etc/os-release 2>/dev/null; then
    floor_ok=1
    note "note: 4.18 treated as the RHEL 8.10 equivalent (Cilium floor)"
fi
[ "$floor_ok" -eq 1 ] || bad "kernel $KREL is below the eBPF dataplane floor (5.10+; 4.18 on RHEL 8.10)"

# --- Calico 3.33+ needs BTF/CO-RE ------------------------------------------
if [ "$CNI" = "calico" ] && [ "$CNI_VERSION" != "unknown" ]; then
    if printf '3.33.0\n%s\n' "$CNI_VERSION" | sort -V -C; then
        [ "$BTF" = "yes" ] || bad "Calico $CNI_VERSION eBPF requires BTF (/sys/kernel/btf/vmlinux missing)"
    fi
fi

# --- 5.15 is the reported regression kernel --------------------------------
if [ "$KMAJ" -eq 5 ] && [ "$KMIN" -eq 15 ]; then
    if [ "$ALLOW_515" = "1" ]; then
        note "note: 5.15 accepted via ALLOW_515=1"
    elif [ "$CNI" = "calico" ] && [ "$CNI_VERSION" != "unknown" ] && printf '3.33.0\n%s\n' "$CNI_VERSION" | sort -V -C; then
        soft "5.15 + Calico >=3.33 is the reported regression pair; validate with the deny-path test before rollout"
    else
        soft "5.15 is the kernel in Calico issue #10911; keep the CNI pinned and test the deny path"
    fi
fi

# --- feature floors people actually enable --------------------------------
if [ "$KMAJ" -eq 5 ] && [ "$KMIN" -lt 19 ]; then
    note "note: IPv6 BIG TCP needs 5.19+, IPv4 BIG TCP needs 6.3+, netkit needs 6.8+"
elif [ "$KMAJ" -eq 6 ] && [ "$KMIN" -lt 8 ]; then
    note "note: netkit device mode needs 6.8+"
fi

if [ "$fail" -ne 0 ]; then
    note "RESULT: fail"
    exit 1
fi
if [ "$warn" -ne 0 ]; then
    note "RESULT: warn"
    exit 2
fi
note "RESULT: pass"
exit 0
