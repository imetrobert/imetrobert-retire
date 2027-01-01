# Last red run in imetrobert/imetrobert-retire

Written automatically when a workflow fails (shared robot: aiwithrobert-root scripts/red_log.py).
Free Claude: match the error lines below in https://raw.githubusercontent.com/imetrobert/aiwithrobert-root/main/docs/WORKFLOW-ERRORS.md (common errors) and docs/errors/<this repo, lower case>.md there, then answer
with ONE change file or the button to press. If the run below is older than the email Robert got, ask him to paste the lines.

- Workflow: Apply change file (apply-changes.yml)
- When: 2027-01-01T05:15:16Z  (written 2027-01-01 05:16 UTC)
- Commit: Add files via upload
- Run page: https://github.com/imetrobert/imetrobert-retire/actions/runs/53093217532

## Job "apply / apply" failed at step: Report
Errors reported by GitHub:
```
Process completed with exit code 1.
A change file was NOT applied. Open the changes/failed folder in the repo: the .why.txt note says what to fix.
```
Lines that mention a failure or error:
```
FAIL case 25 (confirmed paperwork): the baseline should be using the unlock [{'id': 'base', 'funded': True, 'usesUnlock': False, 'mv': None, 'blocked': '', 'rank': '#4'}, {'id': 'none', 'funded': True, 'usesUnlock': False, 'mv': None, 'blocked': '', 'rank': '#5'}, {'id': 'all60', 'funded': True, 'us
FAIL case 25 (confirmed paperwork): results/explanation not shown
FAIL case 25: confirmed paperwork should still say it cannot be verified
FAIL: 3 problem(s)
```
Output before the error:
```
RESULT Bell-only deferred baseline ranks: [('base', '#1'), ('none', '#2')]
RESULT LIRA-to-LIF rows with Bell held: [('base', [], '#5'), ('none', [], '#6'), ('lif55', [2037], '#1'), ('lif60', [2037], '#2'), ('lif65', [2042], '#3'), ('lif70', [2047], '#4'), ('rlif:bell:rrsp:existing', [], 'Not ranked'), ('rlif:bell:rrsp:new', [], 'Not ranked'), ('rlif:bell:rrif:existing', []
RESULT zero Bell balance + contributions + LIRA, no confirmation: [('base', '#5'), ('none', '#6'), ('lif55', '#1'), ('lif60', '#2'), ('lif65', '#3'), ('lif70', '#4'), ('rlif:bell:rrsp:existing', 'Not ranked'), ('rlif:bell:rrsp:new', 'Not ranked'), ('rlif:bell:rrif:existing', 'Not ranked'), ('rlif:be
RESULT valid dated Bell-to-RLIF scenario: [('base', 2027, 'Not ranked: Sc'), ('none', None, '#1'), ('all60', 2027, 'Not ranked: Sc'), ('all65', 2027, 'Not ranked: Sc'), ('all70', 2027, 'Not ranked: Sc'), ('half65', 2027, 'Not ranked: Sc'), ('rlif:bell:rrsp:existing', 2027, 'Not ranked: Sc'), ('rlif:
DIAG case 25 (missing paperwork) at read: {'debugRows': 9, 'unlockRows': 7, 'ids': ['base', 'none', 'all60', 'all65', 'all70', 'half65', 'lif60', 'lif65', 'lif70'], 'stratRuns': [], 'eligible': False, 'winner': '', 'keys': [], 'tableRows': 10, 'boxText': True, 'mainXfers': ['to-rlif', 'direct', 'con
DIAG case 25 (missing paperwork) after 800ms: {'debugRows': 9, 'unlockRows': 7, 'ids': ['base', 'none', 'all60', 'all65', 'all70', 'half65', 'lif60', 'lif65', 'lif70'], 'stratRuns': [], 'eligible': False, 'winner': '', 'keys': [], 'tableRows': 10, 'boxText': True, 'mainXfers': ['to-rlif', 'direct', 
RESULT unlock off-option, missing paperwork [('base', 'unlock', 'Not ranked'), ('none', '-', '#2'), ('all60', 'unlock', 'Not ranked'), ('all65', 'unlock', 'Not ranked'), ('all70', 'unlock', 'Not ranked'), ('half65', 'unlock', 'Not ranked'), ('lif60', '-', '#1'), ('lif65', 'unlock', 'Not ranked'), ('
DIAG case 25 (confirmed paperwork) at read: {'debugRows': 9, 'unlockRows': 0, 'ids': ['base', 'none', 'all60', 'all65', 'all70', 'half65', 'lif60', 'lif65', 'lif70'], 'stratRuns': [], 'eligible': False, 'winner': '', 'keys': [], 'tableRows': 10, 'boxText': True, 'mainXfers': [], 'routeSrc': 'lira', 
DIAG case 25 (confirmed paperwork) after 800ms: {'debugRows': 9, 'unlockRows': 0, 'ids': ['base', 'none', 'all60', 'all65', 'all70', 'half65', 'lif60', 'lif65', 'lif70'], 'stratRuns': [], 'eligible': False, 'winner': '', 'keys': [], 'tableRows': 10, 'boxText': True, 'mainXfers': [], 'routeSrc': 'lir
RESULT unlock off-option, confirmed paperwork [('base', '-', '#4'), ('none', '-', '#5'), ('all60', '-', '#6'), ('all65', '-', '#7'), ('all70', '-', '#8'), ('half65', '-', '#9'), ('lif60', '-', '#1'), ('lif65', '-', '#2'), ('lif70', '-', '#3')]
RESULT existing RRIF kept (first RRIF withdrawal: jan1, age used, required): {'base': (100000, 63, 3703.7), 'none': (100000, 63, 3703.7), 'all65': (100000, 63, 3703.7), 'all70': (100000, 63, 3703.7), 'half65': (100000, 63, 3703.7)}
FAIL case 25 (confirmed paperwork): the baseline should be using the unlock [{'id': 'base', 'funded': True, 'usesUnlock': False, 'mv': None, 'blocked': '', 'rank': '#4'}, {'id': 'none', 'funded': True, 'usesUnlock': False, 'mv': None, 'blocked': '', 'rank': '#5'}, {'id': 'all60', 'funded': True, 'us
FAIL case 25 (confirmed paperwork): results/explanation not shown
FAIL case 25: confirmed paperwork should still say it cannot be verified
FAIL: 3 problem(s)
##[error]Process completed with exit code 1.
...
To https://github.com/imetrobert/imetrobert-retire
   238ac11..8fac546  main -> main
##[error]A change file was NOT applied. Open the changes/failed folder in the repo: the .why.txt note says what to fix.
##[error]Process completed with exit code 1.
```

