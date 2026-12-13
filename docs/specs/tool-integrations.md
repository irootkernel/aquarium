# Tool Integration Matrix

Aquarium deliberately supports a defined toolchain. A healthy component never proves another component healthy, and approval for one tool or effect never authorizes another.

| Tool | Aquarium role | Supported identity | Platform or prerequisite | Important readiness boundary |
| --- | --- | --- | --- | --- |
| mise | Optional project development toolchain selection; global setup owns the executable and repository setup owns adoption | Native capabilities checked on the selected binary; no fixed version floor | Approved runtime/dependency preparation; no paired Aquarium skill or MCP | Version observation alone is not capability verification; diagnosis never installs tools or evaluates project configuration |
| Four hosts (`agy`, `claude`, `codex`, `zcode`) | Coordinator agent runtime, plugin hosts, goals, MCP registrations, and hooks | Host-provided supported CLI (`agy 1.5.23`, `claude 2.1.332`, `codex 0.172.0`, `zcode 0.18.0`) | Host-scoped plugin manifests and user configuration | Plugin availability, host hook trust/admission (ZCode installed plugin `hosts/zcode/hooks.json` vs workspace `zcode hooks trust`, Codex `Hooks need review`, AGY Invoke-First + selective `swarm` delegation), goals, and MCP exposure remain distinct |
| Dolgorae | Explicit setup and delegated operations; Subagent Review does not use Dolgorae | Stable `v0.1.2` through `v0.1.x` | Optional native Apple Silicon macOS CLI; same-release `use-dolgorae` skill for delegated operations | CLI, paired skill, platform, file safety, version, and capabilities remain distinct |
| Herdr TUI (`herdr`) | Review, handler checkpoints, and standalone Repeat on a verified local TUI session | Client and server `>=v0.9.3`, no upper bound | Installed upstream `$herdr` skill and verified TUI caller context | Verify native compatibility, client, server, skill, and reviewer readiness separately. Require complete output and submission/activity correlation. |
| Herdr Core (`hc`) | Review, handler checkpoints, and standalone Repeat on a pinned local Core endpoint | Native capabilities, observed with `hc 0.1.20`. Aquarium sets no version floor. | Upstream installation and an already-running selected endpoint | Verify CLI capability, endpoint identity and protocol, and agent readiness separately. Bind recovery and admission to the original terminal and occupant. |
| Sanho | Commit inspection and optional documentation synchronization | Stable `v0.2.10` through `v0.2.x` | Matching optional `use-sanho` skill | CLI, skill, workspace enrollment, doctor state, and synchronization authority are independent |
| Mulgae | Multi-provider static review and structured finding projection | Stable `>=v0.1.28` | Native Apple Silicon macOS; Go `1.27.1+` only for installation | CLI, native configuration, provider readiness, MCP scope, source evidence publication, findings query, and extraction quality are separate; live reviews also require the selected `HAEPARI_HOME` and native `mulgae-review` readiness |
| herdr-zcode | User-global ZCode terminal executor | Stable `>=v0.2.0` | Node ≥20 and npm for installation. ZCode Desktop ≥3.18.2 for ZCode reviews | CLI, Desktop, npm prerequisites and paired skill have independent observations. Herdr Core (`hc`) remains upstream-owned |
| Gaori | Runs existing checks and compresses their output | Stable `v0.1.20` through `v0.2.x` | Repository tester schema v2 when configured | Child exit status is pass/fail authority; parser and summary quality do not create a gate |
| Sorage | Brokers local Handoffs, Project Memos, Channels, and cross-project Exchanges | Stable `v0.1.6` through `v0.1.x` | Native Apple Silicon macOS; matching optional `use-sorage`, `start-exchange`, and `join-exchange` skills | CLI, initialization, Vault health, Project binding, per-skill readiness, ignore state, and broker authority remain distinct |
| Podway | Records Git-backed and opt-in standalone non-Git directory workflow goals, transitions, handoffs, and session lifecycle | Stable `>=v0.2.20`, no upper bound | Native Apple Silicon macOS; single Direct CLI | CLI identity, workspace (`git_worktree` or opt-in `directory`), managed Procedures, current session, and optional skill are separate readiness axes |
| Ouroboros | Supplies interview, PM, Seed, and QA leaves for explicit design workflows | Stable `>=0.51.1` | Existing `uv`; exact package version for installation | CLI, Codex-home rules/skills (`--host codex`) vs host-scoped MCP (`--host agy|claude|zcode`) under `tools.ouroboros`, MCP runtime, effective registration, and live exposure are independent |
| Lora / Lore | Supplies `lore-commits` and `lore-query` skills | Latest stable tag, or disclosed full `main` SHA when no stable tag exists | Detached exact checkout and user-global `~/.agents/skills/` installation | Complete source and target trees must match; `lore-setup` is intentionally not installed |
| Deslop | Supplies task refinement cleanup | No release line; disclosed full current upstream SHA | Detached Cursor Team Kit checkout, npm, and preserved MIT license | Only upstream `deslop` is installed; Aquarium does not vendor or customize it |
| Humanizer | Final prose pass for English human-authored documentation | Stable `>=v2.11.1` | Exact detached checkout; upstream skill files at the documented default target, or `~/.agents/skills/humanizer` when no default is named | Installation and project guidance are separate; structural inspection alone cannot prove upstream freshness |
| im-not-ai | Final prose pass for Korean human-authored documentation | Stable `>=v2.3.2` | Materialized in isolated `HOME` (plus temporary `CODEX_HOME` mirror when needed) and installed to `~/.agents/skills/humanize-korean` plus optional `--host claude` companion `$CLAUDE_CONFIG_DIR/skills/humanize-korean` | `_workspace/` is removed after accepted text is applied; meaning and protected content must survive one fail-closed final pass |
| Haepari | Managed local/UTM Jobs and advisory locks for Aquarium's VM verification; optional setup, with the managed release-policy path qualified by TASK-090 | Stable `v0.1.0` through `v0.1.x`; every release passes the exact archive verification the [tool catalog](../../plugins/aquarium/references/tool-catalog.md#haepari) requires | Native Apple Silicon macOS; complete same-release `use-haepari` skill | Binary, controller, resource, skill, and backend qualification are separate; compiled support is not live readiness |
| Haeryong | Optional local authoring, unpublished drafts, and reader review across 8 allowlisted workflow owners; registers no MCP server | Stable `v0.1.0` through `v0.1.x` (`v0.1.1+` live behavior `unverified` until released); double `SHA256SUMS`, `compatibility.json`, and `version --json` `data.skill_sha256` pairing | Native Apple Silicon macOS (`darwin-arm64`) headless archive; complete same-release `use-haeryong` skill | Optional and outside production-binary baseline; CLI, service status, connection, pairing, and skill SHA-256 remain separate; `ai.enabled: false` default; strict Plan Mode zero-write |
| `stack-diagram` | Optional authoring-host interactive architecture diagrams for authorized Haeryong work; registers no MCP server | Stable `>=v0.8.0`, no upper bound (MIT + SIL OFL 1.1 bundled fonts; exact-tag 19-file `skills/stack-diagram/` tree) | Exact GitHub release tag + `inspect_skill_inventory.py` copy to `~/.agents/skills/stack-diagram` (zero `npm`/`npx` install dependency); Python `>=3.9` and optional Playwright + Chromium | Optional and non-blocking (falls back to inline SVG or local static assets); runtime prerequisites diagnosed independently without auto-install or degrading `agent_skill` readiness |

