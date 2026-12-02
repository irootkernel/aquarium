# Epic Handler: Review Routing and Packaged Handler Execution

Read this reference from `epic-handler` when dispatching Gaori checks or review checkpoints, managing review ordinals and recovery, running packaged Goal/Validation v3 procedures, or preparing commit handoffs and progress reports.

## Gaori Checks and Review Route Dispatch

When a selected check uses Gaori, read [gaori-integration.md](../../../references/gaori-integration.md). Require the agent performing the check to load and follow the installed `$use-gaori` skill before transport selection or execution, then consume the exact command result and evidence through that contract, including prerequisite routing and optional direct-command fallback.

Before each review, bind the effective route to the approved envelope or an explicit later route-change authority. Preserve the prior completed ordinal, assessment kind, finding lineage and dispositions, remaining review authority, and corrected target.

Establish one Review Brief containing:

- the named Task, Epic, or remediation goal;
- actual requirement set and authorities;
- base revision and exact target;
- ordered work or correction commits when present;
- included and excluded paths and artifacts;
- verification provenance;
- goal revision, assessment ordinal, assessment kind, mode, and approved scope.

Use the same brief for route preflight and execution. Dispatch exactly one selected route:

- **Mulgae:** through an executing agent that has loaded and follows the installed same-release `$use-mulgae`;
- **Herdr:** through `$aquarium:herdr-review` with an explicit reviewer and isolated supported target;
- **Subagent Review:** through `$aquarium:subagent-review` (entered via direct file read under [skill-invocation-gating.md](../../../references/skill-invocation-gating.md)) with three fresh base reviewers plus one UI/UX specialist when applicable; or
- **Waiver:** through a coordinator assessment of the complete brief. A waiver launches no reviewer and removes neither verification nor the final direct Epic audit.

For new member and whole-Epic Herdr checkpoints, use the [shared selector](../../../references/herdr-supervision.md#select-a-runtime-for-new-work) and carry that checkpoint's preflight adapter and private routing context in the approved dispatch handoff for revalidation. Preserve the original adapter-bound evidence for recovery and record immediate owned-resource closure after admission under [Herdr supervision](../../../references/herdr-supervision.md#admission-and-pane-disposition).

### Ordinal Continuity and Recovery

A completed delegated review or waiver assessment consumes exactly the next ordinal even when it reports findings or a failing Mulgae backend check. An incomplete or failed operation consumes none; native recovery inside the same operation reuses the pending ordinal. Switching after completion uses the next ordinal, while switching after an incomplete operation retains the pending ordinal.

Bind the caller-supplied ordinal continuity check to the goal revision, prior and current ordinals, selected mode, and authority. Bind the route check to the immediately preceding route and operation, effective route, requested direction, lifecycle settlement, findings, ordinal, goal revision, and remaining authority; `resume-current` fails when the effective provider differs from the preceding unsettled provider. Preserve route-specific evidence and never fabricate a run, publication, findings query, capture, or native digest. On failure, stop for explicit `resume-current`, `new-review-current-route`, `switch-route`, `waive`, or `stop`; active or uncertain native work must first reach a safe state through its owner, and no route changes automatically.

## Run the Packaged Handler

Use the dedicated [Goal and Validation v3 packages](../../../references/adaptive-procedures.md#packaged-epic-handler-task-goal), each with its exact `-default-v3.yaml` Group and v3 binding. Verify the independent Task and Epic planning evidence at its approved boundaries and pass the current Anchor plan gate before Group activation. Scope work to the mapped Group. Verify return and use Base proof, acceptance, record application, and the separate authorized commit. Preserve independent member and whole-Epic evidence and record only actual acceptance. Apply the [replan and rework authority gates](../../../references/adaptive-execution.md#design-regression).

After actual execution approval, use the [Handler admission and succession contract](../../../references/adaptive-execution.md#packaged-handler-entry-and-succession). Retain the exact selected Goal or Validation in the approved root before start. Verify its current running subject after begin. On resume reconcile the approval, current native and Git state, allowed residue, and preserved operations before assigning work.

Dispatch only the duties admitted at the current Action. Before preparing a packaged evaluator role, verify the actual plan approval and the original early EE association. A native Task Evaluator judges Task scope and the continuity Epic Evaluator judges due Epic scope. The Coordinator assigns authorized Task Operator and factual Support Operator work, records Decisions, and handles acceptance and commit authority. Use the selected technical-review route. See [mapped Handler roles and evidence](../../../references/epic-orchestration.md#mapped-handler-roles-and-evidence).

Enter packaged Validation only after the last approved substantive member settles as achieved with its original handoff disposition. Keep unfinished substantive work in scope. Check `validation_predecessor` against the exact cursor, approved member, and disposition receipt before the approved scoped start. Preserve the original evidence and remaining authority. Final Epic acceptance and closeout use Validation Base `epic-master-acceptance` and its scoped continuation. The standalone Validator stays independent.

## Commit Handoff and Progress Reporting

Hand off the commit only when the current checkpoint and exact grant make it due. Preserve the review and acceptance source, approved postimages, applicable grant, and verified post-hook state. The [commit contract](../../../references/adaptive-execution.md#packaged-handler-review-and-commit-resolution) governs new and verified existing commits.

For user-facing progress and boundary reports, lead with the epic or task goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, while keeping inter-agent handoffs unchanged. Report actual results, unsettled operations, remaining evidence, and the exact safe continuation. Publication remains a separate effect.
