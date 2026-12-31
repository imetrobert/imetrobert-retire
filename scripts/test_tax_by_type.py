#!/usr/bin/env python3
"""Tax by type of payment (2026-12-30).

The results now carry a "Where your income tax comes from" card: the plan's income tax split across the kinds of money
that brought it (QPP/CPP, OAS, pension, RRSP and RRIF, LIF/LIRA, FTQ, non-registered), in proportion to each one's taxable
income, with its share of the tax; the OAS payback is shown apart because it is a benefit recovery, not income tax.
This test checks the lines add up to the tax actually paid, that no line is charged a different rate than the plan's own
(a guard against attributing tax by an arbitrary order), that the shares add to 100%, that a tax-free account is never
listed, and that the OAS payback line appears only when the plan pays one.

Synthetic figures only (public repo). Run: python3 scripts/test_tax_by_type.py
WHEN THIS GOES RED: grep "taxByPaymentParts" and "taxByPaymentHtml" in index.html.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad, notes = [], []

KNOWN = {'QPP / CPP', 'OAS', 'Pension income', 'Other income', 'RRSP and RRIF withdrawals',
         'LIF / LIRA withdrawals', 'FTQ fund', 'Non-registered savings and other taxable income'}


def chk(c, m):
    if not c:
        bad.append(m)


def finite(txt):
    return not re.search(r'NaN|undefined|Infinity|\[object', txt)


def setv(pg, id_, v):
    pg.evaluate("([i,v])=>{const e=document.getElementById(i); if(!e) return; e.value=v; e.dispatchEvent(new Event('input',{bubbles:true})); e.dispatchEvent(new Event('change',{bubbles:true}));}", [id_, v])


def base(pg, age='60', target='65', life='90', spend='3000', rrsp='400000', tfsa='60000', nonreg='0'):
    pg.evaluate("showStep(2)")
    for i, v in [('currentAge', age), ('targetAge', target), ('lifeExpectancy', life), ('spendAmount', spend),
                 ('currentRrsp', rrsp), ('currentTfsa', tfsa), ('currentNonReg', nonreg)]:
        setv(pg, i, v)
    pg.evaluate("calculateRetirementPlan()")
    pg.wait_for_timeout(250)
    pg.evaluate("document.querySelectorAll('.cc-closed > .cc-head').forEach(h => h.click())")


READ = """()=>{
  const [run,p,taxRules]=lastResultsArgs;
  const rows=scaleRowsForDisplay(run.scheduleRows, !!p.showRealDollars);
  const rs=rows.filter(r=>r.age<=(p.lifeExpectancy||95));
  const taxPaid=rs.reduce((s,r)=>s+(r.taxPaid||0),0);
  const claw=rs.reduce((s,r)=>s+(r.clawback||0),0);
  let sumParts=0, sumAmt=0, labels=[], bands={};
  rs.forEach(r=>taxByPaymentParts(r,taxRules).forEach(o=>{
      sumParts+=o.tax; sumAmt+=o.amount; labels.push(o.label);
      const b=bands[o.label]=bands[o.label]||{min:9,max:-9};
      const rt=o.amount>0?o.tax/o.amount:0;
      b.min=Math.min(b.min,rt); b.max=Math.max(b.max,rt);
  }));
  const el=document.getElementById('taxByPayment');
  const trs=el?[...el.querySelectorAll('tbody tr')]:[];
  return {present:!!el, text: el?el.innerText.replace(/\\s+/g,' '):'',
          table: trs.map(tr=>[...tr.querySelectorAll('td')].map(td=>td.innerText.replace(/\\s+/g,' ').trim())),
          taxPaid, claw, sumParts, sumAmt, labels:[...new Set(labels)], bands, years:rs.length};
}"""


def num(s):
    d = re.sub(r'[^0-9]', '', s or '')
    return int(d) if d else 0


def check(pg, tag):
    r = pg.evaluate(READ)
    chk(r['present'], '%s: the results must carry the tax-by-type card' % tag)
    if not r['present']:
        return r
    chk(finite(r['text']), '%s: no NaN/undefined in the card' % tag)
    chk(r['years'] > 0, '%s: the card needs plan years' % tag)
    # 1. the parts add up to the tax actually paid, within a dollar a year
    chk(abs(r['sumParts'] - r['taxPaid']) <= max(2.0, 1.0 * r['years']),
        '%s: the lines must add up to the tax paid (parts %.2f vs paid %.2f)' % (tag, r['sumParts'], r['taxPaid']))
    # 2. the table shows that total, and the shares add to 100
    tot = [row for row in r['table'] if row and row[0].lower().startswith('all income tax')]
    chk(len(tot) == 1, '%s: exactly one total line, got %r' % (tag, tot))
    if tot:
        chk(abs(num(tot[0][2]) - r['taxPaid']) <= max(3.0, 1.0 * r['years']),
            '%s: the total line must show the tax paid (%r vs %.2f)' % (tag, tot[0][2], r['taxPaid']))
    shares = [num(row[3]) for row in r['table'] if len(row) == 4 and row[3].endswith('%') and not row[0].lower().startswith('all income tax')]
    chk(shares, '%s: every line carries a share' % tag)
    if shares:
        chk(abs(sum(shares) - 100) <= 3, '%s: the shares must add to 100, got %d' % (tag, sum(shares)))
    # every line is charged the plan's own rate, year by year: tax = that year's taxable income x that year's rate,
    # so a line's aggregate rate must sit inside the rates its own years used (never a rate from an arbitrary order)
    body = [row for row in r['table'] if len(row) == 4 and row[1].startswith('$') and not row[0].lower().startswith('all income tax')]
    chk(body, '%s: the table must carry lines with money on them' % tag)
    for row in body:
        amt, tax = num(row[1]), num(row[2])
        band = r['bands'].get(row[0])
        chk(band is not None, '%s: %r must be a kind the split knows' % (tag, row[0]))
        if amt > 0 and band:
            rate = tax / amt
            chk(rate <= 0.60, '%s: no line may be charged more than a real top rate, %r is %.1f%%' % (tag, row[0], rate * 100))
            chk(band['min'] - 0.002 <= rate <= band['max'] + 0.002,
                '%s: %r must carry the rates its own years used (%.3f outside %.3f-%.3f)' % (tag, row[0], rate, band['min'], band['max']))
    # 3. tax-free money is never a line (the note may mention it, the table may not list it)
    chk(not any('TFSA' in row[0] for row in r['table']), '%s: a TFSA brings no tax, so it must not be a line' % tag)
    # 4. only known kinds of payment, no empty labels
    chk(set(r['labels']) <= KNOWN, '%s: unexpected payment types %r' % (tag, sorted(set(r['labels']) - KNOWN)))
    chk(all(row[0] for row in r['table']), '%s: no blank line labels' % tag)
    # 5. the OAS payback line appears exactly when the plan pays one, and never inside the tax total
    has_claw = any(row and row[0].lower().startswith('oas paid back') for row in r['table'])
    chk(has_claw == (r['claw'] > 0.5), '%s: the OAS payback line must follow the plan (claw %.2f, shown %r)' % (tag, r['claw'], has_claw))
    if has_claw:
        row = [row for row in r['table'] if row[0].lower().startswith('oas paid back')][0]
        chk(abs(num(row[2]) - r['claw']) <= max(3.0, 1.0 * r['years']),
            '%s: the payback line must show the clawback (%r vs %.2f)' % (tag, row[2], r['claw']))
    chk('TFSA' in r['text'], '%s: the card must say why a tax-free account is missing' % tag)
    notes.append('%s: %d lines, tax %s vs paid %s, claw %s' % (tag, len(r['table']), round(r['sumParts']), round(r['taxPaid']), round(r['claw'])))
    return r


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # --- 1. A plain registered-savings plan: the tax comes from the RRSP/RRIF and the government pensions ---
    base(pg)
    r1 = check(pg, 'registered plan')
    if r1['present']:
        chk(any(row[0] == 'RRSP and RRIF withdrawals' for row in r1['table']),
            'a plan drawing RRSP/RRIF money must name that line: %r' % [row[0] for row in r1['table']])
        chk(any(row[0] in ('QPP / CPP', 'OAS') for row in r1['table']),
            'the government pensions must appear once they start: %r' % [row[0] for row in r1['table']])

    # --- 2. Money in a non-registered account: its own line, and the total still matches ---
    base(pg, nonreg='300000', rrsp='200000', spend='4000')
    r2 = check(pg, 'non-registered')
    if r2['present']:
        chk(any(row[0].startswith('Non-registered') for row in r2['table']),
            'a plan spending non-registered money must name that line: %r' % [row[0] for row in r2['table']])

    # --- 3. A big plan that pays the OAS payback: the payback line shows, outside the income-tax total ---
    base(pg, rrsp='3000000', tfsa='20000', spend='9000', life='95')
    r3 = check(pg, 'large plan')
    if r3['present']:
        chk(r3['claw'] > 0.5, 'this plan is built to pay the OAS payback, so it must show one (got %.2f)' % r3['claw'])

    chk(not errs, 'no page errors: %r' % errs[:3])
    br.close()

for n in notes:
    print('note:', n)
if bad:
    print('\nFAIL')
    for m in bad:
        print(' -', m)
    raise SystemExit(1)
print('\nOK - the tax-by-type card adds up to the tax paid, names each kind of payment, keeps tax-free money out, and shows the OAS payback apart.')
