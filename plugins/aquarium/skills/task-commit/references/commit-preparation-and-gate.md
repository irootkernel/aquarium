# Commit Preparation, Promoted Evidence, and Gate Execution

Read this reference before preparing staged diffs, validating promoted-evidence packages or hardening deferrals, handling amends, formatting trailers, executing the gated commit, and performing post-commit verification.

## Prepare the Exact Commit

Apply only the lifecycle or record edit explicitly selected by the user or supplied by a valid handler handoff. Preserve the selected task's exact current state for an approved checkpoint. Any candidate change after acceptance or its handoff makes that exact-candidate acceptance stale. For delegated Epic work, return the changed candidate to `epic-handler` for fresh evidence and acceptance within the current grant; do not demand user acceptance merely because the candidate changed. Direct user acceptance and final Epic acceptance must be renewed by the user when their accepted candidate changes.

Follow [directory agent guidance](../../../references/directory-agent-guidance.md) when checking the accepted composition. For a handler handoff, affected canonical documents and guides belong to the reviewed candidate or its exact accepted and verified settlement delta; verify that the staged diff contains them unchanged, together with the accepted implementation and tests. For a direct commit, the diff the user accepted is that composition. Return only a difference between the staged diff and the accepted composition to its owner. Do not judge whether documentation is complete or consistent, and do not author or append semantic guide changes during commit preparation. Preserve the exact authorized lifecycle, record and release-note preparation operations above; any resulting candidate still needs its applicable exact acceptance.

Require the release-note decision to match the final diff. An `entry` must appear exactly once under the current open target in the authorized changelog path. `intentional no-note` normally permits no changelog edit, and `not-enrolled` is valid only when no authority is declared.

With an exact `$aquarium:release-handler` handoff (under direct one-commit user authority or an unrevoked `Gate 1` / `Gate 2` envelope grant), `intentional no-note` may include only the approved `settlement`, bounded Stage 1–3 non-distributed `tests/**` or `tests/manual-e2e/**` graduation/curation (with zero `CHANGELOG.md` edit), open-target `retarget`, Stage 4 `release` heading transition with unchanged entry bytes (and Gate-1-approved release-metadata version stamps and deterministic release/compare links only), or an approved empty `next-cycle` section (when authorized by the `Gate 2` bundle grant, only after verified `v5` `verify_complete`, passed `Publication completion`, and clean/equal remote `main` ancestry; a separately granted direct-authority `next-cycle` heading commit remains permitted). A `Conditional Stop 1-A`-approved fix is also admitted when it carries explicit user approval and its approved release-note decision (`entry` or `intentional no-note`). Unless covered by fresh `Conditional Stop 1-A` user approval, fail closed on any distributed path diff outside Gate-1-approved Stage 4 release metadata on `release` or on any unapproved `CHANGELOG.md` semantic edit. Always reject a stale target, missing decision, mismatched entry, self-referential settlement entry, or rewrite of completed release history.

At combined terminal gates (`tool-adoption` Track A Gate 2, Track B Gate 1 / Gate 3), treat one affirmative user reply covering both exact-candidate acceptance and commit authorization as satisfying this boundary for those unchanged bytes (plus the approved status-only edit in `$aquarium:task-close`); honor explicit `"accept without commit"` / `"수락하되 커밋 보류"` splits by stopping before commit. Sync Window 1 pre-`v0.1.25` dogfooding reads this reference and `SKILL.md` directly from the checkout under the `ADR-0008` bridge instead of host-installed `v0.1.24` Class 3 dispatch.

Stage only the authorized paths or hunks. Preserve unrelated staged and unstaged work; stop if the commit scope cannot be isolated safely. Immediately before committing, re-read the staged roadmap entry, `git diff --cached`, staged tree and blob identities, and full Git status. Confirm that:

- the applicable identity snapshot still matches: repository-specific `user.name` and `user.email` with scopes and origins when a roadmap is present, otherwise the resolved native author and committer identities;
- the selected task relationship and approved terminal or unchanged-checkpoint status still match the user's answer;
- the handler handoff's lifecycle or record edit, including an explicit absence, still matches the staged snapshot;
- a declared unrelated commit contains no unintended task lifecycle transition;
- for a completion commit, the reviewed implementation plus any exact accepted and verified local-settlement delta, accepted lifecycle or record decision, and accepted post-review promoted-evidence packages equal the staged diff; for a validation-remediation commit, the accepted verified correction and its explicitly approved decisions equal that diff while whole-Epic confirmation remains pending;
- unrelated pre-existing staged content is absent from the intended commit.

