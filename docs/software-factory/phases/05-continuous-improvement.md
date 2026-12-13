# Phase 5 · Continuous improvement

- [ ] Choose one existing signal such as a failed Flux reconciliation.
  Start with simulated events. Agree on persistence and recovery thresholds
  and a maximum reporting rate before connecting a live source.
- [ ] Group failures by workload and symptom. Redact sensitive details and
  update one report with timestamps, impact and a suggested verification step.
  Keep reports out of the approved work queue until a human triages them.
- [ ] Record weekly counts of useful PRs, duplicate reports, failed runs,
  Actions minutes and available AI usage data. Review whether the time saved
  justifies the cost. Document how to pause reporting.

## Acceptance

Replay a transient failure, a persistent failure and a recovery. Verify
no transient alert, one persistent report and a recovery update on the
same report. Confirm no live remediation, deployment or new paid service.
