# Implementation Tips

This index owns **AS-IS** non-normative maintainer guidance for changing, verifying, and releasing Aquarium. Exact repository instructions (`AGENTS.md`) and executable authorities win if guidance conflicts.

## Guides

| Guide | Focus |
| --- | --- |
| [Changing skills](changing-skills.md) | Entrypoint ownership, `< 24,000`-byte budgets, 3-class gating, three-tier four-host runtime adapter, shared references, approvals, directory guidance, and cross-skill handoffs |
| [Changing Procedures](changing-procedures.md) | Podway v3 Base and Execution Group v1 graph ownership, versioning, adaptive maintenance, installation bytes, and compatibility matrix rules |
| [Changing inspectors](changing-inspectors.md) | Conservative local inspection, versioned schemas, `plugin_manifest.py`, host-scoped flags, bytecode hygiene (`-B`), and safe fixture testing |
| [Qualifying Herdr review](qualifying-herdr-review.md) | Target, reviewer, single `herdr-core` (`[C]` / `headless_noop`) lifecycle, Repeat consensus follow-up, recovery, legacy refusal, and peer-route evidence rules |
| [Testing and releasing](testing-and-releasing.md) | Change-to-check mapping, aggregate development gate, Full/Light release modes, and ordered publication verification |

## Starting Point

Follow [`AGENTS.md`](../../AGENTS.md) for repository behavior, ownership, approval, commit, and release rules, plus directory guides in [`plugins/AGENTS.md`](../../plugins/AGENTS.md), [`tests/AGENTS.md`](../../tests/AGENTS.md), and [`tests/vm/AGENTS.md`](../../tests/vm/AGENTS.md). Read the owning skill and every directly linked reference before modifying a workflow. Use [`TESTING.md`](../../TESTING.md) to select the narrowest authoritative test stage and understand its evidence boundary.

These guides explain established patterns. They do not authorize a mutation, commit, network action, provider call, release, or publication.
