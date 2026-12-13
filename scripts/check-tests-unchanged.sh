#!/usr/bin/env bash
# check-tests-unchanged.sh <base-ref>
#
# Fails when the change, compared with <base-ref>:
#   1. removes or edits a line in an existing file under tests/ or py/tests/,
#      or deletes a test file, unless ALLOW_TEST_CHANGES=true; and
#   2. adds a line that switches a test off: .skip(, .only(, .todo(,
#      pytest.mark.skip, xfail, or a bare `return` line in a test file.
#      ALLOW_TEST_CHANGES does not turn off rule 2.
#
# It fails, never passes, if <base-ref> cannot be found.
#
# What it cannot catch:
#   - A test switched off in a form not listed above, such as a condition
#     that is always false, or a test with an assertion that checks nothing.
#   - Weakened assertions in new test files.
#   - Test helpers changed outside tests/ and py/tests/, such as in src/.
#   - Edits made under another name: renames are turned off here, so a
#     renamed test file counts as a deletion plus an addition.

set -euo pipefail

BASE="${1:-}"
if [ -z "$BASE" ]; then
  echo "usage: $0 <base-ref>" >&2
  exit 2
fi
if ! git rev-parse --verify --quiet "$BASE^{commit}" >/dev/null; then
  echo "Cannot find the base branch: $BASE" >&2
  exit 1
fi

RANGE="$BASE...HEAD"
TEST_PATHS=(tests py/tests)
status=0

# Rule 1: removed lines in existing test files, or deleted test files.
numstat=$(git diff --numstat --no-renames "$RANGE" -- "${TEST_PATHS[@]}")
while read -r added deleted path; do
  if [ -z "${path:-}" ]; then
    continue
  fi
  if [ "$deleted" = "-" ] || [ "$deleted" -gt 0 ]; then
    if [ "${ALLOW_TEST_CHANGES:-false}" = "true" ]; then
      echo "NOTE: $path removes or edits $deleted line(s); allowed by the tests-changed label."
    else
      echo "FAIL: $path removes or edits $deleted line(s) of an existing test file. Add the label tests-changed to allow it."
      status=1
    fi
  fi
done <<< "$numstat"

# Rule 2: added lines that switch a test off, checked file by file.
files=$(git diff --name-only --no-renames "$RANGE" -- "${TEST_PATHS[@]}")
while IFS= read -r file; do
  if [ -z "$file" ] || [ ! -f "$file" ]; then
    continue
  fi
  diff_text=$(git diff -U0 --no-renames "$RANGE" -- "$file")
  added=$(printf '%s\n' "$diff_text" | grep -E '^[+]' | grep -v '^[+][+][+]' || true)
  if grep -qF -e '.skip(' -e '.only(' -e '.todo(' -e 'pytest.mark.skip' -e 'xfail' <<< "$added"; then
    echo "FAIL: $file adds a line that switches a test off (.skip(, .only(, .todo(, pytest.mark.skip or xfail)."
    status=1
  fi
  if grep -qE '^[+][[:space:]]*return[[:space:]]*;?[[:space:]]*$' <<< "$added"; then
    echo "FAIL: $file adds a bare return, which switches a test off."
    status=1
  fi
done <<< "$files"

if [ "$status" -eq 0 ]; then
  echo "OK: no existing test removed or edited without the label, and no test switched off."
fi
exit "$status"
