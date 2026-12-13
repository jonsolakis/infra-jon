# Phase 3 · Issue-driven development

- [ ] Agree on authorized maintainers and a readiness signal such as
  `agent-ready`. Verify the approving actor and issue revision. Recheck
  approval if the scope changes.
- [ ] Reuse the Phase 2 worker. Claim one issue, check for an existing
  branch or PR and use the issue number to prevent duplicate work.
- [ ] Implement the approved scope, run checks and open a linked PR.
  Report ambiguous scope or missing permissions for human review.

## Acceptance

With an approved test request, demonstrate one issue producing one PR.
Replay the trigger and verify no duplicate appears. Unapproved, edited
and out-of-scope requests must stop before writes. Document how to pause intake.
