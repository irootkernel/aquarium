# Aquarium Ecosystem Tool Profiles and Touchpoints

Use this reference alongside [audit_tool_adoption.py](../scripts/audit_tool_adoption.py), [adoption-lifecycle.md](adoption-lifecycle.md), and [tool-catalog.md](../../../references/tool-catalog.md) when planning, executing, or auditing an adoption for one of Aquarium's 9 closed `irootkernel/*` ecosystem tools.

External upstream tools (`ouroboros`, `herdr`, `stack-diagram`, `humanizer`, `im-not-ai`, `lora`, `deslop`, `mise`) are outside `$aquarium:tool-adoption`'s closed catalog and fail closed with exit `2` in the auditor.

**Pre-`v0.1.25` closed 9-tool retention:** `audit_tool_adoption.py` keeps its closed 9-tool catalog unchanged pre-`v0.1.25` (zero throwaway scrapers in retiring `inspect_tools.py`). Pre-tagged greenfield `v0.1.0` conduits (`tide`, `tether`, `airlock`) enroll directly in Wave 4B `tool-catalog.json` (any pre-Wave-4B addition altering `CANONICAL_TRUSTED_SKILLS` classifies as Tier 2 and routes via Track B or a dedicated Epic, never Track A), while `irootkernel/gul` remains a downstream Cockpit consumer / catalog entry rather than an `inspect_tools.py` scraper target.

## Closed 9-Tool Summary Matrix

| Tool | Official Repository | Production Baseline | Optional MCP | Compat Target | Dedicated VM Suite |
| --- | --- | --- | --- | --- | --- |
| `podway` | `irootkernel/podway` | Required | No | `make test-podway-compat` (`PODWAY_BIN`) | `podway-upgrade` (+ `release-acceptance`) |
| `mulgae` | `irootkernel/mulgae` | Required | Yes (global/local) | — | `mulgae-adoption` |
| `gaori` | `irootkernel/gaori` | Required | Yes (global/local) | `make test-gaori-compat` (`GAORI_BIN`) | — (breaking adoption Dossier must plan installed VM verification) |
| `sorage` | `irootkernel/sorage` | Optional | Yes (global/local, 59 tools) | — | `sorage-adoption` (+ `squad-channel`) |
| `sanho` | `irootkernel/sanho` | Optional | No | `make test-sanho-compat` (`SANHO_BIN`) | — (breaking adoption Dossier must plan installed VM verification) |
| `dolgorae` | `irootkernel/dolgorae` | Optional | No (upstream optional, not auto-registered) | — | — (breaking adoption Dossier must plan installed VM verification) |
| `haepari` | `irootkernel/haepari` | Optional | No | — | Haepari host/VM probes (`baseline`, `guard-failure-probe`, `immutability-probe`, `vm-blocked-probe`, etc.) |
| `haeryong` | `irootkernel/haeryong` | Optional | No (upstream v0.1.1 internal Wiki Manager `haeryong manager-mcp` is opt-in and not auto-registered) | — | `haeryong-adoption` |
| `herdr-zcode` | `irootkernel/herdr-zcode` | Optional | No | — | `mulgae-adoption` / `herdr-runtimes` |

## Shared Base Touchpoints (All 9 Tools)

`audit_tool_adoption.py` merges these four shared base groups into every tool's `touchpoint_coverage` and `stale_reference_scan` lists (`vm_suites` is purely tool-specific):

- **`inspectors` (`BASE_INSPECTORS`):**
  - `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`
  - `plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py`
  - `plugins/aquarium/skills/version/scripts/inspect_versions.py`
- **`contracts_and_skills` (`BASE_CONTRACTS_AND_SKILLS`):**
  - `plugins/aquarium/references/tool-catalog.md`
  - `plugins/aquarium/references/sorage-collaboration.md`
  - `plugins/aquarium/skills/dev-setup/SKILL.md`
  - `plugins/aquarium/skills/dev-setup/references/component-configuration.md`
  - `plugins/aquarium/skills/dev-setup/references/agents-guidance.md`
  - `plugins/aquarium/skills/dev-setup-global/SKILL.md`
  - `plugins/aquarium/skills/dev-setup-global/references/host-companions.md`
  - `plugins/aquarium/skills/version/SKILL.md`
  - `plugins/aquarium/hosts/claude/adapter.md`
