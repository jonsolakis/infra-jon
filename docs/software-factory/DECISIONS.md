# Project decisions

## Phase 0

- **Keep context in Git.** Short handoffs and one phase per session let a new
  session continue without replaying the conversation. GitHub retains review
  discussion and run history.
- **Use existing capacity first.** Target zero new recurring cost. Check Codex
  usage and Actions minutes before scheduling work. Avoid a dedicated worker
  on the two hobby nodes.
- **Keep humans in control.** Factory output is a PR or a recommendation.
  Merging may trigger application deployment, so a human reviews the impact.
  Infrastructure changes remain explicit operator actions.
- **Reuse validation.** Keep local and CI checks in `just validate` to avoid
  divergent instructions. Add focused tests for each new capability.

## Still open

Evaluate scheduling and execution options in Phase 2. Choose the trusted
issue approvers in Phase 3 and the signal sources in Phase 5. Record each
choice here with its rationale and a link to the relevant review.
