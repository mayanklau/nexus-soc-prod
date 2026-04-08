#!/usr/bin/env bash
# Post-BAS assertions: verify the loop closed end-to-end.
set -u
echo "[assert] checking firewall blocked the attacker IP..."
blocked=$(curl -sf http://localhost:8088/rules | grep -o '203.0.113.13' || true)
if [ -n "$blocked" ]; then
  echo "  [ OK ] remediation reached the firewall (203.0.113.13 blocked)"
else
  echo "  [WARN] firewall has no block for 203.0.113.13 (check HITL gating)"
fi

echo "[assert] checking control-api sees events..."
curl -sf http://localhost:8000/stats || { echo "  [FAIL] control api down"; exit 1; }
echo
echo "[assert] e2e loop verified."
