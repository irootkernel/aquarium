# Changelog

This file records concise shipped outcomes and the planned next stable release.

## v0.1.24 - Unreleased

### Added

- Add implicit `$aquarium:herdr-review-repeat` for standalone iterative evidence-backed consensus dialogue on a retained Herdr reviewer pane, with `staged` follow-up and read-only discussion modes.
- Add `aquarium:document-update` for scoped canonical documentation and guide maintenance without requiring a roadmap task.
- Add `aquarium:setup` to coordinate one project’s development, documentation and testing setup with preserved approvals, separate outcomes and existing child-owned recording; this breaking change requires existing projects to adopt the setup contract explicitly, prepare mise and project runtimes separately, and apply any required status-runtime update.
- Use Make-owned test stages for new projects across languages, preserve existing Bun adapters, discover product workspace candidates, and guard prepared native tests against implicit runtime or dependency installation; check Bun pins and lockfiles for TypeScript at the root, including Make-owned projects; review nested-only modules in their own scope.
- Add project-local mise toolchain diagnosis and adoption guidance, scoped global mise preparation, and setup-status scope support while preserving project pins and the shared helper Python environment.
- Add optional role slots to Procedure v3 bindings for scoped role selection, independent review, and Writer and support controls.
- Expose current Action context in opted-in Procedure bindings, with due skills and approved original evidence.
- Add a standalone role helper for reserving assignments, attributing complete results, and settling original operations.
- Add user-global `herdr-zcode` (`>= v0.2.0`) CLI and `use-herdr-zcode` paired-skill diagnosis and installation in `dev-setup-global`, `$aquarium:version` reporting, `trusted_global_skills` presence checks, and `dev-setup` Doctor v9 routing for `herdr_zcode_*` gaps alongside upstream `herdr-core` (`hc`) diagnostic boundaries.
- Add optional user-global Haeryong (`>= v0.1.0`, `v0.1.x` native Apple Silicon macOS headless archive primary with optional Companion disclosure, double `SHA256SUMS` + `compatibility.json` + `haeryong version --json` `data.skill_sha256` pairing) and `caru-ini/stack-diagram` (`>= v0.8.0`, exact tag + `inspect_skill_inventory.py` 19-file tree, independent Python 3.9+ / optional Playwright diagnostics) setup in `dev-setup-global`, `$aquarium:version` reporting, opt-in `--include-haeryong` / `--haeryong-profile` read-only repository inspection in `dev-setup`, additive `dev-setup-bundle` `v2` tool tokens, consumer-repository `agents-guidance.md` pre-invocation routing, the shared explicit-authorization authoring contract (`plugins/aquarium/references/haeryong-integration.md`, allowlisting the 8 workflow-owner skills with Coordinator-only `epic-squad` writes, post-Group `war-room` boundary, non-AI `features.drafts` default under `ai.enabled: false`, and non-blocking `$stack-diagram` fallback), and the AGY-primary `haeryong-adoption` UTM macOS VM suite (`6/6` `PASS` on candidate `6a57ede7`; see the [installed TASK-263 observations](tests/vm/README.md#task-263-installed-haeryong-v010-and-stack-diagram-v080-observations)).
- Add explicit Class 1 four-host skill `$aquarium:tool-adoption` (`EPIC-056`, expanding bundled skills from `32` to `33`, Class 1 from `13` to `14`, and Class 1/2 from `26` to `27`) paired with the bundled stdlib-only read-only auditor `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` (`aquarium-tool-adoption-audit/v1`) for adopting newly released versions of Aquarium's closed 9-tool `irootkernel/*` ecosystem catalog inside `irootkernel/aquarium` via a fail-closed Stage 0 source-repository guard, five modes (`execute`, `plan-only`, `register-only`, `audit-only`, `resume`), and non-breaking Podway `v3` Stage 1/2 composition (Stage 1 `new-feature` Roadmap + mandatory temporary Work Dossier registration and Design settlement followed by separately approved same-conversation Stage 2 `epic-handler`/`epic-squad`/`task-handler` delivery with native handler attribution and dossier-deleting closeout; shipped Podway `v3` YAML/JSON assets, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS` (`19`), and `aquarium-status` remain unchanged).

### Changed

- Require Mulgae `v0.1.28` or newer and its complete matching `use-mulgae` skill, aligning `command-result` v26, `doctor` v9, `preflight` v13, `heartbeat` v6, `zcode`/`grok` new-project defaults, and ZCode Desktop `>= 3.18.2`; this breaking change fails closed on retired providers (`cursor`, `codex`, `agy`) with `config_provider_retired` and `retired_provider_artifact` (while keeping `mulgae clean` operational), requiring existing users to update `.mulgae/config.yaml` manually, run `mulgae init --refresh-local`, and provide host `herdr-zcode` and `herdr-core` (`hc`) alongside ZCode Desktop `>= 3.18.2` for ZCode reviews.
- Default explicit standalone `$aquarium:herdr-review` to `staged` while keeping it report-only, and retain its uniquely named reviewer pane for optional follow-up or separate closure; handler-delegated and direct `task-review` checkpoints keep immediate pane closure.
- Update the `dev-setup` root `AGENTS.md` standard with advisory cross-host size-budget diagnostics (`<= 12 KiB` target, `> 16 KiB` refactor warning, `> 20 KiB` truncation hazard), immutable machine-parsed `Project Configuration` key protection, generalized user/language preferences, pre-invocation routing for `epic-squad` and `document-update`, and goal-first user-facing reporting aligned across primary orchestration and setup skills.
- Epic Squad uses dedicated Goal and Validation procedures. New mixed teams require compatible Sorage Channel support for Herdr roles. Native-only and retained runs keep their existing transport, and explicit Podway opt-outs continue through the ordinary Squad workflow.
- Epic Handler uses dedicated v3 Goal and Validation packages with native Task and Epic Evaluators. Regenerate and requalify adopted bindings before switching to the new definitions. Retained sessions continue under their admitted definitions with a compatible original writer, and explicit opt-outs follow the retained Handler route.
- Support Haepari v0.1.1 in managed VM verification, including release-service plan v2, same-release skill verification and verified partial exports that retain the original Job verdict. Set an absolute `HAEPARI_HOME` when invoking the host adapter.
- EPIC-049 shares Herdr TUI/Core runtime selection and same-operation recovery across standalone and delegated Herdr Review, standalone Herdr Review Repeat, and explicitly profiled Epic Squad roles. Verified TUI callers default to TUI, external callers without TUI claims default to a ready Core endpoint, and caller or readiness mismatches hold before dispatch. Core adoption is breaking for consumers of shared role and Channel handles and requires upstream `hc` plus the updated helpers. Retained TUI records stay compatible. Exact `herdr-zcode` profiles with explicit model and effort are limited to approved Epic Squad `Support Operators` doing read-only factual work through the bound Sorage Channel. See the [installed TASK-233 observations and limits](tests/vm/README.md#task-233-installed-herdr-runtime-observations).
- Require stable Podway `v0.2.20` or later on Apple Silicon macOS (`EPIC-058`). Pin both upstream skill trees to Podway commit `d323777460080b2a31f52cf3cbf589067d5f7b78` (`v0.2.20`), independently of the installed CLI version, and verify all five `use-podway` files and all six `create-podway-procedure` files across all four hosts under global schema `.v13` and repository schema `.v29`.
- Switch Podway-backed workflows to Store 18 (`XREFS` generation 17 plus `DIRWS` generation 18), explicit contract generation 2, and Procedure v3 Bases with Execution Group v1. Replace the five managed workflows with Base and default Group pairs, cut over the packaged Epic Handler and Squad pairs, require v3 bindings for active Aquarium workflows, and adopt `XREFS` (`--context-ref`, bounded ambient `AQUARIUM_CONTEXT`, write-free `context show`) plus opt-in `DIRWS` standalone non-Git directory workspaces (`--workspace`, `workspace_kind: directory`, `podway.workspace/v4`, outside-`.git` and pre-canonicalization symlink-leaf guards, keeping `workspace remove` strictly `$use-podway`-only). Base approvals and commits, independent assessments, and the review budget stay in force across replans.
- Markdown `plan-handoff` now holds before session start, file creation, or work dispatch on the shipped v3 Task, Epic Handler, and Epic Squad defaults. Those procedures lack the v2 attachment and first-work evidence endpoints. `plan-only` remains available, and compatible original-release handoffs can continue with their original writer.
- For this breaking Tier-3 Podway upgrade, settle active sessions with their original writer before updating the CLI and both paired skills. Store 1–17 (`v0.2.17` Store 15, `v0.2.18`–`v0.2.19` Store 16, and Store 17) are refused without automatic migration, so released `v0.1.23` users settle once directly onto Store 18. Discard runtime history only through a separately approved reset, and apply the managed v3 pairs through an authorized `dev-setup` update (which reports legacy Procedure files without deleting them). See the [EPIC-058 Podway v0.2.20 qualification observations](tests/vm/README.md#podway-v0220-store-18-xrefs-and-dirws-qualification-epic-058); full `CHANGELOG.md` semantic reconciliation remains with `EPIC-053` `TASK-255`.
- Require stable Sorage `v0.1.6` or newer within `v0.1.x` on Apple Silicon macOS with all three same-release skills (`use-sorage`, `start-exchange`, and `join-exchange`, excluding standalone `skills/exchange-loop.md`) and the 59-tool MCP surface (`35` M9 plus `24` Exchange, in-server Exchange session keeper, and CLI `exchange session --stdin-lifetime`). Report all three trees under global schema `.v11` and repository schema `.v27` (`17` trusted global skill entries, with `use-sorage` gating repository readiness), add the shared Sorage collaboration contract and explicit-authorization cross-project Exchange hooks across workflows (keeping Epic Squad Exchange Coordinator-only), update Epic Squad's Channel floor to `v0.1.6+`, and adopt `HND-027` self-handoff refusal, `ADR-0041` Vault/path boundaries and JSON daemon/web cutover, atomic claim revocation, and outside-Vault Exchange working bodies.
- For this breaking one-way Sorage upgrade from `v0.1.4` (`schema 12`) or `v0.1.5` (`schema 16`) to `v0.1.6` (`schema 17`, `format 5 notices`), stop active writers, complete a backup and separate restore drill with the matching prior published binary before installing `v0.1.6` and all three skills, confirm `preflight` (`upgrade_required`), run `sorage backup run --as-user`, verify `preflight`, `doctor`, and backups, and reconnect MCP. Rollback requires restoring the retained prior backup with its matching prior binary into a fresh home and Vault, with `project bind` and `exchange material-revalidate` required on restored `v0.1.6` (`format 5`) homes. Historical `TASK-245` setup inspected `~/.agents/skills/` and Codex MCP only (`~/.claude/skills/` and AGY/ZCode inspection was added in the four-host entries below); in native Codex `0.172.0` Plan Mode, read-only Sorage MCP calls were admitted while persistent writes were declined despite `readOnlyHint: true`, whereas non-interactive `codex -a on-request -s read-only exec` admitted `mcp__sorage__channel_post` and refused direct CLI writes (`sorage-adoption` 10/12 `INCOMPLETE` with two Plan Mode scenarios `unobserved`; `squad-channel` 11/11 `PASS`; Claude Code and AGY Plan Mode MCP remained unverified until `TASK-252` below). See the [installed TASK-245 Sorage observations](tests/vm/README.md#task-245-managed-utm-sorage-v016-observations) and [Squad Channel observations](tests/vm/README.md#task-245-installed-squad-channel-sorage-v016-observations).
- Keep all 33 Aquarium skill bodies below 24,000 bytes with three-class host-neutral invocation gating and direct reference handoffs, fail closed on host manifest mismatches across status, version, build, and packaging tools, and support four-host payloads in the PreToolUse commit gate (retaining `disable-model-invocation: true` while documenting ZCode `0.18.0`'s ignored enforcement as an accepted host limitation).
- Add first-class Antigravity (AGY), Claude Code, Codex, and ZCode plugin manifests, catalogs, branding assets, isolated per-host PreToolUse hook files (replacing shared `hooks/hooks.json`), and strict packaging validation from the single `irootkernel/aquarium` repository.
- Integrate AGY primary runtime rules (`rules/aquarium-agy-runtime.md`), Invoke-First native delegation with selective `swarm` (`research` static reviewers, narrowed `define_subagent` shell verifiers/`SO`/`release-qa` clusters, sole-Writer `self`, and selective `swarm` escalation in `epic-squad` and `release-qa`, plus `subagent-review` on `research`), host-scoped `--host agy|claude|codex|zcode` inspectors (`inspect_global_tools.py` `.v12`, `inspect_tools.py` `.v28`, `inspect_ouroboros.py`), AGY lazy-load MCP timeout/`$typeName` preservation and `[features].hooks` Codex updates, unified `~/.agents/skills/humanize-korean` with externalized `~/.aquarium/backups/` and `shadowed_by_sibling_dir` dot-directory collision detection, `17` canonical absolute symlinks under `$CLAUDE_CONFIG_DIR/skills/`, and AGY `agy-fast` + `gemini-frontend-design`/`demolab` companion contracts.
- Integrate Claude Code (2nd host) and ZCode `0.18.0` (4th host) native plugin support: four isolated Claude role definitions under `hosts/claude/agents/*.md` (`aquarium:*`, `model: inherit`, zero default `isolation: worktree`, preserving formal v1 `bind_claude_delivery.py` on built-in `general-purpose`) with `hosts/claude/adapter.md` and cross-scope Claude MCP signature deduplication; independent ZCode `.zcode-plugin/` and built-in `Agent` role routing without root `plugins/aquarium/agents/`, real `cli/config.json` `.strict()` MCP (`timeoutMs`, `alwaysLoad: false`, `env.HAEPARI_HOME`), read-only `aquarium-for-glm` orphan and `workspace-hook-trust-v1.json` diagnostics, `skills.metadataBudget` alignment, Herdr-Squad-only `$use-herdr-zcode` scoping, and strict per-host package validation.
- Migrate E2E and Haepari UTM VM harness (`tests/vm/`) to AGY primary (`AQUARIUM_GUEST_HOST=agy` default with optional Claude/Codex/ZCode guest bindings and `[features].hooks` on Codex), add an AGY native observer alongside the retained Codex observer in `native_observation.py`, expand four-host zero-drift restore boundaries (`settings.json`, `PLUGIN_DATA`, Claude/Codex/ZCode deltas), migrate the 6 core gates and 7 active feature suites to AGY while keeping the 3 host-neutral Haepari probes, consolidate/retire 4 redundant Codex suites (`haepari-combination`, `role-foundations`, `epic-squad`, `epic-role-procedures` + `p04_*`), add the `four-host-qualification` manual suite (`20 -> 17` suites), and add non-empty `Array` validation on AGY `hooks.json` in `tests/validate.rb`.
- Qualify four-host installation (`four-host-qualification` `6/6` `PASS` across AGY `1.5.23`, Claude Code `2.1.332`, Codex `0.172.0`, and ZCode `0.18.0`, including `zcode hooks trust`, `zcode plugins uninstall ... --force`, prior-edition replacement, and zero-drift restoration; plus Master-attended Codex `0.172.0` interactive `Hooks need review` re-trust UI and live DENY/ALLOW verification of `hosts/codex/hooks.json`), full `2026-12-04` AGY-primary VM re-verification (`sorage-adoption` `12/12`, `squad-channel` `15/15`, `herdr-runtimes` `10/10` with `GLM-5.4$max`, `release-orchestration` `13/13`, `mulgae-adoption` `11/11` with `GLM-5.4$max`, `release-acceptance` `12/12` `PASS` on `36ab3c5a` with `consumer_cleanup: verified` and zero `.pyc` bytecode, `podway-upgrade` `7/7`, `project-setup` `12/12`, core probes `PASS`, and expected `guard-failure-probe` reject, while retaining final pre-publication `v0.1.24` `SUITE=release-acceptance` under planned `EPIC-053`), and cross-host Sorage `v0.1.6` Plan Mode MCP probes (AGY headless bypass `--mode=plan --dangerously-skip-permissions` reaching Sorage on read/write while interactive AGY Plan Mode remains unverified and callers must never rely on bypass admission for persistent writes, Claude Code reading and self-declining persistent writes, ZCode blocking both reads and writes at the non-interactive permission gate); see the [TASK-252 qualification observations](tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations).
- Align `docs/ops/release-policy.md`, `TESTING.md`, and `release-handler` contracts with single-repository four-host packaging and AGY-primary managed VM gates (synchronizing all four `.{antigravity,claude,codex,zcode}-plugin/plugin.json` manifests under `plugin_manifest.py` and `RELEASE_TAG=v<version> ruby tests/validate.rb`, requiring the guest `agy` pin in `AQUARIUM_VM_BASELINE_PROFILE` for `SUITE=release-acceptance`, adding the optional `SUITE=four-host-qualification MODE=manual` gate for cross-host changes, and retiring remaining deferred `EPIC-030` references).
- Promote canonical four-host documentation (`ADR-0013`, `ADR-0014`, updated `ADR-0001`, specifications, architecture, implementation tips, ops runbooks, public/legal docs) and reconcile `EPIC-045` (`docs/todo/TODO-RELEASE-PROCEDURES.md`) against `EPIC-052`'s four-host AGY-primary pipeline and completed `EPIC-049`/`EPIC-051` outcomes.
- Breaking `EPIC-054` schema and runtime cutover: advance global and repository inspector schemas from `.v12`/`.v28` to `.v13`/`.v29`, expand `CANONICAL_TRUSTED_SKILLS` / `trusted_global_skills` from `17` to `19` (`+use-haeryong`, `+stack-diagram`, enforcing absolute symlinks under `$CLAUDE_CONFIG_DIR/skills/` whenever installed while classifying absent optional canonical skills as `not_installed` so non-adopters stay `configured`, plus report-only external skill size and ZCode `skills.metadataBudget` diagnostics), and add `haeryong` and `stack-diagram` to `aquarium-status` scoped `COMPONENTS` (requiring existing users to apply an approved managed `aquarium-status` runtime update before submitting records naming those scopes). Live `v0.1.1+` Haeryong capabilities remain `unverified` until published, and full `CHANGELOG.md` semantic reconciliation remains with `EPIC-053` `TASK-255`.
- Widen the supported Gaori stable release line (`EPIC-055`) to `v0.1.20+` (`v0.1.x`) through `v0.2.x` across all four hosts (`agy`, `claude`, `codex`, `zcode`) with R1-07 exact-schema-value I4 observation envelope dual-read across all 9 locked `gaori.<document>/v1` schemas and fail-closed `gaori.error/v1` handling; this purely additive update preserves full backward compatibility with `gaori v0.1.20` and keeps `.v13`/`.v29` inspector schemas unchanged (live `v0.2.0` `OBSRV-006` binary verification remains pending until upstream cutover, and full `CHANGELOG.md` semantic reconciliation stays with `EPIC-053` `TASK-255`).
- Unify the four-host runtime adapter contract (`EPIC-057`, `ADR-0015` amending `ADR-0014` Decision 3) under `plugins/aquarium/references/host-runtime-adapter.md` and per-host adapters `plugins/aquarium/references/hosts/{agy,claude,codex,zcode}.md`, align `epic-handler` and `epic-squad` contracts plus `supervision_hints`, compact root `AGENTS.md`, and update `plugins/aquarium/hooks/task_commit_gate.py` so AGY `PreToolUse` denials emit `{"decision": "deny", "reason": "..."}` on `stdout` with exit `0` instead of failing open (`provider.go:96`); verify candidate `5b410ad1` on the UTM macOS guest (`SUITE=install` `PASS` and `SUITE=four-host-qualification` `6/6` `PASS` with `consumer_cleanup: verified`) plus follow-up live AI agent E2E on `71ab4276` and post-fix live AGY `1.5.28` `DENY`/`ALLOW` commit-gate checks (see the [EPIC-057 qualification observations](tests/vm/README.md#four-host-runtime-adapter-qualification-epic-057)); this non-breaking update preserves backward compatibility and leaves existing Podway v3 assets unchanged (committed-SHA rerun under `four-host-qualification`, Master's separate four-host manual verification, and full `CHANGELOG.md` semantic reconciliation under `EPIC-053` `TASK-255`/`TASK-256` remain separate).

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
