# Release preparation and QA handoffs

Use this reference from [release-handler](../SKILL.md) for standalone
`--manual-e2e` (`--qa-only`) checks and publication requests. The
[release orchestration contract](release-orchestration.md) owns roles, original
evidence, and the four assessment boundaries. Post-freeze Stage 5 gates,
publication, and recovery follow [gate convergence](gate-convergence.md) and
[publication evidence and recovery](publication-recovery.md).

Finish active releases with their installed workflow before updating. Start new
invocations under the updated contract; old Coordinator summaries do not replace
independent assessments. Current source ships a single-repository four-host
plugin (AGY, Claude Code, Codex, and ZCode manifests and isolated hooks from
`plugins/aquarium/`), using AGY-primary installed VM qualification. Development
CLI participation establishes no additional shipped host support or installed
qualification beyond verified qualification evidence. TASK-175/176 retain
integrated scenarios and installed observations.

## Route intent and establish roles

Route standalone **`--manual-e2e [ID|domain|all]`** (`--qa-only` alias) requests
before publication role dispatch: select matching `ME2E-NNN` scenarios from
`tests/manual-e2e/` (`isolated-dir` default, `haepari-vm` when host pollution
risk exists, `multi-device`), run real built test binaries, execute `Cleanup`,
and report results without touching release metadata, version stamps, tags, or
publication. On unmigrated `aquarium-test-contract/v1` repositories lacking
`tests/manual-e2e/`, route standalone QA requests to legacy `$aquarium:release-qa`.

Route a retarget-only request through the handler's existing heading-edit branch
before mandatory release-role dispatch. Preserve its baseline/version/conflict
discovery, exact approved heading diff, release-notes inspector, documentation
checks, `intentional no-note` commit handoff, and separate commit/push authority.
It requires no new Executor discovery, Evaluator cycle, Manual E2E, or release
publication. Invalid facts or withheld authority stop the corresponding effect;
do not switch to publication. Next-cycle opening keeps its separate path.

For publication, the same Coordinator owns the invocation, user decisions,
assignments, complete result intake, commit handoffs, and publication authority.
Use supported native Executors and an independent report-only
[Evaluator](../../goal-evaluator/SKILL.md) in the Coordinator's harness, preserving
supported selected options or defaults. Keep one logical Evaluator when supported.
Read [Executor guidance](../../../references/executor-guidance.md). Missing required
agents or evidence remain gaps; Coordinator self-assessment cannot replace them.
Unavailable private model telemetry remains unknown.

Use ordinary v3 assignments, Executor handoffs, and Evaluator assessments.
Release work uses `procedure: null`, leaving unrelated development sessions
untouched. No synthetic roadmap Task, release Procedure, resume manifest, or new
schema is needed. Only one mutating Executor may operate in the shared checkout.
Settle its commands, descendants, and pending writes before replacement or
candidate freeze.

Carry these inputs in existing fields for every bounded assignment:

| Field | Required release content |
| --- | --- |
| `work` | Repository, release objective, intended version, original policy/requirement sources and their revision or approved basis; established baseline ref/SHA or confirmed first-release basis; `aquarium-test-contract` version (`v2` vs. legacy `v1`). |
| `target` | Current candidate identity and relevant bytes/diff, proposed outputs, `Delta + Touched` `tests/manual-e2e/` selection, check inputs, included/excluded surfaces, and current stage boundary. |
| `authority` | Actual allowed effects, exact proposal approvals, separate check/installation/Git grants, correction and attempt facts, exclusions, and remaining authority. |
| `procedure`, `native` | Null release Procedure context; actual public agent/operation handles, supported configuration observations, and explicit unknowns. |
| `evidence`, `results`, `gaps` | Complete original artifacts and command results with provenance, performed/omitted checks, changed paths, uncertain effects, cleanup/retention, and next owners. |

The Coordinator reads complete actual handoffs and original artifacts, reconciles
omitted or compound requirements, and records pending operations in the existing
conversation/handoff. Keep runtime evidence local under
[evidence residency](../../../references/evidence-residency.md) and
[artifact cleanup](../../../references/artifact-cleanup.md). A verdict grants no
edits, checks, installation, commits, publication, correction, or additional QA.

## Deliver preparation and assess the plan

1. Assign substantive read-only discovery and note preparation to bounded Executors.
   Supply the original release instructions, version/notes authorities, exact Git
   baseline/candidate, `tests/manual-e2e/` catalog (when enrolled on `v2`), and
   authorized remote/hosting observations. Preserve ambient authentication limits
   and operations reserved to the Coordinator. First-release scope requires actual
   confirmation and covers complete reachable history and current public surfaces
   without inventing a previous baseline.
