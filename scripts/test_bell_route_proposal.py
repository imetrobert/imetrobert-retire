#!/usr/bin/env python3
"""The planner decides the Bell exit and the RLIF dates itself (2026-12-30).

Robert's ruling: he does not want to be asked for the exit date, the RLIF deposit date or the unlock date. The planner
proposes when to leave Bell from his retirement year, calculates the first-deposit and unlock dates from the federal
rules (the calendar year he turns 55, and the 60-day window from the first deposit), states the minimum age instead of
asking for one, and takes the spouse answer from the household setup. It still fails closed when setup data is missing.

Synthetic figures only (public repo), zero growth. Run: python3 scripts/test_bell_route_proposal.py (needs playwright).
WHEN THIS GOES RED: grep "bellRouteProposal", "routeTiming", "proposed by the planner" in index.html.
"""
import os, datetime
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
Y = datetime.date.today().year
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=2500, currentAge=60, targetAge=60,
 currentRrsp=200000, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=0, contribNonReg=0, nonRegYieldPct=0, nonRegCapitalGainsPct=0,
 liraBalance=0, fedDcBalance=0, bellDcBalance=300000, contribBellDc=0, contribLira=0, ftqBalance=0, ownPensionAnnual=0, otherIncOn=False, otherIncAmt=0,
 inflationMode='none', returnPre=0, returnPost=0, returnModel='flat', lifeExpectancy=90, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0,
 tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0, oasMonthlyAmt=0, gisOn='off', lifMaxPct=0, tfsaSkipLossYears='off', rrifAlready='off', rrifConvList=[],
 bellExitConfirmed='', bellExitDate='', rlifUnlockEnabled=False, bellProvOptIn='', bellProvDest='',
 rlifDepositDate='', rlifUnlockDate='', rlifHasSpouse='', rlifSpouseAttest='', rlifUnlockAgeEntered=65, rlifDest='', rlifSrc='')
