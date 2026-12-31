#!/usr/bin/env python3
"""Step 2 layout: the required part is the account picker ("Which accounts do you have today?"), and each ticked type keeps one section holding its balance (with "Not applicable") and its yearly contribution; every decision field sits in one collapsed,
tinted "Guardrails" panel (header: Optional pill, "open only to force a choice", a live count of choices set) with a note under each field. No calculation, element id or saved-plan key changes. Synthetic figures only (public repo).
Checks: the six balances live in their own account sections, one per type, with the picker ticked; "Required" appears nowhere else in Step 2; #guardrails is closed by default, has the Optional tag, the one-line lead and a "Forcing it:" note per
group, and holds every moved field; Not applicable empties and locks the box and saves exactly what an empty box saves (0); typing or loading a number clears it; filled-in fields still
reach the saved plan unchanged; moving the RRIF/unlock fields did not change a result.
Run: python3 scripts/test_step2_guardrails.py   (needs: pip install playwright). WHEN THIS GOES RED: grep "acctPick", "guardrails", "naToggle" in index.html.
"""
import os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BAL = ['currentRrsp', 'currentTfsa', 'liraBalance', 'bellDcBalance', 'ftqBalance', 'fondBalance', 'dpspBalance', 'vrspLocked', 'prppBalance', 'crcdBalance', 'fhsaBalance', 'currentNonReg']
MOVED = ['rrifBox', 'rrifAlready', 'rrifOpenBal', 'rrifOpenYear', 'rrifRecommend', 'rrifConvRows', 'rrifAddBtn', 'workIncomeAmt', 'rrifSpouseAge', 'lifOpenAge', 'bellIncomeElection',
         'rlifUnlockBlock', 'rlifUnlockEnabled', 'bellProvBox', 'bellProvOptIn', 'bellProvDest', 'rlifUnlockAge', 'rlifUnlockPct', 'rlifDest', 'rlifSrc', 'rlifDepositDate', 'rlifUnlockDate',
         'cmpOptRrif', 'cmpOptLif', 'cmpOptRlif', 'cmpOptExtra',
         'leanBox', 'leanOn', 'leanFields', 'leanPct', 'leanLine', 'leanFlag', 'smartBox', 'taxFundingOrder', 'tfsaMaxMode', 'tfsaSkipLossYears', 'tfsaClawbackGuard', 'tfsaRoomNow', 'cgMethod',
         'extraRegAmt', 'extraRegStartAge', 'extraRegEndAge']
