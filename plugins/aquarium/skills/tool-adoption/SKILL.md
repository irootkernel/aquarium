---
name: tool-adoption
description: "Adopt a released Aquarium ecosystem tool version into Aquarium via fail-closed repo admission, read-only AST/budget/diff audits, and Podway v3 delivery. Use only when explicitly invoked as $aquarium:tool-adoption."
disable-model-invocation: true
---

# Aquarium Ecosystem Tool Adoption

Read [commit-attribution.md](../../references/commit-attribution.md), [skill-invocation-gating.md](../../references/skill-invocation-gating.md), [artifact-cleanup.md](../../references/artifact-cleanup.md), [tool-profiles.md](references/tool-profiles.md), and [adoption-lifecycle.md](references/adoption-lifecycle.md) before acting.

Use `$aquarium:tool-adoption` only when explicitly invoked inside the `irootkernel/aquarium` source repository to adopt newly released versions of Aquarium's closed 9-tool ecosystem catalog: `podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, and `herdr-zcode`. External upstream tools (`ouroboros`, `herdr`, `stack-diagram`, `humanizer`, `im-not-ai`, `lora`, `deslop`, `mise`) are out of scope.

## Default Posture and Fail-Closed Admission (Stage 0)

Start **read-only**. Before any file write, Podway session mutation, network lookup beyond explicitly requested intake, or Git commit:

1. **Verify canonical Aquarium source root:** Confirm the target path is the canonical Git root (not a symlink) containing all four host manifests (`plugins/aquarium/.antigravity-plugin/plugin.json`, `plugins/aquarium/.claude-plugin/plugin.json`, `plugins/aquarium/.codex-plugin/plugin.json`, `plugins/aquarium/.zcode-plugin/plugin.json`), `docs/roadmap/README.md`, and `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`. Because ZCode `0.18.0` does not enforce `disable-model-invocation: true` at runtime, fail closed with **zero writes** on any non-Aquarium repository.
2. **Validate `<tool>` and frame the request:** Confirm `<tool>` is in the closed 9-tool catalog, and resolve the target version or range, execution mode, delivery engine (`handler` default for multi-Task Epics, `squad` on explicit opt-in, `task` for a single `EPIC-000` Task), explicit Podway opt-out if requested, and optional upstream context (local sibling checkout, official release tag/URL, or explicitly authorized Sorage Handoff ID).
3. **Honor strict Plan Mode:** When active, keep the entire run strictly zero-write and stop after read-only audit and planning output.

## Execution Modes

Select one of five explicit modes (full rules in [adoption-lifecycle.md](references/adoption-lifecycle.md)):

- `execute` (default): Stage 0 admission -> Stage 1 read-only intake, baseline audit, Roadmap + Work Dossier registration, approved registration commit, and Stage 1 settlement (`completed` + `handed_off` Design finalization when Podway is active, or accepted content + verified registration commit under `--podway-opt-out`) -> Stage 2 separate Delivery approval, role-based execution, `post-change` audit, review, and dossier-deleting closeout.
- `plan-only`: Strictly **zero-write**. Runs Stage 0 + Stage 1A (intake + baseline audit) and returns the proposed Tier/Breaking classification, Roadmap/Dossier outline, and verification plan without creating files, mutating Podway, or committing.
- `register-only`: Runs Stage 0 + Stage 1 through Roadmap + Dossier registration, approved registration commit, and Stage 1 settlement (`completed` + `handed_off` Design finalization when Podway is active, or accepted content + verified registration commit under `--podway-opt-out`), then stops before Stage 2 Delivery.
- `audit-only`: Strictly **zero-write**. Runs [audit_tool_adoption.py](scripts/audit_tool_adoption.py) in `baseline` or `post-change` mode and reports structured JSON findings without mutating files or Podway.
- `resume`: Continues an already-registered adoption Epic/Task and Work Dossier from observed `docs/roadmap/README.md` and Podway session state without duplicating registration.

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

## Stage 1: Intake, Classification, and Mandatory Registration