ROUTE = dict(rlifUnlockEnabled=True, rlifSrc='bell', rlifUnlockPct=50, rlifDest='rrsp:new')
JS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun, t=r.routeTiming||{};
 const rows=r.scheduleRows, short=rows.find(w=>w.actualNetTakeHome < ((w.targetSpend||0)+(w.eventTotalThisYear||0))*0.98);
 return {proposed:!!t.proposed, exit:t.exit||null, deposit:t.deposit||null, unlock:t.unlock||null, age:t.age||null, spouse:t.spouse||null, why:t.why||null,
  xf:r.acctTransfers.map(x=>({kind:x.kind,age:x.age,year:x.year,amount:Math.round(x.amount)})),
  shortAge:short?short.age:null, banner:document.getElementById('bellIllusBanner').textContent.replace(/\\s+/g,' '),
  status:(r.routeStatus||{}).status||null, reasons:(r.routeStatus||{}).reasons||[]};}"""
bad = []
def chk(c, m):
    if not c: bad.append(m)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 900}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof calculateRetirementPlan==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    run = lambda o: pg.evaluate(JS, [o])

    # 1. no dates entered: the planner proposes them and the transfer runs
    a = run(dict(BASE, **ROUTE))
    chk(a['proposed'], 'a blank date set must become a proposal')
    chk(a['exit'] and a['deposit'] and a['unlock'], 'the proposal must carry all three dates: %s' % a)
    chk(int(a['exit'][:4]) >= Y, 'the proposal must never date the exit in the past: %s' % a['exit'])
    chk(a['deposit'] > a['exit'] and a['unlock'] > a['deposit'], 'deposit after exit, unlock after deposit: %s %s %s' % (a['exit'], a['deposit'], a['unlock']))
    dd = (datetime.date.fromisoformat(a['unlock']) - datetime.date.fromisoformat(a['deposit'])).days
    chk(0 < dd <= 60, 'the unlock must sit inside the 60-day window (%s days)' % dd)
    chk(a['age'] >= 55, 'the unlock age must be at least 55: %s' % a['age'])
    xf = [x for x in a['xf'] if x['kind'] == 'to-rlif']
    chk(len(xf) == 1 and abs(xf[0]['amount'] - 300000) < 1, 'the Bell money must move into its own RLIF: %s' % a['xf'])
    chk(any(x['kind'] == 'direct' and abs(x['amount'] - 150000) < 1 for x in a['xf']), 'the 50%% unlock must go to the named account: %s' % a['xf'])
    chk('proposed by the planner' in a['banner'].lower() and a['exit'] in a['banner'], 'the banner must say it proposed these dates: %s' % a['banner'][:200])
    chk('60-day' in a['banner'] and 'still open' in a['banner'].lower() and 'processing it for this account' in a['banner'].lower(),
        'the banner must carry the rule and name what is still open: %s' % a['banner'][:260])

    # 2. the transfer is what changes the plan
    d = run(dict(BASE, rlifUnlockPct=0))   # the deferred arm: no unlock modelled, so nothing moves
    chk(d['shortAge'] is not None and a['shortAge'] is not None and a['shortAge'] > d['shortAge'],
        'the transfer must push the shortfall later (%s deferred, %s transferred)' % (d['shortAge'], a['shortAge']))

    # 3. dates he does enter still win, and the administrator gate still applies to them
    b = run(dict(BASE, **ROUTE, bellExitDate='%d-01-15' % (Y + 1), rlifDepositDate='%d-02-15' % (Y + 1), rlifUnlockDate='%d-03-15' % (Y + 1)))
    chk(not b['proposed'], 'entered dates must not be replaced by a proposal')
    chk(not [x for x in b['xf'] if x['kind'] == 'to-rlif'], 'unconfirmed entered dates must still fail closed: %s' % b['xf'])
    c = run(dict(BASE, **ROUTE, bellExitConfirmed='on', bellExitDate='%d-01-15' % (Y + 1), rlifDepositDate='%d-02-15' % (Y + 1), rlifUnlockDate='%d-03-15' % (Y + 1), rlifHasSpouse='no', rlifUnlockAgeEntered=61, rlifUnlockAge=61))
    chk(any(x['kind'] == 'to-rlif' for x in c['xf']), 'a confirmed dated route must still move the money: %s' % c['xf'])

    # 4. the 55 floor: retiring earlier waits for the year he turns 55
    e = run(dict(BASE, currentAge=50, targetAge=50, **ROUTE))
    chk(e['proposed'], 'a plan retiring at 50 must still be proposed: %s' % e)
    if e['proposed']:
        chk(e['age'] >= 55, 'the unlock must wait for 55: %s' % e)
        chk(int(e['exit'][:4]) >= Y + 5, 'the proposed year must be the year he turns 55, not his retirement year: %s' % e['exit'])

    # 5. the spouse answer comes from the household, not a question
    sp = pg.evaluate("()=>[bellRouteProposal({currentAge:60,targetAge:60,calcMode:'couple'}), bellRouteProposal({currentAge:60,targetAge:60,calcMode:'single'}), bellRouteProposal({currentAge:60,targetAge:60,calcMode:'single',hhSpouse:{name:'x'}})]")
    chk(sp[0]['spouse'] == 'yes', 'a couple plan must read as having a spouse: %s' % sp[0]['spouse'])
    chk(sp[1]['spouse'] == 'no', 'a single plan with no partner must read as no spouse: %s' % sp[1]['spouse'])
    chk(sp[2]['spouse'] == 'yes', 'a spouse set up in the household must count even in a single plan: %s' % sp[2]['spouse'])
    chk('consent' in sp[0]['why'].lower(), 'the consent note must stay in the why: %s' % sp[0]['why'][:260])

    # 6. still fails closed when the setup is genuinely missing
    h = run(dict(BASE, bellDcBalance=0, **ROUTE))
    chk(not h['proposed'] and not [x for x in h['xf'] if x['kind'] == 'to-rlif'], 'no Bell balance: nothing to transfer, nothing proposed')
    i = run(dict(BASE, rlifUnlockEnabled=True, rlifSrc='bell', rlifUnlockPct=50))
    chk(any(x['kind'] == 'to-rlif' for x in i['xf']), 'the planner names the destination itself, so the transfer must run with no destination field: %s' % i['xf'])
    chk(not errs, 'page errors: %s' % errs[:3])

if bad:
    print('FAIL (%d):' % len(bad)); [print(' -', m) for m in bad]; raise SystemExit(1)
print('PASS: the planner proposes the Bell exit and the RLIF dates itself, inside the federal rules, and fails closed when setup data is missing')
