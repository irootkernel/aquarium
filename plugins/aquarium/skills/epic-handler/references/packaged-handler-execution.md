# Epic Handler: Review Routing and Packaged Handler Execution

Read this reference from `epic-handler` when dispatching Gaori checks or review checkpoints, managing review ordinals and recovery, running packaged Goal/Validation v3 procedures, resolving four-host native delegation and operational guardrails, or preparing commit handoffs and progress reports.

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

## Host Runtime Delegation, Selective Swarm, and Guardrails

Resolve native worker delegation across all four supported hosts (`agy`, `claude`, `codex`, `zcode`) through [host-runtime-adapter.md](../../../references/host-runtime-adapter.md) (active host -> `references/hosts/<host>.md` -> native binding, preserving CO-only ownership of Podway, Sorage Exchange, Haeryong, Git staging, and commits). Keep AGY Invoke-First (`invoke_subagent`) as the primary default, and never ship `plugins/aquarium/agents/`, invoke `/teamwork`, or hardcode transient model IDs.

- **Single-host scope and profile refusal:** `$aquarium:epic-handler` exposes no `CLI + model` role-profile interface and provisions no Sorage Channel. Refuse explicit `CLI + model` role profiles fail-closed and redirect them to `$aquarium:epic-squad`. Separately selected technical completion review routes (`mulgae`, `herdr`, `subagent-review`, `waived`) remain independent of role profiles.
- **Master-authorized AGY-native selective `swarm`:** Dispatch AGY `swarm` only when Master explicitly invokes `/swarm` or approves CO's `swarm` proposal. When authorized, CO may apply only Master-directed or Master-approved role-to-model pins for `EE`, `TE`, `TO`, and `SO`, resolved via AGY's live model catalog (`swarm{action:"models"}`, never CO-self-selected), paired with an explicitly selected completion review route (such as `$aquarium:herdr-review`), without Sorage Channel overhead. Leave `plugins/aquarium/shared/adaptive_roles.py` and `plugins/aquarium/shared/adaptive_squad.py` (`resolve_profiles` closed keys) unchanged: keep `configuration: "current-coordinator"` as the native route label in `adaptive_roles.py` so packaged `reserve()` resolves cleanly (this route label does not imply model inheritance), and record the actual pinned model in runtime `settings` (`applied.model` / `observed.model`) as Coordinator runtime execution provenance under [evidence-residency.md](../../../references/evidence-residency.md) rather than fabricating Squad profile records or writing runtime model IDs into tracked docs.
- **No silent `swarm{action:"model"}` swaps:** CO must never silently swap a Master-pinned model. Active-swarm quota/capacity recovery in AGY `$aquarium:epic-handler` requires explicit Master direction at the failure boundary or pre-disclosed quota-recovery authority granted in the execution approval; `swarm{action:"model"}` is never a launch trigger. Enforce all AGY `swarm` worker, `/tmp` evaluator report isolation, opt-in `workspace: "share"` patch-harvest (at most one active `share` Writer settled and harvested before `kill`), `swarm{action:"status"}` settlement, no-`narrator`, and read-only status-only optional `monitor` controls in [host-runtime-adapter.md](../../../references/host-runtime-adapter.md) and [hosts/agy.md](../../../references/hosts/agy.md).
- **Strict role separation:** `CO` owns orchestration, Decisions, acceptance, and commits; delegates technical diagnosis and repair to `TO`; delegates bounded factual collection to `SO` when delegated (zero Writer, verdict, finding-closure, acceptance, or lifecycle authority); and keeps `TE` and `EE` strictly **report-only** evaluation with zero implementation or repair duties.
- **Anti-over-verification and check reuse:** Stop remediation once required criteria and due checks are established; avoid speculative requirement tightening or redundant full reruns without a concrete changed input or risk trigger. Reuse a passing whole-candidate gate result only when all four invariants are unchanged: exact candidate repository tree SHA, relevant dependency revisions/digests, exact check command, and execution environment. Across bounded corrections, reuse unaffected check slices and evaluations only under [epic-squad-collaboration.md](../../../references/epic-squad-collaboration.md) when the cumulative delta preserves their inputs, coverage, relevant dependency revisions/digests, execution environment, and (for checks) exact command, while rerunning every affected check and any mandatory case skipped by fail-fast; honor exact-final repository gates, record the reviewed basis and verified delta accurately, and never relabel composed slice checks as a fresh whole-suite run.
- **Optional `supervision_hints` and no speculative Commander hooks:** CO may include optional, non-authoritative, provider-neutral `supervision_hints` (such as advisory heartbeat, stall, turn, or progress thresholds) inside child role briefs (`TE`/`TO`/`SO`/`EE`) without altering `resolve_profiles` closed keys, hardcoding transient model IDs, overriding Podway gates, role isolation, or acceptance, or granting new effect authority. Omit speculative cross-project Commander hooks unless explicitly defined by the approved procedure contracts.

## Commit Handoff and Progress Reporting

Hand off the commit only when the current checkpoint and exact grant make it due. Preserve the review and acceptance source, approved postimages, applicable grant, and verified post-hook state. The [commit contract](../../../references/adaptive-execution.md#packaged-handler-review-and-commit-resolution) governs new and verified existing commits.

For user-facing progress and boundary reports, lead with the epic or task goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, while keeping inter-agent handoffs unchanged. Report actual results, unsettled operations, remaining evidence, and the exact safe continuation. Publication remains a separate effect.
