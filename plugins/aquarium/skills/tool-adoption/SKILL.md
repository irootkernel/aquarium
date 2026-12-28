---
name: tool-adoption
description: "Adopt a released Aquarium ecosystem tool via Track A (Tier 1 dossier-free 2-Gate EPIC-000) or Track B (Tier 2/3 3-Gate Dossier). Use only when explicitly invoked as $aquarium:tool-adoption."
disable-model-invocation: true
---

# Aquarium Ecosystem Tool Adoption

Read [commit-attribution.md](../../references/commit-attribution.md), [skill-invocation-gating.md](../../references/skill-invocation-gating.md), [artifact-cleanup.md](../../references/artifact-cleanup.md), [tool-profiles.md](references/tool-profiles.md), and [adoption-lifecycle.md](references/adoption-lifecycle.md) before acting.

Use `$aquarium:tool-adoption` only when explicitly invoked inside the `irootkernel/aquarium` source repository to adopt newly released versions of Aquarium's closed 9-tool ecosystem catalog: `podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, and `herdr-zcode`. External upstream tools (`ouroboros`, `herdr`, `stack-diagram`, `humanizer`, `im-not-ai`, `lora`, `deslop`, `mise`) are out of scope.

**`ADR-0008` Sync Window 1 checkout-local skill bridge:** While installed four-host plugins remain pinned at `v0.1.24` before `Aquarium v0.1.25` Host Upgrade #1, pre-`v0.1.25` maintainer adoption sessions inside `irootkernel/aquarium` read checkout-local `plugins/aquarium/skills/{tool-adoption,task-handler,task-*,new-feature}/SKILL.md` (including `task-commit` and `task-close`), skill-local `references/*.md`, and shared `plugins/aquarium/references/*.md` directly by filesystem path rather than dispatching host-installed `v0.1.24` Class 3 `$aquarium:task-commit` or stale `v0.1.24` delegated skills, with zero mutation to `~/.local` or installed host plugins.

## Default Posture and Fail-Closed Admission (Stage 0)

Start **read-only**. Before any file write, Podway session mutation, network lookup beyond explicitly requested intake, or Git commit:

1. **Verify canonical Aquarium source root:** Confirm the target path is the canonical Git root (not a symlink) containing all four host manifests (`plugins/aquarium/.antigravity-plugin/plugin.json`, `plugins/aquarium/.claude-plugin/plugin.json`, `plugins/aquarium/.codex-plugin/plugin.json`, `plugins/aquarium/.zcode-plugin/plugin.json`), `docs/roadmap/README.md`, and `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`. Because ZCode `0.18.0` does not enforce `disable-model-invocation: true` at runtime, fail closed with **zero writes** on any non-Aquarium repository.
2. **Validate `<tool>` and frame the request:** Confirm `<tool>` is in the closed 9-tool catalog, and resolve the target version or range, execution mode, delivery engine (`handler` default for multi-Task Epics, `squad` on explicit opt-in, `task` for a single `EPIC-000` Task), explicit Podway opt-out if requested, and optional upstream context (local sibling checkout, official release tag/URL, or explicitly authorized Sorage Handoff ID).
3. **Honor strict Plan Mode:** When active, keep the entire run strictly zero-write and stop after read-only audit and planning output.

## Execution Modes

Select one of five explicit modes (full rules in [adoption-lifecycle.md](references/adoption-lifecycle.md)):

- `execute` (default): Stage 0 admission -> Stage 1A read-only intake and baseline audit -> deterministic **Track A** (Tier 1 non-breaking `EPIC-000` Fast-Track: `2` `source == "user"` gates, `1` commit, skipping `aquarium-design-v3` and `docs/todo/TODO-<SLUG>.md`) **or** **Track B** (Tier 2/3 breaking, multi-Task `EPIC-NNN`, `squad`, `register-only`, `--with-dossier`, or `Track A -> Track B` escalation: `3` `source == "user"` gates preserving Work Dossier and Haepari UTM VM plan).
- `plan-only`: Strictly **zero-write**. Runs Stage 0 + Stage 1A (intake + baseline audit) and returns the proposed Tier/Breaking classification, Roadmap/Dossier outline, and verification plan without creating files, mutating Podway, or committing.
- `register-only`: Runs Stage 0 + Stage 1 through Roadmap + Dossier registration, approved registration commit, and Stage 1 settlement (`completed` + `handed_off` Design finalization when Podway is active, or accepted content + verified registration commit under `--podway-opt-out`), then stops before Stage 2 Delivery.
- `audit-only`: Strictly **zero-write**. Runs [audit_tool_adoption.py](scripts/audit_tool_adoption.py) in `baseline` or `post-change` mode and reports structured JSON findings without mutating files or Podway.
- `resume`: Continues an already-registered adoption Epic/Task (plus Work Dossier on Track B) from observed `docs/roadmap/README.md` and Podway session state without duplicating registration.

