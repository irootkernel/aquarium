---
name: release-qa
description: "Run one full scenario-based QA pass for an exact main release candidate, or one bounded confirmation pass after remediated findings. Use when the user explicitly invokes $aquarium:release-qa or $aquarium:release-handler delegates one intended version and candidate."
disable-model-invocation: true
---

# Release QA

> **v2 Redirect:** On `aquarium-test-contract/v2` repositories, route release verification to `$aquarium:release-handler` (5-stage convergence), and route standalone manual E2E checks to `$aquarium:release-handler --manual-e2e [ID|domain|all]` (`--qa-only` alias) using repo-local `tests/manual-e2e/`.
> This skill directory and `scripts/manage_release_qa.py` remain retained on `v0.1.25` strictly for unmigrated `aquarium-test-contract/v1` repositories, 34-skill parity, and `@pytest.mark.legacy_v01_adaptive` test quarantine.

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Assess one exact committed `main` candidate in either `full` or `confirmation` mode. A first pass is always `full` and uses two independent matrices: every active Design Gate and every material release-delta change. A later pass may use `confirmation` only under the bounded contract in [convergence-and-reporting.md](references/convergence-and-reporting.md).

Always read [evidence-residency.md](../../references/evidence-residency.md) and [release-notes.md](../../references/release-notes.md). Treat existing automated checks as already successful and mutate only disposable fixtures under `/tmp` during the QA pass. Every `/tmp` path and executor identity remains local orchestration evidence and never enters tracked documentation. One invocation owns exactly one QA pass and, when a full pass has verified findings, at most one bounded remediation phase. It never starts a second QA pass by itself.

Read these skill-local references at their workflow boundaries:
- Read [delta-and-disposables.md](references/delta-and-disposables.md) before auditing Design Gate enrollment, constructing the release-delta matrix, preparing `/tmp` disposable fixtures, or dispatching fresh scenario executors.
- Read [confirmation-bindings.md](references/confirmation-bindings.md) for fresh fixture paths, candidate identity, declared `native_helper_roots` bindings, and replay provenance during `confirmation` mode.
- Read [convergence-and-reporting.md](references/convergence-and-reporting.md) before admitting `confirmation` mode, freezing full-pass records, settling confirmation evidence, classifying or reporting findings, or handling post-QA remediation and user confirmation stops.

## Authorization and Boundaries

Explicit invocation by the user, or an exact candidate handoff from an explicitly invoked `$aquarium:release-handler`, authorizes read-only release discovery against the configured Git remote and hosting Releases, including use by those clients of already-configured ambient authentication without exposing credential material.

It also authorizes creation and mutation of bounded `/tmp` fixtures, fresh subagents for local QA, and the smallest local source, test, or documentation remediation directly required by verified findings after the QA pass completes. Run only focused checks needed to verify that remediation; the repository release policy remains authoritative for any later full gate.

