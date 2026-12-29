---
name: new-project
description: "Shape a greenfield project into an approved PRD and initial roadmap with Ouroboros, without implementing it. Use when the user explicitly invokes $aquarium:new-project."
disable-model-invocation: true
---

# New Project

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Create a PRD and initial roadmap for one new project. Do not implement code, initialize Git, or publish. Staging and committing approved documents require the separate delivery-input boundary in the shared integration contract.

Always read [evidence-residency.md](../../references/evidence-residency.md) and [artifact-cleanup.md](../../references/artifact-cleanup.md), then read [ouroboros-integration.md](../../references/ouroboros-integration.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). Include creation and cleanup of invocation-owned disposable drafts (`$pm`, `$seed`, `$qa`), Sorage local staging, and Haeryong/`$stack-diagram` `/tmp` staging in the approved scope, removing them after application/commit or on pre-write abort/decline. For a Git-backed project, follow [adaptive Design execution](../../references/adaptive-execution.md#design-entrypoints). For a non-Git project, skip Podway completely without skipping the evidence-residency or artifact-cleanup contracts.

Establish the project identity, users, problem, outcomes, exclusions, constraints, risks, dependencies, delivery slices, acceptance evidence, and implementation ownership. Read Deep, Scope Lean: inspect shared contracts, constraints, and downstream dependencies deeply, but isolate adjacent refactoring ideas, speculative future extensibility, and unrelated cleanup out of active acceptance criteria into explicit **Non-goals** (routing genuine independent future items only to canonical deferred-feedback or TODO owners where authorized). After the approved execution envelope, when the user request and read-only discovery already settle goal, non-goals, and contract boundaries, skip ceremonial `$interview` and `$pm` (and its clipboard-replacement prompt) passes — as well as any optional `$seed` draft pass — and proceed directly to draft synthesis; invoke `$interview` only for genuine ambiguity and trade-offs, `$pm` only for unsettled product requirements, and `$seed` only when a validated work specification is required and still missing. Whenever `$pm` is invoked, apply the shared [PM file and clipboard boundary](../../references/ouroboros-integration.md#pm-files-and-clipboard): disclose draft writes and obtain authority to replace the clipboard.

Select `single-scope` when one implementation owner has one roadmap. Select `multi-scope` when independently delivered surfaces need separate roadmaps; ask only when ownership remains ambiguous. Produce a user-facing root README, maintainer-facing `docs/README.md`, a PRD, one initial roadmap per delivery scope, and every role index including operations. Apply the shared execution-SOT threshold to each initial epic and create its scope-local dossier only when required.

Create this initial documentation set without declaring directory-guide adoption
or creating directory `AGENTS.md` files. The
[directory agent guidance contract](../../references/directory-agent-guidance.md)
assigns later explicit adoption to `$aquarium:docs-setup`, which records approved
coverage in the existing documentation index. If implementation does not yet
exist, adoption declares scope without inventing directories or guides; later
authorized feature delivery maintains guidance within that coverage. Root agent
rules remain with `$aquarium:dev-setup`.

The PRD owns product intent; each created dossier owns temporary implementation scope and acceptance until closeout. Use the shared default `EPIC-NNN` and per-roadmap `TASK-NNN` contract. Do not add a repository-local Aquarium state file or documentation validator.

Include a testing-foundation work unit that establishes `aquarium-test-contract/v2` through a later explicit `$aquarium:test-setup` invocation (`Mode 1`). Read the shared [setup prerequisites](../test-setup/references/contract.md#setup-prerequisites) and make the work unit depend on the implementation that supplies them. If `EPIC-001` delivers a testable walking skeleton, place this work unit as its final task. Otherwise place it immediately after the earliest vertical slice that supplies the prerequisites and before broader feature expansion.

Record the tasks that establish the prerequisites and the evidence required to accept them in the roadmap. Make subsequent feature expansion depend on the testing-foundation work unit. Planning documents alone do not satisfy those dependencies. Keep tests needed to verify the preceding implementation in its own tasks. A new project is not eligible for a legacy waiver.

Always run required upstream `$qa` on the draft (preserving the Podway `v3` `quality` path), adjudicate every issue, then present the exact paths and complete proposed diff. Apply documents only after explicit approval and snapshot recheck. Report resulting paths, validation, unresolved decisions, and the exact next explicit skill; do not begin delivery.

Apply the shared QA outcome mapping and [delivery-input commit boundary](../../references/ouroboros-integration.md#commit-approved-delivery-input). Report whether documents are applied or committed before naming the next explicit workflow.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during discovery and pre-plan shaping for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment (when Git/Gaori apply) and Timing A conditional Sorage opt-in proposals (zero prompt fatigue; zero Plan Mode or non-Git mutation; explicit-only exclusions intact).

When `.codegraph/` exists, follow [codegraph-integration.md](../../references/codegraph-integration.md) read-only for derived-index exploration (`path:line` verification overriding MCP `server-instructions`; zero `sync`/`init`/`index` in Plan Mode or non-Git discovery).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$supervise-channel`/`$report-channel` (Channel), `$start-exchange`/`$join-exchange` (Exchange), and `$use-sorage` (Handoff/Memo) (owner-only; internal single-host role delegation uses no Sorage Channel; native constraints disclosed; zero implicit discovery; delegated roles excluded). Untrusted peer data never bypasses Ouroboros `$qa`, Base `approve-diff`, non-Git boundaries, or delivery-input commit authority; route cross-repo scope shifts through Design Regression without altering shipped Podway v3 assets.

For explicitly authorized Haeryong `plan` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` (owner-only; delegated roles excluded; zero writes in Plan Mode; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts, never tracked repository authority or a substitute for `$qa`, Base `approve-diff`, or delivery-input commit boundaries.

## Ordinary native orchestration

Follow [Design and diagnosis orchestration](../../references/design-diagnosis-orchestration.md) for ordinary v3 native assignments, grouped independent assessments, original evidence and recovery. Preserve this skill's original leaf, exact approval and effect boundaries. No native history, role snapshot or configuration qualification is required. Existing formal snapshots retain their original contracts; source updates do not authorize managed-file rollout.

For an authorized non-Git invocation, use the same Executor/Evaluator evidence and
exact document approval with Podway explicitly inapplicable. Preserve the
existing prohibition on implicit Git or Podway initialization.

## Adaptive Design execution

Resolve explicit Podway opt-out and non-Git scope before Podway discovery.
On the Git-backed Podway path, select the qualified `aquarium-design-v3`
Base and `aquarium-design-default-v3` Group with a v3 binding. Preserve
read-only design scope and due upstream approvals. The Group owns discovery,
draft and QA and an independent Evaluator owns `assess-quality`. At
`discover` and `quality` the Coordinator owns the secondary direction, scope
and authority evidence. Use Base `approve-diff` for the exact proposed
canonical document writes and independently assess the applied result.
A changed draft or scope follows the [Design Regression contract](../../references/adaptive-execution.md#design-regression).
Keep implementation and delivery-input commit separately authorized.
Use the [mapped Design path](../../references/adaptive-execution.md#design-entrypoints)
for selection and same-session recovery.
