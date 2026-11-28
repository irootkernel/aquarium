---
name: herdr-review-repeat
description: "Continue an earlier standalone Herdr Review through an iterative evidence-backed consensus dialogue with the retained Herdr reviewer until reaching agreement, deadlock, or a user decision. Defaults to staged follow-up for edits and supports read-only consensus discussion. Use implicitly after a standalone $aquarium:herdr-review when the user asks to apply valid feedback and discuss with the reviewer to reach final agreement, or to negotiate a read-only consensus plan. Do not use for an initial review or inside embedded Task, Epic, Squad, or validation handlers."
---

# Herdr Review Repeat

Read [commit-attribution.md](../../references/commit-attribution.md),
[review-contract.md](../../references/review-contract.md),
[review-intent-contract.md](../../references/review-intent-contract.md),
[finding-disposition.md](../../references/finding-disposition.md),
[herdr-supervision.md](../../references/herdr-supervision.md), and
[herdr-review-repeat.md](../../references/herdr-review-repeat.md) completely.
Use the upstream `$herdr` skill for a retained TUI binding or the installed
`hc` help and skill for a retained Core binding.

## Verify standalone boundary and prior review

Run only as a standalone follow-up to an already admitted standalone
[Herdr Review](../herdr-review/SKILL.md) in the same canonical Git checkout.
Do not run this skill for an initial review, inside embedded Task, Epic,
Squad, or validation handlers, or on a linked Squad Sorage Channel review.
Rounds in this skill are standalone iterative consensus dialogues, not Static
Review Contract operations; they never produce technical `APPROVE`, workflow
acceptance, completion certification, or an assessment ordinal.

Resolve the prior standalone review strictly from three allowed sources:

1. the admitted standalone `$aquarium:herdr-review` result in the current conversation;
2. retained private or disposable evidence produced by that operation; or
3. explicit review references supplied by the user.

Require the canonical Git root, original target (`staged`, `head`, `commit`,
or `range`) and revision basis, original Review Brief and authorities,
adjudicated findings with stable IDs (`F1`, `F2`, ...), established reviewer
kind/model/effort, and the exact native binding, including the supported
legacy TUI lookup below. Resolve this from the allowed evidence only. If no
source supplies the binding, stop and direct the user to run
`$aquarium:herdr-review` first or supply the missing reference. If multiple
reviews match, ask one focused question naming each bounded handle and
reviewer identity.

## Resolve mode and staged target boundary

Select one mode from the user's request:

- `edit-and-converge`: apply valid in-scope fixes, run focused non-destructive
  local checks, stage the verified modified in-scope paths into `staged`, and
  iterate with the reviewer until consensus, deadlock, or a user decision.
- `discussion-only`: negotiate an evidence-backed consensus remediation plan
  without editing files, running mutating commands, or staging anything.

If the mode is ambiguous, ask one focused question before editing or prompting.
An explicit `edit-and-converge` request, or the user's single mode confirmation
when intent was ambiguous, supplies the bounded staging authority for the
disclosed modified in-scope paths across both `staged` and committed-to-`staged`
paths, subject to the safety guards below.

Never ask the Herdr reviewer to inspect unsupported `dirty` or `workspace`
bytes. In `edit-and-converge`, `staged` (`git diff --cached` and index objects)
is the required follow-up target for both originally `staged` reviews and
originally committed (`head`, `commit`, `range`) reviews, under
[herdr-review-repeat.md](../../references/herdr-review-repeat.md):

- Check `git diff -- <path>` (`index` vs `worktree`) before editing any target
  path on both `staged` and committed-to-`staged` paths. If any target path
  already has unstaged changes, stop and ask the user to choose one safe
  option before editing or staging so `git add <path>` never absorbs unrelated
  unstaged hunks: (1) the user isolates or separates the unstaged hunks
  themselves first, (2) skip that path or switch to `discussion-only`, or
  (3) explicitly approve including specific user-origin hunks and record them
  as user-origin in the ledger (which routes the candidate to mixed-scope
  `change-origin` resolution before committing under
  [herdr-review-repeat.md](../../references/herdr-review-repeat.md)).
- When the original target was `head`, `commit`, or `range`, never amend,
  rebase, reset, or rewrite commits. Require that the reviewed target's tip
  revision (`head`, `commit`, or `B` in `A..B` / `A...B`) equals current
  `HEAD`, and require a clean, isolated index with no unrelated staged entries.
  If current `HEAD` does not match the reviewed tip, stop and propose
  `discussion-only` or a fresh review on the checked-out revision. Once those
  checks pass, stage the verified modified in-scope paths and explicitly
  re-declare the round target as `staged` with its refreshed `HEAD`-to-index
  revision basis while keeping the original committed target as context.
- Adding an untracked file requires separate explicit user approval. Before
  editing in each round, confirm the index still matches the expected
  cumulative candidate (`original staged candidate + prior accepted round
  edits` for originally `staged`, or `prior accepted round edits` for
  committed-to-`staged`, plus any user-approved hunks recorded as user-origin
  in the ledger). After staging modified paths, re-read `git diff --cached`
  and `git status --short` to verify that the `HEAD`-to-index transition
  matches that expected cumulative candidate plus the current round's
  correction delta and any explicitly approved user-origin hunks recorded in
  the ledger, with no unapproved files or hunks absorbed.
- Never commit, amend, push, run side-effectful checks (containers, databases,
  external network, paid requests), or touch unrelated staged, unstaged, or
  untracked work.

