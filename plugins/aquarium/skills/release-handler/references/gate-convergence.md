# Release Gate Convergence

Read this reference alongside [release-handler](../SKILL.md) to govern Stage 1–3
pre-freeze convergence, Stage 5 dieted post-freeze gates, failure diagnosis, and
one-time QA-neutral direct-child reuse without weakening repository gates or
binding prior evidence to an unverified candidate.

## Delivery and gate order

The Coordinator assigns approved metadata edits and authorized gate commands to
a bounded Executor, consuming its actual diff, candidate identity, command/input/
environment records, original exits and outputs, tracked-state comparisons, and
cleanup handoff. Assign an authorized correction to one mutating Executor; retain
its exact edits, focused results, and diagnostic suffix evidence. The Coordinator
keeps approvals, `task-commit` handoffs, and publication control. Readiness and
rework reports supply no execution, correction, or Git authority.

Follow the repository's Stage 5 gate/commit order after Stage 1–3 convergence
and Stage 4 code freeze:

- **Packaged `v2` repos declaring `make release` (`commit-before-gate`):**
  Commit the approved metadata-only delta (`[REL] Release v<version>`,
  `release_sha`) via `$aquarium:task-commit` (`intentional no-note`), inspect
  the clean post-hook commit, and run dieted `make release` (`$use-gaori`
  `release`) once on that exact commit (`release-preflight` + packaging into
  gitignored `RELEASE_DIR ?= release` + `release-manifest.json` `release_sha`
  binding and bundle smoke, plus `tide check --cli [--mcp]` where enrolled)
  **without** re-running `base`, `deploy`, or `test-release`. Record the
  policy-later gate as inapplicable to the commit boundary only, globally
  unverified, and required before publication.
- **`AQTEST-007` omitted-`make release` plugin/source repos like `aquarium`
  (`gate-before-commit`):** Validate the metadata-only delta on identified
  bytes before `[REL] Release v<version>`: in `full` mode, run
  `plugin_manifest.py`, `RELEASE_TAG=v<version> ruby tests/validate.rb` +
  intentional mismatch rejection,
  `git --no-pager diff --check <previous-release-tag>`, and deterministic
  `candidate_artifact.py` 4-host repro; in `light` mode, run
  `plugin_manifest.py`, `ruby -c tests/validate.rb`,
  `RELEASE_TAG=v<version> ruby tests/validate.rb`, and
  `git --no-pager diff --check <previous-release-tag>` (running `test-release`
  and `candidate_artifact.py` 4-host repro only when requested or when
  packaging inputs changed). Both modes skip redundant unchanged Python
  `base`/`deploy`/`test-release` reruns already converged in Stage 1 on
  `release_basis` or its direct parent before a `tests/manual-e2e/**`-only
  Stage 3 curation child, unless functional/validation files changed or Master
  requests full re-execution.
  After `task-commit`, inspect the actual post-hook tree, sole `release_basis`
  parent, and metadata-only delta before binding passing evidence to
  `release_sha`. Material hook changes invalidate affected evidence.

If a commit-first Stage 5 gate fails, trigger **`Conditional Stop 1-A`**: preserve the unpushed local release commit
and report its identity and failure. Diagnostics may continue within authority
while preserving it. Stop before any correction requiring history changes until
the user authorizes disposition of that exact commit. Do not reset, amend,
automatically restore metadata over it, or replay publication. The disposition
must establish the resulting candidate and renew affected evidence.

## Rebind Pre-QA Evidence

On `aquarium-test-contract/v2` repositories, the clean committed candidate
after changelog settlement owns **Stage 1** automated 3-tier convergence:
outer-layer `$use-gaori` `base` (`make test`) -> `deploy` (`make test-deploy`)
-> `test-release` (`make test-release`, when applicable), with exact artifact,
checksum, command, environment, and transport recorded. A development commit
alone does not start a release gate.

- Any Stage 1 fix commit or Stage 2 defect-fix commit changes the candidate and
  loops back through **Stage 1 (all 3 tiers)** (plus **Stage 2** for any fix
  affecting behavior/tests after Stage 2 begins) before proceeding.
- Any Stage 3 executable `tests/` addition outside `tests/manual-e2e/**`
  commits under `Gate 1`'s bounded non-distributed test-curation authority (no
  mid-stage prompt when approved `CHANGELOG.md` semantics are preserved), loops
  back through **Stage 1 (all 3 tiers)**, and **re-establishes
  `qa_evidence_candidate_sha` on the resulting clean SHA** (fresh Stage 2
  zero-delta confirmation / `Delta + Touched` re-verification; never carrying a
  stale prior-SHA `qa_evidence_candidate_sha` across an unapproved commit) so
  `v5` binds cleanly as `exact` (`equal`, `0`). Any distributed/production/skill
  edit or `CHANGELOG.md` semantic change pauses at **`Conditional Stop 1-A`**
  for fresh user direction before committing and re-running Stage 1 + Stage 2.
