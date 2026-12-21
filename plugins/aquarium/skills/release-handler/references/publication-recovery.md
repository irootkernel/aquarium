# Publication Evidence and Recovery

Read this reference before publication readiness, each publication action and
completion. Apply its recovery rules when a conforming local release commit or
any publication object already exists; reconstruct current state before replay.

## Original evidence and independent readiness

The Coordinator or an explicitly authorized read-only Executor captures original
Git and hosting outputs with exact commands, exits, candidate/object identities
and provenance. Retain those outputs with the v5 observation and inspector result
in existing v3 evidence fields. The Evaluator reads the originals and local Git
objects, distinguishing firsthand artifact reads from supplied remote observations.
Direct remote reads require an explicit scope within existing discovery authority;
they grant no credential inspection, authentication changes, checks or mutations.

Before the first publication mutation, obtain applicable independent publication
readiness against the original release requirements and exact current candidate.
Supply original passing QA/frozen coverage and any approved neutral binding;
current pre-QA results and actual exact-SHA light confirmation; authorized metadata;
the actual post-hook release commit/tree, sole parent and tested-byte/input binding;
the required uninterrupted gate and mismatch results; settled notes; policy-due
installed/case/cleanup evidence and final distribution-byte applicability. Respect
both gate orders from [gate convergence](gate-convergence.md). A policy-later gate
is not globally satisfied because it was inapplicable at commit time.

In full mode use actual due results. In light mode retain the prior results and
actual confirmation required for the exact SHA, plus current reduced execution;
do not run excluded checks, silently switch mode or claim omitted runs occurred.
The structural inspector selects an action, but cannot establish semantic note
coverage, actual approvals, original QA or installed acceptance. Missing due
evidence yields `evidence-needed`; established gaps retain `rework`. Neither
report supplies authority, repairs a result or grants another operation.

## Recover a known unstarted policy-later gate

Before constructing a publication observation, distinguish an interrupted
commit-before-gate release whose required gate is known never to have started
from a missing result of an existing operation. A missing report or public handle
alone proves neither case. Use original handoffs and available native operation
records to establish what actually started. Reconnect or reconcile any existing,
pending or uncertain operation through its same public handle and, when adopted,
original Haepari request/spec/Job before replay or replacement. Lost admission
and result replies follow the native retry/reconciliation contract, not a new
dispatch inferred from absent evidence. An actual failed gate follows the existing
commit-preservation, explicit-disposition and bounded-cycle stops.

Resume the policy-later gate before the missing gate-evidence stop below only
when it is known unstarted and these facts are re-established:

- Repository policy requires commit before gate; the exact preserved release
  commit remains unpushed on clean local `main`. Live remote `main` equals or is
  a proved ancestor of the release basis. No publication effect has started and
  no target publication object exists. Existing or uncertain publication state,
  conflict or unprovable ancestry follows normal reconciliation, not this branch.
- Original direct QA or the one approved QA-neutral binding, complete retained
  record and exact reuse fact support the same release basis. Version, full/light
  mode, required pre-QA results, applicable actual exact-SHA light confirmation
  and unchanged settled note bytes remain valid. Missing or stale prerequisites
  keep their normal stops; this branch grants no QA pass or reconfirmation.
- Re-inspection proves the actual post-hook commit/tree, sole release-basis
  parent, approved metadata-only delta and current check inputs/environment still
  match the retained candidate bindings. Drift or missing QA/input evidence cannot
  be classified as an unstarted gate. Preserve policy-due installed/distribution
  applicability and remaining authority without inventing passing results.

Obtain the actual gate-execution authority required in this invocation under
[gate convergence](gate-convergence.md), including its existing public checkpoints,
pass conditions and bounded-cycle grants. Assign a bounded Executor only those
authorized commands on the same preserved commit. Consume its original result
and verify commit identity, tested-byte/input binding and unchanged tracked state.
An uninterrupted passing gate supplies its actual release-commit binding; never
synthesize a gate SHA or `PASS` to enter the inspector. Failure preserves the
unpushed commit and follows existing correction/disposition limits.

