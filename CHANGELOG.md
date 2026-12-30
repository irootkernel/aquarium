# Changelog

This file records concise shipped outcomes and the planned next stable release.

## v0.2.0 - Unreleased

## v0.1.25 - 2026-12-31

### Added

- Add `execute`-mode in-flow Auto-Dossier synthesis to `$aquarium:epic-handler` and `$aquarium:epic-squad` on unchanged `aquarium-design-v3`, pairing pre-write independent Design Evaluator review, exact-diff `$aquarium:task-commit`, caller-owned post-completion `archive` for same-session continuation, fail-closed semantic-gap slot release, composite-SOT waiver fallback, `plan-only` zero-mutation, and Podway opt-out `P01.5` parity.
- Add explicit-only Class 1 skill `$aquarium:initiative-commander` (34 bundled skills across four hosts) for cross-project Initiative (`INIT-*`) orchestration with nested Herdr supervision (excluding `herdr-zcode` from `commander_launch`), optional Sorage Handoff/Exchange, pre-Validation `In Review` child retention for isolated Tier-2 E2E, and non-breaking v1 `source == "user"` Master escalation.
- Add reusable `aquarium-initiative-v3` support on Podway `v0.2.20` `DIRWS` (`~/.aquarium/initiative_podways/`) and `XREFS` (`--context-ref`), extending `adaptive_bundles.py` for non-Git workspace locking, retention, and multi-repo provenance alongside archived-predecessor Validation `start` for multi-Epic-per-repo Initiatives.
- Add two-track proactive planning across eleven workflows with read-only `$lore-query` and `$use-gaori-status` auto-enrichment (`<= 5s` non-blocking skip) and conditional plan-time opt-in for topology-first Sorage, AGY selective `swarm` or clean-parent `workspace: "share"`, and mixed-Squad read-only `herdr-zcode` Support Operators while keeping Haeryong, `$stack-diagram`, Sanho, Dolgorae, and Project Memos explicit-only.
- Add `ADR-0018`, root `config.template.yaml` (gitignored `/config.yaml`), read-only `tests/support/repo_config.py`, and self-contained Draft 2020-12 `plugins/aquarium/assets/schemas/tool-catalog-v1.schema.json` (3 named non-blocking soft capability slots; unit-tested with a 12-tool fixture and zero runtime coupling).
- Bootstrap hub-owned `docs/initiatives/` (`README.md`, `INIT-001-first-impact-delegation.md` with a 4-step reversible host cutover runbook) and author durable candidate `docs/todo/TODO-UNIFIED-21-SKILL-AND-DEMOLITION-SPEC.md` (`34 -> 21` skill blueprint and row-by-row invariant audit across all 59 shipped Python files).
- Register `@pytest.mark.legacy_v01_adaptive` in `pyproject.toml` and quarantine v0.1.x legacy/mixed suites across unit, integration, and E2E layers ahead of Wave 4B/4C retirement while preserving `AQ-WAIVER-001` 5-file coverage and forward-surviving tests.
- Add a compact (`<= 6`-line) budget-safe Gaori-first plain-prompt ad-hoc test execution contract across `agy`, `claude`, and `codex` (opt-in host-global templates in `dev-setup-global` and root `AGENTS.md` guidance in `dev-setup`) while preserving fail-closed `aquarium-test-contract/v2` outer-layer enforcement.
- Add stdlib-only non-starting Unix-socket readiness probe `plugins/aquarium/shared/probe_herdr_core.py` (`aquarium.herdr-core-probe/v1`, native 5-level `hc` socket precedence, fail-closed `config.toml`/`XDG_RUNTIME_DIR`/`HC_TERMINAL_SOCKET` guards, and `--expected-core-id`/`--expected-pid` continuity checks), align `herdr-core` supervision/catalog/specs/`TESTING.md` (`observed with hc 0.1.20 through 0.1.23`, no Core version floor), and add `herdr-core` (`herdrdev/herdr-core` canonical stable Git tags) to `$aquarium:version` (`17 -> 18` components).
- Add optional `codegraph` (`colbymchenry/codegraph`) read-only probing (`aquarium.codegraph-probe/v1`, mandatory `DO_NOT_TRACK=1`/`CODEGRAPH_TELEMETRY=0` and `--no-telemetry`) and the `codegraph-integration.md` contract enforcing `path:line` verification precedence over MCP `server-instructions`, forbidden `codegraph install`, and a 2-point incremental sync lifecycle across `$aquarium:version` (`18 -> 19`), `$aquarium:dev-setup-global` (`18 -> 19`, `.v13`), and opt-in `$aquarium:dev-setup`.
- Add post-order test stage timeline wrapping (`--stage`, `--substages`, and `--no-mise`) and `stage_timing_enrolled` inspection in `$aquarium:test-setup`, enrolling the root `Makefile` with aligned monotonic elapsed durations and POSIX signal exit codes.
- Add the repo-local `tests/manual-e2e/` BDD AI Agent Manual E2E catalog (`ME2E-NNN`, 2-tier `isolated-dir`/`haepari-vm` isolation, backtick `Touches` diff-intersection, seeded `ME2E-001`..`ME2E-005`) enrolled in `TESTING.md#manual-e2e`, plus standalone `$aquarium:release-handler --manual-e2e` (`--qa-only` alias). Under Master's `2026-12-30` Strategy C decision, Stage 1 `v0.1.25` (and any pre-`v0.2.0` `v0.1.2x` hotfix patch) waives the 7 `MODE=manual` Managed Haepari UTM VM suites plus `ME2E-001` and the `haepari-vm` branches of `ME2E-002`, `ME2E-004`, and `ME2E-005` — grounded on `TASK-348` (`11/11`), `TASK-351`/`352`/`354`/`355`/`356` `direct` UTM guest checks (`25/25`), and `TASK-357` isolated `/private/tmp` rehearsals — consolidating full 4-host managed UTM VM E2E qualification into Stage 2 `v0.2.0` (`Gate G4C`).
- Add pre-commit worktree VM verification (`SOURCE=worktree` / `AQUARIUM_VM_SOURCE=worktree`, stamping `v<version>-dev.worktree.<payload_sha12>` across development suites while failing closed on official release and tool-adoption gates), read-only `tests/vm/candidate_artifact.py payload-digest` (`aquarium-payload-digest/v1` over stamp-free `aquarium-payload-tree-sha256/v1` and `aquarium-skill-tree-sha256/v1`), safety-gated SSH `direct guest run` recognition (`direct` evidence), and post-commit `payload_tree_sha256` development evidence succession.

### Changed

