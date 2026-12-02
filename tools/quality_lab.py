#!/usr/bin/env python3
"""DriveMate quality laboratory: validate the knowledge base and render its status page.

Records (docs/quality-lab/):
  inventory.json  every feature: components, status, evidence, weaknesses, competitor rating, next step
  modules.json    lab modules (the 43 requested specialist roles + additions) mapped to real tests/workflows
  backlog.json    improvement items with transparent scores
  scenarios.json  difficult-road and junction library (owner instruction section 39)

Rules enforced (from the owner's master instruction):
  - status is one of the eight classes; "excellent"/"good" need at least one piece of evidence;
  - a competitor rating of "superior" or "equal" needs a measurement (benchmark or device evidence);
  - every evidence/implementation path must exist in this repository (Drivemate-map paths are prefixed
    "Drivemate-map:" and checked only when that checkout is given with --map-repo);
  - every app component named must be an existing class;
  - backlog scores are integers 0-3 (complexity/risk 1-3); safety-critical items rank first;
  - a scenario counts as verified only with who/when/source, a data source and a test that runs it.

  python3 tools/quality_lab.py --check            validate only (CI)
  python3 tools/quality_lab.py --write            validate and rewrite docs/quality-lab/STATUS.md
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "docs" / "quality-lab"
APP = ROOT / "app" / "src" / "main" / "java" / "com" / "drivemate" / "app"
STATUSES = ("excellent", "good", "adequate", "poor", "broken", "incomplete", "missing", "unverified")
RATINGS = ("superior", "equal", "inferior", "missing", "not-applicable", "insufficient-evidence")
MEASURED = ("device", "benchmark", "owner-drive")
KINDS = ("unit", "device", "benchmark", "ci", "owner-drive")
MODULE_STATUS = ("exists", "partial", "missing")
MODULE_KINDS = ("deterministic", "agent", "manual")
SCORE_KEYS = ("safety", "accuracy", "user_benefit", "frequency", "competitive", "evidence", "complexity", "risk")


def priority(scores):
    """Transparent priority: weighted benefit, discounted by weak evidence, divided by effort and risk."""
    s = scores
    benefit = 3 * s["safety"] + 2 * s["accuracy"] + 2 * s["user_benefit"] + s["frequency"] + s["competitive"]
    confidence = 0.5 + s["evidence"] / 6.0          # 0.5 (no evidence) .. 1.0 (strong evidence)
    effort = s["complexity"] + s["risk"] / 2.0
    return round(benefit * confidence / effort, 2)


def ordered(items):
    """Safety-critical first (independent of score), then by priority, then id for stability."""
    return sorted(items, key=lambda i: (not i["safety_critical"], -priority(i["scores"]), i["id"]))


def _path_ok(ref, map_repo):
    if ref.startswith("Drivemate-map:"):
        return map_repo is None or (map_repo / ref.split(":", 1)[1]).exists()
    if ref.startswith("Drivemate-apk:"):
        return True                                   # APK build/release workflows live in phuk-prog/Drivemate-apk
    if ref.startswith("#") or " " in ref or ref.startswith("Drivemate-map#"):
        return True                                   # a PR/issue number or a described observation
    return (ROOT / ref).exists()


def validate_scenarios(scen, map_repo=None):
    errors, ids = [], set()
    for sc in scen.get("scenarios", []):
        sid = sc.get("id", "?")
        if sid in ids:
            errors.append(f"{sid}: duplicate scenario id")
        ids.add(sid)
        for key in ("title", "kind", "location", "expected_behaviour", "known_failures"):
            if key not in sc:
                errors.append(f"{sid}: missing {key}")
        if not sc.get("expected_behaviour"):
            errors.append(f"{sid}: needs expected behaviour")
        v = sc.get("verified")
        if v:
            if not all(v.get(k) for k in ("by", "date", "source")):
                errors.append(f"{sid}: verified needs by/date/source")
            if not sc.get("data_source") or not sc["data_source"].get("date"):
                errors.append(f"{sid}: verified scenario needs a dated data source")
            if not sc.get("runs_in"):
                errors.append(f"{sid}: verified scenario needs a test that runs it")
        if sc.get("runs_in") and not _path_ok(sc["runs_in"].split("#")[0], map_repo):
            errors.append(f"{sid}: test path missing: {sc['runs_in']}")
    return errors


def validate(inv, mods, backlog, map_repo=None):
    errors = []
    ids = set()
    for f in inv["features"]:
        fid = f.get("id", "?")
        if fid in ids:
            errors.append(f"{fid}: duplicate id")
        ids.add(fid)
        for key in ("area", "name", "components", "how", "status", "evidence", "weaknesses", "competitor", "next"):
            if key not in f:
                errors.append(f"{fid}: missing {key}")
        if f.get("status") not in STATUSES:
            errors.append(f"{fid}: status {f.get('status')!r} not one of {STATUSES}")
        ev = f.get("evidence", [])
        if f.get("status") in ("excellent", "good") and not ev:
            errors.append(f"{fid}: '{f['status']}' needs evidence")
        for e in ev:
            if e.get("kind") not in KINDS:
                errors.append(f"{fid}: evidence kind {e.get('kind')!r}")
            if not _path_ok(e.get("ref", ""), map_repo):
                errors.append(f"{fid}: evidence path missing: {e.get('ref')}")
        for c in f.get("components", []):
            if not (APP / f"{c}.java").exists():
                errors.append(f"{fid}: component {c} is not an app class")
        comp = f.get("competitor", {})
        if comp.get("ours") not in RATINGS:
            errors.append(f"{fid}: competitor rating {comp.get('ours')!r}")
        if comp.get("ours") in ("superior", "equal") and not any(e.get("kind") in MEASURED for e in ev):
            errors.append(f"{fid}: '{comp['ours']}' rating needs a measurement (device/benchmark/owner-drive evidence)")
    for m in mods["modules"]:
        tag = f"module {m.get('n')}"
        if m.get("status") not in MODULE_STATUS or m.get("kind") not in MODULE_KINDS:
            errors.append(f"{tag}: bad status/kind")
        if m.get("status") == "exists" and not m.get("implementation") and m.get("kind") != "agent":
            errors.append(f"{tag}: 'exists' needs an implementation reference")
        for ref in m.get("implementation", []):
            if not _path_ok(ref, map_repo):
                errors.append(f"{tag}: implementation path missing: {ref}")
        for key in ("inputs", "outputs", "success"):
            if not m.get(key):
                errors.append(f"{tag}: missing {key}")
    bids = set()
    for item in backlog["items"]:
        bid = item.get("id", "?")
        if bid in bids:
            errors.append(f"{bid}: duplicate id")
        bids.add(bid)
        if item.get("feature") not in ids:
            errors.append(f"{bid}: unknown feature {item.get('feature')!r}")
        s = item.get("scores", {})
        for k in SCORE_KEYS:
            v = s.get(k)
            lo = 1 if k in ("complexity", "risk") else 0
            if not isinstance(v, int) or not lo <= v <= 3:
                errors.append(f"{bid}: score {k}={v!r} not an integer {lo}-3")
        if not item.get("acceptance_test"):
            errors.append(f"{bid}: needs an acceptance test")
        if item.get("status", "open") not in ("open", "in-progress", "done"):
            errors.append(f"{bid}: status {item.get('status')!r}")
    return errors


def render(inv, mods, backlog, scen=None):
    from collections import Counter
    feats = inv["features"]
    out = ["# DriveMate quality laboratory: status", "",
           f"Generated by `tools/quality_lab.py --write` from inventory.json, modules.json and backlog.json "
           f"(updated {inv['updated']}, app {inv['app_version']}). Do not edit by hand.", "",
           "## Feature inventory", ""]
    counts = Counter(f["status"] for f in feats)
    out.append("Classes: " + ", ".join(f"{s} {counts[s]}" for s in STATUSES if counts[s]) + f" (total {len(feats)}).")
    rc = Counter(f["competitor"]["ours"] for f in feats)
    out += ["", "Competitive position (only measured comparisons count): "
            + ", ".join(f"{r} {rc[r]}" for r in RATINGS if rc[r]) + ".", ""]
    out += ["| Area | Feature | Status | vs strongest competitor | Evidence | Next |", "|---|---|---|---|---|---|"]
    for f in sorted(feats, key=lambda f: (f["area"], f["id"])):
        ev = len(f["evidence"])
        out.append(f"| {f['area']} | {f['name']} | {f['status']} | {f['competitor']['ours']} ({f['competitor']['strongest']}) "
                   f"| {ev} | {f['next'] or '-'} |")
    out += ["", "## Prioritised backlog", "",
            "Priority = (3·safety + 2·accuracy + 2·user benefit + frequency + competitive) × (0.5 + evidence/6) "
            "÷ (complexity + risk/2). Safety-critical items are listed first regardless of score.", "",
            "| # | Item | Safety-critical | Priority | Status | Acceptance test |", "|---|---|---|---|---|---|"]
    live = [i for i in backlog["items"] if i.get("status") != "done"]
    for i in ordered(live):
        out.append(f"| {i['id']} | {i['title']} | {'yes' if i['safety_critical'] else ''} | {priority(i['scores'])} "
                   f"| {i.get('status', 'open')} | {i['acceptance_test']} |")
    done = [i for i in backlog["items"] if i.get("status") == "done"]
    if done:
        out += ["", "Done: " + "; ".join(f"{i['id']} {i['title']} ({i['why'].split('; ')[-1]})" for i in done) + "."]
    if scen and scen.get("scenarios"):
        sc = scen["scenarios"]
        out += ["", "## Difficult-road and junction library", "",
                f"{len(sc)} scenarios, {sum(1 for x in sc if x.get('verified'))} verified and running in tests; "
                "the rest are planned and must not be treated as verified.", "",
                "| Id | Scenario | Kind | Verified | Runs in |", "|---|---|---|---|---|"]
        for x in sc:
            v = x.get("verified")
            out.append(f"| {x['id']} | {x['title']} | {x['kind']} | {(v['date'] + ' (' + v['by'] + ')') if v else 'planned'} "
                       f"| {x.get('runs_in') or '-'} |")
    mc = Counter(m["status"] for m in mods["modules"])
    out += ["", "## Lab modules", "",
            f"{len(mods['modules'])} modules: exists {mc['exists']}, partial {mc['partial']}, missing {mc['missing']}. "
            "Deterministic tests are preferred to AI agents wherever they are more reliable.", "",
            "| # | Module | Kind | Status | Success criterion | Schedule |", "|---|---|---|---|---|---|"]
    for m in mods["modules"]:
        out.append(f"| {m['n']} | {m['name']} | {m['kind']} | {m['status']} | {m['success']} | {m['schedule']} |")
    return "\n".join(out) + "\n"


def load():
    return (json.loads((LAB / "inventory.json").read_text()), json.loads((LAB / "modules.json").read_text()),
            json.loads((LAB / "backlog.json").read_text()))


def load_scenarios():
    f = LAB / "scenarios.json"
    return json.loads(f.read_text()) if f.exists() else {"scenarios": []}


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    p.add_argument("--write", action="store_true")
    p.add_argument("--map-repo", type=Path)
    a = p.parse_args(argv)
    inv, mods, backlog = load()
    scen = load_scenarios()
    errors = validate(inv, mods, backlog, a.map_repo) + validate_scenarios(scen, a.map_repo)
    for e in errors:
        print("ERROR", e)
    if errors:
        return 1
    text = render(inv, mods, backlog, scen)
    status = LAB / "STATUS.md"
    if a.write:
        status.write_text(text)
    elif status.exists() and status.read_text() != text:
        print("ERROR STATUS.md is out of date: run tools/quality_lab.py --write")
        return 1
    print(f"Quality lab OK: {len(inv['features'])} features, {len(mods['modules'])} modules, "
          f"{len(backlog['items'])} backlog items, {len(scen['scenarios'])} scenarios")
    return 0


if __name__ == "__main__":
    sys.exit(main())
