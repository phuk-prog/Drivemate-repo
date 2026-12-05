#!/usr/bin/env python3
"""Summarise eta-accuracy.jsonl pulled from a device (adb exec-out run-as ... cat files/eta-accuracy.jsonl).

Prints trip count, median signed error and p50/p95 of absolute ETA error in percent. Network-free.
Usage: eta_report.py FILE [--json]
"""
import json, math, sys


def load(path):
    rows = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line.startswith("{"):
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r.get("error_pct"), (int, float)):
                rows.append(r)
    return rows


def percentile(values, p):
    if not values:
        return None
    a = sorted(abs(v) for v in values)
    rank = math.ceil(p / 100.0 * len(a))
    return a[max(0, min(len(a) - 1, rank - 1))]


def report(rows):
    errs = [r["error_pct"] for r in rows]
    signed = sorted(errs)
    median = signed[len(signed) // 2] if signed else None
    return {"trips": len(rows), "median_signed_error_pct": median,
            "p50_abs_error_pct": percentile(errs, 50), "p95_abs_error_pct": percentile(errs, 95),
            "note": "positive = arrived later than predicted; simulated or real drives as recorded, not road-validated"}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    out = report(load(argv[1]))
    print(json.dumps(out, indent=1) if "--json" in argv else "\n".join(f"{k}: {v}" for k, v in out.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
