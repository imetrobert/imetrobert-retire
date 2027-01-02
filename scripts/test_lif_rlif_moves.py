#!/usr/bin/env python3
"""The results page after the LIF/RLIF card came out (2027-01-02).

The "Your LIF and RLIF moves, in order" card is gone: after the Bell wording pass of 2027-01-02 the year plan lines
say themselves what they rest on, so the card only repeated the same moves with the same tags. What replaces it is one
line under "What to do each year" saying what the plan tags mean.

This file used to test that card's lines. It now guards the removal and the thing the card's own tests could not see:
the Detailed table toggle. The table lives inside one of the foldable result cards, and it used to open folded, so
tapping "Detailed table" hid the year cards and showed only a 29-pixel heading. The test taps the segment the way the
owner does and insists the table body is really on screen.

Synthetic figures only (public repo). Run: python3 scripts/test_lif_rlif_moves.py
WHEN THIS GOES RED: grep "lifRlifCard", "planTagLegend", "PLAN_SECTION_IDS" and "setScheduleView" in index.html.
"""
import os, json
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad, notes = [], []



def chk(c, m):
    if not c:
        bad.append(m)


PLAN = """()=>{const p=Object.assign(getProfileData(),{id:'synthetic-lif',name:'Synthetic only',calcMode:'single',
  alreadyRetired:false,currentAge:55,targetAge:60,lifeExpectancy:85,spendAmount:3000,spendFrequency:'monthly',
  currentRrsp:200000,currentTfsa:50000,currentNonReg:0,ftqBalance:0,qppMonthlyAmt:0,oasMonthlyAmt:0,gisOn:'off',
  bellDcBalance:633602,contribBellDc:0,liraBalance:120000,returnModel:'deterministic',rlifUnlockEnabled:true,
  rlifUnlockPct:50,rlifUnlockAge:55,rlifSrc:'bell',rlifDest:'pool'});
  populateForm(p); calculateRetirementPlan(); return true;}"""

with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 390, 'height': 844}, is_mobile=True, has_touch=True)
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof calculateRetirementPlan==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate(PLAN); pg.wait_for_timeout(1200)
    pg.evaluate("showStep(4)"); pg.wait_for_timeout(700)

    # 1. the card is gone, and so is its menu chip
    chk(pg.evaluate("()=>!document.getElementById('lifRlifCard')"), 'the LIF and RLIF moves card must be gone')
    chk(pg.evaluate("()=>document.body.textContent.indexOf('Your LIF and RLIF moves, in order')<0"),
        'no trace of the card heading may be left in the page')
    chk(pg.evaluate("()=>{const n=document.getElementById('resultsNav'); return !n || n.textContent.indexOf('LIF and RLIF moves')<0;}"),
        'the results menu must not offer a chip for the removed card')
    chk(pg.evaluate("()=>typeof lifRlifRender==='undefined' && typeof lifRlifMovesHtml==='undefined'"),
        'the card\'s code must be gone, not just hidden')

    # 2. one line says what the plan tags mean, and names all four
    leg = pg.evaluate("()=>{const e=document.getElementById('planTagLegend'); return e? e.textContent.replace(/\\s+/g,' ').trim():'';}")
    chk(leg, 'the year plan must carry a one-line legend for its tags')
    for label in ('Your entry', 'Rule, verified', 'Recommended strategy', 'Assumption'):
        chk(label in leg, 'the legend must name the tag %r: %r' % (label, leg[:200]))
    chk(len(leg) < 320, 'the legend must stay one line, not a paragraph: %d characters' % len(leg))

    # 3. Detailed table: tapping it puts the table on screen, not just a card heading
    before = pg.evaluate("""()=>{const t=document.getElementById('tableView'); return {hidden:t.hasAttribute('hidden'), h:Math.round(t.getBoundingClientRect().height)};}""")
    chk(before['hidden'], 'the table starts hidden: %s' % before)
    pg.evaluate("document.getElementById('segTable').scrollIntoView({block:'center'})"); pg.wait_for_timeout(300)
    pg.tap('#segTable'); pg.wait_for_timeout(700)
    after = pg.evaluate("""()=>{const t=document.getElementById('tableView'), o=document.getElementById('scheduleOutput'),
        c=document.getElementById('yearCards'), b=document.getElementById('segTable');
      return {hidden:t.hasAttribute('hidden'), cardsHidden:c.hasAttribute('hidden'), active:b.classList.contains('active'),
              closed:t.classList.contains('cc-closed'), outDisp:o?getComputedStyle(o).display:null,
              h:Math.round(t.getBoundingClientRect().height), outH:o?Math.round(o.getBoundingClientRect().height):0,
              rows:t.querySelectorAll('tr').length};}""")
    notes.append('table after tap: %s' % json.dumps(after))
    chk(not after['hidden'], 'tapping Detailed table must show the table: %s' % after)
    chk(after['cardsHidden'], 'tapping Detailed table must hide the year cards: %s' % after)
    chk(after['active'], 'the Detailed table pill must take the highlight: %s' % after)
    chk(not after['closed'], 'the table card must open when the table is asked for: %s' % after)
    chk(after['outDisp'] != 'none', 'the table body must not stay folded away: %s' % after)
    chk(after['rows'] > 5 and after['outH'] > 300,
        'the table must be really on screen, not a heading: %d rows, %dpx tall' % (after['rows'], after['outH']))

    # 4. and back
    pg.tap('#segCards'); pg.wait_for_timeout(600)
    back = pg.evaluate("""()=>{const t=document.getElementById('tableView'), c=document.getElementById('yearCards'),
        a=document.getElementById('segCards');
      return {hidden:t.hasAttribute('hidden'), cardsHidden:c.hasAttribute('hidden'), active:a.classList.contains('active')};}""")
    chk(back['hidden'] and not back['cardsHidden'] and back['active'], 'Year plan must come back: %s' % back)

    chk(not errs, 'no page errors: %s' % errs[:3])
    br.close()

for n in notes:
    print('NOTE:', n)
if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' -', b)
    raise SystemExit(1)
print('OK: the LIF/RLIF card is gone, its tag legend is one line, and Detailed table really shows the table')
