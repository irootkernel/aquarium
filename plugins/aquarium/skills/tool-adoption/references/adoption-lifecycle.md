# Tool-Adoption Lifecycle Contract (Stages 0–2)

Read this reference with [SKILL.md](../SKILL.md), [tool-profiles.md](tool-profiles.md), [podway-integration.md](../../../references/podway-integration.md), [ouroboros-integration.md](../../../references/ouroboros-integration.md), [epic-execution-sot.md](../../../references/epic-execution-sot.md), [artifact-cleanup.md](../../../references/artifact-cleanup.md), [commit-attribution.md](../../../references/commit-attribution.md), and [skill-invocation-gating.md](../../../references/skill-invocation-gating.md).

`$aquarium:tool-adoption` composes Aquarium's existing Podway `v3` Procedures and `CO/EE/TE/TO/SO` role machinery without duplicating Procedure families or altering `adaptive_*.py` runtime ownership checks.

## Five Execution Modes

| Mode | Writes / Podway Mutation | Stages Executed | Stop Condition |
| --- | --- | --- | --- |
| `execute` (default) | Separate approvals per Stage 1 and Stage 2 | Stage 0 -> Stage 1A -> Stage 1B -> Stage 2 | Finalized closeout, Dossier deleted, verified commit |
| `plan-only` | **Strictly zero-write** | Stage 0 -> Stage 1A | Proposed Tier/Breaking classification, Roadmap/Dossier outline, verification plan |
| `register-only` | Stage 1 registration & commit only | Stage 0 -> Stage 1A -> Stage 1B | Registration commit verified (and Stage 1 Design session `completed` with `handed_off` when Podway is active) |
| `audit-only` | **Strictly zero-write** | Stage 0 + `audit_tool_adoption.py` (`baseline` or `post-change`) | Structured JSON audit report + scope-boundary reminders |
| `resume` | Per observed active stage | Stage 0 -> observed Stage 1B or Stage 2 state | Continues existing Roadmap Epic/Task + Dossier without duplicate registration |

If host strict Plan Mode is active, treat any mode as strictly zero-write and stop before creating files, mutating Podway, or committing.

## Stage 0: Admission and Request Framing (Read-Only)

