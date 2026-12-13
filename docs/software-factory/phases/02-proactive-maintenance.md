# Phase 2 · Proactive maintenance

- [x] Verify which available runner can read the repository, run checks and
  open PRs. Confirm whether the workstation must be awake. Start manually.
- [ ] Draft a reusable maintenance prompt. Review open issues, branches,
  Renovate work and PRs. Select at most one small, testable improvement.
  Return a short no-action report if nothing qualifies.
- [ ] Test with a supervised docs change. Record elapsed time, usage and how
  to pause the task. Agree on a cadence, permissions and spending limit
  before enabling a schedule. Weekly is a candidate.

## Manual runner

Start a local Codex session in the infra-jon checkout on the Mac. Give it
one scoped task and explicit permission to open a PR. Keep the Mac awake
and online until the PR is open. Git and validation run on the workstation,
so system sleep interrupts local progress. This follows from where the
commands run. We did not force a sleep cycle.

1. Read [AGENTS.md](../../../AGENTS.md) and the [handoff](../STATUS.md).
   Check `git status -sb`, compare `git rev-parse HEAD` with GitHub main
   and check open PRs for duplicate work.
2. From current main, run `git switch -c <branch>`. Make the scoped edit,
   run `just validate` and check any changed Markdown links.
3. Commit the reviewed files and run `git push -u origin <branch>` over SSH.
   Use the connected GitHub app to open a PR against main with the
   [PR template](../../../.github/pull_request_template.md). Leave it for review.

This documentation change exercised that path from `6b1abe3` on
`docs/manual-runner`. The sandbox required approval for Git metadata
writes and network access to the OpenTofu registry. Validation passed
after approval. Stop if required access is missing. Do not switch to paid compute.

The [Actions workflow](../../../.github/workflows/validate.yaml) runs
`just validate` independently on GitHub after a PR opens or main changes.
Its token has only read access to contents, so it cannot open the PR.

## Acceptance

Show one proposed improvement and a second run that recognizes the same
work as pending. Verify that missing access stops the run and that no paid
fallback starts. Record the approved schedule or manual invocation.