On Antigravity (AGY), use `invoke_subagent(TypeName="research")` only for auxiliary static inspection that fills no required cluster or scenario coverage, dispatch every `release-qa` scenario cluster (including static-only clusters, each writing `aquarium-release-qa-cluster-result/v1` JSON under `/tmp`) to narrowed `define_subagent(EnableWriteTools=true, EnableMCPTools=false, EnableSubagentTools=false)` + `invoke_subagent(Workspace="inherit")` (`self` fallback; mutating only each cluster's assigned `/tmp` fixture with `HOME`/tool home redirected under `/tmp`), and default bounded post-QA remediation for `release-handler`-enclosed callers to sole-Writer `invoke_subagent(TypeName="self", Workspace="inherit")` (standalone QA remediation stays with the Coordinator per [convergence-and-reporting.md](references/convergence-and-reporting.md)) under [aquarium-agy-runtime.md](../../rules/aquarium-agy-runtime.md). Call `swarm` only when Master invokes `/swarm` or explicitly approves CO's `swarm` proposal for Master-directed model pinning (`swarm{action:"models"}`) or broad parallel board coordination, enforcing pre-approved active-swarm `swarm{action:"model"}`, self-contained worker briefs, `/tmp` JSON isolation, `share` settlement + patch-harvest before `kill`, `status` helper verification, and CO-only real-repo/workspace/global Podway/Sorage/Haeryong/staging/commit mutations in [aquarium-agy-runtime.md](../../rules/aquarium-agy-runtime.md) (never `plugins/aquarium/agents/` or `/teamwork`).

It does not authorize staging, commits, pushes, tags, releases, networked or live product scenarios, credential inspection or changes, new authentication, global installation or configuration, persistent daemons, or a second QA pass. Preserve unrelated work. Stop before remediation when a finding needs a material product choice, authority expansion, or unrelated refactor, and report that decision instead.

## Enclosing release-handler caller

When `release-handler` calls this leaf, the same Coordinator retains QA
adjudication and directly assigns fresh scenario Executors. Follow its
[preparation and QA handoffs](../release-handler/references/release-preparation.md)
for independent readiness before full QA and, after deterministic manifest
preparation, before `begin-confirmation` creates its claim. Supply only the
assessed physical manifest path, compare its helper-native canonical digest and
unchanged bytes before begin, and verify the actual claim's `manifest` and
`manifest_digest` against that assessed binding before dispatch. Superseded valid
manifests remain retained but are never selected. A mismatch stops dispatch and
reconciles the same operation; native exact-request claim/settlement recovery
remains available without replaying submitted scenarios or adding an attempt.

For this caller, finish and preserve the complete original full-pass report,
verdict and frozen evidence before remediation. One authorized correction
Executor performs the bounded edits and focused checks and returns its actual
handoff. The same Coordinator adjudicates that handoff and keeps the actual
explicit-confirmation stop below; it does not remediate source itself. Enclosing
context grants no extra effects, coverage exception or change to QA verdicts.
Standalone invocation keeps the existing remediation and admission behavior
without a new Evaluator cycle.

## Establish the Release Contract

1. Resolve the Git root and read all applicable instructions and release policy. Inspect the worktree, conflicts, current branch, `HEAD`, local `main`, configured upstream branch, live remote `main`, existing tags, and configured hosting Releases. Record the exact candidate SHA.
2. Require a clean worktree, `HEAD` equal to local `main`, and one unambiguous configured upstream that identifies the publication remote's `main` branch. Query live remote `main`; do not use the cached upstream-tracking SHA as candidate identity. Permit the candidate when live remote `main` equals the candidate or is a verified ancestor of it, and record the remote SHA and relationship without pushing.
   - Return `INCOMPLETE` when remote access fails, remote `main` is absent, its object or ancestry cannot be established without fetching, the candidate is behind remote `main`, or the refs have diverged. Never fetch, merge, switch branches, stash, or clean to repair the state.
   - Permit the configured Git and hosting clients to use existing ambient authentication for private repositories, but never inspect, read, copy, print, persist, refresh, or reconfigure credential material and never initiate an authentication flow.
   - Treat read-only remote and hosting metadata lookup needed to establish those facts as explicitly authorized release discovery, not scenario authorization. A locally ahead candidate remains unpublished release state, not an evidence gap.
3. Accept an intended release version supplied by the user. Otherwise follow repository version policy; when none exists, propose the next patch after the latest stable release and obtain confirmation before QA. Treat the intended version as the prospective release identifier, not as a required value in candidate files. Do not edit version metadata.
   - Proceed whether committed version metadata still names the previous release or already names the intended version. Neither state is an `INCOMPLETE` condition or finding by itself.
   - When the candidate already contains the intended version, include that version change in the release delta and inspect its manifest, documentation, and pinned-validation consistency.
   - Do not run tag-time validators or require target-version metadata merely to establish the QA candidate. A dirty worktree still prevents an exact committed candidate under step 2, regardless of which files are dirty.
4. Resolve the previous release from the latest non-draft, non-prerelease published Release reachable from the candidate, or from an exact tag explicitly confirmed by the user. Stop on conflicting tags or Releases, an existing target-version tag or Release, or a baseline not contained in the candidate.
5. When no release tag exists, ask whether this is the first release and confirm its intended version. After confirmation, use the full reachable history and current public surface as new-release scope, with no regression baseline. Record `baseline_mode=first_release` with null `previous_release` and `baseline_sha`; cover every reachable commit, including the root, and every path in the current tree. For an established release, use `baseline_mode=previous_release` and preserve both its ref and exact resolved SHA. Without confirmation return `INCOMPLETE`.
6. Define the delta solely from Git history as every commit after the previous release through the candidate, independent of the version currently recorded in candidate files. For example, with previous release `v0.2.3`, ten later candidate commits, and intended version `v0.2.4`, cover all ten commits whether the files still say `v0.2.3` or already say `v0.2.4`. When that range is empty, report that there is no release delta and return `INCOMPLETE` rather than `PASS`.
7. When Project Configuration declares `Aquarium release notes: <repository-relative-path>`, require one regular non-symlink tracked Markdown authority with exactly one open section matching the intended version. Require a completed section for the previous release only when step 4 established one; a confirmed first release instead requires no completed release section and invokes the release-handler inspector with `--first-release`.
   - Run the inspector when available and treat its JSON as structural evidence only. A missing, unsafe, ambiguous, or structurally invalid enrolled authority makes the result `INCOMPLETE`; semantic omissions or incorrect shipped claims are findings.

The previous release is assumed to work. Inspect its committed code, documentation, and tests only to reconstruct established behavior; do not check it out or execute it.

## Mode Selection, Execution Matrices, and Helper Convergence

1. **Mode selection**: Run `full` mode unless the enclosing release workflow supplies a verified `/tmp` confirmation manifest (`confirmation_attempt: 1`) matching the retained full-pass record. Admit confirmation only by running `<skill-directory>/scripts/manage_release_qa.py begin-confirmation --input <begin.json>` before dispatch, applying [confirmation-bindings.md](references/confirmation-bindings.md) and [convergence-and-reporting.md](references/convergence-and-reporting.md).
2. **Design Gate and release-delta execution**: Follow [delta-and-disposables.md](references/delta-and-disposables.md) and [design-gates.md](../../references/design-gates.md) to verify Design Gate enrollment from reachable history, map every commit and material changed surface (and enrolled release notes under [release-notes.md](../../references/release-notes.md)) without using existing automated tests/validators as delta evidence, isolate all execution under a physical `mktemp -d /tmp/release-qa.XXXXXX` (`pwd -P`) root with [artifact cleanup](../../references/artifact-cleanup.md), and dispatch fresh subagents writing `aquarium-release-qa-cluster-result/v1` files.
3. **Verdict convergence and helper persistence**: Follow [convergence-and-reporting.md](references/convergence-and-reporting.md) for overall verdict precedence (`INCOMPLETE` before `FINDINGS` before `PASS`), full-mode `<skill-directory>/scripts/manage_release_qa.py freeze-full --input <full-pass.json> --output <evidence-root>/confirmation-record.json`, confirmation-mode `<skill-directory>/scripts/manage_release_qa.py finish-confirmation --input <finish.json> --output <confirmation-root>/confirmation-result.json`, finding classification (`Critical`/`High`/`Medium`/`Low`), full-mode post-`FINDINGS` smallest remediation + explicit user confirmation stop, and confirmation-mode single-attempt stop rules. Version metadata timing never narrows the full-pass delta or substitutes for scenario evidence.