## Robot note changes/failed/2027-01-01-case25-diagnostic-01.why.txt
The refused change file itself: https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/changes/failed/2027-01-01-case25-diagnostic-01.txt
```
NOT APPLIED (2027-01-01): the repo checks failed after the edit, so it was undone. Check output:
PASS and at the bottom
PASS no page errors
OK: header Back button and top Save scenario button
OK: OAS from years in Canada
OK: one-tap rules update
OK: QPP start age 60-72
OK: other income card, year-by-year list, save/reload, plan and French all work.
OK: planning tools (start ages, strategies, stress test, estate, saved compare, one page, text size, presets, planner decides).
OK: no false shortfall for registered-heavy retirees
OK: LIF unlock-year minimum, federal LIF maximum age and CRA minimum age
RESULT Bell-only deferred baseline ranks: [('base', '#1'), ('none', '#2')]
RESULT LIRA-to-LIF rows with Bell held: [('base', [], '#5'), ('none', [], '#6'), ('lif55', [2037], '#1'), ('lif60', [2037], '#2'), ('lif65', [2042], '#3'), ('lif70', [2047], '#4'), ('rlif:bell:rrsp:existing', [], 'Not ranked'), ('rlif:bell:rrsp:new', [], 'Not ranked'), ('rlif:bell:rrif:existing', [], 'Not ranked'), ('rlif:bell:rrif:new', [], 'Not ranked'), ('rlif:lira:rrsp:existing', [], 'Not ranked'), ('rlif:lira:rrsp:new', [], 'Not ranked'), ('rlif:lira:rrif:existing', [], 'Not ranked'), ('rlif:lira:rrif:new', [], 'Not ranked')]
RESULT zero Bell balance + contributions + LIRA, no confirmation: [('base', '#5'), ('none', '#6'), ('lif55', '#1'), ('lif60', '#2'), ('lif65', '#3'), ('lif70', '#4'), ('rlif:bell:rrsp:existing', 'Not ranked'), ('rlif:bell:rrsp:new', 'Not ranked'), ('rlif:bell:rrif:existing', 'Not ranked'), ('rlif:bell:rrif:new', 'Not ranked'), ('rlif:lira:rrsp:existing', 'Not ranked'), ('rlif:lira:rrsp:new', 'Not ranked'), ('rlif:lira:rrif:existing', 'Not ranked'), ('rlif:lira:rrif:new', 'Not ranked')]
RESULT valid dated Bell-to-RLIF scenario: [('base', 2027, 'Not ranked: Sc'), ('none', None, '#1'), ('all60', 2027, 'Not ranked: Sc'), ('all65', 2027, 'Not ranked: Sc'), ('all70', 2027, 'Not ranked: Sc'), ('half65', 2027, 'Not ranked: Sc'), ('rlif:bell:rrsp:existing', 2027, 'Not ranked: Sc'), ('rlif:bell:rrsp:new', 2027, 'Not ranked: Sc'), ('rlif:bell:rrif:existing', None, 'Not ranked: Bl'), ('rlif:bell:rrif:new', 2027, 'Not ranked: Sc')]
DIAG case 25 (missing paperwork) at read: {'debugRows': 9, 'unlockRows': 7, 'ids': ['base', 'none', 'all60', 'all65', 'all70', 'half65', 'lif60', 'lif65', 'lif70'], 'stratRuns': [], 'eligible': False, 'winner': '', 'keys': [], 'tableRows': 10, 'boxText': True, 'mainXfers': ['to-rlif', 'direct', 'convert'], 'routeSrc': 'lira', 'unlockOn': True, 'keepPension': False}
DIAG case 25 (missing paperwork) after 800ms: {'debugRows': 9, 'unlockRows': 7, 'ids': ['base', 'none', 'all60', 'all65', 'all70', 'half65', 'lif60', 'lif65', 'lif70'], 'stratRuns': [], 'eligible': False, 'winner': '', 'keys': [], 'tableRows': 10, 'boxText': True, 'mainXfers': ['to-rlif', 'direct', 'convert'], 'routeSrc': 'lira', 'unlockOn': True, 'keepPension': False}
RESULT unlock off-option, missing paperwork [('base', 'unlock', 'Not ranked'), ('none', '-', '#2'), ('all60', 
```

