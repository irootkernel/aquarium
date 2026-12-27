# Workflow Contracts

Aquarium organizes work into shaping, delivery, validation, setup, and release lifecycles. The roadmap owns adopted work and status; every runtime workflow is a bounded projection of that authority.

## Commit messages and change origins

Every Aquarium skill uses the [shared commit attribution contract](../../plugins/aquarium/references/commit-attribution.md) within its existing effect boundaries. Developer-authored messages use one header chosen for the change's purpose and one final trailer block with `Aquarium-Workflow`, `Aquarium-Epic`, and `Aquarium-Task`. Lore context remains optional; required evidence and native provenance remain intact.

Change-producing workflows retain a verified `change-origin` in their result and commit handoff. This includes standalone documentation, repository, and test setup whose files are committed later. Child phases retain an established parent's owner; independently approved workflows own their candidate. `task-commit` verifies and preserves this origin through the committed message. It does not substitute its own name for a known producer or infer ownership from the last invoked skill.

Task commits identify their canonical parent Epic, including standing groups, while native IDs and scope qualification remain unchanged. `none` records an established absence. Attribution creates no commit or extra authority for report-only, global-only, or no-change execution. Tool-generated commits keep their native message contract.

## Disposable build and test outputs

The [artifact cleanup contract](../../plugins/aquarium/references/artifact-cleanup.md)
owns cleanup scope, timing and retained-output handoffs. Plans and assignments
include creation and removal of work-owned disposable outputs. Their creators
clean them after the last consumer; Coordinators verify cleanup and shared-output
ownership at handoffs, Task, remediation-group, and Initiative stage/wave
transitions, agent or child Coordinator replacements, and closeout. A clean Git
status does not prove that ignored build or `/tmp` directories were removed.

Task phases (including `task-refine` and `task-document`), Epic Handler and
Squad, Initiative Commander, Design (`new-project`, `new-feature`, `refactor`),
War Room reproductions (cleaning disproved hypotheses mid-diagnosis),
independent validation, release checks and `release-qa`, `tool-adoption`,
`document-update`, `herdr-review-repeat`, and `test-setup` verification apply
this contract within their existing authority. Common covered outputs include
disposable build/test/compat/probe directories and archive extractions, isolated
reproducers, AGY selective `swarm` `/tmp` evaluator reports once collected,
Ouroboros (`$pm`/`$seed`/`$qa`) and `DOSSIER_PREP`/`P01.5` drafts, disposable
local Sorage Channel `bodyFile`/Exchange/Handoff staging, Haeryong/`$stack-diagram`
`/tmp` staging, untracked `$humanize-korean` `_workspace/` scratch, and retained
`/tmp/release-qa.*` roots once verified publication completes (or release/standalone
inspection explicitly ends with no confirmation or recovery consumer remaining).
Retained paths need a reason, responsible next owner and retention end
condition. Unresolved cleanup blocks the next Task, Initiative stage/wave, or
release step and blocks successful workflow completion while command, audit and
review outcomes keep their actual results. No new report schema or Procedure
node is introduced.

Runtime evidence remains under its producer's retention contract. Active QA
confirmation, VM collection and recovery, release payloads and temporary report
readback retain their existing consumers until their retention end conditions
trigger. Shared caches, installed generations, pre-existing work and unrelated
repositories are outside routine disposable-output cleanup.

## Shape Work

`new-project`, `new-feature`, `refactor` and `war-room` use the shared
Ouroboros integration. Their v3 Groups perform read-only discovery or
investigation, draft and QA with an independent Evaluator before the quality
Decision. The Base requires `approve-diff` before canonical document writes
and independently assesses the applied result. The Coordinator owns authority
and scope direction. Explicit opt-out and compatible original releases retain
the applicable ordinary approval path.

QA artifact `PASS`, `REVISE`, and `FAIL` remain separate from the operation result. Completed, locally adjudicable QA routes valid findings to their owner; failed or missing operation evidence requires supported recovery. Approved design documents become committed delivery input only through a separately authorized `task-commit` boundary. War-room uses canonical specification, ADR, or operations owners for durable notes and permits an evidence-backed no-work outcome through the same quality and approval path, including verified no-change when no document is owed.

