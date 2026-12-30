#!/usr/bin/env python3
"""Checks index.html (the whole planner). Exit 1 on any problem.
Run: python3 scripts/check_planner.py   (needs python3 and node)
1. every inline <script> passes `node --check`
2. APP_VERSION and the AI MAP comment exist
3. no duplicate element ids (the JS reads ids; a duplicate silently breaks a screen)
4. the privacy promise: no fetch/XMLHttpRequest/sendBeacon of user data (only the font links are allowed)
5. the "money in = money out" invariant string is still documented in the AI MAP
6. Step 2's accounts block: no account card inside another card, and the step stays open around them
"""
import re, subprocess, sys, tempfile, os, collections

raw = open(os.path.join(os.path.dirname(__file__), '..', 'index.html'), encoding='utf-8').read()
html = raw
problems = []
# the AI MAP comment mentions <script>; remove comments before looking at markup
nocomment = re.sub(r'<!--.*?-->', '', raw, flags=re.S)

# 1. syntax of every inline script
scripts = re.findall(r'<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>', nocomment, re.S)
if not scripts:
    problems.append('no inline <script> found')
for i, s in enumerate(scripts):
    with tempfile.NamedTemporaryFile('w', suffix='.js', delete=False, encoding='utf-8') as f:
        f.write(s)
        name = f.name
    r = subprocess.run(['node', '--check', name], capture_output=True, text=True)
    os.unlink(name)
    if r.returncode:
        problems.append(f'script #{i+1} has a syntax error:\n{r.stderr.strip()[:600]}')

# 2. version and AI MAP
if not re.search(r"APP_VERSION\s*=\s*'[^']+'", raw):
    problems.append('APP_VERSION constant missing')
if 'AI MAP' not in raw[:400]:
    problems.append('AI MAP comment missing at the top of index.html')

# 3. duplicate ids (static markup only)
markup = re.sub(r'<script.*?</script>', '', nocomment, flags=re.S)
markup = re.sub(r'<style.*?</style>', '', markup, flags=re.S)
ids = re.findall(r'\sid="([^"]+)"', markup)
dups = [k for k, v in collections.Counter(ids).items() if v > 1]
if dups:
    problems.append('duplicate element ids: ' + ', '.join(sorted(dups)[:15]))

# 4. privacy promise: nothing sent anywhere
for pat in (r'\bfetch\s*\(', r'XMLHttpRequest', r'sendBeacon', r'WebSocket\s*\('):
    if re.search(pat, '\n'.join(scripts)):
        problems.append(f'network call found ({pat}). The privacy promise says nothing is uploaded; '
                        'saving to an account is a separate, reviewed change (see CLAUDE.md).')

# 5. invariant documented
if 'CHECK: money in' not in raw[:6000]:
    problems.append('the "CHECK: money in = ..." line is missing from the AI MAP')
# 6. Step 2's accounts block: no card inside another card, and the step still open around them.
# Written after the 2026-12-30 rebuild broke this twice and the page still looked fine: a card ended up inside another
# (the "Moves between accounts" card hid inside the non-registered card and vanished when that card was unticked), and
# the step was once closed early so four cards fell outside it. Both are invisible to the other checks.
def step2_layout(markup, min_cards=15):
    out = []
    src = re.sub(r'<script.*?</script>', '', markup, flags=re.S)
    src = re.sub(r'<style.*?</style>', '', src, flags=re.S)
    src = re.sub(r'<!--.*?-->', '', src, flags=re.S)
    root = {'cls': [], 'id': None, 'start': 0, 'end': len(src), 'kids': [], 'parent': None}
    stack, stray = [root], 0
    for m in re.finditer(r'<(/?)(div)\b([^>]*)>', src):
        if not m.group(1):
            cm = re.search(r'class="([^"]*)"', m.group(3)); im = re.search(r'id="([^"]*)"', m.group(3))
            n = {'cls': cm.group(1).split() if cm else [], 'id': im.group(1) if im else None,
                 'start': m.start(), 'end': None, 'kids': [], 'parent': stack[-1]}
            stack[-1]['kids'].append(n); stack.append(n)
        else:
            if len(stack) == 1:
                stray += 1; continue
            stack.pop()['end'] = m.start()
    if stray: out.append(f'{stray} </div> in index.html with nothing open')
    if len(stack) > 1: out.append(f'{len(stack) - 1} <div> in index.html never closed')
    i2, ip = src.find('Step 2 of 3'), src.find('id="acctPick"')
    if i2 < 0 or ip < 0:
        return out + ['cannot find the "Step 2 of 3" heading or the account picker']
    step, todo = None, [root]
    while todo:                       # the deepest block holding both is Step 2's own container
        n = todo.pop()
        if n['start'] <= i2 and n['end'] is not None and n['end'] >= ip:
            step = n; todo.extend(n['kids'])
    if step is None:
        return out + ['cannot find the block that holds the Step 2 heading and the account picker']
    cards, nav = [], []
    def walk(n):
        for k in n['kids']:
            if 'asset-row' in k['cls']:
                cards.append(k)
                a, inside = k['parent'], []
                while a is not None:
                    if 'asset-row' in a['cls']: inside.append(a['id'] or 'a card')
                    a = a['parent']
                if inside:
                    out.append(f"the card '{k['id'] or 'without an id'}' sits inside another card ('{inside[0]}'): "
                               'it hides when that card is collapsed or unticked')
            if 'step-nav' in k['cls']: nav.append(k)
            walk(k)
    walk(step)
    seg = src[step['start']:step['end']]
    if seg.count('<details') != seg.count('</details>'):
        out.append(f"Step 2 has {seg.count('<details')} <details> and {seg.count('</details>')} </details>")
    if len(cards) < min_cards:
        out.append(f'only {len(cards)} account cards inside Step 2 (expected at least {min_cards}): a card fell out of the step')
    if not nav:
        out.append('the step nav is not inside Step 2: the step closes before its cards do')
    card_ids = [c['id'] or '' for c in cards]
    if 'movesCard' in card_ids and card_ids[-1] != 'movesCard':
        out.append('the information-only "Moves between accounts" card is not the last card in Step 2')
    return out

