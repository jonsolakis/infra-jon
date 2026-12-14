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

## Phase 3

- **Only the owner can approve an issue.** Jon chose [fresh owner labeling](phases/03-issue-driven-development.md#issue-approval)
  with `agent-ready` to keep authority with one known account and prevent
  later edits from inheriting approval. This does not enable intake.

- **Use one work branch per issue.** The [manual claim](phases/03-issue-driven-development.md#manual-claim)
  uses create-only Git publication to serialize competing attempts without
  a label race or another service. Stale claims require owner review.

## Still open

Scheduling, execution permissions, usage limits and Phase 5 signal sources
remain open.
