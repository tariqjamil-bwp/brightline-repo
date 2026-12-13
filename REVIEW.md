# Review rules for brightline-ap

## What failure means here
- **Money:** a wrong amount is paid, a payment goes out twice, or a payment goes out late.
- **Dates:** an invoice is due a day early or late, so it lands in the wrong payment run.
- **Rules:** a due date is worked out outside `src/due-date.ts` or `py/brightline_ap/due_date.py`.
- **Secrets:** the API key in `.env` is committed to git. `.env` is never committed.
- **Tests:** a test is switched off with `.skip(`, `.only(`, `.todo(`, `xfail`, `pytest.mark.skip`, or a bare `return`.

## Risk tiers
- **Low:** `README.md`, `NOTES.md`, `ports/`, `changes/`, `exercises/`. No person is needed once every required check is green.
- **Medium:** `src/`, `py/brightline_ap/`, `scripts/`, and new tests. One person approves.
- **High:** due dates, the due list, money formatting, `data/`, `.github/`, `CODEOWNERS`, `REVIEW.md`, the check scripts, the test and type-check settings, `.env.example`, any change to an existing test, and any policy flag turned on. Two people approve, one of them a code owner.

## How GitHub enforces the tiers
- Every change to `main` needs one approval (a ruleset on `main`).
- High-tier paths also need the approval of a code owner (`.github/CODEOWNERS`).
- An approval from an AI reviewer never counts.

## How to review
- Report a count of findings first. If there are none, write "No issues found."
- Give at most three nits. Do not comment on formatting.
- Skip `ports/` (agent logs), `package-lock.json` and `py/uv.lock` (generated files).
- For every finding, give the file, the line, the severity, and the input that breaks it.
- Do not approve on an agent's say-so. A human approval is the only one that counts.