if raw.find('Step 2 of 3') < 0 or raw.find('Step 3 of 3') < raw.find('Step 2 of 3'):
    problems.append('cannot find the "Step 2 of 3" and "Step 3 of 3" headings, so Step 2\'s layout cannot be checked')
else:
    problems.extend(step2_layout(raw))
    # the check must be able to fail: one healthy sample, and the two real breakages
    head = '<div class="step"><div class="step-head">Step 2 of 3</div>'
    good = head + '<div class="asset-row" id="acctPick"></div><div class="asset-row"></div><div class="btn-group step-nav"></div></div>'
    nested = head + '<div class="asset-row" id="acctPick"><div class="asset-row"></div></div><div class="btn-group step-nav"></div></div>'
    early = head + '<div class="asset-row" id="acctPick"></div></div><div class="asset-row"></div><div class="btn-group step-nav"></div>'
    if step2_layout(good, 2):
        problems.append('the Step 2 layout check fails on a healthy sample, so it cannot be trusted: ' + '; '.join(step2_layout(good, 2)))
    if not step2_layout(nested, 2):
        problems.append('the Step 2 layout check does not catch a card nested inside another card')
    if not step2_layout(early, 2):
        problems.append('the Step 2 layout check does not catch the step closing before its cards')

if problems:
    print('FAILED')
    for p in problems:
        print('-', p)
    sys.exit(1)
print(f'OK: {len(scripts)} script(s) parse, {len(ids)} ids, no duplicates, no network calls.')

# --- account.js: the only file allowed to talk to a server ---
import os
if os.path.exists('account.js'):
    a = open('account.js', encoding='utf-8').read()
    import subprocess
    if subprocess.run(['node', '--check', 'account.js']).returncode:
        sys.exit('account.js has a syntax error')
    hosts = set(re.findall(r'https?://[^\s\'"`)]+', a))
    bad = [h for h in hosts if 'ipnajvgwtjrlecbqfwrh.supabase.co' not in h and 'example' not in h and not h.startswith('https://') or 'sb_secret' in h]
    if 'sb_secret' in a:
        sys.exit('account.js contains a secret key. Only the publishable key (sb_publishable_...) may appear.')
    if 'innerHTML' in a:
        sys.exit('account.js uses innerHTML. Build elements with el() so account data cannot inject markup.')
    print('OK: account.js parses, no secret key, no innerHTML.')

# --- statements.js: reads a PDF on the device; must never talk to a server ---
if os.path.exists('statements.js'):
    st = open('statements.js', encoding='utf-8').read()
    if subprocess.run(['node', '--check', 'statements.js']).returncode:
        sys.exit('statements.js has a syntax error')
    for pat in (r'\bfetch\s*\(', r'XMLHttpRequest', r'sendBeacon', r'WebSocket\s*\(', r'https?://'):
        if re.search(pat, st):
            sys.exit('statements.js must make no network calls and name no web address (' + pat + '). Statements are read on the device only.')
    for need in ('vendor/pdfjs/pdf.min.js', 'vendor/pdfjs/pdf.worker.min.js'):
        if not os.path.exists(need):
            sys.exit('missing ' + need + ' (self-hosted pdf.js, see vendor/pdfjs/README.txt)')
    print('OK: statements.js parses, no network calls, pdf.js is self-hosted.')
