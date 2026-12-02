#!/usr/bin/env python3
"""OAS years-in-Canada helper. Run: python3 scripts/test_oas_years.py (needs playwright). CI runs it.
Partial OAS = full x years/40 (40 years or more = full), nothing under 10 years; typing years fills the OAS field."""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof oasPartial === 'function'", timeout=15000)
    full = pg.evaluate('OAS_FULL_MONTHLY')
    for y, want in ((9, 0), (10, full * 10 / 40), (25, full * 25 / 40), (40, full), (55, full)):
        got = pg.evaluate('(y) => oasPartial(y)', y)
        if abs(got - want) > 0.01: fails.append('%s years: %s, expected %s' % (y, got, want))
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate("() => { const e = document.getElementById('oasYearsCanada'); e.value = 20; oasFromYears(); }")
    if abs(float(pg.input_value('#oasMonthlyAmt')) - full / 2) > 0.01: fails.append('20 years did not fill half the OAS')
    if errors: fails.append('page errors: %s' % errors[:2])
    br.close()
print('\n'.join('FAIL: ' + f for f in fails) if fails else 'OK: OAS from years in Canada')
sys.exit(1 if fails else 0)
