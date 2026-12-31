#!/usr/bin/env python3
"""Her public-sector pension: the survivor share, and the first-death household picture (2026-12-30).
Run: python3 scripts/test_spouse_survivor.py (needs playwright). CI runs it.

Robert, 30 December 2026: "Bell dc is my only one. No survivor benefits except the balance rolling over to Lauren",
and the planner should show the survivor payment from HER plan when she dies first. This test proves five things:
  1. the card starts at "not modelled", so no plan changes until the share is set;
  2. at 0, her pension STOPS at her death and nothing replaces it (the household does not keep paying it);
  3. at 50, the survivor's own pension becomes half of what she was receiving, not the full amount plus a share;
  4. the first-death table gains the workplace-pension row and the note explains it;
  5. the share is saved with the plan.
Synthetic figures only (public repo).
WHEN THIS GOES RED: grep "spouseRregopSurvivorPct", "pensionSurv", "spousePensionEnded" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def check(ok, msg):
    if not ok: bad.append(msg)

def picture(pg, pct):
    """Set the survivor share, roll the household, and read the first-death picture in today's dollars."""
    pg.evaluate("(v) => { const e = document.getElementById('spouseRregopSurvivorPct'); e.value = String(v); }", pct)
    pg.evaluate("hhCalculate('house')")
    return pg.evaluate("""() => {
        const inf = HH.rollInfo; if (!inf) return { none: true };
        return { none: false, dead: inf.dead, year: inf.year, age: inf.age, pensionSurv: inf.pensionSurv || 0,
                 beforePens: (inf.before || {}).pens || 0, afterPens: (inf.after || {}).pens || 0,
                 beforeGov: (inf.before || {}).gov || 0, afterGov: (inf.after || {}).gov || 0,
                 table: (document.getElementById('hhBody') || document.body).innerHTML };
    }""")

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof getProfileData === 'function' && typeof hhSwitch === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # 1. the card starts where the planner always was: nothing modelled
    check(pg.evaluate("document.getElementById('spouseRregopSurvivorPct').value") == '0',
          'the survivor share starts at "not modelled", so no existing plan changes')

    # A couple: her pension is on HIS form (that is where a household models the spouse's plan), her own life
    # expectancy is shorter, so she is the first death.
    pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'couple')
    pg.fill('#hhNameMe', 'Alex'); pg.fill('#hhNameSp', 'Sam')
    pg.evaluate("""document.getElementById('currentAge').value = 50;
                   document.getElementById('currentRrsp').value = 0;
                   document.getElementById('currentTfsa').value = 0;
                   document.getElementById('lifeExpectancy').value = 92;""")
    pg.evaluate("""document.getElementById('spouseAge').value = 56;
                   document.getElementById('spouseRregopSalary').value = 60000;
                   document.getElementById('spouseRregopStartYear').value = 2009;
                   document.getElementById('spouseRetirementAge').value = 58;
                   document.getElementById('spouseTfsa').value = 0;""")
    pg.evaluate("hhSwitch('spouse')")
    pg.evaluate("document.getElementById('lifeExpectancy').value = 82;")
    pg.evaluate("hhSwitch('me')")

    zero = picture(pg, 0)
    check(not zero.get('none'), 'the household rollover ran, so the first-death picture exists')
    if not zero.get('none'):
        check(zero['dead'] == 'sp', 'she is the first death in this setup: %s' % zero['dead'])
        check(zero['beforePens'] > 1000, 'as a couple the household receives her pension: %s' % zero['beforePens'])
        check(abs(zero['afterPens']) < 1, 'at 0 her pension stops at her death and nothing replaces it: %s' % zero['afterPens'])
        check(abs(zero['pensionSurv']) < 1, 'no survivor share is modelled at 0: %s' % zero['pensionSurv'])
        check('No workplace pension passes to the survivor' in zero['table'],
              'the picture says plainly that only savings roll over when no share is set')

    half = picture(pg, 50)
    if not half.get('none'):
        check(half['pensionSurv'] > 0, 'at a 50 pct share, a survivor share is modelled: %s' % half['pensionSurv'])
        check(half['beforePens'] > 0, 'she was receiving a pension before her death: %s' % half['beforePens'])
        if half['beforePens'] > 0:
            ratio = half['afterPens'] / half['beforePens']
            check(abs(ratio - 0.5) < 0.02, 'after her death he receives half of it, not all of it plus a share (ratio %.3f)' % ratio)
        check('Workplace pension (with survivor share)' in half['table'], 'the table carries the survivor row')
        check('survivor share' in half['table'], 'the note explains the survivor share')
        check(half['afterPens'] > zero['afterPens'], 'setting the share changes the picture, and only then')

    # 5. the share is saved with the plan
    pg.evaluate("calculateRetirementPlan('house')")
    got = pg.evaluate("getProfileData().spouseRregopSurvivorPct")
    check(got == 50, 'the share is saved with the plan: %s' % got)

    check(not errs, 'no page errors: ' + '; '.join(errs[:3]))
    br.close()

if bad:
    print('FAILED'); [print(' -', b) for b in bad]; sys.exit(1)
print('OK - her pension stops at her death, the survivor share replaces it at the share set, and nothing is paid on top.')
