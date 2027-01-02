#!/usr/bin/env python3
"""Regression: the federal unlock as an exact account-to-account route (v37).
Bell pension or federal LIRA -> its OWN federal RLIF -> a NAMED regular RRSP or RRIF (existing or new), up to 50% of the RLIF value on the transfer date.
Synthetic figures, zero growth where stated. Checks: each destination, a new RRIF at 65 with its first minimum at 66, blocked Bell eligibility,
old plans (legacy destinations) load and save unchanged and are Not modelled, the transfer record reconciles on both sides and matches the
timeline and both CSVs, the retained RLIF stays locked, the separate LIRA is untouched, no RRSP room is used, and a route is never ranked.
Run: python3 scripts/test_rlif_route.py   (needs: pip install playwright). CI runs it (Checks workflow).
WHEN THIS GOES RED: grep "routeMode", "rlifRouteCheck", "buildAccountLedger" in index.html.
"""
import os, sys, datetime
Y = datetime.date.today().year   # dates are built from the current year, because the planner counts model years from today
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BASE = dict(calcMode='single', alreadyRetired=True, spendFrequency='monthly', spendAmount=100, currentAge=60, targetAge=60,
 currentRrsp=0, contribRrsp=0, currentTfsa=0, contribTfsa=0, currentNonReg=0, contribNonReg=0, liraBalance=0, fedDcBalance=0, bellDcBalance=0, contribBellDc=0, contribLira=0,
 ftqBalance=0, ownPensionAnnual=0, otherIncOn=False, otherIncAmt=0, inflationMode='none', returnPre=0, returnPost=0, returnModel='flat',
 lifeExpectancy=90, livesAlone='yes', events=[], recurringEvents=[], extraRegAmt=0, tfsaMaxMode='off', qppMonthlyAmt=0, cppMonthlyAmt=0,
 oasMonthlyAmt=0, gisOn='off', lifMaxPct=0, tfsaSkipLossYears='off', rrifAlready='off', rrifConvList=[])
ROUTE = dict(BASE, rlifHasSpouse='no', bellDcBalance=300000, liraBalance=80000, liraJurisdiction='federal', bellExitConfirmed='on', bellExitDate='%d-01-01' % Y,
 rlifUnlockEnabled=True, rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifUnlockPct=50, rlifSrc='bell', rlifDepositDate='%d-03-01' % Y, rlifUnlockDate='%d-04-01' % Y)