- In `light` mode, obtain fresh exact-SHA positive confirmation whenever the
  candidate changes, or explicitly switch to full verification.

Carry evidence forward only when repository policy explicitly allows that exact
equivalence; a QA-neutral direct-child decision below does not transfer
SHA-bound compatibility results or light confirmation. Keep Stage 1 3-tier
evidence, Stage 2 Manual E2E evidence (`qa_evidence_candidate_sha`), installed
VM evidence, and Stage 5 release-gate evidence (`release_sha`) distinct.

## Freeze Public Checkpoints

Read the repository release policy, executable test authority, and `TESTING.md`
when enrolled. Before the first Stage 5 gate command, freeze the ordered
checkpoint inventory and each objective pass condition, including expected
rejections (such as mismatched `RELEASE_TAG`).

A resumable checkpoint must be an independently invocable stage declared by
repository authority. The `aquarium-test-contract/v2` test contract exposes
`prepare`, `unit`, `int`, and `e2e` in order within `base`, with disjoint
`deploy` and `test-release` tiers converged in Stage 1. On repositories
declaring dieted `make release` (replacing retired `make dist*`), invoke
`$use-gaori` `release` **once** post-freeze in Stage 5 (`release-preflight` +
packaging into gitignored `RELEASE_DIR ?= release` + `release-manifest.json`
`release_sha` binding and bundle smoke, **forbidding** recursive `test`,
`test-deploy`, `test-release`, or `test-*` calls; standalone positive
`release.timeout_sec` packaging budget). Never split recipe lines, infer
checkpoints from output, treat `make -n` as authority, or reconstruct shell
state.

When no safe checkpoint exists, the aggregate itself is the only checkpoint. A
change to frozen commands, stage topology, pass conditions, or an earlier
stage's outputs invalidates all suffix progress.

Show the aggregate commands and every possible suffix command before execution
and bind explicit authority for the bounded convergence cycle inside **`Gate 1:
Release Execution Envelope`** (or a separate standalone grant outside an
envelope). Authority for one invocation does not authorize suffix or final
reruns outside the approved envelope, and no execution authority survives a new
handler invocation. A failed final aggregate ends the authorized cycle; obtain
fresh explicit authority before running again.

## Diagnose From the Failure

Run the authoritative Stage 5 aggregate first. When checkpoint `i` fails,
classify whether the failure is a candidate defect, release-metadata defect,
missing prerequisite, environment limitation, or evidence gap. Do not edit
source, change an environment, install a dependency, or broaden authority merely
to keep the gate moving.

After an authorized correction, rerun checkpoint `i` and every later frozen
checkpoint in order. If checkpoint `j` fails, correct it and rerun `j` through
the end. A completed suffix is diagnostic evidence only; it is never release-gate
`PASS` evidence.

Once a suffix reaches the end, determine whether its corrections require a
candidate commit. When they do, settle and bind that candidate under the
sections below before the final aggregate. A completed suffix never authorizes
release or publication by itself.

## Settle One Correction Commit

When a Stage 5 candidate correction commit is required and release metadata is
still uncommitted under `gate-before-commit` policy, have the authorized
Executor restore only that metadata to the exact `release_basis` state,
including the open `Unreleased` heading, without changing settled entry text.
The commit-first stop above takes precedence when a release commit already
exists. Collect verified corrections from one suffix cycle into one exact
reviewed commit via `$aquarium:task-commit` (never amending an earlier
correction commit or hiding functional work in the release commit).

Repository-authorized release metadata remains outside that correction commit:
published version, pinned validation expectation, the release heading's date
transition, and deterministic release links. A correction limited to that
allowlist may remain in the metadata-only `[REL] Release v<version>` commit when
entry text is unchanged.

A correction to product or runtime code, skills, Procedures, public docs,
release-note entry text, dependencies or locks, build, packaging, installation,
or release contracts changes QA scope. On `v2` repositories, route it back
through Stage 1 (all 3 tiers) and Stage 2 (`Delta + Touched` Manual E2E). On
legacy `v1` repositories, stop for a new full `$aquarium:release-qa` pass with
explicit authority because a release-gate finding cannot enter the confirmation
exception.

## Reuse QA Once for a Neutral Direct Child

On `aquarium-test-contract/v2` repositories, `approved_qa_neutral_descendant`
is restricted strictly to at most **one** non-distributed
`tests/manual-e2e/**`-only Stage 3 Markdown catalog curation direct-child
commit immediately after Stage 2 passes on `qa_evidence_candidate_sha`,
validated with read-only `$use-gaori` `prepare` (executable `tests/` additions
outside `tests/manual-e2e/**` never qualify; they loop back through Stage 1
and re-establish `qa_evidence_candidate_sha` on the new SHA for `exact`). Any
broader `test-harness` or internal-support reuse applies **solely to legacy
unmigrated `aquarium-test-contract/v1` repositories**. The handler may apply this one-time reuse for exactly one direct-child commit
under **`Gate 1`'s conditional one-time `approved_qa_neutral_descendant`
pre-authorization** (or a standalone approval of the exact diff and equivalence
decision) only when every condition below is proven by the independent Evaluator:

