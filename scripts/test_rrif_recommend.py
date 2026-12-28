#!/usr/bin/env python3
"""v39: the planner recommends the RRSP-to-RRIF strategy itself (instead of asking the person to declare one).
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
  if(!R) return {none:true, card:document.getElementById('rrifRecCard').textContent};
  if(!R.eligible) return {eligible:false, note:R.note, card:document.getElementById('rrifRecCard').textContent, main:lastFinalRun.scheduleRows.map(r=>[r.age,Math.round(r.rrifConvThisYear)])};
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
        MCB = dict(BASE, currentRrsp=400000, bellDcBalance=300000, bellIllusMode='income', returnModel='montecarlo', mcAvgReturn=4, mcVolatility=8, spendAmount=1500)
        for rep_, bell_word in ((False, 'own markets per path'), (True, 'matched markets')):
            M = run(dict(MCB, mcRepeatable=rep_))
            chk(M.get('eligible') and M['matched'] is True and 'matched markets' in M['card'], 'rep=%s: the strategy comparison is always on matched markets' % rep_)
            chk(bell_word in M['bellCard'], 'rep=%s: the Bell card label must say %r' % (rep_, bell_word))
            chk(not (rep_ and 'own markets per path' in M['bellCard']), 'rep on must not say own markets')

        # ---- the Bell bucket and its routes are never touched ----
        BB = dict(BASE, currentRrsp=900000, bellDcBalance=300000, spendAmount=3000)
        w = run(BB)
        ref = [round(r['bell']) for r in w['rows']['a']]
        chk(w.get('eligible') and ref[0] > 300000 and all([round(r['bell']) for r in w['rows'][k]] == ref for k in 'bcd'), 'the Bell balance must be identical in all four strategy runs')
        chk(w['bellMain'] == ','.join(str(x) for x in ref), 'the forecast must leave the Bell bucket exactly as the untouched run does')
        route = run(dict(BB, rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no', rlifDest='rrsp:new'))
        chk(route.get('eligible') is False and 'Bell or RLIF unlock route' in route['note'], 'a Bell route that ends in an RRSP or RRIF: no recommendation, the route stays as set')
        prov = run(dict(BB, bellProvOptIn='on', bellProvDest='rrsp:new', rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no'))
        chk(prov.get('eligible') is False, 'the provisional unlock into an RRSP: no recommendation')
        br.close()
    for b in bad: print('FAIL', b)
    print('OK: RRIF recommendations (four strategies, pension credit from 65, staged never crosses a bracket, lowest tax wins, declared conversions unchanged, dollars, Monte Carlo labels, Bell untouched)' if not bad else 'FAIL: %d problem(s)' % len(bad))
    sys.exit(1 if bad else 0)

main()
