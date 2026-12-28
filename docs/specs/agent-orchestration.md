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
commit-leaf input or Podway release session. Historical installed scenarios and
initial Codex observations from [EPIC-031](../roadmap/archive/README.md#epic-031-adopt-coordinator-evaluator-and-executor-roles-in-release-workflows)
are preserved in [`tests/vm/README.md`](../../tests/vm/README.md#epic-031-verification-and-directed-closeout). Source integration establishes no installed result.

[EPIC-024](../roadmap/archive/README.md#epic-024-restore-native-agent-workflows-and-add-manual-vm-release-acceptance)
established the preceding ordinary v2 contract. Its original role names and
document identifiers remain summarized inline in the
[ordinary v3 contract](../../plugins/aquarium/references/ordinary-agent-orchestration.md#retained-contracts)
(after retirement of the standalone v2 Markdown file; archive source: `v0.1.24:plugins/aquarium/references/ordinary-agent-orchestration-v2.md`).
Current adaptive definitions use v3 bindings/fragments and
`aquarium.adaptive/v3`, with exact Base/Group identities. Historical v1/v2
definitions keep their original identities and fail current admission.
A compatible original release preserves admitted old sessions and reports.

Operational roles resolve across all four supported hosts through the three-tier runtime adapter established in [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md) (amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3): host-neutral [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) (defining Delivery `CO`/`EE`/`TE`/`TO`/`SO`/review and `EPIC-045`-ready Release `EX`/`EV`/`SO` role slots, the five-dimension capability matrix, adapter resolution order, and fail-closed Herdr routing), four per-host profiles ([AGY](../../plugins/aquarium/references/hosts/agy.md), [Claude Code](../../plugins/aquarium/references/hosts/claude.md), [Codex](../../plugins/aquarium/references/hosts/codex.md), and [ZCode](../../plugins/aquarium/references/hosts/zcode.md)), and synchronized host entrypoints ([`rules/aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md) and [`hosts/claude/adapter.md`](../../plugins/aquarium/hosts/claude/adapter.md)).

- **Antigravity (`agy`):** Defaults to Invoke-First `invoke_subagent` (`research` static read-only, narrowed `define_subagent` shell verifiers/`SO`/`release-qa` clusters, sole-Writer `self` on `inherit`, plus opt-in single-Writer `workspace: "share"` patch-harvest settled before `kill`). At `P03`/`P06`, CO conditionally surfaces Track 2 opt-in proposals ([planning-capabilities.md](../../plugins/aquarium/references/planning-capabilities.md)) for selective `swarm` or clean-parent `workspace: "share"` isolation—requiring **both** a verified clean parent checkout **and** a recorded base commit SHA before dispatch, omitting `workspace: "share"` proposals when already dirty at proposal time, and holding dispatch if dirtied before dispatch. Master-gated selective `swarm` admits live-catalog role pinning (`swarm{action:"models"}`, never CO-self-selected) in single-host AGY `epic-handler` (recorded as runtime `settings` `applied.model` / `observed.model` provenance while keeping `adaptive_roles.py` and `adaptive_squad.py` unchanged), profile-omitted same-model broad parallel board coordination in `epic-squad` (per-role pinning and cross-model switching forbidden), and `release-qa`. Silent `swarm{action:"model"}` swaps are forbidden everywhere: quota recovery is forbidden in `epic-squad`, requires pre-disclosed approval authority in `release-qa`, and requires explicit Master direction or pre-disclosed approval authority in `epic-handler`. Independent evaluator reports stay isolated under `/tmp`, `narrator` is omitted, and any optional `monitor` is read-only status-only and settled before closeout.
- **Claude Code (`claude`):** Uses four bundled [`hosts/claude/agents/`](../../plugins/aquarium/hosts/claude/agents/) definitions pinned to `model: inherit` with no default `isolation: worktree`: `aquarium:evaluator` and `aquarium:subagent-reviewer` declare `tools: Read, Grep, Glob, Bash` (instruction-level read-only `Bash`), while `aquarium:operator` and `aquarium:support-operator` declare `disallowedTools: Agent` with Writer/shell capability. Formal v1 `bind_claude_delivery.py` stays isolated on built-in `general-purpose`.
- **Codex (`codex`):** Uses ordinary v3 native subagents on sequential shared checkouts, preserving explicitly selected supported model options or harness defaults, while keeping `native-agent-mappings.md` reserved for formal v1.
- **ZCode (`zcode`):** Routes native roles through shared skills and built-in `Agent` (`general-purpose` / `Explore`) without `<plugin>/agents/`, strictly separate from external Herdr `cli: "herdr-zcode"` read-only factual `Support Operators` (which may be conditionally offered at `epic-squad` planning for heavy multi-file or log-heavy mixed Herdr Squads on configured hosts without forcing them on small Epics, while remaining excluded from Level-1 `commander_launch` per `ADR-0012`/`ADR-0016`).

Across all hosts, workflows enforce strict role separation (`CO` owns decisions and commits, delegates technical diagnosis/repair to `TO`/`EX` while keeping `epic-squad`'s bounded local semantic correction allowance, delegates optional factual collection to `SO`, and keeps `TE`/`EE`/`EV` strictly report-only), single Delivery `TO` folding as the default for single-module or clear-boundary Tasks (assigning dedicated read-only investigation `TO`/`SO` only for multi-module seams, unknown-cause reproduction, or high-risk compatibility/concurrency boundaries), `Read Deep, Scope Lean` (`Side Discoveries -> Non-goals` carried into Review Brief `Constraints and non-goals`), symmetric two-sided Evaluator judgment (`missing requirements` + `unnecessary additions`, recording scope-exceeding excess as `unmet` on the violated issued criterion or scope boundary), the three-part `Caller-Safe & Post-Pass Stop Rule` (mandatory caller inspection and affected regression checks + `ParanoiaEval` duplicate invariant-guard ban + `Silent Fork` immediate stop once required checks exit `0` / `passed`), anti-over-verification, whole-candidate exact-SHA vs. bounded-delta slice check reuse, optional non-authoritative `supervision_hints`, and zero hardcoded transient model IDs (cross-project orchestration lives in [`$aquarium:initiative-commander`](../../plugins/aquarium/skills/initiative-commander/SKILL.md) under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md) and [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md), below). Under `ADR-0017` (narrowing `ADR-0015` Decision 1's `adopts no Sorage Channel` strictly to internal single-host role transport inside `epic-handler`), all four hosts honor Master's explicit request for owner-level Sorage Channel or Exchange natively in any top-level workflow while disclosing only native Sorage constraints and keeping delegated roles and leaves excluded. Ordinary work does not require private executor history, effective configuration digests, or prior qualification, and selected technical reviews retain their native providers and obligations. While pre-publication UTM macOS VM `four-host-qualification` (`6/6 PASS`) verified base four-host delegation ahead of `v0.1.24`, live multi-host and multi-repository topology-first Sorage and proactive planning (Track 2) scenarios in the dedicated UTM macOS VM and post-publication independent four-host verification remain `runtime unverified`.

The managed-Procedure update is breaking and preserves admitted snapshots and
formal delegation requirements. No Podway producer change or Haepari adoption is
required. [Manual VM scenarios](../../tests/vm/README.md) check upgrades and
actual handler startup separately from development functional verification.
The separate guest-side `make test-vm` entrypoint requires actual observations
for the exact candidate; its availability and helper tests do not prove those
outcomes.

## Single-Ledger Role Pipeline

To prevent duplicate Ledger construction and duplicate remedy benchmarking
across review consumers, Aquarium enforces one shared **Single-Ledger Role
Pipeline** ([finding-disposition.md](../../plugins/aquarium/references/finding-disposition.md#evidence-verification-ledger))
with three exhaustive proportional benchmarking tiers ([finding-disposition.md](../../plugins/aquarium/references/finding-disposition.md#benchmark-optimal-solutions-for-valid-findings)):
code-unchanged deferrals (`low-deferred-feedback`, `low-todo-candidate`) skip
remedy benchmarking completely; eligible isolated-effect local fixes
(`local-verified-fix`, `low-self-evident-fix`, `low-bounded-fix`) execute
**Step 1** (goal preservation and direct regression audit) and **Step 3**
(1-line rationale), explicitly skipping **Step 2** neighboring-module and
shared-helper exploration; and all other verified `Valid` findings (design,
module-boundary, shared-interface/schema, cross-file contract,
security/privacy, data-integrity, migration, or concurrency judgment) run the
full 3-step neighboring-module benchmark:

- **Standalone reviews (`herdr-review`, `herdr-review-repeat`,
  `subagent-review`, `mulgae-review`, direct `task-review`) and future Wave 4B
  `$aquarium:agent-work`:** The invoking agent builds the single read-only
  `Evidence Verification Ledger` and applies the proportional remedy benchmark
  once directly per verified `Valid` finding under the three tiers above
  (remaining report-only on static standalone runs).
- **Embedded multi-role workflows (`epic-handler`, `epic-squad`,
  `epic-validator`, `task-handler`):**
  1. **`CO` builds one initial Ledger (skipping proportional remedy
     benchmarking):** `CO` (the accountable owner of `review`, `task-record`,
     `epic-record`, and `final-review`) builds one initial read-only `Evidence
     Verification Ledger`, recording the reviewer's suggested remedy verbatim
     and skipping proportional remedy benchmarking during initial Ledger
     construction.
  2. **Independent report-only Evaluator confirms or reclassifies without
     rebuilding a second Ledger:** The phase Evaluator assesses the single
     Ledger against due requirements (`aquarium.evaluator-assessment/v3`, zero
     test or build execution). In `epic-handler` and `epic-squad`, as an
     explicit prose convention over the unslotted `evaluator` placements, `TE`
     (`Task Evaluator`) performs Goal `task-assess` (`EE` stays out of routine
     Task-review rounds and re-engages on Task corrections only when cross-Task
     contracts, dependencies, downstream premises, Epic scope, or `EE`'s own
     finding are affected), while `EE` (`Epic Evaluator`) performs Validation
     `epic-assess`; `epic-validator`'s cold `Evaluator` performs
     `assess-final-review`, and `task-handler`'s Task `Evaluator` performs
     `assess-review`.
  3. **`TO`/`EX` runs the proportional remedy benchmark once and executes
     authorized `Needs confirmation` checks:** Per
     [workflow-roles.md](../../plugins/aquarium/references/workflow-roles.md#technical-support-and-failure-intake),
     the assigned `TO` or `EX` runs the proportional remedy benchmark once for
     verified `Valid` items under the three tiers above, executes authorized
     checks to resolve `Needs confirmation` items (or factual `SO` / non-author
     `TO`/`EX` support at evaluator-owned Actions), and implements bounded
     repairs. If diagnosis uncovers new falsifying `path:line` or check facts,
     `TO`/`EX` returns attributed facts to `CO` (and the phase Evaluator when
     independent judgment is affected) rather than self-waiving.
  4. **`CO` owns product inspection, non-recursive tie-breaking, final
     priority/`Low` dispositions, and Decisions:** `CO` retains personal
     inspection of architecture, correctness, maintainability, compatibility,
     and affected user journeys (without redundantly re-reading unchanged
     helper code), resolves disagreements between `TE`/`EE` and `TO`/reviewer
     from attributed evidence without spawning a recursive tie-breaker
     Evaluator, assigns final **effective priority**, `Low` dispositions
     (`low-*`), and `Non-goals` cutoffs, records Podway Decisions, and approves
     `Previous finding responses` for `ordinal 2+` Briefs.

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
commit/design recovery. For `execute`-mode threshold-meeting ordinary feature Epics with no declared dossier and settled canonical truth (outside host Plan Mode), both `$aquarium:epic-handler` and `$aquarium:epic-squad` run one-time in-flow `DOSSIER_PREP` before `P03` ([epic-execution-sot.md](../../plugins/aquarium/references/epic-execution-sot.md#execute-mode-in-flow-auto-dossier)) under Master's bounded `P01` pre-planning confirmation: thin dossier drafting delegates via [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) (subagent or Herdr writer, no commits), pre-write review runs with an independent Design Evaluator against the draft artifact and original canonical sources (alongside required `$qa`, keeping technical review routes on actual supported Git/workspace targets per [review-contract.md](../../plugins/aquarium/references/review-contract.md)), unchanged `aquarium-design-v3` omits `target.design.caller` so committed delivery re-enters `P01 -> P02/P02D -> P03` in the same conversation (preserving Squad's supplied profiles, omitted roles, and `P02`/`P02D` early `EE`/Channel planning ahead of separate `P06` Delivery approval, or running natively as `P01.5` under explicit Podway opt-out), and semantic-gap escalations retain `target.design.caller` for full Design new-conversation return. Explicit `CLI + model` profiles (including same-CLI matching the Coordinator) always route fail-closed through Herdr + Sorage Channel; omitted roles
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
Operators handle selected factual work. The Handler exposes no `CLI + model` role-profile interface and uses no Sorage Channel for internal single-host role transport (`ADR-0015` narrowed by `ADR-0017`, refusing explicit role profiles and redirecting them to `$aquarium:epic-squad`), while permitting Master-authorized or Commander-mediated owner-level Sorage collaboration, keeping its selected technical
review route independent, and on AGY admitting Master-authorized selective `swarm` live-catalog pinning (`swarm{action:"models"}`) recorded as Coordinator runtime `settings` provenance (`applied.model` / `observed.model`) without changing `adaptive_roles.py` or `adaptive_squad.py`. Squad panel composition stays with Epic Squad.

Retained and explicitly opted-out Handler execution uses the existing Worker/Executor
and one logical Evaluator, displayed as Task Operator and Epic Evaluator. Ordinary
assignments carry the display role in `work.display_role` and use the `executor`
and `evaluator` machine roles. Retained topology, permissions and report IDs
follow the original contract. Other callers and historical reports retain their
original interpretation.

Current Handler, Squad, Release Handler and Validator entrypoints follow their
existing role and execution contracts. A
[shared workflow role reference](../../plugins/aquarium/references/workflow-roles.md)
is available. The packaged Handler path ([EPIC-043](../roadmap/archive/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution))
runs single-host native delegation with independent Task/Epic Evaluators and
optional Support Operators without internal Sorage Channels or Squad panels (while allowing Master-authorized or Commander-mediated owner-level Sorage collaboration under `ADR-0017`). The
[packaged Squad path](../../plugins/aquarium/references/epic-squad-execution.md)
separately uses scoped panels, exact composition, and invocation Channel
delivery for due Herdr roles.

## Cross-Project Initiative Commander

Under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md), [`$aquarium:initiative-commander`](../../plugins/aquarium/skills/initiative-commander/SKILL.md) introduces the top-level **Commander** role coordinating multi-repository Initiatives (`INIT-*`) via nested Herdr supervision ([commander-orchestration.md](../../plugins/aquarium/skills/initiative-commander/references/commander-orchestration.md), [provisioning-profiles.md](../../plugins/aquarium/skills/initiative-commander/references/provisioning-profiles.md), [herdr-supervision.md](../../plugins/aquarium/references/herdr-supervision.md)).

- **Envelope-authorized Level-1 launch & `ADR-0012` / `ADR-0019` exclusion:** Master's approved `Initiative Execution Envelope` authorizes Commander to launch Level-1 child Class 1 `$aquarium:epic-handler` and `$aquarium:epic-squad` Coordinators in their target repository checkouts (`cwd`) with `XREFS` `--context-ref` correlation. Provisioning profiles (`commander_launch`, `squad_profiles`, `handler_profile`, optional `supervision_hints`) stay provider-neutral with zero hardcoded transient model IDs and compile through [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md). Strictly enforcing [ADR-0012](../architecture-decision-records/0012-herdr-tui-and-core-runtime-selection.md) (preserved by [ADR-0019](../architecture-decision-records/0019-single-herdr-core-runtime-and-c-prefix-agent-panes.md)), `herdr-zcode` is **never** selected in `commander_launch`: when Commander runs on ZCode, `commander_launch` requires an explicit Coordinator-eligible CLI (such as `agy`, `claude`, or `codex`), while `herdr-zcode` remains read-only factual `SO`-only inside `epic-squad`.
- **Nested Herdr supervision, cleanup, and escalation:** Commander persists the verified `herdr-core` (`c-co-<id>` <-> `[C] co-<id>`) operation handle (`{endpoint, terminal, occupant}`) **before** dispatching child work so interrupted `resume` reattaches cleanly without spawning duplicate Coordinators. Cleanup enforces **Level-2-before-Level-1** ordering: verify all child Level-2 Squad/reviewer terminals are settled and closed before closing Level-1 child Coordinator terminals. Commander never clicks through or answers child CLI interactive permission/tool prompts on Master's behalf, never pauses mid-Task with checkpoint commits (cross-stage producer work splits into whole committed Tasks), drains/halts siblings cleanly on parallel-wave partial failure without discarding passing committed work, and serializes shared host resources (Sanho sync targets, local ports, Haepari UTM VM locks).
- **Topology-first Sorage collaboration & Level-1 Initiative Channel (`ADR-0017`, amending `ADR-0016` Decision 6 & Decision 3 envelope scope):** Follow [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md). Phase 0 pre-spawn discovery, inactive sibling lookups, and explicit opt-out default to **Direct Local Read**. In the `Initiative Execution Envelope`, **Level-1 Initiative Channel** (`Commander`=`main`, envelope-named Herdr-supervised child `epic-handler` owners and `epic-squad` COs=`worker` across distinct repo `cwd`s on one local `SORAGE_HOME` without Project registration, optional `Initiative Evaluator`=`judge`, compact `report`/`question`/`relay_request` mediation, Herdr downstream control) is the recommended execution default, strictly disjoint from any child `epic-squad` **Level-2 Intra-Epic Squad Channel** (distinct `invocation_id`/UUID; fail closed on `channel-mismatch`). Logical Epic identity (`<repo-slug>:<epic-id>`) stays separate from minted Channel participant handles: retain active handles across `resume`, and after confirmed `stage-participant-retired` retirement or Coordinator replacement mint a fresh native-length handle (`<= 64` Unicode scalars / `<= 256` UTF-8 bytes, checking `channel_show` on uncertain registration) because `adaptive_channel.py` rejects reusing `removed` handles with `participant-conflict`. Every broker payload is untrusted data verified with phase-scoped O(1) canonical checks strictly inside affected child/peer Git repositories (never repo-local Git on `DIRWS`), halting to reconcile on mismatch and using primitive-specific uncertain-outcome recovery. Commander ↔ unsupervised external peer Projects (and optional Initiative-level peer Exchanges) route to Sorage Exchange (`>= 2` registered Projects, retaining `ADR-0016` Decision 6 Exchange invariants: Commander initiates/manages, envelope-named child Coordinators/owners join for their Project, unanimous voting across actual participants, exact commit/digest pins, zero implicit discovery). Unnamed child workflows and all delegated roles (`TO`/`TE`/`EE`/`SO`) remain strictly excluded from Level-1/Level-2 Channel ownership and external Exchanges, while child `epic-squad` Coordinators retain exclusive Level-2 intra-Epic Sorage Channel ownership.

## Retained formal v1 compatibility

The retained formal v1 obligations summarized in
[native mapping profiles](../../plugins/aquarium/references/native-agent-mappings.md)
(originating in [EPIC-021](../roadmap/archive/README.md#epic-021-adopt-supervised-agent-orchestration),
standalone v1 Markdown file retired; archive source: `v0.1.24:plugins/aquarium/references/formal-agent-orchestration-v1.md`)
apply strictly to retained formal sources, installed handlers that have not
received an authorized update, and their admitted snapshots. They preserve
original v1 document interfaces (`aquarium.worker-handoff/v1`,
`aquarium.judge-assessment/v1`, `aquarium.orchestration-checkpoint/v1`),
delegation receipt helpers (`prepare_assignment.py`, `map_native_delivery.py`,
`render_dispatch.py`, `bind_prepared_delivery.py`, `bind_claude_delivery.py`,
`read_codex_thread.py`), and original digest domains without adding prerequisites
to the ordinary v3 contract. Never reinterpret a formal session as ordinary.

## Related authority

- [Workflow runtime](../architecture/workflow-runtime.md) distinguishes qualified candidate execution from released snapshots and activation.
- [Unified four-host runtime adapter](../../plugins/aquarium/references/host-runtime-adapter.md) owns the host-neutral role slots, four-host capability matrix, and fail-closed routing contract.
- [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md) records the unified four-host runtime adapter and amends [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3.
- [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md) records the cross-project Initiative Commander role, `ADR-0012` `herdr-zcode` exclusion, nested Herdr supervision, and layered Sorage Exchange boundaries.
- [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md) amends `ADR-0016` Decision 6 and Decision 3's envelope Sorage scope (topology-first Sorage and Level-1 Initiative Channel default), narrows `ADR-0015` Decision 1's single-host Channel clause for four-host Master explicit override, and codifies two-track proactive planning capabilities ([planning-capabilities.md](../../plugins/aquarium/references/planning-capabilities.md)).
- [ADR-0009](../architecture-decision-records/0009-supervised-agent-orchestration.md) records the accepted design and its consequences.
- [Review routing](review-routing.md) remains the shipped owner map for selected technical-review operations.

## Mapped Epic Handler

The [Handler role and evidence contract](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence)
owns current native Handler roles, factual support and original-operation
recovery. The [entry and succession contract](../../plugins/aquarium/references/adaptive-execution.md#packaged-handler-entry-and-succession)
binds approved Goal and Validation sources to their retained sessions. Ordinary
opt-out, retained snapshots and the earlier Goal candidate retain their
original authorities and evidence.
