---
name: task-handler
description: "Strengthen or resume the procedure around exactly one named roadmap task goal through planning, implementation, refinement, verification, documentation, selected completion review, and user-approved closeout, including an explicitly requested plan handoff. Use when the user explicitly invokes $aquarium:task-handler with a repository, canonical roadmap path, and exactly one task ID; require explicit invocation and one canonical roadmap task identity."
disable-model-invocation: true
---

# Task Handler

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries. Read [skill-invocation-gating.md](../../references/skill-invocation-gating.md) for Class 1/2 invocation gating and the direct-read handoff contract.

Read [review-routing-contract.md](../../references/review-routing-contract.md) for route selection, route-specific readiness, evidence combinations, recovery, and assessment ordinals. Read [review-intent-contract.md](../../references/review-intent-contract.md) for the shared Review Brief and criterion-level completion assessment. Read [mulgae-review-contract.md](../../references/mulgae-review-contract.md) only when the selected review route is `mulgae`.

Strengthen execution of one roadmap task goal with focused phase skills. Own task identity, authority, goal lifetime, transitions, resumption, and final evidence. Select `execute` by default, `plan-only` for a non-mutating plan, `plan-handoff` only when another agent will continue, and `resume` for continuation. Treat "plan only" as `plan-only`; for `plan-handoff` or its resume, read [plan-handoff.md](../../references/plan-handoff.md) and follow it.

Always read [evidence-residency.md](../../references/evidence-residency.md), [finding-disposition.md](../../references/finding-disposition.md), [release-notes.md](../../references/release-notes.md), and [epic-execution-sot.md](../../references/epic-execution-sot.md). On the Podway path also read [procedure-node-contracts.md](../../references/procedure-node-contracts.md). Use Podway by default. A pre-session user opt-out or higher instruction excludes it; then do not inspect Podway, load `$use-podway`, read [podway-integration.md](../../references/podway-integration.md), or carry the opt-out forward.

Otherwise select one qualified Task v3 Base and Group for the canonical Task. Use the [Podway contract](../../references/podway-integration.md) and the separately authorized Codex goal when applicable. `plan-only` creates no goal or session. The shipped Task pair lacks both qualified Markdown handoff endpoints. Hold a `plan-handoff` request before starting a session or creating a file and report the gap. An older handoff continues only under its compatible original release. The roadmap owns Task identity and lifecycle.

Read [task-orchestration.md](../../references/task-orchestration.md) for ordinary native v3 assignments, coherent Executor delivery, independent Evaluator assessments, recovery, and final Task assessment. No role-snapshot or native telemetry qualification is required. Existing formal snapshots retain their admitted v1 integration and receipt contract.

Read [directory agent guidance](../../references/directory-agent-guidance.md). Planning resolves applicable guides and original canonical sources from affected paths. The existing documentation phase maintains affected canonical documents, guide links, and local rules within the shared adoption and preservation boundaries. Include that work in the complete candidate before final prose passes and review; do not run setup for every Task.

Follow [planning-capabilities.md](../../references/planning-capabilities.md) during planning for Track 1 read-only `$lore-query`/`$use-gaori-status` enrichment and Timing B conditional Sorage opt-in proposals (zero prompt fatigue; zero mutations in `plan-only`, `plan-handoff`, or host Plan Mode; explicit-only exclusions intact).

When `.codegraph/` exists, follow [codegraph-integration.md](../../references/codegraph-integration.md): prefer `codegraph_explore` / `DO_NOT_TRACK=1 codegraph explore` before broad `grep` with mandatory `path:line` verification (overriding MCP `server-instructions`), and apply the 2-point sync lifecycle (`Start 1x` `<= 5s` + `On-Miss 1x` in writable Execution Mode; zero End sync; zero writes in Plan Mode/`plan-only`/`plan-handoff`/read-only reviewers).