- **Breaking (`aquarium-test-contract/v2`):** Upgrade `$aquarium:test-setup` (`contract.md`, `profiles.md`, new `optimization-and-seams.md` `Mode 1`/`Mode 2` 7-Point Optimization & Seam Protocol, and stdlib-only single-file `inspect_testing.py` schema `aquarium-test-setup-inspection.v2`, `2,599` lines) to `AQTEST-001`..`015`: sole root `Makefile` ownership with `.NOTPARALLEL:`, read-only `test-prepare`, three pairwise disjoint gates (`test`, `test-deploy`, `test-release`), conditional unified `make release` (`RELEASE_DIR ?= release`), permanent retirement of `Profile: typescript-bun`, `test-offline`/`test-online`, and `dist*`/`DIST_DIR`, tracked `.gaori/tester.yaml` `version: 2` (7 required short IDs: `base`, `prepare`, `unit`, `int`, `e2e`, `deploy`, `test-release`, prohibiting legacy `full` and `integration`), and non-blocking `pyramid_summary`.
- Remove Aquarium-imposed MCP schema refusal caps (`max_default_tools` `12` and `max_default_schema_bytes` `16384`) from the tool catalog schema while preserving non-negative integer metadata and declaring the optional `code-intelligence` soft capability slot.
- **Breaking (`aquarium-test-contract/v2` migration):** Enrolled repositories must adopt `v2` (`$aquarium:test-setup`), track `.gaori/tester.yaml` (`version: 2`, gitignoring `.gaori/*` + `/release/`), and execute verification fail-closed through outer-layer `$use-gaori` (`base` in Tier 1, `base`+`deploy` in Tier 2, `base`+`deploy`+`test-release` pre-QA in Tier 3, unified `release` once at final gate where declared; zero `gaori` in `Makefile` recipes; `irootkernel/gaori` self-bootstrap and per-run Master authorization exceptions). Planning enrichment switches to CLI-first `gaori --json --repo <root> runs stats <id>` (`<= 5s` non-blocking, zero wall-clock gates), `v1` repos retain `make test` fallback with a migration warning, and `status/SKILL.md` appends a read-only, non-symlink Test Contract & Gaori Adoption summary table without modifying `tools/aquarium-status/`.
- Self-migrate `irootkernel/aquarium` to `aquarium-test-contract/v2`: read-only `test-prepare` (`ruff format --check`) with authoring `make fmt`, `NO_NETWORK_ENV` on `test-unit`/`test-int`/`test-e2e`, zero-config dirty-worktree-safe `tests/run_deploy_compat.py` (physical `PODWAY_BIN`/`GAORI_BIN`/`SANHO_BIN` + `[core]`-only 7-key `/private/tmp` snapshot, `0.2.10+` Sanho detection, failure path preservation), fail-closed `tests/verify_release_native_clis.py` wired solely to `make test-release` (retiring `AQUARIUM_VALIDATE_NATIVE_CLIS=1` from `tests/validate.rb` and conditional native CLI checks from `test_agy_plugin_package_cli.py`), revalidated 5-file `AQ-WAIVER-001`, omitted-`release` `AQTEST-007` proof, and `.gaori/tester.yaml` `version: 2` (pre-`v0.1.25` UTM macOS VM `SUITE=project-setup` remains `live-unverified`).
- Switch Sorage collaboration to topology-first selection (`ADR-0017`), recommending a Level-1 Initiative Channel by default for `$aquarium:initiative-commander` execution isolated from child Level-2 Squad Channels with fresh post-retirement participant handles, phase-scoped child-Git canonical verification, primitive-specific recovery, and four-host Master explicit Channel or Exchange override in any top-level workflow.
- Scope Ruff formatting and lint in `pyproject.toml` (`[tool.ruff] include = ["*.py"]`) across `plugins` and `tests`, enforce zero-auto-install stage-level `mise exec --` execution via repo-owned `tests/run_prepared.py` with `.venv` pinned to `mise.toml`'s Python (`check_test_requirements.py` verifying `execnet` and `pytest-xdist`), and enable explicit `pytest-xdist` parallel execution (`-p xdist -n auto --dist worksteal` under `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1`) across `test-unit`, `test-int`, and `test-e2e`.
- Optimize shared adaptive YAML parsing (`CSafeLoader` with `SafeLoader` fallback, duplicate-key rejection, and YAML 1.2 scalar parity), cache `Draft202012Validator` instances by `(ASSETS, schema_name)`, deduplicate Git repository test fixtures via read-only templates, migrate `test_normalize_manifest.py`, `test_task_commit_gate.py`, and `test_vm_profiles.py` to native `pytest` under a unified `test-int` stage, and narrow `AQ-WAIVER-001` strictly to the five remaining pre-existing `unittest.TestCase` suites.
- Reconcile `.gaori/tester.yaml` (`test-int` upgraded to `parser: pytest`, calibrated stage and aggregate timeouts, and `test-gaori-compat` / `test-sanho-compat` entries) and canonical testing documentation (`TESTING.md`, `tests/AGENTS.md`, `docs/architecture/verification.md`), resolving `DF-009` and `DF-010`.
- Defer `EPIC-045` and `EPIC-046` with Wave 4C re-entry conditions; harden `herdr-review` and shared review disposition/strategy/report contracts (pre-report read-only evidence verification ledger, active alternative-solution benchmarking, and valid-first curated reporting); align `mulgae-review` and `subagent-review` report ordering.
- Enforce parent-Epic `Planned -> In Progress` start reconciliation across Handler/Squad entrypoints with a pre-commit roadmap consistency guard in `task-commit`, closing `DF-005`.
- Close open-ended `>=` SemVer upper bounds on `podway` (`0.2.x`, `>= 0.2.20`) and `mulgae` (`0.1.x`, `>= 0.1.28`, preserving `+build` metadata and avoiding integer-conversion overflows on huge patch numbers) across inspectors, runtime guards, and docs.
- Compact `plugins/aquarium/references/ordinary-agent-orchestration.md` in place (preserving `#producer-and-consumer-alignment` and inline v2 retained-continuation semantics) and reconcile all 12 verified consumers with inline formal v1 acceptance/receipt obligations and an archive Git-tag code span.
- Embed route-aware reviewer reporting, proportional stopping, and conditional re-review rules directly into dispatched Herdr and Subagent Review prompts alongside a single-ledger multi-role triage pipeline, positive Invalid citations, uniform Low-deferral envelopes, and verdict rejected/downgraded Medium+ counts.
- Calibrate Mulgae Review briefs with single-line LintObjective-safe focus clauses, sanitized double-quoted previous-finding excerpts, and a resume-mismatch guard, while adding a Master-authorized disputed native CI and verdict escape hatch on shipped Podway v3 workflows and standalone advisory notes.
- Standardize mid-workflow disposable artifact cleanup (`artifact-cleanup.md`) across `$aquarium:initiative-commander`, `$aquarium:epic-squad`, `$aquarium:epic-handler`, Design/War Room, Release (post-publication `/tmp/release-qa.*` end-condition), `$aquarium:epic-validator`, Task phases, `$aquarium:tool-adoption`, `$aquarium:document-update`, and `$aquarium:herdr-review-repeat` (covering cross-stage/remediation outputs, Sorage `bodyFile`/Exchange/Handoff staging, Haeryong/`$stack-diagram` staging, collected AGY `swarm` `/tmp` reports, `DOSSIER_PREP` drafts, `$humanize-korean` `_workspace/`, and post-`$use-podway` `DIRWS` non-`.podway/` cleanup), and add default closeout promotion, backlink inventory, `Canonical Outcomes` replacement (preserving `Completed` Registry rows), and Master-approved deletion for `INIT-NNN-<slug>.md` dossiers alongside aligned Epic Squad/Validator dossier deletion disclosures.
- **Breaking (`make release` diet):** Tighten `inspect_testing.py` (`2,599` lines) and `AQTEST-001`/`002`/`012` so `release:`/`release-patch:` require zero prerequisites, invoke `release-preflight`/`release-patch-preflight` first, forbid `test`/`test-*` re-aggregation, validate `release.timeout_sec` as a standalone positive packaging budget, and supersede `GATE-*` Design Gates on `v2` repos with `tests/manual-e2e/`.
- Decouple `make test-deploy` (`tests/run_deploy_compat.py`) from host-installed external tool binaries by removing `PATH`/`~/go/bin`/`~/.local/bin` auto-discovery: bare `make test-deploy` verifies reproducible four-host `candidate_artifact.py` staging, `plugin_manifest.py` identity, `payload_tree_sha256` parity, and excluded-path hygiene on a `[core]`-only 7-key `/private/tmp` snapshot, running `verify_{podway,gaori,sanho}_compatibility.py` only when `PODWAY_BIN`/`GAORI_BIN`/`SANHO_BIN` are explicitly supplied (leaving host suitability checks strictly to user-facing skills `$aquarium:dev-setup`, `$aquarium:dev-setup-global`, and `$aquarium:version`).
- **Breaking (single `herdr-core` runtime):** Retire `herdr-tui`, `dev-herdr`, and the Herdr migration workflow so all Herdr-supervised reviews, Squads, and Initiative child sessions run solely on `herdr-core` (`hc`) with `[C]` non-focus agent panes and `headless_noop` fallback, requiring operators to unload `com.draccoon.dev-herdr*` LaunchAgents, remove legacy `herdr`/`dev-herdr` binaries, and clear stale `HERDR_*` TUI exports after `v0.1.25` VM acceptance and upgrade.
- Overhaul `$aquarium:release-handler` onto a 5-stage `v2` pre-freeze convergence lifecycle (adding pre-execution `Delta - Covered_By_Stage1` deduplication, `pre-pruned` skipping of obsolete/already-automated `ME2E-*` entries for Stage 3 deletion, and `0 scenarios required` fast-pass excluding policy-due `haepari-vm` gates; looping Stage 2 defects through both Stage 1 and Stage 2 without `manage_release_qa.py`'s 1-attempt stop lock; binding `v5` `exact` or `tests/manual-e2e/**`-only `approved_qa_neutral_descendant`; and enforcing `ADR-0008` zero-`~/.local` overwrite while retaining `release-qa` for legacy `v1` repos).
- Compress `$aquarium:release-handler` (`7–8 -> 2` stops via `Gate 1` continuous Stages 1–5 envelope, exception-only `Conditional Stop 1-A`, and `v5`-fenced `Gate 2` bundle) and `$aquarium:tool-adoption` (`Track A` Tier-1 dossier-free `EPIC-000` 2-Gate fast-track; `Track B` 3-Gate flow) with envelope-delegated `$aquarium:task-commit`, bundled `$aquarium:task-close` confirmation, and a Sync Window 1 `ADR-0008` checkout-local skill bridge while keeping `shared/*.py` and shipped Podway `v3` assets unchanged.
- Reduce packaged plugin size by compressing `hero.png` under 300 KB at exact `2172x724` dimensions, pre-split `release-handler` and `herdr-review` skill procedures into local references, and tighten five verbose skill frontmatter descriptions to `<= 240` characters each.
- Enforce prompt-level scope ceilings (`Read Deep, Scope Lean` with `Side Discoveries -> Non-goals`), settled-scope Ouroboros early-skip (preserving required upstream `$qa`), single-TO defaults, symmetric Evaluator checks, Caller-Safe & Post-Pass Stop Rules, and three-tier proportional remedy benchmarking across workflows while extending `$aquarium:tool-adoption`'s Sync Window 1 checkout-local skill bridge.
- **Breaking (Haepari `v0.1.2+`):** Raise Aquarium's minimum supported Haepari floor to official `v0.1.2` (`ddea3fcc4b15371af27aa311af45973462beb067`, within `v0.1.x`, rejecting `v0.1.0` and `v0.1.1`) and require all 12 `v0.1.2` capabilities in `inspect_tools.py` (no `.v29`/`.v13` schema bump; `host_wrapper.py`, skills, and host installs unchanged). Existing `v0.1.0`/`v0.1.1` operators must upgrade to `v0.1.2+`: drain active work, take a quiesced SQLite + WAL backup prior to the one-way schema-14 migration, update `~/.local/bin/haepari` and `~/.agents/skills/use-haepari`, satisfy all 12 capabilities, and account for Darwin `LOCAL_PEERCRED` same-UID control-socket enforcement. Records `v0.1.2` release metadata/tag/release-note digests, `submit` ambient stderr tolerance, and `.haepari-control-<job>.json` retention; installed UTM macOS VM qualification and live upgrade remain `unverified` prior to `v0.1.25` release.
- **Breaking (`herdr-zcode v0.2.1+`):** Raise Aquarium's minimum supported `herdr-zcode` floor to official `v0.2.1` (`6e53f3b5f5c3035a5ea89eb7febb54732e01db8d`, within `0.2.x`, preserving `+build` and rejecting `v0.2.0`, `v0.3.0+`, `1.0.0+`, and prereleases), require the single `core` runtime (`"tui"` excluded) and `ZCode Desktop >= 4.2.1`, and verify `use-herdr-zcode` directly from the official release-tag `skills/use-herdr-zcode/` tree (retiring the `v0.2.0` local fallback) without bumping `.v13`/`.v29` schemas. Update `tests/vm/recipes/scenarios/herdr-runtimes.md` while deferring `mulgae-adoption` VM sealer/recipe pins to lockstep `mulgae v0.1.29` adoption; existing `v0.2.0` / `ZCode Desktop < 4.2.1` hosts must upgrade in lockstep with `mulgae v0.1.29+` after `v0.1.25` VM acceptance (Host Upgrade #1). Local archive download/extraction, pre-`v0.1.25` UTM macOS VM suites (`mulgae-adoption`, `herdr-runtimes`, `release-acceptance`, `ME2E-004`), live upgrade, and manual four-host checks remain `unverified`.
- **Breaking (`Mulgae v0.1.29+`):** Raise Aquarium's minimum supported Mulgae floor to official `v0.1.29` (`4f73e16261d793e1f7a0b8f9327362f0aad6660c`, within `0.1.x`, rejecting `<= v0.1.28`, `0.2.0+`, `1.0.0+`, and prereleases) and `mulgae-command-result.v27`+ / `mulgae-review-preflight.v14`+ (keeping `doctor v9`, `heartbeat v6`, `.v29`/`.v13` schemas, and frozen Podway `v3` assets unchanged). Adopt atomic `manifest.json` publication (`v7` / composite `v4` / `runtime-run-status v5`), `mulgae-haepari-lock-intent.v4` (`attribution/v1` for Haepari `v0.1.2+`), live selective recovery (`--resume-run` / `resume_run_id`), `runs list` (`omitted_count`), canonical `--project-root` on the seven read commands, `--context-ref` / `AQUARIUM_CONTEXT` (excluding `--output aquarium-json` from model context), trusted `provider_login_required` (exit `4`), offline route admission (`120s` ZCode startup, `2m` heartbeat cap), and lockstep `herdr-zcode >= 0.2.1` / `ZCode Desktop >= 4.2.1` / `Grok CLI >= 2.0.25` requirements. Align `mulgae-adoption` VM sealer/recipes to `Aquarium v0.1.24 + Mulgae v0.1.28 -> Mulgae v0.1.29 + herdr-zcode v0.2.1` (retiring the deleted `v0.1.28` `historical/corpus.json` input). Existing users must upgrade `mulgae`, restart long-lived `mulgae mcp` servers, and optionally clean unrecognized pre-`v0.1.29` run/epoch directories manually while preserving `.mulgae/config.yaml` and `.mulgae/local.yaml` under Host Upgrade #1. AGY-primary UTM macOS VM `mulgae-adoption` qualification passed (`11/11`, `consumer_cleanup: verified`) on pre-amend `TASK-348` candidate `6a00c02cff8b` (amended with a fail-closed `native_scope_clear()` fix for verified unpacked `host-artifacts/<host>` directories; pre-`v0.1.25` `herdr-runtimes`, `release-acceptance`, `ME2E-004`, and manual four-host checks remain `unverified`).
- **Breaking (`Sorage v0.2.0+`):** Raise Aquarium's minimum supported Sorage floor to official `v0.2.0` (`070db9e40acc5546cb3871f2e20d577dd578fee1`, binary `613ec442...`, within `0.2.x`, rejecting `<= v0.1.6`, `0.3.0+`, `1.0.0+`, prereleases, and `+build`) without bumping `.v29`/`.v13` schemas or altering frozen Podway `v3` / `aquarium-status` assets. Adopt the M15 five-skill cutover (removing `references/channels.md` from `use-sorage`, adding standalone `supervise-channel` and `report-channel`, expanding `CANONICAL_TRUSTED_SKILLS` `19 -> 21` and `paired_skills`/`agent_skills` `3 -> 5` while keeping `use-sorage` as sole `readiness_status` gate, and routing orchestrator/top-level Channel hooks to `$supervise-channel`/`$report-channel`), `adaptive_channel.py` alignment (`16,384`-byte inline routing with `65,536`-byte historical readback compatibility, retired `CHN_TOO_LARGE`, abolished `ack --note`/`post --ref`/`limit <= 200` caps), and lockstep `sorage-adoption` (`v016-upgrade`, `v0.1.6` prior pin) and `squad-channel` VM recipes. Existing `v0.1.6` (and earlier `v0.1.x`) operators must take a verified matched-prior-binary Format `5` backup + immutable Vault clone + restore drill, unload `xyz.rootkernel.sorage`, replace `~/.local/bin/sorage`, run `chmod 0700 <SORAGE_HOME>/run`, migrate via `sorage backup run --as-user` (one-way Schema `17/18 -> 19`, Format `5/6 -> 7`), verify `0600` `run/daemon.sock` (`<= 103`-byte `sun_path`), retire `sorage web` usage (exits `2`; inert `state/web-secret` excluded from backups), switch new feedback to `comment set --purpose`, install all five release-matched skills uniformly (plus Claude symlinks), and restart long-lived `sorage mcp` servers (`59` tools, stripping `AQUARIUM_CONTEXT`). Pre-`v0.1.25` UTM macOS VM `sorage-adoption`, `squad-channel`, Host Upgrade #1, and manual four-host checks remain `unverified`.
- **Breaking (`Dolgorae v0.2.1+`):** Raise Aquarium's minimum supported Dolgorae floor to official `v0.2.1` (`4ce0410f30519558d7e56d195446ddd456fdbb56`, tarball `7b7a653b...`, binary `06d6454e...`, within `0.2.x`, rejecting `<= v0.1.x`, `v0.2.0`, `0.3.0+`, `1.0.0+`, prereleases, and `+build`) and `DOLGORAE_SKILL_FILES` to single-file `("SKILL.md",)` (`3d352649...`, removing obsolete v0.1 `references/{configuration,lifecycle,recovery}.md`) without bumping `.v29`/`.v13` schemas or altering frozen Podway `v3` / `adaptive_*.py` / `aquarium-status` / manifest / hook / `AGENTS.md` files. Retire removed v0.1 `runtime capabilities` probing in favor of offline 3-field `dolgorae version --json` (`{name, version, api_version}` with `api_version: "v2"`), document benign macOS AppleDouble `._dolgorae` tarball entry handling, five Tier-1 drivers (`codex-app`, `claude-wire`, `agy-acp`, `grok-acp`, `zcode-app`), `dolgorae serve` UDS HTTP/1.1 JSON+SSE daemon, optional `dolgorae mcp` (not auto-registered by setup), and `AQUARIUM_CONTEXT`/`context_refs` boundaries, and align dormant `dolgorae-review-contract.md` and canonical/public/legal docs. Existing `v0.1.x` (and `v0.2.0`) operators must stop legacy v0.1 processes, back up and retire legacy v0.1 `~/.dolgorae` state separately (zero automatic v0.1-to-v2 migration; `v0.2.0` `state.db` migrates `v1 -> v8` in place), install checksum-verified `v0.2.1` to `~/.local/bin/dolgorae`, replace `~/.agents/skills/use-dolgorae` with single-file `SKILL.md` (plus Claude symlink), and verify `dolgorae version --json` under Host Upgrade #1. `direct` UTM macOS VM guest verification passed (`2026-12-30`, `5/5` cases + verified zero-drift cleanup, `payload_tree_sha256: 6aac73274250...`: official `v0.1.3`/`v0.2.0` fail-closed `degraded`, checksum-verified `v0.2.1` binary ignoring `._dolgorae` + single-file `SKILL.md` replacing stale v0.1 `references/*.md` + Claude symlink across 4-host `.v13`/`.v29`, and isolated `version --json` + 5-driver `driver list --json` smoke); pre-`v0.1.25` managed `release-acceptance`, Host Upgrade #1, and manual four-host skill behavior checks remain `unverified`.
- **Breaking (`Haeryong v0.1.1+`):** Raise Aquarium's minimum supported Haeryong floor to official `v0.1.1` (`15f1b43f994461642510cede081d429964d538d1`, archive `5398b5c9...`, outer `SHA256SUMS` `cdde0e12...`, binary `7a99c647...`, `haeryong-loader-v3` `d310fd58...`, `compatibility.json` `26d9166e...` with `companion_skills: [stack-diagram]`, within `0.1.x`, rejecting `<= v0.1.0`, `v0.2.0+`, `1.0.0+`, prereleases, and `+build`) without bumping `.v29`/`.v13` schemas or altering frozen Podway `v3` / `adaptive_*.py` / `aquarium-status` / manifest / hook / `AGENTS.md` files. Align contracts, setup skills, canonical/public/legal docs, and `haeryong-adoption` VM recipes/fixtures/scenarios to upstream `EPIC-015` headless-only operation (**Gul** `v0.1.1` owns interactive UI and external Tailscale exposure; `Haeryong Companion.app`, embedded trusted web UI, Browser Connect pairing `auth pairings|approve|reject|pair`, and 5 legacy config keys retired), HMAC loopback `haeryong auth connect [new]`, atomic SQLite schema revision `36` migration (`0600` pre-migration snapshot, unverified downgrade restore), read-only `haeryong context refs --json`, `use-haeryong` `v1.4.1` (`9b5bcbe7...`, `24,910` B total / `24,555` B body triggering report-only `exceeds_24000_bytes: true` advisory), and non-auto-registered opt-in `manager-mcp`. Existing `v0.1.0` operators must verify Gul `v0.1.1` (if using interactive UI/remote access), take a verified prior-binary backup, stop the old service, replace `~/.local/bin/haeryong` and `~/.agents/skills/use-haeryong` (plus Claude symlink), install/start `v0.1.1` (schema rev `36`), and reconnect CLI via `haeryong auth connect` under Host Upgrade #1. `direct` UTM macOS VM guest verification passed (`2026-12-30`, `5/5` cases + verified zero-drift cleanup, unified `payload_tree_sha256: 3cb07139fdfadfd0519b6b4eda89c5e40b273cd10f255bc943f5db759230c4c6`); pre-`v0.1.25` managed UTM macOS VM `haeryong-adoption` (`v0.1.1`) / `release-acceptance`, Host Upgrade #1, and manual four-host skill behavior checks remain `unverified`.
- **Breaking (`Sanho v0.2.11+`):** Raise Aquarium's minimum supported Sanho floor to official `v0.2.11` (`c47693f737e9a0b6787519d662120676f6c84752`, tag `17b283c3b7cb198f9283f691de9ce01440ec2ffd`, Go `>= 1.27.0` source release, source tarball `f5489cd2...`, built arm64 Mach-O binary `40f3fe61...`, 5-file `use-sanho` tree `7b2c928865c34ffbf43267737b11bd0040fec173`, within `0.2.x`, rejecting `<= v0.2.10`, `v0.3.0+`, `1.0.0+`, prereleases, `+build`, and leading zeros) without bumping `.v29`/`.v13` schemas, `CANONICAL_TRUSTED_SKILLS` (21), `SANHO_SKILL_FILES` (5), or altering frozen Podway `v3` / `adaptive_*.py` / `aquarium-status` / manifest / hook / `AGENTS.md` files. Align `verify_sanho_compatibility.py`, setup references, canonical/public/legal docs, and `docs/ops/release-policy.md` for `-C`/`--directory` worktree targeting, `sanho version --contract --json` (`observation_reads_hardened: true`, 7 reads, 18 errors), poll-safe `status`/`preview`/`state` reads with additive `siblings_status`, mutually exclusive `sync` mode flag refusals (`invalid_arguments`), docs-scoped external filter admission in `sync --inspect` (neutralizing unrelated filters outside `docs/`), `init` author email precedence, and hardened offline `log`/`show` (`--no-show-signature`, `--no-lazy-fetch`). Existing `v0.2.10` operators must upgrade via `go install github.com/irootkernel/sanho/cmd/sanho@v0.2.11` (Go `>= 1.27`), replace `~/.agents/skills/use-sanho` (plus Claude symlink), and verify `sanho doctor --json` under Host Upgrade #1 (zero workspace schema migration within `v0.2`). Local `make test-sanho-compat` (`14/14`) and `direct` UTM macOS VM guest verification (`5/5` + zero-drift cleanup, unified `payload_tree_sha256: 5c129ded3932...`) passed; pre-`v0.1.25` managed `release-acceptance`, Host Upgrade #1, and manual four-host skill behavior checks remain `unverified`.
- **Breaking (`Gaori v0.2.1+`):** Raise Aquarium's minimum supported Gaori floor to official `v0.2.1` (`d87bbfe98b5cf6ecbaa8d84e0f78a41ad3b6fd16`, tag `0a0cbc62dcf999179a62be63cfa7cb7eb9891233`, Go `>= 1.27.1` source release, source archive `1aa9ebb9...`, built arm64 Mach-O binary `9875d204...`, 8-file `use-gaori` tree `1965ac6c...` adding `references/read-json.md`, 1-file `use-gaori-status` tree `914fad9b...`, within `0.2.x`, rejecting `<= v0.1.x`, `v0.2.0`, `v0.3.0+`, `1.0.0+`, prereleases, `+build`, and leading zeros) and expand `GAORI_SKILL_FILES` (`7 -> 8`) without bumping `.v29`/`.v13` schemas, `CANONICAL_TRUSTED_SKILLS` (21), or altering frozen Podway `v3` / `adaptive_*.py` / `aquarium-status` / manifest / hook / `AGENTS.md` files. Align `verify_gaori_compatibility.py`, plugin references (`seven reference files`), canonical/public/legal docs, and `docs/ops/release-policy.md` for full 9-command `gaori.<document>/v1` + 14-code `gaori.error/v1` cutover, `capabilities: ["context_refs"]`, correlation `context_refs` (`AQUARIUM_CONTEXT` stripped by `gaori mcp`) and bounded `run_ref`, `gaori-status.v1` atomic publication with `attempt_id` and `excerpt_sha256`, non-authoritative `<command-id>.running.json` (never polled by coding agents), scoped `excerpts/<command-id>-<failure-id>.log`, `runs list` pagination, `excerpt --summary` 64 KiB cap, and `clean --scope`. Existing `v0.1.20` operators must upgrade via `GOBIN="$HOME/.local/bin" go install github.com/irootkernel/gaori@v0.2.1` (Go `>= 1.27.1`), remove any shadowing `~/go/bin/gaori` after verifying `~/.local/bin/gaori version --json`, replace `~/.agents/skills/use-gaori` (8 files) and `~/.agents/skills/use-gaori-status` (1 file) plus Claude symlinks, and restart long-lived `gaori mcp` servers under Host Upgrade #1 (zero legacy `.gaori/runs/` migration needed). Local `make test-gaori-compat` (`11/11`) and `direct` UTM macOS VM guest verification (`5/5` + zero-drift cleanup, unified `payload_tree_sha256: 312095955b0e...`) passed; pre-`v0.1.25` managed `release-acceptance`, Host Upgrade #1, and manual four-host skill behavior checks remain `unverified`.
- **Breaking (`Gul v0.1.1+`):** Adopt official `irootkernel/gul` `v0.1.1` (`3d7200a5df1ac3c71c6a7a5f75c3d1bb53e34f7b`, annotated tag `7d7e915f504098285957dd35e9d80f3ddf27d95f`, root tree `a5543ddb4ecb1da7ccaf9a0dea4f5ebf3de852b9`, `go1.27.1`, archive `gul-v0.1.1-aarch64-apple-darwin.tar.gz` SHA-256 `c0762274...`, sidecar `57f1f418...`, `package-manifest.json` `gul.app-package/v1` `40af876a...`, `Info.plist` `76bf9ace...`, ad-hoc-signed `arm64` Mach-O `Gul.app/Contents/MacOS/gul` `5a6eeb63...`, no Apple Developer notarization) and raise the minimum supported Gul floor to `v0.1.1` within `0.1.x` (rejecting `<= v0.1.0`, `v0.2.0+`, `1.0.0+`, prereleases, and `+build`) as a downstream Cockpit consumer / catalog entry (`TASK-356`, zero paired skills `not_applicable`, zero MCP, zero `.gul/` config; Wave 4B `tool-catalog-v1` schema fixture minimum raised to `"0.1.1"`). Preserve pre-`v0.1.25` boundaries with zero edits to `inspect_tools.py` (`.v29`), `inspect_global_tools.py` (`.v13`, `19` components), `inspect_versions.py` (`19` components), closed 9-tool `audit_tool_adoption.py`, `CANONICAL_TRUSTED_SKILLS` (`21`), or frozen Podway `v3` / `adaptive_*.py` / `aquarium-status` / manifest / hook / `SKILL.md` / `AGENTS.md` files. Align `tool-catalog.md`, `tool-integrations.md`, `release-policy.md`, `docs/todo/README.md`, `TESTING.md`, `docs/architecture/`, `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md` for `Aquarium interface set v1` (`I1`–`I7`, `I6 v2` Gate K10 Branch B for headless `haeryong v0.1.1` with Mac-local-only `/wiki` `403`, `INIT-07` memory-only 1-hop correlation), `gul [serve|launchd-plist|diagnose]` (`gul.diagnose/v1`; no `gul version --json`), SQLite schema `v24` (`0600` `.gul-migration-v*.sqlite` pre-migration backup), and breaking `v0.1.0 -> v0.1.1` Host Upgrade #1 steps (LaunchAgent unload/reload without stopping `dolgorae serve`, backup, checksum/manifest-verified `Gul.app` replacement ignoring `6` benign `._*` AppleDouble entries, `gul diagnose --json`, official `sorage v0.2.0` digest re-pin, and Haeryong `v0.1.1` `shell_origins`). Disposable `/private/tmp` official `v0.1.1` archive verification, isolated `gul diagnose --json`, negative `gul version --json`, and cleanup passed, and `direct` UTM macOS VM guest verification passed (`5/5` cases + verified zero-drift cleanup, guest macOS `27.0.1` `arm64`, unified `payload_tree_sha256: b1fdb0a43e62...`: live headless `gul serve` / `diagnose --json` `ok: true` / HTTPS `200` / `SIGTERM` port release, isolated `launchd-plist` `Umask 0o77`, real `v0.1.0 -> v0.1.1` SQLite `user_version: 23 -> 24` upgrade with `0600` `.gul-migration-v23-*.sqlite` backup, and 4-host `.v13`/`.v29`/`inspect_versions.py --offline` checks); pre-`v0.1.25` managed `release-acceptance` (no dedicated managed VM suite; `direct` evidence does not substitute for a managed Job), Host Upgrade #1, live macOS desktop GUI / WKWebView / Tailscale Serve execution, and manual four-host skill behavior checks remain `unverified`.

### Fixed

- Repair `test-prepare` Ruff drift across existing (`audit_tool_adoption.py`) and previously omitted Python files (`adaptive_roles.py`, `fake_podway.py`) and bound `run_prepared.py`'s `mise` selection preflight with a 30-second timeout and owned-child termination/reaping (`DF-009`).
- Harden `plugins/aquarium/hooks/task_commit_gate.py` (`DF-002` Phase 1) with bounded recursive subshell `-c`/`eval` denial and redirection-safe roadmap-repo post-`commit` option/pathspec denial while preserving heredocs, `-uno`/`-mnote`, and non-roadmap repos.
- Implement signal-safe VM observation child teardown (distinguishing read-only vs. mutating calls) and bounded macOS Darwin zombie-group `killpg` `EPERM` verification in `tests/vm/host_wrapper.py`, closing `DF-003` and `DF-008`.

### Removed

- Retire standalone legacy Markdown files `plugins/aquarium/references/formal-agent-orchestration-v1.md` and `plugins/aquarium/references/ordinary-agent-orchestration-v2.md` (preserving inline retained-continuation obligations in `native-agent-mappings.md` and `ordinary-agent-orchestration.md`) and clean untracked orphan `plugins/aquarium/tools/aquarium-dev/__pycache__/`.

## v0.1.24 - 2026-12-14

### Added

- Add `$aquarium:setup` to coordinate `dev-setup`, `docs-setup`, and `test-setup` with preserved approvals, project-local `mise` toolchain guidance, scoped global `mise` setup, and setup-status tracking.
- Add Make-owned test stages across languages while preserving existing Bun adapters, root TypeScript lockfile checks, nested module scoping, and guards against implicit dependency installation.
- Add `$aquarium:document-update` for scoped canonical documentation and directory guide maintenance without requiring a roadmap task.
- Add role-aware Procedure v3 foundations with optional role slots, independent review and Writer controls, current Action skill and evidence context, verification-evidence reuse, and standalone role operation helpers.
- Add implicit `$aquarium:herdr-review-repeat` for standalone iterative evidence-backed consensus dialogue on a retained Herdr reviewer pane in `staged` follow-up or read-only discussion modes.
- Add user-global `herdr-zcode` (`>= v0.2.0`) and `use-herdr-zcode` setup in `dev-setup-global`, `$aquarium:version` reporting, and `dev-setup` diagnostics alongside upstream `herdr-core` (`hc`).
- Add single-repository four-host plugin support from `irootkernel/aquarium` for Antigravity (AGY, primary), Claude Code, Codex, and ZCode (`0.18.0`), including per-host manifests, marketplace catalogs, host-scoped inspectors, and Claude Code role definitions.
- Add isolated per-host `PreToolUse` commit-gate hooks across AGY (emitting compact `stdout` JSON denials with exit `0`), Claude Code, Codex, and ZCode.
- Add optional Haeryong (`>= v0.1.0` within `v0.1.x`, headless primary with `arm64` Mach-O executable checks before service probes) and `caru-ini/stack-diagram` (`>= v0.8.0`) support across `dev-setup-global`, `dev-setup`, `dev-setup-bundle` `v2`, and `$aquarium:version`.
- Add explicit-authorization Haeryong and `$stack-diagram` authoring across eight workflow skills (Coordinator-only in `epic-squad`, post-Group in `war-room`, non-AI draft default, non-blocking fallback), with live Haeryong `v0.1.1+` unverified until upstream release.
- Add explicit four-host skill `$aquarium:tool-adoption` with a read-only ecosystem auditor across Aquarium's nine `irootkernel/*` tools, five operating modes, a fail-closed source-repository guard, and non-breaking Podway v3 stage composition.
- Add shared Sorage collaboration rules and explicit-authorization cross-project Exchange hooks across workflows (Coordinator-only in `epic-squad`), enforcing self-handoff refusal, Vault path boundaries, atomic claim revocation, and outside-Vault Exchange working bodies.

### Changed

- **Breaking (`aquarium:setup`):** Existing projects must explicitly adopt the `aquarium:setup` contract, prepare `mise` and project runtimes separately, and apply any required approved `aquarium-status` runtime update.
- **Breaking (Mulgae `v0.1.28+`):** Require Mulgae `v0.1.28+` and matching `use-mulgae`, failing closed on retired `cursor`, `codex`, and `agy` providers (`config_provider_retired`, `retired_provider_artifact`) while keeping `mulgae clean` usable.
- **Breaking (Mulgae `v0.1.28+` migration):** Existing users must manually update `.mulgae/config.yaml`, run `mulgae init --refresh-local`, and provide host `herdr-zcode` (`>= v0.2.0`), `herdr-core` (`hc`), and ZCode Desktop `>= 3.18.2` for ZCode reviews, or Grok CLI `>= 1.0.89` (up from `1.0.34`) and `hc` for Grok reviews.
- Default new Mulgae projects to ZCode (`GLM-5.4` at `max`) and Grok (`grok-4.7` at `high` reasoning instead of `medium`), dropping Codex as a new-project default.
- **Breaking (Herdr Core `hc`):** Share Herdr TUI and Core (`hc`) selection and recovery across `herdr-review`, `herdr-review-repeat`, and profiled `epic-squad` roles, defaulting TUI callers to TUI and external callers to Core while holding on mismatches.
- **Breaking (Herdr Core `hc` migration):** Shared role and Channel handle consumers must adopt upstream `hc` and updated helpers (retained TUI records stay compatible), with explicit `herdr-zcode` profiles scoped to approved `epic-squad` read-only Support Operators.
- **Breaking (Podway `v0.2.20+`):** Require Apple Silicon Podway `v0.2.20+` with `use-podway` and `create-podway-procedure` pinned to `v0.2.20` across four hosts independently of the installed Podway CLI version (`v0.2.20` or later), switching workflows to Store 18, contract generation 2, and Procedure v3 Bases with Execution Group v1.
- **Breaking (Podway `v0.2.20+` migration):** Settle active sessions with their original writer first (Store 1–17 is refused without automatic migration, so `v0.1.23` users settle once), reset history only with separate approval, and apply managed v3 pairs via `dev-setup`.
- Cut over managed workflows and `epic-handler`/`epic-squad` Goal and Validation packages to Procedure v3, holding Markdown `plan-handoff` on v3 defaults while preserving `plan-only`, Base approvals, and review budgets, and requiring adopted bindings to regenerate.
- Run native-only `epic-squad` executions on the dedicated Procedure v3 Squad packages without requiring a Sorage Channel, coordinate mixed Herdr teams over Sorage Channel, and continue explicit Podway opt-outs through the ordinary non-Podway workflow.
- Adopt Podway `XREFS` (`--context-ref`, `AQUARIUM_CONTEXT`, write-free `context show`) and opt-in `DIRWS` standalone directory workspaces (`--workspace`) with outside-`.git` and symlink-leaf guards while keeping `workspace remove` `$use-podway`-only.
- **Breaking (Sorage `v0.1.6+`):** Require Apple Silicon Sorage `v0.1.6+` (`v0.1.x`), all three same-release skills (`use-sorage`, `start-exchange`, `join-exchange`), and the 59-tool MCP surface (35 M9, 24 Exchange), raising the `epic-squad` Channel floor to `v0.1.6+`.
- **Breaking (Sorage `v0.1.6+` migration):** Before this one-way upgrade from `v0.1.4` (`schema 12`) or `v0.1.5` (`schema 16`) to `v0.1.6` (`schema 17`, `format 5`), stop active writers, disable built-in scheduling and remote push, confirm `compatible` via the retained prior binary's `sorage preflight --json`, and complete a matching-prior-binary backup, `backup verify`, and separate restore drill into an empty home and Vault.
- After installing Sorage `v0.1.6` and all three skills, require `sorage preflight --json` to report `upgrade_required`, run the separately approved `sorage backup run --as-user` migration, confirm `compatible` `preflight`, `doctor`, `backup verify`, and `vault verify`, and reconnect MCP.
- Rollback from Sorage `v0.1.6` requires restoring the prior backup with its matching binary into a fresh home and Vault, followed by `project bind` and `exchange material-revalidate` on restored homes supporting Exchange (`schema >= 16`, `v0.1.5+`).
- In Plan Mode, Codex admits read-only Sorage MCP calls and declines writes, Claude Code self-declines writes, ZCode blocks both non-interactively, and interactive AGY Plan Mode stays unverified (never rely on headless bypass flags for writes).
- **Breaking (Four-host single-repo cutover):** Legacy `aquarium-for-*` and manual `v0.1.23` AGY users must uninstall the old plugin and marketplace, remove orphans like `~/.zcode/cli/plugins/marketplaces/aquarium-for-glm/`, and install fresh from `irootkernel/aquarium`.
- **Breaking (Codex hook re-trust):** Codex users must complete a one-time hook re-trust transition for the relocated Codex `PreToolUse` hook configuration.
- Enforce three-class host-neutral skill invocation gating with skill bodies under 24,000 bytes (retaining `disable-model-invocation: true`, with ZCode `0.18.0`'s ignored enforcement accepted as a host limitation) and fail closed on host manifest mismatches.
- Update `dev-setup-global` by adding AGY companions (`agy-fast` preserving `rules/AGENTS.local.md`, `gemini-frontend-design`/`demolab`), moving backups to `~/.aquarium/backups/`, unifying `~/.agents/skills/humanize-korean`, and symlinking `$CLAUDE_CONFIG_DIR/skills/`.
- Align per-host MCP and hook handling across AGY lazy-load timeouts, Codex hook preservation, deduplicated Claude Code MCP signatures, and strict ZCode MCP settings with read-only `aquarium-for-glm` orphan diagnostics and Squad-only `$use-herdr-zcode` scoping.
- **Breaking (`.v13`/`.v29` schemas and 19-skill inventory):** Advance inspector schemas to `.v13`/`.v29` and expand trusted global skills to 19, symlinking optional `use-haeryong` and `stack-diagram` in Claude when installed and reporting `not_installed` when absent.
- **Breaking (`aquarium-status` update):** Add `haeryong` and `stack-diagram` to `aquarium-status` scopes, requiring existing users to apply an approved managed `aquarium-status` runtime update before submitting records for those scopes.
- Unify the four-host runtime adapter (`ADR-0015`, amending `ADR-0014`), aligning `epic-handler` and `epic-squad` with Invoke-First AGY defaults, Master-authorized live-catalog `swarm` pinning in single-host `epic-handler`, and same-model-only AGY `swarm` in `epic-squad`.
- Widen supported Gaori releases to `v0.1.20+` through `v0.2.x` across four hosts with backward-compatible I4 observation dual-read and fail-closed error handling without schema bumps, with live Gaori `v0.2.0` unverified until upstream release.
- Default explicit standalone `$aquarium:herdr-review` to `staged` while keeping it report-only and retaining its reviewer pane for optional follow-up, preserving immediate closure for delegated and `task-review` checkpoints.
- Update the `dev-setup` root `AGENTS.md` standard with advisory size-budget diagnostics (`<= 12 KiB` target, `> 16 KiB` warning, `> 20 KiB` truncation hazard), immutable `Project Configuration` checks, goal-first reporting, and `docs/ops/release-policy.md`.
- Support Haepari `v0.1.1` in managed VM verification (requiring an absolute `HAEPARI_HOME` and preserving Job verdicts on partial exports), default VM runs to `AQUARIUM_GUEST_HOST=agy`, and align `release-handler` with four-host manifest checks.

### Fixed

- Prevent dynamic Python loaders across plugin inspection, `goal-evaluator`, and shared adaptive helpers from writing `__pycache__/*.pyc` bytecode files into installed read-only skill trees when scripts run without `-B`.

### Removed

- Remove Grok as an Aquarium plugin host (Mulgae's external Grok review provider remains supported) and retire legacy `irootkernel/aquarium-for-claude`, `irootkernel/aquarium-for-glm`, and `irootkernel/aquarium-for-grok` repositories with zero mirrors or sync redirects.
- Remove the legacy shared `PreToolUse` hook definition in favor of isolated per-host hook configurations.
- Remove legacy Podway v2 managed procedures and v2 reusable Squad and Task bindings, superseded by Procedure v3 Base and Execution Group v1 pairs.

## v0.1.23 - 2026-11-16

### Added

- Add `aquarium:version` to compare the current plugin and supported tools with official GitHub releases, with offline reporting and explicit unknown versions.

- Add an Aquarium-owned Python environment managed by `dev-setup-global` for reuse across projects without changing project environments or global Python packages; existing users must prepare `aquarium-python` once after updating.

### Fixed

- Accept Sanho doctor informational checks without misclassifying a valid response as an invalid contract, and reject unsupported severity values.
- Verify Ouroboros Codex assets against the selected package's native installation output, including sibling-link rewriting, while retaining raw package provenance for legacy shared skills.

### Changed

- Require Podway v0.2.17 or newer and its release-pinned skill, use atomic criterion batches and verified commit-bound successor observations, and refresh after replay or uncertain submission. Existing v0.2.16 workspaces need original-writer settlement and an explicitly approved fresh-runtime reset; their history is not migrated.

- Guide Task, Epic and Squad verification through existing Haepari adapters when repository policy requires a shared VM, preserving original Job recovery, independent cleanup and reuse of applicable Task evidence.

- Require Mulgae v0.1.27 or newer and its complete matching `use-mulgae` skill. CLI and MCP live reviews use native capacity-one `mulgae-review` (`advisory-lock/v1`) coordination in the selected private `HAEPARI_HOME`, including read-only `HAEPARI_LOCK_GRANT` borrowing, without an outer Aquarium wrapper. Retire the v0.1.26 report-based `answer_omitted` override for new runs and preserve historical records. Existing users must update the CLI and skill and provide a reachable `HAEPARI_HOME` with `mulgae-review` for live reviews.

- Require stable Sorage v0.1.4 or newer in the v0.1.x line and its complete matching skill. Keep requested communication available in Plan Mode without per-tool approval overrides, reconnect MCP after updating, and distinguish compatible v0.1.3 updates from older-storage migrations.

- Require Gaori v0.1.20 or newer in the v0.1.x line and its matching skills; use complete-log analysis whose memory grows with log size, retain native evidence limits, and add an isolated compatibility target. Existing users must update from earlier versions.

- Require Sanho v0.2.10 or newer in the v0.2.x line; existing users must update the CLI and verify the matching `use-sanho` skill. Guide conditional inspection and recovery through that skill, and keep retirement of removed development-channel integration separate from ordinary setup.

- Apply new-feature design documents within the requested scope for working-tree review and final content acceptance without a separate diff-application approval. New Design sessions require the updated managed Procedure; finish active sessions under their retained contract before upgrading. Provider, clipboard and commit authority remain separate.

- Add a bounded installed `release-handler` plan-readiness startup check to managed release acceptance and a separate managed `release-orchestration` suite for full feature verification.
- Require bounded Executor delivery and independent plan, QA-readiness, publication-readiness and publication-completion assessments in `release-handler`, including QA-neutral eligibility before equivalence approval, repository-defined gate order, post-hook commit binding, original publication and VM cleanup evidence, and same-Job recovery; finish active releases with their installed workflow before updating.

### Removed

- Remove the `aquarium-dev` MCP server and shared runtime in favor of VM artifacts built directly from committed source; existing users must settle channel consumers and explicitly approve legacy runtime removal.

## v0.1.22 - 2026-11-04

### Added

- Add explicitly invoked native `epic-squad` collaboration with independent planning and result assessments, scoped corrections and recovery, and exact commit handoffs.
- Add optional Haepari v0.1.0 setup, covering its verified CLI, complete `use-haepari` skill and readiness checks for the shared controller and VM resource; an existing managed status runtime is diagnosed `outdated` and needs its routine approval-based update before the next repository setup.
- Add Haepari-managed VM suites through `make test-vm-host`, including release acceptance with sealed Podway v0.2.16 inputs, preserved baseline evidence, fresh generation-2 Task/Epic startup checks, approved status-runtime updates and verified cleanup that retains the upgraded test installation.

### Changed

- Require Mulgae v0.1.26 and its matching skill, align command v23, Doctor v7 and preflight v11, support Cursor and AGY, and automatically assess Task/Epic completion criteria through native requirements with receipt-bound results and explicit owner-report evidence when native answers are omitted; existing users must update the CLI and skill while configured provider policy and Config v5 remain intact.
- Require Sorage v0.1.3 and its complete matching skill, use native zero-write preflight and the verified one-way storage upgrade, and support explicit Handoff/Memo/Channel operations with optional global or repository-local MCP and bundle configuration; existing users must update the executable, skill and storage before dependent operations.
- Support explicit CLI/model profiles for `epic-squad` roles through Herdr, including same-CLI and mixed native teams, with original assessment settings preserved through recovery and commit handoffs.
- Require cleanup ownership and handoffs for retained disposable build/test artifacts across Task, Epic, Squad, validation, diagnosis, release checks and test setup; unresolved cleanup blocks the next Task and successful workflow completion while preserving native evidence and shared caches.
- Require Podway v0.2.16 or newer and its release-pinned skill, retain contract generation 2 and observation v6, support native workspace v3 settings, and require an explicitly approved fresh-runtime reset for incompatible earlier-writer workspaces.

- Run Aquarium's installed release acceptance inside one shared Haepari allocation with the supported Python environment and revision-bound result handoffs, while `release-handler` follows each target repository's declared verification environment.

### Fixed

- Require prospective approval for terminal no-op setup status recording, including the concrete scoped record and its ledger and language-observation effects.

## v0.1.21 - 2026-10-21

### Added

- Add explicit directory `AGENTS.md` adoption and migration through documentation setup, with declared coverage and preserved local guidance; mapping a selected scope reads its ordinary implementation sources, including authentication code, but never credential files.

### Changed

- Maintain affected canonical documents and directory guidance during Task and Epic delivery before review and commit, and add matching discovery and maintenance rules to the root `AGENTS.md` guidance that repository setup proposes.
- Run Task delivery from a declared dossier or the disclosed canonical sources without a dossier waiver or creation-threshold choice; Epic dossier decisions are unchanged.

## v0.1.20 - 2026-10-19

### Added

- Offer useful whole Procedures or fragments after successful use, apply specifically consented reusable source after original finalization with separate commit authority, and prepare seven-entrypoint adaptive guest verification alongside canonical regressions.

- Select and compose work-specific Procedures for Task, Epic Goal, Validation, feature/project/refactor Design and Diagnosis with exact qualification, mapped work and self-contained recovery while preserving review and acceptance authority, including explicitly consented native atomic replacement that preserves running-session history and remaining grants when topology is missing; Podway-backed adaptive helpers require a supported Python environment with PyYAML and `jsonschema`, and existing installed workflows require an authorized compatible update.

- Add a separate guest-side `make test-vm` gate with reusable manual upgrade and Task/Epic startup scenarios, preserving existing state and requiring actual native Executor/Evaluator results for the exact candidate.

### Changed

- Rename workflow roles to Coordinator, Evaluator and Executor, replace `goal-judge` with `goal-evaluator`, and align ordinary v3 reports with adaptive v2 definitions. Existing sources, admitted sessions and historical evidence retain their original contracts; new workflows require an authorized compatible update.

- Replace `independent-review` with `subagent-review` for standalone and workflow reviews without a compatibility alias; existing definitions need an authorized compatible update, and historical review evidence retains its original identity.
- Recommend review routes by work size and complexity, add UI/UX specialists and native Herdr review teams, and preserve goals and complete result handoffs; existing managed workflows need authorized Procedure updates.
- Require Mulgae v0.1.25 and its matching skill, adopt Config v5 and native workspace/index/Git review, retire capture guards and child/replay/compose execution, and stop treating `.mulgaeignore` as an exclusion policy. Existing users need deliberate configuration migration and separately authorized managed-Procedure updates; admitted snapshots and historical reads remain intact.
- Add promoted-evidence v2 for Mulgae live results, preserving source metadata identity and consistency without claiming a content snapshot; retain v1 packages and bind hardening and commit handoffs to the appropriate native evidence.
- Update Task, Goal and Validation Procedures for source evidence and explicitly authorized fresh same-route reviews after terminal failure, preserving pending assessment ordinals and existing findings.

### Fixed

- Remove arbitrary size limits from release-QA records, text fields and evidence while preserving immutable settlement and integrity checks.
- Accept official development candidate identities in the status runtime and preserve them in recorded state, so installed setup can proceed during guest upgrade verification.
- Require Podway-backed workflows to finish and verify session closeout after their final commit or approved no-commit/no-change result, report pending finalization separately, and recover without repeating an existing commit.
- Restore ordinary native workflow startup and recovery without private executor or configuration qualification. Assess coherent Executor delivery with an independent Evaluator, retain formal delegation and historical snapshots, and require authorized managed-Procedure updates with compatible successor sessions.

## v0.1.19 - 2026-10-14

### Added

- Add standalone Herdr Review for staged and committed targets with an explicitly selected fresh reviewer and native recovery.
- Add report-only Goal Judge and bounded Worker guidance, with exact role and evidence preparation and native Codex and Claude delivery bindings.

### Changed

- Require Podway v0.2.14 or newer without a version upper bound, adopt its Direct CLI and release-pinned skill, and preserve incompatible workspace state until an explicitly approved fresh-runtime reset.
- Require Worker candidates and retained report-only Judge assessments across Task, Epic, validation, Design and War-room, preserving negative rework, technical reviews, scoped correction-group commits, delegated Task acceptance and actual document/Epic approval; existing users need separately authorized managed-Procedure updates and compatible qualified successor sessions.
- Bind serialized native assignments to their exact qualified configuration and complete results, reconcile lost Claude feedback acknowledgements before retrying, and preserve admitted Procedure snapshots.
- Replace Orca workflow review with native Herdr Review, require Herdr v0.9.3 or newer on that route, and remove the `orca-review` entrypoint and `orca` route for new checkpoints while preserving custom Procedures, historical route identities, peer evidence and commit handoffs; existing managed Goal and Validation files need authorized updates, and Task files need one before selecting Herdr, with the chosen backup policy.
- Accept test dependencies and standalone Ruff at or above their declared minimum versions.

### Fixed

- Let compatible successor Task, Goal and Validation sessions settle directly verifiable corrections without redundant approval or re-review, preserving usable incident evidence, required independent judgment and mandatory evidence gates after an authorized managed-Procedure update.
- Reject Codex delivery records that omit native history completeness metadata.

## v0.1.18 - 2026-10-04

### Added

- Show declared Go, Rust, Python, TypeScript, and Dart versions per recorded repository; capture them during setup recording and refresh them with an explicit local command.

### Changed

- Standardize Aquarium commit titles and record the responsible skill, Epic, and Task in Git trailers; preserve setup origins through later commits.
- Require Sorage v0.1.2 and its matching `use-sorage` skill for Project Memos, align Project setup commands, and protect existing installations with the upstream format-1 backup and restore preflight before migration.
- Require Mulgae v0.1.24 and Go 1.27.1 for new installs; use native project and request guards, receipt-bound reads, and retained composite evidence through the same-release skill.
- Raise the minimum Gaori version to v0.1.18, require matching skills, verify MCP launch bindings before a run, and report degraded extraction for large logs.
- Require Sanho v0.2.9 or newer in the v0.2.x line and align setup with its sync inspection, structured recovery details, release-matched skill, and Go 1.27 build requirement.
- Require Podway v0.2.12 and the complete `use-podway` skill from its release commit; bind the compatibility gate to matching v0.2.12 CLI and daemon artifacts.
- Use AGENTS.md as the sole repository-managed root agent guidance file, migrating existing CLAUDE.md rules before removing that file.
- Continue an executing Epic request through feature dossier design in the same conversation when its execution SOT needs one, then hand off the updated Epic for a new delivery conversation.
- Replace the bundle setup manifest with v2 target-specific MCP scope, Sorage Project slug, and Mulgae artist intent.
- Run Independent Review through three fresh Codex subagents as a standalone or selected Task, Epic, and validation route; retire the single-subagent native Codex route for new checkpoints while preserving existing Procedure snapshots.

### Fixed

- Allow release QA confirmation to use fresh isolated fixture paths and the corrected candidate SHA while preserving the retained scenario inventory.
- Prevent repository-configured Git filters from running during Independent Review target and worktree inspection.
- Fix aquarium-dev installation with uv-managed standalone Python.
- Use worktree observation to admit managed Podway sessions without polling global daemon readiness; keep service checks in setup and diagnosis.
- Continue approved Epic delivery through Task implementation, review, commits, and internal validation, then request one overall user acceptance before final closeout; existing managed Goal and Validation files require an authorized update.

- Check the selected Procedure review route before execution and align review waiting, recovery, candidate staging, and tool handoffs with their native contracts.
- Preserve current blocker authority, plan handoff evidence, and remediation order across Task, Goal, and Validation Procedures.
- Align Task closeout records, dossier settlement, final prose review, and commit authority across delivery and validation.
- Support first-release QA, retain active Design Gate evidence, and recover publication after a verified remote-main advance with repository-specific release titles. Existing QA records require a new authorized full pass before confirmation.
- Keep setup resources inside the installed plugin, compare complete upstream skill trees, and align lookup, installer, timeout, and Sorage Project setup contracts.
- Separate QA verdicts from operation failures, define design-document delivery and diagnostic no-work outcomes, and allow status history removal after a recorded path is replaced.
- Load the Aquarium development MCP server through the supported plugin declaration.
- Carry all static-review restrictions into Orca reviewer dispatches and require explicit authority for upstream PM draft files and clipboard replacement.

## v0.1.17 - 2026-09-23

### Added

- Add a private production setup ledger and managed `aquarium-status` reporter with independent freshness, exactly-once setup recording, record-only retry, and revision-bound explicit removal.

### Changed

- Let Task, Epic, and cold-validation workflows select Mulgae, Orca, a fresh native Codex subagent, or an explicit delegated-review waiver while preserving provider continuity, route-specific evidence through Task closeout and commit handoff, and bounded remediation.
- Let Task, Epic, and validation workflows use a complete composite execution SOT when no dossier is declared and the user explicitly waives it, with a separate dossier recommendation before the final waiver for larger work.
- Require Podway v0.2.11 and its pinned `use-podway` skill; run the configured compatibility gate during release preparation or on explicit request.
- Raise the minimum supported Mulgae version to v0.1.23, accept later stable releases without an upper version bound when they preserve the minimum machine contracts, and support v0.1.23 Grok policy and provider protocol behavior.
- Configure new Mulgae projects by default with ZCode, Grok, and Codex, route the six default roles to ZCode, pin the Grok and Codex review models, and verify the effective provider and role selection before repository setup completes.
- Accept stable Humanizer, im-not-ai, and Ouroboros releases above their minimum supported versions, use each skill's upstream default installation location, reject duplicate skills visible to the same Codex home, and remove Dolgorae's dedicated release-verification path from global setup.

### Fixed

- Bound Task, Epic, and cold-validation convergence to three precisely scoped work-unit assessments plus one correction-only remediation confirmation, then require one-shot user authority for each later correction and confirmation.
- Require the executing agent to load the release-matched Gaori or Mulgae skill, preserve one native operation while waiting, and consume the applicable minimum machine-response contracts.
- Let an approved Epic execution envelope authorize each planned member Task's normal completion commit after final Goal acceptance, without repeating the commit question or weakening exact release-note and publication approval boundaries.
- Keep commit and amend requests within their approved scope and preserve existing check authority.

## v0.1.16 - 2026-09-16

### Added

- Add intent-aware Task, Goal, and Epic completion reviews that classify every requirement as met, unmet, unverified, or not applicable from all accepted Mulgae role reports, preserve the evidence through the final decision, and block approval when criteria or finding totals are inconsistent.
- Add an explicitly invoked, report-only Mulgae Review entrypoint for exact change targets and named Task or Epic completion candidates.

### Changed

- Raise the minimum Sanho version to v0.2.8, adopt its conflicted-sync content-retention fix, and install and verify the complete five-file `use-sanho` skill tree.
- Raise the minimum Gaori version to v0.1.17, accept its simplified version JSON without commit identity, and install and verify the complete seven-file `use-gaori` skill tree.
- Raise the minimum Mulgae version to v0.1.21, consume command-result v8, recover retained failed reviews, handle provider rate limits by stage, and restrict automatic initialization to ZCode.
- Require explicit `Contract:` and `Profile:` fields for `TESTING.md` enrollment; repositories using prose-only enrollment must add both fields.
- Inspect Codex MCP registration and Dolgorae release identity from structured authorities instead of diagnostic prose, while accepting ordinary release-note Markdown around the declared executable digest.
- Keep Orca change reviews proportional to the target: focus findings on concrete current defects, follow only plausible affected paths, and stop without auditing unrelated or pre-existing issues; style preferences, speculative risks, and verification gaps do not block approval by themselves.
- Carry the shared Review Brief through Orca dispatch and result handling, and document explicitly selected native Codex subagent reviews as report-only host operations rather than Aquarium-managed backends.
- Disable Dolgorae-based Independent Review before setup or source transmission, require explicit selection of a native Codex or Orca alternative, and make Dolgorae optional for common production readiness.
- Let managed Podway Procedures settle historical Low findings from current local verification without repeating provider reviews solely to reduce a past Low count.
- Separate Podway native Procedure validity from Aquarium handler compatibility during repository setup while preserving same-ID customizations and immutable active-session snapshots.
- Replace the deprecated Aquarium for Kimi edition link with Aquarium for Grok.
- Require Sorage v0.1.1 or later and route explicitly requested broker operations through its paired skill, including Review Note and bounded event-timeline reads; run `$aquarium:dev-setup-global` to update a v0.1.0 CLI and same-tag skill.
- Require an explicit Sorage Project setup request and root `.sorage/` ignore rule while preserving separate listing and mutation approvals, remove automatic session-start and pre-task discovery, and tell repositories configured by earlier Aquarium versions to add the root rule when missing and rerun `$aquarium:dev-setup`.

### Fixed

- Allow Orca reviewers to write Git-ignored runtime files without warnings or extra checks, separate target findings from operational deviations, and withhold technical verdicts when review trust cannot be established.
- Keep Aquarium plugin installation and update requests in the host plugin-management flow without loading `dev-setup-global` or running global tool diagnostics.
- Recognize and install `humanize-korean` under `~/.agents/skills/` regardless of `CODEX_HOME`.

## v0.1.15 - 2026-09-08

### Added

- Add optional Sorage v0.1.x setup with exact-release CLI and paired-skill diagnosis, approved repository registration, derived-marker ignore safety, and bundle support.
- Add `dev-setup-global` for user-global CLI, skill, service, and MCP diagnosis and updates, including independent Ouroboros installation and readiness checks for each Codex home.

### Changed

- Raise the minimum Dolgorae version to v0.1.2 with machine envelope v2, same-release `use-dolgorae`, and global Codex Profiles, delegating reviews and Specialist Engagements to the upstream skill without Aquarium-only deadline or artifact limits.
- Replace the `aquarium-dev` skill with bundled MCP tools and a shared CLI, installed and updated explicitly through `dev-setup-global` while preserving stable Git-hook entrypoints, development-channel approvals, and runtime diagnosis isolated from caller modules.
- Raise the minimum Podway runtime to v0.2.9 with successful UUID-fenced workspace-removal replay, and pin `use-podway` independently to `9014225982e4c316237e0d6e35052414d2dbc770` for context recovery and independent Codex goal coordination.
- Raise the minimum Mulgae version to v0.1.19, consume command-result v6, and keep exact composite recovery within its original review round.
- Delegate Gaori and Mulgae asynchronous lifecycles to their upstream skills while assessing execution completion, evidence quality, and approval separately.
- Raise the minimum Gaori version to v0.1.16 with asynchronous timing queries, independent diagnosis of optional `use-gaori-status`, and Experimental Dart and Patrol parser selection from verified commands.
- Make `dev-setup` diagnose repository configuration and reorganize agent guidance around seven core behaviors, trusting canonical global skills while preserving project constraints and explicit limits on setup or guidance changes.
- Keep setup bundle v1 compatible while preparing global components once and configuring repositories in target order.

### Fixed

- Schedule new-project test setup after executable product behavior exists and stop setup when implementation prerequisites are missing.
- Make `test-setup` inspection accept equivalent command syntax and `TESTING.md` declarations, respect Make variable assignment timing, and report uncertainty only for behavior it cannot establish.
- Allow all Orca reviewers to write review files outside the current worktree while preserving worktree and Git protections.
- Make `post-commit` hooks wait for development-build request admission, preserve queued requests and visible failures when workers cannot start, and support migration of legacy hooks through approved re-enrollment.
- Bind release QA confirmation verdicts to immutable admitted evidence, revalidate terminal results on exact retries, reject invalid submissions, and recover interrupted settlement without reopening the single permitted attempt.

## v0.1.14 - 2026-09-04

### Added

- Add the production-isolated `aquarium-dev` channel for clean local-main artifacts, with explicit enrollment, immutable generations under `~/.aquarium-dev`, the caller's environment, per-tool foreground fallback, and fail-closed managed services.
- Add official Dolgorae v0.1.1 support as the minimum Apple Silicon runtime for setup diagnosis and checksum-bound Independent Review, while accepting compatible stable v0.1.x releases.
- Add exact-upstream Humanizer and im-not-ai installation, inspection, bundle selection, and opt-in English and Korean repository guidance.

### Changed

- Require execution dossiers only for epics with at least three member tasks or three requirement-bearing canonical documents, and retain shared dossiers until the final consumer closes.
- Raise the minimum supported Podway version to v0.2.8, adopt named-mode daemon readiness v3, qualify managed Procedures and fenced workspace removal against the official artifact, and require explicit authorization for runtime-mode changes.
- Apply one finding-disposition contract across Independent Review, Mulgae, and Orca Review, with mandatory correction and re-review for Medium-or-higher issues and explicit dispositions for Low issues.

### Fixed

- Pin roadmap commit authors and committers to repository-local or worktree Git identities instead of falling back to system or global identities.
- Let Orca Review inspect staged changes directly in the registered worktree with the requested native reviewer, while restricting Claude's native output to `~/.claude`.

## v0.1.13 - 2026-08-28

### Removed

- Remove `design-qa` and its Design Gate coupling from design, delivery, and validation workflows.

## v0.1.12 - 2026-08-27

### Added

- Add maintainer documentation for Aquarium's implemented capabilities, architecture, decisions, operations, and implementation guidance.
- Add an isolated official Podway v0.2.6 compatibility gate covering both released binaries, every canonical Procedure, and Aquarium lifecycle seams.

### Changed

- Let Aquarium workflows use native tool capabilities without skill-owned sessions or unsupported orchestration limits.
- Extend docs-setup with governed roadmap and dossier lifecycles, canonical closeout, operations documentation, and conservative role- and lifecycle-vocabulary-aware structural inspection.
- Strengthen release QA and publication recovery with machine-validated frozen scenario records, exact remediation manifests, atomic one-attempt confirmation admission, clean local-main candidates ahead of remote main, resumable full gates, one approved QA-neutral direct child, and v4 ordered publication observation.
- Run Orca reviewers with provider-native auto-approval while enforcing exact repository identity and no-mutation supervision across refs, the index, tracked worktrees, submodules, and untracked content.
- Reauthor the task, goal, validation, design, and war-room Procedures for Podway v0.2.6 with typed checks, CI-aware phase-owned review routing, refined-target verification, fresh evidence handoffs, explicit approval boundaries, and reviewed preservation of valid local customizations.
- Strengthen development setup for Podway v0.2.6, isolated Ouroboros MCP runtimes, and structurally valid but upstream-unverified Deslop installations.

### Fixed

- Fix the Kimi and GLM edition links in the English and Korean project READMEs.

## v0.1.11 - 2026-08-25

### Added

- Add canonical documentation governance and roadmap identity setup with `docs-setup`.
- Add cumulative release notes and a governed `release-handler` lifecycle.

### Changed

- Add Aquarium edition links to the English and Korean project READMEs.
- Keep runtime evidence outside canonical documentation and tracked workflow records.
- Align development setup with Mulgae v0.1.18.
- Make repository guidance prefer durable root-cause solutions and route deferred work through canonical documentation owners.
- Unify independent review targets across staged changes, commits, ranges, roadmap work, and special investigations.

### Fixed

- Fix macOS release QA fixture isolation.
- Fix docs-setup roadmap alias, legacy ID, task status, cross-scope reference, migration record, and preserved-path validation.
- Revalidate Orca provider identity at process start and enforce the exact Git-root boundary.
- Require separate approval before executing release gates.
- Reject noncanonical Mulgae and Go version strings during dev-setup inspection.
- Allow Orca Review to use verified installed launchers safely.
- Allow review target and provider selection to fall back to an explicit conversation when structured UI is unavailable.

## v0.1.10 - 2026-08-23

### Added

- Add supervised Orca review and a common Make and Bun testing contract with evidence-backed legacy waivers.

### Changed

- Namespace Aquarium under the Root Kernel marketplace and refresh its AI Fleet product and distribution identity.
- Strengthen commit gating, tool inspection, consent checks, and bounded review lifecycle settlement.
- Add one-attempt five-cluster confirmation to stop automatic release QA hardening loops.
