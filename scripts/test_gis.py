#!/usr/bin/env python3
"""GIS (and Ontario GAINS) check. Run: python3 scripts/test_gis.py   (needs: pip install playwright). CI runs it.

1. gisAnnual() with today's amounts reproduces canada.ca's published income cut-offs (within $40 a year) and the
   maximum at zero income; gainsAnnual() (Ontario) ends at ontario.ca's cut-off.
2. A low-income retiree's plan: GIS appears from 65, equals an independent calculation from the previous year's
   income without OAS, and money in still equals money out every year.
WHEN THIS GOES RED after a yearly update of the GIS amounts: the cut-offs below must be updated to the same quarter.
"""
import os, sys
from playwright.sync_api import sync_playwright

# canada.ca, ESDC "Maximum benefit amounts and related figures", table 5, October to December 2026
CUT = dict(single=23112, couple=30528)
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []

def indep_gis(inc, cat, r, idx):
    s = cat == 'single'
    mx = (r['gisSingleMaxMonthly'] if s else r['gisCoupleMaxMonthly']) * 12 * idx
    tc = (r['gisSingleTopupCutoff'] if s else r['gisCoupleTopupCutoff']) * idx
    tf, tr, br = (2000 if s else 4000) * idx, (.25 if s else .125), (.5 if s else .25)
    top = max(0, tr * (tc - tf)); base = max(0, mx - top); inc = max(0, inc)
    return max(0, base - br * inc) + max(0, top - tr * max(0, inc - tf))

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof gisAnnual === 'function' && typeof runSimulation === 'function'")
    R = pg.evaluate("getDefaultTaxRules()")
    is_on = 'gainsMaxMonthly' in R
    for cat in ('single', 'couple'):
        at0 = pg.evaluate("([c]) => gisAnnual(0, c, getDefaultTaxRules(), 1)", [cat])
        mx = (R['gisSingleMaxMonthly'] if cat == 'single' else R['gisCoupleMaxMonthly']) * 12
        if abs(at0 - mx) > 0.01: fails.append('GIS %s at $0 income: %.2f, expected the maximum %.2f' % (cat, at0, mx))
        lo = pg.evaluate("([c,x]) => gisAnnual(x, c, getDefaultTaxRules(), 1)", [cat, CUT[cat] - 40])
        hi = pg.evaluate("([c,x]) => gisAnnual(x, c, getDefaultTaxRules(), 1)", [cat, CUT[cat] + 40])
        if not (lo >= 0 and hi == 0): fails.append('GIS %s does not end near the canada.ca cut-off $%d (just below: %.2f, just above: %.2f)' % (cat, CUT[cat], lo, hi))
    if is_on:
        cutg = R['gainsMaxMonthly'] * 12 / .25
        g = pg.evaluate("([x]) => [gainsAnnual(0,'single',getDefaultTaxRules(),1), gainsAnnual(x,'single',getDefaultTaxRules(),1)]", [cutg])
        if abs(g[0] - R['gainsMaxMonthly'] * 12) > .01 or g[1] != 0: fails.append('GAINS: %s' % g)
    print('formulas: checked')

    key = 'cppMonthlyAmt' if is_on else 'qppMonthlyAmt'
    over = dict(calcMode='single', currentAge=64, alreadyRetired=True, spendFrequency='monthly', spendAmount=2400,
                currentRrsp=60000, currentTfsa=5000, currentNonReg=0, contribNonReg=0, contribRrsp=0, contribTfsa=0,
                liraBalance=0, fedDcBalance=0, ftqBalance=0, ownPensionAnnual=0, ownPensionStartAge=60, inflationMode='none',
                returnPre=3, returnPost=3, lifeExpectancy=90, livesAlone='yes', returnModel='flat', events=[], recurringEvents=[], extraRegAmt=0,
                oasMonthlyAmt=740, targetAge=64)
    over[key] = 600
    rows = pg.evaluate("""([o]) => { const p = Object.assign(getProfileData(), o); return runSimulation(p, 65, 65, getTaxRules(), false).scheduleRows; }""", [over])
    got_any = False
    for i, r in enumerate(rows):
        gov = r.get('qppInc') or r.get('cppInc') or 0
        inn = r['rrspDraw'] + r['liraDraw'] + r['nonRegDraw'] + r['ftqDraw'] + r['tfsaDraw'] + r['rlifUnlockedDraw'] + gov + r['oasIncGross'] + r['pensionInc'] + (r.get('otherInc') or 0) + (r.get('gisInc') or 0)
        out = r['actualNetTakeHome'] + r['taxPaid'] + r['clawback'] + r['reinvested']
        if abs(inn - out) > 1: fails.append('age %d: money in %.2f, out %.2f' % (r['age'], inn, out))
        if r['age'] < 65 and (r.get('gisInc') or 0) > 0: fails.append('age %d: GIS before 65' % r['age'])
        if r['age'] >= 66 and i > 0:
            prev = rows[i - 1]
            inc = max(0, prev['splitBase'] - prev['oasIncGross'])
            exp = indep_gis(inc, 'single', R, r['inflationIndex'])
            if is_on:
                exp += max(0, R['gainsMaxMonthly'] * 12 * r['inflationIndex'] - .25 * inc)
            if abs((r.get('gisInc') or 0) - exp) > 0.5: fails.append('age %d: GIS %.2f, expected %.2f' % (r['age'], r.get('gisInc') or 0, exp))
            if exp > 0: got_any = True
    if not got_any: fails.append('the low-income test plan never got GIS: check gisAnnual is wired into runSimulation')
    print('plan: %d years checked' % len(rows))
    br.close()

if fails:
    print('FAIL\n' + '\n'.join(fails[:20])); sys.exit(1)
print('OK: GIS' + (' and GAINS' if is_on else '') + ' match the official cut-offs and the yearly plan.')
