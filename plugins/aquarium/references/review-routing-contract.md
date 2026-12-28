# Workflow Review Routing Contract

Use this contract when an approved Task, Epic, or cold-validation workflow
requires completion review. It separates Aquarium's completion decision from the
native system that supplies reviewer evidence. Read
[review-intent-contract.md](review-intent-contract.md) for the Review Brief and
criterion assessment, [finding-disposition.md](finding-disposition.md) for local
adjudication, and the selected route's native contract before execution.

## Select One Route

Read [review strategies](review-strategy-contract.md). At workflow startup,
recommend from the original goal, scope, difficulty, consequences and
uncertainty, then record Master's choice through the existing plan or envelope.
Honor an explicit selection without repeating the question at every checkpoint.
Use [result handoff](review-result-handoff.md) for native output collection and
same-operation recovery; a missing guessed report file does not justify review.

The workflow plan selects exactly one route and, where required, its reviewer:

| Route | Selection and native ownership |
| --- | --- |
| `mulgae` | Starting recommendation for small, bounded work. Mulgae owns source admission, provider execution, publication reconciliation, publication, CI, findings, and retention. |
| `herdr` | Requires an explicit reviewer kind and a supported target and honors requested native model and effort. The `herdr-core` (`hc`) adapter owns native launch, submission, observation, output and recovery. |
| `subagent-review` | Requires explicit selection, three fresh base reviewers in the Coordinator harness and an additional UI/UX specialist when applicable. Aquarium coordinates their static reports; the host owns delegation lifecycle and provenance. |
| `waived` | Requires an explicit delegated-review waiver. It launches no reviewer; the coordinator assesses the same complete Review Brief from current authorized evidence. |

The selected route remains effective at later checkpoints until the user
explicitly authorizes a bounded route change. Do not create a repository or
user-global preference.

