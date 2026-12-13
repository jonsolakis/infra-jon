# Phase 4 · Automated review and CI repair

- [ ] Start with a read-only review of the current PR revision. Check the
  diff against the issue, tests, cost and deployment impact. Report findings
  with file references and avoid repeated comments.
- [ ] In a separate change, allow one repair attempt per failed task on
  approved factory branches only. Count retries across new commits.
  Keep fork code away from write credentials. Never weaken required checks.
- [ ] Stop on new human changes, unclear failures or an exhausted retry
  limit. Summarize the remaining failure and how to disable repair.

## Acceptance

Use a disposable fixture to show a known defect is caught, a simple failure
is fixed and a persistent failure stops after one attempt. Confirm that a
human retains merge control and review alone cannot write code.
