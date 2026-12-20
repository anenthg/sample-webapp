#!/usr/bin/env bash
# Run every gate in order, timing each; stop at the first failure.
set -uo pipefail

GATES=(lint types tests security sast audit web e2e integrity)
declare -a SUMMARY=()
status=0
for gate in "${GATES[@]}"; do
  echo "==> gate-$gate"
  start=$(date +%s)
  if make --no-print-directory "gate-$gate"; then result=PASS; else result=FAIL; status=1; fi
  SUMMARY+=("$(printf '%-10s %s %4ss' "$gate" "$result" "$(( $(date +%s) - start ))")")
  [ "$status" -ne 0 ] && break
done
echo
echo "Gate summary"
printf '  %s\n' "${SUMMARY[@]}"
exit "$status"
