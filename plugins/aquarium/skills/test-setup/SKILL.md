---
name: test-setup
description: "Audit, enroll, or optimize a repository under aquarium-test-contract/v2 (3 disjoint Make tiers, unified make release, 7-point seam audit, outer-layer Gaori v2). Use when explicitly invoking $aquarium:test-setup."
disable-model-invocation: true
---

# Test Setup (`aquarium-test-contract/v2`)

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins within this skill's effect boundaries. This skill never stages, commits, pushes, publishes, creates Aquarium state, or advances a Podway session.

Read [contract.md](references/contract.md), the applicable sections of [profiles.md](references/profiles.md), and [optimization-and-seams.md](references/optimization-and-seams.md) before auditing or proposing changes.

When called by [setup](../setup/SKILL.md), retain its bounded established facts, reuse covered approvals under [setup-orchestration.md](../../references/setup-orchestration.md), and default to **`Mode 1`** (`v2` infrastructure enrollment) while surfacing a non-blocking **`Mode 2`** follow-up recommendation if deep seam or pyramid bloat remains. Preserve an existing candidate's original `change-origin`.

## Select Mode

- **`Mode 1` (Default — Greenfield Bootstrap or Localized `v2` Enrollment):** Enrolls root `Makefile` (`.NOTPARALLEL:`, 7 mandatory `.PHONY` test targets `test`/`test-prepare`/`test-unit`/`test-int`/`test-e2e`/`test-deploy`/`test-release`, conditional dieted `release`/`release-preflight` packaging with `RELEASE_DIR ?= release` (no `test`/`test-deploy`/`test-release` re-aggregation), retiring `dist*`/`DIST_DIR`/`test-offline`/`test-online`/`typescript-bun`), tracked `.gaori/tester.yaml` (`version: 2`, 7 required short IDs + conditional `release`), `.gitignore` (`/release/`, `.gaori/*` + `!.gaori/tester.yaml`), `TESTING.md` (`Contract: aquarium-test-contract/v2`, `Profile: make` or `polyglot-make`), and localized harness fixes.
- **`Mode 2` (Read-Only 7-Point Optimization & Production Testability Seam Audit):** For existing repositories with test bloat, closed composition roots, prose-matching tests, or flaky/destructive cleanup. Stays strictly read-only before approval, outputs the 4-Part Plan (`optimization-and-seams.md`), and hands off approved multi-task refactoring to `$aquarium:refactor` (or `$aquarium:new-feature`) -> `$aquarium:epic-handler` / `$aquarium:epic-squad`.

## Establish the Repository

1. Resolve one regular, non-symlink Git root and read every applicable instruction file (`AGENTS.md`, `CLAUDE.md`, `TESTING.md`, `.gaori/tester.yaml`, `.gitignore`).
2. Inspect HEAD, branch, upstream, staged, unstaged, untracked, and conflicted state. Preserve unrelated work.
3. Read only regular non-symlink manifests, lockfiles, Makefiles, test configs, CI, existing tests, public usage docs, and product source needed for prerequisite checks. Never open `.env*`, key, token, secret, or credential paths, and never emit secret values. Reading product source does not authorize executing it.
4. Run `python3 -I <skill-directory>/scripts/inspect_testing.py --repository <git-root>`. Treat its JSON (`aquarium-test-setup-inspection.v2`) as conservative static evidence only: it executes zero Make, tests, formatters, or project code, and keeps test-body regex checks outside the inspector (`Mode 2` owns those `rg` recipes).
5. If Python is unavailable or inspection fails, report the gap and perform the same read-only inspection manually without installing runtimes or dependencies.

