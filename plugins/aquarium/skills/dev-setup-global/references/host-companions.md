# Host-Scoped Profiles, Companions, Symlinks, and MCP Configuration

Read this reference from [dev-setup-global](../SKILL.md) whenever diagnosing or configuring host-scoped companion plugins/skills (`host_companions`), AGY/Codex/Claude/ZCode MCP settings, Claude skill symlinks, sibling dot-directory shadowing, externalized backups, or multi-host Ouroboros integration.

## Host-Scoped Profiles (`--host`)

Run `python3 -I <skill-directory>/scripts/inspect_global_tools.py --host <agy|claude|codex|zcode>` (schema `aquarium-dev-setup-global-inspection.v12`). Always pass the active Coordinator's `--host` (since multi-host developer machines have multiple installed homes). When `--host` is omitted, the inspector deterministically resolves a single unambiguous host marker (`CODEX_HOME`, `CLAUDE_CONFIG_DIR`, or a single `HOME`-scoped directory) without leaking `ZCODE_STORAGE_DIR` or ambient session variables, and falls back to `codex` when zero or multiple host homes coexist.

Top-level `.v12` keys added alongside `tools`:

- `host`: active host profile (`agy`, `claude`, `codex`, or `zcode`).
- `host_companions`: host-scoped required companion list for the active host (never includes `aquarium` itself; `codex`, `claude`, and `zcode` initialize to `[]` using the extensible `{kind, id, source, pin, required_for}` schema). Checking or configuring one host never probes or mutates another host's companions.
- `skill_shadowing`: aggregated hidden sibling dot-directory collisions (`shadowed_by_sibling_dir`) detected across skill roots.
- `host_skill_links`: under `--host claude`, absolute symlink inspection for all `17` canonical trusted global skills under `$CLAUDE_CONFIG_DIR/skills/<name>` (`null` on non-Claude hosts).
- `host_hooks`: under `--host codex`, Codex `[features].hooks` readiness (`status`: `omitted`, `enabled`, `disabled`, `deprecated_key_only`, etc.; `null` on non-Codex hosts).
- `backup_roots`: externalized backup paths outside skill/plugin discovery roots (`~/.aquarium/backups/skills` and `~/.aquarium/backups/plugins`).

Keep `herdr-zcode` and `use-herdr-zcode` in the shared `tools["herdr-zcode"]` global set across all hosts; never move them into `host_companions.zcode`.

## AGY Required Companions (`host_companions.agy`)

1. **`agy-fast`** (`https://github.com/INK-Q/agy-fast`, plugin under `~/.gemini/config/plugins/agy-fast`):
   - Diagnosis checks `Node >= 20`, `agy plugin list --json`, `agy plugin validate --strict`, regular-file status and SHA-256 of user-owned `rules/AGENTS.local.md` (without printing its contents), and tree SHA-256 excluding `rules/AGENTS.local.md`. Release lookup against GitHub `releases/latest` is opt-in (offline by default).
   - Before any approved update or reinstall: verify `rules/AGENTS.local.md` is a regular non-symlink file, record its SHA-256, back up the prior plugin and `rules/AGENTS.local.md` outside `~/.gemini/config/plugins/` under `~/.aquarium/backups/plugins/`, install the pinned release tree (never `curl ... | sh` or unpinned `main`), restore `rules/AGENTS.local.md`, and fail closed if post-restore SHA-256 differs.
2. **`gemini-frontend-design`** (`https://github.com/google-gemini/demolab/tree/main/skills/gemini-frontend-design`):
   - Inspect `demolab` plugin state via `agy plugin list --json` (`enabled != false` means active; explicit `enabled: false` means disabled) alongside standalone paths (`~/.gemini/config/skills/gemini-frontend-design`, `~/.agents/skills/gemini-frontend-design`, and `~/.gemini/antigravity-cli/skills/gemini-frontend-design`).
   - State matrix:
     - `demolab` enabled + no standalone -> `satisfied_via_plugin` (`satisfied_via_plugin: "demolab"`, zero duplicate copy).
     - `demolab` enabled + standalone present -> `degraded` (`reason: "duplicate_with_plugin"`; offer backed-up standalone removal).
     - `demolab` disabled -> `degraded` (`reason: "disabled_plugin_conflict"`).
     - `demolab` absent + standalone in `~/.agents/skills/` -> `degraded` (`reason: "cross_host_skill_leak"`; relocate into AGY-scoped `~/.gemini/config/skills/gemini-frontend-design`).
     - `demolab` absent + standalone absent -> `missing`; install pinned `skills/gemini-frontend-design` verified via `inspect_skill_inventory.py` into `~/.gemini/config/skills/gemini-frontend-design` so it stays hidden from Codex, Claude Code, and ZCode.

