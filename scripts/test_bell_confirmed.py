#!/usr/bin/env python3
"""The Bell answers from the December 30, 2026 phone call, in the planner (2026-12-30).

Only what the Bell pension representative actually said is marked as confirmed by Bell; everything else keeps its
assumption label. This test pins the wording in place and checks the one rule that could quietly break: the 50%
unlocking never happens while the money is still inside Bell.

Synthetic figures only (public repo). Run: python3 scripts/test_bell_confirmed.py
WHEN THIS GOES RED: grep "bellCallNote", "not available inside Bell", "Bell rules, by phone" in index.html.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
bad, notes = [], []


def chk(c, m):
    if not c:
        bad.append(m)


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked')")

    # --- The dated note in the Bell card, and only the confirmed statements in it ---
    note = pg.evaluate("(()=>{const e=document.getElementById('bellCallNote'); return e? e.textContent.replace(/\\s+/g,' ').trim() : '';})()")
    chk(note, 'the Bell card must carry the December 30, 2026 note')
    chk('December 30, 2026' in note, 'the note must be dated: %r' % note[:120])
    chk('verbal, not a written ruling' in note, 'the note must say it is verbal: %r' % note[:160])
    note_l = note.lower()
    for confirmed in ['nothing in the dc pension can move until you leave or retire',
                      'not available inside bell',
                      'locked-in vehicle or a life income fund',
                      'taken as cash',
                      'take lump sums',
                      'marital status form']:
        chk(confirmed in note_l, 'the confirmed rule is missing from the note: %r' % confirmed)
    for assumed in ['direct-to-rlif', 'fees', 'deadlines', 'age floor']:
        chk(assumed in note_l, 'the open item is missing from the note: %r' % assumed)
    chk('55' in note, 'the age-floor conflict must name 55')
    # The public federal rule is stated as law, not as this plan's confirmation, and the transfer date is dated.
    chk('OSFI' in note and 'transferred directly to a locked-in RRSP, a LIF or an RLIF' in note,
        'the public federal transfer rule must be stated in the Bell note: %r' % note[-300:])
    chk('January 14, 2027' in note, 'the Desjardins transfer date must be named')
    chk('statement of options is issued only when you leave or retire' in note,
        'the statement-of-options limit must be stated')
    # Four short headed sections, one line per point, so it reads on a phone.
    for head in ['Confirmed by Bell', 'Federal rule', 'Still unconfirmed', 'Next']:
        chk(head in note, 'the Bell note needs its headed section: %r' % head)
    items = pg.evaluate("document.querySelectorAll('#bellCallNote li').length")
    chk(items >= 10, 'the Bell note should be a list of short points, got %d items' % items)
    notes.append('note: %s' % note[:110])

    # --- The in-plan estimate is retired (v39, 2026-12-30): its box, switch, start age and note are off the Money page ---
    for gone in ('bellIllusBox', 'bellIllusMode', 'bellIllusAge', 'bellIllusNote'):
        chk(pg.evaluate("id=>!document.getElementById(id)", gone), 'the retired Bell estimate element must be gone: %s' % gone)
    chk(pg.evaluate("()=>document.body.textContent.indexOf('Planning estimate with Bell income assumptions')<0"),
        'the Money page must not offer a Bell income estimate')
    chk(pg.evaluate("()=>{const e=document.getElementById('bellDcBalance'); const r=e.closest('.asset-row'); return !!r && r.textContent.indexOf('Bell, by phone, December 30, 2026')>=0}"),
        'the Bell card must keep the December 30, 2026 phone-call note')

    # --- The provisional unlock says the unlock happens only after the money leaves Bell ---
    prov = pg.evaluate("(()=>{const t=document.body.textContent.replace(/\\s+/g,' '); const i=t.indexOf('Bell unlock scenario, on the planner'); return i<0?'':t.slice(i,i+600);})()")
    chk('only happen after the money leaves Bell' in prov, 'the provisional unlock must say the unlock comes after the money leaves Bell: %r' % prov[:240])
    chk('confirmed by bell' in prov.lower() and 'RLIF' in prov, 'the provisional unlock must say the route is confirmed in writing by Bell')

    # --- A plan with Bell money: the results panel carries the same dated rules row ---
    pg.evaluate("showStep(2)")
    pg.evaluate("""()=>{const p=Object.assign(getProfileData(),{id:'synthetic-bell',name:'Synthetic only',calcMode:'single',alreadyRetired:false,currentAge:60,targetAge:65,lifeExpectancy:85,spendAmount:3000,spendFrequency:'monthly',currentRrsp:200000,currentTfsa:50000,currentNonReg:0,ftqBalance:0,qppMonthlyAmt:0,oasMonthlyAmt:0,gisOn:'off',bellDcBalance:300000,contribBellDc:0,liraBalance:0,returnModel:'deterministic',rlifUnlockEnabled:false}); populateForm(p); calculateRetirementPlan();}""")
    pg.wait_for_timeout(1200)
    body = pg.evaluate("document.body.textContent.replace(/\\s+/g,' ')")
    chk('Bell rules, by phone (December 30, 2026)' in body, 'the results must show the dated Bell rules row')
    chk('50% unlock applies only after the money leaves Bell' in body, 'the results row must state the unlock order')
    chk('confirms the transfer route in writing' in body and 'Still open' in body, 'the results row must state that Bell confirms the route in writing and name what is still open')
    chk('January 14, 2027' in body, 'the results row must name the Desjardins transfer date')
    chk('Full list in the Bell card in Step 2' in body, 'the results row must point at the Bell card')

    # --- The rule itself: the pooled unlock never takes Bell money in place ---
    applied = pg.evaluate("""()=>{const p=Object.assign(getProfileData(),{id:'synthetic-bell-unlock',name:'Synthetic only',calcMode:'single',alreadyRetired:false,currentAge:60,targetAge:65,lifeExpectancy:85,spendAmount:3000,spendFrequency:'monthly',currentRrsp:100000,currentTfsa:30000,currentNonReg:0,ftqBalance:0,qppMonthlyAmt:0,oasMonthlyAmt:0,gisOn:'off',bellDcBalance:400000,contribBellDc:0,liraBalance:0,returnModel:'deterministic',rlifUnlockEnabled:true,rlifUnlockPct:50,rlifUnlockAge:55,rlifSrc:'bell',rlifDest:'pool'});
        populateForm(p); calculateRetirementPlan();
        const rows=(lastResultsArgs[0] && lastResultsArgs[0].scheduleRows) || [];
        const first=rows[0]||{};
        return {ulFromBell: Math.round(first.ulFromBell||0), ulBellBefore: Math.round(first.ulBellBefore||0), bellBal: Math.round(first.simBellBal||0), bellDraw: Math.round(first.bellDraw||0)};}""")
    chk(applied['ulFromBell'] == 0, 'the pooled unlock must never take Bell money in place (got %r)' % applied)
    chk(applied['bellDraw'] == 0, 'Bell pays nothing without a confirmed route (got %r)' % applied)
    notes.append('unlock test: %r' % applied)

    chk(not errs, 'no page errors: %s' % errs[:3])
    br.close()

for n in notes:
    print('NOTE:', n)
if bad:
    print('FAILED (%d):' % len(bad))
    for b in bad:
        print(' -', b)
    raise SystemExit(1)
print('all Bell-confirmed checks passed')
