#!/usr/bin/env python3
"""Require a complete AndroidJUnitRunner session for the public driving replay."""
import collections
import re
import subprocess
import sys
from pathlib import Path

RUNNER = "com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner"
DRIVING_SUITE = "com.drivemate.app.DmDrivingUiLabTest"


def validated_cases(log):
    if re.search(r"(?m)^(?:FAILURES!!!|INSTRUMENTATION_FAILED|INSTRUMENTATION_ABORTED)", log):
        raise ValueError("Android runner reported failure")
    cases = []
    case = {}
    totals = []
    for line in log.splitlines():
        record = re.fullmatch(r"INSTRUMENTATION_STATUS: (class|test|numtests)=(.+)", line)
        if record:
            case[record[1]] = record[2]
            continue
        end = re.fullmatch(r"INSTRUMENTATION_STATUS_CODE: (-?\d+)", line)
        if end:
            status = int(end[1])
            if status == 0:
                if not all(k in case for k in ("class", "test", "numtests")):
                    raise ValueError("Incomplete test identity")
                cases.append((case["class"], case["test"]))
                totals.append(int(case["numtests"]))
            elif status != 1:
                raise ValueError("A test failed, was skipped, or produced an unexpected status")
            case.clear()
    summary = re.findall(r"(?m)^OK \((\d+) tests?\)\s*$", log)
    terminal = re.findall(r"(?m)^INSTRUMENTATION_CODE: (-?\d+)\s*$", log)
    if (not cases or terminal != ["-1"] or summary != [str(len(cases))]
            or any(n != len(cases) for n in totals) or len(set(cases)) != len(cases)):
        raise ValueError("Android runner did not complete every reported test exactly once")
    return collections.Counter(cases)


def run(output, discovery=False):
    args = ["adb", "shell", "am", "instrument", "-w", "-r", "-e", "class", DRIVING_SUITE]
    if discovery:
        args += ["-e", "log", "true"]
    with output.open("w") as stream:
        subprocess.run(args + [RUNNER], stdout=stream, stderr=subprocess.STDOUT,
                       timeout=90 if discovery else 900, check=True)
    return validated_cases(output.read_text())


def main():
    target = Path(sys.argv[1])
    target.parent.mkdir(parents=True, exist_ok=True)
    discovered = run(target.with_name("discovered-instrumentation.txt"), discovery=True)
    actual = run(target)
    if actual != discovered or any(c != DRIVING_SUITE for c, _ in actual):
        raise ValueError("Executed driving tests differ from discovered tests")
    print(f"Verified {sum(actual.values())} driving replay test(s) against discovery.")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        raise SystemExit(f"Driving replay did not pass strict instrumentation checks: {exc}")
