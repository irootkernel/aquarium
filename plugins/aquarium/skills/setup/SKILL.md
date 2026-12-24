---
name: setup
description: "Coordinate development, documentation, and testing setup for one repository. Use when the user explicitly invokes $aquarium:setup for single-project setup."
disable-model-invocation: true
---

# Project Setup

Coordinate one repository through `dev-setup` → `docs-setup` → `test-setup`.
Read [the orchestration contract](../../references/setup-orchestration.md),
[skill invocation gating](../../references/skill-invocation-gating.md) (enter
Class 2 child skills `docs-setup` and `test-setup` by reading their `SKILL.md`
directly via `<plugin-root>/skills/<name>/SKILL.md`, never via a model `Skill`
call), and [commit attribution](../../references/commit-attribution.md). Each child retains
its detailed discovery, proposal, approval, execution and verification rules.
This skill creates no project state, status scope or synthetic aggregate receipt.

1. Resolve the requested repository and Git/worktree identity, applicable
   `AGENTS.md` instructions, HEAD and unrelated staged, unstaged, untracked or
   conflicted work. Do not pre-run all three inspections. Ask for a root only
   when available evidence cannot distinguish the intended project.
2. Enter [dev-setup](../dev-setup/SKILL.md). Discover development state now,
   including the existing toolchain declarations. Carry only the established
   facts and results needed by the next phase; do not adopt mise implicitly.
3. Enter [docs-setup](../docs-setup/SKILL.md). Discover current documentation
   authority now, after any development changes. Default to adoption preserving
   existing paths and IDs; bootstrap only missing authority. A migration requires
   an explicit selected migration proposal.
4. Enter [test-setup](../test-setup/SKILL.md) (defaulting to `Mode 1` `v2` infrastructure enrollment and reporting any deep production-seam or pyramid bloat as a non-blocking `Mode 2` follow-up recommendation). Discover actual product modules,
   implementation and test prerequisites now, using the established toolchain
   facts. A planning-only project can finish development and documentation setup;
   report missing testable implementation and its exact continuation instead of
   proposing a passing test facade.
5. Lead the user-facing summary with the setup goal targeted and whether it was
   achieved and verified across areas, the concrete outcome (including failures,
   skipped checks, or gaps), and any remaining next step naming who acts, then
   return separate development, documentation and testing outcomes with applied
   paths, verification, remaining prerequisites and the next action for each.
   Preserve partial, failed, declined and unverified child results, child
   recording ownership, and `change-origin` handoffs. Claim complete project
   setup only when all three areas meet their own completion conditions.

Reuse concrete approvals covering the current actions. Reconcile overlapping
proposals before writing; refresh affected facts and target snapshots before
applying a later proposal. Continue independent phases after a scoped failure or
declined proposal, while blocking actions that depend on it. Respect an explicit
request to stop.

The development child creates its standalone native attempt, records it and owns
record-only retries. Never record it again, relabel its closed scope, or interpret
its row as documentation or testing status. Preserve each candidate's verified
`change-origin` separately for a later authorized commit; an existing child-owned
candidate keeps its owner. New setup-owned work inherits `aquarium:setup` unless
an established parent owner already applies.
This invocation authorizes no installation, provider call, staging, commit or
publication beyond the concrete effects already approved under the child rules.

Use children directly for a single area. Multi-repository development setup stays
with [dev-setup-bundle](../dev-setup-bundle/SKILL.md) and its explicit manifest;
there is no `setup-bundle` or implicit repository expansion.
