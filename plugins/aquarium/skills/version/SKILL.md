---
name: version
description: "Report installed Aquarium plugin and supported tool versions alongside official GitHub latest stable releases. Do not use to install, upgrade, or mutate tools or inspect project setup history."
---

# Aquarium versions

Resolve this skill's directory and run:

```text
python3 -I <skill-directory>/scripts/inspect_versions.py
```

Before running, disclose the read-only official GitHub release, tag and commit
metadata requests. Invocation authorizes those reads for the catalogued sources;
it does not authorize downloads, installation, configuration or upgrades. For an
offline request, append `--offline`. The helper needs only Python's standard library
and does not require setup or the `aquarium-status` runtime.

Present the JSON result as a table with Component, Local version, GitHub latest
version and Comparison columns. Include the observation time, official source links
and local executable or skill paths. Keep individual failures visible while
reporting the remaining rows. Exit zero means a report was produced, not that every
probe succeeded. Show safe failure reason codes and any exit/HTTP status; do not
print raw exception text or command stderr. `no_release` with reason
`no_stable_release` means no published stable Release, including prerelease-only
repositories. Do not display an Aquarium supported-version column.

The local Aquarium row reports the manifest of the package containing this
invoked skill. Label it installed only when the host identifies this skill as
belonging to its installed plugin. For an explicit development-source invocation,
label the row Aquarium (source package). If neither origin is established, label
it Aquarium (package origin unknown). A .git directory or cache-like path alone
does not establish origin. Never select another cached package or a working
checkout as a substitute. `aquarium-status` reporter versions describe
that separately installed runtime's originating plugin, not the active plugin.

CLI rows describe the executable selected on PATH, not attached MCP servers or
running services. Skill rows intentionally use host-neutral skill-root scanning across the canonical shared skill root (`~/.agents/skills`, including `humanizer`, unified `humanize-korean`, and optional `stack-diagram`) plus active Codex home fallback for legacy migration visibility (`19`-component `aquarium-version-report/v1` contract; host-specific companion/symlink checks live in `$aquarium:dev-setup-global`). Missing version metadata (including `stack-diagram`, whose upstream `SKILL.md` declares no `version:` field) or ambiguous copies remain version-unverifiable. Do not infer a version from presence, modification time or the upstream latest release.

The Haeryong row runs `haeryong version --json` in a neutral directory and reads
`data.binary` from Haeryong's closed JSON envelope (`error: null`, non-empty
`request_id`, `data.target == "darwin/arm64"`). Binary-to-skill `data.skill_sha256`
pairing, archive double-checksum verification, and service status belong to
`$aquarium:dev-setup-global --component haeryong`.

In a neutral directory the Podway row runs
`podway --contract-generation 2 version --json` and validates the reported
tool name. Structured `version --identity --json`, paired-skill provenance
and readiness belong to the setup skills.

The herdr-zcode row uses `herdr-zcode --version --json` with a hardened environment
and reads stable release metadata from `irootkernel/herdr-zcode`. Show the
canonical launcher as `~/.local/bin/herdr-zcode` when selected and omit other
local paths for this row. Desktop, installation prerequisites, and skill
provenance belong to `$aquarium:dev-setup-global --component herdr-zcode`.

The herdr-core row prefers `hc` on PATH with `herdr-core` as fallback, runs
`--version`, and selects the newest canonical stable Git tag (`vX.Y.Z`) from
`herdrdev/herdr-core` (reporting `no_release` with reason `no_stable_release`
when none exists, with no commit fallback). Herdr Core installation and daemon
lifecycle remain upstream-owned.

The CodeGraph row delegates to `shared/probe_codegraph.py` with
`DO_NOT_TRACK=1` (`CODEGRAPH_TELEMETRY=0`) to run `codegraph version` from a
neutral directory and checks official GitHub releases from
`colbymchenry/codegraph`. CodeGraph is optional and never blocks workflow
readiness when absent.

GitHub latest means the official latest non-draft, non-prerelease Release, without
limiting it to Aquarium's supported release line. Lora uses its newest stable tag,
or a disclosed main commit when none exists. Deslop uses its upstream main commit.
Label commits as source references rather than versions and leave their comparison
unverifiable. Preserve prerelease and build identifiers; unequal non-stable local
versions remain comparison-unverifiable. Release absence, lookup failure and
offline/not-requested are separate states.

The [tool catalog](../../references/tool-catalog.md) owns official sources and
installation locations. This skill inventories versions; it does not assess live
health or compatibility, run setup diagnostics, read the setup ledger, invoke
providers, install tools, modify state, stage changes or publish anything. Route
requested upgrades through the host's plugin management for Aquarium and
`aquarium:dev-setup-global` for its owned tools. Herdr keeps its upstream setup
ownership.
