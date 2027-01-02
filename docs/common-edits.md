# Common edits - recipes (Personal Retirement Planner)

Edit only the block named; find it with `grep -n` or `docs/code-map.md`. Then run
`python3 scripts/check_planner.py` (or let the Checks workflow run). Commit to main; Pages redeploys.

## 1. Yearly tax update (every January)
1. `getDefaultTaxRules()`: federal and Quebec brackets, basic amounts, age and pension credits, and
   `verifiedDate`. Source: Canada Revenue Agency and the provincial tax authority tables for the new year.
2. `TFSA_ANNUAL_LIMIT` (the new year's limit).
3. Government pension defaults: the maximum QPP and OAS monthly amounts in the input defaults
   (`cppMonthlyAmt`, `oasMonthlyAmt` and the spouse versions). OAS maximum changes each quarter.
4. `APP_VERSION` and `<title>` say "2026 rules": update the year. 5. Run the check and one plan.
Users who customised rules on screen keep their own (`csl_tax_rules_v1`); that is expected.

### January checklist, key by key (names as in `getDefaultTaxRules()`; grep the name)
Usually change every year (take the new value from the official table, then set `verifiedDate`):
- Federal: `fedBpaFull`, `fedBpaReduced`, `fedBpaPhaseStart`, `fedBpaPhaseEnd`, `fedBrackets`, `fedAgeAmountMax`, `fedAgeAmountThreshold`, `fedPensionAmountMax` (the pension amount is a fixed 2000 by law, check only), `oasClawbackThreshold`.
- Quebec: `qcBpa`, `qcBrackets`, `qcAgeAmount`, `qcRetirementIncomeAmount`, `qcAloneAmount`, `qcSeniorReductionThreshold`; check `qcCreditRate`, `qcAbatementRate` and `qcSeniorReductionRate` against the law (`qcSeniorCredits()` holds the logic); `withholdingQcRate` is a flat rate: change only if the law changed.
- `fedLifReferenceRate` (federal LIF maximum), `inflationNearTermPath` (next year first, then the long-run rate), `TFSA_ANNUAL_LIMIT`, and the CPP/QPP and OAS maximum monthly defaults in the form.
Normally stay as they are (change only if the law or regulator changed them): `fedCreditRate`, `oasClawbackRate`, `rrifMinRates`, `rrifMinRate95Plus`, the withholding tiers and rates, `inflationLongRunRate`.

Check the yearly tax check script too: `scripts/test_tax.py` has its own copy of the numbers (block "2026 PARAMETERS"); change it to the same new values or the Actions run turns red. Also search the page text for "2026" and update the year. Never guess a number: if the official 2027 table is not published yet, wait and keep the old one.

## 2. Change wording of a label or note
Use ONE replace-everywhere block with the exact old text as it shows on screen (it also renames the matching entries in the tests):
```
@@@ REPLACE ALL IN: index.html, scripts/*.py
@@@ FIND
Show my plan
@@@ REPLACE
Show my retirement plan
@@@ END
```
English only: there is no French layer in this app.
Do not touch ids or `onrp_`/`qcrp_`/`csl_` keys. The robot runs every test before keeping the change; if it refuses, read `changes/failed/NAME.why.txt`.

## 3. Add a question (field) to the form
1. Add the `<input id="newField">` in the right `data-step` block (grep `data-step="2"`).
2. Money field: add its id to `MONEY_FIELDS` if it also appears in results rows.
3. Save/load: add it to `getProfileData()` and `populateForm()`.
4. Use it in `runSimulation()`. 5. If it is shown in results, add it to `yearCardsHtml()`.
6. Keep the invariant: money in = spending + tax + clawback + reinvested.

## 4. Change a hard-coded rule (e.g. RRIF minimum, 50% inclusion)
grep the constant (see CLAUDE.md "Hard-coded"), change it, and test a plan before and after.

## 5. Mobile layout or colours
CSS is one `<style>` block at the top (see `docs/code-map.md` for its line). Change the one class.
Test on a narrow phone width. The app is phone-first.

## 6. Disclaimers, independence notice, contact details
The app has NO visible disclaimer today (only the PDF guides carry an independence notice). Add one
before the address goes public: a short footer or a first-screen note saying results are estimates,
not tax, legal or investment advice, and the tool is independent of any government or employer.
Put it in the HTML near the end of `data-step="4"` and on step 1.

## 7. Add a new province (new repo)
Copy this repo, rename storage keys to a new prefix, then replace the provincial parts: the credits and
tax function (`calculateTax` and the helpers named in the AI MAP), `federalLifMaxPct` or the provincial
LIF table, withholding, and the labels. Check against an independent calculation (the Quebec app was
checked on 84 cases).

## 8. Something broke after an edit
Run `python3 scripts/check_planner.py`: it names a syntax error or duplicate id. Otherwise
`git log -p -3 -- index.html` and revert the last change.

## 9. Add a minor feature (a button, a line in the results, a new note)
1. Say what the user sees and where. Find the nearest similar thing in `docs/code-map.md` and copy its pattern.
2. Work only in `index.html`. New field: recipe 3 (it must be saved by `getProfileData` and loaded by `populateForm`
   so saved plans include it automatically). New result line: add it in `renderResultsUi`.
3. Do not call the network, add libraries, or rename ids/`csl_*` keys.
4. Run `python3 scripts/check_planner.py`, then press "Show my plan" and confirm money in = money out.
5. Quebec only: add the French text (recipe 2). Update `APP_VERSION`.

## 10. Change the sign-in screen, welcome banner or saved plans
Edit `account.js` only (texts are in `T`, English and French). Keep: encryption before upload, no secret keys,
no innerHTML. Run `python3 scripts/test_account.py`. `CFG.docs` is blank (no guide here); set it to show a documentation link.
The same change usually belongs in the other planner's `account.js` too.

## 11. Government statements (read a PDF and fill a field)
`statements.js` + `vendor/pdfjs/` (self-hosted pdf.js, loaded only when a PDF is picked). The page block is
`<details id="stmtShortcut">` in step 1. The file is read in the browser only: no network call, nothing saved
(`check_planner.py` fails if `statements.js` names a web address or calls fetch).
- Today it reads the Retraite Québec Statement of Participation, section A ("Estimate of the amount of your
  retirement pension (monthly)": two rows, "continue contributing" / "stopped today", amounts at age 60 and 65)
  and fills `qppMonthlyAmt` (or `spouseQppMonthlyAmt`) after a Preview and a tap on Apply. Layout source: the
  public example on retraitequebec.gouv.qc.ca ("Statement of Participation under the QPP").
- Also reads a public-sector pension statement (RREGOP and similar; `parsePublic()`): three yearly scenarios (earliest possible, earliest unreduced, at 65), fills `ownPensionAnnual` and `ownPensionStartAge` and sets `pensionType` to a DB option. Skipped automatically in planners without `#ownPensionAnnual`. Layout source: Retraite Québec's public example PDF; the amount positions there were not visible to me, so it is the least verified reader.
- If Retraite Québec changes wording: edit `START_RX`, `END_RX`, `KIND_CONT`, `KIND_STOP` at the top of the
  QPP block in `statements.js`. Unknown layouts still work through the "Pick the number yourself" list.
- New statement type (OAS, CPP, a tax slip): copy `parseQpp()` into `parseXxx()`, add its fixture to
  `scripts/make_fake_statements.py` (FAKE data only; this repo is public), add a case to
  `scripts/test_statements.py`, and add the French text to `TXT.fr`.
- Never commit a real statement. Test with `python3 scripts/make_fake_statements.py` then
  `python3 scripts/test_statements.py` (needs `pip install playwright reportlab`).
- Screenshots and scans are NOT read (no OCR yet); the message asks for the PDF.


## 12. The tax check (scripts/test_tax.py) went red
It compares the planner's tax engine and yearly plan with a SEPARATE calculation using its own copy of the official numbers
(the "2026 PARAMETERS" block at the top of the script). The Actions run prints lines starting FAIL.
- You just changed tax numbers (new year, or an edit in `getDefaultTaxRules`): update the PARAMETERS block to the same official figures. Two copies on purpose: if they disagree, one has a typo. Find which by checking the official table (canada.ca, Revenu Québec or Ontario), not by copying one into the other.
- You did not touch tax numbers: a code change broke a calculation. Revert it or fix it, then run `python3 scripts/test_tax.py`.
- The check does not block the site (Pages deploys on its own); it only alerts you.

## 13. The optional expense list (Step 2 spending)
Under the spending field a link opens "Your expenses": a list of name + amount + how often it is billed (each row is Monthly, Weekly or Yearly, default Monthly; "Set all rows to" changes every row, a row can then be overridden; "Show the total per" picks the unit that fills `spendFrequency`, which also accepts yearly). Items are `{name, amount, freq, pct}`; old saved items without `freq` inherit the saved `expenseFreq`. In household mode each row shows two linked % boxes (`hhExpPctInput`): editing one sets the other to 100 minus it, blank = automatic split; only `pct` (the first person's share) is stored. The spouse's tab has a "Household expenses" link (`hhOpenSharedExp`) that opens the same shared list. Life events have the same two linked boxes (`eventNPct` / `eventNPctO`, `recurNPct` / `recurNPctO`, built by `hhEnsureEventPct`); in just-me mode with others only my % counts (`evMine`, used in `runSimulation`); in couple mode `hhRecommendEvents` / `hhOptimizeEvents` pick one % for all events of the open form by tax and depletion score. Conversion helpers: `expMult`/`freqMult` (52, 12, 1), `freqWord`, `freqShort`. "Use this list" fills `spendAmount` and `spendFrequency` with the total and greys both out; "Edit expense list" or "Stop using the list" are the only ways to change them. Code: the block that starts `// ---- Optional expense list` in `index.html` (`EXP`, `expSync`, `openExpenses`, `expCommit`, `expStop`). It is saved with the plan as `expenseOn`, `expenseFreq`, `expenseItems` (read in `populateForm` via `expLoad`, written in `getProfileData`). The plan itself still just reads `spendAmount` and `spendFrequency`, so nothing else changes.
- Wording: edit the strings inside `buildExpSheet()` and the three lines under `spendFrequencyNote` and add the French to the `Object.assign(EXACT, {...})` block right after `P.push(["· not adding"...` (and the two `Your expenses add up to` patterns).
- Test: `python3 scripts/test_expenses.py` (runs in Checks).
- Paste a list: the sheet has a "Paste a list" box (`expPasteRows`): one `name amount` line per expense, `$`/`CA$`/commas allowed, zero or nameless lines skipped. Personal planner only. Never commit real figures; paste them in the app and save with My plans.
- Share of expenses when you live with others but plan just for yourself (calcMode single, livesAlone = no): `expShareMode()`; each row gets a "Your %" box (blank = 100%), `expSpend()` is the total that drives spendAmount, `expSetAll()` fills every row. In couple mode the same `pct` field means who-pays between spouses.

## 14. Household mode (you and a spouse each fill in their own form)
Step 1 asks "Are you filling this out for you, or for you and a spouse?". Choosing both shows a "Filling in" switch (names optional) and a second copy of the SAME form for the spouse: the page keeps two profiles (`HH.me`, `HH.spouse`) and swaps them into the one form (`hhSwitch`). Spending, inflation and returns are household settings: entered once in your form, greyed out in the spouse's (`HH_KEYS` / `HH_IDS`). Results: a Household tab (merged grid, `hhRenderHouse`) plus one tab per person that shows the normal results. Each person runs as an ordinary single-person plan (`calcMode` single) on their share of the household spending, so the tax engine is unchanged. The share is automatic (in proportion to expected retirement income, `hhShares`), a typed percent, or set by the "who pays" boxes in the expense list; "Recommend an optimized split" (`hhOptimizeSplit`) tries splits and picks the best combined result. Saved with the plan as `hhSpouse`, `hhSplit`, `hhNames`; old joint plans are converted by `hhFromLegacy`.
- The old spouse fields (`spouse*`) are hidden and only read when an old joint plan is loaded.
- Not modeled: pension income splitting, spousal rollover. Each life event has a "Share you pay (%)" box (blank = the person filling in the form pays all); `hhShareEvents` sends the rest to the other person's plan in the same calendar year (ages shifted by the age gap).
- Wording: edit the strings in the `// ---- Household mode` block. In the Quebec planner keep labels in their own elements (the French layer translates whole text units).
- Pension income splitting: block `// ---- Pension income splitting` (`hhSplitPensions`). Each person's plan accepts `p.hhTaxAdj[yearIndex]` (income moved to or from them, for tax and OAS clawback only; cash does not move). Every year up to 50% of the higher earner's eligible pension income (employer pension; RRIF/LIF at 65+) moves to even out the two taxable incomes; the result is kept only if combined tax and clawback fall. Switch: `HH.pis` ('on' by default, saved as `hhPis`). Tests: `scripts/test_household.py` (zero-sum, 50% cap, switch) and `scripts/test_tax.py` (tax with moved income vs the independent calculation). Spousal rollover is still not modeled.
- Spousal rollover: block `// ---- Spousal rollover` (`hhRollover`). The plan with fewer rows is the first death; its end balances (`run.endState`) are added to the survivor's accounts in the engine through `p.hhSurv` (and the deceased's estate tax is skipped via `p.hhRollover`); the survivor then covers `HH.survPct`% (default 75) of household spending. Switch `HH.roll` (saved as `hhRoll`, `hhSurvPct`). Not modeled: QPP/CPP survivor benefits and employer-pension survivor payments. Test: `scripts/test_household.py`.
- Test: `python3 scripts/test_household.py` (runs in Checks).

## 15. The optional other income in retirement (Step 1 question, Step 2 card)
Step 1 asks "Will you have other income during retirement?" (`otherIncDecl`, No by default; it sits under the "I am already retired" tick box). Only "Yes" shows the Step 2 card "Other income during retirement" (`otherIncCard`, hidden otherwise, collapsible like the other cards). The card holds one yearly amount (`otherIncAmt`, the same every year of retirement), the dollars basis (`otherIncBasis`: `today` = raised by the inflation index like spending, `year` = used as typed) and a link "Optional: enter a different amount for each year" that opens a bottom sheet (`#oiSheet`, same look as the expense list). The sheet is built from the ages already given: first row = retirement age (today's age if "I am already retired"), last row = "Plan until age" (Step 3), calendar year = this year + age - age today (`oiRange`). The person only types the income for each year (blank = none); "Fill every year" copies one amount to every row. Saving the list greys out `otherIncAmt` and shows a lock box ("Edit the list" / "Stop using the list"). The ages are never asked again: change them in Steps 1 and 3 and the list follows (amounts are stored by age, so they survive an age change).
- Saved with the plan: `otherIncOn` (the Yes/No), `otherIncAmt`, `otherIncBasis`, `otherIncListOn`, `otherIncList` (`{age: amount}`). Code: the block that starts `// ---- Optional other income in retirement` in `index.html` (`OI`, `oiLoad`, `oiUi`, `openOtherIncome`, `oiRender`, `oiCommit`, `oiStop`). `oiLoad` is called by `populateFormRaw`; the fields are written by `getFormProfile`. It is per person, not a household setting: in couple mode each form has its own answer and `hhBlank` starts a new spouse form with it off.
- The plan: `runSimulation` computes `otherIncY` just before `totalPublicPens` and adds it to `totalPublicPens`. So it is taxable income, it lowers the withdrawals needed and it counts toward the OAS clawback, but it is NOT pension income (no pension credit, not moved by pension splitting). The yearly row has `otherInc` (also listed in `MONEY_FIELDS`, so "today's dollars" display works). It shows as an "Other income" column in the detailed table and the CSV (only when above 0), in the year cards under "Income that arrives on its own" ("your other income") and in the household grid ("Benefits, pension & other income").
- The money check still holds: money in = draws + QPP + OAS + pensionInc + otherInc = net take-home + tax + clawback + reinvested.
- Only taxable income belongs here. Tax-free money is deliberately not modelled; if it is ever wanted, add a second row field rather than changing `otherInc`.
- This planner has no French layer: English text only.
- Test: `python3 scripts/test_other_income.py` (card hidden until Yes, list built from the ages, lock and unlock, save and reload, plan uses it and "No" switches it off, spouse form starts blank). `scripts/test_tax.py` has an "other income" section (money in = out, tax equals calculateTax, flat or list, today's or that year's dollars). Both run in Checks.
- Quebec, Ontario and personal planners carry the same feature with the same code (only the French block differs); keep them in step.

## 16. Compare and stress-test tools, one-page summary, text size, life-event presets (v1.4)
All in ONE block of `index.html`: `grep -n "COMPARE AND STRESS-TEST TOOLS" index.html`. The tools never change a calculation: they call `runSimulation` with a changed COPY of the plan (`sim(c, over, q, o)`) and show the results. The first row of every table is "your plan as entered" and must equal the main results; the test checks that.
- Results page, fold "Compare and stress-test" (ids `ptBoxStart`, `ptBoxStrat`, `ptBoxStress`, `ptBoxEstate`): `ptStartAges` (QPP 60/65/70 x OAS 65/70), `ptStrategies` (TFSA-vs-non-registered order `taxFundingOrder`, extra RRSP/RRIF withdrawals `extraRegAmt` at 10k/20k/30k, TFSA top-up `tfsaMaxMode`, plus the best extra level combined with the other order), `ptStress` (return sequences through `returnModel: 'custom'` and `customSeqType`: `bear_early`, `bear_severe`, `stagnant`), `ptEstate` (what the family receives plus the same plan ended at 75/85/95). Best row = most left to family after tax among rows where spending is still fully funded (`shortAge` is the same test as the results banner). To add a strategy: add one entry to `defs` in `ptStrategies` (a label and the plan fields it overrides).
- The strategy tool can only vary settings the engine already has. A new withdrawal ORDER needs an engine change in `runSimulation` plus a section in `scripts/test_tax.py`; ask for that explicitly.
- Engine change in v1.4: `customSeqType === 'bear_severe'` (-20%, -10%, 0%, then `customFallbackReturn`) next to `bear_early`. It is only used by the stress tool, not offered in Step 3.
- Saved screen, "Compare two scenarios" (`ptFillSaved`, `ptCompareSaved`): compares the RESULTS SAVED with each scenario (`profile.results`, written by `resultsSummary()`), plus "the plan on screen now". It does not re-run them, so it works for household plans too, but numbers are as of the save date.
- One-page summary (Save or share fold, `ptOnePage`): fills a hidden `#onePagePrint` div, adds `print-onepage` to the body and injects a portrait `@page` rule, then `window.print()`. CSS: `body.print-onepage` rules in the `@media print` block with `#onePagePrint`. To change the layout edit `onePageHtml()`. Keep it to one page (check by printing to PDF).
- Text size (Menu, `cycleTextSize`): sets `document.body.style.zoom` to 1, 1.15 or 1.3; remembered in localStorage `qcrp_textsize` (same key name `qcrp_textsize` in all three planners; do not rename).
- Life-event presets (Life events screen, `PRESETS` + `ptAddPreset`): fills the next empty one-time or yearly row with an editable example amount and age (retirement age plus an offset). To change an amount or add a preset, edit `PRESETS` and add the `<option>` in `#presetSel`.
- `PEN` at the top of the block is the pension name used in tables ('QPP').
- Test: `python3 scripts/test_planning_tools.py` (tables equal the main plan, weaker markets never help, estate row equals the plan's estate, one-page builds and prints, saved compare, text size, presets). A red run: read the FAIL lines.
- English only. Same code as the Quebec and Ontario planners; keep them in step. PUBLIC repo: tests and examples use neutral numbers only, never real figures.

## Year view: which events an account pays for
- In `yearCardsHtml` (grep `Goes to life events`) each account block lists the year's events by name under that line. The names and costs come from `r.eventDetailsThisYear` (set in the simulation next to `eventNamesThisYear`; each item has name, today, future, rec). An account's event amount (`x.evt`) is shared across events in proportion to each event's cost that year, the same rule as the "How each dollar is used" view. The engine does not track which dollar paid which event. For a shared event (household mode, or just-me with others) the event objects carry `_full` and `_share` (set in `hhShareEvents` and `evMine`), so each event line also says what percent you cover, the total cost, who covers the balance (the other person's name, "your spouse" or "your spouse or others"; `p.hhKey` tells which person's plan it is) and links to Life events (`showStep(7)`).

## Year view: transfers between accounts
- In `yearCardsHtml`, the account that gives money to another account shows a blue `.yp-xfer.out` line ("➜ Moved into TFSA, part of this withdrawal") per destination, and the receiving account (TFSA or Non-registered) shows a green `.yp-xfer.in` line ("⬅ Transfer in from RRSP / RRIF") per source, including "QPP / OAS / pension" when income is moved. Amounts split a source's transfer across destinations in proportion to what each destination received. Styles are at the start of the `autoAgeCss` style block. Quebec French fragments sit next to "Also receives".

## Saving and cloud status (wording)

- Remember the passphrase: opt-in checkbox on the cloud panel's unlock screen (`account.js`: `remKey`, `getRem`, `setRem`, `autoUnlock`; string `remember`, EN and FR). Stored in localStorage under `<storageKey>_remember` on that device only. `autoUnlock()` runs before the cloud panel opens and before `awrSyncPlan`; Lock, Sign out and a wrong remembered passphrase erase it. Test: the "remember" checks in `scripts/test_account.py`. Keep the three `account.js` copies in step (`scripts/check_drift.py` in the Quebec repo aiwithrobert-retireqc checks this).
- The expense sheet no longer has a unit dropdown for the spending goal; each row has its own Monthly / Weekly / Yearly and the Step 2 box follows the saved unit (default Monthly).
- Overwrite or new: when the form is tied to an already saved scenario, `saveProfileAndResults`, `saveToBoth` and the cloud panel's Save first call `askSaveChoice` (inline dialog in `index.html`): Overwrite keeps the id, Save as a new scenario calls `saveDetach(name)` (clears the current-scenario key and, via `awrResetPlan` in `account.js`, the cloud plan id) so a new id is minted. Drafts that were never saved on purpose save straight away.
- Save and load (3 principles): saving is local first. Results screen has ONE big "Save scenario" button (`saveScenario` > `saveScenarioNow`); the menu has ONE row, "Load scenario" (`showProfileManager`). The cloud copy is an optional checkbox on the Load scenario page (`renderCloudBox`, localStorage `<prefix>_cloud_sync`, only shown when `account.js` set `awrCloudReady`): when on, every save and rename also calls `window.awrSyncPlan`, turning it on syncs all saved scenarios (`syncAllToCloud`), and scenarios that exist only in the cloud are listed under "Only in the cloud" with "Download and load" (`window.planAdopt` copies one to the device). The green / orange / grey cloud line and "Sync to cloud" button (`planSig`) only show while the cloud copy is on. The cloud panel (`awrOpenCloud`, "Manage cloud copies") no longer saves the form itself. `askSaveChoice` still asks overwrite or new. Test: `scripts/test_account.py`. Delete: when a scenario has a cloud copy (cloud on, or it was synced from this device) the second tap offers "Delete on this device only" or "Delete on device and cloud" (`deleteScenarioEverywhere` > `window.awrDeletePlan` in `account.js`; locked cloud = nothing deleted, passphrase panel opens). The "Load scenario" menu row (`#menuLoad`, `refreshLoadItem`) is greyed out when nothing is saved on the device or in the cloud (`window.awrCloudCount` counts encrypted cloud rows without a passphrase); with only cloud copies, `openLoadScenario` asks for the passphrase first, and opening one copies it to the device (`planAdopt`). Tests: step 6d of `scripts/test_planning_tools.py`.

## Menu and saved copies (wording)
- Planner menu rows are in `#toolMenu` in `index.html` (Life events, Expenses, Load scenario, ...); `account.js` adds only Documentation and Sign out (`refreshMenu`). Cloud copies open from the Load scenario page ("Manage cloud copies"), not from the menu.
- "Saved on this device" = scenarios in this browser's localStorage (`showProfileManager`); "My plans (cloud)" = encrypted copies in the user's account. Keep these two names distinct everywhere.

## Plain-language helpers (results summary, account help, example tags, return presets)
- Results top: `planSummaryHtml()` (the "Your plan in a few lines" box, called from `renderResultsUi`; its bar chart is `withdrawChartSvg()`: one stacked bar per year, colours in `WD_COLORS`, total above each bar, scrolls sideways; solid vertical lines with labels at the pension and OAS start ages (arguments `PA, OA, pn`; one joint line if the ages match; test step 6b2); each bar is tappable (`.wd-hit`, `goToYear(age)` opens and scrolls to the year card `id="yp-<age>"`; test step 6b3); test: step 6b of `scripts/test_planning_tools.py`; Quebec needs a French entry for the note under the chart), the hero `todayNote` (today's-dollars line) and the "growth" label on year cards. Folds are named "What if? Test your plan" and "Technical details and assumptions".
- Step 2 cards: `ACCT_HELP` (one sentence under each account name, matched on the card title) and `cardSummary()` (collapsed line: balance, "· not adding", "· example" until the person edits the field; `markAllTouched()` runs after a plan is loaded).
- Step 3 return presets: `applyReturnPreset(pre, post)` and the three buttons in `#retPresets` (Cautious 4/3, Balanced 6/4.5, Optimistic 7.5/5.5); `updateReturnPresets()` highlights the matching one.
- English only: no French entries needed.

## Year view: withholding counts as tax first
In `yearCardsHtml`, the local `pu` (copy of `r.purposes`) is rebalanced before any section is built: each account's withheld amount (`r.whtRrsp`, `whtRlif`, `whtLira`, `whtFtq`) is moved into that account's `tax` purpose, and the same amount of tax is moved to the other accounts' spending, event or transfer lines. Per-purpose totals do not change; `r.purposes` itself is untouched. Result: "Spending" shows what you actually receive, and "Taxes" shows the withholding per account. The old "Total held back at source" block is gone; only an over-withholding note remains (`withholdingTax - taxBill`). Year cards also show the calendar year (today's year plus age minus age today).
Tax lines carry a tag from `whTag()` in `yearCardsHtml`: "(withheld)" when the bank takes it before you see it, "(partly withheld)", or "(set aside, do not spend)" when you receive the money and must keep it for the tax bill. French tags are fragments near the "The other ... of this tax is not withheld" entry (Quebec).

## One-time unlock never before retirement
`syncUnlockMin()` keeps `#rlifUnlockAge` at or above the retirement age (the age today if already retired) and at least 55; getProfileData applies the same floor to `p.rlifUnlockAge`, and the results show an "Unlock age adjusted" note when it moved the age.

## Saved scenarios are not changed by editing
`saveProfileProgress()` (autosave on every calculation) never writes into a scenario that was saved on purpose: it keeps the edits as a draft in the current-profile key with `dirty = true` (compared with `planSig`) and leaves the saved copy, its name and its results alone. The results status line then says the changes are not saved; only "Save on this device" (overwrite or save as new) changes the saved scenario. The "new scenario" name box starts with the name typed in the name box.

## Results button bar (three buttons)

The bar under the results (Edit inputs, Save on this device, Save on device and cloud) has class `step-nav-3`. It wraps and scrolls with the page instead of sticking, so three buttons never run off a phone screen. The other steps keep the sticky one-row `step-nav` bar (max two buttons). If you add a fourth button here, check it at 390px wide in English and French.

## Volatility box hidden when the portfolio sets it

In Step 3 (Monte Carlo), choosing "My portfolio's own history" in `mcVolSource` hides the `mcVolatility` box, its label (`mcVolLabel`) and hint (`mcVolHint`); the measured figure is shown in the blue panel (`mcPortfolioStatus`). The hidden box still holds the value. Code: `applyMcVolSource()`.

## Year view: "Income that arrives on its own"

The green block lists only the sources that pay that year, one line each ("From QPP", "From OAS", "From your spouse's public-sector pension"), built in `yearCardsHtml` from `r.qppInc`, `r.oasIncGross` and `r.pensionInc`. `pensionInc` is NOT the Bell/federal locked-in pension (that has its own account block); it is the spouse's public-sector pension (RREGOP).

## One "Why this matters" button per run of notes

In `initInfoNotes()`, long `.note-text` blocks become a "Why this matters" button. When two such notes follow each other, the second is added to the first one's pop-up instead of getting its own button (`btn._holder`).

## 17. Monte Carlo run summary and re-run button (Step 4, top)
Why it exists: with the Monte Carlo model the headline numbers (spending, tax, savings left, "on track") come from ONE random run, while "N% of 300 markets fund the plan" is the odds across all runs. The summary box says what kind of market that one run drew so the two are not confused.
- Where: `mcRunBannerHtml` (grep it) fills `#mcRunBanner` right after `mcReportBanner` is set in `calculateRetirementPlanCore`. It uses `run.yearReturns` (recorded in `runSimulation`), `p.mcAvgReturn`, and the ending balances of the 300 trials (`mcFinals`, collected by `runMonteCarlo(..., collect)`).
- Verdict thresholds: rank of this run's ending savings among the 300 trials: under 25% = rougher than typical, over 75% = luckier, otherwise typical. Weak/strong start note: first 5 years average more than 3 points below/above the assumed return.
- Re-run: `mcRerun()` increments `mcRerunN` (the Scenario number) and `mcSeedShift` (changes the fixed seed when "same random markets" is on; otherwise every run is already random), then recalculates. Show my plan resets both.
- Not shown in household mode (`p.hhRole`) or for flat/custom models.
- Wording: each phrase is its own element so the Quebec planner needs only exact-text French entries (the `Object.assign(EXACT, ...)` line after `var EXACT`).
- "Judge the plan by" toggle (in `renderResultsUi`, under the hero's "N% of 300 simulated markets" line): `mcJudge` is 'run' (default, badge follows the one headline run) or 'all' (neutral view: no badge, no tick or X, black headline "Your plan works in N% of markets", plus the `.hero-advice` line "under 70% is high risk, 90% or more is comfortable"; level is 'all', never ok/risk/short). `mcSetJudge()` re-renders with `lastResultsArgs`, so no recalculation and the choice survives Re-run and Show my plan. Thresholds are the `level` line. The tax and savings numbers always come from the one run. Hidden in household mode and for non-Monte Carlo models. French entries: `Object.assign(EXACT, ...)` and two `P.push` lines (Quebec).
- Test: `python3 scripts/test_mc_run.py`.

## 18. Sale of the family home during retirement (Step 1 question, Step 2 card)
Step 1 asks "Do you plan to sell your home during retirement?" (`homeSaleDecl`: No, Yes and move to a smaller home = `downsize`, Yes and rent = `rent`). Any Yes shows the Step 2 card "Selling your home" (`homeSaleCard`, collapsible; its summary line comes from `hsSummary` via `cardSummary`).
- Fields (all saved with the plan): `homeSaleMode`, `homeSaleAge`, `homeSalePrice` (today's dollars), `homeSaleCostPct` (default 5), `homeSaleOwing` (mortgage paid off, as typed), `homeSaleNewPrice` and `homeSaleBuyPct` (default 3; downsize only, row `hsDownRows`), `homeSaleSaved` (yearly housing costs that stop), `homeSaleNewCost` (yearly cost of the new housing: rent, or tax and upkeep of the smaller home), `homeSaleDest` (`tfsa` = TFSA first up to the unused room then non-registered, or `nonreg`). Code: block `// ---- Optional sale of the family home` in `index.html` (`hsActive`, `hsAgeEff`, `hsNetProceeds`, `hsCostDelta`, `hsProfile`, `hsLoad`, `hsUi`, `hsCardNote`). `hsLoad` is called by `populateFormRaw`; `hsProfile()` is spread into `getFormProfile`; `hhBlank` resets the mode to `no`.
- Money rule: net = price x price index x (1 - selling cost %) - mortgage - (downsize only) smaller-home price x index x (1 + buying cost %). Never below 0 (a smaller home that costs more than the sale brings is not funded from savings: the card's preview shows it as $0 to invest). The sale is a principal residence, so there is NO tax on it. It happens at `hsAgeEff` = the chosen age, but never before the retirement age.
- Engine: in `runSimulation`, just after this year's TFSA room is added, `hsNet` is added to `simTfsa` (up to `tfsaRoom`, which is reduced) and the rest to `simNonReg` and `nonRegACB` (new money, so no gain at first). `annualNetNeedY` gets `hsCostDelta` (new cost minus the cost that stops, times the price index) from the sale year on. Rows carry `homeSaleNet`, `homeSaleTfsa`, `homeSaleNon` (in `MONEY_FIELDS`). Money in = out is untouched because the sale goes straight into accounts, not through the year's cash flow.
- Shown: a note in "Your plan in a few lines" and a note on the sale year's card ("Home sale at age N: $X is invested ...").
- Per person, like other income: in couple mode answer on ONE person's form, otherwise the sale is counted twice. Not modelled: capital gains on a second property, the home as a source of reverse-mortgage money, a new mortgage on the smaller home, a different return for the invested money.
- Not in the tax check: it adds no taxable income by itself; the invested money is taxed through the normal non-registered yield and gain rules.
- This planner has no French layer: English text only.
- Test: `python3 scripts/test_home_sale.py` (card hidden until Yes, net amount, TFSA cap, all-non-registered option, rent, spending change from the sale year, save and reload, results note, sale age below retirement age). Runs in Checks.

## 19. Wording: "Everyday spending" (one name for the same money)
The Step 2 field, the year cards and the help note use ONE phrase so the labels reconcile: **Everyday spending** = the money for normal day-to-day life, after tax, excluding special year-specific costs (those are Life events in the Menu).
- Where the words live (grep them): the label `spendAmountLabel` in the HTML and again in the JS that rewrites it when the frequency changes ("Everyday spending you want each month, after tax ($)"); the `note-text` just under the field (it becomes the blue "Why this matters" button; its text is the definition); the year-card lines `R('Everyday spending', ...)` and "Goes to everyday spending" (also used for pension income that pays everyday spending); the Step 2 heading sentence "Everyday spending, accounts and pensions."; the audit text "pension income above everyday spending".
- Change it in all of those places in all three planners, plus the guide (Step 2 chapter and the glossary row) and, in Quebec, the French entries. This planner has no French layer.
- Test: `python3 scripts/test_home_sale.py` ends with a check that the Step 2 label says Everyday spending and the year cards no longer say living costs.

## 20. Balance dates and forecast vs actual (Step 2 and results panel)
- Code: block `// ---- Balance dates and forecast vs actual` in `index.html` (`BAL`, `BAL_ACCTS`, `balOnChange`, `balRecordForecast`, `balForecastAt`, `balPanelHtml`, `balRender`). Hooks: `getFormProfile` (balDates/balFc/balLog), `populateFormRaw` (`balLoad`), `calculateRetirementPlan` (`balRecordForecast` after the final run), `planSig` (ignores `balFc`), `runSimulation` returns `accum`. ETF import: `applyTrackerImport` sets `balAsOf` to the export's date.
- To add an account: add a row to `BAL_ACCTS` (input id, key, label) and the same key position in the forecast row built in `balRecordForecast`.
- Display: in Step 2 the box is collapsed with a green tick and the next refresh date while balances are up to date, and opens in red when a refresh is due; on the results page it appears only when a refresh is due (`balPanelHtml('step2' | 'results')`).
- To change when a balance counts as old: `BAL_STALE_DAYS` (365). Minimum gap before a comparison is logged: `BAL_MIN_T` (0.25 year).
- Panel text sits in separate small elements on purpose (keep it that way if French is ever added).
- Test: `python3 scripts/test_balance_dates.py` (forecast starts at the entered balances, stamping, comparison, stale flag, save/load, planSig, import, French).

## 21. Lower spending after a losing year (Step 2, under the spending field)
- Code: block `// ---- Lower spending after a losing year` in `index.html` (`leanFrac`, `leanUi`, `leanCheck`, `leanFillSaved`, `leanFillDraft`, `leanSheetUpdate`, `leanLoad`, `leanRender`). Engine hooks in `runSimulation`: `lastYearLossSim`, `needBaseY` / `leanCutY` / `annualNetNeedY`, and row fields `leanCut`, `leanSaved`. Saved as `leanOn` ('on'/'off') and `leanPct`; expense items may carry `lean`.
- A 'losing year' is a year whose market return (before the real-return adjustment) is below zero; the cut applies the NEXT year only. To make it last longer, change how `lastYearLossSim` is set.
- Not cut: Life events, the home-sale housing cost change, the first plan year. Not available in household mode (the box is hidden and `leanFrac` returns 0).
- Skipping Life events: each event card gets 'Skip it if that year is a lean year' (`leanSkipBox`, saved as `skipLean` on the event). It only works while the lower-spending option is on. In a lean year ticked events are dropped and their money counts toward the cut first: everyday cut = max(0, spending x percent - skipped events). Results list them as money not spent.
- Flag logic: lean total = sum of each expense's `lean` (or its normal amount when blank); it must be at most the reduced target (normal total times (1 minus the percent)), with a 0.5% / $1 tolerance.
- Test: `python3 scripts/test_lean_year.py`.

## 22. Back button in the header and Save scenario at the top of the results
- Back: button `#navBackBtn` ("← Back") in the header next to Menu; block `// ---- Back button in the top bar` (`NAV_HIST`, `navBack`, `navBackUi`) wraps `showStep` so every screen change records where you came from. Back closes an open menu first, otherwise returns to the last screen (or the previous step). Hidden only on the first screen with no history. Sheets (expense list, info notes) keep their own close buttons.
- Results: a second "💾 Save scenario" button (`#saveScenarioTop`) sits next to "Test different returns"; it calls the same `saveScenario()` as the one at the bottom.
- Test: `python3 scripts/test_nav_back.py`.

## 23. Results cards fold; health and care credit worked out from Step 2
- Every results card (`.chart-card` and `.plan-sum` in Step 4) folds when its title is tapped: `resultCardsCollapsible()` (called at the end of `renderResultsUi`), state in `CC_STATE` while the page is open. Closed by default: the ids in `CC_CLOSED_BY_DEFAULT` (now `retCalendar`). A new card is foldable automatically if it is a `.chart-card` with an `<h3>` first.
- No inputs on the results page. The optional Step 2 card "Health and care costs" (`#careCostBox`, field `careCostAnnual`, saved with the scenario) feeds the credit shown in the results card `#careCard` (`careResultHtml`, formula `careCredit`, figures in `CARE`). Empty field: the card tells the person where to enter it.
- Test: `python3 scripts/test_care.py` (credit formula, no input on the card, automatic credit, folding, calendar closed).

## 24. RRSP vs RRIF (Step 2 RRSP box)
Fields `rrifAlready`, `rrifConvList` (rows added with `rrifAddRow`, read by `rrifRowsRead`, restored by `rrifRowsLoad`), `rrifSpouseAge` (saved with the scenario; blank spouse form resets `rrifAlready`/`rrifConvAmt`). Engine: grep `simRrifPart`, `rrifConvThisYear`, `pensionElig` and `whtNow` in `runSimulation`. A plain RRSP has no minimum, is withheld in full and is never pension income; a RRIF has the CRA minimum (age on January 1, or the younger spouse's), no withholding on the minimum, and counts as pension income from 65. Conversion ages are clamped 55-71 (71 is the legal deadline). RRSP and RRIF are separate accounts everywhere (`rrspOnlyDraw`, `rrifDraw`, `simRrspOnly`, `simRrifPart`; `rrspDraw`/`simRrsp` are the combined totals); a new place that lists accounts needs both. After any change run `python3 scripts/test_rrif_rrsp.py`, `test_tax.py` and `test_lif_limits.py`.

## Yearly figures to refresh (December to January)
1. Run Actions > Tax rules draft (or wait for the January run). Check the PR's `tax-rules-draft.md` against the official tables, then merge.
2. Figures outside `getDefaultTaxRules()`, checked by hand (grep the name in index.html): `CARE` (RAMQ changes on July 1), `OAS_FULL_MONTHLY` (Service Canada quarterly table). Change the number, then run `python3 scripts/test_care.py` and `python3 scripts/test_oas_years.py`.
3. GIS and survivor figures are in the tax rules: `gisSingleMaxMonthly`, `gisCoupleMaxMonthly`, `gisSingleTopupCutoff`, `gisCoupleTopupCutoff`, `govSurvivorMaxMonthly`, `govCombinedMaxMonthly`.

## A number in the results looks wrong (calculation bug)
First get from Robert: the scenario (age, province planner, the inputs that matter for the number), the number shown,
where (which year card or box) and the number he expected and why. Ask for exactly that, nothing more.
Where the maths lives (find the piece in `https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/INDEX.md`,
open only that piece): tax `calculateTax`, withholding `calcWithholdingTax`, RRIF/LIF `rrifMinFactor` and
`federalLifMaxPct`, the year-by-year plan `runSimulation`, display `yearCardsHtml` / `renderResultsUi`, the
yearly figures `getDefaultTaxRules`. If the figure itself is out of date, that is the yearly tax update (recipe 1),
not a bug. Fix in one change file; the robot runs every test before keeping it (tax, household, home sale and the
rest), so a fix that breaks another result is refused. Add a history line saying what was wrong and the expected value.

## 25. Account moves (rules, working years, comparison)
Rules (ages, 60-day window, 50% cap, Bell and Quebec gates, ranking) live in `ACCT_RULES`; change a rule there and nowhere else, then run `scripts/test_rrif_rrsp.py` (cases 10-26). A new strategy for the comparison = one more `defs.push({id, label, over})` in `ptAccountMoves` (`over` is a partial plan); it is run, checked for funding and ranked automatically. A row whose run uses the unlock (`rlifTransferAmount` above 0) or holds Bell money (`usesBell`, from the run's `bellFuture`) without confirmation, or makes its first Bell-dependent move (`bellMove`: LIF opening, Bell draw, unlock) before the confirmed date is Not ranked by the block that builds `cands`; timing rows must never override `rrifAlready`, `rrifOpenBal` or `rrifOpenYear`. A new timeline event = one more `ev(...)` line in the block "Timeline of account moves" at the end of `runSimulation` (it feeds the screen, the CSV and the tests).

## 26. Federal unlock route (source -> RLIF -> named RRSP/RRIF)
Change a rule (60-day window, 50% cap, gates, status text) only in `ACCT_RULES.rlifRouteCheck`, then run `python3 scripts/test_rlif_route.py` and `scripts/test_rrif_rrsp.py`. Add a destination: `ROUTE_DESTS`, the Step 2 `rlifDest` select, the engine route block, `buildAccountLedger` kinds and the test. Never rank a route: keep `rlifRouteCheck` without an "ok" status. A new account kind must also get a label in `buildAccountLedger` and `xAcctLabel` (year cards).

**Recipe 26b: a locked-in account's minimum.** Each account (new LIF, held LIF, RLIF) has its own `forced*` line in `runSimulation`, its own `lockMin*` row field, timeline event and ledger kind. Never pool minimums; never let the LIRA or Bell pension draw without a supported move. Run `scripts/test_rlif_route.py`, `test_lif_limits.py`, `test_rrif_rrsp.py`.

**Recipe 26c: Bell wording or gates.** Bell facts live in `bellAccess` (reason text), `bellIncome.reason`, the Step 2 notes and `ptAccountMoves` (`bellMove`). Keep them consistent with the engine: Bell never draws or opens a LIF. Run `test_rrif_rrsp.py` and `test_rlif_route.py`.

**Recipe 26d: a Bell assumption number.** Any new Bell number must carry the label 'Assumed, pending Bell confirmation' wherever it shows (Results panel, year cards, timeline, CSV, audit export) and must stay out of ranking. Never write an assumed age, date or election into the Bell fields. Run `scripts/test_bell_illustration.py` and `scripts/test_rlif_route.py`. That label is for Bell Retirement Income numbers only. The transfer-out route is not labelled that way: Bell's 2025 DC document sets it out in writing, so the route carries 'Route confirmed by Bell's 2025 DC document' and the assumption label goes only on what is still open (account-level processing by Bell and Desjardins, the spouse's consent, the planner's dates).

Adding a Bell figure to the comparison panel: compute it in `bellRunSummary` from the display-scaled rows (never from raw `scheduleRows`), print it with the `dollarsTxt` basis, and add it to the FIX 1 list in `scripts/test_bell_illustration.py`.

Adding a new Bell run or case: decide whether a confirmed dated route may execute in it (normally not: set `__bellNoRoute`), keep it out of the dated forecast, and add a column to the comparison panel only through `dcell`/`hasDated` in `bellRenderResults`.

Any test that expects a real Bell route to move money must answer the spouse question (`rlifHasSpouse='no'`, or 'yes' with `rlifSpouseAttest='yes'`). In tests, date inputs keep their last value: set every date field explicitly.

Adding another date field to the profile: use `setDateField`/`getDateField` and add its id to the listener regex that clears the invalid marker, otherwise a loaded impossible date is silently dropped by the browser.

Recipe: a new RRIF strategy. Add it to `RRIF_STRATS`, give `rrifStratAmount` (and `rrifRecommendCompute`) its rule, keep it to RRSP money, and add its fixture to `scripts/test_rrif_recommend.py`. Do not run it when a Bell/RLIF route ends in an RRSP or RRIF.

Recipe: change the minimum saving that justifies a conversion strategy. Edit `RRIF_MIN_SAVE` in `index.html` only; the card copy reads it, and the stub cases in `scripts/test_rrif_recommend.py` (section 9) must be updated to match.
