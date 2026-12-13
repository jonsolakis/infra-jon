# Software factory handoff

**Next task — [Phase 2 · Proactive maintenance](phases/02-proactive-maintenance.md)**

Confirm the Phase 1 templates have landed on main. Then check which existing
runner can read the repo, run validation and open PRs manually, including
whether the workstation must stay awake.

## Progress

- [PR #2](https://github.com/jonsolakis/infra-jon/pull/2) landed at 68d08c5.
- This tree adds the [maintenance form](../../.github/ISSUE_TEMPLATE/maintenance.yml)
  and [PR template](../../.github/pull_request_template.md). The form passed
  local field checks. The docs walkthrough needed no spend and the worker
  request required approval. No automation was enabled.

## Decisions ahead

Agree on cadence, usage limits, execution environment and permissions before
scheduling anything. No paid usage is approved.
