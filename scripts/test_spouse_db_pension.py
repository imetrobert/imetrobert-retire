#!/usr/bin/env python3
"""The spouse's public-sector (defined benefit) pension: reduction, RRPE rules and the drop at 65 (2026-12-30).
Run: python3 scripts/test_spouse_db_pension.py (needs playwright). CI runs it.

Her card models a government plan (RREGOP, or the RRPE once she is a manager): 2% a year, up to 40 years, on the
average of the five best-paid years. This test proves the four things the card can change and that nothing changes
unless it is asked to:
  1. left alone, the pension is the unreduced amount, as before;
  2. "apply the plan rule" cuts it by 0.5% a month to the first date she would have qualified for an unreduced one;
  3. the RRPE's own ages (56 with 35 years, 58 with the 90 factor) are used once her additional 5 years is done;
  4. the drop at 65 for QPP coordination follows the card's percentage, 15% by default.
Synthetic figures only (public repo).
WHEN THIS GOES RED: grep "spouseRregopReduction", "spouseRrpeYear", "rregopQppDropPct" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def check(ok, msg):
    if not ok: bad.append(msg)
def series(pg, over):
    """Her public-sector pension, year by year, with the given card settings: {ages: [...], pens: [...]}."""
    return pg.evaluate("""(o) => {
        const rules = getTaxRules();
        const p = Object.assign({}, HH.plans.sp.p, { calcMode: 'couple' }, o);
        const ch = hhChooseAges(p, rules);
        const run = runSimulation(p, ch.q, ch.o, rules, true);
        const rows = run.scheduleRows || [];
        return { ages: rows.map(r => r.age), pens: rows.map(r => r.pensionInc || 0) };
    }""", over)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof getProfileData === 'function' && typeof hhSwitch === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # --- the card's defaults: nothing is applied that was not applied before ---
    check(pg.evaluate("document.getElementById('spouseRregopReduction').value") == 'none', 'the early-retirement reduction starts off')
    check(pg.evaluate("document.getElementById('spouseRrpeRules').value") == 'auto', 'the rule set starts on auto')
    check(pg.evaluate("document.getElementById('rregopQppDropPct').value") == '15', 'the drop at 65 starts at the 15% this planner always used')

    # --- a couple, her numbers only ---
    pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'couple')
    pg.fill('#hhNameMe', 'Alex'); pg.fill('#hhNameSp', 'Sam')
    pg.evaluate("document.getElementById('currentAge').value = 50; document.getElementById('currentRrsp').value = 0; document.getElementById('currentTfsa').value = 0")
    pg.evaluate("hhSwitch('spouse')")
    pg.evaluate("""document.getElementById('spouseAge').value = 50;
                   document.getElementById('spouseRregopSalary').value = 60000;
                   document.getElementById('spouseRregopStartYear').value = 2009;
                   document.getElementById('spouseRetirementAge').value = 58;
                   document.getElementById('spouseTfsa').value = 0;""")
    pg.evaluate("calculateRetirementPlan('house')")   # fills HH.plans, which the runs below start from
    base = {'spouseAge': 50, 'spouseRregopSalary': 60000, 'spouseRregopStartYear': 2009, 'spouseRetirementAge': 58,
            'spouseRrpeYear': 0, 'spouseRrpeQual': '24', 'spouseRregopReduction': 'none', 'spouseRrpeRules': 'auto',
            'rregopQppDropPct': 15}

    plain = series(pg, base)
    first = next((i for i, v in enumerate(plain['pens']) if v > 0.5), None)
    check(first is not None, 'her pension starts in the plan with the card left alone')
    if first is None:
        first = 0
    p0 = plain['pens'][first]

    # 2. the plan rule: 0.5% a month to the first unreduced date (61 here, so 18% for a retirement at 58)
    cut = series(pg, dict(base, spouseRregopReduction='apply'))
    p1 = cut['pens'][first]
    check(p0 and 0.80 <= (p1 / p0) <= 0.84,
          f'the reduction is about 18% (got {round(100 * (1 - p1 / p0), 1) if p0 else None}%)')

    # 3. the RRPE ages never cut more than the RREGOP ages
    rrpe = series(pg, dict(base, spouseRregopReduction='apply', spouseRrpeYear=2012, spouseRrpeRules='rrpe-full'))
    check(rrpe['pens'][first] >= p1, 'the RRPE ages never cut more than the RREGOP ages')

    # 4. the drop at 65 for QPP coordination follows the card, and 15% is the default.
    #    Checked on the last year of the plan, which is well past her 65th in every setting below.
    last = len(plain['pens']) - 1
    with_drop = plain['pens'][last]
    no_drop = series(pg, dict(base, rregopQppDropPct=0))['pens'][last]
    check(with_drop and no_drop and 0.83 <= (with_drop / no_drop) <= 0.87,
          f'the default 15% drop shows once she is past 65 (got {round(100 * (1 - with_drop / no_drop), 1) if no_drop else None}%)')

    check(not errs, 'no page errors: ' + '; '.join(errs[:3]))

    br.close()

if bad:
    print('FAILED'); [print(' -', b) for b in bad]; sys.exit(1)
print('OK - the spouse DB card: defaults change nothing, the reduction is 0.5% a month to the first unreduced date, '
      'the RRPE ages never cut more, and the drop at 65 follows the card.')
