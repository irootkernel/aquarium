# Publication Evidence and Recovery

Read this reference before publication readiness, each publication action, and
completion. Apply its recovery rules when a conforming local release commit or
any publication object already exists; reconstruct current state before replay.

## Original evidence and independent readiness

The Coordinator or an explicitly authorized read-only Executor captures original
Git and hosting outputs with exact commands, exits, candidate/object identities,
and provenance. Retain those outputs with the `v5` observation and inspector
result in existing v3 evidence fields. The Evaluator reads the originals and
local Git objects, distinguishing firsthand artifact reads from supplied remote
observations. Direct remote reads require an explicit scope within existing
discovery authority; they grant no credential inspection, authentication
changes, checks, or mutations.

Before the first publication mutation, obtain applicable independent publication
readiness against the original release requirements and exact current candidate,
then obtain **`Gate 2: Irreversible Publication Bundle`** approval (surfacing
`release_sha`, `release_basis` + any direct-child `tests/manual-e2e/**` diff and
Evaluator 6-condition pass, Stage 1–5 evidence, package SHA-256 digests, hosted
Release notes body, and optional pre-specified next-cycle `Unreleased` diff).
Supply:
- Stage 1 `$use-gaori` `base`, `deploy`, and `test-release` results (or actual
  exact-SHA `light` confirmation);
- clean Stage 2 `Delta + Touched` BDD AI Agent Manual E2E evidence on
  `qa_evidence_candidate_sha` (or legacy `v1` `$aquarium:release-qa` `PASS`
  record);
- Stage 3 `tests/manual-e2e/` curation disposition establishing `release_basis`
  and any approved QA-neutral direct-child binding;
- authorized Stage 4 metadata-only `[REL] Release v<version>` (`release_sha`),
  actual post-hook commit/tree, sole `release_basis` parent, and settled note
  entries byte-identical to the passing candidate;
- Stage 5 uninterrupted gate and mismatch results (`commit-before-gate` dieted
  `make release` on `release_sha`, or `AQTEST-007` `full` metadata/tag/mismatch/
  4-host validation or `light` metadata/tag validation bound to `release_sha`);
- policy-due `haepari-vm` installed/case/cleanup evidence and final
  distribution-byte applicability; and
- **`ADR-0008` zero-`~/.local`-overwrite confirmation** (publication never
  mutates host `~/.local` binaries, skills, or configs).

Respect both Stage 5 gate orders from [gate convergence](gate-convergence.md).
A policy-later gate is not globally satisfied because it was inapplicable at
commit time.

In `full` mode use actual due results. In `light` mode retain the prior results
and actual confirmation required for the exact SHA, plus current reduced
execution; do not run excluded checks, silently switch mode, or claim omitted
runs occurred. The structural inspector selects an action, but cannot establish
semantic note coverage, actual approvals, original Manual E2E/QA, or installed
acceptance. Missing due evidence yields `evidence-needed`; established gaps
retain `rework`. Neither report supplies authority, repairs a result, or grants
another operation.

## Recover a known unstarted policy-later gate

Before constructing a publication observation, distinguish an interrupted
`commit-before-gate` release whose Stage 5 dieted `make release` gate is known
never to have started from a missing result of an existing operation. A missing
report or public handle alone proves neither case. Use original handoffs and
available native operation records to establish what actually started.
Reconnect or reconcile any existing, pending, or uncertain operation through
its same public handle and, when adopted, original Haepari request/spec/Job
before replay or replacement. Lost admission and result replies follow the
native retry/reconciliation contract, not a new dispatch inferred from absent
evidence. An actual failed gate follows the existing commit-preservation,
explicit-disposition, and bounded-cycle stops.

Resume the policy-later Stage 5 gate before the missing gate-evidence stop below
only when it is known unstarted and these facts are re-established:

- Repository policy requires `commit-before-gate`; the exact preserved
  `[REL] Release v<version>` commit (`release_sha`) remains unpushed on clean
  local `main`. Live remote `main` equals or is a proved ancestor of
  `release_basis`. No publication effect has started and no target publication
  object exists. Existing or uncertain publication state, conflict, or
  unprovable ancestry follows normal reconciliation, not this branch.
