# Change brief: weekend rule

Drafted by Claude from command output. Checked against `weekend-rule` at `95014d2`, pushed to GitHub as PR #2 (draft).

## Intent
- **Outcome:** an invoice due on a Saturday or Sunday is paid on the Friday before. Behind the flag `PAY_WEEKEND_RULE`, off by default.
- **Out of scope:** turning the flag on in any default setting. The weekend rule is a finance proposal, not policy, so it stays off until AP approves it.
- **Acceptance:** the flag off changes nothing. The flag on moves weekend invoices to the Friday in the due list, in both TypeScript and Python. Reconcile reports 0 mismatches on `data/invoices.csv` with the flag on.
- **Open decisions:** who decides whether the rule becomes policy.

## Investigation
- Tests came first: `bfc668f` added failing tests, then `b1c6d2f` added the rule.
- Reconcile compared the stated due date with the pay date when the flag was on. Fixed in `d066086`.
- The library read the flag from the environment by default, so the existing tests changed result when the variable was set in the shell. Fixed in `210a4ad`.
- Touches: `src/due-date.ts`, `src/due-by-friday.ts`, `src/reconcile.ts`, `py/brightline_ap/due_date.py`, `py/brightline_ap/due_by_friday.py`, and tests in `tests/` and `py/tests/`.

## Evidence
| Claim | Expected from | Command | Result at `95014d2` |
| --- | --- | --- | --- |
| Tests fail before the rule | Tests written first | `npm test` at `bfc668f` (detached) | 1 of 36 fails (`payBy` not exported). Recorded in NOTES.md |
| TypeScript tests pass | Same | `npm test` | 43 pass, 0 fail, with the flag unset and with `PAY_WEEKEND_RULE=on` |
| Python tests pass | Same | `npm run test:py` | 37 pass |
| Types and lint pass | Same | `npm run typecheck`, `npm run check:py` | ok |
| Flag off: 8 invoices | NOTES.md, Task 7 | `npm run due -- 2027-03-05` | 8 invoices, $19,229.53 |
| Flag on: 10 invoices | Same | `PAY_WEEKEND_RULE=on npm run due -- 2027-03-05` | `weekend rule: on`, then 10 invoices, $33,109.53 |
| Python gives the same lists | Same | `python -m brightline_ap.due_by_friday`, flag off and on | 8 / $19,229.53 and 10 / $33,109.53 |
| Reconcile, flag off | Same | `npm run reconcile -- data/invoices.csv` | 0 mismatches |
| Reconcile, flag on | Same | `PAY_WEEKEND_RULE=on npm run reconcile -- data/invoices.csv` | 0 mismatches. Before `d066086` it was 2 (INV-8303, INV-8309) |
| Test-change rule | Same | `python3 scripts/check-tests-unchanged.py origin/main` | OK, exit 0 |

## Review
- **Review 1, `/code-review` in the first session:** 5 findings, 2 important, 3 nits. Not a fresh reviewer, and it did not follow REVIEW.md. Findings and where each stands:
  - Important, reconcile flags correct invoices with the flag on (`src/reconcile.ts:17`). **Fixed** in `d066086`, test added.
  - Important, existing tests read the flag from the environment (`src/due-by-friday.ts:17`). **Fixed** in `210a4ad`. Checked with the flag set: 42 pass.
  - Nit, the new tests are in the wrong files. **Fixed** in `94fdbb2`: moved to `tests/due-date.test.ts` and `tests/due-by-friday.test.ts`, and the Python ones into `py/tests/`.
  - Nit, the Python due list ignores the rule. **Fixed** in `94fdbb2`. Python now reads `PAY_WEEKEND_RULE` too.
  - Nit, the command-line output does not say the rule changed the total. **Fixed** in `94fdbb2`: prints `weekend rule: on`.
- **Review 1b, `/code-review --comment` on the branch:** 5 findings, 1 important, 4 nits. Whether it posted them to PR #2 is not shown in its output.
  - Important, the CI test-change check fails because two existing import lines were edited. **Fixed** in `1dbba65`. Checked against `origin/main`: OK.
  - Nit, the flag switch has no test. **Fixed** in `95014d2`, for both languages.
  - Nit, the handover documents are stale. **Fixed** by this brief and the NOTES.md update.
  - Nit, invalid dates in the due list. **Fixed** in `fa68dad`: a stated date that is not a real calendar date stops the run and names the invoice, in both languages, with the rule off or on. Tests added in both.
  - Nit, `InvoiceBook.dueBy` ignores the rule. **Resolved with a reason:** no script calls `InvoiceBook`. Only its own tests use it, and those run with the rule off. Passing the option through is left for the task that first uses it. Code unchanged.
- **Review 1c, `/code-review --comment` on `d3ffe5f`, first session again:** 3 findings. Not the fresh reviewer.
  - Pre-existing, a blank due date with an impossible invoice date (2027-02-31) rolls over in TypeScript, while Python raises. The code is on `main`, in `src/due-by-friday.ts`. **Resolved with a reason:** not caused by this branch. It gets its own change.
  - Pre-existing, the cutoff date is not checked: `2027-3-5` lists 13 invoices, and `03/05/2027` lists none. Both languages, on `main`. **Resolved with a reason:** not caused by this branch. It is a payment-run risk, so it gets its own issue.
  - Nit, the reconcile test with the flag on also passes on `main`, because the `d066086` reconcile change nets to zero against `main`. **Resolved with a reason:** the test stays as a guard against a future change that reads the flag in reconcile. The PR diff has no reconcile change, by design.
- **Review 2, fresh-context reviewer:** not run yet.
- **Security review, `/security-review`:** run on `d3ffe5f`. No findings. It checked input handling, injection, secrets, and data exposure. The only new input is the environment variable, which is trusted.
- **Not run yet:** the fresh reviewer, in a new chat.

## Delivery
- Merging does not change any due date while the flag is off.
- It is high tier (CODEOWNERS): `src/due-date.ts`, `src/due-by-friday.ts` and `tests/` need a code owner's approval.
- To undo: `git revert -m 1` the merge commit. Do not force-push.
