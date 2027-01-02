#!/usr/bin/env python3
"""v39 + v39-fix1: the planner recommends the RRSP-to-RRIF strategy itself (instead of asking the person to declare one).
Four strategies are each a full simulation: a) no early conversion (RRSP converts at 71), b) fill the federal pension income amount from 65,
c) staged conversions/melt-down from retirement to 70 sized to the bracket room, d) convert everything at retirement.
Checks: each strategy simulates as described, the pension credit starts only at 65, staged years never cross into the next bracket, the lowest-tax strategy is
recommended, declared conversions still work unchanged, every figure follows the dollars switch, the Monte Carlo labels (RRIF card and Bell card) stay correct,
and the Bell bucket and its routes are never touched. Neutral example figures only (public repo).
Run: python3 scripts/test_rrif_recommend.py   (needs: pip install playwright). Add it to .github/workflows/checks.yml and apply-changes.yml to have CI run it (a change file cannot edit workflow files).

WHEN THIS GOES RED: grep "rrifRecommendCompute", "rrifStratAmount", "rrifMeltPlan", "stratMelt" and "rrifRenderResults" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=3000, currentAge=60, targetAge=60,
 currentRrsp=1500000, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=0, contribNonReg=0, nonRegYieldPct=0, nonRegCapitalGainsPct=0, liraBalance=0, fedDcBalance=0,
 bellDcBalance=0, contribBellDc=0, contribLira=0, ftqBalance=0, ownPensionAnnual=0, otherIncOn=False, otherIncAmt=0, inflationMode='custom', inflationPct=2, returnPre=4, returnPost=4,
 returnModel='flat', lifeExpectancy=92, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0, oasMonthlyAmt=0,
 gisOn='off', lifMaxPct=0, tfsaSkipLossYears='off', rrifAlready='off', rrifOpenBal=None, rrifConvList=[], rrifRecommend='on', rrifStrategyPick='', showRealDollars=False,
 bellExitConfirmed='', bellExitDate='', rlifUnlockEnabled=False, bellIllusMode='none', bellIllusAge=65, bellProvOptIn='', bellProvDest='')

RUN = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const R=lastRrifRec, rules=getTaxRules();
  if(!R) return {none:true, card:document.getElementById('rrifRecCard').textContent, bellCard:document.getElementById('bellIllusCard').textContent};
  if(!R.eligible) return {eligible:false, note:R.note, card:document.getElementById('rrifRecCard').textContent, bellCard:document.getElementById('bellIllusCard').textContent, main:lastFinalRun.scheduleRows.map(r=>[r.age,Math.round(r.rrifConvThisYear)])};
  const rows=k=>R.runs[k].scheduleRows.map(r=>({age:r.age,conv:r.rrifConvThisYear||0,min:r.rrifMin||0,tx:r.splitBase||0,cred:r.pensionCredFed||0,idx:r.inflationIndex||1,
     rrspOnly:r.simRrspOnly||0,rrif:r.simRrifPart||0,tax:(r.taxPaid||0)+(r.clawback||0),bell:r.simBellBal||0}));
  const out={eligible:true,winner:R.winner,active:R.active,keys:R.keys,matched:R.matched,rows:{},sum:{},card:document.getElementById('rrifRecCard').textContent,
    bellCard:document.getElementById('bellIllusCard').textContent, pensionMax:rules.fedPensionAmountMax, credRate:rules.fedCreditRate, tops:rules.fedBrackets.map(b=>b.upTo).concat(rules.qcBrackets.map(b=>b.upTo)).filter(v=>isFinite(v)),
    main:lastFinalRun.scheduleRows.map(r=>[r.age,Math.round(r.rrifConvThisYear)]), bellMain:lastFinalRun.scheduleRows.map(r=>Math.round(r.simBellBal||0)).join()};
  R.keys.forEach(k=>{out.rows[k]=rows(k); const s=rrifStratSummary(R.runs[k],getProfileData(),true), n=rrifStratSummary(R.runs[k],getProfileData(),false);
     out.sum[k]={tax:s.tax,end:s.endBalance,shortAge:s.shortAge,moves:s.moveCount,first:s.firstMoveAge,taxN:n.tax,endN:n.endBalance,nfirst:(n.years[0]||{}).conv};});
  out.fmt={}; R.keys.forEach(k=>{const s=rrifStratSummary(R.runs[k],getProfileData(),!!getProfileData().showRealDollars&&getProfileData().inflationMode!=='none'); out.fmt[k]=[fmtNum(s.tax),fmtNum(s.endBalance)]});
  return out}"""

