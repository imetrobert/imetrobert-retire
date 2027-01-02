"""The results page opens as a list of sections (summary-collapsed-01).

A long plan used to open with every card expanded, which read as a wall. Every section the section menu offers now starts
closed, a heading opens on a tap, and a chip in the menu opens the section it jumps to, so the jump never lands on a
closed heading. This test keeps all three true.

Synthetic figures only (public repo). Run: python3 scripts/test_summary_collapsed.py
"""
import os, sys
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
    pg.evaluate("""() => { const set=(i,v)=>{const e=document.getElementById(i); if(e){e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}));}};
        set('currentAge',58); set('targetAge',60); set('lifeExpectancy',92);
        set('currentRrsp',780000); set('currentTfsa',60000); set('spendAmount',3200); }""")
    pg.evaluate("calculateRetirementPlan()"); pg.wait_for_timeout(1600)

    out = pg.evaluate("""() => {
        const secs = ['heroSummary','rrifRecCard','nextActions','yearCards','planByYear'];
        const state = secs.map(id => { const el = document.getElementById(id);
            if (!el || !el.children.length) return null;
            const card = el.classList.contains('cc-card') ? el : el.querySelector('.cc-card');
            return {id: id, folded: !!(card && card.classList.contains('cc-closed'))};
        }).filter(Boolean);
        const anyOpen = [...document.querySelectorAll('.question-step[data-step="4"] .cc-card')]
            .filter(c => !c.classList.contains('cc-closed')).length;
        return {sections: state, openCards: anyOpen};
    }""")
    # 2026-12-31, the owner's test: the year plan was folded shut and read as missing, so the plan sections now start open
    # (What to do in order, the year cards, the plan by year). Every reference section still starts folded, and that is
    # what this keeps true: exactly those three are open, nothing else.
    # tableView joins the plan sections (2027-01-02): the table is only shown when the owner asks for it, and it used
    # to open folded inside its card, so tapping "Detailed table" showed a heading instead of the table.
    PLAN = ('nextActions', 'yearCards', 'planByYear', 'tableView')
    for s in out['sections']:
        if s['id'] in PLAN:
            chk(not s['folded'], 'the plan section %s must start open so the year plan is on the summary' % s['id'])
        else:
            chk(s['folded'], 'section %s starts folded' % s['id'])
    openIds = pg.evaluate("()=>[...document.querySelectorAll('.question-step[data-step=\"4\"] .cc-card')].filter(c=>!c.classList.contains('cc-closed')).map(c=>c.id||c.tagName)")
    chk(all(x in PLAN for x in openIds), 'only the plan sections start open: %s' % (openIds,))
    chk('nextActions' in openIds and 'yearCards' in openIds, 'the year plan must be visible on the summary without a tap: %s' % (openIds,))

    chips = pg.evaluate("""() => {
        const res = [];
        [...document.querySelectorAll('#resultsNav .results-nav-chip')].forEach(ch => {
            const id = ch.getAttribute('onclick').match(/'([^']+)'/)[1];
            const el = document.getElementById(id);
            const card = el && (el.classList.contains('cc-card') ? el : el.querySelector('.cc-card'));
            if (!card) { res.push({id: id, card: false}); return; }
            if (!card.classList.contains('cc-closed')) card.querySelector(':scope > .cc-head').click();
            const before = card.classList.contains('cc-closed');
            ch.click();
            res.push({id: id, card: true, before: before, after: card.classList.contains('cc-closed')});
        });
        return res;
    }""")
    withcard = [c for c in chips if c['card']]
    chk(len(withcard) >= 4, 'most chips point at a section that can fold (%d)' % len(withcard))
    for c in withcard:
        chk(c['before'] and not c['after'], 'the %s chip opens its section' % c['id'])

    manual = pg.evaluate("""() => {
        const card = [...document.querySelectorAll('.question-step[data-step="4"] .cc-card')][0];
        const h = card.querySelector(':scope > .cc-head');
        if (!card.classList.contains('cc-closed')) h.click();
        const closed = card.classList.contains('cc-closed');
        h.click(); const open = !card.classList.contains('cc-closed');
        h.click(); const closedAgain = card.classList.contains('cc-closed');
        return {closed: closed, open: open, closedAgain: closedAgain,
                aria: h.getAttribute('aria-expanded'), role: h.getAttribute('role')};
    }""")
    chk(manual['closed'] and manual['open'] and manual['closedAgain'], 'a heading still opens and closes by hand: %r' % manual)
    chk(manual['role'] == 'button', 'the heading is a button for a screen reader')
    br.close()

if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' - ' + b)
    sys.exit(1)
print('all summary-collapse checks passed')
