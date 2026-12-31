"""A LIF you already hold is declared in the LIF card (lif-held-in-lif-card-01).

The balance, the year it opened and the yearly cap override used to sit inside the Bell DC card, while the LIF card's
own note told the user they were in the LIF card. This test keeps them where the note says they are, and keeps a saved
plan that carries a held LIF reopening with the LIF card ticked.

Synthetic figures only (public repo). Run: python3 scripts/test_lif_card.py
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
    pg.evaluate("showStep(2)"); pg.wait_for_timeout(400)
    out = pg.evaluate("""() => {
        const row = el => { const r = el && el.closest('.asset-row'); return r ? (r.id || r.getAttribute('data-bal') || r.className) : null; };
        const bal = document.getElementById('lifHeldBal'), yr = document.getElementById('lifHeldYear'), cap = document.getElementById('lifMaxPct');
        const card = document.getElementById('lifCard');
        const note = card ? card.textContent : '';
        // a saved plan that carries a held LIF must reopen with the LIF card ticked
        const cb = document.getElementById('pickLif');
        cb.checked = false; card.style.display = 'none';
        const ticked = (typeof lifCardFromHeld === 'function') ? lifCardFromHeld({ lifHeldBal: 50000 }) : null;
        const afterBal = { checked: cb.checked, visible: card.style.display !== 'none' };
        cb.checked = false; card.style.display = 'none';
        const none = (typeof lifCardFromHeld === 'function') ? lifCardFromHeld({}) : null;
        const afterNone = { checked: cb.checked, visible: card.style.display !== 'none' };
        return {
            balRow: row(bal), yrRow: row(yr), capRow: row(cap),
            inBell: !!(bal && bal.closest('[data-bal="bellDcBalance"]')),
            inLif: !!(bal && bal.closest('#lifCard')),
            note: note.replace(/\\s+/g, ' ').slice(0, 400),
            ticked: ticked, afterBal: afterBal, none: none, afterNone: afterNone
        };
    }""")
    br.close()

chk(out['inLif'], 'the held-LIF balance sits inside the LIF card (found in %r)' % out['balRow'])
chk(not out['inBell'], 'the held-LIF balance is no longer inside the Bell DC card')
chk(out['yrRow'] == out['balRow'], 'the opening year sits with the balance (%r vs %r)' % (out['yrRow'], out['balRow']))
chk(out['capRow'] == out['balRow'], 'the yearly cap sits with them (%r vs %r)' % (out['capRow'], out['balRow']))
HTML = open(os.path.join(os.path.dirname(HERE), 'index.html'), encoding='utf-8').read()
chk('is entered right below' in HTML, 'the LIF card note points at the fields it now contains')
chk('is entered in this card too: its balance and the year it opened are further down' not in HTML,
    'the old note that promised fields the card did not hold is gone')
chk(out['ticked'] is True, 'a saved held LIF ticks the LIF card on load')
chk(out['afterBal']['checked'] and out['afterBal']['visible'], 'the LIF card is ticked and shown: %r' % out['afterBal'])
chk(out['none'] is False, 'a plan with no held LIF leaves the LIF card alone')
chk(not out['afterNone']['checked'] and not out['afterNone']['visible'], 'nothing is ticked or shown: %r' % out['afterNone'])

if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' - ' + b)
    sys.exit(1)
print('all lif-card checks passed')
