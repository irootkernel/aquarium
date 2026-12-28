# Ordinary native agent orchestration

## Contract status and authority

These ordinary v3 interfaces govern aligned handlers, role instructions,
helpers, and five bundled Procedures. Installed handlers and immutable sessions
retain their admitted contracts until an authorized managed update and
compatible successor. Source alignment does not establish installed results.

Roles use supported native subagents of the Coordinator's harness under the
three-tier [host-runtime-adapter.md](host-runtime-adapter.md) hierarchy
(`host-runtime-adapter.md` -> `hosts/<host>.md` -> autoloaded rule / adapter):

- **Antigravity (`agy`):** [hosts/agy.md](hosts/agy.md),
  [aquarium-agy-runtime.md](../rules/aquarium-agy-runtime.md) — Invoke-First
  (`research`, narrowed `define_subagent`, sole-Writer `self`, opt-in
  `workspace: "share"` patch-harvest) plus Master-gated `swarm` (`epic-handler`
  live-catalog pinning, `epic-squad` same-model board, `release-qa`); never
  substitute for Herdr or use `plugins/aquarium/agents/` or `/teamwork`.
- **Claude Code (`claude`):** [hosts/claude.md](hosts/claude.md),
  [adapter.md](../hosts/claude/adapter.md) — `aquarium:{evaluator,operator,support-operator,subagent-reviewer}`
  (`model: inherit`, no default `isolation: worktree`); formal v1
  `bind_claude_delivery.py` stays on built-in `general-purpose`.
- **Codex (`codex`):** [hosts/codex.md](hosts/codex.md) — native Executors and
  read-only Evaluator on sequential shared checkout; keep
  [native-agent-mappings.md](native-agent-mappings.md) for formal v1 only.
- **ZCode (`zcode`):** [hosts/zcode.md](hosts/zcode.md) — built-in `Agent`
  without `<plugin>/agents/`; `$use-herdr-zcode` stays Herdr Squad `SO`-only.

Preserve explicitly selected supported models or harness defaults (no hardcoded
transient model IDs). Missing internal model telemetry does not block ordinary
work. Technical reviews keep their own provider and topology. Ordinary Podway
Actions record work without authenticating native calls; formal delegation keeps
the obligations summarized in [native-agent-mappings.md](native-agent-mappings.md).

## Retained contracts

Standalone formal v1 and ordinary v2 Markdown files are retired. Their
retained-continuation semantics stay active inline:

- **Ordinary v2 retained continuation:** Historical `aquarium.assignment/v2`
  inputs keep Orchestrator/Primary, Worker, and Judge roles and
  `aquarium.{worker-handoff,judge-assessment,orchestration-checkpoint}/v2` IDs.
  `prepare_assignment.py` / `render_dispatch.py` select
  `ordinary_assignment_v2.py` only for explicit `aquarium.assignment/v2` and
  emit `aquarium.prepared-dispatch/v2` without translating roles. Current
  handlers produce v3 only; continue admitted v2 sessions with their compatible
  original writer and release.
- **Formal v1 retained continuation:** Admitted formal v1 sessions retain
  original role snapshots, `aquarium.{worker-handoff,judge-assessment,orchestration-checkpoint}/v1`
  schemas, separate task/configuration/result/Podway digest domains, and genuine
  Podway receipts per [native-agent-mappings.md](native-agent-mappings.md). Never
  reinterpret an admitted formal snapshot as ordinary v3.
- **Adaptive v1/v2 definitions:** Current v3 uses `coordinator`, `executor`,
  `evaluator`; v1/v2 definitions stay solely for identity and refusal until
  Wave 4B retirement. Keep v3 schema versions distinct from Podway versions.

## Roles and assessment boundaries

| Role | Responsibility | Boundary |
| --- | --- | --- |
| Coordinator | Scope, authority, assignments, reconciliation, Decisions | Owns approvals, lifecycle, checks, reviews, grants; never attributes delegated acceptance to Master |
| Executor | Research, implementation, docs, refinement, checks | Stays within assigned effects; one mutating Executor per shared checkout |
| Evaluator | Independently assess due obligations vs. original sources | Report only; no edits, checks, nested dispatch, lifecycle, or grants |

Keep one logical Evaluator per invocation when supported; cold validation uses
a fresh Evaluator. Coordinator self-checks are never Evaluator results, and
Evaluator reports are never recursively evaluated. Boundaries:

- **Task:** approved plan; delivery/refinement/checks; completion with review and corrections.
- **Epic / Goal:** member/correction outcome; integration, overall purpose, review, internal validation.
- **Validation:** original/refreshed audit, correction groups with checks, final integrated outcome.
- **Design:** context/discovery; draft, challenge, quality; approved application, verification, outcome.
- **War-room:** baseline/investigation; proposal/quality; approved doc or verified no-change outcome.
- **Release:** plan/QA readiness ([release-preparation.md](../skills/release-handler/references/release-preparation.md)), publication readiness before first mutation, and completion from original evidence ([publication-recovery.md](../skills/release-handler/references/publication-recovery.md)) under [release-orchestration.md](../skills/release-handler/references/release-orchestration.md) (`procedure: null` outside Podway).

