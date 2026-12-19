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

## Phase 4

- **Keep review and repair separate.** Run trusted tools against pinned
  objects, with owner-supplied evidence and no publication credentials.
  Restrict repair to a reproducible OpenTofu formatting failure. A durable
  create-only Git ref in one operator repository spends the issue budget
  before formatting, even if the process crashes. Never reset it for a
  new commit or PR. See the [runbook](phases/04-automated-review.md).

## Phase 5

- **Keep feedback local and supervised.** Store only normalized simulation
  fields and one current report together so replay and recovery share a
  checkpoint. A human triages reports separately from work approval.

## Still open

Live sources, persistence, recovery, reporting rate, scheduling, execution
permissions and usage limits require review.

## Dedicated hobby access

Keep personal Kubernetes access separate from global configuration. Live
commands require a single hobby context. Factory workers need no API roles.
