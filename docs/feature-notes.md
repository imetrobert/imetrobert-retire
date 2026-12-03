# Feature notes (moved out of CLAUDE.md to keep it short)

Detail on each optional feature of this planner: what it does, where it sits in `index.html`, its test. CLAUDE.md links here; open only the bullet you need (`grep -n` the feature name).

- `index.html` = the planner (forms, tax, results). Almost every minor feature goes here.
- `account.js` = sign-in gate, "Welcome <email>" banner, the rows it adds to the planner menu `#toolMenu` (Logged in as, Documentation, Sign out), encrypted cloud copies. Saving is local first: results page has one "Save scenario" button, the menu has one "Load scenario" row, and the cloud copy is an optional checkbox on the Load scenario page (recipe "Save and load (3 principles)" in `docs/common-edits.md`; `account.js` must stay identical in all three planners). Touch it only for those.
  Its documentation link is `CFG.docs` (blank for now = link hidden; set it if a guide is added). App id `retire-personal`; the Quebec and Ontario planners have their own copies.
- `statements.js` (+ `vendor/pdfjs/`) = reads a government statement PDF on the device and fills QPP fields after Preview/Apply (recipe 11 in docs/common-edits.md). No network calls. Test: `python3 scripts/test_statements.py`. Only FAKE sample PDFs in `tests/fixtures/` (this repo is public; never a real statement).
- Household mode: spouse fills in their own full form, results merge (common-edits recipe on household mode). Test: `python3 scripts/test_household.py`.
- Pension income splitting (household mode, on by default): `hhSplitPensions` moves up to 50% of the higher earner's eligible pension income each year via `p.hhTaxAdj`; recipe in `docs/common-edits.md` (recipe 14).
- Spousal rollover (household mode, on by default): `hhRollover` passes the first-dying spouse's savings to the survivor tax-free (`p.hhSurv`, `p.hhRollover`); recipe 14 in `docs/common-edits.md`.
- Expense list: optional list on Step 2 that fills and locks the spending fields (common-edits recipe on the expense list). Test: `python3 scripts/test_expenses.py`.
- Other income in retirement (optional): a Step 1 Yes/No question shows a Step 2 card with one yearly amount or a year-by-year list built from the ages (recipe 15 in `docs/common-edits.md`). It is taxable income in `runSimulation` (`otherIncY`, row field `otherInc`), per person. Test: `python3 scripts/test_other_income.py` (and the "other income" part of `scripts/test_tax.py`).
- Compare and stress-test tools, one-page summary, text size, life-event presets: one block in `index.html` (`grep -n "COMPARE AND STRESS-TEST TOOLS" index.html`), recipe 16 in `docs/common-edits.md`. They call `runSimulation` with changed copies of the plan and never change a calculation. Test: `python3 scripts/test_planning_tools.py`.
- Monte Carlo run summary and re-run button: at the top of Step 4, `#mcRunBanner` is built by `mcRunBannerHtml` (grep it) from the headline run's yearly returns (`run.yearReturns`) and ranks that run among the 300 trials; `mcRerun()` bumps `mcSeedShift` and recalculates (Show my plan resets it). Display only; no calculation changes. Test: `python3 scripts/test_mc_run.py`. The results page also has a "Judge the plan by" toggle (This run / All markets, `mcJudge`, `mcSetJudge`) that makes the on-track badge follow the 300-run success rate (90%+ on track, 70-89% some risk, under 70% needs a change); default is This run. Recipe 17 in `docs/common-edits.md`.
- Sale of the family home (optional): Step 1 question `homeSaleDecl` (No / smaller home / rent) shows the Step 2 card `homeSaleCard`. The sale is tax-free (principal residence); `runSimulation` adds the net money (price - selling costs - mortgage - smaller home and buying costs) to the TFSA up to its room, the rest to non-registered (or all non-registered), and changes yearly spending from the sale year (`hsNetProceeds`, `hsCostDelta`, block `// ---- Optional sale of the family home`). Per person: in couple mode answer on one form only. Test: `python3 scripts/test_home_sale.py`. Recipe 18 in `docs/common-edits.md`.
- Tax check: `python3 scripts/test_tax.py` compares the tax engine and yearly plan with an independent calculation (own copy of the 2026 numbers at the top of the script). Update that copy whenever the tax numbers change (common-edits recipe on the tax check).
- Test the gate: `python3 scripts/test_account.py` (stubbed server, needs `pip install playwright`). CI runs it.
- Saved plans table: `migration/planner_profiles.sql` (run once via the Supabase AI prompt in the README).

