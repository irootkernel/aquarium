---
name: test-setup
description: "Audit, propose, and configure Aquarium's common Make or Bun testing contract for one repository, including evidence-backed legacy waivers. Use when the user explicitly invokes $aquarium:test-setup for test infrastructure or TESTING.md setup."
disable-model-invocation: true
---

# Test Setup

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Establish one repository's common test entrypoints and evidence without turning missing coverage into a passing facade. This standalone setup workflow may operate independently of roadmap tasks, but it never stages, commits, pushes, publishes, creates Aquarium state, or advances a Podway session.

Read [contract.md](references/contract.md), then read the applicable sections of [profiles.md](references/profiles.md) after detecting the repository languages and root orchestration authority.

When called by [setup](../setup/SKILL.md), retain its bounded established facts,
refresh affected state and reuse concrete covered approvals under the
[phase handoff contract](../../references/setup-orchestration.md). Preserve an
existing candidate’s original change-origin. This child records no native
development attempt.

## Establish the Repository

1. Resolve one Git root and read every applicable instruction file.
2. Inspect HEAD, branch, upstream, staged, unstaged, untracked, and conflicted state. Preserve unrelated work.
3. Require the supplied repository root itself to be a regular non-symlink directory. Read only regular non-symlink root Makefiles, package manifests and lockfiles, test configuration, CI, existing test suites, public usage documentation, non-secret environment setup, root `TESTING.md` when present, and repository product source and public-interface definitions needed to assess the setup prerequisites. Reject any symlinked input or ancestor before reading it. Reading product source does not authorize executing it.
   Never open `.env*`, authentication, key, token, secret, credential stores, or credential-named paths. Do not emit raw authority contents or inline credential values from ordinary source, test, manifest, or Make files read for structural inspection. Derive variable names only from non-secret documentation or templates proven to contain placeholders, or from redacted output of the owning tool; report a gap when values would be required.
4. Resolve this skill's directory and run `python3 -I <skill-directory>/scripts/inspect_testing.py --repository <git-root>`. Treat its JSON as conservative structural evidence only: it does not execute Make, Bun, tests, formatters, package hooks, or arbitrary project code and cannot prove test semantics or waiver equivalence.
5. If Python is unavailable or the inspection fails, report the gap and perform the same read-only inspection manually. Do not install a runtime or dependency as a fallback.

