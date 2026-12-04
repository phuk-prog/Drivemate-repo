#!/usr/bin/env python3
"""Bounded CI stages and APK-discovered Android tests, with durable progress evidence."""
import argparse
import collections
import json
import math
import os
from pathlib import Path
import queue
import re
import signal
import subprocess
import sys
import threading
import time

RUNNER = "com.drivemate.android.mapzoom.test/androidx.test.runner.AndroidJUnitRunner"


def annotation(kind, message):
    safe = str(message).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::{kind}::{safe}", flush=True)


def parse_instrumentation(text):
    """Require fresh runner completion, consistent totals and every test finishing successfully."""
    bundle, totals, started, passed, problems = {}, set(), [], [], []
    final = []
    for line in text.splitlines():
        line = line.rstrip("\r")
        if line.startswith("INSTRUMENTATION_STATUS: "):
            key, sep, value = line[len("INSTRUMENTATION_STATUS: "):].partition("=")
            if sep:
                bundle[key] = value
                if key == "numtests":
                    try:
                        totals.add(int(value))
                    except ValueError:
                        problems.append("Invalid test total")
        elif line.startswith("INSTRUMENTATION_STATUS_CODE:"):
            try:
                code = int(line.split(":", 1)[1])
            except ValueError:
                problems.append("Invalid test status")
                bundle = {}
                continue
            identity = (bundle.get("class", ""), bundle.get("test", ""))
            if code == 1:
                started.append(identity)
            elif code == 0:
                passed.append(identity)
            else:
                problems.append(f"Test status {code}: {'#'.join(identity)}")
            bundle = {}
        elif line.startswith("INSTRUMENTATION_CODE:"):
            final.append(line.split(":", 1)[1].strip())
    summary = re.findall(r"(?m)^OK \((\d+) tests?\)\s*$", text.replace("\r", ""))
    count = next(iter(totals)) if len(totals) == 1 else 0
    if count <= 0 or len(totals) != 1:
        problems.append("Missing, empty or inconsistent discovered suite")
    if final != ["-1"] or summary != [str(count)]:
        problems.append("Runner did not complete successfully")
    if len(started) != count or collections.Counter(started) != collections.Counter(passed):
        problems.append("Tests missing, skipped or incomplete")
    if any(not c or not m for c, m in started):
        problems.append("Missing test identity")
    if "FAILURES!!!" in text or "INSTRUMENTATION_FAILED" in text:
        problems.append("Instrumentation failure")
    if problems:
        raise ValueError("; ".join(problems))
    return started


def stop(process, owns_group=True):
    if owns_group or process.poll() is None:
        try:
            if owns_group:
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
        except ProcessLookupError:
            pass
        process.wait()


def stream(command, log, timeout, name, echo=False, heartbeat=45):
    """Drain output continuously; silent/hung adb cannot defeat the monotonic deadline."""
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    began = time.monotonic()
    owns_group = not os.environ.get("DRIVEMATE_CI_NESTED")
    child_env = dict(os.environ, DRIVEMATE_CI_NESTED="1")
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               text=True, encoding="utf-8", errors="replace", bufsize=1,
                               start_new_session=owns_group, env=child_env)
    lines = queue.Queue()

    def drain():
        try:
            for line in process.stdout:
                lines.put(line)
        finally:
            process.stdout.close()
            lines.put(None)

    threading.Thread(target=drain, daemon=True).start()
    current, last_report = "starting", began
    with log.open("w", encoding="utf-8") as output:
        try:
            while True:
                now = time.monotonic()
                if now - began > timeout:
                    raise TimeoutError(f"{name} exceeded {timeout:g}s; last test: {current}")
                if now - last_report >= heartbeat:
                    print(f"CI progress: {name} | {current} | {now-began:.0f}s elapsed", flush=True)
                    last_report = now
                try:
                    line = lines.get(timeout=min(1, max(.01, timeout - (now - began))))
                except queue.Empty:
                    continue
                if line is None:
                    break
                output.write(line)
                output.flush()
                if echo:
                    print(line, end="", flush=True)
                if line.startswith("INSTRUMENTATION_STATUS: test="):
                    current = line.partition("test=")[2].strip()
                    print(f"CI test: {name} | {current}", flush=True)
            code = process.wait(timeout=max(.01, timeout - (time.monotonic() - began)))
            if code:
                raise RuntimeError(f"{name} exited {code}; raw log: {log}")
        finally:
            stop(process, owns_group)
    return log.read_text(encoding="utf-8")


