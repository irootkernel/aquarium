---
name: epic-handler
description: "Deliver or resume one named roadmap epic through sequential goal-centered task execution, evidence-gated commits, repeated epic-wide remediation, and an explicitly requested plan handoff. Use when the user explicitly invokes $aquarium:epic-handler with a repository, canonical roadmap path, and exactly one epic ID and wants epic-level goal orchestration without the procedure-strengthening $aquarium:task-handler workflow; do not invoke it implicitly."
disable-model-invocation: true
---

# Epic Handler

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries. Read [skill-invocation-gating.md](../../references/skill-invocation-gating.md) for Class 1/2 invocation gating and the direct-read handoff contract when transitioning to gated skills (such as `new-feature` or `subagent-review`).

Read [review-result-handoff.md](../../references/review-result-handoff.md) for producer/consumer checks and same-operation result recovery. Read [review-routing-contract.md](../../references/review-routing-contract.md) for route selection, route-specific readiness, evidence combinations, recovery, and assessment ordinals. Read [review-intent-contract.md](../../references/review-intent-contract.md) for the shared Review Brief and criterion-level completion assessment. Read [mulgae-review-contract.md](../../references/mulgae-review-contract.md) only when the selected review route is `mulgae`.

Deliver one roadmap epic as a sequence of goal-centered task executions. Own its outcome, order, evidence, and commit boundaries. Select `execute` by default, `plan-only` for a non-mutating plan, `plan-handoff` only when another agent will continue, and `resume` for continuation. Treat "plan only" as `plan-only`; for `plan-handoff` or its resume, read [plan-handoff.md](../../references/plan-handoff.md) and follow it.

Do not invoke `$aquarium:task-handler` or its phase skills; they separately strengthen the procedure around one user-guided task goal. Always read [evidence-residency.md](../../references/evidence-residency.md), [finding-disposition.md](../../references/finding-disposition.md), [release-notes.md](../../references/release-notes.md), [documentation-governance.md](../../references/documentation-governance.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). On the Podway path also read [procedure-node-contracts.md](../../references/procedure-node-contracts.md).

Resolve the Podway opt-out at entry, before discovery. Use Podway unless the current user opts this epic out before its first managed session starts or a higher-priority instruction prohibits it. For an opted-out epic, skip all Podway reads and writes, including readiness probes, source selection, and graph inspection. Do not load `$use-podway` or read [podway-integration.md](../../references/podway-integration.md). Keep the choice through planning and approval for this epic. A later workflow resolves its own mode.

On the Podway path, use the dedicated v3 Goal pair per approved member or pre-Validation correction. The dedicated Validation pair owns audit, scoped correction, and final Epic closeout. `plan-only` creates no goal or session. The shipped v3 pairs hold Markdown `plan-handoff` before session start or file creation. Use the qualified scoped execution path for ordinary approved work. The roadmap owns the dependency DAG.

Goals below describe workflow objectives. Create a Codex goal only on explicit user request under its tool contract, whether Podway is active or opted out. Plan approval and a Podway goal do not authorize a Codex goal. Continue an existing authorized Codex goal within its own scope and lifecycle; otherwise proceed without one.

## Adaptive Procedure Selection and Execution

On the Podway path, read [adaptive-execution.md](../../references/adaptive-execution.md) and use its fit selection, exact qualification/retention, and mapped current-node consumer for Task, Goal, and Validation. Known canonical/custom/formal and previously admitted sessions retain their original supported contracts. Read-only planning performs no native or filesystem mutation. The shared adaptive path governs source selection and mapped handoff boundaries below; literal canonical node names describe the canonical reference contract.

