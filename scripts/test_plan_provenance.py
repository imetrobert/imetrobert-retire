"""Every line of the year plan says what it rests on (plan-provenance-01).

The year card and the next-actions headline used to print one sentence per action with the reason inside it.
Now the action is the visible line and the reason sits behind a "why" tap, tagged with what the line rests on:
his entry, a rule we verified, the planner's own method, or an assumption. This test keeps that true.
"""
import io, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = io.open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
fails = []


def check(ok, label):
    print(('PASS  ' if ok else 'FAIL  ') + label)
    if not ok:
        fails.append(label)


# 1. the four tags exist and are the only ones used
m = re.search(r'const BASIS_LABEL = \{([^}]*)\};', HTML)
check(m is not None, 'the basis labels are declared')
if m:
    labels = re.findall(r"(\w+): '([^']+)'", m.group(1))
    check([k for k, _ in labels] == ['entry', 'rule', 'method', 'assumption'],
          'four bases, in order: entry, rule, method, assumption')
    check(all(v for _, v in labels), 'every base has a visible label')
    check(('method', 'Recommended strategy') in labels, 'the method tag is named "Recommended strategy"')

# 2. push() splits the reason off and tags every item, so no item can be untagged
check('function planBasis(' in HTML, 'planBasis() exists')
check('const meta = planBasis(g, what, why);' in HTML, 'every line is classified as it is pushed')
check("out.push({ g: g, t: what, why: why, basis: meta.basis, basisLabel: BASIS_LABEL[meta.basis], source: meta.source });" in HTML,
      'every item carries basis, label, source and why')
check("if (why) why = why.charAt(0).toUpperCase() + why.slice(1);" in HTML, 'a split reason still reads as a sentence')

# 3. an assumption can never be silent: the classifier tags it before any other rule
assum = HTML.find("/needs confirming|still to confirm|assum|we do not know/")
first_rule = HTML.find("if (g === 'gov') return /^(apply|request|file)")
check(assum > 0 and first_rule > assum, 'the assumption test runs before every other basis rule')

# 4. both renderers go through one line builder, so nothing can render untagged
check('function planLi(it)' in HTML, 'planLi() builds a plan line')
check('items.map(planLi).join' in HTML, 'the year card renders through planLi')
check('items.slice(0, 4).map(planLi).join' in HTML, 'the next-actions headline renders through planLi')
check("+ it.t + '</li>'" not in HTML, 'no renderer prints a bare sentence any more')

# 5. the reason is behind a tap: hidden by default, opened by the button
check("'<span class=\"yp-why\" hidden>' + (it.why ? it.why + ' ' : '')" in HTML,
      'the why block is closed until tapped')
check('function toggleWhy(btn)' in HTML, 'the tap handler exists')
check('.yp-why[hidden]{display:none}' in HTML, 'a closed why block is not shown')
check('.yp-basis.assumption{' in HTML, 'the assumption tag has its own colour')

# 6. the recommended tag carries optimization reasoning, and pure mechanics say so plainly
check('The planner recommends this order' in HTML, 'the recommended strategy explains the optimization')
check('Action resulting from the planner strategy' in HTML, 'a mechanics line says it results from the planner strategy')
check(HTML.count('Action resulting from the planner strategy') >= 3, 'every mechanics source carries that wording')

# 7. the line stays short: the visible action is the sentence before the first colon
check("const k = what.indexOf(': ');" in HTML, 'the what is the text before the reason')


# 7. Opening a new account type carries two reasons: why that account type, and why this year (2026-12-30).
#    Both must come from the trigger the engine fired on, so every open-account line is checked on a rendered plan.
chk_open = []
try:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        pg = br.new_page(viewport={'width': 390, 'height': 900})
        pg.route('**/*.js', lambda r: r.abort())
        pg.goto('file://' + os.path.join(ROOT, 'index.html'))
        pg.wait_for_function("typeof calculateRetirementPlan === 'function'", timeout=30000)
        pg.evaluate("document.documentElement.classList.remove('awr-locked')")
        pg.evaluate("showStep(1)"); pg.select_option('#calcMode', 'single')
        pg.evaluate("""() => { const set=(i,v)=>{const e=document.getElementById(i); if(e){e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}));}};
            const m=document.getElementById('optimizerMode'); if(m){m.value='manual'; m.dispatchEvent(new Event('change',{bubbles:true}));}
            set('currentAge',56); set('targetAge',60); set('lifeExpectancy',92);
            set('currentRrsp',300000); set('contribRrsp',0); set('spendAmount',4000);
            set('liraBalance',200000); set('lifOpenAge',60); set('qppMonthlyAmt',900); set('oasMonthlyAmt',700); }""")
        pg.evaluate("calculateRetirementPlan()"); pg.wait_for_timeout(1400)
        rows = pg.evaluate("""() => [...document.querySelectorAll('#yearCards .yp-plan .yp-ol > li')].map(li => {
            const w = li.querySelector('.yp-what'), y = li.querySelector('.yp-why');
            return {what: w ? w.textContent.trim() : '', why: y ? y.textContent.trim() : ''};
        })""")
        br.close()
    opens = [r for r in rows if re.match(r'^Open your (RRIF|LIF)', r['what']) or re.match(r'^Unlock .*unlocked RLIF', r['what'])]
    check(len(opens) > 0, 'the rendered plan has at least one open-account line (%d)' % len(opens))
    TYPE = ['keeps the money invested', 'locked-in RRSP itself cannot pay out', 'one-time federal right']
    REPLACE = ['replacing your RRSP (now closed)', 'replacing your locked-in RRSP (now closed)']
    FRESH = 'Nothing closes here'
    YEAR = ['this year', 'turn 71', 'age-71 deadline', 'year of that deposit', 'following year']
    for o in opens:
        why = o['why']
        check(any(t in why for t in TYPE), 'why that account type, on %r' % o['what'][:40])
        check(any(t in why for t in YEAR), 'why this year, on %r' % o['what'][:40])
        check(len(why) > 180, 'both reasons are stated in full on %r' % o['what'][:40])
        # a replacement says it in the headline; a fresh open says nothing closes, in the why
        says_replace = any(r in o['what'] for r in REPLACE)
        says_fresh = FRESH in why
        check(says_replace or says_fresh,
            'says whether an account closes or nothing closes, on %r' % (o['what'][:60] + ' / ' + why[:40]))
except ImportError:
    print('SKIP  the rendered open-account check needs playwright')

print()
if fails:
    print('%d FAILED' % len(fails))
    sys.exit(1)
print('all plan-provenance checks passed')
