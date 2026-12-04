#!/usr/bin/env bash
# xdp-diagnostics.sh — inventory XDP/tc attachments and bpffs pins.
#
#   sudo ./xdp-diagnostics.sh
#   sudo ./xdp-diagnostics.sh --strict   # exit 1 on dual-CNI evidence
#
# Read-only. Needs bpftool (linux-tools / bpftool package) and root for a
# complete view of programs and pins.
set -u

STRICT=0
[ "${1:-}" = "--strict" ] && STRICT=1

have() { command -v "$1" >/dev/null 2>&1; }
warn=0

echo "== host =="
echo "kernel: $(uname -r)"
echo "date:   $(date -u +%Y-%m-%dT%H:%M:%SZ)"
echo "uid:    $(id -u)"

if ! have bpftool; then
    echo "WARN: bpftool not found; install bpftool/linux-tools to inspect attachments" >&2
    warn=1
fi

if ! have ip; then
    echo "ERROR: iproute2 (ip) not found" >&2
    exit 1
fi

echo
echo "== interfaces =="
ip -o link show | awk -F': ' '{print $2}' | while read -r dev; do
    driver=""
    if have ethtool; then
        driver="$(ethtool -i "$dev" 2>/dev/null | awk -F': ' '/^driver:/{print $2}')"
    fi
    printf '%-24s driver=%s\n' "$dev" "${driver:-unknown}"
done

if have bpftool; then
    echo
    echo "== bpftool net (xdp / tc / flow_dissector) =="
    bpftool net 2>&1 || warn=1

    echo
    echo "== xdp and sched_cls programs =="
    bpftool prog show 2>/dev/null | awk '
        /^[0-9]+:/ {id=$1; sub(":","",id)}
        /^[[:space:]]+[0-9]+:/ {if ($0 ~ /xdp|sched_cls/) print}
    ' || true

    echo
    echo "== attachment counts =="
    XDP_N="$(bpftool net 2>/dev/null | awk '/^xdp:/{f=1;next} /^tc:|^flow_dissector:/{f=0} f && NF>0' | wc -l)"
    TC_N="$(bpftool net 2>/dev/null | awk '/^tc:/{f=1;next} /^xdp:|^flow_dissector:/{f=0} f && NF>0' | wc -l)"
    echo "xdp_attachments=$XDP_N tc_attachments=$TC_N"
fi

echo
echo "== bpffs pins =="
if [ -d /sys/fs/bpf ]; then
    find /sys/fs/bpf -maxdepth 4 -type f 2>/dev/null | sort | sed -n '1,200p'
    echo "pin_count=$(find /sys/fs/bpf -maxdepth 4 -type f 2>/dev/null | wc -l)"
else
    echo "bpffs not mounted at /sys/fs/bpf"
    warn=1
fi

echo
echo "== CNI processes =="
if have pgrep; then
    for p in cilium-agent calico-node felix; do
        if pgrep -x "$p" >/dev/null 2>&1; then
            echo "$p: running"
        fi
    done
    if pgrep -x cilium-agent >/dev/null 2>&1 && pgrep -x calico-node >/dev/null 2>&1; then
        echo "WARN: both cilium-agent and calico-node are running on this node" >&2
        warn=1
    fi
fi

echo
echo "== interpretation =="
cat <<'EOF'
- An interface that should have XDP acceleration but shows an empty `xdp:`
  section is the #17540 signature: something removed the program after attach.
- `xdp:` entries with no matching pin under /sys/fs/bpf/calico/xdp or the
  Cilium tc globals mean the program may be owned by another agent.
- Calico pins under /sys/fs/bpf/calico/xdp with zero xdp attachments mean
  Felix reconciled its state and found nothing to attach, or removed one.
- tc programs on lxc*/cilium_* interfaces are the normal Cilium datapath;
  missing tc programs on a pod veth mean the endpoint did not regenerate.
EOF

if [ "$warn" -ne 0 ] && [ "$STRICT" -eq 1 ]; then
    exit 1
fi
exit 0
