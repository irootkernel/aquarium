# EPIC-045: Adopt common Release Procedures and Release Squad

## Main integration and release target

Delivery target: post-v0.1.24 (Master's `2026-12-11` ordering `EPIC-058` -> `EPIC-053` -> `EPIC-045`). EPIC-042 completed nine foundation Tasks, EPIC-043 completed five Epic Procedure Tasks, and EPIC-044 completed four Squad Channel Tasks. EPIC-045 has 10 Deferred Tasks. EPIC-046 has no release commitment. [EPIC-052](../roadmap/archive/README.md#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) delivers single-repo four-host unification for AGY, Claude Code, Codex, and ZCode (superseding cancelled `EPIC-030`, with amended [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Invoke-First AGY delegation and selective `swarm`) and its AGY-primary package and VM pipeline ahead of `EPIC-045`, followed by completed [EPIC-054](../roadmap/archive/README.md#epic-054-adopt-haeryong-v01x-and-stack-diagram-authoring-integration), completed [EPIC-055](../roadmap/archive/README.md#epic-055-adopt-gaori-v02x-i4-observation-dual-read-across-four-hosts), completed [EPIC-056](../roadmap/archive/README.md#epic-056-add-aquariumtool-adoption-skill-for-aquarium-ecosystem-tool-releases), completed [EPIC-057](../roadmap/archive/README.md#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad) ([ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md)), completed [EPIC-058](../roadmap/archive/README.md#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces) (Podway `>= v0.2.20` Store 18), and completed [EPIC-053](../roadmap/README.md#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) (`v0.1.24` released at `d51e8035`, `v0.1.25 - Unreleased` opened at `e168c9a9`, legacy `aquarium-for-*` retired). Post-`v0.1.24` completed [EPIC-059](../roadmap/README.md#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow) (Auto-Dossier), [EPIC-060](../roadmap/README.md#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) (`$aquarium:initiative-commander`, raising bundled skills to `34`: Class 1 `15`, Class 2 `13`, Class 3 `6`, Class 1/2 `28`; `TASK-198` moves bundled skills `34 -> 35`), [EPIC-061](../roadmap/README.md#epic-061-optimize-aquarium-test-environment-adopt-mise-preflight-and-accelerate-local-test-suites) (`mise exec` `tests/run_prepared.py`, `CSafeLoader` `yaml_safe_load`, and `pytest-xdist` native `pytest` baseline), and [EPIC-062](../roadmap/README.md#epic-062-adopt-topology-first-sorage-collaboration-and-proactive-planning-capabilities) ([ADR-0017](../architecture-decision-records/0017-topology-first-sorage-and-proactive-planning-capabilities.md) topology-first Sorage & [`planning-capabilities.md`](../../plugins/aquarium/references/planning-capabilities.md)) form the active `main` baseline that `EPIC-045` reconciles onto `EPIC-052`'s four-host package pipeline.

The worktree draft identifiers map to main as follows: draft EPIC-037/038/039/040/041 become EPIC-042/043/044/045/046; draft TASK-189/190/191/192 become TASK-217/218/219/220. TASK-193 through TASK-216 keep their identities. Main's existing EPIC-037 and TASK-189 through TASK-192 still own Podway v0.2.17 adoption. Historical review reports keep their original source identities and scope; the mapping does not renew their approval.

## Released baseline and implementation compatibility

Use the released `aquarium:epic-squad` baseline together with the accepted `EPIC-050` Canonical Outcomes (`podway.procedure/v3` Base + `podway.execution-group/v1` Group pairs) at the `EPIC-058` Podway `>= v0.2.20` (Store 18) floor, alongside completed `EPIC-044`, `EPIC-048`, `EPIC-049`, `EPIC-051`, `EPIC-053` (`v0.1.24`), and `EPIC-059` through `EPIC-062`, and `EPIC-052`/`EPIC-057`'s four-host package and runtime adapter contracts (per `ADR-0013`, `ADR-0014`, `ADR-0015`, `ADR-0016`, and `ADR-0017`) as the product implementation baseline. Before each explicitly invoked Epic, verify the actual installed bootstrap owner, exact retained source, criteria fit and execution envelope. All four host plugin manifests (`plugin_manifest.py`) synchronize the released version and CHANGELOG tracks the open post-v0.1.24 (`v0.1.25 - Unreleased`) section.

Consume the current [Podway integration](../../plugins/aquarium/references/podway-integration.md) and [tool catalog](../../plugins/aquarium/references/tool-catalog.md), including the accepted [EPIC-050](../roadmap/archive/README.md#epic-050-adopt-podway-v0219-procedure-v3-and-execution-group-v1) (`--contract-generation 2`, `podway.procedure/v3` + `podway.execution-group/v1`, `observation-result/v8`, `mutation-observation-result/v2`, `scoped-criterion-assessment-input/v1`, and `--if-cursor`) Canonical Outcomes (`EPIC-045` depends on `EPIC-050`) and the accepted `EPIC-058` Podway `>= v0.2.20` (Store 18, `XREFS`, `DIRWS`) Canonical Outcomes with sealed `AQUARIUM_VM_PODWAY_RELEASE` `v0.2.20` / `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE` `v0.2.17` (`EPIC-045` follows `EPIC-058` through `EPIC-053`). Also consume completed [EPIC-048](../roadmap/archive/README.md#epic-048-adopt-mulgae-v0128-and-herdr-zcode-global-support) (`Mulgae >=v0.1.28`, `herdr-zcode`) and [EPIC-049](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad) (Herdr TUI/Core dual runtimes) Canonical Outcomes. Prefer atomic goal assess-criteria --stdin for 1..16 ready criteria at one attempt, with at most four unique citations per criterion across evidence/items; not_applicable has none. Preserve original request bytes, keys and revision fences. Use --with-observation only for the six supported mutations: plain start, begin, record --stdin, complete, decide and goal assess-criteria --stdin. Consume the embedded successor only after a verified first successful submission with sufficient next-operation facts. After replay, lookup, uncertain output/submission, contention or conflict, obtain fresh observe; never calculate revisions or treat historical observations as current. These APIs do not replace independent judgments or grant transitions. Existing Podway Store history is not migrated: settle under the original writer and require separately approved reset when needed.

Follow the shared [Python runtime](../../plugins/aquarium/references/python-runtime.md): installed plugin helpers run through `python3 -I <plugin-root>/tools/aquarium-python/runtime.py run <plugin-relative-script> <arguments>` using dependency-free stdlib on explicit opt-out paths (`adaptive_definitions.yaml_safe_load` / `_NativeYamlLoader` with `CSafeLoader` fallback when PyYAML is present), while repository test execution uses `EPIC-061`'s `mise`-managed Python `3.14.6` `.venv` guarded by `tests/run_prepared.py` (`PYTEST_DISABLE_PLUGIN_AUTOLOAD := 1`, `-p xdist -n auto --dist worksteal`, and native `pytest` functions/fixtures only — zero new `unittest.TestCase` classes under `TESTING.md`'s locked 5-suite `AQ-WAIVER-001`); do not broaden scoped Design write/acceptance guards. TASK-202/219 and each integration owner apply these existing contracts to new dispatch and recovery. TASK-219 tests original-request recovery and stale-observation handling; TASK-193 retains digest-neutral evidence applicability helpers. Neither invents a native API.

Reuse current [Haepari routing](../../plugins/aquarium/references/haepari-integration.md) for due evidence, same-Job recovery and independent cleanup. Candidate construction uses deterministic four-manifest builds in `tests/vm/candidate_artifact.py`, not the retired aquarium-dev-build target. Existing historical artifact schema names retain their original identity. Podway-dependent VM suites default to `AQUARIUM_GUEST_HOST=agy` and explicitly select AQUARIUM_VM_BASELINE_PROFILE (with guest `agy` pin) and the sealed official v0.2.20 AQUARIUM_VM_PODWAY_RELEASE input from accepted EPIC-058 against the released v0.1.24 baseline (Podway v0.2.20), with TASK-198 admitting that baseline in `tests/vm/host_bundle.py`; supply AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE when a case requires the earlier v0.2.17 artifact, plus `SUITE=four-host-qualification MODE=manual` when cross-host behavior changes. Do not assume a host baseline. Retain each suite's existing authority, occupancy and cleanup contract and the original preparation/execution owners; this dossier grants no VM execution or installation.

Use current native Mulgae capacity-one mulgae-review occupancy in the selected HAEPARI_HOME and the read-only inherited HAEPARI_LOCK_GRANT where applicable. Do not add an Aquarium outer lock or restore retired answer_omitted workarounds; preserve original requirements assessments and complete native reports. Consume current supported tool contracts from the catalog (including completed `EPIC-048` Mulgae `>=v0.1.28`, Sorage `v0.1.6` through `v0.1.x` 59-tool MCP, `CHN_INVALID_INPUT` `64` / `CHN_TOO_LARGE` `65` Channel staging parity, `HND-027` non-self Handoff, `ADR-0041` containment, [Sorage collaboration](../../plugins/aquarium/references/sorage-collaboration.md) topology-first Level-2 Squad Channel plus Master-authorized owner-level Channel/Exchange/Handoff boundaries under [`EPIC-051`](../roadmap/archive/README.md#epic-051-adopt-sorage-v016-and-redesign-channel-and-exchange-collaboration) and [`EPIC-062`](../roadmap/README.md#epic-062-adopt-topology-first-sorage-collaboration-and-proactive-planning-capabilities) (`ADR-0017`), [proactive planning capabilities](../../plugins/aquarium/references/planning-capabilities.md), Gaori `v0.1.20` through `v0.2.x` (`EPIC-055`), and Sanho `v0.2.10` through `v0.2.x`) rather than creating a second version policy. Authorized Sorage communication is available in Plan mode through 59-tool MCP first; CLI is an unavailable-transport fallback, never a permission-denial bypass. Release Squad owns a Coordinator-managed **Level-2 Intra-Release Squad Channel** across `herdr-tui` and `herdr-core` (`CO` as `main`, `Release Evaluator` `EV` as `judge`, `Release Executor` `EX` and `Support Operator` `SO` as `worker`, isolated from any Level-1 Initiative Channel via `channel-mismatch`), while single-host `release-handler` uses native host transport with no Sorage Channel for internal role delegation (`ADR-0015`) yet honors Master's explicit authorization for owner-level (Coordinator-only) Sorage Channel, Exchange, or Handoff across all four hosts (`ADR-0017`); global HERDR.md is outside this change.

[EPIC-033's accepted retirement outcomes](../roadmap/archive/README.md#epic-033-qualify-the-combined-environment-and-retire-the-development-channel) are part of the v0.1.23 baseline. Retain their original release evidence. Resolve accepted prerequisites and verify installed readiness for this Epic before implementation. Prior review of the worktree draft stays bound to its original bytes.

## Scope and ownership

Sole consumer: EPIC-045. All member Tasks are Deferred (Wave 4C re-entry per ADR-0018); no product implementation is claimed. The canonical roadmap alone owns identity, dependencies and lifecycle. This dossier owns only the scope below.

> **Wave 4C Re-Entry Alignment ([`ADR-0018`](../architecture-decision-records/0018-first-impact-rearchitecture-and-root-kernel-workspace-hygiene.md), [`EPIC-068`](../roadmap/README.md#epic-068-diet-post-freeze-release-packaging-codify-bdd-ai-agent-manual-e2e-and-overhaul-release-handler-onto-5-stage-pre-freeze-convergence), [`EPIC-070`](../roadmap/README.md#epic-070-compress-release-handler-and-tool-adoption-onto-two-gate-execution-envelopes-and-delegate-envelope-authorized-commits)):** When `EPIC-045` re-enters in [`INIT-001`](../initiatives/INIT-001-first-impact-delegation.md) Wave 4C, it executes strictly in slimmed form under the 21-skill ceiling (no separate `$aquarium:release-squad` skill), wiring `Haepari v0.2.0` `TIDE-2` VM receipts into `$aquarium:release-handler` (`--manual-e2e` / `--qa-only`) and physically deleting `release-qa/scripts/manage_release_qa.py` while **preserving `EPIC-070`'s 2-Gate `Release Execution Envelope` + exception-only `Conditional Stop 1-A` + `v5`-fenced `Irreversible Publication Bundle` approval model** (never reintroducing serial per-stage interactive prompts).

| Delivery Epic | Stage outcome | Tasks |
| --- | --- | --- |
| [EPIC-042](../roadmap/archive/README.md#epic-042-establish-shared-role-aware-execution-foundations) | Completed shared role-aware execution foundations | 9 |
| [EPIC-043](../roadmap/archive/README.md#epic-043-adopt-common-epic-procedures-and-native-handler-execution) | Completed common Epic Procedures and native Handler execution | 5 |
| [EPIC-044](../roadmap/archive/README.md#epic-044-integrate-channel-backed-epic-squad-collaboration) | Completed Channel-backed Epic Squad collaboration | 4 |
| EPIC-045 | Adopt common Release Procedures and Release Squad | 10 |

Predecessors: EPIC-044 Canonical Outcomes, including transitive accepted foundations.

## Member Tasks

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-214 | Resolve Release role profiles and assignments | Resolve `target.release.profiles` EX/EV/SO profiles, pools (`profile_index`), fail-closed `release-handler` `CLI + model` redirect, and `herdr-zcode` exclusion while keeping `adaptive_squad.py` and single-host `epic-handler` `ADR-0015` paths untouched. | Deferred | TASK-203; TASK-204 |
| TASK-209 | Implement Release preparation and QA work | Author `target: group` preparation/QA fragment placements (`common-release-v3.fragment.yaml` / `tests/fixtures/` draft pair), inert `release` schema enums, candidate binding, fresh QA cohorts, and admitted correction/confirmation work. | Deferred | TASK-219; TASK-202; TASK-193; TASK-201; TASK-214 |
| TASK-210 | Implement Release gates and publication recovery | Complete the `podway.procedure/v3` Base + `podway.execution-group/v1` Group Release lowering across gate/commit orders, installed-Job and distribution identity, Coordinator Base commit/publication/closeout governance suffix, and post-terminal next-cycle prompt. | Deferred | TASK-209 |
| TASK-196 | Integrate the Release family and admission | Atomically publish `release-handler-v3.yaml` + `release-handler-default-v3.yaml` + `release-handler-v3.binding.json` (`aquarium-release-handler-v3`), `known-sources-v3.json`, `tests/validate.rb`, and `verify_podway_compatibility.py` with complete Generation 3 `release` family admission/qualification gates; Squad activation is TASK-198. | Deferred | TASK-209; TASK-210; TASK-214 |
| TASK-216 | Integrate Release planning and approval | Deliver shared Release planning (`planning-capabilities.md` Track 1 + Timing B Sorage opt-in), native Handler `plan-only`/`plan-handoff`, early EV review, and a pre-entrypoint Squad planning fixture. | Deferred | TASK-218; TASK-196; TASK-205; TASK-214 |
| TASK-212 | Integrate Release Handler execution | Connect native CO/EX/EV/SO and `aquarium-release-handler-v3` while preserving original policy, four EV scopes, and `ADR-0017` owner-level Sorage override + `planning-capabilities.md` pointers. | Deferred | TASK-216; TASK-196 |
| TASK-198 | Add Release Squad execution | Atomically ship Class 1 `$aquarium:release-squad` (`34 -> 35` skills, same-commit gating/package tests) and `release-squad-*-v3.*` (`aquarium-release-squad-v3`) across `EPIC-052`'s four-host pipeline, consuming `EPIC-049` (`herdr-tui`/`herdr-core`), `EPIC-051`/`ADR-0017` Level-2 Squad Channel & Coordinator Exchange, `release-role-procedures` (`19 -> 20` VM suites), and two-skill `v0.2.20` `host_bundle.py` baseline admission. | Deferred | TASK-216; TASK-196; TASK-205; TASK-214 |
| TASK-213 | Complete reference migration and compatibility | Finish Release reference migration, remaining shared-consumer compatibility, and canonical docs/root `AGENTS.md` (`<= 12,288` B) synchronization. | Deferred | TASK-220; TASK-211; TASK-212; TASK-198; TASK-201 |
| TASK-194 | Qualify integrated execution and installed upgrade | Verify remaining Release installed/integration behavior; reuse earlier Epic receipts. | Deferred | TASK-213 |
| TASK-195 | Promote outcomes and close the Epic | Promote Release outcomes and close EPIC-045 after actual overall acceptance. | Deferred | TASK-194 |

## Execution and independent closeout

Use the installed released Aquarium and paired tools. Do not depend on helpers being developed, install candidates on the host, hot-swap an admitted definition or update managed copies. Resolve this Epic's exact source, current requirement fit, selected profiles and execution/commit grants before starting. Prior worktree draft EPIC-037 Goal52/Validation47 and design receipts retain their original byte-bound scope; they are not admission or approval for these split Epics. Reuse applicable authoring evidence and combine due fit with an eligible existing assessment only where the installed contract permits.

Each implementation Task completes its focused checks and affected document/reference migration. This Epic's Validation owns still-due integration, provider and installed/upgrade cases, reusing applicable Task and predecessor receipts. It cannot defer mandatory behavior to a later Epic. Installation-dependent checks use the dedicated UTM under explicit authority and original Haepari Job/cleanup contracts; Master controls VM power. Native/static checks are not installed behavior. Each Epic obtains its own actual overall acceptance and conditional closeout authority. EPIC-045's TASK-195 is record-only; earlier Epics perform record closeout through the installed owner's retained/restored Validation where adequate, or a qualified successor after settling it, with Epic-owned attribution.

Keep each Epic's dossier sole-consumer. Promote accepted durable content and replace Detailed SOT with Canonical Outcomes at its own closeout. Successor Epics consume those accepted owners, not this temporary dossier. Delete only this dossier and its index entry at its accepted last-consumer boundary; do not archive it or delete native recovery evidence. Consume the accepted EPIC-033 retirement outcomes in the released v0.1.23 baseline. This planning change grants no implementation, commit, installation or publication effects.

## Agreed staging and source identity

This stage is breaking for normal Release adoption: Podway-backed release execution requires the supported setup or an explicit opt-out, and mixed Release Squad execution requires compatible Sorage `v0.1.6+` Channel support (plus paired `start-exchange`/`join-exchange` skills where Coordinator cross-project Exchange is used). Existing active procedure:null releases finish under their installed workflow before upgrading. Complete installation-dependent candidate verification in the dedicated UTM before release; no candidate is installed on the host. Retain the accepted EPIC-033 baseline outcomes and their original evidence.

The bootstrap execution owner for EPIC-042 through EPIC-044 was the released aquarium:epic-squad v0.1.23 contract; for EPIC-045 it is the released aquarium:epic-squad v0.1.24 contract with compatible installed paired tools, subject to the actual installed-version check above. The new product entrypoints are deliverables, not prerequisites for executing this work. Require Master's explicit per-Epic aquarium:epic-squad invocation, exact current-source fit and a separate execution envelope for each Epic. Naming this bootstrap owner in a dossier is not an invocation or grant. Use the installed owner's retained/restored Validation closeout where adequate, or its qualified successor closeout path after settling Validation. TASK-195 is an EPIC-045 record-only closeout obligation, excluded from that invocation's delivery-member Goals, not a nested member Goal or a reason to waive any substantive Task. The fresh installed source/criteria fit must explicitly cover this classification before start; no current runtime pass is claimed.

Common Release preparation, QA, policy-due VM verification, and gate work up to declared group exits is authored once in a durable `aquarium.procedure-fragment/v3` (`target: group`) fragment, then expanded through `adaptive_composition.compose_pair()` with explicit author-selected ids into owner-specific `podway.procedure/v3` Base + `podway.execution-group/v1` Group pairs and sibling `aquarium.procedure-binding/v3` JSON files. In accordance with `tests/validate.rb` (`validate.rb:335-384`), the Execution Group (`*-default-v3.yaml`) owns group-scoped work/decisions and returns typed `result_items` (`execution-status`, candidate/QA/VM/gate/distribution-identity basis, `stop-evidence`) via `return-group-result` without carrying `finalization` effects or `session_goal` assessments, while each owner Base (`*-v3.yaml`) supplies the Anchor (`execution_group.anchor` + `plan_inputs` + anchor assessment check), `success_return`, Coordinator-owned release commit/publication/acceptance/closeout governance suffix (`assess-goal`, `closeout`, terminal outcomes), `replan_decisions`, and declared owner policy/contributor mapping. The adaptive preparation UUID generator is not the packaged-source authoring step. Each owner has a distinct Procedure id, Group id, exact source bytes, binding, and Generation 3 `known-sources-v3.json` record (`installed_package(..., generation=3)` / `read_pair_package`; never legacy `known-sources-v2.json`). Never publish different bindings under the same native id/version/digest, and never mutate an earlier owner's known mapping to add another owner. New Epic bindings explicitly exclude epic-validator. Owner policy may disable unavailable review routes (with `review.route = "not-applicable"` strictly scoped to `family: "release"`); shared work boundaries and required contributor coverage remain intact. Actual native pair lowering and its source-derived diagrams are checked together.

Publish Generation 3 native pair sources below `assets/adaptive/reusable/` alongside the already shipped Epic and Initiative pairs (`epic-handler-goal-v3.yaml` / `epic-handler-goal-default-v3.yaml`, `epic-handler-validation-v3.yaml` / `epic-handler-validation-default-v3.yaml`, `epic-squad-goal-v3.yaml` / `epic-squad-goal-default-v3.yaml`, `epic-squad-validation-v3.yaml` / `epic-squad-validation-default-v3.yaml`, `initiative-v3.yaml` / `initiative-default-v3.yaml`, plus `common-epic-goal-v3.fragment.yaml` and `common-epic-validation-v3.fragment.yaml`): `common-release-v3.fragment.yaml` (`target: group`), `release-handler-v3.yaml` + `release-handler-default-v3.yaml` + `release-handler-v3.binding.json` (Procedure ID `aquarium-release-handler-v3`, Group ID `aquarium-release-handler-default-v3`) atomically in `TASK-196` (consuming `TASK-209`/`TASK-210` authoring), and `release-squad-v3.yaml` + `release-squad-default-v3.yaml` + `release-squad-v3.binding.json` (Procedure ID `aquarium-release-squad-v3`, Group ID `aquarium-release-squad-default-v3`) atomically in `TASK-198`. Because `tests/validate.rb` enforces exact `Dir.children(reusable)` equality against `reusable_sources + reusable_bindings + fragments` and exact `known-sources-v3.json` coverage of `v3_bases`, `TASK-209` and `TASK-210` must stage incomplete or pre-admission composed pairs under `tests/fixtures/` (updating `validate.rb` `fragments` in the exact commit if `common-release-v3.fragment.yaml` lands in `assets/adaptive/reusable/` prior to `TASK-196`), and `TASK-196` / `TASK-198` must each update `assets/adaptive/reusable/*-v3.*`, `known-sources-v3.json`, `tests/validate.rb` (inventory, `governance` suffix branch, and anchor check), and `tests/verify_podway_compatibility.py` (`pair_inventory`) in the **same commit**. Distinct native identity does not create separately authored business workflows or another scheduler. Authoring fragments/templates are not admitted runtime definitions; retain `common-release-v3.fragment.yaml` after this dossier is deleted. `TASK-198` compares expanded Group work, decisions, contracts and routes against `common-release-v3.fragment.yaml` and compares the Base session-control layer against `release-handler-v3.yaml`, declaring only owner policy/contributor differences. Check the full expanded Base + Group pair, not fragments alone.

Packaged unchanged sources with matching known-source records use qualified-known reuse and carry suitability into the first due actual checkpoint assessment under the installed native contract. Do not add a separate redundant suitability call or omit that assessment. Changed/adopted sources follow their applicable preparation, independent suitability and retention path. Preparation discovery filters same-family known records by explicit entrypoints, so another owner does not create irrelevant source dispositions.

Only the Task that finalizes actual node bytes registers digest-bound operation/semantic contracts (TASK-207/208, TASK-210/196 and owner-specific TASK-215/198 as due). TASK-193 supplies pure applicability helpers and digest-neutral requirements; TASK-206 supplies digest-neutral UI fragments/criteria. Earlier accepted helper work does not need reopening merely because a later native definition gets its first digest.

Shared and future-owner descriptions below are design context. Promote only implemented, accepted statements owned by this Epic. Later-owner requirements must already be copied into their own dossier or recorded against that owner before this dossier is deleted. Existing Korean label_ko/title/scenario metadata is display-only for the established Korean explanation; native instructions, criteria and source identifiers remain English. It is not an extra runtime contract.

## Installed scenario and suite ownership

Each preparation owner registers or updates its bounded AGY-primary suite, guest dispatch and scenario document before its Epic Validation (`EPIC-052`'s `TASK-251` consolidated the retired Codex suites into AGY-primary equivalents alongside `four-host-qualification` (`17` suites: `role-foundations` into `podway-upgrade`, `release-acceptance`, and `tests/unit/`; `epic-squad` into `squad-channel`; `epic-role-procedures` into `podway-upgrade`, `release-acceptance`, `squad-channel`, and `tests/unit/`; and `haepari-combination` into `mulgae-adoption`, `guard-failure-probe`, and `tests/unit/`), `EPIC-054` (`TASK-262`) registered `haeryong-adoption`, and `single-host-qualification` brings the current baseline to `19` total VM suites; registering `release-role-procedures` in `TASK-198` brings `tests/vm/host_suites.json` to `20` suites and must update `SUITE=all` exclusions, `exact_suites`, and `dependency_suites` in `tests/vm/host_bundle.py` alongside `TESTING.md` and `tests/vm/README.md` in the same commit). Podway-dependent suites consume `AQUARIUM_GUEST_HOST=agy`, the explicit `AQUARIUM_VM_BASELINE_PROFILE` (with guest `agy` pin) and sealed v0.2.20 `AQUARIUM_VM_PODWAY_RELEASE` inputs required by the post-`EPIC-052`/`EPIC-058` host wrapper, plus `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE` (v0.2.17) only when a baseline/upgrade case such as `podway-upgrade` requires `0.2.17` (not when verifying a `v0.1.24` baseline already on Podway `0.2.20`); do not invent new suite JSON fields. Use the actual nonempty Master-approved Epic VM execution-envelope reference as authorization_reference; old EPIC-028/031 suite authority is not inherited. No VM authority is fabricated by this planning text.

Earlier Codex suites (`role-foundations` in TASK-193 -> `podway-upgrade`, `release-acceptance`, and `tests/unit/`; `epic-role-procedures` in TASK-220 -> `podway-upgrade`, `release-acceptance`, `squad-channel`, and `tests/unit/`) were retired and consolidated under `EPIC-052` (`TASK-251`). `TASK-211` covers `squad-channel` (native/mixed Squad progression and Channel recovery across AGY delegation — originally `EPIC-052` two-track, updated pre-`v0.1.24` under amended `ADR-0014` to Invoke-First + selective `swarm`, with earlier `EPIC-052` observations predating the amendment — and Herdr runtimes, also absorbing retired `epic-squad`). `TASK-198` owns `release-role-procedures` across the four-host manifests (`hosts/{claude,codex,zcode}/hooks.json`, root `hooks.json`, `plugin_manifest.py`), integrating `TASK-212`'s recovery/checkpoint scenario inputs (`TASK-212` does not separately register overlapping Release scenarios) and documenting a non-overlapping boundary against existing `release-orchestration` (which remains focused on `inspect_publication_state.py`, tag/release alignment, and legacy `procedure: null` / non-Podway orchestration probes, whereas `release-role-procedures` covers Podway v3 `aquarium-release-{handler,squad}-v3` pair progression, Herdr + Level-2 Channel Release Squad role dispatch, and checkpoint recovery). `TASK-194` owns the Release due-evidence ledger and actual still-due AGY-primary execution (plus `four-host-qualification` when cross-host Release Squad behavior applies), not recipe or suite implementation. Reuse applicable predecessor observations rather than automatically re-running consolidated suites. Existing `release-acceptance` and stable-baseline upgrade obligations retain their original authority and evidence boundaries.

## Shared support requests and failure reports

CO must not take over TO/EX technical diagnosis, repair design or implementation when unexpected behavior occurs. Repeated per-failure debugging instructions that make CO the technical problem solver also violate this boundary. CO consumes attributed facts and proposals to assign support, set priorities, resolve scope, Writer authority and routing, and exercise its existing project acceptance, commit and publication responsibilities. Missing or blocked specialists require an appropriate assignment or a retained blocker, never an automatic CO fallback.

The assigned TO/EX handles bounded problems within the approved work. When facts or expertise are insufficient, CO assigns a compatible investigation TO or scoped EX, with SO limited to prescribed execution and observation. Support contributes only to the current action; it does not create another delivery session or move the cursor. TE assesses affected Task plans/results, EE affected Epic direction, and EV affected Release criteria through the due assessment actions. Do not invoke the whole evaluation panel for every failure. Diagnosis or repair-design authors cannot independently evaluate their resulting work.

At decisions, obtain no new delegated work: use the existing recovery or stop choices for missing evidence. At evaluator-owned actions, support supplies facts/reproduction only through SO or a non-author TO/EX; the evaluator retains judgment and unknowns. Support does not replace a required panel seat. Preserve required original author reports as evidence without treating authors as independent support. Release SO facts pass through EX interpretation before EV consumption.

Use existing ordinary reports to provide current work/node/attempt/target and unsettled operations, symptoms and reproduction conditions, confirmed facts and original evidence, attempted actions and outcomes, unresolved assumptions, requested support, expected impact and resumption conditions. These are report content obligations, not a new wire schema, message type or incident registry. Read the continuing contract at initialization; later briefs carry only current work, relevant changes and selected evidence.

| Condition | Handling boundary |
| --- | --- |
| Bounded issue within approved work | Assigned TO/EX diagnoses and corrects; run only affected or originally mandatory checks. |
| Missing information or expertise | Assign support within the original action and scope; retain attributed results and the original execution. |
| Plan, goal or authority must change | Preserve originals and use only the Procedure's existing assessment, replan, rework or stop routes and currently allowed native targets. |
| Submission, execution or settlement uncertain | Keep the original action and reservation; use that tool's recovery contract before any new work. |

This revision adds no graph nodes or exception edges. A support request is not action completion, a new node assignment, evaluation readiness or acceptance. Never present a blocked intermediate result as a frozen candidate. If no admitted route permits necessary replanning, preserve the blocker instead of inventing a jump. Rework retains native invalidation and renewed-assessment obligations; reuse applicable evidence and obtain only missing or invalidated coverage. Preserve one Writer and one unsettled assignment per actual agent. Continuation of the original request must not inject unrelated node work into a busy instance.

### Candidate absence and admitted replanning

TASK-207 exposes task-plan in the common fragment's public_targets; each Goal owner root declares manual_rework.allowed_targets containing that expanded placement. This is native manual rework, not another graph edge. TASK-202/207 allow this support-driven use only from task-implement/task-correct after complete ordinary failure intake, original execution/descendant settlement and an actual plan-change scope and grant check, and only when the current native observation lists the target. Native allowlists have no source-node guard: this restriction is an Aquarium execution rule, not native enforcement. Qualification must still cover every downstream source node, including post-commit states; unproven qualification blocks admission. Rework restores no consumed grant or successful effect.

Keep the full no-candidate report in ordinary records/checkpoint before rework abandons its native attempt; its stale items are not selectable native evidence for task-plan. Put a concise reason in the native rework reason and supply the full original report in the next plan brief. Preserve partial work and unrelated changes; the plan explicitly proposes whether to retain or revert the owned partial delta, with actual authority before any change. Writer binding is established again at task-writer. The changed plan renews TE/EE assessment; stale plan judgments cannot be reused.

For a settled producer that cannot provide a candidate and cannot take admitted rework, use typed candidate-state=no-candidate in task-implement, task-correct, epic-correct and Release R06/R15/R21. Verification-basis/focused-check work records check-state=not-designed-not-run and passes original failure facts without executing checks. In Task Goal this permits only existing blocked stop routes. At epic-correction-assessment, CO records a separate assessment-state=unavailable fact without dispatching an evaluator or populating an EE report slot. It counts as no assessment coverage. Epic correction accepted/more-fix/task-reopen options require assessment-state=available and an actual applicable EE report; unavailable permits only the existing stop options. Keep original due coverage requirements for every successful continuation.

Release R06D/R15D/R21D name their existing stop option blocked, with an attributed typed reason covering overlap, unapproved diff or no-candidate. CO records it from EX's report without EV dispatch, even if the decision's judgment attribution names EV. Source, destination and effect are unchanged. No Release manual target is added. Validation and Release retain their other original recovery, reopen, reentry and stop contracts. Finite guard-combination checks enumerate independent typed values and retain an unguarded existing blocked stop option with an actual reason, including inconsistent routing values. No-candidate or unavailable must not enable success, additional checks or finding closure. TASK-202/207/208 validate copied candidate/assessment states against the current original producer and preserve a mismatch as blocked; copied values alone establish no applicability. check-state is diagnostic, not a guard or proof of a passing check. These native node items are not a new agent-report wire schema.

CO correction briefs contain attributed original findings, bounded scope, affected judgments, evidence references and Writer grant. Repair hypotheses, technical prescriptions and patch design remain with TO/EX. Qualification covers this boundary as well as action-only support, non-author factual evaluator support, unavailable original evidence and partial-work preservation. Native and installed results remain unverified until their owning Tasks execute.

Qualification scenarios cover local repair without CO takeover, investigation within the original action, CO-authored diagnosis/repair or debugging micro-instructions classified as a role-boundary failure, only-due TE/EE/EV assessment after a plan change, uncertain original work retaining its reservation, author/reviewer separation and applicable evidence reuse. Future functional verification observes actual agent behavior; prose matching alone proves no compliance.

## Detailed implementation plan

### TASK-199 handoff for Release Procedures

The [component map](../architecture/components.md#workflow-instruction-ownership)
records the current owners and load points. TASK-199 transferred the future
instruction, support and failure-recovery obligations below in commit
`51d2640b18cd87370f699ddfddc1fa69d51aa40a`. Git retains the original
requirements and planning identity map at `953d2db32c3c5631f6084d8851612a5fb62b3eb5`.
EPIC-045 owns both Release workflows. EPIC-043 and EPIC-044 own their
instruction replacements and installed Validation.

Use the [EPIC-042 foundation owners](../roadmap/archive/README.md#epic-042-establish-shared-role-aware-execution-foundations)
for capability mapping, scoped document maintenance, current-node context,
instance and Writer duties, original assignment settlement, and evidence
applicability. Consume accepted graph projection from TASK-218 and Channel
lifetime and intake from TASK-197/205. These producers retain their existing
acceptance obligations. Release uses an exact owner-specific source and binding.
Keep Action instructions and typed results with the current work, decision
criteria and guards with the current Decision, and continuing roles at
initialization on the activated route. Load only due capabilities and use
paired skills for native operations. Recovery uses the retained source and
original pending operation.

### TASK-214: Resolve Release role profiles and assignments

- **Inputs and changes:** Resolve EX/EV/SO profiles, pools and duties using accepted instance contracts, consuming existing `adaptive_channel.py` role mappings (`Release Evaluator` -> `judge`, `Release Executor` / `Support Operator` -> `worker`).
- **Integration:** Extend `adaptive_roles.py` (or a dedicated Release profile helper consumed by `adaptive_roles.py`) for Release resolution and role defaults: explicit CLI/model, default `"high"` effort, `EX`/`SO` pools selected by per-slot `profile_index`, one logical `EV`, and `herdr-zcode` strictly excluded outside `epic-squad` read-only `SO`. Enforce fail-closed refusal in `release-handler` whenever explicit `CLI + model` profiles are supplied, redirecting to `$aquarium:release-squad` (symmetric with `epic-handler` -> `epic-squad`). Preserve ordinary instance handles, one Writer and factual-only SO.
- **ADR-0015 scoping:** Keep `adaptive_squad.py` (`resolve_profiles` closed Delivery keys) and single-host `epic-handler` native `role_slot_profile` (`route: "native"`, `configuration: "current-coordinator"`, `requested: None`) completely untouched, and update `references/host-runtime-adapter.md` (and root `AGENTS.md` within `<= 12,288` B if affected) so the role-helper immutability clause is explicitly scoped to single-host `epic-handler` `swarm` live-catalog pinning provenance rather than blocking Release profile resolution.
- **Evidence:** Add xdist-safe native `pytest` unit tests (`tests/unit/`, zero `unittest.TestCase`) checking native omission, missing CLI/model, `release-handler` fail-closed `CLI + model` refusal, `herdr-zcode` rejection, invalid `profile_index`, wrong handle, unsupported configuration and no provider fallback.
- **Compatibility:** Reuse accepted predecessor interfaces. Focused source checks belong to this Task; remaining installed behavior belongs to EPIC-045 Validation. No new scheduler, registry or tool API.

- **Exact Release interface:** target.release.profiles holds separate EX/EV/SO selections. EX/SO may be pools selected by per-slot profile_index; EV is one logical profile. No rotation or silent fallback. Configuration selection proves no launch/identity; actual handles remain in existing v3/checkpoint observations.

Current [Release roles](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md#roles-and-authority)
govern ordinary Handler assignments. The
[accepted role contract](../../plugins/aquarium/references/workflow-roles.md#roles-and-scope)
defines continuing duties for the activated owner. At assignment initialization,
TASK-214 owns Release-specific profile resolution, pools and actual instance
correlation. Preserve one logical EV, one Writer, factual-only SO and fresh QA
cohort independence. Verify omissions, invalid configurations and handle
mismatch. Active ordinary releases retain their original role interpretation.

### TASK-209: Release preparation and QA work

- **Files and inputs:** Build the `aquarium.procedure-fragment/v3` (`target: group`) preparation/QA placements (`common-release-v3.fragment.yaml`) and a draft `release-handler-v3` Base/Group/binding fixture under `tests/fixtures/` from the existing Release references and original `release-qa` contracts, respecting `tests/validate.rb`'s `Dir.children(reusable)` invariant (update `validate.rb` `fragments` in the same commit only if `common-release-v3.fragment.yaml` is placed in `assets/adaptive/reusable/` here rather than promoted with `TASK-196`).
- **Implementation and output:** Define EX work, EV plan/QA-readiness scopes, SO facts, candidate identity and original correction/confirmation. Expand the admitted scenario inventory into fresh distinct QA EX instances, keeping fixture-only briefs and peer findings withheld.
- **Evidence and dependency:** Consume TASK-219/202/193/201/214. Compose disposable v3 Base + Group fixtures via `compose_pair()` using `yaml_safe_load` / `_NativeYamlLoader`, and add xdist-safe native `pytest` tests (`tmp_path`, zero `unittest.TestCase`) for cohort expansion, authorship independence and original scenario/attempt admission. Do not claim an incomplete Release pair or draft binding is Aquarium-qualified.
- **Compatibility:** TASK-210 completes the source; TASK-196 establishes Release admission. Reuse `manage_release_qa.py` without weakening its Design Gate, scenario independence or confirmation exceptions.

- **Inert authoring prerequisites:** Declare the `family: "release"`, `entrypoint` (`"release-handler"`, `"release-squad"`), `allOf` `^aquarium-adapt-release-` binding ID pattern, and required `aquarium.release.*` signature definitions in `procedure-binding-v3.schema.json` here with no `ACTIVATED` consumer or live `known-sources-v3.json` entry enabled. Draft v3 bindings and composed pair fixtures under `tests/fixtures/` can then be schema-validated without tripping `tests/validate.rb` or claiming qualified Release readiness. TASK-196 implements actual Handler activation and semantic gates; TASK-198 activates Squad.
- **Support and failure handling:** Define EX-owned diagnosis and repair with optional factual SO support; CO assigns resources and authority without taking over technical problem solving. Preserve fresh QA independence and original scenario restrictions.
- **Review reconciliation:** Give R06/R15 typed candidate/delivery/reason outcomes and rename their existing stop options blocked. Preserve source/target/effect and no-EV failure bookkeeping.

| Original preparation and QA obligation | Current owner and load point | Planned TASK-209 owner and acceptance | Retained owner |
| --- | --- | --- | --- |
| Discovery, note settlement, exact plan and QA readiness | [Release preparation](../../plugins/aquarium/skills/release-handler/references/release-preparation.md) and [Release assessments](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md#four-assessment-boundaries), before their dependent effects | Common preparation Actions and Decisions bind actual proposals, scope, evidence and clean candidate. Separate scoped EX delivery from independent EV judgments. | Original ordinary Handler preparation and its clean-candidate contract. |
| Scoped document maintenance during preparation | [Documentation governance](../../plugins/aquarium/references/documentation-governance.md), [directory guidance](../../plugins/aquarium/references/directory-agent-guidance.md) and [release notes](../../plugins/aquarium/references/release-notes.md) govern their current callers. | When maintenance is due, the preparation Action consumes the [`document-update` capability](../../plugins/aquarium/skills/document-update/SKILL.md). Pass the approved scope, affected paths, original sources and language. Return changes to affected canonical documents and applicable guides, the exact release-note decision or proposal, the required prose-pass result and any coverage gaps. Verify the scoped handoff and the excluded effects. Lifecycle mutation and dossier deletion each require separate authority. | Retained and opted-out Release routes use the applicable preparation contract. [Task Document](../../plugins/aquarium/skills/task-document/SKILL.md) keeps its public entrypoint and Task callers. |
| QA work, remediation, confirmation and original coverage | [Release QA](../../plugins/aquarium/skills/release-qa/SKILL.md), at scenario admission, result intake and confirmation, with the [Handler preparation handoff](../../plugins/aquarium/skills/release-handler/references/release-preparation.md#call-qa-and-delegate-bounded-remediation) | Common QA and correction placements keep fresh independent scenario EXs, fixture-only briefs, withheld peer findings, Design Gate, original verdicts, exact attempt and permitted confirmation. A no-candidate result at `R06` or `R15` passes original failure evidence to the existing blocked option without EV dispatch. | Standalone QA and active ordinary releases preserve the existing leaf and original attempt rules. |

TASK-201 delivered [Document Update](../../plugins/aquarium/skills/document-update/SKILL.md)
in commit `dfc776014c4d7f55db655f5246404488d96a31bc`. The
[capability lookup](../../plugins/aquarium/references/adaptive-execution.md#shared-acceptance-and-capability-lookup)
owns its declaration and selection. TASK-209 owns the Release preparation
handoff and its scoped checks. EPIC-045 owns installed verification of that
consumer. Document Update accepts scoped work without requiring a Task ID.
Lifecycle changes and dossier deletion have separate authority, and Task
Document keeps its existing callers.

TASK-209 authors the preparation and QA evidence flow. `R06` delivers the
original preparation receipts and `R08` carries them with the committed
candidate into `R_EVIDENCE` and `R_CHECK_SCOPE`, which TASK-209 authors for QA
readiness. Bind each receipt to its original candidate and coverage. When the
report contract supports it, reference verified identical assignment bytes
from the QA or readiness report. Keep each original scenario assignment,
attempt, verdict and scope readable.

### TASK-210: Release gates and publication recovery

- **Files and inputs:** Complete the Release v3 Base + Group pair definition (`common-release-v3.fragment.yaml` + pre-admission `release-handler-v3` / `release-handler-default-v3` pair staged in `tests/fixtures/` until `TASK-196` atomic activation) with gate, installed-Job, distribution-identity and publication/recovery work, consuming TASK-209 and original publication inspectors.
- **Implementation and output:** Keep gate-first and commit-first placements separate. Partition Group vs. Base cleanly under `podway.procedure/v3` + `podway.execution-group/v1`: the Execution Group owns preparation, QA, policy-due installed-Job verification, gate execution, and typed `return-group-result` (`result_items` carrying `execution-status`, candidate/QA/VM/gate/distribution-identity basis, and `stop-evidence`, with zero `finalization` effects or `session_goal` assessments), while the Base owns the Anchor (`execution_group.anchor` + `plan_inputs` + anchor assessment check), `success_return`, Coordinator-owned release commit/publication (`main`, annotated tag, hosted release observed independently; mutate only the authorized next missing object), whole-release completion assessment, final acceptance/closeout governance suffix, and `replan_decisions`. The next-cycle question (`R34`) remains strictly after native finalization.
- **Evidence and dependency:** Check the complete composed v3 Base + Group pair via native `pytest` tests, finite typed-choice guard combinations and explicit repair/stop dispositions, and trace both gate/commit orders, a changed post-hook candidate, partial publication, committed warnings, uncertain effects, missing original receipts and policy-permitted gate reuse.
- **Compatibility:** No publication replay, rewritten objects or invented acceptance. The catalog exposes 93 business nodes across the logical Release DAG, lowered onto the v3 Base (Anchor, commit/publication/acceptance/closeout governance suffix, `replan_decisions`) + Group (`common-release-v3.fragment.yaml` + `return-group-result`) pair with no extra independent review round; the catalog JSON itself is planning data, not a runtime-admitted definition.
- **Support and failure handling:** Apply the common failure/recovery contract to existing Release replan, gate and stop decisions; preserve uncertain original effects and add no exception graph.
- **Review reconciliation:** Apply the same typed R21/R21D blocked outcome; finite state checks reject false readiness and preserve consumed effects.

| Original gate or publication obligation | Current owner and load point | Planned TASK-210 owner and acceptance | Retained owner |
| --- | --- | --- | --- |
| Due checks and exact final gate/commit order | [Gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md) at post-QA delivery and recovery | Release gate Actions and Decisions preserve both repository orders, exact post-hook identity, policy-allowed reuse and approval. The evidence and check-scope placements select only missing, invalidated or mandatory checks. Keep EX interpretation of SO results. `R21` preserves original failure and routes no-candidate work to the existing blocked option. | Original policy and gate evidence stay with the originating Release. |
| Installed acceptance and distribution identity | [Manual acceptance](../../plugins/aquarium/skills/release-handler/references/manual-vm-acceptance.md) and [Haepari integration](../../plugins/aquarium/references/haepari-integration.md#final-distribution-identity), when policy requires them | The installed-Job work and evidence intake preserve one original authorized Job, resource custody, revision-fenced completion, verified consumer cleanup and native collection. Compare the exact distribution payload to the tested candidate. | Reconnect the original Job and retain its scoped observations and cleanup contract. |
| Publication readiness, forward recovery and completion | [Publication recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md) at readiness, each remote observation, and completion | Publication work retains separate original observations of main, annotated tag and hosted release, EV readiness and completion, and exact authority for the next missing effect. Recover uncertain operations without replay. Keep the next-cycle proposal after terminal finalization with separate authority. | Existing release and its original external effects remain with the installed Handler. |

Consume TASK-209's `R_EVIDENCE` and `R_CHECK_SCOPE` results at later gates.
Recheck applicability against the current candidate and Release policy. QA,
installed verification and distribution identity retain their exact candidate
bindings. Readiness consumes
the original evidence and the applicability decision for the actual post-hook
candidate. A changed gate input or unverified identity keeps the affected gate
due. Retain the original EV assessment scopes.

### TASK-196: Release family and exact admission

- **Handler activation (atomic commit boundary):** Consume TASK-209/210/214. Use the inert family/signature declarations from TASK-209; atomically publish `assets/adaptive/reusable/{common-release-v3.fragment.yaml,release-handler-v3.yaml,release-handler-default-v3.yaml,release-handler-v3.binding.json}` (Procedure ID `aquarium-release-handler-v3`, Group ID `aquarium-release-handler-default-v3`) with an explicit `["release-handler"]` record in Generation 3 `known-sources-v3.json`, and in the **same commit** update `tests/validate.rb` (`reusable` inventory, `governance` suffix branch, and Release anchor check) and `tests/verify_podway_compatibility.py` (`pair_inventory`, plus disposable `/tmp` official Podway `v0.2.20` `make test-podway-compat`). Do not activate `release-squad` before `TASK-198` creates that actual owner.
- **Required source sites:** Cover `adaptive_definitions.FAMILY_ENTRYPOINTS["release"]`, `adaptive_entrypoint.py`, `adaptive_admission.py` (Generation 3 `known-sources-v3.json` `installed_package(..., generation=3)` / `read_pair_package`, `selection_contract`, `selected_pair_review`), `adaptive_preparation.py`, `adaptive_execution.py` (`ACTIVATED` + Release Group return check), `adaptive_qualification.py` (review-inapplicable family sets + Release capability/acceptance/finalization gates), `adaptive_suitability.py`, `adaptive_finalization.py`, and `manage_adaptive_procedure.py`. Never route Release through legacy `known-sources-v2.json`. A schema enum or source preview alone is insufficient.
- **Review and authority:** Use review.route=not-applicable only for the Release family/owners, reflecting absence of a separate technical-review leaf without waiving original QA/EV/gates. Release source-change approval must have its actual authorized source; epic-delegation is refused. No invented universal release approval is added.
- **Negative evidence:** Add xdist-safe native `pytest` tests refusing missing acceptance/finalization guards, Group-level `finalization` or `session_goal` leaks, wrong source/owner, consumed grant, Release `epic-delegation` and Release-only `review.route=not-applicable` on another family. Verify unchanged Generation 3 known-pair reuse, exact changed-byte refusal and legacy `procedure: null` behavior. `TASK-198` adds its separate `release-squad-*-v3.*` pair and known record, never another binding on `aquarium-release-handler-v3`.
- **Legacy lifecycle:** Active procedure:null releases finish under their installed workflow before an upgrade. Do not auto-migrate or resume them through a new candidate consumer. New explicit pre-mutation opt-out invocations use the supported non-Podway path and independent role helpers.

[Adaptive source selection and retention](../../plugins/aquarium/references/adaptive-procedures.md#selected-admission-retention-and-recovery)
governs existing Podway callers. The current Release Handler uses ordinary v3
with `procedure: null`. TASK-196 owns planned Release Handler source and
binding admission, typed acceptance and terminal controls, and exact recovery.
Check the full expansion and refusal of wrong owner, changed source, consumed
grant or Epic delegation. The Release-only technical-review disposition keeps
all original QA, EV and repository gates due. Existing null-procedure releases
finish with their installed workflow. The new non-Podway route requires explicit
opt-out before mutation and keeps the same role and effect boundaries.

### TASK-216: Integrate Release planning and approval

- **Inputs:** Consume TASK-218/196/205/214 and [`planning-capabilities.md`](../../plugins/aquarium/references/planning-capabilities.md). Deliver the shared Release planning contract (wiring Track 1 read-only `$lore-query` and `$use-gaori-status` with `<= 5s` non-blocking skip during `RP01` discovery, plus Track 2 Timing B conditional Sorage opt-in only when cross-repo release alignment signals exist — zero prompt fatigue on single-repo releases) and native `release-handler` `plan-only` / `plan-handoff` / early EV / `aquarium-release-handler-v3`-derived approval.
- **Pre-entrypoint boundary:** Provide a resolver-backed Squad planning fixture/interface here, not a nonexistent release-squad skill. TASK-198 creates/registers that owner, instantiates its source/binding, applies this contract and verifies actual mixed Squad planning and host refusal.
- **Evidence:** Check actual Handler plan readiness, Track 1 non-blocking skip, missing EV/provider capability, `aquarium-release-handler-v3` pair identity, unchanged version/mode/effect approval, host refusal and zero delivery/check/session/Sorage-mutation effects during `plan-only` / `plan-handoff` via xdist-safe native `pytest` tests. Fixture evidence does not claim live Squad startup.

[Release preparation](../../plugins/aquarium/skills/release-handler/references/release-preparation.md#deliver-preparation-and-assess-the-plan)
owns existing plan readiness. TASK-216 owns planned shared Release approval
projection, early independent EV and native Handler plan-only. Carry actual
source, node and authority into approval and keep original version, mode and
effect decisions. Confirm refusal without delivery, checks or session effects.
Its Squad interface is a planning fixture. TASK-198 owns actual Squad startup.

### TASK-212: Release Handler integration

- **Files and inputs:** Thin `skills/release-handler/SKILL.md` (`< 24,000` B hard ceiling, `description <= 250` chars soft / `<= 1,024` hard), retain necessary legacy/opt-out material and `EPIC-062` (`TASK-299`) `planning-capabilities.md` + `sorage-collaboration.md` pointers, and connect the shared Release `v3` family (`aquarium-release-handler-v3`).
- **Implementation and output:** Use native CO/EX/EV/SO, all four original EV assessment scopes, due-check composition, exact grants, Job ownership and forward publication observations. Normal release is Podway-backed; missing readiness points to the existing repository/global setup workflow under separate authority, without automatic installation. Retarget-only and next-cycle-only stay bounded outside it. Keep fail-closed refusal redirecting explicit `CLI + model` profiles to `$aquarium:release-squad`.
- **Evidence and dependency:** Consume TASK-216/196. Prepare native release fixture tests (native `pytest`, zero `unittest.TestCase`) and AGY-primary VM scenario inputs for role work, mode/gate order, explicit opt-out, missing readiness and partial-publication recovery across all four host plugin manifests. TASK-198 integrates and registers these inputs in release-role-procedures; this Task does not register an overlapping suite.
- **Compatibility (`ADR-0015` & `ADR-0017`):** Internal single-host role delegation uses native host transport with no Sorage Channel (`ADR-0015`), while preserving `ADR-0017` (`EPIC-062`) owner-level Sorage collaboration under [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md) across all four hosts whenever Master explicitly requests/authorizes a Coordinator-owned Channel, Exchange, or Handoff (disclosing native Sorage `main`-cannot-post and `>= 2` registered Projects constraints; delegated `EX`, QA `EX`, `EV`, `SO`, and `task-commit` remain strictly excluded). No silent opt-out or replacement of an unrelated active session; active `procedure: null` runs finish with their installed workflow before upgrade; new explicit opt-out remains supported.
- **Support and failure handling:** Connect native EX support and the CO boundary through existing work/report/opt-out paths; missing support never makes CO the repair author.

The [Release Handler entrypoint](../../plugins/aquarium/skills/release-handler/SKILL.md)
retains purpose, scope, approvals, selection, start and resume. TASK-212 connects
the planned native Handler Actions, Decisions and original evidence to the
accepted source and binding. Preserve all four assessment scopes, scoped EX
diagnosis and repair, factual SO, and Coordinator authority and recovery. Remove
only replaced loads on the new Handler path. Keep old Handler recovery, explicit
opt-out, and bounded retarget and next-cycle access. Pass the scenario inputs
to TASK-198. EPIC-045 Validation owns installed evidence.

Use the [direct consumer map](../architecture/components.md#direct-consumers-of-workflow-references)
for Release Handler edges in supervised orchestration, ordinary v3, workflow
roles, the agent orchestration specification and the testing and releasing
guide. TASK-212 updates the edges affected by its Handler migration. Keep
ordinary v3 reports, due Release QA and evaluation references, and original
retained and opt-out entrypoints reachable.

### TASK-198: Release Squad entrypoint

- **Real owner & atomic commit boundaries:** Consume TASK-216/196/205/214 and `EPIC-052`'s four-host package pipeline (`plugin_manifest.py`, host-isolated hooks and role adapters). Create Class 1 `plugins/aquarium/skills/release-squad/{SKILL.md,agents/openai.yaml}` (`disable-model-invocation: true`, `allow_implicit_invocation: false`, body `<= 12,000` B soft / `< 24,000` B hard, `description <= 250` chars soft), wiring [`planning-capabilities.md`](../../plugins/aquarium/references/planning-capabilities.md) (Track 1 + Timing B) and owner attribution. Atomically emit `assets/adaptive/reusable/{release-squad-v3.yaml,release-squad-default-v3.yaml,release-squad-v3.binding.json}` (Procedure ID `aquarium-release-squad-v3`, Group ID `aquarium-release-squad-default-v3`) from `common-release-v3.fragment.yaml` with an explicit `["release-squad"]` record in `known-sources-v3.json`, and in the **same commit** update bundled skill counts **`34 -> 35`** (Class 1 `15 -> 16`, Class 1/2 `28 -> 29`) and reusable pair inventories across `references/skill-invocation-gating.md`, `references/planning-capabilities.md` (where skill inventory applies), `tests/validate.rb`, `tests/verify_podway_compatibility.py`, `tests/e2e/test_agy_plugin_package_cli.py`, and `tests/unit/test_setup_package_contracts.py` (plus disposable `/tmp` official Podway `v0.2.20` `make test-podway-compat`).
- **Dispatch and planning:** Implement the release-squad adaptive_execution branch: resolve EX/EV/SO configuration, bind each current role slot to role_execution, apply native or Herdr transport and inherited invocation Channel, and preserve one Writer, original fresh QA cohorts and independent EV. Reuse the TASK-216 plan-only contract and now verify actual mixed planning/refusal before delivery.
- **Evidence:** Compare expanded Group topology (`release-squad-default-v3.yaml`) with `common-release-v3.fragment.yaml` and the Base session-control layer (`release-squad-v3.yaml`) with `release-handler-v3.yaml`, apart from declared owner policy/contributor differences. Add xdist-safe native `pytest` tests (`tmp_path`, zero `unittest.TestCase`) for new-owner admission, Generation 3 known-pair reuse, changed bytes/binding refusal, retained Handler and Squad pairs without tuple ambiguity, source-consistent profile dispatch/pools, native omission, standalone leaf/QA independence and no silent Handler/provider fallback. Register `release-role-procedures` (`19 -> 20` suites in `tests/vm/host_suites.json`, updating `SUITE=all` exclusions, `exact_suites`, and `dependency_suites` in `tests/vm/host_bundle.py` and documenting its non-overlapping boundary with `release-orchestration` in `TESTING.md` / `tests/vm/README.md`) for `TASK-194` without treating source checks as installed observations.
- **VM baseline admission:** `tests/vm/host_bundle.py` currently admits dependency-suite baselines only for historical Podway `v0.2.14` or the exact sealed `v0.2.17` previous release. Extend that admission to accept and verify the released `v0.1.24` baseline with Podway `v0.2.20` before TASK-194 collects evidence — without requiring `--podway-previous-release` when the baseline profile already expects `0.2.20` (keeping `0.2.17` required for `podway-upgrade`) and verifying `executable_sha256` plus **both** pinned `v0.2.20` skill trees (`use-podway` and `create-podway-procedure`) — leaving `v0.2.17` -> `v0.2.20` upgrade coverage unchanged.
- **Boundary:** No separate business Release DAG is authored here. Existing active null-procedure runs finish under their original installed workflow; new opt-out remains explicit and uses Podway-independent role helpers.
- **Support and failure handling:** Connect the same EX support contract to native/Herdr Release Squad assignments and its existing Channel; preserve EV independence and original QA limits.
- **Review reconciliation:** Compare full manual target declarations where present; this Release amendment adds no manual target.
- **Herdr dual-runtime consumption:** Consume completed [`EPIC-049`](../roadmap/archive/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad) Canonical Outcomes (`herdr-tui`/`herdr-core` runtime selection, shared Channel/role handles, and installed observations) and `EPIC-052`'s AGY delegation contract (updated pre-`v0.1.24` under amended `ADR-0014` to Invoke-First + selective `swarm`, noting earlier `EPIC-052` observations predate the amendment) plus Claude/ZCode host role routing directly instead of introducing a Codex-only or TUI-only Release Squad path.
- **Sorage v0.1.6+ / ADR-0017 Channel and Exchange reconciliation:** Consume [`EPIC-051`](../roadmap/archive/README.md#epic-051-adopt-sorage-v016-and-redesign-channel-and-exchange-collaboration) and [`EPIC-062`](../roadmap/README.md#epic-062-adopt-topology-first-sorage-collaboration-and-proactive-planning-capabilities) (`ADR-0017`) Sorage `v0.1.6+` contracts: manage one **Level-2 Intra-Release Squad Channel** via `adaptive_channel.py` (`CHN_INVALID_INPUT` `64` / `CHN_TOO_LARGE` `65` staging refusal parity across `herdr-tui` and `herdr-core`; `CO` as `main`, `Release Evaluator` `EV` as `judge`, `Release Executor` `EX` and `Support Operator` `SO` as `worker`; strictly disjoint from any Level-1 Initiative Channel via `channel-mismatch`; 59-tool `readOnlyHint: true` MCP preferred with CLI fallback only when unavailable), and wire concise Master-authorized Coordinator-only cross-project Exchange/Handoff boundaries referencing [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md) via upstream `$start-exchange`/`$join-exchange` (explicit authorization or user-supplied Exchange ID, or Timing B conditional proposal only when cross-repo release signals exist; zero implicit discovery; same-Installation `>= 2` Projects; untrusted peer data granting no QA pass, release-gate, commit, push, tag, hosted Release, or publication authority; primitive-specific `all: true` / `alreadyHandled` / `replayOnly: true` recovery and disposable local staging cleanup before closeout). Keep delegated `EX`, fresh QA `EX`, `EV`, `SO`, and `task-commit` strictly excluded from external Exchanges/Handoffs, keep `herdr-zcode` outside `release-squad` (Epic Squad read-only factual SO route only), and route any mid-Release cross-repo scope change surfaced by a Coordinator Exchange through the admitted Release Procedure's explicit replan/re-approval gates rather than altering scope silently or bypassing EV/QA/release gates.

The current package has no Release Squad entrypoint or
binding. The [Release contract](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md)
and [Squad instruction boundary](../architecture/components.md#squad-instruction-boundary)
govern their existing callers. TASK-198 owns the planned Release Squad entry,
distinct root, binding, known record and removal of replaced Squad-path loads.
Compare full expanded business work and session controls with the common source
and Handler root. Preserve declared owner policy and contributor differences,
all four EV scopes, fresh QA, actual mixed planning and refusal, one Writer,
and original operation recovery. Reuse the accepted Sorage `v0.1.6+` Channel
lifetime, staging-refusal, and intake contracts for Herdr work alongside
Coordinator-only cross-project Exchange boundaries under
[sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md).
Native work keeps native returns. Preserve active
Handler releases and the separate explicit Release Squad opt-out route. Register
the suite with TASK-212 scenario inputs for TASK-194.

### TASK-213: Compatible reference migration

- **Files and inputs:** Consume TASK-199's inventory and the implemented owners from TASK-220/211/212/198/201. Remove or trim only replaced duplicate instructions.
- **Implementation and output:** Keep legacy material reachable for admitted old sessions and explicit opt-out. Remove dead new-path loads; preserve other six consumers (`EPIC-046`) and `initiative-commander` (`EPIC-060`), synchronize canonical specs/architecture/public docs and root `AGENTS.md` (strictly keeping `AGENTS.md <= 12,288` bytes via concise compaction where needed), and maintain `EPIC-052` four-host packaging compatibility (`plugin_manifest.py`, host-scoped hooks/adapters, `< 24,000`-byte skill bodies).
- **Evidence and dependency:** Check local links, inventory completeness, retained-source resume, opt-out and unchanged original obligations. Use behavior checks for shared helpers rather than asserting every shared file is byte-identical.
- **Compatibility:** This is not the six-workflow redesign reserved for EPIC-046. Minimal shared compatibility maintenance is allowed; runtime evidence and unresolved active consumers prevent premature deletion.
- **Bounded remainder:** Complete Release reference migration and only remaining changed shared-consumer links. Earlier Epics finish their own affected migration before acceptance; this Task does not repeat their inventories or defer their correctness.

The [component map](../architecture/components.md#capability-and-reference-consumers)
identifies current reference consumers. After TASK-220/211/212/198 complete
their own migrations, TASK-213 reconciles only Release and shared edges still
affected by the final replacements. Use the [direct consumer map](../architecture/components.md#direct-consumers-of-workflow-references)
to check those residual links. Preserve the retained v2, historical Goal and
DF-004 references, and installed scenario evidence within their original scope.
Check Goal Evaluator and Release QA handoffs, Task Commit attribution, supported
review links, `task-document`, public and specification links, historical
outcomes, all six EPIC-046 workflows, and `EPIC-052` four-host compatibility (`hosts/{claude,codex,zcode}/`, root `hooks.json`, and `plugin_manifest.py`). Remove an obsolete load only after every original consumer has a
reachable owner, including active and explicit opt-out consumers. Check
retained-source resume and opt-out behavior for changed shared helpers. Preserve
historical evidence and original acceptance obligations.

### TASK-194: Integrated and installed qualification

- **Files and inputs:** Consume TASK-213, the registered AGY-primary (plus four-host as applicable) scenarios/recipes/suites prepared by TASK-198 with TASK-212 inputs, and exact earlier receipts (including `EPIC-052` `TASK-252` baseline observations). Own the due-evidence ledger and selected execution only; do not reimplement suite or recipe preparation.
- **Implementation and output:** Maintain a criterion/scenario ledger for remaining Release plan-readiness, QA/gate/publication and Release retained/opt-out upgrade and timeout/unknown recovery, plus only affected predecessor regressions. Include due rendered disposable-consumer UI coverage or preserve its explicit unknown state.
- **Evidence and dependency:** Run only still-due installed scenarios against the exact candidate in the dedicated UTM under explicit authority (`AQUARIUM_GUEST_HOST=agy` primary, plus `SUITE=four-host-qualification MODE=manual` if cross-host Release Squad behavior requires). Retain original negative results, Job identity, manual decisions, upgraded inventory and verified consumer cleanup. Reuse applicable focused evidence.
- **Compatibility:** Master controls VM power. Preparation, helper passes and design agreement prove no installed behavior; unavailable mandatory evidence prevents the corresponding completion claim.
- **Release-only scope:** Verify remaining Release provider/QA/gate/publication/upgrade behavior. Earlier Epics own their installed qualification at their own Validation; retain applicable receipts and run only affected predecessor regressions.

Consume original [Release verification records](../../tests/vm/README.md#epic-031-verification-and-directed-closeout)
and [TASK-252 qualification observations](../../tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations)
with the exact TASK-198 scenario inputs. TASK-194 owns only due Release
qualification and affected predecessor regressions, with original failures,
installed scope and remaining gaps recorded against the exact candidate and Job.
Reuse original observations only within their applicable scope.

Record the exact target, original receipt and applicability basis for reused
results in the due-evidence ledger. Cover both reuse allowed by Release policy
and a candidate change that leaves QA, installed verification or distribution
identity evidence due. Execute only the installed observations still due.

### TASK-195: Actual Validation closeout

- **Files and inputs:** Consume TASK-194, durable-owner inventory, all original whole-Epic criteria, exact final record/deletion proposal and real remaining grants.
- **Implementation and output:** Run this canonical Task in Validation's `epic-closeout` lane after EPIC-045's other nine member Goals. Promote durable content during delivery and verify final coverage; obtain EE assessment, CO project review and Master's actual overall acceptance. Apply only the accepted finite record delta, replace Detailed SOT with Canonical Outcomes, settle the TODO entry and delete the live dossier at its accepted last-consumer boundary.
- **Evidence and dependency:** Confirm actual accepted scope, final commit/post-hook identity, conditional-closeout consumption and native finalization before completing TASK-195/EPIC-045. Missing acceptance or an unresolved original operation keeps closeout pending.
- **Compatibility:** Replace website dossier links/downloads with durable outcomes. Remove only approved owned temporary captures after the final native consumer; do not blanket-delete retained bundles or recovery evidence. Resolve the custom-directory ignore rule by an explicit keep/remove decision matching retained consumers. No dossier archive and no member-Task grant for this scope.
- **No program closeout:** This Task closes EPIC-045 only. Each earlier Epic closes through its installed owner's adequate retained/restored Validation or qualified successor path.
- **Attribution:** TASK-195 settles EPIC-045 record-only closeout through the installed epic-squad owner. Its closeout commit uses Aquarium-Workflow: aquarium:epic-squad, Aquarium-Epic: EPIC-045 and Aquarium-Task: none, matching the Epic-owned accepted candidate. This states attribution only and grants no commit.

The current [Squad commit and acceptance contract](../../plugins/aquarium/references/epic-squad-execution.md#additional-reviews-and-commits)
governs closeout. TASK-195 settles only EPIC-045's record changes under actual
overall acceptance and the matching unused conditional grant. Promote accepted
ownership and dispose of temporary material at its approved last-consumer
boundary. Keep original references, exact result and acceptance identity, and
native recovery evidence through closure.

For this Epic's record-only closeout, use the installed Squad owner's
admitted closeout path. Carry the approved review route, successful
integration basis, pinned requirements and focused checks on the exact
proposal within that definition. Reuse the closeout EE report only where its
scope, current applicability and the installed definition permit. Master's
actual acceptance and the conditional commit grant remain separate.

## Release work and original policy

CO reads original requirements and authors the overall plan. EE reviews Epic direction or EV reviews Release readiness early, before execution approval. Review advice is distinct from authorship. Planning is outside a running delivery session. Prepare the scoped early EE/EV instance before execution approval, share the source DAG, node ownership, evidence-reuse decisions and reviewer findings with Master, and obtain the original execution envelope once. Native host Plan mode and Aquarium plan-only are distinct: permitted internal read-only review may run, but actual host/tool refusals must remain visible. Plan-only creates no delivery session or product edit. The reviewed dossier retains this plan until its declared accepted closeout. Provider, Channel, and cross-project Exchange communication grants no product edit, check, installation, commit or publication authority.

Task work separates Writer transfer, implementation, due verification design/execution/interpretation, UI applicability and affected UI review, then complete original delivery intake. The original Goal and Validation assessment, review-route, correction, acceptance and goal-outcome gates remain due. A not-applicable UI review returns its actual reason and applicable original basis, never a fabricated browser result. Correction and reentry carry original targets, pending operations, findings, review ordinals and remaining grants. Unchanged scopes use applicable originals rather than fresh provider calls.

The QA scenario cohort is not one reusable EX: before dispatch, CO expands the admitted original scenario inventory into distinct fresh EX slots and actual handles under release-qa. Preserve its original fixture-only briefs, withheld peer findings, Design Gate, confirmation exceptions and exact attempt authority. EX profile selection does not waive fresh-instance independence.

Release retains preparation, exact QA readiness, fresh QA or admitted original reuse/confirmation, policy-due installed verification, gate/commit order, original-evidence composition, distribution identity and separately observed publication stages. EX interprets SO facts. EV performs the four due Release assessment scopes without duplicate local/global rounds. Bookkeeping composes references and applicability, not another audit or test suite.

Both Epic Validation candidates explicitly compose original Task evidence, plan only due integration checks, select direct/SO execution or applicable reuse, interpret original results, decide Epic UI applicability and perform only needed integration UX review before assembling independent audit inputs. Unchanged Task results remain original evidence. These work nodes do not replace the original first independent integration panel or selected technical review.


## Proposed Release Squad entrypoint guidance


This is retained planning text, not an installed or repository skill.

#### Release Squad

Read the accepted shared role and binding contract and the release contracts for [preparation](../../plugins/aquarium/skills/release-handler/references/release-preparation.md), [gates](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md), [publication and recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md) and [installed acceptance](../../plugins/aquarium/skills/release-handler/references/manual-vm-acceptance.md). Those contracts own actual release requirements and effect boundaries. Do not invoke release-handler under another owner.

Keep CO in the current session. Resolve EX, EV and optional SO profiles separately. A supplied profile requires its CLI and opaque model; omitted effort is high. A wholly omitted profile uses native defaults. Never silently change a selected provider or route. Keep one logical independent EV across plan, QA readiness, publication readiness and completion. Several scoped EX instances may contribute; one shared-checkout Writer at a time. SO supplies prescribed facts, never acceptance or finding closure.

Inspect original repository release policy, candidate and publication facts, running bounded Track 1 read-only enrichment (`$lore-query` and `$use-gaori-status` with `<= 5s` non-blocking skip per [planning-capabilities.md](../../plugins/aquarium/references/planning-capabilities.md)) and proposing Timing B Sorage coordination only when cross-repo release alignment signals exist. In Plan mode or `plan-only` / `plan-handoff`, CO prepares the work DAG and obtains the initial EV review without product edits, tests, installation or Podway sessions. Requested supported Level-2 Squad Channel communication (or explicitly authorized owner-level Sorage collaboration under `ADR-0017`) is separate from implementation; honor actual host refusals. Obtain the existing version, mode, proposal and effect approvals at their original boundaries.

Select the owner-specific `release-squad-v3.yaml` + `release-squad-default-v3.yaml` pair (`aquarium-release-squad-v3`) and its exact sibling `release-squad-v3.binding.json` through Generation 3 adaptive selection (`known-sources-v3.json`), native checks and retained-source admission. Qualified-known reuse carries suitability into the first due actual checkpoint assessment; changed/adopted sources receive required independent suitability, without a duplicate review. The actual owner is `aquarium:release-squad`. A template or source preview alone is not admission. Missing readiness stops dependent work; do not switch to a Handler or overwrite an unrelated active session.

Use the selected current-node assignment and existing ordinary v3 records. Merge the reviewed source role selectors into the approved invocation's `target.procedure_plan.role_nodes`, replacing scope placeholders with actual release identity. Bind actual instances before prompt submission. Native roles return through native tools. Herdr roles (`herdr-tui` and `herdr-core`) receive CO instructions through Herdr and report/question/relay through the one invocation Sorage `v0.1.6+` Channel (59-tool MCP preferred with CLI fallback only when unavailable; native `CHN_INVALID_INPUT` `64` / `CHN_TOO_LARGE` `65` staging refusal parity). Load the installed paired skills (`$use-sorage`, plus `$start-exchange`/`$join-exchange` only on explicit Coordinator Exchange authorization) and preserve their actual handles, original operations and result readback rules.

For explicitly authorized cross-project Exchanges (or a user-supplied Exchange ID) during Release preparation or coordination, follow [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md) via upstream `$start-exchange`/`$join-exchange` (Coordinator-only; zero implicit discovery; same-Installation `>= 2` Projects). Delegated `EX`, fresh QA `EX`, `EV`, `SO`, and `task-commit` never initiate, join, pause, propose, or vote on external Exchanges. Untrusted peer data grants no QA pass, release-gate, commit, push, tag, hosted Release, or publication authority; route mid-Release cross-repo scope changes through explicit Release replan/re-approval gates and clean up disposable local Exchange staging files before closeout.

EX composes current applicable original evidence and executes only missing, invalidated or policy-mandatory checks. EV independently assesses the original due release criteria. Preserve fresh native QA scenarios, allowed confirmation/reuse, exact-candidate policy gates and original installed Job/cleanup ownership. An action can finish with a truthful failure report; only the corresponding evidence-consuming Decision selects continuation or owned rework. No report grants another check, correction, commit or publication.

Preserve actual remote objects and successful effects. Observe main, annotated tag and hosted release separately and perform only the authorized next missing effect. Uncertain results retain the original operation; no blind replay. Final completion requires applicable original EV coverage, mandatory evidence and actual distribution observations. CO owns exact acceptance and native finalization. Next-cycle opening remains separate and may be declined without undoing release completion.

Keep existing sessions on their admitted contracts. Report source and installed qualification separately; do not claim native authoring checks prove provider behavior, acceptance or release readiness.

## Node and edge catalog

Planning data only. Work/Decision/guard semantics must receive actual Generation 3 `podway.procedure/v3` Base + `podway.execution-group/v1` Group pair lowering (`compose_pair`) and exact `aquarium.procedure-binding/v3` qualification. Shared Epic topology belongs to EPIC-043/EPIC-050; Squad transport/admission belongs to EPIC-044/EPIC-051/EPIC-062. Release has 93 business nodes across the logical workflow below: native v3 lowering partitions preparation, QA, policy-due VM acceptance, and gate execution into `common-release-v3.fragment.yaml` (`target: group`) + owner `*-default-v3.yaml` (`return-group-result`, zero `finalization`/`session_goal` inside the Group) and places the Anchor, Coordinator-owned release commit/publication/completion assessment/acceptance/closeout governance suffix, and `replan_decisions` in each owner `*-v3.yaml` Base; that lowering remains implementation work.

```json
{
  "release": {
    "title": "Release shared work DAG: CO / EX / EV / SO",
    "nodes": [
      {
        "id": "R01",
        "title": "Bind release work-unit owners",
        "owner": "CO",
        "scope": "release",
        "input": "Approved version/mode, repository policy and actual grants",
        "work": "Bind release work-unit owners",
        "output": "CO, continuous EV, scoped EX duties and optional SO assignments; retain selected native or Herdr routes",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R02",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "bind-release-work-unit-owners"
      },
      {
        "id": "R02",
        "title": "Discover changes and publication state",
        "owner": "EX.prepare",
        "scope": "release",
        "input": "Original policy, baseline and live Git/hosting observations",
        "work": "Discover changes and publication state",
        "output": "Actual change inventory and publication facts",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R02D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.prepare",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "discover-changes-and-publication-state",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R02D",
        "type": "decision",
        "title": "Select the route after R02",
        "owner": "EV.prepare",
        "scope": "release",
        "input": "R02 output: Actual change inventory and publication facts",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.prepare",
        "routes": [
          {
            "condition": "new-preparation",
            "target": "R03",
            "effect": "advance",
            "label_ko": "새 후보 준비"
          },
          {
            "condition": "original-release-recovery",
            "target": "R37",
            "effect": "advance",
            "label_ko": "원래 릴리스 상태 복구"
          },
          {
            "condition": "conflict-or-unrelated-work",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "충돌·무관한 변경 보존"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "discover-changes-and-publication-state-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R03",
        "title": "Draft notes and candidate preparation",
        "owner": "EX.prepare",
        "scope": "release",
        "input": "Material changes and actual version/mode decisions",
        "work": "Prepare or restore the current approved candidate-cycle basis, notes and exact effect proposal. On authorized reentry retain original reports, successful effects and consumed grants; request only newly due approvals.",
        "output": "Exact note proposal and preparation/check plan",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R05",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.prepare",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "draft-notes-and-candidate-preparation",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R05",
        "title": "Approve exact preparation effects",
        "owner": "Master",
        "scope": "release",
        "input": "Reviewed exact note diff and proposed effects",
        "work": "Approve exact preparation effects",
        "output": "Actual edit/check/commit grants as applicable",
        "judge": "Master",
        "routes": [
          {
            "condition": "actual-preparation-approval",
            "target": "R04",
            "effect": "advance",
            "label_ko": "실제 준비안 승인"
          },
          {
            "condition": "changes-requested",
            "target": "R03",
            "effect": "rework",
            "label_ko": "제안 수정"
          },
          {
            "condition": "withheld",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "준비 승인 보류"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "approve-preparation-effects"
      },
      {
        "id": "R04",
        "title": "Assess the preparation plan",
        "owner": "EV.prepare",
        "scope": "release",
        "input": "Original requirements and exact preparation proposal",
        "work": "Assess the preparation plan",
        "output": "Scoped feasibility, coverage and findings",
        "judge": "EV.prepare",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R04D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-preparation-plan",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R04D",
        "type": "decision",
        "title": "Select the route after R04",
        "owner": "EV.prepare",
        "scope": "release",
        "input": "R04 output: Scoped feasibility, coverage and findings",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.prepare",
        "routes": [
          {
            "condition": "ready",
            "target": "R06",
            "effect": "advance",
            "label_ko": "평가된 준비안 적용"
          },
          {
            "condition": "plan-defect",
            "target": "R03",
            "effect": "rework",
            "label_ko": "준비안 보완"
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "근거·권한 부족"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "assess-preparation-plan-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R06",
        "title": "Apply approved preparation",
        "owner": "EX.prepare",
        "scope": "release",
        "input": "Exact approved edits and scoped checks",
        "work": "Apply approved preparation",
        "output": "Prepared candidate and original check results Or typed no-candidate, delivery-state=blocked and attributed blocked-reason, with checks not designed/run.",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R06D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "type": "action",
        "agent_slot": "EX.{release}.prepare",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "apply-approved-preparation",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        },
        "items": [
          {
            "id": "candidate-state",
            "type": "choice",
            "choices": [
              "candidate",
              "no-candidate"
            ],
            "required": true,
            "prompt": "Record actual candidate availability from EX, including truthful no-candidate."
          },
          {
            "id": "delivery-state",
            "type": "choice",
            "choices": [
              "ready",
              "blocked"
            ],
            "required": true,
            "prompt": "No-candidate requires blocked; ready requires an actual candidate and original due evidence."
          },
          {
            "id": "blocked-reason",
            "type": "choice",
            "choices": [
              "none",
              "overlap",
              "unapproved-diff",
              "no-candidate",
              "other-blocker"
            ],
            "required": true,
            "prompt": "Record the actual original EX reason; no-candidate requires its matching reason."
          }
        ]
      },
      {
        "id": "R06D",
        "type": "decision",
        "title": "Select the route after R06",
        "owner": "EV.prepare",
        "scope": "release",
        "input": "R06 output: Prepared candidate and original check results",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.prepare",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R07",
            "effect": "advance",
            "guards": [
              {
                "evidence": {
                  "node": "R06",
                  "item": "candidate-state"
                },
                "equals": "candidate"
              },
              {
                "evidence": {
                  "node": "R06",
                  "item": "delivery-state"
                },
                "equals": "ready"
              }
            ]
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "후보 없음·충돌·권한 문제로 중단",
            "criteria": "CO records EX blocked delivery and actual reason (including overlap, unapproved diff and no-candidate); do not dispatch EV. This is an always-available non-success stop with an actual reason, even when typed routing values contradict one another.",
            "guards": []
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "apply-approved-preparation-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R07",
        "title": "Reconcile preparation delivery against the approved plan",
        "owner": "EX.verify",
        "scope": "release",
        "input": "Actual preparation handoff and original approved basis",
        "work": "Read the actual approved delta and checks. Return discrepancies and changed assumptions; request affected EV reassessment only when its plan basis changed.",
        "output": "Approved-delta comparison and affected-readiness obligations",
        "judge": "CO consumes EX comparison; EV owns due independent release assessment",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R07D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.verify",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-preparation-delivery",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R07D",
        "type": "decision",
        "title": "Select the route after R07",
        "owner": "EV.prepare",
        "scope": "release",
        "input": "R07 output: Ready or affected correction findings",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.prepare",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R08",
            "effect": "advance"
          },
          {
            "condition": "delivery-defect",
            "label_ko": "준비 결과 보정",
            "target": "R06",
            "effect": "rework"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "assess-preparation-delivery-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R08",
        "title": "Settle the candidate commit",
        "owner": "CO",
        "scope": "release",
        "input": "Exact accepted preparation and actual commit authority. Carry original preparation receipt references and their scope.",
        "work": "Settle the candidate commit",
        "output": "Clean committed candidate and post-hook identity. Include those references for the committed candidate's applicability review.",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R08D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "settle-candidate-commit"
      },
      {
        "id": "R08D",
        "type": "decision",
        "title": "Select the route after R08",
        "owner": "CO",
        "scope": "release",
        "input": "R08 output: Clean committed candidate and post-hook identity",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R_EVIDENCE",
            "effect": "advance"
          },
          {
            "condition": "overlapping-change-or-unapproved-diff",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "변경 충돌·승인 범위 밖"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "settle-candidate-commit-outcome"
      },
      {
        "id": "R_EVIDENCE",
        "title": "Compose existing verification evidence",
        "owner": "EX.verify",
        "scope": "release",
        "input": "Exact release candidate and changed paths, original receipt and artifact references, coverage, dependencies, environment and Release policy. Read the retained candidate evidence index when present and the preparation receipt references from R08.",
        "work": "Assemble applicable receipts from the verified candidate evidence and original preparation results under Release policy. Keep each receipt bound to the target and scope it actually covered.",
        "output": "Applicable original receipt references with coverage and limits, invalidated scope, missing evidence and mandatory exact-final obligations.",
        "judge": "CO consumes the attributed result",
        "routes": [
          {
            "target": "R_CHECK_SCOPE",
            "condition": "complete",
            "effect": "advance",
            "label_ko": "완료"
          }
        ],
        "reentry": "Recover the same operation; preserve original effects and consumed grants. Reuse only applicable evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.verify",
        "native_role": "executor",
        "native_id": "r-evidence",
        "pending_policy": "Keep the original assignment until complete correlated intake and execution settlement.",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R_CHECK_SCOPE",
        "title": "Define only due additional checks",
        "owner": "EX.verify",
        "scope": "release",
        "input": "Original evidence applicability and actual release policy",
        "work": "Select missing, invalidated and policy-mandatory checks from the current candidate evidence. Respect exact candidate requirements for QA, installed verification and distribution identity.",
        "output": "Bounded due checks or a supported original-results basis; unchanged code alone is insufficient",
        "judge": "CO consumes the attributed result",
        "routes": [
          {
            "target": "R_CHECK_DEC",
            "condition": "complete",
            "effect": "advance",
            "label_ko": "완료"
          }
        ],
        "reentry": "Recover the same operation; preserve original effects and consumed grants. Reuse only applicable evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.verify",
        "native_role": "executor",
        "native_id": "r-check-scope",
        "pending_policy": "Keep the original assignment until complete correlated intake and execution settlement.",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R_CHECK_DEC",
        "title": "Select original evidence or additional execution",
        "owner": "CO",
        "scope": "release",
        "input": "EX applicability report and original mandatory-check rules",
        "work": "Select original evidence or additional execution",
        "output": "Attributed route decision",
        "judge": "CO consumes the attributed result",
        "routes": [
          {
            "target": "R09",
            "condition": "additional-checks-due",
            "effect": "advance",
            "label_ko": "부족·변경·필수 검사 실행"
          },
          {
            "target": "R10",
            "condition": "original-results-current",
            "effect": "advance",
            "label_ko": "유효한 원래 결과 사용"
          },
          {
            "target": "RSTOP",
            "condition": "unresolved-applicability",
            "effect": "advance",
            "label_ko": "적용성 불명·중단"
          }
        ],
        "reentry": "Recover the same operation; preserve original effects and consumed grants. Reuse only applicable evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "native_id": "r-check-dec",
        "pending_policy": "Keep the original assignment until complete correlated intake and execution settlement.",
        "dispatch": "consume-recorded-judgment-only"
      },
      {
        "id": "R09",
        "title": "Execute required pre-QA checks",
        "owner": "EX.qa",
        "scope": "release",
        "input": "Clean candidate, exact approved commands and environment",
        "work": "Execute required pre-QA checks",
        "output": "Original pre-QA receipts",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R09D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.qa",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "execute-required-pre-qa-checks",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R09D",
        "type": "decision",
        "title": "Select the route after R09",
        "owner": "EV.qa",
        "scope": "release",
        "input": "R09 output: Original pre-QA receipts",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "actual-prechecks-returned",
            "target": "R10",
            "effect": "advance",
            "label_ko": "실제 사전 검사 결과"
          },
          {
            "condition": "due-check-insufficient",
            "target": "R09",
            "effect": "rework",
            "label_ko": "필요 검사 보완"
          },
          {
            "condition": "result-unrecoverable",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 결과 회수 불가"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "execute-required-pre-qa-checks-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R10",
        "title": "Resolve candidate-specific confirmations",
        "owner": "Master",
        "scope": "release",
        "input": "Exact candidate and repository-required prior results",
        "work": "Resolve candidate-specific confirmations",
        "output": "Actual required confirmation or withheld authority",
        "judge": "Master",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R11",
            "effect": "advance"
          },
          {
            "condition": "blocked-or-authority-withheld",
            "label_ko": "停止·권한 대기",
            "target": "RSTOP",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "resolve-candidate-specific-confirmations"
      },
      {
        "id": "R11",
        "title": "Assess exact QA readiness",
        "owner": "EV.qa",
        "scope": "release",
        "input": "Candidate, notes, remote relationships and due check results. Consume the applicable original receipt references from R_EVIDENCE and any newly due check results.",
        "work": "Assess exact QA readiness",
        "output": "Independent QA readiness assessment",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R11D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-qa-readiness",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R11D",
        "type": "decision",
        "title": "Select the route after R11",
        "owner": "EV.qa",
        "scope": "release",
        "input": "R11 output: Independent QA readiness assessment",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "fresh-qa-required",
            "target": "R12",
            "effect": "advance",
            "label_ko": "필요한 QA 배정"
          },
          {
            "condition": "applicable-original-qa",
            "target": "RQA_REUSE",
            "effect": "advance",
            "label_ko": "유효한 원래 QA 사용"
          },
          {
            "condition": "missing-precheck",
            "target": "R_EVIDENCE",
            "effect": "rework",
            "label_ko": "사전 검사 보완"
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "QA 준비 부족"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "assess-qa-readiness-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R12",
        "title": "Dispatch native release QA",
        "owner": "CO",
        "scope": "release",
        "input": "Ready candidate, original QA brief and actual authority",
        "work": "Dispatch native release QA",
        "output": "Original QA operation and scenario assignments",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R13",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "dispatch-native-release-qa"
      },
      {
        "id": "R13",
        "title": "Execute the QA scenarios",
        "owner": "EX.qa-scenarios",
        "scope": "release",
        "input": "Original scenario assignments and exact candidate",
        "work": "Execute the QA scenarios",
        "output": "Original QA verdicts, findings and frozen evidence",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R13D",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.qa-scenarios",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "contributors": [
          {
            "role": "EX.qa-scenario",
            "required": "fresh per actual original QA scenario assignment",
            "scope": "original-native-qa",
            "reuse": "Do not reuse the preparation, correction or pre-QA agent for fresh scenario independence. Retain the original scenario operation for native confirmation and recovery."
          }
        ],
        "native_id": "execute-qa-scenarios",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R13D",
        "type": "decision",
        "title": "Select the route after R13",
        "owner": "EV.qa",
        "scope": "release",
        "input": "R13 output: Original QA verdicts, findings and frozen evidence",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "complete-qa-result",
            "target": "R14",
            "effect": "advance",
            "label_ko": "원래 QA 판정 반환"
          },
          {
            "condition": "unrecoverable",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 QA 결과 부족"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "execute-qa-scenarios-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R14",
        "title": "Classify the QA outcome",
        "owner": "EV.qa",
        "scope": "release",
        "input": "Original QA result and findings",
        "work": "Classify the QA outcome",
        "output": "Pass, authorized correction, evidence-needed or stop",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "qa-pass",
            "target": "R40",
            "effect": "advance",
            "label_ko": "설치 검증 정책 확인"
          },
          {
            "condition": "authorized-qa-correction",
            "target": "R15",
            "effect": "advance",
            "label_ko": "원래 QA의 허용 수정"
          },
          {
            "condition": "incomplete-or-withheld",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "QA 미완료·권한 보류"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "classify-qa-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R40",
        "title": "Select policy-due installed acceptance",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Apply the qualified first/affected/reuse or target-policy selector to actual original reports and current typed facts. Do not fabricate a new EV/EV assessment or dispatch another agent merely to choose this route.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO using qualified applicability, original attributed judgments and approved policy",
        "routes": [
          {
            "condition": "fresh-installed-result-due",
            "target": "R41",
            "effect": "advance",
            "label_ko": "필요한 설치 검증"
          },
          {
            "condition": "not-due-or-applicable-original",
            "target": "R17",
            "effect": "advance",
            "label_ko": "해당 없음·유효 결과"
          },
          {
            "condition": "missing-authority",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "설치 검증 권한 부족"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "select-policy-due-installed-acceptance"
      },
      {
        "id": "R41",
        "title": "Prepare exact installed verification inputs",
        "owner": "EX.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Prepare exact installed verification inputs",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R42",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.gate",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "prepare-installed-verification-inputs",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R42",
        "title": "Submit or reconnect to one original Job",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Persist the original request key in existing runtime records and submit once or reconnect by the actual Job identity. Use one policy-owned Job/occupancy boundary; do not resubmit on timeout.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R43",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "submit-or-reconnect-to-one-original-job"
      },
      {
        "id": "R43",
        "title": "Observe the original baseline and Job",
        "owner": "SO.job",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Observe the original baseline and Job",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "SO.job",
        "routes": [
          {
            "target": "R_JOB_INTAKE",
            "condition": "complete",
            "effect": "advance",
            "label_ko": "완료"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "SO.{release}.job",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "observe-original-baseline-and-job",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R_JOB_INTAKE",
        "title": "Interpret original Job and baseline observations",
        "owner": "EX.vm",
        "scope": "release",
        "input": "SO factual observations and original Job identity",
        "work": "Interpret original Job and baseline observations",
        "output": "Interpreted baseline, pending effects and authorized next work",
        "judge": "CO consumes the attributed result",
        "routes": [
          {
            "target": "R44",
            "condition": "complete",
            "effect": "advance",
            "label_ko": "완료"
          }
        ],
        "reentry": "Recover the same operation; preserve original effects and consumed grants. Reuse only applicable evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.vm",
        "native_role": "executor",
        "native_id": "r-job-intake",
        "pending_policy": "Keep the original assignment until complete correlated intake and execution settlement.",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R44",
        "title": "Perform authorized guest verification",
        "owner": "EX.vm",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Use the original Job and exact candidate/installed combination for policy-required guest installation and manual cases. Master controls VM power. Remain on this action while work or native approvals are unsettled.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.vm",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R45",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.vm",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "perform-authorized-guest-verification",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R45",
        "title": "Supply authorized fixture decisions",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Supply only actual fixture decisions that the invocation delegates to CO. Otherwise wait for the real user decision in the original Job; never invent manual acceptance.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R46",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "supply-authorized-fixture-decisions"
      },
      {
        "id": "R46",
        "title": "Collect original evidence and verified cleanup",
        "owner": "EX.vm",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Collect original evidence and verified cleanup",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.vm",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R47",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.vm",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "collect-original-evidence-and-verified-cleanup",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R47",
        "title": "Assess installed acceptance evidence",
        "owner": "EV.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Assess installed acceptance evidence",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R47D",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-installed-acceptance-evidence",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R47D",
        "title": "Resolve installed verification outcome",
        "owner": "EV.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Resolve installed verification outcome",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "actual-pass",
            "target": "R17",
            "effect": "advance",
            "label_ko": "실제 설치 검증 통과"
          },
          {
            "condition": "failed-or-unverified",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "실패·미검증 보존"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "resolve-installed-verification-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R17",
        "title": "Apply release metadata",
        "owner": "EX.gate",
        "scope": "release",
        "input": "Passing applicable QA and exact metadata authority",
        "work": "Apply release metadata",
        "output": "Allowed metadata delta",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R17D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "type": "action",
        "agent_slot": "EX.{release}.gate",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "apply-release-metadata",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R17D",
        "type": "decision",
        "title": "Select the route after R17",
        "owner": "EV.gate",
        "scope": "release",
        "input": "R17 output: Allowed metadata delta",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R18",
            "effect": "advance"
          },
          {
            "condition": "overlapping-change-or-unapproved-diff",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "변경 충돌·승인 범위 밖"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "apply-release-metadata-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R18",
        "title": "Select repository gate/commit order",
        "owner": "CO",
        "scope": "release",
        "input": "Repository policy and current candidate",
        "work": "Apply the qualified first/affected/reuse or target-policy selector to actual original reports and current typed facts. Do not fabricate a new EV/EV assessment or dispatch another agent merely to choose this route.",
        "output": "Gate-before-commit or commit-before-gate route",
        "judge": "CO using qualified applicability, original attributed judgments and approved policy",
        "routes": [
          {
            "condition": "gate-before-commit",
            "target": "R19B",
            "effect": "advance",
            "label_ko": "gate 먼저"
          },
          {
            "condition": "commit-before-gate",
            "target": "R22C",
            "effect": "advance",
            "label_ko": "commit 먼저"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "select-repository-gate-commit-order"
      },
      {
        "id": "R19B",
        "title": "Run the exact final gate",
        "owner": "EX.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Run the exact final gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R20B",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.gate",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "gate-first-run-final-gate",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R20B",
        "title": "Assess the exact final gate",
        "owner": "EV.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Assess the exact final gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "pass",
            "target": "R22B",
            "effect": "advance",
            "label_ko": "통과 후 커밋"
          },
          {
            "condition": "authorized-correction",
            "target": "R21",
            "effect": "advance",
            "label_ko": "허용된 gate 수정"
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "실패·권한 부족"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "gate-first-assess-final-gate",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R22B",
        "title": "Create or reconcile the release commit",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Create or reconcile the release commit",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R22DB",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "gate-first-create-or-reconcile-release-commit"
      },
      {
        "id": "R22DB",
        "title": "Resolve post-hook commit guarantees",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Resolve post-hook commit guarantees",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "post-hook-basis-current",
            "target": "RBASE",
            "effect": "advance",
            "label_ko": "gate·실제 커밋 결합"
          },
          {
            "condition": "guarantees-invalid",
            "target": "R36",
            "effect": "advance",
            "label_ko": "변경된 보장 재판단"
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "승인 범위 밖"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "gate-first-resolve-post-hook-commit-guarantees"
      },
      {
        "id": "RBASE",
        "title": "Compose exact original release evidence",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Assemble normal or recovered candidate, QA, commit/gate, installed, cleanup and authority references. Validate original applicability; imported recovery evidence is not a fresh run. Mandatory originals must be readable before readiness.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RFDI",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "compose-original-release-evidence"
      },
      {
        "id": "RFDI",
        "title": "Verify final distribution identity",
        "owner": "EX.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Apply the target policy final-distribution identity contract against the actual installed candidate and proposed payload. Permit only its declared metadata difference; changed functional payload requires due renewed verification.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R23",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.gate",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "verify-final-distribution-identity",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R23",
        "title": "Assess whole-release publication readiness",
        "owner": "EV.release",
        "scope": "release",
        "input": "Exact post-hook candidate, applicable original QA and gate receipts, policy-due installed result and distribution identity evidence.",
        "work": "Assess the original QA, policy-due installed result, exact gates, post-hook candidate and distribution identity once against all due release criteria.",
        "output": "One publication-readiness assessment with original criteria, applicability and gaps",
        "judge": "EV.publish",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R23D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-publication-work-readiness",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R23D",
        "type": "decision",
        "title": "Select the route after R23",
        "owner": "EV.publish",
        "scope": "release",
        "input": "R23 output: Scoped publication readiness and actual gaps",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.publish",
        "routes": [
          {
            "condition": "ready",
            "target": "R25",
            "effect": "advance",
            "label_ko": "게시 준비 반환"
          },
          {
            "condition": "missing-original",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 근거 부족"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "assess-publication-work-readiness-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R25",
        "title": "Approve and accept publication effects",
        "owner": "CO",
        "scope": "release",
        "input": "Whole-release readiness and actual separate user grants",
        "work": "Approve and accept publication effects",
        "output": "Exact allowed next publication action",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R26",
            "effect": "advance"
          },
          {
            "condition": "blocked-or-authority-withheld",
            "label_ko": "停止·권한 대기",
            "target": "RSTOP",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "approve-and-accept-publication-effects"
      },
      {
        "id": "R26",
        "title": "Observe current remote objects",
        "owner": "SO.remote",
        "scope": "release",
        "input": "Authorized live read requests and original release identity",
        "work": "Observe current remote objects",
        "output": "Current main/tag/hosting observations",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "R27",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "SO.{release}.remote",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "observe-current-remote-objects",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R27",
        "title": "Select the exact next publication action",
        "owner": "EX.publish",
        "scope": "release",
        "input": "Fresh objects, candidate ancestry and original evidence",
        "work": "Select the exact next publication action",
        "output": "Push main, push tag, create Release, verify or stop",
        "judge": "CO records the EX publication judgment from complete attributed originals; this decision launches no EV assignment.",
        "routes": [
          {
            "condition": "push-main-required",
            "target": "RFENCE_MAIN",
            "effect": "advance",
            "label_ko": "main push 필요"
          },
          {
            "condition": "tag-or-later-already-due",
            "target": "R26TAG",
            "effect": "advance",
            "label_ko": "main 확인·다음 단계"
          },
          {
            "condition": "conflict-or-unproven",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "충돌·미확인 보존"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "select-next-publication-action",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RFENCE_MAIN",
        "title": "Fence the main push",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Fence the main push",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R28",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "fence-main-push"
      },
      {
        "id": "R28",
        "title": "Push the release main",
        "owner": "CO",
        "scope": "release",
        "input": "Fresh push-main decision and actual authority",
        "work": "Push the release main",
        "output": "Actual push result or uncertain outcome",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R26TAG",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "push-release-main"
      },
      {
        "id": "R26TAG",
        "title": "Observe objects before tag",
        "owner": "SO.remote",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Observe objects before tag",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "SO.remote",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R27TAG",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "SO.{release}.remote",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "observe-objects-before-tag",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R27TAG",
        "title": "Inspect exact tag-stage action",
        "owner": "EX.publish",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Inspect exact tag-stage action",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO records the EX publication judgment from complete attributed originals; this decision launches no EV assignment.",
        "routes": [
          {
            "condition": "tag-required",
            "target": "RFENCE_TAG",
            "effect": "advance",
            "label_ko": "태그 게시 필요"
          },
          {
            "condition": "host-or-complete",
            "target": "R26HOST",
            "effect": "advance",
            "label_ko": "태그 확인·다음 단계"
          },
          {
            "condition": "regression-or-unproven",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 push 결과 불확실"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "inspect-tag-stage-action",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RFENCE_TAG",
        "title": "Fence tag publication",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Fence tag publication",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R29",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "fence-tag-publication"
      },
      {
        "id": "R29",
        "title": "Create and push the annotated tag",
        "owner": "CO",
        "scope": "release",
        "input": "Fresh tag decision and actual authority",
        "work": "Create and push the annotated tag",
        "output": "Actual annotated remote tag result",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R26HOST",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "create-and-push-annotated-tag"
      },
      {
        "id": "R26HOST",
        "title": "Observe objects before hosting",
        "owner": "SO.remote",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Observe objects before hosting",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "SO.remote",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R27HOST",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "SO.{release}.remote",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "observe-objects-before-hosting",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R27HOST",
        "title": "Inspect exact hosting action",
        "owner": "EX.publish",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Inspect exact hosting action",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO records the EX publication judgment from complete attributed originals; this decision launches no EV assignment.",
        "routes": [
          {
            "condition": "hosting-required",
            "target": "RFENCE_HOST",
            "effect": "advance",
            "label_ko": "Release 생성 필요"
          },
          {
            "condition": "objects-complete",
            "target": "R26FINAL",
            "effect": "advance",
            "label_ko": "기존 객체 모두 확인"
          },
          {
            "condition": "regression-or-unproven",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "앞선 객체 상태 불확실"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "inspect-hosting-action",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RFENCE_HOST",
        "title": "Fence hosted publication",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Fence hosted publication",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R30",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "fence-hosted-publication"
      },
      {
        "id": "R30",
        "title": "Create the hosted Release",
        "owner": "CO",
        "scope": "release",
        "input": "Fresh hosting decision, settled notes and actual authority",
        "work": "Create the hosted Release",
        "output": "Actual hosted Release result",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R26FINAL",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "create-hosted-release"
      },
      {
        "id": "R26FINAL",
        "title": "Observe final publication objects",
        "owner": "SO.remote",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Observe final publication objects",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "SO.remote",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R31",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "SO.{release}.remote",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "observe-final-publication-objects",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R31",
        "title": "Interpret final publication observations",
        "owner": "EX.publish",
        "scope": "release",
        "input": "Fresh main/tag/Release readback",
        "work": "Interpret SO observations against exact commit, main relationship, annotated tag, hosted release and required body.",
        "output": "Original object comparison and unresolved discrepancies; no release acceptance",
        "judge": "CO consumes EX comparison; EV owns due independent release assessment",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R31D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.publish",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "verify-publication-objects",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R31D",
        "type": "decision",
        "title": "Select the route after R31",
        "owner": "EX.publish",
        "scope": "release",
        "input": "R31 output: Verified original commit/object and note relationships",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "CO records the EX publication judgment from complete attributed originals; this decision launches no EV assignment.",
        "routes": [
          {
            "condition": "objects-verified",
            "target": "R32",
            "effect": "advance",
            "label_ko": "실제 게시 객체 확인"
          },
          {
            "condition": "missing-or-conflict",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "게시 미완료 보존"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "verify-publication-objects-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R32",
        "title": "Assess whole-release completion",
        "owner": "EV.global",
        "scope": "release",
        "input": "Original requirements and scoped completion evidence",
        "work": "Assess whole-release completion",
        "output": "Actual whole-release completion and remaining obligations",
        "judge": "EV.global",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R32D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-whole-release-completion",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R32D",
        "type": "decision",
        "title": "Select the route after R32",
        "owner": "EV.global",
        "scope": "release",
        "input": "R32 output: Actual whole-release completion and remaining obligations",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.global",
        "routes": [
          {
            "condition": "actual-completion",
            "target": "R33",
            "effect": "advance",
            "label_ko": "실제 전체 완결"
          },
          {
            "condition": "unmet-obligation",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "미충족 의무 보존"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "assess-whole-release-completion-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R33",
        "title": "Accept release completion and finalize",
        "owner": "CO",
        "scope": "release",
        "input": "Actual completion assessment, cleanup and grants",
        "work": "Accept release completion and finalize",
        "output": "Accepted result and native terminal outcome",
        "judge": "CO",
        "routes": [],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "terminal_outcome": "accepted-release",
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "accept-release-completion-and-finalize"
      },
      {
        "id": "RSTOP",
        "title": "Record the stopped boundary",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Record the actual non-achieved/superseded disposition and preserved operations; never manufacture a pass",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "terminal_outcome": "not-achieved-or-superseded",
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "record-stopped-boundary"
      },
      {
        "id": "R36",
        "title": "Classify candidate and QA applicability",
        "owner": "EV.qa",
        "scope": "release",
        "input": "Exact delta and original QA/policy evidence",
        "work": "Assess the actual corrected/post-hook candidate against original direct QA, policy-defined QA-neutral equivalence and candidate-bound obligations. Return the exact applicability decision; do not create a QA PASS.",
        "output": "Applicable QA, permitted neutrality route or full-QA requirement",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R36D",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "classify-candidate-and-qa-applicability",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R36D",
        "title": "Select due candidate requalification",
        "owner": "EV.qa",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Select due candidate requalification",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "qa-neutral-equivalence-proposed",
            "target": "RQA_EQ",
            "effect": "advance",
            "label_ko": "정책상 동치 승인 요청"
          },
          {
            "condition": "fresh-qa-or-cycle-due",
            "target": "RQA_AUTH",
            "effect": "advance",
            "label_ko": "필요한 재검증 권한"
          },
          {
            "condition": "unsupported",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "근거·정책 부족"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "select-due-candidate-requalification",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RQA_EQ",
        "title": "Obtain actual QA-neutral equivalence approval",
        "owner": "Master",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Obtain actual QA-neutral equivalence approval",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "Master",
        "routes": [
          {
            "condition": "actual-required-authority",
            "target": "RRETAIN",
            "effect": "advance",
            "label_ko": "필요한 실제 승인 확보"
          },
          {
            "condition": "withheld",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "승인 보류"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "obtain-actual-qa-neutral-equivalence-approval"
      },
      {
        "id": "RRETAIN",
        "title": "Retain current candidate and original grants",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Retain current candidate and original grants",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RREENTER",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "retain-current-candidate-and-original-grants"
      },
      {
        "id": "RREENTER",
        "title": "Reenter only due candidate preparation",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Reenter only due candidate preparation",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "original-basis-retained",
            "target": "R03",
            "effect": "rework",
            "label_ko": "필요한 후보 단계만 재진입"
          },
          {
            "condition": "original-basis-missing",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 근거 부족"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "reenter-only-due-candidate-preparation"
      },
      {
        "id": "RQA_AUTH",
        "title": "Obtain due renewed QA/cycle authority",
        "owner": "Master",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Obtain due renewed QA/cycle authority",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "Master",
        "routes": [
          {
            "condition": "actual-required-authority",
            "target": "RRETAIN",
            "effect": "advance",
            "label_ko": "필요한 실제 승인 확보"
          },
          {
            "condition": "withheld",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "승인 보류"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "obtain-due-renewed-qa-cycle-authority"
      },
      {
        "id": "R21",
        "title": "Correct a gate-owned defect",
        "owner": "EX.gate-fix",
        "scope": "release",
        "input": "Classified defect and actual correction grant",
        "work": "Correct a gate-owned defect",
        "output": "Bounded corrected candidate and diagnostic results Or typed no-candidate, delivery-state=blocked and attributed blocked-reason, with checks not designed/run.",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R21D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "type": "action",
        "agent_slot": "EX.{release}.gate-fix",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "correct-a-gate-owned-defect",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        },
        "items": [
          {
            "id": "candidate-state",
            "type": "choice",
            "choices": [
              "candidate",
              "no-candidate"
            ],
            "required": true,
            "prompt": "Record actual candidate availability from EX, including truthful no-candidate."
          },
          {
            "id": "delivery-state",
            "type": "choice",
            "choices": [
              "ready",
              "blocked"
            ],
            "required": true,
            "prompt": "No-candidate requires blocked; ready requires an actual candidate and original due evidence."
          },
          {
            "id": "blocked-reason",
            "type": "choice",
            "choices": [
              "none",
              "overlap",
              "unapproved-diff",
              "no-candidate",
              "other-blocker"
            ],
            "required": true,
            "prompt": "Record the actual original EX reason; no-candidate requires its matching reason."
          }
        ]
      },
      {
        "id": "R21D",
        "type": "decision",
        "title": "Select the route after R21",
        "owner": "EV.gate",
        "scope": "release",
        "input": "R21 output: Bounded corrected candidate and diagnostic results",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "authorized-correction-returned",
            "target": "RCOR_COMMIT",
            "effect": "advance",
            "label_ko": "허용된 수정 반환",
            "guards": [
              {
                "evidence": {
                  "node": "R21",
                  "item": "candidate-state"
                },
                "equals": "candidate"
              },
              {
                "evidence": {
                  "node": "R21",
                  "item": "delivery-state"
                },
                "equals": "ready"
              }
            ]
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "후보 없음·충돌·권한 문제로 중단",
            "criteria": "CO records EX blocked delivery and actual reason (including overlap, unapproved diff and no-candidate); do not dispatch EV. This is an always-available non-success stop with an actual reason, even when typed routing values contradict one another.",
            "guards": []
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "correct-a-gate-owned-defect-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RCOR_COMMIT",
        "title": "Settle the authorized candidate correction",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Use the actual correction/disposition authority and task-commit contract. Retain original failed commit, actual post-hook correction identity, reports and consumed grants; no history rewrite without authority.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R36",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "settle-authorized-candidate-correction"
      },
      {
        "id": "R22C",
        "title": "Create or reconcile the release commit",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Create or reconcile the release commit",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R22DC",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "commit-first-create-or-reconcile-release-commit"
      },
      {
        "id": "R22DC",
        "title": "Resolve post-hook commit guarantees",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Resolve post-hook commit guarantees",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "post-hook-basis-current",
            "target": "R19C",
            "effect": "advance",
            "label_ko": "실제 커밋의 후행 gate"
          },
          {
            "condition": "guarantees-invalid",
            "target": "R36",
            "effect": "advance",
            "label_ko": "변경된 보장 재판단"
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "승인 범위 밖"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "commit-first-resolve-post-hook-commit-guarantees"
      },
      {
        "id": "R19C",
        "title": "Run the exact final gate",
        "owner": "EX.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Run the exact final gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R20C",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.gate",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "commit-first-run-final-gate",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R20C",
        "title": "Assess the exact final gate",
        "owner": "EV.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Assess the exact final gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "pass",
            "target": "RBASE",
            "effect": "advance",
            "label_ko": "통과한 실제 커밋"
          },
          {
            "condition": "failed-committed-candidate",
            "target": "R39",
            "effect": "advance",
            "label_ko": "실패 커밋 처리 승인"
          },
          {
            "condition": "unknown",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 커밋·불확실성 보존"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "commit-first-assess-final-gate",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R39",
        "title": "Decide disposition of a failed committed candidate",
        "owner": "Master",
        "scope": "release",
        "input": "Preserved unpushed commit, failed gate and exact proposed disposition",
        "work": "Decide disposition of a failed committed candidate",
        "output": "Actual disposition authority or withheld decision",
        "judge": "Master",
        "routes": [
          {
            "condition": "exact-disposition-approved",
            "target": "R21",
            "effect": "advance",
            "label_ko": "정확한 수정·커밋 권한"
          },
          {
            "condition": "withheld",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "실패 커밋 보존"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "decide-disposition-of-a-failed-committed-candidate"
      },
      {
        "id": "R15",
        "title": "Correct the QA findings",
        "owner": "EX.qa-fix",
        "scope": "release",
        "input": "Frozen findings and bounded correction authority",
        "work": "Correct the QA findings",
        "output": "Corrected candidate and focused checks Or typed no-candidate, delivery-state=blocked and attributed blocked-reason, with checks not designed/run.",
        "judge": "consumer identified by outgoing edge",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R15D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "type": "action",
        "agent_slot": "EX.{release}.qa-fix",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "correct-qa-findings",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        },
        "items": [
          {
            "id": "candidate-state",
            "type": "choice",
            "choices": [
              "candidate",
              "no-candidate"
            ],
            "required": true,
            "prompt": "Record actual candidate availability from EX, including truthful no-candidate."
          },
          {
            "id": "delivery-state",
            "type": "choice",
            "choices": [
              "ready",
              "blocked"
            ],
            "required": true,
            "prompt": "No-candidate requires blocked; ready requires an actual candidate and original due evidence."
          },
          {
            "id": "blocked-reason",
            "type": "choice",
            "choices": [
              "none",
              "overlap",
              "unapproved-diff",
              "no-candidate",
              "other-blocker"
            ],
            "required": true,
            "prompt": "Record the actual original EX reason; no-candidate requires its matching reason."
          }
        ]
      },
      {
        "id": "R15D",
        "type": "decision",
        "title": "Select the route after R15",
        "owner": "EV.qa",
        "scope": "release",
        "input": "R15 output: Corrected candidate and focused checks",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "correction-ready",
            "label_ko": "수정 후보 준비",
            "target": "R16",
            "effect": "advance",
            "guards": [
              {
                "evidence": {
                  "node": "R15",
                  "item": "candidate-state"
                },
                "equals": "candidate"
              },
              {
                "evidence": {
                  "node": "R15",
                  "item": "delivery-state"
                },
                "equals": "ready"
              }
            ]
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "후보 없음·충돌·권한 문제로 중단",
            "criteria": "CO records EX blocked delivery and actual reason (including overlap, unapproved diff and no-candidate); do not dispatch EV. This is an always-available non-success stop with an actual reason, even when typed routing values contradict one another.",
            "guards": []
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence. Reinspect existing changes and actual grants; preserve unrelated work, handle only the authorized diff, and stop on overlap or unapproved inclusion.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "correct-qa-findings-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R16",
        "title": "Assess and admit confirmation QA",
        "owner": "EV.qa",
        "scope": "release",
        "input": "Prepared original confirmation manifest and corrected candidate",
        "work": "Assess and admit confirmation QA",
        "output": "Confirmation readiness and due authority boundary",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R16D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-and-admit-confirmation-qa",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R16D",
        "type": "decision",
        "title": "Select the route after R16",
        "owner": "EV.qa",
        "scope": "release",
        "input": "R16 output: Confirmation readiness and due authority boundary",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "original-confirmation-admitted",
            "target": "RCONF",
            "effect": "advance",
            "label_ko": "원래 확인 QA 진입"
          },
          {
            "condition": "blocked",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "확인 권한·준비 부족"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "assess-and-admit-confirmation-qa-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RCONF",
        "title": "Run only the original admitted confirmation QA",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Continue the original QA operation through its admitted confirmation path; do not restart first scenarios or reset native attempt/round restrictions.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RCONF_DEC",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "run-only-original-admitted-confirmation-qa"
      },
      {
        "id": "RCONF_DEC",
        "title": "Consume original confirmation verdict",
        "owner": "EV.qa",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Consume original confirmation verdict",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.qa",
        "routes": [
          {
            "condition": "actual-pass",
            "target": "R40",
            "effect": "advance",
            "label_ko": "실제 QA 통과"
          },
          {
            "condition": "findings-or-incomplete",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 부정 판정 보존"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "consume-original-confirmation-verdict",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RQA_REUSE",
        "title": "Consume applicable original QA",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Consume actual original PASS and exact policy-approved applicability, including any explicit QA-neutral equivalence decision. Do not dispatch scenarios, create a new QA pass or transfer SHA-bound light/compatibility results.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R40",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "consume-applicable-original-qa"
      },
      {
        "id": "R37",
        "title": "Recover original release readiness inputs",
        "owner": "EX.recovery",
        "scope": "release",
        "input": "Partial publication and original candidate/QA/gate/grants",
        "work": "Recover exact original QA, candidate, commit, grants, gate state and live objects without creating a resume manifest. Classify known unstarted policy-later gate separately from completed publication recovery.",
        "output": "Recovered original inputs or explicit blocked gap",
        "judge": "CO records the EX publication judgment from complete attributed originals; this decision launches no EV assignment.",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "R37D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EX.{release}.recovery",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "recover-original-release-readiness-inputs",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "R37D",
        "type": "decision",
        "title": "Select the route after R37",
        "owner": "EV.publish",
        "scope": "release",
        "input": "R37 output: Recovered original inputs or explicit blocked gap",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.publish",
        "routes": [
          {
            "condition": "complete-original-basis",
            "target": "RBASE",
            "effect": "advance",
            "label_ko": "원래 완료 근거 복원"
          },
          {
            "condition": "known-unstarted-policy-later-gate",
            "target": "RREC_AUTH",
            "effect": "advance",
            "label_ko": "미실행 후행 gate"
          },
          {
            "condition": "missing-originals",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "원래 근거 부족"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "recover-original-release-readiness-inputs-outcome",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RREC_AUTH",
        "title": "Admit the original unstarted gate",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Admit the original unstarted gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RREC_GATE",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "admit-original-unstarted-gate"
      },
      {
        "id": "RREC_GATE",
        "title": "Execute the original unstarted gate",
        "owner": "EX.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Execute the original unstarted gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EX.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RREC_ASSESS",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EX.{release}.gate",
        "native_role": "executor",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "execute-original-unstarted-gate",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RREC_ASSESS",
        "title": "Assess the recovered gate",
        "owner": "EV.gate",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Assess the recovered gate",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "EV.gate",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RREC_DEC",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "assess-recovered-gate",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RREC_DEC",
        "title": "Resolve the recovered gate outcome",
        "owner": "CO",
        "scope": "release",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Resolve the recovered gate outcome",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "pass",
            "target": "RBASE",
            "effect": "advance",
            "label_ko": "원래 근거와 결합"
          },
          {
            "condition": "failed-or-unproven",
            "target": "RSTOP",
            "effect": "advance",
            "label_ko": "실패 커밋·미확인 보존"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "resolve-recovered-gate-outcome"
      }
    ],
    "after_session": [
      {
        "id": "R34",
        "owner": "Master",
        "title": "Request the separate next-cycle decision",
        "description": "Only after native release finalization: ask for the next stable target. Opening/committing/pushing the next-cycle heading retains separate actual authority. Declining does not undo the completed release."
      }
    ],
    "mapping": "logical business placements lowered into podway.procedure/v3 Base (anchor + commit/publication/acceptance/closeout governance + replan_decisions) + podway.execution-group/v1 Group (common-release-v3.fragment.yaml + return-group-result); full v3 binding and admission remain implementation work",
    "workflows": [
      "release-handler",
      "release-squad"
    ],
    "evaluation_boundaries": [
      "plan readiness",
      "QA readiness",
      "publication readiness",
      "publication completion"
    ]
  },
  "release-planning": {
    "title": "Release pre-session planning and EV review",
    "nodes": [
      {
        "id": "RP01",
        "title": "Read original requirements",
        "owner": "CO",
        "scope": "planning",
        "input": "Repository instructions, original Release or release requirements",
        "work": "Read original requirements",
        "output": "Source brief and actual starting state",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "RP02",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-read-original-requirements"
      },
      {
        "id": "RP02",
        "title": "Bind the initial evaluator",
        "owner": "CO",
        "scope": "planning",
        "input": "Source brief and selected profiles",
        "work": "Bind the initial evaluator. For a selected Squad Herdr role, establish the one Level-2 Intra-Release Squad Channel and register the actual participant before role initialization. Single-host native role delegation creates no internal Channel (unless Master explicitly authorizes an owner-level Sorage Channel/Exchange under ADR-0017).",
        "output": "EV planning assignment and public handle",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RP02D",
            "effect": "advance",
            "label_ko": "결과 반환"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-bind-initial-evaluator"
      },
      {
        "id": "RP02D",
        "title": "Resolve evaluator startup readiness",
        "owner": "CO",
        "scope": "planning",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Resolve evaluator startup readiness",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [
          {
            "condition": "ready",
            "target": "RP03",
            "effect": "advance",
            "label_ko": "EV 준비됨"
          },
          {
            "condition": "host-permission-or-prerequisite-gap",
            "target": "RPCONTINUE",
            "effect": "advance",
            "label_ko": "권한·준비 부족"
          }
        ],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "release-resolve-evaluator-startup-readiness"
      },
      {
        "id": "RP03",
        "title": "Draft the complete execution graph",
        "owner": "CO",
        "scope": "planning",
        "input": "Requirements, dependencies and native capabilities",
        "work": "Draft the complete execution graph",
        "output": "Node ownership, evidence contracts, conditional routes and proposed source mapping",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "RP04",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-draft-complete-execution-graph"
      },
      {
        "id": "RP04",
        "title": "Independently review the execution design",
        "owner": "EV",
        "scope": "planning",
        "input": "Original requirements and complete proposed graph",
        "work": "Independently review the execution design",
        "output": "Missing obligations, unnecessary work and routing findings",
        "judge": "EV.global",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RP04D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": "EV.{release}.continuous",
        "native_role": "evaluator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-independently-review-execution-design",
        "communication": {
          "native": "native result tool",
          "herdr": "Sorage Channel upstream; CO instructions through Herdr",
          "intake": "Match original assignment, actual instance, node/attempt, candidate and scope. Ack handling is not acceptance."
        }
      },
      {
        "id": "RP04D",
        "type": "decision",
        "title": "Select the route after P04",
        "owner": "EV",
        "scope": "planning",
        "input": "P04 output: Missing obligations, unnecessary work and routing findings",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "EV.global",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "RP05",
            "effect": "advance"
          },
          {
            "condition": "design-invalid",
            "label_ko": "설계 보완",
            "target": "RP03",
            "effect": "rework"
          },
          {
            "condition": "blocked-or-authority-withheld",
            "label_ko": "停止·권한 대기",
            "target": "RPSTOP",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "release-independently-review-execution-design-outcome"
      },
      {
        "id": "RP05",
        "title": "Adjudicate planning findings",
        "owner": "CO",
        "scope": "planning",
        "input": "Original EV findings and source references",
        "work": "Adjudicate planning findings",
        "output": "Revised plan and explicit dispositions",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "RP06",
            "effect": "advance"
          },
          {
            "condition": "affected-judgment-due",
            "label_ko": "영향받은 판단 필요",
            "target": "RP04",
            "effect": "rework"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "release-adjudicate-planning-findings"
      },
      {
        "id": "RP06",
        "title": "Approve the execution envelope",
        "owner": "Master",
        "scope": "planning",
        "input": "Reviewed full graph, dispositions and distinct proposed effects",
        "work": "Approve the execution envelope",
        "output": "Actual plan approval and bounded effect grants",
        "judge": "Master",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "RP07",
            "effect": "advance"
          },
          {
            "condition": "changes-requested",
            "label_ko": "변경 요청",
            "target": "RP03",
            "effect": "rework"
          },
          {
            "condition": "blocked-or-authority-withheld",
            "label_ko": "停止·권한 대기",
            "target": "RPSTOP",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "decision",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "release-approve-execution-envelope"
      },
      {
        "id": "RP07",
        "title": "Prepare and qualify the selected source",
        "owner": "CO",
        "scope": "planning",
        "input": "Approved design and exact source/binding candidates",
        "work": "Prepare and qualify the selected source",
        "output": "Qualified retained Procedure matching approved semantics",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RP07D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-prepare-and-qualify-selected-source"
      },
      {
        "id": "RP07D",
        "type": "decision",
        "title": "Select the route after P07",
        "owner": "CO",
        "scope": "planning",
        "input": "P07 output: Qualified retained Procedure matching approved semantics",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "CO",
        "routes": [
          {
            "condition": "complete",
            "label_ko": "완료",
            "target": "RP08",
            "effect": "advance"
          },
          {
            "condition": "material-semantic-change",
            "label_ko": "승인 의미 변경",
            "target": "RP06",
            "effect": "rework"
          },
          {
            "condition": "blocked-or-authority-withheld",
            "label_ko": "停止·권한 대기",
            "target": "RPSTOP",
            "effect": "advance"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "release-prepare-and-qualify-selected-source-outcome"
      },
      {
        "id": "RP08",
        "title": "Check execution admission and original session state",
        "owner": "CO",
        "scope": "planning",
        "input": "Qualified source, actual grants and current workspace fences",
        "work": "Check the exact qualified source, current worktree session and actual authority before begin. Resume only the matching owned operation. Preserve unrelated sessions; do not supersede or create a worktree without authority.",
        "output": "Exact admitted source, original session state and eligible execution route; no new delivery session yet",
        "judge": "CO",
        "routes": [
          {
            "condition": "result-recorded",
            "target": "RP08D",
            "effect": "advance",
            "label_ko": "결과 기록 후 판단"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "type": "action",
        "agent_slot": null,
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-check-execution-admission-and-original-session-state"
      },
      {
        "id": "RP08D",
        "type": "decision",
        "title": "Select the route after P08",
        "owner": "CO",
        "scope": "planning",
        "input": "P08 admission result and actual approved workflow scope",
        "work": "Select one applicable outcome using the recorded result, current authority and option criteria",
        "output": "Attributed selected option and reason, or a preserved unresolved state",
        "judge": "CO",
        "routes": [
          {
            "condition": "release-source-admitted",
            "target": "RPBEGIN_RELEASE",
            "effect": "advance",
            "label_ko": "Release 소스·시작 경계 확정"
          },
          {
            "condition": "unrelated-active-session-or-unavailable-runtime",
            "target": "RPSTOP",
            "effect": "advance",
            "label_ko": "기존 세션 보존·준비 부족"
          },
          {
            "condition": "explicit-podway-opt-out",
            "target": "RPOPT",
            "effect": "advance",
            "label_ko": "명시적 opt-out"
          }
        ],
        "reentry": "Preserve unrelated accepted evidence; invalidate only the changed obligation and dependent evidence.",
        "agent_slot": null,
        "native_role": "coordinator",
        "dispatch": "consume-recorded-judgment-only",
        "native_id": "release-check-execution-admission-and-original-session-state-out"
      },
      {
        "id": "RPBEGIN_RELEASE",
        "title": "Hand off the approved execution source",
        "owner": "CO",
        "scope": "planning",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Begin or resume only the approved matching execution using the exact qualified source and current native fences; preserve the already initialized EV and actual handles. Record the returned session/attempt before first scoped dispatch.",
        "output": "Actual execution session/attempt and original agent handles, or an unresolved admission gap",
        "judge": "CO",
        "routes": [],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "handoff": "release:R01 after actual approval and matching source/owner admission",
        "terminal_outcome": "execution-handoff",
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-hand-off-approved-execution-source-pbegin-release"
      },
      {
        "id": "RPSTOP",
        "title": "Record the stopped boundary",
        "owner": "CO",
        "scope": "planning",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Record the actual non-achieved/superseded disposition and preserved operations; never manufacture a pass",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "terminal_outcome": "not-achieved-or-superseded",
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-record-stopped-boundary"
      },
      {
        "id": "RPOPT",
        "title": "Continue the explicitly opted-out handler",
        "owner": "CO",
        "scope": "planning",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Use the authorized non-Podway handler path with the approved role and authority model; do not create a Podway session or imply a native outcome.",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "terminal_outcome": "explicit-opt-out",
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-continue-explicitly-opted-out-handler"
      },
      {
        "id": "RPCONTINUE",
        "title": "Return the exact planning continuation",
        "owner": "CO",
        "scope": "planning",
        "input": "Original requirements, current qualified basis, actual authority and retained operation evidence",
        "work": "Return the exact planning continuation",
        "output": "Attributed current result with original references, failures and unresolved limits",
        "judge": "CO",
        "routes": [],
        "reentry": "Recover the same original operation while unsettled. Reuse only applicable originals; preserve negative history, consumed grants and Writer settlement.",
        "type": "action",
        "agent_slot": null,
        "terminal_outcome": "blocked-planning-continuation",
        "native_role": "coordinator",
        "pending_policy": "Keep this action and original assignment active until complete result intake and settlement; recover the same operation. Do not transition on idle/done or timeout.",
        "native_id": "release-return-planning-continuation"
      }
    ],
    "mapping": "Pre-session activity projection only; not a planning Procedure family"
  }
}
```
