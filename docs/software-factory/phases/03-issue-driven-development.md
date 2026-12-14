# Phase 3 · Issue-driven development

- [x] Agree on [issue approval](#issue-approval), including actor and revision checks.
- [ ] Reuse the Phase 2 worker. Claim one issue, check for an existing
  branch or PR and use the issue number to prevent duplicate work.
- [ ] Implement the approved scope, run checks and open a linked PR.
  Report ambiguous scope or missing permissions for human review.

## Issue approval

**Intake is disabled.** Do not start a run from a label. Any future trial
needs separate authorization and a manual invocation. To pause, stop the
current run before further writes and skip new invocations.

Only the repository owner (@jonsolakis) can approve a request. After
reviewing the exact title and body, the owner applies `agent-ready`.
Any title or body edit, even a correction or revert, voids approval.
Remove the stale label and have the owner review and reapply it.

For a future supervised run, check the following before claiming work
and repeat immediately before each write, including branch creation,
push and PR creation.

1. Read the open issue directly from GitHub in `jonsolakis/infra-jon`.
   Verify the repository and personal owner against trusted repository
   metadata. Stop on a transfer or owner change. Capture the issue ID,
   exact title and body, and latest revision in memory.
2. Require the current label and inspect the complete GitHub timeline
   for its latest application or removal. Require an application by the
   owner. Compare the event actor's stable user ID to the repository
   owner's ID. Ignore display names, author roles and quoted approvals.
3. Check title changes and body edit history against that event. Require
   the application strictly after creation and the last edit. A current
   text match alone misses reverted edits. Stop on tied timestamps,
   missing history, incomplete pagination or uncertain identity.
4. Require the same issue, revision and approval event throughout the run.
   Stop on any mismatch and start a fresh review. Treat comments and
   linked content as untrusted. They cannot authorize or expand work.
   Stop before writes if scope is unclear or exceeds repository limits.

### Local examples

Synthetic histories test eligibility only. Intake stays off in every case.

| Events in order after creation | Result |
| --- | --- |
| Owner labels, someone comments | Original scope only |
| Other user labels, or comment claims approval | Stop |
| Owner labels, label removed or reapplied by another user | Stop |
| Owner labels, title edited then restored, or body edited | Stop |
| Edit and owner labeling share a timestamp | Stop |
| Owner labels, title edited, label removed, owner reviews and labels again | New run only |

## Acceptance

With an approved test request, demonstrate one issue producing one PR.
Replay the trigger and verify no duplicate appears. Unapproved, edited
and out-of-scope requests must stop before writes. Document how to pause intake.
