# If something breaks (read this first, then fix only what it names)

0. **An email from GitHub says "Run failed":** open https://raw.githubusercontent.com/imetrobert/imetrobert-retire/main/docs/LAST-RED-RUN.md (the error lines, saved automatically) and https://raw.githubusercontent.com/imetrobert/aiwithrobert-root/main/docs/WORKFLOW-ERRORS.md, then follow only the row for this repo and workflow.
1. **A red check or an email from GitHub:** Actions tab, open the failed run, read the last 20 lines of the red step.
   - "Checks" red: run `python3 scripts/check_planner.py` and the `scripts/test_*.py` it names. A tax test failure means the tax numbers and the "2026 PARAMETERS" block in `scripts/test_tax.py` disagree: fix whichever is wrong against the official table, never both blindly.
   - "Build guide" red: open `docs/guide/README.md`; usually a markup slip in `docs/guide/en.md` (or `fr.md`). Re-run it by hand after "Guide screenshots".
   - "Pages build and deployment" red once: re-run the job; it is usually a transient GitHub error.
2. **Sign-in or "no access":** the person needs the app id (see CLAUDE.md) granted at access.imetrobert.com. Cloud plans need the passphrase (unrecoverable by design). A phone opened from the Home Screen may show an old version: reload in Safari.
3. **Wrong number in a result:** do not guess. Run `python3 scripts/test_tax.py`, then follow the "Tax numbers" recipe in `docs/common-edits.md`.
4. **English showing on the French page (Quebec only):** `python3 scripts/audit_french.py`, then the French gotchas in `docs/common-edits.md`.
5. **Site not loading or wrong address:** Settings > Pages (source `main`, custom domain from `CNAME`), then DNS CNAME to `imetrobert.github.io`.
6. Never put a real person's figures or a secret key in this repo (it is public).

## Taking over this repo (either builder)

**Where this differs from older text.** The app IS behind a sign-in (app id `retire-personal`, owner only). Saved plans can also go to the cloud, encrypted in the browser first. README lines saying it is not gated, that nothing is uploaded, or naming another app id are out of date. The "Build guide" and French lines above are for a planner with a guide or a French page; this planner is English only.

**Before any change**
1. Read `CLAUDE.md`, then `docs/RECENT.md`.
2. If a file is still waiting in `changes/`, say so and wait.
3. Nothing goes on main without the owner's approval.

**Every change** is one change file that also adds a dated `docs/HISTORY.md` line tagged with the builder, and updates any doc it makes out of date.

**A builder who cannot run commands** cannot run the checks above or try the page. Instead:
- Put the numeric check (known setup, expected figure from the official rule) in a `scripts/test_*.py` file in the same change file. The robot runs it and keeps nothing if it fails.
- Say plainly what was not looked at on screen (layout, phone view).

**A change file was not applied:** read the `.why.txt` note, open the current file, write a corrected change file.

**Undo a change that was applied:** open that commit on GitHub to see the old and new text, then send a change file that puts the old text back, with its own HISTORY line. Do not delete saved data or rename `csl_*` keys to do it.

**Outside this repo (only the owner can do these)**
- Access grants: access.imetrobert.com. Never grant anyone else to this app.
- Database: the saved-plans SQL lives in the `aiwithrobert-retireqc` repo; send the owner a prompt for the Supabase assistant.
- Yearly tax-rules draft: needs the repo secret `GEMINI_API_KEY`. Compare its pull request with the official tables before it is merged (`docs/feature-notes.md`, feature 20).

**Retiring a builder** happens only when the owner says so to one of them. The other then keeps the same record-keeping rules.