- Original Stage 2 passing evidence (or legacy `v1` direct QA) or the one
  approved QA-neutral binding, complete retained record, and exact reuse fact
  support the same `release_basis`. Version, `full`/`light` mode, required
  Stage 1 results, applicable actual exact-SHA `light` confirmation, and
  unchanged settled note bytes remain valid. Missing or stale prerequisites keep
  their normal stops.
- Re-inspection proves the actual post-hook commit/tree, sole `release_basis`
  parent, approved metadata-only delta, and current check inputs/environment
  still match the retained candidate bindings. Drift or missing evidence cannot
  be classified as an unstarted gate. Preserve policy-due
  installed/distribution applicability and remaining authority without inventing
  passing results.

Obtain actual gate-execution authority in this invocation under
[gate convergence](gate-convergence.md), including its frozen public
checkpoints, pass conditions, and bounded-cycle grants. Assign a bounded
Executor only those authorized Stage 5 dieted `make release` commands on the
same preserved commit. Consume its original result and verify commit identity,
tested-byte/input binding, and unchanged tracked state. An uninterrupted passing
gate supplies its actual `release_sha` binding; never synthesize a gate SHA or
`PASS` to enter the inspector. Failure preserves the unpushed commit and follows
existing correction/disposition limits.

Then complete independent publication readiness against all now-due original
evidence before any publication mutation, and proceed through the unchanged
strict `v5` observation and per-action routing below. This continuation adds no
Evaluator cycle and grants no installation, history change, or publication
effect. `gate-before-commit` and all other missing-evidence stops remain
unchanged.

## Reconstruct the publication state

Recovery is stateless. Reconstruct it from current Git and hosting objects plus
exact prior Stage 2 Manual E2E (or legacy `v1` QA), QA-binding, reuse-attempt,
and Stage 5 release-gate evidence still present in the active conversation or
supplied by the user. Never create `.aquarium`, a tracked marker, or a `/tmp`
resume manifest. Apply the known unstarted policy-later gate branch above before
requiring its not-yet-produced gate evidence. Otherwise, if
`qa_evidence_candidate_sha`, `release_basis_candidate_sha`, `qa_binding`, exact
`qa_reuse_attempt`, or `gate_evidence_release_commit_sha` is unavailable,
classify recovery as `unproven` and stop `INCOMPLETE`; do not rerun QA or infer
success from a commit title.

Resolve and independently verify:

- intended version and commit whose exact title conforms to the target
  repository's release rule, its sole `release_basis` parent, and its
  repository-authorized metadata-only delta;
- either a direct Stage 2 Manual E2E pass (or legacy `v1` `release-qa` `PASS`)
  for `release_basis`, or one explicitly approved QA-neutral binding from
  `qa_evidence_candidate_sha` to its sole direct-child `release_basis`
  (on `v2` repos strictly the single non-distributed Stage 3
  `tests/manual-e2e/**`-only curation commit; broader legacy reuse is `v1`-only)
  under [gate-convergence.md](gate-convergence.md);
- the exact zero-or-one reuse attempt and Stage 5 release-gate evidence bound to
  `release_sha`;
- current local and live remote `main` SHAs plus verified remote relationships
  to both `release_basis` and `release_sha`;
- publication-remote target tag absence or an annotated publication-remote tag
  whose peeled target is `release_sha`; and
- hosted Release absence or its exact tag, resolved target commit, draft state,
  and prerelease state.

Send only those bounded facts as one `aquarium-release-publication-observation/v5`
JSON object through non-expanding stdin to
`<skill-directory>/scripts/inspect_publication_state.py`. Do not interpolate
observations into a shell command.

The object contains these bounded facts:

- `version`, `expected_release_title`, `release_basis_candidate_sha`, and
  `release_commit` (`sha`, `parent_sha`, `title`). Resolve the expected title
  independently from repository authority, never by copying the observed title.
  Aquarium requires exactly `[REL] Release v<version>`; observed and expected
  titles must match;
