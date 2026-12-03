#!/usr/bin/env python3
"""Regression: a retiree whose money is mostly in the RRSP/LIF must not show a false shortfall.
The tax on the RRSP draw has to come out of the RRSP too, so the spending target is met while money remains.
Run: python3 scripts/test_registered_only.py   (needs: pip install playwright). CI runs it (Checks workflow).

WHEN THIS GOES RED: the gap-fill block "Registered gap-fill" in runSimulation (grep that text) was changed or removed.
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
# Neutral example figures only (public repo).
BASE = dict(calcMode='single', currentAge=66, alreadyRetired=True, targetAge=66, spendFrequency='monthly', spendAmount=4000,
 currentRrsp=900000, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=0, contribNonReg=0, liraBalance=0, fedDcBalance=0, ftqBalance=0,
 ownPensionAnnual=0, inflationMode='none', returnPre=4, returnPost=4, returnModel='flat', lifeExpectancy=90, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=1000, cppMonthlyAmt=1000, oasMonthlyAmt=740, gisOn='off')
CASES = [dict(BASE, currentRrsp=500000, spendAmount=5000),
         dict(BASE, currentRrsp=400000, currentTfsa=20000, spendAmount=4000, lifeExpectancy=85)]
JS = """([o])=>{const p=Object.assign(getProfileData(),o);
 const res=runSimulation(p,65,65,getTaxRules(),false);
 return res.scheduleRows.filter(r=>r.age<=p.lifeExpectancy && r.age<=p.targetAge+10).map(r=>({age:r.age,
  net:r.actualNetTakeHome,need:r.targetSpend+(r.eventTotalThisYear||0),
  left:(r.simRrsp||0)+(r.simNonReg||0)+(r.simTfsa||0)}))}"""

def main():
    bad = 0
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        pg.route('**/*.js', lambda r: r.abort()); pg.route('http**', lambda r: r.abort())
        pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")
        for c in CASES:
            for r in pg.evaluate(JS, [c]):
                if r['net'] < r['need'] * 0.98 and r['left'] > 2000:
                    bad += 1; print('FAIL', c['spendAmount'], r)
        br.close()
    print('FAIL: %d false shortfall rows' % bad if bad else 'OK: no false shortfall for registered-heavy retirees')
    sys.exit(1 if bad else 0)

main()
