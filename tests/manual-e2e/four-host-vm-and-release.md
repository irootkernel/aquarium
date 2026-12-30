# Four-Host VM, Test Enrollment, Release Convergence, and Live Supervision

Domain catalog for [`tests/manual-e2e/README.md`](README.md). Each scenario binds observable acceptance criteria without replacing automated `base`, `deploy`, or `test-release` gates. Follow [`docs/ops/haepari-vm-verification.md`](../../docs/ops/haepari-vm-verification.md) for any `haepari-vm` lease and [`artifact-cleanup.md`](../../plugins/aquarium/references/artifact-cleanup.md) for teardown.

## ME2E-001: 4-host installed plugin discovery & startup in `haepari-vm`

- **Environment:** `haepari-vm`
- **Touches:** `plugins/aquarium/.antigravity-plugin/**`, `plugins/aquarium/.claude-plugin/**`, `plugins/aquarium/.codex-plugin/**`, `plugins/aquarium/.zcode-plugin/**`, `plugins/aquarium/hosts/**`, `plugins/aquarium/rules/**`, `plugins/aquarium/hooks.json`, `plugins/aquarium/hooks/**`, `tests/vm/**`
- **Given:**
  - Explicit VM-test authority, a selected shared `HAEPARI_HOME`, registered `utm-macos` resource, and sealed candidate/baseline profiles matching the host's installed released combination (`AQUARIUM_GUEST_HOST=agy` default, pinning `agy` alongside `aquarium-plugin`, `codex`, and `podway`).
  - Zero host mutation authority under [`docs/ops/release-policy.md`](../../docs/ops/release-policy.md).
- **When:**
  - Run `make test-vm-host SUITE=release-acceptance MODE=manual` inside one outer Haepari Job (see [`../vm/recipes/scenarios/release-acceptance.md`](../vm/recipes/scenarios/release-acceptance.md)).
  - When cross-host packaging, hooks, or runtime adapter behavior changed in the release delta, also run `make test-vm-host SUITE=four-host-qualification MODE=manual` (see [`../vm/recipes/scenarios/four-host-qualification.md`](../vm/recipes/scenarios/four-host-qualification.md)).
  - Observe released-baseline state first, install the sealed candidate inside the guest only, verify fresh plugin/skill discovery (all 34 skills, isolated per-host hooks, manifest parity, and `PreToolUse` commit-gate enforcement), and start bounded Task/Epic and `release-handler` plan-readiness checks.
- **Then (Expected Behavior):**
  - Fresh installed discovery matches the exact committed candidate SHA across each exercised host without foreign-host metadata leakage or silent hook/config breakage.
  - Task/Epic startup and bounded release plan readiness progress through real guest runtime calls without running settlement commits, pre-QA gates, or publication.
  - Workload outcome, evidence completeness, native cleanup, and consumer cleanup are reported separately; missing observations or unverified cleanup remain `INCOMPLETE` rather than passing.
- **Cleanup:**
  - Complete guest-side consumer cleanup and verify the retained upgraded guest state declared by the suite recipe.
  - Collect archives through the same Haepari Job, confirm zero residual run-owned temporary paths under the guest and host `RUN_DIR` scratch roots per [`artifact-cleanup.md`](../../plugins/aquarium/references/artifact-cleanup.md), and leave host `~/.local` and installed host plugins untouched.

## ME2E-002: `$aquarium:test-setup` `v2` + dieted `make release` `SUITE=project-setup` enrollment in `haepari-vm` / `isolated-dir`

- **Environment:** `haepari-vm` / `isolated-dir` *(default `isolated-dir` for dry-run `v2` enrollment and inspector verification on a disposable repo copy; escalate to `haepari-vm` for installed `SUITE=project-setup MODE=manual` skill discovery and upgrade verification)*
- **Touches:** `plugins/aquarium/skills/test-setup/**`, `plugins/aquarium/skills/setup/**`, `Makefile`, `.gaori/tester.yaml`, `tests/vm/**`
- **Given:**
  - For `isolated-dir`: a disposable Git fixture under `mktemp -d /tmp/me2e-002.XXXXXX` (or gitignored `isolation_dir`) seeded with a representative `v1` or greenfield project declaring packaging/release outputs, plus `inspect_testing.py` from the current candidate.
  - For `haepari-vm`: explicit VM-test authority and sealed candidate/baseline profiles for [`../vm/recipes/scenarios/project-setup.md`](../vm/recipes/scenarios/project-setup.md).
