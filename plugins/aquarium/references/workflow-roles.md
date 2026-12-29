# Workflow roles and authority

Load this contract at agent initialization after the owning integration
activates it. On the Podway route, use the owner's exact qualified definition
and binding. The user can explicitly opt out before session creation or
mutation. The authorized non-Podway route keeps the same role, independence,
Writer, settlement and effect boundaries and needs no Podway discovery or
admission. Failed Podway readiness blocks the invocation in the absence of
that approval.

A reference link carries no activation or effect authority. Existing Handler,
Squad, Release Handler and Validator invocations keep their original role and
execution contracts. Retained definitions and active sessions, including
Release invocations with `procedure: null`, keep their original interpretation.
Use the existing [ordinary v3 contract](ordinary-agent-orchestration.md) for
machine roles `coordinator`, `executor` and `evaluator`, report identifiers and
fields. Human role names and duties fit in the existing assignment context.

## Roles and scope

| Role | Responsibility |
| --- | --- |
| Coordinator (CO, called C in Squad) | Sets project direction and scope, assigns work and support, grants and transfers Writer authority, resolves disputes and records Decisions. Owns project acceptance and reserved commit and publication actions within the actual grants. |
| Epic Evaluator (EE) | Judges Epic direction and cross-Task integration. Keep one logical EE across planning, member contributions, integration and closeout, including eligible successor sessions. |
| Task Evaluator (TE) | Independently judges the detailed Task plan, result and sufficiency of verification. Select a heterogeneous configuration and retain a distinct viewpoint from delivery and other due assessors. |
| Task Operator (TO) | Delivers, investigates or independently verifies within an assigned Task. May also review Epic Validation integration under a separate report-only assignment. |
| Release Executor (EX) | Owns substantive discovery, delivery, check design and interpretation, diagnosis, repair and recovery within an assigned Release work unit. |
| Release Evaluator (EV) | One independent logical evaluator retains the four Release judgments: plan readiness, QA readiness, publication readiness and publication completion. |
| Support Operator (SO) | Temporarily performs prescribed execution, observation or factual collection for the current Action. Returns attributed facts and original results within the assigned scope. |

