# Gaori v0.2.x I4 Observation Dual-Read Dossier

## Authority, status, and non-authority statement

The sole consumer is [`EPIC-055`](../roadmap/README.md#epic-055-adopt-gaori-v02x-i4-observation-dual-read-across-four-hosts). [The canonical roadmap](../roadmap/README.md) alone owns Epic and Task identity, ordering, dependencies, and lifecycle status. This temporary execution SOT owns detailed scope, locked producer contracts, task checklists, exclusions, and verification gates under [Epic Execution SOT](../../plugins/aquarium/references/epic-execution-sot.md).

**Status:** `Planned / Ready for Execution` (`Target Release: v0.1.24`).

**Non-authority statement:** This dossier grants zero authority for Git pushes, release tags, GitHub Releases, host plugin installations, host configuration edits, or modifications to other repositories.

## Goal and upstream contract

Prepare the unified single-repository four-host **Aquarium** plugin (**AGY, Claude Code, Codex, and ZCode**) to consume **Gaori** read-only `--json` outputs across both currently released flat shapes (`v0.1.20` and Stage 1 `v0.1.21`) and the upcoming Stage 2 `v0.2.0` (`v0.2.x`) Aquarium Interface Set v1 Rev 1.5.0 I4 observation envelope cutover (`OBSRV-006`).

This update satisfies Gaori's D3 consumer-first cutover gate on `irootkernel/aquarium` ahead of `v0.1.24` (`EPIC-053`) while remaining **purely additive and 100% backward-compatible** with released `gaori v0.1.20` (no breaking inspector schema bump beyond `.v13`/`.v29`, no breaking host/skill changes). It supersedes deprecated `aquarium-for-claude` (`EPIC-052`/`EPIC-053`), with legacy `aquarium-for-{claude,glm,grok}` retirement sequenced in `EPIC-053` `TASK-257`.

- **Upstream initiative & handoff:** `INIT-03: Workflows and Checks` (`irootkernel/gul` `2f75708`, Sorage Handoff `5d1ada31-f051-4cf7-b7af-2f9daaf6a99f`, rev 1).
- **Locked producer contract:** `irootkernel/gaori` `ADR-0025` (`ded736c`) and Stage 1 delivery `OBSRV-001`..`OBSRV-005` (`bc7370b`).

### Locked 9 `gaori.<document>/v1` envelope schemas (`ADR-0025`)

| `command` | `schema` | `target` | `remote` | `local_flags` | `local_effects` | First envelope |
| --- | --- | --- | --- | --- | --- | --- |
| `config check` | `gaori.config-check/v1` | `repo` | `true` | `--config`, `--sample` | — | `OBSRV-006` (`v0.2.0`) |
| `excerpt` | `gaori.excerpt/v1` | `repo` | `true` | `--summary` | `lock` | `OBSRV-004` run-addressed / `OBSRV-006` legacy path |
| `parsers catalog` | `gaori.parsers-catalog/v1` | `none` | `true` | — | — | `OBSRV-006` (`v0.2.0`) |
| `parsers detect` | `gaori.parsers-detect/v1` | `repo` | `false` | — | — | `OBSRV-006` (`v0.2.0`) |
| `parsers list` | `gaori.parsers-list/v1` | `none` | `true` | — | — | `OBSRV-006` (`v0.2.0`) |
| `runs estimate` | `gaori.runs-estimate/v1` | `repo` | `true` | `--config` | — | `OBSRV-006` (`v0.2.0`) |
| `runs list` | `gaori.runs-list/v1` | `repo` | `true` | — | `lock` | `OBSRV-006` (`v0.2.0`) |
| `runs show` | `gaori.runs-show/v1` | `repo` | `true` | — | `lock` | `OBSRV-004` (`v0.1.21`) |
| `runs stats` | `gaori.runs-stats/v1` | `repo` | `true` | `--config` | — | `OBSRV-006` (`v0.2.0`) |

### Mandatory dual-read & fail-closed rules (D2, D3, D8, D51, R1-07)

1. **Exact-schema-value envelope selection (R1-07):** Select the I4 envelope decoder **only** when the top-level `"schema"` value equals the exact registered `gaori.<document>/v1` identifier for that command (`{schema, tool_version, source: {revision}, data}`, plus `page: {next_cursor}` for `runs list`). **Never** select the envelope merely because a top-level `"schema"` key is present: released flat `runs stats` (`"gaori-command-stats.v1"`) and `runs estimate` (`"gaori-command-estimate.v1"`) already have a top-level `"schema"` key, and preserve those identifiers inside `data.schema` once enveloped (`parsers catalog` keeps `data.schema_version: "gaori-parser-catalog.v1"`, `config check` keeps integer `data.schema_version`).
2. **Flat decoder fallback:** When top-level `"schema"` is absent or equals a known released flat identifier (`"gaori-command-stats.v1"` / `"gaori-command-estimate.v1"`), decode the flat document.
3. **Fail-closed on unknown schema or `gaori.error/v1`:** Any unrecognized top-level `"schema"` value (including an unknown major such as `gaori.config-check/v2` or a wrong command schema) or a nonzero stdout `{schema: "gaori.error/v1", tool_version, error: {code, retryable}}` document must fail closed without misparsing.
4. **Handshake & version line:** `gaori version --json` retains `name` and single-`v` `version` while additively exposing `read_schemas[]` and the 14-code static `errors[]` table (`publish_in_progress` is the sole `retryable: true` entry). Supported release line widens to stable `v0.1.20+` (`v0.1.x`) through `v0.2.x` (rejecting `< v0.1.20`, `v0.3+`, prereleases, and malformed strings).
5. **Unchanged non-I4 surfaces:** `gaori run --json`, `summarize --json`, `rules ...`, `clean`, `mcp`, and all MCP tool outputs remain outside I4. `runs list` at `v0.2.0` cutover defaults to 20, caps at 50, rejects `--limit 0` (exit 2), and adds keyset `--cursor`.

## Task breakdown (`TASK-265`–`TASK-267`)

### TASK-265: Widen Gaori version admission and implement R1-07 dual-read in inspectors and compatibility harness

- [ ] Widen `supported_gaori_version` in `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py` (shared with `inspect_global_tools.py`) to accept stable `v0.1.20+` (`v0.1.x`, patch `>= 20`) and `v0.2.x` across `--host agy|claude|codex|zcode`, while rejecting `< v0.1.20`, `v0.3+`, prereleases, and malformed strings, keeping `.v13`/`.v29` schemas backward-compatible.
- [ ] Audit `inspect_tools.py`, `inspect_global_tools.py`, `inspect_versions.py`, and `inspect_testing.py` for Gaori CLI JSON parsing (ensuring `version --json` handles additive `read_schemas`/`errors` and any Gaori read-only JSON consumers apply exact-schema-value dual-read decoding).
- [ ] Upgrade `tests/verify_gaori_compatibility.py` and `tests/unit/test_verify_gaori_compatibility_unit.py` with exact-schema-value dual-read decoding across all 9 locked `gaori.<document>/v1` schemas, released flat shapes (`gaori-command-stats.v1`, `gaori-command-estimate.v1`), `gaori.error/v1` stdout errors, and unknown-major fail-closed checks.
- [ ] Expand unit and integration tests (`tests/test_inspect_tools.py`, `tests/test_inspect_global_tools.py`, `tests/test_inspect_testing.py`, `tests/unit/test_version_inspection_unit.py`, `tests/unit/test_host_profiles_and_companions_unit.py`) across all four `--host` modes (`agy`, `claude`, `codex`, `zcode`), including synthetic `v0.2.0` enveloped fixtures and live isolated `gaori-v0.1.20` and `gaori-obsrv005` (`v0.1.21`) compatibility checks.
- [ ] Pass full `make test`, `GAORI_BIN=/tmp/init03-isolated-bins/gaori-v0.1.20 make test-gaori-compat`, and `GAORI_BIN=/tmp/init03-isolated-bins/gaori-obsrv005 make test-gaori-compat`.

### TASK-266: Synchronize four-host Gaori references, skills, and canonical documentation

- [ ] Complete repository-wide Gaori reference audit across:
  - `plugins/aquarium/references/tool-catalog.md` (`## Gaori`: `v0.1.20+` through `v0.2.x` release line, `version --json` `read_schemas`/`errors`, exact-schema-value dual-read rules for all 9 commands, `gaori.error/v1`, `v0.2.0` `runs list` bounds/`--limit 0`, unchanged non-I4 surfaces);
  - `plugins/aquarium/references/gaori-integration.md` (I4 observation envelope dual-read boundary, R1-07 exact-schema-value selection, `gaori.error/v1` fail-closed handling, paired-skill delegation, unchanged `run`/MCP authority);
  - `plugins/aquarium/skills/test-setup/SKILL.md` and `plugins/aquarium/skills/test-setup/references/profiles.md` (dual-read `parsers list` / `parsers catalog`, keeping every skill body `< 24,000` decimal bytes);
  - `plugins/aquarium/hosts/claude/adapter.md`, `plugins/aquarium/skills/dev-setup-global/references/host-companions.md`, `plugins/aquarium/skills/dev-setup/references/agents-guidance.md`, `plugins/aquarium/skills/dev-setup/references/component-configuration.md`;
  - Canonical docs where Gaori version line or CLI JSON contracts appear (`docs/specs/tool-integrations.md`, `docs/specs/local-interfaces.md`, `docs/specs/safety-and-evidence.md`, `docs/architecture/` if affected).
- [ ] Apply `$humanizer` once to updated English prose sections while preserving facts, identifiers, links, and tables.
- [ ] Pass `make test`, `inspect_docs.py`, `ruby tests/validate.rb` (confirming all 4 manifests and every skill body `< 24,000` decimal bytes), and `git --no-pager diff --check`.

### TASK-267: Record `CHANGELOG.md` Unreleased entry, qualify end-to-end, complete Handoff, and close `EPIC-055`

- [ ] Add a concise additive `EPIC-055` entry under `## v0.1.24 - Unreleased` in `CHANGELOG.md` (preserving all released sections byte-for-byte; leaving full semantic reconciliation to `EPIC-053` `TASK-255`), and add any minimal factual cross-reference to `docs/todo/TODO-RELEASE-V0.1.24.md` if needed without altering `EPIC-053`'s `Planned` status.
- [ ] Run final full `make test`, `GAORI_BIN=/tmp/init03-isolated-bins/gaori-v0.1.20 make test-gaori-compat`, `GAORI_BIN=/tmp/init03-isolated-bins/gaori-obsrv005 make test-gaori-compat`, and `git --no-pager diff --check`.
- [ ] Report verified completion on Sorage Handoff `5d1ada31-f051-4cf7-b7af-2f9daaf6a99f` (`sorage processing complete`).
- [ ] Promote Canonical Outcomes in `docs/roadmap/README.md`, remove this dossier's entry from `docs/todo/README.md`, delete `docs/todo/TODO-GAORI-DUAL-READ.md`, and mark `EPIC-055` `Completed`.

## Exclusions and safety boundaries

- Purely additive and backward-compatible with `gaori v0.1.20` (`v0.1.x`); do not bump `.v13`/`.v29` inspector schemas or modify bundled Podway `v3` assets.
- Do not modify host configs, `~/.agents/skills/`, installed plugins, or sibling repositories.
- Do not run UTM VM suites (no host-install or breaking migration change is introduced; `EPIC-053` `TASK-256` already runs final `release-acceptance` + `four-host-qualification` for `v0.1.24`). Note live `gaori v0.2.0` (`OBSRV-006`) binary verification as pending until Gaori cuts over in Phase 2B-2b (cross-verified immediately after `OBSRV-006` lands).
- Do not push, tag, or publish a release.
