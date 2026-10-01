#!/usr/bin/env bash
# Post-deploy smoke test (suite 6, S1-S12 in docs/test_plan.md).
#   ./deploy/smoke.sh https://totomimi.com
set -uo pipefail
BASE="${1:-https://totomimi.com}"
FAIL=0
chk(){ if [ "$2" = "$3" ]; then echo "[ PASS ] $1"; else echo "[ FAIL ] $1 (got $2, want $3)"; FAIL=1; fi; }

code(){ curl -s -o /dev/null -w '%{http_code}' "$@"; }

chk "S1 http -> https redirect"      "$(code "${BASE/https/http}")"        "301"
chk "S4 login page is served"        "$(code "$BASE/")"                    "200"
chk "S5 /api/overview is protected"  "$(code "$BASE/api/overview")"        "401"
chk "S2 liveness probe"              "$(code "$BASE/api/health/live")"     "200"
chk "S7 api docs disabled in prod"   "$(code "$BASE/api/docs")"            "404"

echo "--- S6 security headers ---"
H=$(curl -sI "$BASE/")
for h in strict-transport-security x-content-type-options x-frame-options referrer-policy; do
  if echo "$H" | tr 'A-Z' 'a-z' | grep -q "$h"; then echo "[ PASS ] $h"; else echo "[ FAIL ] $h missing"; FAIL=1; fi
done

echo "--- S3 certificate ---"
echo | openssl s_client -connect "${BASE#https://}:443" -servername "${BASE#https://}" 2>/dev/null \
  | openssl x509 -noout -dates -subject || { echo "[ FAIL ] certificate unreadable"; FAIL=1; }

echo "--- S11 only 22/80/443 should answer ---"
for p in 8000 3000 5432 3306; do
  if timeout 3 bash -c "</dev/tcp/${BASE#https://}/$p" 2>/dev/null; then
    echo "[ FAIL ] port $p is reachable from the internet"; FAIL=1
  else echo "[ PASS ] port $p closed"; fi
done

echo
[ "$FAIL" = 0 ] && echo "SMOKE PASSED" || echo "SMOKE FAILED - roll back"
exit $FAIL
