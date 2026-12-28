# Procedure Node Contracts

Podway enforces the declared graph and records caller-supplied evidence.
Aquarium verifies its meaning against the exact work unit, current cursor,
approved target and original authorities. Read selected complete values through
[scoped evidence pagination](podway-integration.md#scoped-evidence-and-authoring).
A transition does not select evidence by itself.

The [five managed exemplars](adaptive-procedures.md#managed-base-and-group-exemplars)
use Base `podway.procedure/v3` and `podway.execution-group/v1`. The Design and
War Room Bases have native document version `"2"`. The other Bases and all
Default Groups have version `"1"`. The unskippable Anchor precedes activation
and the unique Group `return-group-result` terminal supplies the Base's declared
result items. Use `scope: local`, `scope: plan` and `scope: execution_result` for
native evidence and guards. The immutable Base continuation owns approvals,
application, commit gates and final assessment/disposition.

| Family | Base Anchor | Group work | Base continuation |
| --- | --- | --- | --- |
| Task | `record-plan` | Delivery, verification, independent assessment, review and local settlement | `task-basis` through `task-proof-decision`, outcome, approval and `closeout` |
| Goal | `record-goal-plan` | Goal work, verification, independent review assessment and settlement | `goal-basis` through `goal-proof-decision`, outcome, approval and `closeout` |
| Validation | `capture-baseline` | Audit, bounded remediation, final review and independent assessment | `validation-basis` through `validation-proof-decision`, outcome, approval and `closeout` |
| Design | `capture-context` | Read-only discovery, draft, QA and separate `assess-quality` | `design-basis`, `approve-diff`, `apply-documents`, `evaluator-design`, `record-review-applied`, `approve-application`, `assess-goal`, `closeout` |
| War Room | `capture-baseline` | Read-only investigation, proposal, QA and separate `assess-quality` | `diagnosis-basis`, `approve-diff`, `document`, `evaluator-diagnosis`, `record-documentation-outcome`, `approve-documentation`, `assess-goal`, `closeout` |

Delivery and Validation Anchors require independent `plan-assessment-check`
with `accepted_outcomes: [pass]`. Squad Goal requires both
`task-plan-assessment-check` and `epic-plan-assessment-check`. Design and War
Room Anchors capture context and baseline. Repeat the due check on return to
Anchor. An independent Evaluator Action supplies each evaluation-based
Decision, applying symmetric two-sided judgment that flags both **missing
requirements** and **unnecessary additions** (unrequested abstractions,
duplicate invariant guards, or speculative test/benchmark additions not tied to
an original requirement or reachable defect) as scope-exceeding `rework`
(recording the excess as `unmet` on the violated issued criterion or scope
boundary rather than inventing a new criterion row),
without demanding unmandated future hardening or new benchmark harnesses. `decision_entry` and `next_decision_entry` are observed ordinals.
The native guards use typed evidence, including the three predicates for
guarded replan.

## Task Procedure

At `record-plan` approve the exact Task and capture both the independent plan
check and review carryover. Delegate only the due Task phases within the
selected Group. `refine` allows `skip: {allowed: true, reason_required: true}`.
Small, self-evident diffs lacking duplication or extra indirection qualify as
refinement-inapplicable (also skipping `task-refine`'s bundled Deslop pass),
and the Coordinator records a concise skip reason.
Verification retains implementation evidence and selects refinement evidence
optionally.
Use `reason: {required: true, prompt: ...}` for a Decision requiring explanation.

## Goal Procedure

Keep one approved bounded Goal scope per member Task, pre-validation
correction or closeout work unit. `assess-work` and `assess-review` retain
independent judgments. `assess-local-settle` precedes `decide-local-settle`.
Retain ordinal-two hardening disposition and the pinned
`review-route-binding-check`. Carry the three work-unit review ordinals and one
confirmation across Group replacement. More work needs its original scope and
applicable authority.

`goal-proof-decision` accepts `verify-achieved` only with `execution-status`
equal to `completed` and passing completion evidence. A stopped Group may be
natively completed and must reach `record-nonachievement` instead. At
`approve-closeout` distinguish actual Master approval from applicable delegated
acceptance. The Base `closeout` owns delegated terminalization and verified
commit/no-commit evidence. Historical v2 named this separate placement `delegated-closeout`.

## Packaged Task Goal in Epic Handler

The dedicated Handler Goal pair assigns native Task/Epic assessment and
carries contributor, review and settlement evidence into the Base suffix.
Base `task-acceptance`, `task-commit-decision`, `task-apply-records`,
`task-commit` and `task-postcommit` own the accepted target and effects before
`task-goal-outcome` and `task-closeout`. An admitted member grant is one-time.
Record actual user or delegated acceptance with its exact evidence. For Squad,
preserve distinct Task/Epic plan judgments, contributor mapping and Writer
settlement. See [packaged Handler execution handoff](#packaged-handler-execution-handoff).

## Validation Procedure

The independent audit supplies `decide-audit`. A scoped correction returns
through `settle-remediation-group` and `decide-remediation-return` by
`effect: rework` to audit or user direction. The remediation-return Decision
cannot replan. Final review and local settlement each require their own
independent assessment. Use `validation-proof-decision` to keep stopped results
out of achievement and `closeout` for any permitted delegated closeout.
Standalone cold validation requires actual Master acceptance. Packaged Epic
Validation keeps correction-group acceptance and commit intermediate and
reserves `epic-master-acceptance`, `epic-apply-records`,
`epic-closeout-commit` and `epic-postcommit` to the Base final path.

## Design Procedure

`discover` and `quality` receive factual Executor evidence and separate
Coordinator `control-direction`, `control-scope` and
`control-direction-evidence`. The Coordinator derives these inputs from current
authority and original scope. The read-only Group emits the proposed diff
digest after QA and independent `assess-quality`. The Base checks
`approve-diff` before an application owner writes canonical documents, then
requires independent applied-result assessment and final acceptance.
A changed draft returns through the declared Base replan path.

## War-room Procedure

`investigate` and `quality` use the same distinct Coordinator-owned secondary
`control-direction`, `control-scope` and `control-direction-evidence` alongside
primary factual investigation, proposal and QA evidence. `assess-quality` is
independent. The Group proves `no-unapproved-product-diff`. The Base requires
pre-write exact diff approval for diagnostic records and verifies that proof
after authorized application. Product and shared-service behavior stay
read-only. Incomplete investigation and substantiated no-work have their own
accepted outcomes. A document or no-change approval grants no implementation.

## Compatibility classification

Native validity checks each file. Handler compatibility checks their joined
interface, current bindings, actual role/evidence/route coverage and Base
governance. Preserve same-ID customizations and distinguish unqualified
semantics from an incompatible interface. Only current v3 bindings admit active
work. Historical schema and provenance checks preserve prior identities.
Settle older sessions under their compatible original writer.
[Design Regression](adaptive-execution.md#design-regression) owns the five Anchor
return/escalation cases, Coordinator settlement and pre-rework authority.

## Packaged Handler execution handoff

Use [mapped Handler roles and evidence](epic-orchestration.md#mapped-handler-roles-and-evidence)
and [packaged Handler entry](adaptive-execution.md#packaged-handler-entry-and-succession)
for exact qualified Goal/Validation pairs, original role results, selected Group
and succession. The separate effect owner returns its verified receipt before
Base closeout. A handoff of execution evidence is distinct from an unavailable
Markdown plan attachment in the shipped v3 binding.