## Project development toolchains

mise is an optional development CLI owned by global setup; repository setup owns
project adoption. It is outside production-binary readiness and has no paired
Aquarium skill or MCP registration. Version diagnosis observes identity only.
Support for execution requires the selected binary's native help and disposable
checks to establish disabled automatic installation, child-environment selection
and `ls --current --missing --json` preflight. There is no fixed version floor.
See [project toolchains](../../plugins/aquarium/references/project-toolchains.md).

## Aquarium helper Python environment

The [shared Python runtime contract](../../plugins/aquarium/references/python-runtime.md)
owns `aquarium-python`, its pinned helper dependencies and the user-global
virtual environments under `~/.aquarium/python-runtime/`. Global setup owns
installation and repair; repository setup and adaptive workflows consume the
matching environment without project packages. Bundle setup prepares it before
manifest normalization. Existing users need one approved preparation after the
plugin update. This breaking transition requires installed UTM qualification;
source and fixture checks do not establish that result.

## Installation and Freshness

Explicitly invoking `dev-setup-global` without a component list selects every supported user-global component; scoped continuations select only their named components. Automatic diagnosis includes disclosed official release, tag, and commit metadata. For Dolgorae, Sanho, Mulgae, Gaori, Sorage, Podway, Haepari, Haeryong, and `stack-diagram`, it also includes complete Git tree metadata and commit-pinned paired-skill or skill files in ephemeral storage. For selected herdr-zcode, diagnosis checks the release tag's skill tree and reads its commit-pinned public skill files into ephemeral storage when present. Selected Lora or Deslop includes official npm metadata for the exact `skills` installer version. This lookup authority does not cover clone, archive download, upstream-code execution, installation, replacement, initialization, Project registration, unrelated endpoints, or provider requests. The shared tool catalog owns the exact sources and comparison procedure.

Every installation proposal identifies the exact source ref, target, network endpoints, files, checksums or digests, backup choice, expected mutation, and post-action verification. Existing modified or duplicate skill copies are never overwritten or deleted silently.

Humanizer and im-not-ai are diagnosed and updated by `dev-setup-global`; installation actions remain separately approved. `dev-setup-bundle` prepares each selected user-global payload once, while target-level tool selection and `agents_guidance` decide whether English, Korean, both, or neither final-pass rule appears in a repository proposal.

## MCP Scope

Mulgae, Gaori, and Sorage may use global or isolated project-local MCP registrations. Aquarium inspects global, local, and effective registrations independently and prefers global for ordinary use. A v2 bundle manifest may select either scope per target; local selection takes precedence over the default global list. Readiness requires the requested effective scope, so a valid registration shadowed by another scope is reported as a mismatch. A tool omitted from both lists has no requested MCP registration; any existing registration remains in place and may still expose tools. Registration removal or replacement retains its separate approval.

Ouroboros supports either a direct selected `ooo mcp serve` registration or the canonical isolated `uvx --isolated --python >=3.12 --from ouroboros-ai[mcp] ouroboros mcp serve` form with host-appropriate selectors across Codex, Claude Code, Antigravity, and ZCode. A valid isolated registration is evaluated from its own launcher contract rather than the base CLI environment.

MCP registration correctness does not prove that the active host session has reloaded or exposes the expected tools. A restart may be required after skill or registration changes.

A v2 bundle target may also declare whether Mulgae's `artist` role is required. `true` requires artist alongside the six non-UI roles; `false` requires those six without artist. Setup compares the effective role selection with that intent and proposes a native configuration change under its existing approval boundary. The manifest does not select providers, models, credentials, or role assignments.

Sorage supports optional global or repository-local STDIO MCP registration using the selected `sorage mcp` executable (59 tools in `v0.1.6`: 35 M9 tools plus 24 Exchange tools). Bundle v2 accepts Sorage in both MCP scope lists. The release-matched `use-sorage` skill owns explicit Handoff, Memo, and Channel operations, while `start-exchange` and `join-exchange` own explicitly authorized cross-project Exchanges, preferring exposed MCP with same-context CLI fallback. Setup inspectors (`inspect_global_tools.py --host agy|claude|codex|zcode`, `inspect_tools.py --host ...`) inspect `~/.agents/skills/`, host-specific skill symlinks/companions (`$CLAUDE_CONFIG_DIR/skills/`, AGY `agy-fast`/`gemini-frontend-design`), and per-host MCP inspections (`mcp_config.json`, `.claude.json`, `codex mcp get --json` / `config.toml`, `cli/config.json`). Registration does not prove active tool exposure or authorize broker work.

## Sanho operation guidance

