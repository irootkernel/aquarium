# Haeryong Authoring Integration Contract

This reference owns Aquarium's shared workflow authoring contract for Haeryong (`v0.1.1` through `v0.1.x`, headless-only native Apple Silicon macOS) and its optional authoring-host companion skill `stack-diagram` (`caru-ini/stack-diagram` `>=v0.8.0`). It defines document-purpose mapping, the closed 8-skill owner allowlist, explicit authorization and strict Plan Mode zero-write boundaries, the `war-room` post-Group approval rule, the default non-AI unpublished draft path versus separately authorized publication, non-blocking `$stack-diagram` diagram fallback, `features.context_refs` pass-through boundaries, and evidence residency across Aquarium workflows.

Haeryong and `stack-diagram` are optional integrations excluded from Aquarium's production-binary baseline (`Podway`, `Mulgae`, `Gaori`) and register no host MCP server (upstream `v0.1.1`'s opt-in internal Wiki Manager `haeryong manager-mcp` is never auto-registered by setup). Aquarium orchestrates them natively through the release-matched installed upstream skills (`$use-haeryong` and `$stack-diagram`) without adding an `$aquarium:haeryong` wrapper skill, vendoring upstream sources, creating `.aquarium` or shadow state files, or imposing Aquarium-only quotas or caps. Delegate Haeryong CLI envelopes, draft lifecycle commands, reader review loops, and `stack-diagram` script execution to the installed upstream skills. For installation, release digests, double `SHA256SUMS` verification, `compatibility.json`, `version --json` envelope parsing, `data.skill_sha256` pairing, upgrades, rollback, and `stack-diagram` inventory, follow [tool-catalog.md](tool-catalog.md#haeryong) and [tool-catalog.md](tool-catalog.md#stack-diagram).

## Document-Purpose Mapping

Map explicitly authorized Aquarium authoring requests to Haeryong's five document purposes:

| Haeryong purpose | Authorized Aquarium owners | Intended content |
| --- | --- | --- |
| `plan` | Design (`new-project`, `new-feature`, `refactor`), Delivery (`task-handler`, `epic-handler`, `epic-squad` Coordinator-only) | Proposed architecture, PRD/epic shaping, refactor strategy, or delivery plans authored for user review in Haeryong. |
| `result_report` | Delivery (`task-handler`, `epic-handler`, `epic-squad` Coordinator-only), Validation (`epic-validator`) | Task, Epic, or cold-validation completion summaries, verified outcomes, residual risks, and actionable handoffs. |
| `decision_request` | Any of the 8 allowlisted workflow owners (Coordinator-only in `epic-squad`; post-Group only in `war-room`) | Focused decision proposals comparing concrete options, trade-offs, and constraints when user judgment is needed. |
| `investigation` | Diagnosis (`war-room`, strictly post-Group after diagnosis approval / explicit request) | Root-cause investigations, hypothesis evaluations, reproduction summaries, and evidence-backed diagnostic findings. |
| `explanation` | Any of the 8 allowlisted workflow owners (Coordinator-only in `epic-squad`; post-Group only in `war-room`) | Technical explanations, architecture walkthroughs, or behavior guides prepared for owner review. |

## Closed 8-Skill Owner Allowlist and Exclusions

Only the following **8 workflow-owner skills** may initiate explicitly authorized Haeryong authoring:

1. **Design:** `new-project`, `new-feature`, `refactor`
2. **Delivery:** `task-handler`, `epic-handler`, `epic-squad` (**Coordinator-only**)
3. **Diagnosis:** `war-room` (**post-Group only**)
4. **Validation:** `epic-validator`

All other roles and Aquarium skills are strictly excluded from initiating Haeryong writes:

- **Coordinator-only in `epic-squad`:** Only the top-level Squad Coordinator may invoke `$use-haeryong` authoring writes. Delegated `Task Operator` (`TO`), `Task Evaluator` (`TE`), `Epic Evaluator` (`EE`), `Support Operator` (`SO`, including read-only `herdr-zcode` SO), AGY delegated subagents (`research`, `define_subagent`, `self`) and selective `swarm` workers (`workspace: "share"` or `"inherit"`), Claude Code subagents, and linked `herdr-review` / Herdr reviewers NEVER open, submit, replace, release, import, or publish Haeryong documents.
- **Excluded delegated roles across all workflows:** Delegated executors, evaluators, task operators, support operators, and independent reviewers across `new-project`, `new-feature`, `refactor`, `war-room`, `task-handler`, `epic-handler`, `epic-squad`, and `epic-validator` are excluded from Haeryong writes.
- **Excluded Aquarium skills:** Leaf task phase skills (`task-plan`, `task-implement`, `task-refine`, `task-verify`, `task-document`, `task-review`, `task-close`), `task-commit`, `goal-evaluator`, `release-handler`, `release-qa`, standalone review skills (`mulgae-review`, `herdr-review`, `herdr-review-repeat`, `subagent-review`), `document-update`, `status`, `setup`, `dev-setup`, `dev-setup-global`, `dev-setup-bundle`, `docs-setup`, `test-setup`, and `version` NEVER initiate Haeryong authoring writes.
- **Direct user requests:** Standalone Haeryong authoring, reader review, or inspection requests outside an Aquarium workflow route directly to `$use-haeryong`.

## Explicit Authorization and Plan Mode Read-Only Boundaries

- **Explicit authorization required:** Every Haeryong authoring or mutating action requires explicit user authorization identifying the document purpose and target mode (unpublished draft versus publication). Never auto-draft, auto-submit, or auto-publish to Haeryong as an implicit side effect of planning, delivering, diagnosing, or validating work.
- **Strict Plan Mode zero-write boundary:** Perform **zero** Haeryong or `stack-diagram` authoring writes during Plan Mode. In Plan Mode, defer all mutating operations — including `authoring open`, `authoring submit`, `authoring release`, `drafts replace`, `drafts reject`, `drafts publish`, `haeryong import`, `haeryong init`, `service install/start/stop/uninstall`, `auth connect [new]`, `auth sessions`, `auth grant`, `config plan`/`apply`, `backup create/verify`, `projects register`, `sources approve`, and any AI configuration (including `manager-mcp`) — until Execution Mode with explicit approval.
- **Permitted read-only Plan Mode probes only:** Plan Mode inspection is limited to read-only CLI probes: `haeryong version --json`, `haeryong service status [--profile <name>] --json`, `haeryong status [--profile <name>] --json` (unpaired `service.Identity` responses map to `not_connected` without touching client state), `haeryong context refs --json` (local Git worktree correlation refs; takes no `--profile` or `--data-dir` flags), connected HTTP read probes `haeryong projects list [--profile <name>] --json` and `haeryong sources status --project <id> [--profile <name>] --json` (connected read-only inspection only; never mutating documents, drafts, config, or credentials, though authenticated HTTP GET probes on a connected Haeryong daemon — connected `status --json`, `projects list`, and `sources status --project <id>` — may update its own server-side local owner session `last_seen_at` timestamp), and canonical skill existence checks. Never read Haeryong credentials, tokens, or SQLite files directly.
- **Non-authority of Haeryong content:** Haeryong drafts, published library versions, reader reviews, and notes never override canonical repository authorities (`docs/roadmap/README.md`, `docs/specs/`, Git history) and never bypass Ouroboros `$qa`, independent evaluation, Base `approve-diff`, local verification, review/closeout gates, or commit authority.

## War Room Post-Group Approval Rule

In `$aquarium:war-room`, the read-only Podway Group (`aquarium-war-room-default-v3` under `aquarium-war-room-v3`) and its `no-unapproved-product-diff` invariant remain strictly read-only:

- Perform **zero** Haeryong writes while inside the `war-room` read-only Group (investigation, proposal drafting, `$qa`, and independent `assess-quality`).
- Author or record a Haeryong `investigation` (or requested `decision_request` / `explanation`) **only after** the read-only Group completes and the diagnosis outcome is approved or separately requested under explicit user authorization.
- Haeryong authoring in `war-room` never weakens `no-unapproved-product-diff`, never creates an investigation-log file in Git, and never authorizes implementing a fix.

## Default Non-AI Unpublished Draft Path vs Publication

- **Default to local unpublished drafts with AI OFF:** Unless the user separately and explicitly authorizes publication, every Aquarium-initiated Haeryong write targets the local non-AI unpublished draft path (`features.drafts`, using `$use-haeryong`'s `authoring open`, `authoring submit`, `authoring release`, or `drafts replace` lifecycle) under Haeryong's default `ai.enabled: false` configuration.
- **Never enable Haeryong internal AI:** Aquarium workflows NEVER enable Haeryong internal AI (`ai.enabled: true`), NEVER install or pin Codex `0.164.0`, NEVER auto-register `haeryong manager-mcp`, and NEVER invoke `managed-generation` or `authoring generate`.
- **Gul cockpit UI and separate publication authorization:** Under headless-only Haeryong `v0.1.1`, direct users reviewing unpublished drafts to the **Gul** `v0.1.1` cockpit Library/Draft view (isolated draft preview, explicit publish, and remote-eligible `POST /api/v1/drafts/{id}/reject`) and published versions to the Gul cockpit Reader; `drafts replace` (`PATCH /api/v1/drafts/{id}`) and direct `haeryong import` remain Mac-local-only operations. Direct publication (`haeryong import` or publishing a draft in Haeryong) requires separate explicit user authorization distinct from draft creation. Authorizing a draft never authorizes publication, and authorizing Haeryong publication never authorizes Git staging, commits, pushes, tags, or releases.

## Non-Blocking `$stack-diagram` Diagram Fallback

- When an allowlisted workflow includes an architecture or system diagram in an authorized Haeryong document and `$stack-diagram` (`>=v0.8.0`) is installed and selected, invoke `$stack-diagram` natively for interactive architecture diagrams.
- **Non-blocking degradation:** If `$stack-diagram` is not installed, offline, or missing authoring-host runtime prerequisites (Python `>=3.9` or optional Playwright + Chromium), NEVER block Haeryong authoring or workflow delivery.
- **Local-only fallback:** Fall back cleanly to self-contained inline SVG or locally pre-rendered static assets. NEVER transmit private repository source or diagram definitions to external diagram rendering servers. Optional interactive icon fetching (`fetch_icons.py`) contacts documented upstream icon endpoints directly rather than external diagram servers or Aquarium servers (see [tool-catalog.md](tool-catalog.md#stack-diagram) and the Aquarium source repository's `PRIVACY.md`).

## Compatibility Boundary (`v0.1.1` `context_refs` and Non-Goals)

- **Released `v0.1.1` baseline:** This contract targets officially released headless-only Haeryong `v0.1.1` (`v0.1.x`, `TASK-352`, SQLite schema rev `36`, `use-haeryong v1.4.1`, `compatibility.json` `companion_skills: [stack-diagram]`). Pre-`v0.1.25` live UTM macOS VM `haeryong-adoption` qualification on `v0.1.1` remains explicitly **`unverified`**; offline or fake-binary tests never establish live VM qualification.
- **Strict `context_refs` pass-through:** Invoke `haeryong context refs --json` (which accepts no `--profile` or `--data-dir` flags) and pass through its references (`--context-ref`) **ONLY** when the connected Haeryong daemon explicitly advertises `features.context_refs == true`. Do not require, assume, or synthesize `context_refs` when the feature flag is absent or `false`.
- **Hard exclusions:** Aquarium Haeryong integrations NEVER:
  - set or depend on `AQUARIUM_CONTEXT` for Haeryong or define a Haeryong-specific Aquarium `§7.3` correlation specification (Podway `v0.2.20` `XREFS` `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` belong strictly to Podway/Commander workflows under [podway-integration.md](podway-integration.md#standalone-directory-workspaces-dirws-and-correlation-refs-xrefs) and never configure Haeryong);
  - connect to or depend on Haeryong's Gul cockpit Unix socket listener (`<data-dir>/cockpit/api.sock`) or `/aquarium/v1/*` routes;
  - configure Tailscale Serve private HTTPS exposure or sticky renderer mappings (retired in Haeryong `v0.1.1`; external Tailscale access runs through Gul);
  - auto-register upstream `v0.1.1`'s opt-in internal Wiki Manager `haeryong manager-mcp` as a host MCP server; or
  - install, reference, or require retired `Haeryong Companion.app` (removed in Haeryong `v0.1.1` `EPIC-015`, with port `9271` permanently reserved).

## Evidence Residency, Podway v3 Immutability, and Multi-Host Notes

- **Evidence residency and cleanup:** Follow [evidence-residency.md](evidence-residency.md) and [artifact-cleanup.md](artifact-cleanup.md). Haeryong unpublished drafts, published library versions, reader reviews, notes, authoring session IDs, and SQLite library files are user-owned Haeryong library artifacts — never tracked canonical repository documents and never promotion sources for `evidence/aquarium/`. Clean up any disposable local authoring or `$stack-diagram` staging files under `/tmp` before phase handoff or closeout without modifying Haeryong's library state. Promote durable decisions or findings into repository history only through approved canonical documents.
- **Podway v3 immutability:** Haeryong integration never modifies shipped Podway v3 assets (`plugins/aquarium/assets/podway/procedures/`, `plugins/aquarium/assets/adaptive/reusable/`, or `plugins/aquarium/assets/adaptive/known-sources-v3.json`) and preserves shipped v3 Markdown `plan-handoff` holds.
- **Four-host delivery (`agy`, `claude`, `codex`, `zcode`):** `use-haeryong` and `stack-diagram` install canonically under `~/.agents/skills/` (with absolute `$CLAUDE_CONFIG_DIR/skills/<name>` symlinks on Claude Code when installed via `dev-setup-global --host claude`). Neither registers an MCP server on any host, and the 8 allowlisted workflow skills carry concise standard Markdown hooks to this reference without `agents/openai.yaml` semantic coupling.