- **`canonical_and_public_docs` (`BASE_CANONICAL_AND_PUBLIC_DOCS`):**
  - `docs/specs/tool-integrations.md`
  - `docs/specs/local-interfaces.md`
  - `plugins/aquarium/references/production-status.md`
  - `AGENTS.md`, `README.md`, `README.ko.md`, `PRIVACY.md`, `TERMS.md`, `TESTING.md`, `CHANGELOG.md` (`CHANGELOG.md` is excluded from `stale_reference_scan` to preserve historical notes)
- **`tests_and_compat` (`BASE_TESTS_AND_COMPAT`):**
  - `tests/test_inspect_tools.py`
  - `tests/test_inspect_global_tools.py`
  - `tests/unit/test_version_inspection_unit.py`
  - `tests/unit/test_host_profiles_and_companions_unit.py`

## Per-Tool Profiles and Auditor-Mapped Touchpoints

### `podway` (`irootkernel/podway`)

- **Role & paired skills:** Required production baseline, no MCP; paired skills `use-podway` and `create-podway-procedure` (AST symbols: `PODWAY_MINIMUM_VERSION`, `PODWAY_SKILL_FILES`, `PODWAY_SKILL_COMMIT`).
- **Compat & VM gates:** Disposable `/tmp` `PODWAY_BIN=<extracted> make test-podway-compat`; dedicated VM suite `podway-upgrade` (+ `release-acceptance` for release/managed-Procedure transitions).
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/tools/aquarium-status/status_contract.py`, `plugins/aquarium/shared/adaptive_native_runtime.py`, `plugins/aquarium/shared/adaptive_admission.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/{podway-integration,adaptive-procedures,adaptive-execution,haepari-integration,agent-orchestration}.md`, `plugins/aquarium/skills/task-handler/{SKILL.md,references/contract-and-resume.md}`.
  - `canonical_and_public_docs`: `docs/architecture/workflow-runtime.md`, `docs/specs/{workflow-contracts,capabilities}.md`, `docs/ops/{release-policy,haepari-vm-verification}.md`, `docs/implementation-tips/changing-procedures.md`.
  - `tests_and_compat`: `tests/verify_podway_compatibility.py`, `tests/podway_runtime_qualification.py`, `tests/unit/test_{verify_podway_compatibility,podway_upgrade,podway_release_bundle,adaptive_native_runtime_v3,adaptive_admission_v3,adaptive_bundles,adaptive_execution,adaptive_preparation_v3,adaptive_recovery_matrix,adaptive_supersede_v3,vm_host_bundle,vm_host_wrapper,vm_recipes,vm_acceptance,vm_adaptive_cases,vm_guest_simulation}_unit.py`, `tests/unit/fixtures/podway_gen2_forward_contract.json`, `tests/unit/fixtures/vm_simulation/fake_podway.py`.
  - `vm_suites`: `tests/vm/{host_suites.json,README.md,release-acceptance.md,host_bundle.py,host_wrapper.py,run_acceptance.py,adaptive_cases.py}`, `tests/vm/recipes/{manual_cases,guest_main,podway_upgrade,release_orchestration}.py`, `tests/vm/recipes/scenarios/{podway-upgrade,release-acceptance,release-orchestration,squad-channel,herdr-runtimes}.md`.
- **Non-breaking note:** Shipped Procedure `v3` assets (`plugins/aquarium/assets/podway/procedures/`, `plugins/aquarium/assets/adaptive/reusable/`, `known-sources-v3.json`) stay frozen unless a Podway breaking/Tier 3 upgrade explicitly authorizes Procedure changes and VM verification. Never edit `.podway/procedures/` during adoption work; `.podway/procedures/` tracks the installed release and changes **only** through an authorized `$aquarium:dev-setup` managed update after host install.

### `mulgae` (`irootkernel/mulgae`)

- **Role & paired skill:** Required production baseline, optional global/local MCP (`timeoutSeconds: 7501` + `HAEPARI_HOME` propagation); paired skill `use-mulgae` (AST symbols: `MULGAE_MINIMUM_VERSION`, `MULGAE_NATIVE_CONTRACT`, `MULGAE_SKILL_FILES`).
- **Compat & VM gates:** No standalone `make test-*-compat`; dedicated VM suite `mulgae-adoption`.
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/skills/mulgae-review/scripts/prepare_requirements.py`, `plugins/aquarium/tools/aquarium-status/status_contract.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/{mulgae-review-contract,review-routing-contract}.md`, `plugins/aquarium/skills/mulgae-review/SKILL.md`, and Procedure review assets (`plugins/aquarium/assets/podway/procedures/aquarium-{goal,task,validation}-default-v3.yaml`, `plugins/aquarium/assets/adaptive/reusable/{common-epic-goal-v3.fragment,common-epic-validation-v3.fragment,epic-handler-goal-default-v3,epic-handler-validation-default-v3,epic-squad-goal-default-v3,epic-squad-validation-default-v3}.yaml`, `plugins/aquarium/assets/adaptive/reusable/technical-review-v3.fragment.json` — keep untouched on non-breaking adoptions).
  - `canonical_and_public_docs`: `docs/specs/{review-routing,workflow-contracts}.md`.
  - `tests_and_compat`: `tests/unit/test_{mulgae_adoption,mulgae_requirements,vm_host_bundle,vm_host_wrapper,vm_recipes}_unit.py`.
  - `vm_suites`: `tests/vm/{host_suites.json,README.md,host_bundle.py,host_wrapper.py}`, `tests/vm/recipes/{mulgae_adoption,mulgae_payload}.py`, `tests/vm/recipes/scenarios/mulgae-adoption.md`.