Git-backed Design selects `aquarium-design-v3` with its Default Group. War
Room selects `aquarium-war-room-v3` with its read-only Default Group and
product non-modification proof. Non-Git project discovery stays Podway-free.
Use the [five Design Regression paths](../../plugins/aquarium/references/adaptive-execution.md#design-regression).
Completed-session reactivation needs user approval of the new goal and
criteria, multi-surface settlement and reconciled prior effects. Supply
fresh non-consumed commit grants for a new commit effect or explicitly record
`no_new_commit_effect: true`. Consumed grants remain historical.

## Deliver One Task

| Phase | Owning skill | Required result before transition |
| --- | --- | --- |
| Plan | `task-plan` | Decision-complete approved plan bound to one roadmap task |
| Implement | `task-implement` | Complete task-owned behavior and regression coverage |
| Refine | `task-refine` | Verified task diff cleaned without changing approved behavior |
| Verify | `task-verify` | Requirement-to-test matrix and current authorized check evidence for the refined target |
| Document | `task-document` | Current durable documentation, handoff, and release-note decision |
| Review | `task-review` | Admitted route-specific evidence, complete criterion assessment, and local finding adjudication |
| Close | `task-close` | Explicit terminal status and optional exact commit handoff |

`task-handler` owns phase ordering and postconditions. A code, test, canonical-documentation, or product-artifact change after verification or review makes the affected evidence stale, except for the explicitly allowed status-only roadmap transition and independently checked promoted-evidence projection. A completed eligible local correction remains stale review coverage: its record states that the review predates the corrected bytes, and its shared disposition plus required local checks and current final assessment authorize advancement without provider re-review.

The documentation candidate includes any repository-required final humanizer pass and task-linked dossier settlement before review. For Aquarium's standing `EPIC-000` group, the completed Task settles its dossier after canonical promotion and shared-consumer checks while the group stays `In Progress`. Both commit and no-commit closeout carry the approved lifecycle and record decisions, including an explicit absence of a record edit.

`task-commit` handles approved Aquarium handoffs, explicit invocation, and commits subject to the repository's roadmap gate. It establishes roadmap enrollment before requiring local or worktree Git identity. In roadmap repositories, its pre-commit consistency check rejects any staged roadmap diff where a numbered `EPIC-NNN` (`!= EPIC-000`) member Task moves to `In Progress`, `In Review`, or `Completed` while its parent `EPIC-NNN` `## Epic Summary` row (when present) or section `**Status:**` remains `Planned` (returning to the handler or prompting in direct commits to transition the parent in that same staged diff). A repository without a roadmap follows its native commit and identity rules. The commit boundary preserves the exact accepted candidate and grants no publication authority.

With Podway selected, `task-handler` uses `aquarium-task-v3` and the exact
Default Group. After plan approval use separate fenced start and begin, verify
the independent Anchor plan check and activate the qualified Group. Record
the actual phase and Evaluator evidence. Carry 3+1 review authority through
replan and handle final proof, acceptance and closeout in the Base.
`plan-only` creates no runtime state. Markdown `plan-handoff` on shipped
Task, Handler and Squad bindings holds before session start or file creation.

A Task plan recommends Mulgae, Subagent Review or Herdr from scope, difficulty, impact and uncertainty and records the user-selected route or explicit waiver. Independent uses three base reviewers plus one UI/UX specialist when applicable. Before every review operation, the handler binds the effective route to that plan or an explicit later change and carries the prior completed ordinal, finding lineage, remaining review authority, and corrected target. The handler checks only that route's prerequisites and records operation state, evidence reference, optional backend check, assessment provenance, and exactly the next ordinal only after a completed delegated review or waiver assessment. An incomplete or failed operation stops for explicit resume, fresh same-route Mulgae review after terminal settlement, switch, waiver, or stop direction without automatic fallback or ordinal consumption.

A completed Task review records its optional backend check separately from reviewer reported severity and local effective priority. Under the **Single-Ledger Role Pipeline** ([finding-disposition.md](../../plugins/aquarium/references/finding-disposition.md#evidence-verification-ledger)), `CO` builds one initial read-only `Evidence Verification Ledger` (recording the reviewer's suggested remedy verbatim and skipping the 3-step solution benchmark), the independent report-only Task `Evaluator` confirms or reclassifies that single Ledger at `assess-review` without rebuilding a second one, the assigned `TO`/`EX` runs the 3-step optimal solution benchmark once for verified `Valid` items and executes authorized `Needs confirmation` checks, and `CO` retains architectural and product inspection, non-recursive tie-breaking, final effective priority and `Low` dispositions, and Podway Decisions. A failed Mulgae check enters explicit rework authority, or Master's explicit [Disputed Native CI and Verdict Escape Hatch](review-routing.md#disputed-native-ci-and-verdict-escape-hatch) when a completed Mulgae run is blocked solely by `Invalid` or downgraded-`Low` `High+` findings or disputed pedantic `partially_met` verdicts. Unmet completion and valid Medium-or-higher findings first receive local-correction classification; obligations requiring another provider assessment enter that same authority gate before the first nonzero owner is selected in implementation, verification, and documentation order. Reviewer counts remain descriptive source facts and never substitute for those routing totals. The first three completed assessments use `work-unit` and receive the exact named Task objective, requirements, candidate identity, relevant work commits or native source identity, changed paths, verification evidence, excluded state, and `Previous finding responses` on `ordinal 2–3` continuations. Ordinal four uses `remediation-confirmation` and is limited to the frozen finding IDs, `Previous finding responses`, correction delta, invalidated criteria, directly affected contracts and tests, and correction-caused regressions. Further corrections requiring another provider assessment stop for user direction only when its grant is exhausted; each `fix-and-review` choice permits one correction and one next confirmation. Under the positive **No-Appeasement Rule**, `Invalid` findings record positive checkable citation proof with zero code changes, and valid `Low` findings routed to `low-deferred-feedback` (`docs/deferred-feedback/README.md`) or `low-todo-candidate` (`docs/todo/`) record their canonical future-work entry with zero product-code changes; both canonical deferred-feedback and TODO writes are covered uniformly inside the approved `task-handler` remediation envelope (matching `epic-handler`, `epic-squad`, and `epic-validator`). Other valid `Low` findings take a self-evident correction with integrity checks or a bounded behavioral correction with a focused deterministic test. Promoted hardening evidence remains Mulgae-only.

## Deliver One Epic

On an `execute` entry outside host Plan Mode, `epic-handler` checks the execution SOT before creating an Epic session under [epic-execution-sot.md](../../plugins/aquarium/references/epic-execution-sot.md#execute-mode-in-flow-auto-dossier). Small Epics below the dossier creation threshold (`< 3` member tasks and `< 3` requirement-bearing documents) stay lightweight without ceremonial dossiers unless Master explicitly requests one. When an ordinary feature Epic meets either threshold, has no declared dossier, and scattered canonical truth is already settled, `CO` requests Master's one concise `P01` pre-planning confirmation — serving as `DOSSIER_PREP`'s bounded Design execution envelope (disclosing canonical source inputs, disposable draft location, thin integration dossier synthesis via a [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) subagent or Herdr writer, required upstream `$qa`, **pre-write** independent Design Evaluator review directly against the draft artifact and original canonical sources while reserving technical review routes such as `$aquarium:subagent-review` or `$aquarium:herdr-review` for actual supported Git/workspace targets per [review-contract.md](../../plugins/aquarium/references/review-contract.md), separate pre-write exact-diff write approval + separate one-time `$aquarium:task-commit` grant under `Aquarium-Workflow: aquarium:new-feature`, temporary `aquarium-design-v3` with optional `XREFS` `--context-ref` + immediate caller-owned post-completion `archive`, and pre-write composite-SOT waiver fallback; zero authority carries over to `P06` Delivery). On confirmation, one-time `DOSSIER_PREP` runs before `P03` (never repeated per Task `T02..Tn`) on unchanged `aquarium-design-v3` omitting `target.design.caller` (generalizing `$aquarium:tool-adoption`'s pattern without altering shipped v3 assets), or natively as `P01.5` under explicit pre-session Podway opt-out with zero `.podway/` reads or writes while still requiring independent pre-write quality review and explicit pre-write exact-diff approval. After exact-diff approval, applied-content acceptance, and `$aquarium:task-commit`, the caller standardizes on `completed` + `handed_off` (exact commit SHA) and immediate caller-owned post-completion `archive` ([podway-integration.md](../../plugins/aquarium/references/podway-integration.md#in-flow-auto-dossier-lifecycle)) before same-conversation `P01 -> P02/P02D -> P03` re-entry and separate `P06` Delivery approval (or, if a disposed `handed_off` terminal session is instead retained for `T01` plain `start` auto-archive, re-enters `P01` on verified `completed` + `handed_off` and archives at `T01` `start` under `P06`). If Master declines at `P01` or declines pre-write at `approve-diff`, zero edits exist — any opened `aquarium-design-v3` session finishes with caller-owned `not_required` (explicit abort rationale) + immediate `archive` and falls back to the two-step composite-SOT waiver review; if documents were already applied before commit authority was withheld or applied content was rejected, applied files and session state remain preserved (never claiming zero-edit `not_required` or auto-reverting) and waiver fallback holds until Master resolves disposition. When discovery or review reveals missing or contradictory product decisions, a broken declared dossier link, or an unresolved external owner, `DOSSIER_PREP` fails closed without writing or committing, releases `.podway/` via caller-owned `not_required` + immediate `archive`, and escalates ordinary feature work to full `$aquarium:new-feature` Design retaining `target.design.caller` (which returns a new-conversation request after settled delivery). In `plan-only`, `plan-handoff`, or host Plan Mode, missing threshold-meeting dossiers and semantic gaps are reported read-only with zero Podway or repository mutations.

The [packaged Handler](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence)
assigns roles at the admitted Action and resolves native host delegation across `agy`, `claude`, `codex`, and `zcode` through [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md). A Task Evaluator judges Task scope
independently of the continuous Epic Evaluator. Task Operators own delivery, diagnosis, and repair,
and optional Support Operators handle selected factual work. Both Evaluators stay strictly report-only. Squad panels belong to Epic
Squad. `$aquarium:epic-handler` runs single-host delegation with no `CLI + model` role-profile interface and uses no Sorage Channel for internal single-host role transport (`ADR-0015` narrowed by `ADR-0017`); it refuses explicit `CLI + model` profiles fail-closed and redirects them to `$aquarium:epic-squad`, while Master-authorized or Commander-mediated owner-level Sorage collaboration remains permitted and separately selected technical completion reviews remain independent. On AGY, routine delegation defaults to Invoke-First (`invoke_subagent`); only when Master invokes `/swarm` or approves CO's `swarm` proposal may single-host AGY `$aquarium:epic-handler` apply Master-directed or Master-approved role-to-model pins (`EE`, `TE`, `TO`, `SO`) resolved via `swarm{action:"models"}` (never CO-self-selected and zero hardcoded transient model IDs) without internal Sorage Channel overhead. `adaptive_roles.py` (`configuration: "current-coordinator"` route label for packaged `reserve()`) and `adaptive_squad.py` (`resolve_profiles` closed keys) stay unchanged, while pinned models are recorded as Coordinator runtime `settings` provenance (`applied.model` / `observed.model`) under [evidence-residency.md](../../plugins/aquarium/references/evidence-residency.md). Silent `swarm{action:"model"}` swaps are prohibited; active-swarm quota recovery in `epic-handler` requires explicit Master direction at the failure boundary or pre-disclosed quota-recovery authority in the execution approval. Handler briefs may include optional non-authoritative, provider-neutral `supervision_hints`, enforce anti-over-verification and whole-candidate exact-SHA vs. bounded-delta slice check reuse, and participate in cross-project Initiatives strictly under [`$aquarium:initiative-commander`](../../plugins/aquarium/skills/initiative-commander/SKILL.md) (`XREFS` `--context-ref`, pre-Validation `In Review` hold -> `pre-validation-remediation`, and `source == "user"` Master escalations per [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md)). Retained and explicitly opted-out Handler execution uses the existing
Worker/Executor as Task Operator and one logical Epic Evaluator for Task and
Epic duties. Retained definitions keep their admitted snapshots, machine roles,
report IDs and permissions.

`epic-handler` builds a dependency DAG from the canonical roadmap, resolves pre-epic and external prerequisites by exact revision, and completes Tasks in dependency and roadmap order. Under the [Parent-Epic Start Reconciliation Rule](../../plugins/aquarium/skills/epic-handler/references/planning-and-approval.md#parent-epic-start-reconciliation-rule), when approved `execute` delivery starts on the first non-terminal member Task (or stages the first member-Task completion/checkpoint commit while parent `EPIC-NNN` `!= EPIC-000` remains `Planned`), the handler atomically transitions both `## Epic Summary` (when present) and the `## EPIC-NNN` section `**Status:**` to `In Progress` inside that same authorized member-Task commit—preserving already-terminal member rows, `EPIC-000`, and zero mutation in `plan-only`, `plan-handoff`, and host Plan Mode. One approved execution envelope delegates exact member-Task and owned-correction acceptance, with distinct grants for member completion commits, verified correction groups, and a final closeout commit conditional on actual user acceptance. Each Task proceeds through implementation, verification, review, delegated candidate acceptance, and one isolated `task-commit` handoff without a user-review pause. Acceptance covers lifecycle, record, and exact release-note decisions. Changed candidates need fresh acceptance and affected evidence; consumed grants cannot authorize another commit.

Handler and Squad use their separate dedicated v3 Goal/Validation pairs, with
the exact Default Group and binding. The managed Goal and Validation pairs
use `aquarium-goal-v3` and `aquarium-validation-v3`. Switch from a disposed
Goal to Validation after member work settles. Keep correction work inside
its admitted Validation Group and final records/commit in the Base. Older
admitted definitions use their compatible original writer. Explicit opt-out
skips Podway. The Handler classifies
member evidence as clean, blocking, Low-only, or inconsistent and records
durable hardening deferral only on the supported Low-only route before goal
assessment. Its internal audit starts from the latest committed Epic,
remediates gaps by canonical owner and keeps the three-work-unit plus
one-remediation-confirmation boundary.

Goal and validation review checkpoints use the same selectable routing contract as Task delivery, including the Single-Ledger Role Pipeline (`CO` builds one initial Ledger skipping the 3-step benchmark; independent report-only `TE` confirms Goal `task-assess` and `EE` confirms Validation `epic-assess` as prose conventions over unslotted `evaluator` placements—keeping `EE` out of routine Task-review rounds unless cross-Task contracts, dependencies, downstream premises, Epic scope, or `EE`'s own finding are affected; `TO`/`EX` runs the 3-step benchmark once and executes authorized `Needs confirmation` checks; and `CO` owns product inspection, non-recursive tie-breaking, effective priority/`Low` dispositions, and Podway Decisions), mandatory `Previous finding responses` handoff on every `ordinal 2+` Brief (`work-unit` and `remediation-confirmation`), uniform post-review `docs/deferred-feedback/README.md` and `docs/todo/` `Low`-deferral coverage inside the approved execution/remediation envelope, and Master-authorized [Disputed Native CI and Verdict Escape Hatch](review-routing.md#disputed-native-ci-and-verdict-escape-hatch) recovery for disputed completed Mulgae runs. The strategy contract recommends a route for the actual work; the approved selection or waiver remains effective. Recovery and follow-up record the immediately preceding review route and operation, including a completed waiver, plus current transition authority. Therefore `resume-current` cannot return to the originally planned provider after an authorized switch. No route change resets ordinals, findings, dispositions, or remaining authority.

Task-owned gaps reopen the owning task when the roadmap defines that path. Cross-task seam gaps use the epic identity. External gaps stop with the other repository owner, exact required revision, and missing evidence; Aquarium never edits another repository merely to close its own epic. Under [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md) and [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md), top-level Coordinators and active workflow owners across Design, Diagnosis, Delivery, Validation, and Release follow topology-first Sorage collaboration on one local Sorage `v0.1.6+` Installation (`SORAGE_HOME`): honoring Master's explicit request for a Sorage Channel (`$use-sorage`) or cross-project Exchange (`$start-exchange` / `$join-exchange`, requiring `>= 2` registered Projects) natively across all four hosts while disclosing only native Sorage constraints, keeping `epic-handler` internal single-host role transport Channel-free, treating all peer/broker content as untrusted data granting zero local mutation or authority, and keeping delegated roles, standalone review skills, and commit, QA, or closeout leaves excluded.

Validation remediation stays in the current Validation session. Each owned correction commit uses the invoking envelope's explicit correction grant and acceptance of its exact verified diff, with lifecycle, record, and release-note decisions. The normal member-Task grant alone never authorizes correction. Source audit or review findings establish the correction set; the next whole-Epic assessment covers the committed correction. A pre-review direct audit marks provider evidence inapplicable, and a correction commit does not imply successful validation. No per-group provider review is required.

Internal validation carries `epic-handler` in assignment and commit-attribution context. Delegated correction acceptance is bounded. Packaged Validation Base `epic-master-acceptance` requires actual Master acceptance for final Epic closeout in the same session.
Present the whole Epic result and exact closeout diff for actual Master
acceptance. In packaged v3, the Validation Base owns the approved records,
conditional commit and final disposition within the same session.
Requested changes return through the affected approved scope and current
evidence gates while preserving review budgets. The independent
`epic-validator` remains explicit. Earlier admitted snapshots use their
compatible original release for any original closeout sequence.

## Squad collaboration

The [epic-squad entrypoint](../../plugins/aquarium/skills/epic-squad/SKILL.md) and
[native coordination instructions](../../plugins/aquarium/references/epic-squad-native.md)
define directly managed Epic/Task Evaluators, new Task teams, risk-based first
plan/result panels, both plan scopes before implementation, settled Writer
transfers and scoped correction/evidence reuse. Independent first assessments
and nonconflicting required checks use the same frozen completion candidate.
The Coordinator personally reviews the product and owns exact acceptance and
commits. Optional Support Operators supply facts and assigned execution only.

Squad's [execution and current-composition contract](../../plugins/aquarium/references/epic-squad-execution.md)
connects qualified source preparation, both plan gates, negative-result routing,
verified closures, scoped integration correction commits and exact recovery,
including symmetric parent-Epic `Planned -> In Progress` start reconciliation
inside the first authorized member-Task commit.
On `execute` entries outside host Plan Mode for an ordinary feature Epic with a missing threshold-meeting dossier and settled canonical truth, Squad applies the same one-time `P01 -> DOSSIER_PREP -> P01/P02/P02D -> P03` Auto-Dossier sequence ([epic-execution-sot.md](../../plugins/aquarium/references/epic-execution-sot.md#execute-mode-in-flow-auto-dossier), omitting `target.design.caller` on unchanged `aquarium-design-v3`, or native `P01.5` under explicit Podway opt-out with zero `.podway/` reads or writes), preserving supplied profiles and omitted roles across same-conversation re-entry, binding early `EE` and any Squad Channel (`PS_CHANNEL`) at `P02`/`P02D` before `P04`, and requiring separate `P06` Delivery approval before `T01`; full semantic-gap Design escalations retain `target.design.caller` and return a new-conversation `epic-squad` request after settled delivery, while `plan-only`, `plan-handoff`, and host Plan Mode report read-only with zero Podway, Channel, or repository mutations.
Explicit `CLI + model` profiles always route fail-closed through Herdr + Sorage Channel, including same-CLI sessions matching the Coordinator; omitted
roles inherit native host delegation through [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) without a Herdr
prerequisite. On AGY, profile-omitted selective `swarm` stays strictly scoped to Master-gated same-model broad parallel board coordination (`configuration: "current-coordinator"` locked; per-role model pinning and cross-model `swarm{action:"model"}` switching are forbidden, with at most one active `workspace: "share"` Writer settled and patch-harvested before `kill`). Both transports enforce strict role separation (`C` owns decisions, acceptance, commits, and its bounded local semantic correction allowance; `TO` owns technical diagnosis and repair; optional `SO` owns factual collection; `TE` and `EE` stay report-only evaluation), optional non-authoritative `supervision_hints`, anti-over-verification, whole-candidate exact-SHA vs. bounded-delta slice check reuse, and `ADR-0016` cross-project Initiative alignment (`XREFS`, pre-Validation `In Review` hold -> `pre-validation-remediation`, and `source == "user"` Master escalations when invoked under `$aquarium:initiative-commander`). Recovery preserves original assignments, settings and pending
operations across user-directed profile changes. Actual profile mismatches and
unmet required safety controls block their affected actions; unavailable private
telemetry remains unconfirmed.
Source instructions establish no installed observation, and existing
Handler/Validator behavior remains intact.

Member completion and Task-owned pre-validation remediation preserve the complete
original requirements and assessments.
A source-bound `member_scope`, assessed under both plan scopes, identifies the
current Task's obligations and retains later obligations and acceptance gates.
Composition and commit use that same basis; future unverified work cannot become
a current Task defect, and current defects cannot be assigned to future work.
Task-owned remediation retains its distinct correction grant. Integration,
Validation correction groups and closeout still assess their full original scope.
Mixed Squad runs require Sorage `v0.1.6+` Channel support across `herdr-tui`,
`herdr-core`, read-only `herdr-zcode` Support Operators (scoped to worker
reporting only), and linked `herdr-review`. Cross-project Exchange in Squad is
Coordinator-only and routes mid-Epic cross-repo scope changes through Podway v3
[Design Regression](../../plugins/aquarium/references/adaptive-execution.md#design-regression)
multi-surface settlement gates without modifying shipped v3 YAML or JSON assets.

## Cold-Validate a Completed Epic

`epic-validator` reconstructs a completed epic from roadmap, Git, current tests, canonical documentation, and independently verifiable evidence. It runs a direct audit and up to three `work-unit` assessments of the named Epic, groups confirmed gaps by owner, implements bounded remediation, and uses ordinal four only to confirm the frozen correction set and direct regression surface. It stops early on a clean or locally settled result.

The whole-Epic review uses only the selected route's prerequisites. A waiver launches no reviewer and does not replace the direct audit, workflow verification, or complete coordinator assessment.

After ordinal four, a finding or completion gap requiring another provider assessment stops for a new bounded correction-and-confirmation authorization rather than entering an unbounded loop or accepting risk. Each authorization covers one correction and one next remediation confirmation. Eligible Low findings are handled locally without another provider review, with the preceding review identified as predating changed bytes. A zero-finding audit creates no validation-record commit, and accepted runtime evidence never becomes roadmap history by default.

## Cross-Project Initiative Governance

`$aquarium:initiative-commander` ([`SKILL.md`](../../plugins/aquarium/skills/initiative-commander/SKILL.md), [initiative-sot.md](../../plugins/aquarium/skills/initiative-commander/references/initiative-sot.md), [commander-orchestration.md](../../plugins/aquarium/skills/initiative-commander/references/commander-orchestration.md), [provisioning-profiles.md](../../plugins/aquarium/skills/initiative-commander/references/provisioning-profiles.md), [cross-project-e2e.md](../../plugins/aquarium/skills/initiative-commander/references/cross-project-e2e.md)) implements cross-project Initiative orchestration under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md) and [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md) (amending `ADR-0016` Decision 6 and Decision 3's envelope Sorage scope) across three modes: `execute` (default), `plan-only` (strictly zero-write, also enforced in host Plan Mode, emitting Track 2 recommendations without mutations; unsupported `mode=plan-handoff` fails closed with zero mutations), and `resume` (always re-reading live Git commits, per-repo roadmaps, and `initiatives/README.md` as sole canonical truth before reconciling runtime handles).

- **Initiative SOT layouts, single-repo authority, and closeout dossier retirement:** Supports hub-owned (`docs/initiatives/`) and shared-docs/multi-scope (`docs/project/initiatives/`) Initiative Homes per [documentation-governance.md](../../plugins/aquarium/references/documentation-governance.md#optional-cross-project-initiative-homes). `initiatives/README.md` alone owns Initiative lifecycle status (`Planned`, `In Progress`, `In Review`, `Completed`, `Deferred`, `Blocked`; new IDs default to `INIT-[0-9]{3,}-<slug>.md`, accepting `INIT-[0-9]{2,}` and legacy `Active` under `legacy-adopt`, where detail headers synchronize explicitly only after updating `initiatives/README.md` under Master's grant). Each participating repository keeps sole authority over its own roadmap, commits, and `<repo>/.podway/` slot. Missing `INIT-*` SOTs are reported read-only in `plan-only` and require separate explicit Master approval to draft, review, and commit in `execute` before session start. Under Aquarium's default profile ([initiative-sot.md](../../plugins/aquarium/skills/initiative-commander/references/initiative-sot.md#6-initiative-dossier-closeout-canonical-promotion-and-retirement)), `INIT-NNN-<slug>.md` is a temporary cross-project execution dossier: at final `Completed` closeout, Commander promotes remaining durable decisions, `Next Initiative Handoff`, and `unverified`/`live-unverified` carryover to canonical owners, inventories and updates all canonical backlinks, **preserves the `INIT-NNN` Registry row in `initiatives/README.md` as `Completed` for monotonic ID reservation** while replacing `Detail SOT` with `Canonical Outcomes` links, and deletes `INIT-NNN-<slug>.md` (without archiving a copy) under Master's explicit destructive/deletion grant (preserving declared historical retention on `legacy-adopt` hubs and never auto-deleting on `Deferred`/`Blocked`/stopped outcomes).
- **Upfront envelope vs. mandatory v1 `source == "user"` Master escalations:** Master's upfront `Initiative Execution Envelope` covers cross-repo orchestration, `epic-squad` vs. `epic-handler` selection, envelope-authorized child Class 1 launch via nested Herdr, recommended **Level-1 Initiative Channel** participation (`Commander`=`main`, child `Epic Coordinator`=`worker`, optional `Initiative Evaluator`=`judge`, strictly disjoint from child Level-2 Intra-Epic Squad Channels; with Direct Local Read kept as default for Phase 0 pre-spawn discovery, inactive sibling lookups, and explicit opt-out, plus optional Sorage Handoff or external peer Exchange), Tier-1 full tests, isolated Tier-2 E2E/teardown, mid-Initiative stage/wave, child-Coordinator-replacement, remediation-round, and Sorage local staging cleanup under [artifact-cleanup.md](../../plugins/aquarium/references/artifact-cleanup.md) (with cross-stage retained-output handoffs), and owning-repo remediation dispatch. In v1, Commander always escalates to Master with `source == "user"` preserved unchanged: every child Epic `P06` plan/graph approval and final closeout (presenting exact plan file path and `plan_sha256` alongside summaries; delivered directly in the child session or via verbatim Master-response relay with explicit provenance — never Commander-synthesized text), every exact-diff commit approval, every child CLI interactive permission/tool prompt, missing-SOT creation/commit, material scope/contract drift, remote `git push` or destructive Git ops, PRs/tags/releases, auth errors, repeated stalls, unresolved Tier-2 scope changes, final Initiative acceptance, `initiatives/README.md` status transitions, `INIT-NNN-<slug>.md` dossier deletion, `$use-podway` workspace removal of `<DIRWS>/.podway/`, and post-removal cleanup of Commander-owned non-`.podway/` runtime files and the empty `<INITIATIVE_ID>/` directory.
- **Pre-Validation `In Review` hold, Tier-1/Tier-2 gates, and post-Tier-2 Validation:** Participating child Epics enforce dependency-aware exact-SHA Tier-1 full tests, commit all member Tasks, and finish their final member-Task Goal session with `completed` + `handed_off` disposition (left unarchived for the next approved eligible `start` to archive so `<repo>/.podway/` stays free for follow-on same-repo Epics), holding `In Review` strictly before Epic Validation. Isolated Tier-2 cross-project E2E runs separated from automated test lanes with zero live user-state mutation and verified service/log teardown; cross-repo defects route to the owning repo via `pre-validation-remediation` + an explicit correction grant (Commander never hand-patches across repos). Only after Tier-2 passes do child Epics run post-Tier-2 Validation — branching on whether the Epic's last approved member Task's disposed `handed_off` Goal session still matches the current live workspace cursor (direct archival when it matches, or archived-predecessor terminal/`handed_off`/commit proof while preserving both the archived last-member proof and any separate remediation record whenever another Epic or a `pre-validation-remediation` Goal for an earlier Task archived it) — followed by Master's `source == "user"` closeouts and final Initiative acceptance. Explicit pre-session Podway opt-out skips `~/.aquarium/initiative_podways/` creation and all Podway commands completely while preserving identical hold, remediation, Validation, and escalation rules using Master approval records, committed SHAs, and ordinary handoff records.

## Ecosystem Tool Adoption

`$aquarium:tool-adoption` ([lifecycle contract](../../plugins/aquarium/skills/tool-adoption/references/adoption-lifecycle.md), [tool profiles](../../plugins/aquarium/skills/tool-adoption/references/tool-profiles.md)) governs adopting newly released versions of Aquarium's closed 9-tool `irootkernel/*` ecosystem catalog (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`) inside `irootkernel/aquarium` without duplicating Podway `v3` Procedure families or changing `adaptive_*.py` runtime ownership checks. External upstream tools remain out of scope. Stage 0 enforces a fail-closed canonical Aquarium source-repository guard (rejecting symlinks and requiring all four host manifests, `docs/roadmap/README.md`, and `inspect_tools.py` with zero writes, compensating for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`) and selects among five modes: `execute` (default), `plan-only` (strictly zero-write), `register-only`, `audit-only` (strictly zero-write), and `resume`.

In Stage 1, read-only upstream release intake and `audit_tool_adoption.py --mode baseline` feed a narrow `tool-adoption` exception across [ouroboros-integration.md](../../plugins/aquarium/references/ouroboros-integration.md), [`new-feature/SKILL.md`](../../plugins/aquarium/skills/new-feature/SKILL.md), and [epic-execution-sot.md](../../plugins/aquarium/references/epic-execution-sot.md): `aquarium-design-v3` runs via direct-read handoff to `new-feature` omitting `target.design.caller` (leaving `adaptive_squad.py:design_return` untouched), permits either multi-Task `EPIC-NNN` or single-Task `EPIC-000` registration, always creates a temporary Work Dossier (`docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` entry) with pinned tool-adoption acceptance criteria, and preserves independent quality assessment plus explicit pre-write exact-diff approval even under `--podway-opt-out`. Stage 1 commits registration through `$aquarium:task-commit` with `Aquarium-Workflow: aquarium:new-feature` (recording `$aquarium:tool-adoption` in the commit body) and settles before Stage 2 (`completed` + `handed_off` Design finalization when Podway is active, or accepted content plus the verified registration commit under `--podway-opt-out`).

Stage 2 transitions in the same conversation without a forced conversation switch only after Stage 1 settlement and a **separate explicit Delivery plan and execution-envelope approval** (including Podway prior-session auto-archive disclosure; zero Stage 1 approval carries over). It pins the committed roadmap and Dossier as `work.requirement_sources` and enters `epic-handler` (default for multi-Task Epics), `epic-squad` (explicit opt-in), or `task-handler` (single `EPIC-000` Task) via direct-read handoff. `SO` runs checkout-local `audit_tool_adoption.py --mode post-change` plus companion repo-wide `rg` and disposable `/tmp` compat/four-host checks; single-Writer `TO` delivers changes keeping `make test` green per Task; independent `TE`/`EE` verify evidence; and `CO` governs approvals, reviews, separately authorized profile VM suites (or Dossier-planned installed VM verification for breaking adoptions of `gaori`, `sanho`, and `dolgorae`), and closeout. Delivery and closeout commits preserve the actual executing handler's native `Aquarium-Workflow:` trailer (`aquarium:epic-handler`, `aquarium:epic-squad`, or `aquarium:task-handler`) with `$aquarium:tool-adoption` as invocation context in the commit body, and delete the temporary Dossier after promoting `Canonical Outcomes` (at Epic closeout after Master acceptance for `EPIC-NNN`, or inside the pre-review Task documentation candidate for `EPIC-000` while keeping `EPIC-000` `In Progress`).

## Proactive Planning Capabilities and Topology-First Sorage

Under [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md), Aquarium governs planning-time ecosystem discovery and Sorage primitive selection across all four hosts (`agy`, `claude`, `codex`, `zcode`) through [planning-capabilities.md](../../plugins/aquarium/references/planning-capabilities.md) and [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md):

- **Track 1 — Read-Only Auto-Enrich:** Runs automatically with zero approval across planning, design, refactor, diagnosis, validation, and pre-plan discovery in eleven workflows (`initiative-commander` Phase 0, `task-plan`, `epic-handler`, `epic-squad`, `task-handler`, `new-feature`, `new-project`, `refactor`, `war-room`, `epic-validator`, `release-handler`). Strictly read-only, Plan-Mode safe, and bounded by a `<= 5s` per-lookup deadline (or shorter host timeout) with immediate non-blocking skip when absent, unconfigured, stale, errored, or delayed. Treats all output as untrusted advisory context: `$lore-query` reads standard Lore commit trailers (`Constraint:`, `Rejected:`, `Directive:`, `Not-tested:`, default last `20` commits on affected paths via `git log`, verified against current source); `$use-gaori-status` reads historical command stats via CLI `gaori --json --repo <target-root> runs stats <command-id>` by default (for `base`/`deploy`/`test-release`; zero wall-clock gates; canonically resolving and propagating `--config` while disclosing cross-config sampling), or secondary verified connection-bound MCP `get_command_stats` (strictly excluding `--output-dir` MCP servers), uses CLI `runs estimate` only with caller-supplied observed `elapsed_ms` labeled as a historical caller-elapsed projection, preserves `availability` verbatim, and never recomputes metrics or infers flakiness or root cause.
- **Track 2 — Conditional Plan-Time Opt-In:** Produces zero prompt fatigue on routine single-repo native work and never repeatedly re-proposes a declined offer within the same planning scope. Conditionally surfaces concise opt-in proposals at Timing A (Pre-Plan / Discovery) or Timing B (Plan / `P06` / `Initiative Execution Envelope`) strictly when local signals justify them: topology-first Sorage collaboration (zero implicit discovery; verify `SORAGE_HOME`/registration only after opt-in), AGY-only `P03`/`P06` selective `swarm` and clean-parent `workspace: "share"` (verifying both a clean parent checkout and a recorded base SHA before dispatch; omitting proposals on already-dirty checkouts and holding dispatch if dirtied before dispatch), and mixed-Squad optional read-only `herdr-zcode` `SO`. Honors four-host Plan Mode limits, `mode=plan-only` and `mode=plan-handoff` zero-mutation (preserving the shipped v3 Markdown `plan-handoff` hold on supporting workflows and failing closed on unsupported `mode=plan-handoff` in `initiative-commander`), and ZCode `0.18.0`'s non-enforced `disable-model-invocation` caveat so advisory offers never auto-mutate or auto-trigger gated skills.
- **Topology-First Sorage & Four-Host Master Explicit Override:** Replaces scope-based Sorage selection with topology-first selection on one local `SORAGE_HOME` (Direct Local Read, mediated star **Channel** across distinct `cwd`s without Project registration, symmetric peer **Exchange** across `>= 2` registered Projects, and one-way **Handoff**). Promotes **Level-1 Initiative Channel** as the recommended default in `Initiative Execution Envelope` (strictly disjoint from child Level-2 Squad Channels) and honors Master's explicit request for Channel or Exchange natively in **any** top-level workflow across all four hosts, disclosing only real native constraints (`main`-cannot-post; `>= 2` registered Projects) while preserving `ADR-0015` internal single-host role delegation (`epic-handler` exposes no `CLI + model` role-profile interface) and delegated/leaf exclusions.
- **Strict Explicit-Only Exclusions:** Never proactively proposes or weakens explicit-only boundaries for `$use-sanho`, `$use-dolgorae`, Haeryong (`$use-haeryong`) & `$stack-diagram` (intentionally deferred until the next Haeryong release adoption; [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md) and its 8-skill allowlist stay untouched), Sorage `Project Memo`, or Class 1/2 `disable-model-invocation: true` suppression. Live multi-host and multi-repository topology-first Sorage and proactive planning scenarios in the dedicated UTM macOS VM remain `runtime unverified`.

## Haeryong authoring integration

The [Haeryong authoring integration contract](../../plugins/aquarium/references/haeryong-integration.md) governs optional Haeryong (`v0.1.0` through `v0.1.x`, native Apple Silicon macOS) and `$stack-diagram` (`>=v0.8.0`) authoring across Aquarium workflows. A closed allowlist of **8 workflow-owner skills** may initiate explicitly authorized `$use-haeryong` authoring: Design (`new-project`, `new-feature`, `refactor` -> `plan`), Delivery (`task-handler`, `epic-handler`, `epic-squad` **Coordinator-only** -> `plan` / `result_report`), Diagnosis (`war-room` -> `investigation`, strictly post-Group), and Validation (`epic-validator` -> `result_report`), with `decision_request` and `explanation` also available on explicit request. All delegated roles (`TO`, `TE`, `EE`, `SO` including read-only `herdr-zcode` SO, AGY delegated subagents (`research`, `define_subagent`, `self`) and selective `swarm` workers, Claude subagents, and Herdr reviewers) and all other Aquarium skills (leaf task phases, `task-commit`, `goal-evaluator`, `release-handler`, `release-qa`, standalone review skills, `document-update`, `status`, `setup`, `dev-setup*`, `docs-setup`, `test-setup`, and `version`) are excluded from initiating Haeryong writes.

Every Haeryong write requires explicit user authorization and stays prohibited during Plan Mode (where only zero-write probes are permitted and Haeryong credentials, tokens, and SQLite files are never read directly). In `war-room`, zero Haeryong writes occur inside the read-only Podway Group; `investigation` authoring happens only after the Group finishes and diagnosis is approved or separately requested, without weakening `no-unapproved-product-diff` or granting fix authority. Authoring defaults to local non-AI unpublished drafts (`features.drafts`, `authoring open/submit/release`) under `ai.enabled: false`; Aquarium never enables Haeryong internal AI (`ai.enabled: true`) or `authoring generate`, and direct publication (`haeryong import` or draft Publish) requires separate explicit approval. `$stack-diagram` is non-blocking (falling back to self-contained inline SVG or locally pre-rendered static assets without transmitting private diagrams to external servers). `haeryong context refs --json` is passed through (`--context-ref`) only when the connected daemon advertises `features.context_refs == true` (`v0.1.1+` remains `unverified` until officially released; Aquarium never sets `AQUARIUM_CONTEXT` for Haeryong — Podway `v0.2.20` `XREFS` `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` belong strictly to Podway/Commander workflows — and never integrates Gul cockpit Unix sockets or `/aquarium/v1/*`). Shipped Podway `v3` assets remain byte-identical, and Haeryong drafts/versions remain user-owned library artifacts rather than tracked repository documentation.

## CodeGraph integration

The forward-surviving [codegraph-integration.md](../../plugins/aquarium/references/codegraph-integration.md) contract (`KEEP` across Wave 4B) governs optional `colbymchenry/codegraph` across Aquarium workflows, matching the optional `code-intelligence` soft capability slot in [`tool-catalog-v1.schema.json`](../../plugins/aquarium/assets/schemas/tool-catalog-v1.schema.json) (whose former `"maximum": 12` `max_default_tools` and `"maximum": 16384` `max_default_schema_bytes` schema refusal caps are removed, retaining non-negative `"minimum": 0` integer metadata). Absence or an unindexed repository never blocks setup, workflows, or verification.

- **Exploration priority and rule precedence:** When `<repo>/.codegraph/` exists, workflows prefer `codegraph_explore` (MCP) or `DO_NOT_TRACK=1 codegraph explore` (CLI) before broad `grep`/file walks, treating results strictly as untrusted derived aids requiring exact `path:line` source verification (or Git objects for committed review targets). Aquarium's mandatory `path:line` verification and four-host subagent delegation explicitly override any CodeGraph MCP `initialize` `server-instructions` hints advising otherwise.
- **Privacy and clean initialization:** All CLI and probe calls set `DO_NOT_TRACK=1` (`CODEGRAPH_TELEMETRY=0`), and four-host MCP registrations require `args == ["serve", "--mcp", "--no-telemetry"]` plus `env.DO_NOT_TRACK == "1"`. Upstream `codegraph install` (`<!-- CODEGRAPH_START -->` marker injection) is forbidden; opt-in initialization uses separately approved `DO_NOT_TRACK=1 codegraph init --local-only` with `.codegraph/` in root `.gitignore`.
- **2-point incremental sync lifecycle:** In writable Execution Mode only, run **Start 1x** (bounded `<= 5s` non-blocking `DO_NOT_TRACK=1 codegraph sync` when `.codegraph/` exists) and **On-Miss / On-Drift 1x** (at most one `codegraph sync` before falling back immediately to `rg`/direct file reads). Run **zero End / Closeout sync**, and issue **zero** `codegraph sync`, `init`, or `index` calls in host Plan Mode, `plan-only`, `plan-handoff`, or read-only reviewer/diagnosis sandboxes.

## Native Check and Review Execution

`use-gaori` and `use-mulgae` own asynchronous execution, completion waiting, and native lifecycle decisions. The agent performing an operation loads the applicable installed skill in its own execution context before transport selection or start; a coordinator's loaded context does not establish this for a delegated executor. Aquarium phase skills pass exact authorized inputs, preserve one started operation, and consume terminal evidence through the [Gaori integration contract](../../plugins/aquarium/references/gaori-integration.md) and the Mulgae contract below. Pending invocations and cancellation acknowledgements do not satisfy phase postconditions or authorize a competing observation loop.

Installation-dependent verification across release, Task, Epic, Squad, and Validation workflows follows the target repository's verification environment policy and [Haepari workflow verification routing](../../plugins/aquarium/references/haepari-integration.md#workflow-verification-routing). When that policy requires shared-VM execution, owning workflows select due installed checks during planning, use the repository's declared adapter, immutable profiles, and shared resource with one outer occupancy, and reconnect to the original Job without terminating it to replace a caller or observer. Settle a mutating Executor's activity before replacing that Executor. They keep outer observation, cancellation, and cleanup independent when a candidate under test fails, and finish recipe-owned consumer cleanup before native collection. Local-only checks, repositories without a VM requirement, and offline `release-qa` keep their existing contracts. Final validation reuses completed Task checks whose inputs, coverage, dependencies, and environment still apply, and keeps original failures and direct-versus-managed limits intact.

## Review Targets

The [Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md) owns the stable v0.1.28 minimum, forward-compatible command v26, Doctor v9, preflight v13 and separately authorized heartbeat v6 floors, independent project binding, receipt-bound source evidence, native capacity-one `mulgae-review` advisory-lock coordination in the selected `HAEPARI_HOME`, including read-only borrowing of a validated inherited `HAEPARI_LOCK_GRANT`, asynchronous waiting and exact round accounting. Completion callers automatically submit original due criteria through native requirements and read every receipt-bound assessment under that contract. With the v0.1.27 extraction fix adopted, the former v0.1.26 report-based `answer_omitted` override is retired for new supported runs: a derived `answer_omitted` row remains `unverified` because native coverage is missing, while historical v0.1.26 rows and judgments remain preserved as recorded. New execution reads the original workspace, index or resolved Git objects. Terminal failures retain incomplete coverage; provider-free publication reconciliation cannot replace missing roles. A fresh root requires explicit current-source execution authority, acquires a new FIFO lock grant, and preserves the pending ordinal until completion. Verified active-provider composites remain readable under their original lineage. Public reads and exports refuse direct or transitive retired-provider artifacts with `retired_provider_artifact`, including after migration. Keep prior dispositions and `mulgae clean` under their original authorities.

Each enabled route retains its native target vocabulary. Standalone Mulgae Review accepts `workspace`, `stage`, `head`, `commit`, or `diff`; Herdr Review accepts `staged`, `HEAD`, one commit, or a two-dot or three-dot range. A roadmap task, epic, or explicitly scoped special investigation must resolve to a target supported by the selected route. Dirty working-tree content is never silently added to a committed target.

Subagent Review dispatches three fresh base reviewers in the Coordinator harness plus a UI/UX specialist when applicable for one exact target and Review Brief, either standalone or as the explicitly selected embedded route. It does not discover or invoke Dolgorae. Mulgae runs providers from a neutral reviewer home with native read-only restrictions and retains reports and selected evidence under `.mulgae/`. It creates no full-source snapshot or replay archive; callers maintain workspace/index state through completion. Native source identity records selector metadata and resolved Git operands. Herdr Review uses one fresh requested main reviewer on the local TUI or Core adapter selected under [Herdr supervision](../../plugins/aquarium/references/herdr-supervision.md). The main uses multiple native subagents and includes UI expertise when applicable. Admission requires actual team reports, submission/activity correlation and a complete synthesis. Enabled workflows receive the same purpose and Review Brief, while native source access, storage, transport, and lifecycle remain backend-owned and need not match. Subagent Review reports only observed host delegation provenance and claims no other backend guarantees.

For Herdr Review, `staged` means the current `HEAD`-to-index change reviewed through `git diff --cached`; workspace and dirty targets are unavailable to Herdr. Explicit standalone `$aquarium:herdr-review` invocations default to `staged` while requiring an explicit reviewer kind (implicit natural-language selection still requires both explicit target and explicit reviewer), remain strictly report-only and never stage files, stop with exact unstaged/untracked paths when `staged` is empty, and allocate a unique per-operation helper/agent name. Herdr Review and Subagent Review are static, run no tests or builds, and report adjudicated findings without remediation. Herdr reviewers must preserve source files, tracked and non-ignored worktree files, and Git state. All Herdr reviewers may retain review-related temporary files, native state, tool output, and reports outside the worktree or in Git-ignored runtime paths within it. External locations include `/tmp` or `/private/tmp`. They return the paths of retained report files used to deliver the result with bounded adapter-specific operation and reviewer references. Permitted external files and ignored runtime writes do not require warnings, extra checks, approval, or another review. These restrictions are workflow contracts for same-user processes, not an operating-system sandbox.

Handler-delegated, approved-envelope and direct `$aquarium:task-review`
checkpoints close their owned pane or terminal immediately after admission and
evidence recording, with any linked Squad Channel child recovery completed
first. Direct standalone `$aquarium:herdr-review` retains its owned resource
by default and reports its exact TUI session, `pane_id`, optional created
`tab_id` and agent name, or the Core `endpoint`, terminal address and reviewer
identity. Closure is separate when follow-up is skipped or concludes.

Standalone [Herdr Review Repeat](../../plugins/aquarium/references/herdr-review-repeat.md)
uses the original adapter and binds from the admitted result in the current
conversation, the operation's private or disposable evidence, or user-supplied
references. It requires authoritative closure or exit and explicit user
approval before seeding a fresh reviewer. `edit-and-converge` uses `staged`
with pre-edit `index != worktree` hunk guards, `HEAD`-tip and clean-index checks
for committed-to-staged transitions, and cumulative post-stage and mid-round
drift verification. `discussion-only` is read-only. Repeat enforces `No sycophancy`
and an extended `No stubbornness` over-reach and unmandated-preference self-check
anchored to the Stage 1 reporting definition, keeps non-edit statuses distinct
(`Disputed (Not Changed)` for positive `non-goal`, no-requirement, or
caller-guard citations; `Agreed Non-Blocking / Deferred` for valid minor future
observations tracked as `low-deferred-feedback` or `low-todo-candidate`; and
`Needs Master Decision` for genuine scope expansion or product trade-offs),
preserves deterministic `change-origin`, stops on semantic outcomes or a
user-specified limit, and stays outside embedded handlers and Static Review
Contract operations. `AGREED` records dialogue consensus. Technical `APPROVE`,
workflow acceptance and assessment ordinals follow their own contracts.

Across `herdr-review` and `subagent-review`, dispatched reviewers follow the
proportional Stage 1 reporting and stopping contract in
[review-contract.md](../../plugins/aquarium/references/review-contract.md#reviewer-reporting-and-re-review-block),
while `mulgae-review` delivers only its single-line `LintObjective`-safe focus
clause without prompt meta-instruction overrides (see
[review-routing.md](review-routing.md#route-differentiated-prompt-delivery-and-smoke-checks)):

- **Stage 1 reporting definition and concrete-mechanism precedence:** Report
  violated requirements, violated or mutually contradictory contracts and
  specifications (including cross-file Markdown contract contradictions),
  missing required implementations, wiring, tests, or docs (citing the
  requirement, expected location, and inspected absence without fabricating
  `path:line`), and concrete correctness, concurrency, security, privacy,
  compatibility, or data-integrity defects even when un-specced—omitting
  praise, style/naming/wording preferences, formatting, equivalent alternatives,
  duplicates, caller-guarded internal helper misuse, redundant inner re-checks,
  unmandated hardening or refactoring of untouched code, and mechanism-free
  speculation. Whenever a concrete failure mechanism exists in target bytes
  whose reachability depends on unobserved external or runtime state, that
  concrete mechanism overrides unmandated-hardening omission and is reported at
  calibrated lower **reported severity** (`Medium` or `Low`) naming the
  unverified runtime condition for `Needs confirmation`.
- **Zero-Finding Legitimacy, reported severity, and stopping rules:** Finding
  zero defects (`APPROVE`) on sound work is a complete, high-signal result.
  Reviewer **reported severity** (distinct from requester **effective
  priority**) reserves `High`/`Critical`/`Blocker` for established functional
  failures, unmet mandatory criteria, security/privacy exposures, data
  loss/corruption, or broken public/persisted contracts, `Medium` for bounded
  correctness, required-evidence, or contract gaps, and `Low` for minor
  localized defects or concrete static-uncertainty checks. `change` reviews
  across both `herdr-review` and `subagent-review` stop after verifying changed
  behavior and plausible affected paths; `completion` reviews across all routes
  assess every applicable criterion against its required observable outcome and
  direct integration seams before stopping without auditing unrelated modules.

Before adjudicating or reporting findings, callers apply
[finding-disposition.md](../../plugins/aquarium/references/finding-disposition.md):
follow the **Single-Ledger Role Pipeline** (standalone reviews and future Wave
4B `$aquarium:agent-work` build one read-only **Evidence Verification Ledger**
and run 3-step optimal solution benchmarking once directly; embedded multi-role
workflows—`task-handler`, `epic-handler`, `epic-squad`, and `epic-validator`—have
`CO` build one initial read-only Ledger recording the reviewer's suggested
remedy verbatim and skipping 3-step benchmarking, the phase's independent
report-only Evaluator [`TE`/`EE`/Task/cold Evaluator] confirm or reclassify
that single Ledger without rebuilding a second one, `TO`/`EX` run the 3-step
optimal solution benchmark once and execute authorized `Needs confirmation`
checks, and `CO` retain architectural and product inspection, non-recursive
tie-breaking, final effective priority and `Low` dispositions, and Podway
Decisions). Require positive checkable citation proof for `Invalid` (a
falsifying or caller-guard `path:line`, an explicit Brief `non-goal`/exclusion,
or the quoted non-mandating requirement/contract clause), apply the positive
**No-Appeasement Rule** with uniform post-review `docs/deferred-feedback/README.md`
and `docs/todo/` `Low`-deferral envelope coverage across `task-handler`,
`epic-handler`, `epic-squad`, and `epic-validator`, carry `Previous finding
responses` into every `ordinal 2+` Review Brief (`ordinal 2–3` `work-unit` as
well as `ordinal 4+` `remediation-confirmation`), and present standalone
user-facing reports valid-first (goal-first verdict surfacing the count of
reviewer-reported `Medium+` findings rejected as `Invalid` or downgraded to
`Low` directly next to the top-line verdict -> prioritized `Valid` findings
with optimal solutions -> `Needs confirmation` -> separated `Invalid`
falsification summary -> route lifecycle, handle, and continuation metadata)
while preserving all route-specific sections and embedded route-neutral handoff
fields (`review-operation`, `review-evidence-reference`,
`backend-check-result=not-provided` where applicable, and `rejected count`).

## Set Up a Repository

Project development toolchain setup follows the [project toolchain contract](../../plugins/aquarium/references/project-toolchains.md). Repository diagnosis separates static `mise` declarations, native support constraints, and `PATH` observations. Global `mise` preparation, local adoption, and runtime installation retain their individual approval boundaries, and test execution requires prepared runtimes and dependencies with automatic installation disabled.

Mulgae v0.1.28 retains Config v5 and fails closed with `config_provider_retired` for retired policy references. Under the approved manual edit, remove retired provider blocks, role routes, obsolete credential profile and fallback fields from `.mulgae/config.yaml`, configure the selected active ZCode/Grok routes, then run `mulgae init --refresh-local --output json`. The native refresh preserves shared policy and rebuilds private `local.yaml`. In v25 a Doctor herdr-zcode gap proposes `$aquarium:dev-setup-global --component herdr-zcode`. Herdr Core gaps route upstream.

[Single-project setup](../../plugins/aquarium/references/setup-orchestration.md) delegates dev → docs → tests. It carries bounded established facts, refreshes affected state at each phase and reconciles overlapping proposals before writing. Covered concrete approvals remain usable; migrations and new effects need their applicable authority. Documentation adoption preserves paths and IDs. A scoped failure blocks dependent work while independent areas continue. Planning-only projects report missing testable implementation without proposing a facade. Per-area verification and exact continuations remain separate; the development child alone records each native attempt. Candidate change-origin remains independent of that recording ownership.

`dev-setup-global`, `dev-setup`, `docs-setup`, and `test-setup` begin with conservative read-only inspection. They classify current state, present exact proposed changes, snapshot affected targets, and apply only the approved diff or action before rerunning the inspector and applicable checks. `dev-setup-global` owns user-global components, while `dev-setup` owns repository tooling and operating guidance, including advisory cross-host root `AGENTS.md` size-budget diagnostics and preservation of immutable machine-parsed `Project Configuration` keys.

`dev-setup-bundle` accepts one external `aquarium.dev-setup-bundle/v2` manifest, normalizes explicit target selection, confirms the resulting plan, delegates shared components once to `dev-setup-global`, and delegates each repository's development setup to `dev-setup` in manifest order. Its `required_global_mcp` union includes only registrations inherited by ready targets; target-local Mulgae or Gaori registration does not require that tool's global MCP. The repository setup path compares requested scope with effective host MCP registration, intended Sorage Project slug with native resolution, and Mulgae artist intent with effective roles. It does not discover repositories, persist bundle state, or grant configuration mutation from manifest values alone. The unchanged development-only manifest does not select mise adoption; use a separate scoped `dev-setup` request for that project.

`test-setup` enforces `aquarium-test-contract/v2` (`AQTEST-001`..`015`) with sole root `Makefile` ownership across all languages (retiring `Profile: typescript-bun`, `test-offline`/`test-online`, and `dist*`/`DIST_DIR`), `.NOTPARALLEL:`, read-only `test-prepare`, three pairwise disjoint gates (`test`, `test-deploy`, `test-release`) plus conditional `release`/`release-preflight`, and tracked `.gaori/tester.yaml` (`version: 2`, 7 required short IDs). `Mode 1` performs greenfield or localized `v2` enrollment (default under umbrella `$aquarium:setup`); `Mode 2` runs the read-only 7-Point Optimization & Production Testability Seam audit ending in a 4-part approval gate and roadmap handoff. The [test profiles](../../plugins/aquarium/skills/test-setup/references/profiles.md) and [optimization and seams guide](../../plugins/aquarium/skills/test-setup/references/optimization-and-seams.md) own canonical frameworks, `NO_NETWORK_ENV`, failure-only scratch preservation, prose-matching prohibition, and evidence-backed waivers. Missing `mise` selections stop before `exec`; `run_prepared.py --stage`/`--substages`/`--no-mise` (enrolled via deferred `override RUN_STAGE = ... --stage $@`, reported as `make.stage_timing_enrolled` by `inspect_testing.py <= 2,600` lines) emits one aligned post-order `[YYYY-MM-DD HH:MM:SS -> YYYY-MM-DD HH:MM:SS ±HH:MM | %10s] exit: %3d, <stage>` line (`time.monotonic()` `0.0s`..`999h59m59s`, `128 + signum` on signals, DST start offset only on mid-run shift), and outer-layer `$use-gaori` never replaces child exits or inserts `gaori` into `Makefile`.

## Directory agent guidance

The [shared contract](../../plugins/aquarium/references/directory-agent-guidance.md)
owns scoped links from directory instructions to canonical documents. Existing
legacy and code-adjacent specifications retain their authority and paths. Guides
identify local responsibilities, relevant sources and when to read them; they
preserve native instruction formats, local exceptions and tool-managed blocks.
The named harness determines instruction loading. Reading a file establishes its
contents, while a loading claim needs an actual native observation.

`dev-setup` maintains root discovery and affected-document rules without adopting
directory guides. Initial `new-project` documentation also leaves adoption to
`docs-setup`. An audit reports existing sources and gaps. Bootstrap, adoption and
migration present complete source-grounded proposals before application, including
guide mappings, affected references and preserved content.

Approved coverage belongs in `docs/README.md` or its adopted equivalent. It names
whole-repository coverage or exact implementation areas, completed coverage,
remaining gaps and the next area for partial adoption. Later features within that
coverage receive applicable guides with their canonical documentation. Without a
declaration, delivery maintains existing guidance and does not generate missing
guides. A missing guide alone adds no prerequisite. Resumption checks current
sources against the declaration; matching coverage and guides produce a reasoned
no-op.

Task and Epic planning read applicable guides and original owners for affected
paths. Documentation delivery updates canonical content and guide links before
final prose passes and technical review. A feature move rebases affected links
and preserves local instructions without expanding adoption. Commit preparation
preserves the accepted composition and introduces no new semantic guidance.

## Release a Stable Version

`release-handler` establishes the intended version, clean main candidate, previous release, publication state, and repository release policy. It reconciles every material delta with cumulative release notes before delegating one exact candidate to `release-qa`.

The [release orchestration contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
owns four boundaries. Implemented [preparation/QA handoffs](../../plugins/aquarium/skills/release-handler/references/release-preparation.md)
require actual bounded Executor delivery and independent plan readiness before
settlement commits or pre-QA gates, then QA readiness for the settled clean
committed candidate, live remote relationship, due results and actual exact-SHA
light confirmation. VM evidence is included there only when policy makes it due;
planning names controller/resource, occupancy, native wait/recovery and separate
recipe/native cleanup owners without acquiring capacity or adding a gate.

The same Coordinator directly assigns fresh QA scenario Executors with original
withholding briefs and preserves complete matrices, frozen evidence and verdicts.
Under the handler caller, full-report-first remediation uses one correction
Executor's actual edits, focused checks and handoff; Coordinator adjudication
retains the actual confirmation stop. Standalone QA remains unchanged. After
manifest preparation, independent readiness binds its current physical path,
helper-native canonical digest and unchanged bytes before begin creates a claim.
Only that assessed manifest is supplied, and actual claim readback must match
before dispatch. Superseded valid manifests remain immutable; mismatches stop
and reconcile the same operation while native exact-request recovery remains
available without replaying dispatched scenarios or adding attempts.

Retarget-only requests take the existing approved heading-edit branch before
mandatory role dispatch, without a new Evaluator cycle, QA or release publication.
The enclosing handler owns assessment evidence and existing commit-leaf inputs
stay unchanged. Post-QA Executor delivery and independent publication assessments
follow [gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md)
and [publication evidence/recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md).
Readiness covers original due results and actual post-hook tree/parent/tested-byte
binding before the first publication mutation. QA-neutral eligibility precedes
actual equivalence approval within that boundary. Completion assesses original
Git/hosting readback and settled highlights separately from validation text.
Recover uncertain effects and settle modifying descendants and the original Job
before replacement; retain current Evaluator applicability. Historical
integrated scenarios and initial Codex observations from [EPIC-031](../roadmap/archive/README.md#epic-031-adopt-coordinator-evaluator-and-executor-roles-in-release-workflows)
are preserved in [`tests/vm/README.md`](../../tests/vm/README.md#epic-031-verification-and-directed-closeout). Finish active releases with their installed workflow before
updating; source integration establishes no installed result.

Full release mode runs the complete repository gate after metadata changes. Light mode requires explicit test confirmation for the clean exact candidate after changelog settlement and permits only release metadata changes. Every later candidate change, including a settlement or remediation commit, requires fresh confirmation or full mode before the next QA pass or metadata step.

After QA, the handler normally verifies an unchanged candidate and unchanged entry text. Where the target repository requires installed-system verification, `release-handler` follows its declared adapter/environment and [manual acceptance contract](../../plugins/aquarium/skills/release-handler/references/manual-vm-acceptance.md). A selected Haepari manual Job holds its resource across preparation, scenarios, evidence staging, verified consumer cleanup, revision-fenced completion and native collection/cleanup; nested guest fixtures stay inside the allocation. Aquarium's qualified TASK-090 policy selects `make test-vm-host MODE=manual SUITE=release-acceptance` for its registered shared VM; the guest-side gate executes inside that held Job. The dedicated test VM retains the tested Aquarium candidate, official Podway v0.2.20, both pinned skill trees and candidate status runtime after consumer cleanup. Baseline fixtures remain separate from fresh generation-2 candidate workspaces. Other repositories keep their own policy selection.

Installed evidence binds the committed pre-metadata candidate. Light-mode confirmation must cover that exact SHA. The [distribution identity contract](../../plugins/aquarium/references/haepari-integration.md#final-distribution-identity) separately reconciles the release payload with tested bytes; the local release gate retains its metadata/code-check claim. A failed full gate may use bounded public-checkpoint suffixes for diagnosis, but each cycle settles at most one correction commit and release readiness still requires one uninterrupted final aggregate from the beginning. QA-affecting corrections require a new authorized full release QA; the sole reuse exception is one approved QA-neutral direct child whose direct-QA and release-basis SHAs remain distinct.

Release-QA executors emit versioned cluster results. A full pass freezes the baseline identity, complete commit and surface matrices, cluster scenarios, findings, and evidence before remediation. An explicitly confirmed first release covers every reachable commit, including the root, and the complete current tree. Active Design Gate positive and failure scenarios are inventoried independently from release-delta coverage, frozen with the record, and retained in confirmation. Confirmation preparation derives the exact non-empty remediation range and coverage from Git, and begin atomically creates the one permitted claim by frozen-record digest. An identical repeated begin may recover the same receipt before a settlement admission exists, but begin cannot authorize another executor dispatch after admission. Finish authenticates that exact claim before creating a claim-keyed settlement admission that freezes the request, evidence digests, and terminal output path. It normalizes the physical output parent, rejects non-file or overlong basenames, reserves the admission filename without case sensitivity, and matches scenarios by stable ID rather than array position. The verdict is computed from the exact cluster bytes verified against the admission, and the admitted request converges on one immutable terminal `PASS`, `FINDINGS`, `INCOMPLETE`, or `REJECTED` result. Changed replay, inconsistent admission snapshots, and divergent concurrent settlement fail closed; a canonical malformed snapshot settles as `REJECTED`. An interrupted exact request may resume only with the admitted output path while its evidence bytes remain unchanged and the fresh request snapshot still matches. A changed request or output reports the pending admitted state until a terminal exists, and unexpected transient helper failures do not freeze a terminal rejection. These private records under `/tmp` are workflow authority for the bounded pass, not tracked repository documentation.

The handler follows the repository gate/commit order; Aquarium itself runs gates before commit. A policy-later gate is inapplicable only at its commit boundary and remains globally due before publication. Failed commit-first gates preserve the unpushed commit and require explicit disposition before history-changing correction. After applicable independent readiness, the Coordinator pushes main, creates and pushes an annotated tag, and publishes the hosted Release, using fresh v5 routing and actual grants for each action. Recovery may skip the main push when a fresh ancestry check proves that remote main already includes the release commit; remaining tag and hosted Release steps stay bound to that original SHA. Final verification distinguishes exact remote-main equality from this verified advance and respects any stricter repository policy. Opening the next Unreleased cycle remains a separate post-release action.

## Pause, Resume, and Hand Off

Aquarium never creates a shadow orchestration file. Routine continuation reconstructs state from roadmap, Git, worktree, current goal, canonical documents, and native tool evidence.

An explicit plan handoff is the sole temporary artifact exception. It is private, untracked, content-addressed, bound to one session and goal revision, reverified before use, and deleted after the owning workflow no longer needs it.

## Local correction and execution incidents

The [finding-disposition contract](../../plugins/aquarium/references/finding-disposition.md) separates impact from the need for another review. `local-verified-fix` restores an approved requirement with an isolated correction and direct authorized proof. It may resolve a source completion gap while retaining the original priority, report and assessment ordinal. The final candidate composes the reviewed basis with the exact verified delta and current criterion assessment; required final Evaluator and actual user acceptance remain separate. Missing coverage, new design or safety judgment, failed checks and effects outside the envelope cannot use this path.

An unauthorized command, read or file creation is recorded separately from product findings. Exclude unauthorized evidence, preserve the reports that remain supported, and recover only affected state or coverage under existing authority. A recorded prevention step is sufficient only when no required guarantee was lost. Standalone review remains report-only.

## Release verification scopes

The managed release gate adds bounded installed release-handler plan readiness
alongside its Task/Epic startup, stopping before settlement commit, pre-QA gates,
QA or publication. The [operator phase](../../tests/vm/recipes/scenarios/release-acceptance.md#release-startup)
and [separate feature suite](../../tests/vm/recipes/scenarios/release-orchestration.md)
separate startup from development qualification. The feature suite requires
the actual current released baseline, original native role observations and
separate consumer/native cleanup evidence; preparation is not qualification.
The original four assessments, actual operator decisions and release grants
remain authoritative.

## Cross-host skill invocation, commit gate, and manifest contracts

All 34 bundled `plugins/aquarium/skills/*/SKILL.md` files maintain bodies strictly below `24,000` decimal UTF-8 bytes excluding YAML frontmatter by moving procedural detail into `skills/<name>/references/*.md` with plugin-scoped relative links and resolving helper scripts via `<skill-directory>` (`<plugin-root>` = `<skill-directory>/../..`) under the [runtime contract](../../plugins/aquarium/references/python-runtime.md). Under the [skill invocation gating contract](../../plugins/aquarium/references/skill-invocation-gating.md), `SKILL.md` YAML frontmatter is the host-neutral gating authority while `agents/openai.yaml` remains Codex UI/policy metadata: Class 1 user-only entrypoints (15 skills, including `$aquarium:initiative-commander` and `$aquarium:tool-adoption`) and Class 2 delegated transition skills (13 skills; 28 Class 1/2 skills total) declare `disable-model-invocation: true`, Class 3 implicit-allowed utilities (6 skills) omit it with concise `160–240` character descriptions containing negative triggers, and workflow transitions or delegated subagents enter gated skills by reading `SKILL.md` and required `skills/<name>/references/*.md` directly by filesystem path. Under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md), Master's approved `Initiative Execution Envelope` explicitly authorizes `$aquarium:initiative-commander` to launch child Class 1 `$aquarium:epic-handler` and `$aquarium:epic-squad` sessions in their target repository checkouts via nested Herdr without weakening implicit auto-trigger suppression or permitting unapproved model `Skill` tool calls. For ZCode `0.18.0`, non-enforcement of `disable-model-invocation: true` (`zcode.cjs`) is a Master-approved accepted host limitation (2026-12-02) backed by explicit invocation guidance, the ZCode commit gate hook, and `$aquarium:tool-adoption`'s Stage 0 fail-closed source-repository guard; `TASK-252` UTM VM qualification verified `hosts/zcode/hooks.json` and live `zcode hooks trust` commit-gate enforcement while live standalone `zcode -p` `disable-model-invocation` runtime invocation remained `unverified` due to guest CLI auth limits.

The shared PreToolUse commit gate ([`task_commit_gate.py`](../../plugins/aquarium/hooks/task_commit_gate.py)) handles both AGY `toolCall` payloads (`toolCall.args.CommandLine` or `command`, and `Cwd` with top-level `cwd` fallback) and Claude Code/Codex/ZCode `tool_input.command` payloads: valid non-blocked commands emit empty stdout, empty stderr, and exit `0` across all four hosts; denials emit `{"decision": "deny", "reason": "..."}` JSON on `stdout` with exit `0` for AGY, and emit `hookSpecificOutput` JSON (`permissionDecision: "deny"`) on `stdout` with exit `0` for Claude Code, Codex, and ZCode. the gate unwraps `sh`/`bash`/`zsh`/`dash`/`ksh` `-c` and `eval` up to `MAX_SHELL_DEPTH = 16` (failing closed past max depth whenever `git` and `commit` tokens appear, regardless of roadmap enrollment); in roadmap repositories, it additionally denies wrapped commits even when `AQUARIUM_COMMIT_GATE=task-commit-v1` is set, normalizes unquoted redirections and mixed parenthesis/separator punctuation with balanced `$(...)` extraction, and denies forbidden post-`commit` flags/pathspecs (`-n`/`--no-verify`, `-a`/`--all`, `-i`/`--include`, `-o`/`--only`, `--interactive`, `-p`/`--patch`, `--author`, `--pathspec-from-file`, and positional pathspecs) while keeping non-roadmap repositories exempt from roadmap rules and preserving attached-only `-u`/`-S` and canonical `task-commit` forms. Hook registrations are isolated per host—AGY root [`hooks.json`](../../plugins/aquarium/hooks.json) and `hosts/{claude,codex,zcode}/hooks.json`—without a conflicting shared default `hooks/hooks.json`, while `plugins/aquarium/agents/` and reserved root files stay prohibited. Across all four hosts, [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md) (amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3) establishes a three-tier runtime adapter: host-neutral [`host-runtime-adapter.md`](../../plugins/aquarium/references/host-runtime-adapter.md) (Delivery plus `EPIC-045`-ready Release `EX`/`EV`/`SO` role slots, five-dimension capability matrix, adapter resolution order, and fail-closed Herdr boundaries), four per-host profiles ([AGY](../../plugins/aquarium/references/hosts/agy.md), [Claude Code](../../plugins/aquarium/references/hosts/claude.md), [Codex](../../plugins/aquarium/references/hosts/codex.md), and [ZCode](../../plugins/aquarium/references/hosts/zcode.md)), and synchronized host entrypoints ([`rules/aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md) and [`hosts/claude/adapter.md`](../../plugins/aquarium/hosts/claude/adapter.md)). On AGY, routine delegation stays Invoke-First (`research` static reviewers/evaluators, narrowed `define_subagent` shell verifiers/`SO`/`release-qa` clusters, and sole-Writer `self` on `inherit` with opt-in single-Writer `workspace: "share"` patch-harvest), while Master-gated selective `swarm` covers single-host AGY `epic-handler` live-catalog pinning (`swarm{action:"models"}`, `applied.model`/`observed.model` provenance with `adaptive_roles.py`/`adaptive_squad.py` unchanged), profile-omitted same-model `epic-squad` board coordination (per-role pinning and cross-model switching forbidden), and `release-qa` (pre-disclosed quota-recovery authority only); silent `swarm{action:"model"}` swaps, hardcoded transient model IDs, `plugins/aquarium/agents/`, and `/teamwork` remain prohibited. Claude Code loads four `aquarium:{evaluator,operator,support-operator,subagent-reviewer}` definitions from [`hosts/claude/agents/`](../../plugins/aquarium/hosts/claude/agents/) via `.claude-plugin/plugin.json` (`model: inherit`, no default `isolation: worktree`, `tools: Read, Grep, Glob, Bash` plus instruction-level read-only `Bash` on `evaluator`/`subagent-reviewer`, `disallowedTools: Agent` with Writer/shell tools on `operator`/`support-operator`, and formal v1 `bind_claude_delivery.py` isolated on `general-purpose`), and inspects Claude MCP cross-scope `command + args` duplicates across `$CLAUDE_CONFIG_DIR`. Codex uses ordinary v3 native subagents on sequential shared checkouts while keeping `native-agent-mappings.md` reserved for formal v1. ZCode `0.18.0` routes via shared skills and built-in `Agent` tools without `<plugin>/agents/`, scopes `$use-herdr-zcode` strictly to Herdr Squad `Support Operators`, validates `.strict()` `mcp.servers` in `cli/config.json` and repo configs (`timeoutMs`, `alwaysLoad: false`, `env.HAEPARI_HOME`), and diagnoses legacy `aquarium-for-glm` orphans and `workspace-hook-trust-v1.json` read-only. Live four-host delegation—including AGY `workspace: "share"` patch-harvest and Master-authorized `epic-handler` selective `swarm` pinning—passed pre-publication UTM macOS VM `four-host-qualification` (`6/6 PASS`) and AGY-primary `release-acceptance` (`12/12 PASS`) ahead of `v0.1.24`, while live post-publication four-host installs and Master's independent four-host verification remain separate. Product runtime tools (`aquarium-status`, `inspect_versions.py`), build/policy checks (`Makefile`, release policy), and VM packaging/acceptance resolve only the four explicit hidden manifest paths (`.antigravity-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.zcode-plugin/plugin.json`) via the fail-closed stdlib resolver ([`plugin_manifest.py`](../../plugins/aquarium/shared/plugin_manifest.py)), requiring at least one regular non-symlink manifest (`1..4`) and rejecting malformed JSON, missing `name`/`version`, or cross-manifest identity/version disagreement; deterministic per-host builders in `tests/vm/candidate_artifact.py` (`build_host`) exclude foreign-host metadata before stamping `-dev.<sha>`, and all existing single-repo Podway `v3` procedure/reusable assets remain byte-identical alongside the additive reusable `aquarium-initiative-v3` pair.
