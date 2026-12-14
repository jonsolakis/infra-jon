"""Supervised replay of synthetic Flux observations. No live adapters."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import tempfile

WORKLOAD = "flux-system/fantasy-hockey"
SYMPTOM = "ReconciliationFailed"
FORMAT = "%Y-%m-%dT%H:%M:%SZ"


def observe(state, event, args):
    if (not isinstance(event, dict) or event.get("workload") != WORKLOAD
            or event.get("result") not in (SYMPTOM, "Ready")):
        raise ValueError
    stamp = event["at"]
    now = datetime.strptime(stamp, FORMAT)
    if now.strftime(FORMAT) != stamp:
        raise ValueError
    if stamp <= state.get("last_seen", ""):
        return
    state["last_seen"] = stamp
    failed = event["result"] == SYMPTOM
    if state.get("failed") != failed:
        state.update(failed=failed, streak=0, since=stamp)
    state["streak"] += 1

    report = state.get("report", {})
    active = report.get("status") == "open"
    if failed and not active and state["streak"] >= args.failures:
        if report:
            elapsed = now - datetime.strptime(report["opened"], FORMAT)
            if elapsed.total_seconds() < args.cooldown_minutes * 60:
                return
        state["report"] = {
            "workload": WORKLOAD, "symptom": SYMPTOM, "status": "open",
            "first_failure": state["since"], "opened": stamp,
            "impact": "Desired changes may be delayed. User impact unknown.",
            "verify": "Compare the last applied revision with the desired revision and check Ready.",
        }
    elif active and not failed and state["streak"] >= args.successes:
        report.update(status="recovered", recovered=stamp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("events", type=Path)
    parser.add_argument("--failures", type=int, default=3)
    parser.add_argument("--successes", type=int, default=2)
    parser.add_argument("--cooldown-minutes", type=int, default=60)
    args = parser.parse_args()
    if min(args.failures, args.successes, args.cooldown_minutes) < 1:
        parser.error("thresholds must be positive")
    directory = args.directory
    if (directory / "PAUSED").exists():
        print("Paused")
        return
    path = directory / "feedback.json"
    try:
        state = json.loads(path.read_text()) if path.exists() else {}
        before = state.get("last_seen")
        with args.events.open() as events:
            for line in events:
                observe(state, json.loads(line), args)
        if state.get("last_seen") != before:
            with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as out:
                json.dump(state, out, indent=2)
                out.write("\n")
            Path(out.name).replace(path)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, RecursionError):
        parser.error("check simulation input and local checkpoint")


if __name__ == "__main__":
    main()
