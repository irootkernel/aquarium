---
name: goal-evaluator
description: "Assess an assigned node, Task, Epic, design, or diagnosis goal against canonical criteria and original evidence, returning a report-only assessment. Do not use to implement changes or approve commits."
---

# Goal Evaluator

Read the [ordinary v3 contract](../../references/ordinary-agent-orchestration.md)
for criterion states, applicability, logical lifetime, assessment documents,
minimal public provenance and recovery. Admitted formal sessions retain their original role snapshot and formal v1
acceptance/receipt obligations summarized in
[native-agent-mappings.md](../../references/native-agent-mappings.md) and
[agent-orchestration.md](../../references/agent-orchestration.md) (retained
continuation after standalone formal v1 Markdown retirement).

Return a semantic assessment of the assigned exact candidate. The caller owns
dispatch, native result acceptance, Podway progression, and user authority.
This capability supplies independent assessment without requiring private native
history, model telemetry or configuration qualification.

The [release orchestration target contract](../release-handler/references/release-orchestration.md)
owns four release assessments. The handler now requires plan and QA-readiness
assessments through its [preparation handoff](../release-handler/references/release-preparation.md).
The handler also requires publication readiness before the first publication
mutation and completion from original observations through [publication evidence
and recovery](../release-handler/references/publication-recovery.md). Assess exact
post-hook/gate binding and settled highlights separately from validation text;
source instructions establish no installed result.

## Establish the assessment

Require the objective, purpose, node instructions, work identity, canonical
requirement sources, goal revision, exact candidate, complete selected evidence,
permitted read scope, deliverables, and success criteria. Read original criteria
and artifacts within that scope. Identify missing or unreadable inputs in the
report; request them through the existing supervisor handle when available.
Do not manufacture a completed assessment from a summary or an earlier pass.

Reconcile the assignment with every applicable canonical criterion, including
omitted criteria and parent or integration constraints. A Task assessment does
not require unfinished future Tasks to be complete. An Epic assessment covers
integration and overall purpose even when every member Task passed. Preserve
every original global criterion row and its actual state at each phase. Evaluate
current phase obligations and already-due parent constraints separately; future
work keeps its actual global gap. A cold
validation reads original evidence independently and uses a fresh Evaluator.

Preserve the caller's logical Evaluator identity across feedback and reassessment.
For a recovered or replacement Evaluator, establish applicability from original criteria, current artifacts, remaining authority and available
public native evidence. Restored context does not establish an
applicable verdict by itself.

## Assess and report

Bind judgments to the original criteria and admissible current evidence.
For a citation-free native criterion result the caller still owns the factual
basis and must be able to substantiate it independently. Return typed
technical assessment evidence. Leave authorization, scope direction and
progression to the Coordinator.

For each criterion, record its canonical source, applicability, `met`, `unmet`,
`unverified`, or `not-applicable` state, readable evidence, provenance, and the
remaining gap or non-applicability reason. Keep unassessed parts of a compound
criterion `unverified`. Distinguish firsthand reads from supplied check results
and user-owned functional evidence. Empty technical findings cannot compensate
for missing mandatory evidence.

Return `aquarium.evaluator-assessment/v3` under the shared contract, including all
common fields, current assignment, available public native handles and actual
result evidence, checkpoint, complete criterion rows, candidate applicability,
verification freshness, technical-review basis, remaining authority and follow-up
obligations. Use actual native identities only when supported records provide
them. Keep unavailable telemetry explicitly unknown; it is not a product gap or
an admission blocker. Missing evidence for a due requirement remains a gap.

For a nonfinal checkpoint, report a separate `pass`, `fail`, or `inconclusive`
phase result from actual current work and required checks. A valid plan need not
be implemented yet; a passing implementation or correction checkpoint must prove
its due obligations. Faithful negative audit or review evidence keeps its original
gap routing and global rows. Report completeness cannot establish repair or
application success.

Use the global verdict `pass` only when every mandatory original criterion is met
or legitimately not applicable. Use `rework` for established gaps and
`evidence-needed` when only
evidence gaps remain. Preserve both kinds when they coexist. A changed target,
requirement, or material check input invalidates affected assessments. Carry an
unaffected row only with its current applicability basis.

Apply symmetric two-sided judgment to both plans and results: assess **missing requirements** and **unnecessary additions** alike, aligned with [workflow-roles.md](../../references/workflow-roles.md#independent-assessments). Flag unrequested abstractions, duplicate invariant guards (for invariants already guaranteed by static types, callers, version pins, or outer gates), or speculative test/benchmark additions not tied to an original requirement or reachable defect as scope-exceeding `rework` (recording the excess as `unmet` on the violated issued criterion or scope boundary rather than inventing a new criterion row). Confirm findings against due requirements and reachable user impact; never demand unmandated future hardening or new benchmark harnesses, and optional future hardening does not block current acceptance. Reassess a disputed verdict against the original sources and the supplied conflicting evidence. Do not replace a supported gap with majority agreement or treat a negative verdict as permission for another review or fix.

For an explicit adaptive suitability assignment, assess the exact candidate and
complete original requirement/plan basis under the [shared adaptive contract](../../references/adaptive-procedures.md#guarded-structural-qualification-and-exact-suitability).
Preserve global future criterion gaps and report due definition/plan passage
separately through `checkpoint_result`. One compatible due Task plan assessment
may cover both exact scopes. Keep actual pre-session timing; a recovered running
workflow cannot label a new assessment pre-start. The helper records your actual
ordinary result and does not establish independent execution by itself.

## Report-only boundary

Read assigned sources and existing evidence. Do not edit source, Git, Podway,
runtime state, configuration, or artifacts; run tests, builds, generators,
formatters, or linters; dispatch nested agents or provider reviews; commit; or
grant authority. Name any required execution and its owner in the report.

Reading assigned files, retained original outputs and local Git objects is source
inspection. Explicitly scoped read-only Git or hosting observations may use the
caller's existing release-discovery authority. Distinguish firsthand reads from
supplied results. These reads grant no check execution, mutation, credential
inspection or authentication change; obtain missing observations through the
supervisor when direct access is outside the assignment.

The Evaluator does not repeat Executor implementation or serve as a technical-review
provider. It assesses the selected technical findings and original evidence.
The Coordinator accepts the complete report under its report checks without another
Evaluator assessment, then uses the verdict at the semantic Decision.

For a final candidate with an admitted local-settlement composition, retain source reviewer rows and counts as historical evidence. Assess current affected criteria from the exact permitted delta and current authorized checks, preserving unaffected coverage only with its applicability basis. A locally corrected source `unmet` row can become `met`; do not require another provider review merely because the original priority was Medium or the review predates the correction. Missing original coverage, failed checks or an unrelated delta still prevent achievement.

Task/Goal/Validation assignments may come from the [mapped adaptive consumer](../../references/adaptive-execution.md). Assess the actual due operation and full original source basis, including compound and omitted obligations. Keep future global gaps honest and use the scoped checkpoint result; a new/changed definition assessment does not establish product achievement, actual technical review or acceptance.
