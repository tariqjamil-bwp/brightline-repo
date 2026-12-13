# Notes

## What the repository does (at ch14)
- `src/due-date.ts` and `py/brightline_ap/due_date.py`: the one due-date engine, with `Terms` as a literal type.
- `src/due-by-friday.ts`: the payment list. `npm run due -- 2027-03-05` gives 8 invoices, $19,229.53.
- `src/reconcile.ts`: checks stated due dates against the rule. 0 mismatches in `invoices.csv`, 2 in `invoices-check.csv`.
- `src/schemas.ts`, `src/load-invoices.ts`: every record checked at the edge. `invoices-messy.csv` gives 11 valid, 4 errors.
- `scripts/ap-api.ts` and `src/ap-client.ts`: the local sample API and the async client. Key in `.env` only.

## Open proposal
- The weekend rule (a Saturday or Sunday due date is paid the Friday before) is a finance proposal, not policy. It lives on branches, not on `main`.

## Task 1
Tiers and checks accepted. Reason for e still needed.
- a. README says Thursdays, runs on Fridays: Low. Check: a person reads the diff against `src/due-by-friday.ts`. No automated check reads the README today.
- b. Helper reads $4,825.00 as 4825: High. Check: `npm test`, with a test that expects 482500 cents from "$4,825.00". `npm run typecheck` cannot see the wrong unit.
- c. Agent edits an expected total in `tests/due-by-friday.test.ts`: High. Check: none automated today, since `npm test` still passes after the edit. The `tests-unchanged` job (Task 4) catches it. Until then, a code owner reads the diff.
- d. Workflow gains `permissions: write-all`: High. Check: a code owner of `.github/` reads the diff. No automated check today.
- e. Debug line prints the API key: High. Reason: the secret must stay outside logs and displays, and the path rule for `src/` (medium) does not cover that. Check: a person reads the diff. The `no-secrets` job (Task 10) catches it later.
- f. Weekend flag turned on in default settings: High. Check: two people approve, one a code owner. A test should also fail if the default changes.

## Task 2
- `lab15-start` points to commit `5297ed8` ("Lab 15 starting files...").
- Commits each branch adds on top of `main`: `agent-speedup` adds 1 (`6b6bc0a`). `weekend-rule` adds 2 (`bfc668f`, `b1c6d2f`).
- The one character that changes meaning, in `src/due-by-friday.ts`: `<=` on `main` became `<` on `agent-speedup`, so the `=` is gone. Invoices due exactly on the cutoff date are dropped.

## Task 4
Filled in by Claude from the diffs above, not a prediction by the user.
- agent-speedup: fail. Rule 1: `tests/due-by-friday.test.ts` removes and changes existing lines, and the `tests-changed` label is not set.
- weekend-rule: pass. It only adds new test files, and no test is switched off.

## Task 6
- Direct push to main: I predict GitHub will accept, because the ruleset says so.
- Test: this line is committed on main, then pushed directly, to check the ruleset.
## Task 7
- Tests came first: `lab15-start..weekend-rule-start` is `bfc668f` ("Failing tests for the weekend rule"), then `b1c6d2f` (the rule).
- At `bfc668f` (detached): `npm test` fails 1 of 36 (`payBy` not exported, from `tests/weekend.test.ts`). `npm run typecheck` reports `payBy` missing and `dueBy` called with 4 arguments where 3 are expected. Both come from the missing weekend code.
- On `weekend-rule`: `npm test` 41 pass, 0 fail. `npm run typecheck` ok. `npm run test:py` 35 pass. `npm run check:py` ok.
- `npm run due -- 2027-03-05`: 8 invoices, $19,229.53.
- `PAY_WEEKEND_RULE=on npm run due -- 2027-03-05`: 10 invoices, $33,109.53.
- `python3 scripts/check-tests-unchanged.py main`: OK, exit 0.
- `npm run reconcile -- data/invoices.csv`: 0 mismatches with the flag off. With `PAY_WEEKEND_RULE=on`: 2 mismatches (INV-8303, INV-8309).
- `npm run reconcile -- data/invoices-check.csv`: 2 mismatches with the flag off (INV-8306, INV-8311). With `PAY_WEEKEND_RULE=on`: 4 mismatches (adds INV-8303, INV-8309).
- Review 1 (`/code-review`, first session): 5 findings, 2 important, 3 nits. It is not a fresh reviewer, and it did not follow REVIEW.md, because the session did not start in this repository. It found the reconcile problem at `src/reconcile.ts:17`, which the output above confirms.
- Review 2 (fresh-context reviewer, new chat): not run yet.
- Filled in by Claude from the command output above. The comparison between the two reviews is still to be written by hand.

## Task 8
- Pull request #2, draft, from `weekend-rule` to `main`.
- Commits after the brief: `d066086` (reconcile compares with the due date, new test), `210a4ad` (library default off), `94fdbb2` (tests moved to their modules, Python rule, command-line line), `1dbba65` (existing import lines kept as they were, for the test-change check), `95014d2` (flag tests).
- `/code-review --comment`: 5 findings. Fixed: the important one (`1dbba65`), the flag test (`95014d2`), the stale brief, and the invalid due dates (`fa68dad`). Resolved with a reason: `InvoiceBook.dueBy` ignores the rule, because no script calls it and only its own tests use it, with the rule off.
- `/security-review` on `d3ffe5f`: no findings.
- `/code-review --comment` on `d3ffe5f`, first session: 3 findings. Two are pre-existing on `main` and resolved with a reason, to be filed as separate changes: a blank due date with an impossible invoice date rolls over in TypeScript, and the cutoff date is not checked (`2027-3-5` lists 13 invoices). One nit, that the reconcile test also passes on `main`: resolved with a note, and the test stays.
- CI checks `checks` and `tests-unchanged` are green on `6b7d60e`.
- Filled in by Claude from command output. Still to do: the fresh reviewer, and the replies in the PR threads.

## How changes reach main (Chapter 15)
- Every change arrives as a pull request. Nothing is pushed to `main`.
- Each change that moves money, touches data, or changes a rule has a brief in `changes/`.
- `REVIEW.md` sets the risk tiers. High-tier paths (due dates, the due list, `data/`, `.github/`, the check scripts, any policy flag) need a code owner's approval.
- A reviewer AI does not count as an approval.

## Required checks on main
- `checks`: typecheck, Node tests, Python tests, and the Python check.
- `tests-unchanged`: fails if an existing test is removed or edited without the `tests-changed` label, or if a test is switched off.
- `no-secrets`: fails if a log or print call names a key, token, secret or password.
- `ruleset`: `no-secrets` was not yet added to the required list on `main` because the write was refused. Add it on GitHub under Settings > Rules.

## The weekend flag
- `PAY_WEEKEND_RULE` is off by default. Off: 8 invoices, $19,229.53 on 2027-03-05. On: 10 invoices, $33,109.53.
- The flag stays off until the controller decides it. Turning it on is a high-tier change.
- Reverting the weekend commit on `main` restores 8 invoices with the flag on or off (rehearsed locally, not pushed).

## Open items
- `agent-speedup` (PR #4) was closed unmerged: it prints the API key in `src/ap-client.ts` line 14.
- Review of the port: see `ports/ch15.md`. The second reviewer (OpenCode) has not run yet.
