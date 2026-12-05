#!/usr/bin/env python3
"""Draft next year's tax rules with free Gemini (Google search on) and open a pull request for Robert to review.

Same file in all three planner repos. Run by .github/workflows/tax-rules-draft.yml (December 12, January 12, or
by hand). Nothing changes for users until the pull request is merged.

1. Reads the built-in rules (getDefaultTaxRules) and the planner's own update prompt (buildUpdatePrompt) from
   index.html with Node, so the request is the exact one users paste by hand.
2. Asks Gemini (with Google search) for the figures plus an official source link per field. Models are tried in
   order (MODELS below, or TAX_DRAFT_MODEL to force one); a busy answer (429/500/503) waits a minute and tries again.
3. Checks the answer: every field present with the same shape, taxYear is this year or next, rates between 0
   and 1, dollar amounts within -10% / +20% of today's values. Anything odd stops the run with a plain message.
4. If any figure changed: writes the new values into index.html (getDefaultTaxRules, verifiedDate, taxYear in the
   prompt example) and into the independent copy at the top of scripts/test_tax.py, runs test_tax.py, and writes
   tax-rules-draft.md (old value, new value, change, source) used as the pull request text.
Exit codes: 0 = pull request material written or nothing to change (see the last line), 1 = stopped, nothing written.
"""
import json, os, re, subprocess, sys, time, urllib.error, urllib.request, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")
TEST = os.path.join(ROOT, "scripts", "test_tax.py")
OUT = os.path.join(ROOT, "tax-rules-draft.md")
# The blog's model scout (imetrobert.github.io blog/model-config.json, "order") lists what answers on this key today;
# these are the fallbacks. All three planners share one key, so their schedules are an hour apart.
MODELS = [m for m in [os.environ.get("TAX_DRAFT_MODEL", "")] if m] or ["gemini-2.5-flash", "gemini-2.5-flash-lite"]
CONFIG = "https://raw.githubusercontent.com/imetrobert/imetrobert.github.io/main/blog/model-config.json"

NODE = r"""
const fs = require('fs'); const s = fs.readFileSync(process.argv[1], 'utf8');
function pick(name) { const i = s.indexOf('function ' + name + '('); if (i < 0) throw new Error('missing ' + name);
  let d = 0, j = s.indexOf('{', s.indexOf(')', i));
  for (let k = j; k < s.length; k++) { if (s[k] === '{') d++; else if (s[k] === '}') { d--; if (!d) return s.slice(i, k + 1); } } }
eval(pick('getDefaultTaxRules')); eval(pick('buildUpdatePrompt'));
const r = getDefaultTaxRules();
process.stdout.write(JSON.stringify({ rules: r, prompt: buildUpdatePrompt() }, (k, v) => v === Infinity ? null : v));
"""

# index.html key -> scripts/test_tax.py key (scalars); brackets handled separately
TEST_MAP = {"fedBpaFull": "fed_bpa_full", "fedBpaReduced": "fed_bpa_min", "fedBpaPhaseStart": "fed_bpa_start",
            "fedBpaPhaseEnd": "fed_bpa_end", "fedCreditRate": "fed_credit_rate", "fedAgeAmountMax": "fed_age_max",
            "fedAgeAmountThreshold": "fed_age_thresh", "fedAgeAmountReductionRate": "fed_age_rate",
            "fedPensionAmountMax": "fed_pension_max", "qcAbatementRate": "qc_abatement", "qcBpa": "qc_bpa",
            "qcCreditRate": "qc_credit_rate", "qcAgeAmount": "qc_age", "qcRetirementIncomeAmount": "qc_retire",
            "qcAloneAmount": "qc_alone", "qcSeniorReductionThreshold": "qc_red_thresh", "qcSeniorReductionRate": "qc_red_rate",
            "onBpa": "on_bpa", "onCreditRate": "on_credit_rate", "onAgeAmount": "on_age", "onPensionIncomeAmount": "on_pension",
            "onSeniorReductionThreshold": "on_red_thresh", "onSeniorReductionRate": "on_red_rate",
            "onTaxReductionBasic": "on_reduction", "onSurtaxThreshold1": "on_surtax1", "onSurtaxThreshold2": "on_surtax2",
            "oasClawbackThreshold": "oas_threshold", "oasClawbackRate": "oas_rate"}