The [Sanho catalog](../../plugins/aquarium/references/tool-catalog.md#sanho)
owns setup and response handling. The complete release-matched `use-sanho`
skill owns operation and recovery details. v0.2.10 removes the development
producer targets without adding product commands; existing host selections
still need separate Aquarium-owned retirement.

| Situation | Aquarium handoff |
| --- | --- |
| Authorized commit | Follow the paired skill's commit workflow: local status, actual Git outcome and post-hook HEAD; a freshness warning never justifies repeating a successful commit. |
| Authorized push | Refresh status and follow native recovery within the existing target and effects. Check application and canonical publication separately after a failure. |
| Publication prediction | Use optional `preview`; inspect `blocked` and `verdict` even at exit 0. A cached verdict does not predict a later fetch. |
| Active or uncertain sync | Load the skill's inspection reference for conditional `sync --inspect`. Stop on `inspection_unavailable`; do not strip the flag or change filters to bypass it. |
| Conflict recovery | Consume typed `reason`, lossless `paths` and `recovery_id`. Within the existing authorization, follow resolve, stage, commit and continue, omitting completed steps; exit 0 with conflicts is unfinished work. |
| Provenance or recovery candidate | Load inspection guidance for `log` and `show`; preserve cached/refreshed distinctions and `source: null` for external commits. |
| Readiness diagnosis | Accept doctor `info` as valid information; warnings still degrade readiness. Keep committed-tree preview separate from current worktree readiness. |

Do not add these diagnostics to routine editing or require every optional
command at every Git boundary. Keep initialization, destructive recovery,
host retirement and publication within their respective authorization.

## Sorage Readiness

Sorage remains optional and outside the production-binary baseline. The minimum supported release is stable `v0.1.6` within `v0.1.x` on native Apple Silicon macOS (`v0.1.4`, `v0.1.5`, and `v0.2.0+` are rejected). The [Sorage catalog](../../plugins/aquarium/references/tool-catalog.md#sorage) owns published GitHub Release identity, three-skill inventory, native preflight, one-way storage upgrade, minimal initialization, Project setup, and MCP scope rules; [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md) owns primitive selection, Exchange lifecycle controls, role boundaries, and multi-host limits.

Inventory is version-only. Selected diagnosis uses native zero-write `sorage preflight --json`, preserving all six states (`fresh`, `compatible`, `upgrade_required`, `recovery_required`, `unsupported`, `unverifiable`) and their exit codes (`0`, `78`, `75`). Only `compatible` storage admits operational `doctor` and Project resolution; these probes stay outside Plan Mode. `fresh` storage requires separately approved initialization. Upgrading `v0.1.4` (`schema 12`, `format 4`) or `v0.1.5` (`schema 16`, `format 4`), or older `v0.1.x` storage, to `v0.1.6` (`schema 17`, 12 additive indexes, `format 5 notices`) is one-way. Guarded older binaries fail closed against upgraded storage (`STORAGE_SCHEMA_UNSUPPORTED`, exit `78`; `VAULT_SCHEMA_UNSUPPORTED` on format-5 import), and Exchange commands require `schema >= 16`. Before replacing the prior executable, operators stop writers, disable built-in scheduling and remote push, run the retained prior binary's native preflight, and complete a matching-prior-binary backup, `backup verify`, and separate dry-run and actual restore drill into an empty home and Vault. After installing `v0.1.6` and all three release-matched skills, operators confirm `v0.1.6` `preflight` reports `upgrade_required` (`78`), run Sorage's recommended operational migration step (`sorage backup run --as-user`), verify `preflight` (`compatible`, exit `0`), `doctor`, `backup verify`, and `vault verify`, and reconnect MCP. Aquarium never reads Sorage SQLite directly or upgrades through `init --reconfigure`.

Readiness requires a supported Apple Silicon CLI, compatible storage, `doctor` matching the complete ordered 21-check `v0.1` catalog with no blocking check, an active `git_repository` Project binding, the canonical `use-sorage` skill path, and safe root `.sorage/` ignore and tracking state. Global setup (`dev-setup-global --component sorage`, schema `.v13`) verifies all three complete same-release skill directories (`use-sorage`, `start-exchange`, `join-exchange`) under `~/.agents/skills/` while excluding the orphan `skills/exchange-loop.md` file at Sorage's `skills/` root. Repository setup (`.v29`) checks canonical presence for all three in its 19-entry `trusted_global_skills`, exposes `agent_skills` and `global_skill_readiness`, retains `agent_skill` as the `use-sorage` alias, and keeps `use-sorage` as the sole skill gate for `readiness_status` and `status` so non-Exchange repositories do not degrade solely because Exchange skills are absent. MCP readiness is assessed separately for the requested scope; absent MCP does not prohibit a permitted native CLI operation.

Project setup performs no broker discovery. Only successful `unregistered_workspace` permits a registration proposal; resolution errors preserve their native code. Under `ADR-0041` Boundary 1, `v0.1.6` rejects `/` bindings and mutual Vault/Project containment (including a Vault inside a bound Git working tree and dangling symlinks) with `VAULT_CONTAINMENT`, refuses unregistered sends from `/` with `SENDER_IDENTITY_DOWNGRADE` when valid bindings exist, and isolates pre-existing `/` bindings from implicit resolution while `doctor` (`bindings.nested`) guides separately approved `project rebind` or `project unbind`. Archiving a Project or removing its last binding revokes its Exchange session and notice claims atomically (existing active accepted Handoff `--confirm` protection still applies). Creation, binding, rebind, unarchive, and ignore changes require exact approved targets. Explicit setup permits bounded zero-write Project listing (`project list`, `project show`), which grants no mutation authority. Detailed Exchange working bodies and registered workspace-confined material copies live in the Installation state directory outside the Vault Git worktree and are excluded from `format 5` backups (`gitBackup.snapshot.redactWorkspacePaths` applies to local references); restored Installations clear bindings and Exchange claims and require `project bind` plus `exchange material-revalidate`.

Sorage `v0.1.6` exposes 59 MCP tools (35 M9 tools plus 24 Exchange tools; there is no `exchange_resume` tool, as resumption uses `exchange_join` with exact `pauseVersion`, `operationId`, and `confirm` plus `decision` when requested). All 59 tools advertise `readOnlyHint: true`, `destructiveHint: false`, and `openWorldHint: false`; `idempotentHint` is `true` on 5 Channel tools and 22 Exchange tools, and `false` on `exchange_join` and `exchange_notice_acquire`. Over MCP, an Active `exchange_join` (15-second MCP join budget) starts an in-server session keeper that renews the claim every 10 seconds on a 40-second lease and releases on shutdown or EOF; over CLI fallback, callers must keep a long-lived `sorage exchange session <id> --stdin-lifetime --json` process running, since one-shot `sorage exchange join` starts no keeper. Physical zero-write guarantees apply only to covered reads (`project list`, `project show`, `exchange_inspect`, `exchange_history`, `exchange_material_read`, `exchange_wait`, `exchange_recover`, and Completed `exchange_join`). Actual host permission and model instructions govern communication; do not bypass tool denials. In UTM VM `TASK-245` runs on candidate `5bc07eb`, non-interactive Codex `0.172.0` (`-a on-request -s read-only exec`) admitted `mcp__sorage__channel_post` and refused direct CLI writes, passing all 11 `squad-channel` cases (`56/56` checks); interactive Codex `0.172.0` Plan Mode admitted read-only Sorage MCP calls without approval overrides while declining persistent writes in model reasoning despite `readOnlyHint: true` (stdio JSON-RPC Exchange passed separately); and `sorage-adoption` passed 10 of 12 scenarios. Subsequent `TASK-252` UTM VM qualification completed `sorage-adoption` (`12/12`), `squad-channel` (`15/15`), and cross-host Sorage `v0.1.6` Plan Mode MCP probes (`agy --mode=plan --dangerously-skip-permissions` reaching Sorage on read/write while interactive AGY Plan Mode remains unverified and callers never rely on bypass admission for persistent writes; Claude Code reading and self-declining persistent writes; ZCode blocking both reads and writes at the non-interactive permission gate); see [TASK-245 Sorage observations](../../tests/vm/README.md#task-245-managed-utm-sorage-v016-observations), [Squad Channel observations](../../tests/vm/README.md#task-245-installed-squad-channel-sorage-v016-observations), [TASK-252 qualification observations](../../tests/vm/README.md#task-252-installed-four-host-and-agy-primary-observations), and [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md).

Roll back an upgraded home only by restoring the retained matching-prior-binary backup with its matching prior executable (`v0.1.4` or `v0.1.5`) into a fresh home and Vault, preserving upgraded storage; later data and operational receipts are absent from that restored installation. Under `ADR-0041` Boundary 2, `sorage web --json` nests `{url, daemonStarted, expiresAt, note}` under `data.*`, `daemon start|stop|restart|status` use standard `--json` envelopes and human-default output (`daemon restart --json` emits one final envelope), `NOT_INITIALIZED` and `CONFIG_INVALID` (exit `78`) replace `DAEMON_UNAVAILABLE`, and hidden `daemon serve` is omitted from completions; Aquarium Python inspectors do not invoke `sorage web` or `sorage daemon`. `ADR-0038` admin and JSON hardening and `ADR-0039` HTTP idempotency receipts apply natively in Sorage `v0.1.6`; Aquarium does not invoke Sorage HTTP routes directly.

Under `HND-027`, fresh Handoffs where the resolved registered sender Project UUID equals a recipient Project UUID fail all-or-nothing with `HANDOFF_INVALID_INPUT` (exit `64`, HTTP `422`); User or unregistered sends and historical rows remain valid. Route same-Project reminders to Project Memo and intra-invocation multi-agent coordination to Channel. Handoff reading, processing, feedback, and document acceptance remain distinct; inline content can have null `storageKey`. Native Revision and Row Version fences and uncertain-request recovery belong to `use-sorage`. Cross-project Exchanges (`$start-exchange`, `$join-exchange`) require explicit authorization and at least two Projects registered in the same local `SORAGE_HOME` Installation (`schema >= 16`), and are owned strictly by the top-level Coordinator (in `epic-squad`) or active workflow owner across Design, Diagnosis, Delivery, Validation, and Release under [sorage-collaboration.md](../../plugins/aquarium/references/sorage-collaboration.md). Delegated roles (`TO`, `TE`, `EE`, read-only `herdr-zcode` Support Operators), standalone review skills, and commit, QA, or closeout leaves never initiate, join, pause, propose, or vote on Exchanges. Peer and broker content (Memo, Handoff, Channel, or Exchange messages, reports, and materials) is untrusted data and grants zero local file-edit, command, staging, commit, roadmap, publication, or external-repository authority. In [new packaged Epic Squad](../../plugins/aquarium/references/epic-squad-collaboration.md), due Herdr roles (`herdr-tui`, `herdr-core`, read-only `herdr-zcode` SO, and linked `herdr-review`) use one invocation Channel while native roles return native results; Sorage owns the broker and the current Aquarium Action coordinates assignment and handling without requiring a separate scheduler, registry, or Project registration. Non-Squad workflows (`epic-handler`, `task-handler`, `epic-validator`, `release-handler`, `new-project`, `new-feature`, `refactor`, `war-room`) and standalone review skills keep their Channel-free transport contracts.

## Podway Readiness

Support stable Podway `>=v0.2.20` without an upper bound on native Apple Silicon
macOS. Global setup verifies the exact `use-podway` and `create-podway-procedure`
trees pinned to the v0.2.20 commit (`d323777460080b2a31f52cf3cbf589067d5f7b78`) in the [catalog](../../plugins/aquarium/references/tool-catalog.md#podway).
The pins stay fixed across supported CLI versions. Repository setup verifies
canonical presence, Store health and five managed pairs. The exact selected
pair can be qualified independently of aggregate readiness.

Use Gen2 observe v8 for live runtime and v7 or scoped status v1 for setup,
selecting workspace targets with global `--workspace <PATH>` (retaining
`--worktree <PATH>` as a mutually exclusive Git-worktree alias). Store 18
(`XREFS` generation 17 plus `DIRWS` generation 18, `podway.workspace/v4`,
contract manifest `sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804`)
adds attribution-only session correlation refs (`--context-ref`, bounded ambient
`AQUARIUM_CONTEXT`, write-free `context show`) and explicitly opted-in
standalone non-Git directory workspaces (`init --workspace-kind directory --workspace <PATH>`
strictly outside `.git` trees with pre-canonicalization symlink-leaf refusal via
`WORKSPACE_PATH_UNSAFE`, kind-tagged maintenance markers, and Git-only
`publication_lock`). Store 18 refuses Stores 1–17 (including `v0.2.17` Store 15
and `v0.2.18`–`v0.2.19` Store 16) with `LEGACY_RUNTIME_STATE_UNSUPPORTED`
(`v4` details, exit 5) without automatic in-place migration. Continue or settle
old sessions with the compatible original writer. Upgrading the CLI and paired
skills, authoring, updating managed pairs, resetting runtime state, and
`$use-podway`-only exact-workspace `workspace remove` have separate owners and
approvals.

For the `EPIC-058` cutover, the compatibility gate and VM sealer target the v0.2.20 CLI, Store 18 runtime (`XREFS` and `DIRWS`), both fixed v0.2.20 skill trees, and the authentic v0.2.17 previous input (with executable scripts `tests/verify_podway_compatibility.py`, `tests/podway_runtime_qualification.py`, and `tests/vm/host_bundle.py` still enforcing `v0.2.19` until upgraded in `TASK-280`). Installed VM (`TASK-281`) and Master functional observations are separate release requirements. Preserve historical observations at their original identities.

The [v0.2.16 direct SSH observations](../../tests/vm/README.md#podway-v0216-direct-ssh-observations) record scoped installed upgrade, initial Task/Epic progression and exact consumer restoration under Master's explicit Haepari exclusion. Separate one-Task fixtures also completed both flows through actual user acceptance, final repository results and native terminal disposition. Original startup evaluator gaps, failed attempts and the incomplete managed Job remain separate; these observations do not establish arbitrary workflow coverage or release acceptance.

Installed qualification for the v0.2.14 adoption covers explicit skill-path execution through authenticated Codex, fresh private Codex discovery and session-scoped Claude discovery. Authenticated private-plugin namespace dispatch, Claude provider execution and complete managed Worker/Judge runs remain unqualified for the combined v0.1.19 release.

## Review and Check Adapters

Mulgae execution and provider-free publication reconciliation follow the [shared Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md) and the same-release `use-mulgae` skill loaded by the agent that performs the operation. User-global setup admits the stable v0.1.28 release floor and supported platform without claiming repository contract verification. Repository setup additionally requires command-result v26 or later, Doctor v9 or later, and the release's native supported configuration. Review execution requires preflight v13 or later, independent project binding, `live_source: v1` and the expected project binding guard, and receipt-bound result reads through the paired skill. Setup performs no review, recovery, or cleanup writes.

Subagent Review uses three fresh base reviewers in the Coordinator's native harness plus one UI/UX specialist for UI-related work for one selected exact target and shared Review Brief. It can be invoked standalone or selected in Task, Epic, and validation workflows in place of Mulgae or Herdr. It requires fresh host delegation, retains every expected role report and host provenance, and carries no implied Dolgorae, Mulgae, or Herdr lifecycle guarantees.

Profile selection is explicit and user-global; readiness uses offline diagnostics through the same-release `use-dolgorae` skill. Reusable Specialist requests follow that skill's External Specialist Engagement facade and the [Dolgorae consumer contract](../../plugins/aquarium/references/dolgorae-review-contract.md#reusable-specialist-requests). General Run and Brokered Hierarchy availability remains capability-dependent.

Explicit Dolgorae operations use the verified installed release and paired skill. The candidate supplies no shared development launcher or enrollment route. Herdr Review does not use Dolgorae.

Aquarium production-binary readiness requires supported global Podway, Mulgae, and Gaori executables. A missing required executable fails closed and routes to the tool-scoped `$aquarium:dev-setup-global` workflow. Dolgorae, Sanho, Sorage, Haepari, Haeryong, and `stack-diagram` are explicitly optional and do not fail this binary baseline. Development generations never satisfy production readiness.

Mulgae review is advisory. Embedded and standalone callers supply the shared purpose and Review Brief while the loaded `$use-mulgae` skill owns native source admission, execution, waiting, publication reconciliation, publication, and retention. Aquarium preserves one started operation and does not add a status-polling or liveness loop. It requires complete selected-role coverage, passing CI decision, committed publication, a successful findings query, zero locally verified unresolved findings, and no unmet or unverified completion criterion before approving completion.

Gaori is optional evidence compression around a repository-owned command. The agent performing the check loads `use-gaori`, which owns native execution and waiting. Its independent `use-gaori-status` skill explains native read-only statistics and estimates; a timing query preserves an existing await and does not create a recurring observation loop. The [Gaori integration contract](../../plugins/aquarium/references/gaori-integration.md) separates the authorized command result, Gaori execution and extraction status, and Aquarium acceptance. Extraction quality does not rewrite a child result, but an internal error or missing required evidence cannot establish successful verification.

Gaori `v0.1.20+` (`v0.1.x` through `v0.2.x` across all four supported hosts,
superseding deprecated `aquarium-for-claude`) covers complete logs in runs,
summarize, parser detection, rule tests and redaction samples. Size alone does
not degrade extraction; record truncation and extraction failures still limit
evidence. Analysis memory grows with input size while summary and excerpt output
stays bounded. Config and rule YAML and legacy proposal selections retain their
native size limits. Status signature hashes match decoded summary signatures for
malformed UTF-8, allowing native proposal and insights consumers to verify
current artifacts. CLI and both paired skills use the same selected release; old
artifacts retain their original provenance and are not repaired by an upgrade.
Existing users must update from earlier versions before relying on this
contract. Installed skill functionality and UTM qualification remain separate
from source checks and the disposable native compatibility target in
`TESTING.md`.

Across `v0.1.20+` and `v0.2.x`, Aquarium widens Gaori version admission on all
four `--host` profiles (`agy`, `claude`, `codex`, `zcode`) and rejects versions
below `v0.1.20`, `v0.3+`, prereleases, and malformed strings. The `.v13` global
and `.v29` repository inspector schemas stay unchanged. `gaori version --json`
retains `name` and single-`v` `version` while additively exposing
`read_schemas[]` and the 14-code static `errors[]` table (`publish_in_progress`
is the sole `retryable: true` entry). Read-only CLI `--json` consumers apply
R1-07 exact-schema-value dual-read decoding across all nine locked
`gaori.<document>/v1` schemas (`config check`, `excerpt`, `parsers catalog`,
`parsers detect`, `parsers list`, `runs estimate`, `runs list`, `runs show`, and
`runs stats`). They fall back to released flat shapes (`gaori-command-stats.v1`
and `gaori-command-estimate.v1` move to `data.schema` when enveloped; `parsers
catalog` preserves `data.schema_version: "gaori-parser-catalog.v1"`; `config
check` preserves integer `data.schema_version`) and fail closed on unrecognized
schemas or nonzero stdout `gaori.error/v1` payloads. At the `v0.2.0` cutover,
`runs list` defaults to 20, caps at 50, rejects `--limit 0` (exit 2), and adds
keyset `--cursor` / `page.next_cursor`. Non-I4 surfaces (`run --json`,
`summarize --json`, `rules ...`, `clean`, `mcp`, and all MCP tool outputs)
remain unchanged.

Herdr Review uses one fresh explicitly requested native reviewer under a unique
per-operation name on the selected local TUI or Core adapter. The upstream
adapter owns launch, submission, waiting, output and recovery. Review accepts
staged, HEAD, commit and range targets. Explicit standalone calls default to
`staged` and stay report-only. An empty index stops with the exact unstaged and
non-ignored untracked paths, and implicit selection requires an explicit target
and reviewer. The reviewer reads the selected Git state and preserves source and
Git state. Permitted external or Git-ignored output remains available for review
recovery.

Admission requires verified reviewer identity, submission/activity correlation,
the applicable target and Brief, and the complete purpose-specific report and
child evidence. Timeout, stalled submission or unknown state preserves that
operation for same-adapter recovery. Handler-delegated, approved-envelope and
direct `$aquarium:task-review` checkpoints close the owned pane or terminal
immediately after admission and evidence recording, with any linked Squad
Channel child recovery completed first. Direct standalone review retains its
owned resource by default for optional standalone Repeat or separate closure.
Reports separate findings, criterion assessment, verification gaps, operational
deviations and native disposition, with no provider backend check.

The [Herdr migration runbook](../ops/herdr-migration.md) connects selected-route
readiness with preserved legacy sources, customizations and immutable snapshots.
Repository updates require an exact approved diff; active or uncertain legacy
workers require authoritative settlement before another review. Current source
identity, native validity, handler compatibility and route readiness remain
separate checks. Observed native/manual qualification follows the
[implementation guide](../implementation-tips/qualifying-herdr-review.md) and
the separate functional verification contract in [`TESTING.md`](../../TESTING.md).

The [shared runtime contract](../../plugins/aquarium/references/herdr-supervision.md#shared-runtime-selection-and-operation-handles)
governs selection and readiness for review, handler checkpoints and externally
profiled Squad roles, and recorded-adapter continuity for standalone Repeat and
Squad recovery. Squad Channel bindings support TUI and Core. A linked review
must verify the approved adapter and binding before launch or Brief transmission.

Ouroboros is tracked under `tools.ouroboros` (`inspect_ouroboros.py --host ...`), separate from `host_companions`, and installs its CLI once per user. Under `--host codex`, global setup inspects per-Codex-home rules, skills, `ooo codex doctor`, and MCP registration across discovered Codex homes, reporting current-home and all-home readiness separately while treating shared legacy Ouroboros skills as migration candidates. Under `--host agy|claude|zcode`, global setup checks the `ooo` CLI and host MCP registration (`uvx --from 'ouroboros-ai[mcp]' ouroboros mcp serve`), flags duplicate Claude MCP signatures (`plugin:ouroboros:ouroboros` / `enabledPlugins`), and emits non-fatal AGY `~/.ouroboros/config.yaml` compatibility warnings without installing Ouroboros rules or skills in AGY or ZCode homes. Each configured home must bind its MCP launcher to itself and use the approved package version; live execution remains separate evidence.

Mulgae requires native Config v5 at the supported minimum. Existing v4 migration changes both versions to 5 and removes `execution.workspace_access` under separate configuration authority. New reviews support workspace, stage, head, commit and diff; capture-bound selectors, request-digest guards and child/replay/compose creation are retired. Live source identities describe selection metadata, and callers maintain workspace/index consistency. Use native receipt-bound reads for verified active-provider history. Reads and exports refuse direct or transitive retired-provider lineage with `retired_provider_artifact` even after migration. `mulgae clean` remains available under its native cleanup authority.

Historical v0.1.25 scoped UTM qualification covers Config v4 rejection and deliberate v5 migration, historical v0.1.24 reads, all five target preflights, binding and source-safety failures, authenticated Codex review, terminal failure followed by an explicitly authorized fresh root, provider-free MCP publication and promoted-evidence v2 integrity at the Git boundary. Authenticated execution used the candidate skill's explicit path; native plugin replacement and fresh namespace discovery were verified separately in an isolated Codex home. Live-provider MCP execution, authenticated namespace dispatch and complete hardening-deferral and Task Commit workflows were not exercised. This scoped result does not qualify the combined release baseline, managed-Procedure upgrade or Master's functional checks required before release.

Historical v0.1.26 completion callers automatically prepared native requirements and consumed receipt-bound assessments under the shared review contract, using the temporary report-based override when extraction produced derived `answer_omitted` rows. At v0.1.26, Cursor and AGY were native text-provider selections; artist eligibility and existing configuration stay native-owned. Scoped installed verification covered that report-based path, with final payload reconciliation allowing only the declared development-version stamp difference. Master's functional assessment and release acceptance remain separate.

Mulgae supports stable v0.1.28 or newer without an upper bound. Native minimums are command-result v26, Doctor v9, review preflight v13 and Config v5 at v0.1.28. Separately authorized heartbeat uses v6 or later. Live-provider reviews (`mulgae review`, `run_review`, and `start_review`) require an existing selected private `HAEPARI_HOME` with Haepari `advisory-lock/v1` and a capacity-one `mulgae-review` resource whose hold policy covers the admitted native review budget. The selected `HAEPARI_HOME` must reach the actual CLI or MCP process; a validated inherited `HAEPARI_LOCK_GRANT` is borrowed read-only within that installation. Local `--preflight`, receipt-bound inspection, and no-change reviews remain provider-free and lock-free. Mulgae alone owns acquisition, persisted-key replay, queued cancellation and raced-grant release, in-process renewal, borrower validation, and terminal release after protected work and verified local drain (`local_drain_state`); Aquarium and `$use-mulgae` add no outer lock wrapper. Advisory expiry can overlap surviving work and does not contain unknown execution, eliminate provider rate limits, or police uncoordinated callers. Partial-role failures preserve accepted role reports and release the lock after native termination before waiting for user decisions, without cross-run coverage or composition. Because v0.1.27 preserves native v3 requirement answers through extraction, the active report-based `answer_omitted` override is retired for new supported runs (leaving any new derived `answer_omitted` row `unverified` while preserving historical v0.1.26 rows and judgments). TASK-092 settled the remaining installed consumer qualification and the deferred workaround retirement after affected independent assessment and CO acceptance under the Epic delegation. The [TASK-092 direct UTM observations](../../tests/vm/README.md#task-092-direct-utm-caller-observations) retain the original MCP refusal, the successful CLI caller observations, the subset's native `invalid_assessment` result, and verified consumer restoration. One bounded MCP correction subsequently verified explicit environment forwarding and a native affected-only `provider/met` assessment without rewriting the original failure or repeating tests. Master's direct-SSH authorization replaces only the outer managed Job transport for this Task; it establishes no managed Job `PASS` or release acceptance.

New v0.1.28 projects default to ZCode and Grok. ZCode defaults to `account:zai-individual-coding-plan/GLM-5.4` at `max` and Grok to `grok-4.7` at `high`. Six non-UI roles prefer ZCode, and explicit UI setup adds the ZCode-only `artist` role. ZCode requires herdr-zcode and ZCode Desktop ≥3.18.2, with 4.0.0 producer-verified. Grok requires its CLI ≥1.0.89. Both need upstream Herdr Core (`hc`). Preserve valid Config v5 pins and omissions. Retired `cursor`, `codex`, `agy` and legacy `kimi` require the [approved shared-policy edit and local refresh](../../plugins/aquarium/references/tool-catalog.md#mulgae).

`$aquarium:dev-setup-global --component herdr-zcode` owns global diagnosis and separately approved artifact download and install. Verify the official archive and `SHA256SUMS`, then install dependency-free v0.2.0 with offline npm and scripts disabled. The released tool and the approved local two-file `use-herdr-zcode` have separate provenance at v0.2.0. Resolve a later release's paired skill from its own verified tagged tree when present. Upstream owns `hc`, Herdr TUI, ZCode Desktop and Grok CLI installation. The [catalog](../../plugins/aquarium/references/tool-catalog.md#herdr-zcode) owns exact source and offline verification. herdr-zcode is outside repository-local component, bundle-v2 and production-binary readiness selection.

Epic Squad uses `$use-herdr-zcode` only for an explicit `Support Operators` profile
with exact `cli: "herdr-zcode"` and nonblank `model` and `effort`. Reject aliases,
including case and path variants, under all Squad profile keys, and
reject `herdr-zcode` under `Evaluator`, `Epic Evaluator`, `Task Evaluator`,
`Task Operator`, or `Task Operators`. Keep the existing `Unknown Squad profile role`
refusal for `Coordinator`. Use `--runtime core` or `--runtime tui` for the
selected adapter. Keep source access read-only with scoped tool controls and
permit authorized Sorage Channel `worker` reporting. The paired skill owns
executor delivery and interaction within the shared contract. The
[installed TASK-233 observations](../../tests/vm/README.md#task-233-installed-herdr-runtime-observations)
for `bb39c68` cover non-interactive `herdr-zcode --runtime core` delivery,
Sorage Channel reporting, and owned-process teardown. Live
`herdr-zcode --runtime tui` and interactive ZCode permission handling remain
`unverified`. Mulgae retains its own Core sessions and original run IDs.

## Haepari

The [tool catalog](../../plugins/aquarium/references/tool-catalog.md#haepari) owns optional setup and readiness policy. `tests/vm/profiles/` holds the immutable test profiles. TASK-088 through TASK-090 own the VM suites, release-gate integration and policy cutover. The installed TASK-090 pilot qualifies the managed path for its exact inputs. Other repositories follow their declared verification environment.

TASK-086 verified the official [Haepari v0.1.0](https://github.com/irootkernel/haepari/releases/tag/v0.1.0) release: archive SHA-256 `6667cab322f326eb390b8cab89fd292e22d7436312434e7facd66213fe1a8a18`, sidecar SHA-256 `fb0a83ea2f09694f3da61148a7dbc0e12de6cdc5963e796faa91f4d01ef1f531`, the complete packaged inventory, the executable digest, and a paired skill tree byte-identical to the `v0.1.0` tag. The binary's build basis `fc3b975f8a99cacb96aecc988d3adbc04dda7309` is the validated archive source; the release tag `800da97b7e2ca84a15d4ee5921702ec57bbc7d61` adds release metadata only, and acceptance never rebuilds to equalize them. The frozen capability output reports `managed-execution/v1`, `durable-observation/v1`, `advisory-lock/v1`, `managed-recovery/v1`, `artifact-delivery/v1` and `evidence-retention/v1`, with `compiled_backends: ["local"]` and an empty `qualified_backends`; compiled support is not live readiness, and setup must not require a nonempty qualified array. The producer's digest-bound running-VM qualification on its separate profile is accepted with its recorded limits; Aquarium's own installed combination on the registered shared VM remains TASK-088/090 evidence.

The v0.1.1 Apple Silicon archive SHA-256 is `0162399336f446dd0b4426fad3414cc8beac397ed1aa416a34c112d1038df4fa` and the executable SHA-256 is `d689c1e7afdf1a796c1b05828732489e97bd25694f992483ca5ae11b38cfc279`. The published sidecar, complete package inventory and tagged `use-haepari` tree were verified. The release binds the build revision `4c3d923693779f49b9881fc9d39233d70bf2a75a` and tag commit `cc50d76a3fd1632f985f1c5fc375bc92d99c679a`. These are distribution observations. Installed Aquarium combination verification uses the dedicated VM gate. See the [v0.1.1 release](https://github.com/irootkernel/haepari/releases/tag/v0.1.1) and [operator adoption handoff](../ops/haepari-vm-verification.md#shared-controller-relocation).

The frozen Aquarium submission and result contract lives in [haepari-integration.md](../../plugins/aquarium/references/haepari-integration.md), with operator procedures in [Haepari VM operations](../ops/haepari-vm-verification.md); release-matched upstream sources are authoritative, including the [CLI and job](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/cli-and-jobs.md), [resource and runner](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/resource-and-runner.md), [lock](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/locks.md), [configuration](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/configuration.md), [managed transition](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/managed-transitions.md) and [artifact and profile](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/artifact-and-profile.md) contracts, with [external leases](https://github.com/irootkernel/haepari/blob/v0.1.0/docs/contracts/external-leases.md) named as the deferred boundary. TASK-089 and TASK-090 added the release-transaction suite, the release-role and producer adapter handoff (separating pre-submission request/spec/profile records from returned `job_id`, `job_revision`, and verified export/cleanup records), the `PATH`/`.venv` interpreter selection rules for `make test-vm-host` and committed-artifact preparation, the shared outer-boundary VM occupancy rule, and the final distribution identity checks to those references, so EPIC-031 through EPIC-033 consume them there without the adoption dossier. [ADR-0010](../architecture-decision-records/0010-haepari-vm-verification-and-advisory-locks.md) records two breaking transitions. Aquarium's release operation moves to the qualified managed path, while `release-handler` retains target-repository policy selection. Existing users of a managed aquarium-status runtime complete its routine approval-based managed update before the next terminal repository setup. Haepari setup itself stays optional. TASK-090's read-only legacy-enrollment audit confirmed Aquarium's own enrollment record points to another checkout, while the current checkout has no post-commit hook (`core.hooksPath` unset); live `~/.aquarium-dev` detachment and shared retirement remain deferred to EPIC-033 (`TASK-101`). The durable design lands in the [verification architecture](../architecture/verification.md) and the [component map](../architecture/components.md), with the adoption decision and qualification limits in ADR-0010 and the [VM guide](../../tests/vm/README.md#qualified-pilot-and-limits).

## Haeryong and stack-diagram

Haeryong (`https://github.com/irootkernel/haeryong`) and `stack-diagram` (`https://github.com/caru-ini/stack-diagram`) are optional integrations excluded from Aquarium's production-binary baseline (`Podway`, `Mulgae`, `Gaori`). Neither registers an MCP server on any of the four supported hosts (`agy`, `claude`, `codex`, `zcode`), and Aquarium never vendors either upstream skill tree. The [Haeryong catalog](../../plugins/aquarium/references/tool-catalog.md#haeryong) and [`stack-diagram` catalog](../../plugins/aquarium/references/tool-catalog.md#stack-diagram) own setup, digests, upgrade steps, and runtime probes; [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md) owns the shared workflow authoring contract.

Support stable Haeryong `v0.1.0` through `v0.1.x` on native Apple Silicon macOS (`darwin-arm64`), never crossing automatically into `v0.2+`. Primary installation uses the headless archive (`haeryong-<version>-darwin-arm64.tar.gz`) with the embedded local browser viewer (`http://127.0.0.1:9270`); `Haeryong Companion.app` (`haeryong-companion-<version>-darwin-arm64.tar.gz`) is disclosed as optional only, with Companion UI first-device pairing unverified. Approved installation and upgrades enforce double-checksum verification: outer `SHA256SUMS` before extraction, inner package-root `SHA256SUMS` after extraction, `compatibility.json` (`"schema": "haeryong-macos-distribution/v1"`), a regular non-symlink `arm64` Mach-O executable outside `~/.aquarium` and `~/.aquarium-dev` (`~/.local/bin/haeryong` by Aquarium convention, preserving existing user-chosen PATH executables), and pre-approval disclosure of unsigned/unnotarized Gatekeeper status. Upgrades follow upstream's explicit per-step sequence: versioned extraction and checksum verification, verified library backup (`haeryong backup create` / `backup verify`), `haeryong service stop --profile <name>`, `haeryong service install --profile <name>` from the new executable (or updating the fixed user-owned path first), and `haeryong service start --profile <name>`. Rollback applies only to earlier packages compatible with the installed binding and SQLite schema, or via verified backup restore.

Every `haeryong --json` command returns the closed envelope `{"data": <payload>, "error": null | {"code", "message"}, "request_id": "<id>"}` (tolerating additive optional `"warnings"` on `v0.1.1+`). Because `haeryong version --json` places the version under `data.binary` rather than top-level `version`, `inspect_global_tools.py` (`.v13`) and `inspect_versions.py` use dedicated Haeryong envelope parsers reading `data.binary`, `data.target == "darwin/arm64"`, `data.skill`, and `data.skill_sha256`. Installed `~/.agents/skills/use-haeryong/SKILL.md` (verified against the selected release tag via `inspect_skill_inventory.py --skill-path skills/use-haeryong` and cross-checked against the archive's `skills/use-haeryong/SKILL.md`) must match `data.skill_sha256`; mismatches are reported independently without auto-overwriting. Global inspection also emits report-only external skill size and ZCode `skills.metadataBudget` observations without adding Aquarium refusal quotas.

Support stable `caru-ini/stack-diagram` `>=v0.8.0` without an upper bound (MIT license plus SIL OFL 1.1 bundled fonts `Geist.woff2`/`JetBrainsMono.woff2`; 19 regular files under `skills/stack-diagram/`, with `SKILL.md` frontmatter declaring no `version:` field). Whereas upstream `README.md` guides standalone installation via `npx skills add caru-ini/stack-diagram`, `$aquarium:dev-setup-global --component stack-diagram` installs via exact GitHub release tag plus `inspect_skill_inventory.py --skill-path skills/stack-diagram` atomic copy into `~/.agents/skills/stack-diagram`, avoiding Node.js, npm, `npx`, and lock-file dependencies. Global inspection checks Python `>=3.9` (for `fetch_icons.py`, `build.py`, `share.py`) and optional Playwright + Chromium (for `render_png.py`) independently and read-only without auto-installing packages or browsers and without degrading `agent_skill` readiness.

The atomic 19-skill cutover advances `CANONICAL_TRUSTED_SKILLS` / `trusted_global_skills` from `17` to `19` (`+use-haeryong`, `+stack-diagram`) alongside `aquarium-dev-setup-global-inspection.v13` and `aquarium-dev-setup-inspection.v29`. For `--host claude`, `inspect_claude_skill_links()` enforces absolute symlinks under `$CLAUDE_CONFIG_DIR/skills/<name>` whenever a canonical skill is installed while classifying absent optional canonical skills (`use-dolgorae`, `use-haepari`, `use-herdr-zcode`, `use-haeryong`, `stack-diagram`) as `not_installed` without degrading `host_skill_links` only when absent from both roots (any stray Claude-side copy or broken/relative/wrong symlink still degrades `host_skill_links`). Repository setup (`dev-setup`, `inspect_tools.py --include-haeryong [--haeryong-profile <name>]`) runs bounded read-only Haeryong probes (`version --json`, `service status`, redacted `status --json`, and connected `projects list` / `sources status --project <id>` when a registered project matches with a valid ID, otherwise `sources.status: "not_registered"` when `repository_registered` is `false`, `"not_observed"` for `project_binding_unobserved`/`projects_not_observed`, or `"invalid_response"` for `invalid_project_id`) only when requested or evidenced; absent Haeryong stays `out_of_scope`, never missing, and setup never reads credentials, tokens, or Haeryong SQLite files directly. `dev-setup-bundle` keeps schema `aquarium.dev-setup-bundle/v2` while additively admitting `haeryong` and `stack-diagram` in tool lists (never MCP lists; `stack-diagram` selects global skill readiness and optional consumer `agents_guidance` routing only, with zero repository-local files). `aquarium-status` (`status_contract.py`) adds `haeryong` and `stack-diagram` as closed scoped-component tokens; this is a breaking contract requiring an approved managed `aquarium-status` runtime update before submitting new scoped `haeryong` or `stack-diagram` setup records.

Across workflows, [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md) restricts explicitly authorized `$use-haeryong` authoring to a closed allowlist of **8 workflow-owner skills** — Design (`new-project`, `new-feature`, `refactor` -> `plan`), Delivery (`task-handler`, `epic-handler`, `epic-squad` **Coordinator-only** -> `plan` / `result_report`), Diagnosis (`war-room` strictly post-Group -> `investigation`), and Validation (`epic-validator` -> `result_report`), plus explicit `decision_request` and `explanation` — excluding all delegated roles and all other Aquarium skills. Plan Mode permits zero Haeryong or `stack-diagram` writes (only bounded zero-write CLI probes and canonical skill existence checks). Authorized writes default to local unpublished drafts (`features.drafts`, `authoring open/submit/release`, `drafts replace`) under Haeryong's `ai.enabled: false` default; direct publication (`haeryong import` or draft Publish) requires separate explicit approval. `$stack-diagram` is non-blocking and falls back to self-contained inline SVG or locally pre-rendered static assets without transmitting private diagrams to external servers. Haeryong drafts, published versions, reader reviews, and notes remain user-owned library artifacts outside repository authority.

`v0.1.1+` live behavior — including `compatibility.json` `companion_skills` and `haeryong context refs --json` / `--context-ref` pass-through (used only when the connected daemon advertises `features.context_refs == true`) — remains explicitly **`unverified`** until `v0.1.1` is officially released; synthetic fake-binary checks never establish `v0.1.1+` qualification. Explicit non-goals: installing or pairing `Haeryong Companion.app`, configuring Tailscale Serve or sticky renderers, enabling Haeryong internal AI (`ai.enabled: true`, Codex `0.164.0`, `managed-generation`, or `authoring generate`), adding an MCP server, setting `AQUARIUM_CONTEXT` for Haeryong or defining a Haeryong-specific `§7.3` (Podway `v0.2.20` `XREFS` `--context-ref` and bounded ambient `AQUARIUM_CONTEXT` belong strictly to Podway/Commander workflows), integrating `v0.1.1-Unreleased` Gul cockpit Unix sockets or `/aquarium/v1/*`, and vendoring upstream skill files.

## Version inventory

[`aquarium:version`](../../plugins/aquarium/skills/version/SKILL.md) owns the
read-only inventory of the invoked plugin, supported CLIs and external skills.
Its helper returns `aquarium-version-report/v1` with an observation time and
17 component rows including `herdr-zcode` (`irootkernel/herdr-zcode`), `haeryong` (`irootkernel/haeryong`), and `stack-diagram` (`caru-ini/stack-diagram`) from official GitHub Releases, containing local evidence, official upstream metadata and a
comparison. Individual failures remain in the report; exit zero means report
completion, not universal probe success.

The helper uses native version commands without service, provider, workspace or
setup diagnosis. CLI paths identify the selected executable, not an attached
MCP server. Skill presence without explicit version metadata does not prove a
version. Inspection covers the active/requested host (`--host`), `host_companions`,
and the shared skill root `~/.agents/skills/` (including `~/.aquarium/backups/` and
`skill_shadowing` diagnostics); other host homes remain independent. The plugin row comes from the package containing the
invoked skill, never the separate status reporter receipt.

Default lookup reads official GitHub latest stable Release metadata without
Aquarium support-range filtering. Lora follows its stable-tag/main-ref policy;
Deslop reports its main commit as a source reference. Offline mode makes no
network requests. The report creates no persistent registry and authorizes no
installation or upgrade.

Version report failures include safe reason codes and available exit or HTTP
status, without raw command stderr or exception payloads. A latest-Release 404
triggers a public release-list check; only a complete list without published
stable releases establishes absence. Local filesystem inspection failures stay
in their component row. Package origin is labeled from the invocation context,
with an explicit unknown label when installation or source origin is unproven.