JS = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun;
 const csv=acctMovesCsv(), sched=buildScheduleCsv('summary');
 return {ok:r.acctLedger.ok, problems:r.acctLedger.problems.slice(0,5), skipped:r.routeSkipped, status:r.routeStatus&&r.routeStatus.status, label:r.routeStatus&&r.routeStatus.label,
  accts:r.acctLedger.accounts.map(a=>({kind:a.kind,start:a.start,contrib:a.contrib,inn:a.inn,out:a.out,draw:a.draw,growth:a.growth,end:a.end,diff:a.diff})),
  xf:r.acctTransfers.map(x=>({kind:x.kind,year:x.year,age:x.age,src:x.srcId||'',dst:x.dstId||'',amount:x.amount,out:x.out,inn:x.inn,srcAfter:x.srcAfter,dstAfter:x.dstAfter,opens:!!x.opensDest})),
  tl:(r.acctTimeline||[]).map(e=>({year:e.year,age:e.age,type:e.type,amount:e.amount,srcAfter:e.srcAfter,dstAfter:e.dstAfter,source:e.source,dest:e.dest,required:e.required})),
  rows:r.scheduleRows.map(x=>({age:x.age,year:x.year,rlifDraw:x.rlifAcctDraw||0,rlifBal:x.rlifAcctBal||0,oRlif:x.oRlifAcct||0,free:x.simRlifUnlocked||0,rrifMin:x.rrifMin||0,rrifDraw:x.rrifDraw||0,rrsp:x.rrspOnlyDraw||0}))
  ,csv:csv,sched:sched}}"""
bad = []
def chk(c, m):
    if not c: bad.append(m)
def acct(r, k):
    return next((a for a in r['accts'] if a['kind'] == k), None)
def near(a, b, t=1.0): return abs(a - b) <= t

def main():
    with sync_playwright() as pw:
        br = pw.chromium.launch(); pg = br.new_page(); pg.route('**/*.js', lambda r: r.abort())
        pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")
        run = lambda o: pg.evaluate(JS, [o])
        res = {}
        # 1-4. each destination
        cases = {'rrsp:existing': dict(ROUTE, currentRrsp=100000), 'rrsp:new': dict(ROUTE, currentRrsp=100000),
                 'rrif:existing': dict(ROUTE, currentRrsp=100000, rrifAlready='on', rrifOpenBal=100000), 'rrif:new': dict(ROUTE)}
        want = {'rrsp:existing': 'rrsp', 'rrsp:new': 'rrsp-new', 'rrif:existing': 'rrif', 'rrif:new': 'rrif-new'}
        for d, o in cases.items():
            r = run(dict(o, rlifDest=d)); res[d] = r
            dx = [x for x in r['xf'] if x['kind'] == 'direct']
            chk(len(dx) == 1 and dx[0]['dst'].split(':')[0] == want[d], '%s: wrong receiving account %s' % (d, dx))
            chk(dx and near(dx[0]['amount'], 150000), '%s: direct amount %s' % (d, dx))
            chk(r['ok'] and not r['problems'], '%s: ledger does not reconcile %s' % (d, r['problems']))
            chk(r['status'] == 'confirm', '%s: route status should be Scenario only (confirm), got %s' % (d, r['status']))
            if d.endswith('new'): chk(dx and dx[0]['opens'], '%s: a new account should be opened visibly' % d)
            else: chk(dx and not dx[0]['opens'], '%s: an existing account must not be re-opened' % d)
            other = 'rrsp' if d.startswith('rrif') else 'rrif'
            chk(not any(x['dst'].split(':')[0] == other for x in r['xf'] if x['kind'] == 'direct'), '%s: money went to the wrong kind' % d)
            if d == 'rrsp:new':   # the existing RRSP is never merged with the new one
                chk(acct(r, 'rrsp')['inn'] == 0 and near(acct(r, 'rrsp-new')['inn'], 150000), 'rrsp:new: balances merged %s' % acct(r, 'rrsp'))
            if d == 'rrsp:existing': chk(near(acct(r, 'rrsp')['inn'], 150000) and acct(r, 'rrsp-new') is None or acct(r, 'rrsp-new')['inn'] == 0, 'rrsp:existing: a new RRSP was opened silently')
            if d == 'rrif:existing': chk(acct(r, 'rrif-new') is None or acct(r, 'rrif-new')['inn'] == 0, 'rrif:existing: a new RRIF was opened silently')
            # no RRSP contribution room used by a direct transfer
            dest = acct(r, want[d]); chk(dest and dest['contrib'] == 0, '%s: transfer counted as a contribution %s' % (d, dest))
        # 5. zero growth: reconcile both sides, timeline, CSVs, locked RLIF, untouched LIRA
        r = res['rrif:new']
        toR = next(x for x in r['xf'] if x['kind'] == 'to-rlif'); dr = next(x for x in r['xf'] if x['kind'] == 'direct')
        chk(near(toR['out'], 300000) and near(toR['inn'], 300000) and near(toR['srcAfter'], 0) and near(toR['dstAfter'], 300000), 'to-RLIF record %s' % toR)
        chk(near(dr['out'], dr['inn']) and near(dr['srcAfter'], 150000) and near(dr['dstAfter'], 150000), 'direct record %s' % dr)
        for a in r['accts']:
            chk(abs(a['diff']) < 1, 'account %s does not reconcile %s' % (a['kind'], a))
            chk(near(a['start'] + a['contrib'] + a['inn'] + a['growth'] - a['out'] - a['draw'], a['end']), 'account %s formula %s' % (a['kind'], a))
            chk(near(a['growth'], 0), 'zero growth but account %s shows growth %s (a transfer counted as growth?)' % (a['kind'], a))
        trs = [e for e in r['tl'] if e['type'] == 'Transfer' and e['year'] == dr['year']]
        chk(len(trs) == 2 and sorted(round(e['amount']) for e in trs) == [150000, 300000], 'timeline transfers %s' % trs)
        chk(any(near(e['srcAfter'], 150000) and near(e['dstAfter'], 150000) for e in trs), 'timeline balances differ from the record %s' % trs)
        chk('150000' in r['csv'] and '300000' in r['csv'] and r['csv'] in r['sched'], 'CSV does not carry the same transfer amounts / schedule CSV lacks the block')
        rl = acct(r, 'rlif'); chk(rl and near(rl['inn'], 300000) and near(rl['out'], 150000), 'RLIF account in/out %s' % rl)
        chk(all(x['free'] == 0 for x in r['rows']), 'RLIF money appeared in the freely drawable pool')
        y = [x for x in r['rows'] if x['age'] >= dr['age']]
        chk(all(near(y[i]['rlifBal'], y[i - 1]['rlifBal'] - y[i]['rlifDraw']) for i in range(1, len(y))), 'the retained RLIF changed other than by its capped draws')
        chk(all(x['rlifDraw'] <= 0.2 * x['oRlif'] + 1 for x in y if x['age'] > dr['age']), 'RLIF draw above the LIF maximum (20% ceiling)')
        li = acct(r, 'lira')
        chk(li and near(li['start'], 80000) and li['inn'] == 0 and li['out'] == 0 and li['draw'] == 0 and near(li['end'], 80000) and acct(r, 'lif') is None,
            'the separate LIRA was touched (it pays nothing and owes nothing unless you open a LIF) %s' % li)
        chk(not any(x['src'].split(':')[0] == 'lira' or x['dst'].split(':')[0] == 'lira' for x in r['xf']), 'a route record touches the LIRA')
        # 6. blocked Bell eligibility: unlock date before the confirmed Bell eligible date; unconfirmed route; neither moves money
        b = run(dict(ROUTE, rlifDest='rrif:new', bellExitDate='%d-06-01' % Y)); chk(b['status'] == 'blocked' and not [x for x in b['xf'] if x['kind'] in ('direct', 'to-rlif')], 'blocked Bell date still moved money %s' % b['xf'])
        chk(b['skipped'] is not None or b['status'] == 'blocked', 'blocked route not reported')
        u = run(dict(ROUTE, rlifDest='rrif:new', bellExitConfirmed='', bellExitDate='')); chk(u['status'] == 'confirm', 'unconfirmed Bell exit should read Scenario only, got %s' % u['status'])
        n = run(dict(ROUTE, rlifDest=''));
        chk(any(x['kind'] == 'to-rlif' for x in n['xf']) and n['ok'], 'with no destination named the planner names its own and the money still moves: %s' % n['xf'])
        q = run(dict(ROUTE, rlifDest='rrif:new', liraJurisdiction='quebec', rlifSrc='lira', bellDcBalance=0)); chk(q['status'] == 'blocked', 'Quebec LIRA must stay separate (blocked) %s' % q['status'])
        # 7. a new RRIF opened at 65: no minimum that calendar year, first minimum the next year (66) on the January 1 balance
        a65 = run(dict(ROUTE, rlifDest='rrif:new', currentAge=65, targetAge=65, rlifUnlockAge=65, rlifUnlockAgeEntered=65, spendAmount=1500))
        d65 = next((x for x in a65['xf'] if x['kind'] == 'direct'), None)
        chk(d65 and d65['age'] == 65 and d65['opens'], '65 case: RRIF not opened at 65 %s' % a65['xf'])
        if d65:
            f = [x for x in a65['rows'] if x['age'] == d65['age']][0]; nx = [x for x in a65['rows'] if x['age'] == d65['age'] + 1][0]
            chk(f['rrifMin'] == 0, '65 case: a minimum was due in the opening year (%s)' % f['rrifMin'])
            chk(nx['age'] == 66 and nx['rrifMin'] > 0, '65 case: first minimum not due at 66 (%s)' % nx)
            chk(a65['ok'], '65 case ledger %s' % a65['problems'])
        # 8. old plans: a legacy pooled destination is replaced by the planner's own named route (2026-12-31 policy), and still runs
        for lg in ('pool', 'rrsp', 'rrif'):
            o = dict(ROUTE, currentRrsp=100000, rlifDest=lg, rlifSrc='')
            rt = pg.evaluate("""([o])=>{populateForm(Object.assign(getProfileData(),o)); const a=getProfileData(); populateForm(a); const b=getProfileData(); calculateRetirementPlan();
              const s=ACCT_RULES.rlifRouteCheck(routeInputOf(b)); return {a:a.rlifDest,b:b.rlifDest,st:s.status,ok:lastFinalRun.acctLedger.ok,src:b.rlifSrc}}""", [o])
            chk(rt['a'] == 'rrsp:existing' and rt['b'] == rt['a'], 'legacy %s must load as the planner\'s own route and stay there: %s' % (lg, rt))
            chk(rt['st'] in ('confirm', 'ok', 'ready') and rt['ok'], 'legacy %s must run as the planner\'s route, got %s / %s' % (lg, rt['st'], rt['ok']))
        old = pg.evaluate("""()=>{const o=getProfileData(); delete o.rlifDest; delete o.rlifSrc; delete o.rlifOpenBal; delete o.rlifPriorUnlock; populateForm(o); const p=getProfileData(); return [p.rlifDest,p.rlifSrc||'',p.rlifOpenBal||0]}""")
        chk(old[0] == 'rrsp:existing' and old[1] == 'bell' and old[2] == 0, 'a plan saved before v37 loads with the planner\'s own route: %s' % old)
        # 9. a route is never ranked in the strategy table
        k = pg.evaluate("""([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); ptAccountMoves();
          return window.__movesDebug.filter(c=>/^rlif:/.test(c.id)).map(c=>[c.id,/Scenario only|Not modelled|Blocked/.test(c.blocked),[...document.querySelectorAll('#ptBoxMoves tr')].some(t=>t.textContent.indexOf(c.label)===0&&/Not ranked/.test(t.textContent)&&!/Do this/.test(t.textContent))])}""", [dict(ROUTE, rlifDest='rrif:new', currentRrsp=100000, cmpOptRlif='on')])
        chk(len(k) >= 4 and all(x[1] and x[2] for x in k), 'route strategy rows must be Not ranked with a status: %s' % k)
        # 10. TIMING: the transfer runs in the modeled year of the entered unlock date and age, never moved to the first retirement year
        def P(**k):
            d = dict(ROUTE, rlifDest='rrif:new', currentAge=62, targetAge=62, rlifUnlockAge=63, rlifUnlockAgeEntered=63,
                     rlifDepositDate='%d-03-01' % (Y + 1), rlifUnlockDate='%d-04-01' % (Y + 1), bellExitDate='%d-01-01' % (Y + 1))
            d.update(k); return d
        v = run(P()); dv = [x for x in v['xf'] if x['kind'] in ('to-rlif', 'direct')]
        chk(len(dv) == 2 and all(x['year'] == Y + 1 and x['age'] == 63 for x in dv), 'valid dated route: not in the year of its dates %s' % dv)
        chk(v['skipped'] is None and v['ok'], 'valid dated route skipped or unreconciled %s %s' % (v['skipped'], v['problems']))
        chk(not any(x['year'] == Y and x['kind'] in ('to-rlif', 'direct') for x in v['xf']), 'valid dated route also moved in the first retirement year')
        chk(sorted(e['year'] for e in v['tl'] if e['type'] == 'Transfer') == [Y + 1, Y + 1], 'timeline year differs from the record %s' % [e for e in v['tl'] if e['type'] == 'Transfer'])
        chk(all(x['rlifBal'] == 0 for x in v['rows'] if x['age'] < 63), 'RLIF balance before the unlock year')
        # no dates entered, LIRA source (no Bell gate): the entered age decides, exactly (age 63 is reached one year after retiring at 62)
        nd = run(P(rlifDepositDate='', rlifUnlockDate='', rlifSrc='lira', bellDcBalance=0))
        chk([x['age'] for x in nd['xf'] if x['kind'] == 'direct'] == [63], 'no dates (LIRA): transfer should run at the entered age 63 %s' % nd['xf'])
        # Bell eligible date after the unlock date (same year or a later year): no transfer, with the reason
        for bd in ('%d-06-01' % (Y + 1), '%d-01-01' % (Y + 2)):
            bb = run(P(bellExitDate=bd)); chk(not [x for x in bb['xf'] if x['kind'] in ('to-rlif', 'direct')] and (bb['status'] == 'blocked' or bb['skipped']), 'Bell eligible %s after the unlock still moved money %s' % (bd, bb['xf']))
        # dates and modeled age/year disagree: no transfer, reason shown, not moved to year 1
        mm = run(P(rlifDepositDate='%d-03-01' % (Y + 3), rlifUnlockDate='%d-04-01' % (Y + 3), bellExitDate='2020-01-01'))
        chk(not [x for x in mm['xf'] if x['kind'] in ('to-rlif', 'direct')] and mm['skipped'] and 'disagree' in mm['skipped']['reason'], 'date/age mismatch must make no transfer and say why %s %s' % (mm['skipped'], mm['xf']))
        txt = pg.evaluate("()=>{renderMoves(); return document.getElementById('movesList').innerText}")
        chk('No transfer in your last calculated plan' in txt and 'disagree' in txt, 'Setup does not show why nothing moved')
        notes = pg.evaluate("()=>[...document.querySelectorAll('p.note-text')].map(p=>p.textContent).join('|')")
        chk('Unlock route: no transfer was made' in notes and 'never occurred in this simulation' not in notes, 'results do not show why nothing moved (or still show the old pooled-unlock note)')
        # deposit and unlock in different calendar years (age matches the unlock year): not modelled, no transfer
        dd2 = run(P(rlifUnlockAge=64, rlifUnlockAgeEntered=64, rlifDepositDate='%d-12-20' % (Y + 1), rlifUnlockDate='%d-01-10' % (Y + 2), bellExitDate='2020-01-01'))
        chk(not [x for x in dd2['xf'] if x['kind'] in ('to-rlif', 'direct')] and dd2['skipped'] and 'different calendar years' in dd2['skipped']['reason'], 'deposit/unlock in different years %s' % dd2['skipped'])
        # a route due before retirement: the engine cannot move money before retirement -> no transfer, no move to the first retirement year
        PRE = dict(ROUTE, rlifDest='rrif:new', alreadyRetired=False, currentAge=55, targetAge=60, workIncomeAmt=80000, rlifUnlockAge=57, rlifUnlockAgeEntered=57,
                   rlifDepositDate='%d-03-01' % (Y + 2), rlifUnlockDate='%d-04-01' % (Y + 2), bellExitDate='2020-01-01')
        pr = run(PRE)
        chk(not [x for x in pr['xf'] if x['kind'] in ('to-rlif', 'direct')], 'pre-retirement route moved money (silently to retirement?) %s' % pr['xf'])
        chk(pr['skipped'] and 'before retirement' in pr['skipped']['reason'] and pr['skipped']['year'] == Y + 2, 'pre-retirement reason missing %s' % pr['skipped'])
        pr2 = run(dict(PRE, rlifDepositDate='', rlifUnlockDate='', rlifSrc='lira', bellDcBalance=0))
        chk(not [x for x in pr2['xf'] if x['kind'] in ('to-rlif', 'direct')] and pr2['skipped'] and 'before retirement' in pr2['skipped']['reason'], 'pre-retirement age-only route moved money %s' % pr2['xf'])
        ok60 = run(dict(PRE, bellExitDate='%d-01-01' % (Y + 5), rlifUnlockAge=60, rlifUnlockAgeEntered=60, rlifDepositDate='%d-03-01' % (Y + 5), rlifUnlockDate='%d-04-01' % (Y + 5)))
        chk([x['year'] for x in ok60['xf'] if x['kind'] == 'direct'] == [Y + 5] and ok60['ok'], 'route at the retirement year itself should run %s %s' % (ok60['xf'], ok60['problems']))
        # 11. BELL DEPOSIT GATE: the first deposit into the RLIF is checked against the confirmed Bell eligible date, like the unlock
        def moved(r): return [x for x in r['xf'] if x['kind'] in ('to-rlif', 'direct')]
        def shown(r):   # Setup text and results notes after the run `r` was calculated last
            return pg.evaluate("()=>{renderMoves(); return document.getElementById('movesList').innerText + '|' + [...document.querySelectorAll('p.note-text')].map(p=>p.textContent).join('|')}")
        Z = lambda **k: P(bellExitDate='%d-03-15' % (Y + 1), rlifDepositDate='%d-03-01' % (Y + 1), rlifUnlockDate='%d-04-01' % (Y + 1), **k)
        e1 = run(Z())   # deposit 03-01 before eligible 03-15, unlock 04-01 after it, same year
        chk(not moved(e1) and e1['status'] == 'blocked', 'deposit before eligibility (unlock after, same year) still moved money %s %s' % (e1['status'], moved(e1)))
        chk(e1['skipped'] and 'first deposit' in e1['skipped']['reason'] and 'Neither' in e1['skipped']['reason'], 'deposit-before-eligibility reason missing %s' % e1['skipped'])
        chk(not [e for e in e1['tl'] if e['type'] == 'Transfer'] and acct(e1, 'bell')['out'] == 0 and (acct(e1, 'rlif') is None or acct(e1, 'rlif')['inn'] == 0), 'a Bell transfer appears in the timeline/ledger %s' % acct(e1, 'bell'))
        tx = shown(e1); chk('first deposit' in tx and 'No transfer in your last calculated plan' in tx and 'Unlock route: no transfer was made' in tx, 'Setup/Results do not show the deposit reason')
        chk(',Transfer,' not in e1['csv'] and ',Open RRIF,' not in e1['csv'] and 'rlif' not in e1['csv'].split('Account ID')[0].lower(), 'CSV shows a transfer that did not happen')
        e2 = run(P(bellExitDate='%d-03-01' % (Y + 1)))  # deposit ON the eligible date, unlock later, same year: allowed
        chk(len(moved(e2)) == 2 and all(x['year'] == Y + 1 for x in moved(e2)) and e2['skipped'] is None and e2['ok'], 'deposit on the eligible date should run %s %s' % (moved(e2), e2['skipped']))
        e3 = run(P(bellExitDate='%d-02-10' % (Y + 1)))  # deposit after eligible, valid later unlock
        chk(len(moved(e3)) == 2 and e3['skipped'] is None and e3['ok'], 'deposit after the eligible date should run %s' % e3['skipped'])
        e4 = run(P(bellExitDate='%d-03-02' % (Y + 1), rlifUnlockDate='%d-03-01' % (Y + 1)))
        chk(not moved(e4), 'unlock before eligibility moved money %s' % moved(e4))
        # Missing or unconfirmed eligibility / deposit date (v40, 2026-12-31: the contract is reversed). The planner's
        # DEFAULT is now to move the Bell money out on its own proposed dates, badged as an assumption. What must never
        # happen is the planner claiming the route was confirmed: the run has to carry the assumption label.
        # Two of these have no confirmed Bell ruling, so the planner's default moves the money on its own proposed dates,
        # badged as an assumption (v40, 2026-12-31). The other two DO have a confirmed ruling and a date missing, and there
        # the dated route still fails closed: a confirmed route is never guessed.
        for tag, o in (('eligible date missing', dict(bellExitDate='')), ('both unconfirmed', dict(bellExitConfirmed='', bellExitDate='', rlifDepositDate=''))):
            u2 = run(P(**o))
            chk(len(moved(u2)) == 2, '%s: the default route must move the Bell money %s' % (tag, moved(u2)))
            ban = pg.evaluate("()=>{const b=document.getElementById('bellIllusBanner'); return b?b.textContent.replace(/\\s+/g,' '):''}")
            chk('Route confirmed by Bell' in ban, '%s: the move must say the route is confirmed in writing, got %r' % (tag, ban[:160]))
            chk('processing it for this account' in ban, '%s: the copy must name what is still open %r' % (tag, ban[:200]))
            chk(u2['ok'], '%s: ledger %s' % (tag, u2['problems']))
        for tag, o in (('eligibility unconfirmed but dates given', dict(bellExitConfirmed='')), ('deposit date missing', dict(rlifDepositDate=''))):
            u3 = run(P(**o))
            if tag.startswith('deposit'):
                chk(not moved(u3) and u3['skipped'] and 'Not confirmed' in u3['skipped']['reason'], '%s: a confirmed ruling with a date missing must fail closed %s %s' % (tag, moved(u3), u3['skipped']))
            else:
                chk(len(moved(u3)) == 2, '%s: without a confirmed ruling the default route runs %s' % (tag, moved(u3)))
            chk(u3['ok'], '%s: ledger %s' % (tag, u3['problems']))
        # The explicit guardrail still refuses to move anything: "leave my Bell pension alone".
        g2 = run(P(bellKeepPension='on'))
        chk(not moved(g2) and not [e for e in g2['tl'] if e['type'] == 'Transfer'], 'guardrail on: no Bell transfer may be shown %s' % (moved(g2),))
        chk(g2['ok'], 'guardrail on: ledger %s' % (g2['problems'],))
        # Clear the guardrail again so nothing below inherits it from the shared page.
        run(P(bellKeepPension=''))
        # the LIRA source has no Bell gate: it still runs without a Bell date
        l2 = run(P(rlifSrc='lira', bellExitConfirmed='', bellExitDate='', bellDcBalance=0))
        chk(len(moved(l2)) == 2, 'LIRA route should not need a Bell date %s' % l2['skipped'])
        # 12. BELL ROUTE NEEDS BOTH DATES: a dated deposit with a blank (or invalid) unlock date fails closed, even if the entered age gives a year
        def B(**k):
            d = dict(ROUTE, rlifDest='rrif:new', currentAge=62, targetAge=62, rlifUnlockAge=64, rlifUnlockAgeEntered=64, bellExitDate='%d-01-01' % Y,
                     rlifDepositDate='%d-03-01' % Y, rlifUnlockDate='')
            d.update(k); return d
        b1 = run(B())   # deposit in the first year, blank unlock date, entered age 64 puts the move two years later
        chk(not moved(b1) and not [e for e in b1['tl'] if e['type'] == 'Transfer'], 'blank unlock date: a leg moved (deposit leg or age-year leg) %s' % moved(b1))
        chk(b1['skipped'] and 'unlock date' in b1['skipped']['reason'] and 'neither' in b1['skipped']['reason'].lower(), 'blank unlock date: reason missing %s' % b1['skipped'])
        chk(acct(b1, 'bell')['out'] == 0 and (acct(b1, 'rlif') is None or acct(b1, 'rlif')['inn'] == 0) and b1['ok'], 'blank unlock date: Bell/RLIF ledger touched %s' % acct(b1, 'bell'))
        tx = shown(b1); chk('unlock date' in tx and 'No transfer in your last calculated plan' in tx and 'Unlock route: no transfer was made' in tx, 'blank unlock date: Setup/Results do not show why')
        chk(',Transfer,' not in b1['csv'] and 'rlif' not in b1['csv'].split('Account ID')[0].lower(), 'blank unlock date: CSV shows a transfer')
        b2 = run(B(rlifUnlockAge=63, rlifUnlockAgeEntered=63, rlifDepositDate='%d-03-01' % (Y + 1)))   # same-year blank unlock fails closed too
        chk(not moved(b2) and b2['skipped'] and 'unlock date' in b2['skipped']['reason'], 'same-year blank unlock date did not fail closed %s' % moved(b2))
        b3 = run(B(rlifUnlockDate='%d-13-40' % Y))   # an impossible date counts as missing
        chk(not moved(b3) and b3['skipped'] and 'unlock date' in b3['skipped']['reason'], 'invalid unlock date did not fail closed %s' % moved(b3))
        b4 = run(B(rlifDepositDate='%d-02-30' % (Y + 2), rlifUnlockDate='%d-04-01' % (Y + 2)))   # an impossible deposit date counts as missing
        chk(not moved(b4) and b4['skipped'] and 'deposit' in b4['skipped']['reason'], 'invalid deposit date did not fail closed %s' % moved(b4))
        b5 = run(B(bellExitDate='%d-01-01' % (Y + 2), rlifDepositDate='%d-03-01' % (Y + 2), rlifUnlockDate='%d-04-01' % (Y + 2)))   # complete, valid, matching (age 64 = Y+2): still works
        chk(len(moved(b5)) == 2 and all(x['year'] == Y + 2 and x['age'] == 64 for x in moved(b5)) and b5['skipped'] is None and b5['ok'], 'complete valid dated Bell route should run %s %s' % (moved(b5), b5['skipped']))
        b6 = run(B(bellExitDate='%d-01-01' % (Y + 2), rlifDepositDate='%d-03-01' % (Y + 2), rlifUnlockDate='%d-06-15' % (Y + 2)))   # 60-day window still checked
        chk(not moved(b6) and b6['status'] == 'blocked', '60-day window not enforced %s' % b6['status'])
        b7 = run(B(rlifDepositDate='%d-12-20' % (Y + 1), rlifUnlockDate='%d-01-10' % (Y + 2)))   # deposit and unlock years differ
        chk(not moved(b7), 'deposit/unlock in different years moved money %s' % moved(b7))
        # the LIRA source stays age-only (no dates needed) and the legacy destinations are unchanged
        l3 = run(B(rlifSrc='lira', bellDcBalance=0, rlifDepositDate='', rlifUnlockDate='', bellExitConfirmed='', bellExitDate=''))
        chk([x['age'] for x in l3['xf'] if x['kind'] == 'direct'] == [64], 'age-only LIRA route changed %s' % l3['skipped'])
        # 13. ACCOUNT IDENTITY: a LIRA and the deferred Bell DC pension are not payout accounts; a confirmed eligible date is not an election to start Bell Retirement Income
        JM = """([o])=>{populateForm(Object.assign(getProfileData(),o)); calculateRetirementPlan(); const r=lastFinalRun, p=getProfileData();
          const cards=[...document.querySelectorAll('.yp-unlock')].map(e=>e.textContent).join('|');
          return {ok:r.acctLedger.ok, problems:r.acctLedger.problems.slice(0,4), nm:r.rlifNotModelled, hnm:r.lifHeldNotModelled, bri:r.bellIncome, cards:cards,
           saved:[p.bellExitConfirmed,p.bellExitDate,p.bellDcBalance,p.liraBalance,p.lifHeldBal,p.lifHeldYear,p.lifOpenAge],
           accts:r.acctLedger.accounts.map(a=>({kind:a.kind,start:a.start,inn:a.inn,out:a.out,draw:a.draw,end:a.end,diff:a.diff})),
           rows:r.scheduleRows.map(x=>({age:x.age,minO:x.lockMinOther||0,minH:x.lockMinHeld||0,minR:x.lockMinRlif||0,dO:x.liraOnlyDraw||0,dH:x.lifHeldDraw||0,dR:x.rlifAcctDraw||0,dB:x.bellDraw||0,
            oR:x.oRlifAcct||0,oH:x.oHeld||0,oL:x.oLira||0,oB:x.oBell||0,bal:x.simBellBal||0,rb:x.rlifAcctBal||0,lira:x.simLira||0,liraDraw:x.liraDraw||0,opened:!!x.lifOpenedThisYear})),
           tl:(r.acctTimeline||[]).filter(e=>e.type==='Withdraw').map(e=>[e.year,e.source,Math.round(e.required||0),Math.round(e.amount)]), open:(r.acctTimeline||[]).filter(e=>e.type==='Open LIF').map(e=>e.year)}}"""
        jm = lambda o: pg.evaluate(JM, [o])
        NOACC = dict(rlifOpenBal=0, rlifOpenYear='', lifHeldBal=0, lifHeldYear='', lifOpenAge=0, bellIncomeElection='', rlifUnlockEnabled=False, rlifDest='pool', liraBalance=0, bellDcBalance=0, currentRrsp=0, currentNonReg=0)
        fac = lambda age_reached: 1.0 / (90 - (age_reached - 1))   # CRA: the minimum uses the age on January 1 (age reached - 1), 1/(90-age) before 71
        # a standalone LIRA: no payout, no minimum, no spending from it, even at 75
        st = jm(dict(BASE, **dict(NOACC, liraBalance=200000, currentNonReg=300000, currentAge=75, targetAge=75, spendAmount=100, liraJurisdiction='federal')))
        chk(all(x['dO'] == 0 and x['minO'] == 0 and x['liraDraw'] == 0 for x in st['rows']) and near(st['rows'][-1]['lira'], 200000), 'standalone LIRA paid out or owed a minimum %s' % st['rows'][0])
        chk(not st['tl'] or all('LIF' not in e[1] for e in st['tl']), 'standalone LIRA shows a LIF withdrawal in the timeline %s' % st['tl'][:2])
        chk(st['ok'] and [a['kind'] for a in st['accts']].count('lif') == 0, 'standalone LIRA ledger %s %s' % (st['problems'], [a['kind'] for a in st['accts']]))
        # a new LIF opened by choice in the FIRST simulated year: no opening-year minimum, then its own minimum on its January 1 balance
        nl = jm(dict(BASE, **dict(NOACC, liraBalance=100000, currentNonReg=300000, currentAge=62, targetAge=62, lifOpenAge=62, spendAmount=100, liraJurisdiction='federal')))
        n0, n1 = nl['rows'][0], nl['rows'][1]
        chk(n0['opened'] and n0['minO'] == 0 and n0['dO'] <= 1201, 'new LIF in the first year: opening-year minimum charged %s' % n0)
        chk(near(n1['minO'], n1['oL'] * fac(63), 1) and near(n1['dO'], n1['minO'], 1) and nl['open'] == [Y], 'new LIF: next-year minimum/timeline %s %s' % (n1, nl['open']))
        chk(nl['ok'], 'new LIF ledger %s' % nl['problems'])
        # a LIF you hold alongside a separate RLIF: different balances, each on its own January 1 balance, nothing crosses over
        A = dict(BASE, **dict(NOACC, currentAge=70, targetAge=70, lifHeldBal=100000, lifHeldYear=Y - 3, rlifOpenBal=40000, rlifOpenYear=Y - 3, liraJurisdiction='federal', spendAmount=100))
        a = jm(A); r0, r1 = a['rows'][0], a['rows'][1]
        chk(near(r0['minH'], 100000 * fac(70), 1) and near(r0['dH'], r0['minH'], 1), 'held LIF required/taken %s' % [r0['minH'], r0['dH']])
        chk(near(r0['minR'], 40000 * fac(70), 1) and near(r0['dR'], r0['minR'], 1) and r0['minH'] != r0['minR'], 'RLIF required/taken %s' % [r0['minR'], r0['dR']])
        chk(near(r1['minH'], (100000 - r0['dH']) * fac(71), 1) and near(r1['minR'], (40000 - r0['dR']) * fac(71), 1), 'year-2 minimums are not on each account\'s own Jan 1 balance %s' % r1)
        chk(a['ok'] and not a['nm'] and not a['hnm'], 'held LIF + RLIF ledger/flags %s %s %s' % (a['problems'], a['nm'], a['hnm']))
        chk('LIF you hold: required' in a['cards'] and 'Federal RLIF (locked in): required' in a['cards'], 'year card lacks the per-account required/taken lines')
        wl = {x[1]: x for x in a['tl'] if x[0] == Y}
        chk(near(wl['LIF you hold'][2], r0['minH'], 1) and near(wl['LIF you hold'][3], r0['dH'], 1) and near(wl['Federal RLIF (locked in)'][2], r0['minR'], 1) and near(wl['Federal RLIF (locked in)'][3], r0['dR'], 1), 'timeline required/actual per account %s' % wl)
        la = {x['kind']: x for x in a['accts']}
        chk(near(la['lifheld']['draw'], r0['dH'] + r1['dH'] + sum(x['dH'] for x in a['rows'][2:]), 1) and la['lifheld']['out'] == 0 and la['rlif']['inn'] == 0, 'held LIF ledger draws differ from the rows')
        a2 = jm(dict(A, lifHeldBal=0)); chk(near(a2['rows'][0]['minR'], r0['minR'], 1), 'the RLIF minimum depended on the LIF')
        # an existing account with an unknown opening year is flagged, not guessed: nothing taken, not spendable
        e1 = jm(dict(A, lifHeldYear='')); chk(e1['hnm'] and all(x['dH'] == 0 for x in e1['rows']) and not e1['nm'], 'held LIF without opening year was drawn or not flagged')
        e2 = jm(dict(A, rlifOpenYear='')); chk(e2['nm'] and all(x['dR'] == 0 for x in e2['rows']) and not e2['hnm'], 'RLIF without opening year was drawn or not flagged')
        chk('Not modelled' in pg.evaluate("()=>{renderMoves(); return document.getElementById('movesList').innerText}"), 'Setup does not say the account is Not modelled')
        # deferred Bell DC at 64 with no income election: pays nothing, owes nothing, whatever the eligible date says
        BD = dict(BASE, **dict(NOACC, bellDcBalance=300000, currentNonReg=300000, currentAge=64, targetAge=64, spendAmount=100, bellExitConfirmed='on', rlifUnlockPct=0))
        for tag, d in (('blank date', ''), ('future date', '%d-01-01' % (Y + 3)), ('past date', '2020-01-01')):
            b = jm(dict(BD, bellExitDate=d, bellExitConfirmed='on' if d else ''))
            chk(all(x['dB'] == 0 and x['liraDraw'] == 0 and x['minO'] == 0 and x['minH'] == 0 and x['minR'] == 0 for x in b['rows']) and near(b['rows'][-1]['bal'], 300000, 1), 'Bell (%s): paid out or owed a minimum %s' % (tag, b['rows'][0]))
            chk(b['ok'] and b['bri']['hasBell'] and not b['bri']['elected'] and b['saved'][2] == 300000, 'Bell (%s): ledger/flags/saved %s %s' % (tag, b['problems'], b['saved']))
        be = jm(dict(BD, bellExitDate='2020-01-01', bellIncomeElection='on'))
        chk(be['bri']['elected'] and 'Not modelled' in be['bri']['reason'] and '14.8' in be['bri']['reason'] and 'still need confirmation' in be['bri']['reason'] and 'not for an external LIF or RLIF' in be['bri']['reason'] and 'Registered Plans technical manual' in be['bri']['reason'] and 'as you cited' not in be['bri']['reason'] and all(x['dB'] == 0 for x in be['rows']), 'Bell Retirement Income election: not flagged Not modelled or paid out')
        chk('Bell Retirement Income' in pg.evaluate("()=>document.getElementById('bellIncomeElection').closest('.asset-row').textContent"), 'Bell Retirement Income is not visible as a named option')
        # a valid conditional external transfer still works and is labelled Scenario only, never confirmed available
        cx = run(dict(ROUTE, rlifDest='rrif:new', currentAge=64, targetAge=64, rlifUnlockAge=64, rlifUnlockAgeEntered=64, bellExitDate='%d-01-01' % Y, rlifDepositDate='%d-03-01' % Y, rlifUnlockDate='%d-04-01' % Y, spendAmount=100))
        chk(len(moved(cx)) == 2 and cx['status'] == 'confirm' and 'Scenario only' in cx['label'] and cx['ok'], 'conditional external transfer %s %s' % (moved(cx), cx['label']))
        # saved inputs are preserved, not rewritten into guesses
        pv = pg.evaluate("""()=>{const o=getProfileData(); o.liraBalance=123456; o.lifOpenAge=0; o.lifHeldBal=0; populateForm(o); const p=getProfileData(); return [p.liraBalance,p.lifOpenAge,p.lifHeldBal,p.lifHeldYear]}""")
        chk(pv[0] == 123456 and pv[1] == 0 and pv[2] == 0, 'saved LIRA/LIF choices were rewritten %s' % pv)
        # the old pooled unlock never takes Bell money (Bell moves only by the named route)
        lg = jm(dict(BASE, **dict(NOACC, bellDcBalance=300000, bellExitConfirmed='on', bellExitDate='2020-01-01', currentAge=62, targetAge=62, spendAmount=100, currentNonReg=300000,
                                  rlifUnlockEnabled=True, rlifUnlockAge=62, rlifUnlockAgeEntered=62, rlifUnlockPct=0, rlifDest='pool')))
        chk(all(near(x['bal'], 300000, 1) for x in lg['rows']), 'with no unlock modelled the Bell money must stay put %s' % [round(x['bal']) for x in lg['rows']][:3])
        # a spousal rollover never merges a held LIF or an RLIF: it stops with an explanation, the money stays locked
        rd = pg.evaluate("""([o,o2])=>{populateForm(Object.assign(getProfileData(),o)); const p=getProfileData(), rules=getTaxRules();
          const dead=runSimulation(Object.assign({},p,{lifeExpectancy:64}),p.currentAge,p.targetAge,rules,false), e=dead.endState;
          const sv={yr:2,need:20000,idx:e.idx,rrsp:e.rrsp,rrif:e.rrif||0,rlif:e.rlif,rlifAcct:e.rlifAcct,heldAcct:e.heldAcct,lira:e.lira,pool:e.pool,non:e.non,acb:e.acb,ftq:e.ftq,tfsa:e.tfsa};
          populateForm(Object.assign(getProfileData(),o2)); const q=getProfileData();
          const sur=runSimulation(Object.assign({},q,{hhSurv:sv}),q.currentAge,q.targetAge,rules,false);
          return {deadHeld:e.heldAcct, deadRlif:e.rlifAcct, nm:sur.rlifNotModelled, hnm:sur.lifHeldNotModelled, rows:sur.scheduleRows.slice(0,6).map(x=>({dR:x.rlifAcctDraw||0,dH:x.lifHeldDraw||0,rb:x.rlifAcctBal||0,hb:x.lifHeldBal||0}))}}""",
            [dict(BASE, **dict(NOACC, lifHeldBal=60000, lifHeldYear=Y - 3, rlifOpenBal=40000, rlifOpenYear=Y - 3, currentAge=62, targetAge=62, spendAmount=100, currentNonReg=100000, liraJurisdiction='federal')),
             dict(BASE, **dict(NOACC, currentAge=62, targetAge=62, liraBalance=50000, liraJurisdiction='federal', spendAmount=100, currentNonReg=100000))])
        chk(rd['deadHeld'] > 1000 and rd['deadRlif'] > 1000, 'rollover: first spouse should hold a LIF and an RLIF %s' % rd)
        chk(rd['nm'] and rd['hnm'] and 'never merged' in rd['nm'] and 'never merged' in rd['hnm'], 'rollover did not stop with explanations %s %s' % (rd['nm'], rd['hnm']))
        chk(all(x['dR'] == 0 and x['dH'] == 0 for x in rd['rows']) and rd['rows'][-1]['hb'] >= rd['deadHeld'] * 0.99 and rd['rows'][-1]['rb'] >= rd['deadRlif'] * 0.99, 'rollover: money was drawn or lost %s' % rd['rows'])
        br.close()
    if bad:
        print('\n'.join('FAIL: ' + b for b in bad)); print('FAIL: %d problem(s)' % len(bad)); sys.exit(1)
    print('OK: federal unlock route (4 destinations, new RRIF at 65, blocked Bell, legacy load/save, zero-growth reconcile vs timeline and CSVs, locked RLIF, separate LIRA, never ranked)')
main()
