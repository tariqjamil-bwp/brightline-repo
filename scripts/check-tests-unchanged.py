#!/usr/bin/env python3
"""Fail when a change edits existing tests without the label, or switches a test off.

Usage: python3 scripts/check-tests-unchanged.py <base-ref>

Compared with <base-ref>, the change fails when it:
  1. removes or edits a line in an existing file under tests/ or py/tests/,
     or deletes a test file, unless ALLOW_TEST_CHANGES=true; and
  2. adds a line that switches a test off: .skip(, .only(, .todo(,
     pytest.mark.skip, xfail, or a bare `return` line in a test file.
     ALLOW_TEST_CHANGES does not turn off rule 2.

It fails, never passes, if <base-ref> cannot be found.

What it cannot catch:
  - A test switched off in a form not listed above, such as a condition
    that is always false, or a test with an assertion that checks nothing.
  - Weakened assertions in new test files.
  - Test helpers changed outside tests/ and py/tests/, such as in src/.
  - Renames: rename detection is off, so a renamed test file counts as a
    deletion plus an addition.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

TEST_PATHS = ["tests", "py/tests"]
SWITCH_OFF = [".skip(", ".only(", ".todo(", "pytest.mark.skip", "xfail"]
BARE_RETURN = re.compile(r"^\s*return\s*;?\s*$")


def git(*args: str) -> str:
    result = subprocess.run(["git", *args], capture_output=True, text=True, check=True)
    return result.stdout


def base_exists(base: str) -> bool:
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}"],
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def removed_by_file(rng: str) -> list[tuple[str, str]]:
    """Files under the test paths that lost at least one line, or were deleted."""
    found: list[tuple[str, str]] = []
    listing = git("diff", "--numstat", "--no-renames", rng, "--", *TEST_PATHS)
    for line in listing.splitlines():
        _added, deleted, path = line.split("\t", 2)
        if deleted == "-":
            found.append((path, "a binary file"))
        elif int(deleted) > 0:
            found.append((path, f"{deleted} line(s)"))
    return found


def switched_off_failures(rng: str) -> list[str]:
    """Added lines in test files that switch a test off."""
    failures: list[str] = []
    names = git("diff", "--name-only", "--no-renames", rng, "--", *TEST_PATHS)
    for name in names.splitlines():
        if not os.path.isfile(name):
            continue  # a deleted file adds no lines
        diff = git("diff", "-U0", "--no-renames", rng, "--", name)
        added = [
            line[1:]
            for line in diff.splitlines()
            if line.startswith("+") and not line.startswith("+++")
        ]
        if any(token in line for line in added for token in SWITCH_OFF):
            failures.append(
                f"{name} adds a line that switches a test off "
                "(.skip(, .only(, .todo(, pytest.mark.skip or xfail)."
            )
        if any(BARE_RETURN.match(line) for line in added):
            failures.append(f"{name} adds a bare return, which switches a test off.")
    return failures


def run(base: str) -> int:
    if not base_exists(base):
        print(f"Cannot find the base branch: {base}", file=sys.stderr)
        return 1

    rng = f"{base}...HEAD"
    allow = os.environ.get("ALLOW_TEST_CHANGES", "false") == "true"
    failures: list[str] = []

    for path, what in removed_by_file(rng):
        if allow:
            print(f"NOTE: {path} removes or edits {what}; allowed by the tests-changed label.")
        else:
            failures.append(
                f"{path} removes or edits {what} of an existing test file. "
                "Add the label tests-changed to allow it."
            )

    failures.extend(switched_off_failures(rng))

    for failure in failures:
        print(f"FAIL: {failure}")
    if failures:
        return 1
    print("OK: no existing test removed or edited without the label, and no test switched off.")
    return 0


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: check-tests-unchanged.py <base-ref>", file=sys.stderr)
        return 2
    try:
        return run(argv[1])
    except subprocess.CalledProcessError as error:
        print(f"git failed, so the check cannot pass: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
