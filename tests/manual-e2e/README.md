# Manual E2E Catalog (`tests/manual-e2e/`)

This directory holds Aquarium's repo-local BDD AI Agent Manual E2E catalog (`ME2E-NNN`) under `aquarium-test-contract/v2`, enrolled from [`TESTING.md#manual-e2e`](../../TESTING.md#manual-e2e) and indexed in [`tests/AGENTS.md`](../AGENTS.md). It supersedes legacy `GATE-*` Design Gates on `v2` repositories.

Automated Make and Gaori tiers (`base`, `deploy`, `test-release`) cover deterministic unit, integration, offline CLI E2E, disposable compatibility, and strict host-manifest checks. Scenarios stay here only when they require live multi-host plugin installation, interactive or Desktop runtime supervision, OS/system isolation, or end-to-end agent judgment that cannot run deterministically inside automated suites.

## Scenario Index

| ID | Title | Environment | Domain Suite |
| --- | --- | --- | --- |
| [`ME2E-001`](four-host-vm-and-release.md#me2e-001-4-host-installed-plugin-discovery--startup-in-haepari-vm) | 4-host installed plugin discovery & startup in `haepari-vm` | `haepari-vm` | [four-host-vm-and-release.md](four-host-vm-and-release.md) |
| [`ME2E-002`](four-host-vm-and-release.md#me2e-002-aquariumtest-setup-v2--dieted-make-release-suiteproject-setup-enrollment-in-haepari-vm--isolated-dir) | `$aquarium:test-setup` `v2` + dieted `make release` `SUITE=project-setup` enrollment in `haepari-vm` / `isolated-dir` | `haepari-vm` / `isolated-dir` | [four-host-vm-and-release.md](four-host-vm-and-release.md) |
| [`ME2E-003`](four-host-vm-and-release.md#me2e-003-aquariumrelease-handler-5-stage-pre-freeze-convergence--dieted-make-release-dry-run-in-isolated-dir-with-adr-0008-zero-local-mutation-verification) | `$aquarium:release-handler` 5-stage pre-freeze convergence & dieted `make release` dry-run in `isolated-dir` with `ADR-0008` zero-`~/.local`-mutation verification | `isolated-dir` | [four-host-vm-and-release.md](four-host-vm-and-release.md) |
| [`ME2E-004`](four-host-vm-and-release.md#me2e-004-live-single-herdr-core-c--headless_noop-supervision-sorage-channel--external-cli-compatibility-smoke-in-haepari-vm--isolated-dir) | live single `herdr-core` `[C]` / `headless_noop` supervision, Sorage Channel & external-CLI compatibility smoke in `haepari-vm` / `isolated-dir` | `haepari-vm` / `isolated-dir` | [four-host-vm-and-release.md](four-host-vm-and-release.md) |

## Schema and Two-Tier Isolation

Every scenario follows the `ME2E-NNN` schema defined in [`plugins/aquarium/skills/test-setup/references/contract.md`](../../plugins/aquarium/skills/test-setup/references/contract.md#bdd-ai-agent-manual-e2e-catalog-testsmanual-e2e):

- **ID & Title:** Monotonic `ME2E-NNN` identifier and concise behavioral title.
- **Environment:**
  - `isolated-dir` *(default)*: Runs real built binaries or inspectors inside a disposable `/tmp/...` root or gitignored `isolation_dir` from [`config.template.yaml`](../../config.template.yaml) (`/config.yaml`), with zero mutation to `~/.*`, `~/.aquarium/`, `~/.root-kernel/`, `~/.local/bin/`, or LaunchAgents.
  - `haepari-vm`: Acquires one outer managed UTM macOS VM lease via `haepari` ([`haepari-integration.md`](../../plugins/aquarium/references/haepari-integration.md), [`docs/ops/haepari-vm-verification.md`](../../docs/ops/haepari-vm-verification.md)) whenever execution could pollute host or system state (global installs, 4-host plugin directories, daemons, LaunchAgents, OS settings, or host cutover rehearsals).
  - `multi-device`: Coordinates two or more endpoints when a scenario requires cross-device verification.
- **Touches:** Backtick code-span repo-relative file or directory globs (never Markdown links) used for release-delta diff-intersection (`git diff <previous_tag>..HEAD`).
- **Given / When / Then (Expected Behavior):** Explicit preconditions, concrete AI agent steps, and observable pass/fail criteria.
- **Cleanup:** Mandatory scratch directory removal and `haepari` lease/consumer teardown under [`artifact-cleanup.md`](../../plugins/aquarium/references/artifact-cleanup.md), leaving the repository worktree clean.

## Running and Curating Scenarios

1. **Authoring during feature or epic work:** Inspect existing automated `tests/` suites and existing `tests/manual-e2e/` (`ME2E-NNN`) first. Exclude behavior already deterministically covered in `unit`, `int`, `e2e`, or `test-deploy`, prefer updating or merging into an existing `ME2E-*` entry over creating duplicates, flag obsolete entries for pruning, and draft new candidate `ME2E-NNN` scenarios only for remaining uncovered behavior.
2. **On-demand execution:** Invoke `$aquarium:release-handler --manual-e2e [ID|domain|all]` (`--qa-only` alias) to run targeted IDs, a domain file, or the full catalog without editing release metadata, tags, or host installs.
3. **Release-time `Delta + Touched` deduplication, pre-prune & verification (Stage 2):** Per [`docs/ops/release-policy.md`](../../docs/ops/release-policy.md), apply three pre-execution rules before running Stage 2: (a) **`Delta - Covered_By_Stage1` deduction** — inspect Stage 1 passing automated suites (`unit`, `int`, `e2e`, `deploy`, `test-release`) and exclude `previous_tag..HEAD` behaviors already deterministically covered, recording only the covering test path(s) as exclusion rationale without duplicating manual runs; (b) **existing `ME2E-*` pre-prune** — skip any `Touches`-matched scenario that is `obsolete` (feature/path retired or replaced in the delta) or already graduated/covered in `tests/`, marking it `pre-pruned` with rationale for deletion or update in Stage 3; and (c) **`0 scenarios required` fast-pass** — when both uncovered `Delta` behaviors and valid `Touches`-matched `ME2E-*` entries equal `0` (unless separate repository policy mandates an installed-VM `haepari-vm` gate), never invent filler scenarios; record rationale, bind `qa_evidence_candidate_sha`, and advance straight to Stage 3/4. Do not blindly rerun unrelated scenarios. Any defect lands as a separate attributed fix commit and loops back through both Stage 1 (all 3 automated tiers) and Stage 2 until clean.
4. **Anti-bloat graduation and curation (Stage 3):** After Stage 2 passes (or fast-passes as `0 scenarios required`), delete or update Stage 2 `pre-pruned` entries, graduate deterministic checks into automated `tests/` suites, keep only high-regression hard-to-automate scenarios here, and prune obsolete entries. Executable `tests/` additions outside `tests/manual-e2e/**` or distributed edits loop back through Stage 1 (and Stage 2 when distributed/skill paths change) to re-establish `qa_evidence_candidate_sha`. Only pure non-distributed `tests/manual-e2e/**`-only curation may land as a single `$use-gaori` `prepare`-checked direct child (`approved_qa_neutral_descendant`) establishing frozen `release_basis`.