Use Make ownership for new configurations across languages. Preserve explicit profiles that agree with aggregate ownership and correct existing Make-to-Bun aggregate adapters. Use the [profile declarations](references/profiles.md#make) for new and unenrolled configurations; report stale declarations as blocking mismatches.

Inspect product modules separately from helper scripts, tests, docs, fixtures, vendor and generated trees. The inspector reports manifest candidates. Confirm actual workspace declarations, source and public behavior, including products named `tools` or `scripts` and products under normally excluded trees. Resolve unknown languages and ambiguous roles before claiming complete discovery. The inspector records unsupported or absent supported languages, unreadable manifests and symlinked candidates as gaps without reading symlink targets. Conventional fixture trees, including `testdata`, remain excluded candidates requiring manual review when the product boundary differs. A TypeScript subproject does not displace a polyglot repository's root Make authority. If multiple plausible product roots remain after inspection, ask the user to select the intended root before drafting changes.

Check the shared [setup prerequisites](references/contract.md#setup-prerequisites) against the implementation and its public usage evidence before auditing for a setup proposal. If any prerequisite is absent or unverifiable, stop without proposing or applying setup files. Report the missing evidence, the implementation needed, and when to invoke `test-setup` again. The inspector's selected profile and structural status do not establish product readiness.

## Audit the Contract

Build a rule-by-rule matrix using the stable `AQTEST-*` IDs in the contract reference. For each rule report `conforming`, `nonconforming`, `not applicable`, `waived`, or `unverifiable` with exact file and command evidence. Reject repeated stage prerequisites, leaf reentry and Make/Bun cycles. Bind TypeScript framework evidence to actual reachable Make and Bun handlers. Inspect Python harness frameworks independently of the product language and apply any waiver only to the affected layer. For `AQTEST-009`, compare manifest and lockfile declarations, runner configuration, commands, imports, and representative tests with the canonical framework profile; a dependency name alone does not prove that the suite uses it.

Inspect the actual tests rather than trusting names. Unit scope is one isolated logical unit, not necessarily one source file. Integration scope may cross internal packages or components but must not depend on a separately managed database, container, network service, or live provider. End-to-end scope must drive a production-equivalent artifact only through public CLI, API, browser, or device interfaces.

Do not accept a successful empty target, unconditional skip, marker file, test count, directory name, or green CI badge as semantic coverage. A required target may report `not applicable` only when the layer has no possible subject in this product and `TESTING.md` records the evidence; absent coverage is not `not applicable`.

## Resolve Legacy Waivers

Waivers are available only for a pre-existing test arrangement whose relevant history predates the first `test-setup` proposal. They do not apply to a new project or new test design.

Before proposing one waiver:

1. Identify the exact waivable rule, existing implementation, evidence of equivalent or stronger behavior, migration risk, residual risk, and revalidation triggers.
2. Reject a waiver for common entrypoints, serial fail-fast execution, unit or integration isolation, silent E2E skipping, or production-environment safety.
3. Ask Master to approve that exact waiver. Approval of setup, another waiver, or the final file diff is not waiver approval.
4. Record only an approved waiver in `TESTING.md`; never make a Make or Bun handler read the document to bypass a test.

An existing npm, pnpm, or Yarn TypeScript project may retain its package manager only through an approved `AQTEST-008` waiver while preserving the common stage entrypoints and valid aggregate ownership. An existing nonstandard but equivalent black-box E2E runner uses the same rule.

For an existing noncanonical layer, propose migration to the canonical framework, then evaluate a concrete legacy exception when warranted. An existing noncanonical test framework uses `AQTEST-009`; its waiver may preserve that framework for subsequent tests in the same existing layer to prevent intra-project fragmentation, but never authorizes a newly introduced layer. Revalidate a waiver when any named trigger in the contract occurs.

## Align Optional Gaori Evidence

Gaori remains optional. Its absence is not a test-contract defect, and this skill does not install or update it. When `.gaori/tester.yaml` exists or Master explicitly includes Gaori mapping in the proposal, read the Gaori section of [profiles.md](references/profiles.md), inspect the exact command output family, and map only single-format commands to specialized parsers. Keep aggregate and mixed-output stages on `generic`.

If a Gaori binary is already available, read-only `gaori --json parsers list` and `gaori --json parsers catalog` are permitted availability checks. Decode both with R1-07 exact-schema-value dual-read rules (`gaori.parsers-list/v1` and `gaori.parsers-catalog/v1`, keeping `data.schema_version: "gaori-parser-catalog.v1"`), fall back to flat JSON when top-level `"schema"` is absent, and fail closed on unrecognized schemas or `gaori.error/v1`. They do not prove support maturity or parser correctness. Do not run Gaori tests, change the Gaori repository, or claim cross-repository synchronization from Aquarium configuration alone.

## Propose the Complete Change

Reuse existing suites and commands before adding structure. Map extra gates into the nearest common stage instead of inserting peer stages into the aggregate. Do not duplicate a handler behind Make and Bun or replace meaningful existing coverage merely to normalize file layout.

When coverage is missing, design and include meaningful scenarios that prove the layer's boundary. Do not create placeholders or passing no-op tests. If complete coverage requires unresolved product behavior, credentials, production-like infrastructure, or a material test hook, resolve that decision before presenting an applicable proposal.

Include the [runtime and dependency preflight](references/profiles.md#runtime-and-dependency-preparation) in proposed handlers for adopted project toolchains. Preserve project declarations; refuse missing or unverifiable prerequisites before native execution. Use language-native noninteractive output and verify passing and failing output separately from Gaori extraction. Never install dependencies or runtimes in a test handler.

Prepare one complete diff for every affected Makefile, package manifest, lockfile, test, test-only environment definition, and root `TESTING.md`. State which commands can rewrite source, create processes, bind ports, create containers or volumes, contact a sandbox service, or incur cost. The proposal may include test-only setup and reset hooks, but they must be unavailable in production and may support setup, cleanup, or observation only; assertions still exercise public behavior.

Use structured ask/answer when available to request `Apply exactly this diff`, `Revise proposal`, or `Do not apply`. Snapshot every proposed target before asking. Re-read them immediately before mutation and discard approval if any target changed.

## Apply and Verify

Follow [artifact cleanup](../../references/artifact-cleanup.md) for disposable
verification copies, fixture builds and check outputs. Include their creation
and removal in the proposed scope, then return verified cleanup or retained paths
with their reason, owner and end condition. Unresolved cleanup prevents successful
workflow completion; it does not rewrite the test-contract inspection result.

Apply only the approved diff. Do not stage or modify unrelated files.

Run the inspector again first. Then run focused static checks for the changed test infrastructure. `test-prepare` intentionally applies meaning-preserving formatting; when unrelated dirty files fall within its formatter scope, do not run it in the original worktree. Use a faithful disposable copy when feasible or report the unresolved verification gap without touching that work.

Approval to apply files does not authorize a test that creates containers, databases, external sandbox resources, paid requests, or other persistent or network effects. Before such an E2E run, disclose exact endpoints, environment-identity checks, credential variable names without values, resources created and deleted, cleanup behavior, and cost boundary, then obtain separate approval. Fail before resource mutation when the target cannot be proven non-production. Missing prerequisites fail the complete gate; never convert them into a successful skip.

After authorized checks, compare the worktree with the pre-run snapshot. Classify formatter changes as test-owned only when they were disclosed and occurred before the behavioral stages. Any unexpected or unrelated mutation invalidates the run as completion evidence and must be reported without destructive rollback.

## Report

Lead the user-facing report with the test-setup goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped/unauthorized checks, or gaps), and any remaining next step naming who acts, then provide the required workflow evidence below; keep `change-origin` and closed JSON result schemas unchanged.

When approved repository files changed, include their verified `change-origin` in the workflow result for a later separately authorized commit. Preserve an inherited coordinator owner when applicable. Report the origin separately from native receipts and closed JSON result schemas; it grants no staging or commit authority.

Return the repository and selected profile, structural inspection schema and status, rule matrix, exact handlers, applied files, approved waivers and triggers, test environment isolation, commands and exit codes, formatter changes, skipped or unauthorized checks, remaining evidence gaps, and separate staging, commit, and publication state.

Report `configured but unverified` when the files conform but a required complete gate was not authorized or could not run. Do not claim complete setup from structural inspection, documentation, or focused unit checks alone.
