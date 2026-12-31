#!/usr/bin/env python3
"""Regression: the Bell DC counts in the plan as deferred and transfer-out only (v39, 2026-12-30).

Rob's decision on December 30, 2026: the Bell DC counts in the strategy as transfer-out only, and the "Planning
estimate with Bell income assumptions" section comes off the Money page until Bell's own rules arrive. This test
pins that, with synthetic figures only (public repo), zero growth.

1. The retired section is gone: no box, no switch, no start-age field, no note, and no estimate wording anywhere.
2. No plan can model in-plan Bell income, including a saved plan that still carries the retired bellIllusMode
   'income' / bellIllusAge fields: Bell pays nothing, owes no minimum, and its balance stays deferred.
3. The deferred case itself is unchanged: the same shortfall, the same deferred balance beside it, the same headline,
   and the second case in the panel is the same forecast rather than an estimate.
4. The transfer-out paths still work: the provisional Bell->RLIF unlock still runs, and a confirmed dated route still
   moves the money.
5. The retired fields are not written back into a saved plan, and the exports carry no estimate columns.

Run: python3 scripts/test_bell_illustration.py   (needs: pip install playwright).
WHEN THIS GOES RED: grep "bellIllusBox", "bellIllusMode", "bellIllusCard", "bellProvOptIn" in index.html.
"""
import os, datetime
from playwright.sync_api import sync_playwright

Y = datetime.date.today().year
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=1500, currentAge=60, targetAge=60,
 currentRrsp=0, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=150000, contribNonReg=0, nonRegYieldPct=0, nonRegCapitalGainsPct=0, liraBalance=0, fedDcBalance=0,
 bellDcBalance=300000, contribBellDc=0, contribLira=0, ftqBalance=0, ownPensionAnnual=0, otherIncOn=False, otherIncAmt=0, inflationMode='none', returnPre=0, returnPost=0,
 returnModel='flat', lifeExpectancy=90, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0, oasMonthlyAmt=0,
 gisOn='off', lifMaxPct=0, tfsaSkipLossYears='off', rrifAlready='off', rrifConvList=[], bellExitConfirmed='', bellExitDate='', rlifUnlockEnabled=False, rlifUnlockPct=0,
 bellProvOptIn='', bellProvDest='')
