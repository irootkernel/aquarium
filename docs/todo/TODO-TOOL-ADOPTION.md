# Aquarium Ecosystem Tool-Adoption Skill Dossier

## Authority, status, and non-authority statement

The sole consumer is [`EPIC-056`](../roadmap/README.md#epic-056-add-aquariumtool-adoption-skill-for-aquarium-ecosystem-tool-releases). [The canonical roadmap](../roadmap/README.md) alone owns Epic and Task identity, ordering, dependencies, and lifecycle status. This temporary execution SOT owns detailed motivation, architecture decisions, workflow and role contracts, auditor schema specifications, ordered task checklists, exclusions, and verification gates under [Epic Execution SOT](../../plugins/aquarium/references/epic-execution-sot.md).

**Status:** `In Review` (`Target Release: v0.1.24`, **non-breaking**, prerequisite for `EPIC-053` `v0.1.24`; local implementation and automated verification complete; Master's separate manual four-host verification remains `unverified`, pending overall `EPIC-056` acceptance and closeout).

**Non-authority statement:** This dossier is planning documentation only. It grants **zero** authority for implementation edits, Git commits, pushes, release tags, GitHub Releases, host plugin installations, host configuration edits, UTM VM runs, or modifications to other repositories. Every operational boundary requires separate explicit authorization.

## Goal, motivation, and design decisions

More than one-third of Aquarium's delivery history (`18+` completed Epics and standalone `EPIC-000` tasks across Podway, Mulgae, Gaori, Sorage, Sanho, Dolgorae, Haepari, Haeryong, and `herdr-zcode`) consists of adopting newly released versions of Aquarium ecosystem tools into `irootkernel/aquarium`. Because each tool's own product functionality is already verified upstream before publication, the recurring engineering bottleneck in Aquarium is faithfully and completely applying the tool's latest contract delta across ~20 Aquarium surfaces (four hosts `agy`/`claude`/`codex`/`zcode`, setup inspectors `.v13`/`.v29`, `CANONICAL_TRUSTED_SKILLS`, contracts, public/legal docs, compatibility harnesses, and UTM VM recipes) without missing a touchpoint or violating repository budgets.

This Epic adds one dedicated **Class 1 four-host public plugin skill**, **`$aquarium:tool-adoption`** (`plugins/aquarium/skills/tool-adoption/`), together with a bundled stdlib-only read-only Python audit helper (`audit_tool_adoption.py`). Key settled design decisions:

1. **Public four-host plugin skill (`plugins/aquarium/skills/tool-adoption/`, `32 -> 33` bundled skills):** Shipped under `$aquarium:tool-adoption` across AGY, Claude Code, Codex, and ZCode (`disable-model-invocation: true`, `description <= 250` chars to avoid ZCode listing truncation, Class 1 `13 -> 14`, Class 1/2 `26 -> 27`). Because ZCode `0.18.0` does not enforce `disable-model-invocation: true` at runtime, Stage 0 enforces a strict **fail-closed Aquarium-source-repository admission guard** so accidental invocation in any non-Aquarium project exits cleanly with zero writes.
2. **Closed 9 `irootkernel/*` ecosystem tool catalog:** Scoped exclusively to Aquarium's 9 ecosystem tools (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`). External upstream tools (`ouroboros`, `herdr`, `stack-diagram`, `humanizer`, `im-not-ai`, `lora`, `deslop`, `mise`) remain out of scope for this skill.
3. **Option 2 non-breaking Podway `v3` composition (no duplicated Procedure family or `adaptive_*.py` runtime ownership changes):** Rather than duplicating `design` + `goal` + `validation` into a custom Procedure family under `adaptive_*.py` (which would increase future Podway upgrade maintenance), `$aquarium:tool-adoption` composes Aquarium's existing verified Podway `v3` Procedures and `CO/EE/TE/TO/SO` role machinery:
   - **Stage 1** runs `aquarium-design-v3` via a narrow `tool-adoption` contract exception in `ouroboros-integration.md`, `new-feature/SKILL.md`, and `epic-execution-sot.md` (omitting `target.design.caller` so `adaptive_squad.py:design_return` is untouched; explicit Podway opt-out preserves independence and exact-diff boundaries) to register **one** Roadmap Epic (or single `EPIC-000` Task) and **always create its Work Dossier** (`docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` entry), embedding deterministic tool-adoption obligations into the Dossier's pinned Acceptance Criteria, followed by a registration commit via `$aquarium:task-commit` (`Aquarium-Workflow: aquarium:new-feature`) and verified Design session finalization (`completed`).
   - **Stage 2** starts in the same conversation immediately after Design finalization and a **separate Delivery plan & execution-envelope approval** (including Podway prior-session auto-archive disclosure — "immediately" means no forced conversation switch, never skipping Podway finalization or carrying over registration-commit approval). It pins the committed Roadmap and Dossier as `work.requirement_sources` and defaults to role-aware **`$aquarium:epic-handler`** (`epic-handler-goal-v3` + `epic-handler-validation-v3`: `CO`, continuous `EE`, independent `TE`, single-Writer `TO`, factual `SO`), because upstream tools are already functionally verified and sequential Handler delivery is focused and lean. **`$aquarium:epic-squad`** remains an explicit opt-in for large cross-cutting adoptions, and single-Task `EPIC-000` adoptions route to **`$aquarium:task-handler`** (`aquarium-task-v3`). Each executing workflow preserves its native `Aquarium-Workflow:` owner (`aquarium:epic-handler`, `aquarium:epic-squad`, or `aquarium:task-handler`) to stay 100% compatible with `adaptive_execution.py` commit-grant and trailer validation, recording `$aquarium:tool-adoption` as invocation context in the commit body.
4. **Mandatory Dossier lifecycle (create -> register commit -> delivery -> delete at closeout):** Every `$aquarium:tool-adoption` run creates a temporary execution Dossier in Stage 1 (covered by the narrow `tool-adoption` exception in `new-feature/SKILL.md` and `epic-execution-sot.md`), commits registration via `$aquarium:task-commit`, finalizes the Design session, enters Stage 2 under separate Delivery approval, and deletes the temporary Dossier once durable outcomes are promoted:
   - **Multi-Task Epic (`EPIC-NNN`):** After Master's overall Epic acceptance, replace `Detailed SOT` with `Canonical Outcomes`, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-<SLUG>.md` in the approved Epic closeout commit.
   - **Single-Task `EPIC-000` (`TASK-NNN`):** Following `epic-execution-sot.md` standing-group rules, promote durable content, replace the Task link with canonical outcomes, remove the `docs/todo/README.md` entry, and delete `docs/todo/TODO-<SLUG>.md` **inside the Task documentation candidate before completion review**, preserving `EPIC-000` as `In Progress`.
5. **Non-breaking release boundary (`EPIC-053` `v0.1.24` prerequisite):** Depends on `EPIC-052` and `EPIC-054` (`.v13`/`.v29` and 19-skill baseline) and gates `EPIC-053` (`v0.1.24`). Keeps all 21 shipped Podway `v3` YAML files, 8 JSON files, `known-sources-v3.json`, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS` (`19`), and `aquarium-status` completely unchanged.

## Target architecture and contracts

### 1. Closed 9-tool profile matrix (`references/tool-profiles.md`)

| Tool | Official Repository | Production Baseline | Optional MCP | Compat Target | Dedicated VM Suite |
| --- | --- | --- | --- | --- | --- |
| `podway` | `irootkernel/podway` | Required | No | `make test-podway-compat` (`PODWAY_BIN`) | `podway-upgrade` (+ `release-acceptance`) |
| `mulgae` | `irootkernel/mulgae` | Required | Yes (global/local) | — | `mulgae-adoption` |
| `gaori` | `irootkernel/gaori` | Required | Yes (global/local) | `make test-gaori-compat` (`GAORI_BIN`) | — (breaking adoption Dossier must plan installed VM verification) |
| `sorage` | `irootkernel/sorage` | Optional | Yes (global/local, 59 tools) | — | `sorage-adoption` (+ `squad-channel`) |
| `sanho` | `irootkernel/sanho` | Optional | No | `make test-sanho-compat` (`SANHO_BIN`) | — (breaking adoption Dossier must plan installed VM verification) |
| `dolgorae` | `irootkernel/dolgorae` | Optional | No | — | — (breaking adoption Dossier must plan installed VM verification) |
| `haepari` | `irootkernel/haepari` | Optional | No | — | Haepari host/VM probes |
| `haeryong` | `irootkernel/haeryong` | Optional | No | — | `haeryong-adoption` |
| `herdr-zcode` | `irootkernel/herdr-zcode` | Optional | No | — | `mulgae-adoption` / `herdr-runtimes` |

### 2. Execution modes and end-to-end workflow (`SKILL.md` & `references/adoption-lifecycle.md`)

- **Five explicit modes:**
  - `execute` (default): Full Stage 0 -> Stage 1 (intake, baseline audit, Roadmap+Dossier registration, registration commit, Design session finalization) -> Stage 2 (separate Delivery approval, Handler/Squad/Task execution, audit, review, closeout & Dossier deletion).
  - `plan-only`: Strictly **zero-write** — runs Stage 0 + Stage 1A (intake + baseline audit) and returns the proposed Tier/Breaking classification, Roadmap/Dossier outline, and verification plan without creating files, mutating Podway, or committing.
  - `register-only`: Executes Stage 0 + Stage 1 through Roadmap+Dossier registration, approved registration commit, and Design session finalization, then stops before Stage 2 Delivery.
  - `audit-only`: Strictly **zero-write** — runs `audit_tool_adoption.py` (`baseline` or `post-change`) and reports structured findings without mutating files or Podway.
  - `resume`: Continues an already-registered adoption Epic/Task and Dossier from its observed Roadmap and Podway session state without duplicating registration.
- **Stage 0 — Repository admission & request framing (read-only):**
  - Verify canonical Git root contains all four host manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), `docs/roadmap/README.md`, and `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`. Fail closed with zero writes on any other repository.
  - Validate `<tool>` against the closed 9-tool catalog and resolve target version/range, mode, delivery engine (`handler` default for multi-Task Epics, `squad` on explicit request, `task` for single `EPIC-000` Task), explicit Podway opt-out, and optional upstream context (local sibling checkout, release URL/tag, Sorage Handoff ID). Respect strict Plan Mode (zero writes).
- **Stage 1A — Read-only upstream release intake & baseline audit (`CO` + optional read-only `SO`):**
  - Collect exact official release provenance (tag, peeled commit SHA, archives, `SHA256SUMS`/`compatibility.json`, complete paired-skill Git tree via `dev-setup-global/scripts/inspect_skill_inventory.py`, upstream CHANGELOG/ADR, or explicitly authorized Sorage Handoff via `$use-sorage`) without trusting moving branches or mutating host state.
  - Run `python3 -I -B <auditor-script> --repository <repo-root> --tool <tool> --mode baseline` (preferring checkout-local `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` when present and verified, falling back to installed `<skill-directory>/scripts/audit_tool_adoption.py`, and recording the exact script origin used).
- **Stage 1B — Tier/Breaking classification, mandatory Roadmap + Dossier registration, registration commit & Design finalization (Podway `aquarium-design-v3`):**
  - Classify Tier 1 (additive/non-breaking floor bump or dual-read), Tier 2 (breaking contract, schema, or paired-skill cutover under `docs/ops/release-policy.md`), or Tier 3 (deep runtime/Procedure/`aquarium-status`/cross-Epic cutover).
  - Run `aquarium-design-v3` + `aquarium-design-default-v3` via direct-read handoff to `../new-feature/SKILL.md` under the narrow `tool-adoption` exception (omitting `target.design.caller`; explicit opt-out preserves independent assessment and exact-diff approval) to register one Epic (or one `EPIC-000` Task) in `docs/roadmap/README.md`, create `docs/todo/TODO-<SLUG>.md` with pinned tool-adoption acceptance criteria, and register it in `docs/todo/README.md`.
  - Validate with `inspect_docs.py` and `ruby tests/validate.rb`, obtain explicit commit approval, commit registration via `../task-commit/SKILL.md` (`Aquarium-Workflow: aquarium:new-feature`, noting `$aquarium:tool-adoption` context), and verify the Stage 1 Podway Design session reaches `completed` with a supported terminal disposition (`ouroboros-integration.md`, `podway-integration.md`). Stop here in `register-only` mode.
- **Stage 2 — Same-conversation role-based delivery, audit, review & dossier-deleting closeout (Podway `v3` + `CO/EE/TE/TO/SO`):**
  - Transition sequence (no forced conversation switch unless the user explicitly asks for a new-conversation handoff):
    1. Confirm the registration commit is clean on `HEAD` and Stage 1 Design session is finalized (`completed`).
    2. Present the Stage 2 Delivery plan and execution envelope for **separate explicit approval**, including prior-session auto-archive disclosure (`podway-integration.md`) and confirming no Stage 1 approval carries over.
    3. Pin the committed Roadmap + Dossier as `work.requirement_sources` and start the new Delivery session via direct-read handoff to `../epic-handler/SKILL.md` (default for multi-Task Epics), `../epic-squad/SKILL.md` (explicit opt-in), or `../task-handler/SKILL.md` (single `EPIC-000` Task) per [skill-invocation-gating.md](../../plugins/aquarium/references/skill-invocation-gating.md).
  - Role duties enforced through the pinned Dossier acceptance criteria:
    - **`SO` (Support Operator):** Runs **checkout-local** `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py --mode post-change --previous-*` (recording the exact script path/version and preserving any `unknown` AST symbols), gathers read-only upstream release/checksum facts, and executes disposable `/tmp` `make test-*-compat` or 4-host probe commands.
    - **`TO` (Task Operator — single active Writer):** Applies the upstream delta across inspectors/constants, tool-catalog/integration references, skills (`< 24,000 B`), four-host tests, VM recipes, canonical/public/legal docs (`AGENTS.md <= 12,288 B`, `PRIVACY.md`, `TERMS.md`, `README(.ko).md`, `TESTING.md`, `CHANGELOG.md` Unreleased, `$humanizer`/`$humanize-korean`), keeping `make test` green on every Task commit.
    - **`TE` / `EE` (Independent Evaluators):** Independently verify `audit_tool_adoption.py` evidence (zero schema drift, budgets, zero ignored-runtime leakage, dispositioned stale tokens and advisory counts), four-host test parity, breaking/VM policy compliance, and honest `unverified` reporting for Master's manual checks.
    - **`CO` (Coordinator):** Owns approval gates, Writer transfers, completion review dispatch (`mulgae-review`/`subagent-review`/`herdr-review`/waiver), separately authorized UTM VM submission using the **exact VM suite declared in `references/tool-profiles.md`** (requiring a concrete installed VM verification plan in the Dossier for breaking adoptions of `—`-suite tools under `docs/ops/release-policy.md`), Master overall acceptance, `Canonical Outcomes` promotion, **removal of `docs/todo/README.md` entry and deletion of `docs/todo/TODO-<SLUG>.md`** (at Epic closeout for `EPIC-NNN`; for `EPIC-000`, `CO` authorizes the deletion and the active Writer `TO` applies it inside the pre-review Task documentation candidate), separately authorized Sorage Handoff completion, and `$aquarium:task-commit`.
  - Commit attribution follows [commit-attribution.md](../../plugins/aquarium/references/commit-attribution.md) and `adaptive_execution.py`: Stage 1 registration commits record `Aquarium-Workflow: aquarium:new-feature`, Stage 2 delivery/closeout commits record the actual executing handler (`aquarium:epic-handler`, `aquarium:epic-squad`, or `aquarium:task-handler`), and `$aquarium:tool-adoption` is carried in the commit body (`Aquarium-Workflow: aquarium:tool-adoption` applies only to standalone non-delegated `tool-adoption` commits).

### 3. Bundled stdlib-only auditor (`scripts/audit_tool_adoption.py`)

- CLI: `python3 -I -B <auditor-script> --repository <path> --tool <9-tools> [--mode baseline|post-change] [--base-ref <git-ref>] [--previous-version <semver>] [--previous-global-schema <vN>] [--previous-local-schema <vN>]`
- Output schema: `aquarium-tool-adoption-audit/v1` (exit `0` on structured report with `status: "ok" | "findings"` and `auditor_origin`; exit `2` with structured JSON `error` envelope on invalid args, non-Aquarium repo, unsafe/escaping path, or unsupported tool).
- Zero target imports or code execution, zero writes, zero network calls, zero `.pyc` bytecode generation. AST extraction explicitly handles plain literals (`ast.literal_eval`), `frozenset({...})` calls (`OPTIONAL_CANONICAL_SKILLS`, `status_contract.py` `COMPONENTS`), and `inspect_versions.py` `REPOSITORIES` dict unpacking/comprehension patterns, reporting any unrecognized or relocated symbol honestly as `"unknown"`.
- Objective checks (no prose-pinning):
  1. `four_host_manifest_parity` (all 4 manifests exist, `name == "aquarium"`, identical `version`).
  2. `agents_md_byte_budget` (`AGENTS.md` exact UTF-8 bytes vs `12,288` B ceiling).
  3. `skill_budgets` (every `SKILL.md` body `< 24,000` decimal bytes, description `<= 1,024` chars, advisory `> 250`-char ZCode listing truncation flag, and combined plugin description chars reported explicitly as a **partial advisory metric** toward ZCode's `20,000`-char `skills.metadataBudget`, since personal `~/.agents/skills/` and `~/.zcode/skills/` also count).
  4. `schema_version_consistency` (compares full schema ID strings `aquarium-dev-setup-inspection.vN` and `aquarium-dev-setup-global-inspection.vN` from AST against `dev-setup/SKILL.md`, `dev-setup-global/SKILL.md`, `host-companions.md`, and checks **set membership** in `tests/vm/recipes/mulgae_adoption.py` where `.v9`–`.v13` are intentionally admitted).
  5. `trusted_skills_count_references` (reports AST `len(CANONICAL_TRUSTED_SKILLS)` plus advisory location hints in `dev-setup-global/SKILL.md`, `host-companions.md`, and `hosts/claude/adapter.md` without failing on unrelated numbers or prose phrasing).
  6. `ignored_runtime_leakage` (runs `git ls-files -ci --exclude-standard` plus staged-ignored inspection so intentionally tracked `.mulgae/config.yaml` and `.gaori/tester.yaml` never false-positive).
  7. `touchpoint_coverage` (in `post-change` mode: `changed` / `unchanged` / `absent` across tool-specific `inspectors`, `contracts_and_skills`, `canonical_and_public_docs`, `tests_and_compat`, `vm_suites`).
  8. `stale_reference_scan` (optional `--previous-version`, `--previous-global-schema`, `--previous-local-schema`: scans curated active touchpoints excluding historical `CHANGELOG.md` / ADR / completed roadmap text and returns `{path, line, token}`).

## Task breakdown (`TASK-268`–`TASK-271`)

### TASK-268: Scaffold `$aquarium:tool-adoption` (`32` -> `33`), implement stdlib-only `audit_tool_adoption.py`, and add unit suite

- [x] Create valid initial `plugins/aquarium/skills/tool-adoption/SKILL.md` (`disable-model-invocation: true`, `description <= 250` chars, body `< 24,000` B, plugin-contained links) and `plugins/aquarium/skills/tool-adoption/agents/openai.yaml` (`allow_implicit_invocation: false`), update `plugins/aquarium/references/skill-invocation-gating.md` (`32 -> 33`, Class 1 `13 -> 14`, Class 1/2 `26 -> 27`), and update `tests/e2e/test_agy_plugin_package_cli.py` (`32 -> 33` at lines 190, 193, 293, 373) so `TASK-268` passes `validate.rb`, `make test-prepare`, and `make test-e2e` green.
- [x] Implement `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` (`aquarium-tool-adoption-audit/v1`) with fail-closed Aquarium-source-repo & 9-tool admission, AST extraction (plain literals, `frozenset(...)`, `REPOSITORIES` dict unpacking, `"unknown"` fallback), monotonic Roadmap ID scan (`max_epic_number`, `next_epic_id`, `max_task_number`, `next_task_id`, active `TODO-RELEASE*.md` list), and all 8 objective checks above (including `git ls-files -ci --exclude-standard`, partial ZCode budget reporting, full schema-ID / set-membership checks, and advisory skill-count locations).
- [x] Add `tests/unit/test_tool_adoption_audit_unit.py` verifying exit `2` rejections (non-Aquarium repo, missing manifest, symlink escape, unsupported tools), live repo `baseline` structure/exit checks across all 9 tools (no prose pinning), and disposable fixture `post-change` tests for oversized `AGENTS.md`/`SKILL.md`, schema drift, `mulgae_adoption.py` set membership, staged ignored-file leakage vs tracked `.mulgae/config.yaml`, stale-token scanning (excluding historical `CHANGELOG.md`), `git diff` touchpoint coverage, `"unknown"` symbol handling, and zero-write/zero-bytecode behavior.
- [x] Register `audit_tool_adoption.py` and `test_tool_adoption_audit_unit.py` in `Makefile` `PYTHON_FILES`.
- [x] Pass `.venv/bin/pytest tests/unit/test_tool_adoption_audit_unit.py tests/unit/test_setup_package_contracts.py tests/e2e/test_agy_plugin_package_cli.py`, `make test-prepare`, and `ruby tests/validate.rb`.

### TASK-269: Author complete `$aquarium:tool-adoption` skill, references, and narrow Stage 1/2 contract exceptions

- [x] Finalize `plugins/aquarium/skills/tool-adoption/SKILL.md` (`< 12,000` decimal bytes target, strictly `< 24,000` B, `description <= 250` chars, plugin-contained links only).
- [x] Create `plugins/aquarium/skills/tool-adoption/references/tool-profiles.md` covering all 9 `irootkernel/*` ecosystem tools with exact VM suite names and breaking-adoption VM planning requirements for `—`-suite tools (`gaori`, `sanho`, `dolgorae`).
- [x] Create `plugins/aquarium/skills/tool-adoption/references/adoption-lifecycle.md` covering all 5 modes (`execute`, `plan-only`, `register-only`, `audit-only`, `resume`), Stage 0–2 workflow, Tier 1–3 & breaking classification, mandatory Dossier template with pinned acceptance criteria, Stage 1 Design session `completed` finalization + separate Stage 2 Delivery envelope approval (with prior-session auto-archive disclosure), `CO/EE/TE/TO/SO` role mapping (`epic-handler` default, `epic-squad` opt-in, `task-handler` single-task), handler-native `Aquarium-Workflow:` attribution, checkout-local `post-change` auditor preference, touchpoint matrix, and separate `EPIC-NNN` vs `EPIC-000` Dossier closeout order.
- [x] Add narrow `tool-adoption` exceptions (Stage 1 `new-feature` entry omitting `target.design.caller`, single-Task `EPIC-000` registration, mandatory Dossier creation, and same-conversation Stage 2 start after Design finalization & separate Delivery approval) to `plugins/aquarium/references/ouroboros-integration.md`, `plugins/aquarium/skills/new-feature/SKILL.md`, and `plugins/aquarium/references/epic-execution-sot.md`.
- [x] Update `plugins/aquarium/rules/aquarium-agy-runtime.md` (add `tool-adoption` to trigger description) and `plugins/aquarium/README.md`.
- [x] Pass `ruby tests/validate.rb`, `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb` (for installed host CLIs), and `make test-e2e`.

### TASK-270: Synchronize canonical, maintainer, privacy, and public documentation and update `CHANGELOG.md` Unreleased

- [x] Update `docs/specs/capabilities.md` (`26 -> 27` Class 1/2 count + `$aquarium:tool-adoption` row + Stage 1/2 exception), `docs/specs/workflow-contracts.md` (`32 -> 33`, `13 -> 14`, `26 -> 27`, Stage 1/2 contract summary), `docs/specs/local-interfaces.md` (`aquarium-tool-adoption-audit/v1` CLI/JSON schema), `docs/architecture/workflow-runtime.md` (`32 -> 33`, `26 -> 27`), and `docs/implementation-tips/changing-skills.md` (`26 -> 27`).
- [x] Update `PRIVACY.md` to disclose `$aquarium:tool-adoption`'s read-only GitHub release, tag, and skill-tree metadata lookup; audit `TERMS.md` and `TESTING.md` and update if any boundary requires alignment.
- [x] Update root `AGENTS.md` to reference `$aquarium:tool-adoption` in `Aquarium Development Guide` while keeping total size strictly `<= 12,288` bytes.
- [x] Update `README.md` and `README.ko.md` with aligned English/Korean entries for `$aquarium:tool-adoption`, applying `$humanizer` and `$humanize-korean` once to updated prose (removing `_workspace/` afterward).
- [x] Update `CHANGELOG.md` under `## v0.1.24 - Unreleased`: add a concise additive `EPIC-056` entry under `### Added` and reconcile line 35 `"32 Aquarium skill bodies"` -> `"33"`, preserving all released sections byte-for-byte (leaving full reconciliation to `EPIC-053` `TASK-255`).
- [x] Pass `inspect_docs.py`, `ruby tests/validate.rb`, and `git --no-pager diff --check`.

### TASK-271: Verify end-to-end local gates, promote `Canonical Outcomes`, and close `EPIC-056`

- [x] Run full local `make test`, `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`, `inspect_docs.py`, `audit_tool_adoption.py --mode baseline` across all 9 ecosystem tools, `wc -c AGENTS.md plugins/aquarium/skills/tool-adoption/SKILL.md`, and `git --no-pager diff --check`.
- [x] Document Master's separate manual four-host verification boundaries (four-host discovery/gating/ZCode budget, fail-closed non-Aquarium repo refusal, and live adoption dry-run) explicitly as `unverified` without overclaiming (see **Manual Verification Boundary (`unverified`)** below).
- [ ] Master's separate manual four-host verification across AGY, Claude Code, Codex, and ZCode (`unverified` — see **Manual Verification Boundary (`unverified`)** below).
- [ ] After Master's overall `EPIC-056` acceptance: replace `EPIC-056`'s `Detailed SOT` in `docs/roadmap/README.md` with `Canonical Outcomes`, mark `EPIC-056` and `TASK-268`–`TASK-271` `Completed`, remove this dossier's entry from `docs/todo/README.md`, and delete `docs/todo/TODO-TOOL-ADOPTION.md` cleanly.

## Verification evidence (`HEAD = f2ae237d5a32f7af3662e0fea28c6a67300076ab`)

### Local automated verification

- **Delivered commits:**
  - `TASK-268`: `26f381f2bf39bd3f356ba9121e7691a0cfbc21d7`
  - `TASK-269`: `912c2a7e9627d31792cee5b9565cc3ef927e0e6b`
  - `TASK-270`: `f2ae237d5a32f7af3662e0fea28c6a67300076ab`
- **Full `make test` (`55m23s`, exit `0`):**
  - `test-prepare`: PASS
  - `test-unit`: `6847 passed` (`2775.76s`)
  - `test-int`: pytest `676 passed` (`74.56s`) + unittest `321` tests OK (`421.662s`)
  - `test-e2e`: `28 passed` (`48.00s`)
- **`AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`:** PASS (`33` skill packages, `4` host manifests).
- **`inspect_docs.py`:** `aquarium-docs-inspection/v2`, `structural_status: conforming`, `findings: []`.
- **9-tool `audit_tool_adoption.py --mode baseline` (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`):** all 9 `status=ok`, `findings=0`, `absent=0`, `origin=checkout_local`.
- **Byte budgets (`wc -c`) & whitespace check:**
  - `AGENTS.md`: `12,259` B (`<= 12,288` B)
  - `plugins/aquarium/skills/tool-adoption/SKILL.md`: `11,471` B total (`11,183` B body `< 24,000` B, description `213` chars `<= 250`)
  - `plugins/aquarium/skills/new-feature/SKILL.md`: `8,729` B total (`8,430` B body)
  - `git --no-pager diff --check`: clean

### Manual Verification Boundary (`unverified`)

Automated local checks validate package structure, schemas, budgets, and helper behavior only; they do **not** verify live host runtime behavior or user interaction. The following items remain explicitly `unverified` pending Master's separate four-host manual checks and pre-publication release execution:

1. Live four-host skill discovery, explicit invocation gating (`disable-model-invocation: true`), and ZCode `20,000`-char `skills.metadataBudget` runtime behavior across AGY, Claude Code, Codex, and ZCode (`unverified`).
2. Live fail-closed Stage 0 non-Aquarium source-repository refusal (`unverified`).
3. Interactive end-to-end `$aquarium:tool-adoption` (`plan-only` / `execute`) user UX (`unverified`).
4. Pre-publication UTM VM `SUITE=release-acceptance` + `SUITE=four-host-qualification` covering `33` skills (explicitly owned by separately authorized `EPIC-053` `TASK-256`, `unverified`).

## Exclusions, non-breaking boundaries, and safety rules

- Purely additive and **non-breaking**: do not modify shipped Podway `v3` YAML/JSON assets (`assets/podway/procedures/`, `assets/adaptive/reusable/`, `known-sources-v3.json`), do not modify `adaptive_*.py` runtime ownership checks, do not bump `.v13`/`.v29` inspector schemas, do not change `CANONICAL_TRUSTED_SKILLS` (`19`), and do not modify `aquarium-status`.
- Do not modify host configs, `~/.agents/skills/`, installed plugins, or sibling repositories during development.
- No dedicated UTM VM suite is added by `EPIC-056` itself (non-breaking additive skill); `EPIC-053` `TASK-256` runs pre-publication `SUITE=release-acceptance` and `SUITE=four-host-qualification` covering the 33-skill package before `v0.1.24` publication.
- Do not push, tag, or publish a release.

## Dossier closeout contract

At `TASK-271` closeout, once `EPIC-056` passes Master's acceptance, promote all remaining durable facts to canonical owners, replace `EPIC-056`'s `Detailed SOT` in [`docs/roadmap/README.md`](../roadmap/README.md) with `Canonical Outcomes`, remove this dossier's entry from [`docs/todo/README.md`](README.md), and delete `docs/todo/TODO-TOOL-ADOPTION.md` cleanly within the approved closeout envelope.
