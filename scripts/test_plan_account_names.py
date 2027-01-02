"""Every plan line names one account (plan-account-names-01).

A plan line that says "your unlocked RRSP / RRIF" or "your LIF / LIRA" reads as either-or, and a slash between two
account names tells the reader nothing about which account the money actually moves from. The engine always knows the
account, so the line names it. This test keeps a slash out of every plan line and pins the two names that replaced it.

Synthetic figures only (public repo). Run: python3 scripts/test_plan_account_names.py
"""
import os, re, sys
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad = []

ACCT = r'(?:RRSP|RRIF|LIRA|LIF|RLIF|TFSA|REER|CELI|FHSA|DPSP|VRSP|PRPP|CRCD)'
SLASH = re.compile(ACCT + r'\s*/\s*' + ACCT, re.I)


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
        const m=document.getElementById('optimizerMode'); if(m){m.value='manual'; m.dispatchEvent(new Event('change',{bubbles:true}));}
        set('currentAge',56); set('targetAge',60); set('lifeExpectancy',92);
        set('currentRrsp',300000); set('contribRrsp',0); set('spendAmount',4000);
        set('liraBalance',200000); set('lifOpenAge',60); set('qppMonthlyAmt',900); set('oasMonthlyAmt',700); }""")
    pg.evaluate("calculateRetirementPlan()"); pg.wait_for_timeout(1400)
    out = pg.evaluate("""() => {
        const lines = [
            ...document.querySelectorAll('#yearCards .yp-plan .yp-ol > li .yp-what'),
            ...document.querySelectorAll('#nextActions li .yp-what'),
            ...document.querySelectorAll('#planByYear .pby-ol > li .yp-what')
        ].map(e => e.textContent.trim());
        // the moves card is read as instructions too: its sentences must name one account
        const moves = [...document.querySelectorAll('#yearCards .yp-unlock, #yearCards .yp-ulsub, #yearCards .yp-ul')]
            .map(e => e.textContent.replace(/\s+/g, ' ').trim()).filter(t => /RRSP|RRIF|LIF|LIRA|RLIF/.test(t));
        return {lines: lines, moves: moves, sample: lines.filter(l => /LIF|RLIF|LIRA/.test(l)).slice(0, 8)};
    }""")
    br.close()

chk(len(out['lines']) > 0, 'the plan rendered lines to check (%d)' % len(out['lines']))
offenders = [l for l in out['lines'] if SLASH.search(l)]
chk(not offenders, 'no plan line puts a slash between two account names (%r)' % offenders[:4])
moves_off = [m for m in out['moves'] if SLASH.search(m)]
chk(not moves_off, 'no moves-card sentence puts a slash between two account names (%r)' % moves_off[:3])
named = [l for l in out['lines'] if 'your LIF.' in l or 'your unlocked RLIF' in l]
chk(bool(named), 'a take-out line names the one account: %r' % out['sample'][:4])

HTML = open(os.path.join(os.path.dirname(HERE), 'index.html'), encoding='utf-8').read()
chk("['rlifUnlockedDraw', 'your unlocked RLIF']" in HTML, 'the unlocked pool is named the unlocked RLIF')
chk("['liraDraw', 'your LIF']" in HTML, 'the locked-in draw is named the LIF')
chk('from the RLIF to ' in HTML and 'one-time unlock of up to 50%' in HTML, 'the unlock line names both ends of the move, account to account')
chk('60 days of the first deposit' in HTML and 'never to cash' in HTML, 'the unlock line carries the 60-day window and where the money may go')
vague = [l for l in out['lines'] if 'locked-in money' in l.lower() and not any(t in l for t in ('RLIF', 'LIRA', 'RRSP', 'RRIF'))]
chk(not vague, 'no plan line says "locked-in money" without naming the accounts it moves between: %r' % vague[:3])

if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' - ' + b)
    sys.exit(1)
print('all plan-account-name checks passed')
