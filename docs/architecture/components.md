# Components

Aquarium is a declarative orchestration plugin. Most product behavior is expressed in skill instructions and shared Markdown contracts; small local programs inspect structure, normalize inputs, or enforce narrow gates.

## Package Map

| Component | Location | Responsibility |
| --- | --- | --- |
| Plugin manifests & catalogs | `.agents/plugins/marketplace.json`, `.claude-plugin/marketplace.json`, [AGY](../../plugins/aquarium/.antigravity-plugin/plugin.json), [Claude](../../plugins/aquarium/.claude-plugin/plugin.json), [Codex](../../plugins/aquarium/.codex-plugin/plugin.json), [ZCode](../../plugins/aquarium/.zcode-plugin/plugin.json) | Host-specific discovery metadata, synced version identity (`plugin_manifest.py`), and branding assets (`assets/logo.svg`, `.claude-plugin/icon.png`, [plugin overview](../../plugins/aquarium/README.md)) |
| Isolated PreToolUse hooks | [`hooks.json`](../../plugins/aquarium/hooks.json), [`hosts/`](../../plugins/aquarium/hosts/), [`task_commit_gate.py`](../../plugins/aquarium/hooks/task_commit_gate.py) | Host-specific commit-gate hook bindings for AGY, Claude Code, Codex, and ZCode without a cross-host colliding default |
| Four-host runtime adapter & rules | [`host-runtime-adapter.md`](../../plugins/aquarium/references/host-runtime-adapter.md), [`hosts/agy.md`](../../plugins/aquarium/references/hosts/agy.md), [`hosts/claude.md`](../../plugins/aquarium/references/hosts/claude.md), [`hosts/codex.md`](../../plugins/aquarium/references/hosts/codex.md), [`hosts/zcode.md`](../../plugins/aquarium/references/hosts/zcode.md), [`aquarium-agy-runtime.md`](../../plugins/aquarium/rules/aquarium-agy-runtime.md), [`adapter.md`](../../plugins/aquarium/hosts/claude/adapter.md), [`agents/`](../../plugins/aquarium/hosts/claude/agents/) | Three-tier runtime adapter (host-neutral Delivery + `EPIC-045`-ready Release `EX`/`EV`/`SO` slots and capability matrix, four per-host variation profiles, AGY `model_decision` rule, and Claude Code adapter + four `aquarium:*` definitions without root `agents/` leakage) |
| Workflow entrypoints | [`skills/`](../../plugins/aquarium/skills/) | Trigger rules, lifecycle steps, approvals, stop conditions, and handoffs |
| Shared contracts | [`references/`](../../plugins/aquarium/references/) | Cross-skill review, evidence, design, documentation, Podway, proactive planning capabilities ([`planning-capabilities.md`](../../plugins/aquarium/references/planning-capabilities.md)), optional CodeGraph integration ([`codegraph-integration.md`](../../plugins/aquarium/references/codegraph-integration.md)), topology-first Sorage collaboration, Haeryong authoring, Ouroboros, and release rules |
| Shared probe & catalog schemas | [`shared/probe_codegraph.py`](../../plugins/aquarium/shared/probe_codegraph.py), [`shared/probe_herdr_core.py`](../../plugins/aquarium/shared/probe_herdr_core.py), [`shared/herdr_core_pane.py`](../../plugins/aquarium/shared/herdr_core_pane.py), [`assets/schemas/tool-catalog-v1.schema.json`](../../plugins/aquarium/assets/schemas/tool-catalog-v1.schema.json) | Read-only Wave 4B-`RETAINED` CodeGraph probe (`aquarium.codegraph-probe/v1`), non-starting `herdr-core` socket probe (`aquarium.herdr-core-probe/v1`), dual-name `[C]` Space/Tab planner and non-focus adopter (`aquarium.herdr-core-pane/v1`), and Draft 2020-12 tool catalog schema with unbounded non-negative MCP metadata and optional `code-intelligence` soft capability slot |
| Procedure assets | [`assets/podway/procedures/`](../../plugins/aquarium/assets/podway/procedures/), [`assets/adaptive/`](../../plugins/aquarium/assets/adaptive/) | Five managed v3 Base/Group pairs, four packaged Epic pairs, the additive reusable `aquarium-initiative-v3` `DIRWS` pair (`initiative-v3.yaml`, `initiative-default-v3.yaml`, `initiative-v3.binding.json`), and their v3 bindings, fragments and catalogs. Repository setup manages installed single-repo copies. |
| Shared Python environment | [`runtime.py`](../../plugins/aquarium/tools/aquarium-python/runtime.py) | Standard-library bootstrap, user-global dependency environments and isolated helper execution; global setup owns installation |
| Local helpers | Skill-local `scripts/` directories | Read-only inspectors, schema normalizers, publication observers, and the task commit gate |
| Verification | [`tests/`](../../tests/) and [`Makefile`](../../Makefile) | `aquarium-test-contract/v2` three disjoint gates (`test`, `test-deploy`, `test-release`), read-only `test-prepare` + authoring `make fmt`, outer-layer `.gaori/tester.yaml` (`version: 2`), static invariants, unit behavior, approved legacy waivers, and black-box scenarios |
| Public product surface | Root README, privacy, terms, testing, and changelog files | Installation, user-visible behavior, disclosures, test meaning, and release history |
| Canonical maintainer docs | [`docs/`](../) | Current specifications, architecture, decisions, implementation guidance, and delivery identity |

