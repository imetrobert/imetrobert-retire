#!/usr/bin/env python3
"""Header Back button and top Save scenario button (recipe 22 in docs/common-edits.md).
Checks: Back is hidden on the first screen, appears after moving, returns through the screens in order, closes an open
menu first; the results page has a Save scenario button at the top as well as the bottom.
Run: python3 scripts/test_nav_back.py   (needs: pip install playwright). CI runs it (Checks workflow).
"""
import os, sys
from playwright.sync_api import sync_playwright
HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
fails = []
def check(name, ok, info=''):
    print(('PASS ' if ok else 'FAIL ') + name + ((' ' + str(info)) if (info and not ok) else ''))
    if not ok: fails.append(name)
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844})
    errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort()); pg.route('http**', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof runSimulation==='function'")
    shown = lambda: pg.evaluate("getComputedStyle(document.getElementById('navBackBtn')).display !== 'none'")
    check('Back hidden on the first screen', not shown())
    for st in (2, 3, 7): pg.evaluate("(s)=>showStep(s)", st)
    check('Back shown after moving', shown())
    order = []
    for _ in range(3): pg.evaluate("navBack()"); order.append(pg.evaluate("navActiveStep()"))
    check('Back returns through the screens in order', order == [3, 2, 1], order)
    check('Back hidden again at the start', not shown())
    pg.evaluate("toggleMenu(true)"); pg.evaluate("navBack()")
    check('Back closes an open menu first', pg.evaluate("document.getElementById('toolMenu').hasAttribute('hidden')") and pg.evaluate("navActiveStep()") == 1)
    pg.evaluate("calculateRetirementPlan()")
    check('results page has Save scenario at the top', pg.evaluate("!!document.getElementById('saveScenarioTop')"))
    check('and at the bottom', pg.evaluate("document.querySelectorAll('.question-step[data-step=\"4\"] button[onclick=\"saveScenario()\"]').length") >= 2)
    check('no page errors', not errs, errs)
    br.close()
print('FAIL: ' + ', '.join(fails) if fails else 'OK: header Back button and top Save scenario button')
sys.exit(1 if fails else 0)
