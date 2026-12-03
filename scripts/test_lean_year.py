#!/usr/bin/env python3
"""Lower spending after a losing year (recipe 21 in docs/common-edits.md).
Checks: Life events ticked 'skip in a lean year' are dropped and count toward the cut (only with the option on); spending is cut only in the year after a negative return (and never in year one); off or positive returns never cut;
the checkbox shows its fields and the reduced amount; with an expense list the lean-year total is flagged
until it fits the reduced target; the option and lean amounts survive saving and loading; household mode ignores it; results note.
Run: python3 scripts/test_lean_year.py   (needs: pip install playwright). CI runs it (Checks workflow).
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ((' ' + str(info)) if (info and not ok) else ''))
    if not ok: fails.append(name)

BASE = dict(calcMode='single', currentAge=66, alreadyRetired=True, targetAge=66, spendFrequency='monthly', spendAmount=4000,
    currentRrsp=900000, contribRrsp=0, currentTfsa=100000, contribTfsa=0, currentNonReg=0, contribNonReg=0, liraBalance=0, fedDcBalance=0, bellDcBalance=0, ftqBalance=0,
    ownPensionAnnual=0, inflationMode='none', returnPre=4, returnPost=4, returnModel='flat', lifeExpectancy=80, livesAlone='yes', events=[], recurringEvents=[],
    extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=1000, cppMonthlyAmt=1000, oasMonthlyAmt=740, gisOn='off')
RUN = """([o])=>{ const p=Object.assign(getProfileData(),o); const r=runSimulation(p,65,65,getTaxRules(),false);
  return r.scheduleRows.slice(0,5).map(x=>({age:x.age,cut:x.leanCut||0,t:x.targetSpend,saved:x.leanSaved||0,ev:x.eventTotalThisYear||0})) }"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort()); pg.route('http**', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")

    # engine
    rows = pg.evaluate(RUN, [dict(BASE, returnPost=-2, leanOn='on', leanPct=10)])
    check('no cut in the first plan year', rows[0]['cut'] == 0 and abs(rows[0]['t'] - 48000) < 1, rows[0])
    check('cut in the year after a losing year', all(abs(r['cut'] - 0.1) < 1e-9 and abs(r['t'] - 43200) < 1 for r in rows[1:]), rows)
    check('saved amount reported', abs(rows[1]['saved'] - 4800) < 1, rows[1])
    rows = pg.evaluate(RUN, [dict(BASE, returnPost=4, leanOn='on', leanPct=10)])
    check('positive returns never cut', all(r['cut'] == 0 for r in rows), rows)
    rows = pg.evaluate(RUN, [dict(BASE, returnPost=-2, leanOn='off', leanPct=10)])
    check('option off never cuts', all(r['cut'] == 0 and abs(r['t'] - 48000) < 1 for r in rows), rows)
    rows = pg.evaluate("""()=>{ const p=Object.assign(getProfileData(),%s,{returnModel:'custom',customSeqType:'bear',customFallbackReturn:4.5,returnPost:4,leanOn:'on',leanPct:10});
        const r=runSimulation(p,65,65,getTaxRules(),false); return r.scheduleRows.slice(0,5).map(x=>[x.age,x.rate,x.leanCut||0]) }""" % __import__('json').dumps(BASE))
    # whichever sequence the page uses, a cut year must always follow a negative year and a non-cut year must follow a non-negative one
    ok = all((rows[i][2] > 0) == (rows[i - 1][1] < 0) for i in range(1, len(rows))) and rows[0][2] == 0
    check('cut years follow losing years exactly (bear sequence)', ok, rows)
    rows = pg.evaluate(RUN, [dict(BASE, returnPost=-2, leanOn='on', leanPct=10, calcMode='couple')])
    check('household mode ignores the rule', all(r['cut'] == 0 for r in rows), rows)

    # UI: checkbox, reduced amount
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate("""()=>{ document.getElementById('spendAmount').value='4000'; const c=document.getElementById('leanOn'); c.checked=true; c.dispatchEvent(new Event('change',{bubbles:true})); }""")
    check('fields appear when ticked', pg.evaluate("!document.getElementById('leanFields').hidden"))
    t = pg.evaluate("document.getElementById('leanLine').innerText")
    check('reduced amount shown', '$3,600' in t and '$4,000' in t, t)

    # expense list: flagged until the lean amounts fit
    pg.evaluate("""()=>{ EXP={on:true,freq:'monthly',items:[{name:'Rent',amount:2000,freq:'monthly',pct:null,lean:null},{name:'Food',amount:1000,freq:'monthly',pct:null,lean:null},{name:'Fun',amount:1000,freq:'monthly',pct:null,lean:null}]}; expSync(); }""")
    fl = pg.evaluate("document.getElementById('leanFlag').innerText")
    check('flag shown while lean amounts do not fit', 'Lean-year check' in fl and '$400' in fl, fl)
    pg.evaluate("leanFillSaved()")
    fl = pg.evaluate("document.getElementById('leanFlag').innerText")
    check('flag clears once lean amounts fit', '✓' in fl, fl)
    pg.evaluate("""()=>{ EXP.items[2].lean=1000; leanUi(); }""")
    check('flag returns when a lean amount is too high', 'Lean-year check' in pg.evaluate("document.getElementById('leanFlag').innerText"))
    # expense sheet shows a lean column and the same flag
    pg.evaluate("openExpenses()")
    check('lean column in the expense list', pg.evaluate("document.querySelectorAll('#expList .el').length") >= 3)
    check('flag inside the expense list', not pg.evaluate("document.getElementById('expLeanNote').hidden"))
    pg.evaluate("expCancel()")

    # save and load
    prof = pg.evaluate("JSON.parse(JSON.stringify(getProfileData()))")
    check('profile carries the option and lean amounts', prof.get('leanOn') == 'on' and prof.get('leanPct') == 10 and prof['expenseItems'][2].get('lean') == 1000, (prof.get('leanOn'), prof.get('expenseItems')))
    pg.evaluate("""()=>{ document.getElementById('leanOn').checked=false; document.getElementById('leanPct').value=25; EXP={on:false,freq:'monthly',items:[]}; }""")
    pg.evaluate("(p)=>populateForm(p)", prof)
    check('populateForm restores the option', pg.evaluate("document.getElementById('leanOn').checked") is True and pg.evaluate("document.getElementById('leanPct').value") == '10' and pg.evaluate("EXP.items[2].lean") == 1000)

    # results note
    pg.evaluate("""(o)=>{ const p=Object.assign(getProfileData(),o); const run=runSimulation(p,65,65,getTaxRules(),true); leanRender(p,run); }""", dict(BASE, returnPost=-2, leanOn='on', leanPct=10))
    note = pg.evaluate("document.getElementById('leanResultBox').innerText")
    check('results note counts the cut years', 'cut by up to 10%' in note and 'years' in note, note)


    # Life events ticked "skip in a lean year": dropped in the lean year, the money counts toward the cut first; only with the option on
    EVR = """([o])=>{ const p=Object.assign(getProfileData(),o); const r=runSimulation(p,65,65,getTaxRules(),false);
      return r.scheduleRows.slice(0,3).map(x=>({age:x.age,cut:x.leanCut||0,t:x.targetSpend,ev:x.eventTotalThisYear||0,sk:(x.leanSkipped||[]).map(e=>e.name)})) }"""
    big = [{'name': 'Trip', 'amount': 20000, 'age': 67, 'month': 1, 'pct': None, 'skipLean': True}]
    rows = pg.evaluate(EVR, [dict(BASE, returnPost=-2, leanOn='on', leanPct=10, events=big)])
    check('skipped event dropped in the lean year', rows[1]['ev'] == 0 and rows[1]['sk'] == ['Trip'], rows)
    check('big skipped event covers the cut (no spending cut)', rows[1]['cut'] == 0 and abs(rows[1]['t'] - 48000) < 1, rows)
    small = [dict(big[0], amount=2000)]
    rows = pg.evaluate(EVR, [dict(BASE, returnPost=-2, leanOn='on', leanPct=10, events=small)])
    check('small skipped event reduces the cut', abs(rows[1]['t'] - (48000 - 2800)) < 1, rows)
    rows = pg.evaluate(EVR, [dict(BASE, returnPost=-2, leanOn='off', leanPct=10, events=big)])
    check('skip has no effect when the option is off', rows[1]['ev'] > 0 and rows[1]['sk'] == [], rows)
    rows = pg.evaluate(EVR, [dict(BASE, returnPost=-2, leanOn='on', leanPct=10, events=[dict(big[0], skipLean=False)])])
    check('unticked event is kept', rows[1]['ev'] > 0 and abs(rows[1]['t'] - 43200) < 1, rows)
    rows = pg.evaluate(EVR, [dict(BASE, returnPost=4, leanOn='on', leanPct=10, events=big)])
    check('skip only in a lean year', rows[1]['ev'] > 0, rows)
    rec = [{'name': 'Condo', 'amount': 6000, 'startAge': 66, 'endAge': 70, 'month': 1, 'pct': None, 'skipLean': True}]
    rows = pg.evaluate(EVR, [dict(BASE, returnPost=-2, leanOn='on', leanPct=10, recurringEvents=rec)])
    check('recurring event skipped in lean years only', rows[0]['ev'] > 0 and rows[1]['ev'] == 0 and rows[1]['sk'] == ['Condo'], rows)
    # UI: checkbox on each event card, hidden until the option is ticked, saved and restored
    check('skip box on event cards', pg.evaluate("!!document.getElementById('event1SkipLean') && !!document.getElementById('recur1SkipLean')"))
    pg.evaluate("()=>{ document.getElementById('leanOn').checked=false; leanUi(); }")
    check('skip box hidden while the option is off', pg.evaluate("document.getElementById('event1SkipLean').closest('label').style.display") == 'none')
    pg.evaluate("()=>{ document.getElementById('leanOn').checked=true; leanUi(); document.getElementById('event1SkipLean').checked=true; }")
    check('skip box shown while the option is on', pg.evaluate("document.getElementById('event1SkipLean').closest('label').style.display") == 'flex')
    check('skipLean collected', pg.evaluate("collectEvents()[0].skipLean") is True)
    pg.evaluate("()=>{ populateEvents([{name:'X',amount:1,age:70,month:1,skipLean:false}]); }")
    check('skipLean restored', pg.evaluate("document.getElementById('event1SkipLean').checked") is False)
    pg.evaluate("""(o)=>{ const p=Object.assign(getProfileData(),o); leanRender(p, runSimulation(p,65,65,getTaxRules(),true)); }""", dict(BASE, returnPost=-2, leanOn='on', leanPct=10, events=big))
    note = pg.evaluate("document.getElementById('leanResultBox').innerText")
    check('results list the skipped event as money not spent', 'Events skipped in lean years' in note and 'Trip' in note, note)

    # French (Quebec planner only)
    if pg.evaluate("!!(window.QCRP_I18N && QCRP_I18N.toggle)"):
        pg.evaluate("""()=>{ document.getElementById('leanOn').checked=true; leanUi(); if (QCRP_I18N.lang!=='fr') QCRP_I18N.toggle(); leanUi(); leanRender(Object.assign(getProfileData(),{leanOn:'on',leanPct:10}), runSimulation(Object.assign(getProfileData(),%s,{returnPost:-2,leanOn:'on',leanPct:10}),65,65,getTaxRules(),true)); }""" % __import__('json').dumps(BASE))
        pg.evaluate("(o)=>{ const p=Object.assign(getProfileData(),o); leanRender(p, runSimulation(p,65,65,getTaxRules(),true)); }", dict(BASE, returnPost=-2, leanOn='on', leanPct=10, events=[{'name': 'Trip', 'amount': 20000, 'age': 67, 'month': 1, 'pct': None, 'skipLean': True}]))
        txt = pg.evaluate("document.getElementById('leanBox').innerText + ' ' + document.getElementById('leanResultBox').innerText + ' ' + document.getElementById('eventCard1').innerText")
        eng = [w for w in ['Lower spending after', 'Cut everyday spending', 'In a lean year', 'instead of', 'Lean-year check', 'per month', 'Cut every expense', 'Lower-spending rule', 'years (the year', 'Edit expense list', 'Events skipped', 'Skip it if'] if w in txt]
        check('French has no English left in the lean-year box', 'Réduire les dépenses après une année de pertes' in txt and not eng, (eng, txt[:400]))
        pg.evaluate("if (QCRP_I18N.lang==='fr') QCRP_I18N.toggle()")
    check('no page errors', not errs, errs)
    br.close()

print('FAIL: ' + ', '.join(fails) if fails else 'OK: lower spending after a losing year')
sys.exit(1 if fails else 0)
