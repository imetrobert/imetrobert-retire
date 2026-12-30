#!/usr/bin/env python3
"""Per-year action list, the no-spending-target wording, and the indexed-bracket note (2026-12-30).

Covers the three items from the Dec 30 planner audit:
 1. every year card opens with a plain "This year, in order" list of the moves the plan makes;
 2. a plan with no everyday spending target gives no verdict instead of "You are on track";
 3. the results say, in the results themselves, that tax uses indexed brackets and credits.

Synthetic figures only (public repo).

Run: python3 scripts/test_year_actions.py   (needs: pip install playwright)
WHEN THIS GOES RED: grep "yearActionList", "noTarget", "bracketIndexNote" in index.html.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad, notes = [], []


def chk(c, m):
    if not c:
        bad.append(m)


def setv(pg, id_, v):
    pg.evaluate("([i,v])=>{const e=document.getElementById(i); if(!e) return; e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));}", [id_, v])


def hero(pg):
    return pg.inner_text('#heroSummary')


def finite(txt):
    return not re.search(r'NaN|undefined|Infinity|\[object', txt)


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # --- 2. No everyday spending target: no verdict ---
    pg.evaluate("showStep(2)")
    pg.evaluate("document.getElementById('currentAge').value=60; document.getElementById('targetAge').value=65")
    setv(pg, 'spendAmount', '0')
    setv(pg, 'currentRrsp', '300000'); setv(pg, 'currentTfsa', '50000')
    pg.evaluate("calculateRetirementPlan()")
    t0 = hero(pg)
    chk(finite(t0), 'zero spending: no NaN/undefined in the summary')
    chk('on track' not in t0.lower(), 'zero spending must not read "You are on track": %r' % t0[:160])
    chk('spending target' in t0.lower(), 'zero spending must say there is no spending target: %r' % t0[:160])

    # --- 3. Indexed-bracket note lives in the results ---
    note = pg.evaluate("(()=>{const e=document.getElementById('bracketIndexNote'); return e? e.innerText : '';})()")
    chk('indexed brackets' in note.lower(), 'the results must state that tax uses indexed brackets: %r' % note[:160])

    # --- 1. A real plan: every year card opens with an ordered action list ---
    pg.evaluate("showStep(3)")
    setv(pg, 'lifeExpectancy', '90')
    pg.evaluate("showStep(2)")
    setv(pg, 'spendAmount', '3000')
    setv(pg, 'currentRrsp', '400000')
    pg.evaluate("calculateRetirementPlan()")
    cards = pg.evaluate("document.getElementById('yearCards') ? document.getElementById('yearCards').innerText : ''")
    chk('This year, in order' in cards, 'the year cards must show the per-year action list')
    chk(finite(cards), 'action lists: no NaN/undefined')
    lists = pg.evaluate("Array.from(document.querySelectorAll('#yearCards .yp-do ol')).length")
    chk(lists > 5, 'more than a few years should carry an action list, got %r' % lists)

    # The RRSP-to-RRIF move must be named in the year the plan makes it, and only there.
    conv = pg.evaluate("""(()=>{
        const out=[];
        document.querySelectorAll('#yearCards details.yp').forEach(d=>{
            const t=d.innerText||'';
            if(/from your RRSP into your RRIF/.test(t)) out.push(d.id);
        });
        return out;
    })()""")
    chk(len(conv) >= 1, 'the RRSP to RRIF move must appear in an action list')
    notes.append('RRSP to RRIF named in: %s' % conv)

    # Take-outs are named per account, with a number, never a blank.
    take = pg.evaluate("""(()=>{
        const d=document.querySelector('#yearCards details.yp');
        if(!d) return '';
        return d.innerText;
    })()""")
    chk(re.search(r'Take \$[\d,]+ out of', take) or re.search(r'Take \$[\d,]+ from', take),
        'an action line should name the account and the amount: %r' % take[:200])

    # --- The RRIF-opening line must never claim a deadline that has not arrived ---
    conv_card = pg.evaluate("""(()=>{
        const d=Array.from(document.querySelectorAll('#yearCards details.yp')).find(x=>/from your RRSP into your RRIF/.test(x.innerText||''));
        return d ? {id:d.id, txt:d.innerText} : null;
    })()""")
    chk(conv_card is not None, 'a conversion year card exists')
    if conv_card:
        age = int(conv_card['id'].split('-')[-1])
        txt = conv_card['txt']
        if age < 71:
            chk('early conversion' in txt, 'a conversion before 71 must be called an early conversion, not a deadline (age %d): %r' % (age, txt[:200]))
            chk('must be closed or turned into a RRIF' not in txt, 'no deadline language before age 71 (age %d)' % age)
        else:
            chk('by the end of the year you turn 71' in txt, 'at 71 the deadline must be named (age %d): %r' % (age, txt[:200]))

    # --- Forced default: with the recommendation off the RRSP becomes a RRIF at 71, and the line must say so ---
    pg.evaluate("showStep(1)")
    pg.evaluate("const c=document.getElementById('rrifRecommend'); if(c){c.checked=false;} if(typeof rrifUi==='function') rrifUi();")
    pg.evaluate("showStep(2)")
    setv(pg, 'spendAmount', '3000'); setv(pg, 'currentRrsp', '400000')
    pg.evaluate("calculateRetirementPlan()")
    forced = pg.evaluate("""(()=>{
        const d=Array.from(document.querySelectorAll('#yearCards details.yp')).find(x=>/from your RRSP into your RRIF/.test(x.innerText||''));
        return d ? {id:d.id, txt:d.innerText} : null;
    })()""")
    chk(forced is not None, 'with the recommendation off the RRSP still converts at the legal deadline')
    if forced:
        chk(forced['id'].endswith('-71'), 'with the recommendation off the conversion happens at 71, got %r' % forced['id'])
        chk('by the end of the year you turn 71' in forced['txt'], 'the forced conversion names the age-71 deadline: %r' % forced['txt'][:200])

    chk(not errs, 'no page errors: %s' % errs[:3])
    br.close()

for n in notes:
    print('NOTE:', n)
if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' -', b)
    raise SystemExit(1)
print('all year-action checks passed')
