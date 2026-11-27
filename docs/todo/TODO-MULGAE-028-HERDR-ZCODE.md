# Mulgae v0.1.28 and `herdr-zcode` adoption dossier

## Authority and implementation state

The sole consumer is [`EPIC-048`](../roadmap/README.md#epic-048-adopt-mulgae-v0128-and-herdr-zcode-global-support). The [roadmap](../roadmap/README.md) alone owns Epic and Task identity, order, dependencies, and lifecycle status. This temporary execution SOT owns detailed goal, scope, external prerequisites, migration boundaries, task objectives, and acceptance evidence under the [Epic Execution SOT contract](../../plugins/aquarium/references/epic-execution-sot.md). Checklists below specify required acceptance evidence; they do not record completed work.

Registering this dossier does not implement code or skills, modify external repositories, install binaries or skills on the host, run UTM VM jobs, stage, commit, or publish.

## Goal and scope

Raise Aquarium's supported Mulgae floor from `>=v0.1.27` to `>=v0.1.28` and adopt `herdr-zcode` as a lightweight user-global Aquarium tool (CLI plus release-matched `use-herdr-zcode` paired skill and `$aquarium:version` inventory) while establishing explicit diagnostic boundaries for upstream `herdr-core` (`hc`).

### Planning baseline (`HEAD fec27ba`)

Refresh exact artifact digests and release commits at execution time; these observations establish the planning baseline only:

| Source | Baseline observation | Role in EPIC-048 |
| --- | --- | --- |
| `aquarium` | `fec27bafa6c4152081f44cafb379abf2f98c7dc1` (`plugin.json` `0.1.23`, `CHANGELOG.md` `v0.1.24 - Unreleased`) | Consumer baseline; `tool-catalog.md` currently allows Mulgae `>=v0.1.27` without an upper bound and defaults new projects to `zcode,grok,codex`. |
| `mulgae` | Published stable `v0.1.28` (`6f2b3d5`, `go.mod` `go 1.27.1`) | Converges active providers to `zcode` and `grok` (`zcode` preferred); retires `cursor`, `codex`, `agy`; publishes `mulgae-command-result.v26`, `mulgae-doctor-result.v9`, `mulgae-review-preflight.v13`, and `mulgae-provider-heartbeat-result.v6`; runs ZCode through isolated `herdr-core` terminals via `herdr-zcode >= 0.2.0` and ZCode Desktop `>= 3.18.2`. |
| `herdr-zcode` | Public repo `irootkernel/herdr-zcode`, local `main` baseline `5a0a30c` (latest local tag observed `v0.1.0`; re-verify published GitHub Releases at execution time) | Provides `--runtime tui\|core`, OSC 7501, `--auth-file`/`--consume-auth-file`, `--catalog-file`, `prepare-isolated`, `--version --json`, and `--check-desktop --json`; baseline `5a0a30c` lacks `skills/use-herdr-zcode/SKILL.md` and explicit open-source license metadata. |
| `herdr-core` (`hc`) | Observed host `hc 0.1.20` | Externally installed upstream prerequisite required by Mulgae `v0.1.28` for both ZCode and Grok isolated terminals; Aquarium diagnoses readiness boundaries without owning its installation. |

### External producer prerequisites

1. **Mulgae `v0.1.28` (satisfied)**: Already published as stable GitHub Release `irootkernel/mulgae@v0.1.28` with matching `skills/use-mulgae`.
2. **`herdr-zcode` first Aquarium-supported stable release (required before `TASK-226` implementation)**: Publish the first stable GitHub Release `>= v0.2.0` in `irootkernel/herdr-zcode` that bundles both the CLI and paired skill under one release tag (satisfying `tool-catalog.md`'s same-tag CLI/skill rule; distinct from Mulgae's `>= 0.2.0` CLI runtime floor), containing:
   - `skills/use-herdr-zcode/SKILL.md` packaging the tool-owned operating rules (`--runtime tui|core`, `pane send-text` usage and `agent prompt` prohibition on Herdr `0.9.5`, `--tool-allowlist`/`--tool-denylist`, `/allow`/`/deny`/`/choose`/`/answer`, `prepare-isolated`, `--check-desktop --json`, and executor-only scope when invoked through Herdr — keeping personal `dev-herdr`/`terminal-conf` rules out of the skill);
   - Explicit open-source license metadata (`LICENSE` file and updated `package.json` removing `"private": true` / `"license": "UNLICENSED"`);
   - Official `.tgz` archive and `SHA256SUMS` release assets.
   - Aquarium's minimum `herdr-zcode` version is defined as this first stable release `>= v0.2.0` shipping `skills/use-herdr-zcode` and explicit open-source license metadata; record its exact published tag at `TASK-226` execution time (with no upper version bound).

## Design boundaries and exclusions

- **Lightweight global-only tool model for `herdr-zcode`**:
  - Own `herdr-zcode` CLI diagnosis/installation and complete `skills/use-herdr-zcode/` paired-skill tree verification in `$aquarium:dev-setup-global` (`inspect_global_tools.py`, `tool-catalog.md`) and version comparison in `$aquarium:version` (`inspect_versions.py`).
  - Keep `herdr-zcode` outside Aquarium's three-tool production-binary readiness baseline (`podway`, `mulgae`, `gaori`), while pairing it directly with Mulgae ZCode readiness and explicit `epic-squad` Herdr Support Operator (SO) usage.
  - Add `use-herdr-zcode` to `inspect_tools.py`'s presence-only `trusted_global_skills` inventory (expanding from 13 to 14 entries at `~/.agents/skills/use-herdr-zcode`) without inspecting skill contents or upstream freshness from repository setup.
- **Explicit non-goals (do not expand scope)**:
  - Do **not** add a standalone repository-local `herdr-zcode` component or configuration file to `$aquarium:dev-setup` (`mulgae` intentionally keeps Config v5 without a `herdr_zcode_binary` field and discovers `MULGAE_HERDR_ZCODE_BIN` -> safe `PATH` -> `~/.local/bin/herdr-zcode`).
  - Do **not** change the `aquarium.dev-setup-bundle/v2` manifest tool vocabulary or the `aquarium-production-status/v2` closed ledger component scope vocabulary.
  - Do **not** manage, copy, merge, or edit user-global `~/HERDR.md`, `~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md`, or `~/.gemini/GEMINI.md`.
  - Do **not** install `herdr-core` (`hc`), `herdr`, `ZCode.app`, or `grok` CLI, or vendor `herdr-zcode` skill/source files inside Aquarium.
  - Do **not** add `herdr-core` dual-runtime review/Squad supervision here; that work belongs to [`EPIC-049`](../roadmap/README.md#epic-049-support-herdr-tui-and-core-runtimes-across-review-and-squad).

## Breaking changes and migration

This Epic is **breaking** under [release-policy.md](../ops/release-policy.md):

1. **Retired Mulgae providers**: Existing Config v5 repositories referencing `cursor`, `codex`, or `agy` fail closed in Mulgae `v0.1.28` with `config_provider_retired`, and public reads/exports of retired-provider artifacts fail closed with `retired_provider_artifact` (while `mulgae clean` stays operational). Aquarium setup must preserve existing files, never silently rewrite `.mulgae/config.yaml`, and guide the authorized manual edit followed by `mulgae init --refresh-local`.
2. **New Mulgae ZCode host prerequisites**: Mulgae `v0.1.28` requires CLI `herdr-zcode >= 0.2.0`, `herdr-core` (`hc`), and ZCode Desktop `>= 3.18.2` (verified `4.0.0`) for ZCode review, extraction, qualification, and heartbeat; Aquarium's own supported minimum is the first stable `herdr-zcode` release `>= v0.2.0` that bundles `skills/use-herdr-zcode` and explicit open-source license metadata (exact tag recorded in `TASK-226`). Existing Haepari `HAEPARI_HOME` + `mulgae-review` advisory-lock coordination remains unchanged.
3. **Updated defaults for new Mulgae projects**: Default new-project initialization shifts from `zcode,grok,codex` to `zcode,grok` (`GLM-5.4`/`max` for ZCode, `grok-4.7`/`high` for Grok, six non-UI roles preferring ZCode, optional `artist` using ZCode). Existing valid `zcode`/`grok` Config v5 pairs remain preserved, including omitted model/effort fields that preserve session/provider defaults.
4. **Installation-dependent qualification**: Candidate installation, upgrade from `v0.1.23` + Mulgae `v0.1.27`, retired-provider refusal/migration, and `herdr-zcode` global installation checks must run in the dedicated UTM macOS VM at host baseline before release.

## Task objectives and acceptance

### TASK-225: Adopt Mulgae v0.1.28 contracts and repository setup

Primary touchpoints: `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`, `plugins/aquarium/references/tool-catalog.md`, `plugins/aquarium/references/mulgae-review-contract.md`, `plugins/aquarium/skills/dev-setup/SKILL.md`.

- [ ] Raise `MULGAE_MINIMUM_VERSION` to `(0, 1, 28)` and align `MULGAE_NATIVE_CONTRACT` / contract tables to `mulgae-command-result.v26`, `mulgae-doctor-result.v9`, `mulgae-review-preflight.v13`, and `mulgae-provider-heartbeat-result.v6` while keeping `go >= 1.27.1`, no upper Mulgae version bound, and existing `HAEPARI_HOME` / `mulgae-review` advisory-lock rules intact. Verify `MULGAE_SKILL_FILES` in `inspect_tools.py` against `mulgae v0.1.28`'s actual `skills/use-mulgae/` tree (baseline 6 files: `SKILL.md`, `references/authoring.md`, `references/legacy.md`, `references/lifecycle.md`, `references/recovery.md`, `references/verified-reads.md`).
- [ ] Update Mulgae initialization guidance and minimums in `tool-catalog.md` from `zcode,grok,codex` to `zcode,grok` (`GLM-5.4` / `max` and `grok-4.7` / `high`, six non-UI roles preferring ZCode, `artist` on ZCode only), bump the ZCode Desktop application minimum in `tool-catalog.md` from `3.12.3` to `>= 3.18.2` (verified `4.0.0`), remove obsolete `cursor`/`codex`/`agy` setup and Codex multi-profile credential instructions, and preserve existing valid `zcode`/`grok` Config v5 pairs without overwriting omitted model/effort settings.
- [ ] Document and preserve fail-closed retired-provider refusal (`config_provider_retired` and `retired_provider_artifact`, noting that `mulgae clean` stays operational) and the explicit manual `.mulgae/config.yaml` update + `mulgae init --refresh-local` recovery path.
- [ ] Normalize and report Doctor v9 `herdr_zcode_*` (`herdr_zcode_missing`, `herdr_zcode_unsafe_identity`, `herdr_zcode_observation_failed`, `herdr_zcode_cli_observation_failed`, `herdr_zcode_desktop_observation_failed`) and `herdr_core_*` (`herdr_core_missing`, `herdr_core_unsafe_identity`, `herdr_core_observation_failed`) codes from their exact Doctor v9 locations (`provider_inventory[*].reason`, `provider_inventory[*].binary_available.reason_codes[*]`, `cli_compatible.reason_code`, `application_compatible.reason_code`, `readiness.reason_codes`, and `diagnostics[*].code`, with `provider_inventory[*].state` in `eligible|unavailable|not_configured|not_observed` and `readiness.state` in `ready|unverified|unsafe`). Harden `normalize_mulgae_provider_inventory` in `inspect_tools.py` so an unrecognized future row `state` degrades cleanly instead of discarding the entire `provider_inventory` array. Report `herdr_zcode_*` as a component-neutral global-tool prerequisite gap in `TASK-225` (deferring `--component herdr-zcode` routing to `TASK-226`, which registers that component) and report `herdr_core_*` as an upstream `herdr-core` prerequisite gap without attempting installation from `dev-setup`. Keep `aquarium-dev-setup-inspection.v25` additive unless a field shape changes (bump to `v26` only if a breaking field change is required, aligned with `docs/specs/local-interfaces.md`).

### TASK-226: Add `herdr-zcode` global CLI, paired skill, and version inventory

Primary touchpoints: `plugins/aquarium/skills/dev-setup-global/SKILL.md`, `plugins/aquarium/skills/dev-setup-global/scripts/inspect_global_tools.py`, `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`, `plugins/aquarium/skills/dev-setup/SKILL.md`, `plugins/aquarium/skills/version/scripts/inspect_versions.py`, `plugins/aquarium/references/tool-catalog.md`.

- [ ] Add `herdr-zcode` to `GLOBAL_COMPONENTS` in `inspect_global_tools.py` and bump its output schema from `aquarium-dev-setup-global-inspection.v8` to `v9` for the new component and probe contract, with neutral-cwd offline probes:
  - Resolve `herdr-zcode` on `PATH` (and check canonical `~/.local/bin/herdr-zcode` compatibility), run `herdr-zcode --version --json`, require a version at or above Aquarium's recorded minimum (the exact first stable GitHub Release `>= v0.2.0` bundling `skills/use-herdr-zcode` and explicit open-source license metadata, recorded at execution time with no upper bound) and required capabilities (`core`, `osc7501`, `catalogFile`, `prepareIsolated`, `checkDesktop`);
  - Probe Node (`>= 20`) and `npm` installation prerequisites for `.tgz` installation without mutating host toolchains;
  - Optionally surface offline `herdr-zcode --check-desktop --json` Desktop bundle status separately from CLI readiness (never opening accounts, Keychain, or network sessions);
  - Inspect canonical paired skill `~/.agents/skills/use-herdr-zcode` independently alongside complete-tree exact-upstream freshness in `dev-setup-global` (`https://api.github.com/repos/irootkernel/herdr-zcode/...`).
- [ ] Wire `dev-setup` (`inspect_tools.py` and `dev-setup/SKILL.md`) so `mulgae doctor` `herdr_zcode_*` failures route to an exact `$aquarium:dev-setup-global --component herdr-zcode` continuation now that `herdr-zcode` is registered in `GLOBAL_COMPONENTS`.
- [ ] Document the `## herdr-zcode` section in `tool-catalog.md` covering official GitHub release resolution, `SHA256SUMS` verification, approved `npm install --global --prefix "$HOME/.local" ./herdr-zcode-<ver>.tgz` installation, Complete Paired-Skill Inventory for `skills/use-herdr-zcode/`, backup/approval/restart rules, and explicit non-ownership of `~/HERDR.md` and `herdr-core` installation.
- [ ] Add `use-herdr-zcode` (`~/.agents/skills/use-herdr-zcode`) to `inspect_tools.py`'s `trusted_global_skills` presence-only inventory (14 entries total) without adding a repository-local `herdr-zcode` tool entry, bundle manifest tool, or production-status ledger component.
- [ ] Add `herdr-zcode` (`irootkernel/herdr-zcode`) to `inspect_versions.py` (`$aquarium:version`) using `herdr-zcode --version --json` and official GitHub stable release lookup; record the verified upstream release/version boundary for `herdr-core` (`hc`) without fabricating an unverified GitHub release endpoint.

### TASK-227: Align documentation, privacy/terms, and local/VM regression suites

Primary touchpoints: `README.md`, `README.ko.md`, `PRIVACY.md`, `TERMS.md`, `TESTING.md`, `docs/specs/tool-integrations.md`, `docs/specs/local-interfaces.md`, `docs/specs/review-routing.md`, `docs/specs/workflow-contracts.md`, `tests/unit/test_mulgae_adoption_unit.py`, `tests/unit/test_version_inspection_unit.py`, inspector unit tests, `tests/vm/host_suites.json`, `tests/vm/host_bundle.py`, `tests/vm/recipes/scenarios/mulgae-adoption.md`.

- [ ] Synchronize `docs/specs/tool-integrations.md`, `docs/specs/local-interfaces.md`, `docs/specs/review-routing.md`, and `docs/specs/workflow-contracts.md`: update stale `v0.1.27` / `command v23` / `Doctor v7` / `preflight v11` pins to `v0.1.28` / `command v26` / `Doctor v9` / `preflight v13` / `heartbeat v6`, revise historical-readability guarantees across all affected specs to reflect Mulgae `v0.1.28`'s fail-closed `retired_provider_artifact` read/export refusal (while preserving `mulgae clean` and active-provider history reads), and document the `inspect_global_tools.py` `v9` `herdr-zcode` contract, 14-entry `trusted_global_skills`, and `$aquarium:version` inventory.
- [ ] Synchronize public product documentation (`README.md`, `README.ko.md`, `PRIVACY.md`, `TERMS.md`) with accurate disclosures for Mulgae `v0.1.28`, `herdr-zcode` (`SHA256SUMS` release archive and `use-herdr-zcode` skill tree downloads, potential npm registry contact during `npm install` unless `--offline` / zero-dependency tarball execution is enforced, offline Desktop check boundary, license ownership), and upstream `herdr-core` (`hc`).
- [ ] Update and expand unit tests covering Mulgae `v0.1.28` contract admission, retired-provider diagnostics, Doctor v9 `herdr_zcode_*`/`herdr_core_*` handling and unknown-`state` inventory resilience, `dev-setup` -> `--component herdr-zcode` routing, `herdr-zcode` global inspection `v9` (valid, below-minimum, missing capabilities, Node/npm prerequisite checks, offline Desktop probe failure), 14-entry `trusted_global_skills`, and `$aquarium:version` `herdr-zcode` rows.
- [ ] Update `TESTING.md`, `tests/vm/host_bundle.py`, `tests/vm/host_suites.json`, and the `mulgae-adoption` VM scenario/recipe to seal the exact Mulgae `v0.1.28` + `herdr-zcode` artifacts, explicitly document guest baseline prerequisites (`hc`, Node `>= 20` + `npm`, ZCode Desktop `>= 3.18.2` prepared outside Aquarium setup skills), and cover upgrade, retired-provider refusal/migration, `dev-setup-global` `herdr-zcode` installation/verification, and offline/qualified provider checks with explicit `unverified` reporting whenever a guest prerequisite is absent.

### TASK-228: Qualify installed adoption in UTM VM and close out

- [ ] Execute the exact-candidate installed verification in the dedicated UTM macOS VM under explicit VM authority (with Master owning VM power and externally prepared guest prerequisites `hc`, Node/npm, and ZCode Desktop `>= 3.18.2`; Aquarium does not install `hc` or `ZCode.app`), covering:
  - Released baseline (`v0.1.23` + Mulgae `v0.1.27`) preservation and upgrade to the candidate + Mulgae `v0.1.28` + `herdr-zcode` + `use-herdr-zcode`;
  - Global `dev-setup-global` diagnosis and `SHA256SUMS`-verified install/update of `herdr-zcode` + `use-herdr-zcode`, plus `$aquarium:version` output;
  - Retired Config v5 provider (`codex`) fail-closed refusal and authorized migration to `zcode`/`grok`;
  - Offline `mulgae doctor` v9 (including `herdr_zcode_missing` -> `--component herdr-zcode` continuation and healthy readback when guest `hc` + ZCode Desktop `>= 3.18.2` are present, or explicit `unverified` classification with the missing prerequisite when absent) and verified zero-drift consumer restoration.
- [ ] Record exact artifact commits, archive/executable/skill digests, observed results, and any `unverified` manual/live/guest-prerequisite limits in `tests/vm/README.md` and `TESTING.md`.
- [ ] Obtain Master's overall acceptance, promote durable outcomes to canonical specifications/references, update `CHANGELOG.md` (`v0.1.24 - Unreleased` or target release), replace `Detailed SOT` with `Canonical Outcomes` in [docs/roadmap/README.md](../roadmap/README.md#epic-048-adopt-mulgae-v0128-and-herdr-zcode-global-support), remove this entry from [docs/todo/README.md](README.md), and delete this dossier under the approved closeout envelope.

## Verification and review boundaries

- Local automated checks (`make test`, focused Python unit tests, `inspect_docs.py`, `ruby tests/validate.rb`, `git diff --check`) verify structure, parsers, and helper behavior only; they do not prove installed skill behavior or live provider execution.
- Candidate installation, upgrade, and host-touching checks run exclusively in the dedicated UTM macOS VM without mutating host state or patching installed caches. Master controls VM power and prepares externally owned guest prerequisites (`hc`, Node/npm, ZCode Desktop `>= 3.18.2`, and any provider authentication); checks depending on an absent guest prerequisite must be recorded explicitly as `unverified`.
- Live ZCode/Grok provider review checks require separate explicit live-request authorization and never run implicitly during setup or ordinary offline tests.

## Durable promotion and deletion

| Accepted content | Durable owner |
| --- | --- |
| Mulgae `v0.1.28`, `herdr-zcode`, and `herdr-core` boundaries | [Tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [review routing](../specs/review-routing.md), [workflow contracts](../specs/workflow-contracts.md), [tool catalog](../../plugins/aquarium/references/tool-catalog.md), and [Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md) |
| Public overview, privacy, and licensing disclosures | [README.md](../../README.md), [README.ko.md](../../README.ko.md), [PRIVACY.md](../../PRIVACY.md), [TERMS.md](../../TERMS.md), and [CHANGELOG.md](../../CHANGELOG.md) |
| Test contract and installed UTM evidence | [TESTING.md](../../TESTING.md) and [VM verification records](../../tests/vm/README.md) |

At `EPIC-048` closeout, promote all remaining durable facts to these owners, replace the roadmap's `Detailed SOT` link with `Canonical Outcomes`, remove the `docs/todo/README.md` index entry, and delete this temporary dossier without archiving a copy.
