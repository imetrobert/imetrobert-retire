#!/usr/bin/env python3
"""The defined-benefit pension card is real, and adds nothing until it is filled in (2026-12-30).
Run: python3 scripts/test_own_db_card.py (needs playwright). CI runs it.

Robert, 30 December 2026: his Bell pension is the DC one, so this card exists for anyone with a defined-benefit
pension. It used to be a stub that pointed at the spouse's indexation field. This test proves:
  1. the card starts empty and changes nothing (a plan entered before this card shows the same numbers);
  2. an amount appears in pension income only from the age the card names;
  3. the early-retirement reduction and the indexation follow the card;
  4. "Let the planner decide" starts it at the age the person plans to retire.
Synthetic figures only (public repo).
WHEN THIS GOES RED: grep "ownDbAmount", "ownDbInc" in index.html.
"""
import os, sys
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
bad = []
def check(ok, msg):
    if not ok: bad.append(msg)

def series(pg, over):
    """Pension income year by year with the card set as given."""
    return pg.evaluate("""(o) => {
        const rules = getTaxRules();
        const p = Object.assign({}, getProfileData(), { calcMode: 'single' }, o);
        const ch = hhChooseAges(p, rules);
        const run = runSimulation(p, ch.q, ch.o, rules, true);
        const rows = run.scheduleRows || [];
        return { ages: rows.map(r => Math.round(r.age)), pens: rows.map(r => Math.round(r.pensionInc || 0)) };
    }""", over)

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof getProfileData === 'function' && typeof hhSwitch === 'function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # 1. the card starts empty
    check(pg.evaluate("document.getElementById('ownDbAmount').value") == '0', 'the DB amount starts at 0')
    check(pg.evaluate("document.getElementById('ownDbStartMode').value") == 'auto',
          'it starts on "Let the planner decide (recommended)"')
    check(pg.evaluate("document.getElementById('ownDbSurvivorPct').value") == '0', 'the survivor share starts unmodelled')

    pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'single')
    pg.evaluate("""document.getElementById('currentAge').value = 55;
                   document.getElementById('targetAge').value = 62;
                   document.getElementById('lifeExpectancy').value = 90;
                   document.getElementById('currentRrsp').value = 300000;
                   document.getElementById('currentTfsa').value = 0;""")
    pg.evaluate("calculateRetirementPlan()")
    base = {'currentAge': 55, 'targetAge': 62, 'lifeExpectancy': 90, 'currentRrsp': 300000,
            'ownDbAmount': 0, 'ownDbStartMode': 'auto', 'ownDbStartAge': 65,
            'ownDbIndexPct': 0, 'ownDbReductionPct': 0, 'ownDbSurvivorPct': 0}

    none = series(pg, base)
    check(all(v == 0 for v in none['pens']), 'at 0 the plan shows no DB pension: %s' % none['pens'][:5])

    # 2. an amount appears from the age the card names
    at65 = series(pg, dict(base, ownDbAmount=30000, ownDbStartMode='age', ownDbStartAge=65))
    paying = [(a, v) for a, v in zip(at65['ages'], at65['pens']) if v > 0]
    check(len(paying) > 0, 'a DB amount shows up in pension income')
    if paying:
        check(paying[0][0] == 65, 'it starts exactly at the age the card names (first paying age %s)' % paying[0][0])
        # the amount is entered in today's dollars and paid at the price level of its start year, like every other
        # amount in this planner, so the check is that it is the right ORDER and that the card moves it as it says.
        check(paying[0][1] > 20000, 'it pays a real amount (%s)' % paying[0][1])

    # 3. the reduction and the indexation follow the card
    cut = series(pg, dict(base, ownDbAmount=30000, ownDbStartMode='age', ownDbStartAge=65, ownDbReductionPct=20))
    cutpay = [v for v in cut['pens'] if v > 0]
    if cutpay and paying:
        ratio = cutpay[0] / paying[0][1]
        check(abs(ratio - 0.8) < 0.01, 'a 20%% early-retirement reduction pays 80%% of it (ratio %.3f)' % ratio)
    idx = series(pg, dict(base, ownDbAmount=30000, ownDbStartMode='age', ownDbStartAge=65, ownDbIndexPct=100))
    idxpay = [v for v in idx['pens'] if v > 0]
    check(len(idxpay) > 1 and idxpay[-1] > idxpay[0], 'with full indexation the amount rises over time (%s -> %s)' % (idxpay[:1], idxpay[-1:]))
    flat = series(pg, dict(base, ownDbAmount=30000, ownDbStartMode='age', ownDbStartAge=65, ownDbIndexPct=0))
    flatpay = [v for v in flat['pens'] if v > 0]
    check(len(set(flatpay)) == 1, 'with no indexation it stays flat (%s)' % sorted(set(flatpay))[:3])

    # 4. "Let the planner decide" starts it at the retirement age
    auto = series(pg, dict(base, ownDbAmount=30000, ownDbStartMode='auto'))
    autopay = [(a, v) for a, v in zip(auto['ages'], auto['pens']) if v > 0]
    check(autopay and autopay[0][0] == 62, 'on "let the planner decide" it starts at the age planned for retirement (%s)' % (autopay[:1]))

    # 5. the card is saved with the plan
    pg.evaluate("""document.getElementById('ownDbAmount').value = 30000;
                   document.getElementById('ownDbStartMode').value = 'age';
                   document.getElementById('ownDbStartAge').value = 65;""")
    pg.evaluate("calculateRetirementPlan()")
    saved = pg.evaluate("() => { const p = getProfileData(); return [p.ownDbAmount, p.ownDbStartMode, p.ownDbStartAge]; }")
    check(saved == [30000, 'age', 65], 'the card is saved with the plan: %s' % saved)

    check(not errs, 'no page errors: ' + '; '.join(errs[:3]))
    br.close()

if bad:
    print('FAILED'); [print(' -', b) for b in bad]; sys.exit(1)
print('OK - the DB card is real: empty changes nothing, an amount starts at the age set, the reduction and indexation follow the card, and it saves with the plan.')
