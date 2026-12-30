#!/usr/bin/env python3
"""Which accounts do you have today (2026-12-30).

Step 2 now opens with one checklist. Only the account types ticked keep a section, and each section holds its own balance
today and its yearly contribution, so there is one place per account instead of a balance table plus six separate cards.
Unticking a type counts as "not applicable" (the same empty state as before, saved as 0), the number typed there is put back
when it is ticked again, the choice is saved with the plan, and a collapsed section still shows its balance and contribution.

Synthetic figures only (public repo). Run: python3 scripts/test_account_picker.py
WHEN THIS GOES RED: grep "acctPick", "acctPickToggle", "accountsOwned" in index.html.
"""
import os, re
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
PAGE = 'file://' + os.path.join(os.path.dirname(HERE), 'index.html')
PAIRS = [('pickRrsp', 'currentRrsp', 'contribRrsp'), ('pickTfsa', 'currentTfsa', 'contribTfsa'),
         ('pickLira', 'liraBalance', 'contribLira'), ('pickBell', 'bellDcBalance', 'contribBellDc'),
         ('pickFtq', 'ftqBalance', 'contribFtq'), ('pickNonreg', 'currentNonReg', 'contribNonReg')]
bad, notes = [], []


def chk(c, m):
    if not c:
        bad.append(m)


def finite(t):
    return not re.search(r'NaN|undefined|Infinity|\[object', t)