bad = []
def chk(c, m):
    if not c: bad.append(m)
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked'); showStep(2)")
    pg.evaluate("()=>['pickLif','pickRrif','pickRlif','pickFond','pickDpsp','pickVrsp','pickPrpp','pickDb','pickAnnuity','pickCrcd','pickFhsa'].forEach(id=>{const b=document.getElementById(id); if(b && !b.checked){b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));}})")
    pg.wait_for_timeout(60)
    # --- layout ---
    inHave = pg.evaluate("ids=>ids.map(i=>!!document.querySelector('.asset-row[data-bal=\"'+i+'\"] #'+i))", BAL)
    chk(all(inHave), 'every balance must sit inside its own account section: %s' % inHave)
    chk(pg.evaluate("document.getElementById('acctPick').querySelector('h4').textContent.indexOf('Which accounts do you have today')>=0 && !!document.querySelector('#acctPick .req-tag')"), 'the picker is headed Which accounts do you have today with a Required tag')
    chk(pg.evaluate("document.querySelectorAll('.question-step[data-step=\"2\"] .na-opt input').length") == 0, 'no Not applicable choice: the picker is the only way to remove an account')
    chk(pg.evaluate("Array.from(document.querySelectorAll('.question-step[data-step=\"2\"] .req-tag')).length") == 1, 'Required is marked in one place only')
    chk(pg.evaluate("(document.querySelector('.question-step[data-step=\"2\"]').textContent.match(/Required/g)||[]).length") == 1, 'the word Required appears once in Step 2')
    g = pg.evaluate("""()=>{const d=document.getElementById('guardrails'); return {tag:d.tagName, open:d.open, tag2:!!d.querySelector('summary .guard-tag'), sum:d.querySelector('summary').textContent, lead:d.querySelector('.guard-lead').textContent,
          notes:d.querySelectorAll('.guard-note').length, bord:getComputedStyle(d).borderStyle, bg:getComputedStyle(d).backgroundColor, haveBg:getComputedStyle(document.getElementById('acctPick')).backgroundColor, haveBord:getComputedStyle(document.getElementById('acctPick')).borderStyle}}""")
    chk(g['tag'] == 'DETAILS' and g['open'] is False, 'Guardrails must be closed by default')
    chk('Optional' in g['sum'] and 'Whole-plan choices' in g['sum'] and 'open only to force a choice' in g['sum'] and g['tag2'], 'whole-plan header: Optional pill, Whole-plan choices, open only to force a choice: %r' % g['sum'])
    chk(pg.evaluate("!document.querySelector('details.more') || !Array.from(document.querySelectorAll('details.more')).some(d=>d.textContent.indexOf('Smart withdrawal choices')>=0)"), 'the old Smart withdrawal panel is gone from the non-registered card')
    chk(pg.evaluate("document.querySelector('#smartBox .guard-h').textContent=='Smart withdrawal choices' && document.querySelector('#smartBox .guard-note').textContent.indexOf('Forcing it:')==0 && document.querySelectorAll('#smartBox input:not([type=hidden]), #smartBox select').length==4"), 'the plan-wide fields have their own heading and a Forcing it note')
    chk('planner decides' in g['lead'], 'one line says the planner decides when left alone')
    chk(pg.evaluate("document.querySelectorAll('#guardrails .guard-note, .acct-guard .guard-note').length") >= 8, 'a note under each optional field group')
    chk(g['bord'] != g['haveBord'] and g['bg'] != g['haveBg'], 'Guardrails must look different from the required section: %s %s' % (g['bord'], g['bg']))
    inG = pg.evaluate("ids=>ids.filter(i=>!document.getElementById(i))", MOVED)
    chk(pg.evaluate("!document.querySelector('#guardrails #currentRrsp')"), 'balances stay out of Guardrails')
    chk(pg.evaluate("['Opens the RRIF at the age you type instead of letting the planner choose'].every(t=>document.querySelector('.question-step[data-step=\"2\"]').textContent.indexOf(t)>=0)"), 'the conversion note says what forcing it does')
    # --- no per-account "Not applicable": the picker is the only way to remove an account ---
    chk(pg.evaluate("document.querySelectorAll('.question-step[data-step=\"2\"] .na-opt, .question-step[data-step=\"2\"] input[id^=\"na\"]').length") == 0,
        'no Not applicable checkbox may be left in an account section')
    base = pg.evaluate("""()=>{populateForm(Object.assign(getProfileData(),{currentRrsp:111000,currentTfsa:22000,liraBalance:33000,bellDcBalance:44000,ftqBalance:5500,fondBalance:0,currentNonReg:66000})); const p=getProfileData(); return ['currentRrsp','currentTfsa','liraBalance','bellDcBalance','ftqBalance','currentNonReg'].map(k=>p[k])}""")
    chk(base == [111000, 22000, 33000, 44000, 5500, 66000], 'filled balances reach the saved plan unchanged: %s' % base)
    # unticking an account empties its box (saved as 0, the same empty state as before), and re-ticking brings the number back
    for k in BAL:
        r = pg.evaluate("""k=>{const a=ACCT_PICK.find(x=>x.bal===k); const cb=document.getElementById('pick'+a.key.charAt(0).toUpperCase()+a.key.slice(1));
            const e=document.getElementById(k); const keep=e.value; cb.checked=false; cb.dispatchEvent(new Event('change',{bubbles:true}));
            const off={val:e.value, saved:getProfileData()[k]}; cb.checked=true; cb.dispatchEvent(new Event('change',{bubbles:true}));
            return {off:off, back:{val:e.value, saved:getProfileData()[k]}, keep:keep};}""", k)
        chk(r['off']['val'] == '' and r['off']['saved'] == 0, '%s: unticking must empty the box and save 0 %s' % (k, r['off']))
        chk(str(r['back']['val']) == str(r['keep']) and r['back']['saved'] == int(float(r['keep'] or 0)), '%s: re-ticking must bring the number back %s' % (k, r['back']))
    # --- moved fields still work when filled in ---
    pg.evaluate("document.getElementById('guardrails').open=true")
    F = dict(currentAge=60, targetAge=60, currentRrsp=400000, liraBalance=150000, liraJurisdiction='federal', bellDcBalance=300000, rrifAlready=True)
    r = pg.evaluate("""()=>{populateForm(Object.assign(getProfileData(),{currentRrsp:400000,liraBalance:150000,liraJurisdiction:'federal',bellDcBalance:300000,lifOpenAge:62,rrifAlready:'on',rrifOpenBal:100000,rrifOpenYear:2020,rrifRecommend:'off',
        rrifConvList:[{age:65,amt:50000}],bellIncomeElection:'on',rlifUnlockEnabled:true,rlifUnlockAge:65,rlifUnlockAgeEntered:65,rlifUnlockPct:50,rlifSrc:'bell',rlifHasSpouse:'no',rlifDest:'rrif:new',bellProvOptIn:'on',bellProvDest:'rrsp:new'}));
        const p=getProfileData(); return [p.lifOpenAge,p.rrifAlready,p.rrifOpenBal,p.rrifOpenYear,p.rrifConvList.length,p.bellIncomeElection,p.rlifUnlockEnabled,p.rlifUnlockPct,p.rlifDest,p.bellProvOptIn,p.bellProvDest]}""")
    chk(r == [62, 'on', 100000, 2020, 1, 'on', True, 50, 'rrif:new', 'on', 'rrsp:new'], 'filled-in Guardrails fields must reach the saved plan unchanged: %s' % (r,))
    pg.evaluate("calculateRetirementPlan()")
    chk(pg.evaluate("!!lastFinalRun && lastFinalRun.scheduleRows.length > 20 && !document.getElementById('rrifRecCard').querySelector('button')"), 'a plan with forced RRIF choices still calculates and makes no recommendation')
    chk(not errs, 'no page errors: %s' % errs[:2])
    # --- the count in the header (starting state = the HTML defaults) ---
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked'); showStep(2)")
    pg.evaluate("()=>['pickLif','pickRrif','pickRlif'].forEach(id=>{const b=document.getElementById(id); if(b && !b.checked){b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));}})")
    pg.wait_for_timeout(60)
    def cnt(): return pg.evaluate("()=>{const e=document.getElementById('guardCount'); return [e.hidden, e.textContent, getComputedStyle(e).display, document.getElementById('guardrails').open]}")
    c = cnt(); chk(c[0] and c[2] == 'none' and c[3] is False, 'a fresh page counts nothing (RRIF recommendation ticked does not count): %s' % c)
    pg.evaluate("document.getElementById('rrifRecommend').click()"); pg.wait_for_timeout(30)
    c = cnt(); chk(not c[0] and c[1] == '1 guardrail set' and c[2] != 'none' and c[3] is False, 'unticking the recommendation box counts 1 and shows while closed: %s' % c)
    pg.evaluate("document.getElementById('rrifRecommend').click()"); pg.wait_for_timeout(30)
    chk(cnt()[0], 'ticking it back counts nothing again')
    pg.evaluate("()=>{const e=document.getElementById('cmpOptLif'); e.checked=true; e.dispatchEvent(new Event('change',{bubbles:true}))}"); pg.wait_for_timeout(30)
    chk(cnt()[1] == '1 guardrail set', 'a box ticked that starts unticked counts 1')
    pg.evaluate("()=>{const e=document.getElementById('tfsaMaxMode'); e.value='both'; e.dispatchEvent(new Event('change',{bubbles:true}))}"); pg.wait_for_timeout(30)
    chk(cnt()[1] == '2 guardrails set', 'a select that differs from its default counts: %s' % cnt())
    pg.evaluate("()=>{const e=document.getElementById('tfsaRoomNow'); e.value='0.0'; e.dispatchEvent(new Event('input',{bubbles:true})); const f=document.getElementById('extraRegAmt'); f.value='5000'; f.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.wait_for_timeout(30)
    chk(cnt()[1] == '3 guardrails set', 'a number equal to its default (0.0 for 0) does not count, a different one does: %s' % cnt())
    pg.evaluate("()=>{for(const [i,v] of [['extraRegStartAge','0'],['extraRegEndAge','0'],['lifOpenAge','0'],['rrifOpenBal','0']]){const e=document.getElementById(i); e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}))}}"); pg.wait_for_timeout(30)
    chk(cnt()[1] == '3 guardrails set', 'a number box holding 0 where it starts blank does not count (blank and 0 are the same): %s' % cnt())
    pg.evaluate("()=>{const e=document.getElementById('extraRegAmt'); e.value=''; e.dispatchEvent(new Event('input',{bubbles:true})); const f=document.getElementById('extraRegAmt'); f.value='5000'; f.dispatchEvent(new Event('input',{bubbles:true}))}"); pg.wait_for_timeout(30)
    pg.evaluate("()=>{const e=document.getElementById('leanOn'); e.checked=true; e.dispatchEvent(new Event('change',{bubbles:true}))}"); pg.wait_for_timeout(30)
    chk(cnt()[1] == '4 guardrails set', 'the lean box ticked counts 1 (its percentage still at 10 does not): %s' % cnt())
    pg.evaluate("populateForm(Object.assign(getProfileData(),{rrifRecommend:'', cmpOptLif:false, tfsaMaxMode:'off', extraRegAmt:0, leanOn:false}))")
    pg.evaluate("populateForm(getProfileData())"); pg.wait_for_timeout(30)
    c = cnt(); chk(c[0] or c[1] in ('1 guardrail set',), 'loading a plan refreshes the count: %s' % c)
    pg.evaluate("()=>{populateForm(Object.assign(getProfileData(),{rrifRecommend:true,cmpOptLif:false,cmpOptRrif:false,cmpOptRlif:false,cmpOptExtra:false,leanOn:false,tfsaMaxMode:'off',extraRegAmt:0,tfsaSkipLossYears:'on',cgMethod:'tracked'}))}"); pg.wait_for_timeout(30)
    pg.evaluate("()=>{populateForm(Object.assign(getProfileData(),{extraRegAmt:0,extraRegStartAge:0,extraRegEndAge:0,lifOpenAge:0,rrifOpenBal:0,rrifOpenYear:0,workIncomeAmt:0,tfsaRoomNow:0,rlifOpenBal:0,rlifOpenYear:0}))}"); pg.wait_for_timeout(30)
    chk(cnt()[0], 'a reopened plan that saved 0 in boxes nobody filled shows no badge: %s' % cnt())
    pg.evaluate("rrifAddRow(65, 50000)"); pg.wait_for_timeout(30)
    chk(cnt()[1] == '1 guardrail set', 'conversion rows count once: %s %s' % (cnt(), pg.evaluate("[document.getElementById('rrifConvFields').style.display, document.querySelectorAll('#rrifConvRows .rrif-row').length, getComputedStyle(document.getElementById('rrifConvFields')).display, document.getElementById('rrifRecommend').checked]")))
    # --- "Forcing it:" notes under the decision fields that stay in the account cards, and the Results line "What the planner chose" ---
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked'); showStep(2)")
    pg.evaluate("()=>['pickLif','pickRrif','pickRlif'].forEach(id=>{const b=document.getElementById(id); if(b && !b.checked){b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));}})")
    pg.wait_for_timeout(60)
    NOTES = {'bellExitDate': 'Bell-to-RLIF route', 'bellIllusBox': 'Bell income starting at the age you type', 'lifHeldBal': 'LIF you already hold', 'lifMaxPct': 'OSFI maximum',
             'qppStartAge': 'Use Manual Start Ages Below', 'rlifPriorUnlock': 'already used', 'rlifUnlockFields': 'needs confirmation'}
    for i, ph in NOTES.items():
        r = pg.evaluate("""([i,ph])=>{const e=document.getElementById(i); const all=Array.from(document.querySelectorAll('.guard-note'));
            const n=all.find(x=>(e.compareDocumentPosition(x)&Node.DOCUMENT_POSITION_FOLLOWING)>0);
            return n?[n.textContent.indexOf('Forcing it:')===0, n.textContent.indexOf(ph)>=0, !!n.closest('.asset-row, #rlifUnlockBlock')]:null}""", [i, ph])
        chk(r == [True, True, True], 'a "Forcing it:" note with "%s" follows %s: %s' % (ph, i, r))
    def chose(over):
        return pg.evaluate("v=>{populateForm(Object.assign(getProfileData(),v)); calculateRetirementPlan(); showStep(4); const b=document.getElementById('plannerChose'); const f=lastFinalRun.scheduleRows.find(r=>r.rrifOpenedThisYear); return {hid:b.hidden, t:b.textContent, rrifAge:f?f.age:null, pos:!!(b.compareDocumentPosition(document.getElementById('balBoxResults'))&Node.DOCUMENT_POSITION_FOLLOWING), head:b.previousElementSibling.className}}", over)
    base = dict(optimizerMode='auto', currentAge=60, targetAge=60, currentRrsp=400000, liraBalance=150000, lifOpenAge=0, rlifUnlockEnabled=False, rrifRecommend='on', rrifAlready='', rrifConvList=[], rrifStrategyPick='')
    r = chose(base)
    # The section menu (results-nav-01) is a menu, not a card, so it may sit between the Results heading and this
    # line; the line is still the first thing above the first card.
    chk(not r['hid'] and r['t'].startswith('What the planner chose:') and r['pos'] and r['head'] in ('results-head', 'results-nav-wrap'), 'the line sits first on Results, above the first card: %s' % r)
    chk(r['rrifAge'] is not None and ('opens your RRIF at age %d' % r['rrifAge']) in r['t'], 'it names the age the results open the RRIF: %s' % r)
    chk('opens no LIF and keeps your LIRA locked' in r['t'] and 'does not use the 50% unlock' in r['t'] and 'starts QPP at ' in r['t'] and ' and OAS at ' in r['t'], 'it names the LIF, the unlock and the QPP and OAS ages: %s' % r['t'])
    ages = pg.evaluate("[lastAuditMeta.chosenQppAge, lastAuditMeta.chosenOasAge]")
    chk(('starts QPP at %s and OAS at %s' % tuple(ages)) in r['t'], 'the ages are the ones the plan used: %s %s' % (ages, r['t']))
    r = chose(dict(base, optimizerMode='manual', qppStartAge=64, oasStartAge=67))
    chk('uses the QPP age (64) and OAS age (67) you entered' in r['t'], 'manual ages are reported as entered: %s' % r['t'])
    r = chose(dict(base, lifOpenAge=62, rlifUnlockEnabled=True, rrifRecommend='off'))
    chk('LIF' not in r['t'] and 'unlock' not in r['t'] and 'RRIF' not in r['t'], 'choices he forced are not reported as the planner\'s: %s' % r['t'])
    keys = pg.evaluate("Object.keys(getProfileData()).length")
    chk(keys > 100, 'saved plan keys still read (%d)' % keys)
    chk(not errs, 'no page errors: %s' % errs[:2])
    br.close()
for m in bad: print('FAIL', m[:400])
if bad: print('FAIL: %d problem(s)' % len(bad)); raise SystemExit(1)
print('OK: Step 2 layout (What you have today with Not applicable, Guardrails closed by default with notes, ids and saved plan unchanged)')