JS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun, B=lastBellRuns, c=r.bellCmp;
 const rows=x=>x.scheduleRows.map(w=>({age:w.age,bd:w.bellDraw||0,bmin:w.lockMinBell||0,bbal:w.simBellBal,ass:w.bellIncAssumed||0}));
 const q=id=>document.getElementById(id);
 return {rows:rows(r), cons:B?rows(B.conservative):null, ill:B&&B.illus?rows(B.illus):null, prov:B&&B.prov?rows(B.prov):null,
  provXf:B&&B.prov?B.prov.acctTransfers.map(t=>t.kind):[], xf:r.acctTransfers.map(t=>({kind:t.kind,age:t.age,amount:t.amount})),
  illOn:!!(r.bellIllus&&r.bellIllus.on), cmp:c, hero:q('heroSummary').textContent, card:q('bellIllusCard').textContent,
  saved:getProfileData(), dateRoute:!!(c&&c.realRoute)}}"""
bad = []
def chk(c, m):
    if not c: bad.append(m)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")
    run = lambda o: pg.evaluate(JS, [o])

    # --- 1. the retired section is gone from the page ---
    for gone in ('bellIllusBox', 'bellIllusMode', 'bellIllusAge', 'bellIllusNote'):
        chk(pg.evaluate("id=>!document.getElementById(id)", gone), 'retired element still on the page: %s' % gone)
    chk(pg.evaluate("()=>document.documentElement.outerHTML.indexOf('Planning estimate with Bell income assumptions')<0"),
        'the estimate wording must be gone from the page')
    chk(pg.evaluate("()=>{const r=document.getElementById('bellDcBalance').closest('.asset-row'); return r.textContent.indexOf('Bell, by phone, December 30, 2026')>=0}"),
        'the Bell card must keep the December 30, 2026 phone-call note')

    # --- 2. no plan can model in-plan Bell income, including a legacy saved plan ---
    a = run(dict(BASE))
    chk(all(r['bd'] == 0 and r['bmin'] == 0 and abs(r['bbal'] - 300000) < 1 for r in a['rows']),
        'deferred: Bell must pay nothing, owe no minimum and keep its balance')
    chk(not a['illOn'], 'the forecast must never be an in-plan Bell income estimate')
    old = run(dict(BASE, bellIllusMode='income', bellIllusAge=65))
    chk(old['rows'] == a['rows'], 'a legacy saved estimate switch must change nothing: %s' % [r for r in old['rows'] if r['bd'] or r['ass']][:2])
    chk(not old['illOn'] and old['ill'] == old['cons'], 'the second case must be the same deferred forecast, not an estimate')
    chk('bellIllusMode' not in old['saved'] and 'bellIllusAge' not in old['saved'], 'the retired fields must not be written back into a saved plan')

    # --- 3. the deferred case is unchanged ---
    short = a['cmp']['conservative']['short']
    chk(a['cmp']['conservative']['shortAge'] is not None, 'deferred: expected a shortfall')
    chk(short and abs(short['bellBalance'] - 300000) < 1 and short['bellDraw'] == 0, 'the deferred balance must sit beside the shortfall %s' % short)
    chk('Spendable income falls short at age %d' % short['age'] in a['hero'] and 'Money runs out' not in a['hero'], 'headline wording: %s' % a['hero'][:120])
    chk('funded none of the spending' in a['card'] and '$300,000' in a['card'], 'the shortfall explanation must keep the deferred balance: %s' % a['card'][:300])
    chk('Bell pays nothing directly' in a['card'], 'the panel must say Bell pays nothing directly in this case')
    chk('Planning estimate' not in a['card'] and 'Not modelled' in a['card'], 'the panel must carry no estimate column: %s' % a['card'][:400])
    for w in ('Bell Retirement Income', 'Not modelled', 'Deferral', 'Annuity'):
        chk(w in a['card'], 'the panel lacks %r' % w)

    # --- 4. transfer-out still works: the provisional unlock, and a confirmed dated route ---
    RLIF = dict(rlifUnlockEnabled=True, rlifUnlockAge=62, rlifUnlockAgeEntered=62, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no')
    pr = run(dict(BASE, bellProvOptIn='on', bellProvDest='rrsp:new', **RLIF))
    chk(pr['prov'] is not None and 'to-rlif' in pr['provXf'], 'the provisional Bell->RLIF unlock must still run: %s' % pr['provXf'])
    chk(pr['rows'] == run(dict(BASE, **RLIF))['rows'], 'the provisional scenario must not change the main forecast')
    dr = run(dict(BASE, bellExitConfirmed='on', bellExitDate='2027-06-01', rlifDest='rrsp:new', **RLIF))
    chk(dr['dateRoute'], 'a confirmed dated Bell route must still be recognised')
    chk(all(r['bd'] == 0 for r in dr['rows']), 'the dated route must never add assumed in-plan Bell draws')
    # the route's own money movement (which accounts, which year, the 60-day rule) is pinned by scripts/test_rlif_route.py

    # --- 5. exports carry no estimate columns ---
    ex = pg.evaluate("({csv:buildScheduleCsv('summary').split('\\n')[0], audit:buildAuditExportText()})")
    chk('Bell' not in ex['csv'], 'the CSV must carry no Bell estimate columns: %s' % ex['csv'][:160])
    chk('"modelled": true' not in ex['audit'], 'the audit export must not claim a modelled Bell estimate')
    chk(not errs, 'page errors: %s' % errs[:3])

if bad:
    print('FAIL (%d):' % len(bad)); [print(' -', m) for m in bad]; raise SystemExit(1)
print('PASS: the Bell DC is deferred and transfer-out only; the in-plan income estimate is retired')
