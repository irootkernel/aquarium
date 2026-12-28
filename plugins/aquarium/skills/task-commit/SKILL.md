---
name: task-commit
description: "Create one authorized commit for an approved Aquarium handoff or explicit commit request under the roadmap gate; reconcile task lifecycle when due. Not for pushing, PRs, releases, unapproved amends, or staging unrelated work."
---

# Task Commit

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Create one authorized commit through a shared roadmap-aware boundary. Read [evidence-residency.md](../../references/evidence-residency.md), [finding-disposition.md](../../references/finding-disposition.md), and [release-notes.md](../../references/release-notes.md). This skill owns commit preparation and execution, including one release-note hunk accepted as exact text through direct approval or a valid handler handoff, not implementation evidence, task completion judgment, Podway mutation, publication, or release.

Read these skill-local references at their workflow boundaries:
- Read [roadmap-reconciliation.md](references/roadmap-reconciliation.md) before validating Epic/Squad/Validation/Design/Procedure-promotion/Release-handler commit handoffs, or before reconciling direct commits against active roadmap tasks or enrolled release notes.
- Read [commit-preparation-and-gate.md](references/commit-preparation-and-gate.md) before checking accepted compositions, preparing staged diffs or amends, validating promoted-evidence packages or hardening deferrals, formatting Lore/Sanho trailers, executing the gated commit, and performing post-commit verification.

## Establish the Commit Boundary

