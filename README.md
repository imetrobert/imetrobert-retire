# Personal Retirement Planner

Robert's private retirement calculator (Quebec taxes). One static file (`index.html`), no build step,
no server. Planned address: **https://retire.imetrobert.com** (only Robert; access set at access.imetrobert.com,
app id `retire-personal`; see "Access" below).

## How it is hosted
GitHub Pages, branch `main`, folder `/ (root)`. Custom domain comes from `CNAME`.
DNS record at the domain provider: `CNAME  retire  ->  imetrobert.github.io`.
Settings -> Pages -> Source: "Deploy from a branch", main, /(root); then Enforce HTTPS.

## Privacy (what the app promises)
All figures stay in the browser (localStorage keys `csl_*`) or in a file the user saves. A signed-in user can also
save plans to the cloud, and each one is encrypted in the browser with that user's own passphrase before it leaves the
page, so the server only ever holds ciphertext. `scripts/check_planner.py` fails if a network call is added to the
planner itself. The only outside request is the Google Fonts stylesheet.

## Access
Gated and published at **https://retire.imetrobert.com**: Supabase login, app id `retire-personal`, granted to Robert
only at access.imetrobert.com. Saved plans are encrypted in the browser before upload.

## Files
- `index.html` the whole app. `CLAUDE.md` the map for editing. `docs/common-edits.md` recipes.
- `docs/code-map.md` generated line numbers. `scripts/check_planner.py`, `scripts/code_map.py`.
- `.github/workflows/checks.yml` weekly and on change: runs both scripts.

## Accounts and saved plans
Access is only for Robert (access.imetrobert.com, app id `retire-personal`; never grant anyone else). Signed-in users see "Welcome <email> to your retirement
planner" and a "My plans" button; each saved plan is encrypted in the browser with the user's own passphrase
(unrecoverable if forgotten). One-time setup: run `migration/planner_profiles.sql` via the Supabase AI assistant
(the file lives in the Quebec repo, `aiwithrobert-retireqc`).

## Working on this with the free version of Claude
The file is large, so free Claude must not read it whole. Start a chat with this message and attach nothing else:

> Read `CLAUDE.md` and `docs/common-edits.md` in the repo imetrobert/imetrobert-retire, and open `docs/chunks/INDEX.md` when you need to see inside `index.html`. I want to: <one change>. Follow the recipe, change only the lines it names, and answer with one change file for `changes/`.

Tips: ask for ONE change per chat; use the GitHub web editor (pencil icon) for copy changes; the Checks tab on GitHub must be green after each push; `docs/code-map.md` gives line numbers so only a small slice is read.
