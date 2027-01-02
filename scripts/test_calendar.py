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
    TODAY = datetime.date.today()
    # A real date of birth: exactly 60 today (the birthday is today, so the month and the day are known).
    BIRTH = '%d-%02d-%02d' % (Y - 60, TODAY.month, TODAY.day)
    p = dict(currentAge=60, birthDate=BIRTH, targetAge=63, alreadyRetired=False, liraBalance=50000, fedDcBalance=0, calcMode='single')
    items = pg.evaluate("([p]) => retCalendarItems(Object.assign(getProfileData(), p), 65, 67)", [p])
    titles = [i['title'] for i in items]
    # Expected dates now come from the date of birth: the birthday in the year the step happens, moved by whole
    # months where the rule moves it. Month and year are checked for every step, the day only where the rule puts
    # it on the birthday itself (a day-31 birthday rolls into the next month, and that is the calendar's business).
    def on_birthday(age, months=0):
        y, m = Y - 60 + age, TODAY.month + months
        y += (m - 1) // 12
        return y, (m - 1) % 12 + 1
    want = {'Tell your employer': on_birthday(63, -3), 'Apply for your': on_birthday(65, -6),
            'Watch for your OAS letter': on_birthday(64, 1), 'Start your OAS': on_birthday(67, -6),
            'Guaranteed Income Supplement': on_birthday(65), 'Your RRSP maturity deadline': (Y + 11, 9),
            'Convert your locked-in account': (Y + 11, 9)}
    for k, (yr, mo) in want.items():
        hit = [i for i in items if i['title'].startswith(k)]
        if not hit: fails.append('missing reminder: ' + k)
        elif hit[0]['year'] != yr or hit[0]['month'] != mo:
            fails.append('%s: %d-%02d, expected %d-%02d' % (k, hit[0]['year'], hit[0]['month'], yr, mo))
    # age-71 reminders: titles say maturity deadline; bodies say a RRIF is the planner default, not the only option
    mat = [i for i in items if i['title'] == 'Your RRSP maturity deadline']
    if len(mat) != 1 or 'must mature by December 31' not in mat[0]['text'] or 'planner' not in mat[0]['text'] or 'not the only one' not in mat[0]['text']: fails.append('RRSP maturity reminder wording: %s' % mat)
    if any('Convert your RRSP' in t or 'converts their RRSP' in t for t in titles): fails.append('old conversion title still present')
    sp = pg.evaluate("([p]) => retCalendarItems(Object.assign(getProfileData(), p), 65, 67)", [dict(p, calcMode='couple', spouseAge=58)])
    sm = [i for i in sp if i['title'] == "Your spouse's RRSP maturity deadline"]
    if len(sm) != 1 or 'must mature by December 31' not in sm[0]['text'] or 'not the only option' not in sm[0]['text']: fails.append('spouse maturity reminder: %s' % sm)
    if [i['year'] * 100 + i['month'] for i in items] != sorted(i['year'] * 100 + i['month'] for i in items): fails.append('reminders are not in date order')
    # Exact dates (2027-01-01): a step the rules tie to the birthday carries the real day; a December deadline stays a month.
    gis = [i for i in items if i['title'] == 'Guaranteed Income Supplement']
    if not gis or gis[0].get('day') != TODAY.day or gis[0]['month'] != TODAY.month:
        fails.append('GIS reminder should sit on the 65th birthday: %s' % gis)
    app = [i for i in items if i['title'].startswith('Apply for your')]
    if not app or not app[0].get('day'):
        fails.append('the pension application should carry a real day: %s' % app)
    mat = [i for i in items if i['title'] == 'Your RRSP maturity deadline']
    if mat and mat[0].get('day'):
        fails.append('the December deadline should stay month-only: %s' % mat)
    # A plan saved before this change has an age and no date: it must still load with that same age.
    migrated = pg.evaluate("() => ({ age: ageOnDate(dateForAge(60)), parts: birthParts({currentAge: 60}) })")
    if migrated['age'] != 60 or not migrated['parts'] or not migrated['parts'].get('d'):
        fails.append('an age-only plan should load with the same age: %s' % migrated)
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