with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page(viewport={'width': 1000, 'height': 1300}); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto(PAGE); pg.wait_for_function("typeof getProfileData==='function'")
    pg.evaluate("document.documentElement.classList.remove('awr-locked'); showStep(2)")
    pg.wait_for_timeout(300)

    # --- 1. the checklist opens Step 2, all six ticked, and it says so ---
    chk(pg.evaluate("!!document.getElementById('acctPick')"), 'the picker card must exist')
    chk(pg.evaluate("""(()=>{const p=document.getElementById('acctPick');
        const later=['trackerImportBlock','currentRrsp','currentTfsa','liraBalance','bellDcBalance','ftqBalance','fondBalance','currentNonReg'];
        return later.every(id=>{const e=document.getElementById(id); return e && (p.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING);});})()"""),
        'the picker must come before the import card and every account section')
    boxes = pg.evaluate("()=>[...document.querySelectorAll('#acctPickGrid input')].map(b=>({id:b.id,checked:b.checked,dis:b.disabled}))")
    live = [b for b in boxes if not b['dis']]
    chk(len(live) == 10, 'ten modelled account types offered (seven with balances, three payout accounts), got %d' % len(live))
    chk(len(boxes) == 11, 'the list must also name the FHSA it cannot model yet, got %d boxes' % len(boxes))
    common = {'pickRrsp', 'pickTfsa', 'pickLira', 'pickBell', 'pickFtq', 'pickNonreg'}
    chk(all(b['checked'] for b in live if b['id'] in common), 'the six common types start ticked: %r' % [b['id'] for b in live if b['id'] in common])
    chk(not any(b['checked'] for b in live if b['id'] not in common), 'the payout accounts and Fondaction start unticked: %r' % [b['id'] for b in live if b['id'] not in common])
    note = pg.evaluate("()=>document.getElementById('acctPickNote').innerText")
    chk('6 of 10' in note, 'the note must say how many are ticked: %r' % note)

    # --- 2. each ticked type keeps one section holding both its balance and its contribution ---
    for pick, bal, contrib in PAIRS:
        r = pg.evaluate("""([b,c])=>({bal:!!document.querySelector('.asset-row[data-bal="'+b+'"] #'+b),
            con:!!document.querySelector('.asset-row[data-bal="'+b+'"] #'+c),
            shown:getComputedStyle(document.getElementById(b).closest('.asset-row')).display!=='none'})""", [bal, contrib])
        chk(r['bal'], '%s: the balance must sit inside its own section' % bal)
        chk(r['con'], '%s: the yearly contribution must sit in the same section' % contrib)
        chk(r['shown'], '%s: a ticked section must be visible' % bal)
    chk(not pg.evaluate("()=>!!document.getElementById('haveToday')"), 'the old balance table must be gone')
    chk(pg.evaluate("()=>['currentRrsp','currentTfsa','liraBalance','bellDcBalance','ftqBalance','currentNonReg'].every(id=>{const e=document.getElementById(id); return e && e.closest('.asset-row') && e.closest('.asset-row').dataset.bal===id;})"),
        'each balance must sit in the section it belongs to')

    # --- 2a2. Fondaction: its own box, its own card, and it starts unticked because it is a rare type ---
    r = pg.evaluate("""()=>{const b=document.getElementById('pickFond'); const before={checked:b.checked, shown:getComputedStyle(document.getElementById('fondBalance').closest('.asset-row')).display};
        b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));
        const card=document.getElementById('fondBalance').closest('.asset-row');
        return {before:before, shown:getComputedStyle(card).display, hasContrib:!!card.querySelector('#contribFond'), noNa:!card.querySelector('input[id^=\"na\"]')};}""")
    chk(r['before']['checked'] is False, 'Fondaction must start unticked')
    chk(r['before']['shown'] == 'none', 'an unticked Fondaction card must be hidden')
    chk(r['shown'] != 'none' and r['hasContrib'] and r['noNa'], 'ticking Fondaction must show its own card with a balance and a yearly contribution, and no Not applicable box: %r' % r)

    # --- 2b. each account's optional choices are nested in its own section, collapsed and marked Optional ---
    panels = pg.evaluate("()=>[...document.querySelectorAll('.acct-guard')].map(d=>({open:d.open, sum:d.querySelector('summary').innerText.replace(/\\s+/g,' '), acct:d.closest('.asset-row')?d.closest('.asset-row').dataset.bal:null, ids:[...d.querySelectorAll('[id]')].map(e=>e.id)}))")
    chk(len(panels) == 4, 'each account with optional choices must have its own panel, got %d' % len(panels))
    want = {'rrifCard': 'rrifBox', 'rlifCard': 'rlifUnlockBlock', 'currentTfsa': 'tfsaMaxMode', 'currentNonReg': 'cgMethod'}
    for acct, fid in want.items():
        pnl = [x for x in panels if x['acct'] == acct or (x['acct'] is None and acct in ('rrifCard', 'rlifCard') and fid in x['ids'])]
        chk(pnl, '%s must have its own optional panel' % acct)
        if pnl:
            chk(pnl[0]['open'] is False, '%s: the optional panel must start closed' % acct)
            chk('Optional' in pnl[0]['sum'], '%s: the panel must be marked Optional' % acct)
            chk(fid in pnl[0]['ids'], '%s: %s must sit inside that panel' % (acct, fid))
    chk(pg.evaluate("()=>['rrifBox','rlifUnlockBlock','tfsaMaxMode','cgMethod'].every(i=>!document.querySelector('#guardrails #'+i))"),
        'the account choices must have left the plan-wide panel')
    pg.evaluate("()=>{const e=document.getElementById('tfsaMaxMode'); e.value='both'; e.dispatchEvent(new Event('change',{bubbles:true}));}")
    pg.wait_for_timeout(50)
    r = pg.evaluate("()=>{const o=document.getElementById('guardCount'); return {txt:o.textContent, shown:getComputedStyle(o).display};}")
    chk('1 guardrail set' in r['txt'], 'a choice set inside an account panel must still light the header count: %r' % r)

    # --- 3. untick: the section goes, the balance counts as not applicable, the number comes back on re-tick ---
    pg.evaluate("()=>{populateForm(Object.assign(getProfileData(),{currentRrsp:111000,contribRrsp:6000}));}")
    r = pg.evaluate("""()=>{const b=document.getElementById('pickRrsp'); b.checked=false; b.dispatchEvent(new Event('change',{bubbles:true}));
        const e=document.getElementById('currentRrsp');
        return {shown:getComputedStyle(e.closest('.asset-row')).display, val:e.value, dis:e.disabled, saved:getProfileData().currentRrsp};}""")
    chk(r['shown'] == 'none', 'unticking must hide the section: %r' % r)
    chk(r['val'] == '' and r['dis'] is False, 'unticking must empty the box (saved as 0, the same empty state as before): %r' % r)
    chk(r['saved'] == 0, 'an unticked account must save 0: %r' % r)
    r = pg.evaluate("""()=>{const b=document.getElementById('pickRrsp'); b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));
        const e=document.getElementById('currentRrsp');
        return {shown:getComputedStyle(e.closest('.asset-row')).display, val:e.value, dis:e.disabled, saved:getProfileData().currentRrsp};}""")
    chk(r['shown'] != 'none' and r['val'] == '111000' and r['dis'] is False and r['saved'] == 111000,
        're-ticking must put the number back: %r' % r)

    # --- 4. the choice is saved with the plan and comes back on load ---
    r = pg.evaluate("""()=>{const f=document.getElementById('pickFond'); if(f.checked){f.checked=false; f.dispatchEvent(new Event('change',{bubbles:true}));}
        const b=document.getElementById('pickFtq'); b.checked=false; b.dispatchEvent(new Event('change',{bubbles:true}));
        const p=getProfileData(); const kept=p.accountsOwned;
        populateForm(Object.assign(getProfileData(),{accountsOwned:'rrsp,tfsa'}));
        const shown=t=>getComputedStyle(document.getElementById(t).closest('.asset-row')).display!=='none';
        return {kept:kept, rrsp:shown('currentRrsp'), ftq:shown('ftqBalance'), note:document.getElementById('acctPickNote').innerText};}""")
    chk(r['kept'] == 'rrsp,tfsa,lira,bell,nonreg', 'the picker choice must be saved with the plan: %r' % r['kept'])
    chk(r['rrsp'] and not r['ftq'], 'loading a plan must restore the same sections: %r' % r)
    chk('2 of 10' in r['note'], 'the note must follow the loaded plan: %r' % r['note'])

    # --- 5. a collapsed section still shows today's balance and the yearly contribution ---
    r = pg.evaluate("""()=>{acctPickApply(null); populateForm(Object.assign(getProfileData(),{currentRrsp:250000,contribRrsp:5000}));
        const c=document.getElementById('currentRrsp').closest('.asset-row'); setCardCollapsed(c,true);
        return c.querySelector('.ch-sum').textContent;}""")
    chk('$250,000' in r and '5,000' in r, 'the collapsed summary must show the balance and the yearly contribution: %r' % r)
    notes.append('collapsed summary: %s' % r)

    # --- 5b. an empty account still reads on its collapsed line, and the moves card follows the last account ---
    r = pg.evaluate("()=>{populateForm(Object.assign(getProfileData(),{currentRrsp:0,contribRrsp:0,currentTfsa:0,contribTfsa:0,liraBalance:0,contribLira:0,bellDcBalance:0,contribBellDc:0,ftqBalance:0,contribFtq:0,currentNonReg:0,contribNonReg:0})); refreshCollapsibleSummaries(); const sums={}; ['currentRrsp','currentTfsa','liraBalance','bellDcBalance','ftqBalance','currentNonReg'].forEach(b=>{const c=document.getElementById(b).closest('.asset-row'); sums[b]=c.querySelector('.ch-sum').textContent;}); const step2=document.querySelectorAll('.question-step')[1]; const rows=[...step2.querySelectorAll('.asset-row')].map(e=>e.dataset.bal||e.id).filter(Boolean); return {sums:sums, order:rows};}")
    for bal, txt in r['sums'].items():
        chk(txt.strip() != '', '%s: an empty account must still say what is there (%r)' % (bal, txt))
        chk('$0' in txt and 'not adding' in txt, '%s: an empty account must read $0 and not adding (%r)' % (bal, txt))
    order = r['order']
    chk('movesCard' in order, 'the moves card must still be on the step')
    if 'movesCard' in order:
        after = order[order.index('movesCard'):]
        chk(not any(x in after for x in ('currentRrsp', 'currentTfsa', 'liraBalance', 'bellDcBalance', 'ftqBalance', 'currentNonReg')),
            'the moves card must follow the last account card: %r' % order)

    # --- 5c. every card reads a summary line, including the three payout cards and Fondaction ---
    r = pg.evaluate("()=>{['pickLif','pickRrif','pickRlif','pickFond'].forEach(id=>{const b=document.getElementById(id); if(b&&!b.checked){b.checked=true; b.dispatchEvent(new Event('change',{bubbles:true}));}}); populateForm(Object.assign(getProfileData(),{currentRrsp:250000,contribRrsp:5000,currentTfsa:70000,contribTfsa:7000,liraBalance:90000,contribLira:0,bellDcBalance:180000,contribBellDc:6000,ftqBalance:12000,contribFtq:1200,fondBalance:18000,contribFond:0,currentNonReg:40000,contribNonReg:0,rrifAlready:'on',rrifOpenBal:120000,rrifOpenYear:2024,rlifOpenBal:85000,lifOpenAge:62})); refreshCollapsibleSummaries(); const out={}; ['currentRrsp','rrifCard','currentTfsa','liraBalance','lifCard','bellDcBalance','rlifCard','ftqBalance','fondBalance','currentNonReg'].forEach(i=>{const c=document.getElementById(i).closest('.asset-row'); const s=c.querySelector('.ch-sum'); out[i]=s?s.textContent:'';}); return out;}")
    for card, txt in r.items():
        chk(txt.strip() != '', '%s: every ticked card must read a summary line (%r)' % (card, txt))
    chk('120,000' in r['rrifCard'], 'the RRIF card must read the balance declared (%r)' % r['rrifCard'])
    chk('85,000' in r['rlifCard'], 'the RLIF card must read the balance declared (%r)' % r['rlifCard'])
    chk('62' in r['lifCard'], 'the LIF card must read its opening age (%r)' % r['lifCard'])
    chk('18,000' in r['fondBalance'], 'the Fondaction card must read the balance declared (%r)' % r['fondBalance'])

    # --- 5d. Fondaction is counted with the FTQ money: same tax treatment, one pool, raw fields kept ---
    r = pg.evaluate("""()=>{populateForm(Object.assign(getProfileData(),{ftqBalance:12000,contribFtq:1200,fondBalance:18000,contribFond:800}));
        const p=getProfileData(); return {pool:p.ftqBalance, poolContrib:p.contribFtq, own:p.fondBalance, ownContrib:p.contribFond};}""")
    chk(r['pool'] == 30000, 'Fondaction must be counted with the FTQ pool (%r)' % r)
    chk(r['poolContrib'] == 2000, 'the yearly additions must be pooled too (%r)' % r)
    chk(r['own'] == 18000 and r['ownContrib'] == 800, 'the card must keep its own numbers (%r)' % r)
    r = pg.evaluate("""()=>{populateForm(Object.assign(getProfileData(),{ftqBalance:0,contribFtq:0,fondBalance:25000,contribFond:0}));
        const p=getProfileData(); return {pool:p.ftqBalance};}""")
    chk(r['pool'] == 25000, 'Fondaction alone must still feed the pool (%r)' % r)

    # --- 6. a plan with two types unticked still calculates cleanly ---
    pg.evaluate("""()=>{const f=document.getElementById('pickFtq'), n=document.getElementById('pickNonreg');
        f.checked=false; f.dispatchEvent(new Event('change',{bubbles:true}));
        n.checked=false; n.dispatchEvent(new Event('change',{bubbles:true}));
        calculateRetirementPlan();}""")
    pg.wait_for_timeout(500)
    r = pg.evaluate("()=>{const h=document.getElementById('heroSummary'); return {txt:h?h.innerText.replace(/\\s+/g,' '):'', ver:(typeof APP_VERSION==='string')?APP_VERSION.slice(0,3):''};}")
    chk(r['txt'], 'the plan must still produce a result with types unticked')
    chk(finite(r['txt']), 'no NaN/undefined in the result: %r' % r['txt'][:120])
    chk(not errs, 'no page errors: %r' % errs[:3])
    br.close()

for n in notes:
    print('note:', n)
if bad:
    print('\nFAIL')
    for m in bad:
        print(' -', m)
    raise SystemExit(1)
print('\nOK - Step 2 opens with the account checklist, each ticked type keeps one section with its balance and contribution, unticking is not applicable and reversible, the choice saves with the plan, and the collapsed summary still reads.')
