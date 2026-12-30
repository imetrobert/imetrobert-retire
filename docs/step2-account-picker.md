# Step 2 accounts: picker, one card per account type, optional choices (live since v44)

Written 2026-12-30 by Instinct, for whoever builds next (free Claude or Instinct). This describes what is live in Step 2
after v44, v45, v52 and v53, and what is still open. A change still reaches main only as ONE change file he approves.

## Robert's requirements (his words, 2026-12-30)
1. Step 2 must start with the account types he has today, all of them listed. He ticks the ones he holds; a type he does
   not tick is not shown at all, not greyed and not left as an empty card.
2. Each ticked type gets ONE section holding what he has today, what he adds each year until retirement, and its own
   optional choices. Collapsed, that section still reads both numbers ("$250,000 · +$5,000/yr").
3. The shared "Guardrails" box is gone. Every optional choice belongs to the account it affects, inside that account's
   section, marked Optional and closed by default. The two choices that belong to no single account (where extra cash
   comes from, extra withdrawals to lower the tax at death) sit in ONE small optional "whole plan" panel.
4. Every listed type is a selectable checkbox with its own card, including the ones modelled on a stated assumption.
   FHSA is modelled too (see below), so every type on his list now has a box that works.
5. RESP is not listed at all: it is the children's school money, not retirement money.
6. LIRA and LIF are separate boxes and cards, and so are RRSP and RRIF, and RLIF is on its own. A LIRA is parked and cannot
   be drawn; a LIF pays a yearly minimum and maximum. The planner still tells him when to convert one into the other.
7. A DPSP gets its own box and card, like every other type. A group RRSP is not a separate type: it is an RRSP, so it is entered in
   the RRSP card, and the picker says so.
8. Nothing goes live without his "approved" on a before/after, and every change arrives as ONE change file.

