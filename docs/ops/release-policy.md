# Aquarium Release Policy

This document is Aquarium's normative repository release policy and complete release-gate authority, designated by root [`AGENTS.md`](../../AGENTS.md). Follow it together with `$aquarium:release-handler`, `$aquarium:release-qa`, [`TESTING.md`](../../TESTING.md), and [`Makefile`](../../Makefile).

When Master asks to release `main`, use `$aquarium:release-handler` and establish the release mode before making release changes. Ask whether to use `full` or `light` unless Master already selected one explicitly. If Master did not provide a version, propose the open CHANGELOG version and obtain confirmation before changing version metadata.

## v0.1.23 Release Prerequisite

Aquarium v0.1.23 must not be released until `aquarium-dev` retirement is complete and verified against the [roadmap release prerequisite](../roadmap/README.md#v0123-release-prerequisite). At release readiness, apply its rules for candidate source, the installed host transition and evidence: resolve EPIC-033's accepted source and closeout commits, verify their inclusion in the release candidate, inspect subsequent changes and retain the acceptance and host-observation references. Both full and light releases require the complete prerequisite; passing tests or release QA does not replace it. This condition grants no authority to change host state, install or publish, and does not carry SHA-bound compatibility results or light confirmation to another candidate.

## Pre-QA Reconciliation and Compatibility Gates

Before release QA, reconcile every material change after the previous release with the open CHANGELOG section and obtain approval for any entry addition, merge, edit, or removal. Commit that exact preparation through `$aquarium:task-commit`, then run a new release-qa pass against the resulting clean exact candidate. After release QA passes, preserve entry text byte-for-byte; a substantive note edit creates a new candidate and requires release QA again.

Before either mode, inspect the worktree, the local and remote `main` commits, the exact release-candidate SHA, and existing tags and GitHub Releases. Stop on unrelated worktree changes, an ambiguous release target, or a conflicting tag or release rather than including or overwriting it.

The Podway compatibility gate below belongs to release preparation. A development commit or amendment does not start or restart it. An explicit compatibility check request may invoke it outside a release.

For the v0.1.24 Podway cutover, verify the official v0.2.19 Apple Silicon
archive and checksum, provenance, extracted executable, release source and
manifest identity. Run the exact-artifact gate in a disposable physical Git
checkout under `/tmp` with no live `.podway/runtime/`. Use a physical absolute
`PODWAY_BIN` for the extracted executable. The v0.2.19 gate requires the
TASK-239 compatibility harness. Run it before release QA through the configured
Gaori command:

```bash
PODWAY_BIN=<absolute-path-to-extracted-v0.2.19-podway> gaori run test-podway-compat
```

The invocation above expresses the required command and environment; it does not bypass the installed `$use-gaori` skill's execution and completion-waiting policy. The executing agent must load that skill and let it select the supported transport. An attached MCP path is eligible only when it demonstrably preserves the exact `PODWAY_BIN`; changing the agent shell environment does not prove that an already running MCP server received it. When the native contract requires CLI execution, start the CLI once and await that same process handle. Do not start another MCP server, restart an attached server, or alter host configuration to manufacture eligibility.

The configured Gaori command wraps the authoritative `make test-podway-compat` target with its repository-owned timeout. If Gaori is unavailable, run that Make target directly with the same `PODWAY_BIN`; do not replace the configured command with an ad hoc Gaori run that uses the shorter default timeout. A local development binary is development-contract evidence only and cannot satisfy this distribution gate. In light mode, the required prior test confirmation must cover this result for the exact Aquarium candidate SHA; in full mode, run it in addition to the complete local release gate. Podway's own exact release-candidate gate remains authoritative for runtime record enforcement and Podway distribution readiness.

Complete applicable functional verification during development, before release preparation. Verification that requires installing a candidate still runs only in the dedicated UTM VM. A local check may run a candidate binary by explicit path, such as `PODWAY_BIN`, only against disposable fixtures; run it in the UTM VM when it could touch host state. A breaking change must pass that installed UTM VM verification before release. A change is breaking when existing users need an update, migration, or manual step, or when another tool must change with it; decide this during Epic planning and record it in the Epic dossier. Preserve actual functional results separately from release acceptance; release acceptance does not replace those results or repeat the full feature suite.

## Managed Installed-VM Gate

Release QA keeps its offline disposable-scenario contract. After it passes, Aquarium's managed installed-VM gate uses `make test-vm-host` with `SUITE=release-acceptance` and `MODE=manual`, the selected shared `HAEPARI_HOME` and registered `utm-macos` resource. TASK-090 qualified this managed path against its exact installed candidate. Each release still requires its own exact-candidate VM result and final distribution identity checks. The [VM guide](../../tests/vm/README.md#host-submitted-managed-vm-suites) and [operations runbook](haepari-vm-verification.md) own invocation and recovery.

One Job holds the VM from baseline observation through candidate installation, manual cases, evidence staging, verified consumer cleanup, revision-fenced manual completion and native collection/cleanup. Observe meaningful state under the released combination before upgrading. Verify preservation, separately authorized runtime and managed-file updates, fresh native skill discovery, and actual Task/Epic handler startup with initial Executor/Evaluator progression plus bounded release-handler plan readiness, stopping before its settlement commit, pre-QA checks, QA or publication. Retain original case evidence and the declared final consumer inventory. The dedicated test VM retains the tested Aquarium candidate, official Podway v0.2.19 CLI, both exact v0.2.19 skill trees and approved candidate status runtime; consumer cleanup settles run-owned temporary effects and verifies that upgraded state rather than reinstalling the prior release. Supply the sealed `AQUARIUM_VM_PODWAY_RELEASE` input and, for an authentic v0.2.17 baseline, `AQUARIUM_VM_PODWAY_PREVIOUS_RELEASE`; use fresh Gen2 Store 16 workspaces with Procedure v3 Base and Group v1 while retaining original Store 15 fixtures and session evidence. Rehearse original-writer settlement and separately approved discard or managed update only in the dedicated VM. Master verifies actual skill discovery, readiness and workflow behavior separately. Bind the result to the exact committed pre-metadata candidate and installed combination. In light mode, prior test confirmation must cover this SHA; in full mode, complete the gate before changing version metadata.

Before publication, apply the [final distribution identity contract](../../plugins/aquarium/references/haepari-integration.md#final-distribution-identity): reconcile the release payload with the tested candidate, allowing only its declared manifest-version stamp difference; changed binary, skill or other payload bytes require renewed installed verification. The selected local release gate and publication observations still verify their own metadata and commit/ref claims. Do not publish with a failed or missing required result.

Reusable `tests/vm/` scenarios and the guest-side `make test-vm` retain their candidate-matched contract. Run installation-dependent verification only through release-handler or Master's explicit VM-test authority, outside ordinary `make test` and automatic Task/Epic checks. Checks targeting the same registered shared VM acquire occupancy once at the outer host boundary; guest entrypoints and nested fixtures run inside that Job without recursive acquisition. Master controls VM power; agents never start, stop or reset it. Preparation and helper tests do not establish VM acceptance. EPIC-024's historical manual UTM/Codex results retain their original Haepari-independent meaning.

## Full Release

Update the plugin manifest version, its pinned validation expectation, and only the CHANGELOG heading from `Unreleased` to the publication date, then run the complete applicable local release gate:

```bash
RELEASE_TAG=v<version> make test
git --no-pager diff --check <previous-release-tag>
```

Also verify that a deliberately mismatched `RELEASE_TAG` is rejected, and run any additional repository-required or change-specific checks. Do not commit or publish when a required check fails or cannot be completed.

## Light Release

Before changing version metadata, show the exact current release-candidate HEAD SHA and ask whether Master has confirmed the required test results for that SHA. Proceed only after an explicit positive answer. If HEAD or functional code changes after that confirmation, obtain confirmation again or switch to a full release.

A light release may change only release metadata: the plugin manifest version, its pinned validation expectation, and the CHANGELOG heading's publication state without changing entry text. Validate only that release delta locally:

```bash
python3 -m json.tool plugins/aquarium/.codex-plugin/plugin.json >/dev/null
ruby -c tests/validate.rb
RELEASE_TAG=v<version> ruby tests/validate.rb
git --no-pager diff --check <previous-release-tag>
```

Do not rerun the full Python unit suite or lint unchanged Python files locally in light mode. The release-tag validation is the basic release-contract check. If preparing the release requires functional code changes, stop light mode and ask Master to choose full verification or provide fresh test confirmation for the new candidate.

## Publication

After the selected local gate passes, create one `[REL] Release v<version>` commit. Push `main` first, then create and push an annotated `v<version>` tag and create the GitHub Release from the settled CHANGELOG entries plus a separate validation section. Finally verify that remote `main`, the peeled tag, and the GitHub Release resolve to the intended release commit.

After publication is verified, ask Master for the next planned stable version. Opening its empty `Unreleased` section is a separate non-release commit and push with separate approval. If approval is withheld, leave the published release complete and stop later enrolled commits until one open target exists.

The selected local gate is the release validation authority; this repository does not use GitHub Actions. Do not rewrite or delete a published tag without explicit authorization from Master. A light release reduces duplicated local execution but does not weaken its required local checks or publication-order safeguards.