Then complete the existing independent publication-readiness boundary against
all now-due original evidence before any publication mutation, and proceed through
the unchanged strict v5 observation and per-action routing below. This continuation
adds no Evaluator cycle and grants no installation, history change or publication
effect. Gate-before-commit and all other missing-evidence stops remain unchanged.

## Reconstruct the publication state

Recovery is stateless. Reconstruct it from current Git and hosting objects plus exact prior QA, QA-binding, QA reuse-attempt, and release-gate evidence still present in the active conversation or supplied by the user. Never create `.aquarium`, a tracked marker, or a `/tmp` resume manifest. Apply the known unstarted policy-later gate branch above before requiring its not-yet-produced gate evidence. Otherwise, if the direct-QA candidate SHA, release-basis candidate SHA, QA binding, exact reuse-attempt fact, or gate-bound release commit SHA is unavailable, classify recovery as `unproven` and stop `INCOMPLETE`; do not rerun release QA or infer success from a commit title.

Resolve and independently verify:

- the intended version and commit whose exact title conforms to the target repository's release rule, its sole release-basis parent, and its repository-authorized metadata-only delta;
- either a direct release-qa `PASS` for the release-basis candidate, or one explicitly approved QA-neutral binding from the direct-QA candidate to its sole direct-child release-basis candidate under [gate-convergence.md](gate-convergence.md);
- the exact zero-or-one reuse attempt and release-gate evidence bound to the release commit;
- current local and live remote `main` SHAs plus the verified remote relationships to the release-basis candidate and release commit;
- publication-remote target tag absence or an annotated publication-remote tag whose peeled target is the release commit; and
- hosted Release absence or its exact tag, resolved target commit, draft state, and prerelease state.

Send only those bounded facts as one `aquarium-release-publication-observation/v5` JSON object through non-expanding stdin to `<skill-directory>/scripts/inspect_publication_state.py`. Do not interpolate observations into a shell command.

The object contains these bounded facts:

- `version`, `expected_release_title`, `release_basis_candidate_sha`, and `release_commit` (`sha`, `parent_sha`, `title`). Resolve the expected title independently from repository authority, never by copying the observed title. Aquarium requires exactly `[REL] Release v<version>`; another repository supplies its own exact title. The observed and expected titles must match;
- `qa_evidence_candidate_sha`, `qa_evidence_relation_to_release_basis` (`equal` or `direct_parent`), `qa_binding` (`exact` or `approved_qa_neutral_descendant`), and `qa_reuse_attempt` (`0` or `1`);
- `gate_evidence_release_commit_sha`, `local_main_sha`, `remote_main_sha`, and `remote_main_relation_to_release_basis` and `remote_main_relation_to_release_commit` (each `equal`, `ancestor`, `descendant`, or `diverged`); and
- `tag` (`state`, `annotated`, `peeled_sha`) describing the live publication-remote tag, and `hosted_release` (`state`, `tag`, `target_sha`, `draft`, `prerelease`). A local-only tag is remote `absent` and must not suppress `create_and_push_tag`; a draft or prerelease hosted object is a conflict, never a completed stable Release.

For `exact`, require the evidence and release-basis SHAs to match, relation `equal`, and attempt `0`. For `approved_qa_neutral_descendant`, require distinct SHAs, relation `direct_parent`, and attempt `1`. The helper checks this closed structural binding; the handler remains responsible for proving the Git relationship, retained QA record, first-and-only reuse-attempt fact, non-distributed surface, semantic neutrality, and explicit approval before constructing the observation.

Compute both relations from the freshly queried live remote SHA and local Git objects immediately before every observation; inability to prove it without fetching stops as `INCOMPLETE`. Use `null` only for absent evidence or absent-object fields allowed by the schema.

The helper returns exactly one next action:

- `push_main` when remote `main` still equals or is a verified ancestor of the release-basis candidate;
- `create_and_push_tag` when local main matches, remote main matches or is a verified descendant of the release commit, and the tag is absent;
- `create_hosted_release` when that main condition holds, the tag matches the original release SHA, and the hosted Release is absent;
- `verify_complete` when those main conditions hold and the tag and hosted Release match the original release SHA; or
- `stop` for `conflict` or `unproven` state.

