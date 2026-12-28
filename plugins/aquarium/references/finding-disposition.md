# Review Finding Disposition

Use this contract whenever Aquarium consumes findings from Mulgae Review, Herdr Review, Subagent Review, or a workflow review waiver. Read [review-intent-contract.md](review-intent-contract.md) when the review carries change or completion intent and [review-routing-contract.md](review-routing-contract.md) when an embedded workflow selects or changes routes. A reviewer or coordinator finding is an advisory hypothesis. The coordinator checks it against the exact reviewed target, repository authority, production callers, persistence and concurrency boundaries, and existing tests before deciding what it means or what happens next.

## Adjudicate before acting

Apply [review strategies](review-strategy-contract.md): establish the applicable
due requirement and concrete impact before assigning blocker status. Optional
hardening and preferences do not create completion gaps.

### Evidence Verification Ledger

Before adjudicating or reporting any reviewer finding (`F1`, `F2`, ...; or
`R<round>-<n>` for repeat follow-ups), construct one read-only
**Evidence Verification Ledger** by directly reading target source bytes
(`path:line` via file reads for live targets, index objects for `staged`, or
Git objects for committed targets), production callers, persistence and
concurrency boundaries, existing tests, and canonical authorities
(`AGENTS.md`, ADRs, specs).

Apply the **Single-Ledger Role Pipeline** so neither Ledger construction nor
remedy benchmarking is duplicated across roles:

- **Standalone reviews (`herdr-review`, `herdr-review-repeat`,
  `subagent-review`, `mulgae-review`, direct `task-review`) and future Wave 4B
  `$aquarium:agent-work`:** The invoking agent directly constructs the single
  read-only `Evidence Verification Ledger` and applies the proportional remedy
  benchmarking tiers below once per verified `Valid` finding (remaining strictly
  report-only on static standalone runs).
