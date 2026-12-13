#!/usr/bin/env bash
# Fails when a logging or print call names a key, token, secret or password on the same line.
# Usage: check-no-secret-output.sh [repo-root]   (default: current directory)
set -u
root="${1:-.}"
dirs=(src scripts py/brightline_ap)
pattern='(console\.[a-z]+|print|log(ger)?\.[a-z]+|logging\.[a-z]+)[[:space:]]*\(.*(key|token|secret|password)'

for d in "${dirs[@]}"; do
  if [ ! -d "$root/$d" ]; then
    echo "FAIL: folder $d is missing, so it was not checked" >&2
    exit 2
  fi
done

cd "$root" || exit 2
out=$(grep -rniE --include='*.ts' --include='*.py' --include='*.sh' --exclude='check-no-secret-output.sh' -e "$pattern" "${dirs[@]}")
status=$?
if [ $status -eq 0 ]; then
  echo "FAIL: a logging or print call names a key, token, secret or password:" >&2
  echo "$out" >&2
  exit 1
elif [ $status -ne 1 ]; then
  echo "FAIL: the search itself failed (grep exit $status)" >&2
  exit 2
fi
echo "OK: no logging or print call names a key, token, secret or password."