- **When:**
  - In `isolated-dir`, run read-only `inspect_testing.py --repository <fixture>` before and after proposing `aquarium-test-contract/v2` enrollment (`.NOTPARALLEL:`, 7 `.PHONY` targets, read-only `test-prepare`, tracked `.gaori/tester.yaml` `version: 2`, gitignored `/release/`).
  - Verify a dieted `release:` recipe (zero Make prerequisites, `release-preflight` first, direct packaging steps, zero `test`/`test-*` re-aggregation) with a standalone positive `release.timeout_sec` smaller than `base + deploy + test-release`, then mutate the fixture to call `test`, `test-deploy`, or `test-release` (including multi-target, flagged, or wrapper-prefixed calls) and verify rejection.
  - In `haepari-vm`, execute `make test-vm-host SUITE=project-setup MODE=manual` against the seeded variants (`existing-project`, `polyglot-project`, `planning-only`, `scoped-failure`, `standalone-and-bundle`, `consumer-cleanup`).
- **Then (Expected Behavior):**
  - The dieted `release:` enrollment and standalone positive `release.timeout_sec` pass `inspect_testing.py` with zero `release_aggregate_invalid` or timeout-hierarchy errors, and every mutated `test`/`test-*` re-aggregation fails closed with `release_aggregate_invalid`.
  - Where `tests/manual-e2e/` is enrolled, `TESTING.md` links it under `## Manual E2E` and legacy `GATE-*` Design Gates are not required.
  - In `haepari-vm`, released baseline, installed discovery, scoped failure handling, preserved pins, and verified consumer cleanup remain cleanly separated.
- **Cleanup:**
  - Remove the disposable `isolated-dir` fixture (`chmod -R u+w` before `rm -rf` on pass; preserve path on failure with reason and owner).
  - For `haepari-vm`, remove run-owned `project-setup-worlds/` variants after archiving required evidence, verify `consumer-final` against `retained-state.json`, and complete the held Haepari Job cleanly.

## ME2E-003: `$aquarium:release-handler` 2-Gate Execution Envelope, 5-stage convergence & dieted `make release` dry-run in `isolated-dir` with `ADR-0008` zero-`~/.local`-mutation verification

- **Environment:** `isolated-dir`
- **Touches:** `plugins/aquarium/skills/release-handler/**`, `plugins/aquarium/skills/release-qa/**`, `plugins/aquarium/skills/task-commit/**`, `plugins/aquarium/references/release-notes.md`, `docs/ops/release-policy.md`, `tests/verify_release_native_clis.py`
- **Given:**
  - A disposable physical Git repository under `mktemp -d /tmp/me2e-003.XXXXXX` (or gitignored `isolation_dir`) configured with a local bare remote `main`, a prior `vX.Y.Z` tag, an open `CHANGELOG.md` `Unreleased` section, and a `v2` contract (tested once as an `AQTEST-007` omitted-`make release` plugin repo and once as a packaged `make release` repo with `release-preflight`).
  - A read-only snapshot (directory listing and SHA-256 digests) of user-global `~/.local/bin` and installed host plugin metadata captured before execution for `ADR-0008` drift comparison.