### `gaori` (`irootkernel/gaori`)

- **Role & paired skills:** Required production baseline, optional global/local MCP (`timeoutSeconds: 1800` or `-1`); paired skills `use-gaori` (`8` files including `references/read-json.md`), `use-gaori-status` (`1` file) (`audit_tool_adoption.py` AST symbols: `GAORI_READ_SCHEMAS`, `GAORI_FLAT_SCHEMAS`, `GAORI_ERROR_SCHEMA`, `GAORI_SKILL_FILES`; floor constant `GAORI_MINIMUM_VERSION` lives in `inspect_tools.py`).
- **Compat & VM gates:** Disposable `/tmp` `GAORI_BIN=<extracted> make test-gaori-compat`. No dedicated VM suite (`—`): **any breaking `gaori` adoption Dossier MUST define a concrete installed UTM macOS VM verification plan** under `docs/ops/release-policy.md` before delivery approval.
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/skills/test-setup/scripts/inspect_testing.py`, `plugins/aquarium/tools/aquarium-status/status_contract.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/gaori-integration.md`, `plugins/aquarium/skills/test-setup/{SKILL.md,references/{contract,profiles,optimization-and-seams}.md}`.
  - `canonical_and_public_docs`: `docs/architecture/verification.md`, `docs/specs/safety-and-evidence.md`.
  - `tests_and_compat`: `tests/verify_gaori_compatibility.py`, `tests/unit/test_verify_gaori_compatibility_unit.py`, `tests/test_inspect_testing.py`, `tests/unit/test_inspect_testing_unit.py`.
  - `vm_suites`: none mapped (`()`).

### `sorage` (`irootkernel/sorage`)

- **Role & paired skills:** Optional global/repo tool, optional global/local MCP (59 tools, mandatory lazy-load in AGY); release-pinned paired skills `use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, and `report-channel` (`audit_tool_adoption.py` AST symbols: `SORAGE_DOCTOR_CATALOG`, `SORAGE_SKILL_FILES`; additional skill constants `SORAGE_START_EXCHANGE_SKILL_FILES`, `SORAGE_JOIN_EXCHANGE_SKILL_FILES`, `SORAGE_SUPERVISE_CHANNEL_SKILL_FILES`, and `SORAGE_REPORT_CHANNEL_SKILL_FILES` are defined in `inspect_tools.py` and consumed by `inspect_global_tools.py`).
- **Compat & VM gates:** No standalone `make test-*-compat`; dedicated VM suites `sorage-adoption` (+ `squad-channel` for Channel/Exchange changes).
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/tools/aquarium-status/status_contract.py`, `plugins/aquarium/shared/adaptive_channel.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/{epic-squad-collaboration,epic-squad-execution,epic-squad-native,workflow-roles}.md`, `plugins/aquarium/skills/epic-squad/SKILL.md`, `plugins/aquarium/skills/dev-setup-bundle/{SKILL.md,references/manifest.md}`.
  - `canonical_and_public_docs`: `docs/specs/{capabilities,workflow-contracts,safety-and-evidence}.md`, `docs/ops/haepari-vm-verification.md`.
  - `tests_and_compat`: `tests/unit/test_{vm_squad,vm_recipes,vm_host_bundle,adaptive_channel,adaptive_channel_v3}_unit.py`.
  - `vm_suites`: `tests/vm/{host_suites.json,README.md}`, `tests/vm/recipes/{sorage_adoption,squad_channel}.py`, `tests/vm/recipes/scenarios/{sorage-adoption,squad-channel}.md`.

### `sanho` (`irootkernel/sanho`)

- **Role & paired skill:** Optional global/repo tool, no MCP; paired skill `use-sanho` (`audit_tool_adoption.py` AST symbol: `SANHO_SKILL_FILES`; floor constant `SANHO_MINIMUM_VERSION` lives in `inspect_tools.py`).
- **Compat & VM gates:** Disposable `/tmp` `SANHO_BIN=<extracted> make test-sanho-compat`. No dedicated VM suite (`—`): **any breaking `sanho` adoption Dossier MUST define a concrete installed UTM macOS VM verification plan** under `docs/ops/release-policy.md`.
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/tools/aquarium-status/status_contract.py`.
  - `contracts_and_skills`: `plugins/aquarium/skills/task-commit/SKILL.md`.
  - `canonical_and_public_docs`: `docs/specs/safety-and-evidence.md`.
  - `tests_and_compat`: `tests/verify_sanho_compatibility.py`.
  - `vm_suites`: none mapped (`()`).