For an explicitly authorized amend, inspect the existing HEAD's parent, author, message, complete diff, and live remote publication state. Require one unambiguous unpublished HEAD whose existing content and staged delta both belong to the approved replacement. Record the intended full staged tree, parent, author, and message before amending. Stop if publication cannot be ruled out, the existing commit includes unrelated work, or the replacement scope is unclear.

An accepted local-settlement composition may differ from the provider-reviewed target only by its enumerated verified delta. Do not require or launch another provider review for that difference. Reject an unknown source basis, nonzero pending Low disposition, local correction or current blocker count, failed or stale local check, mismatched final target, or any extra path or hunk. This commit skill never owns review dispatch.

Before a non-trivial commit, reference `$lore-commits` and follow it when available. Repository-required IDs and prefixes override Lore, which never grants commit authority. If Lore is required but unavailable, stop and return an exact `$aquarium:dev-setup-global` continuation request. Otherwise report its absence once and use the shared message format with the three required attribution trailers; history does not choose a conflicting format.

### Promoted Evidence and Hardening Deferrals

When a handler handoff includes one or more promoted-evidence packages:

- Resolve the evidence root from the applicable repository `AGENTS.md` Project Configuration or use `evidence/aquarium/` when none is declared. Require one unambiguous repository-relative tracked root; reject ignored, outside-repository, or symlinked roots and paths.
- Require the manifest version supported by the shared evidence contract, no runtime identity, an approved purpose and work unit, and only staged regular non-symlink payloads beneath its package directory. For v1, bind the supplied native content SHA-256 and capture-time Git object ID. For v2, validate the shipped JSON Schema and require the identity to equal the retained public preflight target. Run `python3 <skill-directory>/scripts/source_identity_digest.py` ([source_identity_digest.py](../scripts/source_identity_digest.py)) with that identity on stdin and match its digest to the manifest, preflight and receipt-bound run digest; derive consistency from scope under the shared contract. Require the owning workflow's current source-consistency observation and applicable staged Task content binding. v2 payload paths are package-relative and unique, and its directory must equal the staged manifest SHA-256. A metadata digest cannot prove unchanged source content. Reject a missing, stale, or mismatched owning-workflow validation result and prohibited private content under the shared contract.
- Recompute every staged payload digest and the staged manifest digest. Require the supplied digest to use exactly one `sha256:` prefix and match the exact `manifest.json` bytes. Reject any path, byte, target, schema, content, or digest mismatch.
- Reject any staged modification, replacement, move, or deletion of an existing tracked package. A changed package uses a new directory named by the v1 native content digest or v2 manifest digest; preserve every previously committed package.
- Add one repeatable `Aquarium-Evidence: <repository-relative-manifest-path> sha256:<64-hex-manifest-digest>` Lore trailer per unique package in supplied order.

When the same handoff also includes a hardening deferral, reference `$use-mulgae` and use only read-only exact-run inspection and receipt-bound findings queries for native reads. Require committed publication, a successful findings query, exact membership of every supplied finding ID in the supplied run, the same publication receipt throughout, and equality of the schema-specific native target binding with the promoted manifest. For v2, inspection supplies the publication's metadata digest; verify it against retained preflight and the locally recomputed identity digest, derive consistency from scope and require the current source-consistency observation. Inspection does not supply the full identity or consistency, and its digest is not a content hash. Reject an unavailable run, mismatched or duplicate finding, uncertain query, or deferral metadata from any caller other than the owning epic-handler.

Never add new `Mulgae-Deferred-Run` or `Mulgae-Deferred-Finding` trailers. Do not copy finding descriptions, recommendations, severities, paths, reports, provider or model identities, runtime identities, or private native artifacts into the commit message. When the handoff explicitly says that no promoted evidence applies, add no `Aquarium-Evidence` trailer.

Before committing in a Sanho-managed repository, reference `$use-sanho` and follow its commit-boundary workflow when available. If unavailable and required, stop and route the global skill gap to `$aquarium:dev-setup-global`; otherwise use the repository-required check or minimal `sanho status --json` fallback. Sanho status never grants commit authority.

## Prepare the Commit Message

Apply the shared attribution contract to the exact accepted candidate. Preserve the verified originating workflow, resolve the selected Task's parent Epic from the staged canonical roadmap, and show the complete subject, optional body, and single trailer block. Use `none` only for an established absence. A direct commit with no original Aquarium workflow records `aquarium:task-commit`.

Before executing the commit, parse the prepared message with `git interpret-trailers --parse` and require exactly one of each expected `Aquarium-Workflow`, `Aquarium-Epic`, and `Aquarium-Task` value. Keep all required evidence and native provenance in the same final block. Reject an unparsed, duplicate, conflicting, or stale field before committing; never add a commit just to record attribution.

