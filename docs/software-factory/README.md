# Software factory

The goal is to turn small maintenance requests into tested pull requests
that Jon can review, while keeping the hobby cluster inexpensive. Start with
this repository. Expand to other projects only after the workflow proves useful.

## Resume in a fresh session

From an up-to-date checkout of main, give Codex this prompt.

> Continue the software factory project. Read AGENTS.md, docs/software-factory/STATUS.md
> and the linked phase. Check for work already in progress. Implement one next
> task, verify it, update the handoff and open a focused PR. Leave merging to me.

[Status](STATUS.md) is the handoff. The [roadmap](ROADMAP.md) defines when to
advance. [Decisions](DECISIONS.md) records why the project works this way.

## Proposed workflow

A scheduled review finds small improvements. An approved GitHub issue can
also initiate work. A worker checks for duplicates, creates a branch and
opens a PR. GitHub Actions runs the repository checks. An independent review
flags problems and a bounded repair attempt can address failed checks.
A human decides whether to merge. Later, repeated health failures can feed
evidence back into the issue queue.

Renovate already has repository configuration for dependency updates.
Flux already reconciles applications and can write image updates to main.
The human merge rule applies to new factory work. This plan leaves existing
image automation and the manual OpenTofu and Helmfile workflows unchanged.

This is a design. No schedule, worker, reviewer or monitoring integration
is installed by these documents.