### `dolgorae` (`irootkernel/dolgorae`)

- **Role & paired skill:** Optional global/repo tool, no auto-registered MCP (upstream Dolgorae v2 ships optional `dolgorae mcp` backed by `dolgorae serve`, owned by `$use-dolgorae`); single-file paired skill `use-dolgorae` (AST symbol: `DOLGORAE_SKILL_FILES = ("SKILL.md",)`).
- **Compat & VM gates:** No standalone compat target and no dedicated VM suite (`—`): **any breaking `dolgorae` adoption Dossier MUST define a concrete installed UTM macOS VM verification plan** under `docs/ops/release-policy.md`.
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/tools/aquarium-status/status_contract.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/{dolgorae-review-contract,review-routing-contract,review-contract}.md`.
  - `canonical_and_public_docs`: `docs/specs/{review-routing,capabilities}.md`.
  - `tests_and_compat`: none beyond `BASE_TESTS_AND_COMPAT` (`()`).
  - `vm_suites`: none mapped (`()`).

### `haepari` (`irootkernel/haepari`)

- **Role & paired skill:** Optional global tool (also owns local/UTM macOS VM runner and advisory locks), no MCP; paired skill `use-haepari` (AST symbols: `HAEPARI_CAPABILITIES`, `HAEPARI_SKILL_FILES`).
- **Compat & VM gates:** No standalone `make test-*-compat`; Haepari host/VM probes (`tests/vm/host_suites.json` probe suites and live guest recipes).
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/tools/aquarium-status/status_contract.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/haepari-integration.md`.
  - `canonical_and_public_docs`: `docs/ops/haepari-vm-verification.md`.
  - `tests_and_compat`: `tests/unit/test_vm_{host_wrapper,host_bundle,recipes,acceptance}_unit.py`, `tests/test_vm_profiles.py`.
  - `vm_suites`: `tests/vm/{host_suites.json,README.md,host_wrapper.py,host_bundle.py,run_acceptance.py}`, `tests/vm/recipes/{guest_main,mulgae_adoption}.py`, `tests/vm/profiles/validate_profiles.py`, `tests/vm/recipes/scenarios/{release-acceptance,release-orchestration,herdr-runtimes,project-setup,mulgae-adoption}.md`.

### `haeryong` (`irootkernel/haeryong`)

