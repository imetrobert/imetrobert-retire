# Pieces of the big files (generated, do not edit)

Free Claude: find the function, id or heading below (or a line number from docs/code-map.md),
then open ONLY that piece's link. Each piece is about 25 KB. To change code, quote the exact old
text from the piece and give the new text; Robert edits the real file in GitHub, never docs/chunks/.
Rebuilt automatically on every push (workflow "Chunks for free Claude").

## account.js (33 KB, 432 lines)

- part 1: lines 1-299 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/account.js.part1.txt
  lang, load, save, clear, remKey, getRem, setRem, autoUnlock, call, hasAccess, refresh, token, signIn, verify, b64, unb64, cryptoOk, deriveKey, encrypt, decrypt, listRows, unlockWith, currentPlan, savePlan, row, deleteRow, removeLock, showGate
- part 2: lines 300-432 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/account.js.part2.txt
  showChecking, devState, closePanel, say, openPanel, render, name, openPlan, signOutDialog, finish, welcome, refreshMenu, hookMenu, unlocked, boot

## index.html (588 KB, 7750 lines)

- part 1: lines 1-304 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part1.txt
- part 2: lines 305-573 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part2.txt
- part 3: lines 574-896 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part3.txt
- part 4: lines 897-1185 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part4.txt
- part 5: lines 1186-1640 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part5.txt
- part 6: lines 1641-2126 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part6.txt
- part 7: lines 2127-2509 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part7.txt
  getDefaultTaxRules, getTaxRules, saveTaxRules, buildUpdatePrompt, copyUpdatePrompt, populateTaxRulesForm, saveTaxRulesFromForm, num, resetTaxRulesToDefault, showTaxRulesPanel, updateMainRulesDateLabel, rulesTaxYear, rulesUpdateWindow, oneTapRulesState
- part 8: lines 2510-2879 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part8.txt
  oneTapRulesRender, oneTapRulesApply, rulesStaleCheck, validateTaxRulesShape, importTaxRulesFromJson, copyTaxRulesAsJson, bracketTax, cap, fedBpaCredit, frac, fedAgeCredit, fedPensionCredit, qcSeniorCredits, famInc, calculateTax, estimateMarginalRate, federalLifMaxPct, rrifMinFactor, calcWithholdingTax, randomNormal, syncUnlockMin, populateFormRaw
- part 9: lines 2880-3260 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part9.txt
  populateEvents, collectEvents, clearEvent, populateRecurringEvents, collectRecurringEvents, clearRecurringEvent, toggleSpouseMode, toggleReturnSubConfigs, updateSpendFrequencyLabel, toggleRlifBlock, toggleRlifFields, updateProgress, progress, evFields, evOpen, evSave, evCancel, showStep, nextStep, prevStep, validatePortfolioStats, num, opt, mcVolFromStats, updateMcVolAvailability, applyMcVolSource, renderPortfolioStatus, withRepeatableRandom, trackerFmt, validateTrackerImport
- part 10: lines 3261-3607 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part10.txt
  loadTrackerFile, previewTrackerImport, applyTrackerImport, editProfile, numOr, getFormProfile, saveProfileProgress, resultsSummary, resultsLine, money, savedScenarioLabel, close, saveWithChoice, typed, saveProfileAndResults, saveProfileAndResultsNow, cloudAvailable, cloudOn, saveScenario, saveScenarioNow, updateCloudNote, syncAllToCloud
- part 11: lines 3608-3995 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part11.txt
  renderCloudBox, syncSavedResults, updateSaveStatus, showSaveBadge, escHtml, getAllProfiles, putAllProfiles, planSig, norm, getSyncMap, renderProfileManager, syncBtn, showProfileManager, renameSpecificProfile, loadSpecificProfile, deleteSpecificProfile, localScenarioCount, refreshLoadItem, set, openLoadScenario, deleteScenarioEverywhere, startNewScenario, fmtNum, getPeriodsPerYear, freqMult, freqWord, freqShort, getAnnualNetNeed, growWithPeriodicWithdrawals, growAsset (+4 more)
- part 12: lines 3996-4378 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part12.txt
  longRun, inflationIndex, scaleTaxRules, attributeWithdrawalPurposes, draw, sumOf, share, roundToTotal, scalePurposes, purposeParts, purposeLineHtml, drawCellHtml, ageCellHtml, purposeToolbarHtml, togglePurposeCell, togglePurposeRow, setAllPurposes, purposesAreOpen, scaleRowsForDisplay, gisAnnual, max, topCut, topFree, runSimulation, inflOn, idxAtAge, infRateAtAge, cgRatio, cgTracked, tfsaLimitAtAge
- part 13: lines 4379-4722 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part13.txt
  share, otherEligible, transferAmt, lifJurisdiction, lifFirstYear, forcedLira, whtNow, whtParts, splitAdj, taxAndClawback, netCashFromTaxableSources, topUpFromNonReg
