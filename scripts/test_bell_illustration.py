#!/usr/bin/env python3
"""Regression: Bell income assumptions (v38). Synthetic figures only, zero growth.
1. "No Bell income modelled" is unchanged: Bell stays deferred, pays nothing, and Results says "Spendable income falls short at age N" with the deferred Bell balance beside it.
2. "Planning estimate with Bell income assumptions": in-plan Bell income pays taxable cash from the assumed age and not before, no minimum before 72, a labelled estimate from 72,
   its own bucket reconciles in the ledger, it is never pension-credit eligible, and every Bell number carries the "Assumed, pending Bell confirmation" label.
3. Provisional Bell unlock: opt-in only (a saved 50% toggle is not opt-in), needs a named destination, never overrides a confirmed Bell date, fails closed on conflicting or
   unsupported timing, shows the transfers apart from later draws, and never pays the retained RLIF from Bell again.
4. An old pooled unlock that moved $0 is "Not modelled: no transfer", never a completed age. Rankings are the same whichever Bell path is shown.
Run: python3 scripts/test_bell_illustration.py   (needs: pip install playwright). WHEN THIS GOES RED: grep "bellIllus", "__bellProv", "bellRenderResults", "bellRunSummary" in index.html.
"""
import os, datetime, json
from playwright.sync_api import sync_playwright
Y = datetime.date.today().year
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=1500, currentAge=60, targetAge=60,
 currentRrsp=0, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=150000, contribNonReg=0, nonRegYieldPct=0, nonRegCapitalGainsPct=0, liraBalance=0, fedDcBalance=0,
 bellDcBalance=300000, contribBellDc=0, contribLira=0, ftqBalance=0, ownPensionAnnual=0, otherIncOn=False, otherIncAmt=0, inflationMode='none', returnPre=0, returnPost=0,
 returnModel='flat', lifeExpectancy=90, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0, oasMonthlyAmt=0,
 gisOn='off', lifMaxPct=0, tfsaSkipLossYears='off', rrifAlready='off', rrifConvList=[], bellExitConfirmed='', bellExitDate='', rlifUnlockEnabled=False,
 bellIllusMode='none', bellIllusAge=65, bellProvOptIn='', bellProvDest='')
