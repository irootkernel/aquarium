# Workflow Runtime

An Aquarium workflow is an instruction-driven state machine executed by the active supported host agent (Antigravity AGY, Claude Code, Codex, or ZCode). The owning skill determines which repository authorities must be read, which effects are permitted, and which proof is required before a phase can advance.

## Invocation Path

1. The host agent matches an explicit user request to a public skill (or explicit user-invocation guidance in ZCode `0.18.0`, where `disable-model-invocation: true` is not enforced by the CLI). A parent skill may call a documented leaf skill when its contract authorizes that handoff.
2. The skill reads repository guidance, the named source of truth, Git state, and any required Procedure or tool state before proposing a change.
3. Read-only discovery establishes exact scope and reports ambiguities. Discovery alone does not authorize setup, mutation, provider use, commits, or publication.
4. The workflow requests approval at the boundary named by the owning contract. Approval is invalidated when the displayed target or exact diff becomes stale.
5. The host agent performs only the approved effect, then re-observes the relevant authority rather than assuming success from command acceptance.
6. Verification records the claim that was actually proven. The owning workflow either advances, hands off a bounded result, or stops with a concrete blocker.

## Host-Native Dispatch, Gating, and Hooks

- **Shared skills & gating:** All 33 `SKILL.md` bodies stay under `24,000` decimal bytes via `skills/<name>/references/`, applying 3-class `disable-model-invocation: true` gating on 27 explicit workflows and `160–240`-char descriptions on 6 Class 3 utilities.
- **Host delegation:** AGY uses Invoke-First native delegation with selective `swarm` via [`rules/aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md) (`research` static roles, narrowed `define_subagent` shell verifiers/`SO`/`release-qa`, sole-Writer `self`, and selective `swarm`; [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md)); Claude Code uses four [`hosts/claude/agents/`](../../plugins/aquarium/hosts/claude/agents/) profiles (retaining formal v1 `bind_claude_delivery.py` on `general-purpose`); Codex preserves native orchestration; ZCode routes via shared skills and built-in `Agent` (`$use-herdr-zcode` scoped strictly to Herdr Squad `Support Operators`).
- **Isolated hooks:** `task_commit_gate.py` runs under root `hooks.json` (AGY) or `hosts/{claude,codex,zcode}/hooks.json`, translating `toolCall` vs `tool_input` payloads without a shared `hooks/hooks.json`.

## Procedure-Backed Lifecycles

Aquarium admits an exact v3 Base, Execution Group v1 and v3 binding for the
selected entrypoint, route and Store 16 worktree. The immutable Base owns the
Anchor, approvals, approved application, commit gates and terminal proof.
The Coordinator with the current cursor activates the qualified Group, checks
independent results and returns its terminal items to the Base. An authorized
replan returns to the Anchor and retains predecessor work and review authority.
Verify Writer/descendant settlement before replan or goal revision and current
authority before rework. See the
[regression and receipt contract](../../plugins/aquarium/references/adaptive-execution.md#design-regression)
for exact recovery. Release handler remains `procedure: null`.

Podway activation is repository-local runtime state. A Procedure file in this plugin proves only the source that Aquarium can install; it does not prove installation, activation, session state, or downstream execution in another repository.

## Leaf Handoffs

The task lifecycle separates planning, implementation, verification, refinement, documentation, review, closeout, and commit work. Each leaf receives a bounded task and returns a result suitable for its parent. A successful leaf result is not permission to skip later acceptance or Git checks.

The epic lifecycle coordinates multiple task lifecycles and a cold validation pass. Cross-repository dependencies remain owned by their repositories and require the exact downstream commit plus independent revalidation before Aquarium can treat them as satisfied.

## Failure and Recovery

Workflows prefer re-observation over replay. Unknown or interrupted external execution is quarantined until its actual state can be resolved. A retry never widens authority, and successful earlier effects are not rolled back automatically unless the owning contract explicitly provides a safe recovery action.

## Release orchestration target

The [release target contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
defines a non-Podway release invocation with `procedure: null`, leaving unrelated
development sessions intact. [Preparation/QA handoffs](../../plugins/aquarium/skills/release-handler/references/release-preparation.md)
implement bounded Executor delivery and independent plan/QA readiness. The same
Coordinator directly calls QA's fresh scenario agents and delegates bounded
remediation to one correction Executor, retaining original reports and the actual
confirmation stop. Prepared-manifest readiness precedes claim creation; claim
readback binds dispatch to the assessed manifest. Retarget-only heading edits
keep their existing branch before mandatory role dispatch.

The Coordinator retains actual approvals, commit handoffs and publication actions.
Post-QA Executors deliver authorized metadata, gates, corrections and original
observations. Independent publication readiness follows repository gate/commit
order and actual post-hook tested-byte/parent binding before the first mutation;
completion assesses original readback and note highlights separately from
validation. Failed commit-first candidates remain preserved pending authorized
disposition. Evaluator reports remain in the handler's evidence. Existing QA
records and Git/hosting objects support recovery without a resume manifest or new commit-leaf schema. A resumed
publication requires applicable independent readiness before its first remaining
mutation; all modifying work is settled before Executor replacement. Haepari's
native request/spec/Job and recipe cleanup remain under their existing owners.
TASK-175/176 retain scenarios and installed Codex evidence; source definitions
prove neither those outcomes nor actual user acceptance.

## Ordinary native orchestration

The [ordinary v3 contract](../../plugins/aquarium/references/ordinary-agent-orchestration.md)
owns the current source roles, assignments, handoffs and recovery boundaries.
The current Coordinator's harness runs native Executors and an independent report-only
Evaluator. Executors deliver coherent implementation or documentation with refinement
and required checks; the Evaluator assesses due criteria from original artifacts.
The Coordinator records workflow evidence and makes permitted Decisions. Operational
bookkeeping and unchanged final-report assembly create no extra Evaluator cycle.

Ordinary Podway Actions retain structural progression and current fences without
native receipts. Available public handles and actual results support recovery;
private executor history, internal model telemetry and configuration digests are
not startup prerequisites. Reconcile unknown work before replay and settle a
mutating Executor before replacement. A fresh independent Evaluator can restore
original criteria, current artifacts, prior gaps and remaining authority.

Selected technical reviews, required checks, scope, correction grants, actual
user acceptance and commit boundaries retain their own contracts. Every due
criterion must have sufficient evidence; future work remains distinct from
current obligations. A complete existing final assessment is reusable only with
verified applicability to current candidate, original criteria and checks.

The [formal v1 contract](../../plugins/aquarium/references/formal-agent-orchestration-v1.md)
and native mappings preserve genuine delegation receipts, original digest domains
and admitted historical snapshots. Never reinterpret a formal session as ordinary.
Source updates require authorized managed rollout and compatible successors;
customized bytes and existing sessions are preserved. Local structural fixtures
prove neither actual native functionality nor installed upgrades. Record those
observed results separately. In this repository, installation-dependent checks
run only in the dedicated UTM VM.

## Project setup phases

The short [setup entrypoint](../../plugins/aquarium/skills/setup/SKILL.md) delegates
development, documentation and testing setup in order. It establishes root,
instructions and Git state first, then discovers each area at phase entry. A
handoff carries bounded authority, candidate, approval and prerequisite facts;
intervening changes invalidate only the affected facts and proposal snapshots.
Children keep their existing execution contracts. Planning-only or partially
configured projects receive separate outcomes and exact continuations, rather
than a synthetic ready result. No executable umbrella engine or state store is
introduced.

## Tool-adoption Podway v3 composition

[`$aquarium:tool-adoption`](../../plugins/aquarium/skills/tool-adoption/SKILL.md)
adopts newly released versions of Aquarium's 9 closed `irootkernel/*` ecosystem
tools inside `irootkernel/aquarium` by composing existing Podway `v3` Procedures
and `CO/EE/TE/TO/SO` role machinery without adding a duplicated Procedure family
or changing `adaptive_*.py` runtime ownership checks. Stage 0 runs a fail-closed
canonical Aquarium source-repository guard (zero writes on any other repository,
compensating for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`).
Stage 1 runs read-only upstream intake and `audit_tool_adoption.py --mode baseline`,
then enters `new-feature` (`aquarium-design-v3` + `aquarium-design-default-v3`,
omitting `target.design.caller` so `adaptive_squad.py:design_return` stays untouched)
to register one adoption Epic or single `EPIC-000` Task plus a mandatory temporary
Work Dossier, commit registration (`Aquarium-Workflow: aquarium:new-feature`),
and settle Stage 1 (`completed` + `handed_off` Design finalization when Podway is
active, or accepted content plus the verified registration commit under
`--podway-opt-out`). After Stage 1 settlement and a separate explicit Delivery
plan and execution-envelope approval (disclosing Podway prior-session auto-archive),
Stage 2 starts in the same conversation via direct-read handoff to `epic-handler`
(default: `epic-handler-goal-v3` + `epic-handler-validation-v3`), `epic-squad`
(explicit opt-in), or `task-handler` (single `EPIC-000` Task: `aquarium-task-v3`),
preserving each handler's native `Aquarium-Workflow:` attribution and leaving all
21 shipped YAML and 8 JSON Podway `v3` assets unchanged.
