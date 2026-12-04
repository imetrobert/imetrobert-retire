# History and decisions (for free Claude)

Read this only to learn WHY something is the way it is, or before reversing a decision. The current rules and recipes are in `CLAUDE.md` and `docs/common-edits.md`; always open the real file before editing. Condensed on 2026-12-01 from Robert's working notes. This repo is public, so no personal, financial or account details are kept here. When a significant change is made, add one dated line at the end.

## What this is
One of three login-gated retirement planners, each one static index.html with no build and no network calls in index.html: Quebec EN/FR (repo aiwithrobert-retireqc, retireqc.aiwithrobert.com, access retire-qc; French address retraiteqc.aiwithrobert.com is a redirect-only repo), Ontario English only (aiwithrobert-retireon, retireon.aiwithrobert.com, retire-on), and the personal one (imetrobert-retire, retire.imetrobert.com, retire-personal, owner only). Always say which planner is meant.

## Rules and why
- Public repos: never put a real person's figures, names or defaults in any file; saved plans exist only encrypted in the browser (account.js, AES-256-GCM, user passphrase). Only account.js may use the network.
- Do not rename element ids or localStorage keys (qcrp_, onrp_, csl_). account.js must stay identical in all three; statements.js identical in Quebec and personal (Ontario has its own). scripts/check_drift.py (Quebec Checks) fails on drift.
- Tax numbers: Quebec/Ontario and federal 2026 in getDefaultTaxRules(); never invent a rate, set verifiedDate, and update scripts/test_tax.py's "2026 PARAMETERS" block too (January checklist in recipe 1).
- Quebec: every English string changed needs a French entry (EXACT or P.push); run scripts/audit_french.py.
- One name for the normal spending target: "Everyday spending"; special costs are Life events. Never reintroduce "living costs".
- Guides (Quebec EN+FR, Ontario EN) are built from docs/guide/*.md; edit the .md, never the PDF. Run "Build guide" by hand after "Guide screenshots".

## Features added (details in docs/common-edits.md recipes)
Household mode with pension splitting and spousal rollover; yearly "Do this" cards; expense list; other income (recipe 15); compare and stress-test tools (16); Monte Carlo "This run" box and "Judge the plan by" toggle (17); sale of the family home (18); wording rule (19); redesigned Save/Load scenario with optional encrypted cloud copy; statement readers (government PDFs read on the device, tested only on fake PDFs; real-statement testing is still open).

## Decisions and open items
QA 2026-11-17 and audit 2026-11-22 found no calculation errors. Assumptions left open: spouse DB indexation 100%, LIF opens at 55, the August 2026 full-unlocking proposal not assumed. Not modelled: employer-pension survivor benefits (QPP survivor pension added 2026-12-02). Optional later: T4A(P)/RL-2 readers, bring-your-own AI key. Quebec index.html is about 700 KB: never read it whole.

## 2026-12-02: benefits, costs and yearly upkeep
Added on all three planners (feature-notes 20 to 25): yearly tax-rules draft workflow with Gemini (needs repo secret GEMINI_API_KEY) and a stale-rules banner; GIS in the simulation; results cards for key dates (.ics), guaranteed vs savings income, Ask an AI summary and estate; QPP survivor pension in household mode; health and care card (RAMQ drug plan, home-support credit); partial OAS from years in Canada. The CPP/QPP statement readers already existed; an OAS letter reader was not built (the years-in-Canada field covers partial OAS).
- 2026-12-02 (later): one-tap "Use the newest official rules" button on the Tax & benefit rules page (feature-notes 26), active Dec 12 to Mar 31 and only when the built-in rules are newer than rules saved on the device. No live fetch: the page makes no network calls; the built-in rules update when the yearly Tax rules draft PR is merged. Gemini key confirmed working by a one-time test run.

## 2026-12-02: change-file robot
- Fixes from free Claude now arrive as change files pasted into changes/ (guide: docs/CHANGE-FILES.md in aiwithrobert-root). .github/workflows/apply-changes.yml calls the shared robot, which runs this repo's checks and restarts its build/deploy workflows. Robert never hand-edits code on the iPhone.

## 2026-12-02: audit fix, tax on registered withdrawals
- Audit found that retirees whose money was mostly in RRSP/LIF showed a permanent shortfall (and a depletion age) with money still left, because the tax on the RRSP draw was never withdrawn. Fixed with the "Registered gap-fill" block in `runSimulation`; regression test `scripts/test_registered_only.py`. Remaining known items from the audit: LIF minimum in the unlock year, one-year-conservative Ontario LIF maximum (Ontario/personal), QPP deferral beyond 70 (Quebec/personal).

## 2026-12-02: balance dates and forecast vs actual
- Robert asked for saved plans to record when each savings balance was last updated, recommend a yearly refresh, and compare actual balances with what the plan forecast so the forecast can be adjusted, with the ETF-tracker import refreshing the dates and feeding the comparison. Built as one block in `index.html` (recipe 20): date under each balance, stale flag over 365 days, forecast stored on every plan run, check-ins logged when a balance is updated, panel in Step 2 and on the results page. Not changed: the withdrawal strategy itself (it does not react to last year's return; spending is a fixed target). Household mode is not covered yet.

## 2026-12-02: lower spending after a losing year
- Robert asked for an option in the spending target: 'lower spending after a losing year' with a percentage cut, and, when an expense list is in use, a flag until the expenses match the reduced target. Built as recipe 21: checkbox and percent under the Step 2 spending field, cut applied by `runSimulation` in the year after a negative return (never year one, Life events untouched), per-expense 'Lean' amounts in the expense list with an amber flag until the lean total fits, a results note and a 'Lean year' line on the year cards. Decision: the cut lasts only the year after a loss (no permanent ratchet). Household mode is not covered. Before this, the engine had no spending reaction to markets: each year's return only changed the balances, and so the withdrawal split.
- Same day, his follow-up: each Life event (one-time and recurring) has an optional 'Skip it if that year is a lean year' box, which only applies while 'Lower spending after a losing year' is on. A skipped event is dropped in the lean year, the money it frees counts toward the spending cut first (so everyday spending is lowered only by what is still missing), and the results page lists it as money not spent.
- 2026-12-03, his follow-up: the Balance check-up box is collapsed in Step 2 with a green tick and the next refresh date while balances are up to date, opens in red when a refresh is due, and appears on the results page only when a refresh is due.
- 2026-12-03, his request: a clear '← Back' button in the header on every screen (recipe 22, screen history wraps showStep; closes the menu first) and a Save scenario button at the top of the results page as well as the bottom.
- 2026-12-03, his request: every results card folds (tap the title), the retirement calendar starts closed, and the results page has no inputs: the care-cost input moved to an optional Step 2 card (careCostAnnual) and the credit is now worked out automatically (recipe 23).
- 2026-12-03: new .github/workflows/red-log.yml: when any workflow here fails, the shared robot in aiwithrobert-root writes its error lines to docs/LAST-RED-RUN.md (free Claude reads that instead of Robert copying logs). Change files may use REPLACE ALL IN (same text in many files). The robot now runs check_planner.py and every scripts/test_*.py (with Playwright) before keeping a change; the wording recipe uses REPLACE ALL IN.
- 2026-12-03: recipe "A number in the results looks wrong (calculation bug)" added.
- 2026-12-04: test_one_tap.py clicks the button directly (a pointer click could miss while the page moved, making the change-file robot refuse good changes now and then).
- 2026-12-04: QPP can now start at any age from 60 to 72 (Retraite Québec rule since 2024: +0.7%/month after 65, 58.8% at 72, no further increase after 72). Changed: pensionAmt cap, the two QPP start-age inputs (max 72), the Auto optimizer search (QPP 60-72), labels and French. CPP in the Ontario planner stays 60-70. New test scripts/test_qpp_age.py (Checks and the change-file robot).
