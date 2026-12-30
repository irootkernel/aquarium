# Workflow Runtime

An Aquarium workflow is an instruction-driven state machine executed by the active supported host agent (Antigravity AGY, Claude Code, Codex, or ZCode). The owning skill determines which repository authorities must be read, which effects are permitted, and which proof is required before a phase can advance.

## Invocation Path

1. The host agent matches an explicit user request to a public skill (or explicit user-invocation guidance in ZCode `0.18.0`, where `disable-model-invocation: true` is not enforced by the CLI). A parent skill may call a documented leaf skill when its contract authorizes that handoff.
2. The skill reads repository guidance, the named source of truth, Git state, and any required Procedure or tool state before proposing a change. During planning, design, refactor, diagnosis, validation, and pre-plan discovery across eleven workflows, Track 1 read-only enrichment ([planning-capabilities.md](../../plugins/aquarium/references/planning-capabilities.md)) automatically queries `$lore-query` commit trailers and CLI-first `$use-gaori-status` (`runs stats` for `base`/`deploy`/`test-release`, zero wall-clock gates) as untrusted advisory context (zero approval, Plan-Mode safe, `<= 5s` non-blocking skip). On `aquarium-test-contract/v2` repositories, verification executes through mandatory outer-layer `$use-gaori` (`base` in Tier 1, `base`+`deploy` in Tier 2, `base`+`deploy`+`test-release` pre-QA in Tier 3).
3. Read-only discovery establishes exact scope and reports ambiguities. Discovery alone does not authorize setup, mutation, provider use, commits, or publication. When concrete local signals justify it, Track 2 conditionally surfaces concise Timing A/B opt-in proposals (topology-first Sorage, AGY selective `swarm`/clean-parent `workspace: "share"`, mixed-Squad read-only `herdr-zcode` `SO`) with zero prompt fatigue on routine single-repo work, zero mutations in `plan-only`/`plan-handoff` or Plan Mode (honoring ZCode `0.18.0`'s non-enforced `disable-model-invocation` caveat), and strict explicit-only exclusions keeping `$use-sanho`, `$use-dolgorae`, deferred Haeryong (`$use-haeryong`) & `$stack-diagram`, and Sorage `Project Memo` explicit-only.
4. The workflow requests approval at the boundary named by the owning contract. Approval is invalidated when the displayed target or exact diff becomes stale.
5. The host agent performs only the approved effect, then re-observes the relevant authority rather than assuming success from command acceptance.
6. Verification records the claim that was actually proven. The owning workflow either advances, hands off a bounded result, or stops with a concrete blocker.

## Host-Native Dispatch, Gating, and Hooks

- **Shared skills & gating:** All 34 `SKILL.md` bodies stay under `24,000` decimal bytes via `skills/<name>/references/`, applying 3-class `disable-model-invocation: true` gating on 28 explicit workflows (15 Class 1 + 13 Class 2, including `$aquarium:initiative-commander`'s envelope-authorized child Class 1 launch via nested Herdr) and `160–240`-char descriptions on 6 Class 3 utilities.
- **Host delegation (three-tier runtime adapter):** [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md) (amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3) routes delegation through [`references/host-runtime-adapter.md`](../../plugins/aquarium/references/host-runtime-adapter.md) (Delivery `CO`/`EE`/`TE`/`TO`/`SO`/review and `EPIC-045`-ready Release `EX`/`EV`/`SO` role slots), four per-host profiles ([AGY](../../plugins/aquarium/references/hosts/agy.md), [Claude Code](../../plugins/aquarium/references/hosts/claude.md), [Codex](../../plugins/aquarium/references/hosts/codex.md), and [ZCode](../../plugins/aquarium/references/hosts/zcode.md)), and synchronized host entrypoints ([`rules/aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md) and [`hosts/claude/adapter.md`](../../plugins/aquarium/hosts/claude/adapter.md)). Resolution runs in fixed order: resolve active host -> load `references/hosts/<host>.md` -> bind native or fail-closed Herdr route -> keep Podway, Sorage Channel/Exchange, Haeryong, Git staging, and commits Coordinator-only.
  - **AGY:** Defaults to Invoke-First `invoke_subagent` (`research` static roles, narrowed `define_subagent` shell verifiers/`SO`/`release-qa`, sole-Writer `self` on `inherit` plus opt-in single-Writer `workspace: "share"` patch-harvest settled before `kill`). At `P03`/`P06`, CO conditionally surfaces Track 2 proposals for selective `swarm` or clean-parent `workspace: "share"` isolation (requiring both a verified clean parent checkout and a recorded base SHA before dispatch, omitting proposals when dirty and holding dispatch if dirtied before dispatch). Master-gated selective `swarm` supports single-host AGY `epic-handler` live-catalog pinning (`swarm{action:"models"}`, never CO-self-selected; recorded as local runtime `settings` `applied.model` / `observed.model` provenance while keeping `adaptive_roles.py` and `adaptive_squad.py` unchanged), profile-omitted same-model `epic-squad` board coordination (per-role pinning and cross-model switching forbidden), and `release-qa`. Silent `swarm{action:"model"}` swaps are forbidden everywhere (`epic-squad` forbids cross-model switching; `release-qa` requires pre-disclosed approval authority; `epic-handler` requires explicit Master direction or pre-disclosed approval authority).
  - **Claude Code, Codex, and ZCode:** Claude Code binds four `model: inherit` [`hosts/claude/agents/`](../../plugins/aquarium/hosts/claude/agents/) profiles (`tools: Read, Grep, Glob, Bash` + read-only `Bash` discipline on `evaluator`/`subagent-reviewer`; `disallowedTools: Agent` with Writer/shell tools on `operator`/`support-operator`; formal v1 `bind_claude_delivery.py` on `general-purpose`). Codex uses ordinary v3 native subagents on sequential shared checkouts (`native-agent-mappings.md` reserved for formal v1). ZCode routes via shared skills and built-in `Agent` without `<plugin>/agents/`, distinct from external Herdr `cli: "herdr-zcode"` factual `SO` (conditionally offered at heavy mixed `epic-squad` planning on configured hosts).
  - **Fail-closed routing, guardrails, and verification boundary:** In `epic-squad`, any explicit `CLI + model` profile (including same-CLI) routes fail-closed through single-runtime `herdr-core` (`hc`, `[C]` Space/Tab planning via `shared/herdr_core_pane.py`, [ADR-0019](../architecture-decision-records/0019-single-herdr-core-runtime-and-c-prefix-agent-panes.md)) + Sorage Channel; `epic-handler` refuses explicit `CLI + model` profiles and redirects them to `epic-squad`, keeping internal single-host role delegation Channel-free (`ADR-0015` narrowed by [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md)) while all four hosts honor Master's explicit owner-level Sorage Channel or Exchange override natively via [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md). Under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md), `$aquarium:initiative-commander` compiles provider-neutral provisioning profiles through this adapter while excluding `herdr-zcode` from `commander_launch` per `ADR-0012`. Workflows support optional non-authoritative `supervision_hints`, enforce strict role separation, anti-over-verification, and exact-SHA whole-candidate vs. bounded-delta slice check reuse, and forbid hardcoded transient model IDs, `plugins/aquarium/agents/`, and `/teamwork`. While pre-publication UTM macOS VM `four-host-qualification` (`6/6 PASS`) verified base four-host delegation ahead of `v0.1.24`, live cross-project Initiative, multi-host topology-first Sorage, and proactive planning (Track 2) scenarios in the dedicated UTM macOS VM and post-publication independent four-host verification remain `runtime unverified`.
- **Isolated hooks:** `task_commit_gate.py` runs under root `hooks.json` (AGY) or `hosts/{claude,codex,zcode}/hooks.json`, translating `toolCall` vs `tool_input` payloads without a shared `hooks/hooks.json`.

## Procedure-Backed Lifecycles

Aquarium admits an exact v3 Base, Execution Group v1 and v3 binding for the
selected entrypoint, route, and Store 18 workspace (default Git worktree or
explicitly opted-in standalone non-Git directory workspace under
`podway.workspace/v4` via global `--workspace <PATH>`, with optional
attribution-only `XREFS` `--context-ref` on `start`). The immutable Base owns
the Anchor, approvals, approved application, commit gates and terminal proof.
The Coordinator with the current cursor activates the qualified Group, checks
independent results and returns its terminal items to the Base. An authorized
replan returns to the Anchor and retains predecessor work and review authority.
Verify Writer/descendant settlement before replan or goal revision and current
authority before rework. See the
[regression and receipt contract](../../plugins/aquarium/references/adaptive-execution.md#design-regression)
for exact recovery. Release handler remains `procedure: null`.

Podway activation is workspace-local runtime state. A Procedure file in this plugin proves only the source that Aquarium can install; it does not prove installation, activation, session state, or downstream execution in another repository or standalone directory workspace.

### Adaptive Procedure Composition and Retention

The [adaptive Procedure contract](../../plugins/aquarium/references/adaptive-procedures.md) separates definition bindings from native Podway execution without adding an external scheduler or central state. Selected admission validates exact known or composed Procedure v3 Base and Execution Group v1 pairs (flattening whole/fragment imports and explicit control/evidence/rework ports while preserving native semantic operation identities), retains complete self-contained ignored bundles atomically, and resolves them by native tuple across the worktree. Unexpected active-topology replacement uses one explicitly consented native atomic preserve-start with archived lineage and same-key recovery, while optional reusable library preservation requires explicit content consent after original finalization ([procedure-promotion.md](../../plugins/aquarium/references/procedure-promotion.md)).

## Leaf Handoffs

The task lifecycle separates planning, implementation, verification, refinement, documentation, review, closeout, and commit work. Each leaf receives a bounded task and returns a result suitable for its parent. A successful leaf result is not permission to skip later acceptance or Git checks.

The epic lifecycle coordinates multiple task lifecycles and a cold validation pass. Cross-repository dependencies remain owned by their repositories and require the exact downstream commit plus independent revalidation before Aquarium can treat them as satisfied.

## Failure and Recovery

Workflows prefer re-observation over replay. Unknown or interrupted external execution is quarantined until its actual state can be resolved. A retry never widens authority, and successful earlier effects are not rolled back automatically unless the owning contract explicitly provides a safe recovery action.

## Release orchestration target

The [release target contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
defines a non-Podway release invocation with `procedure: null`, leaving unrelated
development sessions intact. On `aquarium-test-contract/v2` repositories,
[preparation/QA handoffs](../../plugins/aquarium/skills/release-handler/references/release-preparation.md),
[gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md),
and [publication recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md)
compress the 5-stage pre-freeze convergence lifecycle onto a **2-Gate Execution
Envelope**: `Pre-Gate 1` performs zero-stop read-only discovery; `Gate 1`
(`Release Execution Envelope`) approves target SemVer, mode, Stage 1 settlement
diff, Stage 1–2 plans, conditional one-time `approved_qa_neutral_descendant`
pre-authorization (one pure non-distributed `tests/manual-e2e/**` direct child
proven across all six conditions by the independent Evaluator), Stage 4–5
metadata/gate commands, optional provisional next-cycle `Unreleased` heading, and
bounded local `$aquarium:task-commit` authority (`settlement`, non-distributed
`tests/**` & `tests/manual-e2e/**` curation, Stage 4 `[REL]`), running Stages
1–5 local gate + `Publication readiness` continuously; `Conditional Stop 1-A`
pauses strictly on the five boundary exceptions (distributed/`CHANGELOG.md`
semantic drift, post-`[REL]` Stage 5 failure on `commit-before-gate` repos,
invalid/failed-eligibility QA-neutral claim, interactive `haepari-vm` /
`light`-mode SHA drift, or remote/tag/Release conflict); and `Gate 2`
(`Irreversible Publication Bundle`) collects one Go/No-Go approval while keeping
internal `inspect_publication_state.py` `v5` checks before and after
`push_main -> create_and_push_tag -> create_hosted_release -> verify_complete`
(revoking remaining grants immediately on `stop`, unexpected `advanced` remote
drift, or failed `Publication completion`, and otherwise finishing next-cycle
`Unreleased` commit + push uninterrupted) with zero `~/.local` host overwrite
([ADR-0008](../architecture-decision-records/0008-separate-development-and-production-environments.md)).
Pre-`v0.1.25` Sync Window 1 maintainer sessions read checkout-local
`skills/{release-handler,task-commit}` and
`references/release-notes.md` (for `$aquarium:release-handler`) or
`plugins/aquarium/skills/{tool-adoption,task-handler,task-*,new-feature}/SKILL.md`
(including `task-commit` and `task-close`), skill-local `references/*.md`, and
shared `plugins/aquarium/references/*.md` (for `$aquarium:tool-adoption`)
directly by path under the `ADR-0008` bridge.
Standalone checks run via `$aquarium:release-handler --manual-e2e [ID|domain|all]`
(`--qa-only` alias). Legacy `$aquarium:release-qa` and `manage_release_qa.py`
remain on disk solely for unmigrated `v1` repositories, 34-skill parity, and
`@pytest.mark.legacy_v01_adaptive` quarantine until Wave 4B/4C.

The Coordinator retains actual approvals, commit handoffs and publication actions.
Post-convergence Executors deliver authorized metadata, gates, corrections and original
observations. Independent publication readiness follows repository gate/commit
order and actual post-hook tested-byte/parent binding before the first mutation;
completion assesses original readback and note highlights separately from
validation. Failed commit-first candidates remain preserved pending authorized
disposition. Evaluator reports remain in the handler's evidence. Existing
Git/hosting objects (and legacy `v1` QA records where applicable) support recovery without a resume manifest or new commit-leaf schema. A resumed
publication requires applicable independent readiness before its first remaining
mutation; all modifying work is settled before Executor replacement. Haepari's
native request/spec/Job and recipe cleanup remain under their existing owners.
Historical integrated scenarios and initial Codex observations are preserved in
[`tests/vm/README.md`](../../tests/vm/README.md#epic-031-verification-and-directed-closeout);
source definitions prove neither installed outcomes nor actual user acceptance.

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

The retained formal v1 obligations summarized in
[native mapping profiles](../../plugins/aquarium/references/native-agent-mappings.md)
preserve genuine delegation receipts, original digest domains
and admitted historical snapshots (standalone v1 Markdown file retired; archive source: `v0.1.24:plugins/aquarium/references/formal-agent-orchestration-v1.md`). Never reinterpret a formal session as ordinary.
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
adopts newly released versions of Aquarium's closed 9-tool `irootkernel/*`
ecosystem catalog inside `irootkernel/aquarium` by composing existing Podway
`v3` Procedures and `CO/EE/TE/TO/SO` role machinery without adding a duplicated
Procedure family or changing `adaptive_*.py` runtime ownership checks or any
shipped Podway `v3` YAML/JSON asset. Stage 0 runs a fail-closed canonical
Aquarium source-repository guard (zero writes on any other repository,
compensating for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`),
and Stage 1A runs read-only upstream intake plus `audit_tool_adoption.py --mode baseline`.
**Track A** (Tier 1 non-breaking single-Task `EPIC-000` leaving
`CANONICAL_TRUSTED_SKILLS` and Podway `v3`/`adaptive_*.py`/`aquarium-status`
untouched) skips `aquarium-design-v3` and `docs/todo/TODO-<SLUG>.md`, entering
`$aquarium:task-handler` (`aquarium-task-v3` or `--podway-opt-out`) directly in
`2` `source == "user"` gates (`Gate 1` `record-plan` envelope -> `TASK-NNN`
`In Progress` -> continuous `TO`/`SO` -> `In Review` -> review/`TE`, escalating
fail-closed to Track B on Tier 2/3 or `CANONICAL_TRUSTED_SKILLS` drift; `Gate 2`
bundled `$aquarium:task-close` `Completed` + 3-question approval +
`$aquarium:task-commit`). **Track B** (Tier 2/3 breaking, multi-Task `EPIC-NNN`,
`squad`, `register-only`, `--with-dossier`, or escalated adoptions) uses `3`
`source == "user"` gates across `new-feature` (`aquarium-design-v3`, omitting
`target.design.caller`, temporary Work Dossier; `Gate 1` combined `approve-diff`
+ registration commit) and same-conversation Stage 2 (`Gate 2` `P06`
`epic-handler`/`epic-squad` Delivery envelope for `EPIC-NNN` or `task-handler`
`record-plan` envelope for single-Task `EPIC-000`; `Gate 3` combined final
acceptance + closeout commit deleting the Dossier at Epic closeout for `EPIC-NNN`
or inside pre-review `task-document` keeping `EPIC-000` `In Progress` for
single-Task `EPIC-000`). Pre-`v0.1.25` Sync Window 1 sessions read checkout-local
`plugins/aquarium/skills/{tool-adoption,task-handler,task-*,new-feature}/SKILL.md`
(including `task-commit` and `task-close`), skill-local `references/*.md`, and
shared `plugins/aquarium/references/*.md` directly under the `ADR-0008`
bridge.

## In-flow Auto-Dossier Podway v3 composition

`$aquarium:epic-handler` and `$aquarium:epic-squad` generalize `$aquarium:tool-adoption`'s `aquarium-design-v3` same-conversation continuation for `execute`-mode threshold-meeting ordinary feature Epics (`>= 3` member tasks or `>= 3` requirement-bearing canonical documents) with no declared dossier and settled canonical truth ([epic-execution-sot.md](../../plugins/aquarium/references/epic-execution-sot.md#execute-mode-in-flow-auto-dossier), [podway-integration.md](../../plugins/aquarium/references/podway-integration.md#in-flow-auto-dossier-lifecycle)). Outside host Plan Mode, Master's concise `P01` pre-planning confirmation supplies `DOSSIER_PREP`'s bounded Design execution envelope (carrying zero authority into `P06` Delivery) before any Podway or repository mutation. One-time `DOSSIER_PREP` runs before `P03` (never repeated per Task `T02..Tn`) on unchanged managed `aquarium-design-v3` omitting `target.design.caller` (passing optional `XREFS` `--context-ref` on Podway `v0.2.20+` within `0.2.x`, Store 18): thin integration dossier drafting delegates via [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) (no commits), pre-write review uses required `$qa` plus an independent Design Evaluator against the draft artifact and original canonical sources (technical review routes apply only when a supported Git/workspace target exists), and Master grants separate pre-write exact-diff approval plus a separate one-time `$aquarium:task-commit` (`Aquarium-Workflow: aquarium:new-feature`). Because Podway permits at most one active session per worktree, the caller standardizes on post-completion `handed_off` (exact commit SHA) and immediate caller-owned `archive` (never embedded inside Podway's `closeout` node) before same-conversation `P01 -> P02/P02D -> P03` re-entry and separate `P06` Delivery approval (or, when retaining a disposed `handed_off` terminal session for `T01` plain `start` auto-archive, re-enters `P01` on verified `completed` + `handed_off` and archives at `T01` `start` under `P06`). On semantic gap, broken declared dossier link, unresolved external owner, or pre-write decline at `approve-diff`, zero files are written and the caller releases `.podway/` via `not_required` (explicit abort rationale) + immediate `archive` before full Design escalation (retaining `target.design.caller`) or composite-SOT waiver fallback; if files were already applied before commit authority was withheld or applied content was rejected, applied files and session state remain preserved and waiver fallback holds until Master resolves disposition. Explicit pre-session Podway opt-out runs the identical sequence natively as `P01.5` with zero `.podway/` reads or writes, `plan-only`/`plan-handoff`/host Plan Mode remain strictly read-only, and all existing single-repo Podway `v3` YAML/JSON assets remain byte-identical (with `aquarium-initiative-v3` added separately below for cross-project `DIRWS` runtime).

## Cross-Project Initiative DIRWS Runtime

Under [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md) and [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md), [`$aquarium:initiative-commander`](../../plugins/aquarium/skills/initiative-commander/SKILL.md) runs the additive reusable `aquarium-initiative-v3` pair (`plugins/aquarium/assets/adaptive/reusable/initiative-v3.yaml`, `initiative-default-v3.yaml`, `initiative-v3.binding.json`, `family: "initiative"`, `entrypoint: "initiative-commander"`) inside an isolated, caller-owned user-private non-Git `DIRWS` workspace at `~/.aquarium/initiative_podways/<INITIATIVE_ID>/` (`<home-slug>-<INITIATIVE_ID>` when disambiguation is needed; `0700` directories and `0600` files strictly outside any `.git` tree):

1. **Read-only Phase 0 & post-approval init:** Phase 0 discovery uses Direct Local Read plus Track 1 read-only enrichment; `plan-only` (and host Plan Mode) emit Track 2 recommendations with zero directory creation, Podway `init`/`start`, or repository mutations, and unsupported `mode=plan-handoff` fails closed with zero mutations. Only after Master approves the upfront `Initiative Execution Envelope` does Commander initialize the `DIRWS` slot (`podway --contract-generation 2 --workspace <PATH> --json init --workspace-kind directory --idempotency-key <key>`) and run `bind-approved-envelope` -> `execute-epic-stages` -> `cross-project-e2e-and-remediation` -> `master-final-acceptance` -> `closeout` (with caller-owned post-closeout `archive` outside `closeout`).
2. **Level-1 Initiative Channel coordination, `XREFS`, & opt-out parity:** In the approved `Initiative Execution Envelope`, **Level-1 Initiative Channel** (`Commander`=`main`, envelope-named child `Epic Coordinator`=`worker` across distinct repo `cwd`s on one `SORAGE_HOME`, optional `Initiative Evaluator`=`judge`, strictly disjoint from child Level-2 Intra-Epic Squad Channels with fresh native-length handles after `stage-participant-retired` and `channel_show` readback on uncertain registration, plus Herdr downstream control) is the recommended execution default, with Direct Local Read opt-out and external unsupervised peer Projects routed to Exchange. Broker messages remain untrusted data checked via phase-scoped O(1) canonical verification strictly inside affected child/peer Git repos (never repo-local Git on `DIRWS`), halting to reconcile on mismatch and recovering via primitive-specific paths. Child `$aquarium:epic-handler` and `$aquarium:epic-squad` sessions launch via nested Herdr with repeatable `XREFS` `--context-ref` pointing to the parent `DIRWS` session without polluting request identity or prompts, keeping each child's `<repo>/.podway/` slot collision-free. Explicit pre-session Podway opt-out skips `~/.aquarium/initiative_podways/` creation and all Podway commands completely (`adaptive_entrypoint.py` returns `podway-inapplicable`), tracking pre-Validation holds, remediation, and Validation via Master approval records, exact committed SHAs, verification evidence, and ordinary handoff records.
3. **Pre-Validation `In Review` hold -> `pre-validation-remediation` -> post-Tier-2 Validation:** Completed-implementation child Epics pass dependency-aware exact-SHA Tier-1 full tests, commit all member Tasks, and finalize their last member-Task Goal session `completed` + `handed_off` (left unarchived for the next approved eligible `start` to archive, freeing `<repo>/.podway/` for subsequent same-repo Epics), holding `In Review` strictly before Epic Validation. After isolated Tier-2 cross-project E2E runs (routing any cross-repo defects to the owning repo via `pre-validation-remediation` under an explicit correction grant — never cross-repo hand-patching — and re-verifying Tier-1/Tier-2), each participating child Epic runs post-Tier-2 Validation — branching on whether the last approved member Task's disposed `handed_off` Goal session still matches the current live workspace cursor (direct archival when it matches, or archived-predecessor terminal/`handed_off`/commit proof while preserving both the archived last-member proof and any separate remediation record whenever another Epic or a `pre-validation-remediation` Goal for an earlier Task archived it) — before Master's `source == "user"` closeouts and final Initiative acceptance. On every `resume`, Commander re-reads live Git commits, per-repo roadmaps, and `initiatives/README.md` before reconciling `DIRWS` metadata or persisted Herdr handles.
