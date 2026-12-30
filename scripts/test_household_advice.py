#!/usr/bin/env python3
"""Household recommendations (2026-12-30).

The household view now opens with "What to do, in order": the pension split the optimiser kept (with its dollars),
each person's QPP and OAS start age, what happens at the first death, a fix line when someone runs short, and the
spending split, which the planner never changes on its own. Every line is read from the plans the household view
already ran; this test checks the lines match those numbers and that a shortfall produces a fix line.

Synthetic figures only (public repo). Run: python3 scripts/test_household_advice.py
WHEN THIS GOES RED: grep "hhAdviceHtml" in index.html.
"""
import os, re, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad, notes = [], []


def chk(c, m):
    if not c:
        bad.append(m)


SETUP = """(c)=>{
  const m=document.getElementById('calcMode'); m.value='couple'; m.dispatchEvent(new Event('change',{bubbles:true}));
  showStep(2);
  const p=Object.assign(getProfileData(),{id:'synthetic-household',name:'Synthetic only',calcMode:'couple',alreadyRetired:false,
    currentAge:61,targetAge:65,lifeExpectancy:90,spendAmount:6000,spendFrequency:'monthly',currentRrsp:600000,currentTfsa:150000,
    currentNonReg:50000,ftqBalance:0,qppMonthlyAmt:0,oasMonthlyAmt:0,gisOn:'off',bellDcBalance:0,contribBellDc:0,liraBalance:0,
    returnModel:'deterministic',rlifUnlockEnabled:false}, c||{});
  populateForm(p);
  hhEnsureSpouse();
  HH.spouse = Object.assign({}, HH.spouse, {currentAge:59,targetAge:64,lifeExpectancy:92,currentRrsp:200000,currentTfsa:300000,
    currentNonReg:0,spendAmount:0});
  HH.visited = true;
  hhCalculate('house');
}"""


def money(v):
    return '${:,}'.format(int(round(v)))


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width':420,'height':1000}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    pg.evaluate(SETUP); pg.wait_for_timeout(600)
    res = pg.evaluate("""()=>{
        const el=document.querySelector('.hh-advice');
        return {present:!!el, text: el? el.innerText.replace(/\\s+/g,' ') : '',
                items: el? [...el.querySelectorAll('li')].map(li=>li.innerText.replace(/\\s+/g,' ')) : [],
                pis: HH.pisInfo, roll: HH.rollInfo ? {year:HH.rollInfo.year, amount:HH.rollInfo.amount, pct:HH.rollInfo.pct, age:HH.rollInfo.age} : null,
                q:{me:HH.plans.me.q, o:HH.plans.me.o, sq:HH.plans.sp.q, so:HH.plans.sp.o}, share:Math.round(HH.shareMe)};}""")
    chk(res['present'], 'the household view must open with the recommendation card')
    txt = res['text']
    chk(len(res['items']) >= 4, 'the card should list the household steps, got %d' % len(res['items']))
    chk(not re.search(r'NaN|undefined|Infinity', txt), 'the card: no NaN/undefined')

    # Pension splitting: the line must carry the optimiser's own numbers, or say it is not worth it.
    pis = res['pis'] or {}
    if pis.get('saved', 0) > 50:
        chk('pension income' in txt.lower(), 'a pension split worth doing must be recommended')
        chk(money(pis['saved']) in txt, 'the split line must carry the tax saved (%s): %r' % (money(pis['saved']), txt[:300]))
        chk(str(pis['years']) in txt, 'the split line must say for how many years')
    else:
        chk('would not lower your tax' in txt, 'when splitting does not help, the card must say so')

    # Start ages: both people, with the ages their plans actually chose.
    q = res['q']
    chk('start QPP at %d and OAS at %d' % (q['me'], q['o']) in txt, 'the card must state your QPP and OAS start ages: %r' % txt[:400])
    chk('start QPP at %d and OAS at %d' % (q['sq'], q['so']) in txt, 'the card must state your spouse\'s QPP and OAS start ages: %r' % txt[:400])

    # First death: the year and the amount the rollover run produced.
    roll = res['roll']
    chk(roll, 'the rollover should be modelled by default')
    if roll:
        chk(str(roll['year']) in txt, 'the first-death line must name the year')
        chk(money(roll['amount']) in txt, 'the first-death line must carry the amount that passes (%s)' % money(roll['amount']))
        chk(str(roll['pct']) + '%' in txt, 'the first-death line must say the survivor\'s share of spending')

    # The spending split is named and explicitly left to them.
    chk(str(res['share']) + '%' in txt, 'the card must state the current spending split')
    chk('never changes that on its own' in txt, 'the card must say the split is theirs to set')

    # A shortfall must produce a fix line naming the person and the age.
    pg.evaluate(SETUP, {'currentRrsp': 60000, 'currentTfsa': 20000, 'currentNonReg': 0, 'spendAmount': 9000}); pg.wait_for_timeout(600)
    res2 = pg.evaluate("""()=>{const el=document.querySelector('.hh-advice'); return {text: el? el.innerText.replace(/\\s+/g,' ') : '', items: el? [...el.querySelectorAll('li')].map(li=>li.innerText.replace(/\\s+/g,' ')) : []};}""")
    fix = [x for x in res2['items'] if x.upper().startswith('FIX')]
    chk(fix, 'a household that runs short must get a fix line: %r' % res2['text'][:300])
    if fix:
        chk(re.search(r'from age \d+', fix[0]), 'the fix line must say from which age: %r' % fix[0])
        chk('smaller share' in fix[0], 'the fix line must name the levers: %r' % fix[0])
    notes.append('fix: %s' % (fix[0][:120] if fix else 'none'))

    chk(not errs, 'no page errors: %s' % errs[:3])
    br.close()

for n in notes:
    print('NOTE:', n)
if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' -', b)
    raise SystemExit(1)
print('all household advice checks passed')
