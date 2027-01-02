# Recent changes (newest first)

One line per change, with the change file's name so the same fix can be found in `changes/` or in `docs/HISTORY.md`.
This page exists because `docs/HISTORY.md` is over 30 KB, past this repo's own "never fetch a file over 30 KB whole" rule:
read the recent list here, and open the history piece in `docs/chunks/INDEX.md` only when you need the reasoning behind
one of them. Keep this file under 20 KB; when it grows past that, drop the oldest entries (HISTORY keeps them all).

## 2027-01-02
- The Detailed table toggle shows the table again, and the LIF and RLIF moves card is gone (`table-toggle-and-lif-card-01`):
  the table opened folded inside its card, so the tap left a heading; one line under What to do each year now explains
  the plan tags instead of the card.
- The Bell transfer route is labelled as confirmed in writing, not assumed (`bell-route-confirmed-wording-01`): Bell's
  2025 DC document sets out both steps, and only the account-level processing, the spouse's consent and the dates stay
  labelled as assumptions.
- Every transfer line names the account it leaves and the account it lands in (`account-to-account-transfer-lines-01`),
  and the unlocking is shown once, in the order it has to happen.
- Step 1 asks for your date of birth instead of your age, and the retirement calendar uses it for exact dates
  (`birthdate-and-exact-calendar-dates-01`).

## 2026-12-30
- v53, "Let the planner decide" (`planner-decides-v53`): the five optional choices that change a number offer `auto` first
  and start on it (TFSA top-up, TFSA skip-loss years, OAS clawback guard, tax funding order, home sale destination), and
  the results card says which one the planner picked on the person's own numbers.
- v52, every account type in one pass (`step2-all-accounts-v52`): each type on his list has its own box and card, each
  saying how its money is counted.
- v45, Fondaction as its own card, and the per-account "Not applicable" box removed (`step2-fondaction-v45`).
- v44, Step 2 accounts rebuilt (`step2-accounts-v44-rebuild`): a picker of account types, one card per type, per-account
  optional choices.
- Notes only, no code: `docs/step2-account-picker.md` added, the working note for the Step 2 accounts work.
- v43, LIF and RLIF moves in order (`lif-rlif-moves-v43`): the locked-in money steps, each tagged with what is confirmed.
- v42, tax by type of payment (`tax-by-payment-type-v42`): the plan's income tax split across QPP/CPP, OAS, pension,
  RRSP and RRIF withdrawals, and other income.
- v41, household recommendations (`household-recommendations-v41`): the household view opens with "What to do, in order".
- v40, the full year-by-year action plan (`year-action-plan-v40`): every year card carries the whole plan for that year,
  each line tagged Government, Money, Tax or Watch.
- Three fixes from the December 30 planner audit, plus `scripts/test_year_actions.py`: every year card opens with a plain
  ordered list ("This year, in order").
- Two planner tests added, test code only (including `scripts/test_planner_edges.py`).
- `CLAUDE.md` now says `docs/HISTORY.md` is over 30 KB and must be read through `docs/chunks/INDEX.md`, never whole.

## 2026-12-29
- Step 2's Guardrails panel now also holds "Lower spending after a losing year" and the nine Smart withdrawal fields, under
  their own heading.
- Step 2 decision fields that stay in the account cards (the pension eligible date, the LIF you hold and its cap, QPP and
  OAS start ages) settled in one pass.

## 2026-12-28
- Step 2 rebuilt around what is required (`step2-guardrails`): the required part is "What you have today", one balance per
  account type.
- Bell panel transfer amounts shown in today's dollars (`bell-transfer-today-dollars`).
- Every test in `scripts/` now runs in CI without editing a workflow file: `scripts/run_unlisted_tests.py`, called at the
  end of `scripts/test_statements.py`.
- v39-fix1, eleven defects in the RRIF recommendations fixed (`rrif-recommendations-v39-fix1`).

## 2026-12-26
- v39, the planner now recommends the RRSP-to-RRIF strategy instead of asking for it (`rrif-recommendations-v39`).

## 2026-12-25
- v38-fix4, profile-to-form handoff for the three route dates (`bell-assumptions-v38-fix4`).
- v38-fix3, the provisional route validates every entered date as a real calendar date (`bell-assumptions-v38-fix3`).
- v38-fix2, four defects in the Bell paths fixed (`bell-assumptions-v38-fix2`).

## 2026-12-24
- v38, the pension income assumptions, with a visible "Planning estimate" label (assumed, pending confirmation) beside the
  unchanged numbers (`bell-assumptions-v38`).
- v38-fix1, three defects in that estimate fixed (`bell-assumptions-v38-fix1`).

## 2026-12-22
- v37, the federal unlock as an exact account-to-account route (`account-routes-v37`).

## 2026-12-20
- v36, account moves (`account-moves-v36`): the case where money has to come out of the right account in the right order.

## 2026-12-19
- RRSP and RRIF shown as two separate accounts in the table, the year cards, the chart and the CSV, with their own
  withholding.

## 2026-12-18
- RRSP and RRIF became different accounts in the engine (feature-notes 29, recipe 24, `scripts/test_rrif_rrsp.py`).