The candidate contains no shared development-channel runtime or MCP declaration. Committed VM payload packaging lives in the source-only [candidate builder](../../tests/vm/candidate_artifact.py), outside the shipped plugin and guest recipes. The host adapter seals current harness identity separately from transported payload and retained installed guest identity.

## Skill Layer

The 34 bundled skill entrypoints form four kinds of component:

- Coordinators own a complete lifecycle, such as `initiative-commander` (cross-project Initiatives across multiple Git repositories), `task-handler`, `epic-handler`, `epic-squad`, `release-handler`, and the three design entrypoints.
- Leaf skills own bounded task phases such as planning, implementation, verification, review, closeout, and commit preparation.
- Auditors produce read-only findings or readiness decisions, including `epic-validator`, `mulgae-review`, `herdr-review`, and `release-qa`. `subagent-review` uses three fresh base reviewers in the Coordinator harness plus a UI/UX specialist when applicable for a selected exact target and owns no Dolgorae, Mulgae, or Herdr runtime.
- Setup skills inspect and optionally configure tools, documentation, and tests while preserving separate proposal and apply approvals. `setup` coordinates the three areas for one repository; detailed behavior remains in the standalone children and development-only bundles retain explicit manifests. Repository setup also exposes static project toolchain facts through its `project_toolchains` inspector result (separating `mise` declarations, native support constraints, and neutral `PATH` observations under [project-toolchains.md](../../plugins/aquarium/references/project-toolchains.md), using the existing status recorder for the `mise` scope without an additional state store).

`task-commit` permits implicit workflow invocation. `herdr-review` defaults to `staged` on explicit standalone invocations naming a reviewer (remaining strictly report-only and no-stage), while implicit natural-language selection still requires both an explicit review target and an explicit reviewer. `herdr-review-repeat` permits implicit follow-up selection after an admitted standalone `herdr-review` when the user asks to apply valid feedback and reach consensus with the reviewer or negotiate a read-only consensus plan. `dev-setup` may be selected from an explicit natural-language repository setup request, including Sorage Project registration or binding, and stays within the requested component scope. `version` may be selected for a natural-language request to check Aquarium and tool versions. All other entrypoints require their skill name or an authorized parent-workflow handoff.

## Workflow instruction ownership

The [ordinary v3 contract](../../plugins/aquarium/references/ordinary-agent-orchestration.md)
owns the machine roles and report formats. The accepted
[workflow role contract](../../plugins/aquarium/references/workflow-roles.md)
owns continuing role, independence, Writer, support and settlement instructions
at initialization once an owning integration activates it.
[ADR-0011](../architecture-decision-records/0011-staged-role-aware-workflow-adoption.md)
records the activation conditions. Current entrypoints and admitted sessions keep
their own role and execution contracts.

