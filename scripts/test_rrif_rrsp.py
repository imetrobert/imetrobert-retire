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

        # ---- Account moves (cases 10-19): working-year events, existing RRIF, locked-in gates ----
        RUN = """([o])=>{const p=Object.assign(getProfileData(),o);
         const q=p.qppStart||65, ox=p.oasStart||65;
         const res=runSimulation(p,q,ox,getTaxRules(),false);
         return {tl:res.acctTimeline, inc:res.acctIncomplete, tax:res.totalTaxesPaid, taxToday:res.totalTaxesPaidToday,
          rows:res.scheduleRows.map(r=>({age:r.age,min:r.rrifMin||0,rrifDraw:r.rrifDraw||0,rrspOnlyDraw:r.rrspOnlyDraw||0,oRrsp:r.oRrsp,oNon:r.oNon,oRrif:r.oRrif||0,oRrspOnly:r.oRrspOnly||0,
           endPlain:r.simRrspOnly||0,endRrif:r.simRrifPart||0,endRrsp:r.simRrsp||0,conv:r.rrifConvThisYear||0,opened:!!r.rrifOpenedThisYear,rlifIn:r.rlifTransferThisYear||0,
           toRrsp:r.rlifToRrsp||0,toRrif:r.rlifToRrif||0,rlifBal:r.simRlifUnlocked||0,lira:r.liraDraw||0,lifOpened:!!r.lifOpenedThisYear,taxPaid:r.taxPaid||0,sumTax:0}))}}"""
        def run(case):
            return pg.evaluate(RUN, [case])
        W = dict(BASE, alreadyRetired=False, currentAge=64, targetAge=67, rrifAlready='off', workIncomeAmt=80000, spendAmount=300, livesAlone='yes',
                 currentRrsp=400000, rrifConvList=[dict(age=65, amt=100000)], returnPre=0, returnPost=0, currentNonReg=0, nonRegCapitalGainsPct=0)
        def tl(o, **k):
            return [e for e in o['tl'] if all(e.get(a) == b for a, b in k.items())]

        # 10. Start 64, partial RRSP to RRIF at 65, retire 67: the transfer happens at 65 (not 67), no minimum at 65,
        #     first required withdrawal at 66, another minimum at 67, the rest stays an RRSP, taxed once, cash accounted for.
        o = run(W); R = {r['age']: r for r in o['rows']}
        t65 = tl(o, age=65)
        if [e['type'] for e in t65] != ['Open RRIF', 'Transfer']: bad.append('case 10: events at 65 are %s' % [e['type'] for e in t65])
        if t65 and abs(t65[1]['amount'] - 100000) > 1: bad.append('case 10: transfer at 65 is %s' % t65[1]['amount'])
        if t65 and t65[1]['phase'] != 'working': bad.append('case 10: the 65 transfer was delayed to retirement')
        if tl(o, age=65, type='Withdraw'): bad.append('case 10: a withdrawal at 65, the RRIF opening year owes none')
        w66 = tl(o, age=66, type='Withdraw')
        if len(w66) != 1 or abs(w66[0]['required'] - 4000) > 1 or w66[0]['optional'] != 0: bad.append('case 10: working-year withdrawal at 66 is %s' % w66)
        if w66 and not (0 < w66[0]['tax'] < 4000 and abs(w66[0]['cash'] - (4000 - w66[0]['tax'] - w66[0]['clawback'])) < 1): bad.append('case 10: tax/cash at 66 are %s' % w66)
        if 67 not in R or abs(R[67]['min'] - 96000 / 24) > 1: bad.append('case 10: minimum at 67 is %s, expected %.0f' % (R.get(67, {}).get('min'), 96000 / 24))
        if R[67]['endPlain'] < 250000: bad.append('case 10: the rest of the RRSP is gone %s' % R[67])
        if w66 and abs((R[67]['oRrsp'] + R[67]['oNon']) - (400000 - w66[0]['tax'] - w66[0]['clawback'])) > 1: bad.append('case 10: money does not reconcile, opening 67 = %.0f' % (R[67]['oRrsp'] + R[67]['oNon']))
        if w66 and abs(o['tax'] - sum(r['taxPaid'] for r in o['rows']) - w66[0]['tax']) > 1: bad.append('case 10: working-year tax not counted exactly once')
        if o['inc']: bad.append('case 10: flagged incomplete %s' % o['inc'])
        # 10b. Detail the review asked for: January 1 balance, age used, factor, minimum, remaining RRSP, withholding apart from income tax,
        #      employment income and the withdrawal each enter the tax once (recomputed here independently), net cash and where it goes.
        if w66:
            d = w66[0]
            if abs(d['jan1'] - 100000) > 1 or d['ageUsed'] != 65 or abs(d['factor'] - 0.04) > 1e-9: bad.append('case 10b: 66 basis %s' % {k: d.get(k) for k in ('jan1', 'ageUsed', 'factor')})
            if d['withheld'] != 0: bad.append('case 10b: the minimum was withheld %s' % d['withheld'])
            if abs(d['rrspLeft'] - 300000) > 1: bad.append('case 10b: RRSP left at 66 is %s' % d['rrspLeft'])
            if d['empIncome'] != 80000 or d['govIncome'] != 0: bad.append('case 10b: income used %s %s' % (d['empIncome'], d['govIncome']))
            if 'Non-registered' not in d['netTo'] or 'planner policy' not in d['netTo']: bad.append('case 10b: net cash destination not labelled %s' % d['netTo'])
            ind = pg.evaluate("() => { const r = getTaxRules(); const t0 = calculateTax(80000, 66, 0, r, { alone: true }).totalTax, t1 = calculateTax(84000, 66, 4000, r, { alone: true }).totalTax; return t1 - t0; }")
            if abs(d['tax'] - ind) > 0.01 or abs(d['cash'] - (4000 - ind)) > 0.01: bad.append('case 10b: tax %.2f / cash %.2f differ from the independent %.2f' % (d['tax'], d['cash'], ind))
        w67 = tl(o, age=67, type='Withdraw')
        if not w67 or abs(w67[0]['jan1'] - 96000) > 1 or w67[0]['ageUsed'] != 66 or abs(w67[0]['factor'] - 1 / 24) > 1e-9 or abs(w67[0]['required'] - 4000) > 1: bad.append('case 10b: 67 detail %s' % w67)
        if w67 and w67[0]['rrspLeft'] < 250000: bad.append('case 10b: RRSP left at 67 %s' % w67[0]['rrspLeft'])
        tr = tl(o, age=65, type='Transfer')
        if tr and (tr[0].get('tax') or tr[0].get('withheld') or tr[0].get('cash')): bad.append('case 10b: the transfer carries tax, withholding or cash %s' % tr[0])
        # the transfer alone creates no tax: same plan, minimum zero because the RRIF is never funded
        if tl(o, age=65, type='Withdraw') or any(e.get('tax') for e in t65): bad.append('case 10: the transfer created tax or cash')

        # 11. Unchanged no-conversion case: nothing before retirement, closed-form balance at retirement; 71 still forces the switch.
        o = run(dict(W, currentAge=55, targetAge=65, rrifConvList=[], returnPre=5, returnPost=0, workIncomeAmt=None, spendAmount=100))
        if any(e['phase'] == 'working' for e in o['tl']): bad.append('case 11: working-year events with nothing to move')
        want = 400000 * 1.05 ** 10
        if abs(o['rows'][0]['oRrsp'] - want) > 1: bad.append('case 11: balance at retirement %.0f, expected %.0f' % (o['rows'][0]['oRrsp'], want))
        if o['inc']: bad.append('case 11: flagged incomplete %s' % o['inc'])
        if not tl(o, age=71, type='Transfer'): bad.append('case 11: nothing converted in the year you turn 71')

        # 12. An already-open RRIF with nothing in it: later transfers join it (no new Open RRIF), no minimum in the transfer year.
        o = run(dict(W, rrifAlready='on', rrifOpenBal=0)); R = {r['age']: r for r in o['rows']}
        if tl(o, type='Open RRIF'): bad.append('case 12: reopened an RRIF that already exists')
        if tl(o, age=65, type='Withdraw'): bad.append('case 12: minimum in the transfer year')
        if abs((tl(o, age=66, type='Withdraw') or [{'required': -1}])[0]['required'] - 4000) > 1: bad.append('case 12: minimum at 66 wrong')

        # 13. Several partial transfers: a later transfer never restarts the clock or changes the January 1 balance.
        o = run(dict(W, rrifConvList=[dict(age=65, amt=50000), dict(age=66, amt=50000)])); R = {r['age']: r for r in o['rows']}
        w66 = tl(o, age=66, type='Withdraw')
        if len(tl(o, type='Open RRIF')) != 1: bad.append('case 13: more than one Open RRIF')
        if not w66 or abs(w66[0]['required'] - 2000) > 1: bad.append('case 13: minimum at 66 is %s, expected 2000 (50000 on January 1)' % w66)
        if abs(R[67]['min'] - 98000 / 24) > 1: bad.append('case 13: minimum at 67 is %.0f, expected %.0f' % (R[67]['min'], 98000 / 24))

        # 14. Turning 71 while still working: matured into a RRIF that year, minimum from the next.
        o = run(dict(W, currentAge=70, targetAge=73, rrifConvList=[], currentRrsp=300000, workIncomeAmt=50000))
        t71 = tl(o, age=71)
        if [e['type'] for e in t71] != ['Open RRIF', 'Transfer'] or abs(t71[1]['amount'] - 300000) > 1: bad.append('case 14: age 71 events %s' % t71)
        if tl(o, age=71, type='Withdraw'): bad.append('case 14: a minimum in the year the RRIF opened')
        if not tl(o, age=72, type='Withdraw'): bad.append('case 14: no minimum at 72')

        # 15. Spouse-age election stays with the RRIF; owner labels are separate.
        a = run(dict(W, hhOtherAge=56, rrifSpouseAge='off')); b = run(dict(W, hhOtherAge=56, rrifSpouseAge='on', hhRole='Your spouse'))
        wa = tl(a, age=66, type='Withdraw')[0]['required']; wb = tl(b, age=66, type='Withdraw')[0]['required']
        if not (0 < wb < wa): bad.append('case 15: younger-spouse minimum %.0f should be below %.0f' % (wb, wa))
        if {e['owner'] for e in a['tl']} != {'You'} or {e['owner'] for e in b['tl']} != {'Your spouse'}: bad.append('case 15: owner labels')

        # 16. Missing assumption: employment income blank but money is withdrawn while working -> incomplete.
        o = run(dict(W, workIncomeAmt=None))
        if 'employment income before retirement' not in o['inc']: bad.append('case 16: not flagged incomplete %s' % o['inc'])

        # 17. RLIF to RRSP or RRIF: a direct transfer (not income), the RRIF opening year owes no minimum, no tax created.
        F = dict(BASE, currentAge=60, targetAge=60, alreadyRetired=True, currentRrsp=100000, liraBalance=200000, liraJurisdiction='federal', rlifUnlockEnabled=True,
                 rlifUnlockAge=60, rlifUnlockPct=50, spendAmount=100, rrifAlready='off', rrifConvList=[], returnPre=0, returnPost=0)
        pool = run(dict(F, rlifDest='pool')); rs = run(dict(F, rlifDest='rrsp')); rf = run(dict(F, rlifDest='rrif', rrifAlready='on', rrifOpenBal=0))
        if abs(pool['rows'][0]['rlifIn'] - 100000) > 1 or abs(pool['rows'][0]['rlifBal']) < 90000: bad.append('case 17: legacy pool changed %s' % pool['rows'][0])
        if abs(rs['rows'][0]['toRrsp'] - 100000) > 1 or rs['rows'][0]['rlifBal'] > 1: bad.append('case 17: transfer into the RRSP %s' % rs['rows'][0])
        if rs['rows'][0]['rrspOnlyDraw'] > 1 and rs['rows'][0]['taxPaid'] > 5: bad.append('case 17: the transfer looks taxed %s' % rs['rows'][0])
        if abs(rf['rows'][0]['toRrif'] - 100000) > 1 or rf['rows'][0]['min'] > 1: bad.append('case 17: transfer into the RRIF / opening-year minimum %s' % rf['rows'][0])
        if abs(rf['rows'][1]['min'] - 100000 / 31) > 200: bad.append('case 17: next-year minimum %s' % rf['rows'][1]['min'])
        # 17b. LIF opening age chosen later: no draws before it, none required in its first year.
        L = dict(F, currentAge=55, targetAge=55, rlifUnlockEnabled=False, lifOpenAge=60, spendAmount=1500, currentRrsp=0, currentNonReg=300000, liraBalance=200000)
        o = run(L); R = {r['age']: r for r in o['rows']}
        if any(R[a]['lira'] > 0 for a in range(55, 60)): bad.append('case 17b: LIF drawn before it opened')
        if not R[60]['lifOpened']: bad.append('case 17b: no Open LIF at 60')

        # 18. Rules: eligible, blocked (with reason) and needs-confirmation moves; infeasible strategies cannot win.
        g = pg.evaluate("""()=>{const A=ACCT_RULES, ok={jurisdiction:'federal',ageReached:60,used:false,pct:50,hasSpouse:'no',depositDate:'2026-03-01',unlockDate:'2026-04-15'};
          const st=o=>A.rlifUnlockCheck(Object.assign({},ok,o)).status;
          return {ok:st({}), qc:st({jurisdiction:'quebec'}), young:st({ageReached:54}), used:st({used:true}), over:st({pct:60}), late:st({unlockDate:'2026-05-15'}),
            nodate:st({depositDate:''}), spouse:st({hasSpouse:'yes'}), spouseOk:st({hasSpouse:'yes',spouseAttest:'yes'}), unk:st({hasSpouse:''}),
            bell0:A.bellExitCheck({balance:100000,confirmed:'',dest:'lif'}).status, bell1:A.bellExitCheck({balance:100000,confirmed:'on',exitDate:'2027-01-01',dest:'lif'}).status,
            bellR:A.bellExitCheck({balance:100000,confirmed:'on',exitDate:'2027-01-01',dest:'rrif'}).status,
            moves:A.moveList({hasRrsp:true,quebecLira:true,federalLocked:false,bell:{balance:5,confirmed:'',dest:''}}).map(m=>m.from+'>'+m.to+':'+m.status),
            rank:A.rank([{id:'cheap',funded:false,estate:900},{id:'inc',funded:true,incomplete:['x'],estate:800},{id:'unconf',funded:true,blocked:'unconfirmed',estate:700},{id:'a',funded:true,estate:300},{id:'b',funded:true,estate:400}]),
            mat:[A.rrspMustMature(70),A.rrspMustMature(71)], z:A.rrifMinimumDue(1000,0.04,true), m:A.rrifMinimumDue(1000,0.04,false)}}""")
        exp = dict(ok='eligible', qc='blocked', young='blocked', used='blocked', over='blocked', late='blocked', nodate='confirm', spouse='confirm', spouseOk='eligible', unk='confirm', bell0='confirm', bell1='eligible', bellR='blocked')
        for k, v in exp.items():
            if g[k] != v: bad.append('case 18: %s is %s, expected %s' % (k, g[k], v))
        if 'Quebec LIRA or LIF>RRSP or RRIF:blocked' not in g['moves'] or 'Bell DC pension>RRSP or RRIF:blocked' not in g['moves']: bad.append('case 18: blocked moves %s' % g['moves'])
        if g['rank']['ranked'] != ['b', 'a'] or [r['id'] for r in g['rank']['rejected']] != ['cheap', 'inc', 'unconf']: bad.append('case 18: ranking %s' % g['rank'])
        if g['mat'] != [False, True] or g['z'] != 0 or abs(g['m'] - 40) > 1e-9: bad.append('case 18: pure rules %s' % g)

        # 19. Form round trip with the new fields, and an old saved plan (no new keys) still loads and runs.
        ui = pg.evaluate("""()=>{
          const keep=getProfileData();
          const set=Object.assign({}, keep, {rrifAlready:'on', rrifOpenBal:12345, rrifOpenYear:2026, workIncomeAmt:70000, lifOpenAge:60, rlifDest:'rrsp', rlifHasSpouse:'yes',
            rlifSpouseAttest:'yes', rlifDepositDate:'2027-01-05', rlifUnlockDate:'2027-02-01', bellExitConfirmed:'on', bellExitDate:'2027-03-01'});
          populateForm(set); const back=getProfileData();
          const old=Object.assign({}, keep); ['rrifOpenBal','rrifOpenYear','workIncomeAmt','lifOpenAge','rlifDest','rlifHasSpouse','rlifSpouseAttest','rlifDepositDate','rlifUnlockDate','bellExitConfirmed','bellExitDate'].forEach(k=>delete old[k]);
          populateForm(old); const oldBack=getProfileData();
          const r=runSimulation(old,65,65,getTaxRules(),false);
          return {keys:Object.keys(set).filter(k=>['rrifOpenBal','rrifOpenYear','workIncomeAmt','lifOpenAge','rlifHasSpouse','rlifSpouseAttest','rlifDepositDate','rlifUnlockDate','bellExitConfirmed','bellExitDate'].includes(k)).filter(k=>back[k]!==set[k]),
            oldBlank: oldBack.rrifOpenBal===null && oldBack.workIncomeAmt===null, ran: r.scheduleRows.length>0}}""")
        if ui['keys']: bad.append('case 19: fields lost on save/load %s' % ui['keys'])
        if not (ui['oldBlank'] and ui['ran']): bad.append('case 19: old plan %s' % ui)

        # ---- Setup list, timeline, CSV and strategy comparison (cases 20-23), driven through the real page ----
        def plan(over):
            pg.evaluate("""([o])=>{populateForm(Object.assign(getProfileData(),o)); mcRerunN=0; mcSeedShift=0; calculateRetirementPlan();}""", [over])
        # 20. Setup list: Quebec locked-in money cannot go to an ordinary RRSP/RRIF; the federal unlock needs confirmation until dates are given.
        plan(dict(W, liraBalance=100000, liraJurisdiction='quebec', rlifUnlockEnabled=False))
        mv = pg.evaluate("document.getElementById('movesList').getAttribute('data-moves')")
        if 'Quebec LIRA or LIF>RRSP or RRIF:blocked' not in mv or 'Quebec LIRA>Quebec LIF:eligible' not in mv or 'RRSP>RRIF:eligible' not in mv: bad.append('case 20: moves list %s' % mv)
        plan(dict(W, liraBalance=100000, liraJurisdiction='federal', rlifUnlockEnabled=True, rlifUnlockAge=65, rlifHasSpouse='no', rlifDepositDate='', rlifUnlockDate=''))
        mv = pg.evaluate("document.getElementById('movesList').getAttribute('data-moves')")
        if 'its own RLIF, then your existing RRSP (up to 50%):notmodelled' not in mv and 'its own RLIF, then a new RRSP (up to 50%):notmodelled' not in mv: bad.append('case 20: an old plan with no destination of its own must read the planner\'s named route %s' % mv)
        plan(dict(W, liraBalance=100000, liraJurisdiction='federal', rlifUnlockEnabled=True, rlifUnlockAge=65, rlifHasSpouse='no', rlifDepositDate='', rlifUnlockDate='', rlifSrc='lira', rlifDest='rrif:new'))
        mv = pg.evaluate("document.getElementById('movesList').getAttribute('data-moves')")
        if 'its own RLIF, then a new RRIF (up to 50%):confirm' not in mv: bad.append('case 20: named route without dates must be Scenario only: needs confirmation %s' % mv)
        plan(dict(W, liraBalance=100000, liraJurisdiction='federal', rlifUnlockEnabled=True, rlifUnlockAge=65, rlifHasSpouse='no', rlifDepositDate='2030-01-01', rlifUnlockDate='2030-03-15'))
        mv = pg.evaluate("document.getElementById('movesList').getAttribute('data-moves')")
        if '(up to 50%):blocked' not in mv: bad.append('case 20: out-of-window unlock %s' % mv)

        # 21. Timeline on screen, its CSV and the schedule CSV all come from the same list, in the order Open, Transfer, Withdraw.
        plan(W)
        tv = pg.evaluate("""()=>{const t=lastFinalRun.acctTimeline, dom=[...document.querySelectorAll('#acctTimelineBox tr[data-move]')].map(r=>r.getAttribute('data-move')),
          csv=acctMovesCsv().split('\\n'), sched=buildScheduleCsv('summary'), first=acctMovesCsv().split('\\n\\n')[0].split('\\n');
          return {types:t.map(e=>e.type), dom, n:first.length-1, tail:sched.split('\\n').slice(-(csv.length)), csv, years:t.map(e=>e.year+':'+e.type)}}""")
        if tv['dom'] != tv['types']: bad.append('case 21: screen timeline %s differs from the data %s' % (tv['dom'], tv['types']))
        if tv['n'] != len(tv['types']) or tv['tail'] != tv['csv']: bad.append('case 21: CSV differs from the timeline')
        order = {'Open RRIF': 0, 'Open LIF': 0, 'Transfer': 1, 'Withdraw': 2}
        byyear = {}
        for e in tv['years']:
            y, t = e.split(':'); byyear.setdefault(y, []).append(order[t])
        if any(v != sorted(v) for v in byyear.values()): bad.append('case 21: events out of order %s' % tv['years'])

        # 22. Comparison: an infeasible low-tax strategy cannot win; baseline and no-optional-transfers are always shown; nothing is applied.
        plan(dict(BASE, currentAge=60, targetAge=60, alreadyRetired=True, currentRrsp=0, currentNonReg=0, liraBalance=300000, liraJurisdiction='federal', spendAmount=600,
                  returnPre=0, returnPost=0, rrifAlready='off', rrifConvList=[], cmpOptLif='on', lifOpenAge=0, bellDcBalance=0, lifMaxPct=0))
        before = pg.evaluate("(()=>{const o=getProfileData(); delete o.timestampMs; return JSON.stringify(o)})()")
        pg.evaluate("ptAccountMoves()")
        cm = pg.evaluate("""()=>[...document.querySelectorAll('#ptBoxMoves tr')].slice(1).map(r=>({t:r.children[0].textContent, lasts:r.children[3].textContent, rank:r.children[6].textContent, best:r.className==='best'}))""")
        late = [r for r in cm if r['t'].startswith('Open the LIF at 70')]
        if not late or late[0]['lasts'] == 'Yes' or not late[0]['rank'].startswith('Not ranked'): bad.append('case 22: an unfunded strategy was ranked %s' % cm)
        if any(r['best'] and r['lasts'] != 'Yes' for r in cm): bad.append('case 22: the best row does not fund spending %s' % cm)
        if not cm or not cm[0]['t'].startswith('Your plan as entered') or not any(r['t'].startswith('No optional transfers') for r in cm): bad.append('case 22: baseline or no-transfer row missing %s' % cm)
        if pg.evaluate("(()=>{const o=getProfileData(); delete o.timestampMs; return JSON.stringify(o)})()") != before: bad.append('case 22: the comparison changed the plan')
        txt = pg.evaluate("document.getElementById('ptBoxMoves').textContent")
        if 'best of the strategies tested' not in txt: bad.append('case 22: wording')
        # 22b. Bell-only deferred baseline. Bell stays deferred and pays nothing in this planner, so an unconfirmed exit does not block ranking:
        #      holding Bell money is not a Bell move. (Rewritten: it used to assert that an unconfirmed Bell balance ranked nothing.)
        import datetime
        CY0 = datetime.date.today().year
        BELL = dict(BASE, currentAge=60, targetAge=60, alreadyRetired=True, currentRrsp=0, currentNonReg=300000, liraBalance=0, bellDcBalance=300000, spendAmount=600, returnPre=0, returnPost=0,
                    rrifAlready='off', rrifConvList=[], cmpOptLif='on')
        def rows_of():
            pg.evaluate("ptAccountMoves()")
            return pg.evaluate("""()=>window.__movesDebug.map(k=>({id:k.id, funded:k.funded, usesUnlock:k.usesUnlock, mv:k.bellMove, blocked:k.blocked, rank:[...document.querySelectorAll('#ptBoxMoves tr')].slice(1).find(r=>r.children[0].textContent===k.label).children[6].textContent}))""")
        def notes_text():
            return pg.evaluate("[...document.querySelectorAll('.note-text')].map(e=>e.textContent).join(' || ')")
        for tag, over in (('unconfirmed', dict(bellExitConfirmed='', bellExitDate='')), ('box ticked, no date', dict(bellExitConfirmed='on', bellExitDate='')),
                          ('old date', dict(bellExitConfirmed='on', bellExitDate='2020-01-01')), ('future date', dict(bellExitConfirmed='on', bellExitDate='2031-01-01')),
                          ('date, not confirmed', dict(bellExitConfirmed='', bellExitDate='2020-01-01'))):
            plan(dict(BELL, **over)); r1 = rows_of(); t1 = pg.evaluate("document.getElementById('ptBoxMoves').textContent")
            if not r1 or any(r['funded'] and not r['rank'].startswith('#') for r in r1) or not r1[0]['rank'].startswith('#'): bad.append('case 22b: Bell-only deferred baseline (%s) should rank funded rows %s' % (tag, r1))
            if any(r['mv'] or r['blocked'] for r in r1) or 'None of the strategies tested can be ranked' in t1 or 'exit not confirmed' in t1 or 'before the confirmed Bell' in t1: bad.append('case 22b: holding Bell must not block a row (%s) %s' % (tag, r1))
            if any(r['id'].startswith('lif') for r in r1): bad.append('case 22b: a Bell-only plan has no LIRA to open as a LIF, so no LIF rows (%s) %s' % (tag, [r['id'] for r in r1]))
            st = pg.evaluate("({pool:lastFinalRun.endState.pool, draws:lastFinalRun.scheduleRows.reduce((t,x)=>t+(x.bellDraw||0),0), xf:lastFinalRun.acctTransfers.length, acc:lastFinalRun.bellAccess.status})")
            if st['draws'] != 0 or st['xf'] != 0 or abs(st['pool'] - 300000) > 1: bad.append('case 22b: Bell must stay deferred and untouched (%s) %s' % (tag, st))
        print('RESULT Bell-only deferred baseline ranks:', [(r['id'], r['rank'][:10]) for r in r1])
        # The stale cash-access wording is gone, and the section 14.8 note is in BOTH panels: Setup (#movesList) and the actual Results summary (#summaryOutput), tested separately.
        plan(dict(BELL, bellExitConfirmed='', bellExitDate=''))
        pg.evaluate("renderMoves()")
        setup_t = pg.evaluate("document.getElementById('movesList').textContent")
        res_t = pg.evaluate("document.getElementById('summaryOutput').textContent")
        STALE = ('cash access', 'can be drawn or moved', 'no money is taken from the bell', 'as you cited', 'drawn like a lif', 'next january', 'access starts', 'route possible from')
        for where, tx in (('Setup', setup_t), ('Results', res_t)):
            low = tx.lower()
            for w in STALE:
                if w in low: bad.append('case 22b: stale Bell wording %r in %s: %s' % (w, where, tx[:300]))
            if 'bell pension (deferred, pays nothing)' not in low: bad.append('case 22b: %s lacks the deferred Bell label' % where)
            if 'Bell Retirement Income (in-plan variable benefit): Not modelled' not in tx: bad.append('case 22b: %s lacks the Bell Retirement Income Not modelled heading' % where)
            for need in ('14.8', 'Registered Plans technical manual', 'not for an external LIF or RLIF', 'terms still need confirmation', 'nil before the year the member turns 72', 'not counted as spendable cash'):
                if need not in tx: bad.append('case 22b: %s lacks %r: %s' % (where, need, tx[:300]))
        if 'Bell DC pension → locked-in RRSP or LIF' not in setup_t or 'does not move Bell pension money' not in setup_t: bad.append('case 22b: the Bell-to-LIF move row should read Not modelled %s' % setup_t[:300])
        # A confirmed date: both panels name the actual date, say the scenario depends on its own deposit and unlock, and never talk about the next January.
        for dtv in ('2020-01-01', '%d-06-15' % (CY0 + 3)):
            plan(dict(BELL, bellExitConfirmed='on', bellExitDate=dtv)); pg.evaluate("renderMoves()")
            for where, tx in (('Setup', pg.evaluate("document.getElementById('movesList').textContent")), ('Results', pg.evaluate("document.getElementById('summaryOutput').textContent"))):
                low = tx.lower()
                if dtv not in tx or 'own dated deposit and unlock' not in tx: bad.append('case 22b: %s must show the confirmed date %s and the deposit/unlock dependency: %s' % (where, dtv, tx[:300]))
                for w in STALE:
                    if w in low: bad.append('case 22b: stale %r in %s for date %s' % (w, where, dtv))
        # 23. Unlock candidates are listed but never ranked while dates / attestation are missing; with all confirmed they can be ranked.
        U = dict(BASE, currentAge=60, targetAge=60, alreadyRetired=True, currentRrsp=50000, rrifAlready='on', rrifOpenBal=0, currentNonReg=0, liraBalance=200000, liraJurisdiction='federal',
                 spendAmount=1500, returnPre=0, returnPost=0, rrifConvList=[], cmpOptRlif='on', rlifUnlockEnabled=False, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifHasSpouse='no')
        plan(dict(U, rlifDepositDate='', rlifUnlockDate=''))
        pg.evaluate("ptAccountMoves()")
        ur = pg.evaluate("""()=>[...document.querySelectorAll('#ptBoxMoves tr')].slice(1).filter(r=>/^Unlock/.test(r.children[0].textContent)).map(r=>r.children[6].textContent)""")
        if not ur or any(not x.startswith('Not ranked') for x in ur): bad.append('case 23: unconfirmed unlock ranked %s' % ur)
        plan(dict(U, rlifDepositDate='2026-03-01', rlifUnlockDate='2026-04-01', rlifSpouseAttest='yes'))
        pg.evaluate("ptAccountMoves()")
        ur = pg.evaluate("""()=>[...document.querySelectorAll('#ptBoxMoves tr')].slice(1).filter(r=>/^Unlock/.test(r.children[0].textContent)).map(r=>r.children[6].textContent)""")
        # even fully confirmed, never ranked: the RLIF is not held as its own balance in this planner
        if not ur or any(not (x.startswith('Not ranked') and ('Scenario only' in x or 'Not modelled' in x or 'Blocked' in x)) for x in ur): bad.append('case 23: unlock ranked or reason missing %s' % ur)

        # 24. An older plan whose RRIF balance was never confirmed (whole balance assumed to be the RRIF) is not ranked; confirming it brings ranking back.
        A = dict(BASE, currentAge=70, targetAge=70, alreadyRetired=True, currentRrsp=200000, spendAmount=500, returnPre=0, returnPost=0, rrifConvList=[], cmpOptRrif='on')
        plan(dict(A, rrifAlready='on', rrifOpenBal=None)); pg.evaluate("ptAccountMoves()")
        t1 = pg.evaluate("document.getElementById('ptBoxMoves').textContent")
        if 'None of the strategies tested can be ranked' not in t1 or 'confirm how much' not in t1: bad.append('case 24: ambiguous legacy RRIF balance was ranked')
        plan(dict(A, rrifAlready='on', rrifOpenBal=200000)); pg.evaluate("ptAccountMoves()")
        t2 = pg.evaluate("document.getElementById('ptBoxMoves').textContent")
        if 'best of the strategies tested' not in t2: bad.append('case 24: confirmed balance still unranked')
        # 24b. Quebec wording: no standard direct transfer, and cash withdrawals are not direct transfers
        q = pg.evaluate("ACCT_RULES.moveList({hasRrsp:true,quebecLira:true}).map(m=>m.reasons.join(' ')).join(' | ')")
        if 'no standard direct transfer' not in q.lower() or 'taxable cash withdrawal' not in q or ' never ' in q: bad.append('case 24b: Quebec wording %s' % q)

        # 22c. A separate LIRA-to-LIF strategy is NOT gated by Bell: Bell is deferred and never opens with the LIRA. (Rewritten: it used to block the LIRA row while Bell was held.)
        import datetime
        CY = datetime.date.today().year
        B2 = dict(BASE, currentAge=50, targetAge=60, alreadyRetired=False, currentRrsp=0, currentNonReg=600000, liraBalance=100000, liraJurisdiction='federal', bellDcBalance=300000, spendAmount=600, returnPre=0, returnPost=0,
                  rrifAlready='off', rrifConvList=[], cmpOptLif='on', bellExitConfirmed='on', lifOpenAge=0)
        def bell_rows(over):
            plan(dict(B2, **over)); pg.evaluate("ptAccountMoves()")
            return pg.evaluate("""()=>window.__movesDebug.map(k=>({id:k.id, mv:k.bellMove, funded:k.funded, blocked:k.blocked, bd:(k.tl.find(e=>e.type==='Withdraw'&&/Bell/.test(e.source))||{}).year||null,
                opens:k.tl.filter(e=>e.type==='Open LIF').map(e=>e.year),
                rank:[...document.querySelectorAll('#ptBoxMoves tr')].slice(1).find(r=>r.children[0].textContent===k.label).children[6].textContent}))""")
        dt = '%d-01-01' % (CY + 8)       # confirmed Bell eligible date AFTER the LIF would open at 55 (CY+5)
        for tag, over in (('confirmed future date', dict(bellExitDate=dt)), ('unconfirmed', dict(bellExitConfirmed='', bellExitDate='')), ('confirmed, no date', dict(bellExitDate=''))):
            rb = bell_rows(over)
            l55 = [r for r in rb if r['id'] == 'lif55']
            if not l55: bad.append('case 22c: lif55 row missing (%s) %s' % (tag, rb)); continue
            r0 = l55[0]
            if not r0['rank'].startswith('#') or r0['mv'] or r0['blocked']: bad.append('case 22c: a separate LIRA-to-LIF row before the Bell date must rank, with no Bell move (%s): %s' % (tag, r0))
            if r0['opens'] != [CY + 10] or r0['bd'] is not None: bad.append('case 22c: the LIRA should open as a LIF in the first simulated year %d and Bell should not draw (%s): %s' % (CY + 10, tag, r0))
            if any(r['rank'].startswith('Not ranked') or r['blocked'] for r in rb if not r['id'].startswith('rlif:')): bad.append('case 22c: no row should be blocked just because Bell is held (%s) %s' % (tag, rb))
            if 'cannot open the LIRA alone' in pg.evaluate("document.getElementById('ptBoxMoves').textContent"): bad.append('case 22c: stale "opens Bell and the LIRA together" wording')
            st = pg.evaluate("({pool:lastFinalRun.endState.pool})")
        print('RESULT LIRA-to-LIF rows with Bell held:', [(r['id'], r['opens'], r['rank'][:10]) for r in rb])
        # the run behind a LIRA-to-LIF row leaves Bell untouched
        plan(dict(B2, bellExitDate=dt, lifOpenAge=55))
        st = pg.evaluate("({pool:lastFinalRun.endState.pool, draws:lastFinalRun.scheduleRows.reduce((t,x)=>t+(x.bellDraw||0),0), xf:lastFinalRun.acctTransfers.filter(x=>/bell/.test(String(x.srcId||x.from))).length})")
        if st['draws'] != 0 or st['xf'] != 0 or st['pool'] < 300000 - 1: bad.append('case 22c: Bell must stay deferred when the LIRA opens as a LIF %s' % st)
        # A LIRA-only plan is also unaffected.
        rl = bell_rows(dict(bellDcBalance=0, bellExitConfirmed='', bellExitDate=''))
        if not any(r['rank'].startswith('#') for r in rl) or any(r['mv'] for r in rl): bad.append('case 22c: a LIRA-only plan was gated by Bell %s' % rl)

        # 22d. Bell funded ONLY by projected contributions (zero starting balance) beside a separate LIRA: still deferred, still not a gate. (Rewritten: it used to assert no row ranks without confirmation.)
        Z = dict(B2, bellDcBalance=0, contribBellDc=10000, liraBalance=100000, liraJurisdiction='federal', bellExitConfirmed='', bellExitDate='')
        rz = bell_rows(Z)
        tz = pg.evaluate("document.getElementById('ptBoxMoves').textContent")
        usesB = pg.evaluate("window.__movesDebug.map(k=>k.usesBell)")
        if not usesB or not all(usesB): bad.append('case 22d: Bell contributions with a zero balance were not seen as Bell money %s' % usesB)
        if not any(r['rank'].startswith('#') for r in rz) or any(r['funded'] and not r['rank'].startswith('#') for r in rz if not r['id'].startswith('rlif:')) or any(r['mv'] or r['blocked'] for r in rz if not r['id'].startswith('rlif:')) or 'exit not confirmed' in tz: bad.append('case 22d: holding contribution-funded Bell must not block rows %s' % rz)
        z = pg.evaluate("({pool:lastFinalRun.endState.pool, draws:lastFinalRun.scheduleRows.reduce((t,x)=>t+(x.bellDraw||0),0)})")
        print('RESULT zero Bell balance + contributions + LIRA, no confirmation:', [(r['id'], r['rank'][:10]) for r in rz])
        rz2 = bell_rows(dict(Z, bellExitConfirmed='on', bellExitDate=dt))
        if any(r['mv'] or r['blocked'] or r['rank'].startswith('Not ranked') for r in rz2 if not r['id'].startswith('rlif:')) or not any(r['id'] == 'lif55' and r['rank'].startswith('#') for r in rz2): bad.append('case 22d: a LIRA-to-LIF row before the Bell date should rank %s' % rz2)
        plan(Z); mv = pg.evaluate("document.getElementById('movesList').getAttribute('data-moves')")
        if 'Bell DC pension' not in mv: bad.append('case 22d: Setup list lacks the Bell rows %s' % mv)
        rz3 = bell_rows(dict(Z, alreadyRetired=True, currentAge=60, targetAge=60))
        if not any(r['rank'].startswith('#') for r in rz3) or any(r['mv'] for r in rz3): bad.append('case 22d: contributions that never run gated the plan %s' % rz3)
        pr = pg.evaluate("ACCT_RULES.bellExitCheck({balance:0,funded:true,confirmed:'',dest:'lif'}).status+'/'+ACCT_RULES.bellExitCheck({balance:0,confirmed:'',dest:'lif'}).status")
        if pr != 'confirm/blocked': bad.append('case 22d: bellExitCheck funded flag %s' % pr)

        # 22e. A valid DATED Bell-to-RLIF scenario: its row carries the Bell transfer record, stays Scenario only and Not ranked; the rows that leave Bell deferred still rank.
        BR = dict(BASE, currentAge=60, targetAge=60, alreadyRetired=True, currentRrsp=100000, rrifAlready='off', rrifConvList=[], currentNonReg=300000, liraBalance=0, bellDcBalance=300000, spendAmount=600,
                  returnPre=0, returnPost=0, cmpOptLif='on', lifOpenAge=0, cmpOptRlif='on', rlifUnlockEnabled=False, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifHasSpouse='no',
                  bellExitConfirmed='on', bellExitDate='%d-01-01' % CY, rlifDepositDate='%d-02-01' % CY, rlifUnlockDate='%d-03-01' % CY)
        plan(BR); rr = rows_of()
        route = [r for r in rr if r['id'].startswith('rlif:bell:')]
        moved = [r for r in route if r['mv']]
        if not route or not moved: bad.append('case 22e: no dated Bell-to-RLIF row carried a transfer record %s' % rr)
        if any(not r['rank'].startswith('Not ranked') or 'Scenario only' not in r['rank'] for r in moved): bad.append('case 22e: a Bell-to-RLIF row must stay Scenario only and unranked %s' % moved)
        if any(r['mv']['year'] != CY or 'Bell' not in r['mv']['what'] for r in moved): bad.append('case 22e: the Bell transfer should be dated %d %s' % (CY, moved))
        base_row = [r for r in rr if r['id'] == 'base']
        none_row = [r for r in rr if r['id'] == 'none']
        if not base_row or not base_row[0].get('mv'): bad.append('case 22e: the planner\'s own row must move the Bell money now %s' % rr)
        if not none_row or none_row[0].get('mv') or not none_row[0]['rank'].startswith('#'): bad.append('case 22e: the explicit no-transfers row must still leave Bell alone and rank %s' % rr)
        best = pg.evaluate("document.querySelector('#ptBoxMoves tr.best') ? document.querySelector('#ptBoxMoves tr.best').children[0].textContent : ''")
        if best.startswith('Unlock'): bad.append('case 22e: a Bell-to-RLIF scenario was highlighted as the best row %s' % best)
        # a dated route whose eligible date is later than the deposit: no transfer record, and no Bell move is claimed for that row
        plan(dict(BR, bellExitDate='%d-01-01' % (CY + 3))); rr2 = rows_of()
        if any(r['mv'] for r in rr2) or any(r['rank'].startswith('#') and r['id'].startswith('rlif') for r in rr2): bad.append('case 22e: a Bell route before the eligible date must make no transfer and never rank %s' % rr2)
        print('RESULT valid dated Bell-to-RLIF scenario:', [(r['id'], r['mv']['year'] if r['mv'] else None, r['rank'][:14]) for r in rr])

        # 22f. Midyear confirmed date, same-year deposit and unlock AFTER it: the transfer happens in that year, and every displayed status agrees: Scenario only, Not ranked.
        plan(dict(BR, bellExitDate='%d-06-01' % CY, rlifDepositDate='%d-07-01' % CY, rlifUnlockDate='%d-08-01' % CY, rlifDest='rrsp:new', rlifSrc='bell', rlifUnlockEnabled=True, cmpOptRlif='on'))
        pg.evaluate("renderMoves()")
        info = pg.evaluate("""()=>({x:lastFinalRun.acctTransfers.filter(t=>t.kind==='to-rlif'||t.kind==='direct').map(t=>({kind:t.kind,year:t.year,src:t.srcId||t.from,amt:t.amount})), st:lastFinalRun.routeStatus&&lastFinalRun.routeStatus.status,
            label:lastFinalRun.routeStatus&&lastFinalRun.routeStatus.label, skipped:lastFinalRun.routeSkipped})""")
        setup_m = pg.evaluate("document.getElementById('movesList').textContent"); res_m = pg.evaluate("document.getElementById('summaryOutput').textContent")
        if info['skipped'] or not [t for t in info['x'] if t['kind'] == 'to-rlif' and t['year'] == CY and 'bell' in str(t['src']).lower() and t['amt'] > 1000]: bad.append('case 22f: a midyear-dated Bell route with deposit and unlock after the date must transfer in %d: %s' % (CY, info))
        if not [t for t in info['x'] if t['kind'] == 'direct' and t['year'] == CY]: bad.append('case 22f: the direct transfer to the named account is missing %s' % info)
        if info['st'] != 'confirm' or info['label'] != 'Scenario only: needs confirmation': bad.append('case 22f: the route status must stay Scenario only %s' % info)
        if 'Scenario only: needs confirmation' not in setup_m or ('%d: ' % CY) not in setup_m or 'Bell DC pension' not in setup_m: bad.append('case 22f: Setup must show the dated transfer with its Scenario only status %s' % setup_m[:400])
        if 'No transfer in your last calculated plan' in setup_m or 'No transfer was made' in res_m or 'no transfer was made' in res_m.lower(): bad.append('case 22f: Setup/Results claim no transfer although one happened')
        for where, tx in (('Setup', setup_m), ('Results', res_m)):
            if '%d-06-01' % CY not in tx or 'own dated deposit and unlock' not in tx: bad.append('case 22f: %s must name the confirmed date and the dated dependency' % where)
            for w in STALE:
                if w in tx.lower(): bad.append('case 22f: stale %r in %s' % (w, where))
        rr3 = rows_of(); mrows = [r for r in rr3 if r['id'].startswith('rlif:bell:') and r['mv']]
        if not mrows or any(not r['rank'].startswith('Not ranked') or 'Scenario only' not in r['rank'] or r['mv']['year'] != CY for r in mrows): bad.append('case 22f: strategy rows must show the Bell transfer in %d, Scenario only and Not ranked %s' % (CY, rr3))
        if any(r['rank'].startswith('#') and r['id'].startswith('rlif') for r in rr3): bad.append('case 22f: a route row ranked %s' % rr3)
        # deposit BEFORE the midyear date, unlock after: no transfer, and the reason says so
        plan(dict(BR, bellExitDate='%d-06-01' % CY, rlifDepositDate='%d-05-01' % CY, rlifUnlockDate='%d-08-01' % CY, rlifDest='rrsp:new', rlifSrc='bell', rlifUnlockEnabled=True, cmpOptRlif='on'))
        if pg.evaluate("lastFinalRun.acctTransfers.filter(t=>t.kind==='to-rlif').length") != 0: bad.append('case 22f: a deposit before the confirmed date must make no transfer')

        # 25. Manual unlock ON, comparison option OFF: every row that moves money through the unlock is Not ranked (the baseline included),
        #     the results stay visible, and rows that do not use it can still rank. Missing and confirmed paperwork both checked.
        M = dict(U, cmpOptRlif='off', rlifUnlockEnabled=True, cmpOptLif='on', lifOpenAge=0, currentNonReg=300000, liraBalance=200000, spendAmount=600, rlifSrc='lira', rlifDest='rrif:new', bellDcBalance=0, bellExitConfirmed='', bellExitDate='')
        #     The confirmed dates are built from CY, not typed in: a date in a past calendar year counts as already done, so a
        #     hard-coded year turns this case red every January.
        for tag, over in (('missing paperwork', dict(rlifDepositDate='', rlifUnlockDate='')), ('confirmed paperwork', dict(rlifDepositDate='%d-03-01' % CY, rlifUnlockDate='%d-04-01' % CY, rlifSpouseAttest='yes'))):
            plan(dict(M, **over)); rr = rows_of()
            dbg = pg.evaluate("window.__movesDebug.map(k=>({id:k.id, why:k.blocked}))")
            users = [r for r in rr if r['usesUnlock']]; others = [r for r in rr if not r['usesUnlock']]
            if not users or not any(r['id'] == 'base' for r in users): bad.append('case 25 (%s): the baseline should be using the unlock %s' % (tag, rr))
            if any(not r['rank'].startswith('Not ranked') or not any(w in r['rank'] for w in ('Scenario only', 'Not modelled', 'Blocked')) for r in users): bad.append('case 25 (%s): a row that uses the unlock ranked or lacks the reason %s' % (tag, rr))
            if not any(r['id'] == 'none' and r['rank'].startswith('#') for r in rr): bad.append('case 25 (%s): the no-unlock row should still rank %s' % (tag, rr))
            tx = pg.evaluate("document.getElementById('ptBoxMoves').textContent")
            if 'keep their results but are Not ranked' not in tx or '$' not in tx: bad.append('case 25 (%s): results/explanation not shown' % tag)
            if tag.startswith('missing') and 'needs confirmation' not in tx: bad.append('case 25: missing paperwork not mentioned')
            if tag.startswith('confirmed') and 'cannot verify' not in tx: bad.append('case 25: confirmed paperwork should still say it cannot be verified')
            print('RESULT unlock off-option,', tag, [(r['id'], 'unlock' if r['usesUnlock'] else '-', r['rank'][:10]) for r in rr])

        # 26. An RRIF that is already open is kept in every RRSP timing row: same opening balance, same minimum; only the remaining RRSP moves.
        E = dict(BASE, alreadyRetired=False, currentAge=64, targetAge=67, workIncomeAmt=80000, spendAmount=300, livesAlone='yes', currentRrsp=400000, rrifAlready='on', rrifOpenBal=100000, rrifOpenYear=0,
                 rrifConvList=[], returnPre=0, returnPost=0, currentNonReg=0, nonRegCapitalGainsPct=0, cmpOptRrif='on', cmpOptLif='off', cmpOptRlif='off', cmpOptExtra='off')
        plan(E); pg.evaluate("ptAccountMoves()")
        tm = pg.evaluate("window.__movesDebug.map(k=>({id:k.id, over:k.over, tl:k.tl}))")
        ids = [k['id'] for k in tm]
        if not all(i in ids for i in ('all65', 'all70', 'half65')): bad.append('case 26: timing rows missing %s' % ids)
        firsts = {}
        for k in tm:
            if any(e['type'] == 'Open RRIF' for e in k['tl']): bad.append('case 26: %s re-opened the RRIF' % k['id'])
            if any(x in k['over'] for x in ('rrifAlready', 'rrifOpenBal', 'rrifOpenYear')): bad.append('case 26: %s overrides the existing RRIF settings %s' % (k['id'], k['over']))
            w = [e for e in k['tl'] if e['type'] == 'Withdraw' and e['source'] == 'RRIF']
            firsts[k['id']] = (w[0]['jan1'], w[0]['ageUsed'], round(w[0]['required'], 2)) if w else None
            tr = [e['amount'] for e in k['tl'] if e['type'] == 'Transfer']
            if k['id'] == 'all65' and tr != [300000]: bad.append('case 26: all65 should move only the remaining 300000, got %s' % tr)
            if k['id'] == 'half65' and tr[:1] != [150000]: bad.append('case 26: half65 should move half of the remaining RRSP (150000), got %s' % tr)
        if len(set(v for v in firsts.values())) != 1 or None in firsts.values() or firsts['base'][0] != 100000: bad.append('case 26: the existing RRIF minimum differs between rows %s' % firsts)
        print('RESULT existing RRIF kept (first RRIF withdrawal: jan1, age used, required):', firsts)
        # no remaining RRSP (all of it is the RRIF) or an older plan with no stated RRIF balance: no timing rows at all
        plan(dict(E, rrifOpenBal=400000)); pg.evaluate("ptAccountMoves()")
        if any(k in pg.evaluate("window.__movesDebug.map(k=>k.id)") for k in ('all60', 'all65', 'all70', 'half65')): bad.append('case 26: timing rows offered with no RRSP left to move')
        plan(dict(E, rrifOpenBal=None)); pg.evaluate("ptAccountMoves()")
        if any(k in pg.evaluate("window.__movesDebug.map(k=>k.id)") for k in ('all60', 'all65', 'all70', 'half65')): bad.append('case 26: timing rows offered for a legacy whole-balance RRIF')
        br.close()
    for b in bad: print('FAIL', b)
    print('OK: RRSP vs RRIF (minimum, withholding, pension income, partial conversion, age 71, younger spouse, working-year moves, locked-in gates)' if not bad else 'FAIL: %d problem(s)' % len(bad))
    sys.exit(1 if bad else 0)

main()