2. Require actual handoffs with every material commit/surface mapped to a proposed
   final note or a supported omission, the exact proposed diff, the planned
   `Delta + Touched` `ME2E-*` scenario selection and pre-Stage-2 deduplication
   ledger (for `v2`: excluded `Delta` items with covering Stage 1 test paths,
   `pre-pruned` obsolete/already-automated `Touches`-matched `ME2E-*` IDs with
   rationale, or `0 scenarios required` excluding policy-due `haepari-vm`),
   intended output inventory, planned Stage 1–5 gate order/commands/pass
   conditions, environment, and gaps. The notes inspector proves structure only.
   The user retains actual version, mode, first-release, and proposal decisions.
   Preserve completed note sections.
3. Supply the independent Evaluator original requirements, discovery handoffs,
   actual decisions, approved note proposal, `Delta + Touched` scenario plan
   and pre-Stage-2 deduplication/`pre-pruned` ledger (or `0 scenarios required`
   rationale), output and gate inventories, check inputs, environment, and
   authority for plan readiness. When VM policy (`haepari-vm`) applies, name its due boundary,
   selected controller/resource, planned occupancy span, native wait/recovery
   owner, recipe consumer-cleanup/inventory owner, and native collection/cleanup
   owner. Otherwise give the policy-grounded non-applicability reason. Planning
   acquires no occupancy, requires no idle resource, and adds no VM gate,
   installation, or submission grant.
4. Under `$aquarium:release-handler`'s Two-Gate Execution Envelope, **`Gate 1: Release Execution Envelope`** consolidates note-settlement diff/commit approval, Stage 1–2 dispatch, conditional one-time `approved_qa_neutral_descendant` pre-authorization (`tests/manual-e2e/**`-only direct child), Stage 4–5 metadata/gate commands, optional provisional next-cycle version, and bounded local `$aquarium:task-commit` authority (`settlement`, non-distributed `tests/**` & `tests/manual-e2e/**` curation preserving approved `CHANGELOG.md` bytes, and Stage 4 metadata-only `[REL]`). Obtain applicable plan-readiness coverage before the settlement commit or Stage 1 gate execution. A negative or inconclusive due result stops that effect. Assign exact approved preparation edits and their authorized focused checks to one Executor; consume its actual changes/results. Before the Coordinator's existing `task-commit` handoff, verify the exact approved diff and current assessment applicability. Changed scope or inputs refresh affected coverage. The settlement commit keeps `intentional no-note` and relies on `Gate 1`'s bounded grant (or standalone grant outside an envelope).

The Evaluator retains every original criterion's source, provenance, applicability,
state, and gap, including unassessed compound parts and future global obligations.
Use the nonfinal `checkpoint_result` for due readiness. Established gaps require
`rework`; evidence gaps remain `evidence-needed`, with both kinds retained when
they coexist. Whole-release passage requires all mandatory original criteria.
The Coordinator checks report completeness and applicability without replacing
the independent judgment. Bookkeeping adds no evaluation cycle.

## Bind the exact QA-ready candidate

After settlement, inspect actual post-hook bytes and require the clean committed
local `main` candidate. Record the exact candidate and live remote-`main` SHA
with `equal` or verified `ancestor` relationship. Retain original command
outputs; cached tracking state is not a live observation. No fetch, merge,
switch, stash, clean, or pre-freeze push repairs a missing relationship. Behind,
diverged, inaccessible, or unprovable state stops as `INCOMPLETE`.