## Bundled Read-Only Auditor

Run the stdlib-only auditor with `-I -B` so it imports nothing from the target repo and writes zero files or bytecode:

```sh
python3 -I -B <auditor-script> \
  --repository <repo-root> \
  --tool <podway|mulgae|gaori|sorage|sanho|dolgorae|haepari|haeryong|herdr-zcode> \
  --mode <baseline|post-change> \
  [--base-ref <git-ref>] \
  [--previous-version <semver>] \
  [--previous-global-schema <vN|aquarium-dev-setup-global-inspection.vN>] \
  [--previous-local-schema <vN|aquarium-dev-setup-inspection.vN>]
```

- **Script selection:** Prefer checkout-local `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` when present and verified; otherwise fall back to [audit_tool_adoption.py](scripts/audit_tool_adoption.py) in `<skill-directory>`. Always record `auditor_origin` from the `aquarium-tool-adoption-audit/v1` output and preserve any `"unknown"` AST symbols honestly.
- **Exit codes:** `0` returns structured `status: "ok" | "findings"`; `2` returns a structured fail-closed `error` JSON envelope (invalid args, non-Aquarium repo, path/symlink escape, or unsupported tool).
- **Mandatory scope companions:** When retiring a version or bumping inspector schemas, pair `--mode post-change` with repository-wide case-insensitive `rg` over prose/comments outside mapped touchpoints and manually check short schema shorthands (such as `.v13`/`.v29`), as documented in [tool-profiles.md](references/tool-profiles.md#auditor-scope-boundaries).

## Stage 1–2 Two-Track Execution (`Track A` vs. `Track B`)

1. **Stage 1A (Read-only intake & baseline audit):** Collect exact official release provenance (tag, peeled commit SHA, release archives, `SHA256SUMS`/`compatibility.json`, complete paired-skill Git tree via [inspect_skill_inventory.py](../dev-setup-global/scripts/inspect_skill_inventory.py), upstream CHANGELOG/ADRs, or explicitly authorized Sorage Handoff via `$use-sorage` under [sorage-collaboration.md](../../references/sorage-collaboration.md)). Never trust moving branches or mutate host state. Run checkout-local-first `--mode baseline`, classify Tier under `docs/ops/release-policy.md`, and clean disposable `/tmp` intake scratch under [artifact-cleanup.md](../../references/artifact-cleanup.md).
2. **Track A — Tier 1 Non-Breaking Fast-Track (`2-Gate`, `1` commit, default for Tier 1):**
   - *Eligibility:* Non-breaking additive, dual-read, or minimum floor bump requiring **zero** user action/migration (`0` edits to Podway `v3` assets, `adaptive_*.py`, `.v13`/`.v29` schemas, `CANONICAL_TRUSTED_SKILLS`, or `aquarium-status`; single-Task `EPIC-000`).
   - *Flow:* Skips `aquarium-design-v3` (`$aquarium:new-feature`) and `docs/todo/TODO-<SLUG>.md`. Enters [task-handler](../task-handler/SKILL.md) directly via composite SOT (`docs/roadmap/README.md`, `tool-catalog.md#<tool>`, `docs/specs/tool-integrations.md`, profile touchpoints) with a pre-allocated monotonic `EPIC-000` `TASK-NNN` (zero tracked writes before `Gate 1`):
     - **`Gate 1` (`Tier-1 Adoption Execution Envelope`, `source == "user"`):** Approves `record-plan`, composite SOT, local compat probe (disposable `/tmp` check), review route, and `/tmp` cleanup. Immediately writes `TASK-NNN` `In Progress` in `docs/roadmap/README.md` (no standalone registration commit), then runs `TO` edits, `$use-gaori` `base`, read-only `SO` checkout-local `--mode post-change` + `rg` + `ruby tests/validate.rb` + `$use-gaori` `test-release` + compat probe, `$aquarium:task-document` (`TASK-NNN: In Progress -> In Review`), completion review, and `TE` assessment continuously. Escalate fail-closed to **Track B** before closeout on any Tier 2/3, `CANONICAL_TRUSTED_SKILLS`, Podway/`adaptive_*`/`aquarium-status` drift, or unresolved blocker.
     - **`Gate 2` (`Combined Closeout Acceptance & Commit`, `source == "user"`):** Presents final diff (`EPIC-000` `In Progress`, proposed `TASK-NNN: In Review -> Completed`), bundled [task-close](../task-close/SKILL.md) terminal-status confirmation + 3-question `approve-closeout`, and exact commit message (`Aquarium-Workflow: aquarium:task-handler`, `Aquarium-Epic: EPIC-000`, `Aquarium-Task: TASK-NNN`, carrying `$aquarium:tool-adoption` in body). Applies `Completed` + `inspect_docs.py` + `ruby tests/validate.rb` and commits via [task-commit](../task-commit/SKILL.md) **only after** affirmative reply (honoring `"Approve and close without commit"` / `"수락하되 커밋 보류"` splits).
3. **Track B — Tier 2/3 Breaking or Multi-Task Epic (`3-Gate`, mandatory for Tier 2/3, `EPIC-NNN`, `squad`, `register-only`, `--with-dossier`, or `Track A -> Track B` escalation):**
   - **`Gate 1` (`Combined Registration Diff & Commit`, `source == "user"`):** Enters [new-feature](../new-feature/SKILL.md) (`aquarium-design-v3`, omitting `target.design.caller`; preserving independent quality assessment and explicit pre-write exact-diff approval even under `--podway-opt-out`) and presents the exact `docs/roadmap/README.md` + `docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` diff and registration commit (`Aquarium-Workflow: aquarium:new-feature`) in one prompt (honoring `"문서만 적용하고 커밋 보류"`). Finalizes Design `completed` (`handed_off`) when Podway is active (or accepts content + verified commit under `--podway-opt-out`). Stops here in `register-only` mode.
   - **`Gate 2` (`Stage 2 Delivery Execution Envelope`, `source == "user"`):** Zero Stage 1 approval carries over; discloses Podway prior-session auto-archive. Pins committed roadmap + Dossier as `work.requirement_sources` for [epic-handler](../epic-handler/SKILL.md) (default `EPIC-NNN`) / [epic-squad](../epic-squad/SKILL.md) (opt-in) with delegated member-Task commits, **or** [task-handler](../task-handler/SKILL.md) (`record-plan` envelope) for single-Task `EPIC-000` (where `$aquarium:task-document` promotes durable outcomes, replaces the Task-level link, removes the `docs/todo/README.md` entry, deletes `docs/todo/TODO-<SLUG>.md`, and sets `TASK-NNN: In Progress -> In Review` **inside the pre-review candidate**, keeping `EPIC-000` `In Progress`).
   - **`Gate 3` (`Combined Final Acceptance & Closeout Commit`, `source == "user"`):** For `EPIC-NNN`, presents verification/VM carryover and exact closeout diff (`EPIC-NNN` `Completed`, `Detailed SOT -> Canonical Outcomes`, `docs/todo/README.md` entry removed, `TODO-<SLUG>.md` deleted) + closeout commit in one prompt. For single-Task `EPIC-000`, bundles `task-close` `In Review -> Completed` confirmation + 3-question approval + Task commit (`Aquarium-Workflow: aquarium:task-handler`) in one prompt (honoring `"수락하되 커밋 보류"`).

Full `CO/EE/TE/TO/SO`, disposable `/tmp` cleanup, and resume contracts live in [adoption-lifecycle.md](references/adoption-lifecycle.md).

## Non-Breaking Policy, Four-Host Parity, and Approval Boundaries

- **Non-breaking vs breaking boundary:** Keep shipped Podway `v3` YAML/JSON assets (`plugins/aquarium/assets/`), `adaptive_*.py` runtime ownership checks, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS`, and `aquarium-status` frozen unless the adoption is explicitly classified **breaking** under `docs/ops/release-policy.md` and backed by an installed UTM macOS VM verification plan (using the exact VM suite in [tool-profiles.md](references/tool-profiles.md) or a Dossier-planned installed VM gate for `—`-suite tools).
- **Four-host parity & manual boundary:** Verify AGY, Claude Code, Codex, and ZCode parity (`ruby tests/validate.rb`, `$use-gaori` `test-release` / `make test-release`, `AGENTS.md <= 12,288 B`, every `SKILL.md` body `< 24,000 B`, description `<= 1,024` chars and `<= 250` chars recommended for ZCode listing). Automated tests validate structure and helpers only; report Master's manual four-host skill behavior checks as `unverified` until Master supplies results.
- **Approval boundaries:** The named Track A (`Gate 1`, `Gate 2`) and Track B (`Gate 1`, `Gate 2`, `Gate 3`) gates bundle their listed actions in one prompt while honoring explicit user splits (such as `"Approve and close without commit"` / `"수락하되 커밋 보류"` or `"문서만 적용하고 커밋 보류"`). No approval carries across gates; diagnosis/read-only audit, network lookup, UTM VM runs, Sorage Handoff updates, and publication stay separately authorized. Never mutate host state, installed plugins, or sibling repos during development.