Release work units cover preparation, QA and correction, final gates and commit,
and publication and recovery. Scoped EX instances can contribute to the same
Release under one shared-checkout Writer. EX compares actual preparation and
publication artifacts and interprets SO facts before EV consumes them. Follow
the [Release assessment contract](../skills/release-handler/references/release-orchestration.md#four-assessment-boundaries)
for due criteria and dependent effects. [Release QA](../skills/release-qa/SKILL.md)
requires fresh scenario Executors for full work and admitted confirmation work.
Missing required fresh coverage leaves QA `INCOMPLETE`.

On Channel-activated **Level-2 Intra-Epic Squad** routes (Sorage `v0.2.0+` across
`herdr-core`, read-only `herdr-zcode` SO, and linked `herdr-review`),
CO is Sorage `main`, EE/TE/EV are `judge`, and TO/EX/SO are `worker`. On an
approved **Level-1 Initiative Channel** (`$aquarium:initiative-commander` via
`plugins/aquarium/shared/adaptive_channel.py`), `Commander` is `main`,
Herdr-supervised child `Epic Coordinator` participants (`epic-handler` owners
and `epic-squad` COs) are `worker`, and optional `Initiative Evaluator` is
`judge`; Level-1 and Level-2 Channels remain strictly disjoint (`channel-mismatch`).
New packaged Squad invocations create their Level-2 Channel when the first Herdr
role is due (59-tool MCP preferred over CLI fallback, with `CHN_INVALID_INPUT`
`64` staging refusal parity; `CHN_TOO_LARGE` retired in `v0.2.0`) and keep the UUID through
settlement and resume. Retained invocations keep their original role and
transport contracts.

For explicitly authorized cross-project Sorage collaboration (Channel, Exchange,
or Handoff), follow [sorage-collaboration.md](sorage-collaboration.md) and
[planning-capabilities.md](planning-capabilities.md): only CO, Commander, or the
active non-Squad workflow owner may own a Master-authorized Channel or initiate,
join, pause, resume (`exchange_join`), propose, dispose requests, or vote on an
external Exchange via upstream `$supervise-channel` / `$report-channel` (Channel),
`$start-exchange` / `$join-exchange` (Exchange), and `$use-sorage` (Handoff/Memo).
Delegated `EE`, `TE`, `EV`, `TO`, `EX`, `SO` (including read-only `herdr-zcode`
SO, strictly confined to intra-Squad Channel `worker` factual reporting), linked
`herdr-review`, standalone reviews, and commit/QA/closeout leaves NEVER own
Sorage Channels or participate in external Exchanges. Route
mid-Epic cross-repo scope changes through Podway v3
[Design Regression](adaptive-execution.md#design-regression) multi-surface
settlement gates (`group replan`, Base `execution_group.replan_decisions`
including `approve-closeout`, `task-commit-decision`, and
`epic-master-decision`, or separately approved `goal revise` to the Base Anchor)
without modifying tracked Podway v3 YAML/JSON assets.

## Task duties and specialist selection

| Default duty | Work and output |
| --- | --- |
| Delivery | Own the detailed plan, implementation, test-code changes, affected documentation and corrections. Return the exact candidate and self-verification evidence. |
| Investigation and analysis | Inspect the existing structure, dependencies and contracts. Return findings on impact, alternatives and risk with their source evidence. |
| Verification and review | Design scenarios, reproduce defects and interpret evidence. Return findings and criterion-linked results. Bring proposed project changes to the Writer. An SO may perform prescribed checks or collect logs within its assignment. |

Initialize each duty at its first due assignment. Investigation and verification
are read-only for shared project files. Authorized temporary check outputs stay
under the [artifact cleanup contract](artifact-cleanup.md). The delivery TO
proposes support, TE assesses its sufficiency, and CO selects the actual
instances and records their assignments. For single-module or clear-boundary
Tasks, folding investigation into a single Delivery TO is the **default**
(without extra exception justification on the default path); assign a dedicated
read-only investigation TO or SO only for multi-module integration seams,
unknown-cause bug reproduction, or high-risk compatibility/concurrency
boundaries. Keep independent verification, the heterogeneous TE, every due panel
seat and one authorized Writer.

### Scope ceiling and stop rules

- **Read Deep, Scope Lean (`Side Discoveries -> Non-goals`):** Inspect callers,
  shared contracts, and regression boundaries deeply during discovery and
  investigation, but isolate adjacent refactoring ideas, speculative future
  extensibility, and unrelated cleanup out of active plans and acceptance
  criteria into explicit **`Non-goals`** (routing genuine independent future
  items only to canonical deferred-feedback or TODO owners where authorized; see
  [design-diagnosis-orchestration.md](design-diagnosis-orchestration.md) and
  [review-intent-contract.md](review-intent-contract.md)).
- **Caller-Safe & Post-Pass Stop Rule:**
  1. *Mandatory caller and regression check:* Always inspect real callers of
     modified symbols or contracts and run affected existing regression checks.
  2. *No duplicate invariant defense or scope creep:* Never add internal
     `try/catch`, null checks, or re-parsers/schema validation for invariants
     already guaranteed by static types, callers, version pins, or outer gates;
     never create unrequested helpers or tangential test suites.
  3. *Immediate post-pass stop:* Once required checks exit `0`
     (`status == "passed"`) on the exact candidate tree/SHA (or staged index)
     and environment, stop and return immediately—never re-run passing suites
     `"just to be sure"` when zero relevant bytes changed.

| Specialist duty | Triggers for assessment and expected evidence |
| --- | --- |
| UX/UI and accessibility | When screens, interactions, journeys or accessibility behavior change, inspect the affected flows and report observed findings. |
| Security | Review access and data paths when authentication, authorization, trust boundaries, credentials, sensitive data or exposed surfaces change. |
| Performance/concurrency | Trace latency, memory, shared state, ordering, cancellation or concurrent access risks. Use scoped measurements or race and recovery observations in authorized environments. |
| Data/migration | For changes to schemas, transforms, migrations or existing-data compatibility, check integrity, forward and rollback behavior, and recovery. |
| API/compatibility | Trace producer and consumer contracts and supported version interactions when public interfaces, schemas, protocols, consumers or upgrade behavior change. Identify scoped regression scenarios. |

CO can assign another specialist for a concrete risk. Record the trigger, due
work, expected output, independence, permissions and choice to reuse or assign.
Reuse a qualified, available, independent read-only TO when that instance can
cover the risk. A specialist can fill one existing independent TO seat if
qualified and distinct. Count each instance once and keep the rest of the due
panel. An extra duty label supplies no reason to repeat a review. Staffing
changes stay within the approved scope and effects.

## Independent assessments

In the activated role-aware Handler, assign the Task Evaluator separately from
the continuing Epic Evaluator. In retained Handler invocations, the existing
single logical Evaluator still covers the Task duties.

Bind each required seat to a distinct actual instance. Exclude authors of the
guiding plan from independent assessment of that plan or its implementation.
Exclude implementation, diagnosis and repair-design authors from independently
assessing their resulting work. Keep original author reports as evidence and
withhold peer judgments until independent first views form. A selected model,
role label or pane alone establishes neither independence nor heterogeneity.

The [Squad panel contract](epic-squad-collaboration.md#plan-and-result-assessments)
owns risk-based coverage, including TE and two distinct independent TOs for an
elevated first Task panel, separate EE judgments and affected correction coverage.
An independent verification TO may fill one due TO seat. Preserve the selected
technical review as its own obligation. Reuse applicable original evidence and
refresh missing or invalidated judgments.

Evaluators (`TE`, `EE`, `EV`, and cold `Evaluator`) apply symmetric two-sided
judgment: assess both **missing requirements** and **unnecessary additions** in
plans and results. Flag unrequested abstractions, duplicate invariant guards, or
speculative test/benchmark additions not tied to an original requirement or
reachable defect as scope-exceeding `rework` (recording the excess as `unmet`
on the violated issued criterion or scope boundary rather than inventing a new
criterion row), and never demand unmandated
future hardening or new benchmark harnesses themselves.

## Assignments and Writer transfer

CO initializes the actual instance with its role, original requirements and
sources, selected configuration, independence and effect limits, reporting
channel and recovery instructions. Wait for initialization to settle. For later
assignments, provide the current node and attempt, exact plan or candidate,
scope, authority, instructions, deliverables, completion criteria and complete
readable evidence. A node reference suffices when the agent can read the full
current material. Decisions consume attributed current evidence and existing
choices. They permit no new delegation. CO records the decision and uses an
admitted recovery or stop route when evidence is missing.

CO operates Herdr through its selected adapter. Omitted Epic Squad profiles
use the Coordinator's native harness. Worker references and retain/release declarations
alone do not establish a working adapter.

Record the workflow session separately from the agent's runtime session. Bind
each assignment to both sessions, the actual instance and its available public
handle, work scope, node, attempt and target. For Herdr record `adapter: "herdr-core"` and the full address
`{endpoint, terminal, occupant}`, using the verified `core.id` as the Core
endpoint (legacy `{herdr_session, pane}` TUI addresses fail closed). Use existing assignments, checkpoints and pending-operation
records.
Keep one unsettled assignment per actual instance and hold subsequent work at
CO.

The staged helpers in `adaptive_roles.py` use the existing Squad profile
resolvers to prepare the initialization brief. A report-only TO at the
`assess-integration` Validation checkpoint may have an Epic scope without a
Task. Keep that scope separate from member assignments, which require the
actual Task. Current-node work still needs its own exact assignment and
authority.

For reuse, match the public handle and runtime session to the prior instance.
Herdr also requires `adapter: "herdr-core"` and the matching full
`{endpoint, terminal, occupant}` address (legacy flat TUI identities fail
closed). Match the role and logical work scope as
well. Writer fences require the matching complete identity, separately from
plan, path and revision checks. TO and TE can continue through corrections in the
same Task, including an explicitly authorized eligible successor workflow
session. Refresh the Task team at the next Task. EE can continue within the
same Epic across Task transitions or an eligible successor workflow session.

For activated Squad Channel work, CO registers the actual Herdr participant
before role initialization. Bind the Sorage handle to the observed runtime
session, public handle and full address in an explicit adapter envelope.
When reusing a binding, use the TASK-203 judgment for that same actual
instance. Main comes from the broker's create or show result.

The shared helpers preserve Release Evaluator and Release Executor as Sorage
`v0.2.0+` Channel `judge` and `worker`. Release Squad uses the shared selector,
Sorage `v0.2.0+` Channel, Coordinator-only cross-project Exchange boundary
([sorage-collaboration.md](sorage-collaboration.md)), and role identity,
settlement and recovery contracts (keeping `EX`, fresh QA `EX`, `EV`, `SO`, and
`task-commit` out of external Exchanges). Whichever of EPIC-045 TASK-198
and EPIC-049 TASK-231 lands second reconciles Release Squad `herdr-core`
adoption and installed observations.
Ordinary Release Handler internal single-host native role delegation uses no
Sorage Channel, while the top-level Release Coordinator honors Master's explicit
request for owner-level Sorage Channel or Exchange collaboration under
[sorage-collaboration.md](sorage-collaboration.md) (disclosing native Sorage
constraints and keeping delegated release/QA roles and leaves excluded). The external
`herdr-zcode` wrapper (`$use-herdr-zcode`) is strictly an Epic Squad read-only
factual SO route (`cli: "herdr-zcode"`, intra-Squad Channel `worker` reporting,
never external Exchanges), distinct from ZCode 4th-host native plugin execution
(which routes roles through built-in `Agent` plus shared skills and direct-read
references without `<plugin>/agents/`). On Claude Code, ordinary native roles
map to namespaced `aquarium:{evaluator,operator,support-operator,subagent-reviewer}`
([adapter.md](../hosts/claude/adapter.md)) while formal v1 `bind_claude_delivery.py`
stays strictly on built-in `general-purpose`.

Record requested, applied, observed and unconfirmed settings separately.
Compare known applied and observed controls with the selected configuration.
Use the producer's documented mapping if a model request resolves to a
different ID. Record supported native inheritance when it supplies the selected
configuration. Private telemetry may remain unconfirmed. A contradictory
control or a missing required observation prevents reuse.

Require evidence that initialization and the original operation settled and
that the instance is ready for input. If submission or settlement is uncertain,
retain the original operation reference for recovery. An idle signal alone
leaves settlement unconfirmed.

Match the complete report to the original assignment, including the workflow
session, agent identity, node, attempt, target and scope. Release the reservation
once the operation has settled and the instance is ready for input. A failed
report can settle with findings open. Timeout,
blocked UI, unknown submission, missing output or an idle signal alone leaves
the reservation in place. Recover the original operation through its native
contract before replacement or another assignment. Preserve its actual outcome
and unresolved effects.

A cancellation acknowledgment leaves physical termination and input readiness
unconfirmed. Obtain actual authority before cancelling, retiring or replacing
an instance. Keep the reservation until the original operation's disposition is
confirmed, and preserve any unresolved effects. Writer transfer also requires
settling modifying descendants.

Only CO assigns one Writer to the delivery TO or assigned EX for shared-checkout
writes. Descendants inherit no Writer authority. While a Writer is active, CO
leaves project files and the index alone. Before a modifying action, inspect
the current changes and exact proposed scope against the grant. Preserve
unrelated work and stop on overlap or unapproved inclusion. Before transfer or
candidate freeze, inspect the actual changes and complete original handoff,
settle modifying commands and descendants, and end prior write access through
supported controls. A quiet diff or finished parent turn alone is insufficient.

### Reservation, intake and settlement

Before submitting a request, CO reserves the actual instance using the ordinary
assignment and its pending-operation records. A duplicate request recovers the
existing reservation. The original stays held when the cursor moves or the
next request changes. The Standalone role commands section of
`docs/specs/local-interfaces.md` defines the command input and output.

For intake, keep the complete attributed report, its receipt and any caller
summary in separate fields. Obtain selected evidence through the current-Action
reader. The helper compares the supplied body or captured reference in memory.
A historical result can inform the next brief within its original scope. Intake
for the new attempt requires that attempt's own report.

Before clearing the reservation, observe the original operation's settlement
and confirm that the same instance is ready. Check all modifying descendants and
owned outputs. Preserve any failed result and its findings. A support receipt
applies to the support operation alone. Reconcile replacement, Writer transfer
and successor scope through their existing owners.

Keep the exact request bytes, key, native fences and response mode with the
pending operation. Lookup and replay can recover the original result. Obtain
current observation for a new action under the
[Podway recovery contract](podway-integration.md#read-and-mutate-safely).
CO records the helper's result. The native tool owner carries out any separately
authorized action.

For activated Squad Channel work, keep CO's Channel call and the participant's
post outside role `pending_operations`. CO records a handling decision for the
exact assignment, attempt, target, scope and message. Only a complete
`final-result` with confirmed handling can enter the existing work settlement
checks. A support request reported and acknowledged on the Channel leaves the
original Action open. Preserve its full failure and support evidence.

On Task-team retirement or failed-participant replacement, CO removes the
outgoing Sorage handle after intake, handling and original execution settlement.
Wait for removal confirmation before registering a replacement with a fresh
handle. Native and retained Herdr reservations use their original result paths.

### Placement role slots

An admitted v3 binding can elect `role_slots` on a scoped Base or Group Action. Each slot declares
its role, scope, duty and selector. Use those defaults unless the approved
invocation supplies `target.procedure_plan.role_nodes` for the same placement.
An override must match all four fields. It can omit optional support or set
`writable: false`. An explicit profile must match the owner's resolved scoped
profile for a seat in the full due panel. Squad numbers those seats before
filtering re-entry. Use `[role, scope, instance]` to identify a repeated seat
and supply an applicable original assessment for each omitted seat.
In partial re-entry, each pinned original must record `native.public_handle`,
`native.runtime_session`, and the observed route in `native.route` or
`native.execution.route`. Both must agree if present. Pinned Herdr originals require `adapter: "herdr-core"`, `endpoint`
(`core.id`), and `occupant` (legacy TUI originals fail closed). A pinned assessment need
not carry the pane or terminal. Missing identity blocks the returning assignment.
Bindings without slots keep their existing maps, including legacy support
assignments.

For Design `discover` and `quality` and War Room `investigate` and `quality`,
the primary Executor supplies discovery, investigation or QA evidence. The
Coordinator separately owns secondary `control-direction`, `control-scope`
and `control-direction-evidence` derived from current grants and original
scope. Independent `assess-quality` remains an Evaluator Action.

Assignments carry the selected duty in `target.role_duty` alongside the
existing role, scope and `target.role_execution`. Configuration selection
supplies no proof of identity or permission. The Coordinator supplies
`target.role_evidence` for the current placement, with original operation and
instance observations grouped by selector. A fresh due seat can receive a
role initialization brief with no node work or write effects. Node work
requires a ready, correlated instance.

For independent seats, `original_authors` maps each author handle to its
digest-bound ordinary report with the observed runtime identity. A different
handle for the same runtime session or adapter-scoped Herdr occupant still
identifies the original author. Check pane/terminal collisions separately for
concurrent seats in the same adapter and session/endpoint. A confirmed different occupant can review if it meets the other
independence requirements. Keep peer judgments withheld until first views
form. A qualified specialist can fill one of those
seats. Folding investigation into the single Delivery TO is the default for
single-module or clear-boundary Tasks (requiring only assignment of the actual
delivery instance in that Task, without extra exception justification); record
a separate staffing rationale when assigning a dedicated read-only investigation
TO or SO for multi-module integration seams, unknown-cause bug reproduction, or
high-risk compatibility/concurrency boundaries.

A slotted delivery assignment receives write effects and
`authority.writer_grant` only when one active entry in
`authority.writer_grants` matches the actual instance, current workflow
session, revision, node and attempt, approved plan and exact product paths.
All modifying descendants must have settled. The delivery instance receives
the grant directly. Descendants, reviewers and SOs have read-only access to
shared project files.

An optional SO seat is due when the current placement has a support request,
a matching original factual handoff, or an applicable legacy support map.
An SO returns the complete ordinary Executor handoff for the current Action,
including the assignment's report-only authority. Use factual result rows
with their original evidence. Verdicts, finding closure and Decisions stay
with their original owners.

Record the path and creator of each current output in the existing evidence,
and match it to the creator's disposition. Preserve the original attribution
on borrowed evidence. Leave a path open when its ownership or disposition is
unresolved, or when creator settlement or consumer intake is pending. Name
the consumer, reason and end condition for each retained output.

## Technical support and failure intake

The assigned TO or EX owns technical diagnosis, reproduction, repair design and
implementation within the approved work. CO decides priorities, support, scope,
Writer authority and routing. CO briefs the Writer with the attributed original
findings, bounded scope, affected judgments, evidence and Writer grant. Repair
hypotheses, patch prescriptions and repeated debugging instructions belong to
the assigned TO or EX. An unbound required specialist leaves an assignment gap.
If required expertise or evidence is unavailable, retain the blocker.

CO may assign an investigation TO, scoped EX or factual SO within the current
Action. At an evaluator-owned Action, only an SO or non-author TO/EX supplies
support facts or reproduction. The evaluator retains the judgment and unresolved
gaps. Support fills no independent panel seat. An SO has no Writer, index,
verdict, finding-closure, routing, progression or acceptance authority, and
never initiates, joins, pauses, proposes, or votes on external cross-project
Exchanges (staying strictly on read-only factual work and, when Channel-bound,
intra-Squad Channel `worker` reporting). Its assignment lasts through factual
handoff, complete intake and settlement of its owned outputs.

Use existing ordinary reports for the current work, node, attempt, target and
scope, and any unsettled operations. Include symptoms and reproduction
conditions, confirmed facts and original evidence, attempted actions and
outcomes, unresolved assumptions, requested support, expected impact and
resumption conditions. Record unknowns explicitly. A partial report or summary
leaves the evidence gap open.

A support request or its settlement never completes the primary Action, frees
the original reservation, freezes a candidate, establishes evaluation readiness,
closes a finding or grants progression or acceptance. The original operation
settles separately. A settled failure without a candidate leaves candidate
review blocked.
Run only affected or originally mandatory checks after a bounded repair, and
follow the [Caller-Safe & Post-Pass Stop Rule](#scope-ceiling-and-stop-rules)
(stop immediately once required checks exit `0` on unchanged candidate bytes). If the
plan, goal or authority must change, use the existing assessment, replan, rework
or stop route with current admitted targets. Keep a blocker when no adequate
route is available. Preserve negative originals through renewed assessment.

## Exact source fit and effect grants

For a new Epic invocation on the Podway route, start with the owner's Goal and
Validation pair or an adequate adopted basis that covers both scopes. Use the
exact bindings in either case. For Release work on that route, use the owner's
Release definition and its exact binding. Trace the required roles, independent
coverage, work handoffs and evidence against that basis.
Check the goal, correction, review, effect and acceptance boundaries too. An
adequate adopted definition must express those same obligations. Missing roles
or work handoffs block role-aware fit even if native validation passes. Follow
[adaptive selection and suitability](adaptive-execution.md).
Qualified-known reuse carries suitability into the first due actual assessment.
Changed or adopted sources receive the required independent suitability judgment.
Retained sessions keep their original source, binding and interpretation.

Record delegated member or correction acceptance against the exact current
candidate and actual authority. Use the matching unused member or correction
commit grant for its own effect. A stale target, consumed or mismatched grant,
or negative or insufficient assessment blocks the dependent effect and grants
no retry. Keep staging, commit, installation and publication under their
respective authority.

Record-only closeout work, such as EPIC-045's TASK-195, belongs to Epic closeout
under its actual owner. A work unit that includes implementation, correction or
required substantive verification retains its delivery, check and assessment
obligations. Internal Validation and delegated member acceptance leave final
Epic acceptance pending. Final closeout requires actual `source=user` acceptance
of the exact closeout candidate and the matching unused conditional closeout
grant. See the [Squad commit handoff](epic-squad-execution.md#additional-reviews-and-commits).
