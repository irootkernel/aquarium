# Workflow review routing

This specification describes the selectable routing contract delivered by
`EPIC-016` and updated by `EPIC-020` and `EPIC-025`. The shared
[workflow review routing contract](../../plugins/aquarium/references/review-routing-contract.md)
defines route selection, evidence, switching, waiver, and Low-settlement
semantics for Task delivery, Epic member delivery, whole-Epic review, and cold
validation. The managed Procedures record route-specific recovery
evidence; provider dispatch and report wording still require observed-agent
acceptance.

Under [ADR-0019](../architecture-decision-records/0019-single-herdr-core-runtime-and-c-prefix-agent-panes.md),
legacy `herdr-tui`, `dev-herdr`, and `herdr-migration.md` are retired. Prior
source identity, native validity, handler compatibility and route membership
remain distinct. An active or uncertain legacy executor blocks a replacement
review until its owner establishes safe state; the current package never invokes
Orca or `herdr-tui` to settle it. Completed evidence keeps its provenance,
findings and consumed ordinals, while an incomplete checkpoint keeps its pending
ordinal. Source updates affect only successors, and a snapshot that cannot
record a required decision takes its supported stop and separately authorized
lifecycle path.

## Purpose and authority

Completion review and review execution are separate concerns. A workflow may
require review evidence without requiring one particular backend. Aquarium will
recommend Mulgae for small bounded work, Subagent Review for medium work,
and Herdr for large or consequential work, adjusted for difficulty, impact and
uncertainty. The user selects through existing plan or envelope approval;
explicit choices and waivers retain their authority.

The selected route owns its native execution, storage, recovery, and lifecycle.
Aquarium owns route selection, the Review Brief, local adjudication, completion
assessment, review budgets, and the decision to advance or stop. A route does not
inherit another backend's guarantees.

The workflow plan or validation envelope records the effective review policy.
Repository instructions and higher-priority authority may require a narrower
choice. Aquarium will not create repository-local or user-global state for a
preferred route.

## Routes

| Route | Availability and behavior |
| --- | --- |
| `mulgae` | Economical specialist review, the starting recommendation for small bounded work. It owns live-source admission, selected-role execution, atomic `manifest.json` publication (`v7`/`v4`/`v5`), live selective resume (`--resume-run` / `resume_run_id`), findings, CI and retention under the Mulgae contract. A new root after terminal failure requires explicit authority; verified supported composites remain readable under their original lineage. Unrecognized pre-`v7`/`v4` or retired-provider run directories are omitted from `runs list` (`omitted_count`), fail closed on direct reads and exports (pre-`v0.1.29` `retired_provider_artifact` readers removed), and stay protected as `corrupt` in `mulgae clean` (`DF-038`). |
| `herdr` | Requires an explicitly selected reviewer and a Herdr-supported target. The single `herdr-core` (`hc`) runtime (`ADR-0019`) supervises one fresh main reviewer (`c-rev-<id>` <-> `[C] rev-<id>`). The main uses multiple native subagents (or `--parent` `c-rev-<id>-<seat>` terminals) and adds UI expertise when applicable. Admission requires actual team reports, submission/activity correlation and the complete synthesis. |
| `subagent-review` | Requires explicit selection and three fresh base host reviewers, plus one UI/UX specialist for UI-related work. The expected team reviews one target and Brief; Aquarium aggregates their reports. |
| `waived` | Launches no delegated reviewer. The coordinator performs the required criterion assessment from current authorized evidence and records `review waived`, its authority, reason, and assurance limitation. |

Subagent Review uses similar-capability reviewers in the Coordinator's active
supported host harness (AGY `research` subagents, Claude `aquarium:subagent-reviewer`,
Codex native subagents, or ZCode built-in `Agent`). A future Dolgorae review
would have a separate route and admission contract.

## Route-differentiated prompt delivery and smoke checks

Proportional review guardrails preserve each route's distinct topology and
strength instead of flattening all three routes into one template:

- **`mulgae`:** Delivers one single-line (`\x00`/`\r`/`\n`-free) `<= 500`-byte
  `LintObjective`-safe Brief focus clause (`change` `449` B or `completion`
  `465` B) honoring `live-review/common.v1.txt` focus-only scope without prompt
  meta-instruction overrides, and sanitizes `Previous finding responses`
  excerpts in double quotes `"..."` (stripping or replacing internal `"` and
  never starting an excerpt with `'`).
