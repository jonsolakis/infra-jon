# Phase 1 · Foundation

- [x] Inspect existing GitHub templates and the root agent instructions.
- [x] Add a maintenance issue form under `.github/ISSUE_TEMPLATE/` with the
  problem, desired outcome, exclusions, cost impact and acceptance checks.
  Allow unknown costs to be flagged for review. Warn against posting secrets.
- [x] Add a PR template covering the linked issue, change, tests, cost,
  deployment impact and rollback. Keep it short enough for routine use.
- [x] Document how to request work and who decides whether to merge.

## Acceptance

Parse the form YAML and check required fields against the GitHub form format.
Walk through a request to document a read-only health check and a matching
docs PR. Then try a request for another worker node. The second example
should surface a cost decision before implementation. Include the examples
in the PR description without opening test issues. Leave scheduling for Phase 2.
