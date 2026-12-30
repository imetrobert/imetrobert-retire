#!/usr/bin/env python3
"""Planner edge cases found while testing the live app by hand (2026-12-30).

Covers what the existing suite does not: a plan with no savings at all, a plan with no
spending target, long horizons, one spouse with nothing, and determinism of the
recommended QPP/OAS start ages. Synthetic figures only (public repo).

Run: python3 scripts/test_planner_edges.py   (needs: pip install playwright)
WHEN THIS GOES RED: grep "heroSummary", "spendAmount", "chosenQppAge" in index.html.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
BAL = ['currentRrsp', 'currentTfsa', 'liraBalance', 'bellDcBalance', 'ftqBalance', 'currentNonReg']
bad, notes = [], []

def chk(c, m):
    if not c:
        bad.append(m)

def setv(pg, id_, v):
    pg.evaluate("([i,v])=>{const e=document.getElementById(i); if(!e) return; e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));}", [id_, v])

def hero(pg):
    return pg.inner_text('#heroSummary')

def finite(txt):
    return not re.search(r'NaN|undefined|Infinity|\[object', txt)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    pg.evaluate("showStep(2)")
    pg.evaluate("document.getElementById('currentAge').value=60; document.getElementById('targetAge').value=65")
    setv(pg, 'spendAmount', '3000')
    for i in BAL:
        setv(pg, i, '0')
    pg.evaluate("calculateRetirementPlan()")
    t = hero(pg)
    chk(finite(t), 'zero assets: no NaN/undefined in the summary')
    chk('needs a change' in t.lower(), 'zero assets with $3,000 spending must not read as on track: %r' % t[:120])

    pg.evaluate("showStep(2)")
    setv(pg, 'spendAmount', '0')
    setv(pg, 'currentRrsp', '300000'); setv(pg, 'currentTfsa', '50000')
    pg.evaluate("calculateRetirementPlan()")
    t0 = hero(pg)
    chk(finite(t0), 'zero spending: no NaN/undefined')
    if 'on track' in t0.lower():
        notes.append('zero spending currently reports "You are on track" (true but uninformative)')

    pg.evaluate("showStep(3)")
    setv(pg, 'lifeExpectancy', '100')
    setv(pg, 'spendAmount', '2500')
    pg.evaluate("calculateRetirementPlan()")
    t100 = hero(pg)
    chk(finite(t100), 'age 100 horizon: no NaN/undefined')
    chk(('age 100' in t100) or ('needs a change' in t100.lower()), 'age 100 horizon is reported: %r' % t100[:120])
    setv(pg, 'lifeExpectancy', '90')

    def ages():
        return pg.evaluate("[lastAuditMeta && lastAuditMeta.chosenQppAge, lastAuditMeta && lastAuditMeta.chosenOasAge]")
    pg.evaluate("showStep(2)")
    setv(pg, 'spendAmount', '3000'); setv(pg, 'currentRrsp', '400000')
    pg.evaluate("calculateRetirementPlan()"); a1 = ages()
    pg.evaluate("calculateRetirementPlan()"); a2 = ages()
    chk(a1 == a2, 'same inputs must recommend the same QPP/OAS ages: %s vs %s' % (a1, a2))
    chk(a1[0] is not None, 'a QPP age is chosen and exposed')

    pg.evaluate("showStep(1)")
    pg.select_option('#calcMode', 'couple')
    pg.evaluate("document.getElementById('hhNameMe').value='Test A'; document.getElementById('hhNameSp').value='Test B'")
    pg.evaluate("showStep(2)")
    setv(pg, 'currentRrsp', '600000'); setv(pg, 'currentTfsa', '80000')
    pg.evaluate("calculateRetirementPlan()")
    pg.evaluate("hhSwitch('sp')")
    for i in BAL:
        setv(pg, i, '0')
    setv(pg, 'currentAge', '58')
    pg.evaluate("calculateRetirementPlan()")
    t2 = pg.evaluate("document.getElementById('hhPanel') ? document.getElementById('hhPanel').innerText : ''")
    chk(bool(t2), 'household panel renders when one spouse has nothing')
    chk(finite(t2), 'household panel with an empty spouse: no NaN/undefined')

    chk(not errs, 'no page errors: %s' % errs[:3])
    br.close()

for n in notes:
    print('NOTE:', n)
if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' -', b)
    raise SystemExit(1)
print('all planner edge checks passed')