BRACKETS_MAP = {"fedBrackets": "fed_brackets", "qcBrackets": "qc_brackets", "onBrackets": "on_brackets"}


def stop(msg):
    print("STOPPED: " + msg)
    if os.environ.get("GITHUB_ACTIONS"):  # also as a GitHub annotation: the red-run page always shows it
        print("::error::STOPPED: " + msg[:900])
    sys.exit(1)


def current():
    out = subprocess.run(["node", "-e", NODE, INDEX], capture_output=True, text=True)
    if out.returncode:
        stop("could not read the rules from index.html: " + out.stderr[-300:])
    return json.loads(out.stdout)


def models():
    """The scout's current order first (when reachable), then the fallbacks; never twice the same."""
    order = []
    if not os.environ.get("TAX_DRAFT_MODEL"):
        try:
            order = json.loads(urllib.request.urlopen(CONFIG, timeout=20).read()).get("order", [])
        except Exception:
            pass
    return list(dict.fromkeys([m for m in order if isinstance(m, str) and m.startswith("gemini")] + MODELS))


def ask_gemini(prompt):
    if os.environ.get("TAX_DRAFT_ANSWER"):          # offline test: a saved answer instead of a live request
        return json.load(open(os.environ["TAX_DRAFT_ANSWER"], encoding="utf-8"))
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        stop("no GEMINI_API_KEY secret in this repository. Add it (Settings, Secrets and variables, Actions, "
             "New repository secret, name GEMINI_API_KEY, same value as the blog repo) and run again.")
    prompt += ('\n\nAlso add one more key to the same JSON object: "_sources", an object mapping each field name '
               'you changed or confirmed to the official page (canada.ca, revenuquebec.ca, ontario.ca, '
               'retraitequebec.gouv.qc.ca, osfi-bsif.gc.ca) where the figure is published.')
    body = {"contents": [{"role": "user", "parts": [{"text": prompt}]}], "tools": [{"google_search": {}}],
            "generationConfig": {"temperature": 0.1}}
    res, last = None, ""
    for model in models():
        for attempt in range(3):
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            try:
                res = json.loads(urllib.request.urlopen(req, timeout=180).read())
                print(f"Answered by {model}.")
                break
            except urllib.error.HTTPError as e:
                last = f"{model}: HTTP {e.code}"
                if e.code in (429, 500, 503) and attempt < 2:
                    print(f"{last}, waiting a minute and trying again."); time.sleep(65); continue
                break  # 404 (model gone), 403 or still busy: try the next model
            except Exception as e:
                last = f"{model}: {str(e)[:150]}"; break
        if res is not None:
            break
    if res is None:
        stop(f"Gemini did not answer ({last}). HTTP 429 = today's free quota is used: run the workflow again tomorrow "
             "(Actions > Tax rules draft (free AI) > Run workflow).")
    text = "".join(p.get("text", "") for c in res.get("candidates", []) for p in c.get("content", {}).get("parts", []))
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S) or re.search(r"(\{.*\})", text, re.S)
    if not m:
        stop("Gemini's answer had no JSON block.")
    try:
        return json.loads(m.group(1))
    except Exception as e:
        stop(f"Gemini's JSON could not be read ({e}).")


