"""The moves card's rows name one account each (ledger-names-01).

The row keys inside the moves card still read "Unlocked RRSP / RRIF" and "LIRA / LIF (other)". A slash reads as
either-or and the row holds one thing: the unlocked RLIF pool, and the other locked-in money. The keys are looked up by
name in several places, so this test pins both the literals and the rendered rows.

Synthetic figures only (public repo). Run: python3 scripts/test_ledger_names.py
"""
import os, re, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
HTML = open(os.path.join(HERE, '..', 'index.html'), encoding='utf-8').read()
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad = []


def chk(c, m):
    if not c:
        bad.append(m)


for old in ["'Unlocked RRSP / RRIF'", "'LIRA / LIF (other)'", "'New unlocked RRSP / RRIF'", "'From LIRA / LIF (other)'",
            'New unlocked RRSP / RRIF', 'From LIRA / LIF (other)', '>LIRA / LIF (other)<']:
    chk(old not in HTML, 'the old row key is gone: %r' % old)
for new in ["'Unlocked RLIF'", "'Locked-in (other)'", 'New unlocked RLIF', 'From locked-in (other)']:
    chk(new in HTML, 'the new row key is present: %r' % new)

with sync_playwright() as pw:
    br = pw.chromium.launch()
    pg = br.new_page(viewport={'width': 390, 'height': 900})
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE)
    pg.wait_for_function("typeof calculateRetirementPlan === 'function'", timeout=30000)
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'single')
    pg.evaluate("""() => { const set=(i,v)=>{const e=document.getElementById(i); if(e){e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}));}};
        const m=document.getElementById('optimizerMode'); if(m){m.value='manual'; m.dispatchEvent(new Event('change',{bubbles:true}));}
        set('currentAge',56); set('targetAge',60); set('lifeExpectancy',92);
        set('currentRrsp',300000); set('contribRrsp',0); set('spendAmount',4000);
        set('liraBalance',200000); set('lifOpenAge',60); set('qppMonthlyAmt',900); set('oasMonthlyAmt',700); }""")
    pg.evaluate("calculateRetirementPlan()"); pg.wait_for_timeout(1400)
    out = pg.evaluate("""() => {
        const rows = [...document.querySelectorAll('#yearCards .yp-do .yp-row, #yearCards .yp-do .yp-ah')]
            .map(e => e.textContent.replace(/\\s+/g, ' ').trim());
        return {rows: rows.slice(0, 14), hasLocked: rows.some(t => /Locked-in/.test(t)),
                slashed: rows.filter(t => /(RRSP|RRIF|LIRA|LIF|RLIF)\\s*\\/\\s*(RRSP|RRIF|LIRA|LIF|RLIF)/.test(t))};
    }""")
    br.close()

chk(out['hasLocked'], 'the moves card still renders its locked-in row after the rename: %r' % out['rows'][:8])
chk(not out['slashed'], 'no moves-card row puts a slash between two account names: %r' % out['slashed'][:3])

if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' - ' + b)
    sys.exit(1)
print('all ledger-name checks passed')