Verify the [setup prerequisites](references/contract.md#setup-prerequisites) before proposing configuration. If source, supported build/run/test commands, or observable public behavior are missing, stop and report the exact gap and re-entry condition. Keep product modules separate from helpers, fixtures, vendor, and generated trees; ask the user to select a root if multiple plausible product roots remain.

## Audit the Contract (`AQTEST-001`..`AQTEST-015`)

Build a rule-by-rule matrix for `AQTEST-001`..`AQTEST-015` marking each `conforming`, `nonconforming`, `not applicable`, `waived`, or `unverifiable` with exact file/command evidence:

- Enforce root `Makefile` ownership (`.NOTPARALLEL:`, zero-prerequisite fail-fast aggregates using plain `$(MAKE) --no-print-directory` or deferred `override RUN_STAGE = ... --stage $@` `--substages` wrappers, zero `gaori` inside recipes, zero `dist*`/`DIST_DIR`/`test-offline`/`test-online`/`typescript-bun`). `inspect_testing.py` reports `make.stage_timing_enrolled`.
- Enforce strictly read-only `test-prepare` (format `--check`/`-l`, all-build-tag vet/typecheck, full-repo Markdown relative-link check + `#heading-anchor` via `seachart check` or repo anchor checker when present); authoring formatters live in `make fmt`.
- Verify `NO_NETWORK_ENV`, `:memory:` default and 1x-fixture reuse in `test-int`, minimal primary smoke probes in `test-e2e`, disjoint `test-deploy` and `test-release`, `*_TEST_INSTALLED_BINARY` parity where supported, out-of-worktree preserve-on-failure cleanup (`TIDE-2` clean worktree), zero wall-clock threshold gates, and zero prose-matching tests (synthetic `tmp_path` fixtures and closed schema/CLI IDs exempt) with negative mutation sentinels.
- Require `TESTING.md` objective proof for any `AQTEST-007` `not applicable` stage (including omitted `make release` on non-packaged repos); empty targets or silent skips are defects.

## Resolve Legacy Waivers (Master Only)

Waivers apply only to pre-existing arrangements (`AQTEST-004` narrow `tmp_path` OS fixture, `AQTEST-008` legacy npm/pnpm/Yarn or non-Python E2E runner while keeping root `Makefile` ownership, or `AQTEST-009` pre-existing layer framework). Never waive entrypoints, `.NOTPARALLEL:`, isolation, `typescript-bun` aggregate, `dist*`/`test-offline`, silent skips, time-gate bans, or production safety.

For each candidate waiver, present the exact rule, pre-existing implementation, equivalence evidence, migration/residual risk, and revalidation triggers. Ask Master to approve that exact waiver explicitly; `test-setup` never invents or self-approves `AQ-WAIVER-*`. Record approved waivers in `TESTING.md`.

## Align Mandatory Outer-Layer Gaori (`v2`)

Tracked `.gaori/tester.yaml` (`version: 2`) is mandatory under `AQTEST-012` (with `.gitignore` keeping it trackable while ignoring `.gaori/runs/`, `.gaori/stats/`, and `/release/`). Map the 7 required short IDs (`base` — never `full`, `prepare`, `unit`, `int` — never `integration`, `e2e`, `deploy`, `test-release`) plus `release` and declared sub-stages, using exact single-format parsers (`ginkgo`, `go-test`, `pytest`, `vitest`, `cargo-test`, `playwright`, `flutter-test`, experimental `dart-test`/`patrol`) and `generic` for mixed/aggregate stages. Enforce `timeout_sec(parent) >= sum(timeout_sec(sequential_children))` across test aggregates, standalone positive `release.timeout_sec` packaging budget, and `redaction.patterns`.

When Gaori is available, run read-only `gaori --json parsers list`, `gaori --json parsers catalog` (R1-07 dual-read), `gaori --json --repo <root> config check`, and advisory `gaori --json --repo <root> runs stats <id>` (`<= 5s`, zero wall-clock gates). Never install or update Gaori inside `test-setup`. For plain-prompt local sessions (`agy`, `claude`, `codex`), see [gaori-integration.md](../../references/gaori-integration.md#plain-prompt-local-sessions-budget-safe-gaori-first): enrolled `v2` repos keep mandatory fail-closed outer-layer `$use-gaori`, while unconfigured repos use ad-hoc `gaori` without auto-creating `.gaori/tester.yaml`.

## Propose, Apply, and Verify

- Reuse existing suites and place new scenarios at the lowest layer and earliest tier (`AQTEST-010`). Never install runtimes/dependencies inside test handlers (`run_prepared.py` / `DF-009` in [profiles.md](references/profiles.md#runtime-and-dependency-preparation)).
- In **`Mode 1`**, present one complete diff for `Makefile`, `.gaori/tester.yaml`, `.gitignore`, tests, environment configs, and `TESTING.md`. In **`Mode 2`**, present the 4-Part Plan and obtain Master approval before handoff or edits. Snapshot every proposed target before requesting approval (`Apply exactly this diff`, `Revise proposal`, or `Do not apply`) and discard approval if any target changes.
- Follow [artifact cleanup](../../references/artifact-cleanup.md) for disposable copies and check outputs.
- After applying an approved `Mode 1` diff, re-run `inspect_testing.py` (`conforming`, `0` errors), verify via outer-layer `$use-gaori` (`config check`, `base`, `deploy`, `test-release` as authorized), and compare the worktree against the pre-run snapshot. Because `test-prepare` is strictly read-only, unexpected tracked modifications invalidate the run. Separate approval is required before running effectful E2E tests that touch external sandboxes, containers, databases, or paid providers.

## Report

Lead with the targeted `test-setup` goal/mode (`Mode 1` or `Mode 2`), whether it was achieved and verified, concrete outcomes (failures, skipped/unauthorized checks, gaps, non-blocking `Mode 2` recommendation if applicable), and the next step naming who acts. Return verified `change-origin` when approved repository files changed, plus profile, inspection schema/status, `AQTEST-001`..`015` matrix, applied files, approved waivers, `.gaori/tester.yaml` status, commands and exit codes, cleanup results, and separate staging/commit/publication state. Report `configured but unverified` if any required gate could not run.
