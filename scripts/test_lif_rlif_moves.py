#!/usr/bin/env python3
"""LIF and RLIF moves, in order (2026-12-30).

The results now carry "Your LIF and RLIF moves, in order": the locked-in money steps in the order they have to happen,
each tagged with what it rests on - Confirmed by Bell (December 30, 2026 phone call), Federal rule (public, OSFI), or
Assumed - with the plan's own dollars when the route is modelled and a plain "no unlock modelled" when it is not.

Checked here: the card appears only when there is locked-in money, every line carries one of the three labels, the public
figures match OSFI's own wording (55 or older in the calendar year, within 60 days of the first deposit, up to 50% measured
on the withdrawal date, cash only after it lands in an RRSP/RRIF, spouse's Form 2 consent, the 2026 small-balance figure of
$37,300), the 55 age floor is shown as an assumption, Quebec locked-in money is never given the federal steps, and a modelled
unlock quotes the run's own amount and age.

Synthetic figures only (public repo). Run: python3 scripts/test_lif_rlif_moves.py
WHEN THIS GOES RED: grep "lifRlifMovesHtml" and "lifRlifTag" in index.html.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad, notes = [], []
LABELS = ('Confirmed by Bell', 'Federal rule (public)', 'Assumed')


def chk(c, m):
    if not c:
        bad.append(m)


def finite(t):
    return not re.search(r'NaN|undefined|Infinity|\[object', t)


def setup(pg, bell='0', lira='0', juris='federal', prov=False, dest='rrif:new'):
    pg.evaluate("showStep(2)")
    for i, v in [('currentAge', '58'), ('targetAge', '60'), ('lifeExpectancy', '90'), ('spendAmount', '5000'),
                 ('currentRrsp', '500000'), ('currentTfsa', '100000'), ('bellDcBalance', bell), ('liraBalance', lira)]:
        pg.evaluate("([i,v])=>{const e=document.getElementById(i); if(!e) return; e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));}", [i, v])
    pg.evaluate("([j])=>{const e=document.getElementById('liraJurisdiction'); if(e){e.value=j; e.dispatchEvent(new Event('change',{bubbles:true}));}}", [juris])
    pg.evaluate("""([on,d])=>{const c=document.getElementById('rlifUnlockEnabled'); if(c){c.checked=on; c.dispatchEvent(new Event('change',{bubbles:true}));}
        const p2=document.getElementById('bellProvOptIn'); if(p2){p2.checked=on; p2.dispatchEvent(new Event('change',{bubbles:true}));}
        const s=document.getElementById('bellProvDest'); if(s && d){s.value=d; s.dispatchEvent(new Event('change',{bubbles:true}));}}""", [prov, dest])
    pg.evaluate("calculateRetirementPlan()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelectorAll('.cc-closed > .cc-head').forEach(h => h.click())")
    pg.wait_for_timeout(700)
    return pg.evaluate("""()=>{
        const el=document.getElementById('lifRlifCard');
        const items=el?[...el.querySelectorAll('li')].map(li=>li.innerText.replace(/\\s+/g,' ').trim()):[];
        const run=(typeof lastFinalRun!=='undefined'&&lastFinalRun)?lastFinalRun:null;
        return {present:!!el && el.innerHTML.trim()!=='', items:items, text: el?el.innerText.replace(/\\s+/g,' '):'',
                amount: run?(run.rlifTransferAmount||0):0, age: run?run.rlifTransferAge:null,
                provAmt: (typeof lastBellRuns!=='undefined' && lastBellRuns && lastBellRuns.prov) ? (lastBellRuns.prov.rlifTransferAmount||0) : 0,
                provAge: (typeof lastBellRuns!=='undefined' && lastBellRuns && lastBellRuns.prov) ? lastBellRuns.prov.rlifTransferAge : null};}""")


def label_of(txt):
    for l in LABELS:
        if txt.startswith(l):
            return l
    return None


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 1000, 'height': 1200}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # --- 1. A Bell DC pension: the ordered moves, every line labelled ---
    r = setup(pg, bell='300000')
    chk(r['present'], 'a Bell DC balance must produce the LIF/RLIF moves card')
    chk(len(r['items']) >= 10, 'the card must list the moves, got %d lines' % len(r['items']))
    chk(finite(r['text']), 'no NaN/undefined in the card')
    for it in r['items']:
        chk(label_of(it) in LABELS, 'every line must carry one of the three labels: %r' % it[:70])
    kinds = {label_of(it) for it in r['items']}
    chk(kinds == set(LABELS), 'all three labels must be used somewhere, got %r' % kinds)
    txt = r['text']
    # the public figures, in OSFI's own terms
    chk('55 or older' in txt, 'the 55-and-over condition must be stated')
    chk('60 days' in txt, 'the 60-day window must be stated')
    chk('50%' in txt, 'the 50% cap must be stated')
    chk('withdrawal date' in txt, 'the 50% must be measured on the withdrawal date (OSFI FAQ)')
    chk('Form 2' in txt, 'the spouse consent form for the unlocking must be named')
    chk('Form 3.1' in txt, 'the spouse consent form for the transfer itself must be named (OSFI Pension Members\' Guide)')
    chk('$37,300' in txt and '$74,600' in txt, 'the 2026 small-balance option must carry its own figures')
    chk('cannot be taken in cash straight out of the RLIF' in txt, 'the card must say the unlock is a transfer, not cash')
    # Bell-confirmed lines
    chk(any(i.startswith('Confirmed by Bell') and 'nothing moves out of the Bell pension' in i for i in r['items']),
        'the Bell call confirmed that nothing moves while still working')
    chk(any(i.startswith('Confirmed by Bell') and 'life income fund' in i for i in r['items']),
        'the Bell call confirmed the locked-in money can stay or go to a locked-in vehicle or LIF')
    # the age floor is an assumption, not a fact
    floor = [i for i in r['items'] if 'age floor stands at 55' in i]
    chk(floor and floor[0].startswith('Assumed'), 'the 55 age floor must be shown as an assumption: %r' % floor[:1])
    chk(pg.evaluate("()=>document.documentElement.innerHTML.indexOf('The planner still decides when the money moves')>=0"), 'with a Bell balance the card must state that the planner decides when the money moves')
    chk(pg.evaluate("()=>document.documentElement.innerHTML.indexOf('sets the route in writing')>=0"), 'with a Bell balance the card must say Bell\'s 2025 DC document sets the route in writing')
    notes.append('Bell only: %d lines, %d Bell-confirmed, %d public, %d assumed' % (
        len(r['items']), sum(i.startswith('Confirmed by Bell') for i in r['items']),
        sum(i.startswith('Federal rule (public)') for i in r['items']), sum(i.startswith('Assumed') for i in r['items'])))

    # --- 2. No locked-in money at all: no card ---
    r2 = setup(pg)
    chk(not r2['present'], 'no locked-in money must mean no card')

    # --- 3. Quebec locked-in money: never given the federal steps ---
    r3 = setup(pg, lira='250000', juris='quebec')
    chk(r3['present'], 'Quebec locked-in money still deserves a word, not silence')
    chk('Quebec' in r3['text'], 'the Quebec card must say the money is Quebec-regulated')
    chk('does not apply' in r3['text'], 'the Quebec card must say the federal route does not apply')
    chk('60 days' not in r3['text'], 'the federal 60-day step must not appear for Quebec money')

    # --- 4. A modelled unlock: the card quotes the run's own amount and age ---
    r4 = setup(pg, bell='300000', prov=True)
    amt = r4['amount'] or r4['provAmt']
    age = r4['age'] or r4['provAge']
    chk(r4['present'], 'a modelled unlock keeps the card')
    if amt > 0 and age:
        plan = r4['text'][r4['text'].find('This plan:'):]
        chk('${:,}'.format(int(round(amt))) in plan, 'the plan line must quote the unlocked amount (%s)' % amt)
        chk('age %s' % age in plan, 'the plan line must quote the age (%s)' % age)
        chk('provisional' in plan.lower() or 'forecast' in plan.lower(), 'the plan line must say which run the numbers come from')
        notes.append('modelled unlock: %s at age %s' % (int(round(amt)), age))
    else:
        chk(False, 'the provisional scenario should model an unlock to test the plan line (got %r at %r)' % (r4['amount'], r4['age']))

    chk(not errs, 'no page errors: %r' % errs[:3])
    br.close()

for n in notes:
    print('note:', n)
if bad:
    print('\nFAIL')
    for m in bad:
        print(' -', m)
    raise SystemExit(1)
print('\nOK - the LIF/RLIF card lists the moves in order, labels every line, matches OSFI\'s wording, keeps the 55 floor an assumption, and quotes the plan\'s own numbers.')
