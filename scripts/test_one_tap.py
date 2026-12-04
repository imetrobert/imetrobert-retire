#!/usr/bin/env python3
"""One-tap tax rules update. Run: python3 scripts/test_one_tap.py (needs playwright). CI runs it.
The button is active only from Dec 12 to Mar 31 and only when the built-in rules are newer than rules saved on
the device; tapping it removes the saved rules so the built-in ones are used. No network call."""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof oneTapRulesState === 'function'", timeout=15000)
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    st = pg.evaluate("localStorage.removeItem(ONE_TAP_KEY); oneTapRulesState(new Date(2026, 11, 20))")
    if st['active']: fails.append('active with no saved rules')
    pg.evaluate("localStorage.setItem(ONE_TAP_KEY, JSON.stringify(Object.assign(getDefaultTaxRules(), {verifiedDate: '2020-01-15'})))")
    for (y, m, d), want in (((2026, 11, 12), True), ((2027, 2, 31), True), ((2026, 11, 11), False), ((2027, 5, 1), False), ((2027, 0, 5), True)):
        got = pg.evaluate("([y, m, d]) => oneTapRulesState(new Date(y, m, d)).active", [y, m, d])
        if got != want: fails.append('on %d-%02d-%02d active=%s, expected %s' % (y, m + 1, d, got, want))
    pg.evaluate("localStorage.setItem(ONE_TAP_KEY, JSON.stringify(Object.assign(getDefaultTaxRules(), {verifiedDate: '2099-01-15'})))")
    if pg.evaluate("oneTapRulesState(new Date(2026, 11, 20)).active"): fails.append('active when the saved rules are newer')
    pg.evaluate("localStorage.setItem(ONE_TAP_KEY, JSON.stringify(Object.assign(getDefaultTaxRules(), {verifiedDate: '2020-01-15'}))); window.rulesUpdateWindow = () => true; showTaxRulesPanel()")
    if pg.evaluate("document.getElementById('oneTapBtn').disabled"): fails.append('button disabled although newer rules are built in')
    pg.evaluate("document.getElementById('oneTapBtn').click()")  # direct click: a moving page can make a pointer click miss
    try:  # the click handler can finish a moment later on a busy machine
        pg.wait_for_function("localStorage.getItem(ONE_TAP_KEY) === null && document.getElementById('oneTapBtn').disabled", timeout=5000)
    except Exception:
        pass
    if pg.evaluate("localStorage.getItem(ONE_TAP_KEY) !== null"): fails.append('tapping did not switch to the built-in rules')
    if not pg.evaluate("document.getElementById('oneTapBtn').disabled"): fails.append('button still active after the switch')
    if errors: fails.append('page errors: %s' % errors[:2])
    br.close()
print('\n'.join('FAIL: ' + f for f in fails) if fails else 'OK: one-tap rules update')
sys.exit(1 if fails else 0)