1. **Stage 1A (Read-only intake & baseline audit):** Collect exact official release provenance (tag, peeled commit SHA, release archives, `SHA256SUMS`/`compatibility.json`, complete paired-skill Git tree via [inspect_skill_inventory.py](../dev-setup-global/scripts/inspect_skill_inventory.py), upstream CHANGELOG/ADRs, or explicitly authorized Sorage Handoff via `$use-sorage` under [sorage-collaboration.md](../../references/sorage-collaboration.md)). Never trust moving branches or mutate host state. Run the auditor in `--mode baseline`.
2. **Stage 1B (Tier/Breaking classification & Podway `aquarium-design-v3` registration):**
   - Classify Tier 1 (additive, dual-read, or minimum version/floor bump **only** when no user action or host upgrade step is required), Tier 2 (breaking contract, schema, paired-skill cutover, or minimum version/floor bump that forces existing users to upgrade to meet it under `docs/ops/release-policy.md`), or Tier 3 (deep runtime, Procedure, `aquarium-status`, or cross-Epic cutover).
   - Enter [new-feature](../new-feature/SKILL.md) via direct-read handoff under the narrow `tool-adoption` exception in [ouroboros-integration.md](../../references/ouroboros-integration.md) and [epic-execution-sot.md](../../references/epic-execution-sot.md), omitting `target.design.caller` (preserving independent quality assessment and explicit pre-write exact-diff approval even under `--podway-opt-out`).
   - Register one Roadmap Epic (`EPIC-NNN`) or single `EPIC-000` Task in `docs/roadmap/README.md`, **always create its temporary Work Dossier** (`docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` entry) with pinned tool-adoption acceptance criteria, validate with `inspect_docs.py` and `ruby tests/validate.rb`, obtain separate commit approval, commit via [task-commit](../task-commit/SKILL.md) (`Aquarium-Workflow: aquarium:new-feature`, carrying `$aquarium:tool-adoption` in the commit body), and when Podway is active finalize the Stage 1 Podway Design session to `completed` with `handed_off` per [podway-integration.md](../../references/podway-integration.md#finalize-before-reporting-completion) (under `--podway-opt-out`, accepted Dossier/Roadmap content plus the verified registration commit settles Stage 1). Stop here in `register-only` mode.

## Stage 2: Same-Conversation Delivery, Verification, and Closeout

No forced conversation switch is required unless the user asks for a new-conversation handoff:

1. **Verify Stage 1 settlement:** When Podway is active, confirm the registration commit is clean on `HEAD` and Stage 1 Design is finalized (`completed` with `handed_off` disposition). When Podway was explicitly opted out (`--podway-opt-out`) during Stage 1, accepted Dossier/Roadmap content plus the verified Stage 1 registration commit clean on `HEAD` settles Stage 1 and permits Stage 2 transition without requiring a Podway `completed` Design session.
2. **Obtain separate Delivery approval:** Present the Stage 2 Delivery plan and execution envelope (including Podway prior-session auto-archive disclosure under [podway-integration.md](../../references/podway-integration.md)); zero Stage 1 approval carries over.
3. **Dispatch via direct-read handoff:** Pin the committed `docs/roadmap/README.md` and Work Dossier as `work.requirement_sources` and enter [epic-handler](../epic-handler/SKILL.md) (default for multi-Task Epics), [epic-squad](../epic-squad/SKILL.md) (explicit opt-in), or [task-handler](../task-handler/SKILL.md) (single `EPIC-000` Task).
4. **Enforce role duties, disposable cleanup, & native attribution:** Apply `CO/EE/TE/TO/SO` obligations in [adoption-lifecycle.md](references/adoption-lifecycle.md) (`SO` runs checkout-local `--mode post-change` audit and disposable `/tmp` compat/4-host probes; single-Writer `TO` applies changes keeping `make test` green per Task; independent `TE`/`EE` verify evidence; `CO` owns approvals, reviews, separately authorized VM runs, and closeout). Clean owned disposable `/tmp` upstream archive extractions, skill-inventory scratch, and compat/4-host probe directories under [artifact-cleanup.md](../../references/artifact-cleanup.md) at Stage 1A->1B, Task boundaries, and closeout without mutating host state. Keep each executing handler's native `Aquarium-Workflow:` trailer (`aquarium:epic-handler`, `aquarium:epic-squad`, or `aquarium:task-handler`) and record `$aquarium:tool-adoption` as invocation context in the commit body.
5. **Delete temporary Dossier at closeout:** For `EPIC-NNN`, promote `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-<SLUG>.md` in the approved Epic closeout commit after Master overall acceptance. For single-Task `EPIC-000`, apply that promotion and deletion inside the pre-review Task documentation candidate while keeping `EPIC-000` `In Progress`.

## Non-Breaking Policy, Four-Host Parity, and Approval Boundaries

- **Non-breaking vs breaking boundary:** Keep shipped Podway `v3` YAML/JSON assets (`plugins/aquarium/assets/`), `adaptive_*.py` runtime ownership checks, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS`, and `aquarium-status` frozen unless the adoption is explicitly classified **breaking** under `docs/ops/release-policy.md` and backed by an installed UTM macOS VM verification plan (using the exact VM suite in [tool-profiles.md](references/tool-profiles.md) or a Dossier-planned installed VM gate for `—`-suite tools).
- **Four-host parity & manual boundary:** Verify AGY, Claude Code, Codex, and ZCode parity (`ruby tests/validate.rb`, `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`, `AGENTS.md <= 12,288 B`, every `SKILL.md` body `< 24,000 B`, description `<= 1,024` chars and `<= 250` chars recommended for ZCode listing). Automated tests validate structure and helpers only; report Master's manual four-host skill behavior checks as `unverified` until Master supplies results.
- **Strict approval boundaries:** Keep diagnosis/read-only audit, network lookup, registration diff, registration commit, Stage 2 Delivery envelope + Podway archive disclosure, file edits, verification/UTM VM runs, Sorage Handoff updates, Task/closeout commits, and publication strictly separate. Never mutate host state, installed plugins, or sibling repos during development.
