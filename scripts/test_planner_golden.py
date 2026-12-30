#!/usr/bin/env python3
"""Golden numbers: two made-up plans, every year checked against a hand calculation built
from the official rules, not from the app's own output.

Plans (deliberately simple so the arithmetic is exact): single, already retired at 60, plan to 90,
no inflation, 0% return, RRIF recommendation off so the standard age-71 rule applies.
  A: spending $30,000/yr, RRSP $600,000, TFSA $100,000   (income below the Quebec reduction threshold)
  B: spending $55,000/yr, RRSP $900,000, TFSA $50,000    (income above it, so the age, retirement
                                                          and living-alone amounts are reduced)
QPP $1,000/mo and OAS $762.50/mo in both; the planner picks the start ages itself, so the test
reads the ages it chose and checks the official adjustment for those ages.

Where each expected figure comes from:
  - QPP gross: 12 x the monthly amount, -0.6% a month started before 65, +0.7% a month after.
  - OAS gross: 12 x the monthly amount, +0.6% a month deferred past 65, x1.10 from age 75.
  - Taxable income: taxable draws + QPP + OAS + the 2% non-registered yield - OAS clawback.
  - OAS clawback: 15% of net income above $95,323 (2026 threshold: 2025's official $93,454 + 2.0%).
  - RRIF factor: 1/(90-age) before 71 (Income Tax Regulations 7308, applied to the age at the
    start of the calendar year, which is the age the app records).
  - Income tax, 2026, exactly:
      federal brackets 58,523 / 117,045 / 181,440 / 258,482 at 14 / 20.5 / 26 / 29 / 33% (CRA T4127)
      federal BPA 16,452, age amount 9,208 reduced by 15% of income above 46,432 (CRA indexation
        table, 2026 column), pension income amount 2,000, all at 14%, then the 16.5% Quebec abatement
      Quebec brackets 54,345 / 108,680 / 132,245 at 14 / 19 / 24 / 25.75%, BPA 18,952 at 14%;
        amounts for age (3,986), retirement income (3,541, up to eligible pension income) and living
        alone (2,172) at 14%, reduced by 18.75% of income above 42,955
        (Revenu Quebec 2026 income tax parameters).
Run: python3 scripts/test_planner_golden.py
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')

FED = [(58523, .14), (117045, .205), (181440, .26), (258482, .29), (float('inf'), .33)]
QC = [(54345, .14), (108680, .19), (132245, .24), (float('inf'), .2575)]
FED_BPA, FED_RATE, ABATE = 16452, .14, 0.165
FED_AGE, FED_AGE_THRESHOLD, FED_AGE_RATE = 9208, 46432, 0.15
FED_PENSION_MAX = 2000
QC_BPA, QC_RATE = 18952, .14
QC_AGE, QC_RETIRE, QC_ALONE = 3986, 3541, 2172
QC_RED_THRESHOLD, QC_RED_RATE = 42955, 0.1875
OAS_THRESHOLD, OAS_CLAWBACK = 95323, 0.15
QPP_MONTHLY, OAS_MONTHLY = 1000.0, 762.50


def bracket_tax(t, table):
    tax, low = 0.0, 0.0
    for up, rate in table:
        if t > low:
            tax += (min(t, up) - low) * rate
        low = up
    return tax


def tax_2026(t, age, pension_eligible):
    """2026 federal + Quebec tax for a single person, hand-built from the published amounts."""
    age_amt = max(0.0, FED_AGE - FED_AGE_RATE * max(0.0, t - FED_AGE_THRESHOLD)) if age >= 65 else 0.0
    pen_amt = min(FED_PENSION_MAX, max(0.0, pension_eligible)) if age >= 65 else 0.0
    fed = max(0.0, bracket_tax(t, FED) - (FED_BPA + age_amt + pen_amt) * FED_RATE) * (1 - ABATE)

    qc_amts = 0.0
    if age >= 65:
        qc_amts += QC_AGE + min(QC_RETIRE, max(0.0, pension_eligible))
    qc_amts += QC_ALONE
    qc_credit = max(0.0, qc_amts - QC_RED_RATE * max(0.0, t - QC_RED_THRESHOLD)) * QC_RATE
    qc = max(0.0, bracket_tax(t, QC) - QC_BPA * QC_RATE - qc_credit)
    return fed + qc


bad, notes = [], []
def chk(ok, msg):
    if not ok:
        bad.append(msg)


def setv(pg, i, v):
    pg.evaluate("([i,v])=>{const e=document.getElementById(i); if(!e) throw new Error('missing '+i);"
                "e.value=v; e.dispatchEvent(new Event('input',{bubbles:true}));"
                "e.dispatchEvent(new Event('change',{bubbles:true}));}", [i, v])


def setsv(pg, i, v):
    pg.evaluate("([i,v])=>{const e=document.getElementById(i); if(!e) throw new Error('missing '+i);"
                "e.value=v; e.dispatchEvent(new Event('change',{bubbles:true}));}", [i, v])


def run_plan(pg, spend, rrsp, tfsa):
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")
    pg.evaluate("showStep(1)"); setsv(pg, 'calcMode', 'single')
    setv(pg, 'currentAge', '60'); setv(pg, 'targetAge', '60')
    pg.evaluate("const c=document.getElementById('alreadyRetired'); if(!c.checked) c.click();")
    pg.evaluate("showStep(2)")
    setsv(pg, 'spendFrequency', 'yearly'); setv(pg, 'spendAmount', str(spend))
    setsv(pg, 'inflationMode', 'none')
    setv(pg, 'currentRrsp', str(rrsp)); setv(pg, 'currentTfsa', str(tfsa))
    for b in ['liraBalance', 'bellDcBalance', 'ftqBalance', 'currentNonReg']:
        setv(pg, b, '0')
    pg.evaluate("const c=document.getElementById('rrifRecommend'); if(c && c.checked) c.click();")
    pg.evaluate("showStep(3)")
    setv(pg, 'qppMonthlyAmt', str(QPP_MONTHLY)); setv(pg, 'qppStartAge', '65')
    setv(pg, 'oasMonthlyAmt', str(OAS_MONTHLY)); setv(pg, 'oasStartAge', '65')
    setv(pg, 'returnPre', '0'); setv(pg, 'returnPost', '0'); setv(pg, 'lifeExpectancy', '90')
    pg.evaluate("calculateRetirementPlan()")
    return pg.evaluate("""()=>lastResultsArgs[0].scheduleRows.map(r=>({
        age:r.age, rrsp:r.rrspDraw, rrif:r.rrifDraw, rrifAge:r.rrifAgeUsed, rrifFactor:r.rrifFactor,
        qpp:r.qppInc, oas:r.oasIncGross, gis:r.gisInc||0, claw:r.clawback||0,
        nonRegYield:r.nonRegYieldIncome||0, simNonReg:r.simNonReg,
        taxable:r.splitBase, tax:r.taxPaid}))""")


def check_plan(rows, label):
    qpp_start = min([r['age'] for r in rows if r['qpp'] > 0.5] or [65])
    oas_start = min([r['age'] for r in rows if r['oas'] > 0.5] or [65])
    # -0.6% a month before 65, +0.7% a month after
    qpp_mult = 1 + (0.007 if qpp_start > 65 else 0.006) * 12 * (qpp_start - 65)
    oas_mult = 1 + 0.006 * 12 * (oas_start - 65)
    print('%s: planner chose QPP at %d (x%.3f) and OAS at %d (x%.3f)'
          % (label, qpp_start, qpp_mult, oas_start, oas_mult))
    prev_nonreg = 0.0
    for r in rows:
        a = r['age']
        qpp_exp = QPP_MONTHLY * 12 * qpp_mult if a >= qpp_start else 0.0
        chk(abs(r['qpp'] - qpp_exp) < 1.0,
            '%s age %d: QPP %.2f, expected %.2f' % (label, a, r['qpp'], qpp_exp))
        oas_exp = OAS_MONTHLY * 12 * oas_mult * (1.10 if a >= 75 else 1.0) if a >= oas_start else 0.0
        chk(abs(r['oas'] - oas_exp) < 1.0,
            '%s age %d: OAS %.2f, expected %.2f' % (label, a, r['oas'], oas_exp))
        chk(abs(r['nonRegYield'] - 0.02 * prev_nonreg) < 1.0,
            '%s age %d: non-registered yield %.2f, expected 2%% of %.2f'
            % (label, a, r['nonRegYield'], prev_nonreg))
        prev_nonreg = r['simNonReg']
        if r.get('rrifAge') is not None and r['rrifAge'] < 71:
            chk(abs(r['rrifFactor'] - 1.0 / (90 - r['rrifAge'])) < 1e-9,
                '%s age %d: RRIF factor %.5f, formula 1/(90-%d) = %.5f'
                % (label, a, r['rrifFactor'], r['rrifAge'], 1.0 / (90 - r['rrifAge'])))
        exp_claw = max(0.0, min(r['oas'], (r['taxable'] - OAS_THRESHOLD) * OAS_CLAWBACK))
        chk(abs(r['claw'] - exp_claw) < 1.0,
            '%s age %d: clawback %.2f, expected %.2f' % (label, a, r['claw'], exp_claw))
        exp_taxable = r['rrsp'] + r['qpp'] + r['oas'] - r['claw'] + r['nonRegYield']
        chk(abs(r['taxable'] - exp_taxable) < 1.0,
            '%s age %d: taxable %.2f, expected %.2f' % (label, a, r['taxable'], exp_taxable))
        pen_elig = r['rrif'] if a >= 65 else 0.0
        hand = tax_2026(r['taxable'], a, pen_elig)
        chk(abs(r['tax'] - hand) < 1.0,
            '%s age %d: tax %.2f, hand-calculated %.2f (taxable %.2f, pension-eligible %.2f)'
            % (label, a, r['tax'], hand, r['taxable'], pen_elig))
        if r['gis'] > 1.0:
            notes.append('%s age %d: GIS %.0f paid' % (label, a, r['gis']))


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    rows_a = run_plan(pg, 30000, 600000, 100000)
    rows_b = run_plan(pg, 55000, 900000, 50000)
    br.close()

chk(len(rows_a) >= 25 and len(rows_b) >= 25, 'a plan came back with too few year rows')
chk(not errs, 'page errors: %s' % errs[:2])
check_plan(rows_a, 'A')
check_plan(rows_b, 'B')
chk(any(r['taxable'] > QC_RED_THRESHOLD for r in rows_b if r['age'] >= 65),
    'plan B never goes above the Quebec reduction threshold, so that rule is untested')

for n in notes[:4]:
    print('note:', n)
for m in bad[:15]:
    print('FAIL', m)
print('%d year rows checked across two plans; %d problem(s)' % (len(rows_a) + len(rows_b), len(bad)))
if bad:
    raise SystemExit(1)
print('OK: golden numbers match the hand calculation from the official rules')
