# Aquarium

Aquarium connects AI agent fleets and engineering tools into governed, evidence-backed workflows for software design, documentation governance, task and epic delivery, independent validation, testing setup, and release management across Antigravity (AGY), Claude Code, Codex, and ZCode.

## Core Workflows

- **Design and Diagnosis**: Plan new projects (`new-project`), design features (`new-feature`), structure refactors (`refactor`), and investigate hard failures (`war-room`) with explicit review before modifying source code.
- **Delivery and Validation**: Execute tracked roadmap tasks (`task-handler`), sequential epics (`epic-handler`), collaborative squads (`epic-squad`), cold post-delivery audits (`epic-validator`), and roadmap-attributed commits (`task-commit`).
- **Cross-Project Initiatives**: Coordinate multi-repository Initiatives (`initiative-commander`, Class 1 explicit-only; 34 bundled skills total) across Git repositories using an isolated non-Git Podway `DIRWS` workspace (`~/.aquarium/initiative_podways/`), `XREFS` child correlation, nested Herdr supervision, and Tier-1/Tier-2 verification gates while keeping each repository in charge of its own roadmap and commits.
- **Review and Quality**: Run bounded report-only or embedded reviews through Mulgae (`mulgae-review`), Herdr (`herdr-review`, `herdr-review-repeat`), and multi-reviewer subagents (`subagent-review`).
- **Setup, Status, and Releases**: Prepare user-global tools (`dev-setup-global`), repository configuration (`dev-setup`), canonical documentation (`docs-setup`), common test contracts (`test-setup`), version checks (`version`), production status reporting (`status`), and governed releases (`release-handler`, `release-qa`).
- **Ecosystem Tool Adoption**: Adopt newly released versions of Aquarium's 9 ecosystem tools into `irootkernel/aquarium` (`tool-adoption`, Class 1 explicit-only) via fail-closed source-repository admission, read-only AST/budget/diff audits, and Podway v3 delivery.

## Installation

Install Aquarium from `irootkernel/aquarium` using your host's CLI:

- **Antigravity (AGY)** (local checkout / unpacked `.zip`, or Partner Marketplace once published):
  `git clone https://github.com/irootkernel/aquarium.git && agy plugin install ./aquarium/plugins/aquarium`
  (or `agy plugin install aquarium@antigravity-plugins-partners`)
- **Claude Code**:
  `claude plugin marketplace add irootkernel/aquarium && claude plugin install aquarium@root-kernel`
- **Codex**:
  `codex plugin marketplace add irootkernel/aquarium --ref main && codex plugin add aquarium@root-kernel`
  (restart Codex and trust `hosts/codex/hooks.json` in `/hooks`)
- **ZCode**:
  `git clone https://github.com/irootkernel/aquarium.git && zcode plugins marketplace add ./aquarium && zcode plugins install aquarium@root-kernel`
  (installed marketplace plugins run `hosts/zcode/hooks.json` directly without `workspace-hook-trust-v1.json`; `zcode hooks trust` manages workspace hooks in `.zcode/config.json` / `zcode.json`)

After installing (1) open a new session (and trust `/hooks` on Codex), (2) run `$aquarium:dev-setup-global` once for user-global tools, companions, and MCP configuration, and (3) run `$aquarium:setup` (or `$aquarium:dev-setup`) inside each repository. If migrating from an older `aquarium-for-*` package or manual `v0.1.23` AGY install, uninstall the old package first as described in the repository README.

## Bundled References

- [Development contract](references/development-contract.md)
- [Workflow roles](references/workflow-roles.md)
- [Skill invocation gating](references/skill-invocation-gating.md)
- [Tool catalog](references/tool-catalog.md)
- [Python runtime setup](references/python-runtime.md)
- [Initiative Commander](skills/initiative-commander/SKILL.md)