- part 14: lines 4723-5065 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part14.txt
  evalExtra, mid, topUpFromRegistered, evalG, tfsaSkipThisYear, surplusNow, guardOn, headroom, estAlone, estClaw, mcRunBannerHtml, mean, chip, mcRerun, runMonteCarlo, pct, evMine, calculateRetirementPlanCore, inflationOnForSummary
- part 15: lines 5066-5330 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part15.txt
  combinedTargetForRow, buildScheduleCsv, csvEscape, esc, exportScheduleCsv
- part 16: lines 5331-5560 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part16.txt
  roundPurposes, buildAuditExportText, copyAuditExport, downloadAuditExport, compareExtraWithdrawals, fmt, toggleInflationFields, updateEventFutureHints, idx, setHint, lim
- part 17: lines 5561-5905 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part17.txt
  toggleAlreadyRetired, findMaxSpending, target, fmt, yieldUi, status, seeded, okFlat, succ, mid, line, diff, exportSchedulePdf, cleanup, toggleMenu, open, closeMenu, updateStepper, goStep, cardIsCollapsed, setCardCollapsed, setAllCards, fmtInputMoney, cardSummary, val, ttl, refreshCardSummary, refreshCollapsibleSummaries, updateReturnPresets, applyReturnPreset (+11 more)
- part 18: lines 5906-6178 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part18.txt
  has, tgt, pens, taxBill, need, spare, accLines, sumP, frm, det, whOf, whTag, put, blk, balOf, evDet, stepH, withdrawChartSvg, startLine
- part 19: lines 6179-6372 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part19.txt
  retCalendarItems, add, retCalendarHtml, retCalendarIcs, esc, pad, incomeMixParts, life, sav, incomeMixHtml, leg, askAiText, bal, askAiHtml, askAiCopy, done, estateCardHtml, row, careCredit, careCardHtml, inc70, money, careCalc
- part 20: lines 6373-6628 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part20.txt
  oasPartial, oasFromYears, planSummaryHtml, has, hsActive, hsAgeEff, hsNum, hsNetProceeds, hsCostDelta, hsMode, hsProfile, hsLoad, set, hsMoney, hsSummary, hsUi, hsCardNote, mcSetJudge, renderResultsUi, infl, sumRows, estate, endBal, perN, todayNote, hhPctVal, hhSetPct, hhEnsureEventPct, hhShareEvents, hhIsCouple (+9 more)
- part 21: lines 6629-6928 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part21.txt
  populateForm, hhOnMode, hhNameInput, hhUi, hhSwitch, hhCap, sav, hhShares, hhExpenseShare, hhMk, hhPlanProfiles, hhPlanFor, hhNeedSpouse, calculateRetirementPlan, hhCalculate, hhRunFixed, hhTaxSum, hhSplitPensions, seed, hhSetPis, hhSplitCell, hhPisBlock, hhRerun, hhYearSnap, hhRollover, deadGov, hhSurvivorTable, row, hhSetRoll, hhRollBlock (+15 more)
- part 22: lines 6929-7171 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part22.txt
  hhOptimizeSplit, hhRecommendSplit, hhPctClamp, hhOptimizeEvents, hhRecommendEvents, hhExpPctInput, fill, hhOpenSharedExp, hhChooseAges, expState, expMult, expFreqOf, expTotal, expClean, expShareMode, expSpend, expDefFreq, expSetAllFreq, expSetAll, expMoney, expLoad, expSync, expStop, buildExpSheet, openExpenses, closeExp, expCancel, expToEvents, expPasteRows
- part 23: lines 7172-7469 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part23.txt
  expAddRow, expRender, expUpdateTotal, expCommit, oiRange, oiClean, oiMoney, oiDeclared, oiTotal, oiSummary, oiLoad, oiUi, oiStop, buildOiSheet, openOtherIncome, closeOi, oiCancel, oiFill, oiRender, oiUpdateTotal, oiCommit, showInfo, closeInfo, initInfoNotes, txt, initUi, sync, money, flatOf, ctx
- part 24: lines 7470-7750 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/index.html.part24.txt
  sim, shortAge, metrics, lastsTxt, bestIdx, table, finish, note, unit, savedList, sideOf, lasts, est, spend, onePageHtml, infl, cleanup, applySize, set

## statements.js (33 KB, 547 lines)

- part 1: lines 1-401 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/statements.js.part1.txt
  isFr, norm, esc, loadPdfJs, readPages, tokenize, parseAmount, ageOf, ageIn, parseQpp, parsePublic, allAmounts, ctx, fmt, targetId, hhOn, openWho, whoName, storedOnly, storedProfile, whoBlock, row, isCouple, alreadyRetired, render, msg, renderResult
- part 2: lines 402-547 https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/chunks/statements.js.part2.txt
  pubBlock, applyPublic, who2, put, applyBlock, who, pickList, setValue, wire, onFile, mount

