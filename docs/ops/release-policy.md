# Aquarium Release Policy

This document is Aquarium's normative repository release policy and complete release-gate authority, designated by root [`AGENTS.md`](../../AGENTS.md). Follow it together with `$aquarium:release-handler`, `$aquarium:release-qa`, [`TESTING.md`](../../TESTING.md), and [`Makefile`](../../Makefile).

When Master asks to release `main`, use `$aquarium:release-handler` and establish the release mode before making release changes. Ask whether to use `full` or `light` unless Master already selected one explicitly. If Master did not provide a version, propose the open CHANGELOG version and obtain confirmation before changing version metadata.

## v0.1.25 Release Prerequisite

Before releasing Aquarium `v0.1.25` (full or light), adopt the official released `mulgae v0.1.29` (or later supported `0.1.x` release) in lockstep with the Master-authorized refreshed `19`-file single-`herdr-core` `herdr-zcode v0.2.0` release (superseding the earlier `20`-file `d10f50e1` `v0.2.0` tag/archive per the ecosystem candidate plan; `ZCode Desktop >= 4.2.1` required when ZCode is configured; `Grok CLI >= 2.0.25` required when Grok is configured, retiring Grok `1.x`) via `$aquarium:tool-adoption`, and verify compatibility and UTM macOS VM `release-acceptance` gates strictly against official released binaries only (never the temporary host development binary `~/go/bin/mulgae` `mulgae v0.1.28+pathfix`, built from `v0.1.28` with startup `PATH` fix `be3e59d`). In accordance with [`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md) and root [`AGENTS.md`](../../AGENTS.md), execute the live host binary cutover immediately after publishing `Aquarium v0.1.25` alongside the 4-host plugin upgrade via `$aquarium:dev-setup-global`: install `mulgae` into `~/.local/bin` with explicit `GOBIN="$HOME/.local/bin" go install github.com/irootkernel/mulgae@<tag>`, verify `~/.local/bin/mulgae version --json` before removing the temporary shadowing `~/go/bin/mulgae` (`mulgae v0.1.28+pathfix`) so `PATH` resolves cleanly to `~/.local/bin/mulgae`, install the refreshed `19`-file `herdr-zcode v0.2.0` archive, synchronize `~/.agents/skills/{use-mulgae,use-herdr-zcode}`, restart long-lived `mulgae mcp` servers, and refresh `.mulgae/local.yaml` if needed. Remove this temporary notice in the subsequent cycle once the official `mulgae` release is installed on host.

## Pre-QA Reconciliation and Compatibility Gates

Under `aquarium-test-contract/v2`, `$aquarium:release-handler` executes a 5-stage pre-freeze convergence lifecycle (Stages 1–3 before code freeze, Stage 4 metadata-only `[REL] Release v<version>`, Stage 5 dieted post-freeze validation and ordered `v5` publication; standalone checks run via `$aquarium:release-handler --manual-e2e [ID|domain|all]`, alias `--qa-only`):

1. **Stage 1 — Automated 3-Tier Convergence:** Reconcile every material change after the previous release with the open CHANGELOG section, obtain approval for any entry addition, merge, edit, or removal, and commit that preparation through `$aquarium:task-commit`. Verify the worktree, local and live remote `main` (`equal` or proven `ancestor`, without fetching), exact release-candidate SHA, and existing tags and GitHub Releases; stop on unrelated worktree changes, an ambiguous release target, or a conflicting tag or release rather than including or overwriting it. Run outer-layer `$use-gaori` `base` (`make test`) -> `deploy` (`make test-deploy`) -> `test-release` (`make test-release`, when applicable) on the settled clean candidate prior to release metadata edits. Fix outdated tests or production bugs in separate attributed commits and loop all 3 tiers until green.
2. **Stage 2 — AI Agent Manual E2E (`Delta + Touched Catalog`):** Before executing scenarios, apply three mandatory pre-execution rules: (a) **`Delta - Covered_By_Stage1` deduction** — inspect Stage 1 passing automated suites (`unit`, `int`, `e2e`, `deploy`, `test-release`) and exclude `previous_tag..HEAD` behaviors already deterministically covered, recording only the covering test path(s) as exclusion rationale without manual duplication; (b) **existing `ME2E-*` pre-prune** — skip any `Touches`-matched scenario in `tests/manual-e2e/` that is `obsolete` (feature/path retired or replaced in the delta) or already graduated/covered in `tests/`, marking it `pre-pruned` with rationale for deletion or update in Stage 3; and (c) **`0 scenarios required` fast-pass** — when both uncovered `Delta` behaviors and valid `Touches`-matched `ME2E-*` entries equal `0` (excluding policy-mandated `haepari-vm` gates such as the managed installed-VM gate below), never invent filler scenarios; record rationale, bind `qa_evidence_candidate_sha` to the clean Stage 1-converged SHA, and advance straight to Stage 3/4. Otherwise run real built test binaries across the remaining uncovered `Delta` and valid `Touches`-matched `ME2E-*` scenarios using `isolated-dir` (default) or `haepari-vm` (when host pollution risk exists, including the managed installed-VM gate below). Any defect lands in a separate attributed fix commit and loops back through **both Stage 1 (all 3 tiers) and Stage 2** until clean — abolishing legacy `v1` `manage_release_qa.py`'s 1-attempt confirmation-manifest stop lock on `v2` repositories.
3. **Stage 3 — `tests/manual-e2e/` Graduation & Curation (`release_basis`):** Delete or update Stage 2 `pre-pruned` entries, graduate deterministic checks into automated `tests/` suites, retain only high-regression hard-to-automate scenarios in `tests/manual-e2e/`, and prune obsolete entries. Executable `tests/` additions outside `tests/manual-e2e/**` or distributed/skill edits loop back through Stage 1 (all 3 tiers) and re-establish `qa_evidence_candidate_sha` on the resulting clean SHA (re-running affected Stage 2 `Delta + Touched` checks when distributed/production or skill paths changed, or recording a fresh Stage 2 zero-delta confirmation when only non-distributed `tests/` changed; never carrying a stale prior-SHA `qa_evidence_candidate_sha`) so `v5` binds cleanly as `exact` (`equal`, `0`). On `v2` repos, only pure non-distributed `tests/manual-e2e/**`-only curation after Stage 2 may use `approved_qa_neutral_descendant`: it runs read-only `$use-gaori` `prepare` and lands as at most one direct-child commit establishing frozen `release_basis` (otherwise `release_basis == qa_evidence_candidate_sha`). After convergence, preserve CHANGELOG entry text byte-for-byte; a substantive note edit returns to Stage 1.

The Podway compatibility gate below belongs to Stage 1 release preparation and Tier-2 Epic/Initiative closeout (`$use-gaori` `deploy` / `make test-deploy`). A development commit or amendment alone does not start or restart it. An explicit compatibility check request may also invoke it outside a release.

For the v0.1.24 Podway cutover, verify the official v0.2.20 Apple Silicon
archive and checksum, provenance, extracted executable, release source
(`d323777460080b2a31f52cf3cbf589067d5f7b78`) and manifest identity
(`sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804`). Run
the exact-artifact gate in a disposable physical Git checkout under `/tmp` with
no live `.podway/runtime/`. Use a physical absolute `PODWAY_BIN` for the
extracted executable. `tests/verify_podway_compatibility.py` and `tests/podway_runtime_qualification.py` qualify the v3 definitions and disposable Store 18 runtime (covering the Store
1–17 refusal contract across generations `13`, `15`, `16`, and `17`, plus `v0.2.19` Store 18 writer mismatch, `XREFS`, and `DIRWS`) before release QA. Provision the checkout's
local `.venv` offline using verified dependency bytes and run from that
checkout:

```bash
PODWAY_BIN=<absolute-path-to-extracted-v0.2.20-podway> make test-podway-compat
```

The configured Gaori command wraps that target with a repository-owned
deadline. Use it only when `$use-gaori` establishes that the project root,
process cwd, offline environment and exact `PODWAY_BIN` all belong to the
disposable copy. The live canonical attachment is ineligible. Await the
original run. Keep host configuration and services untouched.

Distribution readiness requires the exact official archive and checksum.
In light mode, the prior test confirmation covers this result for the exact
Aquarium candidate SHA. In full mode, run it alongside the complete local
release gate. Task-level implementation, the installed UTM gate and Master's
functional verification have separate evidence.

Complete applicable functional verification during development, before release preparation. Verification that requires installing a candidate still runs only in the dedicated UTM VM. A local check may run a candidate binary by explicit path, such as `PODWAY_BIN`, only against disposable fixtures; run it in the UTM VM when it could touch host state. A breaking change must pass that installed UTM VM verification before release. A change is breaking when existing users need an update, migration, or manual step, or when another tool must change with it; decide this during Epic planning and record it in the Epic dossier. Preserve actual functional results separately from release acceptance; release acceptance does not replace those results or repeat the full feature suite.

## Managed Installed-VM Gate

Aquarium's managed installed-VM gate satisfies policy-due Stage 2 `haepari-vm` verification (keeping offline `isolated-dir` scenarios separate, and completing before Stage 4 release-metadata edits). It uses `make test-vm-host` with `SUITE=release-acceptance` and `MODE=manual`, the selected shared `HAEPARI_HOME` and registered `utm-macos` resource. Under the four-host unification cutover (`EPIC-052`), managed VM execution defaults to AGY primary (`AQUARIUM_GUEST_HOST=agy`); `AQUARIUM_VM_BASELINE_PROFILE` must pin the guest `agy` component alongside `aquarium-plugin`, `codex`, and `podway` (including when bridging from a pre-AGY baseline such as `v0.1.23`). When a candidate modifies cross-host packaging, hooks, or host-runtime contracts, also run the optional `SUITE=four-host-qualification MODE=manual` gate under explicit VM-test authority. TASK-090 qualified the managed host-submission path against its exact installed candidate. Each release still requires its own exact-candidate VM result and final distribution identity checks. The [VM guide](../../tests/vm/README.md#host-submitted-managed-vm-suites) and [operations runbook](haepari-vm-verification.md) own invocation and recovery.

One Job holds the VM from baseline observation through candidate installation, manual cases, evidence staging, verified consumer cleanup, revision-fenced manual completion and native collection/cleanup. Observe meaningful state under the released combination before upgrading. Verify preservation, separately authorized runtime and managed-file updates, fresh native skill discovery, and actual Task/Epic handler startup with initial Executor/Evaluator progression plus bounded release-handler plan readiness, stopping before its settlement commit, pre-QA checks, QA or publication. Retain original case evidence and the declared final consumer inventory. The dedicated test VM retains the tested Aquarium candidate, official Podway v0.2.20 CLI, both exact v0.2.20 skill trees and approved candidate status runtime; consumer cleanup settles run-owned temporary effects and verifies that upgraded state rather than reinstalling the prior release. Supply the sealed `AQUARIUM_VM_PODWAY_RELEASE` input and, for an authentic v0.2.17 baseline, `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`; use fresh Gen2 Store 18 workspaces with Procedure v3 Base and Group v1 while retaining original Store 15 fixtures and session evidence. Rehearse original-writer settlement and separately approved discard or managed update only in the dedicated VM. Master verifies actual skill discovery, readiness and workflow behavior separately. Bind the result to the exact committed pre-metadata candidate and installed combination. In light mode, prior test confirmation must cover this SHA; in full mode, complete the gate before changing version metadata.

Before publication, apply the [final distribution identity contract](../../plugins/aquarium/references/haepari-integration.md#final-distribution-identity): reconcile the release payload with the tested candidate, allowing only its declared manifest-version stamp difference; changed binary, skill or other payload bytes require renewed installed verification. The selected local release gate and publication observations still verify their own metadata and commit/ref claims. Do not publish with a failed or missing required result.

Reusable `tests/vm/` scenarios and the guest-side `make test-vm` retain their candidate-matched contract. Run installation-dependent verification only through release-handler or Master's explicit VM-test authority, outside ordinary `make test` and automatic Task/Epic checks. Checks targeting the same registered shared VM acquire occupancy once at the outer host boundary; guest entrypoints and nested fixtures run inside that Job without recursive acquisition. Master controls VM power; agents never start, stop or reset it. Preparation and helper tests do not establish VM acceptance. EPIC-024's historical manual UTM/Codex results retain their original Haepari-independent meaning.

## Full Release

After Stage 1–3 convergence establishes frozen `release_basis`, Stage 4 freezes all code, test, and documentation paths and applies only authorized release metadata: synchronize the version across all four host plugin manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), update the pinned validation expectation in `tests/validate.rb`, and change only the CHANGELOG heading from `Unreleased` to the publication date without changing entry text.

In Stage 5, `aquarium` is an `AQTEST-007` omitted-`make release` plugin/source repository (`gate-before-commit`). Validate the metadata-only delta locally before cutting `[REL] Release v<version>` (`release_sha`):

```bash
python3 -B plugins/aquarium/tools/aquarium-status/plugin_manifest.py plugins/aquarium >/dev/null
RELEASE_TAG=v<version> ruby tests/validate.rb
git --no-pager diff --check <previous-release-tag>
```

Also verify that a deliberately mismatched `RELEASE_TAG` is rejected and run the deterministic `-dev.<sha12>` per-host candidate reproducibility check via `tests/vm/candidate_artifact.py` (which does not produce distributable release artifacts). Do not redundantly re-run unchanged Python `base`, `deploy`, or `test-release` suites already converged in Stage 1 on `release_basis` (or its direct parent prior to a `tests/manual-e2e/**`-only Stage 3 curation child), unless functional/validation files changed or Master explicitly requests full re-execution. Packaged `v2` repositories declaring `make release` (`commit-before-gate`) instead cut `[REL] Release v<version>` (`release_sha`) in Stage 4 and run dieted `$use-gaori` `release` (`release-preflight` + packaging into gitignored `RELEASE_DIR ?= release` + `release-manifest.json` `release_sha` binding and bundle smoke, zero `base`/`deploy`/`test-release` re-run) in Stage 5. Do not commit or publish when a required check fails or cannot be completed.

## Light Release

Before changing version metadata, show the exact current release-candidate HEAD SHA and ask whether Master has confirmed the required Stage 1–3 test results (including Podway compatibility and VM results where required) for that SHA. Proceed only after an explicit positive answer. If HEAD or functional code changes after that confirmation, obtain confirmation again or switch to a full release.

A light release may change only Stage 4 release metadata: the synchronized version across all four host plugin manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), its pinned validation expectation, and the CHANGELOG heading's publication state without changing entry text. Validate only that release delta in Stage 5 (running `test-release` and deterministic `-dev.<sha12>` per-host candidate reproducibility checks via `tests/vm/candidate_artifact.py` only when requested or when packaging inputs changed; those builds do not establish distribution readiness):

```bash
python3 -B plugins/aquarium/tools/aquarium-status/plugin_manifest.py plugins/aquarium >/dev/null
ruby -c tests/validate.rb
RELEASE_TAG=v<version> ruby tests/validate.rb
git --no-pager diff --check <previous-release-tag>
```

Do not rerun the full Python unit suite or lint unchanged Python files locally in light mode. The release-tag validation is the basic release-contract check. If preparing the release requires functional code changes, stop light mode and ask Master to choose full verification or provide fresh test confirmation for the new candidate.

## Publication

After the selected Stage 5 gate passes, ensure one `[REL] Release v<version>` commit (`release_sha`) binds to `release_basis` (post-hook checked under `gate-before-commit` for `aquarium`, or committed first under `commit-before-gate` on packaged `v2` repos declaring `make release`). Run `inspect_publication_state.py` (`aquarium-release-publication-observation/v5`) before and after every step in order — binding `exact` (`qa_evidence_candidate_sha == release_basis`, `qa_evidence_relation_to_release_basis == "equal"`, `qa_reuse_attempt == 0`) when Stage 3 added no commit, or `approved_qa_neutral_descendant` (`qa_evidence_relation_to_release_basis == "direct_parent"`, `qa_reuse_attempt == 1`) for the single non-distributed `tests/manual-e2e/**`-only curation child, alongside `gate_evidence_release_commit_sha == release_sha`: push `main` first (`push_main`), create and push an annotated `v<version>` tag (`create_and_push_tag`), create the GitHub Release from the settled CHANGELOG entries plus a separate validation section (`create_hosted_release`), and finally verify that remote `main`, the peeled tag, and the GitHub Release resolve to `release_sha` (`verify_complete`). Perform **zero `~/.local` host overwrite** during release publication under [`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md).

After publication is verified, ask Master for the next planned stable version. Opening its empty `Unreleased` section is a separate non-release commit and push with separate approval. If approval is withheld, leave the published release complete and stop later enrolled commits until one open target exists.

The selected local gate is the release validation authority; this repository does not use GitHub Actions. Do not rewrite or delete a published tag without explicit authorization from Master. A light release reduces duplicated local execution but does not weaken its required local checks or publication-order safeguards.