In **Stage 1**, assign repository-required automated gates to an authorized
Executor. On `aquarium-test-contract/v2` repositories, require all three
disjoint tiers — `base` (`make test`), `deploy` (`make test-deploy`), and
`test-release` (`make test-release`, when applicable) — via mandatory outer-layer
`$use-gaori` ([gaori-integration.md](../../../references/gaori-integration.md#three-tier-v2-lifecycle-gate-matrix)).
Its handoff retains exact command, artifact/checksum, candidate, environment,
transport, exits, results, and gaps. Load the paired tool skill and prove
required environment values survive the chosen transport; do not infer an
attached MCP server's environment from the agent shell. Outdated non-distributed
`tests/**` fixes preserving approved `CHANGELOG.md` semantics land in separate
attributed commits under `Gate 1` and loop all 3 tiers until green; any fix
touching distributed production/skill/config paths or changing approved
`CHANGELOG.md` shipped-outcome semantics pauses at **`Conditional Stop 1-A`**
for fresh user direction before committing and looping all 3 tiers.

Preserve [pre-QA rebinding](gate-convergence.md#rebind-pre-qa-evidence),
separate gate authority, and the target's `full`/`light` rules. In `light`
mode, obtain positive confirmation for this exact settled SHA and its required
prior results. Never claim omitted checks ran or silently switch modes.

Supply the independent Evaluator the original requirements, clean exact
candidate, settled note bytes and material-change coverage, original live remote
observations, due Stage 1 results (or exact-SHA `light` confirmation), and the
Stage 2 `Delta + Touched` `tests/manual-e2e/` plan. Include original
candidate-bound VM results only when policy makes them due before Stage 2. Keep
later VM obligations pending and distinguish occupancy, workload, evidence
completeness, recipe cleanup, and native cleanup from assessment. Complete QA
readiness before Stage 2 execution (or legacy `v1` `$aquarium:release-qa`
handoff). Candidate, requirement, mode, or material check-input changes
invalidate affected rows; refresh them before the dependent effect.

## Call QA and delegate bounded remediation

### `aquarium-test-contract/v2`: Stage 2 Manual E2E & Stage 3 Curation

Execute **Stage 2** (`Delta + Touched Catalog`) after applying three mandatory
pre-execution deduplication and pre-prune rules, using real built test binaries
and fresh Executors where practical, withholding suspected fixes and peer
outputs from independent scenario runs:

- **Deduplicate `Delta - Covered_By_Stage1`:** Cross-check `previous_tag..HEAD`
  (or confirmed first-release scope) against Stage 1 passing automated suites
  (`unit`, `int`, `e2e`, `deploy`, `test-release`). Exclude deterministically
  covered behaviors from Stage 2 manual candidates, recording only the covering
  test path(s) as exclusion rationale without duplicating manual runs.
- **Pre-prune existing `Touches`-matched `ME2E-*`:** Inspect existing `ME2E-*`
  scenarios in `tests/manual-e2e/` whose backtick `Touches` globs intersect
  `git diff previous_tag..HEAD` (never blindly re-running untouched historical
  scenarios). Do not force-run entries that are **(i) `obsolete`**
  (feature/path retired or replaced in the delta) or **(ii) already
  graduated/covered** by automated `tests/`; mark them `pre-pruned` with
  rationale and delete or update them in Stage 3.
- **Fast-pass when `0` remain:** If both uncovered `Delta` behaviors and valid
  `Touches`-matched `ME2E-*` scenarios equal `0` — unless separate repository
  policy mandates an installed-VM (`haepari-vm`) gate — never invent filler
  scenarios; record the exclusion/pre-prune rationale, bind
  `qa_evidence_candidate_sha` to the clean Stage 1-converged SHA, pass Stage 2
  immediately as `0 scenarios required`, and proceed to Stage 3/4.
- Cover remaining uncovered `Delta` and valid `Touches`-matched `ME2E-*`
  scenarios under the Two-Tier Isolation Law: `isolated-dir` (default:
  disposable `/tmp` or gitignored `<repo>/config.yaml` `isolation_dir`, zero
  mutation to `~/.*` or `~/.local/bin/`), `haepari-vm` (managed UTM macOS VM
  lease via `haepari` whenever host pollution risk exists, including policy-due
  installed-VM suites under [manual-vm-acceptance.md](manual-vm-acceptance.md)),
  or `multi-device`.
- On any defect, delegate bounded fixes, affected notes, and focused checks to
  one correction Executor, commit via `$aquarium:task-commit` (continuing
  automatically under `Gate 1` for non-distributed `tests/**` fixes that preserve
  approved `CHANGELOG.md` semantics, or pausing at **`Conditional Stop 1-A`**
  when a fix touches distributed production/skill/config paths or changes
  approved `CHANGELOG.md` shipped-outcome semantics), re-verify live remote
  `main` ancestry, and **loop back through both Stage 1 (all 3 tiers) and
  Stage 2** until clean. On `v2` repositories, `manage_release_qa.py`'s legacy
  1-attempt confirmation-manifest stop lock is abolished.

Once Stage 2 passes clean (or fast-passes as `0 scenarios required`) on
`qa_evidence_candidate_sha`, execute **Stage 3** (`tests/manual-e2e/`
graduation & curation) to establish frozen `release_basis`:

- Delete or update Stage 2 `pre-pruned` entries, graduate deterministic checks
  into automated `tests/` suites, retain only essential high-regression
  hard-to-automate scenarios in `tests/manual-e2e/`, and prune obsolete entries.
- Any non-distributed executable `tests/` addition outside
  `tests/manual-e2e/**` commits under `Gate 1` via `$aquarium:task-commit`
  (preserving approved `CHANGELOG.md` semantics), loops back through **Stage 1
  (all 3 tiers)**, and **re-establishes `qa_evidence_candidate_sha` on the
  resulting clean SHA** (recording a fresh Stage 2 zero-delta confirmation /
  `Delta + Touched` re-verification — never carrying a stale prior-SHA
  `qa_evidence_candidate_sha` across an unapproved commit) so `v5` binds cleanly
  as `exact` (`equal`, `0`). Any distributed/production/skill edit or
  `CHANGELOG.md` semantic change pauses at **`Conditional Stop 1-A`** for fresh
  user direction before committing and looping Stage 1 + Stage 2.
- On `v2` repositories, **only** pure non-distributed `tests/manual-e2e/**`-only
  Markdown curation after Stage 2 may use `approved_qa_neutral_descendant`:
  (i) run read-only `$use-gaori` `prepare`, (ii) commit at most **one**
  direct-child curation commit locally under `Gate 1` via `$aquarium:task-commit`
  (setting `release_basis` to that child; otherwise
  `release_basis == qa_evidence_candidate_sha`), (iii) run the independent
  Evaluator 6-condition eligibility checkpoint on that exact clean direct child,
  and (iv) require a pass **before Stage 4** to activate reuse (triggering
  **`Conditional Stop 1-A`** on any negative, inconclusive, or out-of-scope
  result).

### Legacy `aquarium-test-contract/v1` fallback

Only on unmigrated `aquarium-test-contract/v1` repositories does the same
Coordinator invoke legacy `$aquarium:release-qa` and directly assign its fresh
scenario Executors with the complete QA-native withholding brief, preserving
both matrices, fresh-agent results, frozen records, verdicts, and 1-attempt
facts. For a `v1` full-mode `FINDINGS` result, preserve the frozen record first,
delegate bounded remediation to one correction Executor, adjudicate its handoff,
and retain the explicit-confirmation stop before preparing a remediation
candidate or invoking confirmation QA. An Evaluator cannot convert QA `FINDINGS`
or `INCOMPLETE` to `PASS`.

## Prepare, assess and admit confirmation

*(Legacy `aquarium-test-contract/v1` repositories only — `v2` repositories bypass
`manage_release_qa.py` and loop Stage 1 + Stage 2 directly until clean.)*

After actual `v1` confirmation, prepare the clean remediation candidate, rebind
remote ancestry, pre-QA results, and light confirmation, and preserve the frozen
inventory and single attempt:

1. Run `<release-qa-skill-directory>/scripts/manage_release_qa.py prepare-confirmation --input <prepare.json> --output <full-evidence-root>/confirmation-manifest.json`. Keep any superseded valid manifest unchanged and write replacements to a fresh `<full-evidence-root>/confirmation-manifest-<unique>.json`. Helper rejection stops as `INCOMPLETE`; never edit or bypass the manifest.
2. Retain the preparer's returned physical `path` and helper-native canonical `digest` (`canonical_bytes` SHA); bind path, digest, and unchanged bytes in existing evidence fields.
3. Obtain independent QA-readiness coverage after preparation and before `begin-confirmation` creates its claim. A negative result leaves the claim uncreated.
4. Immediately before begin, verify manifest path, native digest, and unchanged bytes match the assessed binding, using QA's fresh physical root and [native fixture-root bindings](../../release-qa/references/confirmation-bindings.md).
5. After begin, verify `claim.manifest` and `claim.manifest_digest` match the assessed binding before any scenario dispatch. Mismatch or uncertainty stops dispatch and reconciles the same request/claim without replacement, redispatch, or a new attempt.
6. Preserve native exact-request recovery before settlement admission without replaying submitted clusters. Nonpassing confirmation stops without another correction, confirmation, or automatic full pass.

Hand [post-freeze convergence](gate-convergence.md) and
[publication readiness](publication-recovery.md) original Stage 1–3 (or legacy
`v1` QA) records/results, `qa_evidence_candidate_sha`, `release_basis`,
unchanged settled note entries, due or pending VM facts, cleanup/retention, and
remaining authority. A passing preparation or QA assessment supplies no
publication readiness, release acceptance, or authority for a later effect.
