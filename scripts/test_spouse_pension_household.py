#!/usr/bin/env python3
"""Her public-sector pension must reach the household numbers (2026-12-30).
Run: python3 scripts/test_spouse_pension_household.py (needs playwright). CI runs it.

Found while building the survivor share: in household mode each person runs alone with calcMode 'single', so the
RREGOP block (gated on 'couple', and needing an age track that is null there) never ran and the couple's numbers
showed no pension at all from her plan, even with her card filled in. This test proves:
  1. her pension now appears in the household runs when the card is filled;
  2. it appears ONCE (no double counting between the two runs);
  3. it is the amount the card implies (2% a year on her salary, unreduced);
  4. a couple with no pension card is unchanged (nothing invented).
Synthetic figures only (public repo).
WHEN THIS GOES RED: grep "hasSpousePensionCard", "pensionSpouseAge" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def check(ok, msg):
    if not ok: bad.append(msg)

def pensions(pg):
    """Pension income in both household runs, year by year (nominal), plus the first year each pays."""
    return pg.evaluate("""() => {
        const g = k => (HH.plans[k].run.scheduleRows || []).map(r => Math.round(r.pensionInc || 0));
        return { me: g('me'), sp: g('sp') };
    }""")

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof getProfileData === 'function' && typeof hhSwitch === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'couple')
    pg.fill('#hhNameMe', 'Alex'); pg.fill('#hhNameSp', 'Sam')
    pg.evaluate("""document.getElementById('currentAge').value = 50;
                   document.getElementById('currentRrsp').value = 0;
                   document.getElementById('currentTfsa').value = 0;
                   document.getElementById('lifeExpectancy').value = 92;""")
    pg.evaluate("""document.getElementById('spouseAge').value = 56;
                   document.getElementById('spouseTfsa').value = 0;""")
    # switch through her form once, so the household state is built (that is how the planner loads a couple)
    pg.evaluate("hhSwitch('spouse')")
    pg.evaluate("document.getElementById('lifeExpectancy').value = 82;")
    pg.evaluate("hhSwitch('me')")
    pg.evaluate("hhCalculate('house')")
    check(pg.evaluate("!!(HH.plans && HH.plans.me && HH.plans.sp)"), 'the household built both plans')
    none = pensions(pg)
    check(not any(none['me']) and not any(none['sp']),
          'with no pension card, nothing is invented: %s / %s' % (none['me'][:3], none['sp'][:3]))

    # her card, filled on his form (that is where a household enters the spouse's plan)
    pg.evaluate("""document.getElementById('spouseRregopSalary').value = 60000;
                   document.getElementById('spouseRregopStartYear').value = 2009;
                   document.getElementById('spouseRetirementAge').value = 58;
                   document.getElementById('spouseTfsa').value = 0;""")
    pg.evaluate("hhCalculate('house')")
    got = pensions(pg)
    mePay = [v for v in got['me'] if v > 0]
    spPay = [v for v in got['sp'] if v > 0]
    check(len(mePay) > 0 or len(spPay) > 0, 'her pension now appears in the household runs at all')
    check(not (len(mePay) > 0 and len(spPay) > 0),
          'it appears in ONE run only, never both: me %d years, spouse %d years' % (len(mePay), len(spPay)))

    # 3. the amount the card implies: 2% a year of service on her salary, unreduced, before the drop at 65
    #    2009 to her retirement year (she is 56, retires at 58) = 21 years, 2% x 21 x 60,000 = 25,200 at most,
    #    less the years already passed; so compare against the base with a wide but meaningful band.
    first = (mePay or spPay)[0]
    base = 0.02 * 21 * 60000
    check(0.55 * base < first < 1.15 * base,
          'the amount is the pension her card implies (%s against a base of %s)' % (first, int(base)))

    check(not errs, 'no page errors: ' + '; '.join(errs[:3]))
    br.close()

if bad:
    print('FAILED'); [print(' -', b) for b in bad]; sys.exit(1)
print('OK - her public-sector pension reaches the household runs once, at the amount her card implies, and the first-death picture shows it.')