def check(cur, new):
    """Returns (field, problem) pairs."""
    problems = []
    year = datetime.date.today().year
    ty = new.get("taxYear")
    if not isinstance(ty, int) or ty not in (year, year + 1):
        problems.append(('taxYear', f'taxYear is {ty!r}, expected {year} or {year + 1}'))
    for k, v in cur.items():
        if k in ("verifiedDate",):
            continue
        n = new.get(k)
        if n is None:
            problems.append((k, f"{k} is missing"))
            continue
        if isinstance(v, list) and v and isinstance(v[0], dict):
            if not isinstance(n, list) or len(n) != len(v):
                problems.append((k, f"{k} should have {len(v)} brackets"))
                continue
            for a, b in zip(v, n):
                if not isinstance(b, dict) or not isinstance(b.get("rate"), (int, float)) or not 0 < b["rate"] < 1:
                    problems.append((k, f"{k}: a bracket rate is invalid"))
                if a.get("upTo") is not None and isinstance(b.get("upTo"), (int, float)) and not 0.9 * a["upTo"] <= b["upTo"] <= 1.2 * a["upTo"]:
                    problems.append((k, f"{k}: bracket {a['upTo']} -> {b['upTo']} is a suspicious jump"))
        elif isinstance(v, dict):
            if not isinstance(n, dict) or set(n) != set(v):
                problems.append((k, f"{k} should have the same entries"))
        elif isinstance(v, list):
            if not isinstance(n, list) or len(n) != len(v):
                problems.append((k, f"{k} should be a list of {len(v)}"))
        elif isinstance(v, (int, float)):
            if not isinstance(n, (int, float)):
                problems.append((k, f"{k} is not a number"))
            elif v < 1:
                if not 0 <= n < 1:
                    problems.append((k, f"{k} = {n} is not a rate between 0 and 1"))
                elif v and abs(n - v) / v > 0.25:
                    problems.append((k, f"{k}: {v} -> {n} is a suspicious jump"))
            elif not 0.9 * v <= n <= 1.2 * v:
                problems.append((k, f"{k}: {v} -> {n} is outside -10%..+20%"))
    return problems


def num(x):
    return repr(int(x)) if float(x).is_integer() and abs(x) >= 1 else repr(float(x))


def patch_index(s, cur, new, today):
    changes = []
    start = s.index("function getDefaultTaxRules()")
    end = s.index("\n    }\n", start)
    block = s[start:end]
    orig = block
    for k, v in cur.items():
        n = new.get(k)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and n != v:
            block, c = re.subn(rf"(\n\s+{k}:\s*)[-0-9.e]+", lambda m: m.group(1) + num(n), block, count=1)
            if c: changes.append((k, v, n))
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            m = re.search(rf"\n\s+{k}:\s*\[(.*?)\]", block, re.S)
            inner = m.group(1)
            items = re.findall(r"\{\s*upTo:\s*([^,]+),\s*rate:\s*([0-9.]+)\s*\}", inner)
            newinner = inner
            for (ou, orate), a, b in zip(items, v, new[k]):
                nu = "Infinity" if b.get("upTo") is None else num(b["upTo"])
                newinner = newinner.replace(f"{{ upTo: {ou}, rate: {orate} }}", f"{{ upTo: {nu}, rate: {num(b['rate'])} }}", 1)
                if (a.get("upTo"), a["rate"]) != (b.get("upTo"), b["rate"]):
                    changes.append((k, f"{a.get('upTo')} @ {a['rate']}", f"{b.get('upTo')} @ {b['rate']}"))
            block = block.replace(inner, newinner, 1)
        elif isinstance(v, dict):
            for age, rate in v.items():
                nr = new[k].get(age)
                if nr is not None and nr != rate:
                    block = re.sub(rf'"{age}":\s*{re.escape(repr(rate))}', f'"{age}": {num(nr)}', block, count=1)
                    changes.append((f"{k}[{age}]", rate, nr))
        elif isinstance(v, list) and n != v:
            block = re.sub(rf"(\n\s+{k}:\s*)\[[^\]]*\]", lambda m: m.group(1) + "[" + ", ".join(num(x) for x in n) + "]", block, count=1)
            changes.append((k, v, n))
    block = re.sub(r'verifiedDate: "[^"]*"', f'verifiedDate: "{today}"', block, count=1)
    s = s.replace(orig, block, 1)
    s = re.sub(r'(  "taxYear": )\d{4}(,)', rf"\g<1>{new['taxYear']}\2", s, count=1)
    return s, changes


