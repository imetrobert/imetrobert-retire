#!/usr/bin/env python3
"""RRSP vs RRIF: a plain RRSP and a RRIF are different accounts.
1. Plain RRSP (not converted): no yearly minimum, every dollar withdrawn is withheld on its gross amount,
   and none of it counts as pension income (no $2,000 federal / Quebec retirement income credit, no splitting).
2. Balance that is already a RRIF: the CRA minimum is forced, the minimum is free of withholding (only the part above it
   is withheld), and from age 65 the draw counts as pension income.
3. Early partial conversion (age 65, a fixed amount): that amount becomes a RRIF, no minimum in the year it is set up,
   the minimum next year is 1/(90-65) of it (CRA, age on January 1 = 65), the rest stays an RRSP.
4. Everything left is converted in the year you turn 71 (the legal deadline).
5. "Base the minimum on the younger spouse's age": a lower minimum than on your own age, and never a higher one.
Neutral example figures only (public repo).
Run: python3 scripts/test_rrif_rrsp.py   (needs: pip install playwright). CI runs it (Checks workflow).

WHEN THIS GOES RED: grep "simRrifPart", "rrifConvThisYear", "pensionElig" and "whtNow" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=2000,
 currentRrsp=400000, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=0, contribNonReg=0, liraBalance=0, fedDcBalance=0, bellDcBalance=0,
 ftqBalance=0, ownPensionAnnual=0, otherIncOn=False, otherIncAmt=0, inflationMode='none', returnPre=0, returnPost=0, returnModel='flat',
 lifeExpectancy=90, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0,
 oasMonthlyAmt=0, gisOn='off', lifMaxPct=0, rlifUnlockEnabled=False, tfsaSkipLossYears='off')
JS = """([o])=>{const p=Object.assign(getProfileData(),o);
 const res=runSimulation(p,p.currentAge,p.targetAge,getTaxRules(),false);
 return res.scheduleRows.map(r=>({age:r.age,rrsp:r.rrspDraw||0,rrif:r.rrifDraw||0,rrifPart:r.simRrifPart||0,end:r.simRrsp||0,conv:r.rrifConvThisYear||0,
  min:r.rrifMin||0,wht:(r.whtRrsp||0)+(r.whtRrif||0),whtPlain:r.whtRrsp||0,whtRrif:r.whtRrif||0,elig:r.splitElig||0,idx:r.inflationIndex||1,
  plain:r.rrspOnlyDraw||0,endPlain:r.simRrspOnly||0,credit:r.pensionCredFed||0,missed:r.pensionCredMissed||0,
  pu:r.purposes?['rrsp','rrif'].map(k=>{const o=r.purposes[k]||{};return (o.income||0)+(o.event||0)+(o.tax||0)+(o.transfer||0)}):null}))}"""
WHT = lambda x: x * (0.05 + 0.14) if x <= 5000 else x * (0.10 + 0.14) if x <= 15000 else x * (0.15 + 0.14)

def rows(pg, case):
    return {r['age']: r for r in pg.evaluate(JS, [case])}

def main():
    bad = []
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        pg.route('**/*.js', lambda r: r.abort()); pg.route('http**', lambda r: r.abort())
        pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")

        # 1. Plain RRSP at 66, not converted: nothing forced, withheld in full, never pension income.
        r = rows(pg, dict(BASE, currentAge=66, targetAge=66, rrifAlready='off', rrifConvAge=71, rrifConvAmt=0))[67]
        if r['min'] > 1: bad.append('case 1: a minimum was forced on a plain RRSP %s' % r)
        if r['rrif'] > 1: bad.append('case 1: RRSP money counted as a RRIF draw %s' % r)
        if r['elig'] > 1: bad.append('case 1: RRSP withdrawal counted as pension income %s' % r)
        if abs(r['wht'] - WHT(r['rrsp'])) > 1: bad.append('case 1: withholding %.0f, expected %.0f on the whole draw %s' % (r['wht'], WHT(r['rrsp']), r))

        # 2. Already a RRIF at 66: minimum forced (1/(90-65) of the January 1 balance), exempt from withholding, pension income.
        rr = rows(pg, dict(BASE, currentAge=66, targetAge=66, rrifAlready='on', spendAmount=500))
        r = rr[67]; jan1 = rr[66]['end']
        if abs(r['min'] - jan1 / 24) > 2: bad.append('case 2: RRIF minimum %.0f, expected %.0f' % (r['min'], jan1 / 24))
        if r['rrsp'] < r['min'] - 1: bad.append('case 2: draw below the minimum %s' % r)
        if abs(r['wht'] - WHT(max(0, r['rrsp'] - r['min']))) > 1: bad.append('case 2: withholding %.0f, expected %.0f on the part above the minimum %s' % (r['wht'], WHT(max(0, r['rrsp'] - r['min'])), r))
        if abs(r['elig'] - r['rrsp']) > 1: bad.append('case 2: RRIF draw %.0f is not all pension income (%.0f)' % (r['rrsp'], r['elig']))

        # 3. Partial conversion at 65 of 100,000: no minimum that year, then 1/(90-65) of it; the rest stays a plain RRSP.
        rr = rows(pg, dict(BASE, currentAge=64, targetAge=64, rrifAlready='off', rrifConvAge=65, rrifConvAmt=100000, spendAmount=300))
        if abs(rr[65]['conv'] - 100000) > 1: bad.append('case 3: converted %.0f at 65, expected 100000' % rr[65]['conv'])
        if rr[65]['min'] > 1: bad.append('case 3: a minimum in the year the RRIF was set up %s' % rr[65])
        want = rr[65]['rrifPart'] / 25
        if abs(rr[66]['min'] - want) > 2: bad.append('case 3: minimum at 66 is %.0f, expected %.0f' % (rr[66]['min'], want))
        if rr[66]['rrifPart'] > 100000 or rr[66]['end'] <= rr[66]['rrifPart'] + 1: bad.append('case 3: the rest should still be a plain RRSP %s' % rr[66])

        # 4. Anything not converted becomes a RRIF in the year you turn 71.
        rr = rows(pg, dict(BASE, currentAge=64, targetAge=64, rrifAlready='off', rrifConvAge=71, rrifConvAmt=0, spendAmount=300))
        if rr[70]['conv'] > 1 or rr[70]['min'] > 1: bad.append('case 4: converted too early %s' % rr[70])
        if rr[71]['conv'] < 1000: bad.append('case 4: nothing converted at 71 %s' % rr[71])
        if abs(rr[71]['rrifPart'] - rr[71]['end']) > 1 and rr[71]['end'] > 1: bad.append('case 4: not everything is a RRIF at 71 %s' % rr[71])
        if rr[72]['min'] <= 0: bad.append('case 4: no minimum the year after conversion %s' % rr[72])

        # 6. Two accounts: RRSP + RRIF always add up to the combined figures, and each purpose split adds up to its own draw.
        rr = rows(pg, dict(BASE, currentAge=64, targetAge=64, rrifAlready='off', rrifConvList=[dict(age=65, amt=100000)], spendAmount=1500))
        for age in (65, 66, 70):
            r = rr[age]
            if abs(r['endPlain'] + r['rrifPart'] - r['end']) > 1: bad.append('case 6: RRSP + RRIF balances do not add up at %d %s' % (age, r))
            if abs(r['plain'] + r['rrif'] - r['rrsp']) > 1: bad.append('case 6: RRSP + RRIF draws do not add up at %d %s' % (age, r))
            if r['pu'] and (abs(r['pu'][0] - r['plain']) > 1 or abs(r['pu'][1] - r['rrif']) > 1): bad.append('case 6: purposes do not match the draws at %d %s' % (age, r))
        # withholding is separate: a plain RRSP is withheld in full, a RRIF only above its minimum (each account on its own tiers).
        r = rr[66]
        want = WHT(r['plain']) + WHT(max(0, r['rrif'] - r['min']))
        if abs(r['wht'] - want) > 1: bad.append('case 6: withholding %.0f, expected %.0f (RRSP in full + RRIF above its minimum) %s' % (r['wht'], want, r))

        # 7. A list of conversions: 50,000 at 65, everything left at 68. Old saved plans (one age + amount) still work.
        rr = rows(pg, dict(BASE, currentAge=64, targetAge=64, rrifAlready='off', rrifConvList=[dict(age=65, amt=50000), dict(age=68, amt=0)], spendAmount=300))
        if abs(rr[65]['conv'] - 50000) > 1: bad.append('case 7: converted %.0f at 65, expected 50000' % rr[65]['conv'])
        if rr[66]['conv'] > 1 or rr[67]['conv'] > 1: bad.append('case 7: converted money in a year with no row')
        if abs(rr[68]['rrifPart'] - rr[68]['end']) > 1 or rr[68]['conv'] < 1000: bad.append('case 7: not everything is a RRIF after the 68 row %s' % rr[68])
        old = rows(pg, dict(BASE, currentAge=64, targetAge=64, rrifAlready='off', rrifConvAge=65, rrifConvAmt=100000, spendAmount=300))
        if abs(old[65]['conv'] - 100000) > 1: bad.append('case 7: old single age/amount no longer works')

        # 8. Pension credit note: a plain RRSP at 66 shows the credit it missed; a RRIF shows the credit it earned.
        r = rows(pg, dict(BASE, currentAge=66, targetAge=66, rrifAlready='off'))[67]
        if r['credit'] > 0.5 or r['missed'] < 100: bad.append('case 8: plain RRSP should miss the credit (credit %.0f, missed %.0f)' % (r['credit'], r['missed']))
        r = rows(pg, dict(BASE, currentAge=66, targetAge=66, rrifAlready='on', spendAmount=500))[67]
        if r['credit'] < 100 or r['missed'] > 0.5: bad.append('case 8: RRIF should earn the credit (credit %.0f, missed %.0f)' % (r['credit'], r['missed']))

        # 9. The form: add rows, save them with the plan, load them back; year cards show two accounts and the conversion.
        ui = pg.evaluate("""() => {
            document.getElementById('rrifConvRows').innerHTML = '';
            rrifAddRow(65, 50000); rrifAddRow(68, 0);
            const saved = getProfileData().rrifConvList;
            document.getElementById('rrifConvRows').innerHTML = '';
            populateForm(Object.assign(getProfileData(), {rrifConvList: saved}));
            const back = getProfileData().rrifConvList;
            const p = Object.assign(getProfileData(), {currentAge: 64, targetAge: 64, alreadyRetired: true, currentRrsp: 400000, spendAmount: 1500, rrifAlready: 'off', rrifConvList: saved});
            const res = runSimulation(p, 64, 64, getTaxRules(), true);
            const html = yearCardsHtml(res.scheduleRows, p, 18000);
            return {saved, back, hasRrif: /<span>RRIF<\\/span>/.test(html), moved: /Moved [^<]* into your RRIF/.test(html), created: /Created from your RRSP/.test(html), credit: /Federal pension income credit/.test(html), missed: /does not count as pension income/.test(html)};
        }""")
        if ui['saved'] != [dict(age=65, amt=50000), dict(age=68, amt=0)]: bad.append('case 9: rows read from the form are %s' % ui['saved'])
        if ui['back'] != ui['saved']: bad.append('case 9: rows do not survive save and load %s' % ui)
        if not (ui['hasRrif'] and ui['moved'] and ui['created']): bad.append('case 9: year card does not show the RRSP to RRIF move %s' % ui)
        if not ui['credit']: bad.append('case 9: year card has no pension credit note %s' % ui)

        # 5. Younger spouse (10 years younger): lower minimum than own age; unchanged when the option is off.
        c = dict(BASE, currentAge=70, targetAge=70, rrifAlready='on', spendAmount=100, calcMode='couple', spouseAge=60, spouseRetirementAge=60)
        own = rows(pg, dict(c, rrifSpouseAge='off'))[72]['min']; yng = rows(pg, dict(c, rrifSpouseAge='on'))[72]['min']
        if not (0 < yng < own): bad.append('case 5: younger-spouse minimum %.0f should be below own-age minimum %.0f' % (yng, own))
        br.close()
    for b in bad: print('FAIL', b)
    print('OK: RRSP vs RRIF (minimum, withholding, pension income, partial conversion, age 71, younger spouse)' if not bad else 'FAIL: %d problem(s)' % len(bad))
    sys.exit(1 if bad else 0)

main()
