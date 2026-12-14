# Phase 5 · Continuous improvement

- [x] Choose one existing signal such as a failed Flux reconciliation.
  Start with simulated events. Live approval remains separate.
- [x] Group failures by workload and symptom. Redact sensitive details and
  update one report with timestamps, impact and a suggested verification step.
  Keep reports out of the approved work queue until a human triages them.
- [x] Provide a manual weekly review of counts of useful PRs, duplicate reports, failed runs,
  Actions minutes and available AI usage data. Review whether the time saved
  justifies the cost. Document how to pause reporting.

## Acceptance

Replay a transient failure, a persistent failure and a recovery. Verify
no transient alert, one persistent report and a recovery update on the
same report. Confirm no live remediation, deployment or new paid service.

## Local replay

Use synthetic JSON lines only. The sole group is the
[fantasy-hockey Kustomization](../../../clusters/hobby/fantasy-hockey.yaml)
in flux-system and the ReconciliationFailed symptom. Ready counts toward
recovery. Other workloads or results reject the batch. Free text and extra
fields are discarded. Never supply real logs or secrets.

From the repository root, use a private scratch directory outside Git.
Run one process at a time against a trusted checkpoint.

```sh
work=$(mktemp -d)
cat > "$work/events" <<'JSON'
{"at":"2026-12-01T00:00:00Z","workload":"flux-system/fantasy-hockey","result":"ReconciliationFailed"}
{"at":"2026-12-01T00:01:00Z","workload":"flux-system/fantasy-hockey","result":"ReconciliationFailed"}
{"at":"2026-12-01T00:02:00Z","workload":"flux-system/fantasy-hockey","result":"ReconciliationFailed"}
JSON
python3 -IB scripts/factory/feedback.py "$work" "$work/events"
cat "$work/feedback.json"
cat >> "$work/events" <<'JSON'
{"at":"2026-12-01T00:03:00Z","workload":"flux-system/fantasy-hockey","result":"Ready"}
{"at":"2026-12-01T00:04:00Z","workload":"flux-system/fantasy-hockey","result":"Ready"}
JSON
python3 -IB scripts/factory/feedback.py "$work" "$work/events"
cat "$work/feedback.json"
```

Use increasing UTC seconds, one observation per timestamp. Replay ignores
timestamps at or before the last accepted time, including late arrivals.
Gaps do not reset streaks. Use a fresh directory for a different policy.

Example defaults pending approval are `--failures 3 --successes 2
--cooldown-minutes 60`. Three consecutive failures open a report and two
consecutive Ready observations mark it recovered immediately. The workload
retries after one minute, so three samples could span two minutes. Counts
alone do not guarantee elapsed persistence. Only one opening per hour is
allowed. A recurrence replaces the recovered report on the next qualifying
failure after cooldown. The report has no history. Review impact and verify
the revision before separately deciding whether to propose work.

Stop invoking the command or run `touch "$work/PAUSED"` before the next
run. Rename the marker to resume and replay missed samples. No scheduler,
live reads, queue writes, remediation, deployment or paid service is involved.

## Weekly review

Copy this row into a private local review file each Monday for the preceding
UTC week. The example covers the week ending December 13, 2026. No operational
data was collected. Keep missing values unknown and exclude simulations.

| Week starting | Useful PRs | Duplicate reports | Failed runs | Actions minutes | AI units and cost | Net minutes saved | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-07 | unknown | unknown | unknown | unknown | unknown | unknown | Hold |

Count distinct merged factory PRs the owner judged useful, redundant reports
actually produced for an existing incident, and failed factory attempts
including retries. Use owner-provided totals for billed Actions minutes
and attributable AI usage with units. Record incremental spend and subtract
review, triage and repair time from estimated manual minutes avoided.
Compare the value of net time saved with spend. Record continue, pause or
hold with a reason. Hold expansion while evidence is missing and seek
approval before any new spend or unattended operation.

## Evidence

Run `python3 -B scripts/factory/test_feedback.py -v`. Six offline cases
passed. Interrupted failure streaks produced no report, repeated input
preserved the original opening, and recovery changed the same report.
Tests also covered cooldown, discarded private text, invalid batch rejection
and pause. No live behavior or cost savings were measured.