## Account list to show in the picker (Quebec), with modelling status
Fully modelled today: RRSP; TFSA; RRIF (already held, with its opening year); LIRA (federal or Quebec); non-registered
savings (capital gains % or tracked, plus interest and dividends); FTQ; the employer DC pension (with the labelled
assumptions already in its card); QPP and OAS.
No per-account "Not applicable": removed at Robert's request (2026-12-30). Two switches for one thing could disagree, so the
picker is now the only way to remove an account. Unticking keeps the typed number aside (not counted, saved as 0, the same
empty state as before) and re-ticking brings it back; a plan saved before v44 has no accountsOwned, so an account marked
"Not applicable" then shows ticked at $0 until it is unticked and saved once. Neither form stops the action plan from
suggesting a contribution to that type; a refused-types list would be a separate feature and was not asked for.
Fondaction: modelled, counted with the FTQ money (both are labour-sponsored funds, taxed as income on withdrawal and not
locked in, so the plan carries the two in one pool and the card keeps its own balance and yearly addition). Its box starts
unticked because it is a rare type. The 15% Quebec and 15% federal credits on new shares are not modelled.
DPSP: modelled, counted with the FTQ and Fondaction money (payments are taxed as income and it stops growing when he leaves
that employer). Assumption labelled on the card: treated as not locked in, the usual Quebec rule; a statement that says
locked-in belongs in the LIRA card. Its box starts unticked.
VRSP: modelled with its two accounts, as Retraite Québec describes them. The locked-in part (employer money and transferred
locked-in money, withdrawable only on death, disability, two years out of Canada or a balance of 20% of the MPE or less) is
counted with the LIRA; the not locked-in part (the member's own contributions) is counted with the RRSP; the card shows both
and the yearly addition, which is the member's own contributions. Box starts unticked.
PRPP: modelled, counted with the LIRA (pension money, locked in under the federal rules). Member contributions are deductible
like RRSP contributions, employer contributions are not income, payments are taxed as income. Assumption labelled on the
card: locked in; a statement showing a part that is not locked in belongs in the RRSP card. Box starts unticked.
DB pension and annuity: listed with their own boxes and cards, but as pointers, not new inputs. A DB pension is modelled as
pension income with an indexing percentage (there is no balance to hold), and the card opens that setting; an annuity is
taken as other income, and the card says where to enter it. Neither prices or buys anything, and both say so. Boxes start
unticked.
LIF already in payment: modelled, and it was modelled before this pass; what was missing was the card telling him so. The LIF
card holds the balance and the opening year of a LIF he already holds, with its own yearly minimum on its own January 1
balance (none in its opening year) and, for a federal LIF, the OSFI maximum. Its collapsed line now reads that balance, the
opening year and "minimum each year", and says "opening year missing" when the year is blank, because the minimum cannot be
worked out without it. With nothing entered it reads "No LIF declared".
CRCD: modelled, counted with non-registered savings, because the shares are not registered money and the gain on sale is a
capital gain. The Quebec credit for buying them is not modelled (25% of the cost, up to $1,250 for the 2026 issue,
transferable to a spouse, not refundable, not carried forward; $5,000 an issue year and $45,000 lifetime caps). Source:
Desjardins, Souscrire aux actions de CRCD. Box starts unticked.
Modelled on a stated assumption: RLIF (limits treated like a LIF's, plus OSFI's one-time 50% unlock rules); DB pension
(a flat pension with an indexing percentage, no early-retirement bridge); annuity (the income is entered, the planner does not price one); LIF (opens from the LIRA at the age chosen).
FHSA: modelled, counted with the RRSP. Contributions are deductible federally and in Quebec (Revenu Québec line 215 takes
the same amount), growth is tax-free, and a qualifying first-home withdrawal is tax-free. Limits on the card: $8,000 a year,
$40,000 lifetime, used within 15 years or by the end of the year he turns 71. What the planner assumes, and the card says:
no working-year deduction is modelled for any account, so the deduction adds nothing here; the money is counted with the RRSP
because by retirement the 15-year window has closed and a transfer into the RRSP is the usual outcome; and a first-home
withdrawal is not modelled, so the money is not spent on a house.
Left out on purpose: RESP (education money), RDSP (disability-specific), spousal RRSP as its own type (attribution not
modelled), locked-in RRSP as its own type (it is a LIRA), and a group RRSP as its own type (it is an RRSP, entered in the RRSP card).
GIS is not left out: the planner models it (`gisAnnual`, the GIS column on the year cards, the low-income reminder) and
`scripts/test_gis.py` checks it against canada.ca's cut-offs.

### FHSA correction (important)
Revenu Québec line 215 lets an FHSA contribution be deducted in Quebec: the provincial deduction equals the amount deducted
on the federal return (line 20805). An earlier draft of this work said Quebec gives no provincial deduction. That was
wrong and must not reappear. FHSA rules to model: deductible federally and in Quebec; growth and qualifying first-home
withdrawals tax-free; $8,000 a year to a $40,000 lifetime cap; must be used within 15 years or moved into an RRSP; treated
as its own account, not as a TFSA.

## Build state (2026-12-30, end of day)
- Live: the picker with 17 account types (`pick*` boxes), one card per ticked type holding today's balance and the yearly
  addition, per-account optional choices, the collapsed line reading both numbers, the moves card after the last account
  card, and no RESP. The old shared "Guardrails" box is now the one "Whole-plan choices" panel (element id `guardrails`,
  `guardCount` in its summary). v52 gave every type on his list its own box and card; v53 put the five optional choices
  that change a number on `auto` first ("Let the planner decide").
- Done since the first draft: the shared Guardrails box became the one whole-plan panel, LIRA and LIF are separate boxes,
  RRSP and RRIF are separate boxes, RLIF has its own box, the FHSA row is live, and every extra type (VRSP, PRPP, DB
  pension, annuity, Fondaction, CRCD, DPSP) has its own box and card. Checked against the live page on 2026-12-30.
- What broke: step 2's markup is one long hand-written block of nested cards. Moving groups in and out of it with string
  patches twice broke the structure - once by closing the step early so four cards fell outside it, and once by leaving an
  account card nested inside another. Both times the page still "worked", which is exactly why the layout must be checked,
  not only the tests.
- The approach that worked for splitting cards: slice each top-level `.asset-row` as a BALANCED div block (walk `<div>` and
  `</div>` and cut at depth 0), and slice each optional panel as a balanced `<details>` block, then re-emit them in the new
  order. Balanced slicing cannot unbalance the page; ad-hoc find/replace can.

## What is still open
1. The account cards have no layout test. The structure broke twice during the rebuild (a step closed early, a card nested
   inside another) and both times the page still "worked". `scripts/check_planner.py` needs a nesting check on the
   accounts block: every top-level `.asset-row` and `<details>` balanced, no card inside another. It belongs there because
   a change file cannot add a workflow step.
2. The employer's name sits in the picker (`pickBell`), in card text, in `scripts/test_bell_illustration.py` and in the
   recipes in `docs/common-edits.md`. That is a privacy question, not a bug, and renaming an element id is against the
   rules, so it waits for Robert's decision.
3. Saved plans keep loading: the picker choice is saved as `accountsOwned`, and a plan saved before v44 opens with every
   balance type ticked.
4. Every pass: one change file, before/after screenshots with made-up figures, `scripts/check_planner.py` plus the full
   test suite green, and no personal figures, names or account numbers in this public repo.

## Sources checked
- Revenu Québec line 215 (FHSA deduction equals the federal amount): https://www.revenuquebec.ca/en/citizens/income-tax-return/completing-your-income-tax-return/line-by-line-help/201-to-260-net-income/line-215/
- Revenu Québec line 424 (tax credit for a labour-sponsored fund): https://www.revenuquebec.ca/en/citizens/income-tax-return/completing-your-income-tax-return/line-by-line-help/400-to-447-income-tax-and-contributions/line-424/
- Revenu Québec, tax credits for Capital régional et coopératif Desjardins shares: https://www.revenuquebec.ca/en/citizens/tax-credits/tax-credits-for-the-acquisition-of-capital-regional-et-cooperatif-desjardins-shares/
- OSFI, unlocking from a pension plan or a locked-in retirement savings plan: https://www.osfi-bsif.gc.ca/en/supervision/pensions/administering-pension-plans/guidance-topic/unlocking-funds-pension-plan-or-locked-in-retirement-savings-plan
- CRA, deferred profit sharing plans: https://www.canada.ca/en/revenue-agency/services/tax/registered-plans-administrators/deferred-profit-sharing-plans/contributions.html
- 2026-12-30: end-to-end tandem test between free Claude and Instinct, documentation only, no code changed.