## Robot note changes/failed/2027-01-01-bell-route-default-on-03.why.txt
The refused change file itself: https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/changes/failed/2027-01-01-bell-route-default-on-03.txt
```
NOT APPLIED (2027-01-01): the repo checks failed after the edit, so it was undone. Check output:
PASS Back returns through the screens in order
PASS Back hidden again at the start
PASS Back closes an open menu first
PASS results page has Save scenario at the top
PASS and at the bottom
PASS no page errors
OK: header Back button and top Save scenario button
OK: OAS from years in Canada
OK: one-tap rules update
OK: QPP start age 60-72
OK: other income card, year-by-year list, save/reload, plan and French all work.
OK: planning tools (start ages, strategies, stress test, estate, saved compare, one page, text size, presets, planner decides).
OK: no false shortfall for registered-heavy retirees
OK: LIF unlock-year minimum, federal LIF maximum age and CRA minimum age
RESULT Bell-only deferred baseline ranks: [('base', '#1'), ('none', '#2')]
RESULT LIRA-to-LIF rows with Bell held: [('base', [], '#5'), ('none', [], '#6'), ('lif55', [2037], '#1'), ('lif60', [2037], '#2'), ('lif65', [2042], '#3'), ('lif70', [2047], '#4'), ('rlif:bell:rrsp:existing', [], 'Not ranked'), ('rlif:bell:rrsp:new', [], 'Not ranked'), ('rlif:bell:rrif:existing', [], 'Not ranked'), ('rlif:bell:rrif:new', [], 'Not ranked'), ('rlif:lira:rrsp:existing', [], 'Not ranked'), ('rlif:lira:rrsp:new', [], 'Not ranked'), ('rlif:lira:rrif:existing', [], 'Not ranked'), ('rlif:lira:rrif:new', [], 'Not ranked')]
RESULT zero Bell balance + contributions + LIRA, no confirmation: [('base', '#5'), ('none', '#6'), ('lif55', '#1'), ('lif60', '#2'), ('lif65', '#3'), ('lif70', '#4'), ('rlif:bell:rrsp:existing', 'Not ranked'), ('rlif:bell:rrsp:new', 'Not ranked'), ('rlif:bell:rrif:existing', 'Not ranked'), ('rlif:bell:rrif:new', 'Not ranked'), ('rlif:lira:rrsp:existing', 'Not ranked'), ('rlif:lira:rrsp:new', 'Not ranked'), ('rlif:lira:rrif:existing', 'Not ranked'), ('rlif:lira:rrif:new', 'Not ranked')]
RESULT valid dated Bell-to-RLIF scenario: [('base', 2027, 'Not ranked: Sc'), ('none', None, '#1'), ('all60', 2027, 'Not ranked: Sc'), ('all65', 2027, 'Not ranked: Sc'), ('all70', 2027, 'Not ranked: Sc'), ('half65', 2027, 'Not ranked: Sc'), ('rlif:bell:rrsp:existing', 2027, 'Not ranked: Sc'), ('rlif:bell:rrsp:new', 2027, 'Not ranked: Sc'), ('rlif:bell:rrif:existing', None, 'Not ranked: Bl'), ('rlif:bell:rrif:new', 2027, 'Not ranked: Sc')]
RESULT unlock off-option, missing paperwork [('base', 'unlock', 'Not ranked'), ('none', '-', '#2'), ('all60', 'unlock', 'Not ranked'), ('all65', 'unlock', 'Not ranked'), ('all70', 'unlock', 'Not ranked'), ('half65', 'unlock', 'Not ranked'), ('lif60', '-', '#1'), ('lif65', 'unlock', 'Not ranked'), ('lif70', 'unlock', 'Not ranked')]
RESULT unlock off-option, confirmed paperwork [('base', '-', '#4'), ('none', '-', '#5'), ('all60', '-', '#6'), ('all65', '-', '#7'), ('all70', '-', '#8'), ('half65', '-', '#9'), ('lif60', '-', '#1'), ('lif65', '-', '#2'), ('lif70', '-', '#3')]
RESULT existing RRIF kept (first RRIF withdrawal: jan1, age used, required): {'base': (100000, 63, 3703.7),
```