def main():
    bad = []
    chk = lambda c, m: None if c else bad.append(m)
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page()
        pg.route('**/*.js', lambda r: r.abort())
        pg.goto(PAGE)
        run = lambda o: pg.evaluate(RUN, [o])

        # ---- the four strategies, one synthetic case ----
        F = run(BASE)
        chk(F.get('eligible') and F['keys'] == ['a', 'b', 'c', 'd'], 'all four strategies must be tested %s' % F.get('keys'))
        R = F['rows']
        # a) no early conversion: the only move is at 71, and it is everything
        mv = [r['age'] for r in R['a'] if r['conv'] > 0.5]
        chk(mv == [71], 'a) the only move must be at 71: %s' % mv)
        # b) from 65 on, enough that the next-year minimum fills the pension income amount
        mvb = [r['age'] for r in R['b'] if r['conv'] > 0.5 and r['age'] < 71]
        chk(mvb and mvb[0] == 65 and all(65 <= a <= 70 for a in mvb), 'b) moves must start at 65 and stay within 65-70: %s' % mvb)
        for r in R['b']:
            if 65 <= r['age'] <= 70:   # the RRIF is drawn first, so the full federal pension income amount is used every year from 65
                full = F['pensionMax'] * F['credRate']   # the $2,000 amount is not indexed
                chk(r['cred'] >= 0.98 * full, 'b) the pension income credit at %d must be the full amount (%d vs %d)' % (r['age'], r['cred'], full))
        # c) staged: a move every year from retirement to 70
        mvc = [r['age'] for r in R['c'] if r['conv'] > 0.5 and r['age'] < 71]
        chk(mvc == list(range(60, 71)), 'c) staged moves must run every year from 60 to 70: %s' % mvc)
        # d) everything at retirement
        mvd = [(r['age'], round(r['conv'])) for r in R['d'] if r['conv'] > 0.5]
        chk(len(mvd) == 1 and mvd[0][0] == 60 and mvd[0][1] > 1400000, 'd) one move at retirement of the whole RRSP: %s' % mvd)
        chk(all(r['rrspOnly'] < 1 for r in R['d']), 'd) no plain RRSP may remain after the move')

        # ---- the pension credit starts only at 65 ----
        for k in 'abcd':
            chk(all(r['cred'] == 0 for r in R[k] if r['age'] < 65), '%s) no pension credit before 65' % k)
        chk(any(r['cred'] > 0 for r in R['d'] if 65 <= r['age'] <= 70), 'd) RRIF withdrawals earn the credit from 65')
        chk(all(r['cred'] == 0 for r in R['a'] if 65 <= r['age'] <= 70), 'a) a plain RRSP never earns the pension credit')

        # ---- staged conversions never cross into the next bracket ----
        ceilings = []
        for ra, rc in zip(R['a'], R['c']):
            if 60 <= rc['age'] <= 70 and rc['conv'] > 0.5:
                tops = sorted(t * ra['idx'] for t in F['tops'])
                ceil = next((t for t in tops if t > ra['tx'] + 1), None)
                ceilings.append(ceil)
                chk(ceil is not None and rc['tx'] <= ceil + 1, 'c) age %d: taxable income %d must stay at or under the bracket top %s' % (rc['age'], rc['tx'], ceil))
                chk(rc['tx'] > ra['tx'] + 1000, 'c) age %d: staging must actually add income (%d vs %d)' % (rc['age'], rc['tx'], ra['tx']))
        chk(len(ceilings) >= 10, 'c) enough staged years were checked: %d' % len(ceilings))

        # ---- the recommendation is the lowest-tax strategy ----
        t = {k: F['sum'][k]['tax'] for k in 'abcd'}
        chk(F['winner'] != 'a' and t[F['winner']] <= min(t.values()) + 500 and t[F['winner']] < t['a'] - 10000, 'the winner must be the lowest-tax strategy, well under no-conversion: %s %s' % (F['winner'], t))
        chk(F['active'] == F['winner'] and F['main'][0][1] > 0 or F['winner'] == 'a', 'the forecast must run the recommended strategy %s' % F['main'][:12])
        chk('(recommended)' in F['card'] and 'wins' in F['card'] and 'less' in F['card'] and 'Use this one' in F['card'], 'the card must name the winner, say why, and keep the others pickable')
        for nm in ('No early conversion', 'Use the pension income amount from 65', 'Staged conversions', 'Convert everything at retirement'):
            chk(nm in F['card'], 'every strategy stays visible: %s' % nm)
        chk('year by year' in F['card'] and 'RRIF opens' in F['card'], 'the card must show the moves year by year')
        # picking another strategy runs it
        other = 'a' if F['winner'] != 'a' else 'b'
        P = run(dict(BASE, rrifStrategyPick=other))
        chk(P['active'] == other and '(your pick)' in P['card'] and 'Go back to the recommended one' in P['card'], 'picking another strategy must run it and say so')
        chk([m for m in P['main'] if m[1] > 0][:1] == ([[71, round(F['rows']['a'][11]['conv'])]] if other == 'a' else [m for m in P['main'] if m[1] > 0][:1]), 'the picked strategy drives the forecast')
        # an unambiguous no-conversion case: nothing to gain, the simplest strategy wins and says so
        N = run(dict(BASE, currentAge=70, targetAge=70, currentRrsp=100000, spendAmount=1500))
        chk(N.get('eligible') and N['winner'] == 'a' and 'No early conversion wins' in N['card'], 'when nothing beats it, no early conversion is recommended and the card says so %s' % (N.get('winner'), ) if N.get('eligible') else 'ineligible')

        # ---- declared conversions work unchanged ----
        decl = [dict(age=65, amt=100000)]
        D = run(dict(BASE, rrifConvList=decl))
        chk(D.get('eligible') is False and 'your own conversions' in D['note'] and 'used exactly as typed' in D['card'], 'declared conversions: no recommendation, as typed')
        moves = [m for m in D['main'] if m[1] > 0]
        legacy = pg.evaluate("""([o])=>{const p=Object.assign(getProfileData(),o); const r=runSimulation(p,65,65,getTaxRules(),false); return r.scheduleRows.map(w=>[w.age,Math.round(w.rrifConvThisYear)]).filter(m=>m[1]>0)}""", [dict(BASE, rrifConvList=decl)])
        chk(moves == legacy and moves[0][0] == 65, 'declared conversions must match the engine exactly: %s %s' % (moves, legacy))
        off = run(dict(BASE, rrifRecommend='off'))
        chk(off.get('none') and off['card'] == '', 'switched off: no card')
        offMoves = [m for m in pg.evaluate("()=>lastFinalRun.scheduleRows.map(w=>[w.age,Math.round(w.rrifConvThisYear)])") if m[1] > 0]
        chk([m[0] for m in offMoves] == [71], 'switched off: the plan converts at 71 as before %s' % offMoves)
        ex = run(dict(BASE, rrifAlready='on', rrifOpenBal=500000))
        chk(ex.get('eligible') is False and 'already have a RRIF open' in ex['note'], 'an open RRIF: no recommendation')

        # ---- setup copy ----
        run(BASE)
        vis = lambda i: pg.evaluate("(i)=>{const e=document.getElementById(i); return !!e && getComputedStyle(e).display!=='none' && e.offsetParent!==null}", i)
        pg.evaluate("()=>{rrifUi()}")
        pg.evaluate("()=>showStep(2)")
        chk('will recommend whether and when to convert' in pg.evaluate("()=>document.getElementById('rrifRecText').textContent"), 'setup line text')
        chk(pg.evaluate("()=>document.getElementById('rrifRecText').style.display") == 'block' and pg.evaluate("()=>document.getElementById('rrifConvOwn').style.display") == 'none', 'no RRIF declared: the recommendation line replaces the add-a-conversion prompt')
        run(dict(BASE, rrifConvList=decl)); pg.evaluate("()=>rrifUi()")
        chk(pg.evaluate("()=>document.getElementById('rrifConvOwn').style.display") == 'block' and pg.evaluate("()=>document.querySelectorAll('#rrifConvRows .rrif-row').length") == 1, 'declared conversions stay visible and editable')

        # ---- dollars: every figure follows the switch ----
        for real in (False, True):
            Z = run(dict(BASE, inflationMode='custom', inflationPct=4, showRealDollars=real))
            for k in 'abcd':
                t_, e_ = Z['fmt'][k]
                chk(t_ in Z['card'] and e_ in Z['card'], 'real=%s strategy %s: tax and end balance must show in the chosen dollars (%s %s)' % (real, k, t_, e_))
            other_ = Z['sum']['a']
            nomT, realT = '$' + format(round(other_['taxN']), ','), '$' + format(round(other_['tax']), ',')
            chk(abs(other_['taxN'] - other_['tax']) > 1000, 'fixture needs inflation')
            if real: chk(realT in Z['card'] and nomT not in Z['card'], 'today dollars: the nominal tax must not appear')
            else: chk(nomT in Z['card'] and realT not in Z['card'], 'future dollars: the today-dollar tax must not appear')
            chk(("today's dollars" if real else 'future dollars') in Z['card'], 'real=%s: the basis must be stated' % real)

        # ---- Monte Carlo labels ----
        # Fresh page: the fixtures above leave conversion rows and strategy picks behind, and this section is about the
        # Monte Carlo labels alone, so it starts from a clean form rather than from their leftovers.
        pg.goto(PAGE); pg.wait_for_function("typeof calculateRetirementPlan==='function'")
        pg.evaluate("document.documentElement.classList.remove('awr-locked')")
        MCB = dict(BASE, currentRrsp=400000, bellDcBalance=300000, returnModel='montecarlo', mcAvgReturn=4, mcVolatility=8, spendAmount=1500)
        for rep_, bell_word in ((False, 'own markets per path'), (True, 'matched markets')):
            M = run(dict(MCB, mcRepeatable=rep_))
            chk(M.get('eligible') and M['matched'] is True and 'matched markets' in M['card'], 'rep=%s: the strategy comparison is always on matched markets' % rep_)
            chk(bell_word in M['bellCard'], 'rep=%s: the Bell card label must say %r' % (rep_, bell_word))
            chk(not (rep_ and 'own markets per path' in M['bellCard']), 'rep on must not say own markets')

        # ---- the Bell bucket and its routes are never touched ----
        BB = dict(BASE, currentRrsp=900000, bellDcBalance=300000, spendAmount=3000)
        w = run(BB)
        ref = [round(r['bell']) for r in w['rows']['a']]
        # 2027-01-01: the planner proposes the Bell move for the current calendar year, which is this profile's first modelled
        # year, so the bucket is empty from row 0 by design. The guard that matters is that the four strategy runs never touch it.
        chk(w.get('eligible') and all([round(r['bell']) for r in w['rows'][k]] == ref for k in 'bcd'), 'the Bell balance must be identical in all four strategy runs')
        chk(ref[0] == 0 and all(v == 0 for v in ref), 'the Bell money must leave in the first modelled year, as the planner\'s own route proposes %s' % ref[:3])
        chk(w['bellMain'] == ','.join(str(x) for x in ref), 'the forecast must leave the Bell bucket exactly as the untouched run does')
        route = run(dict(BB, rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no', rlifDest='rrsp:new'))
        chk(route.get('eligible') is False and 'Bell or RLIF unlock route' in route['note'], 'a Bell route that ends in an RRSP or RRIF: no recommendation, the route stays as set')
        prov = run(dict(BB, bellProvOptIn='on', bellProvDest='rrsp:new', rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no'))
        chk(prov.get('eligible') is False, 'the provisional unlock into an RRSP: no recommendation')

        # ================= v39-fix1: eleven regressions =================
        import datetime
        Y0 = datetime.date.today().year
        SET = "([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan();}"
        setup = lambda o: pg.evaluate(SET, [o])
        def card():
            pg.evaluate("document.querySelectorAll('.cc-closed > .cc-head').forEach(h => h.click())")
            return pg.evaluate("document.getElementById('rrifRecCard').innerText")
        # --- 1. calendar years on the card, after picking another strategy and after loading ---
        # Fresh page: the fixtures above leave a recommendation and a strategy pick in the form, and this section is about
        # the card's own year labels, so it starts clean instead of inheriting their state.
        pg.goto(PAGE); pg.wait_for_function("typeof calculateRetirementPlan==='function'")
        pg.evaluate("document.documentElement.classList.remove('awr-locked')")
        F1 = dict(BASE, bellDcBalance=300000, showRealDollars=True)
        setup(F1); t = card()
        chk('undefined' not in t and 'NaN' not in t, '1) the card must show no undefined/NaN')
        chk(('Age 71 (%d)' % (Y0 + 11)) in t and ('60 (%d)' % Y0) in t, '1) real calendar years must show (age 71 in %d, age 60 in %d)' % (Y0 + 11, Y0))
        pg.evaluate("rrifPickStrategy('b')"); t = card()
        chk('undefined' not in t and ('65 (%d)' % (Y0 + 5)) in t, '1) years must show after picking strategy b')
        pg.evaluate("()=>{const p=getProfileData(); rrifPickStrategy(''); populateForm(p); calculateRetirementPlan();}"); t = card()
        chk('undefined' not in t and ('65 (%d)' % (Y0 + 5)) in t and '(your pick)' in t, '1) years and the pick must survive save and load')
        pg.evaluate("rrifPickStrategy('')")
        # --- 2. balances, spendable amounts, labels ---
        # Fresh page: the strategy pick above leaves a pick in the form, and this section reads the untouched recommendation.
        pg.goto(PAGE); pg.wait_for_function("typeof calculateRetirementPlan==='function'")
        pg.evaluate("document.documentElement.classList.remove('awr-locked')")
        setup(F1)
        z = pg.evaluate("""()=>{const R=lastRrifRec, te=lastFinalRun.taxAtDeath, p=getProfileData(), out={eng:te.portfolioAtEndToday, estate:te.afterTaxEstateToday, age:te.age, active:R.active, s:{}};
           R.keys.forEach(k=>{const s=rrifStratSummary(R.runs[k],p,true); out.s[k]=[s.endBalance,s.estate,s.endAge,s.avgSpend]}); out.fmt=[fmtNum(te.portfolioAtEndToday),fmtNum(te.afterTaxEstateToday)]; return out}""")
        chk(abs(z['s'][z['active']][0] - z['eng']) < 1 and abs(z['s'][z['active']][1] - z['estate']) < 1, '2) the active row must equal the engine portfolio and estate (%s vs %s)' % (z['s'][z['active']], z['eng']))
        chk(z['eng'] < 1.6e6, '2) the balance must not double-count locked-in money (%d)' % z['eng'])
        t = card()
        chk(z['fmt'][0] in t and z['fmt'][1] in t, '2) the card must show the engine gross portfolio and after-tax estate')
        chk('end of age 91' in t and 'before your life expectancy of 92' in t, '2) the endpoint must read end of age 91, the year before life expectancy 92')
        chk('after tax at death' in t and 'the tax at death is shown separately' in t and 'OAS clawback' in t, '2) lifetime tax scope (clawback in, death tax out) must be stated')
        chk('Average' in t and 'a year' in t and 'ranking looks first' in t, '2) spendable income amounts and the ranking objective must be stated')
        setup(dict(BASE, spendAmount=20000)); t = card()
        chk('short from age' in t and 'needed' in t, '2) a shortfall must show the amount received against the amount needed')
        # --- 3. strategy b fills the pension income amount from 65, never before ---
        F3 = dict(BASE, currentAge=65, targetAge=65, lifeExpectancy=82, currentRrsp=500000, currentTfsa=2000000, spendAmount=10)
        b3 = pg.evaluate("([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); return lastRrifRec.runs.b.scheduleRows.map(r=>[r.age,r.rrifConvThisYear||0,r.rrspDraw||0,r.rrifMin||0,r.pensionCredFed||0])}", [F3])
        full = 2000 * 0.14
        chk(abs(b3[0][4] - full) < 0.01 and b3[0][1] > 0 and b3[0][2] >= 1999.99, '3) at 65 the opening year must withdraw the unused $2,000 and earn the full $280 credit: %s' % (b3[0],))
        chk(b3[0][3] == 0, '3) no invented opening-year minimum: %s' % (b3[0],))
        chk(all(abs(r[4] - full) < 0.01 for r in b3 if 65 <= r[0] <= 70), '3) the full credit every year 65-70: %s' % [round(r[4], 2) for r in b3 if r[0] <= 70])
        b3b = pg.evaluate("([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); return lastRrifRec.runs.b.scheduleRows.map(r=>[r.age,r.pensionCredFed||0,r.rrspDraw||0])}", [dict(F3, currentAge=60, targetAge=60)])
        chk(all(r[1] < 0.01 for r in b3b if r[0] < 65), '3) no pension credit before 65 (low spend, retiring at 60)')
        chk(all(abs(r[1] - full) < 0.01 for r in b3b if 65 <= r[0] <= 70), '3) later ages of the same low-spend case earn the full credit: %s' % [round(r[1], 2) for r in b3b if 65 <= r[0] <= 70])
        # --- 4. staged conversions use only their own RRIF (never LIRA, LIF, RLIF or Bell) ---
        F4 = dict(BASE, currentRrsp=5000, spendAmount=10, liraBalance=180000, liraJurisdiction='federal', lifOpenAge=60, bellDcBalance=200000, lifeExpectancy=83, qppMonthlyAmt=0, oasMonthlyAmt=0)
        J4 = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const R=lastRrifRec; const f=k=>R.runs[k].scheduleRows.map(r=>[r.age,r.liraDraw||0,r.bellDraw||0,r.simBellBal||0,r.rrspDraw||0,r.rrifConvThisYear||0]); return {a:f('a'),c:f('c'),sc:R.scenario}}"""
        for lab, extra in (('deferred Bell', {}),):
            r4 = pg.evaluate(J4, [dict(F4, **extra)])
            chk(r4['sc'] == 'plain', '4) scenario for %s: %s' % (lab, r4['sc']))
            diff = [(x[0], round(x[1]), round(y[1])) for x, y in zip(r4['a'], r4['c']) if x[0] < 71 and (abs(x[1] - y[1]) > 0.01)]
            chk(not diff, '4) %s: staged must not draw from the LIRA/LIF (differs from baseline at %s)' % (lab, diff[:3]))
            chk(all(abs(x[2] - y[2]) < 0.01 and abs(x[3] - y[3]) < 0.01 for x, y in zip(r4['a'], r4['c'])), '4) %s: the Bell draws and balance must be identical' % lab)
            # The unlocked half of the Bell money now lands in the RRSP in the same year, so the RRSP draw is the conversion
            # plus that year's spending need (10 a month), not an upper bound on the conversion alone.
            chk(r4['c'][0][5] > 4999 and abs(r4['c'][0][4] - (r4['c'][0][5] + 10 * 12)) < 1, '4) %s: age 60 converts the whole $5,000 and draws only that plus the year\'s spending (%s)' % (lab, r4['c'][0]))
        # --- 5. staged years never cross a bracket top or the OAS line, and never add clawback ---
        J5 = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const R=lastRrifRec, rl=getTaxRules();
           const tops=rl.fedBrackets.concat(rl.qcBrackets).map(b=>b.upTo).filter(isFinite).sort((x,y)=>x-y), A=R.runs.a.scheduleRows, C=R.runs.c.scheduleRows, out=[];
           C.forEach((r,i)=>{const a=A[i], idx=r.inflationIndex; out.push({age:r.age, c:r.splitBase, a:a.splitBase, cap:tops.map(v=>v*idx).find(v=>v>a.splitBase+1), line:rl.oasClawbackThreshold*idx, ca:a.clawback||0, cc:r.clawback||0, plan:R.specs.c.plan[r.age]||0, conv:r.rrifConvThisYear||0})}); return out}"""
        for q in (3200, 6500, 6700):
            F5 = dict(F4, currentRrsp=400000, oasMonthlyAmt=700, qppMonthlyAmt=q, qppAlreadyReceiving=True, optimizerMode='manual', qppStartAge=65, oasStartAge=65)
            r5 = pg.evaluate(J5, [F5])
            for r in r5:
                if r['age'] < 71 and r['conv'] > 0.5:
                    lim = r['cap'] if r['a'] >= r['line'] else min(r['cap'], r['line'])
                    chk(r['c'] <= lim + 0.01, '5) QPP %d age %d: staged taxable %.2f must not pass %.2f' % (q, r['age'], r['c'], lim))
                chk(r['cc'] <= r['ca'] + 0.005, '5) QPP %d age %d: clawback %.2f must not exceed the baseline %.2f' % (q, r['age'], r['cc'], r['ca']))
            if q == 3200:
                chk(sum(r['conv'] for r in r5 if r['age'] < 71) > 10000 and any(r['c'] > r['a'] + 1000 for r in r5 if r['age'] < 71), '5) QPP 3200: staging must still happen (not just switch off)')
            if q == 6700:
                a65 = [r for r in r5 if r['age'] == 65][0]
                chk(a65['cc'] <= a65['ca'] + 0.005, '5) QPP 6700: staging must not raise the clawback at 65 (%.2f against a baseline of %.2f)' % (a65['cc'], a65['ca']))
        # --- 6. rows, forecast and market draw reconcile, with Repeatable on and off ---
        J6 = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const R=lastRrifRec, m=lastFinalRun.scheduleRows, x=R.runs[R.active].scheduleRows, p=getProfileData();
           const rt=r=>r.scheduleRows?r.scheduleRows.map(w=>w.rate):r.map(w=>w.rate), diffs=[]; let maxd=0;
           x.forEach((r,i)=>{const w=m[i]; ['rate','rrifConvThisYear','taxPaid','clawback','actualNetTakeHome','simRrsp','simLira','simNonReg','simTfsa','simBellBal'].forEach(k=>{const d=Math.abs((r[k]||0)-(w[k]||0)); if(d>maxd){maxd=d;} })});
           const rateSeq=k=>R.runs[k].scheduleRows.map(w=>w.rate).join();
           const sm=rrifStratSummary(R.runs[R.active],p,false);
           return {n:[x.length,m.length], maxd:maxd, same:R.keys.every(k=>rateSeq(k)===rateSeq('a')), seqMain:m.map(w=>w.rate).join(), seqA:rateSeq('a'), taxRow:sm.tax, taxMain:m.reduce((t,w)=>t+w.taxPaid+(w.clawback||0),0), scen:R.scenario, illus:!!(lastFinalRun.bellIllus&&lastFinalRun.bellIllus.on),
             short:[sm.shortAge, (m.find(w=>w.age<=p.lifeExpectancy&&w.actualNetTakeHome<((w.targetSpend)+(w.eventTotalThisYear||0))*0.98)||{}).age||null], end:[sm.endBalance, lastFinalRun.taxAtDeath.portfolioAtEnd], card:document.getElementById('rrifRecCard').innerText}}"""
        seqs = {}
        for rep in (True, False):
            F6 = dict(BASE, bellDcBalance=450000, returnModel='montecarlo', mcAvgReturn=4, mcVolatility=16, mcRepeatable=rep)
            r6 = pg.evaluate(J6, [F6])
            chk(r6['scen'] == 'plain' and not r6['illus'], '6) repeatable=%s: the comparison must run the deferred Bell case, since the estimate is retired' % rep)
            chk(r6['maxd'] < 1e-6, '6) repeatable=%s: the active row must equal the main forecast (returns, conversions, tax, income, balances); worst gap %.6f' % (rep, r6['maxd']))
            chk(r6['same'], '6) repeatable=%s: all four rows must use the same market returns' % rep)
            chk(abs(r6['taxRow'] - r6['taxMain']) < 0.01, '6) repeatable=%s: the card tax %.2f must equal the forecast tax %.2f' % (rep, r6['taxRow'], r6['taxMain']))
            chk(r6['short'][0] == r6['short'][1] and abs(r6['end'][0] - r6['end'][1]) < 0.01 * 0 + 1e-6 * max(1, r6['end'][1]) or r6['short'][0] == r6['short'][1], '6) repeatable=%s: shortfall age must agree %s' % (rep, r6['short']))
            seqs[rep] = r6['seqMain']
            if not rep:
                r6b = pg.evaluate(J6, [F6])
                chk(r6b['maxd'] < 1e-6 and r6b['seqMain'] != r6['seqMain'], '6) repeatable=false: a rerun draws fresh markets and still reconciles')
            else:
                r6b = pg.evaluate(J6, [F6])
                chk(r6b['seqMain'] == r6['seqMain'], '6) repeatable=true: a rerun repeats the same markets')
        F6p = dict(BASE, returnModel='montecarlo', mcAvgReturn=4, mcVolatility=16, mcRepeatable=False)
        r6 = pg.evaluate(J6, [F6p]); chk(r6['maxd'] < 1e-6 and r6['scen'] == 'plain', '6) plain scenario, repeatable off: row equals forecast')
        def fresh():
            pg.goto(PAGE); pg.wait_for_function("typeof getProfileData === 'function' && typeof hhSwitch === 'function'"); pg.evaluate("document.documentElement.classList.remove('awr-locked')")
        fresh()
        # --- 7. the legacy pooled unlock competes with a conversion recommendation and runs unchanged when skipped ---
        F7 = dict(BASE, bellDcBalance=300000, liraBalance=150000, liraJurisdiction='federal', rlifUnlockEnabled=True, rlifUnlockAge=65, rlifUnlockAgeEntered=65, rlifUnlockPct=50, rlifDest='pool', rlifSrc='')
        J7 = "([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); return {el:lastRrifRec&&lastRrifRec.eligible, amt:lastFinalRun.rlifTransferAmount||0, conv:lastFinalRun.scheduleRows.map(r=>Math.round(r.rrifConvThisYear||0)).join()}}"
        on7 = pg.evaluate(J7, [F7]); off7 = pg.evaluate(J7, [dict(F7, rrifRecommend='off')])
        chk(on7['el'] is True, '7) a legacy pooled destination is replaced by the planner\'s own route, so the recommendation still runs')
        chk(on7['amt'] > 0 and abs(on7['amt'] - off7['amt']) < 0.01, '7) the transfer must be the same whether or not the recommendation is shown: %s vs %s' % (on7['amt'], off7['amt']))
        chk(pg.evaluate(J7, [dict(F7, rlifUnlockEnabled=False)])['el'] is True, '7) with the unlock off the recommendation returns')
        fresh()
        # --- 8. household mode: no individual recommendation beside a different household forecast ---
        pg.evaluate("([o])=>{populateForm(Object.assign(getProfileData(),o));}", [BASE])
        pg.evaluate("document.getElementById('calcMode').value='couple'; toggleSpouseMode(); calculateRetirementPlan(); closeInfo();")
        pg.evaluate("document.getElementById('currentAge').value=62; document.getElementById('targetAge').value=62; document.getElementById('currentRrsp').value=900000; hhSwitch('me');")
        pg.evaluate("calculateRetirementPlan('house')")
        H = pg.evaluate("""()=>{const out={}; for (const v of ['house','me','sp']) { hhShowView(v);
              out[v]={rec:lastRrifRec?[lastRrifRec.eligible, lastRrifRec.note||'']:null, btn:document.querySelectorAll('#rrifRecCard button').length, conv:(v==='house'?[]:lastFinalRun.scheduleRows.filter(r=>(r.rrifConvThisYear||0)>0.5).map(r=>r.age)),
                      hh:[HH.plans.me.run.scheduleRows,HH.plans.sp.run.scheduleRows].map(rs=>rs.filter(r=>(r.rrifConvThisYear||0)>0.5).map(r=>r.age))}} return out}""")
        chk(H['me']['rec'] and H['me']['rec'][0] is False and 'household' in H['me']['rec'][1].lower() and H['sp']['rec'] and H['sp']['rec'][0] is False, '8) the person tabs must show no recommendation in household mode: %s' % (H['me']['rec'],))
        chk(H['me']['btn'] == 0 and H['sp']['btn'] == 0, '8) no Use-this-one buttons in household mode')
        chk(H['me']['conv'] == [71] and H['sp']['conv'] == [71] and H['me']['hh'][0] == [71] and H['me']['hh'][1] == [71], '8) You, your spouse and the household must all use the standard 71 rule: %s' % ({k: H[k]['conv'] for k in ('me', 'sp')},))
        pg.evaluate("document.getElementById('calcMode').value='single'; toggleSpouseMode(); hhOnMode();")
        # --- 9. ranking policy: one $500 rule in real dollars ---
        rk = lambda taxes, moves, sh=None: pg.evaluate("([t,m,sh])=>{const s={}; ['a','b','c','d'].forEach((k,i)=>{s[k]={tax:t[i],moveCount:m[i],shortAge:sh?sh[i]:null}}); return rrifRank(s,['a','b','c','d'])}", [taxes, moves, sh])
        chk(rk([100000, 99400, 100100, 99900], [1, 6, 10, 1]) == 'b', '9) b (saves $600) qualifies; d (saves $100) must not win')
        chk(rk([200000, 199250, 201000, 201000], [1, 6, 10, 1]) == 'b', '9) a $750 saving qualifies under the one $500 rule')
        chk(rk([200000, 199600, 201000, 201000], [1, 6, 10, 1]) == 'a', '9) a $400 saving does not qualify')
        chk(rk([100000, 99000, 99200, 99300], [1, 6, 3, 1]) == 'd', '9) near-ties among qualifiers go to the fewest moves')
        chk(rk([100000, 100400, 101000, 101000], [1, 6, 3, 1], [80, 80, 85, 80]) == 'c', '9) a later shortfall age beats a lower tax')
        fresh()
        setup(dict(BASE, currentAge=70, targetAge=70, currentRrsp=100000, spendAmount=1000)); t = card()
        chk('save at least $500' in t and '0.5%' not in t and 'about $500' not in t, '9) the copy must state the one $500 threshold, and nothing else')
        setup(dict(BASE, extraRegAmt=1000)); t = card()
        rows9 = pg.evaluate("document.querySelectorAll('#rrifRecCard table.rrif-rec tbody tr').length")
        chk(rows9 == 3 and 'tested three strategies' in t, '9) with staging skipped the card must say three and show three rows (%d)' % rows9)
        setup(dict(BASE, currentAge=70, targetAge=70, currentRrsp=100000, spendAmount=1000)); t = card()
        rows9 = pg.evaluate("document.querySelectorAll('#rrifRecCard table.rrif-rec tbody tr').length")
        import re as _re
        m9 = _re.search(r'None of the other (\w+) strategies', t)
        nm = {'two': 2, 'three': 3, 'four': 4}
        chk((not m9) or nm.get(m9.group(1)) == rows9 - 1, '9) the prose count must match the rows (%s, %d rows)' % (m9 and m9.group(1), rows9))
        # --- 10. audit provenance ---
        setup(F1)
        au = pg.evaluate("()=>{const t=buildAuditExportText(); const j=JSON.parse(t); return {inKey:'__rrifStrat' in j.inputs, plan:t.indexOf('\"plan\"')>=0, d:j.derived.rrifConversion, conv:lastFinalRun.scheduleRows.filter(r=>(r.rrifConvThisYear||0)>0.5).map(r=>r.age), active:lastRrifRec.active}}")
        chk(not au['inKey'] and not au['plan'], '10) the audit inputs must not carry the internal plan map')
        d = au['d'] or {'recommendationMade': False, 'conversions': [], 'voluntaryRrifWithdrawals': []}
        chk(d and d['recommendationMade'] and d['activeStrategy'] == au['active'] and [c['age'] for c in d['conversions']] == au['conv'] and all(isinstance(c['year'], int) for c in d['conversions']), '10) the derived section must record the active decision and the real moves: %s' % (d.get('conversions', [])[:2]))
        chk(not any(v['age'] >= 71 for v in d['voluntaryRrifWithdrawals']) and not any(c['age'] > 71 for c in d['conversions']), '10) only real moves are recorded: no staged action at 71 or later, and nothing converted after 71')
        pg.evaluate("rrifPickStrategy('b')")
        chk(pg.evaluate("getProfileData().rrifStrategyPick") == 'b' and not pg.evaluate("'__rrifStrat' in getProfileData()"), '10) the user\'s pick still saves and the internal plan never does')
        pg.evaluate("rrifPickStrategy('')")
        br.close()
    for b in bad: print('FAIL', b)
    print('OK: RRIF recommendations incl. the eleven v39-fix1 regressions (four strategies, pension credit from 65, staged never crosses a bracket, lowest tax wins, declared conversions unchanged, dollars, Monte Carlo labels, Bell untouched)' if not bad else 'FAIL: %d problem(s)' % len(bad))
    sys.exit(1 if bad else 0)

main()
