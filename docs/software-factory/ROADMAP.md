# Implementation roadmap

Work in order. Split a phase across PRs when necessary. Advance after the
acceptance evidence is reviewed and the relevant PRs land on main.

| Phase | Depends on | Evidence needed to advance |
| --- | --- | --- |
| [1 · Foundation](phases/01-foundation.md) | Planning docs | A sample request and PR capture scope, cost and verification |
| [2 · Proactive maintenance](phases/02-proactive-maintenance.md) | 1 | A supervised run finds one useful task and a repeat skips duplicates |
| [3 · Issue-driven development](phases/03-issue-driven-development.md) | 2 | Complete, #10 produced #11 and replay stopped |
| [4 · Automated review](phases/04-automated-review.md) | 3 | Disposable trials passed, awaiting review and merge |
| [5 · Continuous improvement](phases/05-continuous-improvement.md) | 4 | Repeated simulated failures produce one actionable report |

Track the current task in [STATUS](STATUS.md). For each unattended integration,
document who can trigger it, how to disable it, and how to check actual usage
before leaving it on. If a capability requires extra spend, keep a manual
path available for review.