1. **Canonical Aquarium source-repo guard (fail-closed):** Resolve the canonical Git root (rejecting symlinks) and verify presence of all four host manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), `docs/roadmap/README.md`, and `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`. Exit immediately with **zero writes** on any mismatch (compensating for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`).
2. **Closed 9-tool & request framing:** Confirm `<tool>` is one of `podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`. Capture:
   - Target version or version range.
   - Execution mode (`execute`, `plan-only`, `register-only`, `audit-only`, `resume`).
   - Delivery engine: `handler` (`epic-handler`, default for multi-Task Epics), `squad` (`epic-squad`, explicit opt-in for large cross-cutting adoptions), or `task` (`task-handler`, single `EPIC-000` Task).
   - Explicit Podway opt-out (if requested before managed-session start; stays local to the named workflow).
   - Optional upstream context: local sibling checkout path (read-only), official release URL/tag, or explicitly authorized Sorage Handoff ID.

## Stage 1: Read-Only Intake, Baseline Audit, and Mandatory Registration

### Stage 1A — Upstream Provenance and Baseline Audit (`CO` + optional read-only `SO`)

1. **Verify exact upstream release provenance:** Resolve the official GitHub release tag, peeled commit SHA, release archive URLs, `SHA256SUMS` / `compatibility.json`, upstream CHANGELOG/ADRs, and complete paired-skill Git tree via [inspect_skill_inventory.py](../../dev-setup-global/scripts/inspect_skill_inventory.py) (or read an explicitly authorized Sorage Handoff via `$use-sorage` under [sorage-collaboration.md](../../../references/sorage-collaboration.md)). Never trust moving branches (`main`/`latest`), never run upstream code, and never mutate host state.
2. **Run baseline audit:**
   ```sh
   python3 -I -B <auditor-script> \
     --repository <repo-root> \
     --tool <tool> \
     --mode baseline
   ```
   Prefer checkout-local `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` when present and verified; fall back to `<skill-directory>/scripts/audit_tool_adoption.py` otherwise. Record `auditor_origin`, AST constants (preserving any `"unknown"` symbols), monotonic Roadmap IDs (`next_epic_id`, `next_task_id`, `active_release_dossiers`), and current budgets/schema status.
3. Clean any disposable `/tmp` upstream archive downloads or skill-inventory extraction scratch created during intake under [artifact-cleanup.md](../../../references/artifact-cleanup.md) once digests and provenance are recorded (before advancing to Stage 1B or stopping in `plan-only`). Stop here in `plan-only` (returning the proposed Tier, Breaking classification, Roadmap/Dossier outline, and verification plan).

### Stage 1B — Classification, Roadmap + Dossier Registration, Commit, and Design Finalization

1. **Classify Tier and Breaking status under `docs/ops/release-policy.md`:**
   - **Tier 1 (Non-breaking additive / non-breaking floor bump / dual-read):** Leaves shipped Podway `v3` YAML/JSON assets (`plugins/aquarium/assets/`), `adaptive_*.py`, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS`, and `aquarium-status` untouched. Raising a minimum version/floor is Tier 1 non-breaking **only** when no user action or host upgrade step is required (per `docs/ops/release-policy.md`).
   - **Tier 2 (Breaking contract, schema, or paired-skill cutover):** Bumps inspector schema versions, alters `CANONICAL_TRUSTED_SKILLS`, raises a minimum version/floor that forces existing users to upgrade to meet it (Tier 2 or higher), or requires any other user-facing update, migration, or manual step. Must declare `breaking` in the Epic/Dossier and include an installed UTM macOS VM verification plan (exact profile VM suite or explicit Dossier VM plan for `—`-suite tools `gaori`, `sanho`, `dolgorae`).
   - **Tier 3 (Deep runtime / Procedure / `aquarium-status` / cross-Epic cutover):** Modifies Podway `v3` Procedures/bindings, `adaptive_*.py`, `aquarium-status` components/contracts, or multi-workflow invariants; requires full compatibility + installed UTM VM acceptance (`podway-upgrade`, `release-acceptance`, or `four-host-qualification` as applicable).
2. **Enter `aquarium-design-v3` via direct-read handoff to [new-feature](../../new-feature/SKILL.md):**
   - Uses the narrow `tool-adoption` exception in [ouroboros-integration.md](../../../references/ouroboros-integration.md) and [epic-execution-sot.md](../../../references/epic-execution-sot.md): omits `target.design.caller` (keeping `adaptive_squad.py:design_return` untouched), allows single-Task `EPIC-000` registration as well as multi-Task `EPIC-NNN`, skips redundant Ouroboros PRD/domain interviews when upstream provenance and baseline audit already settle scope, and **always creates a temporary Work Dossier**. Even when Podway is explicitly opted out (`--podway-opt-out`), Stage 1 still requires independent quality assessment and explicit pre-write exact-diff approval before applying `docs/roadmap/README.md` or Work Dossier changes.
3. **Mandatory Work Dossier template (`docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` entry):**
   Include all of the following pinned sections:
   - Authority, status (`Planned` + `Target Release` + `non-breaking`/`breaking` classification), and non-authority statement.
   - Exact upstream release provenance (repository, tag, peeled commit SHA, checksums/assets, paired-skill tree SHA, optional Sorage Handoff ID).
   - Target architecture and touchpoint delta across inspectors, contracts/skills, four hosts (`agy`/`claude`/`codex`/`zcode`), docs/legal/CHANGELOG, compat targets, and VM suites.
   - Ordered Task breakdown (`TASK-NNN`...) with **pinned tool-adoption acceptance criteria**: checkout-local `python3 -I -B plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py --repository . --tool <tool> --mode post-change` (with `--base-ref <sha>` and `--previous-*` flags when applicable), repository-wide `rg` for retired versions and manual short-schema shorthand check, `make test` green on every Task commit, `AGENTS.md <= 12,288 B`, every `SKILL.md` body `< 24,000 B`, four-host native CLI validation (`AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`), profile compat/VM verification, and honest `unverified` reporting for Master's manual four-host checks.
   - Non-breaking exclusions / breaking VM plan and explicit Dossier closeout contract (`EPIC-NNN` vs `EPIC-000`).
4. **Validate, commit, and finalize Stage 1:**
   - Run `inspect_docs.py` and `ruby tests/validate.rb`.
   - Obtain separate explicit commit approval (document-diff approval alone never grants commit authority).
   - Commit via direct-read handoff to [task-commit](../../task-commit/SKILL.md) with `Aquarium-Workflow: aquarium:new-feature`, `Aquarium-Epic: <EPIC-NNN or EPIC-000>`, `Aquarium-Task: <none or TASK-NNN>`, and `$aquarium:tool-adoption` recorded as invocation context in the commit body.
   - When Podway is active, verify the Stage 1 Podway Design session reaches `completed` with a supported terminal disposition (`handed_off` referencing the verified commit SHA) per [podway-integration.md](../../../references/podway-integration.md#finalize-before-reporting-completion). When Podway is explicitly opted out (`--podway-opt-out`), accepted Dossier/Roadmap content plus the verified Stage 1 registration commit settles Stage 1 without requiring a Podway `completed` Design session.
   - Stop here in `register-only` mode.

## Stage 2: Same-Conversation Delivery, Verification, and Closeout

### Transition Sequence (No Forced Conversation Switch)

1. Confirm Stage 1 is settled: when Podway is active, verify the Stage 1 registration commit is clean on `HEAD` and the Stage 1 Design session is observed `completed` with verified `handed_off` disposition; when Podway was explicitly opted out (`--podway-opt-out`) during Stage 1, accepted Dossier/Roadmap content plus the verified Stage 1 registration commit clean on `HEAD` settles Stage 1 and permits Stage 2 transition without requiring a Podway `completed` Design session. (If the user requested a new-conversation handoff instead, emit an exact `resume` handoff naming repository root, Epic/Task ID, Dossier path, registration commit SHA, and Stage 1 Podway mode (`active Podway` with Design session reference or `--podway-opt-out`), and stop.)
2. Present the **Stage 2 Delivery plan and execution envelope** for **separate explicit approval**:
   - Explicitly disclose Podway prior-session auto-archive behavior when starting the successor Delivery session ([podway-integration.md](../../../references/podway-integration.md#record-terminal-disposition-conservatively)).
   - Confirm zero Stage 1 approval carries over.
3. Pin the committed `docs/roadmap/README.md` and Work Dossier as `work.requirement_sources`, then enter the selected delivery skill via direct-read handoff per [skill-invocation-gating.md](../../../references/skill-invocation-gating.md):
   - Multi-Task `EPIC-NNN` (default): [epic-handler](../../epic-handler/SKILL.md) (`epic-handler-goal-v3` + `epic-handler-validation-v3`).
   - Multi-Task `EPIC-NNN` (explicit opt-in): [epic-squad](../../epic-squad/SKILL.md) (`epic-squad-goal-v3` + `epic-squad-validation-v3`).
   - Single-Task `EPIC-000`: [task-handler](../../task-handler/SKILL.md) (`aquarium-task-v3`).

### `CO/EE/TE/TO/SO` Role Duties During Stage 2

- **`SO` (Support Operator — read-only):** Runs **checkout-local** `python3 -I -B plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py --repository . --tool <tool> --mode post-change` (adding `--base-ref <sha>` and `--previous-version` / `--previous-global-schema` / `--previous-local-schema` when applicable; recording exact `auditor_origin` and preserving `"unknown"` symbols), runs companion repository-wide `rg` checks for retired versions and short schema shorthands, gathers read-only upstream release/checksum facts, executes disposable `/tmp` `make test-*-compat` or four-host probe commands, and removes its owned `/tmp` compat, probe, and archive-extraction directories after the last consumer finishes under [artifact-cleanup.md](../../../references/artifact-cleanup.md) (reporting cleanup separately from probe verdicts at each Task boundary and closeout).
- **`TO` (Task Operator — single active Writer):** Applies the upstream delta across inspectors/constants, tool-catalog/integration references, skills (body `< 24,000 B`, description `<= 1,024` chars and `<= 250` chars recommended), four-host tests, VM recipes, canonical/public/legal docs (`AGENTS.md <= 12,288 B`, `PRIVACY.md`, `TERMS.md`, `README.md`, `README.ko.md`, `TESTING.md`, `CHANGELOG.md` Unreleased, `$humanizer`/`$humanize-korean` once each without retaining `_workspace/`), keeping `make test` green on every Task commit.
- **`TE` / `EE` (Independent Evaluators):** Independently verify `audit_tool_adoption.py` evidence (zero schema drift, zero ignored-runtime leakage, budget compliance, dispositioned stale tokens and advisory counts), four-host parity, breaking/VM policy compliance, and honest `unverified` reporting for Master's manual checks.
- **`CO` (Coordinator):** Owns every approval gate, Writer transfers, completion review dispatch (`mulgae-review` / `subagent-review` / `herdr-review` / waiver), separately authorized UTM macOS VM submission using the exact suite declared in [tool-profiles.md](tool-profiles.md) (or the Dossier's planned installed VM gate for `—`-suite breaking adoptions), Master overall acceptance, Dossier deletion governance, separately authorized Sorage Handoff completion, and `$aquarium:task-commit`.

### Commit Attribution in Stage 2

Keep commit attribution 100% compatible with [commit-attribution.md](../../../references/commit-attribution.md) and `adaptive_execution.py`:

- Stage 1 registration commit: `Aquarium-Workflow: aquarium:new-feature`.
- Stage 2 delivery and closeout commits: actual executing handler (`aquarium:epic-handler`, `aquarium:epic-squad`, or `aquarium:task-handler`).
- Carry `$aquarium:tool-adoption` as invocation context in the commit body. Reserve `Aquarium-Workflow: aquarium:tool-adoption` strictly for standalone non-delegated `tool-adoption` commits.

### Four-Host Qualification and Manual Verification Boundary

- Run local structural and native CLI checks across installed hosts: `make test`, `ruby tests/validate.rb`, `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`, `inspect_docs.py`, and `git --no-pager diff --check`.
- Never mutate host configs, `~/.agents/skills/`, installed plugins, or sibling repos on the development host; run install-dependent or breaking checks only in the dedicated UTM macOS VM under separate Haepari authorization.
- Automated suites cover package structure, links, and helpers only—never live LLM skill behavior. Report Master's separate manual four-host checks (four-host discovery/gating/ZCode budget, fail-closed non-Aquarium refusal, live adoption dry-run) explicitly as `unverified` until Master supplies results.

### Mandatory Work Dossier Closeout Order

1. **Multi-Task Epic (`EPIC-NNN`):** After Master's overall Epic acceptance and within the approved Epic closeout envelope, promote all durable facts to canonical owners, replace `Detailed SOT` in `docs/roadmap/README.md` with `Canonical Outcomes`, remove the entry from `docs/todo/README.md`, delete `docs/todo/TODO-<SLUG>.md`, and commit via `$aquarium:task-commit`.
2. **Single-Task `EPIC-000` (`TASK-NNN`):** Following [epic-execution-sot.md](../../../references/epic-execution-sot.md#close-out-without-manufacturing-documentation), `CO` authorizes deletion and the active Writer `TO` promotes durable content, replaces the Task-level dossier link with canonical outcomes, removes the `docs/todo/README.md` entry, and deletes `docs/todo/TODO-<SLUG>.md` **inside the pre-review Task documentation candidate** before completion review, keeping `EPIC-000` `In Progress`.

### Resume and Handoff Semantics

In `resume` mode, inspect `docs/roadmap/README.md`, the linked `docs/todo/TODO-<SLUG>.md`, Git `HEAD`/worktree state, the recorded Stage 1 Podway mode (`active Podway` vs `--podway-opt-out`), and any applicable Podway session (do not inspect or expect a Podway Design session when Stage 1 used `--podway-opt-out`) before acting:

- If Stage 1 registration is uncommitted, or Stage 1 used active Podway and Design finalization (`completed` + `handed_off`) is pending, resume Stage 1B without creating a duplicate Epic/Task or Dossier.
- If Stage 1 is settled (committed and finalized when Stage 1 used active Podway, or accepted Dossier/Roadmap content plus verified registration commit when Stage 1 used `--podway-opt-out`—do not redo Stage 1B or expect a Podway Design session) and no Delivery session exists, enter Stage 2 at the separate Delivery envelope approval gate.
- If a Stage 2 Delivery session is active, resume the matching `epic-handler`, `epic-squad`, or `task-handler` session under [podway-integration.md](../../../references/podway-integration.md) without replacing or resetting it.
