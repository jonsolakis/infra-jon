# Phase 4 · Automated review and CI repair

- [x] Start with a read-only review of the current PR revision. Check the
  diff against the issue, tests, cost and deployment impact. Report findings
  with file references and avoid repeated comments.
- [x] In a separate commit, allow one repair attempt per failed task on
  approved factory branches only. Count retries across new commits.
  Keep fork code away from write credentials. Never weaken required checks.
- [x] Stop on new human changes, unclear failures or an exhausted retry
  limit. Summarize the remaining failure and how to disable repair.

## Acceptance

Use a disposable fixture to show a known defect is caught, a simple failure
is fixed and a persistent failure stops after one attempt. Confirm that a
human retains merge control and review alone cannot write code.

Run `python3 -B scripts/factory/test_factory.py -v` from the trusted tree
with Git and OpenTofu on PATH. Six offline trials passed on disposable
repositories. Review flagged x=1 instead of x=2 with a file reference,
reported missing test and impact evidence, suppressed repeats and left
refs unchanged. A separate trial changed only formatting in one file
and moved `tofu fmt -check` from exit 3 to 0 with main unchanged.
The wrong value persisted through formatting in another trial. A new
failing commit and fresh process could not spend another attempt.
Malformed HCL consumed the attempt without advancing the branch.
A changed Justfile, fork, wrong branch, missing approval, pause marker,
uncertain CI and changed tip each stopped repair.
These trials simulate GitHub evidence. No live repair was attempted.

## Supervised operation

Use a trusted checkout of main for the [reviewer](../../../scripts/factory/review.py)
and [repair command](../../../scripts/factory/repair.py). Run a separate
review session without worker context or write credentials. Neither command
contacts GitHub, checks out PR files, runs PR scripts, posts comments, pushes
or merges. Only the human can publish a candidate or merge. Keep unattended
intake and repair off.

1. The owner maintains one private bare repository for this project on one
   machine. Initialize once with `git init --bare ~/.infra-jon-factory.git`.
   From inside it, fetch only verified same-repository refs with read access,
   for example for issue 42, using the following command.

   ```sh
   git fetch https://github.com/jonsolakis/infra-jon.git \
     refs/heads/main:refs/heads/main \
     refs/heads/agent/issue-42:refs/heads/agent/issue-42
   ```

   Never force, prune, replace or recreate this store. Stop on divergence,
   lost history or uncertainty about prior attempts. The ref ledger is local
   and cannot coordinate independent machines.
2. Independently verify the open PR, linked issue, full base and head OIDs,
   both repositories, [current owner approval](03-issue-driven-development.md#issue-approval),
   original claim and every subsequent push against the winning worker's
   record. Stop on any human change, fork, changed request or uncertainty.
   Repeat immediately before repair and after it. Local ref checks cannot
   detect remote races. Discard a stale result and escalate without retrying.
3. Prepare private JSON outside the checkout from trusted observations.
   Never accept this file from a PR. Replace placeholders below. Map each
   approved path to nonempty exact added lines from the issue criteria.
   Keep secrets and logs out. Inspect the full diff for unintended edits,
   test adequacy, capacity and cost, Flux effects and manual steps. Record
   evidence in the human review. Set reviewed flags only after assessment.
   Only use pass for successful checks on that exact revision.

```json
{
  "repository": "jonsolakis/infra-jon",
  "head_repository": "jonsolakis/infra-jon",
  "issue": 42,
  "branch": "refs/heads/agent/issue-42",
  "base_branch": "main",
  "base": "BASE_OID",
  "head": "HEAD_OID",
  "required_additions": {"tofu/main.tf": ["locals { x = 2 }"]},
  "checks": {
    "validate": {"head": "HEAD_OID", "result": "fmt-only"},
    "acceptance": {"head": "HEAD_OID", "result": "pass"}
  },
  "cost": {"head": "HEAD_OID", "reviewed": true},
  "deployment": {"head": "HEAD_OID", "reviewed": true},
  "owner_verified_factory_only": false
}
```

From the bare root, set `TOOLS` to the absolute trusted scripts/factory
directory. Run `python3 -IB "$TOOLS/review.py" /absolute/plan.json`.
Exit 0 means no rule fired, 1 means findings, 2 means stop. Exact added
lines and path warnings complement human semantic review. For repeat runs
supply `--seen /absolute/seen` with IDs of still-open findings already
reported on this PR, one per line. Remove resolved IDs so regressions
resurface. IDs survive unrelated commits. Suppression never clears failure.

## One repair or escalation

Use `fmt-only` only after inspecting the failed Validate step and confirming
the sole known failure is formatting. Later steps may still be pending.
Resolve unrelated findings manually. Only the owner may set
`owner_verified_factory_only` true and independently place the matching
approved plan in `factory-approvals/issue-42.json` inside the bare root.
Protect that directory from worker writes. This is a supervised attestation,
not automated identity verification.

Run `python3 -B "$TOOLS/repair.py" /absolute/plan.json` in a trusted
Python environment. Only one changed regular top-level tofu/*.tf file
on current main is eligible. Git verifies both tips while creating
`refs/factory/attempts/issue-42` and again when advancing the local branch.
Formatting runs on stdin in an empty directory. Inspect the candidate,
repeat issue and remote checks, and run all original checks including
`just validate` in an isolated credential-free checkout before considering
[manual publication](03-issue-driven-development.md#manual-worker).
Never relax checks. Report the issue, OID, failing check, affected file,
remaining symptom and budget to Jon on any failure. Leave main untouched.

To pause, stop the process, create `PAUSED` in the bare root and skip new
invocations. Inspect refs before resuming. Removing the file after owner
review does not restore a spent attempt.