| Instruction | Current owner and load point |
| --- | --- |
| Purpose, scope, approval, selection, start and resume | The invoked workflow skill owns these instructions at Coordinator entry and recovery. On the adaptive path, [selection and retention](../../plugins/aquarium/references/adaptive-procedures.md#selected-admission-retention-and-recovery) bind the exact source and mapping before execution. |
| Assigned work, inputs, instructions, deliverables and typed results | The selected Action definition and placement own the current work. The [mapped consumer](../../plugins/aquarium/references/adaptive-execution.md#consume-mapped-current-work) supplies the active definition and selected evidence. The [managed node contract](../../plugins/aquarium/references/procedure-node-contracts.md) describes the existing managed placements. |
| Judgment, choices, criteria, guards, selected evidence and routes | The current Decision definition and placement supply the decision contract. The Coordinator applies the original authority and records the decision. Recover through the exact retained definition and original operation. |
| Independent operations with scoped inputs, effects and outputs | The [shared lookup](../../plugins/aquarium/references/adaptive-execution.md#shared-acceptance-and-capability-lookup) resolves skills due at the current Action. Each capability owns its admission, results and effects. |
| Native operations and recovery | Load the installed paired skill for the selected tool before acting. The [tool catalog](../../plugins/aquarium/references/tool-catalog.md) identifies the integration owners. Explicit opt-out routes use their ordinary workflow instructions. |

| Consumer | Current operating owner | Retained or opt-out owner |
| --- | --- | --- |
| Epic Handler | The [entrypoint](../../plugins/aquarium/skills/epic-handler/SKILL.md), [Epic orchestration](../../plugins/aquarium/references/epic-orchestration.md), and [four-host runtime adapter](../../plugins/aquarium/references/host-runtime-adapter.md) own Goal and Validation handoffs, single-host native delegation (AGY Invoke-First default plus Master-authorized selective `swarm` live-catalog pinning recorded as runtime `settings` `applied.model` / `observed.model` provenance with `adaptive_roles.py` and `adaptive_squad.py` unchanged), optional `supervision_hints`, selected review, integration and closeout. On the packaged native path, a Task Evaluator judges Task scope independently of the Epic Evaluator. A Support Operator handles optional factual work. Explicit `CLI + model` role profiles are refused and redirected to Epic Squad; internal single-host role delegation stays Channel-free while honoring Master-authorized or Commander-mediated owner-level Sorage collaboration (`ADR-0017`). | Retained native or formal sources keep their original bindings and receipts. Retained and explicitly opted-out Handler execution uses one logical Epic Evaluator for Task and Epic duties. Independent cold validation stays with [Epic Validator](../../plugins/aquarium/skills/epic-validator/SKILL.md) and its [Validation contract](../../plugins/aquarium/references/validation-orchestration.md). |
| Epic Squad | The [Squad instruction boundary](#squad-instruction-boundary) identifies role coordination (`role instructions` in `epic-squad-native.md`, with native omitted-role delegation and AGY profile-omitted same-model selective `swarm` routed through [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md), and explicit `CLI + model` profiles routed fail-closed via Herdr + Sorage Channel), optional `supervision_hints`, and exact-composition consumers (`execution contract` in `epic-squad-execution.md`). | The [execution contract](../../plugins/aquarium/references/epic-squad-execution.md#select-an-exact-definition-before-work) distinguishes optional package templates from admitted bundles. Its [ordinary opt-out and design-return contract](../../plugins/aquarium/references/epic-squad-execution.md#design-continuation-and-explicit-opt-out) preserves the original owner and authority. |
| Initiative Commander | The [entrypoint](../../plugins/aquarium/skills/initiative-commander/SKILL.md) and its four references (`initiative-sot.md`, `commander-orchestration.md`, `provisioning-profiles.md`, `cross-project-e2e.md`) coordinate cross-project Initiatives via reusable `aquarium-initiative-v3` inside user-private non-Git `DIRWS` (`~/.aquarium/initiative_podways/`), `XREFS` child correlation, recommended Level-1 Initiative Channel default via [`adaptive_channel.py`](../../plugins/aquarium/shared/adaptive_channel.py) (`Commander`, `Epic Coordinator`, `Initiative Evaluator`, `stage-participant-retired`, disjoint from child Level-2 Squad Channels, with Direct Local Read opt-out and external peer Exchange), nested Herdr supervision (excluding `herdr-zcode` from `commander_launch` per `ADR-0012`), Tier-1/Tier-2 E2E gates, and `pre-validation-remediation` while preserving v1 `source == "user"` Master escalations ([ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md), [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md)). | Explicit pre-session Podway opt-out skips `~/.aquarium/initiative_podways/` creation and all Podway commands while preserving identical hold, remediation, Validation, and Master escalation contracts; `resume` always re-reads live Git commits, per-repo roadmaps, and `initiatives/README.md`. |
| Release Handler | The [entrypoint](../../plugins/aquarium/skills/release-handler/SKILL.md) uses ordinary v3 with `procedure: null`. The [Release orchestration contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md#four-assessment-boundaries) owns the four assessment boundaries. | In-flight releases finish under their installed entrypoint and original contracts. Retarget-only and next-cycle-only actions use the handler's bounded routes. |

### Capability and reference consumers

| Obligation | Current consumer and load point | Owner and retention boundary |
| --- | --- | --- |
| Exact candidate acceptance, commit handoff and attribution | The current workflow owns acceptance. The shared check matches the exact acceptance to the applicable unused grant. The Coordinator uses the commit leaf for the separately granted commit. | [Task Commit](../../plugins/aquarium/skills/task-commit/SKILL.md) and [commit attribution](../../plugins/aquarium/references/commit-attribution.md) preserve the actual workflow owner and unused grant. Squad's [composition handoff](../../plugins/aquarium/references/epic-squad-execution.md#additional-reviews-and-commits) retains complete original judgments and grant provenance. |
| Independent assessment | Goal and Validation callers supply due criteria and original evidence. The Release caller supplies the original bounded preparation or publication evidence. The shared Handler adapter checks original Task and Epic Evaluator reports against the owner's approved assessment scope and the separate report-only assignments. | [Goal Evaluator](../../plugins/aquarium/skills/goal-evaluator/SKILL.md) and the respective workflow contract own assessment. Current Handler dispatch and Squad contributor rules stay with their entrypoints. Current and historical reports retain their original scopes. |
| Technical review selection, evidence and findings | Handler, Squad, Task and Validator use the applicable review policy at plan and candidate checkpoints. | [Review strategy](../../plugins/aquarium/references/review-strategy-contract.md), [routing](../../plugins/aquarium/references/review-routing-contract.md), [intent](../../plugins/aquarium/references/review-intent-contract.md), [result handoff](../../plugins/aquarium/references/review-result-handoff.md) and [finding disposition](../../plugins/aquarium/references/finding-disposition.md) preserve the selected leaf, original target, operation, ordinals and findings. Handler Mulgae uses the [integration contract](../../plugins/aquarium/references/mulgae-review-contract.md). Standalone [Mulgae Review](../../plugins/aquarium/skills/mulgae-review/SKILL.md), [Herdr Review](../../plugins/aquarium/skills/herdr-review/SKILL.md), standalone follow-up [Herdr Review Repeat](../../plugins/aquarium/skills/herdr-review-repeat/SKILL.md) (governed by [herdr-review-repeat.md](../../plugins/aquarium/references/herdr-review-repeat.md)), and [Subagent Review](../../plugins/aquarium/skills/subagent-review/SKILL.md) retain their own entry and result contracts. |
| Release preparation and QA admission | Release Handler reads the preparation contract before settlement and before QA dispatch. Goal Evaluator reads the applicable original assessment scope. Release QA uses the preparation handoff for Handler-originated work. | [Preparation and QA handoffs](../../plugins/aquarium/skills/release-handler/references/release-preparation.md) and [Release QA](../../plugins/aquarium/skills/release-qa/SKILL.md) retain clean-candidate binding, original fixtures, fresh scenario independence and confirmation authority. Standalone QA keeps its own entry. |
| Gate, installed Job and publication evidence | Release Handler loads the policy-due contract before each effect or recovery. Goal Evaluator consumes original publication evidence for readiness and completion. | [Gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md), [manual acceptance](../../plugins/aquarium/skills/release-handler/references/manual-vm-acceptance.md), [publication recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md) and [Haepari integration](../../plugins/aquarium/references/haepari-integration.md) retain original gate/commit order, Job custody and cleanup, and separate publication observations. |
| Documentation, notes and scoped design return | Task loads its documentation phase when due. Epic delivery applies canonical and guide maintenance directly. Release applies its original note policy. [Document Update](../../plugins/aquarium/skills/document-update/SKILL.md) handles an explicit request or due assignment for scoped document work without requiring a Task ID. Handler and Squad can hand off an eligible pre-execution design. | [Task Document](../../plugins/aquarium/skills/task-document/SKILL.md), [documentation governance](../../plugins/aquarium/references/documentation-governance.md), [directory guidance](../../plugins/aquarium/references/directory-agent-guidance.md) and [release notes](../../plugins/aquarium/references/release-notes.md) govern their existing scopes. [Epic execution SOT](../../plugins/aquarium/references/epic-execution-sot.md), [plan handoff](../../plugins/aquarium/references/plan-handoff.md) and [New Feature](../../plugins/aquarium/skills/new-feature/SKILL.md) preserve the original caller, approved scope and distinct effects. |
| Evidence residency, promotion and disposable output | Applicable work and closeout callers use these contracts when creating, retaining, promoting or removing evidence. | [Evidence residency](../../plugins/aquarium/references/evidence-residency.md), [artifact cleanup](../../plugins/aquarium/references/artifact-cleanup.md) and [Procedure preservation](../../plugins/aquarium/references/procedure-promotion.md) retain original provenance, creator and last-consumer duties, and separate promotion authority. |
| Optional Haeryong authoring and diagrams | Allowlisted 8 workflow-owner skills (Design, Delivery with Coordinator-only Squad, strictly post-Group War Room, and Validation) load the shared authoring contract only on explicit user authorization; all delegated roles and other Aquarium skills are excluded. | [Haeryong authoring integration](../../plugins/aquarium/references/haeryong-integration.md) and the [Haeryong](../../plugins/aquarium/references/tool-catalog.md#haeryong) and [`stack-diagram`](../../plugins/aquarium/references/tool-catalog.md#stack-diagram) catalog entries own purpose mapping, Plan Mode zero-write probes, non-AI unpublished draft defaults, non-blocking `$stack-diagram` local fallback, and user-owned library residency without modifying shipped Podway v3 assets. |
| Optional CodeGraph code-intelligence | Workflows with `<repo>/.codegraph/` present load derived-index exploration priority, mandatory `path:line` verification, rule precedence over MCP `server-instructions`, and the 2-point incremental sync lifecycle; `version`, `dev-setup-global`, and opt-in `dev-setup --include-codegraph` delegate read-only inspection to [`shared/probe_codegraph.py`](../../plugins/aquarium/shared/probe_codegraph.py). | [`codegraph-integration.md`](../../plugins/aquarium/references/codegraph-integration.md) (`KEEP`), [`shared/probe_codegraph.py`](../../plugins/aquarium/shared/probe_codegraph.py) (`RETAINED`), and [`tool-catalog-v1.schema.json`](../../plugins/aquarium/assets/schemas/tool-catalog-v1.schema.json) (`code-intelligence` soft slot; `v0.1.25` omits `codegraph` from `aquarium-status` and `normalize_manifest.py`). |
| Four-host native delegation and guardrails | `epic-handler`, `epic-squad`, `initiative-commander` (provisioning profile compilation), and future `EPIC-045` Release consumers resolve host mechanics through the three-tier runtime adapter (`host-runtime-adapter.md` -> `hosts/<host>.md` -> `rules/aquarium-agy-runtime.md` / `hosts/claude/adapter.md`). | [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md), [ADR-0016](../architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md), [ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md), and [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md) own role slots, per-workflow quota-recovery bounds, opt-in clean-parent `workspace: "share"` patch-harvest, strict role separation, exact-SHA vs. slice check reuse, optional `supervision_hints`, and `ADR-0012` `herdr-zcode` exclusion from `commander_launch`; live four-host and multi-repo delegation remains `runtime unverified` until UTM VM verification and Master's independent verification. |
| Proactive planning and topology-first Sorage | Eleven planning, design, refactor, diagnosis, validation, and pre-plan discovery workflows load Track 1 read-only enrichment (`$lore-query`, CLI-first `$use-gaori-status`) and conditional Timing A/B Track 2 opt-in rules, while top-level workflows and `initiative-commander` consume topology-first Sorage and cross-project Channel helpers; `status/SKILL.md` appends a read-only, non-symlink Test Contract & Gaori Adoption summary table without touching `tools/aquarium-status/`. | [Planning capabilities](../../plugins/aquarium/references/planning-capabilities.md), [Sorage collaboration](../../plugins/aquarium/references/sorage-collaboration.md), [Gaori integration](../../plugins/aquarium/references/gaori-integration.md), and [`adaptive_channel.py`](../../plugins/aquarium/shared/adaptive_channel.py) (additively supporting `Commander`, `Epic Coordinator`, `Initiative Evaluator`, and `stage-participant-retired` without altering `adaptive_roles.py`, `adaptive_squad.py`, `haeryong-integration.md`, shipped Podway `v3` assets, or the `34`-skill count) own bounded untrusted-advisory enrichment, conditional opt-in, Level-1/Level-2 Channel isolation, four-host Master explicit override, and strict explicit-only exclusions. |

Mapped Handler execution uses the [Handler role and evidence contract](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence). Retained Handler and opt-out keep their original roles. New Feature and
the Epic SOT use the Squad execution reference for design return. The adaptive
consumer and Task Commit use that reference for Squad composition and grant
admission. These links carry only the obligations of the calling path.

#### Direct consumers of workflow references

| Consumer | Current reference and use | Retained owner |
| --- | --- | --- |
| [Supervised orchestration](../../plugins/aquarium/references/agent-orchestration.md) | Routes ordinary Epic work, including the mapped Handler boundary, to [Epic orchestration](../../plugins/aquarium/references/epic-orchestration.md) and Release work to the Release role, preparation, gate and publication contracts above. | Admitted formal workflows keep their original contract. Active ordinary releases use the installed Handler. |
| [Ordinary v3](../../plugins/aquarium/references/ordinary-agent-orchestration.md#producer-and-consumer-alignment) | The v3 alignment and assessment tables point to Epic orchestration for Handler mapped and ordinary reporting and the Release role, preparation and publication contracts. The invoked workflow supplies the current phase and authority. | The original v3 report and caller remain the authority on retained and ordinary opt-out paths. |
| [Retained ordinary v2](../../plugins/aquarium/references/ordinary-agent-orchestration.md#retained-contracts) | Retained-continuation summary points to ordinary v3 and Epic orchestration for grouped work, evidence, and recovery (standalone v2 Markdown file retired; archive source: `v0.1.24:plugins/aquarium/references/ordinary-agent-orchestration-v2.md`). | The original v2 assignment selects its own validator (`ordinary_assignment_v2.py`) and retains its role meanings and evidence. |
| [Managed Goal node contract](../../plugins/aquarium/references/procedure-node-contracts.md#goal-procedure) | Preserves bundled Goal placements and links to packaged Handler execution under its own admitted binding. The admitted source and binding govern execution. | Keep retained managed and formal sources, original bindings and receipts. The ordinary opt-out path follows the Handler. |
| [Directory guidance](../../plugins/aquarium/references/directory-agent-guidance.md#maintenance-during-delivery) | Points to Epic orchestration for direct guide maintenance during Epic delivery. Task Document still serves its existing Task callers. | The applicable guide, canonical source and invoking workflow retain authority, including ordinary paths. |
| [Workflow roles](../../plugins/aquarium/references/workflow-roles.md) | The current Squad Action loads the applicable role, original-evidence and exact commit instructions. Release callers load their own role and QA boundaries. | Existing and admitted workflows keep their execution and grant contracts. An explicitly approved opt-out under the new contract keeps its role and effect boundaries. |
| [Agent orchestration specification](../specs/agent-orchestration.md) | Documents the Release assessment and recovery references, the Squad native, collaboration and exact-composition references, and an earlier Epic Goal candidate's orchestration reference. | The source contracts govern current use. The earlier Goal record keeps its original evidence scope. |
| [Capability catalog](../specs/capabilities.md#task-and-epic-delivery) | The Squad delivery entry links to the exact-composition contract for Goal, Validation, recovery and commit. The skill also loads the corresponding runtime contract for a due Action. | The Squad execution contract and the admitted bundle or ordinary opt-out route still govern actual handoffs. |
| [Testing and releasing guide](../implementation-tips/testing-and-releasing.md#release-modes) | Links to Release orchestration and preparation for release modes, original readiness evidence and check order. This is maintainer guidance. | The installed Handler and original policy, QA and observation records govern retained releases. |
| [Installed Squad Channel scenario](../../tests/vm/recipes/scenarios/squad-channel.md) | The scenario points to the installed collaboration contract for role expectations (consolidating the retired `epic-squad` suite), distinct from the capability catalog's exact-composition link. | The recipe and its case inventory retain original EPIC-027/028 provenance and per-case limits. Installed or ordinary opt-out behavior still belongs to its original invocation owner. |

Specification and historical links describe the applicable owners. A scenario
uses role instructions within its own test scope. Runtime dispatch follows the
invoked entrypoint, approved route and, where applicable, exact retained binding.

| Other workflow | Current instruction and retention owner |
| --- | --- |
| [Task Handler](../../plugins/aquarium/skills/task-handler/SKILL.md) | [Task orchestration](../../plugins/aquarium/references/task-orchestration.md) and the existing Task phase leaves own Task-family progression, direct phase entry and explicit opt-out. |
| [Epic Validator](../../plugins/aquarium/skills/epic-validator/SKILL.md) | [Validation orchestration](../../plugins/aquarium/references/validation-orchestration.md) owns the existing independent audit, evidence and correction progression. Preserve the original Validator binding and non-Podway route. |
| [New Project](../../plugins/aquarium/skills/new-project/SKILL.md) | [Design and diagnosis orchestration](../../plugins/aquarium/references/design-diagnosis-orchestration.md) governs the current design and admission path. Non-Git and explicitly opted-out work use the ordinary route. |
| [New Feature](../../plugins/aquarium/skills/new-feature/SKILL.md) | The existing design contract and scoped caller-return handoffs govern approval, delivery, recovery and explicit opt-out. |
| [Refactor](../../plugins/aquarium/skills/refactor/SKILL.md) | The existing design contract governs scoped refactor design, approvals, retained work and explicit opt-out. |
| [War Room](../../plugins/aquarium/skills/war-room/SKILL.md) | The existing diagnosis contract governs investigation, original evidence and consented recovery, with its own ordinary opt-out. |

The [public overview](../../README.md) and its [Korean translation](../../README.ko.md) describe these entrypoints and their verification limits. The [documentation index](../README.md), [workflow specifications](../specs/workflow-contracts.md), [runtime architecture](workflow-runtime.md), and [maintenance guidance](../implementation-tips/changing-skills.md) link to the contracts for those paths. The [verification records](../../tests/vm/README.md) and archived roadmap outcomes retain the observations and limits for each candidate. Preserve those links when updating a caller's references.

## Squad instruction boundary

The [Squad entrypoint](../../plugins/aquarium/skills/epic-squad/SKILL.md) and
[role coordination instructions](../../plugins/aquarium/references/epic-squad-native.md)
apply the [collaboration contract](../../plugins/aquarium/references/epic-squad-collaboration.md).
Aquarium owns role assignments, assessment joins and semantic decisions. Native
harnesses and Herdr own their supported execution lifecycles; Podway retains one
current attempt with qualified source/binding identity.
The required owner is `aquarium:epic-squad`, independent of `epic-handler`; its
execution and commit admission use its owner-specific qualified bindings and
[current-composition consumer](../../plugins/aquarium/references/epic-squad-execution.md).
Existing ordinary report schemas and Handler/Validator responsibilities remain
unchanged. The mapped consumer records unavailable evidence separately from
feature counts. Validation keeps correction commits inside one session and
requires actual user acceptance for final closeout. Source checks establish no
installed behavior.

Preparation, native recovery and pure composition/commit share the
original-source reader. Prepared recovery compares the complete extracted
requirement inventory while retaining original source identities; sources
outside approved recovery retain strict byte pins for ordinary callers. Existing
native source qualification and final fences preserve their reassessment route
on changed requirements. Member delivery and Task-owned pre-validation remediation
carry the approved basis and its member-scope projection. The full assessment
remains intact for later consumers. Correction commits retain
their distinct grants.

## Directory documentation flow

Canonical specifications and architecture remain the source of durable meaning.
The shared [directory guidance contract](../../plugins/aquarium/references/directory-agent-guidance.md)
connects those owners to applicable local instructions. The root documentation
index records adoption scope; local guides carry relative source links and
necessary local rules. Native instruction loading remains the harness's
responsibility.

The root guidance source in `dev-setup` owns discovery rules. `docs-setup` maps
current implementation responsibilities to canonical documents, reconciles local
instructions and applies approved coverage or migration. Task/Epic planning reads
that mapping and its original sources; documentation phases maintain it with the
behavior candidate. This uses existing documentation owners and workflow phases,
without a feature graph or another project-state store.

The documentation inspector and local-reference helper provide bounded structural
checks. Semantic ownership, accurate coverage and preservation through installed
workflows require separate assessment. Ordinary source reads and a passing link
check provide no native-loading telemetry.

The eight single-repo Podway workflows plus `$aquarium:initiative-commander` (exclusively in isolated non-Git `DIRWS` workspaces) use the selected v3 pair and scoped runtime
adapter. Delegated phase skills return their original results and evidence.
Global setup verifies both pinned upstream skill trees. Repository setup
inspects their presence and updates authorized managed sources. The adapter
owns current scope, cursors and recovery without taking native Podway
ownership. Historical schemas and catalogs serve legacy identity and refusal.

## External Tool Boundary

Aquarium defines how an agent may inspect or invoke external tools; it does not absorb their implementation or state. Single-repository four-host packaging serves **AGY (1st / Primary)**, **Claude Code (2nd)**, **Codex (3rd)**, and **ZCode/GLM (4th)** cleanly through [`plugin_manifest.py`](../../plugins/aquarium/shared/plugin_manifest.py), isolated root `hooks.json` / `hosts/{claude,codex,zcode}/hooks.json` (with shared `hooks/hooks.json` removed and `plugins/aquarium/agents/` prohibited), deterministic per-host builds in `tests/vm/candidate_artifact.py`, and AGY-primary VM verification defaulting `AQUARIUM_GUEST_HOST=agy` ([ADR-0013](../architecture-decision-records/0013-single-repo-four-host-plugin-unification.md)). Podway owns Procedure execution state, Sanho owns protected Git mutation policy, Mulgae and Gaori own their review and test-run records, Sorage owns Project identity, document Handoffs, Project Memos, Channels, and Exchanges (storing detailed Exchange working bodies and registered material copies in its Installation state directory outside the Vault Git worktree), Herdr Core (`hc`) owns native terminal control (`ADR-0019`; `herdr-tui` and `dev-herdr` are retired), Haepari owns its per-user release controller, registered VM resources, managed Jobs, and advisory locks (while Aquarium owns the consumer profile declarations under `tests/vm/profiles/`, sealed host wrapper `tests/vm/host_wrapper.py`, and guest verification/cleanup recipes under `tests/vm/recipes/`), Haeryong owns its optional local CLI/daemon, library SQLite state, unpublished drafts, published versions, and reader reviews (with zero MCP server and optional non-blocking `$stack-diagram` authoring-host diagrams, inspected via `.v13`/`.v29` 21-skill setup helpers and coordinated through [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md)), and upstream projects own their installed binaries and skill sources.

This boundary keeps plugin upgrades independent from tool releases and prevents local runtime files from becoming package state.

Herdr Review uses the installed upstream `hc` CLI on single-runtime
`herdr-core` (`ADR-0019`), planning `c-rev-<id>` <-> `[C] rev-<id>` panes and
optional non-focus `Herdr.app` Space/Tab adoption via
[`shared/herdr_core_pane.py`](../../plugins/aquarium/shared/herdr_core_pane.py).
Aquarium verifies endpoint readiness via
[`shared/probe_herdr_core.py`](../../plugins/aquarium/shared/probe_herdr_core.py)
under the [supervision contract](../../plugins/aquarium/references/herdr-supervision.md),
binds the exact Git target and Review Brief to a uniquely named operation,
and checks the complete report. It records `herdr-core`-bound evidence separately
from the technical verdict and workflow acceptance. A standalone review
retains the owned terminal by default for
[Herdr Review Repeat](../../plugins/aquarium/skills/herdr-review-repeat/SKILL.md)
or separate closure. Handler-delegated and direct `task-review` checkpoints
close that resource immediately after admission and evidence recording, with
any linked Squad Channel child recovery completed first. The entrypoints and
their supervision contract are declarative and add no runner, copied checkout
or synthetic lifecycle store.