- the prior PASS candidate SHA (`qa_evidence_candidate_sha`), retained evidence
  root, and complete scenario record are available;
- the current clean candidate (`release_basis`) is the sole direct child of
  `qa_evidence_candidate_sha`, and this is the first reuse attempt for that
  evidence;
- repository authority proves every changed surface is strictly non-distributed
  `tests/manual-e2e/**` Markdown catalog curation on `v2` repositories (broader
  non-distributed `test-harness` or internal support material reuse applies
  solely to legacy unmigrated `v1` repositories);
- no changed path or semantic contract participates in a retained scenario's
  source, procedure, command, input, expected result, or release-delta
  inspection;
- tests are not removed, skipped, weakened, or relaxed (aside from approved
  Stage 3 deletion or non-weakening update of `pre-pruned` obsolete or
  already-automated `ME2E-*` catalog entries), and no product expectation
  changes; and
- no candidate surface listed as QA-affecting above changes.

Before activating `Gate 1`'s conditional equivalence reuse (or asking for
standalone exact equivalence approval), follow one fixed order: (i) run
read-only `$use-gaori` `prepare`, (ii) commit the pure non-distributed
`tests/manual-e2e/**`-only direct child locally under `Gate 1`, (iii) run the
independent Evaluator's nonfinal 6-condition eligibility checkpoint on that
exact clean direct child (original PASS record, diff, distribution authority,
affected scenario inputs, and first-and-only reuse fact), and (iv) require a
pass **before Stage 4** (re-surfaced inside `Publication readiness` and
**`Gate 2`**). A negative or inconclusive result — or any claim touching paths
outside `tests/manual-e2e/**` — triggers **`Conditional Stop 1-A`** and stops
the equivalence reuse.

Diff size, commit title, file location alone, formatting claims, or a focused
check cannot establish equivalence. Missing evidence, ambiguous classification,
a non-direct-child candidate, or a second commit requires returning through
Stage 1 + Stage 2 (or new full `release-qa` on legacy `v1`).

Record `qa_evidence_candidate_sha` against its actual passing run and record
the direct child separately as `release_basis`. For `v5` publication, bind
`qa_binding: "approved_qa_neutral_descendant"`,
`qa_evidence_relation_to_release_basis: "direct_parent"`, `qa_reuse_attempt: 1`,
and `gate_evidence_release_commit_sha == release_sha`. When Stage 3 added no
post-Stage-2 commit, bind `exact` (`qa_evidence_candidate_sha == release_basis`,
`equal`, `0`). Publication recovery is `unproven` when either binding or the
one-attempt equivalence fact is unavailable.

After a QA-neutral reuse, any further candidate commit requires full Stage 1 +
Stage 2 re-convergence (or new full `release-qa` on legacy `v1`). A
metadata-only correction may still use the existing `release_basis`, but the
complete final Stage 5 gate must pass again from the beginning.

## Prove the Final Gate

After `release_basis` has direct Stage 2 pass (or one approved QA-neutral
binding) and Stage 4 applies only authorized metadata, execute Stage 5 in the
repository's order: dieted `make release` on clean `release_sha`
(`commit-before-gate`), or `AQTEST-007` metadata/tag/4-host validation on
identified bytes before `[REL] Release v<version>` (`gate-before-commit`).
Require every pass condition in one uninterrupted authoritative run from its
first command, comparing tracked state before and after. Complete independent
publication readiness with the post-hook binding, `ADR-0008` zero-`~/.local`-overwrite
check, and every other due obligation.

Any candidate edit, unexpected tracked mutation, missing command, or new failure
discards that full-run evidence and begins a new bounded cycle from the observed
failure. Publication remains blocked until one complete run passes without
changing the candidate.

## Report

Return the frozen Stage 5 checkpoint inventory and pass conditions, initial
aggregate result, each failure and suffix range, corrections, tracked-state
comparisons, correction commit and release-note decision,
`qa_evidence_candidate_sha` and result, QA-reuse classification and approval,
`release_basis` and `release_sha`, final uninterrupted aggregate result,
`ADR-0008` zero-host-overwrite check, and remaining gaps. Retain Executor
deliveries, policy order, actual release commit/tree/parent/delta, tested-byte
binding, independent eligibility and final readiness evidence, any failed
commit-first disposition stop, and remaining grants. Diagnostic suffixes and
unchanged bookkeeping add no Evaluator cycle.