- **`subagent-review`:** Uses an explicit include-in-every-prompt directive in
  [`subagent-review/SKILL.md`](../../plugins/aquarium/skills/subagent-review/SKILL.md)
  across AGY (`research`), Codex, and ZCode (`Agent`), paired with a single
  static copy in Claude Code's
  [`hosts/claude/agents/subagent-reviewer.md`](../../plugins/aquarium/hosts/claude/agents/subagent-reviewer.md)
  without duplication, delivering the canonical Reviewer Reporting & Re-Review
  Block, `change`/`completion` stopping rules, Zero-Finding Legitimacy, and
  fresh-reviewer `Previous finding responses` evaluation.
- **`herdr-review` and `herdr-review-repeat`:** Embeds the canonical reporting
  and fresh conditional re-review rules directly in
  [`herdr-review/SKILL.md`](../../plugins/aquarium/skills/herdr-review/SKILL.md#prompt-and-supervise)
  (`## Prompt and supervise`; detailed target-selection, admission, ledger, and
  reporting procedures live in
  [`skills/herdr-review/references/target-and-reporting.md`](../../plugins/aquarium/skills/herdr-review/references/target-and-reporting.md)),
  requires the main reviewer to forward those rule bullets alongside the Brief
  to every native child subagent, carries `Previous finding responses` on
  `ordinal 2+` continuations, and extends
  [`herdr-review-repeat.md`](../../plugins/aquarium/references/herdr-review-repeat.md)
  with a retained-reviewer `No stubbornness` over-reach and
  unmandated-preference self-check plus clean non-edit status boundaries.

During development, contract behavior is checked with bounded local `/tmp`
2-fixture smoke checks across `subagent-review` and `herdr-review` (one recall
fixture pairing an un-specced wrong-result bug with a cross-file Markdown
contract contradiction/omission, and one noise-and-rebuttal fixture pairing
caller-guarded internal helpers with `Previous finding responses` containing
one valid `non-goal`/caller-guard rebuttal and one wrong rebuttal on a real
bug; see [qualifying-herdr-review.md](../implementation-tips/qualifying-herdr-review.md#developer-time-local-smoke-checks-non-release))
plus the paired Tier-2 `/tmp` `mulgae` dev-binary E2E check
([qualifying-herdr-review.md](../implementation-tips/qualifying-herdr-review.md#paired-mulgae-dev-binary-e2e-s1-and-s2),
originally qualified in [`INIT-002`](../initiatives/README.md#registry): `S1`
execution-free `--preflight` admission and quote sanitization; `S2`
session-scoped CLI `PATH` 2-fixture recall/noise/rebuttal verification against
an isolated `HAEPARI_HOME` with the declared live-provider operator-home
exception — running live `S2` under real `~/.mulgae/home` and host provider
credentials strictly under Master's explicit execution-time live-provider
authorization — plus negative, absence, busy, incompatibility, and teardown
checks). These developer-time `/tmp` smoke checks do not replace UTM macOS VM
release qualification at host baseline and leave host `~/.local/bin/mulgae`,
`$use-mulgae`, MCP configs, `~/.haepari*`, `~/.aquarium/status.yaml`, tracked
`.mulgae/config.yaml`, and Aquarium's `mulgae >= v0.1.29` floor untouched.

## Selection and authorization

Aquarium v0.1.20 replaces `independent-review` with `subagent-review` without an
alias. The [retirement contract](../../plugins/aquarium/references/review-routing-contract.md#retire-the-independent-review-name)
preserves historical evidence and exact snapshots while refusing retired-route
dispatch and automatic reinterpretation. The same boundary applies to canonical
and qualified adaptive definitions.

One route is selected for the workflow during plan or validation-envelope
approval. That choice remains the default for every later assessment checkpoint.
Herdr selection records the reviewer kind in the selection summary and carries
any requested native model and effort in the Review Brief. Apply the
[shared runtime selector](../../plugins/aquarium/references/herdr-supervision.md#select-a-runtime-for-new-work)
for a new operation. Keep Herdr as the selected route on `herdr-core` and use
the recorded `{endpoint, terminal, occupant}` handle for recovery. A linked
Squad Channel checkpoint requires `adapter: "herdr-core"` after preflight
verifies the approved binding. Hold before launch or Brief transmission on an
unsupported, legacy `herdr-tui`, or mismatched binding. Each delegated route
records its source scope and transmission boundary. Selecting `waived` records
the target, the explicit waiver, its reason, and the resulting assurance limitation.

A Task follow-up checkpoint on the same route uses `continue-current` after an
exact `complete` or `waived` operation. It preserves the completed ordinal,
finding lineage, and correction authority, then consumes the next ordinal for
the fresh assessment. Task `resume-current` is reserved for an `incomplete` or
`failed` operation that has not consumed an ordinal. Goal and Validation follow their qualified `review-direction` mappings.

When no route is already selected, Aquarium recommends under the
[strategy contract](../../plugins/aquarium/references/review-strategy-contract.md)
and records the user's choice in the existing approval. If the selected route
is unavailable or cannot represent the target, the workflow stops before another
provider call and asks the user to choose one of these actions:

- resume the current invocation or supported publication reconciliation, or repeat preflight and first execution under the unused review grant when native evidence establishes that no invocation or run started;
- explicitly authorize one fresh same-route Mulgae review after terminal incomplete/failed settlement, preserving the pending ordinal and findings;
- switch to one supported route;
- waive delegated review; or
- stop the workflow.

Aquarium never applies an automatic fallback chain. A bounded route change does
not reopen the complete implementation plan when the requirements, candidate,
and effect boundary remain unchanged. A changed source scope, new transmission,
different requirement set, or wider repository effect requires the approval
owned by that change.

## Target eligibility

Each route keeps its native target vocabulary. Route selection cannot silently
stage files, commit work, copy a checkout, broaden the source scope, or include
unrelated changes.

Task delivery may use Herdr's `staged` target only when the complete task candidate
can be isolated from unrelated index entries. Epic completion and cold validation
may use an exact `HEAD`, commit, or range target when the candidate is committed.
An unsupported `workspace` or `dirty` target makes Herdr unavailable for that
checkpoint. Subagent Review receives the exact bounded candidate that the host can
present without inventing backend guarantees. Mulgae retains its current target
rules.

The owning handler prepares the complete staged Task candidate under approved
staging authority before delegating Herdr review. It includes new files and
documentation, preserves unrelated index entries, and stops when they prevent
safe isolation. Report-only review does not prepare the index.

## Common evidence

The reviewer-to-handler report contract applies to
[Task Review](../../plugins/aquarium/skills/task-review/SKILL.md),
[Herdr Review](../../plugins/aquarium/skills/herdr-review/SKILL.md),
[Subagent Review](../../plugins/aquarium/skills/subagent-review/SKILL.md), the
[review contract](../../plugins/aquarium/references/review-contract.md), and
[Herdr supervision](../../plugins/aquarium/references/herdr-supervision.md).
These are report fields. The [routing contract](../../plugins/aquarium/references/review-routing-contract.md#record-route-neutral-evidence)
defines how the handler verifies their original receipts and maps them to the
selected v3 Group.

| Report field | Meaning |
| --- | --- |
| `review-route` | `mulgae`, `herdr`, `subagent-review`, or `waived`. |
| `assessment-ordinal` | Positive ordinal consumed by a completed delegated review or waiver assessment, continuous across all retained Groups and goal revisions of the same session. |
| `assessment-kind` | `work-unit` for ordinals one through three, `remediation-confirmation` for ordinal four or an explicitly authorized later checkpoint. Retain the intended kind on failure. |
| `review-operation` | `complete`, `incomplete`, `failed`, or `waived`. |
| `review-evidence-reference` | Bounded native run, lifecycle, delegation, or waiver evidence needed to recover the checkpoint. |
| `backend-check-result` | `pass`, `fail`, or `not-provided`. Workflow verification remains a separate requirement. |
| `assessment-provenance` | Actual reviewer evidence for delegated routes, or `coordinator-waiver` for a waiver. Before native dispatch, record only the established preflight basis. |
| `waiver-summary` | Required only for `waived`. Records authority, target, reason, and assurance limitation. |

| Completed route and operation | Required evidence |
| --- | --- |
| `mulgae` and `complete` | Exact live-source root or verified historical composite, reviewer provenance, committed publication, complete coverage, a successful findings query, and `backend-check-result` of `pass` or `fail`. |
| `herdr` and `complete` | Fresh requested identity, correlated submission and activity, exact target and Brief, every expected child report and the main synthesis, the original adapter-bound handle and owned-resource disposition, reviewer provenance, and `backend-check-result=not-provided`. Include UI coverage when applicable. A missing required child report leaves the operation incomplete. |
| `subagent-review` and `complete` | Completed delegations for all three base reviewers and the UI specialist when applicable, one exact target and Brief, required criterion evidence, reviewer provenance, and `backend-check-result=not-provided`. The team consumes one ordinal. |
| `waived` and `waived` | Explicit waiver authority, `assessment-provenance=coordinator-waiver`, a complete `waiver-summary`, and `backend-check-result=not-provided`. |

Only delegated routes admit `incomplete` or `failed`. Keep the actual
provenance, every issued native reference and, for Mulgae, the observed CI
result. Mulgae may use `not-provided` on these operations only when no
authoritative CI result exists. Herdr and Subagent Review use `not-provided`.
The `waived` route permits only `review-operation=waived`, and
`coordinator-waiver` is exclusive to that route.

If preflight or a prerequisite authoritatively fails before any native identity
is issued, use a bounded preflight-failure record as `review-evidence-reference`.
Record the selected route, exact target and Brief, failed prerequisite and
observed outcome, and any actual supporting references. An uncertain native
outcome remains uncertain. Incomplete and failed attempts establish no
completion and consume no ordinal. Continuing or switching after completion
uses the next ordinal and preserves prior evidence and findings.

In the managed Task, Goal and Validation Groups, `review-evidence` pins the
original report evidence to the exact attempt, candidate, route, operation and
ordinal. Preserve the other report fields with their original provenance.
`review-summary` captures the bounded target, outcome, backend check, and
material gaps or waiver limits. `review-ordinal` carries the completed report's
`assessment-ordinal` after reconciliation against the retained session history.
Use the selected pair's qualified mapping and `review-route-binding-check`.
Keep `review-direction`, independent Evaluator facts, finding dispositions and
workflow verification separate from native provider status.

The initial workflow envelope permits at most three `work-unit` assessments and
one `remediation-confirmation`, but a clean or locally settled result ends the
sequence early. Each work-unit brief identifies the named Task, Epic, or explicit
objective, its requirements and authorities, the exact candidate, relevant work
or correction commits, changed paths and artifacts, verification evidence,
excluded state, and `Previous finding responses` on `ordinal 2–3` continuations.
This package is the review boundary; Aquarium does not leave the target implicit
or invite a repository-wide audit.

Ordinal four and any later checkpoint inspect only the frozen prior finding
IDs, `Previous finding responses`, correction commits or exact source delta,
invalidated criteria, directly affected callers, contracts and tests, and
regressions caused by the correction.
If work requiring another provider assessment remains after ordinal
four, the workflow stops for user direction. Each explicit `fix-and-review`
choice authorizes one correction and one next-ordinal remediation confirmation.
A broader objective, requirement set, or changed surface requires an approved
new goal revision.

Backend readiness is conditional. A Mulgae installation, skill, CLI, or project
MCP gap blocks only the Mulgae route. Herdr readiness blocks only Herdr. Missing
host delegation blocks only `subagent-review`. The workflow must still report the
selected route's exact prerequisite failure.

For current v3 execution, qualify the selected Base, Group and review route
independently of other library entries. Carry `consumed-review-ordinals` and
`remaining-review-authority` through the Anchor on replan. Verify the 3+1
budget from scoped attempts and Group history. Native review output is
evidence. An independent Evaluator owns technical judgment and the
Coordinator checks pre-rework scope and remaining authority separately.

Podway readiness also depends on the selected route in the exact Procedure
snapshot. The setup inspector reports `review_route_readiness` for current routes,
but routine session admission checks the installed Procedure declarations directly
after native and handler-contract checks. General readiness alone cannot admit a
route absent from a prior-canonical snapshot. Active sessions retain their own
declarations and evidence. A retired `native-codex` checkpoint takes an explicit
failed-prerequisite disposition,
supported route change or waiver, or stop and successor; it never dispatches the
retired reviewer or relabels Subagent Review evidence.

Host wait timeouts leave Subagent Review delegations pending. Resume the
same references until every agent has an authoritative terminal state. Explicit
`resume-current` after a settled incomplete operation may start a fresh group
with the same target, Brief, model and effort, preserving earlier reports and
the pending ordinal. Herdr observer timeout recovery uses the original adapter
and native operation under [Herdr supervision](../../plugins/aquarium/references/herdr-supervision.md).
Aquarium adds no deadline or retry cap. Both routes report reviewer
violations separately and withhold a final verdict when target integrity,
identity, source scope, coverage, or lifecycle evidence is compromised or unknown.

## Native evidence-dependent deferral

All routes support the ordinary Low dispositions in the shared finding contract.
A Low finding may receive a self-evident fix, a bounded fix, a canonical
deferred-feedback entry, or a TODO candidate when it meets that disposition's
requirements.

The member-task `hardening-deferral` promotion path has stronger evidence needs.
It requires an exact Mulgae run and finding membership, committed publication,
a successful findings query, and a verified schema-specific native target binding
that matches the promoted manifest: a v1 content digest, or a v2 preflight identity
whose recomputed metadata digest matches the completed run, with scope-derived
consistency and the caller source-consistency observation. Only Mulgae supplies
that contract in this epic.

Herdr, Subagent Review, and `waived` must not invent a Mulgae run, finding ID,
capture, or target digest. Their Low findings use the ordinary dispositions. If
a downstream requirement specifically needs promoted native evidence and no
selected route can provide it, the workflow reports an evidence gap and stops.
It does not launch Mulgae automatically. Another backend may support promotion
only after a later contract defines and verifies equivalent producer evidence.

## Waiver and completion

`waived` removes delegated review, not verification or acceptance. The
coordinator must assess the same Review Brief and every applicable completion
criterion against the exact current target. It may use only evidence already
authorized by the workflow. It records direct findings under coordinator
provenance and applies the shared finding-disposition rules.

A waived workflow may reach its successful roadmap state only when:

- every required workflow check has current passing evidence;
- every criterion is `met` or legitimately `not-applicable`;
- no finding remains valid and unresolved or needs confirmation;
- every admitted Low finding has a complete disposition and passing local
  verification; and
- all ordinary lifecycle, target, documentation, and residue conditions pass.

Reports must say `review waived`. They must not call the result independently
reviewed, provider-reviewed, or a clean delegated review.

A route change or waiver never erases an earlier finding. A valid Medium-or-higher finding must still be corrected and verified. Ordinary Low dispositions retain their shared contract. Eligible corrections use
local settlement; other corrected targets receive the next authorized delegated
review or waiver assessment under the
current review scope and carried ordinal budget. The existing bounded rework policy still applies,
including fresh user direction when its authority is exhausted.

A blocker first discovered during Low settlement retains its current target and
source finding identity and enters the applicable rework-authority gate. Task
phase ownership comes from a fresh correction record; the original review
counts remain historical evidence. Implementation re-entry records the native rework cause before
work resumes. A completed Low delta composes with its reviewed basis and local
checks without consuming another assessment.

Validation corrects an admitted audit or review blocker before its next audit
and provider assessment. The original envelope refreshes the complete Epic audit
before work-unit assessments one through three. After the third assessment, or
under a separate one-shot correction grant, it confirms only the frozen
correction set and direct regression surface. Current audit evidence remains
separate from stale attempts and provider findings.

## Recovery and compatibility

Preserve recorded Mulgae dispositions and ordinals when an unrecognized pre-`v7`/`v4` or retired-provider run read is refused (pre-`v0.1.29` `retired_provider_artifact` readers were removed in `v0.1.29`; such directories are omitted from `runs list` as `omitted_count` and protected as `corrupt` in `mulgae clean`), leaving the dependent evidence unavailable even after shared configuration migration. Supported history remains usable through receipt-bound reads. `mulgae clean` retains its separate native cleanup authority.

The effective route, prior operations, evidence references, assessment ordinals,
findings, and remaining authority are part of workflow recovery. Selecting a
different route records user intent; it does not prove that the prior operation
is safe to leave.

| Prior operation state | Route-change behavior |
| --- | --- |
| No execution started because preflight or a prerequisite failed | Apply the explicit route change or waiver immediately. |
| Active or terminal state unknown | Record the requested change, but start no reviewer and permit no successful closeout. Resume, await, explicitly cancel when authorized, and reconcile through the native owner first. |
| Terminal failed or incomplete | Complete required native settlement and preserve available evidence. Then apply the explicit route change without consuming an assessment ordinal. |
| Terminal complete | Preserve the consumed ordinal, findings, dispositions, and authority. Apply the new route at the next authorized checkpoint. |

An observer timeout does not make an operation terminal. An active or uncertain
Mulgae invocation remains with `$use-mulgae`; an active or unproven Herdr reviewer
remains with the same native Herdr operation. When no exact identity or native evidence can
resolve an uncertain mutation, the workflow stops with an operational gap rather
than launching another reviewer or closing through a waiver.

Pre-routing Procedure snapshots keep their immutable Mulgae-only meaning.
Admitted selectable-routing snapshots keep the exact routes, fields, and graph
semantics recorded by their own version. Aquarium does not rewrite either kind
of evidence, reinterpret a Mulgae run field as another backend, or migrate an
active session in place. A workflow that needs a newer contract uses the
supported terminal and successor-session path.

## Disputed Native CI and Verdict Escape Hatch

This escape hatch applies only when a **completed** Mulgae run
(`coverage_status=complete`, `publication_status=committed`, complete findings
and requirements reads) has zero unresolved `Valid` `Medium+` findings and zero
open `Needs confirmation` items, yet blocks progression solely because
`ci_decision=fail` (`backend-check-result=fail`) was triggered by `High+`
findings adjudicated in the verified `Evidence Verification Ledger` as `Invalid`
or `Effective priority: Low`, and/or a completion criterion was marked native
`partially_met` (mapped to Aquarium `unmet`) over unmandated stylistic or
future-hardening preferences while readable target `path:line` and check
evidence satisfy the required outcome.

Never rewrite `backend-check-result=fail` to `pass`, never let `CO` silently
override a native `partially_met` verdict, and never initiate a unilateral
`CO`-driven clean-report rerun: `waive` performs zero rerun, and `switch-route`
is a Master-directed next-ordinal checkpoint used strictly when a native Mulgae
CI or verdict block cannot be settled locally.

### Escalation brief and assurance trade-offs

Present a concise **Disputed Native CI / Verdict Escalation Brief** to Master
containing:

1. the Mulgae `review-run-id`;
2. the single verified `Evidence Verification Ledger` (confirmed by the
   independent report-only Evaluator in Podway runs);
3. any disputed `partially_met` criterion row alongside target `path:line` and
   check evidence satisfying its required outcome; and
4. exact assurance trade-offs:
   - **`ordinals 1–3` (`work-unit`) `switch-route`** (`herdr` or
     `subagent-review`): preserves full work-unit independent delegated review
     assurance at the next ordinal;
   - **`ordinal 4+` (`remediation-confirmation`) `switch-route`**: inspects
     only the frozen prior findings, correction delta, and direct regression
     surface, providing independent delegated confirmation of the disputed set
     rather than a full work-unit re-review;
   - **`waive`** (`source == "user"` explicit override): removes independent
     delegated review assurance for that checkpoint (`review-waived`).

For standalone `$aquarium:mulgae-review` and direct `$aquarium:task-review`,
keep `backend-check-result=fail` and native criterion rows verbatim and present
the separated `Invalid` / downgraded-`Low` proof (plus any disputed
`partially_met` row with target `path:line` and check evidence) alongside an
**Advisory Disputed-CI Note** naming the exact handler continuation options
without mutating files or self-waiving.

### Podway v3 qualification matrix and fail-closed boundary

Record the completed Mulgae run honestly at the review Action with
`review-direction=direction-required` (consuming its ordinal), complete
independent Evaluator assessment, and advance through `await-direction` (Anchor
`consumed-review-ordinals <= 3`) or `budget-exhausted` (Anchor
`consumed-review-ordinals >= 4`) to Master's `fix-and-review` Decision
(`source == "user"`, supplying the exact next `review_ordinal` when
`consumed >= 4`) to rework inside the same Group with **zero intermediate
source diff**. Podway `v0.2.20` runtime qualification (with zero shipped `v3`
YAML edits) establishes these exact qualified and unavailable branches:

- **Packaged `epic-handler` (`epic-handler-goal-v3`,
  `epic-handler-validation-v3`) and `epic-squad` (`epic-squad-goal-v3`,
  `epic-squad-validation-v3`):** Qualified for in-Group `fix-and-review`
  zero-diff next-ordinal `switch-route` (`herdr`, `subagent-review`) and
  `waived` across both `ordinal 4 -> ordinal 5` (`await-direction`, Anchor
  `consumed-review-ordinals <= 3`) and `ordinal 5 -> ordinal 6`
  (`budget-exhausted`, Anchor `consumed-review-ordinals == 4`). Packaged Base
  procedures have no replan after `stop`, so in-Group `fix-and-review` is their
  sole Podway `v3` escape path.
- **Managed `task-handler` (`aquarium-task-v3`):** Qualified for in-Group
  `fix-and-review` (`herdr`, `waived` [`source == "user"`], including
  `ordinal 4 -> ordinal 5` via `await-direction` with explicit
  `review_ordinal=5`) and for the `ordinals 1–3` `stop -> approve-closeout
  (replan-requested)` Base replan fallback to Anchor `record-plan`
  (`subagent-review`).
- **Managed `epic-validator` (`aquarium-validation-v3`):** Qualified for
  in-Group `fix-and-review` (`subagent-review`, `ordinals 1–3`) and for the
  `ordinals 1–3` `stop -> approve-closeout (replan-requested)` Base replan
  fallback to Anchor `capture-baseline` (`waived`, `source == "user"`).
- **Five unexercised / fail-closed unavailable branches:** Shipped Podway `v3`
  YAMLs stay untouched; the five branches not exercised in the current Podway
  `v0.2.20` runtime qualification matrix remain unavailable without separate
  explicit qualification or Master re-scoping: (1) managed `epic-validator`
  in-Group `waive`, (2) `epic-validator` in-Group `herdr`, (3) `epic-validator`
  `ordinal 4 -> ordinal 5`, (4) managed `task-handler` in-Group
  `subagent-review`, and (5) the reusable `task-goal-control-v3.yaml`
  `task-plan` Base replan anchor.

## Non-goals

Current routing does not add automatic fallback, create a persistent route
preference, make route guarantees equivalent, or weaken required verification.
Historical `native-codex` Procedure snapshots retain their original meaning;
new checkpoints select `subagent-review` only in a snapshot that supports it.

## Local corrections and compatibility

Managed v3 Groups use `local-settle` to report the complete bounded delta,
current checks and authority. `assess-local-settle` independently evaluates it
before `decide-local-settle` advances or returns it. Preserve the actual
reviewed target, original findings and unaffected criteria. Record which
checks cover the changed bytes and preserve the limits of provider coverage.
A technical verdict does not authorize uncovered provider rework.

This is a breaking managed-Procedure update: existing users need an authorized file update and compatible successor sessions. Active and archived snapshots retain their original meanings. Candidate installation, upgrade and affected agent behavior require exact-candidate UTM qualification before release; source tests alone do not establish that result. Design and War Room leave review-route readiness unverified in setup. Earlier sources keep their admitted topology; current routing membership alone does not establish support for the new reviewer teams.

## Goal preservation and result delivery

The [strategy contract](../../plugins/aquarium/references/review-strategy-contract.md)
owns original-goal preservation, finding admission, capability-preserving
correction and UI relevance. Finding responses carry source IDs, acceptance or
rejection reasons, corrections and verification into the next authorized Brief;
fresh reviewers can reconsider them from new evidence.

The [handoff contract](../../plugins/aquarium/references/review-result-handoff.md)
owns result production, submission and recipient readback through each native
surface. Mulgae retains its report-generation and publication ownership.
Recover an existing result before considering fresh review; a guessed missing
file is a retrieval incident. Existing references and observations carry this
state, without another receipt store or mandatory acknowledgement turn.

These source contracts apply to the current skills and bundled Procedures.
Source checks and static review do not establish actual native reviewer-team
dispatch, UI inspection or installed recovery behavior; Master's functional
results remain separate.