1. Resolve the Git root and read all applicable instructions, commit conventions, branch and upstream state, staged, unstaged, untracked, and conflicted changes.
2. Establish roadmap enrollment from tracked candidates: paths whose basename or directory contains `roadmap` and whose content defines lifecycle states such as `In Progress`, `In Review`, `Completed`, `Blocked`, or `Deferred`. Read the relevant task entries and their exact vocabulary.
3. Resolve effective Git identity under the repository's rules. In a repository with a roadmap, require non-empty winning `user.name` and `user.email` values from `local` or `worktree` scope; matching system, global, or command values do not satisfy that requirement. Record their exact values, scopes, and origins. Without a roadmap, follow native Git and repository identity rules, including permitted global configuration, and snapshot the resolved author and committer identities. Do not create `.aquarium`, another identity file, or a duplicate configuration owner.
4. Inspect the current Codex goal. When Podway was not explicitly opted out for the managed workflow, inspect only the bounded current-session facts needed to reconcile the commit with active Aquarium work. The commit boundary itself does not mutate Podway. With Podway active, the current Aquarium caller must resume the approved workflow and apply [Podway finalization](../../references/podway-integration.md#finalize-before-reporting-completion) after receiving the verified result for this session's final closeout.
5. Record the requested commit scope and authority. A request to commit authorizes neither amend, push, PR changes, release work, destructive actions, nor unrelated staging.
6. Inspect Project Configuration for the exact `Aquarium release notes: <repository-relative-path>` declaration. When enrolled, run the release-handler's read-only inspector and require exactly one structurally valid open target unless the commit is the release commit that closes it or the separately approved post-release commit that opens its successor.

For active Podway-managed Aquarium work, require an explicit commit handoff from the current Aquarium execution context (accepting it regardless of which Aquarium skill started or advanced the session). For v3 delegated commits require the separate Base-owned effect grant bound to the accepted candidate and operation, and return verified pre/post identity and the actual result for the Coordinator's [receipt and continuation check](../../references/adaptive-execution.md#scoped-apply-and-effect-receipts). Distinguish member-Task grants, explicit correction grants, conditional Epic closeout grants (requiring actual user acceptance), and validation-remediation one-commit grants under [roadmap-reconciliation.md](references/roadmap-reconciliation.md).

## Reconcile Roadmap Context

Apply [roadmap-reconciliation.md](references/roadmap-reconciliation.md) for the complete outside-managed-work rules, full handler-handoff schema, and variant-specific handoff rules:

- **Outside managed work**: When no roadmap candidate or no `In Progress`/`In Review` task exists, do not invent task transitions. When one or more `In Progress` or `In Review` tasks exist, always ask whether the commit belongs to one exact task or is unrelated to every listed task (never infer from files, branches, or context), showing candidates, statuses, and exact proposed scope first. For a non-terminal task, require choosing a roadmap-defined terminal state, explicitly authorizing a status-preserving checkpoint commit (one-commit authority only), or canceling.
- **Handler commit handoffs**: Require verified `change-origin` and `workflow-owner`, repository, canonical roadmap path, exact task or epic ID, exact commit scope, authorization source (`acceptance-source`, `acceptance-authority`, `accepted-target`, unconsumed grant when applicable), lifecycle and record decisions, Podway continuation (final closeout vs remaining in-session work), verification and review evidence (marking inapplicable route fields explicitly), complete local-settlement composition, release-note decision (`entry`, `intentional no-note`, or `not-enrolled`), promoted-evidence manifests and digests, and hardening-deferral evidence (or explicit statement that none applies). Reject stale, ambiguous, or incomplete handoffs rather than reconstructing approval.
- **Variant handoffs**: Retain `aquarium:epic-squad` via [the Squad consumer](../../references/epic-squad-execution.md#additional-reviews-and-commits) (`target.squad.work_unit_kind`); keep validation-remediation source assessments separate from pending whole-Epic confirmation; preserve [Procedure promotion](../../references/procedure-promotion.md) separation from original closeout; enforce `release-handler` exact operation (`settlement`, Stage 1–3 non-distributed `tests/**` or `tests/manual-e2e/**` curation, `retarget`, `release`, or `next-cycle`) under either direct one-commit user authority or an unrevoked `Gate 1` / `Gate 2` envelope grant (unless covered by fresh `Conditional Stop 1-A` user approval, failing closed on distributed diffs outside Gate-1-approved Stage 4 release metadata and `CHANGELOG.md` release-date heading substitution on `release` or on unapproved `CHANGELOG.md` semantic diffs); accept unified exact-candidate acceptance + one-commit user replies at combined terminal gates (`tool-adoption` Track A Gate 2, Track B Gate 1 / Gate 3, honoring explicit `"accept without commit"` / `"수락하되 커밋 보류"` splits); and require explicit changelog approval before direct commits when release notes are enrolled. Pre-`v0.1.25` Sync Window 1 maintainer dogfooding reads checkout-local `task-commit` paths directly under the `ADR-0008` bridge rather than dispatching host-installed `v0.1.24` Class 3 `task-commit`.

## Prepare the Exact Commit

Apply [commit-preparation-and-gate.md](references/commit-preparation-and-gate.md) for full staging, amend, Lore, Sanho, promoted-evidence, and hardening-deferral checks:

- Apply only the explicitly approved lifecycle, record, and release-note edits; renew stale direct or final Epic acceptance on any candidate change (return delegated Epic candidate changes to `epic-handler`). Verify accepted compositions against [directory agent guidance](../../references/directory-agent-guidance.md) without authoring semantic guide edits during commit preparation.
- Isolate staging to authorized paths/hunks, preserve unrelated staged and unstaged work, and immediately before committing re-read the staged roadmap entry, `git diff --cached`, staged tree/blob identities, and Git status.
- When promoted-evidence packages are included, validate the evidence root (`AGENTS.md` Project Configuration or `evidence/aquarium/`), schema, non-symlink regular payloads, and v2 identity digest by running `python3 <skill-directory>/scripts/source_identity_digest.py` ([source_identity_digest.py](scripts/source_identity_digest.py)) with the identity JSON object on stdin, emit repeatable `Aquarium-Evidence: <repository-relative-manifest-path> sha256:<64-hex-manifest-digest>` trailers, and never add `Mulgae-Deferred-Run` or `Mulgae-Deferred-Finding` trailers.
- Reference `$lore-commits` before non-trivial commits (routing required missing Lore to `$aquarium:dev-setup-global`) and `$use-sanho` before committing in Sanho-managed repositories.

## Prepare the Commit Message and Commit Through the Gate

Apply the shared attribution contract, resolve the Task's parent Epic from the staged canonical roadmap (`aquarium:task-commit` for direct commits with no prior Aquarium workflow; `none` only for established absence), and parse the prepared message with `git interpret-trailers --parse` requiring exactly one `Aquarium-Workflow`, `Aquarium-Epic`, and `Aquarium-Task` value in the single final trailer block.

In a repository with a roadmap, bind the exact identity snapshot values to task-scoped `aquarium_commit_name` and `aquarium_commit_email` variables and execute exactly one direct commit with author/committer env overrides unset, all six Git identity keys pinned, and `AQUARIUM_COMMIT_GATE=task-commit-v1` scoped solely to that command:

```bash
env \
  -u GIT_AUTHOR_NAME \
  -u GIT_AUTHOR_EMAIL \
  -u GIT_COMMITTER_NAME \
  -u GIT_COMMITTER_EMAIL \
  AQUARIUM_COMMIT_GATE=task-commit-v1 \
  git -c user.name="$aquarium_commit_name" \
      -c user.email="$aquarium_commit_email" \
      -c author.name="$aquarium_commit_name" \
      -c author.email="$aquarium_commit_email" \
      -c committer.name="$aquarium_commit_name" \
      -c committer.email="$aquarium_commit_email" \
      commit ...
```

Never export `AQUARIUM_COMMIT_GATE`, pass `--author`, or amend/push without separate explicit authorization. Excessive shell nesting depth (`MAX_SHELL_DEPTH = 16`) containing `git` and `commit` tokens fails closed regardless of roadmap enrollment. In roadmap repositories, the hook also rejects `sh`/`bash`/`zsh`/`dash`/`ksh` `-c` and `eval` wrappers even when the marker is set, and post-`commit` forbidden flags or pathspecs: `-n`/`--no-verify`, `-a`/`--all`, `-i`/`--include`, `-o`/`--only`, `--interactive`, `-p`/`--patch`, `--author`, `--pathspec-from-file`, and positional pathspecs (including after `--`). Without roadmap enrollment, use native Git and repository commit rules without imposing the roadmap gate's local-identity pins or marker.

After committing, re-parse the committed message and trailers, compare the committed diff byte-for-byte with the recorded staged diff (or full staged tree for an amend), verify `%an%x00%ae%x00%cn%x00%ce` matches the identity snapshot exactly (never auto-amending on mismatch), verify release-note and promoted-evidence digests, inspect worktree residue, refresh Sanho status, and return verified post-hook evidence and continuation hints to the caller under [commit-preparation-and-gate.md](references/commit-preparation-and-gate.md).