Reconcile criteria (including omitted and parent constraints) as `met`, `unmet`,
`unverified`, or `not-applicable`. Evaluators apply symmetric two-sided
judgment—assessing both **missing requirements** and **unnecessary additions**
in plans and results—flagging unrequested abstractions, duplicate invariant
guards, or speculative test/benchmark additions not tied to an original
requirement or reachable defect as scope-exceeding `rework` (recording the
excess as `unmet` on the violated issued criterion or scope boundary rather than
inventing a new criterion row), and never demanding
unmandated future hardening or new benchmark harnesses themselves. Whole-goal
pass needs every mandatory item met or inapplicable; compound criteria keep
unassessed parts `unverified`.
Review findings are hypotheses until grounded in a due requirement and impact.
Source-only preparation follows [adaptive-procedures.md](adaptive-procedures.md#selection-and-source-only-preparation);
mapped execution follows [adaptive-execution.md](adaptive-execution.md).

## Ordinary v3 documents

Runtime records follow [evidence-residency.md](evidence-residency.md) (no
tracked logs, central state, collector, scheduler, or retry quota). Output
assignments carry [artifact-cleanup.md](artifact-cleanup.md) scope/owner.
Common fields: `schema`, `work` (repo, ID, objective, sources), `target`
(basis, base rev, scope, candidate bytes/inputs), `authority` (envelope,
`allowed`/`excluded` lists, grants, ordinals), `procedure` (public context or
`null`), `native` (harness, public handles, unknowns), `evidence` (inputs,
results, omitted checks, limits), and `gaps` (due work/uncertainty, next owner).
Material target, requirement, or check changes invalidate affected verdicts.

| Schema | Additional fields |
| --- | --- |
| `aquarium.assignment/v3` | `role` (`executor`/`evaluator`), purpose, `instructions`, `deliverables`, `success_criteria`, `checkpoint` |
| `aquarium.executor-handoff/v3` | `assignment`, delivered/missing `deliverables`, `changed_artifacts`, `results`, settlement, `next_owner` |
| `aquarium.evaluator-assessment/v3` | `assignment`, Executor refs, `checkpoint`, `criteria`, `applicability`, review limits, `verdict` (`pass`/`rework`/`evidence-needed`), nonfinal `checkpoint_result` (`pass`/`fail`/`inconclusive`) |
| `aquarium.orchestration-checkpoint/v3` | Native/workflow state, known results, `pending_operations`, candidate/criteria, consumed grants/ordinals, frozen scope, `next_owner` |

Optional `ordinary_assignment.py` returns `aquarium.assignment/v3` or
`aquarium.prepared-dispatch/v3` (`dispatch_text`, no formal bindings). Phase
reports never substitute for final pass; pre-start suitability leaves Evaluator
handles unknown (`not-dispatched`) and never copies Executor handles.

## Recovery and breaking updates

Reconnect known agents first and reconcile uncertain work before replay. Before
replacing a mutating Executor, transferring Writer authority, or issuing Podway
`v3` Design Regression (`group replan`, `replan_decisions`, `goal revise`),
settle the Executor and descendants (on AGY: `invoke_subagent` and `swarm`
workers, patch-harvested before `workspace: "share"` release/`kill` per
[hosts/agy.md](hosts/agy.md)). Replacement Evaluators re-establish
applicability without resetting grants, ordinals, or stopped-work bounds.
Design and War Room Bases are version `"2"`; other Bases and all Default Groups
are version `"1"`. Preserve prior
sources, customizations, immutable sessions, and digest domains. Keep
structural, synthetic, development, release, and Master acceptance separate.

## Producer and consumer alignment

Helpers are optional for ordinary dispatch; prose checks do not verify roles.

| Owner | Alignment |
| --- | --- |
| [Task](../skills/task-handler/SKILL.md), [Epic](../skills/epic-handler/SKILL.md), [Validator](../skills/epic-validator/SKILL.md), [Release](../skills/release-handler/SKILL.md) handlers | Produce v3 assignments/checkpoints; consume actual handoffs/assessments; separate acceptance and commits |
| [New feature](../skills/new-feature/SKILL.md), [new project](../skills/new-project/SKILL.md), [refactor](../skills/refactor/SKILL.md), [war-room](../skills/war-room/SKILL.md), `task-*` phases | Grouped native roles or v3 handoffs preserving exact-diff, leaf, direct, and non-Git bounds |
| [Executor guidance](executor-guidance.md), [Goal Evaluator](../skills/goal-evaluator/SKILL.md), [agent-orchestration.md](agent-orchestration.md), [native-agent-mappings.md](native-agent-mappings.md) | Separate ordinary v3 from retained formal v1 / ordinary v2 continuation and v1 digest domains |
| [Task](task-orchestration.md), [Epic](epic-orchestration.md), [Validation](validation-orchestration.md), [Design/diagnosis](design-diagnosis-orchestration.md), [node contracts](procedure-node-contracts.md), [five Procedures](../assets/podway/procedures/) | Grouped responsibilities, evidence selectors, Decision consumers; no formal `delegation` defaults |
| `goal-evaluator/scripts/{prepare_assignment,render_dispatch,ordinary_assignment,ordinary_assignment_v2}.py` and formal binders (`bind_prepared_delivery.py`, `bind_claude_delivery.py`, `map_native_delivery.py`, `read_codex_thread.py`) | Route v3/v2/v1 by schema; never synthesize formal v1 provenance from v2/v3 |
| `inspect_tools.py`, `tests/unit/test_procedure_alignment_contracts.py`, `tests/test_inspect_tools.py`, `tests/podway_runtime_qualification.py` | Executable routes, classification, and separate historical formal receipt coverage |
