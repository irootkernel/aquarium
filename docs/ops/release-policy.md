# Aquarium Release Policy

This document is Aquarium's normative repository release policy and complete release-gate authority, designated by root [`AGENTS.md`](../../AGENTS.md). Follow it together with `$aquarium:release-handler`, `$aquarium:release-qa`, [`TESTING.md`](../../TESTING.md), and [`Makefile`](../../Makefile).

When Master asks to release `main`, use `$aquarium:release-handler` and establish the release mode before making release changes. Ask whether to use `full` or `light` unless Master already selected one explicitly. If Master did not provide a version, propose the open CHANGELOG version and obtain confirmation before changing version metadata.

## v0.1.25 Release Prerequisite

Before releasing Aquarium `v0.1.25` (full or light), adopt the official released `mulgae v0.1.29` (or later supported `0.1.x` release) in lockstep with the Master-authorized refreshed `19`-file single-`herdr-core` `herdr-zcode v0.2.0` release (superseding the earlier `20`-file `d10f50e1` `v0.2.0` tag/archive per the ecosystem candidate plan; `ZCode Desktop >= 4.2.1` required when ZCode is configured; `Grok CLI >= 2.0.25` required when Grok is configured, retiring Grok `1.x`) via `$aquarium:tool-adoption`, and verify compatibility and UTM macOS VM `release-acceptance` gates strictly against official released binaries only (never the temporary host development binary `~/go/bin/mulgae` `mulgae v0.1.28+pathfix`, built from `v0.1.28` with startup `PATH` fix `be3e59d`). In accordance with [`ADR-0008`](../architecture-decision-records/0008-separate-development-and-production-environments.md) and root [`AGENTS.md`](../../AGENTS.md), execute the live host binary cutover immediately after publishing `Aquarium v0.1.25` alongside the 4-host plugin upgrade via `$aquarium:dev-setup-global`: install `mulgae` into `~/.local/bin` with explicit `GOBIN="$HOME/.local/bin" go install github.com/irootkernel/mulgae@<tag>`, verify `~/.local/bin/mulgae version --json` before removing the temporary shadowing `~/go/bin/mulgae` (`mulgae v0.1.28+pathfix`) so `PATH` resolves cleanly to `~/.local/bin/mulgae`, install the refreshed `19`-file `herdr-zcode v0.2.0` archive, synchronize `~/.agents/skills/{use-mulgae,use-herdr-zcode}`, restart long-lived `mulgae mcp` servers, and refresh `.mulgae/local.yaml` if needed. Remove this temporary notice in the subsequent cycle once the official `mulgae` release is installed on host.

## Pre-QA Reconciliation and Compatibility Gates

Before release QA, reconcile every material change after the previous release with the open CHANGELOG section and obtain approval for any entry addition, merge, edit, or removal. Commit that exact preparation through `$aquarium:task-commit`, then run a new release-qa pass against the resulting clean exact candidate. After release QA passes, preserve entry text byte-for-byte; a substantive note edit creates a new candidate and requires release QA again.

Before either mode, inspect the worktree, the local and remote `main` commits, the exact release-candidate SHA, and existing tags and GitHub Releases. Stop on unrelated worktree changes, an ambiguous release target, or a conflicting tag or release rather than including or overwriting it.

On `aquarium-test-contract/v2` repositories, pre-QA verification executes `$use-gaori` `base`, `deploy`, and `test-release` on the settled clean candidate prior to release metadata edits. The Podway compatibility gate below belongs to that pre-QA release preparation and Tier-2 Epic/Initiative closeout (`$use-gaori` `deploy` / `make test-deploy`). A development commit or amendment alone does not start or restart it. An explicit compatibility check request may also invoke it outside a release.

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

Release QA keeps its offline disposable-scenario contract. After it passes, Aquarium's managed installed-VM gate uses `make test-vm-host` with `SUITE=release-acceptance` and `MODE=manual`, the selected shared `HAEPARI_HOME` and registered `utm-macos` resource. Under the four-host unification cutover (`EPIC-052`), managed VM execution defaults to AGY primary (`AQUARIUM_GUEST_HOST=agy`); `AQUARIUM_VM_BASELINE_PROFILE` must pin the guest `agy` component alongside `aquarium-plugin`, `codex`, and `podway` (including when bridging from a pre-AGY baseline such as `v0.1.23`). When a candidate modifies cross-host packaging, hooks, or host-runtime contracts, also run the optional `SUITE=four-host-qualification MODE=manual` gate under explicit VM-test authority. TASK-090 qualified the managed host-submission path against its exact installed candidate. Each release still requires its own exact-candidate VM result and final distribution identity checks. The [VM guide](../../tests/vm/README.md#host-submitted-managed-vm-suites) and [operations runbook](haepari-vm-verification.md) own invocation and recovery.

