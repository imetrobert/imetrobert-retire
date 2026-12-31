#!/usr/bin/env python3
"""Health and care card check. Run: python3 scripts/test_care.py (needs playwright). CI runs it.
The home-care credit must follow the official formula (rate x capped cost, less the income reduction),
the card must show the credit from the optional Step 2 cost (no input on the results page),
and every results card must fold and start folded (2026-12-30)."""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 800})
    errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof calculateRetirementPlan === 'function'", timeout=15000)
    if not pg.evaluate("typeof careCredit === 'function'"):
        print('FAIL: careCredit missing', errors); sys.exit(1)
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    rate, cap, th, red = pg.evaluate("[CARE.homeRate, CARE.homeMax, CARE.homeThresh, CARE.homeRed]")
    for cost, inc in ((5000, 30000), (100000, 0), (10000, th + 20000), (10000, 1e7)):
        got = pg.evaluate("([c, i]) => careCredit(c, i, false)", [cost, inc])
        want = max(0, rate * min(cost, cap) - red * max(0, inc - th))
        if abs(got - want) > 0.01: fails.append('credit for %s at income %s: %s, expected %s' % (cost, inc, got, want))
    pg.evaluate("calculateRetirementPlan()")
    if not pg.evaluate("!!document.getElementById('careCard')"): fails.append('card #careCard is missing from the results')
    else:
        if pg.evaluate("!!document.querySelector('#careCard input')"): fails.append('the care card must have no input (results page shows calculations only)')
        if not pg.evaluate("!!document.getElementById('careCostAnnual')"): fails.append('Step 2 field careCostAnnual is missing')
        pg.evaluate("document.getElementById('careCostAnnual').value = '8000'"); pg.evaluate("calculateRetirementPlan()")
        if '$' not in pg.inner_text('#careOut'): fails.append('credit not shown automatically from the Step 2 cost')
        if pg.evaluate("getProfileData().careCostAnnual") != 8000: fails.append('careCostAnnual not saved with the scenario')
    # results cards fold; the calendar starts closed
    pg.wait_for_timeout(50)
    st = pg.evaluate("[document.querySelectorAll('.question-step[data-step=\"4\"] .cc-card').length, !!document.querySelector('#retCalendar.cc-closed'), !!document.querySelector('#careCard.cc-closed')]")
    if st[0] < 5 or not st[1] or not st[2]: fails.append('collapsible cards wrong (every results card starts folded): %s' % st)
    pg.evaluate("document.querySelector('#careCard > .cc-head').click()")
    if pg.evaluate("document.getElementById('careCard').classList.contains('cc-closed')"): fails.append('the care card did not open on tap')
    pg.evaluate("document.querySelector('#retCalendar > h3').click()")
    if pg.evaluate("document.getElementById('retCalendar').classList.contains('cc-closed')"): fails.append('calendar did not open on tap')
    pg.evaluate("calculateRetirementPlan()"); pg.wait_for_timeout(50)
    if pg.evaluate("document.getElementById('retCalendar').classList.contains('cc-closed')"): fails.append('open/closed choice not kept after Show my plan')
    if errors: fails.append('page errors: %s' % errors[:2])
    br.close()
print('\n'.join('FAIL: ' + f for f in fails) if fails else 'OK: care card and home-care credit formula')
sys.exit(1 if fails else 0)