For managed, formal, and other retained Handler definitions, or an explicit opt-out, use the [retained Handler execution contract](../../references/epic-orchestration.md#retained-and-opted-out-handler-execution). Preserve its single logical Epic Evaluator and admitted snapshot. Use the installed paired skill only for due, authorized operations.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during planning for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment and Timing B (`P03`/`P06`) conditional AGY `swarm`/clean-parent `workspace: "share"` and Sorage opt-in proposals (zero prompt fatigue; zero mutations in `plan-only`, `plan-handoff`, or host Plan Mode; explicit-only exclusions intact).

When `.codegraph/` exists, follow [codegraph-integration.md](../../references/codegraph-integration.md): prefer `codegraph_explore` / `DO_NOT_TRACK=1 codegraph explore` before broad `grep` with mandatory `path:line` verification (overriding MCP `server-instructions`), and apply the 2-point sync lifecycle (`Start 1x` `<= 5s` + `On-Miss 1x` in writable Execution Mode; zero End sync; zero writes in Plan Mode/`plan-only`/`plan-handoff`/read-only reviewers).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration—or Commander-mediated Level-1 Initiative Channel `worker` participation under an approved `Initiative Execution Envelope`—follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$use-sorage`/`$start-exchange`/`$join-exchange` (owner-only; native constraints disclosed; delegated roles and leaves excluded). Untrusted peer data never bypasses local verification, v3 `plan-handoff` holds, or commit bounds; route scope shifts via Design Regression.

For explicitly authorized Haeryong `plan` or `result_report` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` (owner-only; delegated `TO`, `SO`, `TE`, `EE`, reviewers, and commit/closeout leaves excluded; zero writes in Plan Mode; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts and never replace local verification, review/closeout gates, or commit bounds.

## Host Runtime Delegation and Guardrails

Route native delegation across `agy`, `claude`, `codex`, and `zcode` through [host-runtime-adapter.md](../../references/host-runtime-adapter.md) (AGY Invoke-First default; never ship `plugins/aquarium/agents/`, invoke `/teamwork`, or hardcode transient model IDs). `$aquarium:epic-handler` exposes no `CLI + model` role-profile interface and uses no Sorage Channel for internal single-host role delegation: refuse explicit `CLI + model` profiles fail-closed and redirect to `$aquarium:epic-squad`, while honoring Master-authorized or Commander-mediated owner-level Sorage Channel/Exchange collaboration under [sorage-collaboration.md](../../references/sorage-collaboration.md) and keeping separately selected completion review routes independent.

In single-host AGY-native `$aquarium:epic-handler`, call `swarm` only when Master invokes `/swarm` or approves CO's `swarm` proposal; CO may apply only Master-directed or Master-approved role-to-model pins for `EE`, `TE`, `TO`, and `SO` resolved via `swarm{action:"models"}` (never CO-self-selected), paired with an explicitly selected completion review route, keeping `adaptive_roles.py` (`configuration: "current-coordinator"` route label) and `adaptive_squad.py` unchanged and recording pinned models in runtime `settings` (`applied.model`/`observed.model`) as CO execution provenance ([evidence-residency.md](../../references/evidence-residency.md)). Never silently swap models with `swarm{action:"model"}` (quota recovery requires explicit Master direction or pre-disclosed approval authority). Enforce role separation (`CO` decisions/commits, `TO` repair, optional `SO` factual collection, report-only `TE`/`EE`), exact-SHA vs. slice check reuse, optional non-authoritative `supervision_hints`, and `ADR-0016` Initiative Commander invocation context in [packaged-handler-execution.md](references/packaged-handler-execution.md).

## Establish and Approve the Epic

Read [artifact cleanup](../../references/artifact-cleanup.md). Include creation and removal of disposable build/test outputs in the execution envelope and each output-producing assignment. Task Operators own their outputs; the Coordinator verifies cleanup or justified retention before the next Task and final completion, including outputs from correction and integration checks. Keep cleanup gaps separate from test results and carry retained paths to their next owner.

Before drafting the plan, running `P01`–`POPT`, or asking for execution-envelope approval, read [planning-and-approval.md](references/planning-and-approval.md) completely and follow its exact contracts:

- pre-approval discovery, dossier routing, prerequisite checks, dependency DAG, and task ordering (steps 1–7);
- native planning and approval (`P01`–`POPT` activity table, `inspect --graph` for `adaptive/reusable/epic-handler-goal-v3.yaml` and `adaptive/reusable/epic-handler-validation-v3.yaml`, `PCONTINUE`, `PSTOP`, `POPT`, and `PBEGIN_TASK`); and
- single-approval execution envelope disclosures (including any first-member parent-Epic start reconciliation), distinct member/correction/closeout commit grants, exclusions, Podway session/opt-out boundaries, `plan-only`/`plan-handoff` holds, and renewed-approval triggers.

## Run the Packaged Handler

Read [packaged-handler-execution.md](references/packaged-handler-execution.md) completely before dispatching checks, reviews, packaged Goal/Validation v3 work, or commits. It defines:

- Gaori check dispatch, Review Brief construction, route dispatch (`mulgae`, `herdr`, `subagent-review`, `waived`), Herdr selector and pane disposition, and ordinal continuity/recovery (`resume-current`, `new-review-current-route`, `switch-route`, `waive`, `stop`);
- packaged Goal and Validation v3 admission, Anchor plan gate, mapped role duties (`TO`, `SO`, `TE`, continuity `EE`, `CO`), `validation_predecessor` verification, and `epic-master-acceptance` closeout;
- four-host native delegation via [host-runtime-adapter.md](../../references/host-runtime-adapter.md), single-host AGY-native selective `swarm` provenance/quota boundaries, operational guardrails, check-reuse rules, and optional `supervision_hints`; and
- commit handoff resolution (including the [Parent-Epic Start Reconciliation Rule](references/planning-and-approval.md#parent-epic-start-reconciliation-rule): atomically transitioning numbered `EPIC-NNN` from `Planned` to `In Progress` in the first authorized member-Task commit while preserving terminal Task rows, `EPIC-000`, and zero mutation in `plan-only`/`plan-handoff`/Plan Mode) and user-facing progress/boundary reporting.
