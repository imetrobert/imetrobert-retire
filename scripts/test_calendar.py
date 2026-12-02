#!/usr/bin/env python3
"""Retirement calendar check. Run: python3 scripts/test_calendar.py (needs playwright). CI runs it.
Builds the calendar for a sample plan and checks the reminders, their years and the .ics file."""
import os, sys, datetime
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
fails = []
Y = datetime.date.today().year
with sync_playwright() as pw:
    br = pw.chromium.launch(); pg = br.new_page()
    pg.route('**/*.js', lambda r: r.abort())
    pg.goto('file://' + os.path.join(ROOT, 'index.html'))
    pg.wait_for_function("typeof retCalendarItems === 'function'")
    p = dict(currentAge=60, targetAge=63, alreadyRetired=False, liraBalance=50000, fedDcBalance=0, calcMode='single')
    items = pg.evaluate("([p]) => retCalendarItems(Object.assign(getProfileData(), p), 65, 67)", [p])
    titles = [i['title'] for i in items]
    want = {'Tell your employer': Y + 3, 'Apply for your': Y + 4, 'Watch for your OAS letter': Y + 4, 'Start your OAS': Y + 6,
            'Guaranteed Income Supplement': Y + 5, 'Convert your RRSP to a RRIF': Y + 11, 'Convert your locked-in account': Y + 11}
    for k, yr in want.items():
        hit = [i for i in items if i['title'].startswith(k)]
        if not hit: fails.append('missing reminder: ' + k)
        elif hit[0]['year'] != yr: fails.append('%s: year %d, expected %d' % (k, hit[0]['year'], yr))
    if [i['year'] * 100 + i['month'] for i in items] != sorted(i['year'] * 100 + i['month'] for i in items): fails.append('reminders are not in date order')
    old = pg.evaluate("([p]) => retCalendarItems(Object.assign(getProfileData(), p), 65, 65)", [dict(p, currentAge=80, alreadyRetired=True)])
    if any(i['year'] < Y for i in old): fails.append('past reminders are shown')
    html = pg.evaluate("([p]) => retCalendarHtml(Object.assign(getProfileData(), p), 65, 67)", [p])
    if 'retCalendar' not in html: fails.append('calendar card not built')
    ics = pg.evaluate("""() => { let out = ''; const B = window.Blob; window.Blob = function(parts){ out = parts.join(''); return new B(parts); };
        const c = URL.createObjectURL; URL.createObjectURL = () => 'blob:x'; retCalendarIcs(); window.Blob = B; URL.createObjectURL = c; return out; }""")
    if not ics.startswith('BEGIN:VCALENDAR') or ics.count('BEGIN:VEVENT') != len(items) or 'DTSTART;VALUE=DATE:' not in ics: fails.append('bad .ics file')
    br.close()
if fails:
    print('FAIL\n' + '\n'.join(fails)); sys.exit(1)
print('OK: retirement calendar (%d reminders, .ics file).' % len(items))
