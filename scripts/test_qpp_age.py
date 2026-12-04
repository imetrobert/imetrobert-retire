#!/usr/bin/env python3
"""QPP start age: 60 to 72 (Retraite Québec, since 2024): -0.6%/month before 65, +0.7%/month after, 58.8% at 72,
no further increase after 72. Checks pensionAmt and the input limits."""
import os, sys
from playwright.sync_api import sync_playwright
here = os.path.dirname(os.path.abspath(__file__)); page = 'file://' + os.path.join(here, '..', 'index.html')
fails = []
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(); pg.goto(page)
    f = pg.evaluate("[60, 65, 70, 72, 74].map(a => pensionAmt(1000, a, a) / 12000)")
    for age, want, got in zip([60, 65, 70, 72, 74], [0.64, 1.0, 1.42, 1.588, 1.588], f):
        if abs(got - want) > 1e-9: fails.append(f'start at {age}: factor {got}, expected {want}')
    if pg.evaluate("document.getElementById('qppStartAge').max") != '72': fails.append('QPP start age input does not allow 72')
    b.close()
print('\n'.join('FAIL: ' + x for x in fails) if fails else 'OK: QPP start age 60-72')
sys.exit(1 if fails else 0)