One Job holds the VM from baseline observation through candidate installation, manual cases, evidence staging, verified consumer cleanup, revision-fenced manual completion and native collection/cleanup. Observe meaningful state under the released combination before upgrading. Verify preservation, separately authorized runtime and managed-file updates, fresh native skill discovery, and actual Task/Epic handler startup with initial Executor/Evaluator progression plus bounded release-handler plan readiness, stopping before its settlement commit, pre-QA checks, QA or publication. Retain original case evidence and the declared final consumer inventory. The dedicated test VM retains the tested Aquarium candidate, official Podway v0.2.20 CLI, both exact v0.2.20 skill trees and approved candidate status runtime; consumer cleanup settles run-owned temporary effects and verifies that upgraded state rather than reinstalling the prior release. Supply the sealed `AQUARIUM_VM_PODWAY_RELEASE` input and, for an authentic v0.2.17 baseline, `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`; use fresh Gen2 Store 18 workspaces with Procedure v3 Base and Group v1 while retaining original Store 15 fixtures and session evidence. Rehearse original-writer settlement and separately approved discard or managed update only in the dedicated VM. Master verifies actual skill discovery, readiness and workflow behavior separately. Bind the result to the exact committed pre-metadata candidate and installed combination. In light mode, prior test confirmation must cover this SHA; in full mode, complete the gate before changing version metadata.

Before publication, apply the [final distribution identity contract](../../plugins/aquarium/references/haepari-integration.md#final-distribution-identity): reconcile the release payload with the tested candidate, allowing only its declared manifest-version stamp difference; changed binary, skill or other payload bytes require renewed installed verification. The selected local release gate and publication observations still verify their own metadata and commit/ref claims. Do not publish with a failed or missing required result.

Reusable `tests/vm/` scenarios and the guest-side `make test-vm` retain their candidate-matched contract. Run installation-dependent verification only through release-handler or Master's explicit VM-test authority, outside ordinary `make test` and automatic Task/Epic checks. Checks targeting the same registered shared VM acquire occupancy once at the outer host boundary; guest entrypoints and nested fixtures run inside that Job without recursive acquisition. Master controls VM power; agents never start, stop or reset it. Preparation and helper tests do not establish VM acceptance. EPIC-024's historical manual UTM/Codex results retain their original Haepari-independent meaning.

## Full Release

Synchronize the version across all four host plugin manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), update the pinned validation expectation in `tests/validate.rb`, and change only the CHANGELOG heading from `Unreleased` to the publication date, then run the complete applicable local release gate across all three disjoint `aquarium-test-contract/v2` tiers (`$use-gaori` `base`, `deploy`, and `test-release` — verifying four-host manifest parity via `plugin_manifest.py` and `RELEASE_TAG=v<version> ruby tests/validate.rb`, dirty-worktree-safe Podway/Gaori/Sanho compatibility via `make test-deploy`, fail-closed native host CLI checks via `make test-release`, and deterministic `-dev.<sha12>` per-host candidate reproducibility checks via `tests/vm/candidate_artifact.py`, which do not produce distributable release artifacts):

```bash
RELEASE_TAG=v<version> make test
git --no-pager diff --check <previous-release-tag>
```

Also verify that a deliberately mismatched `RELEASE_TAG` is rejected, and run `$use-gaori` `deploy` (`make test-deploy`) and `test-release` (`make test-release`) for fail-closed compatibility and native host CLI validation (`agy`, `claude`, `zcode`) alongside any other repository-required or change-specific checks. Do not commit or publish when a required check fails or cannot be completed.

## Light Release

Before changing version metadata, show the exact current release-candidate HEAD SHA and ask whether Master has confirmed the required test results for that SHA. Proceed only after an explicit positive answer. If HEAD or functional code changes after that confirmation, obtain confirmation again or switch to a full release.

A light release may change only release metadata: the synchronized version across all four host plugin manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), its pinned validation expectation, and the CHANGELOG heading's publication state without changing entry text. Validate only that release delta locally (when requested, running `$use-gaori` `test-release` / `make test-release` and deterministic `-dev.<sha12>` per-host candidate reproducibility checks via `tests/vm/candidate_artifact.py`; those builds do not establish distribution readiness):

```bash
python3 -B plugins/aquarium/tools/aquarium-status/plugin_manifest.py plugins/aquarium >/dev/null
ruby -c tests/validate.rb
RELEASE_TAG=v<version> ruby tests/validate.rb
git --no-pager diff --check <previous-release-tag>
```

Do not rerun the full Python unit suite or lint unchanged Python files locally in light mode. The release-tag validation is the basic release-contract check. If preparing the release requires functional code changes, stop light mode and ask Master to choose full verification or provide fresh test confirmation for the new candidate.

## Publication

After the selected local gate passes, create one `[REL] Release v<version>` commit. Push `main` first, then create and push an annotated `v<version>` tag and create the GitHub Release from the settled CHANGELOG entries plus a separate validation section. Finally verify that remote `main`, the peeled tag, and the GitHub Release resolve to the intended release commit.

After publication is verified, ask Master for the next planned stable version. Opening its empty `Unreleased` section is a separate non-release commit and push with separate approval. If approval is withheld, leave the published release complete and stop later enrolled commits until one open target exists.

The selected local gate is the release validation authority; this repository does not use GitHub Actions. Do not rewrite or delete a published tag without explicit authorization from Master. A light release reduces duplicated local execution but does not weaken its required local checks or publication-order safeguards.