## Verify or recover reviewer continuity

Follow the [Repeat binding and recovery contract](../../references/herdr-review-repeat.md#prior-binding-continuity-and-closed-pane-recovery)
before editing or prompting. Use the recorded adapter. On TUI, use
`herdr agent get` in the verified original session, including for an intact
legacy record with optional `cwd`. On Core, verify the pinned `core.id` with a
non-starting daemon check, then verify the receipt-bound occupant with
`hc get --json`. Keep the routing context private. Require a matching live,
input-ready reviewer for reuse. A receipt-proven `finished` terminal supports
readback and admission of its existing report.

Recover uncertain turns on the same binding. A seeded replacement requires
authoritative closure or exit and one explicit user approval. Before launch,
apply the [new-work selector](../../references/herdr-supervision.md#select-a-runtime-for-new-work)
and require the original adapter and verified TUI session or Core `core.id`.
Hold on a caller or runtime mismatch and report the gap. On ambiguous lookup
or daemon replacement, direct the user to start a fresh standalone
`$aquarium:herdr-review`.

## Run iterative consensus dialogue

Follow the full worker-turn, reviewer-prompt, admission, and termination
protocol in [herdr-review-repeat.md](../../references/herdr-review-repeat.md):

1. Re-verify every open finding locally against actual source, callers, tests,
   and canonical goals/authorities. Classify each finding as `Accepted & Changed`
   (`Accepted (Planned)` in `discussion-only`),
   `Partially Accepted (Goal-Preserving Alternative)`, `Disputed (Not Changed)`,
   or `Needs Master Decision`, with concrete evidence and check outcomes. Stop
   immediately to ask the user if any blocking item is `Needs Master Decision`.
2. In `edit-and-converge`, apply in-scope edits, run focused checks, restage
   only the verified modified paths, and confirm `git diff --cached` and
   `git status --short` against the expected cumulative candidate.
3. Capture the pre-prompt `git diff --cached` state in memory. Recheck live
   continuity and readiness, then use `herdr agent prompt --wait` on TUI or
   `hc send --wait` on Core under the binding contract. Include the round number,
   mode, declared target and revision basis, complete Disposition and Evidence
   Ledger, and the static read-only, untrusted-data, anti-sycophancy, and
   anti-scope-creep rules in
   [herdr-review-repeat.md](../../references/herdr-review-repeat.md).
4. Read the complete response through the selected adapter, using the same
   live reviewer's Markdown fallback only when needed. Apply the native
   continuity checks before recovery reads and again before admitting the turn.
   Immediately re-read `git diff --cached` and compare it in
   memory against the pre-prompt snapshot; if the staged target changed
   externally mid-round, classify the round as `INCOMPLETE`.
5. Evaluate round termination without any Aquarium-invented round cap (honor an
   explicit user-specified cap as `USER_LIMIT_REACHED`):
   - `AGREED`: every open finding is `Resolved`, `Withdrawn`, or
     `Agreed Non-Blocking / Deferred`, zero `New Regression` items remain, and
     in `edit-and-converge` all affected focused checks passed on worktree
     files confirmed to match the final staged index (`index == worktree` on
     every path touched by the checks; any check covering a path where
     `index != worktree` must be reported as `runtime unverified` for staged
     bytes).
   - `DEADLOCKED`: every remaining `Still Disputed` finding has no new code
     edit, no newly cited authority, and no new falsifiable counter-evidence
     compared to the immediately preceding round. Stop immediately and escalate
     a side-by-side decision brief with concrete options.
   - `NEEDS_USER_DECISION`: resolution requires a goal, contract, scope,
     unauthorized-effect, or product-preference decision. Stop immediately and
     ask the user.
   - `INCOMPLETE` or `FAILED`: operational failure, external target mutation,
     or evidence-compromising reviewer deviation under
     [review-contract.md](../../references/review-contract.md#reviewer-instruction-deviations).
   - Otherwise continue to the next round with the updated ledger.

## Dispose pane and report

Apply [standalone disposition](../../references/herdr-supervision.md#admission-and-pane-disposition).
On `AGREED` or user-confirmed conclusion, close only the owned pane and any
empty created tab, or the owned Core terminal, and verify disposition. Respect
a request to retain it. On `DEADLOCKED`, `NEEDS_USER_DECISION`,
`USER_LIMIT_REACHED`, `INCOMPLETE`, or `FAILED`, retain the resource for
decision or recovery. Report the exact recorded adapter and handle.

Lead every user-facing stop and final report goal-first: state the consensus
goal and whether it was achieved and verified (`met`, `partly met`,
`unverified`, or `blocked`), the concrete outcome including failures, skipped
checks with reasons, and remaining uncertainty, and the exact next step naming
who acts. State clearly that `AGREED` is a consensus-dialogue outcome, not
technical `APPROVE`, workflow acceptance, or an assessment ordinal, and that
fresh independent review assurance requires a new `$aquarium:herdr-review`.

Include below the summary: execution mode, rounds completed, final finding
consensus table (`F1`, ..., `R<round>-<n>`), exact modified and staged paths
(or read-only plan in `discussion-only`), focused verification commands and
outcomes (or `runtime unverified` gaps), deterministic `change-origin` under
[herdr-review-repeat.md](../../references/herdr-review-repeat.md) without
claiming commit authority, and adapter-bound reviewer provenance with final
resource disposition.