## 20. Yearly tax-rules draft (January and December)
Workflow "Tax rules draft" (`tax-rules-draft.yml`, `scripts/draft_tax_rules.py`) asks Gemini, with Google Search, for next year's figures, checks them (rates 0 to 1, dollar amounts within -10%/+20%, same number of brackets), patches `getDefaultTaxRules()` and `scripts/test_tax.py`, runs the tax test and opens a PR with `tax-rules-draft.md` listing sources. Needs the repo secret `GEMINI_API_KEY`. Always compare the PR against the official tables before merging. A banner (`rulesStaleCheck`) asks the user to update the rules from January 15 when the rules year is behind.

## 21. Guaranteed Income Supplement 
`gisAnnual()` in `runSimulation`: based on last year's income without OAS, single or both-OAS couple only (skipped in household mode). Tax-free, so it is added to cash and not to taxable income. Figures in the tax rules (`gisSingleMaxMonthly`, `gisCoupleMaxMonthly`, top-up cut-offs). Test `scripts/test_gis.py`.

## 22. Results cards: calendar, income split, Ask an AI, estate
`retCalendarHtml` (key dates, .ics download), `incomeMixHtml` (paid for life vs savings vs other), `askAiHtml` (rounded anonymous summary to paste into any chatbot; nothing is sent), `estateCardHtml` (tax at death and what is left). Test `scripts/test_results_extras.py`, `scripts/test_calendar.py`.

## 23. Survivor pension in household mode
On the first death `hhRollover` adds the QPP survivor pension: 60% of the deceased's pension, capped by the survivor maximum and the combined maximum (`govSurvivorMaxMonthly`, `govCombinedMaxMonthly`). A before/after table shows the survivor's year. Test `scripts/test_household.py`.

## 24. Health and care card (display only)
`careCardHtml` / `careCredit` with figures in `CARE`: RAMQ drug premium maximum and pharmacy maximum (July 2026), home-support credit rate 39%, $19,500 of costs ($39,000 couple), reduced 3% of family income over $71,010 (Revenu Québec line 458). A calculator estimates the home-care credit from 70 using the plan's income at 70. It does not change the plan's spending. Test `scripts/test_care.py`.

## 25. OAS from years in Canada
Optional field `oasYearsCanada` under OAS: `oasPartial()` = `OAS_FULL_MONTHLY` x years/40 (40+ = full, under 10 = none) and fills `oasMonthlyAmt`. Test `scripts/test_oas_years.py`.

## 26. One-tap rules update (Tax & benefit rules page)
Box `#oneTapRules` (`oneTapRulesRender`, `oneTapRulesState`, `oneTapRulesApply`) above the copy-and-paste box. Active from Dec 12 to Mar 31 (`rulesUpdateWindow`) and only when the built-in rules (`getDefaultTaxRules().verifiedDate`) are newer than rules saved on the device; tapping removes the saved rules (`resetTaxRulesToDefault`). The built-in rules become new when the yearly Tax rules draft PR (feature 20) is merged. No network call. Test `scripts/test_one_tap.py`.
- Registered gap-fill (audit 2026-12-02): when the non-registered account and TFSA cannot cover the after-tax spending gap, `runSimulation` draws more from the RRSP/RLIF/LIF (block "Registered gap-fill", uses `topUpFromRegistered`) so registered-heavy retirees no longer get a false "Deficit warning". Test: `python3 scripts/test_registered_only.py` (fails without the block).