def report(name, state, began, detail, path):
    record = {"name": name, "status": state, "seconds": round(time.monotonic()-began, 2),
              "head_sha": os.environ.get("GITHUB_SHA", "local"), "detail": detail}
    Path(path).write_text(json.dumps(record, indent=2)+"\n")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write(f"\n- **{name}**: {state}, {record['seconds']}s. {detail}\n")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("stage", "instrument"))
    parser.add_argument("--name", required=True)
    parser.add_argument("--log", required=True)
    parser.add_argument("--timeout", type=float, default=900)
    parser.add_argument("--class", dest="selector")
    parser.add_argument("--extra", action="append", nargs=2, default=[])
    tokens = list(sys.argv[1:] if argv is None else argv)
    split = tokens.index("--") if "--" in tokens else len(tokens)
    args = parser.parse_args(tokens[:split])
    args.command = tokens[split+1:]
    signal.signal(signal.SIGTERM, lambda signum, frame: (_ for _ in ()).throw(KeyboardInterrupt()))
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", args.name) or not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("A safe stage name and positive deadline are required")
    log = Path(args.log)
    log.parent.mkdir(parents=True, exist_ok=True)
    record = log.with_suffix(log.suffix+".json")
    began = time.monotonic()
    print(f"::group::{args.name}", flush=True)
    report(args.name, "running", began, "Started", record)
    try:
        if args.kind == "stage":
            command = args.command[1:] if args.command[:1] == ["--"] else args.command
            if not command:
                raise ValueError("No stage command")
            stream(command, log, args.timeout, args.name, echo=True)
            detail = "Stage completed"
        else:
            if not args.selector or args.command or any(k in ("class", "log") for k, v in args.extra):
                raise ValueError("A class selector is required; class/log overrides are forbidden")
            command = ["adb", "shell", "am", "instrument", "-w", "-r"]
            for key, value in args.extra:
                command += ["-e", key, value]
            command += ["-e", "class", args.selector]
            discovery = stream(command+["-e", "log", "true", RUNNER], str(log)+".discovery",
                               min(90, args.timeout), args.name+"-discovery")
            expected = parse_instrumentation(discovery)
            print(f"CI discovered: {args.name} | {len(expected)} tests", flush=True)
            actual = parse_instrumentation(stream(command+[RUNNER], log, args.timeout, args.name))
            if collections.Counter(actual) != collections.Counter(expected):
                raise ValueError("Executed test identities differ from APK discovery")
            detail = f"All {len(actual)} discovered tests passed"
        report(args.name, "passed", began, detail, record)
        annotation("notice", f"{args.name}: {detail}")
        return 0
    except (Exception, KeyboardInterrupt) as failure:
        state = "cancelled" if isinstance(failure, KeyboardInterrupt) else "failed"
        report(args.name, state, began, str(failure), record)
        annotation("error", f"{args.name}: {failure}")
        if args.kind == "instrument":
            try:
                stream(["adb", "logcat", "-d", "-t", "300", "-s", "AndroidRuntime", "DriveMateRoute", "DriveMateGPU"],
                       str(log)+".logcat", 15, args.name+"-diagnostics")
            except Exception:
                pass
            for package in ("com.drivemate.android.mapzoom.test", "com.drivemate.android.mapzoom"):
                try:
                    subprocess.run(["adb", "shell", "am", "force-stop", package], timeout=10, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                except Exception:
                    pass
        return 1
    finally:
        print("::endgroup::", flush=True)


if __name__ == "__main__":
    sys.exit(main())
