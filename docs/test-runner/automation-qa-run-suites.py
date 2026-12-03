#!/usr/bin/env python3
"""Run every tools/test_*.py suite in its own process and record per-test outcomes as JSON.

QA automation harness for the full test cycle (cases AU-01/AU-03). Each suite runs in a fresh
`unittest` process through docs/test-runner/automation-qa-suite-result.py, so an import error or
crash in one suite cannot hide another suite's result:

    python3 docs/test-runner/automation-qa-run-suites.py --out <json> --logdir <dir>

Runs set PYTHONDONTWRITEBYTECODE=1 (no __pycache__ inside the checkout) and keep the verbose
unittest log outside the checkout. --repeat N re-runs each suite N times for flakiness checks.
Exit status is the number of suite runs that did not pass.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
TOOLS = REPO / "tools"
RESULT_RUNNER = Path(__file__).resolve().parent / "automation-qa-suite-result.py"


def suites() -> list[str]:
    return sorted(p.name for p in TOOLS.glob("test_*.py"))


def run_suite(name: str, logdir: Path, run_index: int, timeout: int) -> dict:
    cmd = [sys.executable, str(RESULT_RUNNER), "--pattern", name, "--start", "tools"]
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONPATH", None)
    started = time.time()
    timed_out = False
    try:
        proc = subprocess.run(cmd, cwd=str(REPO), env=env, capture_output=True, text=True,
                              timeout=timeout, errors="replace")
        stdout, stderr, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = _as_text(exc.stdout)
        stderr = _as_text(exc.stderr) + f"\n[HARNESS] killed after {timeout}s timeout\n"
        code = None
    elapsed = round(time.time() - started, 3)

    log = logdir / f"{name[:-3]}-run{run_index}.log"
    log.write_text(f"$ {' '.join(cmd)}  (cwd={REPO})\n\n{stderr}", encoding="utf-8")

    summary: dict = {}
    for line in stdout.splitlines():
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            summary = json.loads(line)
    if not summary:
        summary = {"pattern": name, "testsRun": 0, "perTest": [],
                   "topLevelCounts": {"passed": 0, "notPassed": 1, "skipped": 0},
                   "harnessError": "no structured result on stdout"}
    summary.update({
        "suite": name, "run": run_index, "exitCode": code, "timedOut": timed_out,
        "wallSeconds": elapsed, "log": str(log).replace(str(REPO) + os.sep, ""),
    })
    return summary


def _as_text(value) -> str:
    if value is None:
        return ""
    return value.decode("utf-8", "replace") if isinstance(value, bytes) else value


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--logdir", default=None)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--timeout", type=int, default=900)
    ap.add_argument("--suite", action="append", default=None)
    args = ap.parse_args()

    logdir = Path(args.logdir) if args.logdir else Path(tempfile.mkdtemp(prefix="redrock-suite-logs-"))
    logdir.mkdir(parents=True, exist_ok=True)
    selected = args.suite or suites()

    results = []
    for name in selected:
        for run_index in range(1, args.repeat + 1):
            r = run_suite(name, logdir, run_index, args.timeout)
            counts = r.get("topLevelCounts", {})
            print(f"== {name} run {run_index}/{args.repeat}: ran={r.get('testsRun')} "
                  f"passed={counts.get('passed')} notPassed={counts.get('notPassed')} "
                  f"skipped={counts.get('skipped')} exit={r['exitCode']} {r['wallSeconds']}s",
                  flush=True)
            results.append(r)

    doc = {"version": 1, "generatedAt": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
           "repo": str(REPO), "python": sys.version.split()[0],
           "pythonExecutable": sys.executable, "logDir": str(logdir),
           "suitesRun": len(results), "runs": results}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {out}")
    bad = sum(1 for r in results if r["timedOut"] or r["exitCode"] != 0)
    print(f"non-passing suite runs: {bad}/{len(results)}")
    return bad


if __name__ == "__main__":
    sys.exit(main())