- **Role & paired skill:** Optional global/repo authoring tool, no host MCP auto-registration (upstream `v0.1.1` internal Wiki Manager `haeryong manager-mcp` is opt-in and disabled by default; closed 8-skill owner allowlist in [haeryong-integration.md](../../../references/haeryong-integration.md)); paired skill `use-haeryong` (AST symbols: `HAERYONG_MINIMUM_VERSION`, `HAERYONG_SKILL_FILES = ("SKILL.md",)`).
- **Compat & VM gates:** No standalone `make test-*-compat`; dedicated VM suite `haeryong-adoption`.
- **Tool-specific touchpoints:**
  - `inspectors`: `plugins/aquarium/tools/aquarium-status/status_contract.py`, `plugins/aquarium/skills/dev-setup-bundle/scripts/normalize_manifest.py`.
  - `contracts_and_skills`: `plugins/aquarium/references/haeryong-integration.md`.
  - `canonical_and_public_docs`: `docs/specs/{capabilities,workflow-contracts,production-status,safety-and-evidence}.md`, `docs/architecture/components.md`.
  - `tests_and_compat`: `tests/unit/test_{haeryong_adoption,vm_host_bundle,vm_host_wrapper,vm_recipes,aquarium_status}_unit.py`, `tests/test_{normalize_manifest,aquarium_status_integration}.py`, `tests/e2e/test_aquarium_status_cli.py`.
  - `vm_suites`: `tests/vm/{host_suites.json,README.md,host_bundle.py,host_wrapper.py}`, `tests/vm/recipes/{guest_main,manual_cases,selected_host,haeryong_adoption}.py`, `tests/vm/fixtures/haeryong-adoption/cases.json`, `tests/vm/recipes/scenarios/haeryong-adoption.md`.

### `herdr-zcode` (`irootkernel/herdr-zcode`)

- **Role & paired skill:** Optional global executor bridge, no MCP; paired skill `use-herdr-zcode` (AST symbols: `HERDR_ZCODE_SKILL_FILES`, `HERDR_ZCODE_DESKTOP_MINIMUM`, `HERDR_ZCODE_NODE_MINIMUM`, `HERDR_ZCODE_REPOSITORY`).
- **Compat & VM gates:** No standalone `make test-*-compat`; dedicated VM suites `mulgae-adoption` and `herdr-runtimes`.
- **Tool-specific touchpoints:**
  - `inspectors`: none beyond `BASE_INSPECTORS` (`()`).
  - `contracts_and_skills`: `plugins/aquarium/references/{herdr-supervision,mulgae-review-contract,epic-squad-native}.md`.
  - `canonical_and_public_docs`: `docs/specs/review-routing.md`, `docs/implementation-tips/qualifying-herdr-review.md`.
  - `tests_and_compat`: `tests/unit/test_{mulgae_adoption,vm_host_bundle,vm_host_wrapper,vm_recipes}_unit.py`.
  - `vm_suites`: `tests/vm/{host_suites.json,README.md,host_bundle.py,host_wrapper.py}`, `tests/vm/recipes/{mulgae_adoption,mulgae_payload,herdr_runtimes}.py`, `tests/vm/recipes/scenarios/{mulgae-adoption,herdr-runtimes}.md`.

## Auditor Scope Boundaries

Account for these deterministic scope boundaries surfaced during `TASK-268` whenever evaluating `aquarium-tool-adoption-audit/v1` output:

1. **Curated touchpoints vs repository-wide prose/comments:** `stale_reference_scan` scans only the selected tool's merged touchpoint list plus active (non-`Completed`, non-`Cancelled`) sections of `docs/roadmap/README.md`, intentionally excluding `CHANGELOG.md`, `docs/architecture-decision-records/`, completed/cancelled roadmap sections, `docs/roadmap/archive/`, and schema tokens inside `tests/vm/recipes/mulgae_adoption.py`. Whenever retiring an older tool version, run a repository-wide case-insensitive `rg` (or `git grep -i`) alongside `audit_tool_adoption.py --mode post-change --previous-version <old>` so stale version strings in unmapped docs, comments, or fixtures are caught and dispositioned.
2. **Full schema IDs vs short suffix shorthands:** `schema_version_consistency` and `--previous-global-schema` / `--previous-local-schema` normalize and match full schema identifiers (`aquarium-dev-setup-inspection.vN` and `aquarium-dev-setup-global-inspection.vN`, plus active-member set membership in `tests/vm/recipes/mulgae_adoption.py`). Short suffix shorthands in prose (for example `.v13` or `.v29` written without the full prefix) are **not** matched automatically by the auditor; always run an explicit manual grep when executing a schema bump.
3. **Advisory-only metrics & `"unknown"` AST symbols:** `trusted_skills_count_references` reports advisory location hints in `dev-setup-global/SKILL.md`, `host-companions.md`, and `hosts/claude/adapter.md` without failing on unrelated numbers; `skill_budgets.combined_plugin_description_chars` is a **partial advisory metric** toward ZCode's `20,000`-char `skills.metadataBudget` (because personal `~/.agents/skills/` and `~/.zcode/skills/` also count); and any relocated or dynamic AST constant is reported honestly as `"unknown"` and must be verified manually rather than ignored.
