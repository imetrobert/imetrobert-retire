#!/usr/bin/env python3
"""Results extras check (calendar, guaranteed-vs-savings chart, Ask an AI). Run: python3 scripts/test_results_extras.py
(needs playwright). CI runs it. Renders a full plan and checks the three cards appear, the income split adds up
and the AI summary holds no exact balances or e-mail addresses."""
import os, re, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 800})
    errors = []; pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof calculateRetirementPlan === 'function' && typeof askAiText === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    gov = 'qppStartAge' if pg.evaluate("!!document.getElementById('qppStartAge')") else 'cppStartAge'
    pg.evaluate("(g) => { const s = (i, v) => { const e = document.getElementById(i); if (e) e.value = v; };"
                "s('currentAge', 58); s('targetAge', 62); s('lifeExpectancy', 92); s('currentRrsp', 612345); s('currentTfsa', 90000);"
                "s('spendAmount', 5000); s('optimizerMode', 'manual'); s(g, 65); s('oasStartAge', 67); }", gov)
    pg.evaluate("calculateRetirementPlan()")
    na = pg.evaluate("() => { const el = document.querySelector('.next-actions .na-detail'); return el ? el.textContent : ''; }")
    if 'not extra actions' not in na: fails.append('the Next on your list card does not say it is the detail of that year\'s row')
    for cid in ('retCalendar', 'incomeMix', 'askAi', 'estateCard'):
        if not pg.evaluate("(i) => !!document.getElementById(i)", cid): fails.append('card #%s is missing from the results' % cid)
    txt = pg.evaluate("window._askAiText || ''")
    if '612345' in txt.replace(',', '') or '612,345' in txt: fails.append('AI summary shows an exact balance')
    if '@' in txt: fails.append('AI summary contains an e-mail address')
    for must in ('Province:', 'retiring at 62', 'OAS starts at 67'):
        if must not in txt: fails.append('AI summary misses: ' + must)
    mix = pg.evaluate("lastFinalRun.scheduleRows.slice(0, 40).map(r => { const m = incomeMixParts(r); return [m.life, m.sav, m.other, r.rrspDraw + r.liraDraw + r.rlifUnlockedDraw + r.nonRegDraw + r.ftqDraw + r.tfsaDraw]; })")
    for life, sav, other, draws in mix:
        if abs(sav - draws) > 0.01 or life < 0: fails.append('income split does not match the yearly draws'); break
    if errors: fails.append('page errors: ' + '; '.join(errors[:3]))
    br.close()
if fails:
    print('FAIL\n' + '\n'.join(fails)); sys.exit(1)
print('OK: calendar, income split chart and Ask an AI card render with a plan.')