- `qa_evidence_candidate_sha`, `qa_evidence_relation_to_release_basis`
  (`equal` or `direct_parent`), `qa_binding` (`exact` or
  `approved_qa_neutral_descendant`), and `qa_reuse_attempt` (`0` or `1`);
- `gate_evidence_release_commit_sha`, `local_main_sha`, `remote_main_sha`, and
  `remote_main_relation_to_release_basis` and
  `remote_main_relation_to_release_commit` (each `equal`, `ancestor`,
  `descendant`, or `diverged`); and
- `tag` (`state`, `annotated`, `peeled_sha`) describing the live
  publication-remote tag, and `hosted_release` (`state`, `tag`, `target_sha`,
  `draft`, `prerelease`). A local-only tag is remote `absent` and must not
  suppress `create_and_push_tag`; a draft or prerelease hosted object is a
  conflict, never a completed stable Release.

For `exact`, require `qa_evidence_candidate_sha == release_basis_candidate_sha`,
relation `equal`, and attempt `0` (either Stage 3 added no post-Stage-2 commit,
or any Stage 3 executable `tests/` addition outside `tests/manual-e2e/**` or
distributed/production/skill edit looped back through Stage 1 (all 3 tiers) and
re-established `qa_evidence_candidate_sha` on the resulting clean SHA via an
affected Stage 2 re-run or fresh Stage 2 zero-delta confirmation — never
carrying a stale prior-SHA `qa_evidence_candidate_sha` across an unapproved
commit). For `approved_qa_neutral_descendant`, require distinct SHAs, relation
`direct_parent`, and attempt `1` (on `v2` repos strictly at most one
non-distributed `tests/manual-e2e/**`-only curation direct child validated with
read-only `$use-gaori` `prepare`; broader `test-harness` / internal-support
reuse applies solely to legacy unmigrated `v1` repos). The helper checks this
closed structural binding; the handler remains responsible for proving the Git
relationship, retained evidence, first-and-only reuse-attempt fact,
non-distributed surface, semantic neutrality, and explicit approval before
constructing the observation.

Compute both relations from the freshly queried live remote SHA and local Git
objects immediately before every observation; inability to prove them without
fetching stops as `INCOMPLETE`. Use `null` only for absent evidence or
absent-object fields allowed by the schema.

The helper returns exactly one next action:

- `push_main` when remote `main` still equals or is a verified ancestor of
  `release_basis`;
- `create_and_push_tag` when local `main` matches, remote `main` matches or is a
  verified descendant of `release_sha`, and the tag is absent;
- `create_hosted_release` when that `main` condition holds, the tag matches
  `release_sha`, and the hosted Release is absent;
- `verify_complete` when those `main` conditions hold and the tag and hosted
  Release match `release_sha`; or
- `stop` for `conflict` or `unproven` state.

A remote descendant is reported as `advanced`, not `matching`. It authorizes no
`main` rewrite and does not change the intended tag or hosted Release target. A
sibling descendant of `release_basis`, contradictory ancestry facts, missing QA
or gate binding, or conflicting published object still stops recovery. Keep the
exact local-`main` requirement and honor stricter target-repository publication
policy.

Re-observe and rerun the helper immediately before each mutation and after it
succeeds. Inside **`Gate 2`**, the helper serves as an internal per-step
fail-closed fence across `push_main -> create_and_push_tag ->
create_hosted_release -> verify_complete` (outside an envelope, obtain separate
authority for the returned mutation; earlier authority does not survive a new
invocation). If any `v5` pre/post check returns `stop` (`conflict`/`unproven`), any command
fails, or **any** unexpected `advanced` remote `main` observation appears
(mid-bundle or post-publication), **immediately revoke all remaining unexecuted
`Gate 2` bundled grants** and stop for reconciliation without replaying
uncertain mutations. Never recreate a
matching object, skip an earlier missing step, or repair a conflict by rewriting
or deleting published state.

