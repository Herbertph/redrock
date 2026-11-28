#!/usr/bin/env python3
"""Run one tools/test_*.py suite and print a structured JSON result on stdout.

Verbose unittest output goes to stderr so it can be kept as the evidence log. stdout carries a
single JSON object: per-test outcomes (subtests folded into their parent test), totals and the
summary line. Used by docs/test-runner/automation-qa-run-suites.py (case AU-01).

    python3 docs/test-runner/automation-qa-suite-result.py --pattern test_redrock.py
"""
from __future__ import annotations

import argparse
import json
import sys
import unittest


def parent_id(test) -> str:
    """Fold a _SubTest onto the test case that ran it."""
    inner = getattr(test, "test_case", None)
    return (inner or test).id()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--pattern", required=True)
    ap.add_argument("--start", default="tools")
    args = ap.parse_args()

    suite = unittest.defaultTestLoader.discover(args.start, pattern=args.pattern)
    result = unittest.TextTestRunner(verbosity=2, stream=sys.stderr).run(suite)

    outcomes: dict[str, str] = {}
    details: dict[str, str] = {}

    def record(test, outcome: str, detail: str = "") -> None:
        key = parent_id(test)
        rank = {"passed": 0, "skipped": 1, "failed": 2, "error": 3}
        if key not in outcomes or rank.get(outcome, 0) >= rank.get(outcomes[key], 0):
            outcomes[key] = outcome
        if detail:
            details.setdefault(key, detail.strip().splitlines()[-1][:300])

    for test, _ in result.skipped:
        record(test, "skipped")
    for test, _ in result.expectedFailures:
        record(test, "expectedFailure")
    for test, _ in result.failures:
        record(test, "failed", _)
    for test, _ in result.errors:
        record(test, "error", _)
    for test, _ in result.unexpectedSuccesses:
        record(test, "unexpectedSuccess")

    total_failed = len(result.failures) + len(result.errors) + len(result.unexpectedSuccesses)
    doc = {
        "pattern": args.pattern,
        "testsRun": result.testsRun,
        "wasSuccessful": result.wasSuccessful(),
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "expectedFailures": len(result.expectedFailures),
        "unexpectedSuccesses": len(result.unexpectedSuccesses),
        "topLevelCounts": {
            "passed": sum(1 for v in outcomes.values() if v == "passed") +
                      (result.testsRun - len(outcomes)),
            "notPassed": sum(1 for v in outcomes.values() if v not in ("passed", "skipped")),
            "skipped": sum(1 for v in outcomes.values() if v == "skipped"),
        },
        "perTest": [{"id": k, "outcome": v, "detail": details.get(k, "")}
                    for k, v in sorted(outcomes.items())],
        "rawFailureEntries": total_failed,
        "exitCode": 0 if result.wasSuccessful() else 1,
    }
    print(json.dumps(doc))
    return doc["exitCode"]


if __name__ == "__main__":
    sys.exit(main())
