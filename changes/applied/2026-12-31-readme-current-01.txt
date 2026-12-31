@@@ FILE: README.md
@@@ FIND
## Privacy (what the app promises)
All figures stay in the browser (localStorage keys `csl_*`) or in a file the user saves. Nothing is
uploaded. `scripts/check_planner.py` fails if a network call is added. The only outside request is
the Google Fonts stylesheet. Saving profiles to an account is a separate, reviewed change.

## Access
Not gated yet: until the login gate ships, do not publish the address or turn on Pages. Gate plan:
Supabase login plus `has_app_access('retire-on')`, saved profiles encrypted in the browser.
@@@ REPLACE
## Privacy (what the app promises)
All figures stay in the browser (localStorage keys `csl_*`) or in a file the user saves. A signed-in user can also
save plans to the cloud, and each one is encrypted in the browser with that user's own passphrase before it leaves the
page, so the server only ever holds ciphertext. `scripts/check_planner.py` fails if a network call is added to the
planner itself. The only outside request is the Google Fonts stylesheet.

## Access
Gated and published at **https://retire.imetrobert.com**: Supabase login, app id `retire-personal`, granted to Robert
only at access.imetrobert.com. Saved plans are encrypted in the browser before upload.
@@@ END

@@@ FILE: README.md
@@@ FIND
> Open `CLAUDE.md` and `docs/common-edits.md` in the repo imetrobert/imetrobert-retire. I want to: <one change>. Follow the recipe, edit only the lines it names (use grep, never read index.html whole), run `python3 scripts/check_planner.py`, and tell me what to commit.
@@@ REPLACE
> Read `CLAUDE.md` and `docs/common-edits.md` in the repo imetrobert/imetrobert-retire, and open `docs/chunks/INDEX.md` when you need to see inside `index.html`. I want to: <one change>. Follow the recipe, change only the lines it names, and answer with one change file for `changes/`.
@@@ END

@@@ APPEND: docs/HISTORY.md
- 2026-12-30 [Instinct]: the README stops describing a planner that does not exist (change file readme-current-01). Three
  lines were stale and one was wrong: it said nothing is uploaded and that saving profiles to an account was still a
  future change, while signed-in users have been saving plans to the cloud since the account work, encrypted in the
  browser before upload; it said the app was "not gated yet" and that Pages should stay off, while it has been gated and
  live at retire.imetrobert.com; and its gate plan named `has_app_access('retire-on')`, the Ontario app id, instead of
  `retire-personal`. The starter prompt for free Claude also assumed a builder who can run `grep` and
  `python3 scripts/check_planner.py`; it now points at the pieces index and asks for one change file instead. Found by
  free Claude's takeover-readiness audit. Documentation only: no code, no number, no behaviour.
@@@ END
