#!/usr/bin/env python3
"""Results page: it lands at the top, and a section menu at the top jumps to each part (2026-12-30).
Run: python3 scripts/test_results_nav.py (needs playwright). CI runs it.

Robert, 30 December 2026: "when the results page loads it should land at the top with a submenu to select the section
on the page to anchor to", then "Make it clear visually you can scroll right on the header". This proves all three: a
plan shown from a scrolled position leaves the page at the top, the menu lists the sections that are actually on the
page and each chip jumps to its section, and the row shows a sideways hint while there is more of it to the right.
Synthetic figures only (public repo).
WHEN THIS GOES RED: grep "resultsNav", "buildResultsNav", "resultsNavGo", "rn-more" in index.html, and
"results-nav-wrap" in scripts/test_step2_guardrails.py (the chose line may sit below the menu, never below a card).
"""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def check(ok, msg):
    if not ok: bad.append(msg)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 800}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof calculateRetirementPlan === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate("""() => { const s = (i, v) => { const e = document.getElementById(i); if (e) e.value = v; };
        s('currentAge', 58); s('targetAge', 62); s('lifeExpectancy', 92); s('currentRrsp', 612345);
        s('currentTfsa', 90000); s('spendAmount', 5000); }""")
    pg.evaluate("calculateRetirementPlan()")
    pg.wait_for_timeout(700)

    # 1. it lands at the top of the page
    pg.evaluate("window.scrollTo(0, 1500)")
    pg.wait_for_timeout(150)
    check(pg.evaluate("window.scrollY") > 500, 'the page really was scrolled before showing the plan again')
    pg.evaluate("calculateRetirementPlan()")
    pg.wait_for_timeout(700)
    check(pg.evaluate("window.scrollY") == 0, 'showing a plan lands at the top of the results page')

    # 1b. the menu sits directly under the Results heading, so it reads as a submenu of the page
    head = pg.evaluate("""() => { const w = document.getElementById('resultsNavWrap');
        return w ? (w.previousElementSibling ? w.previousElementSibling.className : '') : 'missing'; }""")
    check(head == 'results-head', f'the menu sits directly under the Results heading (found {head!r} before it)')

    # 2. the menu is there, lists real sections, and jumps to them
    n = pg.evaluate("document.querySelectorAll('#resultsNav .results-nav-chip').length")
    check(n >= 2, f'the section menu lists the sections on the page (found {n})')
    if n >= 2:
        tid = pg.evaluate("""() => { const chips = [...document.querySelectorAll('#resultsNav .results-nav-chip')];
            const last = chips[Math.min(2, chips.length - 1)]; const m = /resultsNavGo\('([^']+)'\)/.exec(last.getAttribute('onclick') || '');
            last.click(); return m ? m[1] : null; }""")
        pg.wait_for_timeout(1100)
        check(tid is not None, 'each menu chip names the section it jumps to')
        check(pg.evaluate("window.scrollY") > 0, 'a menu chip scrolls the page')
        if tid:
            top = pg.evaluate("(i) => { const el = document.getElementById(i); return el ? Math.round(el.getBoundingClientRect().top) : null; }", tid)
            check(top is not None and -40 <= top <= 160, f'the jumped-to section sits at the top of the screen (top={top})')

    # 3. the row says it can be scrolled sideways: hint while there is more to the right, gone at the end
    over = pg.evaluate("""() => { const n = document.getElementById('resultsNav');
        return n ? Math.round(n.scrollWidth - n.clientWidth) : 0; }""")
    check(over > 40, f'the chip row is wider than the phone, as designed (overflow {over}px)')
    if over > 40:
        check(pg.evaluate("document.getElementById('resultsNavWrap').classList.contains('rn-more')"),
              'the row shows a fade and an arrow while there is more of it to the right')
        pg.evaluate("""() => { const n = document.getElementById('resultsNav'); n.scrollLeft = n.scrollWidth;
            n.dispatchEvent(new Event('scroll')); }""")
        pg.wait_for_timeout(250)
        check(not pg.evaluate("document.getElementById('resultsNavWrap').classList.contains('rn-more')"),
              'the sideways hint clears once the last chip is in view, so it never covers one')
    check(not errs, 'no page errors: ' + '; '.join(errs[:3]))
    br.close()

if bad:
    print('FAILED'); [print(' -', b) for b in bad]; sys.exit(1)
print('OK - the results page lands at the top, carries a section menu that jumps to each part, and shows the row scrolls sideways.')
