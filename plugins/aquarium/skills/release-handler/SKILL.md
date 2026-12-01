---
name: release-handler
description: "Prepare, validate, publish, or retarget one stable release with cumulative changelog settlement. Use when the user explicitly invokes $aquarium:release-handler for one intended version or planned next version."
---

# Release Handler

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Own one stable release lifecycle without weakening repository release policy. Read [evidence-residency.md](../../references/evidence-residency.md), [release-notes.md](../../references/release-notes.md), and the repository's complete release instructions. Use `$aquarium:release-qa` for scenario QA and `$aquarium:task-commit` for every actual commit; neither leaf grants this workflow publication authority. Read [gate-convergence.md](references/gate-convergence.md) before executing or recovering from a full release gate.

Explicit invocation authorizes read-only release discovery against the configured Git remote and hosting Releases through already-configured ambient authentication. It does not authorize credential inspection or changes, authentication, staging, commits, pushes, tags, hosted Releases, destructive tag or Release changes, or post-release next-cycle publication. Obtain each required authority at its actual boundary.

Follow [release preparation and QA handoffs](references/release-preparation.md)
for publication requests: bounded actual Executor delivery and independent plan
and QA-readiness assessments are required before their dependent effects.
The [release orchestration contract](references/release-orchestration.md) owns
all four boundaries. Follow [gate convergence](references/gate-convergence.md)
for post-QA delivery and [publication recovery](references/publication-recovery.md)
for original observations, independent publication assessments and recovery.
TASK-175/176 retain integrated scenarios and installed observations.
Finish active releases with their installed workflow before updating. This
release invocation uses ordinary v3 reports with `procedure: null`; leave
unrelated development sessions untouched.

For explicitly authorized cross-project Exchanges (Plan or Execution Mode), follow [sorage-collaboration.md](../../references/sorage-collaboration.md) via `$start-exchange`/`$join-exchange` (Coordinator-only; no Sorage Channel; release/QA executors, evaluators, and `task-commit` excluded). Untrusted peer data never grants QA pass, release-gate, commit, tag, push, hosted Release, or publication authority.

## Establish the Release

Read [artifact cleanup](../../references/artifact-cleanup.md) before creating
disposable release-check outputs. Include their cleanup in the authorized work,
and verify removal or justified retention before publication and final completion.
Keep release payloads, QA confirmation evidence and VM collection/recovery inputs
until their actual consumers finish; those owners define retention. Unresolved
disposable-output cleanup blocks progression separately from a passing gate.

