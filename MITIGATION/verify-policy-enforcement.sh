#!/usr/bin/env bash
# verify-policy-enforcement.sh — deny-path assertion for Cilium/Calico.
#
#   ./verify-policy-enforcement.sh                 # expect deny, then clean up
#   ./verify-policy-enforcement.sh --expect-allow  # also prove an allow rule works
#   ./verify-policy-enforcement.sh --keep          # leave the fixture in place
#
# Exit: 0 deny path held (and allow path worked, if requested); 1 otherwise.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FIXTURE="$HERE/deny-path-test.yaml"
NS_SRC="deny-path-src"
NS_DST="deny-path-dst"
KUBECTL="${KUBECTL:-kubectl}"
KEEP=0
EXPECT_ALLOW=0

while [ $# -gt 0 ]; do
    case "$1" in
        --keep) KEEP=1 ;;
        --expect-allow) EXPECT_ALLOW=1 ;;
        --context) shift; KUBECTL="$KUBECTL --context $1" ;;
        -h|--help) sed -n '2,9p' "$0"; exit 0 ;;
        *) echo "unknown arg: $1" >&2; exit 2 ;;
    esac
    shift
done

cleanup() {
    if [ "$KEEP" -eq 0 ]; then
        echo "==> removing fixture"
        $KUBECTL delete -f "$FIXTURE" --ignore-not-found --wait=false >/dev/null 2>&1 || true
    else
        echo "==> fixture kept in $NS_SRC / $NS_DST"
    fi
}
trap cleanup EXIT

echo "==> applying fixture"
$KUBECTL apply -f "$FIXTURE" >/dev/null

echo "==> waiting for workloads"
$KUBECTL -n "$NS_DST" rollout status deploy/echo --timeout=180s >/dev/null
$KUBECTL -n "$NS_SRC" rollout status deploy/client --timeout=180s >/dev/null

SERVER_IP="$($KUBECTL -n "$NS_DST" get pods -l app=deny-path-echo \
    -o jsonpath='{.items[0].status.podIP}')"
[ -n "$SERVER_IP" ] || { echo "FAIL: no server pod IP" >&2; exit 1; }
echo "==> server pod IP: $SERVER_IP"

probe() {
    $KUBECTL -n "$NS_SRC" exec deploy/client -- \
        wget -T 5 -q -O - "http://$SERVER_IP:8080/" 2>&1
}

echo "==> deny path: connection must fail"
set +e
OUT="$(probe)"
RC=$?
set -e
if [ "$RC" -eq 0 ]; then
    echo "FAIL: connection succeeded with default-deny in place" >&2
    echo "--- probe output ---" >&2
    printf '%s\n' "$OUT" >&2
    echo "--- state ---" >&2
    $KUBECTL get pods -A -o wide | grep -E 'deny-path|cilium|calico' >&2 || true
    $KUBECTL get networkpolicy -A >&2 || true
    exit 1
fi
echo "PASS: denied (exit $RC)"

if [ "$EXPECT_ALLOW" -eq 1 ]; then
    echo "==> allow path: adding an explicit allow rule"
    $KUBECTL apply -f - >/dev/null <<EOF
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-deny-path-test
  namespace: $NS_DST
spec:
  podSelector:
    matchLabels:
      app: deny-path-echo
  policyTypes: ["Ingress"]
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          purpose: deny-path-test
    ports:
    - protocol: TCP
      port: 8080
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-deny-path-test
  namespace: $NS_SRC
spec:
  podSelector:
    matchLabels:
      app: deny-path-client
  policyTypes: ["Egress"]
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          purpose: deny-path-test
    ports:
    - protocol: TCP
      port: 8080
EOF
    sleep 3
    set +e
    OUT="$(probe)"
    RC=$?
    set -e
    if [ "$RC" -ne 0 ]; then
        echo "FAIL: connection still denied after the allow rule" >&2
        printf '%s\n' "$OUT" >&2
        exit 1
    fi
    echo "PASS: allowed after the explicit rule"
fi

echo "RESULT: policy path behaves as configured"
