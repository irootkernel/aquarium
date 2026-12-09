# Supervised agent orchestration

## Ordinary native workflow contract

Task, Epic, Validation, Design and War-room workflows use a Coordinator, native
Executors and an independent report-only Evaluator at meaningful phase boundaries.
The
[ordinary v3 contract](../../plugins/aquarium/references/ordinary-agent-orchestration.md) defines
their interfaces:
`aquarium.assignment/v3`, `aquarium.executor-handoff/v3`,
`aquarium.evaluator-assessment/v3` and `aquarium.orchestration-checkpoint/v3`.
That owner defines roles, grouped assessments, minimal relevant evidence,
recovery and the producer/consumer map. The aligned handlers, role instructions,
helpers and all five bundled Procedures use the ordinary contract. Source and
structural results do not establish installed functionality; actual startup,
rework and recovery remain separate verification.

The [release orchestration contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
owns four release boundaries. [Preparation and QA handoffs](../../plugins/aquarium/skills/release-handler/references/release-preparation.md)
implement substantive bounded Executor discovery, note proposals, authorized edits
and checks, independent plan readiness before settlement/pre-QA effects, and QA
readiness for the exact clean committed candidate. The same Coordinator calls QA,
directly assigns fresh scenario Executors, preserves original briefs/verdicts and
delegates bounded remediation to one correction Executor. Confirmation readiness
binds the prepared manifest before claim creation; claim readback must match the
assessed path and native canonical digest before dispatch. Standalone QA remains
unchanged. Retarget-only heading changes bypass these new role requirements.

[Gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md)
and [publication evidence/recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md)
implement bounded post-QA delivery, repository-defined gate order, post-hook
commit binding and independent publication readiness before the first mutation.
Completion reads original Git/hosting evidence and settled highlights separately
from validation. Recovery settles modifying effects and the original Job before
replacement; actual grants and failed commit-first history stops remain. Existing
v3 reports carry original evidence and the accepted Haepari handoff without a new schema,
commit-leaf input or Podway release session. TASK-175/176 retain integrated
scenarios and installed Codex observations. The [roadmap](../roadmap/README.md#epic-031-adopt-coordinator-evaluator-and-executor-roles-in-release-workflows)
owns delivery state. Source integration establishes no installed result.

[EPIC-024](../roadmap/README.md#epic-024-restore-native-agent-workflows-and-add-manual-vm-release-acceptance)
established the preceding ordinary v2 contract. Its original role names and
document identifiers remain in the
[retained v2 contract](../../plugins/aquarium/references/ordinary-agent-orchestration-v2.md).
Current adaptive definitions use v3 bindings/fragments and
`aquarium.adaptive/v3`, with exact Base/Group identities. Historical v1/v2
definitions keep their original identities and fail current admission.
A compatible original release preserves admitted old sessions and reports.

Operational roles resolve across all four supported hosts through the three-tier runtime adapter established in [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md) (amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3): host-neutral [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) (defining Delivery `CO`/`EE`/`TE`/`TO`/`SO`/review and `EPIC-045`-ready Release `EX`/`EV`/`SO` role slots, the five-dimension capability matrix, adapter resolution order, and fail-closed Herdr routing), four per-host profiles ([AGY](../../plugins/aquarium/references/hosts/agy.md), [Claude Code](../../plugins/aquarium/references/hosts/claude.md), [Codex](../../plugins/aquarium/references/hosts/codex.md), and [ZCode](../../plugins/aquarium/references/hosts/zcode.md)), and synchronized host entrypoints ([`rules/aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md) and [`hosts/claude/adapter.md`](../../plugins/aquarium/hosts/claude/adapter.md)).

- **Antigravity (`agy`):** Defaults to Invoke-First `invoke_subagent` (`research` static read-only, narrowed `define_subagent` shell verifiers/`SO`/`release-qa` clusters, sole-Writer `self` on `inherit`, plus opt-in single-Writer `workspace: "share"` patch-harvest settled before `kill`). Master-gated selective `swarm` admits live-catalog role pinning (`swarm{action:"models"}`, never CO-self-selected) in single-host AGY `epic-handler` (recorded as runtime `settings` `applied.model` / `observed.model` provenance while keeping `adaptive_roles.py` and `adaptive_squad.py` unchanged), profile-omitted same-model broad parallel board coordination in `epic-squad` (per-role pinning and cross-model switching forbidden), and `release-qa`. Silent `swarm{action:"model"}` swaps are forbidden everywhere: quota recovery is forbidden in `epic-squad`, requires pre-disclosed approval authority in `release-qa`, and requires explicit Master direction or pre-disclosed approval authority in `epic-handler`. Independent evaluator reports stay isolated under `/tmp`, `narrator` is omitted, and any optional `monitor` is read-only status-only and settled before closeout.
- **Claude Code (`claude`):** Uses four bundled [`hosts/claude/agents/`](../../plugins/aquarium/hosts/claude/agents/) definitions pinned to `model: inherit` with no default `isolation: worktree`: `aquarium:evaluator` and `aquarium:subagent-reviewer` declare `tools: Read, Grep, Glob, Bash` (instruction-level read-only `Bash`), while `aquarium:operator` and `aquarium:support-operator` declare `disallowedTools: Agent` with Writer/shell capability. Formal v1 `bind_claude_delivery.py` stays isolated on built-in `general-purpose`.
- **Codex (`codex`):** Uses ordinary v3 native subagents on sequential shared checkouts, preserving explicitly selected supported model options or harness defaults, while keeping `native-agent-mappings.md` reserved for formal v1.
- **ZCode (`zcode`):** Routes native roles through shared skills and built-in `Agent` (`general-purpose` / `Explore`) without `<plugin>/agents/`, strictly separate from external Herdr `cli: "herdr-zcode"` read-only factual `Support Operators`.

Across all hosts, workflows enforce strict role separation (`CO` owns decisions and commits, delegates technical diagnosis/repair to `TO`/`EX` while keeping `epic-squad`'s bounded local semantic correction allowance, delegates optional factual collection to `SO`, and keeps `TE`/`EE`/`EV` strictly report-only), anti-over-verification, whole-candidate exact-SHA vs. bounded-delta slice check reuse, optional non-authoritative `supervision_hints`, zero hardcoded transient model IDs, and zero speculative Commander hooks ahead of `EPIC-060`. Ordinary work does not require private executor history, effective configuration digests, or prior qualification, and selected technical reviews retain their native providers and obligations. Live four-host delegation—including AGY `workspace: "share"` patch-harvest and Master-authorized `epic-handler` selective `swarm` pinning—remains `runtime unverified` until UTM macOS VM `four-host-qualification` and Master's independent four-host verification.

The managed-Procedure update is breaking and preserves admitted snapshots and
formal delegation requirements. No Podway producer change or Haepari adoption is
required. [Manual VM scenarios](../../tests/vm/README.md) check upgrades and
actual handler startup separately from development functional verification.
The separate guest-side `make test-vm` entrypoint requires actual observations
for the exact candidate; its availability and helper tests do not prove those
outcomes.

## Native Epic Squad collaboration source

The [epic-squad entrypoint](../../plugins/aquarium/skills/epic-squad/SKILL.md),
[native coordination instructions](../../plugins/aquarium/references/epic-squad-native.md)
and [collaboration contract](../../plugins/aquarium/references/epic-squad-collaboration.md)
define the native/Herdr collaboration instruction layer: shared role names,
route readiness and profile defaults, independent Task/Epic plan scopes,
risk-based first assessments, Writer control, scoped correction and evidence
reuse, and Procedure/assignment ownership. These instructions preserve existing
Handler and Validator behavior and machine report identities.

The [Squad execution consumer](../../plugins/aquarium/references/epic-squad-execution.md)
connects the actual owner, qualified Goal/Validation bindings, direct assignment
groups, current evidence, scoped Validation correction commits and exact
commit/design recovery. Explicit `CLI + model` profiles (including same-CLI matching the Coordinator) always route fail-closed through Herdr + Sorage Channel; omitted roles
inherit native host delegation through [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) (with AGY profile-omitted selective `swarm` locked to same-model `configuration: "current-coordinator"` board coordination, forbidding per-role pinning and cross-model switching). Original assignments and route/configuration observations survive
replacement and directed team changes without reinterpreting history under the
current profile pool. Existing native-only reports and bindings need no migration.
These source contracts establish no actual installed functional result.

Member delivery and Task-owned pre-validation remediation carry the same
approved original basis through Task Evaluator, Task Operator and Epic
Evaluator assignments and reports, composition and commit. The basis identifies due work without splitting or replacing original
source clauses. Full original verdicts and future obligations remain available
to later members and whole-Epic assessment; a scoped member result does not
establish Epic completion. Task-owned remediation uses its separate correction
grant; integration and Validation correction groups retain their whole original
assessment scope.

On the [packaged native Handler path](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence),
the admitted Action selects the role and delegates natively through [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md). A native Task Evaluator judges Task scope
independently of the Epic Evaluator. Task Operators own delivery, diagnosis, and repair, and optional Support
Operators handle selected factual work. The Handler exposes no `CLI + model` role-profile interface or Sorage Channel (refusing explicit role profiles and redirecting them to `$aquarium:epic-squad`), keeps its selected technical
review route independent, and on AGY admits Master-authorized selective `swarm` live-catalog pinning (`swarm{action:"models"}`) recorded as Coordinator runtime `settings` provenance (`applied.model` / `observed.model`) without changing `adaptive_roles.py` or `adaptive_squad.py`. Squad panel composition stays with Epic Squad.

Retained and explicitly opted-out Handler execution uses the existing Worker/Executor
and one logical Evaluator, displayed as Task Operator and Epic Evaluator. Ordinary
assignments carry the display role in `work.display_role` and use the `executor`
and `evaluator` machine roles. Retained topology, permissions and report IDs
follow the original contract. Other callers and historical reports retain their
original interpretation.

Current Handler, Squad, Release Handler and Validator entrypoints follow their
existing role and execution contracts. A
[shared workflow role reference](../../plugins/aquarium/references/workflow-roles.md)
is available. [TASK-220](../roadmap/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution)
delivers the packaged Handler path. The
[packaged Squad path](../../plugins/aquarium/references/epic-squad-execution.md)
uses scoped panels, exact composition and invocation Channel delivery for
due Herdr roles. The roadmap tracks Release adoption under [TASK-212/TASK-198](../roadmap/README.md#epic-045-adopt-common-release-procedures-and-release-squad).

## Formal v1 delivery contract

The formal v1 contract applies to retained formal sources, installed handlers
that have not received an authorized update, and their admitted sessions. The remaining sections also preserve
EPIC-021 qualification outcomes, historical records and admitted snapshots,
including their original v1 meanings, source identities and digest domains.
They do not add prerequisites to the ordinary v3 contract.

`TASK-110` defines the shared Orchestrator, Judge, and Workers contract for
`EPIC-021`. `TASK-111` through `TASK-116` implement the candidate native mappings,
handlers, Procedures, and recovery boundaries. `TASK-117` owns bounded combined
workflow qualification, including functional verification delegated by Master
to the coordinating agent for this Epic. Installed skills and
admitted Procedure snapshots retain their released contracts. Candidate source
does not establish distribution or activation.

Native qualification is bound to its original operative role snapshot and
assignment. Changed frozen dependencies require a new Procedure candidate and
fresh applicable native acknowledgement; earlier bounded results cannot qualify
those changed bytes. Exact candidate installation and upgrade in the dedicated
UTM VM remain a separate pre-release gate. Qualification evidence must resolve
current applicability before a required placement runs.

The exact owner is the
[formal v1 orchestration contract](../../plugins/aquarium/references/formal-agent-orchestration-v1.md).
It defines role ownership and logical Judge lifetimes, original-criterion
assessment, applicability, all five Procedure evaluation boundaries, native
acknowledgement responsibilities, recovery, and retained technical-review and
approval constraints. Its versioned document interfaces are
`aquarium.worker-handoff/v1`, `aquarium.judge-assessment/v1`, and
`aquarium.orchestration-checkpoint/v1`; they are assessment documents, not native
wire schemas or evidence that an adapter exists.

The [roadmap](../roadmap/README.md#epic-021-adopt-supervised-agent-orchestration)
owns delivery status, dependencies, and accepted canonical outcomes. Git history
retains the settled execution and acceptance dossier. `TASK-111` qualifies Codex
and Claude native mappings. `TASK-112` through `TASK-116` apply and align the handlers,
Procedures, and compatibility contract; `TASK-117` qualifies the combined
candidate and its task-specific delegated functional outcomes.

## TASK-111 candidate instructions

[Goal Judge](../../plugins/aquarium/skills/goal-evaluator/SKILL.md) supplies report-only
assessment instructions; [Worker guidance](../../plugins/aquarium/references/executor-guidance.md)
supplies bounded assignments and handoffs. The
[native mapping profiles](../../plugins/aquarium/references/native-agent-mappings.md)
identify the Codex and Claude public fields, acknowledgement obligations, and
rejection paths. Bounded native assignments and serialized feedback on both
hosts have exercised Podway acceptance, separate Action completion, and retained
settlement. Current candidate scenarios cover Worker and Judge Actions for Task
planning, Goal work, Validation audit, Design context, and War-room baseline,
followed by the Primary's phase Decisions. Original unmet and unverified global
criteria remain intact. Phase passage does not establish full handler execution
or final Goal achievement. The coordinating agent checked these multi-step
behaviors under Master's task-specific functional-verification delegation.
That result does not supply Master's final Epic acceptance. Required delegation
still needs an applicable qualified integration and admitted Procedure; installed
released snapshots retain their existing behavior.

The mapping profiles also own the caller's
[local assignment helper](../../plugins/aquarium/skills/goal-evaluator/scripts/prepare_assignment.py).
It preserves role, declared dependencies and full selected file evidence as exact
bytes and prepares local digests. It does not dispatch an agent or prove native
acceptance. Executable tests cover this preparation behavior separately from the
combined host/workflow and skill qualification.

The [native delivery mapper](../../plugins/aquarium/skills/goal-evaluator/scripts/map_native_delivery.py)
correlates supplied public Codex thread records, journaled Codex initial spawns
and serialized feedback, or synchronous Claude Agent records and same-agent
SendMessage feedback with exact inputs and complete results. It produces
separate task and result digests and
reconciliation references. The binders establish acknowledged applicable
configuration; the collector and Primary establish authenticity, acceptance,
lifetime accounting, settlement and current Podway context. Supplied records and
isolated tests alone cannot establish those facts.

The [dispatch renderer](../../plugins/aquarium/skills/goal-evaluator/scripts/render_dispatch.py)
preserves role/dependency UTF-8 text as operative instructions and includes the
full node and selected evidence. The
[prepared-delivery binder](../../plugins/aquarium/skills/goal-evaluator/scripts/bind_prepared_delivery.py)
reruns rendering and native correlation to bind the complete role snapshot and
acknowledged fork/model/effort configuration to the native task and full result.
These components leave Primary acceptance, lifetime accounting, settlement,
current Podway context and durable host qualification to the integration.

The [Claude prepared-delivery binder](../../plugins/aquarium/skills/goal-evaluator/scripts/bind_claude_delivery.py)
binds the exact operative role snapshot and echoed prompt to acknowledged
synchronous Agent controls, the native resolved model and complete structured
result. Serialized feedback keeps a separate complete public child result
domain and per-run provenance. Actual isolated Claude delivery and feedback have
exercised acceptance and retained settlement; synthetic checks cover correlation
and rejection separately.

The [Codex record producer](../../plugins/aquarium/skills/goal-evaluator/scripts/read_codex_thread.py)
captures full native thread records through an explicitly selected existing Unix
WebSocket endpoint. It initializes a read client and hydrates history without
creating a Primary or changing configuration. The collector retains its
request/response provenance separately from mapping and acceptance. Both hosts
have recovered identical public histories after actual result-read response
withholding without redispatch. TASK-116 also exercised physical withholding
of a successful Claude SendMessage ACK at the SDK-facing transport boundary,
recovering the same assignment without redispatch. Initial Agent ACK loss,
inner-model ACK loss and Codex dispatch-response loss remain unqualified.
Affected placement activation retains its native recovery requirements.

## TASK-112 Task candidate

TASK-112 delivered Task Procedure version `30` under the [formal v1 contract](../../plugins/aquarium/references/formal-agent-orchestration-v1.md), with Worker candidate Actions, retained Judge reports and Primary semantic Decisions to planning, implementation, refinement, verification, documentation, admitted review evidence and final normal/stopped Task outcomes. Technical route admission, ordinals, provenance, findings, backend checks, Low settlement, correction authority, actual approval and separate commit grants retain their own gates.

The candidate declares complete role snapshot bindings and rejects Worker-only,
missing or stale assessment evidence and uncovered followup authority structurally.
Actual bounded Task-planning scenarios qualify native delivery, original-evidence
assessment, retained Judge feedback, separate completion, and Primary phase
Decisions on both hosts. Source and authoring checks alone do not prove those
outcomes. Installed managed copies retain their released contract; required
integration and recovery capabilities must be qualified for the admitted placement.

## Epic execution candidate

Goal version `33` and [Epic orchestration](../../plugins/aquarium/references/epic-orchestration.md)
declare required Worker and Judge Actions for current work, admitted technical
evidence and final normal/stopped assessment. The handler retains one logical
Judge across members, corrections, successors, internal Validation and closeout;
cold independent validation starts a fresh Judge. Final Epic assessment covers
integration and overall purpose even when every member Task passed. Phase passage requires current applicability and satisfaction of actual due
obligations and parent constraints. Complete original global rows and gaps remain
unchanged for final assessment; final achievement requires zero mandatory gaps. Local effect
authority, provider lineage, delegated exact member/correction acceptance,
separate grants and actual final Master acceptance retain their boundaries.

The final-closeout technical-review substitute binds unchanged successful
Validation and current focused checks. It never applies to member/remediation
Goals or removes the final Judge. Actual bounded Goal-work scenarios qualify
current Worker and Judge delivery and Primary phase passage on both hosts while
preserving original global gaps. They do not establish final Epic achievement or
activate other repositories' placements.

## Validation candidate

Validation version `32` and [Validation
orchestration](../../plugins/aquarium/references/validation-orchestration.md) declare
twelve required Worker/Judge placements for audit, correction, refreshed audit, admitted
technical evidence and final normal/stopped outcomes. Cold validation starts a fresh
Judge that reads original criteria and artifacts directly; internal validation retains
the Epic Judge. Faithful negative audits preserve original gaps and route to their
actual owners. The Primary verifies each exact accepted correction-group commit before
refreshed audit; Workers cannot commit. Final applicability and original criterion assessments
prevent clean member labels or provider counts from hiding an integration or
manual-verification gap.

Stopped evidence reconciliation requires a fresh final Worker and Judge and preserves
the stopped boundary. Cold user acceptance, internal delegation, distinct effect grants
and final overall Master acceptance retain their existing limits. Source and native
structural checks alone do not establish native behavior. Actual bounded audit
scenarios qualify original-evidence assessment, the inapplicable-report route,
and fresh cold-Judge correction while preserving faithful global rework results.
Those phase outcomes do not establish completed validation or overall acceptance.

## Compatibility alignment candidate

TASK-116 aligns all five source versions and complete operative role snapshots.
Nonfinal phase results verify the actual assigned work without requiring later
workflow work to have happened. Original global verdicts and unmet/unverified
rows remain intact; final Goal achievement still requires a current applicable
Judge pass and every mandatory original criterion satisfied. Faithful negative
audit, quality and technical evidence keeps its original correction and evidence
routers and separate effect authority.

Readiness distinguishes the current required graph from retained prior and
customized bytes. A recognized prior source establishes provenance, not current
handler readiness. Old admitted sessions continue only with their supported
released contract. A new compatible successor or managed-file rollout needs its
separate authority; reconcile pending effects and establish writer/descendant
quiescence before replacement. Primary replacement remains unsupported unless
an explicitly authorized native successor path establishes it.

Current Gen2 observations use `podway.output/v4` and
`podway.observation-result/v8` with a scoped cursor. Setup status accepts v7
or scoped status v1. The Coordinator owns settlement, authority, scoped
progression and Base effects, with independent technical judgments from the
Evaluator and original delivery evidence from the Executor. Preserve
historical delegation receipts, approval and native fences at their original
identity.
The following TASK-116 and TASK-117 qualification was performed with Podway v0.2.12 and does not establish v0.2.14 installed functionality. The delivery helpers preserve legacy profiles and full serialized lifetime
records; source and synthetic checks cannot qualify a new native history or
settlement surface. Bounded TASK-116 native fixtures exercised four serialized
Codex assignments and five Claude assignments, including the SDK-facing feedback
ACK recovery described in the native mapping contract. Their known report-only
subtree evidence does not qualify arbitrary active or outliving descendants.
TASK-117 exercises the installed candidate's bounded five-workflow scenarios on
both hosts and records functional verification by the coordinating agent under
Master's task-specific delegation. Initial Agent, inner-model, and Codex
dispatch-ACK loss remain unqualified. Qualification does not widen unsupported
recovery, prove arbitrary outliving descendant settlement, or activate released
snapshots or other repositories.

## Related authority

- [Workflow runtime](../architecture/workflow-runtime.md) distinguishes qualified candidate execution from released snapshots and activation.
- [Unified four-host runtime adapter](../../plugins/aquarium/references/host-runtime-adapter.md) owns the host-neutral role slots, four-host capability matrix, and fail-closed routing contract.
- [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md) records the unified four-host runtime adapter and amends [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3.
- [ADR-0009](../architecture-decision-records/0009-supervised-agent-orchestration.md) records the accepted design and its consequences.
- [Review routing](review-routing.md) remains the shipped owner map for selected technical-review operations.

## Design and diagnosis candidate

Design and War-room version `10` follow [Design and diagnosis orchestration](../../plugins/aquarium/references/design-diagnosis-orchestration.md). Their required Worker/Judge placements cover original context or baseline, discovery or investigation, proposals, challenge where applicable, quality, exact approved document application and final original-criterion assessment. Separate phase checkpoint results preserve original negative workflow rows while faithful negative QA and supported diagnosis outcomes reach their original owners.

The Primary keeps cause/scope Decisions, actual effects, exact user proposal
approval and final acceptance. Changed application proposals or target snapshots
require original quality and actual exact-diff approval again. Approved incomplete
diagnosis never claims a fixed defect. The Ouroboros leaf and non-Git new-project
boundaries remain applicable. Actual bounded context and baseline scenarios
qualify Worker/Judge handoffs and Primary phase Decisions on both hosts; they
supply no product implementation, document application, commit, or publication
authority. Source checks and candidate qualification do not activate other
repositories' placements or establish completed diagnosis workflows.

## Mapped Epic Handler

The [Handler role and evidence contract](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence)
owns current native Handler roles, factual support and original-operation
recovery. The [entry and succession contract](../../plugins/aquarium/references/adaptive-execution.md#packaged-handler-entry-and-succession)
binds approved Goal and Validation sources to their retained sessions. Ordinary
opt-out, retained snapshots and the earlier Goal candidate retain their
original authorities and evidence.
