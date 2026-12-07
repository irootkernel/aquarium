---
name: tool-adoption
description: "Adopt a released Aquarium ecosystem tool version into Aquarium via fail-closed repo admission, read-only AST/budget/diff audits, and Podway v3 delivery. Use only when explicitly invoked as $aquarium:tool-adoption."
disable-model-invocation: true
---

# Aquarium Ecosystem Tool Adoption

Read [commit-attribution.md](../../references/commit-attribution.md) and [skill-invocation-gating.md](../../references/skill-invocation-gating.md) before acting.

Use `$aquarium:tool-adoption` only inside the `irootkernel/aquarium` source repository to adopt newly released versions of the closed 9 Aquarium ecosystem tools (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`).

## Stage 0: Fail-Closed Repository Admission

Before any edit, Podway session change, or commit, verify the canonical Git root contains all four host manifests (`plugins/aquarium/.{antigravity,claude,codex,zcode}-plugin/plugin.json`), `docs/roadmap/README.md`, and `plugins/aquarium/skills/dev-setup/scripts/inspect_tools.py`, and validate `<tool>` against the closed 9-tool list above (profiles in [tool-catalog.md](../../references/tool-catalog.md)). On any non-Aquarium repository or unsupported tool, exit immediately with zero writes.

## Modes

- `execute` (default): Stage 0 admission, Stage 1 intake + baseline audit + Roadmap/Dossier registration commit + Design finalization, then Stage 2 separate Delivery approval and role-based delivery.
- `plan-only`: Strictly zero-write intake and baseline audit returning the proposed Tier/Breaking classification and Roadmap/Dossier outline.
- `register-only`: Stage 0 + Stage 1 through Roadmap/Dossier registration commit and Design finalization, stopping before Delivery.
- `audit-only`: Strictly zero-write run of the bundled auditor (`baseline` or `post-change`).
- `resume`: Continue an already-registered adoption Epic/Task and Dossier without duplicating registration.

## Bundled Read-Only Auditor

Run the stdlib-only auditor without writing files or bytecode:

```sh
python3 -I -B <auditor-script> \
  --repository <repo-root> \
  --tool <podway|mulgae|gaori|sorage|sanho|dolgorae|haepari|haeryong|herdr-zcode> \
  --mode <baseline|post-change>
```

Prefer checkout-local `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` when present and verified; otherwise fall back to [audit_tool_adoption.py](scripts/audit_tool_adoption.py) in `<skill-directory>` and record `auditor_origin`.

## Delegated Stage 1 and Stage 2 Handoffs

Follow the direct-read handoff contract in [skill-invocation-gating.md](../../references/skill-invocation-gating.md):

- Stage 1 registration uses [new-feature](../new-feature/SKILL.md) and [task-commit](../task-commit/SKILL.md).
- Stage 2 delivery requires separate explicit approval after Stage 1 Design finalization and routes to [epic-handler](../epic-handler/SKILL.md) (default for multi-Task Epics), [epic-squad](../epic-squad/SKILL.md) (explicit opt-in), or [task-handler](../task-handler/SKILL.md) (single `EPIC-000` Task).
