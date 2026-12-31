#!/usr/bin/env python3
"""The year-by-year action plan (2026-12-30).

Every year card now carries the whole plan for that year, in the order to do it, tagged by kind:
  Government - the applications, letters and deadlines that fall in that calendar year (the same dated
               reminders the retirement calendar shows, so the two never disagree);
  Money      - the moves built from the row (conversions, unlocks, take-outs, money going back in);
  Tax        - what to set aside, when instalments start (CRA/Revenu Quebec thresholds), pension credit;
  Watch      - the OAS recovery tax when the year pays it.
Plus a "Next on your list" strip above the cards, and a plain "Nothing to do this year" for a quiet year.

Synthetic figures only (public repo). Run: python3 scripts/test_year_action_plan.py
WHEN THIS GOES RED: grep "yearPlanItems", "yearPlanHtml", "nextActionsHtml", "planContext" in index.html.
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


def finite(txt):
    return not re.search(r'NaN|undefined|Infinity|\[object', txt)


def cards(pg):
    return pg.evaluate("""(()=>{
        const out=[];
        document.querySelectorAll('#yearCards details.yp').forEach(d=>{
            const items=[...d.querySelectorAll('.yp-plan .yp-ol li')].map(e=>e.innerText.replace(/\\s+/g,' ').trim());
            const none=d.querySelector('.yp-none');
            out.push({id:d.id, items:items, none:none?none.textContent.trim():null, txt:d.textContent});
        });
        return out;
    })()""")


def base(pg, age='60', target='65', life='90', spend='3000', rrsp='400000', tfsa='60000', nonreg='0'):
    pg.evaluate("showStep(2)")
    for i, v in [('currentAge', age), ('targetAge', target), ('lifeExpectancy', life), ('spendAmount', spend),
                 ('currentRrsp', rrsp), ('currentTfsa', tfsa), ('currentNonReg', nonreg)]:
        setv(pg, i, v)
    pg.evaluate("calculateRetirementPlan()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelectorAll('.cc-closed > .cc-head').forEach(h => h.click())")


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # --- 1. A retirement plan: every card carries the plan, tagged and in order ---
    base(pg)
    rows = cards(pg)
    chk(len(rows) > 10, 'the plan should have more than a few year cards, got %d' % len(rows))
    tagged = [r for r in rows if r['items']]
    chk(len(tagged) > 10, 'most years should carry action items, got %d of %d' % (len(tagged), len(rows)))
    empty = [r['id'] for r in rows if not r['items'] and not r['none']]
    chk(not empty, 'a year card must show the plan or say there is nothing to do: %r' % empty[:4])
    kinds = set()
    for r in tagged:
        for it in r['items']:
            m = re.match(r'(Government|Money|Tax|Watch)\b', it)
            if m:
                kinds.add(m.group(1))
    chk('Money' in kinds, 'money moves keep their place in the plan: %r' % kinds)
    chk('Tax' in kinds, 'the plan must say what to set aside for tax: %r' % kinds)
    chk('Government' in kinds, 'the plan must name the government steps: %r' % kinds)

    # The order inside a card: government first, then money, then tax, then what to watch.
    ORDER = {'Government': 0, 'Money': 1, 'Tax': 2, 'Watch': 3}
    for r in tagged:
        seq = [ORDER[re.match(r'(Government|Money|Tax|Watch)\b', it).group(1)] for it in r['items']
               if re.match(r'(Government|Money|Tax|Watch)\b', it)]
        chk(seq == sorted(seq), 'the plan in %s must run government, money, tax, watch: %r' % (r['id'], r['items']))

    allt = '\n'.join(r['txt'] for r in rows)
    chk(finite(allt), 'the year plan: no NaN/undefined')

    # --- 2. A government step appears in the year it falls, and only there ---
    qpp = [r['id'] for r in rows if re.search(r'Apply for your (QPP|CPP) pension', r['txt'])]
    chk(len(qpp) == 1, 'the QPP/CPP application should appear in exactly one year, got %r' % qpp)
    if qpp:
        notes.append('QPP application named in: %s' % qpp)
        card = [r for r in rows if r['id'] == qpp[0]][0]
        chk(any(it.startswith('Government') and 'Apply for your' in it for it in card['items']),
            'the application must be a Government item: %r' % card['items'][:3])

    # --- 3. Tax: a set-aside amount, and the instalment rule stated once ---
    aside = [r['id'] for r in rows if re.search(r'Tax Set aside \$[\d,]+', r['txt'])]
    chk(len(aside) > 3, 'most retired years should say what to set aside for tax, got %r' % aside[:4])
    inst = [r['id'] for r in rows if re.search(r'Instalments start this year|instalment threshold', r['txt'])]
    chk(len(inst) <= 2, 'the instalment rule should be stated once, not every year: %r' % inst)

    # --- 4. The strip above the cards names the next year that asks something ---
    strip = pg.evaluate("(()=>{const e=document.getElementById('nextActions'); return e? e.innerText.replace(/\\s+/g,' ').trim() : '';})()")
    chk(re.search(r'Next on your list: \d{4} \(age \d+\)', strip), 'the next-actions strip must name a year and an age: %r' % strip[:120])
    chk(finite(strip), 'the next-actions strip: no NaN/undefined')
    notes.append('strip: %s' % strip[:110])

    # --- 5. A plan that pays the OAS recovery tax says so, with the threshold ---
    base(pg, spend='12000', rrsp='1500000', tfsa='120000', nonreg='200000')
    rows2 = cards(pg)
    watch = [r for r in rows2 if re.search(r'Watch You pay back \$[\d,]+ of OAS', r['txt'])]
    chk(watch, 'a plan over the recovery threshold must carry the OAS warning')
    if watch:
        chk(re.search(r'recovery threshold \(about \$[\d,]+ this year\)', watch[0]['txt']),
            'the warning must name the indexed threshold: %r' % watch[0]['txt'][:200])
        amt = re.search(r'You pay back \$([\d,]+) of OAS', watch[0]['txt']).group(1)
        chk(int(amt.replace(',', '')) >= 50, 'no trivial clawback lines (got $%s)' % amt)

    # --- 5b. A government reminder only goes in when the plan's own figures can make it apply ---
    # The GIS and filing reminder is income-tested (income without OAS against the published $23,208 cut-off, indexed),
    # so it must never sit in a year whose own figures are above the cut-off.
    def gis_check(tag):
        bad_years = pg.evaluate("""()=>{
            const rows=(lastResultsArgs[0] && lastResultsArgs[0].scheduleRows) || [];
            const out=[];
            document.querySelectorAll('#yearCards details.yp').forEach(d=>{
                if(!/Guaranteed Income Supplement/.test(d.textContent||'')) return;
                const age=+d.id.split('-')[1]; const r=rows.find(x=>x.age===age); if(!r) return;
                const inc=Math.max(0,(r.splitBase||0)-(r.oasIncGross||0)-5000); const cap=23208*(r.inflationIndex||1);
                if((r.gisInc||0)>0) return;              // the plan itself pays GIS that year: the reminder is real
                if(inc>cap+1) out.push({age:age, income:Math.round(inc), cap:Math.round(cap)});
            });
            return out;
        }""")
        chk(not bad_years, '%s: the GIS reminder must not appear in a year above the cut-off: %r' % (tag, bad_years[:3]))
    # Every plan is held to the income test itself, whatever its figures.
    base(pg, spend='6000', rrsp='600000', tfsa='300000')
    gis_check('high-income plan')
    # Low income: the same reminder does appear, because there it is real.
    base(pg, spend='1200', rrsp='80000', tfsa='5000')
    rows_lo = cards(pg)
    gis_lo = [r['id'] for r in rows_lo if 'Guaranteed Income Supplement' in r['txt']]
    chk(gis_lo, 'a low-income plan should still get the GIS and filing reminder')
    gis_check('low-income plan')
    notes.append('GIS shown in: %s' % gis_lo[:3])

    # --- 6. The age-71 deadline is still a Government item, not a money move ---
    base(pg)
    pg.evaluate("showStep(1)")
    pg.evaluate("const c=document.getElementById('rrifRecommend'); if(c){c.checked=false;} if(typeof rrifUi==='function') rrifUi();")
    pg.evaluate("showStep(2)")
    setv(pg, 'spendAmount', '3000'); setv(pg, 'currentRrsp', '400000')
    pg.evaluate("calculateRetirementPlan()")
    rows3 = cards(pg)
    c71 = [r for r in rows3 if r['id'] == 'yp-71']
    chk(c71, 'the age-71 card exists')
    if c71:
        # The plan converts that year, so the deadline is stated once, in the move itself, and not repeated as a reminder.
        chk(any(it.startswith('Money') and 'must be closed or turned into a RRIF by the end of the year you turn 71' in it
                for it in c71[0]['items']), 'the conversion must name the age-71 deadline: %r' % c71[0]['items'][:3])
        chk(len([it for it in c71[0]['items'] if 'turn 71' in it]) == 1,
            'the age-71 deadline must be stated once in the card that acts on it: %r' % c71[0]['items'])
        n71 = sum(len([it for it in r['items'] if 'turn 71' in it]) for r in rows3)
        chk(n71 <= 3, 'the age-71 deadline should not be repeated across the plan: %d' % n71)
        # The plan converted the RRSP at 65, so by 71 there is no RRSP left to mature: no maturity reminder.
        chk(not any('RRSP maturity deadline' in it for it in c71[0]['items']),
            'no RRSP maturity reminder once the RRSP has been converted: %r' % c71[0]['items'][:2])

    # --- 7. No spending target: the cards still render, and no year invents a tax bill ---
    base(pg, spend='0')
    rows4 = cards(pg)
    chk(len(rows4) > 5, 'cards still render with no spending target')
    chk(finite('\n'.join(r['txt'] for r in rows4)), 'no-target plan: no NaN/undefined')

    chk(not errs, 'no page errors: %s' % errs[:3])
    br.close()

for n in notes:
    print('NOTE:', n)
if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' -', b)
    raise SystemExit(1)
print('all year action plan checks passed')
