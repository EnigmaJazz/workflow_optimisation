#!/usr/bin/env python3
"""Plan comparison gate (D17): does Tier 3's draft differ from Tier 2's plan?

One TypeSafe "jev-latest" request with five noul questions (stages, components,
risk items, scope, design decision). Code decides:
  every noul < 0.3                       -> verdict "same" (exit 0)
  any noul >= 0.3, or any failure        -> verdict "read" (exit 10)
Usage errors exit 2. The 0.3 threshold is provisional until calibrated.

Input-size check (no API call when it fails): tokens are an ESTIMATE,
ceil(chars / 4). State plus any one question must be <= 32000 tokens, and
state plus all questions <= 64000; otherwise verdict "read", reason
"input_too_large". Unsure routes to reading (D22).

Stdlib only. No network in tests: main(post=...) injects the HTTP function.
"""
import argparse
import json
import math
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

URL = "https://api.typesafe.ai/v1/systemone"
MODEL = "jev-latest"
THRESHOLD = 0.3  # provisional until calibration
TIMEOUT = 30
LIMIT_ONE = 32000
LIMIT_ALL = 64000
DEFAULT_LOG = "~/orca/plan-drafts/compare-log.tsv"


def _q(instructions, true, false):
    return {"type": "noul", "instructions": instructions, "criteria": {"true": true, "false": false}}


QUESTIONS = {
    "stages": _q(
        "Do `tier2_plan` and `draft` split the work into different stages, or into a different order?",
        "The stages differ, or the same steps run in a different order",
        "Both plans have the same stages in the same order"),
    "components": _q(
        "Do `tier2_plan` and `draft` touch different components, files or repositories?",
        "One plan changes a component, file or repository that the other does not",
        "Both plans touch the same components"),
    "risks": _q(
        "Do `tier2_plan` and `draft` carry different risk items?",
        "One plan names a risk, threat or failure mode that the other omits",
        "Both plans carry the same risk items"),
    "scope": _q(
        "Do `tier2_plan` and `draft` differ in scope, so that one includes work the other omits?",
        "One plan includes work that the other plan leaves out",
        "Both plans cover the same work"),
    "design": _q(
        "Do `tier2_plan` and `draft` disagree on a design decision?",
        "They choose different approaches, interfaces or data shapes for the same problem",
        "They make the same design decisions"),
}


def est_tokens(text):
    return math.ceil(len(text) / 4)


def build_request(plan, draft):
    return {"model": MODEL, "state": {"tier2_plan": plan, "draft": draft}, "questions": QUESTIONS}


def size_check(plan, draft):
    state = est_tokens(plan) + est_tokens(draft)
    qs = [est_tokens(json.dumps(q)) for q in QUESTIONS.values()]
    one, total = state + max(qs), state + sum(qs)
    return {"tokens_estimate": total, "ok": one <= LIMIT_ONE and total <= LIMIT_ALL}


def post_json(url, key, body, timeout):
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(), method="POST",
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def compare(plan, draft, key, post):
    size = size_check(plan, draft)
    out = {"schema": "plan-compare/v1", "verdict": "read", "reason": "", "nouls": {},
           "tokens_estimate": size["tokens_estimate"]}
    if not size["ok"]:
        out["reason"] = "input_too_large"
        return out
    if not key:
        out["reason"] = "no_key"
        return out
    try:
        answers = post(URL, key, build_request(plan, draft), TIMEOUT).get("answers", {})
    except Exception as e:  # any failure routes to reading
        out["reason"] = "api_failure"
        out["error"] = type(e).__name__
        return out
    nouls = {}
    for name in QUESTIONS:
        v = (answers.get(name) or {}).get("noul") if isinstance(answers, dict) else None
        if isinstance(v, bool) or not isinstance(v, (int, float)):
            out["reason"] = "missing_answer"
            out["nouls"] = nouls
            return out
        nouls[name] = v
    out["nouls"] = nouls
    if all(v < THRESHOLD for v in nouls.values()):
        out["verdict"], out["reason"] = "same", "all_below_threshold"
    else:
        out["reason"] = "difference_or_unsure"
    return out


def read(path):
    return Path(path).expanduser().read_text()


def log_line(path, plan_path, draft_path, res):
    p = Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a") as f:
        f.write("\t".join([datetime.now(timezone.utc).isoformat(), str(plan_path), str(draft_path),
                           res["verdict"], json.dumps(res["nouls"])]) + "\n")


def main(argv=None, post=post_json):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("plan", nargs="?")
    ap.add_argument("draft", nargs="?")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-log", action="store_true")
    ap.add_argument("--log", default=DEFAULT_LOG)
    ap.add_argument("--calibrate", metavar="PAIRS_TSV")
    ap.add_argument("--yes-send", action="store_true",
                    help="consent to send plan text to TypeSafe (required by --calibrate)")
    try:
        a = ap.parse_args(argv)
    except SystemExit:
        return 2
    key = os.environ.get("TYPESAFE_API_KEY", "")
    try:
        if a.calibrate:
            if not a.yes_send:
                print("refused: --calibrate sends plan text to TypeSafe; pass --yes-send "
                      "only with the owner's data consent", file=sys.stderr)
                return 2
            rows = [r.split("\t") for r in Path(a.calibrate).expanduser().read_text().splitlines() if r.strip()]
            if any(len(r) != 3 or r[2] not in ("same", "read") for r in rows):
                print("bad pairs file: need plan<TAB>draft<TAB>same|read", file=sys.stderr)
                return 2
            agree, detail = 0, []
            for pp, dp, exp in rows:
                res = compare(read(pp), read(dp), key, post)
                agree += res["verdict"] == exp
                detail.append({"plan": pp, "draft": dp, "expected": exp,
                               "verdict": res["verdict"], "nouls": res["nouls"]})
                if not a.no_log:
                    log_line(a.log, pp, dp, res)
            print(json.dumps({"rows": len(rows), "agree": agree, "detail": detail}))
            return 0
        if not a.plan or not a.draft:
            ap.print_usage(sys.stderr)
            return 2
        plan, draft = read(a.plan), read(a.draft)
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.dry_run:
        size = size_check(plan, draft)
        print(json.dumps({"dry_run": True, "request": build_request(plan, draft), **size}))
        return 0
    res = compare(plan, draft, key, post)
    if not a.no_log:
        log_line(a.log, a.plan, a.draft, res)
    print(json.dumps(res))
    return 0 if res["verdict"] == "same" else 10


if __name__ == "__main__":
    sys.exit(main())
