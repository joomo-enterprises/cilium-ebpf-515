#!/usr/bin/env bash
# Reproduce the Calico parsing6.h verifier-fix verification.
#
#   ./build-patched.sh --verify v3.31.0
#   ./build-patched.sh --verify v3.32.0
#   ./build-patched.sh --apply  v3.32.0 ./out
#
# This is a provenance check, not a supported production backport and not a
# Calico build. The fixes are upstream's (PRs #13155 and #13204); use Calico
# v3.33.0 or later in production.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
P1="$HERE/calico-13155-parsing6-verifier-complexity.patch"
P2="$HERE/calico-13204-drop-inloop-ipv6-debug-logs.patch"
FIXED_SHA="ad7480f9380c78c2d6ca7615e72a946977f68eb4839d953f1e46cec0157438df"
V330_SHA="49dba32c766a6c0c5c814fb7a06c48bc337f1dfc058dd8602069029097c6b327"
URL_BASE="https://raw.githubusercontent.com/projectcalico/calico"

usage() {
    echo "usage: $0 --verify|--apply <v3.30.0|v3.30.7|v3.31.0|v3.31.7|v3.32.0|v3.32.2|v3.33.0> [outdir]" >&2
    exit 2
}

MODE="${1:-}"
TAG="${2:-}"
OUT="${3:-}"
[[ "$MODE" == "--verify" || "$MODE" == "--apply" ]] || usage
case "$TAG" in
    v3.30.0|v3.30.7|v3.31.0|v3.31.7|v3.32.0|v3.32.2|v3.33.0) ;;
    *) usage ;;
esac
[[ -f "$P1" && -f "$P2" ]] || { echo "missing patch files in $HERE" >&2; exit 1; }
command -v curl >/dev/null || { echo "curl not found" >&2; exit 1; }

WORK="$(mktemp -d "${TMPDIR:-/tmp}/calico-parsing6.XXXXXX")"
trap 'echo "work dir: $WORK"' EXIT
mkdir -p "$WORK/felix/bpf-gpl"
echo "==> downloading $TAG/felix/bpf-gpl/parsing6.h"
curl -fsSL "$URL_BASE/$TAG/felix/bpf-gpl/parsing6.h" -o "$WORK/felix/bpf-gpl/parsing6.h"

apply_one() {
    local patch="$1" label="$2"
    if command -v git >/dev/null && git apply --check -p1 "$patch" 2>/dev/null; then
        git apply -p1 "$patch"
        echo "    $label: applied"
        return 0
    fi
    if patch -p1 --dry-run -s -f <"$patch" >/dev/null 2>&1; then
        patch -p1 -s -f <"$patch" >/dev/null
        echo "    $label: applied (patch)"
        return 0
    fi
    echo "    $label: REJECTED (already present or context mismatch)"
    return 1
}

cd "$WORK"
echo "==> applying both upstream patches to $TAG"
set +e
apply_one "$P1" "#13155"
r1=$?
apply_one "$P2" "#13204"
r2=$?
set -e

GOT="$(sha256sum felix/bpf-gpl/parsing6.h | awk '{print $1}')"
echo "==> sha256 $GOT"

if [[ "$MODE" == "--apply" ]]; then
    [[ -n "$OUT" ]] || usage
    mkdir -p "$OUT"
    cp felix/bpf-gpl/parsing6.h "$OUT/parsing6-$TAG.h"
    echo "==> wrote $OUT/parsing6-$TAG.h"
    exit 0
fi

case "$TAG" in
    v3.31.0|v3.32.0)
        if [[ $r1 -eq 0 && $r2 -eq 0 && "$GOT" == "$FIXED_SHA" ]]; then
            echo "PASS: $TAG + both patches is byte-identical to v3.33.0"
        else
            echo "FAIL: expected $FIXED_SHA with both patches applied" >&2
            exit 1
        fi
        ;;
    v3.33.0)
        if [[ $r1 -ne 0 && $r2 -ne 0 && "$GOT" == "$FIXED_SHA" ]]; then
            echo "PASS: both patches rejected on v3.33.0; file already fixed"
        else
            echo "FAIL: expected both patches rejected and the fixed hash" >&2
            exit 1
        fi
        ;;
    v3.30.0|v3.30.7)
        if [[ $r1 -eq 0 && $r2 -eq 0 && "$GOT" == "$V330_SHA" ]]; then
            echo "PASS: both apply; result differs from v3.33.0 only by an"
            echo "      unrelated '#include \"counters.h\"' line (expected)"
        else
            echo "FAIL: expected clean apply and $V330_SHA" >&2
            exit 1
        fi
        ;;
    v3.31.7|v3.32.2)
        if [[ $r1 -ne 0 && $r2 -ne 0 && "$GOT" == "$FIXED_SHA" ]]; then
            echo "PASS: backport release already fixed; both patches rejected"
        else
            echo "FAIL: expected the fixed file and both patches rejected" >&2
            exit 1
        fi
        ;;
esac