## Commit Through the Gate

In a repository with a roadmap, bind the exact identity snapshot values to task-scoped `aquarium_commit_name` and `aquarium_commit_email` variables. Run exactly one direct commit with all author and committer environment overrides removed, all six Git identity keys pinned to the repository identity at command scope, and the hook marker scoped to that process:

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

The explicit `author.*` and `committer.*` pins prevent system, global, local, worktree, or conditional configuration from overriding the repository `user.*` snapshot. Do not pass `--author` or otherwise override the pinned author or committer identity. The marker signals only that this skill completed the checks above. Never export it globally, use it outside this skill, or treat it as authority. Do not amend or push without separate explicit authorization.

In roadmap repositories, `plugins/aquarium/hooks/task_commit_gate.py` additionally denies:

- `git commit` wrapped inside `sh`, `bash`, `zsh`, `dash`, or `ksh` `-c` or `eval` (even if `AQUARIUM_COMMIT_GATE=task-commit-v1` is set on the outer or inner command);
- post-`commit` forbidden flags and pathspec operands: `-n`/`--no-verify`, `-a`/`--all`, `-i`/`--include`, `-o`/`--only`, `--interactive`, `-p`/`--patch`, `--author` / `--author=*`, `--pathspec-from-file` / `--pathspec-from-file=*`, and any positional pathspec (unrecognized non-option before `--` or any token after `--`).

Across all repositories (even outside roadmap repositories), shell nesting beyond `MAX_SHELL_DEPTH = 16` fails closed when both `git` and `commit` tokens appear.

Canonical `task-commit` forms remain permitted when gated, including `-m`/`--message` (including balanced `$(cat <<'EOF' ... EOF)` bodies), `-F - <<'EOF'`, `-t`/`--template`, `-q`/`--quiet`, `-v`/`--verbose`, attached-only `-u[mode]`/`-S[keyid]` (e.g. `-uno`, `-uall`, `-Skeyid`), attached value short forms (e.g. `-mnote`, `-Fnote`, `-tmsg`), `--amend`, `--allow-empty`, `--no-edit`, `--cleanup=...`, and `--trailer=...`. Non-roadmap repositories are unaffected by these roadmap-only restrictions.

Without roadmap enrollment, create the one authorized commit using native Git and the repository's commit rules. Do not impose the roadmap gate's local-identity requirement, identity pins, or marker. Verify its actual author and committer against the previously resolved native identities.

After the commit and its hooks, parse the actual committed message again and verify the expected subject and all three attribution values, permitting supported native provenance additions. A mismatch is an incomplete result with an existing commit; report it without automatically amending or creating another commit. Compare a new commit's diff with the recorded staged diff byte-for-byte. For an amend, compare the replacement tree with the recorded full staged tree and the staged delta with the approved change. Read `%an%x00%ae%x00%cn%x00%ce` from the new commit and require both author and committer to match the identity snapshot exactly. Do not amend an identity mismatch automatically. Also verify the release-note decision and every expected promoted-evidence trailer and committed manifest/payload digest, inspect staged, unstaged, and untracked state for residue or hook changes, and refresh the applicable Sanho status.

For an amend, also verify that the replacement commit has the recorded parent, author, and message.

Finish after the checks above when the current request is limited to a commit or amend. Choosing a commit method neither approves nor cancels later checks. Compare the user's current direction with prior authorization and the owning workflow's requirements. Run a previously approved check when its authority remains current; if the user limits the request to the commit, report the check as pending. A new commit SHA alone does not start a release or compatibility gate.

For a delegated commit, return to the current Aquarium caller after verifying the result. For an active Podway-backed workflow, echo the caller's session-relative continuation and include the observed session ID, revision and lifecycle as read-only continuation hints, not mutation fences. The caller re-observes before any finalization or remaining workflow mutation. A user-limited Podway-backed commit returns with finalization pending. Commit success alone does not establish managed-workflow completion or grant a Podway lifecycle mutation.

Report the commit ID, verified workflow, Epic and Task attribution, task relationship, final roadmap state, release-note target and decision, committed paths, checks and evidence inherited from the owner, evidence trailer state when applicable, remaining worktree state, and publication gap.

The bundled hook is a local guardrail, not complete enforcement: it detects direct shell `git commit` invocations in roadmap repositories, while indirect commits performed by other tools may not pass through that boundary.

An adaptive caller includes its exact retained source/binding identity and mapped session-relative continuation from [adaptive execution](../../../references/adaptive-execution.md). Preserve its distinct grants and return actual post-hook commit evidence. A recovered successful commit is evidence to verify, not authority to repeat it. Native finalization remains with the caller.
