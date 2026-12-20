# Adaptive workflow execution

Task, Epic Goal and Validation use the shared [adaptive selection, qualification
and recovery contract](adaptive-procedures.md). Design and Diagnosis use the same mapped consumer below. An opted-out workflow
and non-Git new-project perform no Podway discovery. Direct Task phase invocations
retain their leaf contracts.

## Select and admit the actual work

Before approval, use the ordinary assignment's `procedure_plan` and original
sources for read-only fit selection through `prepare_adaptive_procedure.py` in
`plan-only` mode. Prefer an adequate existing definition. Reconcile adopted
repository customizations before selecting an alternative; optional templates
and historical bundles impose no new policy. Disclose execution-definition
preparation and locally ignored retention in the existing execution envelope.
Do not perform product work during that preparation interval.

After approval, `prepare_adaptive_procedure.py` produces exact source, binding
and coverage targets. `qualify_adaptive_procedure.py` requests an ordinary
report-only suitability assignment for a new or changed definition. Dispatch
that assignment through the existing native harness and supply its actual
complete report. A compatible due Task plan Evaluator can cover both scopes in one
call. Unchanged exact definition reuse can carry applicable suitability
evidence. Every due v3 delivery/Validation Anchor still requires its
current independent plan assessment before Group activation. Managed Goal
and packaged Handler Goal require `plan-assessment-check`. Squad Goal
requires both Task and Epic plan checks. For each check, pass `plan_assessments`
with the current `design_attempt`, `input_basis`, `output_digest`, `evaluator`,
`operation`, and `original` JSON artifact pin. Supply the Coordinator's issued
assignment as a separate `assignment` JSON pin and match it to the report's
assignment reference. Both originals must name the Evaluator's
`native.public_handle` and `native.operation` and carry the same `target.design_attempt`,
`target.input_basis`, and `target.check_item`. The report must pass its issued
checkpoint. Reopen both originals for each activation, including after replan.
Supply a nonempty `writers` list of actual actor IDs that excludes the Evaluator.

