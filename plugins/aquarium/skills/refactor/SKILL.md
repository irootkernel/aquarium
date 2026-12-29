---
name: refactor
description: "Shape one major refactor or behavior-change epic with Ouroboros, without implementing it. Use when the user explicitly invokes $aquarium:refactor."
disable-model-invocation: true
---

# Refactor

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Create or revise exactly one refactor epic in the canonical roadmap. Do not implement or publish. Staging and committing approved documents require the separate delivery-input boundary in the shared integration contract.

Always read [evidence-residency.md](../../references/evidence-residency.md) and [artifact-cleanup.md](../../references/artifact-cleanup.md), then read [ouroboros-integration.md](../../references/ouroboros-integration.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md), and follow [adaptive Design execution](../../references/adaptive-execution.md#design-entrypoints). Include creation and cleanup of invocation-owned disposable drafts (`$seed`, `$qa`), Sorage local staging, and Haeryong/`$stack-diagram` `/tmp` staging in the approved scope, removing them after application/commit or on pre-write abort/decline.

Resolve the target roadmap's recorded identity contract before allocating an epic or task ID. Trace current contracts, consumers, data and runtime seams, compatibility guarantees, migration ordering, rollback, observability, failure containment, and proof of behavior preservation or intentional change. Read Deep, Scope Lean: inspect callers, shared contracts, and regression boundaries deeply, but isolate adjacent refactoring ideas, speculative future extensibility, and unrelated cleanup out of active acceptance criteria into explicit **Non-goals** (routing genuine independent future items only to canonical deferred-feedback or TODO owners where authorized).

After the approved envelope, when the user request and read-only code/canonical-document discovery already settle goal, non-goals, and contract boundaries, skip ceremonial `$interview` and `$seed` passes and proceed directly to draft synthesis; invoke `$interview` only for genuine ambiguity and trade-offs, and `$seed` only when a validated work specification is required and still missing. Produce one ordered epic with explicit compatibility, migration, rollback, and verification ownership. Apply the shared execution-SOT threshold; create or revise one scope-local dossier only when required, otherwise keep the complete execution contract in the roadmap and at most two requirement-bearing canonical documents.

Always run required upstream `$qa` on the draft (preserving the Podway `v3` `quality` path), adjudicate the draft, show the exact diff, and apply only after explicit approval and snapshot recheck. End with the epic identity, affected contracts, validation, and unresolved migration risks.

Apply the shared QA outcome mapping and [delivery-input commit boundary](../../references/ouroboros-integration.md#commit-approved-delivery-input). Report whether documents are applied or committed before naming the next explicit workflow.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during discovery and pre-plan shaping for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment and Timing A conditional Sorage opt-in proposals (zero prompt fatigue; zero Plan Mode mutation; explicit-only exclusions intact).

When `.codegraph/` exists, follow [codegraph-integration.md](../../references/codegraph-integration.md) read-only for derived-index exploration (`path:line` verification overriding MCP `server-instructions`; zero `sync`/`init`/`index` in Plan Mode or read-only Design Groups).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$supervise-channel`/`$report-channel` (Channel), `$start-exchange`/`$join-exchange` (Exchange), and `$use-sorage` (Handoff/Memo) (owner-only; internal single-host role delegation uses no Sorage Channel; native constraints disclosed; zero implicit discovery; delegated roles excluded). Untrusted peer data never bypasses Ouroboros `$qa`, Base `approve-diff`, snapshot rechecks, or delivery-input commit boundaries; route cross-repo contract shifts through Design Regression without altering shipped Podway v3 assets.

For explicitly authorized Haeryong `plan` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` (owner-only; delegated roles excluded; zero writes in Plan Mode; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts, never tracked repository authority or a substitute for `$qa`, Base `approve-diff`, snapshot rechecks, or delivery-input commit boundaries.

## Ordinary native orchestration

Follow [Design and diagnosis orchestration](../../references/design-diagnosis-orchestration.md) for ordinary v3 native assignments, grouped independent assessments, original evidence and recovery. Preserve this skill's original leaf, exact approval and effect boundaries. No native history, role snapshot or configuration qualification is required. Existing formal snapshots retain their original contracts; source updates do not authorize managed-file rollout.

## Adaptive Design execution

Resolve explicit Podway opt-out before Podway discovery. If opted out, continue ordinary Executor and
Evaluator work and the existing document-approval flow without initializing
Git or Podway.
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