A remote descendant is reported as `advanced`, not `matching`. It authorizes no main rewrite and does not change the intended tag or hosted Release target. A sibling descendant of the release basis, contradictory ancestry facts, missing QA or gate binding, or conflicting published object still stops recovery. Keep the exact local-main requirement and honor stricter target-repository publication policy.

Re-observe and rerun the helper immediately before each mutation and after it succeeds. Obtain the normal separate authority for the returned mutation; earlier authority does not survive a new invocation. Never recreate a matching object, skip an earlier missing step, or repair a conflict by rewriting or deleting published state.

After verified advance recovery, local `main` still names the release commit. Before preparing a next-cycle commit, freshly verify a clean local worktree and the remote descendant, then obtain authority for the exact local fast-forward through the repository's native Git or Sanho workflow. Publication authority alone does not authorize this update. Recheck the resulting HEAD and changelog before proposing the next-cycle diff; if synchronization is withheld or conflicts, preserve established publication facts and unresolved obligations and leave the next cycle pending. Never rewrite the published release to reconcile this state.

## Interrupted roles and uncertain effects

Before a resumed invocation's first remaining publication mutation, reconnect the
logical Evaluator or supply an independent replacement with original criteria,
current artifacts, prior gaps/findings, original results and remaining authority.
Establish current applicability; a restored pass or the same agent identity alone
does not suffice. Carry unaffected rows only with an explicit applicability basis.
Reassess affected rows before their dependent effect; unchanged report assembly
and per-action readback do not themselves require another Evaluator cycle.

Reconcile an uncertain external effect from current original Git/hosting evidence
before replay. Reconnect known public operations and consume complete results.
Before replacing a mutating Executor, settle its commands, relevant descendants,
background writes and possible effects. Missing settlement capability stops the
affected mutation; Coordinator self-assessment cannot supply independence.

For an adopted Haepari path, recover the original persisted request key, exact
spec, controller/resource, sealed candidate/profile inputs and returned or
recovered Job/revision. Await or reconcile that same Job before Executor replacement
or redispatch. Follow native `error.code`/`error.retry`; lost admission replays
only the identical key/spec when directed. Timeout remains pending and returns no
capacity. Keep original case outputs, verified consumer cleanup/inventory and
native collection/cleanup/export evidence separate from occupancy and assessment.
Use [manual acceptance](manual-vm-acceptance.md); no replacement Job or outer lock
is authorized by a wait expiry, lost reply, role replacement or verdict.

## Independent completion and bounded continuation

After the final publication readback, obtain independent publication completion
from the original commands/results and Git/hosting objects. Verify the actual
release commit, permitted remote-main equality or proved descendant, annotated
publication-remote tag and peeled target, hosted Release target and stable status.
Compare its highlights with the settled entry text separately from the validation
section and its actual claims. Retain applicable original QA, gate and installed
evidence without reacquiring a settled VM Job. `verify_complete` is structural
routing, not the semantic completion assessment.

A negative completion result reports actual published objects and remaining
obligations; it authorizes no rollback, deletion or repeated publication. Normal
continuation requires all due completion observations and an applicable completion
assessment. Once independent publication completion passes — or once the user
explicitly cancels or ends the release with no confirmation pass, QA-neutral
reuse, or recovery consumer remaining — clean up owned retained
`/tmp/release-qa.*` evidence roots (full and confirmation) plus any disposable
release-check, AGY `swarm` `/tmp`, and local Sorage Channel/Exchange staging
outputs under [artifact cleanup](../../../references/artifact-cleanup.md) and
report cleanup separately from publication outcomes (retaining them on
`INCOMPLETE`, failed/paused publication, or explicit preservation requests). A
separately requested bounded next-cycle heading still verifies publication facts
and branch synchronization, reports unresolved release facts honestly and makes
no release-success claim. Retargeting and next-cycle opening retain exact
approved diffs, inspector/docs checks and separate local fast-forward, commit
and push grants. Withheld authority stops that effect. These heading paths add
no Evaluator cycle, QA or publication requirement for the unreleased cycle.