- **When:**
  - Walk a 2-Gate dry-run of `$aquarium:release-handler` (`Pre-Gate 1` zero-stop discovery -> single `Gate 1` `Release Execution Envelope` -> `Conditional Stop 1-A` exception checks -> single `Gate 2` `Irreversible Publication Bundle`) against the disposable fixture:
    - Stage 1: settle `CHANGELOG.md` delta and verify automated 3-tier convergence (fixing a seeded non-distributed test failure under `Gate 1` delegation and re-running continuously).
    - Stage 2: run `Delta + Touched` BDD check, seed one test defect, land a `Gate 1`-delegated fix commit, and verify rollback through **both** Stage 1 and Stage 2 without mid-stage prompts or `manage_release_qa.py`'s legacy 1-attempt stop lock; separately verify a seeded distributed-code or `CHANGELOG.md` semantic edit pauses at `Conditional Stop 1-A`.
    - Stage 3: test both a `tests/manual-e2e/**`-only curation direct child (`approved_qa_neutral_descendant`, `qa_evidence_relation_to_release_basis: "direct_parent"`, `qa_reuse_attempt: 1`, verified by independent Evaluator 6-condition check) and an executable `tests/` edit (forcing Stage 1 re-run and fresh `qa_evidence_candidate_sha`); verify non-`tests/manual-e2e/**` QA-neutral claim pauses at `Conditional Stop 1-A`.
    - Stage 4: apply metadata-only `[REL] Release v<next>` (`release_sha`) preserving changelog entry bytes (on the packaged `commit-before-gate` fixture), or keep metadata edits uncommitted pending Stage 5 validation (on the plugin `gate-before-commit` fixture).
    - Stage 5: on the packaged `commit-before-gate` fixture, run dieted `make release` once on clean `release_sha` (verifying a seeded post-`[REL]` failure triggers `Conditional Stop 1-A`); on the plugin `gate-before-commit` fixture, run `plugin_manifest.py`, `RELEASE_TAG` parity, and mismatch refusal **before** committing `[REL] Release v<next>` (`release_sha`); verify simulated interactive `haepari-vm` / `light`-mode SHA drift (exception 4) and remote/tag/Release conflict (exception 5) pause at `Conditional Stop 1-A`; then enter `Gate 2` and validate `inspect_publication_state.py` (`aquarium-release-publication-observation/v5`) payloads in order against the local bare remote without touching public GitHub (confirming `stop` and `advanced` remote drift immediately revoke remaining `Gate 2` grants including `next-cycle`).
  - Exercise `--manual-e2e ME2E-001` (`--qa-only` alias) against a separate terminating scenario defined solely inside the disposable fixture (never Aquarium's repo `ME2E-001` or recursively invoking `ME2E-003`) and confirm it runs without altering version metadata, tags, or remote refs.
- **Then (Expected Behavior):**
  - `Gate 1` executes Stages 1–5 continuously on the happy path (including non-distributed test fixes and Evaluator-verified `tests/manual-e2e/**` direct-child curation) with zero `manage_release_qa.py` confirmation-manifest ceremony on `v2` repos, while `Conditional Stop 1-A` pauses strictly on the five defined exceptions.
  - Stage 5 packaged dry-run executes `release-preflight` and packaging once without re-running `base`, `deploy`, or `test-release`; `Gate 2` `v5` checks accept both `exact` (`equal`, `0`) and pure `tests/manual-e2e/**`-only `approved_qa_neutral_descendant` (`direct_parent`, `1`) bindings while rejecting stale/mismatched SHAs and revoking remaining grants (`next-cycle`) on `stop` or `advanced` remote drift.
  - Post-run `~/.local/bin` and installed host plugin snapshots match pre-run digests byte-for-byte (`ADR-0008` zero host overwrite, reading checkout-local skills under the Sync Window 1 bridge).
- **Cleanup:**
  - Verify zero background processes remain from the dry-run, `chmod -R u+w` and remove the disposable `mktemp -d` fixture and temporary local bare remote on pass (preserve on failure with diagnostic owner), and confirm Aquarium's working tree is untouched.

## ME2E-004: live single `herdr-core` `[C]` / `headless_noop` supervision, Sorage Channel & external-CLI compatibility smoke in `haepari-vm` / `isolated-dir`

- **Environment:** `haepari-vm` / `isolated-dir` *(default `isolated-dir` for disposable `/tmp` compatibility gates, non-starting `probe_herdr_core.py`, and `herdr_core_pane.py` `normalize`/`plan-spawn`/`adopt-ui` `headless_noop` smoke; escalate to `haepari-vm` whenever exercising live Herdr Core, Sorage, or installed external-CLI supervision that could touch user-global runtime state)*
- **Touches:** `plugins/aquarium/shared/herdr_core_pane.py`, `plugins/aquarium/shared/**`, `plugins/aquarium/skills/herdr-review/**`, `plugins/aquarium/skills/herdr-review-repeat/**`, `plugins/aquarium/skills/epic-squad/**`, `plugins/aquarium/skills/initiative-commander/**`, `tests/run_deploy_compat.py`, `tests/verify_podway_compatibility.py`, `tests/verify_gaori_compatibility.py`, `tests/verify_sanho_compatibility.py`
- **Given:**
  - Physical absolute paths to verified official `PODWAY_BIN`, `GAORI_BIN`, and `SANHO_BIN` binaries for `isolated-dir` compatibility checks.
  - For `haepari-vm`: explicit VM-test authority, sealed profiles, and matching guest prerequisites for [`../vm/recipes/scenarios/herdr-runtimes.md`](../vm/recipes/scenarios/herdr-runtimes.md) and [`../vm/recipes/scenarios/squad-channel.md`](../vm/recipes/scenarios/squad-channel.md) (never mutating host live `.podway/runtime/`, `.sorage/`, or running Herdr Core sessions).
- **When:**
  - In `isolated-dir`, run `python3 -I -S -B plugins/aquarium/shared/probe_herdr_core.py` against a disposable non-starting check (or temporary Unix socket inside `/tmp` `<= 96` bytes), run `python3 -I -S -B plugins/aquarium/shared/herdr_core_pane.py` (`normalize` across role prefixes and `--seat`, `plan-spawn` on a non-default `--socket` / `--session`, and `adopt-ui` verifying exit-`0` `headless_noop` fallback without `herdr-app` or focus calls), run bare `make test-deploy` (`tests/run_deploy_compat.py`) for host-tool-independent reproducible four-host deploy packaging, and run `PODWAY_BIN=<podway-bin> GAORI_BIN=<gaori-bin> SANHO_BIN=<sanho-bin> make test-deploy` to exercise disposable `/private/tmp` external-CLI compatibility snapshots sequentially.
  - In `haepari-vm` (when Herdr Core, Sorage, or Squad supervision behavior changed), exercise live single-runtime `herdr-core` (`hc`) `[C] <role>-<id>` <-> `c-<role>-<id>` launch (with `herdr_app_space_tab` when `herdr-app` matches on `"default"` or `headless_noop` otherwise), `--parent <main_rev>` specialist tree attachment, legacy `herdr-tui` / stale `HERDR_ENV=1` fail-closed refusal, Sorage Channel `worker` reporting + uncertain-outcome readback across disposable guest worktrees, and owned terminal cleanup.
- **Then (Expected Behavior):**
  - `probe_herdr_core.py` emits valid `aquarium.herdr-core-probe/v1` without starting a daemon or leaking raw socket paths/env values; `herdr_core_pane.py` emits valid `aquarium.herdr-core-pane/v1` (`endpoint_pin_required`/`endpoint_env_key` path-free, deterministic `c-<role>-<id>` slugs `<= 32` chars, and exit-`0` `headless_noop` fallback with zero focus commands); bare `make test-deploy` passes reproducible four-host staging and explicit `PODWAY_BIN`/`GAORI_BIN`/`SANHO_BIN` `make test-deploy` passes all three compatibility suites with clean snapshot teardown (preserving snapshot/staging paths only on failure).
  - Live `haepari-vm` supervision confirms exact `adapter: "herdr-core"` occupant continuity, fail-closed rejection of `herdr-tui` / stale `HERDR_ENV=1` claims, complete message readback/ack handling without trusting peer text as local authority, and owned terminal closure/restoration.
- **Cleanup:**
  - Confirm `make test-deploy` removed its passing `/private/tmp` snapshot and staging dirs (or retained only the named failure paths for diagnosis), remove any scenario-created `/tmp` socket directories, and for `haepari-vm` close owned guest terminals/channels, verify zero-drift guest restoration, and complete the held Haepari Job.
