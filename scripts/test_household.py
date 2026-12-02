#!/usr/bin/env python3
"""Household mode: you and a spouse fill in the same form separately; results merge them.
Run: python3 scripts/test_household.py (needs playwright). CI runs it."""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def check(ok, msg):
    if not ok: bad.append(msg)
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof hhSwitch === 'function' && typeof getProfileData === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    # single mode is untouched
    check(pg.evaluate("document.getElementById('hhBar').hidden"), 'bar hidden in single mode')
    pg.evaluate("calculateRetirementPlan()")
    check(pg.evaluate("document.getElementById('hhTabs').hidden"), 'no household tabs in single mode')
    pg.evaluate("showStep(1)")
    # choose couple
    pg.select_option('#calcMode', 'couple')
    check(pg.is_visible('#hhBar') and pg.is_visible('#hhNamesRow'), 'bar and name boxes show for a couple')
    pg.fill('#hhNameMe', 'Robert'); pg.fill('#hhNameSp', 'Dana')
    check(pg.inner_text('#hhBtnSp') == 'Dana', 'spouse button uses the name')
    pg.evaluate("document.getElementById('currentRrsp').value = 400000; document.getElementById('currentTfsa').value = 60000; document.getElementById('spendAmount').value = 6000")
    # calculating before the spouse is filled in sends you to the spouse form
    pg.evaluate("calculateRetirementPlan()")
    check(pg.evaluate("HH.who") == 'spouse', 'guard switches to the spouse form')
    check(pg.evaluate("document.getElementById('spendAmount').disabled && document.getElementById('calcMode').disabled"), 'household fields locked in the spouse view')
    check(pg.evaluate("document.getElementById('spendAmount').value") == '6000', 'spouse view shows the household spending')
    pg.evaluate("closeInfo()")
    pg.evaluate("document.getElementById('currentAge').value = 52; document.getElementById('currentRrsp').value = 50000; document.getElementById('currentTfsa').value = 20000")
    pg.evaluate("hhSwitch('me')")
    check(pg.evaluate("document.getElementById('currentRrsp').value") == '400000', 'my own values come back')
    check(not pg.evaluate("document.getElementById('spendAmount').disabled"), 'spending editable again in my view')
    p = pg.evaluate("getProfileData()")
    check(p['hhSpouse']['currentRrsp'] == 50000 and p['hhSpouse']['currentAge'] == 52, 'saved profile carries the spouse form')
    check(p['hhNames'] == {'me': 'Robert', 'sp': 'Dana'}, 'names saved')
    # household results
    pg.evaluate("calculateRetirementPlan()")
    check(pg.is_visible('#hhPanel') and pg.is_visible('#hhTabs'), 'household panel shows')
    check(pg.locator('.hh-table tbody tr').count() >= 20, 'household grid has rows')
    check('Dana' in pg.inner_text('#hhPanel') and 'Robert' in pg.inner_text('#hhPanel'), 'names appear in the grid')
    shares = pg.evaluate("[HH.prof.me.spendAmount, HH.prof.sp.spendAmount, HH.me.spendAmount, HH.prof.me.calcMode]")
    check(abs(shares[0] + shares[1] - shares[2]) < 0.02 and shares[3] == 'single', 'shares add up to the household spending: %s' % shares)
    # the household person plan equals a plain single-person plan on that share
    same = pg.evaluate("""() => { const A = HH.plans.me, r = getTaxRules(); const run = runSimulation(A.p, A.q, A.o, r, true); return Math.abs(run.finalPortfolio - A.run.finalPortfolio) < 1; }""")
    check(same, 'person plan matches the single-person engine')
    # pension income splitting: moves up to half of the higher earner's eligible pension income, only when it lowers tax
    pis = pg.evaluate("""() => { const a = HH.plans.me.run.scheduleRows, b = HH.plans.sp.run.scheduleRows; let zero = true, cap = true, moved = 0;
        for (let i = 0; i < Math.min(a.length, b.length); i++) { const x = a[i].splitAdj || 0, y = b[i].splitAdj || 0;
            if (Math.abs(x + y) > 1) zero = false; moved += Math.abs(x);
            const giver = x < 0 ? a[i] : b[i], t = Math.abs(x); if (t > 0.5 * giver.splitElig + 1) cap = false; }
        return { zero: zero, cap: cap, moved: moved, info: HH.pisInfo, tax: [HH.plans.me, HH.plans.sp].reduce((s, pl) => s + hhTaxSum(pl), 0) }; }""")
    check(pis['zero'] and pis['cap'], 'splitting: what one spouse gives the other receives, never more than 50%% of eligible pension income: %s' % pis)
    check(pis['info'] is not None and pis['info']['saved'] >= 0, 'splitting summary exists')
    if pis['moved'] > 0:
        check(pg.is_visible('#hhPisChk') and 'Moved to' in pg.inner_text('#hhPanel'), 'grid shows the pension split column')
    pg.evaluate("document.getElementById('hhPisChk').click()")
    off = pg.evaluate("() => ({ pis: HH.pis, moved: HH.plans.me.run.scheduleRows.concat(HH.plans.sp.run.scheduleRows).some(r => r.splitAdj), tax: [HH.plans.me, HH.plans.sp].reduce((s, pl) => s + hhTaxSum(pl), 0) })")
    check(off['pis'] == 'off' and not off['moved'], 'switching splitting off moves nothing')
    check(off['tax'] >= pis['tax'] - 1, 'splitting never raises combined tax: on %.0f, off %.0f' % (pis['tax'], off['tax']))
    check(pg.evaluate("getProfileData().hhPis") == 'off', 'splitting choice is saved with the plan')
    pg.evaluate("document.getElementById('hhPisChk').click()")
    check(pg.evaluate("HH.pis") == 'on', 'switching splitting back on')
    # person tabs
    pg.evaluate("hhShowView('me')"); check(pg.is_visible('#yearCards') or pg.is_visible('#heroSummary'), 'my tab shows the normal results')
    check(not pg.is_visible('#hhPanel'), 'panel hidden on my tab')
    pg.evaluate("hhShowView('sp')"); check(pg.evaluate("lastExportProfile.hhRole") == 'Your spouse', 'spouse tab runs the spouse plan')
    pg.evaluate("hhShowView('house')"); check(pg.is_visible('#hhPanel'), 'back to household')
    # manual split
    pg.fill('#hhSplitIn', '70'); pg.evaluate("hhSetSplit()")
    check(abs(pg.evaluate("HH.prof.me.spendAmount") - 4200) < 0.02, 'manual split applied')
    # round trip through a saved profile
    p2 = pg.evaluate("getProfileData()")
    pg.evaluate("p => populateForm(p)", p2)
    check(pg.evaluate("HH.spouse.currentRrsp") == 50000 and pg.evaluate("HH.names.sp") == 'Dana' and pg.evaluate("HH.visited") is True, 'profile loads back with the spouse and names')
    # expense list with who-pays
    pg.evaluate("openExpenses()")
    check(pg.is_visible('#expHhBox'), 'who-pays box shows for a couple')
    pg.evaluate("expDraft.items = [{name:'Mortgage',amount:'2500',pct:''},{name:'Groceries',amount:'1200',pct:''},{name:'Travel',amount:'800',pct:''}]; expRender()")
    check(pg.locator('#expList .ep').count() == 6, 'two linked % boxes per expense')
    pg.locator('#expList .ep').nth(0).fill('70')
    check(pg.locator('#expList .ep').nth(1).input_value() == '30', 'spouse box adjusts to 100 - mine')
    pg.locator('#expList .ep').nth(3).fill('25')
    check(pg.locator('#expList .ep').nth(2).input_value() == '75' and pg.evaluate("expDraft.items[1].pct") == '75', 'my box adjusts when spouse edits')
    pg.locator('#expList .ep').nth(0).fill('')
    check(pg.locator('#expList .ep').nth(1).input_value() == '', 'clearing one clears the other (Auto)')
    pg.evaluate("document.getElementById('expAllPct').value = 60; expSetAll()")
    check(pg.locator('#expList .ep').nth(5).input_value() == '40' and pg.evaluate("expDraft.items.every(i => i.pct === '60')"), 'set-all fills both boxes')
    pg.evaluate("expDraft.items.forEach(i => { i.pct = '' }); expRender()")
    pg.evaluate("hhRecommendSplit()")
    rec = pg.inner_text('#expRec'); check('Recommended: your share is' in rec, 'recommendation text: ' + rec)
    pcts = pg.evaluate("expDraft.items.map(i => i.pct)")
    check(all(isinstance(x, (int, float)) and 0 <= x <= 100 for x in pcts), 'every expense got a percent: %s' % pcts)
    pg.evaluate("expCommit()")
    pg.evaluate("calculateRetirementPlan('house')")
    exp = pg.evaluate("[HH.expShare, HH.prof.me.spendAmount + HH.prof.sp.spendAmount, HH.me.spendAmount]")
    check(exp[0] is not None and abs(exp[1] - exp[2]) < 0.05, 'expense-driven split adds up: %s' % exp)
    check(pg.evaluate("document.getElementById('hhSplitIn').disabled"), 'manual split disabled when the expense list sets it')
    # life events: who pays
    pg.evaluate("hhSwitch('me'); showStep(7)")
    check(pg.evaluate("document.getElementById('event1Pct').closest('.hh-evpct').hidden") is False, 'event share box shows for a couple')
    pg.evaluate("""() => { const me = HH.me; document.getElementById('event1Name').value = 'Wedding'; document.getElementById('event1Amount').value = 10000;
        document.getElementById('event1Age').value = 70; document.getElementById('event1Pct').value = 60;
        document.getElementById('event2Name').value = 'Roof'; document.getElementById('event2Amount').value = 8000; document.getElementById('event2Age').value = 71;
        document.getElementById('recur1Name').value = 'Condo'; document.getElementById('recur1Amount').value = 2000; document.getElementById('recur1StartAge').value = 66; document.getElementById('recur1EndAge').value = 68; document.getElementById('recur1Pct').value = 25; }""")
    # linked boxes and the optimizer for events
    pg.evaluate("document.getElementById('event1Pct').dispatchEvent(new Event('input', {bubbles: true}))")
    check(pg.evaluate("document.getElementById('event1PctO').value") == '40', 'event: spouse box = 100 - mine')
    pg.evaluate("document.getElementById('event1PctO').value = 30; document.getElementById('event1PctO').dispatchEvent(new Event('input', {bubbles: true}))"); check(pg.evaluate("document.getElementById('event1Pct').value") == '70', 'event: my box adjusts when the other is edited')
    pg.evaluate("document.getElementById('event1Pct').value = 60; document.getElementById('event1Pct').dispatchEvent(new Event('input', {bubbles: true}))")
    check(pg.evaluate("!document.getElementById('hhEvOpt').hidden"), 'event optimizer button shows for a couple')
    pg.evaluate("hhRecommendEvents()")
    rec = pg.inner_text('#hhEvRec'); check('Recommended: you pay' in rec or 'Recommandé : vous payez' in rec, 'event recommendation: ' + rec)
    pc = pg.evaluate("['event1Pct','event2Pct','recur1Pct'].map(id => document.getElementById(id).value)")
    check(len(set(pc)) == 1 and pc[0] != '', 'every event got the recommended percent: %s' % pc)
    pg.evaluate("document.getElementById('event1Pct').value = 60; document.getElementById('event1PctO').value = 40; document.getElementById('event2Pct').value = ''; document.getElementById('event2PctO').value = ''; document.getElementById('recur1Pct').value = 25; document.getElementById('recur1PctO').value = 75")
    pg.evaluate("calculateRetirementPlan('house')")
    ev = pg.evaluate("""() => { const d = HH.spouse.currentAge - HH.me.currentAge; return { d: d, me: HH.prof.me.events.map(e => [e.name, e.amount, e.age]), sp: HH.prof.sp.events.map(e => [e.name, e.amount, e.age]),
        rme: HH.prof.me.recurringEvents.map(e => [e.amount, e.startAge, e.endAge]), rsp: HH.prof.sp.recurringEvents.map(e => [e.amount, e.startAge, e.endAge]) }; }""")
    d = ev['d']
    check(['Wedding', 6000, 70] in ev['me'] and ['Wedding', 4000, 70 + d] in ev['sp'], 'one-time event split 60/40 with the spouse age shifted: %s' % ev)
    check(['Roof', 8000, 71] in ev['me'] and not any(e[0] == 'Roof' for e in ev['sp']), 'blank share means the filler pays all')
    check([500, 66, 68] in ev['rme'] and [1500, 66 + d, 68 + d] in ev['rsp'], 'recurring event split 25/75: %s' % ev)
    pg.evaluate("hhSwitch('spouse')")
    pg.evaluate("document.getElementById('event1Name').value = 'Car'; document.getElementById('event1Amount').value = 3000; document.getElementById('event1Age').value = 55; document.getElementById('event1Pct').value = 50")
    pg.evaluate("calculateRetirementPlan('house')")
    car = pg.evaluate("[HH.prof.me.events.filter(e => e.name === 'Car').map(e => [e.amount, e.age]), HH.prof.sp.events.filter(e => e.name === 'Car').map(e => [e.amount, e.age])]")
    check(car[1] == [[1500, 55]] and car[0] == [[1500, 55 - d]], 'an event entered in the spouse form splits too: %s' % car)
    p3 = pg.evaluate("getProfileData()"); pg.evaluate("p => populateForm(p)", p3)
    check(pg.evaluate("document.getElementById('event1Pct').value") == '60', 'my event share survives a saved profile')
    pg.evaluate("hhSwitch('me'); calculateRetirementPlan('house')")
    # older joint profiles become a spouse form
    pg.evaluate("populateForm({calcMode:'couple', currentAge:60, targetAge:65, spouseAge:58, spouseRetirementAge:63, spendAmount:5000, spendFrequency:'monthly', spouseTfsa:30000})")
    check(pg.evaluate("HH.spouse.currentAge") == 58 and pg.evaluate("HH.spouse.currentTfsa") == 30000 and pg.evaluate("HH.legacy") != '', 'legacy joint profile migrates')
    # back to single
    pg.evaluate("populateForm({calcMode:'single'})"); check(pg.evaluate("document.getElementById('hhBar').hidden"), 'single mode hides the bar')
    # spousal rollover: the first death passes savings to the survivor tax-free; the survivor then covers a reduced share of spending
    pg.evaluate("populateForm({calcMode:'couple', currentAge:66, targetAge:66, alreadyRetired:true, spendAmount:8000, spendFrequency:'monthly', currentRrsp:900000, lifeExpectancy:80, hhNames:{me:'Robert',sp:'Dana'}})")
    pg.evaluate("hhSwitch('spouse')")
    pg.evaluate("document.getElementById('currentAge').value = 64; document.getElementById('targetAge').value = 64; document.getElementById('currentRrsp').value = 300000; document.getElementById('currentTfsa').value = 60000; document.getElementById('lifeExpectancy').value = 96")
    pg.evaluate("hhSwitch('me')")
    pg.evaluate("calculateRetirementPlan('house')")
    rl = pg.evaluate("""() => { const i = HH.rollInfo; if (!i) return null; const S = HH.plans.sp, D = HH.plans.me, r = S.run.scheduleRows, k = i.year - new Date().getFullYear() + 1;
        return { dead: i.dead, amount: i.amount, deadTax: D.run.taxAtDeath.taxAtDeath, flag: !!D.p.hhRollover,
                 jump: (r[k].oRrsp + r[k].oRlif + r[k].oLira + r[k].oNon + r[k].oFtq + r[k].oTfsa) - hhBal(r[k - 1]),
                 spend: r[k].targetSpend / (getAnnualNetNeed(HH.me) * r[k].inflationIndex), pct: i.pct, n: [HH.plans.me.run.scheduleRows.length, r.length] }; }""")
    check(rl is not None and rl['dead'] == 'me' and rl['amount'] > 50000, 'rollover: first death found, savings pass on: %s' % rl)
    if rl:
        check(rl['deadTax'] == 0 and rl['flag'], 'no tax at the first death (rollover): %s' % rl)
        check(rl['jump'] > 0.5 * rl['amount'], 'survivor receives the savings: %s' % rl)
        check(abs(rl['spend'] - 0.75) < 0.02, 'survivor covers 75%% of household spending: %s' % rl)
    check('First death' in pg.inner_text('#hhPanel'), 'grid shows the first-death card')
    sv = pg.evaluate("""() => { const i = HH.rollInfo, R = getTaxRules(); return { g: i.govSurv, cap: R.govSurvivorMaxMonthly * 12, b: i.before, a: i.after }; }""")
    check(sv['g'] > 0 and sv['g'] <= sv['cap'] + 0.01, 'survivor pension within the legal maximum: %s' % sv)
    check(sv['a'] and sv['b'] and sv['a']['gov'] > sv['b']['gov'], "survivor's government pension rises after the first death: %s" % sv)
    check('before and after' in pg.inner_text('#hhPanel'), 'survivor before/after table shown')
    pg.evaluate("document.getElementById('hhSurvIn').value = 100; hhSetRoll()")
    check(pg.evaluate("HH.survPct") == 100 and pg.evaluate("getProfileData().hhSurvPct") == 100, 'survivor spending % is saved')
    pg.evaluate("document.getElementById('hhRollChk').click()")
    off = pg.evaluate("() => [HH.rollInfo, HH.plans.me.run.taxAtDeath.taxAtDeath, getProfileData().hhRoll]")
    check(off[0] is None and off[1] > 0 and off[2] == 'off', 'rollover switched off: estate tax returns: %s' % off)
    # French
    if pg.evaluate("!!(window.QCRP_I18N && QCRP_I18N.toggle)"):
        pg.evaluate("p => populateForm(p)", p2); pg.evaluate("calculateRetirementPlan('house')")
        pg.evaluate("QCRP_I18N.toggle()"); pg.wait_for_timeout(400)
        txt = pg.inner_text('#hhPanel')
        for w in ('Plan du ménage', 'Année par année', 'entièrement financé', 'retire'):
            check(w in txt, 'French missing: ' + w)
    check(not errs, 'page errors: %s' % errs[:3])
    br.close()
if bad:
    print('FAILED:'); [print('  FAIL ' + b) for b in bad]; sys.exit(1)
print('OK: household mode works (separate forms, names, merged grid, split, who-pays, saved plans).')