def patch_test(t, cur, new):
    for k, tk in TEST_MAP.items():
        if k in new and k in cur and new[k] != cur[k]:
            t = re.sub(rf"(\b{tk}=)[-0-9.e]+", lambda m: m.group(1) + num(new[k]), t, count=1)
    for k, tk in BRACKETS_MAP.items():
        if k in new and k in cur and new[k] != cur[k]:
            tup = ", ".join(f"({'INF' if b.get('upTo') is None else num(b['upTo'])}, {num(b['rate'])})" for b in new[k])
            t = re.sub(rf"(\b{tk}=)\[[^\]]*\]", lambda m: m.group(1) + "[" + tup + "]", t, count=1)
    t = re.sub(r"(# -+ )\d{4}( PARAMETERS)", rf"\g<1>{new['taxYear']}\2", t, count=1)
    return t


def main():
    data = current()
    cur, prompt = data["rules"], data["prompt"]
    new = ask_gemini(prompt)
    problems = check(cur, new)
    bad = dict(problems)
    if "taxYear" in bad or len(bad) > len(cur) // 3:
        stop("the answer did not pass the checks, nothing was changed: " + "; ".join(m for _, m in problems[:12]))
    for k in bad:  # a few odd fields: keep today's value for those and list them for a hand check
        new[k] = cur[k]
    kept = "".join(f"\n- `{k}`: {m}" for k, m in problems)
    today = datetime.date.today().isoformat()
    s = open(INDEX, encoding="utf-8").read()
    s2, changes = patch_index(s, cur, new, today)
    if not changes:
        print("NOTHING TO CHANGE: the built-in rules already match the figures found.")
        return 0
    open(INDEX, "w", encoding="utf-8").write(s2)
    t_old = open(TEST, encoding="utf-8").read()
    t_new = patch_test(t_old, cur, new)
    if len(t_new) < 0.9 * len(t_old):
        stop("updating scripts/test_tax.py went wrong; nothing was changed.")
    open(TEST, "w", encoding="utf-8").write(t_new)
    t = subprocess.run([sys.executable, TEST], capture_output=True, text=True, cwd=ROOT)
    srcs = new.get("_sources") or {}
    rows = "\n".join(f"| `{k}` | {o} | {n} | {('%+.1f%%' % ((n - o) / o * 100)) if isinstance(o, (int, float)) and isinstance(n, (int, float)) and o else ''} | {srcs.get(k.split('[')[0], '')} |"
                     for k, o, n in changes)
    body = f"""Automatic draft of the **{new['taxYear']}** tax rules (Gemini with Google search, {today}). **Nothing changes for users until you merge.**

How to review on your phone: open two or three of the source links and check the new value appears on the page. If anything looks wrong, close this pull request without merging and use the manual paste update instead (Menu, Tax & benefit rules).

| Field | Now | Proposed | Change | Official source |
|---|---|---|---|---|
{rows}

Tax test (scripts/test_tax.py, updated with the same figures): **{'PASS' if t.returncode == 0 else 'FAIL'}**
{'' if t.returncode == 0 else chr(10) + '```' + chr(10) + (t.stdout + t.stderr)[-1500:] + chr(10) + '```'}

{('**Not changed by this draft** (the answer for these failed the sanity check, so today\'s value is kept; check them by hand in the official tables):' + kept + chr(10) + chr(10)) if kept else ''}Also check: January checklist in the hub (docs/JANUARY-CHECKLIST.md); figures not in this list (GIS and benefit amounts added later) follow the same rule.
"""
    open(OUT, "w", encoding="utf-8").write(body)
    print(f"DRAFT READY: {len(changes)} figure(s) changed; tax test {'PASS' if t.returncode == 0 else 'FAIL'}"
          + (f"; {len(bad)} field(s) kept for a hand check: {', '.join(bad)}." if bad else "."))
    return 0


if __name__ == "__main__":
    sys.exit(main())