After verified advance recovery, local `main` still names `release_sha`. Before
preparing a next-cycle commit, freshly verify a clean local worktree and the
remote descendant, then obtain authority for the exact local fast-forward
through the repository's native Git or Sanho workflow. Publication authority
alone does not authorize this update. Recheck the resulting `HEAD` and changelog
before proposing the next-cycle diff; if synchronization is withheld or
conflicts, preserve established publication facts and unresolved obligations
and leave the next cycle pending. Never rewrite the published release to
reconcile this state.

## Interrupted roles and uncertain effects

Before a resumed invocation's first remaining publication mutation, reconnect the
logical Evaluator or supply an independent replacement with original criteria,
current artifacts, prior gaps/findings, original results, and remaining
authority. Establish current applicability; a restored pass or the same agent
identity alone does not suffice. Carry unaffected rows only with an explicit
applicability basis. Reassess affected rows before their dependent effect;
unchanged report assembly and per-action readback do not themselves require
another Evaluator cycle.

Reconcile an uncertain external effect from current original Git/hosting evidence
before replay. Reconnect known public operations and consume complete results.
Before replacing a mutating Executor, settle its commands, relevant descendants,
background writes, and possible effects. Missing settlement capability stops the
affected mutation; Coordinator self-assessment cannot supply independence.

For an adopted Haepari path, recover the original persisted request key, exact
spec, controller/resource, sealed candidate/profile inputs, and returned or
recovered Job/revision. Await or reconcile that same Job before Executor
replacement or redispatch. Follow native `error.code`/`error.retry`; lost
admission replays only the identical key/spec when directed. Timeout remains
pending and returns no capacity. Keep original case outputs, verified consumer
cleanup/inventory, and native collection/cleanup/export evidence separate from
occupancy and assessment. Use [manual acceptance](manual-vm-acceptance.md); no
replacement Job or outer lock is authorized by a wait expiry, lost reply, role
replacement, or verdict.

## Independent completion and bounded continuation

After the final publication readback, obtain independent publication completion
from the original commands/results and Git/hosting objects. Verify `release_sha`,
permitted remote-`main` equality or proved descendant, annotated
publication-remote tag and peeled target, hosted Release target and stable
status. Compare its highlights with the settled entry text separately from the
validation section and its actual claims. Retain applicable original Stage 1–3
(or legacy `v1` QA), Stage 5 gate, and installed evidence without reacquiring a
settled VM Job, plus `ADR-0008` zero-`~/.local`-overwrite confirmation.
`verify_complete` is structural routing, not the semantic completion assessment.

A negative completion result **immediately revokes all remaining unexecuted
`Gate 2` bundled grants** (including bundled `next-cycle` commit/push), reports
actual published objects and remaining obligations, and authorizes no rollback,
deletion, or repeated publication.
Normal continuation requires all due completion observations and an applicable
completion assessment. Once independent publication completion passes — or once
the user explicitly cancels or ends the release with no confirmation pass,
QA-neutral reuse, or recovery consumer remaining — clean up owned retained
`/tmp/release-qa.*` evidence roots (full and confirmation) plus any disposable
`isolated-dir`, release-check, AGY `swarm` `/tmp`, and local Sorage
Channel/Exchange staging outputs under
[artifact cleanup](../../../references/artifact-cleanup.md) and report cleanup
separately from publication outcomes (retaining them on `INCOMPLETE`,
failed/paused publication, or explicit preservation requests). When `Gate 1`
pre-specified the provisional next-cycle heading and `Gate 2` bundled it with
clean/equal remote `main` ancestry, execute the `next-cycle` commit and push
uninterrupted after passing `Publication completion`; otherwise (omitted, scoped
down, blocked by `advanced` drift, or standalone heading-only), verify
publication facts and branch synchronization and obtain separate local
fast-forward, commit, and push grants. Withheld authority stops that effect.
These heading paths add no Evaluator cycle, QA, or publication requirement for
the unreleased cycle.