JS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun, B=lastBellRuns, c=r.bellCmp;
 const rows=x=>x.scheduleRows.map(w=>({age:w.age,year:w.year,bd:w.bellDraw||0,bmin:w.lockMinBell||0,bbal:w.simBellBal,bat:w.bellAfterTax||0,tax:w.taxPaid,base:w.splitBase,elig:w.splitElig,
   net:w.actualNetTakeHome,tgt:w.targetSpend,nr:w.simNonReg,rlif:w.rlifAcctBal||0,rlifD:w.rlifAcctDraw||0,ass:w.bellIncAssumed||0,rrsp:w.simRrsp}));
 const ex=x=>x?{rows:rows(x),xf:x.acctTransfers.map(t=>({kind:t.kind,year:t.year,age:t.age,from:t.srcId||t.from,to:t.dstId||t.to,amount:t.amount})),skipped:x.routeSkipped&&x.routeSkipped.reason,ok:x.acctLedger.ok,problems:x.acctLedger.problems.slice(0,4),ill:x.bellIllus}:null;
 const q=id=>document.getElementById(id); 
 return {main:ex(r),cons:B?ex(B.conservative):null,illus:B?ex(B.illus):null,prov:B&&B.prov?ex(B.prov):null,cmp:c,hero:q('heroSummary').textContent,card:q('bellIllusCard').textContent,
  ban:q('bellIllusBanner').textContent,summary:q('summaryOutput').textContent,order:q('bellIllusBanner').compareDocumentPosition(q('heroSummary'))&4?'banner-first':'other',
  saved:getProfileData(), done:!!r.rlifTransferDone, amt:r.rlifTransferAmount, legacy:r.legacyNoTransfer, exp:(typeof buildAuditJson==='function'?1:0)}}"""
bad = []
def chk(c, m):
    if not c: bad.append(m)
def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page(); pg.route('**/*.js', lambda r: r.abort())
        pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")
        run = lambda o: pg.evaluate(JS, [o])
        # 1. conservative case (default): unchanged
        a = run(dict(BASE))
        short = a['cmp']['conservative']['short']
        chk(a['cmp']['conservative']['shortAge'] is not None, 'conservative: expected a shortfall')
        chk(all(r['bd'] == 0 and r['bmin'] == 0 and abs(r['bbal'] - 300000) < 1 for r in a['main']['rows']), 'conservative: Bell must stay deferred, pay nothing and owe no minimum')
        chk(short and abs(short['bellBalance'] - 300000) < 1 and short['bellDraw'] == 0, 'conservative: the deferred Bell balance must sit beside the shortfall %s' % short)
        chk('Spendable income falls short at age %d' % short['age'] in a['hero'] and 'Money runs out' not in a['hero'], 'Results headline wording: %s' % a['hero'][:120])
        chk('funded none of that spending' in a['card'] and '$300,000' in a['card'] and 'Spendable income falls short at age %d (No Bell income modelled)' % short['age'] in a['card'], 'shortfall explanation missing: %s' % a['card'][:400])
        for w in ('Deferral', 'Bell Retirement Income', 'annuity', 'Annuity', 'LIRA/LIF', 'RLIF', 'Not modelled', 'Modelled', 'Unconfirmed'):
            chk(w in a['card'], 'route list lacks %r' % w)
        chk(a['main']['rows'] == a['cons']['rows'], 'conservative comparison run differs from the main run')
        chk('No Bell income modelled' in a['ban'] and a['order'] == 'banner-first', 'banner for the conservative case: %s' % a['ban'][:120])
        chk(a['saved']['bellExitConfirmed'] == '' and a['saved']['bellExitDate'] == '' and a['saved']['bellIncomeElection'] == '' and a['saved']['bellIllusMode'] == 'none', 'saved Bell fields must be untouched')
        # 2. the estimate, shown beside the conservative case even when the switch is off
        e = a['illus']; cons_first = a['cmp']['illus']
        r65 = [r for r in e['rows'] if r['age'] == 65][0]
        chk(all(r['bd'] == 0 for r in e['rows'] if r['age'] < 65) and r65['bd'] > 100, 'estimate: no Bell cash before the assumed age, taxable cash from it %s' % r65)
        chk(all(r['bmin'] == 0 for r in e['rows'] if r['age'] < 72) and all(r['bmin'] > 0 for r in e['rows'] if r['age'] >= 72 and r['bbal'] > 1000), 'estimate: no minimum before 72, an estimated one from 72')
        tot = sum(r['bd'] for r in e['rows']); last = e['rows'][-1]
        chk(abs(tot + last['bbal'] - 300000) < 1, 'estimate: Bell balance does not reconcile with its draws (%s + %s)' % (tot, last['bbal']))
        chk(e['ok'] and not e['problems'], 'estimate: ledger problems %s' % e['problems'])
        chk(all(r['elig'] == 0 for r in e['rows'] if r['bd'] > 0), 'estimate: Bell income must not count as pension-credit eligible income')
        chk(all(abs(r['base'] - r['bd']) < 1 for r in e['rows'] if r['bd'] > 0 and r['age'] >= 65 and r['nr'] > 0 or False), 'estimate: Bell draw must be taxed exactly once')
        chk(cons_first['firstAfterTax'] if 'firstAfterTax' in cons_first else True, 'n/a')
        chk(a['cmp']['illus']['bellFirstAge'] == 65 and a['cmp']['illus']['bellFirstAfterTax'] > 0, 'estimate summary %s' % a['cmp']['illus'])
        chk('Assumed, pending Bell confirmation' in a['card'] and 'not an election' in a['card'].lower() or 'Assumptions behind the estimate' in a['card'], 'assumption label missing in the comparison card')
        # switch on: the estimate becomes the main forecast, with the banner above the first number
        b = run(dict(BASE, bellIllusMode='income'))
        chk(b['main']['ill']['on'] and all(r['ass'] == 1 for r in b['main']['rows']), 'switch on: main forecast is the estimate')
        chk('Planning estimate with Bell income assumptions' in b['ban'] and 'Assumed, pending Bell confirmation' in b['ban'] and b['order'] == 'banner-first' and 'not an election' in b['ban'], 'banner above the forecast: %s' % b['ban'][:200])
        chk(b['cons']['rows'] == a['cons']['rows'], 'the conservative forecast changed when the switch was turned on')
        chk(b['saved']['bellExitConfirmed'] == '' and b['saved']['bellExitDate'] == '' and b['saved']['bellIncomeElection'] == '' and b['saved']['bellIllusAge'] == 65, 'estimate must not write an age, date or election into the Bell fields')
        ex = pg.evaluate("({csv:buildScheduleCsv('summary'), audit:buildAuditExportText(), cards:document.getElementById('yearCards').textContent})")
        chk('Bell Retirement Income withdrawal, inside LIRA/LIF Draw (Assumed, pending Bell confirmation)' in ex['csv'].split('\n')[0], 'CSV header lacks the Bell assumption label')
        chk('Assumed, pending Bell confirmation' in ex['audit'] and '"bellAssumptions"' in ex['audit'] and '"modelled": true' in ex['audit'], 'audit export lacks the Bell assumptions')
        chk('Bell Retirement Income (assumed, pending Bell confirmation)' in ex['cards'], 'year cards lack the labelled Bell line')
        chk(any(e for e in pg.evaluate("lastFinalRun.acctTimeline.filter(e=>e.type==='Withdraw'&&/Bell Retirement Income/.test(e.source)&&/assumed, pending Bell confirmation/.test(e.source))")), 'timeline lacks the labelled Bell withdrawal')
        a2 = pg.evaluate("(()=>{populateForm(Object.assign(getProfileData(),{bellIllusMode:'none'})); calculateRetirementPlan(); return [buildScheduleCsv('summary').split('\\n')[0].includes('Bell'), buildAuditExportText().includes('\"modelled\": true')]})()")
        chk(a2 == [False, False], 'conservative exports must carry no Bell estimate columns %s' % a2)
        # assumed age before retirement: shown limit, never silently moved
        c2 = run(dict(BASE, bellIllusMode='income', bellIllusAge=55))
        chk('Not modelled' in (c2['main']['ill']['limit'] or '') and 'not changed' in c2['main']['ill']['limit'] and c2['saved']['bellIllusAge'] == 55 and c2['cmp']['illus']['bellFirstAge'] == 60, 'age before retirement: limit %s' % c2['main']['ill']['limit'])
        chk('Limit:' in c2['card'], 'the limit must be visible in Results')
        # rankings are the same whichever Bell path is shown
        rk = lambda o: (run(o), pg.evaluate("(()=>{ptAccountMoves(); return window.__movesDebug.map(k=>[k.id, k.funded, k.blocked||''])})()"))[1]
        chk(rk(dict(BASE, bellIllusMode='none')) == rk(dict(BASE, bellIllusMode='income')), 'rankings changed with the Bell path')
        # 3. provisional unlock
        P = dict(BASE, currentNonReg=60000, rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no')
        d0 = run(dict(P, bellProvDest='rrsp:new'))   # toggle on, never opted in
        chk(d0['prov'] is None and 'Show provisional Bell unlock scenario' in d0['card'] and 'sixty' not in d0['card'] and 'spouse' in d0['card'], 'a saved 50%% toggle must not opt in; assumptions must show before opt-in')
        d1 = run(dict(P, bellProvOptIn='on', bellProvDest='rrsp:new'))
        pv = d1['prov']
        chk(pv is not None, 'opt-in should run the scenario')
        if pv:
            to = [x for x in pv['xf'] if x['kind'] == 'to-rlif']; dr = [x for x in pv['xf'] if x['kind'] == 'direct']
            chk(len(to) == 1 and abs(to[0]['amount'] - 300000) < 1 and to[0]['year'] == Y and 'bell' in str(to[0]['from']), 'Bell must move whole into its own RLIF in the modelled year %s' % to)
            chk(len(dr) == 1 and abs(dr[0]['amount'] - 150000) < 1 and 'rrsp' in str(dr[0]['to']), '50%% direct to the named account %s' % dr)
            chk(all(r['bd'] == 0 and r['ass'] == 0 for r in pv['rows']) and not (pv['ill'] or {}).get('on'), 'retained RLIF must never be paid again from Bell, and no income estimate is mixed in')
            chk(pv['rows'][0]['net'] <= pv['rows'][0]['tgt'] + 1, 'the unlock is a transfer, not spendable cash')
            chk(pv['ok'] and not pv['problems'], 'provisional ledger %s' % pv['problems'])
            chk(abs(pv['rows'][1]['rlif'] + pv['rows'][1]['rlifD'] - 150000) < 1 or pv['rows'][1]['rlif'] <= 150000, 'retained RLIF balance')
            chk(d1['cmp']['prov']['bellMovedToRlif'] > 0 and 'alternative only' in d1['card'].lower() and 'not mixed' in d1['card'] and 'transfer, not spendable cash' in d1['card'], 'transfers shown apart from later draws: %s' % d1['card'][-600:])
        chk(d1['main']['rows'] == d0['main']['rows'], 'the main forecast must not change because of the scenario')
        d2 = run(dict(P, bellProvOptIn='on', bellProvDest=''))
        chk(d2['prov'] is not None and not d2['prov']['xf'] and d2['cmp']['provDestMissing'] and 'No move shown' in d2['card'] and 'Choose' in d2['card'], 'no destination: no move, and ask for one')
        d3 = run(dict(P, rlifUnlockEnabled=False, bellProvOptIn='on', bellProvDest='rrsp:new'))
        chk(d3['prov'] is None, 'toggle off: no unlock')
        d4 = run(dict(P, bellProvOptIn='on', bellProvDest='rrsp:new', bellExitConfirmed='on', bellExitDate='2020-01-01'))
        chk(d4['prov'] is None and 'confirmed' in d4['card'], 'a confirmed Bell date must not be bypassed by the scenario')
        d5 = run(dict(P, bellProvOptIn='on', bellProvDest='rrsp:new', rlifUnlockDate='%d-04-01' % (Y + 3), rlifDepositDate='%d-03-01' % (Y + 3)))
        chk(d5['prov'] and not d5['prov']['xf'] and 'disagree' in (d5['prov']['skipped'] or ''), 'conflicting dates must fail closed %s' % (d5['prov'] and d5['prov']['skipped']))
        d6 = run(dict(P, bellProvOptIn='on', bellProvDest='rrsp:new', rlifUnlockAgeEntered=58, rlifUnlockAge=58))
        chk(d6['prov'] and not d6['prov']['xf'] and (d6['prov']['skipped'] or ''), 'unsupported pre-retirement timing must fail closed')
        d7 = run(dict(P, bellProvOptIn='on', bellProvDest='rrsp:new', rlifUnlockPct=80))
        chk(d7['prov'] and not d7['prov']['xf'], 'over the 50%% cap must fail closed')
        # 4. legacy pooled setting that moves nothing
        l0 = run(dict(BASE, rlifUnlockEnabled=True, rlifDest='pool', rlifSrc='', rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50))
        chk(not l0['done'] and l0['legacy'] and 'Not modelled: no transfer' in l0['summary'] and 'was transferred' not in l0['summary'], 'legacy $0 must never say completed')
        l1 = run(dict(BASE, bellDcBalance=0, liraBalance=100000, liraJurisdiction='federal', rlifUnlockEnabled=True, rlifDest='pool', rlifSrc='', rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50))
        chk(l1['done'] and l1['amt'] > 1000 and 'was transferred' in l1['summary'], 'a positive legacy transfer is still reported')
        # FIX 1. Today's dollars: every Bell figure on the comparison and shortfall panel follows the display mode (checked here: #bellIllusCard, which holds the comparison table,
        # the shortfall explanation and the provisional scenario, and #bellIllusBanner). The expected numbers come straight from the raw rows, divided by that year's price level.
        INF = dict(BASE, inflationMode='custom', inflationPct=3)
        PI = dict(INF, currentNonReg=60000, rlifUnlockEnabled=True, rlifUnlockAge=62, rlifUnlockAgeEntered=62, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no', bellProvOptIn='on', bellProvDest='rrsp:new')
        DJS = """([o,real])=>{populateForm(Object.assign(getProfileData(),o,{showRealDollars:real})); calculateRetirementPlan();
          const R=lastBellRuns, f=x=>fmtNum(x), ix=r=>r.inflationIndex||1, sc=real?1:0;
          const sh=run=>run.scheduleRows.find(r=>r.age<=getProfileData().lifeExpectancy&&r.actualNetTakeHome<((r.targetSpend)+(r.eventTotalThisYear||0))*0.98);
          const d=(v,r)=>real?v/ix(r):v;
          const C=R.conservative, E=R.illus, P=R.prov, cs=sh(C), es=sh(E);
          const eb=E.scheduleRows.filter(r=>r.bellDraw>0.5), last=E.scheduleRows.filter(r=>r.age<=90).slice(-1)[0];
          const tx=P?P.acctTransfers.filter(t=>t.kind==='to-rlif'):[], dx=P?P.acctTransfers.filter(t=>t.kind==='direct'):[];
          const rowOf=y=>P.scheduleRows.find(r=>r.year===y);
          const want={ consBal:f(d(cs.simBellBal,cs)), consTake:f(d(cs.actualNetTakeHome,cs)), consTarget:f(d(cs.targetSpend+(cs.eventTotalThisYear||0),cs)), 
            estFirstAfterTax:f(d(eb[0].bellAfterTax,eb[0])), estTotal:f(eb.reduce((t,r)=>t+d(r.bellDraw,r),0)), estEnd:f(d(last.simBellBal,last)),
            provMoved:P&&tx.length?f(tx.reduce((t,x)=>t+d(x.amount,rowOf(x.year)),0)):null, provDirect:P&&dx.length?f(dx.reduce((t,x)=>t+d(x.amount,rowOf(x.year)),0)):null,
            estShort:es?{bal:f(d(es.simBellBal,es)),take:f(d(es.actualNetTakeHome,es)),draw:f(d(es.bellDraw,es))}:null};
          return {want, card:document.getElementById('bellIllusCard').textContent, idx:[cs.inflationIndex, eb[0].inflationIndex]}}"""
        dn = pg.evaluate(DJS, [PI, False]); dr = pg.evaluate(DJS, [PI, True])
        chk(dn['idx'][0] > 1.05 and dr['want']['consBal'] != dn['want']['consBal'], 'fixture must have inflation so that today\'s dollars differ from future dollars %s' % dn['idx'])
        for tag, r, basis, other in (('future', dn, 'future dollars', dr), ('today', dr, "today's dollars", dn)):
            w = r['want']
            for k in ('consBal', 'consTake', 'consTarget', 'estFirstAfterTax', 'estTotal', 'estEnd', 'provMoved', 'provDirect'):
                if w[k] is None: continue
                chk(w[k] in r['card'], '%s dollars: %s %s missing from the panel' % (tag, k, w[k]))
                chk(w[k] == other['want'][k] or w[k] not in other['card'] or k in ('consTake',), '%s dollars: %s %s leaked into the other display mode' % (tag, k, w[k]))
            chk(basis in r['card'] and ('like the take-home figures' in r['card']), '%s dollars: the basis must be stated: %s' % (tag, r['card'][:200]))
            if w['estShort']: chk(all(v in r['card'] for v in w['estShort'].values()), '%s dollars: estimate shortfall figures' % tag)
        chk(dr['want']['consBal'] in dr['card'] and dn['want']['consBal'] not in dr['card'], "today's dollars must not show the nominal Bell balance")
        # FIX 2. The optional-draw cap uses the current federal LIF maximum only, never the separate LIF override.
        CAP = dict(BASE, currentAge=65, targetAge=65, currentNonReg=400000, spendAmount=5000, bellIllusMode='income', bellIllusAge=65)
        caps = {}
        for ov in (0, 1, 20):
            caps[ov] = pg.evaluate("""([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun.scheduleRows[0];
                return {draw:r.bellDraw, cap:r.bellIncCap, bal:300000, want:300000*federalLifMaxPct(64,getTaxRules().fedLifReferenceRate), ov:getProfileData().lifMaxPct}}""", [dict(CAP, lifMaxPct=ov)])
        chk(all(abs(c['draw'] - caps[0]['draw']) < 1 and abs(c['cap'] - caps[0]['cap']) < 1 for c in caps.values()), 'Bell proxy cap changed with the separate LIF override: %s' % caps)
        chk(abs(caps[0]['cap'] - caps[0]['want']) < 1 and caps[0]['draw'] > 17000 and caps[1]['ov'] == 1 and caps[20]['ov'] == 20, 'Bell proxy cap must be the current federal LIF maximum only %s' % caps)
        chk('federal LIF maximum' in pg.evaluate("document.getElementById('bellIllusCard').textContent"), 'proxy label must stay')
        # FIX 3. Monte Carlo: own markets per run with Repeatable off; the estimate's All markets % comes from its own trials.
        MC = dict(BASE, returnModel='montecarlo', mcAvgReturn=4, mcVolatility=8, mcVolSource='manual', mcRepeatable=False, bellIllusMode='income')
        MJS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const R=lastBellRuns, c=lastFinalRun.bellCmp, m=lastAuditMeta.monteCarlo;
          mcSetJudge('all'); const hero=document.getElementById('heroSummary').textContent;
          return {cons:R.conservative.yearReturns.map(y=>y.r), ill:R.illus.yearReturns.map(y=>y.r), mc:c.mc, main:m.successRate, hero:hero, mode:lastFinalRun.bellIllus.on, card:document.getElementById('bellIllusCard').textContent}}"""
        m1 = pg.evaluate(MJS, [MC]); m2 = pg.evaluate(MJS, [MC])
        chk(m1['cons'] != m1['ill'] and m1['cons'] != m2['cons'], 'Repeatable off: each run must use its own market sequence')
        chk(m1['mc'] and m1['mc']['illus'] - m1['mc']['conservative'] > 0.3, 'estimate success should differ from the no-Bell run %s' % m1['mc'])
        chk(m1['mode'] and abs(m1['main'] - m1['mc']['illus']) < 1e-9 and ('works in %d%% of markets' % round(m1['mc']['illus'] * 100)) in m1['hero'], 'All markets must come from the estimate\'s own runs: main %s mc %s hero %s' % (m1['main'], m1['mc'], m1['hero'][:80]))
        chk('Markets that fund the plan' in m1['card'] and '%d%%' % round(m1['mc']['conservative'] * 100) in m1['card'] and '%d%%' % round(m1['mc']['illus'] * 100) in m1['card'], 'panel must show both success rates')
        m3 = pg.evaluate(MJS, [dict(MC, bellIllusMode='none')])
        chk(not m3['mode'] and abs(m3['main'] - m3['mc']['conservative']) < 1e-9 and m3['mc']['illus'] - m3['mc']['conservative'] > 0.3, 'No Bell income modelled: All markets stays the conservative runs %s' % m3['mc'])
        m4 = pg.evaluate(MJS, [dict(MC, mcRepeatable=True)]); m5 = pg.evaluate(MJS, [dict(MC, mcRepeatable=True)])
        chk(m4['cons'] == m4['ill'] and m4['cons'] == m5['cons'] and m4['mc'] == m5['mc'], 'Repeatable on: one repeatable sequence, like for like, and the same answer every time')
        # ---- v38-fix2 ----
        # FIX2-1. A real entered date that conflicts with the assumed provisional timing blocks the move and says why (never silently discarded).
        PV = dict(BASE, currentNonReg=60000, rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no', bellProvOptIn='on', bellProvDest='rrsp:new')
        old = run(dict(PV, rlifDepositDate='%d-03-01' % (Y - 2), rlifUnlockDate=''))
        chk(old['prov'] is not None and not [x for x in old['prov']['xf'] if x['kind'] in ('to-rlif', 'direct')], 'partial conflicting deposit date: no leg may execute %s' % (old['prov'] and old['prov']['xf']))
        why = (old['prov'] or {}).get('skipped') or ''
        chk(str(Y - 2) in why and 'never ignored' in why and 'Neither leg' in why, 'partial conflicting date: the reason must name the entered date %r' % why)
        chk('No move shown' in old['card'] and str(Y - 2) in old['card'], 'partial conflicting date: Results must show no move and why %s' % old['card'][-500:])
        ok1 = run(dict(PV, rlifDepositDate='%d-03-01' % Y, rlifUnlockDate=''))
        chk(ok1['prov'] and len([x for x in ok1['prov']['xf'] if x['kind'] == 'to-rlif']) == 1, 'a partial date that matches the assumed year must still run once %s' % (ok1['prov'] and ok1['prov']['skipped']))
        late = run(dict(PV, rlifDepositDate='%d-03-01' % (Y + 2), rlifUnlockDate=''))
        chk(late['prov'] and not late['prov']['xf'] and str(Y + 2) in (late['prov']['skipped'] or ''), 'a deposit date after the assumed year must block too %s' % (late['prov'] and late['prov']['skipped']))
        both = run(dict(PV, rlifDepositDate='%d-03-01' % (Y - 2), rlifUnlockDate='%d-04-01' % Y))
        chk(both['prov'] and not both['prov']['xf'] and (both['prov']['skipped'] or ''), 'deposit and unlock in different years must still fail closed')
        # FIX2-2. A confirmed dated route runs once, in its own forecast only. The deferred case and the estimate never run it; the dated forecast has no assumed draws.
        DT = dict(BASE, currentNonReg=60000, liraBalance=80000, liraJurisdiction='federal', rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifHasSpouse='no',
                  rlifDest='rrif:new', bellExitConfirmed='on', bellExitDate='%d-01-01' % Y, rlifDepositDate='%d-03-01' % Y, rlifUnlockDate='%d-04-01' % Y, bellIllusMode='income')
        DJS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const B=lastBellRuns, r=lastFinalRun;
          const f=x=>({mv:x.acctTransfers.filter(t=>t.kind==='to-rlif'||t.kind==='direct').map(t=>[t.kind,t.year,Math.round(t.amount)]), bd:x.scheduleRows.reduce((s,w)=>s+(w.bellDraw||0),0),
            bellEnd:x.scheduleRows[x.scheduleRows.length-1].simBellBal, skipped:x.routeSkipped&&x.routeSkipped.reason, ok:x.acctLedger.ok, net:x.scheduleRows.map(w=>Math.round(w.actualNetTakeHome)).join(),
            liraNonBell:x.scheduleRows.map(w=>Math.round((w.simLira||0)-(w.simBellBal||0)-(w.rlifAcctBal||0))).join()});
          return {main:f(r), dated:B.dated?f(B.dated):null, cons:f(B.conservative), illus:f(B.illus), same:r===B.dated, real:lastFinalRun.bellCmp.realRoute, card:document.getElementById('bellIllusCard').textContent,
            ban:document.getElementById('bellIllusBanner').textContent, illusOn:!!lastFinalRun.bellIllus.on}}"""
        for mode in ('income', 'none'):
            dd = pg.evaluate(DJS, [dict(DT, bellIllusMode=mode)])
            chk(dd['real'] and dd['same'] and not dd['illusOn'], '%s: the main forecast must be the real dated run, without assumed draws' % mode)
            chk(len(dd['dated']['mv']) == 2 and dd['dated']['mv'][0][1] == Y and dd['dated']['mv'][0][2] > 100000 and dd['dated']['bd'] == 0 and dd['dated']['ok'], '%s: the confirmed route must move once, with no assumed Bell draws %s' % (mode, dd['dated']))
            chk(dd['cons']['mv'] == [] and dd['illus']['mv'] == [], '%s: the deferred case and the estimate must not execute the confirmed exit %s %s' % (mode, dd['cons']['mv'], dd['illus']['mv']))
            chk(abs(dd['cons']['bellEnd'] - 300000) < 1 and dd['cons']['bd'] == 0, '%s: the deferred case keeps the whole Bell balance deferred' % mode)
            chk(dd['illus']['bd'] > 1000 and dd['illus']['ok'], '%s: the estimate still pays its assumed withdrawals' % mode)
            chk(dd['card'].count('into its own RLIF') == 1 and 'Confirmed dated route' in dd['card'] and 'Confirmed dated Bell route' in dd['ban'] and 'No Bell income modelled' not in dd['ban'], '%s: the route must appear once, under correct headings %s' % (mode, dd['card'][:300]))
        off = pg.evaluate(DJS, [dict(DT, rlifUnlockEnabled=False)])
        dd = pg.evaluate(DJS, [DT])
        chk(dd['cons']['liraNonBell'] == off['cons']['liraNonBell'], 'unrelated LIRA activity must be preserved in the deferred case')
        chk(dd['cons']['net'] == off['cons']['net'], 'the deferred case must equal the same plan with the unlock off')
        # FIX2-3. The hero line and the Deficit Warning use the same dollars basis as the year-by-year take-home figures.
        INF4 = dict(BASE, inflationMode='custom', inflationPct=4, bellIllusMode='none')
        HJS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun, p=getProfileData();
          const s=r.scheduleRows.find(w=>w.age<=p.lifeExpectancy&&w.actualNetTakeHome<((w.targetSpend??getAnnualNetNeed(p))+(w.eventTotalThisYear||0))*0.98);
          const real=scaleRowsForDisplay(r.scheduleRows,true).find(w=>w.age===s.age);
          const q=id=>document.getElementById(id).textContent;
          return {age:s.age, nom:s.actualNetTakeHome, today:real.actualNetTakeHome, hero:q('heroSummary'), warn:q('deficitReportBanner'), nomFmt:fmtNum(s.actualNetTakeHome), todayFmt:fmtNum(real.actualNetTakeHome),
            nomLoc:'$'+Math.round(s.actualNetTakeHome).toLocaleString(), todayLoc:'$'+Math.round(real.actualNetTakeHome).toLocaleString()}}"""
        hf = pg.evaluate(HJS, [dict(INF4, showRealDollars=False)]); ht = pg.evaluate(HJS, [dict(INF4, showRealDollars=True)])
        chk(hf['age'] > 60 and abs(hf['nom'] - hf['today']) > 100, 'fixture needs inflation and a shortfall after the first year %s' % [hf['age'], hf['nom'], hf['today']])
        chk(('drops to ' + ht['todayFmt']) in ht['hero'] and ht['nomFmt'] not in ht['hero'].split('drops to')[-1][:40] and ('age %d' % ht['age']) in ht['hero'], 'today\'s dollars: the hero take-home must match the year-by-year figure %s' % ht['hero'][:260])
        chk((ht['todayLoc'] + '/yr') in ht['warn'] and ht['nomLoc'] not in ht['warn'] and ('age %d' % ht['age']) in ht['warn'] and "today's dollars" in ht['warn'], 'today\'s dollars: the Deficit Warning must match %s' % ht['warn'][:300])
        chk(('drops to ' + hf['nomFmt']) in hf['hero'] and (hf['nomLoc'] + '/yr') in hf['warn'] and 'future dollars' in hf['warn'] and ('age %d' % hf['age']) in hf['warn'], 'future dollars: hero and Deficit Warning must show the nominal figure %s %s' % (hf['hero'][:200], hf['warn'][:260]))
        # FIX2-4. The Monte Carlo label says matched markets when Repeatable is on, own markets when it is off.
        lab_off = pg.evaluate(MJS, [MC])['card']; lab_on = pg.evaluate(MJS, [dict(MC, mcRepeatable=True)])['card']
        chk('own markets per path' in lab_off and 'matched markets' not in lab_off, 'Repeatable off: label must say own markets')
        chk('matched markets' in lab_on and 'own markets' not in lab_on, 'Repeatable on: label must say matched markets')
        # ---- v38-fix3 ----
        PV = dict(PV, rlifDepositDate='', rlifUnlockDate='', bellExitDate='', rlifSpouseAttest='')   # date inputs keep their last value: start every case blank
        DT = dict(DT, rlifSpouseAttest='')
        PJS = """([o,imp])=>{populateForm(Object.assign(getProfileData(),o)); const g=getProfileData; if(imp) getProfileData=()=>Object.assign(g(),imp);
          try{ calculateRetirementPlan(); } finally { getProfileData=g; }
          const B=lastBellRuns, r=lastFinalRun, x=B&&B.prov;
          return {xf:x?x.acctTransfers.filter(t=>t.kind==='to-rlif'||t.kind==='direct').map(t=>[t.kind,t.year,Math.round(t.amount)]):null, skipped:x&&x.routeSkipped&&x.routeSkipped.reason,
            card:document.getElementById('bellIllusCard').textContent, ban:document.getElementById('bellIllusBanner').textContent,
            mainXf:r.acctTransfers.filter(t=>t.kind==='to-rlif'||t.kind==='direct').length, mainSkipped:r.routeSkipped&&r.routeSkipped.reason}}"""
        pj = lambda o, imp=None: pg.evaluate(PJS, [o, imp])
        # FIX3-1. Full-date validation and ordering in the provisional route.
        A = pj(dict(PV, bellExitDate='%d-12-21' % Y, rlifDepositDate='%d-02-03' % Y, rlifUnlockDate='%d-03-03' % Y))
        chk(A['xf'] == [] and 'Bell date' in (A['skipped'] or '') and ('%d-12-21' % Y) in (A['skipped'] or '') and 'Neither leg' in (A['skipped'] or ''), 'A: both legs precede the entered Bell date, so nothing may move and the reason must name it: %s %s' % (A['xf'], A['skipped']))
        chk('No move shown' in A['card'] and ('%d-12-21' % Y) in A['card'], 'A: Results must show no move and the Bell date')
        Bd = pj(dict(PV), {'bellExitDate': '%d-02-31' % Y})
        chk(Bd['xf'] == [] and 'not a real calendar date' in (Bd['skipped'] or '') and ('%d-02-31' % Y) in (Bd['skipped'] or ''), 'B: an impossible Bell date (imported) must block as invalid: %s %s' % (Bd['xf'], Bd['skipped']))
        for k, v in (('rlifDepositDate', '%d-02-30' % Y), ('rlifUnlockDate', '%d-13-01' % Y)):
            iv = pj(dict(PV), {k: v})
            chk(iv['xf'] == [] and 'not a real calendar date' in (iv['skipped'] or ''), 'an impossible %s must block as invalid: %s' % (k, iv['skipped']))
        ok = pj(dict(PV, bellExitDate='%d-02-01' % Y, rlifDepositDate='%d-03-01' % Y, rlifUnlockDate='%d-04-01' % Y))
        chk(len([x for x in (ok['xf'] or []) if x[0] == 'to-rlif']) == 1 and len([x for x in ok['xf'] if x[0] == 'direct']) == 1, 'a feasible same-year window must still run once %s %s' % (ok['xf'], ok['skipped']))
        win = pj(dict(PV, bellExitDate='%d-12-21' % Y))
        chk(len([x for x in (win['xf'] or []) if x[0] == 'to-rlif']) == 1, 'a Bell date that leaves a feasible window later in the year must still run once %s' % win['skipped'])
        late = pj(dict(PV, bellExitDate='%d-01-05' % (Y + 1)))
        chk(late['xf'] == [] and ('%d-01-05' % (Y + 1)) in (late['skipped'] or ''), 'a Bell date after the move year must block and name the date %s' % late['skipped'])
        # FIX3-2. A blocked dated route is labelled honestly.
        BL = pj(dict(DT, rlifUnlockDate='', bellIllusMode='income'))
        chk(BL['mainXf'] == 0, 'blocked dated route: no transfer may execute')
        chk('Dated route: no move, needs confirmation' in BL['ban'] and 'Confirmed dated Bell route' not in BL['ban'] and 'No Bell transfer was modelled' in BL['ban'] and 'unlock date' in BL['ban'] and 'not confirmation' in BL['ban'], 'blocked dated route: banner must say no move and name what is missing: %s' % BL['ban'][:400])
        chk('Dated route: no move, needs confirmation (no transfer was modelled)' in BL['card'] and 'moves exactly once' not in BL['card'] and 'Confirmed dated route' not in BL['card'] and 'No move:' in BL['card'], 'blocked dated route: comparison row must say no move %s' % BL['card'][:600])
        chk('three cases' in BL['card'] and 'two ways' not in BL['card'], 'the panel heading must change when three cases are shown')
        two = pj(dict(DT, rlifUnlockEnabled=False))
        chk('two ways to look at it' in two['card'] and 'three cases' not in two['card'], 'two cases: the heading stays')
        good = pj(dict(DT))
        chk('three cases' in good['card'] and 'Confirmed dated Bell route' in good['ban'] and 'Dated route: no move' not in good['ban'] and good['mainXf'] == 2, 'a working dated route keeps its confirmed headings %s' % good['ban'][:200])
        # FIX3-3. The attestation gate blocks the real dated path.
        for tag, o, want in (('spouse yes, attestation unticked', dict(DT, rlifHasSpouse='yes', rlifSpouseAttest=''), 'attestation'), ('spouse unanswered', dict(DT, rlifHasSpouse=''), 'spouse')):
            at = pj(o)
            chk(at['mainXf'] == 0 and want in (at['mainSkipped'] or ''), '%s: no leg may execute and the failed requirement must be named: %s' % (tag, at['mainSkipped']))
            chk('Dated route: no move, needs confirmation' in at['ban'] and want in at['ban'] and 'Confirmed dated Bell route' not in at['ban'], '%s: banner must name it %s' % (tag, at['ban'][:300]))
            chk('Dated route: no move, needs confirmation' in at['card'] and want in at['card'] and 'moves exactly once' not in at['card'], '%s: row must name it' % tag)
        okat = pj(dict(DT, rlifHasSpouse='yes', rlifSpouseAttest='yes'))
        chk(okat['mainXf'] == 2 and 'Confirmed dated Bell route' in okat['ban'], 'spouse yes with the attestation ticked: the route runs once')
        pa = pj(dict(PV, rlifHasSpouse='yes', rlifSpouseAttest=''))
        chk(len([x for x in (pa['xf'] or []) if x[0] == 'to-rlif']) == 1 and 'alternative only' in pa['card'] and 'Assumed, pending Bell confirmation' in pa['card'], 'the provisional path still runs once, labelled as an alternative')
        pre = pj(dict(PV, bellProvOptIn='', rlifHasSpouse='yes', rlifSpouseAttest=''))
        chk('signed consent' in pre['card'] and 'not verified' in pre['card'] and 'Assumed, pending Bell confirmation' in pre['card'], 'the provisional path states the unresolved attestation as a labelled assumption')
        # ---- v38-fix4: the real load-to-form-to-calculate workflow (saved profile -> loadSpecificProfile -> populateForm -> calculateRetirementPlan) ----
        LJS = """([o,inj])=>{const p=Object.assign(getProfileData(),o,inj||{}); p.id='fix4'; localStorage.setItem('csl_all_profiles_v2026', JSON.stringify({fix4:p}));
          loadSpecificProfile('fix4'); const field=id=>{const e=document.getElementById(id); return {v:e.value, raw:e.dataset.invalidRaw===undefined?null:e.dataset.invalidRaw, aria:e.getAttribute('aria-invalid')}};
          calculateRetirementPlan();
          const B=lastBellRuns, r=lastFinalRun, x=B&&B.prov, mv=t=>t.kind==='to-rlif'||t.kind==='direct', g=getProfileData();
          return {xf:x?x.acctTransfers.filter(mv).map(t=>[t.kind,t.year,Math.round(t.amount)]):null, skipped:x&&x.routeSkipped&&x.routeSkipped.reason, card:document.getElementById('bellIllusCard').textContent,
            ban:document.getElementById('bellIllusBanner').textContent, mainXf:r.acctTransfers.filter(mv).length, mainSkipped:r.routeSkipped&&r.routeSkipped.reason,
            bell:field('bellExitDate'), dep:field('rlifDepositDate'), unl:field('rlifUnlockDate'), saved:[g.bellExitDate,g.rlifDepositDate,g.rlifUnlockDate]}}"""
        ld = lambda o, inj=None: pg.evaluate(LJS, [o, inj])
        BADB, BADD = '%d-02-31' % Y, '%d-02-30' % Y
        l1 = ld(dict(PV), {'bellExitDate': BADB})
        chk(l1['xf'] == [] and 'not a real calendar date' in (l1['skipped'] or '') and BADB in (l1['skipped'] or ''), 'loaded profile with an impossible Bell date: provisional route must block as invalid, moving nothing: %s %s' % (l1['xf'], l1['skipped']))
        chk(l1['mainXf'] == 0 and 'No move shown' in l1['card'] and BADB in l1['card'], 'loaded impossible Bell date: Results must show no move and the date')
        chk(l1['bell']['v'] == '' and l1['bell']['raw'] == BADB and l1['bell']['aria'] == 'true' and l1['saved'][0] == BADB, 'the invalid loaded value must survive on the field and in the profile until the person fixes or clears it: %s' % [l1['bell'], l1['saved']])
        l2 = ld(dict(PV), {'rlifDepositDate': BADD})
        chk(l2['xf'] == [] and 'not a real calendar date' in (l2['skipped'] or '') and BADD in (l2['skipped'] or ''), 'loaded profile with an impossible first-deposit date must block the same way: %s %s' % (l2['xf'], l2['skipped']))
        l3 = ld(dict(DT), {'bellExitDate': BADB})
        chk(l3['mainXf'] == 0 and 'not a real calendar date' in (l3['mainSkipped'] or '') and BADB in (l3['mainSkipped'] or ''), 'confirmed malformed Bell date: the invalid-date explanation must reach the engine: %s' % l3['mainSkipped'])
        chk('Dated route: no move, needs confirmation' in l3['ban'] and 'not a real calendar date' in l3['ban'] and 'Confirmed dated Bell route' not in l3['ban'] and 'not a real calendar date' in l3['card'], 'confirmed malformed Bell date: the explanation must stay visible in the banner and the panel: %s' % l3['ban'][:300])
        # valid ISO dates and genuinely empty partial dates behave exactly as before
        v1 = ld(dict(PV, bellExitDate='%d-02-01' % Y, rlifDepositDate='%d-03-01' % Y, rlifUnlockDate='%d-04-01' % Y))
        chk(len([x for x in (v1['xf'] or []) if x[0] == 'to-rlif']) == 1 and v1['bell']['raw'] is None and v1['bell']['aria'] is None and v1['bell']['v'] == '%d-02-01' % Y, 'valid ISO dates must load and run once, with no invalid marker %s %s' % (v1['xf'], v1['skipped']))
        v2 = ld(dict(PV, rlifDepositDate='%d-03-01' % Y))
        chk(len([x for x in (v2['xf'] or []) if x[0] == 'to-rlif']) == 1 and v2['unl']['raw'] is None and v2['unl']['v'] == '' and v2['bell']['raw'] is None, 'a genuinely empty partial date must still run once %s' % v2['skipped'])
        v3 = ld(dict(DT))
        chk(v3['mainXf'] == 2 and 'Confirmed dated Bell route' in v3['ban'] and v3['saved'][0] == '%d-01-01' % Y, 'a valid confirmed dated route must still run once after load')
        # the marker goes away when the person fixes or clears the field, and the plan then follows the new value
        fx = pg.evaluate("""([o,inj])=>{const p=Object.assign(getProfileData(),o,inj); p.id='fix4'; localStorage.setItem('csl_all_profiles_v2026', JSON.stringify({fix4:p})); loadSpecificProfile('fix4');
          const e=document.getElementById('bellExitDate'), a=e.dataset.invalidRaw; e.value=''; e.dispatchEvent(new Event('input',{bubbles:true}));
          calculateRetirementPlan(); const x=lastBellRuns.prov; return [a, e.dataset.invalidRaw===undefined, e.getAttribute('aria-invalid'), getProfileData().bellExitDate, x.acctTransfers.filter(t=>t.kind==='to-rlif').length]}""", [dict(PV), {'bellExitDate': BADB}])
        chk(fx[0] == BADB and fx[1] is True and fx[2] is None and fx[3] == '' and fx[4] == 1, 'clearing the invalid field must drop the marker and let the plan run on the empty date %s' % fx)
        # FIX 5. Provisional unlock transfers in today's dollars: each transfer is divided by the price level of the year it happens (stored on the transfer record). Rising prices on
        # (Bank of Canada 2.0%), $300,000 Bell, unlock at 65 (5 years out), 50% direct. Expected values are computed here from 1.02^5, not read from the engine.
        TR = dict(BASE, inflationMode='boc', bellDcBalance=300000, currentAge=60, targetAge=60, rlifUnlockEnabled=True, rlifUnlockAge=65, rlifUnlockAgeEntered=65, rlifUnlockPct=50,
                  rlifSrc='bell', rlifHasSpouse='no', bellProvOptIn='on', bellProvDest='rrsp:new')
        TJS = """([o,real])=>{populateForm(Object.assign(getProfileData(),o,{showRealDollars:real})); calculateRetirementPlan(); const pf=getProfileData(), P=lastBellRuns.prov?bellRunSummary(lastBellRuns.prov, pf, getAnnualNetNeed(pf), real):null;
          return {prov:P?[P.bellMovedToRlif,P.bellDirectOut,P.transferAge]:null, xf:lastBellRuns.prov?lastBellRuns.prov.acctTransfers.filter(t=>t.kind==='to-rlif'||t.kind==='direct').map(t=>[t.kind,t.amount,t.priceLevel]):null,
                  card:document.getElementById('bellIllusCard').textContent}}"""
        lvl = 1.02 ** 5
        tn = pg.evaluate(TJS, [TR, False]); tr = pg.evaluate(TJS, [TR, True])
        chk(tn['prov'] and tr['prov'] and tn['prov'][2] == 65, 'the provisional unlock must happen at 65: %s' % (tn['prov'],))
        if tn['prov'] and tr['prov']:
            chk(abs(tn['prov'][0] - 300000) < 0.01 and abs(tn['prov'][1] - 150000) < 0.01, 'future dollars must stay exactly 300,000 and 150,000: %s' % (tn['prov'],))
            chk(abs(tr['prov'][0] - 300000 / lvl) < 0.5 and abs(tr['prov'][1] - 150000 / lvl) < 0.5, "today's dollars must be 300,000 and 150,000 divided by 1.1041 (%.0f and %.0f): %s" % (300000 / lvl, 150000 / lvl, tr['prov']))
            chk('271,719' in tr['card'] and '135,860' in tr['card'] and '271,719' not in tn['card'] and '300,000' in tn['card'], "the Bell panel must show 271,719 and 135,860 in today's dollars and 300,000 and 150,000 in future dollars")
            chk(all(abs((x[2] or 0) - lvl) < 1e-6 for x in tn['xf']) and len(tn['xf']) == 2, 'each transfer record must carry the price level of its year: %s' % (tn['xf'],))
        ni = pg.evaluate(TJS, [dict(TR, inflationMode='none'), True])
        chk(ni['prov'] and abs(ni['prov'][0] - 300000) < 0.01 and abs(ni['prov'][1] - 150000) < 0.01, 'inflation off: both amounts stay 300,000 and 150,000 even with the today-dollars switch: %s' % (ni['prov'],))
        # Setup
        run(dict(P))
        ui = pg.evaluate("""()=>{const g=id=>document.getElementById(id); g('rlifUnlockEnabled').checked=false; bellIllusUi(); const a=g('bellProvOptIn').disabled; g('rlifUnlockEnabled').checked=true; g('bellExitConfirmed').checked=false; bellIllusUi();
            return [a, g('bellProvOptIn').disabled, g('bellProvOptIn').checked, g('bellProvBox').textContent.includes('Assumed, pending Bell confirmation'), g('bellIllusBox').textContent.includes('Assumed, pending Bell confirmation')]}""")
        chk(ui[0] is True and ui[1] is False and ui[2] is False and ui[3] and ui[4], 'Setup panel: availability and labels %s' % ui)
        br.close()
    if bad:
        for m in bad: print('FAIL', m[:600])
        print('FAIL: %d problem(s)' % len(bad)); raise SystemExit(1)
    print('OK: Bell income assumptions (conservative case unchanged, estimate from the assumed age, no minimum before 72, opt-in provisional unlock, fail-closed cases, legacy $0 never completed, rankings unchanged)')
main()