## Externalized Backups and `shadowed_by_sibling_dir`

- Never store `.backup-*` directories inside `~/.agents/skills/`, `~/.gemini/config/skills/`, `$CLAUDE_CONFIG_DIR/skills/`, `~/.zcode/skills/`, or `~/.gemini/config/plugins/`. AGY scans dot-prefixed sibling directories alphabetically and shadows active skills.
- Store approved backups under `~/.aquarium/backups/skills/` and `~/.aquarium/backups/plugins/` (or another explicit user-chosen path outside all skill/plugin roots).
- Every skill scanner checks sibling hidden directories (`.*`) with `O_NOFOLLOW` symlink safety for `SKILL.md` frontmatter `name:` collisions and degrades matching skills with `shadowed_by_sibling_dir`. Non-colliding hidden directories such as `.system` are ignored.

## Unified `humanize-korean` and 17 Claude Absolute Symlinks

- `humanize-korean` (`im-not-ai`) now lives in the `17` canonical trusted global skills at `~/.agents/skills/humanize-korean` (shared by AGY, Codex, and ZCode). Legacy copies under `$CODEX_HOME/skills/humanize-korean` are flagged as degraded/legacy migration candidates (or duplicate when both exist) for backed-up migration.
- Claude Code does not read `~/.agents/skills/`. Under `--host claude`, all `17` canonical trusted global skills (`use-sanho`, `use-dolgorae`, `use-mulgae`, `use-herdr-zcode`, `use-gaori`, `use-gaori-status`, `use-sorage`, `start-exchange`, `join-exchange`, `use-podway`, `create-podway-procedure`, `use-haepari`, `lore-commits`, `lore-query`, `deslop`, `humanizer`, `humanize-korean`) require **absolute** per-skill symlinks `$CLAUDE_CONFIG_DIR/skills/<name>` -> `~/.agents/skills/<name>` (where `CLAUDE_CONFIG_DIR` defaults to `~/.claude`).
- Relative symlink targets (`../../.agents/skills/<name>`) break when `CLAUDE_CONFIG_DIR != ~/.claude` and are reported as `relative_symlink`. Non-symlink copies (including `deslop`, `lore-commits`, `lore-query`), broken symlinks, and wrong targets are classified independently and migrated via `~/.aquarium/backups/skills/` only after approval.

## Host-Specific MCP, Codex `[features].hooks`, and Ouroboros

- **AGY MCP (`~/.gemini/config/mcp_config.json` and optional workspace `.agents/mcp_config.json`):** Parse and update JSON while preserving host-owned `$typeName` fields. Require lazy-loading (`mulgae` `timeoutSeconds >= 7501` with `HAEPARI_HOME` propagation, `gaori` `timeoutSeconds >= 1800` or `-1`, `sorage` 59 tools mandatory lazy-load). Use `.agents/mcp_config.json` only when repository-local `cwd` binding is needed for `mulgae`/`gaori`.
- **Codex MCP and Hooks (`$CODEX_HOME/config.toml`):** Preserve `7501s` `mulgae` and `3600s` `gaori` settings. Inspect `[features].hooks` (preferring it over deprecated `[features].codex_hooks`) and distinguish omitted (unset) from explicit `false` vs `true`.
- **Ouroboros across hosts (`inspect_ouroboros.py`):** Under `--host codex`, preserve full Codex home rules/skills/`ooo codex doctor`/MCP checks. Under `--host agy|claude|zcode`, verify `ooo` CLI and host MCP registration for `uvx --from 'ouroboros-ai[mcp]' ouroboros mcp serve` without false-failing on missing `codex` CLI or `~/.codex`, check for duplicate Claude MCP server signatures, and emit a non-fatal compatibility warning when `~/.ouroboros/config.yaml` uses AGY (`supports_llm=False`) or shared multi-host config.
