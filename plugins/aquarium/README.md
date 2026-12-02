# Aquarium

Aquarium connects AI agent fleets and engineering tools into governed, evidence-backed workflows for software design, documentation governance, task and epic delivery, independent validation, testing setup, and release management across Antigravity (AGY), Claude Code, Codex, and ZCode.

## Core Workflows

- **Design and Diagnosis**: Plan new projects (`new-project`), design features (`new-feature`), structure refactors (`refactor`), and investigate hard failures (`war-room`) with explicit review before modifying source code.
- **Delivery and Validation**: Execute tracked roadmap tasks (`task-handler`), sequential epics (`epic-handler`), collaborative squads (`epic-squad`), cold post-delivery audits (`epic-validator`), and roadmap-attributed commits (`task-commit`).
- **Review and Quality**: Run bounded report-only or embedded reviews through Mulgae (`mulgae-review`), Herdr (`herdr-review`, `herdr-review-repeat`), and multi-reviewer subagents (`subagent-review`).
- **Setup, Status, and Releases**: Prepare user-global tools (`dev-setup-global`), repository configuration (`dev-setup`), canonical documentation (`docs-setup`), common test contracts (`test-setup`), version checks (`version`), production status reporting (`status`), and governed releases (`release-handler`, `release-qa`).

## Installation

Install Aquarium through your host's native plugin manager from the single `irootkernel/aquarium` repository:

- **Antigravity (AGY)**: Install from the Partner Marketplace or a local `plugins/aquarium` package directory.
- **Claude Code**: Add the `irootkernel/aquarium` marketplace (`.claude-plugin/marketplace.json`) or install directly with `/plugin install aquarium --marketplace irootkernel/aquarium`.
- **Codex**: Add the `irootkernel/aquarium` marketplace (`.agents/plugins/marketplace.json`) and install `aquarium@root-kernel`.
- **ZCode**: Add the repository root catalog (`.claude-plugin/marketplace.json`) and install `aquarium@root-kernel`.

After installing or upgrading, review and trust Aquarium's roadmap commit-gate hook in your host settings so direct shell commits in roadmap repositories route through `task-commit`.

## Bundled References

- [Development contract](references/development-contract.md)
- [Workflow roles](references/workflow-roles.md)
- [Skill invocation gating](references/skill-invocation-gating.md)
- [Tool catalog](references/tool-catalog.md)
- [Python runtime setup](references/python-runtime.md)
