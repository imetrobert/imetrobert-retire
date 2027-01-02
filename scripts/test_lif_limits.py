#!/usr/bin/env python3
"""Regression: LIF minimum in the unlock year, the federal (OSFI) LIF maximum age, and the CRA minimum age.
1. The year the LIF opens (retired before 55) and half is unlocked: no minimum is forced on either part.
2. A later unlock year: the unlocked part (a new account, nothing in it on January 1) owes no minimum;
   the LIF's minimum is based on its January 1 balance, before the transfer.
3. Federal LIF maximum: OSFI's 2026 table is by age on December 31, 2025, so someone who reaches 71 in
   2026 gets the age-70 figure, 6.8508% (official). The planner's age is the age reached during the year.
4. RRIF/LIF minimum: CRA uses the age on January 1, so someone reaching 72 this year withdraws 5.28% (CRA table, age 71)
   and someone reaching 65 withdraws 1/(90-64).
Identical file in the three planners (the federal pool field is fedDcBalance, or bellDcBalance in the personal one).
Run: python3 scripts/test_lif_limits.py   (needs: pip install playwright). CI runs it (Checks workflow).

WHEN THIS GOES RED: grep "forcedRlifUnlocked", "forcedLira" and "federalLifMaxPct(currentAgeSim - 1" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
# Neutral example figures only (public repo).
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=1000,
 currentRrsp=0, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=0, contribNonReg=0, liraBalance=0, fedDcBalance=0, bellDcBalance=0,
 ftqBalance=0, ownPensionAnnual=0, otherIncOn=True, otherIncAmt=80000, otherIncBasis='today', otherIncListOn=False, inflationMode='none', returnPre=0, returnPost=0, returnModel='flat', lifeExpectancy=90, livesAlone='yes',
 events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0, oasMonthlyAmt=0, gisOn='off', lifMaxPct=0,
 rlifUnlockEnabled=True, rlifUnlockPct=50, rlifDest='pool', bellExitConfirmed='on', bellExitDate='2020-01-01', lifOpenAge=55)   # legacy (old-plan) destination: a fresh page now starts with no destination named
JS = """([o])=>{const p=Object.assign(getProfileData(),o);
 const res=runSimulation(p,p.currentAge,p.targetAge,getTaxRules(),false);
 return res.scheduleRows.map(r=>({age:r.age,lira:r.liraDraw||0,rlif:r.rlifUnlockedDraw||0,moved:r.rlifTransferThisYear||0,
  endLira:r.simLira||0,rrsp:r.rrspDraw||0,endRrsp:r.simRrsp||0}))}"""

def rows(pg, case):
    return {r['age']: r for r in pg.evaluate(JS, [case])}

def main():
    bad = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        pg.route('**/*.js', lambda r: r.abort()); pg.route('http**', lambda r: r.abort())
        pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")
        # Federal locked-in money: the 50% unlock applies to it in all three planners (Quebec LIFs have no unlock).
        jur = 'federal'

        # 1. Retired at 53, LIF opens and half is unlocked at 55: nothing forced that year (other income covers spending).
        r = rows(pg, dict(BASE, currentAge=53, targetAge=53, liraBalance=300000, liraJurisdiction=jur, rlifUnlockAge=55,
                          rlifUnlockAgeEntered=55))[55]
        if r['moved'] <= 0: bad.append('case 1: no unlock happened at 55 %s' % r)
        if r['lira'] > 1 or r['rlif'] > 1: bad.append('case 1: a minimum was forced in the LIF opening year %s' % r)

        # 2. Retired at 60, unlock at 65: unlocked part owes nothing; LIF minimum = 1/(90-64) of its January 1 balance (CRA: age on January 1).
        r = rows(pg, dict(BASE, currentAge=60, targetAge=60, liraBalance=300000, liraJurisdiction=jur, rlifUnlockAge=65,
                          rlifUnlockAgeEntered=65))[65]
        jan1 = r['moved'] * 2  # 50% was moved, all of it eligible
        if r['rlif'] > 1: bad.append('case 2: minimum forced on the newly unlocked part %s' % r)
        if abs(r['lira'] - jan1 / 26) > 2: bad.append('case 2: LIF minimum %.0f, expected %.0f %s' % (r['lira'], jan1 / 26, r))

        # 3. Federal pool only, big spending, 0% return: the draw at 71 is the OSFI 2026 maximum for age 70 (6.8508%).
        pool = 'bellDcBalance' if pg.evaluate("!!document.getElementById('bellDcBalance')") else 'fedDcBalance'
        c = dict(BASE, currentAge=66, targetAge=66, otherIncOn=False, otherIncAmt=0, spendAmount=20000, rlifUnlockEnabled=False,
                 liraJurisdiction='federal')
        c['lifHeldBal'] = 500000; c['lifHeldYear'] = 2010   # a LIF you hold: the federal maximum applies to it (a deferred Bell DC pool pays nothing by itself)
        rr = rows(pg, c)
        start71 = rr[70]['endLira']
        pct = rr[71]['lira'] / start71 if start71 else 0
        if abs(pct - 0.068508) > 0.0002: bad.append('case 3: federal LIF max at 71 is %.4f%%, OSFI 2026 says 6.8508%%' % (pct * 100))
        # 4. RRIF only (the balance is already a RRIF), spending covered, 0% return: the forced draw is the CRA minimum for the January 1 age.
        rr = rows(pg, dict(BASE, currentAge=63, targetAge=63, currentRrsp=400000, rlifUnlockEnabled=False, rrifAlready='on'))
        for age, want in ((65, 1 / 26), (72, 0.0528)):
            got = rr[age]['rrsp'] / rr[age - 1]['endRrsp'] if rr[age - 1]['endRrsp'] else 0
            if abs(got - want) > 0.0002: bad.append('case 4: minimum at %d is %.4f%%, CRA says %.4f%%' % (age, got * 100, want * 100))
        # 5. The Step 2 RLIF card carries the small-balance rule and the sources line (2027-01-02).
        card = pg.evaluate("()=>{const e=document.getElementById('rlifCard'); return e? e.textContent.replace(/\\s+/g,' ') : '';}")
        for need in ('$37,300', '2026 YMPE', '$74,600', 'unlocked as cash', 'separate option from the one-time 50%',
                     'Not advice', 'confirm', 'osfi-bsif.gc.ca', 'Pension Members'):
            if need not in card: bad.append('case 5: the RLIF card is missing %r: %s' % (need, card[:200]))
        br.close()
    for b in bad: print('FAIL', b)
    print('OK: LIF unlock-year minimum, federal LIF maximum age and CRA minimum age' if not bad else 'FAIL: %d problem(s)' % len(bad))
    sys.exit(1 if bad else 0)

main()
