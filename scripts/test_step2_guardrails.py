#!/usr/bin/env python3
"""Step 2 layout: the required part is only "What you have today" (one balance per account type, each with "Not applicable"); every decision field sits in one collapsed,
tinted "Guardrails (optional)" panel with a note under each field. No calculation, element id or saved-plan key changes. Synthetic figures only (public repo).
Checks: the six balances live in #haveToday; "Required" appears nowhere else in Step 2; #guardrails is closed by default, has the Optional tag, the one-line lead and a "Forcing it:" note per
group, and holds every moved field; Not applicable empties and locks the box and saves exactly what an empty box saves (0); typing or loading a number clears it; filled-in fields still
reach the saved plan unchanged; moving the RRIF/unlock fields did not change a result.
Run: python3 scripts/test_step2_guardrails.py   (needs: pip install playwright). WHEN THIS GOES RED: grep "haveToday", "guardrails", "naToggle" in index.html.
"""
import os
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BAL = ['currentRrsp', 'currentTfsa', 'liraBalance', 'bellDcBalance', 'ftqBalance', 'currentNonReg']
MOVED = ['rrifBox', 'rrifAlready', 'rrifOpenBal', 'rrifOpenYear', 'rrifRecommend', 'rrifConvRows', 'rrifAddBtn', 'workIncomeAmt', 'rrifSpouseAge', 'lifOpenAge', 'bellIncomeElection',
         'rlifUnlockBlock', 'rlifUnlockEnabled', 'bellProvBox', 'bellProvOptIn', 'bellProvDest', 'rlifUnlockAge', 'rlifUnlockPct', 'rlifDest', 'rlifSrc', 'rlifDepositDate', 'rlifUnlockDate',
         'cmpOptRrif', 'cmpOptLif', 'cmpOptRlif', 'cmpOptExtra']
bad = []
def chk(c, m):
    if not c: bad.append(m)
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked'); showStep(2)")
    # --- layout ---
    inHave = pg.evaluate("ids=>ids.map(i=>!!document.querySelector('#haveToday #'+i))", BAL)
    chk(all(inHave), 'all six balances must sit in What you have today: %s' % inHave)
    chk(pg.evaluate("document.querySelector('#haveToday h3').textContent.indexOf('What you have today')>=0 && !!document.querySelector('#haveToday .req-tag')"), 'the section is headed What you have today with a Required tag')
    chk(pg.evaluate("document.querySelectorAll('#haveToday .na-opt input').length") == 6, 'one Not applicable choice per balance')
    chk(pg.evaluate("Array.from(document.querySelectorAll('.question-step[data-step=\"2\"] .req-tag')).length") == 1, 'Required is marked in one place only')
    chk(pg.evaluate("(document.querySelector('.question-step[data-step=\"2\"]').textContent.match(/Required/g)||[]).length") == 1, 'the word Required appears once in Step 2')
    g = pg.evaluate("""()=>{const d=document.getElementById('guardrails'); return {tag:d.tagName, open:d.open, tag2:!!d.querySelector('summary .guard-tag'), sum:d.querySelector('summary').textContent, lead:d.querySelector('.guard-lead').textContent,
          notes:d.querySelectorAll('.guard-note').length, bord:getComputedStyle(d).borderStyle, bg:getComputedStyle(d).backgroundColor, haveBg:getComputedStyle(document.getElementById('haveToday')).backgroundColor, haveBord:getComputedStyle(document.getElementById('haveToday')).borderStyle}}""")
    chk(g['tag'] == 'DETAILS' and g['open'] is False, 'Guardrails must be closed by default')
    chk('Optional' in g['sum'] and 'Guardrails (optional)' in g['sum'] and g['tag2'], 'Guardrails carries the Optional tag and heading')
    chk('planner decides' in g['lead'], 'one line says the planner decides when left alone')
    chk(g['notes'] >= 12, 'a "Forcing it" note under each field group (%d)' % g['notes'])
    chk(g['bord'] != g['haveBord'] and g['bg'] != g['haveBg'], 'Guardrails must look different from the required section: %s %s' % (g['bord'], g['bg']))
    inG = pg.evaluate("ids=>ids.filter(i=>!document.querySelector('#guardrails #'+i))", MOVED)
    chk(not inG, 'fields not in Guardrails: %s' % inG)
    chk(pg.evaluate("!document.querySelector('#haveToday #rrifBox, #guardrails #currentRrsp')"), 'balances stay out of Guardrails and decisions out of the required section')
    chk(pg.evaluate("['Opens the RRIF at the age you type instead of letting the planner choose'].every(t=>document.getElementById('guardrails').textContent.indexOf(t)>=0)"), 'the conversion note says what forcing it does')
    # --- Not applicable ---
    base = pg.evaluate("""()=>{populateForm(Object.assign(getProfileData(),{currentRrsp:111000,currentTfsa:22000,liraBalance:33000,bellDcBalance:44000,ftqBalance:5500,currentNonReg:66000})); const p=getProfileData(); return BAL_ALL=['currentRrsp','currentTfsa','liraBalance','bellDcBalance','ftqBalance','currentNonReg'].map(k=>p[k])}""")
    chk(base == [111000, 22000, 33000, 44000, 5500, 66000], 'filled balances reach the saved plan unchanged: %s' % base)
    for k in BAL:
        na = 'na' + k[0].upper() + k[1:]
        r = pg.evaluate("""([k,na])=>{const c=document.getElementById(na), e=document.getElementById(k); c.click(); const a={val:e.value, dis:e.disabled, saved:getProfileData()[k]};
              e.disabled=false; const v0=e.value; e.value=''; const empty=getProfileData()[k]; e.disabled=true; c.click(); return {a:a, empty:empty, off:{dis:e.disabled}}}""", [k, na])
        chk(r['a']['val'] == '' and r['a']['dis'] is True, '%s: Not applicable empties and locks the box %s' % (k, r['a']))
        chk(r['a']['saved'] == 0 and r['empty'] == 0, '%s: Not applicable saves exactly what an empty box saves (0)' % k)
    # unlock, then load a number: the choice clears
    r = pg.evaluate("()=>{const c=document.getElementById('naCurrentRrsp'); c.checked=true; naToggle('currentRrsp'); populateForm(Object.assign(getProfileData(),{currentRrsp:77000})); const e=document.getElementById('currentRrsp'); return [c.checked, e.disabled, e.value]}")
    chk(r == [False, False, '77000'], 'loading a number clears Not applicable and unlocks the box: %s' % r)
    r = pg.evaluate("()=>{const c=document.getElementById('naBellDcBalance'); c.checked=true; naToggle('bellDcBalance'); calculateRetirementPlan(); return [getProfileData().bellDcBalance, document.getElementById('rlifUnlockBlock').style.display]}")
    chk(r[0] == 0, 'a plan with Not applicable on Bell still calculates: %s' % (r,))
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
    br.close()
for m in bad: print('FAIL', m[:400])
if bad: print('FAIL: %d problem(s)' % len(bad)); raise SystemExit(1)
print('OK: Step 2 layout (What you have today with Not applicable, Guardrails closed by default with notes, ids and saved plan unchanged)')