Check only the selected route's prerequisites. A missing Mulgae installation,
project MCP, provider, or paired skill does not block Herdr, Subagent Review,
or a waiver. For Herdr, use the [shared selector](herdr-supervision.md#select-a-runtime-for-new-work)
and check only the selected adapter's prerequisites. Carry the adapter with
the approved Review Brief. Recover an issued operation with its original
adapter and native handle. A linked Squad Channel checkpoint uses `herdr-core`. Verify the approved
`adapter: "herdr-core"` Channel binding before launch or
Brief transmission and hold on an unsupported or mismatched binding.
Subagent Review requires fresh host delegation for its expected team and any
explicitly requested model or effort. A waiver requires no backend readiness.

## Retire the Independent Review name

Aquarium v0.1.20 replaces `$aquarium:independent-review` and the
`independent-review` execution route with `$aquarium:subagent-review` and
`subagent-review`. There is no compatibility alias or automatic conversion.
New selection, execution and redispatch use only the current route names.

Retain completed reports, findings, provenance and consumed ordinals under their
original identities. `prior-review-route` may record `independent-review` as
history; that value never authorizes dispatch. Recover an already issued host
handle to establish its status and collect its existing report without starting
a replacement group. An active or uncertain reviewer must settle through its
native owner before a route change.

Existing Procedure snapshots, retained source/binding bundles and prior exact
registry entries remain unchanged. A definition that cannot express the selected
current route stops before begin or work. Use an explicitly authorized route
change or a qualified compatible definition and the existing native successor
or consented replacement contract. Do not rewrite a live snapshot, relabel old
evidence, reset findings or ordinals, or infer another review grant from the rename.

## Preserve Route-Specific Targets and Guarantees

The current managed Task, Goal and Validation v3 pairs bind the selected
route to scoped evidence and a pinned `review-route-binding-check`. Verify
that selection separately from provider readiness. Use the qualified
current pair or the compatible original release for earlier receipts.

Route selection never stages files, creates a commit, copies a checkout,
broadens source scope, or includes unrelated state. Preserve the native target
vocabulary and report the exact included and excluded state.

Before delegating a staged Task review, the owning handler uses its approved staging authority to stage the complete Task candidate, including new files and documentation. Reconcile the index with the intended candidate and preserve unrelated entries; if those entries prevent isolation, stop for a concrete target or staging decision. The report-only reviewer never prepares or repairs the index. Repeat this preparation after authorized corrections before a later staged checkpoint.

- Mulgae uses workspace, stage, head, commit or diff through its native live-source contract. Keep workspace/index unchanged through completion, preserve resolved Git operands and record source identity and consistency without claiming a content snapshot.
- Herdr uses `staged`, `head`, `commit`, or `range` through the static review
  contract. A Task may use `staged` only when the complete candidate is isolated
  from unrelated index entries. Epic and validation checkpoints may use an
  exact committed target.
- Subagent Review uses the six common target scopes through its target
  inspector and gives the same exact target and Review Brief to every expected
  fresh static, report-only reviewer. A mutable target is checked again after review;
  a matching fingerprint is not an immutable capture guarantee.
- A waiver binds the exact target assessed by the coordinator and records the
  absence of delegated review.

Never describe Herdr, Subagent Review, or a waiver as a Mulgae capture,
publication, CI result, findings query, or recovery guarantee. Independent
Review does not use Dolgorae or inherit Herdr lifecycle guarantees.

## Procedure Route Compatibility

On the Podway path, check the selected Procedure's route readiness under [podway-integration.md](podway-integration.md#check-readiness-on-the-default-path) before starting a new session or dispatching a resumed checkpoint. A recognized historical snapshot may support peer routes while retaining retired Orca labels or lacking Subagent Review. Historical `orca` evidence remains Orca evidence; it does not authorize dispatch through the retired route. Never relabel it as Herdr or invoke Orca to settle it. Never equate generic handler compatibility with every route being executable, record `subagent-review` as `native-codex`, or revive retired single-agent dispatch.

Preserve an in-flight `native-codex` snapshot and its earlier evidence. For a new checkpoint on that route, record the failed prerequisite without inventing a delegation. Offer an explicitly authorized switch to a supported route, a waiver where that snapshot admits it, or stop and a separately authorized successor after native lifecycle settlement. If the snapshot cannot record the desired route or disposition, leave that decision unset and use its supported stop path; installing new Procedure bytes does not migrate the session. Existing completed evidence keeps its original route and provenance.

For a retired Orca checkpoint, an active or uncertain legacy executor prevents a
replacement review until its owner establishes a safe state. The new package
never invokes Orca for settlement. Preserve terminal references, completed
findings and dispositions, consumed ordinals and remaining correction authority;
an incomplete operation keeps the pending ordinal. If the snapshot cannot
record a required route, evidence or acceptance decision, stop through its
supported contract before a separately authorized successor. See
[herdr-supervision.md](herdr-supervision.md) for single `herdr-core` readiness,
and use `$aquarium:dev-setup` and
[tool-catalog.md](tool-catalog.md#initialize-and-install-managed-procedures) for
separately approved repository updates.

## Record Route-Neutral Evidence

Keep original provenance, findings, remaining authority, exact target and
operation lifecycle. Historical Orca evidence retains its original producer
and authority. It grants no current dispatch or new ordinal.

### Reviewer-to-handler report contract

[Task Review](../skills/task-review/SKILL.md),
[Herdr Review](../skills/herdr-review/SKILL.md),
[Subagent Review](../skills/subagent-review/SKILL.md), the
[review contract](review-contract.md) and
[Herdr supervision](herdr-supervision.md) use these route-neutral report
fields. They belong to the report exchanged with the handler. Podway v3 Group
records use the separate item mapping below.

| Report field | Contract |
| --- | --- |
| `review-route` | `mulgae`, `herdr`, `subagent-review`, or `waived`. |
| `assessment-ordinal` | Positive ordinal assigned only on a completed delegated review or waiver assessment. Reconcile it against the retained history of the same session, across goal revisions and Groups. |
| `assessment-kind` | `work-unit` for ordinals one through three, `remediation-confirmation` for ordinal four and any explicitly authorized later checkpoint. An unsuccessful attempt retains its intended kind. |
| `review-operation` | `complete`, `incomplete`, `failed`, or `waived`. |
| `review-evidence-reference` | Bounded native run, lifecycle, delegation, or waiver evidence needed to recover the exact checkpoint. Use the preflight-failure rule below when no native identity was issued. |
| `backend-check-result` | `pass`, `fail`, or `not-provided`. Workflow verification remains separate. |
| `assessment-provenance` | Original reviewer evidence for delegated routes, or `coordinator-waiver` for an explicit waiver. Before native dispatch, record only the preflight basis actually established. |
| `waiver-summary` | Required only for `waived`. Record the actual authority, target, reason, and assurance limitation. |

Admit only these completed combinations:

- `mulgae` plus `complete` requires an exact live-source root or verified
  historical composite, reviewer provenance, committed publication,
  complete coverage, a successful findings query, and
  `backend-check-result` of `pass` or `fail`. Mulgae CI is required.
- `herdr` plus `complete` requires the fresh requested reviewer identity,
  correlated submission and observed activity, the exact target and Brief,
  every expected child report and the main reviewer's complete purpose-specific
  synthesis. Retain the adapter-bound operation handle, owned-resource
  disposition, child roles, statuses and available report references, reviewer
  provenance, and UI coverage when applicable. Use
  `backend-check-result=not-provided`. A missing required child report or idle
  or done status alone leaves completion unestablished.
- `subagent-review` plus `complete` requires completed host delegations for all
  three base reviewers and the UI specialist when applicable, for the same
  target and Brief, all required criterion assessments, reviewer provenance,
  and `backend-check-result=not-provided`. The full team consumes one ordinal.
- `waived` plus `waived` requires explicit waiver authority,
  `assessment-provenance=coordinator-waiver`, a complete `waiver-summary`,
  and `backend-check-result=not-provided`.

For operations that do not complete, `mulgae` plus `incomplete` or `failed`
retains its operation provenance, every issued native reference and the observed
CI result. Use `not-provided` only when no authoritative CI result exists.
`herdr` or `subagent-review` plus `incomplete` or `failed` retains the matching
lifecycle or delegation provenance and every available reference, with
`backend-check-result=not-provided`. The `waived` route admits only
`review-operation=waived`. `coordinator-waiver` is exclusive to that route.

When an authoritative prerequisite or preflight failure occurs before any
native identity was issued, use a bounded preflight-failure record as
`review-evidence-reference`. Identify the selected route, exact target and
Review Brief, the failed prerequisite and observed outcome, and any actual
supporting reference. An uncertain native outcome remains uncertain.
Incomplete and failed operations preserve the pending ordinal and cannot support
completion. One completed checkpoint consumes one ordinal even with findings or
failing CI. Native recovery within that operation consumes no additional ordinal.

### Bind the report to the v3 Group

For managed Task, Goal and Validation Groups, the handler verifies the original
receipt and binds it to the exact attempt and candidate. Use `review-evidence`
for the qualified artifact with the original evidence pointer and the matched
provider, operation, candidate and ordinal. Preserve the route, operation status,
assessment kind, provenance, backend check and any waiver summary in the bound
report and its original evidence. Use `review-summary` for the bounded
target, operation outcome, backend check and material gaps or waiver limits.
Bind the consumed `assessment-ordinal` to `review-ordinal` after checking
continuity across retained Groups. Record `review-ordinal: 0` for an incomplete
or failed operation and bind its original receipt to a failed or inconclusive
route check. This preserves its operation and pending slot across replan without
consuming an ordinal. When retained evidence already names the pending slot, it
must match the next unspent ordinal. Follow the exact selected pair for required
items and scoped mappings.

In the managed Groups, recorder and carryover checks reopen the original
user-authorized `fix-and-review` Decision before accepting any ordinal above
four. The one-time authorization supplies `review_ordinal` for the exact next
slot. The settled Decision must precede the review in the same Group.

Use `review-route-binding-check` to verify this binding and preserve the current
independent Evaluator, `review-direction`, and review-route readiness separately
from native provider lifecycle. See [review strategy](review-strategy-contract.md)
for exact scope and selected provider guarantees.

## Change or Recover a Route

A route failure stops for user direction. Never start another route or apply a
waiver automatically. Offer only the actions supported by current authority:

- `resume-current`: continue or recover the current native operation through
  its owner, or restart a settled incomplete Subagent Review as specified below. For Mulgae, an authoritatively not-started preflight or prerequisite failure returns to preflight and first execution under the still-unconsumed review grant. Once native work started, resume continues the existing invocation or provider-free publication reconciliation and never replaces its root;
- `new-review-current-route`: authorize one fresh Mulgae root only after the previous operation is terminally failed or incomplete and safely settled; refresh current-source preflight, preserve findings and the pending ordinal, and cover the full selected arrangement without rerun or composition;
- `continue-current` (Task only): run the next authorized assessment on the
  same route after an exact completed delegated review or waiver assessment;
- `switch-route`: select one supported route after the prior operation reaches
  an authoritative safe state;
- `waive`: record an explicit waiver after the prior operation reaches an
  authoritative safe state;
- `stop`: stop workflow advancement without claiming successful completion.

Apply the requested transition according to the prior operation state:

| Prior state | Admission rule |
| --- | --- |
| Not started because preflight or a prerequisite failed | `resume-current` repeats preflight and admits first execution on the same route under remaining review authority, preserving the pending ordinal. An explicit route change or waiver is also safe. |
| Active or terminal state unknown | Record intent only. Resume, await, or explicitly cancel through the native owner before another route starts or waiver can close. |
| Terminal failed or incomplete | Complete native settlement and retain evidence. Explicit same-route new Mulgae review, route change or waiver preserves the pending ordinal; none starts automatically. |
| Terminal complete | Retain its ordinal, findings, dispositions, and remaining authority; use the new route only at the next authorized checkpoint. |

A timeout is not terminal evidence. An uncertain mutation or missing native
identity is an operational gap, not permission to launch another reviewer.
Classify Mulgae as `not-started` only when its native result establishes a preflight or prerequisite failure before any invocation or run was created. An issued invocation with uncertain state remains `active-or-unknown`; a terminal diagnostic run remains terminal. Handle `review_preparation_failed` through the native diagnostic recovery contract. Before first execution, refresh the Brief, source preflight, applicable staged content binding and affected verification without changing the selected arrangement or transmission scope.
Changing route does not reset the goal revision, remediation budget, findings,
or corrected-target confirmation obligation.

## Disputed Native CI and Verdict Escape Hatch

Use this escape hatch ONLY when a **completed** Mulgae run
(`coverage_status=complete`, `publication_status=committed`, complete findings
and requirements reads) has zero unresolved `Valid` `Medium+` findings and zero
open `Needs confirmation` items, yet blocks progression solely because:

- `ci_decision=fail` (`backend-check-result=fail`) was triggered by `High+`
  findings adjudicated in the verified `Evidence Verification Ledger` as
  `Invalid` or `Effective priority: Low`, and/or
- a completion criterion was marked native `partially_met` (mapped to Aquarium
  `unmet`) over unmandated stylistic or future-hardening preferences while
  readable target evidence and due checks satisfy the required outcome.

Never rewrite `backend-check-result=fail` to `pass`, never let `CO` silently
override a native `partially_met` verdict, and never initiate a unilateral
`CO`-driven clean-report rerun (`waive` performs zero rerun; `switch-route` is
a Master-directed next-ordinal checkpoint strictly for native Mulgae CI/verdict
blocks that cannot be settled locally).

### Truthful Escalation Brief and Assurance Trade-Offs

Present a concise **Disputed Native CI / Verdict Escalation Brief** to Master
naming:

1. the Mulgae `review-run-id`;
2. the single verified `Evidence Verification Ledger` (confirmed by the
   independent report-only Evaluator in Podway runs);
3. any disputed `partially_met` criterion row alongside target `path:line` and
   check evidence satisfying its required outcome; and
4. exact assurance trade-offs for Master's choice:
   - **`ordinals 1–3` (`work-unit`) `switch-route`** (`herdr` or
     `subagent-review`): preserves full work-unit independent delegated review
     assurance at the next ordinal;
   - **`ordinal 4+` (`remediation-confirmation`) `switch-route`**: inspects
     only the frozen prior findings, correction delta, and direct regression
     surface ([Bound assessment convergence](#bound-assessment-convergence)),
     providing independent delegated confirmation of the disputed set rather
     than a full work-unit re-review;
   - **`waive`** (`source == "user"` explicit override): removes independent
     delegated review assurance for that checkpoint (`review-waived`).

### Podway v3 In-Group `fix-and-review` Path and Qualification Boundaries

Record the completed Mulgae run honestly at the review Action (`review` in
`task-handler`, `task-record` in `epic-handler`/`epic-squad` Goal,
`epic-record` in `epic-handler`/`epic-squad` Validation, `final-review` in
`epic-validator`) with `review-direction=direction-required` (consuming its
ordinal), complete independent Evaluator assessment (`assess-review` /
`task-assess` / `epic-assess` / `assess-final-review`), and advance through
**`await-direction`** (when Anchor `consumed-review-ordinals <= 3`, which
excludes the run in progress so an initial Group's `ordinal 4` run itself
routes via `await-direction`) or **`budget-exhausted`** (when Anchor
`consumed-review-ordinals >= 4` in a replacement Group) — both converging on
`await-user-direction` / `task-user-direction` / `epic-user-direction`
(`user-direction=fix-and-review`, `scope-unchanged=in-scope`; never `escalate`)
-> `decide-user-direction` / `task-direction-decision` /
`epic-direction-decision` (`fix-and-review`, with `source == "user"` and the
exact next `review_ordinal` whenever `consumed >= 4`). That single Decision
reworks inside the **same Group** to re-enter review at the next ordinal with
**zero intermediate source diff** (required at runtime for `ordinal 5+`, since
Anchor `consumed-review-ordinals` caps at `4` and `ordinal 5+` is admitted only
after a completed in-Group `fix-and-review` Decision).

Podway `v0.2.20` runtime qualification (with zero shipped `v3` YAML edits)
verifies these exact workflow branches:

- **Packaged `epic-handler` (`epic-handler-goal-v3`,
  `epic-handler-validation-v3`) and `epic-squad` (`epic-squad-goal-v3`,
  `epic-squad-validation-v3`):** Qualified for zero-diff next-ordinal
  `switch-route` (`herdr`, `subagent-review`) and `waive` (`waived`) via
  in-Group `fix-and-review` through `task-review-policy-basis` /
  `task-review-policy` (Goal) and `epic-review-policy-basis` /
  `epic-review-policy` (Validation), covering both `ordinal 4 -> ordinal 5`
  via `await-direction` (initial Group with Anchor
  `consumed-review-ordinals <= 3`) and `ordinal 5 -> ordinal 6` via
  `budget-exhausted` (replacement Group with Anchor
  `consumed-review-ordinals == 4` following a prior Master-authorized
  `ordinal 5` disputed Mulgae run). Packaged Base procedures have no replan
  after `stop`, so in-Group `fix-and-review` is their sole Podway `v3` escape
  path.
- **Managed `task-handler` (`aquarium-task-v3`):** Qualified for zero-diff
  next-ordinal in-Group `fix-and-review` mid-session route rebinding across
  `herdr` and `waive` (`waived`, `source == "user"`), including
  `ordinal 4 -> ordinal 5` via `await-direction` with an explicit
  `source == "user"` `review_ordinal=5` grant, **and** for the
  **`ordinals 1–3` `stop -> approve-closeout (replan-requested)` Base replan
  fallback** (`await-user-direction` [`stop`] -> `decide-user-direction`
  [`stop`] -> `return-group-result` [`stopped`] -> Base
  `record-nonachievement` -> `assess-goal` [`not-achieved`] ->
  `record-outcome` [`replan-requested`, `in-scope`] -> `approve-closeout`
  [`replan-requested`] -> Anchor `record-plan`, qualifying `subagent-review`
  in the replacement Group).
- **Managed `epic-validator` (`aquarium-validation-v3`):** Qualified for
  zero-diff next-ordinal in-Group `fix-and-review` route rebinding to
  `subagent-review` (`ordinals 1–3`) **and** for the **`ordinals 1–3`
  `stop -> approve-closeout (replan-requested)` Base replan fallback** to
  Anchor `capture-baseline` (qualifying `waived`, `source == "user"` in the
  replacement Group).
- **Fail-closed boundary (unqualified / unavailable branches):** Keep shipped
  Podway `v3` YAMLs untouched; any workflow or ordinal route-switch or waiver
  branch not proven under Podway `v0.2.20` runtime qualification remains
  unavailable without separate explicit Master re-scoping. Specifically,
  managed `epic-validator` in-Group `waive`, `epic-validator` in-Group
  `herdr`, `epic-validator` `ordinal 4 -> ordinal 5`, managed `task-handler`
  in-Group `subagent-review`, and the reusable `task-goal-control-v3.yaml`
  `task-plan` Base replan anchor are not exercised in the current Podway
  `v0.2.20` runtime qualification matrix and remain unavailable until
  explicitly qualified.

### Standalone Advisory Disputed-CI Note

For standalone `$aquarium:mulgae-review` and direct `$aquarium:task-review`,
keep `backend-check-result=fail` and native criterion rows verbatim, present
the separated `Invalid` / downgraded-`Low` proof (and any disputed
`partially_met` row alongside target `path:line` and check evidence) plus an
**Advisory Disputed-CI Note** naming the exact handler continuation options
above, without mutating files or self-waiving.

## Bound assessment convergence

For Subagent Review, a host wait timeout leaves the same delegations pending. Resume those references through the host while any executor is active or its state is unknown. Recover reports through the recorded handles before treating delivery as lost. Once every expected reviewer is authoritatively settled and native retrieval cannot recover the required result, explicit `resume-current` may authorize one fresh operation with the same expected team for the same target, Brief, model and effort; retain every earlier report and finding, and reuse the unconsumed ordinal. Recheck mutable target identity first. Changed bytes require a refreshed authorized Brief and affected verification, never an assertion that the old review covered them. An embedded restart remains subject to the owning workflow's scope and remaining authority; standalone restart needs explicit authority. Do not silently substitute a provider or reuse successful agents as a replacement for the required fresh team operation.

Assessment budgets are maxima, not rounds to consume. Stop after a clean result or completed local settlement. Within a v3 session, ordinals one through three use work-unit scope with the exact named objective, authority, candidate, work commits or exact candidate content binding, changed paths, artifacts, and verification evidence. Ordinal four uses remediation-confirmation scope and is the last checkpoint authorized by the initial workflow envelope.

Ordinal four and every later checkpoint may inspect only the frozen prior findings, correction commits or exact source delta, invalidated criteria, directly affected callers, contracts and tests, and correction-caused regressions. A remaining finding or completion gap requiring provider reassessment after ordinal four stops for user direction. Each explicit `fix-and-review` choice authorizes one correction and one next-ordinal remediation confirmation. It does not authorize another work-unit assessment or a reusable review loop.

A material objective, requirement, or changed-surface expansion requires an explicitly approved new goal revision. Do not reset ordinals, silently broaden a remediation confirmation, or use unrelated observations to extend the current loop.

For Task checkpoints, `continue-current` requires the effective route to equal
the immediately preceding `complete` or `waived` route. It retains that
checkpoint's consumed ordinal, findings, lineage, and remaining authority, then
assigns the next ordinal to the fresh assessment. Task `resume-current` admits
only an immediately preceding `incomplete` or `failed` operation and retains its
pending ordinal. Goal and Validation use the actual qualified review direction.

Each fresh Goal or validation checkpoint carries the immediately preceding
review route and operation. Its caller-recorded route-binding check must compare
those values with the effective route, requested direction, lifecycle settlement,
findings, ordinal, goal revision, and remaining authority. A `resume-current`
checkpoint fails that check when the effective provider differs from the
immediately preceding unsettled provider; earlier route-change authority cannot
authorize that mismatch.

For `stop`, preserve the prior operation rather than treating the choice as
native cancellation or settlement. If it is active or its terminal state is
unknown, report its identity and last authoritative state, leave it with its
native owner, and end only Aquarium advancement. Cancellation requires separate
explicit authority under that owner's contract. If the operation is terminal,
retain its evidence, consumed ordinal when complete, findings, and dispositions,
then end with an unsuccessful workflow assessment.

## Assess Waived Completion

A waiver removes delegated review only. The coordinator uses the complete Review
Brief, exact target, and evidence already authorized by the workflow. Record
direct findings under coordinator provenance and apply the ordinary finding
disposition contract.

A waived checkpoint supports completion only when every required workflow check
passes, every criterion is `met` or legitimately `not-applicable`, no finding is
valid and unresolved or needs confirmation, every admitted Low finding has a
complete disposition with current local verification, and ordinary lifecycle,
documentation, target, and residue conditions pass. Reports must say `review
waived` and must not claim independent, provider, or delegated review.

## Preserve Findings and Low Settlement

Every route uses the shared finding-disposition contract. A route change or
waiver never erases an earlier finding. A valid Medium-or-higher finding remains blocking until corrected and verified. Ordinary Low dispositions retain their shared contract. Eligible local
corrections settle through the shared composition without a new ordinal; other
corrections require the next authorized provider checkpoint. Preserve the existing bounded correction and confirmation budget.

All routes support the ordinary finite Low dispositions. The promoted
`hardening-deferral` path remains Mulgae-only because it requires exact run and
finding membership, committed publication, a successful findings query, and a
verified schema-specific native target binding. Herdr, Subagent Review, and waiver evidence must
state that no promoted hardening evidence applies; never invent a Mulgae run,
finding identity, capture, publication, query, or target digest.

## Preserve Compatibility and Residency

New Procedure versions may record this route-neutral contract. Existing active
or archived Procedure snapshots keep their declared evidence meanings and are
never migrated or reinterpreted in place.

Runtime and orchestration references remain non-canonical. Do not place backend
run IDs, subagent identities, provider or model names, reports, transcripts, or
waiver execution logs in tracked roadmap or product documentation. A commit
handoff carries bounded provenance and the complete local-settlement composition,
or explicitly states that neither a local-settlement delta nor promoted evidence applies.

## Local correction and incident routing

After native review evidence and independent assessment, use the managed
Group's `local-settle` for bounded corrections. Record `settlement-evidence`,
`local-settlement-authority` and `local-settlement-authority-evidence`.
`assess-local-settle` precedes `decide-local-settle`. Preserve original
priority, negative criteria and consumed ordinal. Verify the exact permitted
delta and no unresolved mandatory obligations. Nonlocal work uses remaining
authority or actual user direction. Review evidence never proves the edited
bytes without applicable current checks.

Neither a settled correction nor an execution incident consumes a provider ordinal. Incidents follow the shared [review contract](review-contract.md#reviewer-instruction-deviations). Backend failure, missing coverage or compromised evidence still uses its native owner; recovery within existing authority does not need a redundant approval. Prior snapshots keep their original Low-only contract.

Current v3 managed Groups keep source identity, actual consistency,
native receipt and caller observation in `review-evidence`. Preserve
`mulgae-live-source-v1` and `mulgae-historical-capture` within the applicable
original native evidence. These receipts do not establish an atomic source
view. Qualify the selected pair for the route and preserve prior evidence
under its original contract.
