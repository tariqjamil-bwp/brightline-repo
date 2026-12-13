# Change brief: weekend rule

Drafted by Claude from the command output in NOTES.md (Task 7). Commit checked: `be099c0` on `weekend-rule`, local, not pushed.

## Intent
- **Outcome:** an invoice due on a Saturday or Sunday is paid on the Friday before. Behind the flag `PAY_WEEKEND_RULE`, off by default.
- **Out of scope:** turning the flag on in any default setting. The Python due list (`py/brightline_ap/due_by_friday.py`) does not apply the rule yet.
- **Acceptance:** the flag off changes nothing. The flag on gives the Friday pay date in the due list. Reconcile reports 0 mismatches on `data/invoices.csv` with the flag on.
- **Open decisions:** who decides whether the rule becomes policy. Per NOTES.md, it is a finance proposal, not policy.

## Investigation
- Tests came first: `bfc668f` added failing tests, then `b1c6d2f` added the rule.
- Confirmed: reconcile compares the stated due date with the pay date when the flag is on. That is the bug listed below.
- Touches: `src/due-date.ts`, `src/due-by-friday.ts`, `src/reconcile.ts`, `py/brightline_ap/due_date.py`, and tests in `tests/` and `py/tests/`. Six files, 77 insertions, 6 deletions (`git diff --stat main...weekend-rule`).

## Evidence
| Claim | Expected from | Command | Result |
| --- | --- | --- | --- |
| Tests fail before the rule | Tests written first | `npm test` at `bfc668f` (detached) | 1 of 36 fails (`payBy` not exported) |
| Types fail before the rule | Same | `npm run typecheck` at `bfc668f` | `payBy` missing; `dueBy` called with 4 arguments, 3 expected |
| TypeScript tests pass | Same | `npm test` on `weekend-rule` | 41 pass, 0 fail |
| Python tests pass | Same | `npm run test:py` | 35 pass |
| Types and lint pass | Same | `npm run typecheck`, `npm run check:py` | ok |
| Flag off: 8 invoices | NOTES.md, Task 7 | `npm run due -- 2027-03-05` | 8 invoices, $19,229.53 |
| Flag on: 10 invoices | Same | `PAY_WEEKEND_RULE=on npm run due -- 2027-03-05` | 10 invoices, $33,109.53 |
| Reconcile, flag off | Same | `npm run reconcile -- data/invoices.csv` | 0 mismatches |
| Reconcile, flag on | Same | `PAY_WEEKEND_RULE=on npm run reconcile -- data/invoices.csv` | 2 mismatches (INV-8303, INV-8309). **Wrong.** |
| Test-change rule | Same | `python3 scripts/check-tests-unchanged.py main` | OK, exit 0 |

## Review
- **Review 1, `/code-review` in the first session:** 5 findings, 2 important, 3 nits. Not a fresh reviewer, and it did not follow REVIEW.md (the session did not start in this repository).
  - Important: reconcile flags correct invoices with the flag on (`src/reconcile.ts:17`). Confirmed by the command above.
  - Important: existing tests read `PAY_WEEKEND_RULE` from the environment (`src/due-by-friday.ts:17`). Not yet confirmed by a command.
  - Nits: test file naming against AGENTS.md; Python weekend rule not wired into the Python due list; the CLI does not say the weekend rule changed the total.
- **Review 2, fresh-context reviewer:** not run yet.
- **Not tested:** the reviewer's claim that `npm test` fails 3 of 41 with the flag set in the shell.
- **Still uncertain:** whether reconcile should compare with the stated contractual date. Task 8 covers the fix.

## Delivery
- Merging does not change any due date while the flag is off.
- It does change `src/reconcile.ts` behavior with the flag on, which is wrong until Task 8 fixes it.
- Who accepts it: a code owner, because `src/due-date.ts`, `src/due-by-friday.ts` and `tests/` are High tier in CODEOWNERS.
- To undo: `git revert` the merge commit. Do not force-push.
