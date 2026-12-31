"""The plan as one timeline (plan-by-year-01).

A "Plan by year" section lists every year of the plan in order, with the same actions, the same order and the same
"why" tap the year cards use, one block per calendar year, one plain line for a year that asks nothing, and the last
year marked as the end of the plan. This test keeps the two views from ever disagreeing.

Synthetic figures only (public repo). Run: python3 scripts/test_plan_by_year.py
"""
import os, re, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad = []


def chk(c, m):
    if not c:
        bad.append(m)


with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={'width': 390, 'height': 900})
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE)
    pg.wait_for_function("typeof calculateRetirementPlan === 'function'", timeout=30000)
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'single')
    pg.evaluate("""document.getElementById('currentAge').value = 58;
                   document.getElementById('targetAge').value = 60;
                   document.getElementById('lifeExpectancy').value = 92;
                   document.getElementById('currentRrsp').value = 780000;
                   document.getElementById('currentTfsa').value = 60000;
                   document.getElementById('spendAmount').value = 3200;""")
    pg.evaluate("calculateRetirementPlan()"); pg.wait_for_timeout(1500)
    out = pg.evaluate("""() => {
        const sec = document.getElementById('planByYear');
        if (!sec) return {missing: true};
        const blocks = [...sec.querySelectorAll('.pby-year')];
        const cards = [...document.querySelectorAll('#yearCards details.yp')];
        const items = el => [...el.querySelectorAll('.yp-ol > li')].map(li => (li.querySelector('.yp-what') || li).textContent.trim());
        const cardByAge = {}, blockByAge = {};
        cards.forEach(c => { cardByAge[(c.id || '').replace('yp-', '')] = items(c); });
        blocks.forEach(b => {
            const age = (b.querySelector('.pby-head span').textContent || '').replace('age', '').trim();
            blockByAge[age] = items(b);
        });
        let mismatch = [];
        Object.keys(blockByAge).forEach(a => {
            if (JSON.stringify(blockByAge[a]) !== JSON.stringify(cardByAge[a] || null)) mismatch.push(a);
        });
        const lines = [...sec.querySelectorAll('.pby-ol > li')];
        return {
            visible: sec.offsetParent !== null,
            blocks: blocks.length, cards: cards.length, mismatch: mismatch,
            years: blocks.map(b => (b.querySelector('.pby-head b') || {}).textContent),
            lines: lines.length,
            untagged: lines.filter(li => !li.querySelector('.yp-basis')).length,
            noWhy: lines.filter(li => !li.querySelector('.yp-why-btn')).length,
            quietBlocks: blocks.filter(b => b.querySelector('.pby-quiet')).length,
            quietText: (sec.querySelector('.pby-quiet') || {}).textContent || null,
            lastNote: (sec.querySelector('.pby-last .pby-note') || {}).textContent || null,
            chips: [...document.querySelectorAll('#resultsNav .results-nav-chip')].map(c => c.textContent.trim())
        };
    }""")
    br.close()

chk(not out.get('missing'), 'the Plan by year section exists')
if not out.get('missing'):
    chk(out['visible'], 'the section is on the page')
    chk('Plan by year' in out['chips'], 'it has its own chip in the section menu: %r' % out['chips'])
    chk(out['blocks'] == out['cards'], 'one block per year card: %d blocks, %d cards' % (out['blocks'], out['cards']))
    chk(not out['mismatch'], 'the two views agree year by year (mismatched ages: %r)' % out['mismatch'][:5])
    chk(out['years'] == sorted(out['years']), 'the years run in order: %r' % out['years'][:4])
    chk(out['lines'] > 0, 'the timeline lists lines')
    chk(out['untagged'] == 0, 'every timeline line carries its tag (%d untagged)' % out['untagged'])
    chk(out['noWhy'] == 0, 'every timeline line has its why tap (%d missing)' % out['noWhy'])
    chk(out['lastNote'] is not None, 'the last year is marked as the end of the plan')
    chk(out['quietText'] is None or 'Nothing to do this year' in out['quietText'],
        'a quiet year says so in one line')

HTML = open(os.path.join(os.path.dirname(HERE), 'index.html'), encoding='utf-8').read()
chk("function planByYearHtml(rows, p, ctx)" in HTML, 'the renderer exists')
chk("items.filter(i => i.g === 'gov' || i.g === 'money')" in HTML,
    'a quiet year is one with no government step and no money move')
chk("'<p class=\"pby-quiet\">Nothing to do this year.</p>'" in HTML, 'the quiet line is the approved wording')
chk('yearPlanItems(r, p, ctx)' in HTML.split('function planByYearHtml')[1].split('function yearCardsHtml')[0],
    'the timeline reads the same yearPlanItems() the cards read')

if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' - ' + b)
    sys.exit(1)
print('all plan-by-year checks passed')