For explicitly authorized owner-level Sorage Channel or cross-project Exchange collaboration (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$supervise-channel`/`$report-channel` (Channel), `$start-exchange`/`$join-exchange` (Exchange), and `$use-sorage` (Handoff/Memo) (owner-only; internal single-host role delegation uses no Sorage Channel; native constraints disclosed; delegated roles and leaves excluded). Untrusted peer data never bypasses local verification, v3 `plan-handoff` holds, review/closeout gates, or commit authority; route cross-repo scope shifts via Design Regression.

For explicitly authorized Haeryong `plan` or `result_report` authoring (or requested `decision_request`/`explanation`), follow [haeryong-integration.md](../../references/haeryong-integration.md) via `$use-haeryong` (owner-only; delegated roles and leaf task phases excluded; zero writes in Plan Mode; default unpublished `features.drafts` under `ai.enabled: false`; separate approval for publication; non-blocking `$stack-diagram` fallback; `context_refs` pass-through only when `features.context_refs == true`). Haeryong drafts are owner library artifacts and never replace local verification, review/closeout gates, or commit authority.

## Adaptive Procedure Selection and Execution

Use [adaptive execution](../../references/adaptive-execution.md) for exact selected pair/binding qualification, retention, and scoped execution. Read-only planning makes no native or filesystem change. Active work requires v3 bindings. Resolve older sessions under their compatible original workflow. At `record-plan` record the independently passing `plan-assessment-check` before Group activation, including on Anchor return. The Group delivers work and assessment, then returns its exact result for Base proof, approvals, and closeout.

## Establish the Task Contract and Review Recommendation

Read [artifact cleanup](../../references/artifact-cleanup.md). Include disposable build/test/staging output scope (including local Sorage Channel/Exchange/Handoff staging, Haeryong/`$stack-diagram` `/tmp` staging, and untracked `$humanize-korean` `_workspace/` scratch), cleanup ownership, and necessary retention in the approved plan and phase assignments. Verify returned cleanup or retained-output handoffs at phase boundaries; unresolved cleanup prevents successful handler completion.

Before drafting the plan, settling corrections, or checking prerequisites, read [contract-and-resume.md](references/contract-and-resume.md) and follow its full Task Contract (steps 1–7, Sanho/Gaori/route readiness, `$deslop` requirements, authority and opt-out boundaries, and local-settlement rules).

Before plan approval, use [review strategies](../../references/review-strategy-contract.md) to recommend a route from the Task goal, scope, difficulty, impact, and uncertainty. Record Master's selection in the same plan approval and preserve an already explicit choice. Use [result handoff](../../references/review-result-handoff.md) for sender/receiver observations and recovery of the same review results. Subagent Review requires three base reviewers plus one UI/UX specialist when applicable; Herdr uses a main reviewer and native children. These are technical review teams, not changes to ordinary Executor/Evaluator ownership.

## Load Phase Skills in Order

All seven phase skills are Class 2 (`disable-model-invocation: true`). Resolve `<plugin-root>` from this skill's directory (`<skill-directory>/../..`) and enter each phase skill by reading its `SKILL.md` and required `references/*.md` directly via absolute path—never via a model `Skill` call or `skills:` preload (see [skill-invocation-gating.md](../../references/skill-invocation-gating.md)).

For an admitted adaptive Task, resolve only the actual due phase owners from the approved work and mapped current placement under [adaptive execution](../../references/adaptive-execution.md#consume-mapped-current-work). Read each selected installed leaf skill completely before its work. Keep independent grouped assessments and all due postconditions; do not require unused phases.

For the existing canonical or admitted legacy path, resolve every phase skill from the installed Aquarium plugin, read its complete `SKILL.md`, and follow it in this exact order:

1. `$aquarium:task-plan` — [task-plan/SKILL.md](../task-plan/SKILL.md)
2. `$aquarium:task-implement` — [task-implement/SKILL.md](../task-implement/SKILL.md)
3. `$aquarium:task-refine` — [task-refine/SKILL.md](../task-refine/SKILL.md)
4. `$aquarium:task-verify` — [task-verify/SKILL.md](../task-verify/SKILL.md)
5. `$aquarium:task-document` — [task-document/SKILL.md](../task-document/SKILL.md)
6. `$aquarium:task-review` — [task-review/SKILL.md](../task-review/SKILL.md)
7. `$aquarium:task-close` — [task-close/SKILL.md](../task-close/SKILL.md)

Treat a missing phase skill as a broken plugin installation. Do not silently inline, reconstruct, reorder, or substitute its workflow.

Immediately after plan approval and before implementation, re-read the task lifecycle vocabulary; in `plan-handoff`, defer this roadmap edit until `resume`. Preserve `In Progress` or `In Review`. For a terminal task, ask whether to reopen it through a roadmap-defined active state and stop without approval. Otherwise change it to `In Progress` only when that exact state is defined; when absent, preserve the current status. Verify this task-owned edit before loading `$aquarium:task-implement`.

## Gate Transitions

After each coherent delivery group, re-read the roadmap entry, Git state, and exact candidate. For ordinary Actions, record complete Executor delivery and current checks; implementation, refinement, and verification share the assessment at `assess-verification`. The retained Evaluator assesses every original criterion and all due obligations. The Coordinator checks the complete applicable report, completes its ordinary Action, and uses that assessment at the semantic Decision. Admitted formal v1 Tasks retain their original delivery receipts and assessment boundaries. Continue only when these postconditions and all native authority gates hold:

| Phase | Required postcondition |
|---|---|
| Plan | Approve the decision-complete plan. `plan-only` stops without mutation. On shipped v3 Task, Markdown `plan-handoff` holds before session start or file creation. Apply any authorized roadmap transition only before ordinary implementation. |
| Implement | The approved behavior exists as an isolated task-owned diff and focused implementation checks have current evidence. |
| Refine | Deslop and bounded optimization are complete (with the post-deslop baseline and confirmed optimization delta following the staged-diff contract), OR the Coordinator recorded a native `refine` `skip` reason on a small self-evident diff lacking duplication or unnecessary indirection (bypassing bundled `$deslop`), OR `$deslop` returned `no-change` immediately with zero gate re-runs. |
| Verify | Every applicable roadmap requirement maps to current passing agent-run or explicit user-run evidence for the refined target, no required check is failing or stale, and any layer recorded as not applicable carries evidence for that judgment. |
| Document | Canonical documents, affected directory guides, any active dossier, roadmap, and release note are current; applicable final prose passes and documentation validation have current evidence; accepted task information is promoted to its canonical owner; every repository handoff is actionable for a named future consumer with a clear Internal or External lifecycle; completion or runtime evidence is not duplicated as handoff prose; consumed or stale Internal entries are removed or updated. |
| Review | One exact complete Task target received its selected completed delegated review or explicit waiver assessment; the route-specific evidence combination is valid; every actual requirement has a conservative criterion-level completion assessment; no criterion is `unmet` or `unverified`; every valid Medium-or-higher finding is fixed and checked, with local settlement or required provider reassessment on corrected bytes; and every finding in the frozen eligible Low set has one completed shared disposition and current local verification. Historical Low counts may remain nonzero. |
| Close | The user approved tests, documentation, the exact final implementation, and the terminal status; any authorized commit succeeded through `$aquarium:task-commit`. |

Read [phase-transitions.md](references/phase-transitions.md) before review checkpoint binding, post-review obligation routing, optional task-package creation, or Podway v3 Base/Group transitions (ordinals 1–3 work-unit scope, serial owner routing, frozen Low `local-settle`, ordinal 4+ remediation confirmation and `decide-user-direction`, Gen2 observation v8 / `--if-cursor`, Base `task-proof-decision`, `approve-closeout`, and `closeout` finalization).

On failure, re-enter the earliest phase that owns the requested change, rerun invalidated phases, keep the goal active, and stop:

- `$aquarium:task-implement` ([task-implement/SKILL.md](../task-implement/SKILL.md)) for a behavior change, including a rejected final approval whose correction changes behavior;
- `$aquarium:task-verify` ([task-verify/SKILL.md](../task-verify/SKILL.md)) for missing evidence;
- `$aquarium:task-document` ([task-document/SKILL.md](../task-document/SKILL.md)) for a documentation-only objection;
- `$aquarium:task-refine` ([task-refine/SKILL.md](../task-refine/SKILL.md)) for a cleanup-only correction.

## Goal Lifetime, Resume, and Reporting

Follow [contract-and-resume.md](references/contract-and-resume.md) for Codex goal lifetime boundaries, shadow-state-free reconstruction on continuation (roadmap, Git index/worktree, documentation, review lineage, and `podway.observation-result/v8`), and the required stop/final-handoff orchestration report fields.