Use `manage_adaptive_procedure.py inspect` or `retain` with the exact v3
`--source`, `--group`, `--binding`, owning repository, approved roots and
entrypoint. Explicit source inspection accepts applicable qualification and
review route. Retention requires `--qualification` and the exact
`--write-root`. The installed-package graph inspection accepts neither
`--review-route` nor explicit member paths or qualification. It returns
`qualified-graph` with static proof. See
[graph and retention contracts](adaptive-procedures.md#inspect-a-selected-graph).
The selected setup inspector accepts `--podway-group`, `--podway-binding`
and `--podway-qualification` under its own argument contract. Neither
inspection nor retention starts or advances a session.

Current technical reviews select `subagent-review`, not the retired
`independent-review` route. Admission, suitability and current-node recovery
check the actual selected route against any explicit current-route choice,
including mapped fields. A route-neutral qualified operation keeps its existing
contract. Never reinterpret a retained old route as the new route; follow the
[retirement contract](review-routing-contract.md#retire-the-independent-review-name)
while preserving exact bundles, findings and remaining authority.

Retain a complete qualified self-contained bundle before starting. Use the
current paired Podway skill and released native start template for that retained
source and expected native digest. Use the shared Podway contract's verified
first-submission observation or re-observe, resolve the prepared session,
and only then execute its separately authorized fenced `begin`. A matching
definition does not establish matching work identity: reconcile actual roadmap
identity, current goal, plan, approval, pending effects and remaining grants.

## Scoped apply and effect receipts

Use `manage_adaptive_procedure.py apply --operation-input <file>` with the
approved qualification and v3 retained pair. The closed
`aquarium.adaptive-apply-input/v1` object contains exactly `schema`, `command`,
`expected`, `idempotency_key` and `input`. `expected` contains `workspace_uuid`,
`cursor`, `bundle_id` and `operation`. The scoped cursor contains `session`,
`session_revision`, `attempt`, `goal_revision` and `selected_group`.
`cursor` is null only for start of an absent session. The operation pins
`node` (`base/<id>` or `group/<id>`) and `digest`. It is null for start,
preserve-start, begin, terminal disposition and completed-session reactivation.
The [runtime input allowlist](../shared/adaptive_native_runtime.py) (`INPUT_FIELDS`)
owns each operation's required and optional inputs. Reject extra fields and
unknown operations. For `session.start` and `session.start_replace`, optional
`context_refs` accepts up to 16 unique bounded `aq:<tool>:<kind>:<native-id>`
correlation refs (`<= 256` UTF-8 bytes each) forwarded as repeatable
`--context-ref <REF>` flags; per Podway `v0.2.20` (`XREFS`), context refs never
enter direct request identity or `request_digest`. Write-free `context show`
(`podway.session-context-result/v1`) is observer-only and recorded
`context_refs` must never be loaded into model prompts or forwarded to model
providers.

Verify the `v0.2.20+` (within `0.2.x`) Store 18 executable/Store contract (`workspace show`
reports `schema_generation: 18` and `workspace_kind` of `git_worktree` or
explicitly opted-in standalone `directory`, with Store 1–17 refused via
`LEGACY_RUNTIME_STATE_UNSUPPORTED` v4) and declared request and response schemas
before mutation. Validate the actual response after execution. A response
mismatch or uncertain submission requires original-key and UUID outcome lookup,
exact scope and digest comparison, and fresh observation before progression.
For a retained pending request the wrapper performs lookup/readback only.
It rejects `--replay`. A missing result holds as `outcome-unknown` under the
original journal and key. Recover an uncertain preserve-start through the
readback-only `transition-recover` action. Fresh evidence never authorizes
automatically repeating an uncertain effect.

`scoped_effect_owner` verifies and reserves the one-time grant inside the
Store lock. The separately authorized owner applies the exact record, stage
or commit effect. Receipt inspection is read-only with respect to those
effects. Reconcile receipt, original approval, grant, operation, candidate
and verified pre/post state before advancing. Keep pending owner effects and
recover their actual result without repeating a commit or other effect.

## Design Regression

1. A Group-internal `effect: replan` has three guards on independently recorded
   `assessment-verdict`, `assessment-stage` equal to `scored`, and
   `assessment-score` at least 80. Verify `decision_entry` and
   `next_decision_entry` from v8 observation. The first entry is local, the
   second lightweight, and the third or later scored. An admitted early
   structural defect can advance to scored assessment. Ordinals are runtime
   facts. YAML guards read typed items. Before issuing `group replan`, the
   Coordinator proves settlement of the original Writer and all descendants,
   across `native` (including AGY `invoke_subagent` workers and selective
   `swarm` workers, with handoff received, worker/descendants settled, write
   authority ended, and any `workspace: "share"` edits patch-harvested before
   release/`kill` — or rejected/conflicting patches preserved and their
   disposition recorded without forcing unwanted edits into the parent
   checkout), `herdr-tui`, `herdr-core` and
   read-only `herdr-zcode` Support Operators. Record actual settled receipts or
   explicit unused surfaces.
   Incomplete evidence blocks the action. Bind the evidence to feedback,
   working-copy basis and the Aquarium record.
2. The Base's `execution_group.replan_decisions` declares approved change
   routes. Design uses `approve-diff` and `approve-application`, War Room uses
   `approve-diff` and `approve-documentation`, and managed delivery/validation
   uses `approve-closeout`. Guards read preceding Base action evidence.
   Returning to the Anchor preserves the returned Group result in history and
   consumes another activation when a replacement enters.
3. After Group activation, separately approved `goal revise` targets the Base
   Anchor. Reconcile the new goal/scope and all Writer and descendant
   settlement before revision. The native closure cause is `goal_revision`.
4. `goal revise ... --reactivate` returns an eligible completed session to the
   Anchor. Require actual user approval of the new goal and criteria,
   multi-surface settlement and reconciled historical effects. Require fresh
   commit grants disjoint from consumed grants if a new commit effect is due.
   Otherwise require explicit `no_new_commit_effect: true` in the grant.
   Preserve earlier commits and roadmap effects and never revive consumed
   grants. Archived and cancelled sessions cannot reactivate.
5. An out-of-scope Epic or Design change requires Master-approved goal revision
   or escalation to `new-feature` or `refactor`. Retain partial evidence and its
   blocked, stopped or not-achieved disposition. Replan leaves scope and
   remaining authority bounded by the original grant.

Across replacements, repeat due independent Anchor plan checks. Carry
`consumed-review-ordinals` and `remaining-review-authority` in Anchor
`plan_inputs`. Cross-check against `history attempts` and `group list`,
including the three work-unit reviews and one confirmation. Keep current
authority for any later review. A replacement activation carries its
`predecessor` and 1–128 prior-work records using `retain`, `revalidate`,
`modify` or `revert`, within the native 64-activation limit.

For `effect: rework`, the independent Evaluator supplies the technical verdict.
The Coordinator verifies current scope and remaining authority before rework,
records the basis in the Decision reason and Aquarium evidence, and uses native
`block`/`unblock` for actual external dependencies. After Group return the Base
proof Decision admits achievement only with `execution-status: completed` and
the pinned completion evidence. Native completion of a stopped Group leaves
that business outcome unachieved.

## Consume mapped current work

After start and on every recovery boundary, run:

```bash
python3 -I <plugin-root>/tools/aquarium-python/runtime.py run shared/manage_adaptive_procedure.py context \
  --workspace <absolute-root> --root <approved-root> \
  --entrypoint <task-handler|epic-handler|epic-squad|epic-validator|new-feature|new-project|refactor|war-room> \
  --qualification <ordinary-context.json> --session <native-session-id> \
  --podway <supported-executable>
```

`--repository <worktree>` and `--worktree <worktree>` remain supported Git
worktree target selectors (`--workspace` and `--worktree` are mutually
exclusive and must never be combined). For an explicitly opted-in standalone
non-Git directory workspace (`podway.workspace/v4`, `workspace_kind: directory`),
pass `--workspace <absolute-root> --workspace-kind directory` targeting an
existing real non-symlink leaf directory outside any enclosing Git repository
(never `/`); Git-only publication lock safety remains unchanged for Git
worktrees, and `workspace remove` remains strictly owned by `$use-podway`.

Use the [shared Aquarium Python runtime](python-runtime.md) for preparation,
qualification, admission, context and promotion helpers on the native path.
Select opt-out and non-Git branches first: skip the helper when its result is
already established, or invoke the public stdlib entrypoint directly as
`python3 -E -s -B <plugin-root>/shared/prepare_adaptive_procedure.py ...` or
`python3 -E -s -B <plugin-root>/shared/manage_adaptive_procedure.py ...` to obtain its
`podway-inapplicable` result. Those calls require no managed environment.
For native work, prefix each helper with
`python3 -I <plugin-root>/tools/aquarium-python/runtime.py run` and use its
plugin-relative script path. Missing runtime state returns the scoped global
setup continuation; it never selects the project's Python dependencies.
`context` resolves the exact retained v3 pair across approved roots and
returns the current `expected` frame, scoped operation, plan, selected
evidence and `affordances`. It performs no progression, provider dispatch,
item recording or Git effect. Status marks the actual phase, such as
`start-required`, `terminal-predecessor`, `prepared`, `active`,
`group-activate`, `group-return`, `group-replan` or `await-direction`.
Bind the actual session, pair, approval and work evidence to the ordinary
checkpoint. Use the live role mapping for dispatch. Each affordance remains
subject to exact authority and settlement. Use scoped apply for progression
and read full selected evidence before a Decision.

For Tasks, the approved ordinary `procedure_plan.phase_skills` maps placements
to due leaf skills. Load those complete installed skills when their placement is
current. The known canonical contract supplies its original phase owners; a
custom operation follows its qualified approved ownership and actual operation
instructions. A documentation delivery can own documentation and verification
without an unused implementation or refinement step. Code/test changes retain
due refinement and Deslop under original repository requirements. Determine
applicability from the actual work before constructing the candidate; graph
omission cannot waive an obligation. Affected canonical documents or applicable
directory guides make documentation work due under
[directory agent guidance](directory-agent-guidance.md), including required final
prose passes and pre-review maintenance. Apply this through the existing
phase mapping and Goal/Validation responsibilities. Goal and Validation never
inherit the Task phase sequence. Cold Validation uses a fresh independent
Evaluator; internal Validation keeps its logical Epic Evaluator when supported.

Selection and pre-start qualification validate every configured placement in the
selected family's `phase_skills`, `design_phases` or `diagnosis_phases` map,
including later work. `phase_skills` maps each actual placement to a list of
supported family leaf names, such as `quality: ["qa"]`. `design_phases` and
`diagnosis_phases` map each placement to one supported phase-name string.
They use the same leaf and application-boundary checks as
runtime dispatch. Defaults, valid grouped ownership and inert maps for other
families keep their existing behavior. Invalid applicable maps stop before
source authoring or adoption.

### Opted-in current Actions

The return-field examples in this subsection describe original ordinary
releases. Current scoped `context` reports the live operation and
affordances above. Use current v3 role mappings and exact grants.

Use `procedure_plan.due_operations` for a Coordinator Action or a worker
Action with admitted role slots. An empty list opts in without naming extra
operations. Preparation and retained resume validate the whole map. The
context helper resolves the active placement. A Coordinator Action exposes
`active_operation` and `phase_skills` in its `coordinator-owned` result. The
Coordinator owns commit, technical review and Release QA. In a mixed panel,
the assigned evaluator receives the assessment leaf. A document update
requires a delivery slot.

Keep approved original evidence with the Coordinator's ordinary checkpoint.
The native value digest covers the complete typed value. An artifact's SHA-256
covers its file bytes. Match the source attempt and consumer to the current
selection. On a stale page token, re-observe and restart at the first page.
A moved snapshot stops composition. See
[Read and Mutate Safely](podway-integration.md#read-and-mutate-safely).

For a file outside the repository, the checkpoint must authorize the exact
artifact, root, consumer and body or reference mode. The helper walks the path
without following symlinks and checks the approved root's device and inode on
the opened descriptor. The task-private directory and its files must belong to
the effective UID. Files must be regular, single-link and free of group or other
write permission. A captured body uses the file facts recorded at capture.
Native `path` and absolute local `reference` locators use the same read
approval. Reference delivery also requires recipient access to the file.

Keep the original support report and disposition with the Action until its
outputs settle. TO/EX facts require the complete handoff and issued assignment
for the recipient's current target. Unattributed outputs and unsettled
execution or descendants keep the facts open. Match borrowed paths to their
original owner and pinned bytes. Carry an SO report to a later revision
only when its original assignment still applies to that Action and attempt.

Compare copied candidate and assessment states with their current originals.
Conflicts block continuation and live rework eligibility. Affected Epic
availability requires an applicable `affected-epic` assignment with all due
criterion rows. Keep the original verdict and findings. For current manual
rework, check the complete recorded native failure, settled operation and
descendants, approved plan change, and live action and target offer. On
historical re-entry, bind the
retained failure to the original rework result and the separately observed
successor. The new plan needs its due judgments and a separate Writer grant.

## Shared acceptance and capability lookup

`require_exact_acceptance_grant()` checks the exact candidate and the recorded
acceptance source and authority. The selected grant ID must occur once in the
pool. That entry must match the submitted unused grant and cover the actual
workflow owner, Epic, Task and work kind. Final
Epic closeout requires an actual user decision. Squad runs the check inside its
[original composition and commit handoff](epic-squad-execution.md#additional-reviews-and-commits),
which also verifies both plan scopes when due, product review and technical
review continuity.

`handler_acceptance()` takes the approved ordinary Handler assignment, actual
work-unit kind, exact candidate and paths, author handles, and the two selected
assessment assignments with their actual producer handles. Supply
`assessment_basis` from the approved work context. It fixes each due role's
scope, checkpoint and complete original criterion parts for the exact
candidate and work kind. The adapter uses that basis to check the assignments
and the hash-pinned original [Goal Evaluator](../skills/goal-evaluator/SKILL.md)
reports. Supply the verified `change-origin` with them.

An original applicability object can establish passage with an affirmative
`status`, the exact `target` and a readable `basis`. If present, `producer`
and `scope` must match the assessment. These are the only fields a direct
applicability record may contain.

Pinned `applicability_evidence` can establish applicability when the original
field is absent, empty, blank or limited to matching `target`, `producer`
and `scope` metadata. Every entry in a list must meet that rule. The proof
binds the report SHA-256, candidate, producer and scope. Incomplete judgments
and opaque fields block the handoff even when the supplement is affirmative.

The approved basis records due, later and gated clauses. Its `future_gaps`
and `future_findings` maps link original IDs to criterion and part pairs with
later or gated clauses. The corresponding report rows explain why the work
falls outside the current scope. If a due part remains globally `unmet` or
`unverified` because of later work, the original row must give a future
`scope` and the same `global_future_clause` as the approved basis for that
part. The row must explain the remaining work, and the scoped judgment must
support a pass. Final closeout requires a whole
original pass across all required parts, even with scoped metadata present.

The adapter returns the full reports, origin, acceptance and grant with an
empty effects list. The caller
still owns its other acceptance gates. [Task Commit](../skills/task-commit/SKILL.md)
owns staging and commit and applies the [commit attribution](commit-attribution.md)
contract.

`capability_skills()` takes the current Action, its declared assessment
capabilities and the explicit operations due at that Action. It resolves
`goal-evaluator`, `task-commit`, the selected technical-review leaf or
`release-qa`. Mulgae resolves to `use-mulgae`. A due technical review with a
missing or unsupported route raises `route-unavailable`. The `waived` and
`not-required` selections omit the technical-review leaf and preserve any due
goal assessment. The existing [technical-review admission](review-routing-contract.md)
and [Release QA admission](../skills/release-qa/SKILL.md) still check the
original target and evidence. Release QA also owns confirmation inventory
and claim checks. An Action with an explicit due `document-update` operation
resolves to [Document Update](../skills/document-update/SKILL.md), which checks
its own admission and write scope. The lookup returns skill names only.
Opted-in Actions combine this lookup with existing `phase_skills()` defaults
and overrides. A custom capability that needs the `goal-evaluator` leaf
requires an explicit approved operation.

### Packaged Handler review and commit resolution

At `task-current-issues`, the Coordinator reads either the original settled
receipt from fresh intake and findings or the exact retained receipt selected
by `prior-applies`. The checked relay binds the route, operation, ordinal,
kind, mode, target and applicable authority. Ordinals one through three are
work-unit assessments. Ordinal four onward is confirmation-only. For a later
confirmation, verify the unused exact user direction before admitting the new
effect. At the review join, verify its historical consumption and original
settled operation. Recovered or reused evidence consumes no new authority.

Keep the Coordinator's current operation ledger separate from the immutable
review basis and acceptance proofs. Each current leaf record identifies its
active attempt, observed revision and original operation. Recovery reads that
operation's pinned request and result. Later confirmation also checks the
approved user decision and the original native authorizing transition through
read-only outcome lookup. A pending or uncertain entry returns its original
operation for recovery.

The same Action can host the due read-only Epic Evaluator `review-evidence`
assignment. Bind the assignment to the current Action attempt and original
review operation and receipt. Use the actual independent role instance and
the ordinary reservation, intake and settlement checks. A pending request
retains its reservation. A reusable original needs current applicability
and its actual producer. The Coordinator records verified findings and their
disposition, including any eligible Low-only Mulgae handoff from an
independently reached second work-unit assessment.

The acceptance gate checks the approved lifecycle, record and release-note
decisions against the exact candidate, original assessments and grant.
`task-commit` selects the commit skill only in verified `new-commit` mode.
In `verified-existing` mode the same Action returns the original commit,
tree, parent, paths and consumed grant by readback. Both modes verify the same
path inventory, file bytes and Git modes, including additions and deletions,
then continue through `task-postcommit` for residue checks. Reentry uses the
applicable original correction or postcommit evidence and preserves a verified
historical commit when its current selector has been invalidated.

### Reuse verification evidence

Call `evidence_applicability()` from the owning Action, Decision or fragment
for one coverage slice. The caller verifies the receipt and any unchanged-slice
proof and keeps the original under the existing custody contract.

Supply `criterion`, `part`, `coverage` and `target` in both records.
The comparison uses the exact `command` argument list and the recorded
`inputs`, `dependencies`, `environment` and `attribution` objects.
Attribution names the `producer` and `scope`. A Task or Epic plan scope
also requires the exact `plan`. Give the original its verified `receipt`
with `id` and `sha256`, plus `execution_id` and `outcome`. Keep the
original `exit_code` when recorded. Set `impact: unchanged` in the current
record only when the evidence establishes that the slice is unaffected.

Both records need a known target, attribution and, for plan scopes, plan.
The helper checks dependency identities and required environment facts
such as `cwd` throughout their nested values. An unresolved identity
such as `unknown` keeps the slice due even with an exact match or a
verified unchanged-slice proof. If a required environment fact was
unavailable, keep `impact` unknown.

When supplied, `environment.variables` and the historical `environment.vars`
must each be a map. An empty map records an observed empty snapshot. The helper
compares the maps under their original keys and preserves every recorded value
verbatim, including `null`, `""` and `"unknown"`. It also compares command
arguments and input data verbatim.

With a known `dependencies.ruby` identity, `null` for `RUBYOPT` or `RUBYLIB`
in `dependencies.overrides` records a confirmed unset override. Exact
comparison still distinguishes that value from an omitted key or a changed
value. The overrides map and any other required identities still need known
values when supplied.

Both records carry the same `policy` object with the original `mandatory`
flag and `reuse` rule. Use `exact` when the policy permits reuse only for
the exact target, `slice` when unchanged coverage may carry to a different
target, and `fresh` when a new observation is required. For a different
target, pass a verified `unchanged` proof with the slice identifiers,
original `receipt`, `before` and `after` targets and readable `basis`.
Set `verified: true` on the original or proof only after the owning code
has checked its identity and scope.

The result keeps the original and reports the covered slice, the reason
and any work still due. Only an applicable pass clears the slice. Keep a
failure or unverified result with its original execution identity. Where
the impact or evidence is unclear, run a fresh check for the affected
scope under its original policy. After a plan change, obtain fresh Task
and Epic Evaluator judgments for their respective scopes.

### Conditional UI review for Task and Epic work

Use [conditional-ui-v3.fragment.json](../assets/adaptive/reusable/conditional-ui-v3.fragment.json)
as an `aquarium.procedure-fragment/v3` fragment. Namespace it as `task` or
`epic` to get the qualified scoped `*-ui-basis`, `*-ui-route` and
`*-ui-review` placements. `inspect` reads `ui-applicability: required` and
advances from `ui-route` to `ui-review` inside the fragment. Bind
`not-required` at the `route` exit to the owning delivery continuation,
with `ui-applicability: not-required`. Wire the `reviewed` exit to delivery
after the review. The required current `ui-basis` proves route applicability.
The bypass has no rendered-review output. Only the inspect path requires
complete current scoped rendered evidence. Missing review evidence leaves
its requirements unverified.

Call `conditional_ui_review()` with the exact `target`, `basis_attempt` and
`slices`. Identify each slice by `criterion`, `part` and `coverage` and
record its observed `impact`. Include user-visible effects of backend changes.
Epic Validation selects new or changed cross-Task journeys and missing
coverage. An empty slice list requires a concrete `no_impact_reason`.
The helper returns the proposed `route`, `covered` slices and `gaps`. The
Coordinator records the Decision and its reason. The selected technical review
keeps its own route and team. [UI/UX review strategy](review-strategy-contract.md#add-uiux-expertise-where-relevant)

For reuse, pass `prior.original` and the current target's `prior.comparison`.
Set `prior.independent` after checking reviewer independence. For a changed
target, include the `prior.unchanged` proof. Keep the original Task
criterion, part, flow coverage and attribution in the comparison. When the
current tuple differs, give `prior.association` the `current` and `original`
criterion/part/coverage tuples, the current `target`, the original `receipt`
and the verified applicability `basis`. Set `verified` after checking the
association against both obligations. A shared flow label alone leaves the
new obligation due. Epic records its own criterion against the applicable
Task slice. Only an applicable passing receipt covers it.

Pin that receipt as `prior.receipt`. It carries `receipt_id`, `target`,
`producer`, the producer's observed `native` identity, `verified: true`,
`outcome: pass` and a passing slice with the original criterion, part and
coverage. Its ID and hash must match `prior.original.receipt`. The producer
must be independent of the original authors. A Task receipt also carries
the exact Task `work` identity. Task basis and delivery reuse both check
this pinned receipt through the same verifier as Epic Validation.

Set `browser_available` from the authorized browser's observed availability.
Supply the reviewer's verification `assignment`, current instance `claim`,
its selection `basis`, observed `qualification_verified`, original
`author_keys` and any `other_actors` in the current seats. The caller
resolves the original author keys using TASK-204. A `reuse` basis matches the
ready instance's specialist claim. For `assign`, the Coordinator records the
trigger, qualification, scope and expected output with `source: coordinator`
and `permission: read-only`, then uses normal independent TO initialization.
Use the resulting instance claim. Both selections require observed readiness,
qualification and non-author identity.

Build `review_context` from the native readback for the Action, before reading
the reviewer claim. It carries `session_id`, `placement`, `attempt_id`,
`scope`, the work identity (`repository`, `workflow_owner`, `epic`, `task`)
and the recorded `producer`. The producer can be null during basis preparation.
The helper checks the assignment's work, target and Action attempt before
correlating the instance. On the current Group's `inspect` route, set
`review_selected`, use the observed `review_attempt` and supply the dispatched
producer in the review Action context.

In `review`, record the `target`, `basis_attempt`, review Action `attempt`,
`producer`, `receipt` with `id` and `sha256`, and actual `outcome`. Set
`verified` after checking the receipt. Each slice's `evidence` lists artifact
identities (`path`, `media_type`, `sha256`, `bytes`). Supply `resolved_evidence`
from the original evidence readback after checking the artifacts, with
`state: resolved`, the `slice` tuple, the matching `artifact` and the
[original source identity](#mapped-handoff-and-recovery). The source binds the
current work, scope, target, session, placement, attempt and producer. A missing
or mismatched capture keeps that slice unverified. The helper distinguishes
observed failure from absent evidence and retains earlier applicable slices.
SO gathers captures and logs. The qualified TO records observations and gaps
for the independent evaluators.

### TASK-220 disposable rendered-consumer scenarios

These scenarios retain TASK-220's original helper verdict vocabulary.
Their labels describe reusable evidence, required observation and missing
coverage. Current v3 native options are `inspect` and `not-required`.

Build two local disposable screens, **List** and **Details**. List has a filter
and opens the selected row in Details. The baseline Task observes the filter and
the List-to-Details transition. Bind both slices to the baseline target, original
Task criterion and verified receipt. Use a distinct Epic criterion to reference
those slices. In every case, record the exact baseline and target, original
receipt and criterion references, changed segment, browser readiness, route,
observations or gaps. The TASK-220 recipe owns fixture and browser cleanup.

| Case | Target and interaction | Expected evidence |
| --- | --- | --- |
| Unchanged flow | Leave List and Details behavior unchanged. Prove that the filter and transition are unchanged and verify their association with the Epic criterion. | `reuse` covers both original slices. Retain their proofs and receipts. |
| Changed cross-Task transition | Keep the filter and change the List-to-Details link. With an authorized browser, activate the link and inspect the destination, focus and changed state. | `review` reuses the filter slice and records a fresh observation for the transition under the Epic criterion. |
| Browser unavailable | Use the changed transition target and withdraw the authorized browser before opening the link. Repeat with the browser losing access after review starts. | Preserve the filter receipt. Keep the transition unverified on both the blocked basis and incomplete review paths. |
| No UI impact | Change fixture documentation with the same screen assets, route and behavior. Inspect the exact delta and record why it cannot affect the flow. | `not-applicable` carries the reason. The path needs no review artifact. |

TASK-220 registers and helper-checks the recipe. EPIC-043 Validation owns the
actual installed browser observations.

## Packaged Handler UI lowering

The Handler Goal Group namespaces the fragment under `task`. At
`task-ui-route`, `inspect` goes to `task-ui-review` and then
`task-document-basis`. `not-required` goes directly to `task-document-basis`.
Handler Validation does the same at `epic-ui-route` with `epic-ui-review`
and `epic-document-basis`. Both pin the current applicability and basis
evidence. Keep an unproved basis or required review unresolved rather
than selecting a nonexistent bypass.

## Squad composition and assignments

The real `epic-squad` caller uses its owner-specific qualified Goal/Validation
bindings and [current-composition consumer](epic-squad-execution.md). Preserve
legacy reference mapping bytes. Squad dispatches direct scoped assignment groups
at one cursor, exposes both plan gates and consumes original first reports plus
permitted verified deltas without fabricating fresh Evaluator passage. Its explicit
`not-required` additional-review state is neither a provider operation nor waiver;
existing callers keep their original review and final-Evaluator gates.

An explicit pre-session Squad opt-out takes the dependency-free branch before
native discovery; ordinary collaboration and effect/acceptance obligations remain.

## Mapped handoff and recovery

The shipped v3 Task, Handler and Squad definitions lack both the Markdown
attachment and the first-work evidence endpoints. For a Markdown plan-handoff
request, hold before starting a session, creating any handoff file or
dispatching work. The v3 scoped execution context does not use the legacy
handoff helper. A supported handoff requires both endpoints in the qualified
binding and matching execution support. See [Plan Handoff](plan-handoff.md)
for the hold, ordinary planning, and compatible original-release continuation.

Prepared and non-bootstrap running recovery use the retained tuple, never a mutable
origin path. Missing/corrupt/ambiguous adopted bundles stop without generation or
fallback. Original admitted canonical/custom/formal sessions continue under their
supported released contract without fabricated adaptive metadata. Reconcile that
provenance from actual native and ordinary records; an unresolved adoption identity is a
proof gap, not permission to assume a legacy fallback.

On in-session re-entry, compare
the complete extracted original criterion and part set with the approved coverage basis.
Keep its original source identities, adopted status and report provenance. Changes
outside selected Markdown sections or JSON criteria, including lifecycle bookkeeping, do
not refresh the report target or force another Evaluator. A change inside that extracted
basis still requires its affected checks; lifecycle-looking text inside a criterion
receives no automatic exemption. Strict raw source pins remain due before start. Current
plan, authority, review, adopted source and exact execution-definition checks remain
due. A changed basis returns the affected in-session planning/Evaluator route; it cannot
manufacture a post-start pre-start assessment. Retrieve missing ordinary/provider
delivery from the same pending operation before a new call; keep expected reports,
original findings, route, ordinal and remaining authority. Eligible whole-set local
settlement remains within its original effect grant, including confirmation-only mode. A
review switch or waiver needs its existing explicit direction and native continuity
gates, not a new routine question.

When an approved output changes a declared original source, optional
`qualification.applied_source_recovery` keeps that original readable while the
existing session continues. It uses the `sources`, `proposal`, actual `approval`
and current ordinary `checkpoint` fields below. It does not require the pending
Executor or Evaluator's future assessment or selected report artifact. Supply this
input only after the exact approved images have been applied, including any
approved deletion; an application Executor can then finish its evidence-only
handoff, and subsequent evidence Executors, Evaluators and Coordinator Decisions keep
their actual admitted roles.

This continuation is limited to a running session. A fresh native observation and
`status --verbose` must agree on the session, revision, goal, Procedure tuple and
current placement. The current attempt must be present and valid in native trace
history, including the released `active` lifecycle. Missing or invalidated current
attempts return `not-established`. The helper rechecks native state, approved
postimages and the retained definition before returning the normal mapped result.
It never advances a node, dispatches a new pre-start assessment or claims success.
Prepared, completed and cancelled sessions cannot gain work through this input.

Dispatched assignments retain their original `work.requirement_sources` and
coverage. `target.applied_source_context` supplies readable capture/Git references,
original pins, approved current images and the existing approval objects, including
their references when present. Recipients read those pinned originals to assess the
current deliverables; the new text and generated coverage do not replace the
original authority. Other source reads, genuine plan/review/effect changes and
current suitability checks remain in force. Unchanged known reuse preserves its
first due checkpoint. This input and `finalization_recovery` are mutually exclusive.
Neither creates effect, acceptance or commit authority, and unproved chains of
source edits still stop.

A caller recovering approved finalization changes to original sources, including
last-consumer deletion, may supply optional
`qualification.finalization_recovery` in its existing context input. This is an
in-session, Coordinator-only recovery path, not preparation or permission to resume product
work. Keep the original assignment, suitability report, coverage and static basis.
The input contains:

- `sources`: original source `path` plus either an already retained worktree-local
  `capture` path or a full immutable Git `commit`. Recovered bytes must match the
  original source pin and the first approved before-image. Recover each affected source,
  including a roadmap changed alongside a deleted dossier. Do not substitute a
  promoted summary or the approved new text for original criteria.
- `proposal` and actual `approval`: the existing exact diff/targets approval shape,
  checked against current applied postimages, including the approved source absence.
  Design and Diagnosis require `source: user` in both continuation and settled
  recovery. Other families retain their applicable `source: user` or
  `source: epic-delegation` source-edit provenance. Coordinator verifies the existing
  parent grant, work, exact scope and remaining authority. Delegated source-edit
  approval establishes no user acceptance, goal achievement or additional effect
  authority; final Epic and cold Validation acceptance remain user-owned.
- For successive separately approved changes, replace `proposal` and `approval`
  with ordered `changes`, each containing its actual `proposal` and `approval`.
  Supply one representation. Each recovered original starts at its original pin.
  Every later target before-image must equal that path's preceding approved
  after-image, including absence. Each step retains its exact approval and
  applicable family authority. The helper checks the last postimage of every path,
  including paths omitted from its final step. Original criteria remain pinned to
  the original bytes. Dispatched source context retains the complete `changes`
  and a derived `targets` map of the last images; that map is not a cumulative
  approval. The existing single-change input and context remain supported.
- `assessment`: the current affected ordinary Evaluator report's existing `path` and
  `sha256`. The due affected Evaluator assignment requests `target.files`, mapping
  approved current paths to postimage SHA-256 values, and `target.deleted_before`,
  mapping approved deleted paths to their deletion before-image SHA-256 values.
  For a chain, cover every path's last approved state, including earlier-only
  paths. A final deletion after an earlier edit uses that deletion's before-image;
  the original requirement-source pin remains unchanged. Both maps accept
  bare or `sha256:`-prefixed identities. A deletion-only report may omit `files` or
  use an empty map. The due checkpoint must pass; a null or absent
  `checkpoint_result` uses `verdict`, while an explicit negative or empty checkpoint
  result cannot fall back to it. A scoped pass can retain honest global future
  gaps. Keep these maps in the existing ordinary report without a separate report
  or duplicate Evaluator cycle.
- `checkpoint`: the existing orchestration checkpoint with the current session,
  revision, goal revision and exact Procedure tuple in `checkpoint.procedure`,
  alongside its ordinary `work` identity. This public context can be the direct
  status returned by execution context or the existing mapped dispatch shape
  whose `procedure.native` contains that status. `checkpoint.native` carries the
  harness and available public agent metadata. Historical local captures that
  stored public workflow context in `native` remain supported only when
  `procedure` is absent. A declared direct or wrapped `procedure` must be current;
  a contradictory or malformed value never falls back to `checkpoint.native`.
- `selected_evidence`: the existing native evidence-read envelope selecting that
  exact report artifact from a mapped Evaluator in the current workspace. The report and
  checkpoint must identify the same work. Available ordinary session, attempt,
  source and binding metadata must agree; unavailable optional metadata needs no
  duplicate snapshot. The original consumer need not remain active after completion.

This optional path reads native `status --verbose` and compares its session, revision,
goal revision and exact tuple with the initial observation. Native current-trace entries
must establish that the selected producer and consumer attempts remain valid. An
unchanged attempt counter alone cannot establish validity after native rework. An
unavailable verbose status/history container or a non-list history entries contract
returns `unsupported-runtime`. In supported current history, an absent or invalidated
selected attempt returns `not-established`. The status and approved postimages are
rechecked after qualification; a concurrent native change returns
`reassessment-required`, and a changed postimage requires renewed approval.

All original criteria and compound parts are extracted from the pinned original bytes
and compared by the existing in-session suitability contract. Other original sources
and the exact retained definition still receive their ordinary checks. Current report,
agent, approval and native-chain provenance remain Coordinator responsibilities; declarations
and artifact identities do not authenticate execution. This path returns
`finalization-resolved` with `dispatch: null`, preserving current authority and pending
operations. It permits only Coordinator reconciliation of the already authorized pending
finalization/disposition and makes no achievement or acceptance claim. Missing evidence,
source drift, changed approved postimages or changed static basis stop recovery. Strict
pre-start pins and ordinary missing-source failure remain unchanged.

`terminal-resolved` reports native state without claiming achievement. Native
session-goal mappings, current final Evaluator and actual eligible acceptance own
success. Task acceptance stays user-owned unless its existing parent workflow
explicitly owns the delegated boundary. Goal member/correction and internal
Validation grants cannot accept final Epic or cold Validation. Final overall
Master acceptance remains separate.

After a successful commit with interrupted completion/disposition, restore the
exact accepted target and actual commit evidence, resolve the same session and
finish only the pending native terminal work. Never repeat the commit. Normal
declared rework and approved disposed-terminal successors use existing native
operations without another question. Unexpected missing topology in a running session uses the explicitly consented atomic transition below. Preserve the old snapshot while preparing and qualifying its successor.

At closeout, follow [Procedure preservation](procedure-promotion.md#closeout-callers)
for eligible definitions with established successful use and distinct future reuse value. Group offers in the
Task/Epic or final Design/Diagnosis presentation; content consent and any separate
commit grant do not alter original acceptance. Apply only after the original
workflow finalizes. Skip the helper when no eligible Procedure was used.

## Design entrypoints

At v3 Design `discover` and `quality` the Coordinator owns secondary
control inputs and the primary Executor owns factual evidence. The read-only
Group returns the exact proposed diff after independent `assess-quality`.
Base `approve-diff` precedes all authorized document writes.

`new-feature`, `new-project` and `refactor` use the same exact tuple resolver,
qualified binding and ordinary current-operation handoff. Prefer adequate unchanged
Design definitions; their grouped discovery, quality and application assessments
remain the first due checkpoints. New or changed definitions require the existing
exact pre-start suitability/bootstrap. An approved normal successor restores its
actual session identity and retained source; it inherits no prior product verdict
or approval. Missing topology preserves the current session for the existing
recovery owner. Diagnosis and shared unexpected atomic replacement follow the sections below.

The public `manage_adaptive_procedure.py` and `prepare_adaptive_procedure.py` branch before native imports, executable
discovery, source rendering or repository initialization when `--podway-opt-out`
is present for a Design entrypoint, or when `new-project` has no Git metadata.
This returns exit 0 and `podway-inapplicable`, its reason and Coordinator ownership.
No `--root`, source, binary or qualification is required by the admission CLI on this branch. The preparation CLI still reads its ordinary assignment to identify the entrypoint; it does not select or render a source. The preparation API accepts the same explicit `opt_out=True`. Git-backed subdirectories retain the native path. Continue
the original ordinary assignments, approved external drafts, independent grouped
assessments and exact document approval. An explicit opt-out is an invocation
choice, not an unavailable-tool fallback. Native invocations still require every
approved root and actual available runtime dependencies.

`procedure_plan.phase_skills` can map Design placements to the authorized upstream
`interview`, `pm`, `seed` and `qa` leaves. `procedure_plan.design_phases` can map
work-specific placements to `context`, `discovery`, `draft`, `challenge`, `quality`
or `application`. Known exact operations and their typed/namespaced derivations
preserve original ownership. A mapped application capability always remains an
application boundary. Design QA is separate from technical review. Record `authority.review.route: not-applicable` when the actual envelope has no technical-review obligation. An actually selected technical route retains the shared structural review-control, result continuity, recovery and authority checks even for unchanged Design reuse; QA cannot substitute for them. A source lacking that proof stops before adoption or prepared begin/work. Read the complete installed upstream leaf before invocation;
readiness and provider authority remain due, and PM clipboard replacement still
needs its separate authority. Do not invoke upstream outer execution or implement
product changes from a Design assignment.

Optional current QA evidence in `target.design.quality` uses `operation_outcome`,
`raw_verdict`, `draft_sha256` and complete `findings`. Each finding retains its
original `id`, local `disposition`, `basis`, and unresolved `owner` (`discovery`
or `draft`). The adapter exposes owner counts and the original rows. Adjudicable
raw `FAIL` or `REVISE` remains operation `pass`; failed or missing operation output
returns to quality recovery. Discovery findings take precedence over draft findings.
The Coordinator reconciles these facts with actual native selected evidence and chooses
the original qualified router; this helper never records a result or advances a node.
A raw verdict with zero counts requires actual dispositions for every original issue.

Before an application Executor dispatch, supply the complete displayed proposal in
`target.design.proposal`: `diff` and `targets`, mapping each relative document path
to its exact `before` and `after` SHA-256, or `null` for absence. The actual ordinary
user approval is `authority.document_approval` with `source: user`,
`decision: approved`, and the exact same complete `proposal`. These are current
invocation evidence, excluded from reusable bindings; no new report file or receipt
is required. The adapter re-reads regular target files and returns `approval-required`
or `reapproval-required` without dispatch on missing approval, changed proposal or
changed targets. Renew the original draft/challenge/quality and actual exact-diff
approval for changed content. The Executor rechecks immediately before writing.
For evidence-only recovery after application, `target.design.applied: true` checks
the approved `after` bytes and grants no new write. Actual native application checks
and the independent application/final Evaluator remain due.

All three entrypoints retain their distinct canonical artifacts and work-definition
requirements. Feature preserves the existing Epic identity and member structure
unless explicitly changed; project produces the PRD, user and maintainer indexes,
all role indexes and per-scope roadmaps with testing-foundation after executable
prerequisites; refactor retains compatibility, migration, rollback, containment
and verification owners. Design Gates apply only to an enrolled registry.
Document approval grants no commit, implementation or publication authority.
Required delivery-input commits stay with the existing exact one-commit handoff;
without that grant, preserve applied documents and pending native finalization.

Helper and disposable native checks establish their stated layers only. Actual
upstream calls, clipboard effects, installed three-entrypoint behavior and Master
functional verification remain unverified until performed under their own authority.


## Diagnosis

War Room's v3 Group performs read-only investigation and QA, with separate
Coordinator direction/scope inputs and independent `assess-quality`.
Preserve `no-unapproved-product-diff` from Group return through the Base
approval, authorized diagnostic document application and independent
diagnosis assessment.

`war-room` activates Diagnosis through the same exact native tuple resolver and
ordinary assignment adapter. Unchanged adequate reuse keeps its original first
investigation Evaluator. New/changed definitions keep exact pre-start suitability and
bootstrap. Original canonical/custom/formal sessions retain their supported
contracts. An explicit skill-level Podway opt-out stays outside native setup or
source preparation; the public Design-only `--podway-opt-out` flag remains scoped
to Design.

`procedure_plan.diagnosis_phases` maps actual qualified placements to `baseline`,
`investigation`, `proposal`, `quality` or `documentation`. Known released operations
and typed derivations preserve those owners. Grouped or conditional investigation
structures may use explicit approved phase ownership; a mapped document-approval
capability cannot be relabeled to bypass approval. Approved `procedure_plan.phase_skills` may map due `interview` or `qa` leaves; a quality placement defaults to the
installed `qa` leaf. This selects due work without adding an executor or invoking
upstream outer workflows. Product repair, production/shared-service mutation and
publication remain excluded.

Optional `target.diagnosis.quality` carries the same actual QA operation outcome,
raw verdict, exact draft identity and complete source findings as Design.
Unresolved owners are `baseline`, `investigation` or `proposal`: baseline evidence
routes to baseline, investigation/proposal findings through investigation. Raw
`FAIL`/`REVISE` with adjudicable output remains operation `pass`. Native selectors,
independent quality assessment and the actual guarded router remain authoritative.

Optional `target.diagnosis.conclusion` keeps cause (`established`, `no-work`,
`investigate-more`, `blocked`), scope (`task`, `epic`, `incomplete`, `no-work`) and
original `evidence` references. Established cause needs `causal_mechanism_established: true` and its declared causal basis;
no-work needs `expected_behavior_established: true` and actual supporting evidence.
An unexplained/unreproduced symptom does not establish no-work or repair. Blocked
and continuing investigations remain incomplete. These declarations preserve the
ordinary evidence boundary; they do not authenticate an Evaluator or prove causation.

For diagnostic documents, `target.diagnosis.proposal` and
`authority.document_approval` use the exact displayed diff and current target
snapshots described for Design. Changed content returns through investigation,
quality and fresh actual approval. Explicit no-change uses
`{"no_change":true,"diff":"","targets":{},"reason":"<actual reason>"}` and needs
the same exact actual user approval. `target.diagnosis.applied: true` verifies the
approved postimage/no-change and returns evidence-only effects. Every applicable
Task/Epic/incomplete/no-work path keeps QA, actual approval, document/no-change
verification and final diagnosis assessment. A diagnostic deliverable is separate
from defect repair and commit authority.

## Consented atomic supersede

Ordinary input changes and investigation hypotheses use declared rework. Only
required topology absent from the running snapshot warrants unexpected replacement.
Stop new work, settle uncertain effects and reconcile relevant descendants. Prepare,
qualify, assess and retain the successor within the existing preparation grant.
Build the closed `aquarium.adaptive-apply-input/v1` for `session.start_replace`
with the exact predecessor cursor, null operation and qualified
`successor_bundle_id`. `transition-plan --transition-input <request>`
returns `consent-required`, the expected frame, successor bundle ID, input
digest and reason without session mutation. Obtain actual user consent for
that exact preserve-start.

Submit via `apply --operation-input <request> --consent <file>` with the same
approved repository, roots, qualification and entrypoint. Podway atomically
archives the cancelled/superseded predecessor and creates a prepared
successor. Verify lineage and the exact new Base at revision zero. A separate
fenced begin remains subject to its own approval.

After uncertain submission, use `transition-recover --transition-input
<same-request>` with the original key and consent. Verify scope, request
digest and fresh readback. A missing retained result holds as
`outcome-unknown`. The v3 launcher rejects `--replay`. Do not submit a
new start or substitute cancel/start or reset to recover an outcome.

## Scoped new-feature document delivery

In current v3 Design, the read-only Group owns drafting and QA and an
independent Evaluator owns `assess-quality`. The Base requires actual user
`approve-diff` bound to the exact proposal digest. The application owner
checks the current grant and preimages. Verify applied images, obtain the
independent applied-content assessment and record final acceptance before
delivery-input commit. A changed diff follows the Base replan or application
rework path with its actual authority.

Preserve original source captures, concurrent user edits and scoped receipts.
The [original scoped-write contract](ouroboros-integration.md#new-feature-apply-scoped-documents-for-review)
applies only to supported original-release and explicit opt-out paths.

### Handler Validation proof recovery

Resolve the current v3 Base proof using its scoped operation, receipt and
worktree basis. Use current allowed recovery with exact authority and
settlement. The former named placements below describe original snapshots.

The Handler exposes manual recovery to `epic-goal-basis` only from the active
`epic-goal-commit-proof` or `epic-goal-outcome` attempt of the exact registered
Validation. The Coordinator documents the earlier proof defect and binds the
request to the exact candidate and original authority. Check settlement of the
original execution and its descendants, then verify the live workspace,
session, goal and attempt fences. If submission is uncertain, look up the
original key and match its receipt to both attempts before continuing.

The still-valid parent on the same native trace supplies the boundary.
`epic-postcommit-decision:applicable` supplies the completed basis and
`epic-stopped-basis` supplies the stopped basis. The new basis uses the original
acceptance and either the verified post-hook commit or the accepted unchanged
inventory. It preserves consumed grants and already settled effects. A settled
bad criterion row with current earlier proof uses the fenced same-node retry.

For goal revision and reactivation follow the separately approved
[Design Regression paths](#design-regression). An unrelated target,
candidate or original receipt holds proof. Proof recovery grants no Writer,
technical review, record application or commit authority.

The merged closeout options require the checked original proposal and grant or
the accepted no-change proof. Check the Decision's local `stop-kind` against
the original facts, option and reason. Forward readback verifies that the
settled Decision recorded `not-applicable`. For a stop, read the cause from the
actual predecessor and reject a missing, copied or contradictory record.

## Packaged Handler entry and succession

Resolve explicit opt-out before native discovery. Inspect the dedicated
Handler Goal and Validation through their exact registered v3 Base
locators. `qualified-graph` verifies static joined structure. Verify current
original-source fit and authority at P07. Use `retain` with explicit
`--source`, `--group`, `--binding`, `--qualification` and `--write-root`
and the complete approved roots. Read back `procedure.yaml`, `group.yaml`
and `binding.json` from the exact retained bundle. Qualification alone
does not establish retention or successful start.

For packaged Validation, the scoped start operation checks
`validation_predecessor`. Require the current completed and achieved
predecessor, exact cursor, approved `approval` reference and last
approved member Task. Look up the original `disposition_request` and
verify its workspace, session, session revision and `handed_off` disposition.
Squad additionally verifies its current roster against that last member
and terminal receipt. Only the approved scoped eligible start archives the
predecessor. Then verify revision-zero prepared identity and separate begin.
On uncertainty use original-key outcome lookup and verified fresh readback.

The `epic-context` Anchor needs its current independent passing
`plan-assessment-check` before Group work. Preserve original EE association,
native phase evidence and effects. The workflow owner's identity belongs in
ordinary assignment and commit-attribution context. Final Epic acceptance
is Base `epic-master-acceptance` inside the packaged Validation session.
The accepted record, effect/commit proof and final disposition remain in
that session. See [packaged Handler closeout](validation-orchestration.md#packaged-handler-closeout).

The shipped Goal and Validation pairs lack the two qualified Markdown
handoff endpoints. Hold those requests before session start or file creation.
[Plan Handoff](plan-handoff.md) describes compatible original-release paths.

## Validation final evidence and proof recovery

Current v3 proof uses the actual returned Group status and pinned completion
checks. `validation-proof-decision` and the packaged proof counterpart exclude
stopped outcomes. The prior placement examples below describe compatible
original-release snapshots.

On an accepted record-only roadmap change, preserve the original Git
requirement sections, exact proposal and applied postimage through record
check and commit. An applicable original Validation-scope final EE report
needs verified first Epic integration and complete independent coverage of the
final scope. A member Goal report cannot satisfy it. At `epic-goal-assessment`,
the checked reuse path suppresses evaluator dispatch. Record the raw original
EE reference in `evaluator-assessment` and the Coordinator's current
applicability and criterion projection packet in `original-evidence`. Keep the
historical report target and authenticate the current candidate, attempt, basis,
record/complete receipts and resolved citations separately. An unavailable,
foreign or stale basis leaves a gap unless a fresh judgment is actually due
and authorized through its own assessment path.

The proof Decision, commit-proof and outcome use the same split proof.
Manual recovery evaluates the exact captured attempt and its original items
and receipts. A later missing artifact or intact earlier proof establishes no
defect. A proved defect can use the existing scoped manual authority from
commit-proof or outcome to `epic-goal-basis`. Submit `session.rework` in bare
Gen2 form and look up the original key, then separately observe and reconcile
the exact trace. The supported wrapped forms of record, complete and decide
remain available for their own operations.

The Handler checkpoint carries the evidence used to render each current
Action. Keep these receipts in the existing evidence custody.

- `handler_early_ee` carries the pinned approved plan, original native EE
  request, report, issued assignment and settled host result. Keep the
  observed provider profile and public/runtime identities. `first` carries
  the original start and begin request identities, results and separate
  running observation. Its `subject` points to the approved work, plan,
  retained source and canonical binding, native tuple and initial goal. Each
  successor carries its subject and the predecessor's terminal observation
  and disposition. Without separate exact successor approval, the predecessor
  must have achieved its Goal and handed it off. Follow the approved order.
  Start the next substantive Goal member from the same retained root and
  Procedure, or enter Validation from that root after the last substantive
  member.
  For this route, include `disposition_request` with the original disposition
  and entry receipts so the context can verify the original outcome lookup.
  A Goal-to-Validation archive must match a substantive member in the approved
  terminal roster. Current role evidence supplies the fresh
  `early_ee_observation` and the observed Coordinator identity for independence.
  Preserve the original handle on readback gaps.
- The Handler Validation `epic-context` checkpoint uses
  `handler_member_roster` to verify the approved plan's member list and
  each substantive member's terminal, disposition and verified commit
  references. Record-only closeout classification is part of the approved
  roster. For Task-null packaged Validation, each substantive row carries
  `author_origin` with the original `disposition_request` and the settled
  `task-delivery` and `task-commit` captures. Each capture identifies the native
  attempt ID and number and carries its pinned `native_completion`. The
  context looks up the original native outcomes and checks the delivery's
  `work_authors` against the same Task's accepted author inventory, candidate
  and verified commit. An `original_authors` projection on the member row
  must match that inventory if supplied. Current independent seats, rendered
  review, selected technical-review evidence, and record-only and historical
  proof must account for every original member author. Missing or foreign
  originals block those checks. Keep unfinished or stopped work visible
  before selecting the next session.
- The existing per-Action role evidence can carry `auxiliary_support` with
  the exact Coordinator scope, primary operation and currently observed
  SO instance. Keep the primary reservation in the pending-operation ledger.
  Join the SO result only with its settled original reservation. Correction
  briefs carry the finding ID and original report pin, affected paths,
  requested outcome, due check and judgment IDs, and the current grant.
  The brief references technical findings without copying repair instructions
  into the Coordinator's authority.
- `validation_final_reuse` identifies the actual settled record-only scope
  and proposal, original EE/relay and settled role operation. Its
  `recording_context` pins the original Coordinator identity and final Action
  attempt. Its `approved_sources` pins the Git requirement recovery in that
  context. The original record check, closeout commit and post-hook receipt
  must agree with the completed basis. Supply the rendered packet's exact
  JSON through the existing CO evidence custody, then use the checked
  record request and current item revisions. The subsequent context requires
  the original matching record receipt before exposing complete. An
  outstanding record or complete request holds both writes while its original
  key is unresolved. Completion must enter the current or resolved native
  proof attempt. Pin the original selection as `final_reuse` in the manual
  recovery record. An authenticated wrong value can prove a semantic defect.
  Missing or foreign receipts cannot supply that proof. The output cites
  current evidence and preserves the earlier EE report's raw bytes and producer.


## Packaged Squad execution

The exact Squad Goal and Validation bindings share the packaged current Action,
review, commit and final proof controls described above. Resolve the owner
from the invocation, retained binding and native tuple. Standalone Validator
keeps its own entrypoint. Squad consumes its independent panels and original
continuous EE through the [Squad composition contract](epic-squad-execution.md).

A selected `prior-applies` reuses the applicable original review. Provider
and waiver leaves retain their approved operation, original findings and
settlement. Squad's `not-required` Action records the approved policy,
exact candidate, independent first-view reference and native producer
attempt. Its current issues and Writer re-entry read that original policy
without a provider operation, ordinal or waiver receipt. Validation's
unguarded `blocked` option remains available when admission is inconclusive.

Squad's new commit intake verifies the approved composition and unused grant.
Successful recovery checks that composition, the consumed grant, original
operation and post-hook Git result before native finalization. Final record
reuse retains the original EE and uses the exact Validation package's
operation identities and executor. Current Handler and Squad use their dedicated
qualified v3 Goal and Validation pairs. All four Base and Group members per owner
have native version `"1"`.
