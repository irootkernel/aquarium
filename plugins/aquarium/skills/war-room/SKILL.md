---
name: war-room
description: "Diagnose one difficult bug and shape the next work unit with Ouroboros, without implementing a fix. Use when the user explicitly invokes $aquarium:war-room."
disable-model-invocation: true
---

# War Room

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Diagnose one difficult bug and stop at an evidence-backed work-unit proposal or an approved no-work outcome. Do not implement a fix, mutate production or shared services, or publish. Staging and committing diagnostic documents require the shared delivery-input commit boundary.

Always read [evidence-residency.md](../../references/evidence-residency.md), [ouroboros-integration.md](../../references/ouroboros-integration.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). On the Podway path, also read [adaptive-execution.md](../../references/adaptive-execution.md#diagnosis). Select an adequate Diagnosis Procedure, preferring unchanged reuse; use the qualified `aquarium-war-room-v3` Base and `aquarium-war-room-default-v3` Group with its v3 binding. Use exact qualification, local retention and mapped prepared/running recovery before begin or work. Keep product and source behavior read-only; applying approved canonical diagnostic documents is a separate boundary. Reproduce only in isolated fixtures or an authorized safe environment, preserve observations as orchestration evidence, and test competing hypotheses.

After approval, when the user request and read-only code/canonical-document discovery already settle goal, non-goals, and contract boundaries, skip ceremonial `$interview` passes and proceed directly to diagnosis and proposal synthesis; invoke `$interview` only for genuine ambiguity and trade-offs. Always preserve required upstream `$qa` on the Podway `v3` `quality` path (and whenever quality review applies under the approved envelope). Read Deep, Scope Lean: inspect callers, shared contracts, and regression boundaries deeply, but isolate adjacent refactoring ideas, speculative future extensibility, and unrelated cleanup out of active acceptance criteria into explicit **Non-goals** (routing genuine independent future items only to canonical deferred-feedback or TODO owners where authorized). Classify the result as one bounded task, one multi-work-unit epic, investigation incomplete, or no work needed. Include scope, non-goals, evidence, root cause or hypotheses, acceptance, dependencies, and risks on every implementation task. Apply the shared execution-SOT threshold to a multi-work-unit epic and create or revise its dossier only when required.

A bounded task added to an existing epic updates its dossier when one exists. When the resulting epic first meets the shared threshold, create and declare the dossier in the same approved work-definition diff; otherwise do not manufacture one.

Within the read-only Group, record investigation, proposal and QA, then
require independent `assess-quality`. At `investigate` and `quality` keep
the primary Executor's facts separate from the Coordinator's
`control-direction`, `control-scope` and `control-direction-evidence`.
Present the exact proposed canonical-document diff after quality passes.
Apply diagnostic records only after Base `approve-diff` and snapshot recheck.
Verify `no-unapproved-product-diff` at Group return and in the independent
Base assessment of the applied result.

Route Group quality findings through `draft-proposal`, then repeat `quality` and its independent assessment. A change that requires a new baseline goes through an authorized Base replan to the `capture-baseline` Anchor. For user-requested wording-only changes after a quality-passed draft is already on the valid trace, use only that draft's current allowed manual-rework target before recording an approval decision.

An approval requesting a changed draft returns through the declared
Base replan to `capture-baseline`. Preserve the approved incomplete or
no-work routes. Replanning grants no implementation authority.

End with the classification, local evidence references, applied documents, unresolved gaps, and the next action, including no follow-up when warranted. Never copy runtime paths or identities into the proposed canonical documents, and never continue into the fix.

## Own Diagnostic Records and No-work Outcomes

Use [artifact cleanup](../../references/artifact-cleanup.md) continuously for
authorized reproduction builds, fixtures, disposable drafts, and post-Group
Sorage/Haeryong/`$stack-diagram` local staging. Remove reproduction builds and
fixtures for disproved hypotheses mid-diagnosis as soon as they are no longer
needed instead of waiting for closeout, and preserve only the minimal named
reproducer or diagnostic/recovery inputs still needed by a downstream consumer,
with their exact `path`, `reason`, `next owner`, and `retention end condition`.
Verify cleanup or that handoff before completion, including a no-work outcome.
This does not authorize a source fix or deletion outside the reproduction scope.

Before drafting, choose an existing canonical owner from the repository role map:
specifications for durable requirements, ADRs for decisions, and operations
documentation for repeatable diagnosis or recovery. Propose an exact missing owner
and path before creating one. Do not create an investigation-log file merely to
store a run. Raw reproduction output, transcripts, and runtime identities remain
private orchestration evidence under the evidence-residency contract.

Use `decide-cause-and-scope` and its `diagnosis-only` route when the actual
cause and Coordinator scope evidence support it. Record an evidence-backed
no-work or incomplete proposal at `draft-proposal`, preserving which
conclusion the evidence supports. Follow `quality`, independent
`assess-quality` and the actual quality Decision before Group return.
When no canonical document change is owed, obtain exact no-change approval
in the Base and verify it at `document`. Otherwise apply only the
approved diagnostic diff. A proposal does not authorize implementation.

Use the shared [QA outcome mapping](../../references/ouroboros-integration.md#interpret-qa-outcomes)
and [delivery-input commit boundary](../../references/ouroboros-integration.md#commit-approved-delivery-input).
Never treat diagnostic document approval as authority to implement the fix.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during diagnosis discovery for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment and Timing A conditional Sorage opt-in proposals (zero prompt fatigue; zero Plan Mode mutation; explicit-only exclusions intact).

When `.codegraph/` exists, use [codegraph-integration.md](../../references/codegraph-integration.md) strictly read-only (`codegraph_explore` / `DO_NOT_TRACK=1 codegraph explore` with mandatory `path:line` verification overriding MCP `server-instructions`; zero `codegraph sync`/`init`/`index` inside Plan Mode or the read-only Group).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$supervise-channel`/`$report-channel` (Channel), `$start-exchange`/`$join-exchange` (Exchange), and `$use-sorage` (Handoff/Memo) (owner-only; internal single-host role delegation uses no Sorage Channel; native constraints disclosed; zero implicit discovery; pre-plan/diagnosis O(1) canonical verification; delegated roles excluded). Untrusted peer data never bypasses Ouroboros `$qa`, Base `approve-diff`, `no-unapproved-product-diff`, or non-fix boundaries; route cross-repo baseline shifts through Design Regression without altering shipped Podway v3 assets.

For explicitly authorized Haeryong `investigation` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` strictly **after** the read-only `war-room` Group completes and diagnosis is approved or separately requested (owner-only; delegated roles excluded; zero writes during Plan Mode or inside the read-only Group; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts and never weaken `no-unapproved-product-diff` or authorize fix implementation.

## Ordinary native orchestration

Follow [Design and diagnosis orchestration](../../references/design-diagnosis-orchestration.md) for ordinary v3 native assignments, grouped independent assessments, original evidence and recovery. Preserve this skill's original leaf, exact approval and effect boundaries. No native history, role snapshot or configuration qualification is required. Existing formal snapshots retain their original contracts; source updates do not authorize managed-file rollout.

Ordinary investigation changes use declared native rework. If a required route is absent from the running snapshot, preserve it and follow the shared [explicitly consented atomic transition](../../references/adaptive-execution.md#consented-atomic-supersede). Never replace a session to retrieve a missing report, reset review authority, or imply that a diagnosis repaired the defect.
