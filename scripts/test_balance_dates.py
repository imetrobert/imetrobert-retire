#!/usr/bin/env python3
"""Balance dates and forecast vs actual (recipe 20 in docs/common-edits.md).
Checks: the stored forecast starts at the entered balances; changing a balance stamps today's date; a later update is compared
with the forecast; balances over a year old are flagged; everything survives saving and loading a scenario; an ETF-tracker
import stamps the tracker's own date and shows forecast vs actual; the forecast alone does not make a scenario "changed".
Run: python3 scripts/test_balance_dates.py   (needs: pip install playwright). CI runs it (Checks workflow).
"""
import os, sys, json, datetime
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ((' ' + str(info)) if (info and not ok) else ''))
    if not ok: fails.append(name)

today = datetime.date.today()
iso = lambda d: d.isoformat()
year_ago = today - datetime.timedelta(days=365)
two_years_ago = today - datetime.timedelta(days=800)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort()); pg.route('http**', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")

    dc = pg.evaluate("document.getElementById('bellDcBalance') ? ['bellDcBalance','contribBellDc'] : ['fedDcBalance','contribFedDc']")
    has_import = pg.evaluate("!!document.getElementById('trackerImportBlock')")

    # 1. forecast starts at the entered balances (already-retired plan, every account type)
    r = pg.evaluate("""(dc)=>{
      const p=Object.assign(getProfileData(),{calcMode:'single',currentAge:66,alreadyRetired:true,targetAge:66,currentRrsp:300000,currentTfsa:50000,
        liraBalance:80000,currentNonReg:40000,ftqBalance:0,returnModel:'flat',returnPre:5,returnPost:5,inflationMode:'none',lifeExpectancy:90});
      p[dc[0]]=120000;
      balRecordForecast(p, runSimulation(p,65,65,getTaxRules(),true)); return BAL.fc.rows[0]; }""", dc)
    check('forecast row 0 equals entered balances', r == [300000, 50000, 80000, 120000, 40000, 0], r)

    # 2. a pre-retirement forecast grows with contributions
    r = pg.evaluate("""()=>{
      const p=Object.assign(getProfileData(),{calcMode:'single',currentAge:50,alreadyRetired:false,targetAge:60,currentRrsp:100000,contribRrsp:10000,currentTfsa:0,
        liraBalance:0,currentNonReg:0,ftqBalance:0,returnModel:'flat',returnPre:5,returnPost:5,inflationMode:'none',lifeExpectancy:90});
      balRecordForecast(p, runSimulation(p,65,65,getTaxRules(),true)); return [BAL.fc.rows[0][0], BAL.fc.rows[1][0]]; }""")
    check('pre-retirement forecast adds contributions and growth', r[0] == 100000 and r[1] == round((100000 + 10000) * 1.05), r)

    # 3. editing a balance stamps today and shows the date under the field
    pg.evaluate("""()=>{ BAL.dates={}; BAL.log=[]; const e=document.getElementById('currentRrsp'); e.value='100000'; e.dispatchEvent(new Event('change',{bubbles:true})); }""")
    check('date stamped on change', pg.evaluate("BAL.dates.currentRrsp") == iso(today))
    check('date line shown under the field', 'Balance updated' in pg.evaluate("document.getElementById('balDate_currentRrsp').textContent"))

    # 4. a year later: new actual is compared with the forecast
    pg.evaluate("(d)=>{ BAL.fc.savedOn=d; }", iso(year_ago))
    pg.evaluate("""()=>{ const e=document.getElementById('currentRrsp'); e.value='120000'; e.dispatchEvent(new Event('change',{bubbles:true})); }""")
    log = pg.evaluate("BAL.log")
    check('check-in logged with forecast and actual', len(log) == 1 and log[0]['key'] == 'rrsp' and log[0]['actual'] == 120000 and abs(log[0]['forecast'] - 115500) < 300, log)
    html = pg.evaluate("document.getElementById('balBoxStep2').innerHTML")
    check('panel shows forecast vs actual', 'Forecast vs actual' in html and 'points a year' in html, html[:200])

    # 5. too soon after the forecast: no comparison logged, date still stamped
    pg.evaluate("(d)=>{ BAL.log=[]; BAL.fc.savedOn=d; }", iso(today))
    pg.evaluate("""()=>{ const e=document.getElementById('currentRrsp'); e.value='101000'; e.dispatchEvent(new Event('change',{bubbles:true})); }""")
    check('no comparison within 3 months', pg.evaluate("BAL.log.length") == 0)

    # 6. stale balances are flagged
    pg.evaluate("(d)=>{ BAL.dates.currentRrsp=d; balRender(); }", iso(two_years_ago))
    html = pg.evaluate("document.getElementById('balBoxStep2').innerHTML")
    check('stale balance flagged', 'Time to refresh' in html and 'RRSP' in html)

    # 6b. Step 2: collapsed and green when up to date, open and red when due; results: shown only when due
    pg.evaluate("(d)=>{ BAL.dates={}; BAL_ACCTS.forEach(a=>{ BAL.dates[a.id]=d; }); balRender(); }", iso(today))
    st = pg.evaluate("(()=>{ const d=document.querySelector('#balBoxStep2 details.bal-det'); return d ? [d.open, d.innerText.indexOf('up to date')>=0] : null; })()")
    check('Step 2 box collapsed with "up to date" when fresh', st == [False, True], st)
    check('results box hidden when fresh', pg.evaluate("document.getElementById('balBoxResults') ? document.getElementById('balBoxResults').innerHTML : ''") == '')
    pg.evaluate("(d)=>{ BAL.dates={currentRrsp:d}; balRender(); }", iso(two_years_ago))
    st = pg.evaluate("(()=>{ const d=document.querySelector('#balBoxStep2 details.bal-det'); return d ? [d.open, d.innerText.indexOf('time to refresh')>=0] : null; })()")
    check('Step 2 box open with "time to refresh" when due', st == [True, True], st)
    has_res = pg.evaluate("!!document.getElementById('balBoxResults')")
    check('results box shown when due', (not has_res) or 'time to refresh' in pg.evaluate("document.getElementById('balBoxResults').innerText"))

    # 7. saving and loading keeps dates, forecast and log
    prof = pg.evaluate("(()=>{ BAL.log=[{date:'2026-01-01',key:'rrsp',actual:1,forecast:2,t:1,base:1}]; return JSON.parse(JSON.stringify(getProfileData())); })()")
    check('profile carries balDates, balFc, balLog', 'balDates' in prof and prof['balFc'] and len(prof['balLog']) == 1)
    pg.evaluate("(p)=>{ BAL={dates:{},fc:null,log:[]}; populateForm(p); }", prof)
    check('populateForm restores them', pg.evaluate("BAL.dates.currentRrsp") == iso(two_years_ago) and pg.evaluate("BAL.log.length") == 1 and pg.evaluate("!!BAL.fc"))

    # 8. forecast alone does not change the scenario signature
    same = pg.evaluate("(p)=>{ const q=JSON.parse(JSON.stringify(p)); q.balFc={savedOn:'2020-01-01',keys:[],rows:[]}; return planSig(p)===planSig(q); }", prof)
    check('planSig ignores balFc', same)

    if has_import:
        # 9. ETF-tracker import stamps the tracker's date and compares with the forecast
        asof = datetime.datetime.combine(today, datetime.time(12, 0)).isoformat() + 'Z'
        pg.evaluate("(d)=>{ BAL.dates={}; BAL.log=[]; BAL.fc.savedOn=d; BAL.fc.rows=BAL.fc.rows.map(r=>r.slice()); }", iso(year_ago))
        export = {"format": "etf-tracker-portfolio", "version": 1, "asOf": asof,
                  "planner": {"currentRrsp": 130000, "currentTfsa": 20000, "liraBalance": 0, "currentNonReg": 5000, "nonRegCapitalGainsPct": None, "bellDcBalance": None,
                              "contribBellDc": None, "nonRegYieldPct": None, "mcVolatility": None}}
        pg.evaluate("(j)=>{ document.getElementById('trackerImportJson').value=j; previewTrackerImport(); applyTrackerImport(); }", json.dumps(export))
        d = pg.evaluate("[BAL.dates.currentRrsp, BAL.dates.currentTfsa, BAL.dates.currentNonReg]")
        check('import stamps the as-of date on each account', d == [iso(today)] * 3, d)
        msg = pg.evaluate("document.getElementById('trackerImportPreview').innerHTML")
        check('import shows refreshed dates and forecast vs actual', 'Balance dates refreshed' in msg and 'Forecast vs actual' in msg, msg[-300:])



    # 10. French (Quebec planner only): the panel and date lines have no English left over
    if pg.evaluate("!!(window.QCRP_I18N && QCRP_I18N.toggle)"):
        pg.evaluate("""(d)=>{ BAL.dates={currentRrsp:d, currentTfsa:d}; BAL.log=[{date:d,key:'rrsp',actual:120000,forecast:100000,t:1.1,base:90000}]; BAL.fc.savedOn='2020-01-01';
            if (QCRP_I18N.lang!=='fr') QCRP_I18N.toggle(); balRender(); }""", iso(two_years_ago))
        txt = pg.evaluate("document.getElementById('balBoxStep2').innerText + ' ' + document.getElementById('balDate_currentRrsp').innerText")
        english = [w for w in ['Balance check-up', 'up to date', 'next refresh', 'Time to refresh', 'Forecast vs actual', 'Plan said', 'ahead of', 'points a year', 'Balance updated', 'over a year ago', 'Spread over', 'right today', 'RRSP / RRIF'] if w in txt]
        check('French panel has no English left', 'Bilan des soldes' in txt and not english, (english, txt[:300]))
        pg.evaluate("if (QCRP_I18N.lang==='fr') QCRP_I18N.toggle()")

    check('no page errors', not errs, errs)
    br.close()

print('FAIL: ' + ', '.join(fails) if fails else 'OK: balance dates and forecast vs actual')
sys.exit(1 if fails else 0)
