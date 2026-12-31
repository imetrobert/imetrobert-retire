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

print()
if fails:
    print('%d FAILED' % len(fails))
    sys.exit(1)
print('all plan-provenance checks passed')