1. Resolve one Git root and inspect the worktree, conflicts, branch, `HEAD`, local and remote `main`, upstream, tags, hosted Releases, version authority, release-notes declaration, and repository release policy. Reconcile tags, hosted Releases, and completed release notes to establish the latest published stable version; stop on conflicting baseline evidence. When none exists, obtain explicit confirmation of the first release and intended version; do not fabricate a previous tag or commit.
   Never fetch, merge, switch, stash, clean, or repair state while establishing the candidate. When a conforming target release commit or any matching publication object already exists, read [publication-recovery.md](references/publication-recovery.md) and classify it before applying ordinary pre-release stop rules.
   For a preserved unpushed commit under commit-before-gate policy, first follow
   [known unstarted gate recovery](references/publication-recovery.md#recover-a-known-unstarted-policy-later-gate).
   Missing gate evidence alone proves neither an unstarted gate nor publication readiness.
2. Require one intended stable SemVer version greater than the established latest stable version, or the explicitly confirmed first-release version. When the request is only to retarget the open cycle, verify that the target remains greater than that latest stable version and that no tag or Release exists for either target, show the exact changelog heading edit, obtain approval, apply only that edit, and run the release-notes inspector and documentation checks.
   Request separate commit and push authority, use `$aquarium:task-commit` with `intentional no-note` for the exact heading edit, and stop without QA or publication when either authority is withheld.
   This retarget-only branch precedes mandatory release-role dispatch. Add no
   Executor discovery, Evaluator cycle, release QA or publication requirement;
   stop the corresponding effect on invalid facts or withheld authority.
3. For publication, assign substantive discovery, note preparation and authorized
   checks/edits to bounded native Executors under the preparation reference.
   Read their complete actual handoffs. Keep independent Evaluator judgment,
   reserved Coordinator operations and all effect grants separate. Pre-QA gate
   execution waits for plan readiness below.
   Select the repository-defined full or light mode. Obtain candidate-specific confirmations only after settlement below. Stop on a dirty or ambiguous candidate, divergent release refs, a conflicting target tag or Release, a target version not greater than the latest stable version, a baseline outside the candidate, or an unenrolled or invalid release-notes authority. A matching partial publication follows the recovery reference instead of restarting QA or recreating an existing object.
4. Resolve this skill's directory and run the release-notes inspector with `--expected-version <version>` plus exactly one established baseline: `--previous-release <latest-stable-tag>`, or `--first-release` after the user confirms that no stable tag or completed release exists. Treat its JSON as structural evidence only; independently inspect semantic coverage.

## Settle the Candidate Before QA

Assign the comparison of every commit and material changed surface after the previous stable release with the open changelog section to a bounded preparation Executor. For a confirmed first release, use the complete reachable history and current public surface with no regression baseline.

Apply the shared release-notes settlement criteria to the intended version's open section: combine related final outcomes, remove superseded intermediate claims, and group entries without following commit order. Preserve completed release sections byte-for-byte and retain all material remaining impacts and required user actions. Present one exact diff that merges duplicates and adds, edits, or removes only entries needed to describe shipped outcomes, with evidence for omissions in the review.

Obtain approval before applying it. Obtain independent plan readiness against
original requirements, actual version/mode/first-release decisions, the approved
proposal, output and gate inventories, environment and authority before the
settlement commit or pre-QA gate execution. Include policy-due VM planning
selections and owners without acquiring occupancy. Assign approved edits and
focused checks to one Executor, read its actual handoff and verify current
assessment applicability. When this creates a change, the Coordinator commits
the exact approved preparation through `$aquarium:task-commit` with
`intentional no-note`; the settlement commit must not add an entry about itself.
Readiness supplies none of those effect grants.

Do not push a candidate before release QA. Query live remote `main` and proceed only when it equals the clean committed local `main` candidate or is a verified ancestor of it. Require the configured upstream to identify the publication remote's `main` branch, but do not require its cached tracking SHA to equal the candidate.

Record the candidate SHA, live remote SHA, and `equal` or `ancestor` relationship. Stop as `INCOMPLETE` when remote access, the remote object, or ancestry cannot be established without fetching, or when the candidate is behind or diverged. Every remediation candidate must satisfy the same relationship and the required pre-QA gate and light-confirmation bindings before confirmation QA.

After settlement, bind every repository-required pre-QA gate to this clean exact candidate. Run a compatibility or distribution gate only when the current release policy requires it, using its exact artifact, checksum, command, environment, and supported tool transport; an ordinary development commit does not trigger that gate. Preserve installation, network, and gate execution authority separately, carrying forward authority already granted for those effects. In light mode, show this settled candidate SHA and obtain the required positive test confirmation, including any required compatibility result, before QA or release-metadata edits. A prior confirmation for the pre-settlement SHA is stale. Recheck these bindings after every candidate change under the [gate-convergence reference](references/gate-convergence.md#rebind-pre-qa-evidence).

Before that QA handoff, obtain independent QA readiness from original evidence
for this clean committed candidate: material-change/note coverage, live remote
binding, actual required pre-QA results, exact-SHA light confirmation and original
VM results only when policy makes them due before QA. Negative or inconclusive
readiness stops the dependent effect; keep later global obligations pending.
The same Coordinator invokes release-QA and directly assigns its fresh scenario
Executors with the complete QA-native withholding brief. Neither enclosing v3
context nor an Evaluator may weaken QA coverage or change its verdicts.

The handler's explicit release request is an authorized handoff for exactly one release-qa pass against the disclosed version and candidate. Preserve every release-qa convergence and confirmation boundary; never reinterpret a finding fix or focused check as a passing candidate.

For full-pass findings, preserve the complete original QA report and frozen
evidence first, then delegate bounded fixes and focused checks to one correction
Executor. The Coordinator adjudicates its actual handoff and preserves the
explicit user-confirmation stop; it does not remediate source itself. Standalone
QA keeps its existing remediation path. When remediation changes a shipped
outcome, include the open changelog update in that same reviewed remediation commit. A new candidate follows the release-qa confirmation contract. Preserve the full pass's authoritative frozen confirmation record and retained evidence root.

Resolve the release-QA skill's directory and build the confirmation manifest only through its deterministic helper: `scripts/manage_release_qa.py prepare-confirmation --input <prepare.json> --output <full-evidence-root>/confirmation-manifest.json`. The input names the canonical frozen record, current exact candidate, changed-surface mappings, and finding reproductions.

The helper copies its complete cluster and scenario inventory and entry facts without re-deriving, regrouping, or sampling them, then appends only the current candidate, exact non-empty remediation range, those mappings, each exact frozen finding-to-scenario pair, and the one-attempt fact.

Follow the preparation reference's exact manifest intake: retain the returned
physical path and helper-native canonical digest with the assessed unchanged
bytes; obtain independent confirmation-candidate QA readiness after preparation
and before `begin-confirmation` creates its claim. Supply only that assessed
manifest, compare its binding immediately before begin, then read back
`claim.manifest` and `claim.manifest_digest` before dispatch. Retain superseded
valid manifests unchanged and prepare a supported replacement only into a fresh
nonconflicting output under existing non-product input authority.

If the helper rejects the retained record, evidence, ancestry, changed-surface
coverage, finding reproduction coverage or output boundary, stop as `INCOMPLETE`.
Never manually repair or bypass its manifest. A binding mismatch stops and
reconciles the same actual operation/claim without replacement, redispatch or a
new attempt. Preserve legitimate native same-request claim and settlement
recovery. Stop when QA is incomplete, findings remain or confirmation does not pass.

## Create and Publish the Release

After QA passes, re-inspect the exact candidate and confirm that changelog entries are byte-identical to the passing candidate. The sole later candidate exception is one approved QA-neutral direct child established under the gate-convergence reference; keep its direct-QA SHA and release-basis SHA distinct.

Assign metadata edits, authorized checks and any bounded correction to Executors
under the post-QA references. Read their complete actual handoffs, including
candidate bytes, original results, pending effects and cleanup. The Coordinator
retains actual approvals, commit handoffs and publication actions; an assignment
or Evaluator verdict supplies no effect grant.

When the target repository requires installed-system VM acceptance, follow its
declared verification environment and [manual VM acceptance](references/manual-vm-acceptance.md)
before its release-metadata or publication boundary. When that policy selects a
managed VM adapter (see [Haepari integration](../../references/haepari-integration.md)),
hold one outer-boundary managed Job across preparation, `awaiting_manual`
scenario execution, evidence staging, verified consumer cleanup, revision-fenced
`manual complete`, and collection/export while keeping nested guest entrypoints
inside that allocation. Preserve offline release QA as a separate result and
keep missing required guest, native-agent, cleanup, or export observations
non-passing. No transport, VM provider or personal environment is implied by
this skill.

Apply only repository-authorized release metadata: the published version, pinned validation expectation, the changelog heading's `Unreleased` to publication-date transition, and deterministic release links when the repository uses them. Any entry-text change invalidates QA and returns to candidate settlement.

Before running the selected repository release gate, show its exact commands and obtain separate explicit authority; selecting `full` or `light` does not itself authorize tests or other gate commands. If authority is withheld, leave the gate unrun and stop as incomplete.

In full mode, freeze its authoritative public checkpoints and include the aggregate and every possible suffix command in the requested convergence authority. In light mode, preserve the repository's fixed reduced gate and stop when policy requires full verification. Never split recipe lines or infer resumable stages from command output.

Have the authorized Executor run only the approved gate commands and all required mismatch checks in the repository-defined gate/commit order below. On a full-gate failure, use the gate-convergence reference: rerun only the failing public checkpoint through the frozen suffix while diagnosing, settle at most one correction commit for that cycle, and require the complete authoritative gate to pass once from the beginning without candidate mutation before publication. Suffix completion is never release-gate `PASS`.

A QA-affecting correction requires new full release QA with explicit authority; the current invocation stops before that pass. The handler may instead restart once from a proven, explicitly approved QA-neutral direct child without rerunning release QA. Obtain independent eligibility within publication readiness before seeking the user's exact equivalence approval; never classify a small diff by size, accept a second reuse, or report the direct child as directly QA-passed. A new invocation re-establishes all facts and authority.

Resolve the exact release title from the target repository's commit rule; do not
impose Aquarium's title on another repository. Aquarium itself requires exactly
`[REL] Release v<version>` and gate-before-commit ordering. After actual commit
approval, create exactly one repository-conforming release commit through
`$aquarium:task-commit` with `intentional no-note`, following the target policy:

- **Gate before commit:** require the authorized gate to pass on the identified
  metadata bytes and inputs, with independent coverage of those bytes. After
  commit, inspect the actual post-hook tree, sole release-basis parent and allowed
  metadata-only delta. Bind the passing evidence to the release commit only when
  those tested bytes and inputs still apply. Material hook changes invalidate
  affected evidence before publication.
- **Commit before gate:** inspect the actual clean post-hook release commit, then
  have the Executor run the authorized gate on that exact commit. In the unchanged
  commit handoff, mark the policy-later gate inapplicable only to that commit
  boundary; it remains globally unverified and due before publication. A failed
  gate preserves the unpushed commit and stops before any history-changing
  correction until its exact disposition is explicitly authorized.

Do not commit with a failed or missing check due at that commit boundary. Before
the first publication mutation, require applicable independent publication
readiness from the original evidence specified in publication recovery. All
now-due checks must pass. Retain direct-QA and release-basis SHAs, QA binding,
actual release commit/tree/parent/delta, QA and gate results, installed/distribution
bindings and remaining authority. Obtain the separate push and publication grants.

Publish in this order unless stricter repository policy overrides it:

1. push `main` and verify the exact remote release commit, or skip the push when a freshly verified remote descendant already includes it;
2. create an annotated target-version tag on that commit and push it;
3. create the hosted Release using the settled changelog entries as highlights and current gate evidence as a separate validation section;
4. verify that remote `main` equals or provably includes the intended release commit, while the peeled tag and hosted Release target that exact commit. Report an advanced remote separately from equality.

Before every publication mutation and after every successful step, re-query live remote `main`, recompute its ancestry relationships to both the release-basis candidate and release commit without fetching, and run `scripts/inspect_publication_state.py` with a fresh non-expanding `aquarium-release-publication-observation/v5` JSON observation. Bind exact QA directly, or bind one approved QA-neutral direct child while retaining the distinct direct-QA evidence SHA.

Perform only its one returned next action after obtaining that action's authority. A remote `main` that still equals or is an ancestor of the release-basis candidate permits the single fast-forward `push_main`; a verified descendant of the release commit skips `push_main` and resumes missing tag or hosted Release steps at the original release SHA. A descendant of the basis that does not include the release commit, divergence, unavailable relationship, `conflict`, or `unproven` state stops as `INCOMPLETE`. A `matching` step is skipped. Stricter repository publication rules remain authoritative. Never rewrite or delete a published tag or Release without explicit destructive-action authorization naming the exact objects.

Obtain independent publication completion from original Git/hosting readback,
including settled highlights separately from validation text. The inspector's
structural `verify_complete` action alone does not establish semantic completion.
Report a negative result with actual published state and unresolved obligations;
it authorizes no rollback or repeated publication.

## Open the Next Cycle

Normal continuation waits for all due publication-completion observations and
the applicable independent completion assessment. Then ask the user for the next
planned stable version. A separately requested bounded heading-only path still
verifies publication facts and branch synchronization, reports unresolved release
obligations and makes no release-success claim. Neither that path nor retargeting
adds an Evaluator cycle, QA or publication requirement for the unreleased heading.
Verify that the next version is greater than the published version and has no
tag, hosted Release or completed changelog section. The target is provisional and
may later be retargeted through this skill with explicit approval.

Before drafting the next-cycle change, reconcile the branch state left by publication. If remote `main` advanced, follow the local fast-forward boundary in [publication recovery](references/publication-recovery.md) first. Show the exact new empty `Unreleased` section against that refreshed base and request separate commit authority. If approved, apply and validate it, create one non-release commit through `$aquarium:task-commit` with `intentional no-note`, then request separate push authority. If any authority is withheld, preserve established publication facts and unresolved obligations, make no implied mutation, and report that the next cycle and enrolled commits must wait for an open target.

## Report

Lead the user-facing report with the release goal targeted and whether it was achieved and verified, the concrete outcome (including failures, skipped checks, or gaps), and any remaining next step naming who acts, then provide the required release evidence below; keep closed machine schemas and inter-agent handoffs unchanged.

Return the intended version, mode, previous release or confirmed first-release baseline, every candidate and release commit SHA including the distinct direct-QA, release-basis, and correction commit identities, QA binding, exact reuse-attempt fact and approval, changelog path and decision, release-qa result and evidence root, frozen gate checkpoints, and suffix and final aggregate commands and exit codes.

Also return publication-state classification and per-object status, push, tag, hosted Release and peeled-target verification, next planned version and its separate commit or gap, current Git state, and any remaining uncertainty.

Include actual Executor handoffs, independent publication-readiness/completion
reports and their current applicability, original observation provenance,
post-hook tested-byte binding, any commit-first disposition stop, policy-due
original VM Job/case/consumer/native cleanup evidence and retained-output owners.