- **Embedded multi-role workflows (`epic-handler`, `epic-squad`,
  `epic-validator`, current `task-handler`):**
  1. **Single initial Ledger built by `CO` (skipping remedy benchmarking):**
     `CO` — the accountable owner of `review`, `task-record`, `epic-record`,
     and `final-review` — builds one initial read-only `Evidence Verification
     Ledger`, recording the reviewer's suggested remedy verbatim and
     **skipping** proportional remedy benchmarking during initial Ledger
     construction.
  2. **Independent Evaluator confirmation (auditing the single Ledger, not
     rebuilding it):** The phase's independent report-only non-authoring
     Evaluator confirms or reclassifies that single Ledger against due
     requirements (`aquarium.evaluator-assessment/v3`, zero test/build
     execution, without rebuilding a second Ledger). In `epic-handler` and
     `epic-squad`, as an explicit prose role-assignment convention over the
     unslotted `evaluator` placements (`epic-handler-goal-v3.binding.json`,
     `epic-squad-goal-v3.binding.json`,
     `epic-handler-validation-v3.binding.json`,
     `epic-squad-validation-v3.binding.json`), `TE` (`Task Evaluator`) performs
     Goal `task-assess` (`EE` stays out of routine Task-review rounds and
     re-engages on Task corrections only for changed cross-Task contracts,
     dependencies, downstream premises, Epic scope, or `EE`'s own finding per
     [epic-squad-collaboration.md](epic-squad-collaboration.md#corrections-deferral-and-evidence-applicability)),
     while `EE` (`Epic Evaluator`) performs Validation `epic-assess`
     (`epic-validator`'s cold `Evaluator` performs `assess-final-review`, and
     `task-handler`'s Task `Evaluator` performs `assess-review`).
  3. **Single proportional remedy benchmark, `Needs confirmation` checks, and
     bounded repair (`TO`/`EX`):** Per
     [workflow-roles.md](workflow-roles.md#technical-support-and-failure-intake),
     the assigned `TO` or `EX` owns technical diagnosis, runs the
     **proportional remedy benchmark once** for verified `Valid` items per
     [Benchmark optimal solutions for Valid findings](#benchmark-optimal-solutions-for-valid-findings),
     executes authorized checks to resolve `Needs confirmation` items (or
     factual `SO` / non-author `TO`/`EX` support at evaluator-owned Actions),
     and implements bounded repairs. If diagnosis uncovers new falsifying
     `path:line` or check evidence, `TO`/`EX` returns attributed facts to `CO`
     (and the phase Evaluator when independent judgment is affected) rather
     than self-waiving.
  4. **Product inspection, non-recursive tie-breaking, priority/disposition,
     and Decisions (`CO`):** `CO` retains personal inspection of architecture,
     correctness, maintainability, compatibility, and affected user journeys
     (without redundantly re-reading unchanged helper code), resolves
     disagreements between `TE`/`EE` and `TO`/reviewer from attributed evidence
     (never recursively evaluating an Evaluator report via a second tie-breaker
     Evaluator per
     [ordinary-agent-orchestration.md](ordinary-agent-orchestration.md#roles-and-assessment-boundaries)),
     sets final **effective priority**, `Low` dispositions (`low-*`), and
     `Non-goals` cutoffs, records Podway Decisions, and approves
     `Previous finding responses`.

Do not forward unverified reviewer claims or default lazily to
`Needs confirmation` whenever static read-only inspection settles truth within
the route's `report-only` / `no checks` boundary:

- `Invalid` requires recording positive checkable citation proof in one of
  three forms:
  (a) a falsifying target `path:line` or caller-set/boundary guard `path:line`
      proving the scenario is dead, unreachable, or already enforced;
  (b) an explicit Review Brief `non-goal` or exclusion clause; or
  (c) the exact requirement or contract clause cited by the finding, quoted to
      show it does not require the claimed property (or marks it optional or
      future).
- Genuine small independent future observations that do not affect current
  correctness or acceptance route to `Valid` with `Effective priority: Low` ->
  `low-deferred-feedback` (or `low-todo-candidate` for structural/epic-sized
  future work), rather than `Invalid`.
- `Needs confirmation` requires naming the exact missing runtime or external
  evidence that static inspection cannot settle.

**No-Appeasement Rule:** For an `Invalid` finding, record the checkable
disposition citation and change no code. For a valid `Low` finding routed to
`low-deferred-feedback` or `low-todo-candidate`, record the canonical
future-work entry and change no product code.

This initial-review ledger aligns with [Herdr Review Repeat](herdr-review-repeat.md#disposition-and-evidence-ledger)
so follow-up continuations inherit one unified contract. Record per finding:

| Field | Required content |
| --- | --- |
| Finding ID | Stable `F1`, `F2`, ... (or `R<round>-<n>` for repeat regressions), plus the producer's source ID when supplied |
| Reported severity | Provider's original severity, preserved verbatim |
| Target `path:line` / basis | Exact repository-relative `path:line` (or omitted-requirement location and inspected absence evidence) |
| Inspected evidence | Directly read source, caller, boundary, test, and authority citations |
| Validity | `Valid`, `Invalid`, or `Needs confirmation` |
| Proof / missing check | Positive checkable citation proof (`Invalid`: falsifying/caller-guard `path:line`, explicit Brief `non-goal`/exclusion, or quoted non-mandating clause), exact missing runtime/external check (`Needs confirmation`), or verified impact (`Valid`) |
| Effective priority | `Blocker`, `Critical`, `High`, `Medium`, or `Low` |
| Owner | Current requirement owner |
| Disposition & remedy | Proposed or applied disposition, plus **Recommended Optimal Solution** and rationale for `Valid` findings needing a correction (verbatim reviewer suggestion in `CO`'s initial embedded Ledger until `TO`/`EX` runs proportional remedy benchmarking once; skip benchmarking on code-unchanged deferrals; repeat continuations also carry worker/reviewer consensus statuses; keep an unresolved `Needs confirmation` item explicitly open with its exact missing runtime/external check rather than conflating it with `Disputed (Not Changed)` counter-evidence, and never silently withdraw it) |

### Benchmark optimal solutions for Valid findings

Never blindly copy the reviewer's `smallest remediation`. Preserve the valid
defect when rejecting an excessive or goal-harming remedy, and apply **one** of
three exhaustive proportional tiers **once** per the Single-Ledger Role
Pipeline above (directly by the invoking agent on standalone reviews and future
Wave 4B `$aquarium:agent-work`; by assigned `TO`/`EX` after `CO`'s initial
Ledger and Evaluator confirmation on embedded multi-role runs):

1. **Code-unchanged deferrals (`low-deferred-feedback`, `low-todo-candidate`):**
   Record the canonical future-work entry and **skip remedy benchmarking
   completely**.
2. **Eligible isolated-effect local fixes (`local-verified-fix`,
   `low-self-evident-fix`, `low-bounded-fix` meeting this contract's eligibility
   rules below):** Execute **Step 1** (goal preservation and direct regression
   risk audit) and **Step 3** (1-line **Recommended Optimal Solution**
   rationale), **explicitly skipping Step 2 neighboring-module and shared-helper
   exploration** so bounded local defects close with minimal edits.
3. **All other verified `Valid` findings** (including any finding requiring
   design, module-boundary, shared-interface/schema, cross-file contract,
   security/privacy, data-integrity, migration, or concurrency judgment): Run
   the **full 3-step benchmark**:
   1. Audit the reviewer's suggested fix for goal preservation, regression or
      side-effect risk, and surrounding architectural contracts.
   2. Actively inspect neighboring modules, shared helpers, and established
      repository patterns to check whether a cleaner, more durable, or
      lower-risk alternative exists.
   3. Record the **Recommended Optimal Solution** alongside a concise rationale
      explaining why it improves upon (or confirms) the reviewer's proposal.

For every finding, also record acceptance, partial acceptance or rejection with
reasons and evidence, the actual correction and checks when applied, remaining
disagreement, and effect on the original goal. Carry `Previous finding
responses` (with source finding IDs and canonical statuses) into every
`ordinal 2+` Review Brief (`work-unit` and `remediation-confirmation`) under
[review intent](review-intent-contract.md).

Effective priority records impact; it does not by itself require another review. A valid finding with an established effect on current correctness, acceptance criteria, security, privacy, public API behavior, schema, migration, persistence, lifecycle safety, or required evidence is at least `Medium`. Preserve that priority when its correction qualifies for local settlement below. Invalid findings require no remediation. `Needs confirmation` cannot support completion. Resolve it from existing authorized evidence or checks covered by the owning execution envelope. Otherwise report the exact missing evidence and authority. Confirmation consumes no provider-review round unless the provider review itself runs again.

## Apply the authority envelope

An explicitly selected `$aquarium:subagent-review` route uses three fresh base reviewers and, for UI-related work, one UI/UX specialist for one report-only operation. A direct `$aquarium:task-review`, standalone `$aquarium:mulgae-review`, standalone `$aquarium:herdr-review`, or standalone `$aquarium:subagent-review` is report-only. It does not edit source files, run checks, stage changes, commit, or start another provider review. Reviewer-owned output follows the selected backend's contract. Report adjudicated findings and the exact bounded continuation that would authorize remediation. A separately requested standalone `$aquarium:herdr-review-repeat` may conduct a bounded iterative consensus dialogue (with `staged` follow-up edits or read-only discussion) under [herdr-review-repeat.md](herdr-review-repeat.md), outside Static Review Contract operations and embedded handlers.

An approved `$aquarium:task-handler`, `$aquarium:epic-handler`, or `$aquarium:epic-validator` execution envelope covers in-scope local corrections, affected checks and authorized staging without another user prompt. Report the correction afterward. A necessary provider reassessment uses the same selected route and remaining approved review budget automatically. Changing routes never erases findings or resets that budget. Stop only for effects outside the envelope, a new product or authority choice, unsafe isolation, or a necessary provider reassessment with no remaining grant. Name the uncovered effect or exhausted grant instead of asking for a generic re-review approval.

Confirmation-only authority includes eligible local correction and ordinary Low settlement within the existing effect boundary. Neither consumes another provider ordinal. A finding that needs further independent judgment requires bounded remediation-and-review authority when no approved round remains. Do not accept or defer a current defect.

## Decide whether a correction needs another review

Use `local-verified-fix` when the correction restores an already approved requirement, has an isolated and understood effect, and authorized direct verification can establish the result. Documentation corrections, including an unambiguous missing detail, must follow their existing authority. A simple behavioral correction needs a focused deterministic regression test. File type, diff size and the word "obvious" alone do not establish eligibility.

Read back non-behavioral corrections and run required documentation and integrity checks. Behavioral corrections require a test of the affected behavior and relevant failure paths, plus every affected required check. Reassess invalidated criteria against the final bytes; carry unaffected rows only with a current applicability basis. A previously `unmet` criterion may become `met` through this evidence without another provider operation. A covered local check may resolve an `unverified` row, but missing reviewer coverage, unread original authority or an incomplete operation cannot be replaced by coordinator assertions.

Another review is required when the correction needs a new design, contract, security, privacy, data-integrity, migration or concurrency judgment, or direct verification cannot establish its effect. Keep corrections requiring that judgment in the existing rework path. A mixed issue set uses local settlement only when every current blocking obligation can be resolved locally. Otherwise remediate within existing authority and review the affected surface under the applicable assessment kind.

After an admitted completed review and its independent assessment, use the
managed Task, Goal or Validation Group's `local-settle` for eligible bounded
corrections. In `settlement-evidence` bind the original requirements, reviewed
target, source findings and negative criteria, finite correction set, exact
delta and current checks. Keep actual Low dispositions and other local
corrections distinguishable. Preserve the original reviewed bytes and say when
the review predates the correction.

Record the live `local-settlement-authority` and pin its exact candidate and
retained review history in `local-settlement-authority-evidence`. `correction-authorized` requires unused
applicable authority. Use `direction-required` when authority is exhausted or
unresolved. Independent `assess-local-settle` verifies the results before
`decide-local-settle` selects the declared disposition. Nonlocal blockers and
missing mandatory evidence keep their authorized owner routes. Local settlement
preserves the final independent assessment of the corrected candidate against
the original applicable criteria and the actual final user acceptance.

## Remediate by effective priority

A valid `Blocker`, `Critical`, `High`, or `Medium` finding must be corrected and verified. Settle an eligible `local-verified-fix` without another provider review. Otherwise assess the corrected target again using the same route, reviewer configuration, purpose and approved source scope. Native storage, transport and mandatory backend checks remain backend-owned; a local correction cannot turn a failing native CI result into a passing result.

Classify a valid `Low` finding into exactly one disposition:

1. `low-self-evident-fix`: Documentation-only or self-evident non-behavioral correction. Apply it, read it back, run required documentation checks and `git --no-pager diff --check`, then continue without product tests or another provider review.
2. `low-bounded-fix`: Small behavioral correction that needs proof. Apply it and run a focused deterministic test plus required integrity checks, then continue without another provider review.
3. `low-deferred-feedback`: Small independent future risk that does not affect current correctness or acceptance. Add it to the repository's canonical deferred-feedback owner with impact or reason and a concrete re-entry condition, then continue.
4. `low-todo-candidate`: Structural or epic-sized future work. Add a candidate to the canonical TODO owner. Roadmap adoption and a roadmap ID require separate authorization.

If no canonical deferred-feedback or TODO owner exists, report the proposed entry and obtain approval before creating one. Never use a Low disposition to postpone work required for current correctness or acceptance; reprioritize that finding to at least `Medium`.

## Settle one finite Low set

Keep the source review facts separate from settlement state. Preserve the
selected route, authoritative completed operation or waiver assessment, review
evidence reference, reviewed target, finding identities and provenance, and
reported severities. Mulgae additionally preserves its original root and
effective result identity. Freeze the complete admitted set of eligible Low
findings for the current work-unit and goal revision. Track effective priority,
disposition, pending disposition count, current blocker count, final target,
local verification, and coverage relationship independently. Historical Low
counts never decrease merely because their required work is complete.

Enter ordinary Low settlement only after the selected route has an authoritative
completed operation or waiver assessment under the workflow review routing
contract, every route-specific prerequisite is satisfied, required workflow
verification passes, no finding needs confirmation, and no current blocker or
effective Medium-or-higher finding remains. Mulgae additionally requires its
complete findings query, coverage, committed publication, and CI evidence. The
admitted completion assessment must also have zero `unmet` and zero `unverified`
criteria. Bind each finding by route, review evidence reference, source identity,
and reviewer or coordinator provenance. Retain separate namespaces for direct
audit findings and waiver-assessment findings. Do not collapse findings because
their prose is similar.

Settlement completes only when every frozen finding has exactly one supported
disposition, every required local check passes on the actual final target, the
pending Low disposition, local correction and current blocker counts are zero, and the reviewed basis
plus exact permitted delta accounts for the final target. The settlement record
must carry the criterion-level completion summary and its zero unmet and unverified
counts; it may not depend on a parallel source record that could later diverge. A failed or inconclusive
local check, unavailable owner, changed requirement, unrelated delta, or repeated
unchanged disposition is a specific incomplete state. Route it to its owner or
wait; do not start another review to create a cleaner report.

The complete local-settlement composition, including ordinary Low settlement, carries the selected route, exact
reviewed, waived, or audited basis and its authoritative evidence reference,
route-specific native identities when applicable, finding provenance, the frozen
eligible finding IDs, original effective priorities and supported dispositions,
before and after target identities, the exact permitted local delta, required
local checks and current outcomes, zero pending Low dispositions, local corrections
and current blockers, the current completion summary with zero unmet and unverified
counts, and the coverage relationship. A handoff must carry that composition or state explicitly that no
accepted local delta applies. Preserve the source review's original criterion rows separately from the current settlement assessment. The local path may resolve affected criteria in the current settlement assessment; ordinary Low-only settlement carries unaffected source rows unchanged.
Invalid findings retain their adjudication but do not require a Low remediation
disposition.

Before dispatching a new provider operation, reconstruct the work unit, goal
revision, assessment kind, candidate, previous result and original-root lineage,
pending invocation, remaining review authority, and independent reason for the
pass. Do not dispatch or request approval when the only reason is eligible local settlement, a completed
disposition, or its verified target delta. Resume an exact pending
native invocation through its owning skill. Review budgets are maxima, not rounds
that must be consumed. The first three completed assessments may evaluate the exact
named work unit. Ordinal four and later assess only the frozen correction set and
its direct regression surface. A goal revision or context label alone does not
reset consumed review authority. Only an explicitly approved new goal scope or
one bounded additional remediation confirmation creates authority, with prior
lineage preserved.

## Preserve candidate and staging integrity

Any correction makes prior verification for affected behavior stale. Run the checks required by the disposition. When no provider re-review is required, record that the preceding review predates the corrected bytes and do not call the correction review-covered.

The accepted final target may contain only the reviewed basis, the exact authorized
and locally verified settlement delta, an already-authorized lifecycle-only delta,
and an independently validated promoted-evidence projection when required. Reject
stale, ambiguous, failed, or additional changes instead of broadening the local
settlement boundary.

For a staged target, an approved remediation envelope includes modifying and exactly restaging already staged affected paths. Do not add a previously unstaged correction path, disturb unrelated index entries, or commit. A canonical deferred-feedback or TODO owner required by a Low disposition is separate post-review disposition output: add and stage that owner only when the remediation envelope already covers it, report it outside the reviewed target, and record that the review predates it; otherwise obtain authority first. Verify the resulting staged candidate and its separation from unrelated work. For `head`, `commit`, or `range`, never alter the original Git objects; create a separately authorized corrected candidate representation or stop when the workflow has no such authority. Never switch backend or source scope silently.

## Report the outcome

### Valid-first curated user report order

Present standalone user-facing review reports in this valid-first order (while
preserving all route-specific sections and embedded handoff fields):

1. Goal-first verdict and verification status (`met`, `partly met`,
   `unverified`, or `blocked`), including whether whole-work-unit completion
   was assessed, surfacing directly next to the top-line verdict the **count of
   reviewer-reported `Medium+` findings rejected (`Invalid`) or downgraded to
   `Low`**.
2. **Verified Valid Findings & Recommended Optimal Solutions**, ordered by
   effective priority (`Blocker` -> `Low`), pairing verified root-cause
   evidence with the proportional-tier remedy and rationale (full 3-step
   benchmark, 1-line local-fix rationale skipping Step 2, or skipped-benchmark
   deferral note).
3. `Needs confirmation` items naming the exact missing runtime or external check
   that static inspection cannot settle.
4. **Rejected (`Invalid`) Findings Summary**, separated below valid items with
   concise falsifying `path:line` or authority proof (never interleaved with or
   leading ahead of valid findings).
5. Route-specific lifecycle, provenance, handle/continuation metadata, skipped
   checks or limitations, and embedded route-neutral handoff fields
   (`review-operation`, `review-evidence-reference`, `backend-check-result`
   when applicable, and `rejected count`).

Return counts by reported severity, effective priority, validity, and disposition. For each valid or confirmation-needed finding, include its source ID and exact path when the producer supplies them, reported severity, effective priority, owner, disposition, verification state, whether the last provider review predates the current bytes, and any missing authority. For omitted implementation, preserve the requirement identity, expected location, and inspected absence evidence instead of fabricating a producer ID or path. A technical `APPROVE` requires no unresolved valid or confirmation-needed finding and an authoritative backend lifecycle result. Completion additionally requires the separate criterion assessment defined by the review-intent contract; neither result substitutes for the other.
