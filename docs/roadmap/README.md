# Aquarium Roadmap

This file alone owns Aquarium's adopted epic and task identity, ordering, dependencies, lifecycle vocabulary, and current delivery status. Linked work dossiers own detailed scope and acceptance criteria without becoming a second lifecycle authority.

## Identity Contract

- Epic IDs match `EPIC-[0-9]{3,}` and task IDs match `TASK-[0-9]{3,}`.
- Epic and task sequences are independent and monotonic in this roadmap namespace, including archives and migration records.
- Task numbering never restarts per epic, and no number is reused after deletion, deferral, completion, archival, or migration.
- IDs do not encode execution order; the task table and explicit dependencies define order.
- New IDs use the greatest number ever observed for the same kind in this namespace plus one.
- `EPIC-000` is the reserved standing home for independent tasks; it is outside the numbered delivery-epic sequence.

## Lifecycle

| Status | Meaning |
| --- | --- |
| Planned | Adopted but implementation has not started |
| In Progress | Implementation is active |
| In Review | Implementation is complete and acceptance evidence is under review |
| Completed | The work unit passed its explicit acceptance and closeout |
| Deferred | Adopted work is intentionally postponed with a re-entry condition |
| Cancelled | Adopted work is withdrawn; its ID and decision remain recorded, but completion is no longer required |
| Blocked | Progress cannot continue until a named condition changes |

Epic status is independent of child task status. Completing every child does not complete an epic without explicit epic acceptance.
`EPIC-000` stays `In Progress` and is never closed. Each member task has its own acceptance and lifecycle.

## v0.1.23 release prerequisite

Aquarium v0.1.23 must not be released until `aquarium-dev` retirement is complete and verified under EPIC-033. The [repository release policy](../ops/release-policy.md) applies this condition to both full and light releases. Completion requires all of the following:

- Every actual consumer, including Aquarium, has removed its channel-specific integration and detached its owned hooks and development services, or verified their absence.
- The v0.1.23 candidate removes the common manager, launcher, MCP declaration, development-channel setup/status consumers and obsolete producer interfaces. Supported build, test and ordinary tool workflows work without the channel.
- Separately approved shared host cleanup is complete, including final `~/.aquarium-dev/` removal, with no remaining workers, queued requests, generation leases, services or live references that need the channel or its recovery material.
- EPIC-033's required installed, upgrade, recovery and cleanup checks, independent validation, actual overall acceptance and closeout are complete. Its existing EPIC-031 and EPIC-032 prerequisites remain in force.

Preserve production state, supported binaries and skills, active account homes, historical release notes and completed work evidence. Source deletion, individual producer returns and passing tests alone do not satisfy this prerequisite. These are required outcomes, not claims of completed implementation or authority to change host state.

### Installed host transition

The previous released Aquarium installation is itself a consumer. Before final host cleanup, TASK-100 must identify and rehearse in the dedicated VM a supported native transition that stops and disables its aquarium-dev MCP launch path while preserving access to released skills and tools and normal setup/status behavior without the channel. TASK-101 executes that exact transition under separate host approval before removing the shared launcher and runtime. Do not patch installed plugin caches or install an unreleased candidate on the host.

Unchanged files in the previous released package may retain legacy declarations only when their channel activation is verifiably disabled. That temporary package state must cause no missing-command errors or implicit channel reinstall in supported host workflows, and the VM must verify its subsequent upgrade to the candidate. Active references receive no exemption. If the native transition or its verification is unavailable, preserve the runtime and keep retirement and v0.1.23 blocked until a supported plan is approved.

### Release evidence applicability

At release readiness, require EPIC-033 to be `Completed` with readable Canonical Outcomes in the exact release candidate. Resolve its accepted source commit and actual closeout commit from the retained acceptance and Git history; both must be ancestors of, or equal to, the release candidate. Carry their references and the original host-cleanup observation in the release evidence under the existing evidence-residency contract.

Inspect the changes from the accepted source through closeout and CHANGELOG settlement to the release candidate. Closeout and documentation-only settlement may reuse retirement acceptance when they leave retired surfaces and their consumers unaffected. Changes affecting retirement require renewed verification of the affected behavior against the current candidate; reintroduced channel dependencies keep the release blocked. Confirm at readiness through read-only native evidence that the recorded host retirement still holds. A changed Git SHA alone does not require deleting host state again.

This rule establishes retirement-evidence applicability only. The release's SHA-bound compatibility results, light-mode confirmation, exact-candidate installed VM result and final distribution-identity checks retain their own requirements; this rule transfers or waives none of them.

## Epic Summary

| Epic | Title | Status |
| --- | --- | --- |
| EPIC-000 | Independent tasks | In Progress |
| EPIC-001 | Adopt Podway v0.2.6 | Completed |
| EPIC-002 | Build the Aquarium development environment | Cancelled |
| EPIC-003 | Activate Dolgorae-backed Reviews | Completed |
| EPIC-004 | Release Aquarium v0.1.12 | Completed |
| EPIC-005 | Adopt Dolgorae v0.1.0 | Completed |
| EPIC-006 | Adopt Podway v0.2.7 | Completed |
| EPIC-007 | Adopt upstream document humanizers | Completed |
| EPIC-008 | Adopt Podway v0.2.8 | Completed |
| EPIC-009 | Adopt Sorage v0.1.x | Completed |
| EPIC-010 | Separate global and repository development setup | Completed |
| EPIC-011 | Harden release QA confirmation integrity | Completed |
| EPIC-012 | Modernize Aquarium Skills for GPT-6 Astra | Cancelled |
| EPIC-013 | Record and report production setup status | Completed |
| EPIC-014 | Align Procedure contracts and bound Low-finding convergence | Completed |
| EPIC-015 | Add intent-aware review and disable Independent Review temporarily | Completed |
| EPIC-016 | Add selectable workflow review routing | Completed |
| EPIC-017 | Add Web Pro Review | Cancelled |
| EPIC-018 | Correct Aquarium workflow and integration contracts | Completed |
| EPIC-019 | Adopt Haepari VM verification for Aquarium | Completed |
| EPIC-020 | Migrate Orca review to Herdr | Completed |
| EPIC-021 | Adopt supervised agent orchestration | Completed |
| EPIC-022 | Adopt Podway v0.2.14 | Completed |
| EPIC-023 | Adopt Mulgae v0.1.25 | Completed |
| EPIC-024 | Restore native agent workflows and add manual VM release acceptance | Completed |
| EPIC-025 | Align review strategies with delivery goals | Completed |
| EPIC-026 | ADAPT: Goal-adaptive Procedure orchestration | Completed |
| EPIC-027 | Add native Epic Squad collaboration | Completed |
| EPIC-028 | Extend Epic Squad with Herdr and mixed collaboration | Completed |
| EPIC-029 | Add directory AGENTS.md documentation indexes | Completed |
| EPIC-030 | Unify Aquarium delivery across five agent hosts | Cancelled |
| EPIC-031 | Adopt Coordinator, Evaluator and Executor roles in release workflows | Completed |
| EPIC-032 | Adopt Haepari across integrated tools | Completed |
| EPIC-033 | Qualify the combined environment and retire the development channel | Completed |
| EPIC-034 | Adopt Podway v0.2.15 and contract generation 2 | Completed |
| EPIC-035 | Adopt Sorage v0.1.4 | Completed |
| EPIC-036 | Adopt Mulgae v0.1.26 | Completed |
| EPIC-037 | Adopt Podway v0.2.17 | Completed |
| EPIC-042 | Establish shared role-aware execution foundations | Completed |
| EPIC-043 | Adopt common Epic Procedures and native Handler execution | Completed |
| EPIC-044 | Integrate Channel-backed Epic Squad collaboration | Completed |
| EPIC-045 | Adopt common Release Procedures and Release Squad | Planned |
| EPIC-046 | Improve Podway orchestration across Task, Validation, Design and Diagnosis workflows | Planned |
| EPIC-047 | Standardize project setup and test interfaces | Completed |
| EPIC-048 | Adopt Mulgae v0.1.28 and herdr-zcode global support | Completed |
| EPIC-049 | Support Herdr TUI and Core runtimes across review and Squad | Completed |
| EPIC-050 | Adopt Podway v0.2.19 (Procedure v3 and Execution Group v1) | Completed |
| EPIC-051 | Adopt Sorage v0.1.6 and redesign Channel and Exchange collaboration | Completed |
| EPIC-052 | Unify Aquarium across AGY, Claude Code, Codex, and ZCode | Completed |
| EPIC-053 | Release Aquarium v0.1.24 and Retire Legacy aquarium-for-* Repositories | Planned |
| EPIC-054 | Adopt Haeryong v0.1.x and stack-diagram authoring integration | Completed |
| EPIC-055 | Adopt Gaori v0.2.x I4 observation dual-read across four hosts | Completed |
| EPIC-056 | Add `$aquarium:tool-adoption` skill for Aquarium ecosystem tool releases | Completed |
| EPIC-057 | Establish Unified Four-Host Runtime Adapter and Align epic-handler and epic-squad | Completed |
| EPIC-058 | Adopt Podway v0.2.20 (Store 18, XREFS, and DIRWS Standalone Directory Workspaces) | Completed |
| EPIC-059 | Implement Auto-Dossier Creation, Independent Review, and Commit Podway v3 Workflow | Planned |
| EPIC-060 | Add initiative-commander Skill and Cross-Project Initiative Governance | Planned |

## EPIC-000: Independent Tasks

**Status:** `In Progress`

`EPIC-000` groups tasks with independent scope and acceptance. Its status stays `In Progress` even when every current task is complete. Use task workflows for its members; do not run epic-wide execution, validation, or closeout. Link any detailed scope from the task row and settle that task's dossier at task closeout.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-076 | Implement target-specific bundle setup intent | Replace bundle v1 with v2 MCP scope lists, Sorage Project slug, and Mulgae artist intent; route and verify the selected setup scopes. [Bundle manifest](../../plugins/aquarium/skills/dev-setup-bundle/references/manifest.md). | Completed | TASK-037 |
| TASK-103 | Use worktree observation for Podway session admission | Replace routine global readiness polling with worktree observation while keeping setup diagnostics and session safeguards. [Podway integration](../../plugins/aquarium/references/podway-integration.md). | Completed | — |
| TASK-104 | Adopt Sanho v0.2.9 | Raise the supported release floor and align setup with the release-matched CLI, skill, diagnostics, and build prerequisites. [Tool catalog](../../plugins/aquarium/references/tool-catalog.md#sanho). | Completed | External Sanho v0.2.9 release |
| TASK-105 | Adopt Sorage v0.1.2 | Raise the release floor, route explicit Project Memo requests through the paired skill, align Project commands, and protect the format-1 upgrade before native diagnosis. [Tool catalog](../../plugins/aquarium/references/tool-catalog.md#sorage). | Completed | External Sorage v0.1.2 release |

## EPIC-001: Adopt Podway v0.2.6

**Status:** `Completed`

Adopt the released Podway v0.2.6 runtime contract, preset-informed canonical Procedures, preserved local Procedure customization, exact official-artifact qualification, and complete predecessor-acceptance validation.

Podway owns its v0.2.6 implementation, release QA, distribution gate, and publication. Aquarium may consume that result only after it obtains the exact Podway release commit and independently verifies the official artifact; an Aquarium consumer claim alone cannot complete the dependency.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [Local interfaces](../specs/local-interfaces.md), [Changing Procedures](../implementation-tips/changing-procedures.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-016 | Align the Podway v0.2.6 runtime contract | Adopt the released observation, lifecycle, evidence-read, skill, and daemon-readiness interfaces. | Completed | External Podway v0.2.6 release |
| TASK-017 | Reauthor the delivery Procedures | Rebuild the task, goal, and validation Procedures from the applicable v0.2.6 preset patterns. | Completed | TASK-016 |
| TASK-018 | Reauthor the analysis Procedures | Rebuild the design and war-room Procedures from the applicable v0.2.6 analysis and bug-fix patterns. | Completed | TASK-016 |
| TASK-001 | Preserve local Procedure customization | Accept Podway-valid same-ID local Procedure content and replace it only after an explicit reviewed choice. | Completed | TASK-017, TASK-018 |
| TASK-002 | Qualify the official Podway v0.2.6 release | Independently verify the exact released artifact against the final canonical Procedures and runtime paths. | Completed | TASK-001, TASK-016, TASK-017, TASK-018; external Podway v0.2.6 release |
| TASK-003 | Validate the complete Aquarium v0.1.12 candidate | Reconcile every predecessor acceptance requirement and prove the final exact development candidate. | Completed | TASK-001, TASK-002, TASK-016, TASK-017, TASK-018 |

## EPIC-002: Build the Aquarium Development Environment

**Status:** `Cancelled`

The remaining development-channel expansion is withdrawn in favor of the EPIC-019 -> EPIC-031 -> EPIC-032 -> EPIC-033 delivery chain. Completed tasks retain their historical acceptance. Cancellation changes the delivery plan only; installed workers, hooks, services, launchers, and `~/.aquarium-dev/` remain until the staged retirement is implemented and its host effects are explicitly authorized.

The historical objective was to build the `aquarium-dev` development channel for exact local-main integration while keeping production tools and state separate.

`TASK-031` completed the corrected Aquarium-owned runtime: all development state lives under `~/.aquarium-dev`, foreground producers are preferred through its `bin` directory with independent global fallback when absent, managed services require an exact active development generation without production fallback, and the launcher inherits the caller's environment. Dolgorae is an enrollable foreground producer with no missing-binary exception. Sanho is explicitly optional. `TASK-011` accepted Podway's exact clean local-`main` v0.2.8 handoff and verified its persistent `podwayd --dev` service, explicit workspace mode support, canonical enrollment, immutable publication, approved activation, stable command resolution, and production isolation. Master confirmed that Dolgorae development-channel setup is complete on 2026-09-08; it no longer blocks producer integration. Master confirmed that Gaori development-channel setup is complete on 2026-09-09; TASK-013 is complete. Sanho's clean local-`main` producer candidate, canonical enrollment, development resolution, and production isolation have also been verified; TASK-014 is complete. The uncompleted Mulgae and Seongge integrations and final channel validation are now withdrawn. Their replacement VM work belongs to TASK-092 and TASK-098 in EPIC-032, followed by final EPIC-033 qualification and retirement. The retained producer contracts describe the old installed channel until its actual retirement; they are not new Haepari acceptance requirements.

**Canonical Outcomes:** [Historical development-channel decision](../architecture-decision-records/0007-host-local-immutable-development-artifacts.md), [Production separation](../architecture-decision-records/0008-separate-development-and-production-environments.md), [Retirement contract](../specs/development-channel.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-005 | Prove development-channel feasibility | Validate host locks, hook coexistence, atomic publication, and the original isolated runtime assumptions before implementation. | Completed | TASK-004 |
| TASK-006 | Define the shared development contract | Freeze producer, artifact, enrollment, resolver, version, and failure contracts. | Completed | TASK-005 |
| TASK-007 | Implement enrollment and hook lifecycle | Add the explicit skill workflow, canonical checkout enrollment, re-enrollment, and hook ownership transfer. | Completed | TASK-006 |
| TASK-008 | Implement build scheduling and publication | Build exact local-main candidates, serialize publishers, and atomically advance the current artifact. | Completed | TASK-006 |
| TASK-009 | Implement resolution, leases, and cleanup | Implement the original generation-resolution and cleanup contract, later simplified by TASK-031. | Completed | TASK-006, TASK-008 |
| TASK-010 | Isolate Aquarium and Codex development runtime | Implement the original isolated Codex environment, later superseded by TASK-031. | Completed | TASK-007, TASK-008, TASK-009 |
| TASK-011 | Integrate Podway | Add and verify Podway's shared producer contract and development resolution. | Completed | TASK-010 |
| TASK-012 | Integrate Mulgae | Withdraw legacy producer integration; project-owned Haepari VM adoption replaces it under TASK-092. | Cancelled | TASK-010 |
| TASK-013 | Integrate Gaori | Integrate Gaori's shared producer contract and development resolution; Master confirmed setup completion on 2026-09-09. | Completed | TASK-010 |
| TASK-014 | Integrate Sanho | Add and verify Sanho's shared producer contract and development resolution. | Completed | TASK-010 |
| TASK-024 | Integrate Dolgorae | Integrate the Dolgorae producer with the development channel corrected by TASK-031; Master confirmed setup completion on 2026-09-08. | Completed | TASK-010; external Dolgorae TASK-035 |
| TASK-031 | Separate development and production environments | Rename the channel and root to `aquarium-dev`, inherit the caller's environment, give foreground producers per-tool global fallback, require managed services to match an active development generation, admit optional Dolgorae enrollment, and decouple Orca Review from Dolgorae. | Completed | TASK-010, TASK-028 |
| TASK-041 | Integrate Sorage | Withdraw development-channel integration: Sorage exchanges development requirements across projects, so separating production and development adds unnecessary complexity. | Cancelled | None |
| TASK-042 | Integrate Seongge | Withdraw legacy consumer/producer expansion; project-owned Haepari VM adoption replaces it under TASK-098. | Cancelled | TASK-031; external Seongge producer handoff |
| TASK-015 | Cold-validate the integrated environment | Withdraw final legacy-channel validation; TASK-100 through TASK-102 qualify and close the replacement after safe retirement. | Cancelled | TASK-011, TASK-012, TASK-013, TASK-014, TASK-024, TASK-031, TASK-042 |

## EPIC-003: Activate Dolgorae-backed Reviews

**Status:** `Completed`

Adopt and activate the Aquarium-side contract for immutable Dolgorae-backed independent review. The historical implementation also coupled `orca-review` target capture and settlement to Dolgorae while preserving Orca lifecycle ownership. `TASK-031` superseded that Orca-side coupling by restoring native Orca execution while Independent Review retained the complete Dolgorae guarantees. The released v0.1.18 [Orca review workflow](https://github.com/irootkernel/aquarium/blob/v0.1.18/plugins/aquarium/skills/orca-review/SKILL.md) records that native requested-reviewer contract in the registered worktree.

EPIC-003 completed against the then-current exact Dolgorae development generation and did not depend on EPIC-002's unfinished original producer tasks. Current production execution is governed by EPIC-005 and the global-release correction in `TASK-031`.

**Canonical Outcomes:** [Dolgorae review contract](../../plugins/aquarium/references/dolgorae-review-contract.md), [common review contract](../../plugins/aquarium/references/review-contract.md), [development-channel contract](../../plugins/aquarium/references/development-contract.md), [current host-native review](../../plugins/aquarium/skills/subagent-review/SKILL.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-019 | Adopt the Dolgorae candidate contract | Freeze generation acquisition, identity, capability, schema, bounds, guarded launch, and pre-launch revalidation contracts. | Completed | TASK-024 |
| TASK-020 | Adopt immutable review targets | Implement the six captured source scopes, immutable manifests, source identity, safety boundaries, and owner-bound settlement identities. | Completed | TASK-019 |
| TASK-021 | Implement Dolgorae independent-review supervision | Run one fresh Codex Reviewer through Dolgorae without Orca objects and settle only from authoritative terminal evidence. | Completed | TASK-020 |
| TASK-022 | Preserve Orca review and align Mulgae semantics | Historically retained Orca lifecycle ownership with Dolgorae capture; TASK-031 supersedes that capture coupling while preserving shared target semantics. | Completed | TASK-020 |
| TASK-023 | Activate and validate the exact candidate | Bind one exact enrolled Dolgorae generation, run the complete E2E campaign, and return the candidate-bound Completed Confirm. | Completed | TASK-021, TASK-022; external Dolgorae TASK-015 |

## EPIC-004: Release Aquarium v0.1.12

**Status:** `Completed`

Publish Aquarium v0.1.12 from the exact candidate produced by EPIC-001 after a new complete release-QA pass, the selected local release gate, ordered publication, and exact remote verification.

EPIC-004 depends on the completed EPIC-001 adoption result. Release QA owns release readiness and may return defects to their canonical owners without reopening adoption merely because publication remains incomplete.

**Canonical Outcomes:** [v0.1.12 release notes](../../CHANGELOG.md), [release workflow contract](../specs/workflow-contracts.md), [local exact-candidate verification](../architecture-decision-records/0006-local-exact-candidate-verification.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-004 | Release Aquarium v0.1.12 | Complete release QA, publication, and exact remote verification. | Completed | TASK-003 |

## EPIC-005: Adopt Dolgorae v0.1.0

**Status:** `Completed`

Adopt the exact official Dolgorae v0.1.0 Apple Silicon release as Aquarium's stable Independent Review runtime. Stable admission binds the published source commit, archive, executable checksum, machine version, capabilities, and setup approval boundaries without vendoring Dolgorae or requiring an end-user source checkout. `TASK-031` makes the globally installed release the sole current Dolgorae runtime, removes Aquarium's private execution copy, and removes Dolgorae from Orca Review.

This adoption succeeds EPIC-003 without reopening it and does not complete the unrelated Podway, Mulgae, Gaori, or Sanho producer work still blocking EPIC-002.

**Canonical Outcomes:** [Dolgorae review contract](../../plugins/aquarium/references/dolgorae-review-contract.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [global development setup](../../plugins/aquarium/skills/dev-setup-global/SKILL.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-025 | Adopt the official Dolgorae v0.1.0 distribution | Pin the release tag, source commit, platform, archive, executable checksum, maturity, and ownership boundaries. | Completed | External Dolgorae v0.1.0 release |
| TASK-026 | Implement stable Dolgorae admission and setup | Add exact stable inspection, bundle selection, and fail-closed identity checks; private execution is later removed by TASK-031. | Completed | TASK-025 |
| TASK-027 | Activate stable Dolgorae-backed reviews | Historically moved both review paths to the pinned stable release; TASK-031 retained it only for Independent Review and restored native Orca reviewer execution. EPIC-015 later disables the Independent route. | Completed | TASK-026; EPIC-003 |
| TASK-028 | Qualify and close stable Dolgorae adoption | Verify the official artifact and complete code, workflow, documentation, privacy, and regression acceptance. | Completed | TASK-027 |

## EPIC-006: Adopt Podway v0.2.7

**Status:** `Completed`

Adopt the official Podway v0.2.7 release as Aquarium's minimum stable runtime, retain the existing Procedure v2 lifecycle contract, and qualify the new exact-workspace removal boundary without granting Aquarium setup or managed workflows automatic deletion authority.

Podway owns its release, distribution, workspace-removal implementation, and source-distributed `use-podway` lifecycle guidance. Aquarium independently verifies the official artifact and installs or invokes the paired skill only through its existing explicit approval boundaries. This adoption does not satisfy the separate Podway development-producer handoff required by `EPIC-002` and `TASK-011`.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [Local interfaces](../specs/local-interfaces.md), [Podway integration](../../plugins/aquarium/references/podway-integration.md), [Changing Procedures](../implementation-tips/changing-procedures.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-029 | Align the Podway v0.2.7 support contract | Raise the stable runtime floor, preserve same-tag CLI, daemon, and skill identity, and define the explicit workspace-removal safety boundary. | Completed | External Podway v0.2.7 release |
| TASK-030 | Qualify and close Podway v0.2.7 adoption | Verify the official artifact against canonical Procedures, existing lifecycle seams, fenced workspace removal, replay convergence, and final exact Aquarium candidates. | Completed | TASK-029 |

## EPIC-007: Adopt Upstream Document Humanizers

**Status:** `Completed`

Adopt exact upstream Humanizer and im-not-ai releases as independently installed Codex skills, then let each repository opt into an evidence-preserving English and Korean documentation pass through `dev-setup-global`, `dev-setup`, and `dev-setup-bundle`.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [global development setup](../../plugins/aquarium/skills/dev-setup-global/SKILL.md), [repository development setup](../../plugins/aquarium/skills/dev-setup/SKILL.md), [bundle manifest](../../plugins/aquarium/skills/dev-setup-bundle/references/manifest.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-032 | Integrate upstream document humanizers | Add exact-release installation, structural diagnosis, project guidance, bundle selection, public disclosures, and regression coverage for Humanizer and im-not-ai. | Completed | None |

## EPIC-008: Adopt Podway v0.2.8

**Status:** `Completed`

Adopt the official Podway v0.2.8 release as Aquarium's minimum stable runtime. The v0.2.8 contract adds named-mode daemon readiness v3 and keeps workspace runtime-mode changes behind explicit authorization. Qualification covers the revised task, goal, and validation Procedures together with the official artifact's fenced workspace-removal behavior.

Podway owns its release, distribution, runtime-mode implementation, and source-distributed `use-podway` lifecycle guidance. Aquarium independently verifies the official artifact and diagnoses runtime-mode mismatches without changing modes. Verification of the official Podway v0.2.9 artifact confirmed successful workspace-removal replay and preservation of the Git worktree, closing the v0.2.8 replay exception.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [Local interfaces](../specs/local-interfaces.md), [Podway integration](../../plugins/aquarium/references/podway-integration.md), [Changing Procedures](../implementation-tips/changing-procedures.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-033 | Align the Podway v0.2.8 support contract | Raise the stable runtime floor, adopt named-mode daemon readiness, preserve explicit workspace-mode authorization, and update the managed Procedure review and rework seams. | Completed | External Podway v0.2.8 release |
| TASK-034 | Qualify and close Podway v0.2.8 adoption | Verify the official artifact against the managed Procedures, lifecycle guards, runtime cleanup, fenced workspace removal, and final exact Aquarium candidate. | Completed | TASK-033 |

## EPIC-009: Adopt Sorage v0.1.x

**Status:** `Completed`

Adopt Sorage as an optional local document-handoff integration. Aquarium diagnoses and installs the supported CLI and paired skill, initializes the local installation with a minimal profile, and registers each selected Git repository through an explicitly approved Project creation or binding. Sorage retains authority over Project identity, the managed Vault, Handoffs, reviews, retention, deletion, backup, and derived inbox state.

This historical adoption established official stable v0.1.x on native Apple Silicon macOS, starting at v0.1.2 after TASK-105, without the production-binary baseline, managed Procedures, or MCP scope. EPIC-035 owns the v0.1.4 floor, optional MCP adoption and Plan Mode communication. Master cancelled development-channel integration under TASK-041 on 2026-09-09. Sorage exchanges development requirements across projects and does not need separate production and development instances; that separation would make the system substantially more complex. Existing stable Sorage setup and Project registration remain in scope.

Master explicitly accepted EPIC-009 and TASK-047 closeout on 2026-09-09. The later cross-skill regression scenarios remain with TASK-046 and are not claimed by this closeout.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [capabilities](../specs/capabilities.md), [tool catalog](../../plugins/aquarium/references/tool-catalog.md), [global development setup](../../plugins/aquarium/skills/dev-setup-global/SKILL.md), [repository development setup](../../plugins/aquarium/skills/dev-setup/SKILL.md), [repository guidance](../../plugins/aquarium/skills/dev-setup/references/agents-guidance.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-035 | Add Sorage setup and Project registration | Add bounded Sorage inspection, exact-release and paired-skill setup, minimal initialization, approved Project creation or binding, ignore safety, bundle selection, and agent guidance. | Completed | External Sorage v0.1.0 release |
| TASK-036 | Qualify Sorage integration | Verify version, initialization, Project resolution, privacy, documentation, bundle, and failure contracts against isolated fixtures and the official v0.1.0 CLI. | Completed | TASK-035 |
| TASK-047 | Adopt Sorage v0.1.1 workflow contracts | Align explicitly requested broker operations, Review Note reads, optional event timelines, and Project setup through `.gitignore` with the official v0.1.1 CLI and paired skill. | Completed | TASK-035, TASK-036; external Sorage v0.1.1 release |

## EPIC-010: Separate Global and Repository Development Setup

**Status:** `Completed`

EPIC-010 separated user-global installation and updates from repository setup. `dev-setup-global` owned exact-upstream CLI and skill maintenance, global MCP and services, writing and Lore skills, and Ouroboros updates. `dev-setup` automatically diagnosed evidenced repository configuration and owned root AGENTS.md and CLAUDE.md guidance without inspecting global skill contents.

At this epic's completion, the bundle manifest used `aquarium.dev-setup-bundle/v1`: it prepared the global union once and delegated repository configuration to `dev-setup` in target order. `TASK-076` under `EPIC-000` owns its v2 replacement.

**Canonical Outcomes:** [Capabilities](../specs/capabilities.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [global development setup](../../plugins/aquarium/skills/dev-setup-global/SKILL.md), [repository development setup](../../plugins/aquarium/skills/dev-setup/SKILL.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-037 | Split global development setup from repository setup | Add automatic global diagnosis and updates, narrow repository setup to local configuration and root guidance, preserve bundle v1 routing, and enforce the boundary with deterministic inspectors and regression coverage. | Completed | None |

## EPIC-011: Harden Release QA Confirmation Integrity

**Status:** `Completed`

Make the sole post-remediation release QA confirmation a fail-closed, immutable, and exactly-once settlement. Bind every confirmation to the exact frozen full-pass record, remediation manifest, candidate, evidence root, claim, attempt, and original finding-to-scenario relationship so replacement, replay, inconsistent evidence, or concurrent settlement cannot produce a trusted verdict.

The hardened path applies only after a complete full-mode `FINDINGS` result. A normal full-mode `PASS`, release metadata handling, release publication, and the scenario execution policy remain unchanged.

**Canonical Outcomes:** [Release QA workflow](../../plugins/aquarium/skills/release-qa/SKILL.md), [local interfaces](../specs/local-interfaces.md), [workflow contracts](../specs/workflow-contracts.md), [privacy disclosure](../../PRIVACY.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-038 | Freeze exact confirmation identity | Make the full record, remediation manifest, claim, and finding-to-scenario inventory create-once artifacts bound by exact digests and candidate identity. | Completed | None |
| TASK-039 | Enforce one-shot confirmation settlement | Admit one finish operation per exact claim, persist an immutable terminal PASS, FINDINGS, INCOMPLETE, or REJECTED attempt record, and fail closed on replay, concurrency, or interrupted settlement. | Completed | TASK-038 |
| TASK-040 | Qualify confirmation integrity | Cover valid settlement, artifact replacement, claim replay, finding-scenario mismatch, rejected evidence, concurrency, and interruption with focused tests and align the release QA contract. | Completed | TASK-038, TASK-039 |

## EPIC-012: Modernize Aquarium Skills for GPT-6 Astra

**Status:** `Cancelled`

Withdrawn on 2026-12-08 because Aquarium's primary AI runtime shifted from Codex to Antigravity (AGY) under [EPIC-052](#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) (which also delivered AGY-aligned skill restructuring under `TASK-247`). The original historical scope below is preserved only as withdrawn planning context; Git history retains the retired dossier.

Reduce unnecessary instruction loading, repeated investigation, redundant
verification, and repeated questions in Aquarium skills while preserving native
tool contracts, workflow behavior outside the approved changes, and distinct
authorization boundaries. Master intends to execute this epic after completing
the paired tool skill updates in their owning repositories.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-043 | Shorten Aquarium discovery descriptions | Adopt SKILL-01: simplify descriptions while preserving activation semantics and workflow behavior. | Cancelled | TASK-085 |
| TASK-044 | Restructure Aquarium entrypoints and conditional reading | Adopt SKILL-02: move conditional detail to reachable references and preserve transition contracts. | Cancelled | TASK-043 |
| TASK-045 | Remove redundant Aquarium rechecks and questions | Extend SKILL-03 with confirmed Sanho non-use guidance; align setup guidance and callers while preserving task and Git boundaries. | Cancelled | TASK-044 |
| TASK-046 | Validate skill integration and complete manual acceptance | Extend SKILL-09 to reconcile local sources, resource contracts, Sanho setup transitions, explicit Sorage discovery, and applicable manual scenarios. | Cancelled | TASK-043, TASK-044, TASK-045, TASK-047, TASK-085; external SKILL-04 through SKILL-08 |

## EPIC-013: Record and report production setup status

**Status:** `Completed`

Store one production ledger at `~/.aquarium/status.yaml` for Git worktree roots
that have finished `$aquarium:dev-setup` or received a terminal bundle result.
The owning setup workflow records the settled outcome before its final report.
`aquarium-status show` reads the file from a shell without Codex, Grok, or a
plugin cache, while `$aquarium:status` uses the same reporting contract. The LLM
must not write the YAML.

ADR-0008 already reserves `~/.aquarium/` for production state.
`aquarium-dev` still writes only under `~/.aquarium-dev/`. A repository-local
`.aquarium` file remains forbidden. `dev-setup-bundle` still must not persist
its input manifest.

**Canonical Outcomes:** [Production status](../specs/production-status.md), [Capabilities](../specs/capabilities.md), [Local interfaces](../specs/local-interfaces.md), [Architecture](../architecture/README.md), [Production status operations](../ops/production-status.md), [README](../../README.md), [Privacy](../../PRIVACY.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-048 | Freeze the production status contract | Define schema `aquarium-production-status/v1`, sourced version and freshness observations, full versus scoped attempt meaning, component unknown states, terminal-record ownership, locked revision-safe writes, output and exit contracts, Git identity, retention, privacy, and explicit row removal. | Completed | None |
| TASK-049 | Ship `aquarium-status` and wire setup/status skills | Implement `show`, closed-JSON `record`, and exact `forget`; install the cache-independent versioned runtime and receipt-bound exact-interpreter launcher through `dev-setup-global`; wire `dev-setup`, bundle-owned early outcomes, and `$aquarium:status` without duplicate records. Security review re-froze only the pre-publication launcher detail; public v1 schemas remain unchanged. | Completed | TASK-048 |
| TASK-050 | Qualify status persistence and reporting | Prove independent offline and refreshed reporting, JSON-only output, scoped then unscoped promotion, unknown and corrupt observations, concurrent merge and conflict behavior, storage-failure recovery, Git-root retention, approved launcher replacement, and execution after plugin-cache removal. Master verifies skill behavior separately. | Completed | TASK-049 |

## EPIC-014: Align Procedure contracts and bound Low-finding convergence

**Status:** `Completed`

Align the five managed Podway Procedures with their owning skills, shared review
rules, closeout, and commit handoffs. A completed review or audit may retain its
historical Low findings after every eligible Low item has a supported disposition
and the required local verification. Additional provider reviews or broad
re-audits cannot be started solely to reduce that historical count.

The change preserves required first reviews, confirmation owed after a
Medium-or-higher correction, exact native recovery, immutable admitted sessions,
and separate approval boundaries for installation, commits, and publication. It
does not change the Podway engine or built-in presets.

Master accepted the separately observed agent behavior on 2026-09-14. Canonical
and repository-local Procedure sources are synchronized for later starts; this
does not replace or reinterpret an admitted session and establishes no runtime
activation, installation, or publication.

**Canonical Outcomes:** [Finding disposition](../../plugins/aquarium/references/finding-disposition.md), [Procedure node contracts](../../plugins/aquarium/references/procedure-node-contracts.md), [Podway integration](../../plugins/aquarium/references/podway-integration.md), [Local interfaces](../specs/local-interfaces.md), [Changing Procedures](../implementation-tips/changing-procedures.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-051 | Adopt the workflow contract and freeze regression cases | Register the approved scope, baseline, identifiers, requirements, and finite routing fixtures without claiming the reported incident was reproduced. | Completed | None |
| TASK-052 | Define finite Low settlement and review admission policy | Separate immutable review facts from pending dispositions, blockers, coverage, and authority for another review. | Completed | TASK-051 |
| TASK-053 | Align task Procedure inputs, boundaries, and Low gates | Connect task phase inputs and add a verified finite Low-settlement route. | Completed | TASK-052 |
| TASK-054 | Add typed goal evidence and a general Low-settlement route | Gate goal success on verification and review readiness independently of finding counts. | Completed | TASK-053 |
| TASK-055 | Make validation severity-aware and align wait and rework boundaries | Remove Low-only audit recursion while preserving required confirmation and explicit user direction. | Completed | TASK-054 |
| TASK-056 | Complete five-Procedure node guidance and non-implementation boundaries | Map each node to its capability, inputs, prohibited effects, evidence, and rework owner. | Completed | TASK-055 |
| TASK-057 | Reconcile handlers, resume, closeout, and commit composition | Carry accepted Low-only deltas through exact final-target verification without another review. | Completed | TASK-056 |
| TASK-058 | Qualify customization and immutable-version compatibility | Distinguish native validity from handler compatibility and preserve old snapshots and local customizations. | Completed | TASK-057 |
| TASK-059 | Implement and run native graph regression qualification | Exercise the revised canonical graphs, rejection paths, cleanup, and official Podway artifact compatibility. | Completed | TASK-058 |
| TASK-060 | Observe agent behavior and context-recovery acceptance | Confirm review dispatch, wait, resume, and forbidden-effect behavior through separately authorized scenarios. | Completed | TASK-059; Master's separate observed-agent verification |
| TASK-061 | Promote durable documentation and prepare an unactivated handoff | Publish implemented behavior to canonical owners and report evidence without installation, commit, or release claims. | Completed | TASK-060 |

## EPIC-015: Add intent-aware review and disable Independent Review temporarily

**Status:** `Completed`

Give enabled Mulgae and Orca reviews enough authoritative context to assess the
selected change or the completion of a named Task or Epic. Apply the same Review
Brief semantics when Master explicitly chooses an available native Codex
subagent, while preserving each route's native lifecycle and action boundaries.

Temporarily disable Aquarium's Dolgorae-based Independent Review before setup,
target capture, source transmission, or dispatch. The entrypoint guides Master
to available alternatives without launching one automatically. Dolgorae remains
an optional supported global component for explicit setup and operations; its
absence does not fail common production readiness while this route is disabled.
Dolgorae changes and future Independent Review re-enablement are outside this
epic.

**Canonical Outcomes:** [Review intent](../../plugins/aquarium/references/review-intent-contract.md), [Static review](../../plugins/aquarium/references/review-contract.md), [Mulgae review](../../plugins/aquarium/references/mulgae-review-contract.md), [Finding disposition](../../plugins/aquarium/references/finding-disposition.md), [Workflow contracts](../specs/workflow-contracts.md), [Capability catalog](../specs/capabilities.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-062 | Disable Independent Review and relax common Dolgorae readiness | Refuse every Independent Review request before Dolgorae work, guide alternatives without automatic fallback, and make Dolgorae optional in common production readiness while preserving explicit setup and operations. | Completed | None |
| TASK-063 | Define the shared review-intent contract | Define Review Brief semantics, criterion responsibility and aggregation, requirement provenance, candidate boundaries, completion checkpoints, and the completion conditions consumed by handlers and Procedures. | Completed | TASK-062 |
| TASK-064 | Add intent-aware embedded Mulgae completion review | Deliver approved handler context, aggregate accepted Markdown role reports, preserve safe criterion handoffs, and connect completion gaps to Task and Epic approval decisions. | Completed | TASK-063 |
| TASK-065 | Add standalone Mulgae change and completion review | Add the report-only `mulgae-review` entrypoint for staged changes and named Task or Epic completion without duplicating native lifecycle or starting remediation. | Completed | TASK-064 |
| TASK-066 | Align Orca and explicit native Codex subagent guidance | Carry the shared brief through Orca Dispatch and result handling, and describe explicitly chosen host-native subagent reviews without claiming unsupported guarantees. | Completed | TASK-063 |
| TASK-067 | Qualify and document the review contract | Verify integrated approval decisions and routing, align canonical and public documentation, and complete deterministic checks plus Master's separate manual acceptance. | Completed | TASK-064, TASK-065, TASK-066 |

## EPIC-016: Add selectable workflow review routing

**Status:** `Completed`

Separate the requirement for completion review from the choice of review
backend. Keep Mulgae as the default while allowing an approved Task, Epic, or
cold-validation workflow to use Orca, a fresh native Codex subagent, or an
explicit delegated-review waiver. Backend failure stops for user direction and
never selects another route automatically.

Every route retains its own target, execution, storage, recovery, and evidence
guarantees. A waiver launches no reviewer and may support completion only after
the coordinator assesses the complete requirement set from current authorized
evidence. Reports must preserve the reduced assurance and every earlier finding.
Independent Review remains disabled; its re-enablement is outside this epic.

This epic builds on the bounded Procedure and review-intent contracts delivered
by `EPIC-014` and `EPIC-015`.

Master accepted the separately observed route selection, prerequisite isolation,
failure recovery, provider continuity, legacy-session, and waiver behavior on
2026-09-20. The accepted implementation keeps review execution and evidence
native to the selected route and does not imply release or installation.

**Canonical Outcomes:** [Review routing](../specs/review-routing.md), [Workflow contracts](../specs/workflow-contracts.md), [Capability catalog](../specs/capabilities.md), [Local interfaces](../specs/local-interfaces.md), [Review routing contract](../../plugins/aquarium/references/review-routing-contract.md), [Procedure node contracts](../../plugins/aquarium/references/procedure-node-contracts.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-068 | Generalize review routing and evidence contracts | Define route-neutral evidence combinations, lifecycle-safe switching, waiver semantics, route-specific readiness, and the Mulgae-only promoted hardening-deferral boundary. | Completed | EPIC-014; EPIC-015 |
| TASK-069 | Integrate selectable review into Task delivery | Deliver Task routing with its skills, Procedure copies, inspector contract, digests, fixtures, and focused tests as one compatible unit. | Completed | TASK-068 |
| TASK-070 | Integrate selectable review into Epic delivery and validation | Deliver Epic and validation routing with compatible Procedures, commit handoff, hardening-deferral limits, evidence consumption, and focused tests. | Completed | TASK-068; TASK-069 |
| TASK-071 | Qualify review routing and promote documentation | Run cross-route regression, timeout and switching scenarios, legacy-session and manual acceptance, then promote the reserved contract to shipped documentation. | Completed | TASK-069; TASK-070 |

## EPIC-017: Add Web Pro Review

**Status:** `Cancelled`

Withdrawn on 2026-12-08 because Aquarium's primary AI runtime shifted from Codex to Antigravity (AGY) under [EPIC-052](#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode), so a Codex-specific `codex-chatgpt-web` / `chatgpt-web/pro` bridge review route is no longer pursued. The original historical scope below is preserved only as withdrawn planning context; Git history retains the retired dossier.

Add an independently callable Web Pro Review backed by `codex-chatgpt-web` and
the exact `chatgpt-web/pro` model. Extend the selectable routing contract from
`EPIC-016` with a `web-pro` peer route so Task, Epic, and cold-validation
workflows can select it initially or switch to it after the preceding route
reaches an authoritative safe state.

Web Pro Review does not depend on or join Herdr, Mulgae, Dolgorae, or Independent
Review. It never runs as an automatic fallback. Calls from another Codex home,
including `~/.codex-hsy`, use the primary Codex Web bridge profile without
copying account state into the caller's home.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-072 | Define the Web Pro Review contract | Freeze target, account, transmission, execution, result, recovery, and EPIC-016 adapter requirements. | Cancelled | EPIC-015; EPIC-016 |
| TASK-073 | Implement primary-profile Web Pro execution | Add the standalone skill, deterministic runner, and global readiness inspection without copying a checkout or account state. | Cancelled | TASK-072 |
| TASK-074 | Add Web Pro to selectable review routing | Extend Task, Epic, and validation handlers and new Procedure versions with route-specific Web Pro evidence and recovery. | Cancelled | TASK-072; TASK-073 |
| TASK-075 | Qualify and document Web Pro Review | Complete deterministic, integration, compatibility, account-bound runtime, manual acceptance, and canonical documentation checks. | Cancelled | TASK-073; TASK-074 |

## EPIC-018: Correct Aquarium workflow and integration contracts

**Status:** `Completed`

Correct the Aquarium-owned findings from the 2026-09-25 static skill review before
modernizing the affected entrypoints under `EPIC-012`. Six requests have been
sent through Sorage for the tool-owned findings. Each producer retains its own
source, roadmap, verification, release, and installation decisions. This epic does not
claim that a sent request or an Aquarium-side correction fixes a producer.

All nine Aquarium-owned tasks (`TASK-077` through `TASK-085`) completed. EPIC-020 replaced the Orca route, EPIC-033 replaced the development-channel tool expectation, and EPIC-052 later observed four-host installed discovery. Manual scenarios without recorded results remain unverified under `TESTING.md`, and the originally planned `TASK-046` producer handoff was withdrawn with `EPIC-012` cancellation. Master accepted `EPIC-018` closeout with those limits on 2026-12-08; Git history retains the settled temporary dossier.

**Canonical Outcomes:** [workflow contracts](../specs/workflow-contracts.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [review routing](../specs/review-routing.md), [release policy](../ops/release-policy.md), [testing contract](../../TESTING.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-077 | Settle findings and record producer requests | Freeze the deduplicated review inventory, verify plausible claims, and record the already-sent tool-specific Sorage request scope without resending. | Completed | None |
| TASK-078 | Correct external effects and plugin entry | Fix unintended reviewer or clipboard effects and the Aquarium plugin MCP declaration. | Completed | TASK-077 |
| TASK-079 | Correct review-route readiness and recovery | Align legacy Procedure readiness, Independent Review and Orca recovery, staged-candidate preparation, and Aquarium-side tool handoffs. | Completed | TASK-078 |
| TASK-080 | Correct Task, Goal, and Validation Procedure routing | Repair blocker, plan-resume, rework, and closeout paths across managed Procedure sources, mirrors, and qualification. | Completed | TASK-079 |
| TASK-081 | Correct Task closeout and commit handoff | Align Task decision records, dossier settlement, prose pass timing, and commit authority with the revised Procedure. | Completed | TASK-080 |
| TASK-082 | Correct release helpers and gate sequencing | Support first releases and repository-specific commit titles; bind pre-QA gates, light confirmation, Design Gates, and publication recovery. | Completed | TASK-081 |
| TASK-083 | Correct installed-package and setup contracts | Keep plugin resources reachable and align tool inventory, network and installer disclosures, timeout, and Sorage setup routing. | Completed | TASK-082 |
| TASK-084 | Correct design and status workflows | Align quality-result decisions, design-document ownership, war-room notes, and status-forget recovery. | Completed | TASK-083 |
| TASK-085 | Qualify Aquarium corrections and hand off integration | Verify the exact Aquarium-owned changes, report manual evidence separately, and pass producer-response gaps to TASK-046. | Completed | TASK-084 |

## EPIC-019: Adopt Haepari VM verification for Aquarium

**Status:** `Completed`

Published Haepari v0.1.0 CLI/skill setup and Aquarium's managed persistent-VM adapter are qualified. TASK-086 through TASK-090 established exact artifact/backend acceptance, shared controller/resource identity, sealed input/profile/skill and migration contracts, one uninterrupted manual release Job, same-Job recovery and both consumer and native cleanup. External leases and VM power/reset remain excluded.

TASK-090 qualified the exact installed release-VM policy cutover and promoted the adapter, profiles, recovery and release handoff into the Canonical Outcomes below. The VM guide preserves the observed qualification limits. EPIC-002 history and shared legacy infrastructure remain available to their remaining consumers. Host activation and publication retain separate authority.

The formal delivery order is EPIC-019 -> EPIC-031 -> EPIC-032 -> EPIC-033. Each Epic completes its own acceptance and documentation closeout before the next starts; Task IDs remain stable. The tool-owned parallel cleanup described under EPIC-032 may precede its formal rollout and does not start or complete an Aquarium Epic. EPIC-019 does not wait for release-role implementation, producer returns, Mulgae integration or common retirement. Promote reusable outcomes before deleting its sole-consumer dossier.

**Canonical Outcomes:** [Haepari integration and setup](../specs/tool-integrations.md#haepari), [adapter interfaces](../specs/local-interfaces.md#inspectors-and-helpers), [release workflow](../specs/workflow-contracts.md#release-a-stable-version), [verification architecture](../architecture/verification.md), [ADR-0010](../architecture-decision-records/0010-haepari-vm-verification-and-advisory-locks.md), [VM operations](../ops/haepari-vm-verification.md), [testing authority](../../TESTING.md#host-submitted-managed-vm-suites), and [qualified profiles and pilot limits](../../tests/vm/README.md#qualified-pilot-and-limits).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-086 | Accept Haepari and freeze the consumer contract | Verify the published artifact, complete paired skill, managed/lock capabilities, native schemas and actual backend evidence; freeze the consumer and authority boundaries without deferred external leases or VM reset. | Completed | Published Haepari v0.1.0 release available; exact-artifact and backend-evidence acceptance required |
| TASK-087 | Register Haepari and define fixed test profiles | Add formal CLI/skill setup and native readiness, shared installation/resource selection, fixed combinations, whole-tree checks and starting/cleanup inventories without a shadow registry. | Completed | TASK-086 |
| TASK-088 | Implement Aquarium's project-owned VM suites | Add a host wrapper over EPIC-024's guest scenarios, sealed inputs and same-Job recovery; stage evidence and finish consumer cleanup before manual completion or automatic workload exit within one release transaction. | Completed | TASK-087; EPIC-024 |
| TASK-089 | Integrate skills, hands-on and the VM release gate | Connect managed occupancy and original candidate-bound results to the release VM path for the existing release workflow and the later EPIC-031 handoff, preserving offline QA, full/light rules and native authority. | Completed | TASK-088 |
| TASK-090 | Qualify the Aquarium pilot and prepare Epic closeout | Accept the exact installed policy-cutover candidate; promote adapter/profile/recovery outcomes, prepare whole-Epic acceptance and dossier settlement, and preserve remaining shared legacy consumers. | Completed | TASK-089 |

## EPIC-020: Migrate Orca review to Herdr

**Status:** `Completed`

Replace Aquarium's Orca-backed static review with Herdr for the open `v0.1.19`
release. Add `herdr-review`, migrate the Task, Epic, and validation review paths,
and remove executable Orca routes, aliases, and runtime prerequisites from the
new package. Keep Mulgae as the default and preserve the shared target, Review
Brief, finding-disposition, verification, and acceptance contracts.

Herdr owns reviewer execution and native pane/agent control. Aquarium admits
completion only from the requested reviewer's complete result for the exact
target and Brief; `idle` or `done` alone is insufficient. Preserve historical
Orca evidence, custom Procedures, and active snapshots without relabeling them
or invoking Orca through the new package. An unsupported legacy checkpoint
needs a safe, explicitly authorized transition or successor.

Implementation follows the approved Epic execution envelope. Live Herdr
qualification, installation, activation in other repositories, host-tool
removal and release publication retain their separate authority. `EPIC-019`
is not a prerequisite, and no producer engine change or broker handoff is required.

**Canonical Outcomes:** [Review routing](../specs/review-routing.md), [tool integrations](../specs/tool-integrations.md), [Herdr migration runbook](../ops/herdr-migration.md), [qualification guidance](../implementation-tips/qualifying-herdr-review.md), [testing contract](../../TESTING.md)

Master accepted completion of this Epic with the disclosed verification limits.
Whole-skill Task, Epic, and validation scenarios, complete peer-route recovery
and acceptance, and Master's separate functional checks remain unverified.
Native incompatibility, active or unknown legacy-worker settlement, a genuine
waiver predecessor, spontaneous stalls, agent replacement, and completed-output
loss were not observed. This acceptance applies only to `EPIC-020`; future
workflows retain their functional-verification requirements. Installation,
cross-repository activation, host cleanup, and release publication remain
separately authorized actions.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-106 | Implement Herdr static review | Add the standalone skill and native supervision contract with exact targets, explicit reviewer identity, complete report evidence, and safe recovery. | Completed | EPIC-016; TASK-085 |
| TASK-107 | Integrate Herdr workflow routing | Replace active Orca dispatch and handoffs; update handlers, three Procedure sources and mirrors, readiness inspection, and routing qualification as one compatible unit. | Completed | TASK-106 |
| TASK-108 | Support migration from Orca workflow state | Implement Herdr prerequisites and legacy-source readiness; preserve evidence, customizations, and snapshots while providing safe refusal, transition, and separately authorized rollout guidance. | Completed | TASK-107 |
| TASK-109 | Qualify Herdr migration and promote documentation | Qualify the candidate through local and native checks under the accepted verification limits; remove current Orca dependencies and promote canonical outcomes. | Completed | TASK-106; TASK-107; TASK-108 |

## EPIC-021: Adopt supervised agent orchestration

**Status:** `Completed`

Adopt an Orchestrator, Judge, and Workers model across the Task, Goal,
Validation, Design, and War-room Procedures after `EPIC-020`. The main agent
allocates work, manages agent lifecycles and authority, and records Podway
progression. Workers perform bounded research, analysis, implementation, and
checks. A persistent Judge assesses node, Task, and Epic goals from canonical
criteria and original evidence; Worker delivery alone cannot establish success.

Use Codex and Claude host-native subagents first. Preserve technical review
routes and their native reviewer topology, budgets, finding dispositions, and
correction authority. The Primary accepts complete native Worker deliveries and
Judge reports under their placement checks and authority, then completes their
Actions. Semantic progression uses the applicable Judge verdict without
repeating the assessment or recursively judging the report. Reconnect existing agents
when possible; otherwise reconcile uncertain work and restore goals, evidence,
and assessment state before replacement. Allow parallel research and sequential
implementation on a shared checkout.

The candidate implements native mappings and all five workflow integrations for
the planned v0.1.19 release with EPIC-020. No Podway core change is planned.
Preserve the Herdr migration, existing approval boundaries, admitted session
snapshots and repository customizations. Installation, activation, commits and
publication retain their applicable authority.

**Canonical Outcomes:** [Agent orchestration](../specs/agent-orchestration.md), [Workflow runtime](../architecture/workflow-runtime.md), [ADR-0009](../architecture-decision-records/0009-supervised-agent-orchestration.md), [Orchestration contract](../../plugins/aquarium/references/agent-orchestration.md), [Native mappings](../../plugins/aquarium/references/native-agent-mappings.md), [Procedure node contracts](../../plugins/aquarium/references/procedure-node-contracts.md)

All five candidate Procedures require Worker delivery and report-only Judge
assessment before Primary semantic Decisions. Recorded bounded Codex and Claude
scenarios cover delivery, separate Action completion, phase Decisions and the
supported recovery boundaries. Their qualification applies only to the original
operative inputs; changed role snapshots require fresh native acknowledgement.
Initial Agent, inner-model and Codex dispatch-ACK loss and arbitrary outliving
descendants remain unqualified. Installed snapshots retain their admitted rules.
Exact candidate upgrade in UTM remains a separate pre-release gate.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-110 | Define orchestration contracts | Define roles, Judge lifetime and authority, canonical criterion coverage, technical review boundaries, handoffs, and recovery. | Completed | EPIC-020 |
| TASK-111 | Integrate native delegation | Add report-only Judge and Worker guidance; qualify actual Codex and Claude dispatch, configuration, result acceptance, settlement, and recovery against Podway delegation. | Completed | TASK-110 |
| TASK-112 | Rebuild Task execution | Rebuild the Task Procedure, handler, and phase contracts around Worker candidates, Judge assessments, and verdict-driven rework while preserving authority and commit handoffs. | Completed | TASK-111 |
| TASK-113 | Rebuild Epic execution | Rebuild the Goal Procedure and epic-handler with Judge continuity across member Tasks, integration criteria, internal validation, and final overall acceptance. | Completed | TASK-112 |
| TASK-114 | Rebuild Epic validation | Rebuild the Validation Procedure and independent validator with a fresh Judge, direct evidence, technical review aggregation, and scoped corrections. | Completed | TASK-113 |
| TASK-115 | Rebuild design and diagnosis | Rebuild Design and War-room role handoffs while preserving the Ouroboros leaf contract, exact document approval, and product implementation boundaries. | Completed | TASK-111 |
| TASK-116 | Align compatibility and recovery | Align all five sources, versioning, inspectors, observation contracts, reconnect and restoration, immutable snapshots, and customized Procedure compatibility. | Completed | TASK-112; TASK-113; TASK-114; TASK-115 |
| TASK-117 | Qualify and promote outcomes | Qualify the combined candidate's local, native, and bounded both-host workflow outcomes; complete delegated functional verification and promote canonical contracts for subsequent Epic validation and closeout. | Completed | TASK-111; TASK-116 |

All member Tasks and Epic validation are complete. Master accepted
the overall Epic outcome. The [agent orchestration specification](../specs/agent-orchestration.md)
owns the qualified candidate behavior and its limits; Git history retains the
settled execution dossier.

## EPIC-022: Adopt Podway v0.2.14

**Status:** `Completed`

Raise the Podway floor to stable v0.2.14 with no version upper bound for Aquarium v0.1.19. Adopt Direct execution, native identity and outcome recovery, update setup inspection and preserve the full Procedure qualification inventory. This is breaking: existing users need the new CLI and paired skill, original-writer retirement where applicable, and an explicitly confirmed fresh-runtime reset for incompatible workspaces. Exact candidate installation and functional verification must pass in UTM before release.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md#podway-readiness), [Local interfaces](../specs/local-interfaces.md), [Podway integration](../../plugins/aquarium/references/podway-integration.md), [Tool catalog](../../plugins/aquarium/references/tool-catalog.md#podway), [Testing contract](../../TESTING.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-118 | Align the released Direct contract | Compare v0.2.12, v0.2.13 and v0.2.14; adopt the lower-bound-only support and upgrade contracts. | Completed | External Podway v0.2.14 release; EPIC-021 |
| TASK-119 | Update setup inspection | Validate single-CLI identity, workspace health and native contracts without service or mode assumptions. | Completed | TASK-118 |
| TASK-120 | Replace the compatibility runtime | Run the official v0.2.14 CLI against disposable fixtures, preserving Procedure scenarios and checking outcomes and removal replay. | Completed | TASK-119 |
| TASK-121 | Qualify and promote the combination | Verify exact artifacts, local checks, selected Herdr review and UTM installed workflows; promote documents and settle closeout after actual acceptance. | Completed | TASK-120 |

Master accepted the overall Podway support outcome after agent-operated verification.
The canonical contracts retain the installed qualification limits and separate
pre-release requirements; Git history retains the settled execution dossier.

## EPIC-023: Adopt Mulgae v0.1.25

**Status:** `Completed`

Raise the Mulgae floor to stable v0.1.25 and align setup, live-source review, failure handling and promoted evidence. This is breaking: users need the matching CLI and skill, deliberate Config v5 migration and compatible managed Procedures. Historical artifacts and admitted snapshots retain their original meaning. Exact candidate upgrade and skill functional verification in UTM remain required before release.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md), [review routing](../specs/review-routing.md), [evidence residency](../../plugins/aquarium/references/evidence-residency.md), and [testing contract](../../TESTING.md#mulgae-v0125-adoption).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-122 | Adopt release and configuration contracts | Raise the release and envelope floors, align Config v5 setup and preserve private diagnostic boundaries. | Completed | External Mulgae v0.1.25 release |
| TASK-123 | Adopt live-source review | Replace capture/replay execution with native targets, source evidence, project binding and explicit failed-review continuation. | Completed | TASK-122 |
| TASK-124 | Add promoted evidence v2 | Preserve native source identity and consistency in durable packages and align hardening and commit handoffs. | Completed | TASK-123 |
| TASK-125 | Align and verify Mulgae adoption | Align Procedure sources and documentation, verify scoped UTM integration, and retain separate combined-release qualification. | Completed | TASK-122; TASK-123; TASK-124 |

Master directed completion of the scoped Mulgae adoption after Opus/Sonnet review, correction verification and agent-operated UTM checks. The canonical contracts retain the verification limits and the separate pre-release requirements.

## EPIC-024: Restore native agent workflows and add manual VM release acceptance

**Status:** `Completed`

Remove the native-qualification startup blocker from ordinary Aquarium workflows, group harness-native Worker and independent Judge work at meaningful boundaries, and add reusable manual UTM release-acceptance scenarios. Complete functional verification during development; release acceptance checks whether the existing installed system can upgrade and start real work. This Epic verifies Codex only and has no Haepari or Podway producer-change dependency.

This is a breaking managed-Procedure update. Preserve existing custom files and immutable session snapshots; apply new sources through authorized managed updates and compatible successor sessions. Existing formal delegation retains its native receipt requirements.

**Canonical Outcomes:** [Native orchestration](../specs/agent-orchestration.md), [ordinary roles and recovery](../../plugins/aquarium/references/ordinary-agent-orchestration.md), [Procedure node contracts](../../plugins/aquarium/references/procedure-node-contracts.md), [production status](../../plugins/aquarium/references/production-status.md), [testing](../../TESTING.md#manual-vm-release-acceptance), and [VM scenarios](../../tests/vm/release-acceptance.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-126 | Define harness-native role and recovery contracts | Define grouped roles, ordinary v2 evidence contracts, recovery and breaking-update boundaries. | Completed | EPIC-023 |
| TASK-127 | Implement grouped roles and remove startup qualification blockers | Align all five Procedure sources, handlers, report consumers, renderers, validators and setup diagnostics without weakening formal delegation. | Completed | TASK-126 |
| TASK-128 | Add manual VM release acceptance and reusable scenarios | Implement the guest-side test-vm entrypoint, fixed fixtures, truthful outcomes and release-handler guidance using tests/vm. | Completed | TASK-127 |
| TASK-129 | Verify workflow recovery and release readiness | Verify development functionality, keep release acceptance separate, and promote accepted canonical outcomes. | Completed | TASK-127; TASK-128 |

## EPIC-025: Align review strategies with delivery goals

**Status:** `Completed`

Use review to deliver usable software that satisfies the original Epic and
Task goals. Define separate strategies for scoped, economical Mulgae review,
similar-capability Independent Review, and cross-AI Herdr review teams.
Recommend a route from work size, difficulty, impact and uncertainty, preserve
Master's selection, and add UI/UX expertise when the work affects user
interaction. Carry finding decisions, reasons, corrections and verification
into the next authorized review.
Establish result handoffs for each supported transport: confirm production and
submission at the sender, readback at the receiver, and same-operation recovery
when delivery fails instead of repeating the review.

Build on the completed EPIC-024 ordinary v2 contracts and existing local
settlement. This is a breaking managed-Procedure update: preserve existing
custom files and session snapshots, and use authorized updates and compatible
successors. Focus verification on result discovery, collection and handoff;
this Epic adds no dedicated VM E2E suite or review-quality benchmark. Existing
candidate-installation and release-verification policy still applies.
Master accepted the source implementation after static reviews and verified
local corrections. Installed functional results remain separate from this
source closeout and subject to the existing pre-release policy.

**Canonical Outcomes:** [Review strategies](../../plugins/aquarium/references/review-strategy-contract.md), [result handoffs](../../plugins/aquarium/references/review-result-handoff.md), [review routing](../specs/review-routing.md), [finding disposition](../../plugins/aquarium/references/finding-disposition.md), [Herdr supervision](../../plugins/aquarium/references/herdr-supervision.md), [skill verification guidance](../implementation-tips/changing-skills.md#review-result-handoffs), and [testing contract](../../TESTING.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-130 | Define goal-centered review strategies | Apply ordinary goal-preserving assessment to common review inputs and finding admission; define the three strategies and capability-preserving correction. | Completed | EPIC-024 |
| TASK-131 | Recommend and select review routes | Recommend a route at handler or validator startup from scope and judgment cost; record Master's choice through the existing plan or envelope approval. | Completed | TASK-130 |
| TASK-132 | Align scoped Mulgae review | Connect focused native roles and their aggregate coverage to the original goal while preserving provider configuration and artist coverage. | Completed | TASK-130 |
| TASK-133 | Add UI coverage to Independent Review | Retain three fresh base reviewers and add a UI/UX specialist for UI-related work; collect the complete participant set as one review operation. | Completed | TASK-130 |
| TASK-134 | Enable cross-agent Herdr review teams | Let a fresh cross-AI main reviewer use multiple native subagents, including a UI/UX specialist when applicable, and return their evidence with its synthesis. | Completed | TASK-130 |
| TASK-135 | Establish review-result and decision handoffs | Define transport-specific production, submission and receiver readback; recover existing results before considering fresh review, and carry finding decisions and correction evidence into subsequent Briefs. | Completed | TASK-131; TASK-132; TASK-133; TASK-134 |
| TASK-136 | Verify review workflows and promote documentation | Review delivery, readback and same-operation recovery contracts; use focused fixtures where executable interfaces own the behavior, and promote canonical outcomes without a dedicated VM E2E suite. | Completed | TASK-135 |

## EPIC-026: ADAPT: Goal-adaptive Procedure orchestration

**Status:** `Completed`

**Canonical Outcomes:** [Adaptive contracts](../../plugins/aquarium/references/adaptive-procedures.md), [mapped execution and recovery](../../plugins/aquarium/references/adaptive-execution.md), [consented preservation](../../plugins/aquarium/references/procedure-promotion.md), [local interfaces](../specs/local-interfaces.md#activated-adaptive-execution-consumer), [architecture](../architecture/README.md), [acceptance scenarios](../../TESTING.md#adaptive-acceptance-scenarios), and [installed verification](../../tests/vm/README.md#adaptive-development-verification).

Let `task-handler`, `epic-handler`, `epic-validator`, `new-feature`,
`new-project`, `refactor` and `war-room` select, author and compose Procedures
for their actual goals. Reuse suitable complete definitions or fragments while
preserving original requirements, independent assessment, current review
strategies, native result delivery and each workflow's effect boundaries.

The approved execution envelope covers automatic selection, bounded authoring,
validation, local retention and adoption. After successful use and assessment
of future reuse value, ask Master whether to preserve the whole definition or a
useful fragment in the repository's reusable library. Specific promotion consent
is required even when broad file-editing or commit authority exists. A declined
promotion changes no tracked file and does not request local recovery deletion.
Present preservation candidates at closeout, then apply tracked promotion after
the original result and Podway finalization, with its own explicit commit scope
when committing. Content consent and commit authority may be requested together.
Use the native atomic preserve-start path only after consent to an unexpected
running-session topology replacement. Declared rework and approved normal
successor sessions continue without repeated questions.

Build on completed EPIC-024 and EPIC-025 source contracts. The planning baseline
is `4840434b80da08e8f18302d80515a880947ecca8`; later improvements must be preserved.
Edit Aquarium only and use supported released Podway Procedure v2. No Podway
producer change, optimization completion, live graph mutation, Haepari service,
central catalog or new native-authentication system is required.

This is a breaking Aquarium workflow/admission update, not a release assignment.
Preserve legacy/custom/formal sources and immutable sessions. Keep candidate
installation and observed handler verification in the dedicated UTM VM under
separately applicable authority. Reuse the existing VM driver and keep complete
development functionality separate from release upgrade/startup smoke.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-137 | Establish adaptive contracts and preservation baseline | Define native success and capability obligations, conditional Task phases, source authority, binding/fragment identities and exact recovery, suitability and promotion policies; preserve EPIC-024/025. | Completed | EPIC-024; EPIC-025 |
| TASK-138 | Admit selected Procedure definitions | Separate adaptive session/route admission from five-ID and five-file coupling; ship the minimal atomic writer and exact-key resolver, preserve adopted customization, and prove the known-source native start/resume slice. | Completed | TASK-137 |
| TASK-139 | Select and author work-specific Procedures | Implement fit-based reuse and bounded generation, original-source coverage, approved preparation and selected-review preservation without new native qualification prerequisites. | Completed | TASK-138 |
| TASK-140 | Compose reusable Procedures and fragments | Resolve typed ports and namespaces without changing operation identities; materialize self-contained Procedure v2 candidates and validate work-fragment versus session-control responsibilities. | Completed | TASK-139 |
| TASK-141 | Qualify structure and independent plan suitability | Verify native achieved outcomes, assessment/effect order, review control and acceptance provenance with positive/negative/not-established cases; integrate exact suitability without duplicate Judge cycles. | Completed | TASK-140 |
| TASK-142 | Integrate adaptive delivery and validation | Activate Task/Goal/Validation with mapped conditional phases and working recovery; preserve reviewer teams, in-session route control, local settlement, native outcomes and acceptance/finalization boundaries. | Completed | TASK-141 |
| TASK-143 | Integrate adaptive design workflows | Adapt new-feature, new-project and refactor with upstream QA, exact-diff approval, non-implementation and non-Git/opt-out boundaries. | Completed | TASK-142 |
| TASK-144 | Integrate adaptive diagnosis | Activate diagnosis with safe reproduction and truthful incomplete/no-work delivery; implement shared consented atomic supersede and amend conflicting lifecycle rules without resetting authority. | Completed | TASK-143 |
| TASK-145 | Complete promotion, recovery and installed-test preparation | Finish cross-family recovery, post-finalization consent-based promotion and guidance compatibility; complete and commit VM driver/fixtures, source-pinned regressions and adaptive checkpoints for TASK-146. | Completed | TASK-144 |
| TASK-146 | Verify adaptive orchestration and promote outcomes | Observe integrated functionality across seven handlers on committed predecessor implementation/test artifacts; verify failure, recovery and promotion, route defects to their owners, and prepare actual Epic acceptance. | Completed | TASK-145 |

Each Task includes focused verification and affected documentation.
[TESTING](../../TESTING.md#adaptive-acceptance-scenarios) owns durable scenario IDs
and requirements; this table alone owns ordering, dependencies and lifecycle.
Task-local helper/native checks remain distinct from official compatibility and
installed checks. Installed observations use committed candidate and verification
artifacts. Master accepted completion using the full local checks on `1d82d7b`,
focused correction checks and bounded installed native and manual observations
for Task, Goal, Validation, Design and Diagnosis. The installed runtime and
VM-driver sources match the current candidate. Supplemental manual observations
do not constitute whole-collector passes. Earlier Project and Refactor
observations apply only to unchanged behavior; their full paths were not rerun
for the later candidate. Codex was the observed harness. Other harnesses,
official distribution compatibility and release QA remain unverified. Git
history retains the settled implementation dossier.

The revised acceptance covers native goal outcomes instead of terminal labels,
minimal semantic capability signatures, forward changes after assessment,
review control and user-versus-delegated acceptance, and exact binding recovery.
Equivalent noncanonical graphs and approved custom roots remain supported.
Optional library files do not become repository obligations by existing, and
preservation does not require new native authentication or extra routine review.

## EPIC-027: Add native Epic Squad collaboration

**Status:** `Completed`

Add explicitly invoked `epic-squad` delivery through the current Coordinator's
native subagents as the first phase of one role-configurable workflow. Deliver
correct, maintainable, extensible and responsive software through bounded plans,
independent assessment and proportionate verification. Product behavior and
architectural quality take priority over validators, harnesses and process
artifacts. Deliver each Task with an authorized local commit, then independently
assess the assembled Epic before asking for overall user acceptance.

The Task Evaluator owns detailed plan review; the Epic Evaluator checks every
Task plan's direction, prior-output use and downstream handoff. Standard first
plan/result reviews use TE plus one independent Task Operator; elevated work uses TE
plus two. Both plan scopes precede implementation without a third routine plan
review. First completion assessments, Coordinator review and due checks may run
concurrently on the same fixed candidate. Final Epic review remains independent.

Resolve current defects and mandatory evidence gaps before affected acceptance;
record independent future improvements in the canonical deferred-work owner.
Separate test scope from review scope. Eligible prose, expectation and locally
verifiable corrections use focused checks and closure without full re-review.
Other changes refresh only affected judgments; re-engage EE for cross-Task impact
or its outstanding finding. Preserve first assessments, mandatory repository
gates and honest evidence applicability. Support tooling needs a current purpose
and a sufficient stopping point, including work proposed by the Coordinator.

Assess missing requirements and unjustified additions in both plans and results.
Every role, including reviewers and the Coordinator, must justify material
additions. Allow internal work needed to fulfill existing requirements. Product
scope expansion or material changes to the design direction need the user's
decision, reusing existing authority when applicable. Start each Task with new
Task Operator and Task Evaluator instances and fresh conversations where supported.
Keep same-Task contexts recoverable through verified completion and retain the
Epic Evaluator's context across Tasks.

Unify human-facing role names across `epic-squad` and `epic-handler` as Coordinator,
Epic Evaluator, Task Evaluator, Task Operator and Support Operator. Handler's
single logical evaluator becomes Epic Evaluator and its Worker/Executor becomes
Task Operator. Do not introduce a separate Task Evaluator, mandatory support
participant or Squad review panel into Handler. Preserve both workflows' actual
role duties, machine identifiers and admitted sessions; `epic-validator` keeps its
own contract. Squad has its own completion procedure; a separate cold-validator
session remains an explicitly selected additional check. Reuse existing
adaptive Goal/Validation and commit contracts under Squad's actual workflow
owner, with Podway enabled by default and explicit opt-out supported. Aquarium
owns Squad Procedure/binding changes and role dispatch; no Podway engine, CLI or
API extension is a prerequisite. Expose plan readiness, candidate assessment,
correction routes and finalization, with multiple assignments inside one active
node where useful. Preserve native rework invalidation and record current evidence
compositions explicitly. Optional Support Operators gather facts or run assigned
checks, never supply verdicts or add an approval stage.
Omitted role profiles select native execution. Recognize explicit CLI/model
profiles but report their execution as unsupported until their required
Herdr/mixed execution, commit and recovery integration from EPIC-028 is complete.
Changing the selected route requires user direction. Preserve native-only
delivery while the extension develops.

**Canonical Outcomes:** [Native Epic Squad collaboration](../specs/agent-orchestration.md#native-epic-squad-collaboration-source)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-147 | Establish collaboration contracts and native readiness | Define product quality, shared Squad/Handler role names and mapping, optional support, risk-based first assessments, purpose-bound work, correction/deferral and evidence reuse, node mapping and native readiness; preserve existing handler behavior. | Completed | EPIC-026 |
| TASK-148 | Implement native Squad collaboration | Implement Task teams, both plan scopes, independent/concurrent result intake, One Active Writer, bounded support and focused correction/deferral; align Handler role wording without adding roles or checkpoints; preserve first assessments and block unimplemented explicit routes. | Completed | TASK-147 |
| TASK-149 | Integrate Squad execution and commit authority | Qualify Squad Goal/Validation definitions and bindings, map shared role names to retained machine contracts, expose plan/correction boundaries and carry original assessments plus verified deltas to commit; support no additional technical review and preserve old callers/snapshots. | Completed | TASK-148 |
| TASK-150 | Complete Squad integration and recovery | Deliver Epic integration, scoped seam correction, post-commit inspection and user-accepted closeout; recover evidence applicability, closures, deferred work and pending operations without blanket reassessment or effect replay. | Completed | TASK-149 |
| TASK-151 | Verify Squad and promote documentation | Observe native delivery, scoped corrections, evidence reuse/recovery and necessary support; verify shared role names with Handler's single evaluator and behavior preserved; measure repeated work from existing records and promote implemented contracts with assurance limits. | Completed | TASK-150 |

## EPIC-028: Extend Epic Squad with Herdr and mixed collaboration

**Status:** `Completed`

Extend the existing `epic-squad` skill and workflow owner after EPIC-027 is
complete. Resolve each role independently: omitted profiles use the Coordinator's
native agents; explicit CLI/model profiles use Herdr even when they match the
Coordinator. An effort omitted from an explicit profile defaults to `high`,
while native roles match the Coordinator's current model and effort.

Use the same five role names for native, Herdr and mixed delivery. Support common
or scoped Evaluator profiles, Task Operator pools and optional Support Operator
profiles. The Coordinator directly manages distinct Epic and Task
Evaluators. Reuse the same first/correction assessment, support-work, deferral,
verification, Writer, Podway and commit policies for native, external and mixed
roles. Execution routes do not create separate Procedure policies or extra reviews.
Verify available model/effort/permission effects on launch, resume and transfer;
report unsupported settings without inventing enforcement harnesses or editing
host defaults. Profile or route changes need user direction. Retain original
results, current applicability, configurations and pending work across recovery.
Do not add a second skill or owner.

**Canonical Outcomes:** [Squad instruction source](../../plugins/aquarium/skills/epic-squad/SKILL.md),
[roles and configuration](../../plugins/aquarium/references/epic-squad-native.md),
[collaboration](../../plugins/aquarium/references/epic-squad-collaboration.md),
[execution and recovery](../../plugins/aquarium/references/epic-squad-execution.md),
[orchestration specification](../specs/agent-orchestration.md#native-epic-squad-collaboration-source),
and [installed verification and limits](../../tests/vm/README.md#task-156-candidate-observations).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-152 | Resolve Squad profiles and capabilities | Resolve omitted/explicit profiles, common/scoped Evaluators, Task Operator and optional Support Operator pools, and native CLI/model/effort controls; preserve requested inputs and report unsupported settings without probe frameworks. | Completed | EPIC-027 |
| TASK-153 | Implement Squad Herdr and mixed execution | Extend the same entrypoint with verified helper allocation, distinct Evaluators, optional support and same/cross-CLI combinations; retrieve independent original results and verify supported launch/resume/Writer controls. | Completed | TASK-152 |
| TASK-154 | Extend Squad delivery and commit flow | Reuse Squad's owner, shared role names, first assessments, correction closure, bounded support, deferred work and evidence applicability for mixed roles; preserve Writer/commit authority, native-only bindings and no additional technical review. | Completed | TASK-153 |
| TASK-155 | Complete Squad mixed recovery and configuration reporting | Recover native/external operations and settled correction evidence without replay, settle modifying descendants, retain role routes and observed configuration limits, and clean up only owned helpers without host-wide audits. | Completed | TASK-154 |
| TASK-156 | Verify Squad mixed delivery and promote documentation | Observe named installed mixed delivery with scoped corrections, cross-Task escalation, support and resumed-control limits; verify native-only/legacy preservation and recovery, then promote implemented contracts without overstating unobserved routes. | Completed | TASK-155 |

## EPIC-029: Add directory AGENTS.md documentation indexes

**Status:** `Completed`

Connect implementation features to their canonical requirements, architecture,
decisions and development guidance through scoped directory `AGENTS.md` files.
Keep the root documentation-discovery and update rules with `dev-setup`.
Make `docs-setup` own directory guidance structure, initial adoption and
migration for both greenfield and brownfield projects. Delivery workflows
maintain the affected guidance before candidate review and commit.

Large existing repositories require an explicitly scoped documentation-adoption
job. Ordinary development setup does not perform a repository-wide feature
analysis. Preserve existing guidance and canonical paths, distinguish initial
coverage from ongoing maintenance, and keep documentation checks separate from
observed agent behavior.

The shared directory-guidance contract and root/new-project source boundaries
are defined. Documentation setup now defines source-grounded guide mappings,
explicit coverage, preservation and migration. Task and Epic delivery now maintain
affected canonical documents and guides before review and preserve the accepted
composition through commit. Cross-workflow path regressions and manual VM
scenarios are prepared under [the testing authority](../../TESTING.md#directory-guidance-verification).
Installed Codex observations cover root setup, scoped adoption, migration and
affected Task/Epic delivery with Podway opted out in the dedicated UTM VM.
Native automatic loading, partial-write recovery, production-scale behavior,
the Podway-backed handler path and complete standalone cold validation
remain unverified.
Structural checks and agent-run observations do not replace Master's functional
verification or release acceptance. Existing projects remain usable before
explicit adoption; a missing directory guide alone adds no workflow blocker.
Source changes do not install the candidate, adopt guidance here or roll it out
to other projects.

**Canonical Outcomes:** [Workflow specification](../specs/workflow-contracts.md#directory-agent-guidance), [component ownership](../architecture/components.md#directory-documentation-flow), [maintenance guidance](../implementation-tips/changing-skills.md#maintain-directory-guidance), [shared contract](../../plugins/aquarium/references/directory-agent-guidance.md), [verification scenarios](../../tests/vm/directory-agent-guidance.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-157 | Define directory guidance ownership and lifecycle | Define scoped guidance, canonical links, root-versus-directory ownership, declared adoption coverage, maintenance and compatibility; verify any executable changes within this Task. | Completed | None |
| TASK-158 | Add directory guidance to documentation setup | Extend audit, bootstrap, adopt and migrate with source-grounded discovery, exact proposals, recorded coverage and preserved rules; include focused tests for this Task's executable changes. | Completed | TASK-157 |
| TASK-159 | Maintain guidance during Task and Epic delivery | Read applicable guidance, update affected canonical documents and indexes before review, and preserve exact reviewed content through acceptance and commit. | Completed | TASK-158 |
| TASK-160 | Add cross-workflow regressions and verification scenarios | Add integration regressions across adoption, migration and delivery; prepare testing-authority updates, manual scenarios and fixtures for installed verification. Earlier Tasks retain their own acceptance tests. | Completed | TASK-159 |
| TASK-161 | Verify installed workflows and promote canonical documentation | Observe candidate-bound setup and delivery in the dedicated UTM VM, record actual verification limits and promote implemented outcomes before Epic closeout. | Completed | TASK-160 |

## EPIC-030: Unify Aquarium delivery across five agent hosts

**Status:** `Cancelled`

**Superseded By:** [EPIC-052](#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode)

**Depends On:** EPIC-048; EPIC-049

Withdrawn and superseded by [EPIC-052](#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) (`Unify Aquarium across AGY, Claude Code, Codex, and ZCode`). The pre-`EPIC-047`–`051` five-host unification plan (including Grok, transitional repository mirrors/redirects, and the retired five-host dossier) is cancelled in favor of direct four-host delivery prioritizing AGY, Claude Code, Codex, and ZCode and cleanly retiring `aquarium-for-*` editions without mirrors or redirects. The original historical scope below is preserved only as withdrawn planning context.

Deliver Codex, Claude Code, Grok, ZCode/GLM and AGY packages from one Aquarium
development and distribution repository. Share workflow meaning, role instructions,
authority and evidence contracts; keep native invocation, configuration, agent
lifecycle and package layout in host-specific implementations. Each generated
package must be self-contained and reproducible without an installation-time
generator or a separately maintained edition source repository.

This is a breaking migration for existing edition users. Execute after
`EPIC-048` and `EPIC-049` complete so `TASK-162` freezes the post-Mulgae-v0.1.28,
`herdr-zcode`, and dual-runtime Herdr baseline once across all five hosts.
Between `EPIC-030` and `EPIC-050` (Podway `>=v0.2.19`, Procedure v3 + Execution
Group v1), whichever lands second reconciles the five-host package baseline
(`TASK-162` if `EPIC-050` lands first; `EPIC-050`'s `TASK-238` if `EPIC-030`
lands first). Likewise, between `EPIC-030` and `EPIC-051` (Sorage `>=v0.1.6`,
three paired skills `use-sorage`, `start-exchange`, and `join-exchange`, and the
59-tool MCP surface), whichever lands second reconciles the five-host Sorage
skill and MCP baseline (`TASK-162` consumes `EPIC-051` Canonical Outcomes when
`EPIC-051` lands first).
Preserve existing Codex
behavior, public workflow names, retained Procedure bytes and admitted sessions;
verify those requirements against exact candidates. Initial qualification covers
all five hosts in the dedicated UTM VM. Model agreement and source checks do not
prove installed support or grant publication and legacy-repository archival.
Existing EPIC-019, EPIC-027 and EPIC-028 keep their own scope and status; none is
an automatic prerequisite. Each Task owns its focused verification before the
integrated qualification Task. Final completion includes the authorized distribution
cutover and Master's overall acceptance.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-162 | Freeze host capabilities and migration acceptance | Record exact sources and native versions (including completed `EPIC-048`, `EPIC-049`, and `EPIC-050` baselines for Mulgae `>=v0.1.28`, `herdr-zcode` + `use-herdr-zcode`, dual-runtime Herdr, and Podway `>=v0.2.19` Procedure v3 + Execution Group v1, plus the `EPIC-051` Sorage `>=v0.1.6` 3-skill and 59-tool MCP baseline if `EPIC-051` completes first), capability and paired-tool availability, installation/authentication feasibility, edition differences and required migration evidence; expose blocking gaps. | Cancelled | EPIC-048; EPIC-049 |
| TASK-163 | Separate shared instructions from host invocation | Define host-neutral entrypoint, implicit-selection and delegation semantics; factor reusable role/phase instructions while preserving public names, native permissions, Procedure bytes and recovery. | Cancelled | TASK-162 |
| TASK-164 | Build host packages and preserve Codex behavior | Allocate all five package identities and roots, implement deterministic self-contained packaging, preserve Codex behavior and extend version/full-light release contracts across outputs. | Cancelled | TASK-163 |
| TASK-165 | Integrate Claude Code | Implement and verify native skill gates, delegation, agents, MCP, hooks and host-scoped discovery without imposing edition workarounds on shared workflows. | Cancelled | TASK-164 |
| TASK-166 | Integrate Grok | Implement and verify native invocation, setup, hooks, agent lifecycle and scoped discovery, including Claude auto-discovery and name collisions. | Cancelled | TASK-164 |
| TASK-167 | Integrate ZCode | Implement and verify native packaging, setup, discoverability and supported roles; keep the Herdr ZCode `executor-only` policy scoped strictly to `$use-herdr-zcode` within its Herdr integration scope. | Cancelled | TASK-164 |
| TASK-168 | Integrate AGY | Implement and verify version-grounded native plugin, staging, hooks, configuration, delegation and skill-limit behavior without assuming Claude parity. | Cancelled | TASK-164 |
| TASK-169 | Qualify five-host installation and recovery | Observe all five exact candidate packages in the dedicated UTM VM, covering discovery, workflow progression, authority failures, coexistence, prior-edition upgrade, state preservation and recovery. | Cancelled | TASK-165, TASK-166, TASK-167, TASK-168 |
| TASK-170 | Cut over single-repository distribution | Extend installed release acceptance, publish through the authorized release lifecycle and migrate legacy distribution to temporary mirrors or redirects followed by authorized archival or read-only retention. | Cancelled | TASK-169 |
| TASK-171 | Promote canonical documentation and close the Epic | Promote accepted contracts and migration guidance, obtain Master's overall acceptance, replace temporary links and delete the dossier only within the approved last-consumer closeout. | Cancelled | TASK-170 |

## EPIC-031: Adopt Coordinator, Evaluator and Executor roles in release workflows

**Status:** `Completed`

Master directed early closeout on 2026-11-07 because a separate Epic proposes a
substantial release-handler redesign. TASK-172 through TASK-175 delivered the
implementation and focused checks. TASK-176 closes with partial actual UTM
verification and explicit unverified scope; this lifecycle decision does not
assert full qualification, release readiness or fulfillment of the original
acceptance suite. See the [verification and closeout record](../../tests/vm/README.md#epic-031-verification-and-directed-closeout).
The original scope below is retained as historical intent.

Extend ordinary v3 orchestration to `release-handler`. The Coordinator retains
scope, actual approvals, commit and publication control; Executors deliver
bounded preparation, edits, checks and corrections; an independent report-only
Evaluator assesses original release requirements and current evidence at plan,
QA readiness, publication readiness and publication completion boundaries.

Preserve repository release policy, full/light distinctions, release-QA scenario
agents and original verdicts, exact candidate bindings, gate convergence and
publication recovery. Evaluator passage supplies no execution or publication
authority. Publication readiness follows repository-defined gate/commit order and
must hold before the first publication mutation. Treat the mandatory continuation
contract change as breaking: finish active releases before updating, and run
installation-dependent verification only in the dedicated UTM VM. Each
implementation Task owns its focused checks. Integrated verification does not
replace them or Master's overall acceptance.

Begin after EPIC-019 completes its pilot and canonical adapter handoff, and build
on completed EPIC-024 and EPIC-026 contracts. EPIC-030 retains ownership of
multi-host packaging and distribution and is not a prerequisite.
Between EPIC-030 and this Epic, whichever lands second reconciles the current output inventory, shared
release contracts and verification scenarios without assuming new host support.
The original registration authorized documentation only. The delivered
implementation and partial installed observations are recorded in the canonical
outcomes and directed closeout above.

EPIC-019 supplies the completed Haepari setup, VM adapter and policy cutover through Canonical Outcomes. This Epic requires those inputs and verifies their integration with release roles using original Job/result/cleanup evidence and native queue/recovery; there is no pre-adoption manual qualification route within this Epic. EPIC-032 follows this Epic and owns Aquarium-guided tool verification and the distinct native Mulgae advisory integration. Podway, Dolgorae, Gaori and Sanho may perform their tool-owned aquarium-dev cleanup in parallel without waiting for this Epic. No second scheduler, report schema or review-lock wrapper is introduced. Assessment success, native outcome and resource return remain separate states.

**Canonical Outcomes:** [Release roles and assessments](../../plugins/aquarium/skills/release-handler/references/release-orchestration.md), [preparation and QA](../../plugins/aquarium/skills/release-handler/references/release-preparation.md), [gate convergence](../../plugins/aquarium/skills/release-handler/references/gate-convergence.md), [publication recovery](../../plugins/aquarium/skills/release-handler/references/publication-recovery.md), [verification contract](../../TESTING.md#release-orchestration-verification), and [actual verification and limits](../../tests/vm/README.md#epic-031-verification-and-directed-closeout).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-172 | Define release orchestration and authority boundaries | Reuse ordinary v3 roles and four assessments; identify applicable VM path, resource, occupancy and cleanup ownership alongside gate order, evidence and preserved approvals. | Completed | EPIC-019; EPIC-024; EPIC-026 |
| TASK-173 | Integrate release preparation and QA handoffs | Delegate bounded preparation and corrections, assess exact QA-ready candidates and any policy-due original VM evidence without changing QA verdicts or confirmation authority. | Completed | TASK-172 |
| TASK-174 | Integrate release gates, publication and recovery assessments | Support both gate/commit orders and original result binding; reconcile an existing Haepari Job before Executor replacement or redispatch and preserve cleanup evidence, convergence and publication authority. | Completed | TASK-173 |
| TASK-175 | Prepare integrated regressions and manual verification scenarios | Prepare native-role scenarios for both gate orders, bounded release-handler startup, and applicable VM queue/manual hold/cancel/reconnect/cleanup failures without duplicate dispatch. Earlier Tasks retain focused checks. | Completed | TASK-174 |
| TASK-176 | Verify installed release orchestration and promote outcomes | Record actual installed/native observations and their limits; close at Master's direction with remaining qualification unexecuted. | Completed | TASK-175 |

## EPIC-032: Adopt Haepari across integrated tools

**Status:** `Completed`

Aquarium completed the shared Haepari verification guidance and accepted bounded native evidence for Podway, Mulgae, Gaori, Sorage, Sanho, Seongge and Gaebokchi. Release, Task, Epic, Squad and Validation workflows share the verification route, original-Job recovery and consumer-cleanup contract. Local checks and offline release QA retain their existing routes. Mulgae `>=v0.1.27` owns the native CLI/MCP advisory lock; Aquarium adds no outer review-lock wrapper.

TASK-091 through TASK-095, TASK-098 and TASK-099 are Completed with their distinct commits, native finalizations and original evidence. Master deferred TASK-096 (Dolgorae) and TASK-097 (Gul) to the [future adoption candidate](../todo/README.md#dolgorae-and-gul-adoption), which retains their complete scope and compatible-backend requirement. Neither product is qualified by this Epic or required for its completion.

The assembled integration review reused applicable Task results and preserved their source, binary, complete skill, profile, environment, failure, recovery and cleanup limits. Historical direct runs remain direct evidence; unobserved manual skill/workflow behavior and installed combinations remain unverified. No new aggregate managed PASS, host activation or official-distribution qualification is claimed.

The seven blanket Sorage evidence requests remain withdrawn. Original TASK-091/M1 history and the distinct Mulgae exchange are preserved in the rollout record. A concrete producer defect still requires an explicitly authorized scoped correction.

EPIC-033 consumes the seven-tool inventory and two Deferred entries, qualifies the exact installed/upgrade combination, simplifies Haepari integration and retires shared legacy infrastructure. Every actual legacy reference, including one from a deferred product, still requires safe detachment or verified absence. The [v0.1.23 release prerequisite](#v0123-release-prerequisite) remains in force.

**Canonical Outcomes:** [Workflow verification routing](../../plugins/aquarium/references/haepari-integration.md#workflow-verification-routing), [native Mulgae coordination](../../plugins/aquarium/references/mulgae-review-contract.md), [accepted rollout records and inventory](../ops/integrated-tool-rollout.md), [test and manual-verification limits](../../TESTING.md), [original VM observations](../../tests/vm/README.md), and [deferred adoption scope](../todo/README.md#dolgorae-and-gul-adoption).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-091 | Freeze producer packets and accept Podway | Freeze packets from completed EPIC-019/031 outcomes, reuse the early cleanup exchange, request any remaining scope and accept actual implementation, skill/migration and native detachment evidence. | Completed | EPIC-031; TASK-090; external Podway implementation return |
| TASK-092 | Adopt the released native Mulgae lock | Reuse the existing producer implementation exchange; adopt the actual released CLI/MCP advisory lock and matching skill, verify the due native cases and Aquarium workflow use, then update the supported floor without an outer wrapper. | Completed | TASK-091; released Mulgae native lock and matching skill |
| TASK-093 | Integrate Aquarium guidance and verify Gaori | Inspect and complete missing Haepari routing in release-handler, epic-handler and epic-squad once; verify Gaori through existing commands and both native skills, reusing completed cleanup and checks. | Completed | TASK-091 |
| TASK-094 | Verify Sorage through Aquarium | Use existing guest-safe CLI/MCP/skill checks with synthetic broker/configuration/Vault state and recovery; preserve independent host coordination and result collection. | Completed | TASK-093 |
| TASK-095 | Verify Sanho through Aquarium | Record bounded native CLI and complete skill identities, reused migration/cleanup, and preserved foreign Git state. [Rollout record](../ops/integrated-tool-rollout.md#task-095-sanho). | Completed | TASK-093 |
| TASK-096 | Verify Dolgorae through Aquarium | Deferred by Master until a separate adoption Epic selects a release-ready product; preserve original scope and existing cleanup evidence. [Re-entry candidate](../todo/README.md#dolgorae-and-gul-adoption). | Deferred | TASK-093 |
| TASK-097 | Verify Gul through Aquarium | Deferred by Master until a separate adoption Epic selects release-ready Gul and its compatible Dolgorae backend. [Re-entry candidate](../todo/README.md#dolgorae-and-gul-adoption). | Deferred | TASK-093; exact compatible Dolgorae backend on re-entry |
| TASK-098 | Verify Seongge through Aquarium | Record the exact source-built CLI and complete skill, 11 offline behavior/migration/recovery cases, supported backend evidence and preserved manual/live limits. [Rollout record](../ops/integrated-tool-rollout.md#task-098-seongge). | Completed | TASK-093; exact supported backend |
| TASK-099 | Verify Gaebokchi and finish the inventory | Record the exact Gaebokchi CLI/skill and applicable native evidence, and the seven participating tools' inventory with two Deferred entries. [Rollout record](../ops/integrated-tool-rollout.md#task-099-gaebokchi). | Completed | TASK-092, TASK-093, TASK-094, TASK-095, TASK-098 |

## EPIC-033: Qualify the combined environment and retire the development channel

**Status:** `Completed`

Begin after completed EPIC-032 and consume EPIC-019, EPIC-031 and EPIC-032 Canonical Outcomes. Existing TASK-100 through TASK-102 own exact whole-combination installed/upgrade verification, shared VM and released Mulgae lock behavior, original Job evidence consumed by release assessments, common legacy source cleanup and separately approved final host removal. Individual tool qualification does not establish combined compatibility. TASK-100 owns bounded Aquarium corrections and conditional producer correction requests through EPIC-032's promoted protocol when a concrete native defect requires producer work; it verifies the corrected artifact and exact combination. Preserve native outcomes, manual gaps, meaningful prior state and production/history boundaries.

This Epic must fulfill the [v0.1.23 release prerequisite](#v0123-release-prerequisite) before that release can proceed. Reuse early cleanup results from the four tools after EPIC-032 has accepted their applicable evidence; re-verify changed or missing behavior without repeating unchanged work. Shared source and host removal still wait for all consumers to detach and for their required evidence.

This Epic also simplifies the accumulated Haepari integration before final acceptance. TASK-100 identifies redundant Aquarium layers, validators and harness code; TASK-101 removes or simplifies them and their obsolete tests, retaining code with a concrete consumer requirement. Delegate native Job and lock behavior to Haepari. TASK-102 verifies the final simplified combination, including recovery and cleanup; earlier passes do not qualify changed code. This planned work does not claim that EPIC-019 already delivered a minimal implementation or authorize immediate host activation.

The linked canonical owners retain this Epic's historical and migration requirements. Required independent validation, Master's actual overall acceptance and final consumer settlement gate deletion of this Epic's dossier and the settled legacy dossier under their exact closeout envelope. EPIC-002 remains Cancelled and completed Task history stays intact. Earlier Epic dossiers are already settled; no earlier Epic is reopened merely to finish this sequence.

**Canonical Outcomes:** [TASK-100 combination observations](../../tests/vm/README.md#task-100-combination-observations), [TASK-101 transition and reduction handoff](../ops/haepari-vm-verification.md#task-101-transition-and-reduction-handoff), [TASK-102 qualification and acceptance binding](../../tests/vm/README.md#accepted-source-and-acceptance-binding), [bounded released-host observation](../ops/haepari-vm-verification.md#task-102-bounded-host-observation), [Retirement specification](../specs/development-channel.md), [Testing contract and evidence limits](../../TESTING.md).

TASK-100 records native P/Q PASS, complete evidence and verified cleanup for committed Aquarium payload `c783a6d` plus separately sealed harness, profile and input bytes. The finite installed/upgrade, lock, assessment-boundary and cleanup observations preserve original negative and global/future states. Whole historical EPIC-031 and native guest-handler replacement remain unverified. That original capture distinguished host managed Codex daemon `0.168.0` from the rehearsed CLI `0.167.2` and left daemon refresh and settlement of its 30 Aquarium MCP consumers unrehearsed. These are historical observation limits, not a new assertion of current daemon or actor state. TASK-101's separately approved native transition, source reduction and exact-path removal retain their original observation limits in its canonical handoff. TASK-102's changed installed candidate, original P timeout, original Q PASS, bounded recovery and delegated functional/overall-acceptance state are owned by the linked qualification record. Earlier missing observations are not retroactively relabelled by later evidence.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-100 | Reconcile the full combination and upgrade path | Verify the exact installed/upgrade combination, shared VM, native review lock, release assessment inputs and cleanup; identify redundant integration layers and own bounded corrections and corrected producer returns. | Completed | EPIC-032; TASK-099 |
| TASK-101 | Retire shared legacy source and simplify Haepari integration | Remove redundant layers, validators, harness code and obsolete tests alongside common legacy dependencies; preserve required behavior and production history, with final host cleanup separately approved. | Completed | TASK-100 |
| TASK-102 | Cold-validate, promote documentation and close out | Verify the final simplified combination's managed VM, released Mulgae lock, recovery and cleanup behavior; obtain actual overall/manual acceptance, promote durable contracts and settle dossiers at last-consumer closeout. | Completed | TASK-101 |


## EPIC-034: Adopt Podway v0.2.15 and contract generation 2

**Status:** `Completed`

Raise the supported stable release floor to v0.2.15 without an upper bound, pin the official runtime skill, and select contract generation 2 throughout current Aquarium integrations. This is breaking: existing v0.2.14 runtime state requires its original writer and an explicitly authorized fresh-runtime reset before use with the new writer. Candidate installation and functional verification must pass in the dedicated UTM VM before support is accepted.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md#podway-readiness), [Local interfaces](../specs/local-interfaces.md), [Podway integration](../../plugins/aquarium/references/podway-integration.md), [Tool catalog](../../plugins/aquarium/references/tool-catalog.md#podway), [Testing contract](../../TESTING.md), [Installed qualification](../../tests/vm/README.md#podway-v0215-adoption-suite), [Upgrade scenario](../../tests/vm/recipes/scenarios/podway-upgrade.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-177 | Align the released generation-2 contract | Update the supported floor, release-pinned skill, command rules and original-writer upgrade guidance. | Completed | External Podway v0.2.15 release |
| TASK-178 | Adopt generation 2 in native consumers | Select generation 2 in setup and shared native calls, require observation v6, preserve status v5 and native recovery details. | Completed | TASK-177 |
| TASK-179 | Qualify the exact official release | Preserve all five Procedure scenarios and add generation-2 lifecycle, stale-fence, replay and v0.2.14 writer-refusal coverage. | Completed | TASK-178 |
| TASK-180 | Verify the installed upgrade and promote outcomes | Prepare separate released/candidate VM identities, verify the installed combination under explicit VM authority, complete independent review and promote durable contracts. | Completed | TASK-179 |

Master accepted the overall Podway adoption after agent-operated compatibility
and installed-upgrade verification and the complete local test gate. The
canonical contracts retain the qualification limits and separate release
requirements; Git history retains the settled execution dossier.

## EPIC-035: Adopt Sorage v0.1.4

**Status:** `Completed`

Raise the supported stable v0.1.x floor to v0.1.4, adopt native preflight and the
one-way storage upgrade, and support optional MCP and explicit Handoff/Memo/Channel
operations. This is breaking: existing users need a matching executable/skill update
and, for older storage, a separately approved migration. Aquarium v0.1.22
(`659e4a5`) and v0.1.23 (`fb55ce3`) shipped these changes, and `TASK-094` recorded
scoped direct UTM observations against official Sorage v0.1.4. Master directed
EPIC-035 to close on that shipped and recorded evidence on 2026-11-26. The managed
`sorage-adoption` suite, default-policy Plan Mode admission and a separate Epic
technical assessment retain the coverage limits recorded in the linked closeout
record. Git history retains the settled temporary dossier.

**Canonical Outcomes:** [Sorage readiness](../specs/tool-integrations.md#sorage-readiness), [local interfaces](../specs/local-interfaces.md), [tool catalog](../../plugins/aquarium/references/tool-catalog.md#sorage), [installed observations and directed closeout](../../tests/vm/README.md#epic-035-installed-observations-and-directed-closeout).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-181 | Adopt release identity and native preflight | Raise the floor, verify the complete paired skill and replace private SQLite diagnosis with native status and upgrade guidance. | Completed | External Sorage v0.1.4 release |
| TASK-182 | Integrate Sorage MCP and bundle scope | Support global/local/effective inspection and bundle v2 selection without borrowing another tool's command grammar. | Completed | TASK-181 |
| TASK-183 | Align integration documentation and regression scenarios | Update public and canonical contracts, executable checks and the managed VM scenario, including actual Plan Mode communication. | Completed | TASK-182 |
| TASK-184 | Qualify installed adoption and promote outcomes | Close on the shipped v0.1.23 implementation and scoped TASK-094 UTM observations at Master's direction, recording managed-suite and review limits. | Completed | TASK-183 |

## EPIC-036: Adopt Mulgae v0.1.26

**Status:** `Completed`

Raise the stable floor to v0.1.26 and automatically assess original completion
criteria through native requirements. This is breaking: users need the matching
CLI and complete skill. Config v5 and existing provider policy remain intact.
Scoped installed consumer qualification is complete. Master's separate functional
verification and the exact release's installed acceptance remain pre-release
obligations; no unobserved manual result is claimed.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md), [review intent](../../plugins/aquarium/references/review-intent-contract.md), [tool catalog](../../plugins/aquarium/references/tool-catalog.md#mulgae), [testing contract](../../TESTING.md#mulgae-v0126-adoption), and [later workaround retirement](../../TESTING.md#mulgae-v0127-native-coordination-adoption).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-185 | Align released Mulgae contracts | Adopt v0.1.26, command v23, Doctor v7 and preflight v11 with Cursor/AGY support. | Completed | External Mulgae v0.1.26 release |
| TASK-186 | Automate completion requirements | Prepare native input from original criteria and consume complete receipt-bound assessments. | Completed | TASK-185 |
| TASK-187 | Prepare documentation and regressions | Align contracts and add helper, setup and managed UTM scenarios. | Completed | TASK-186 |
| TASK-188 | Qualify installed adoption | Verify the final payload against scoped UTM evidence, retain qualification limits and promote outcomes after acceptance. | Completed | TASK-187 |

Master directed finalization of the scoped adoption after agent-operated UTM
verification. The temporary omission path preserves native assessments and uses
explicit, evidenced owner reports for separate Aquarium judgments. Mulgae's
later producer correction and consumer retirement are recorded in the
[v0.1.27 adoption](../../TESTING.md#mulgae-v0127-native-coordination-adoption).
Original incomplete and failed producer observations retain their meaning; the scoped
consumer result does not certify the producer or replace release acceptance.


## EPIC-037: Adopt Podway v0.2.17

**Status:** `Completed`

Raise the stable floor to v0.2.17 without an upper bound and adopt atomic criterion
assessment, commit-bound successor observations and their recovery contract.
This is breaking: users need the matching CLI and complete skill, original-writer
settlement and a separately approved fresh-runtime reset for incompatible Stores.
Aquarium v0.1.23 shipped these changes. Its official compatibility gate and
managed UTM release acceptance establish the installed observations in the
linked record. Master directed EPIC-037 to close on that evidence on
2026-11-18. The dedicated development upgrade suite and a separate Epic
technical assessment retain the coverage limits recorded there.

**Canonical Outcomes:** [Podway readiness](../specs/tool-integrations.md#podway-readiness), [caller contract](../../plugins/aquarium/references/podway-integration.md), [verification contract](../../TESTING.md#podway-v0217-adoption), [installed evidence and closeout](../../tests/vm/README.md#epic-037-installed-evidence-and-directed-closeout).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-189 | Align released Podway support | Raise both admission floors and pin the complete skill and upgrade contract. | Completed | External Podway v0.2.17 release |
| TASK-190 | Adopt atomic caller interaction | Align batch assessments, successor observations and original-request recovery. | Completed | TASK-189 |
| TASK-191 | Prepare official and installed regressions | Update exact artifact identity, sealed candidate/previous inputs and native/manual scenarios. | Completed | TASK-190 |
| TASK-192 | Qualify installed adoption and promote outcomes | Close on the verified v0.1.23 release evidence at Master's direction and record the dedicated-suite and review limits. | Completed | TASK-191 |

## EPIC-042: Establish shared role-aware execution foundations

**Status:** `Completed`

**Target Release:** v0.1.24

**Depends On:** EPIC-026; EPIC-027; EPIC-028; EPIC-031

EPIC-042 delivered shared role and authority contracts, current Action context,
role slots and instance assignment, and evidence applicability. Existing
entrypoints and retained bindings remain usable under their original contracts.
TO/EX own technical diagnosis and correction. CO assigns support within the
current Action and decides scope, authority and routing. Replanning uses the
admitted Procedure routes.

**Canonical Outcomes:** [Workflow instruction ownership](../architecture/components.md#workflow-instruction-ownership), [role and support contracts](../../plugins/aquarium/references/workflow-roles.md), [mapped execution and capability lookup](../../plugins/aquarium/references/adaptive-execution.md), [standalone role commands](../specs/local-interfaces.md#standalone-role-commands), [scoped document maintenance](../../plugins/aquarium/skills/document-update/SKILL.md), and [role-foundations qualification](../../tests/vm/README.md#role-foundations-qualification).

Foundation verification applies to commit
`680dab16ea885d273cd27c7987168d9f186ccca6`. Internal Squad integration passed
with the released Aquarium v0.1.23 owner and the candidate helper limited to
the approved integration judgment. The dedicated UTM qualification covers
the installed foundation cases. EPIC-033's
[accepted retirement boundary](#epic-033-qualify-the-combined-environment-and-retire-the-development-channel)
remains the released baseline. Each successor owns admission, activation,
affected installed checks and acceptance for its new route.

The successor dossiers retain TASK-199's pending instruction replacements
and their acceptance obligations for [EPIC-043](#epic-043-adopt-common-epic-procedures-and-native-handler-execution),
[EPIC-044](#epic-044-integrate-channel-backed-epic-squad-collaboration) and
[EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad).
TASK-201's capability contract is linked above. TASK-209 owns its Release
preparation integration and evidence.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-217 | Define role and authority contracts | Define scoped CO/EE/TE/TO/SO and CO/EX/EV/SO responsibilities, independent assessment and effect boundaries. | Completed | EPIC-026; EPIC-027; EPIC-028; EPIC-031 |
| TASK-199 | Define instruction ownership and migration | Map each TO-BE requirement and reference consumer to a node, shared capability, role contract or retained legacy owner. | Completed | TASK-217 |
| TASK-200 | Integrate existing shared capability contracts | Reconcile commit, goal assessment, technical review and QA inputs/results without broadening their authority. | Completed | TASK-199 |
| TASK-201 | Extract Task-independent document maintenance | Provide scoped canonical-document maintenance while preserving task-document and separate lifecycle/deletion grants. | Completed | TASK-199 |
| TASK-202 | Compose current-node execution context | Compose owner-neutral role/duty/current-node context from completed slot and skill-mapping contracts. | Completed | TASK-200; TASK-201; TASK-204 |
| TASK-203 | Initialize and identify reusable role instances | Initialize common native/Herdr and Epic profiles and actual reusable handles; Release-specific resolution belongs to TASK-214. | Completed | TASK-217 |
| TASK-204 | Operate teams, Writer and support roles | Select default/specialist TO duties, preserve independence and one Writer, and settle temporary SO outputs. | Completed | TASK-203 |
| TASK-219 | Serialize assignments and recover original operations | Reserve one assignment per actual instance; correlate complete intake, settlement and uncertain-operation recovery. | Completed | TASK-202; TASK-204 |
| TASK-193 | Reuse applicable verification evidence | Deliver digest-neutral evidence applicability helpers and prepare foundation installed scenarios. | Completed | TASK-200; TASK-219 |

Planning identity migration: draft EPIC-037 through EPIC-041 become main EPIC-042 through EPIC-046; draft TASK-189/190/191/192 become TASK-217/218/219/220. TASK-193 through TASK-216 remain stable. Main EPIC-037 and TASK-189 through TASK-192 retain their existing Podway adoption ownership and state. Prior byte-bound reviews are not reassigned or renewed.

## EPIC-043: Adopt common Epic Procedures and native Handler execution

**Status:** `Completed`

**Target Release:** v0.1.24

**Depends On:** EPIC-042

EPIC-043 delivered the owner-neutral common Epic Goal, Epic Validation and
conditional UI authoring fragments, packaged `aquarium-epic-handler-goal` and
`aquarium-epic-handler-validation` native sources and bindings (excluding
`epic-validator`), source-derived `inspect --graph` and `--installed-package`
projection with scoped native early Epic Evaluator planning, and native Epic
Handler integration. Packaged Handler execution uses distinct native Task and
Epic Evaluators, Task Operators and bounded Support Operators, current-attempt
assessment citations, applicable verification, review and rendered-UI reuse,
and finite record-only closeout with pinned original requirements.

This stage is breaking when adopting the new Handler definitions: regenerate
and requalify existing adopted bindings for role-slot dispatch before switching
consumers. Retained definitions, active sessions and explicit pre-session
Podway opt-outs continue under their original Handler contracts without
automatic migration. User acceptance and commit authorization remain separate.

**Canonical Outcomes:** [Packaged Handler Goal contract](../../plugins/aquarium/references/adaptive-procedures.md#packaged-epic-handler-task-goal), [packaged Handler Validation contract](../../plugins/aquarium/references/adaptive-procedures.md#packaged-handler-validation), [Epic Handler](../../plugins/aquarium/skills/epic-handler/SKILL.md), [Epic orchestration](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence), [Validation orchestration](../../plugins/aquarium/references/validation-orchestration.md#packaged-handler-closeout), [plan handoff](../../plugins/aquarium/references/plan-handoff.md#native-epic-handler-planning), [adaptive execution](../../plugins/aquarium/references/adaptive-execution.md#packaged-handler-entry-and-succession), [Procedure node contracts](../../plugins/aquarium/references/procedure-node-contracts.md#packaged-task-goal-in-epic-handler), [local interfaces](../specs/local-interfaces.md#adaptive-definition-interfaces), [testing contract](../../TESTING.md#epic-handler-role-procedures), and [installed Handler observations and limits](../../tests/vm/README.md#epic-043-installed-handler-observations).

Installed verification applies to clean committed candidate
`f40052ab7991d899a5fc2daab2a34dbbf58d0c17` (`v0.1.23-dev.f40052ab7991`) with
official Podway `v0.2.17` and Codex `0.172.0`. The dedicated managed UTM suite
`SUITE=epic-role-procedures MODE=manual` passed all six scenarios (`36/36`
checks) with complete native export (`16/16` outputs) and verified zero-drift
consumer restoration, subject to the recorded live-LLM, Herdr-CLI and
pre-staging scope limits. All four local `make test` stages passed across
configured Gaori runs on that exact commit; the combined `gaori run test`
timeout remains tracked under
[DF-010](../deferred-feedback/README.md#df-010-reconcile-full-gate-timing-before-unattended-release-checks).
Master's separate skill functional verification, overall Epic acceptance, host
installation and release acceptance (`SUITE=release-acceptance`) remain
separate boundaries. [EPIC-044](#epic-044-integrate-channel-backed-epic-squad-collaboration)
and [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad) own
Squad Channel and Release activation and verification. Git history retains the
settled temporary dossier.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-206 | Integrate conditional UX and UI review | Select due Task/Epic UI review and qualified independent reviewers; preserve observations and reuse applicability. | Completed | TASK-193; TASK-204 |
| TASK-207 | Implement the common Epic Task Goal Procedure | Package common Goal work, evidence and recovery with the native Handler binding; TASK-215 owns Squad source/binding/admission. | Completed | TASK-219; TASK-202; TASK-193; TASK-206 |
| TASK-208 | Implement the common Epic Validation Procedure | Package common Validation with native Handler admission and retained compatibility; TASK-215 owns Squad source/binding/admission. | Completed | TASK-207 |
| TASK-218 | Integrate early evaluation and plan approval | Implement shared graph projection and native Epic early EE/plan approval, without a Release or Channel dependency. | Completed | TASK-202; TASK-207; TASK-208 |
| TASK-220 | Integrate Epic Handler execution | Connect native roles and common Goal/Validation sources without Task-phase routing or redundant assessment. | Completed | TASK-218; TASK-207; TASK-208 |

## EPIC-044: Integrate Channel-backed Epic Squad collaboration

**Status:** `Completed`

**Target Release:** v0.1.24

**Depends On:** EPIC-043

Delivers only this stage of the four-Epic role-aware workflow change. EPIC-044
bound one Sorage invocation Channel and actual participant set across Squad
planning, Task Goal nodes, Validation, successor sessions, and resume; added
data-only upstream message intake, lost-call recovery, and linked-review
readback; packaged distinct `epic-squad-goal` and `epic-squad-validation`
Procedure sources, bindings, and admission contracts; integrated packaged Squad
execution with strict Handler/Squad isolation and structured plan-pin
verification; and registered the 11-case manual UTM VM `squad-channel` suite.

This stage is breaking when adopting the new packaged Squad definitions:
regenerate and requalify existing adopted Squad bindings for role-slot and
Channel dispatch before switching consumers. Retained definitions, active
sessions, and explicit pre-session Podway opt-outs continue under their
original Squad contracts without automatic migration. User acceptance and
commit authorization remain separate.

**Canonical Outcomes:** [Packaged Epic Squad Goal and Validation contract](../../plugins/aquarium/references/adaptive-procedures.md#packaged-epic-squad-goal-and-validation), [Epic Squad](../../plugins/aquarium/skills/epic-squad/SKILL.md), [Epic Squad execution](../../plugins/aquarium/references/epic-squad-execution.md#select-an-exact-definition-before-work), [Squad planning and approval](../../plugins/aquarium/references/plan-handoff.md#epic-squad-planning), [adaptive execution](../../plugins/aquarium/references/adaptive-execution.md#packaged-squad-execution), [standalone Channel commands](../specs/local-interfaces.md#standalone-channel-commands), [testing contract](../../TESTING.md#epic-squad-channel-verification), [installed Squad Channel observations and limits](../../tests/vm/README.md#epic-044-installed-squad-channel-observations), [Squad Channel scenarios](../../tests/vm/recipes/scenarios/squad-channel.md), and [CHANGELOG](../../CHANGELOG.md).

Installed and source verification applies to clean committed candidate
`f634487c244522c0de219f9fb3b41da582b784bd` (`v0.1.23-dev.f634487c2445`; member
Task commits `519d539a8b6c23eaa59254a91e425f6cb0210176`,
`890fefcec8edb44c722e990dfbe0720f7892e796`,
`28901a2c340804f828c03305a99d418ee9663ee7`, and
`a7179cb368691dcdba0c369be2aa8657e1af76ce`, plus integration correction
`f634487c244522c0de219f9fb3b41da582b784bd`). The dedicated managed UTM suite
`SUITE=squad-channel MODE=manual` passed all eleven cases (`56/56` declared
case checks plus the separate released-baseline check)
against official Podway `v0.2.17`, Sorage `v0.1.4`, Herdr `0.9.5`, and Codex
`0.172.0` with complete native export (`21/21` required suite outputs,
`70` staged originals in `originals.tar`, `partial: false`) and verified
zero-drift `v0.1.23` consumer restoration (`9,176` to `9,176` entries, `0`
violations), including live Codex `0.172.0` default-policy read-only MCP allow
and CLI sandbox refusal observations, subject to the recorded guest Claude
login and headless Herdr-CLI scope limits. Both packaged Squad Procedure
definitions passed official Podway `v0.2.17` strict check and preview
(`admissible: true`, zero diagnostics). Local Gaori `test-prepare`, `test-int`,
and `test-e2e` stages passed on the Task delivery commit, while single-thread
`gaori run test-unit` hit its 1800s budget (`exit_code: 124`, zero failures;
tracked under
[DF-010](../deferred-feedback/README.md#df-010-reconcile-full-gate-timing-before-unattended-release-checks))
and was supplemented by a full disjoint 59/59 unit-file parallel sweep
(`6,421` passed, `168` subtests, `3` skipped, zero failures); post-fix checks
on `f634487c244522c0de219f9fb3b41da582b784bd` passed all affected unit suites
(`1,524+` tests), `inspect_docs.py`, `ruby tests/validate.rb`, and Gaori
`test-prepare` and `test-e2e`. Master's separate skill functional verification,
overall Epic acceptance, host installation, and release acceptance
(`SUITE=release-acceptance`) remain separate boundaries.
[EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad) owns
Release Procedure and Release Squad activation and verification. Git history
retains the settled temporary dossier.

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-197 | Manage invocation Channel lifetime | Bind one Channel and actual participants across planning, nodes, successor sessions and resume. | Completed | TASK-203 |
| TASK-205 | Process Squad upstream messages | Read reports/questions/relays as data, reconcile ack and original operations, and inherit linked-review communication. | Completed | TASK-219; TASK-197 |
| TASK-215 | Integrate Squad planning and approval | Prepare distinct Squad sources/bindings/admission before early EE, Channel planning and graph approval. | Completed | TASK-218; TASK-205 |
| TASK-211 | Integrate Epic Squad execution | Integrate completed Squad admission/planning into execution and prepare installed scenarios. | Completed | TASK-207; TASK-208; TASK-215; TASK-205 |

## EPIC-045: Adopt common Release Procedures and Release Squad

**Status:** `Planned`

**Target Release:** Unscheduled (post-`v0.1.24`)

**Depends On:** EPIC-044; EPIC-050; EPIC-052; EPIC-053

Delivers only this stage of the four-Epic role-aware workflow change on top of `EPIC-050`'s accepted `podway.procedure/v3` + `podway.execution-group/v1` contracts at the Podway `>= v0.2.20` (Store 18) floor delivered by [EPIC-058](#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces), completed [EPIC-052](#epic-052-unify-aquarium-across-agy-claude-code-codex-and-zcode) (four-host unification + amended [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Invoke-First AGY delegation with selective `swarm`), completed [EPIC-054](#epic-054-adopt-haeryong-v01x-and-stack-diagram-authoring-integration), completed [EPIC-055](#epic-055-adopt-gaori-v02x-i4-observation-dual-read-across-four-hosts), and completed [EPIC-056](#epic-056-add-aquariumtool-adoption-skill-for-aquarium-ecosystem-tool-releases) (`33` bundled skills). Per Master's `2026-12-11` ordering (`EPIC-058` -> `EPIC-053` -> `EPIC-045`), [EPIC-053](#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) publishes `v0.1.24` and retires legacy `aquarium-for-*` repositories ahead of `EPIC-045`, so `EPIC-045` ships after `v0.1.24` and reconciles Release Procedures, Release Squad, and `TODO-RELEASE-PROCEDURES.md` onto `EPIC-052`'s four-host package pipeline alongside completed `EPIC-049`/`EPIC-051` Canonical Outcomes (`TASK-254`). This entry supersedes the earlier forward statements in completed `EPIC-050` (Release Procedures building directly on Podway `v0.2.19`) and `EPIC-052` (`EPIC-045` retaining a `v0.1.24` target), which remain historical records. Completed non-breaking [EPIC-057](#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad) (`v0.1.24` four-host runtime adapter) does not block `EPIC-045`: `TASK-198` and `TASK-212` consume `references/host-runtime-adapter.md` directly. [EPIC-059](#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow) (Auto-Dossier) and [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) (`initiative-commander`) are outside `EPIC-045`. Complete affected documentation/reference migration and this Epic's own due integration/installed Validation before actual overall acceptance. Reuse applicable earlier evidence; no program-wide test wall is deferred to EPIC-045.

Release will reuse candidate evidence where Release policy permits and obtain
the required QA, installed verification and distribution identity evidence for
the final candidate. This Epic's own record-only closeout follows the installed
Epic Squad owner's admitted definition and its separate acceptance and commit
gates.

**Detailed SOT:** [Adopt common Release Procedures and Release Squad dossier](../todo/TODO-RELEASE-PROCEDURES.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-214 | Resolve Release role profiles and assignments | Resolve EX/EV/SO profiles, pools and duties using accepted instance contracts. | Planned | TASK-203; TASK-204 |
| TASK-209 | Implement Release preparation and QA work | Define preparation, candidate binding, original QA scenarios and admitted correction/confirmation work. | Planned | TASK-219; TASK-202; TASK-193; TASK-201; TASK-214 |
| TASK-210 | Implement Release gates and publication recovery | Preserve gate/commit orders, installed-Job and distribution identity, publication recovery and the separate post-terminal next-cycle question. | Planned | TASK-209 |
| TASK-196 | Integrate the Release family and admission | Activate and qualify Release Handler with complete acceptance/finalization/recovery gates; Squad activation is TASK-198. | Planned | TASK-209; TASK-210; TASK-214 |
| TASK-216 | Integrate Release planning and approval | Deliver shared Release planning, native Handler plan-only and a pre-entrypoint Squad fixture. | Planned | TASK-218; TASK-196; TASK-205; TASK-214 |
| TASK-212 | Integrate Release Handler execution | Connect native CO/EX/EV/SO and shared Release work while preserving original policy and assessment boundaries. | Planned | TASK-216; TASK-196 |
| TASK-198 | Add Release Squad execution | Create/register Release Squad with distinct source/binding, role dispatch, mixed planning and execution across `EPIC-052`'s four-host package pipeline, consuming completed `EPIC-049` (`herdr-tui`/`herdr-core`) and `EPIC-051` (`v0.1.6+` Channel/Exchange) Canonical Outcomes plus four-host installed observations. | Planned | TASK-216; TASK-196; TASK-205; TASK-214 |
| TASK-213 | Complete reference migration and compatibility | Finish Release reference migration and remaining changed shared-consumer compatibility. | Planned | TASK-220; TASK-211; TASK-212; TASK-198; TASK-201 |
| TASK-194 | Qualify integrated execution and installed upgrade | Verify remaining Release installed/integration behavior; reuse earlier Epic receipts. | Planned | TASK-213 |
| TASK-195 | Promote outcomes and close the Epic | Promote Release outcomes and close EPIC-045 after actual overall acceptance. | Planned | TASK-194 |

## EPIC-046: Improve Podway orchestration across Task, Validation, Design and Diagnosis workflows

**Status:** `Planned`

**Target Release:** Unscheduled (reserved)

**Depends On:** EPIC-045; EPIC-050

Reserved for follow-up after EPIC-042 through EPIC-045 and EPIC-050. Build role-aware orchestration and evidence reuse in
`task-handler`, `epic-validator`, `new-project`, `new-feature`, `refactor` and
`war-room` on top of the optimized five managed `podway.procedure/v3` Base + `podway.execution-group/v1` DAGs delivered by `EPIC-050` and the common role contracts from `EPIC-042` through `EPIC-045`.

When scheduled, `EPIC-046` planning will also consume whichever of [EPIC-057](#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad) (unified four-host runtime adapter), [EPIC-058](#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces) (Podway `v0.2.20` Store 18 / `XREFS` / `DIRWS`), and [EPIC-059](#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow) (revised `epic-execution-sot.md` Auto-Dossier synthesis/escalation boundary affecting `new-feature` and `epic-validator`) have landed ahead of it. [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) (`initiative-commander`) remains independent of `EPIC-046` so multi-project delivery is not blocked behind these six workflows.

Task breakdown and detailed design remain for later planning.

## EPIC-047: Standardize project setup and test interfaces

**Status:** `Completed`

**Target Release:** Unscheduled

Use released Aquarium v0.1.23 as the baseline for project-local mise toolchains,
common Make test entrypoints and native test output. Add a single-project
`aquarium:setup` entrypoint that coordinates development, documentation and
test setup while preserving the standalone skills and development-only bundle.
EPIC-042 through EPIC-046 retain their scope and are not prerequisites.

This change is breaking because existing users need deliberate setup adoption
and runtime preparation. Complete the exact candidate's installed/upgrade
verification in the dedicated UTM VM before release. Each implementation Task
owns its focused checks and affected documentation.

**Canonical Outcomes:** [Project toolchains](../../plugins/aquarium/references/project-toolchains.md), [test contract](../../plugins/aquarium/skills/test-setup/references/contract.md), [Make profiles and native output](../../plugins/aquarium/skills/test-setup/references/profiles.md), [single-project setup](../../plugins/aquarium/references/setup-orchestration.md), and [installed observations and limits](../../tests/vm/README.md#task-224-installed-setup-observations).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-221 | Add project-local mise toolchain setup | Add local toolchain diagnosis and proposals, scoped global mise preparation and required status scope handling; preserve project pins and Aquarium's shared Python runtime, with focused regressions. | Completed | None |
| TASK-222 | Unify Make entrypoints and native test output | Align Make-owned, existing Bun-adapter and polyglot handlers; standardize language tools, native output and Gaori mappings with behavioral checks and documentation. | Completed | TASK-221 |
| TASK-223 | Add single-project setup orchestration | Coordinate dev, docs and test phases with bounded context, scoped approvals and separate outcomes; preserve standalone/bundle behavior and prepare installed scenarios. | Completed | TASK-222 |
| TASK-224 | Qualify setup upgrade and promote outcomes | Verify the committed candidate in UTM, record actual functional results and limits, promote accepted outcomes and prepare Epic closeout. | Completed | TASK-223 |

## EPIC-048: Adopt Mulgae v0.1.28 and herdr-zcode global support

**Status:** `Completed`

**Target Release:** Unscheduled

**Depends On:** External Mulgae `v0.1.28` release; external `herdr-zcode` stable `>=v0.2.0` release (with tagged `skills/use-herdr-zcode` when bundled, or Master-approved verified local 2-file `use-herdr-zcode` skill source for `v0.2.0`)

Raise the supported stable Mulgae floor to `>=v0.1.28` without an upper bound,
aligning `command-result` v26, `doctor` v9, `preflight` v13, `heartbeat` v6,
active `zcode`/`grok` defaults (`GLM-5.4`/`max`, `grok-4.7`/`high`), and
fail-closed retired-provider (`cursor`, `codex`, `agy`) refusal and manual
migration guidance. Add `herdr-zcode` as a lightweight user-global Aquarium tool
in `$aquarium:dev-setup-global` (verified CLI + complete `use-herdr-zcode`
paired skill) and `$aquarium:version`, expand repository `trusted_global_skills`
presence inspection to 14 entries, route `mulgae doctor` `herdr_zcode_*` gaps to
global setup, and define upstream `herdr-core` (`hc`) diagnostic boundaries
without adding a repository-local `herdr-zcode` component, bundle manifest tool,
status-ledger scope, or `~/HERDR.md` management.

This change is breaking: existing Config v5 projects naming retired providers
require manual `.mulgae/config.yaml` updates and `mulgae init --refresh-local`,
and ZCode reviews require host `herdr-zcode` and `herdr-core` (`hc`)
installations alongside ZCode Desktop `>= 3.18.2`. Verify installed setup,
upgrade, migration, and restoration in the dedicated UTM VM before release.

**Canonical Outcomes:** [Tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [review routing](../specs/review-routing.md), [workflow contracts](../specs/workflow-contracts.md), [tool catalog](../../plugins/aquarium/references/tool-catalog.md), [Mulgae review contract](../../plugins/aquarium/references/mulgae-review-contract.md), and [installed UTM observations and limits](../../tests/vm/README.md#task-228-managed-utm-observations).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-225 | Adopt Mulgae v0.1.28 contracts and repository setup | Raise the Mulgae floor to `>=v0.1.28`, bump ZCode Desktop minimum to `>= 3.18.2`, verify `MULGAE_SKILL_FILES`, align `command-result` v26, `doctor` v9, `preflight` v13, `heartbeat` v6, `zcode`/`grok` defaults, retired-provider refusal/migration guidance, and component-neutral `dev-setup` Doctor v9 `herdr_zcode_*`/`herdr_core_*` gap reporting. | Completed | External Mulgae v0.1.28 release |
| TASK-226 | Add `herdr-zcode` global CLI, paired skill, and version inventory | Add `herdr-zcode` (`SHA256SUMS`-verified `.tgz`, Node/npm prerequisites, offline `--version --json`/`--check-desktop --json`, complete `use-herdr-zcode` skill tree, `aquarium-dev-setup-global-inspection.v9`) to `dev-setup-global` and `$aquarium:version`, wire `dev-setup` `herdr_zcode_*` doctor gaps to `--component herdr-zcode`, add `use-herdr-zcode` to `trusted_global_skills`, and establish upstream `herdr-core` diagnostic boundaries without repo-local, bundle, or ledger scope expansion. | Completed | External `herdr-zcode` `>=v0.2.0` release (verified local `use-herdr-zcode` skill accepted for `v0.2.0`); TASK-225 |
| TASK-227 | Align documentation, privacy/terms, and local/VM regression suites | Synchronize canonical specs (`tool-integrations.md`, `local-interfaces.md`, `review-routing.md`, `workflow-contracts.md`, including `retired_provider_artifact` read-refusal semantics), public docs, privacy/terms (including npm install registry disclosure), unit/inspector tests, `TESTING.md`, and UTM `mulgae-adoption` / `host_bundle.py` inputs with guest-prerequisite boundaries. | Completed | TASK-226 |
| TASK-228 | Qualify installed adoption in UTM VM and close out | Verify installed Mulgae `v0.1.28` + `herdr-zcode` `v0.2.0` + verified local `use-herdr-zcode` setup, retired-provider migration, and retain-upgraded consumer cleanup (retaining upgraded installations while cleaning disposable job-owned fixtures/scratch, per Master direction) in the dedicated UTM VM; record exact guest-prerequisite/`unverified` limits, promote Canonical Outcomes, and settle the dossier after Master acceptance. | Completed | TASK-227 |

## EPIC-049: Support Herdr TUI and Core runtimes across review and Squad

**Status:** `Completed`

**Target Release:** Unscheduled

**Depends On:** EPIC-044; EPIC-048

Introduce a shared runtime selector and dual-adapter handle contract for Herdr
TUI (`herdr`, `adapter: "herdr-tui"`) and Herdr Core (`hc`,
`adapter: "herdr-core"`) so users can run Aquarium review and Squad workflows
from inside a verified Herdr TUI session or from an external terminal. Pilot the
selector in `$aquarium:herdr-review`, handler-delegated Herdr review checkpoints
(`task-handler`, `task-review`, `epic-handler`, `epic-validator`,
`herdr-migration.md`), and standalone `$aquarium:herdr-review-repeat` while
preserving committed `fec27ba` standalone `staged`-default, unique-naming,
pane/terminal-retention, and strict standalone-consensus invariants. Adopt the
shared selector and Core handles across `epic-squad` (`adaptive_channel.py`,
`adaptive_roles.py`, `adaptive_execution.py`, `adaptive_squad.py`) while keeping
omitted profiles native and retained `herdr-tui` records intact, and integrate
`$use-herdr-zcode` (`--runtime core` / `--runtime tui`) strictly for explicitly
profiled `Support Operators` (`cli: "herdr-zcode"` only, failing closed on all
non-`Support Operators` profile keys — `Evaluator`, `Epic Evaluator`,
`Task Evaluator`, `Task Operator`, `Task Operators` — while preserving
`Unknown Squad profile role` rejection for non-profile keys such as
`Coordinator`) with read-only scoping, permission guardrails, and Sorage Channel
reporting. Between `EPIC-045` (`TASK-198`) and `EPIC-049` (`TASK-231`),
whichever lands second reconciles Release Squad dual-runtime
(`herdr-tui`/`herdr-core`) adoption and installed observations so neither Epic
blocks the other.

This change is breaking for callers adopting `herdr-core` helper/Channel
contracts while preserving retained `herdr-tui` sessions. Record runtime
selection and upstream ownership in an accepted ADR and verify exact installed
TUI, Core, handler checkpoint, recovery, and `herdr-zcode` SO scenarios in the
dedicated UTM VM before release (with separate live-request authorization and
explicit `unverified` reporting for unavailable guest prerequisites).

**Canonical Outcomes:** [ADR-0012](../architecture-decision-records/0012-herdr-tui-and-core-runtime-selection.md), [Herdr operation handles](../specs/local-interfaces.md#herdr-operation-handles), [tool integrations](../specs/tool-integrations.md#review-and-check-adapters), [Herdr runtime selection and supervision](../../plugins/aquarium/references/herdr-supervision.md#shared-runtime-selection-and-operation-handles), [Herdr migration](../../plugins/aquarium/references/herdr-migration.md), [standalone Review Repeat](../../plugins/aquarium/references/herdr-review-repeat.md), [Epic Squad collaboration](../../plugins/aquarium/references/epic-squad-collaboration.md), [herdr-zcode Support Operator contract](../../plugins/aquarium/references/epic-squad-native.md#explicit-herdr-zcode-support-operators), [workflow roles](../../plugins/aquarium/references/workflow-roles.md), [Herdr qualification guide](../implementation-tips/qualifying-herdr-review.md), [testing contract](../../TESTING.md#herdr-runtime-verification), and [installed TASK-233 observations and limits](../../tests/vm/README.md#task-233-installed-herdr-runtime-observations).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-229 | Define shared Herdr TUI and Core runtime selector and handle contract | Specify positive TUI vs external Core selection inputs, fail-closed refusal on unverified `HERDR_ENV=1` or missing readiness, dual-adapter `herdr-tui`/`herdr-core` handles, non-terminal `blocked` handling, same-operation recovery, and upstream `herdr-core` readiness boundaries. | Completed | EPIC-044; EPIC-048 |
| TASK-230 | Pilot dual runtimes in `herdr-review`, handler checkpoints, and `herdr-review-repeat` | Wire the shared selector into `$aquarium:herdr-review`, handler-delegated Herdr gates (`task-handler`, `task-review`, `epic-handler`, `epic-validator`, `herdr-migration.md`), `herdr-supervision.md`, and standalone `$aquarium:herdr-review-repeat`, preserving `fec27ba` standalone/embedded lifecycle invariants and observer-timeout recovery across TUI and Core. | Completed | TASK-229 |
| TASK-231 | Adopt dual runtimes and `herdr-zcode` SO execution in `epic-squad` | Extend `adaptive_channel.py`, `adaptive_roles.py`, `adaptive_execution.py`, `adaptive_squad.py`, and Squad contracts for `herdr-core` alongside preserved `herdr-tui`, integrate `$use-herdr-zcode` (`--runtime core`/`tui`) strictly for explicitly profiled `Support Operators` (`cli: "herdr-zcode"`, fail-closed on all non-`Support Operators` profile keys `Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, `Task Operators` while preserving unknown-role rejection for non-profile keys such as `Coordinator`), and apply the symmetric `TASK-198` Release Squad dual-runtime reconciliation rule. | Completed | TASK-230 |
| TASK-232 | Add regression tests, VM scenarios, and runtime-selection ADR | Add dual-runtime identity/Channel/recovery unit tests covering Epic and Release Squad roles plus `herdr-zcode` non-`Support Operators` profile-key (`Evaluator`, `Epic Evaluator`, `Task Evaluator`, `Task Operator`, `Task Operators`), unknown-role (`Coordinator`), and inferred-mapping refusals, author the runtime-selection and ownership ADR, and register dedicated UTM VM scenarios preserving existing `squad-channel` and `epic-squad` suites. | Completed | TASK-231 |
| TASK-233 | Qualify dual-runtime execution in UTM VM and close out | Verify installed TUI and Core standalone/handler review, repeat recovery, mixed native/TUI/Core Squad, `herdr-zcode` SO execution and non-`Support Operators` profile-key refusal, and zero-drift restoration in the dedicated UTM VM under separate live-request authorization; record `unverified`/guest-prerequisite limits, promote Canonical Outcomes, and settle the dossier after Master acceptance. | Completed | TASK-232 |

## EPIC-050: Adopt Podway v0.2.19 (Procedure v3 and Execution Group v1)

**Status:** `Completed`

**Target Release:** v0.1.24

**Depends On:** External Podway `v0.2.19` release; EPIC-044; EPIC-048; EPIC-049

Raise Aquarium's minimum supported stable Podway floor from `>=v0.2.17` to
`>=v0.2.19` (no upper bound, Apple Silicon macOS) and cut over Aquarium's
managed Procedures, packaged Epic Handler/Squad reusable Procedures and
fragments, adaptive engine (`adaptive_*.py`), setup/version inspectors,
Podway-backed skills and shared references, compatibility/runtime qualification
gates, and managed UTM VM harness (including `herdr-runtimes`) to Podway
`v0.2.19`'s Store 16, explicit `--contract-generation 2` (`default: 1`),
`podway.procedure/v3` Base + `podway.execution-group/v1` Execution Group
(`*-default-v3.yaml`), and successor JSON/CLI contracts (`observation-result/v8`,
`mutation-observation-result/v2`, `successor-authoring-result/v1`,
`scoped-item-record-many-input/v1`, `scoped-criterion-assessment-input/v1`,
`--if-cursor`, `group activate/return/replan/prior-work`,
`history {dag,attempts,blockers,item,goal-revisions}`, and `v0.2.19` HANDS
usability contracts). Co-manage both `v0.2.19` paired skills (`use-podway` 5
files and `create-podway-procedure` 6 files) in `dev-setup-global`
(`aquarium-dev-setup-global-inspection.v10`), `trusted_global_skills` (15
entries), and `host_bundle.py`.

Optimize all five managed Procedures from an Epic-processing DAG perspective
(`360` nodes → `117` explicitly named nodes: `50` Base + `67` Group) while
keeping 100% of governance, pre-write `approve-diff`, document/record
application, commits, delivery/validation Anchor plan evaluation
(`plan-assessment-check: [pass]`), Evaluator separation on evaluation-routing
Decisions, official 3-predicate `replan` guards, 3+1 review budget carryover
across `replan`, Coordinator multi-surface settlement and rework-authority
gates, `proof-decision` `stopped` exclusion, and `war-room` non-modification
enforced structurally. Ensure the five default pairs plus
`delegated-example-v3.yaml` + `delegated-example-default-v3.yaml` serve as
complete Podway `v0.2.19` reference exemplars, and elevate all five Design
Regression paths (Group guarded `effect: replan`, Base
`execution_group.replan_decisions`, post-activation `goal revise` → Base
`anchor`, completed-session `goal revise ... --reactivate` → Base `anchor`, and
out-of-scope Epic/Design escalation) to first-class contracts. Roll out the v3
stack under new `*-v3.yaml` filenames (`TASK-234`–`TASK-236`) so every Task
commits green, then cut over inspectors/engine and retire legacy v2 assets
atomically in `TASK-237` (retaining existing `v1`/`v2` adaptive schemas and
catalogs read-only for fail-closed legacy refusal while diagnosing existing
`.podway/procedures/aquarium-*-v2.yaml` under `migration_kinds.procedure_v3`
without automatic deletion). Preserve all completed `EPIC-048` and `EPIC-049`
contracts. `EPIC-045` depends on `EPIC-050` so Release Procedures build
directly on `v0.2.19`, `EPIC-046` builds follow-up role-aware orchestration on
`EPIC-050`'s v3 assets, and `EPIC-030` reconciles bidirectionally (`TASK-162`
vs `TASK-238`).

This change is breaking: Podway `v0.2.19` (Store 16) refuses Store 1–15
(`v0.2.17`) and `v0.2.18` Store 16 workspaces without automatic migration and
refuses `podway.procedure/v2` documents. Existing users must settle active
`v0.2.17` sessions under their original writer, update `podway`, `use-podway`,
and `create-podway-procedure` to `v0.2.19`, run explicitly approved `reset --all`
when clearing Store 15 history, and apply `$aquarium:dev-setup` managed
Procedure updates. Keep host state untouched during development, run official
`v0.2.19` compatibility gates against a disposable `/tmp` checkout copy, and
complete installed upgrade and multi-tool verification in the dedicated UTM
macOS VM plus Master's separate skill functional verification before release.

**Canonical Outcomes:** [workflow runtime architecture](../architecture/workflow-runtime.md), [components architecture](../architecture/components.md), [state and evidence](../architecture/state-and-evidence.md), [local interfaces](../specs/local-interfaces.md), [workflow contracts](../specs/workflow-contracts.md), [tool integrations](../specs/tool-integrations.md), [Podway integration](../../plugins/aquarium/references/podway-integration.md), [adaptive procedures](../../plugins/aquarium/references/adaptive-procedures.md), [adaptive execution](../../plugins/aquarium/references/adaptive-execution.md), [procedure node contracts](../../plugins/aquarium/references/procedure-node-contracts.md), [formal agent orchestration](../../plugins/aquarium/references/formal-agent-orchestration-v1.md), [changing procedures exemplar guide](../implementation-tips/changing-procedures.md), [release policy](../ops/release-policy.md), [testing contract](../../TESTING.md), [VM verification guide](../../tests/vm/README.md), and [CHANGELOG](../../CHANGELOG.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-234 | Author v3 schemas, catalogs, optimized 5 managed pairs, packaged Epic v3 pairs (new filenames), and extend `tests/validate.rb` | Add `procedure-binding-v3`/`procedure-fragment-v3` schemas and v3 catalogs (retaining v1/v2 untouched), author the 5 Epic-optimized managed v3 pairs (`117` named nodes: `50` Base + `67` Group, with Base-owned approvals/pre-write `approve-diff`/commits, Anchor `plan-assessment-check` on Goal/Validation/Task, independent `assess-quality` Evaluator on Design/War Room, Evaluator separation, 3-predicate `replan` guards, 3+1 carryover, `proof-decision`, and 5-path Design Regression) plus packaged Epic Handler/Squad v3 pairs under new `*-v3.yaml` filenames, extend `tests/validate.rb`, prevent dual-stack leakage by scoping `adaptive_preparation.py` (`document()`/`discover()`) and `test_adaptive_bundles_unit.py` v2 scans to `*-v2.yaml`/`podway.procedure/v2`, and verify every new YAML against disposable `/tmp` official `v0.2.19` `check`/`preview` while keeping all existing tests green. | Completed | External Podway `v0.2.19` release; EPIC-044; EPIC-048; EPIC-049 |
| TASK-235 | Add dual-stack v3 `NativeClient`, authoring, composition, qualification, suitability, and promotion | Add dual-stack v3 support alongside preserved v2 paths across `adaptive_{admission,definitions,bundles,entrypoint,composition,preparation,qualification,predicates,suitability,promotion}.py` and `{prepare,qualify,promote}_adaptive_procedure.py` for Base + Group v1 pairs, scoped dataflow, two-tier joined-graph qualification (Base approvals/`approve-diff`/commits, Anchor plan gate, Evaluator separation, 3-predicate `replan`, `proof-decision`, `war-room` non-modification, `review-route-binding-check`), add v3 fixtures/unit tests, and keep all existing v2 unit tests green. | Completed | TASK-234 |
| TASK-236 | Add dual-stack v3 runtime execution, Design Regression, Coordinator settlement gates, finalization, and supersede | Add dual-stack v3 runtime execution alongside preserved v2 paths across `adaptive_{execution,roles,channel,finalization,supersede,design,diagnosis,squad}.py` and `manage_adaptive_procedure.py` (`--contract-generation 2`, `observation-result/v8`, `--if-cursor`, `group activate/return/replan`, `prior_work`, `consumed-review-ordinals` carryover, `decision_entry` verification, Coordinator fail-closed multi-surface settlement gate for `native`/`herdr-tui`/`herdr-core`/`herdr-zcode` SO and pre-`rework` authority gate, `goal revise`/`--reactivate`), add v3 runtime unit tests, and keep all existing v2 runtime unit tests green. | Completed | TASK-235 |
| TASK-237 | Cut over Podway floor to v0.2.19, adopt dual paired skills, switch inspectors & engine to v3-only, and retire v2 assets | Bump Podway floor to `>=v0.2.19`, upgrade `inspect_tools.py` (`.v26`, Base+Group pairs, `migration_kinds.procedure_v3`, 15-entry `trusted_global_skills` adding `create-podway-procedure`, retire v2 workarounds while preserving `EPIC-048`), upgrade `inspect_global_tools.py` to `.v10` (both `use-podway` 5 files and `create-podway-procedure` 6 files) and `inspect_versions.py`, cut over adaptive admission/execution to v3-only (fail-closed refusal of v1/v2 bindings), retire legacy v2 procedure assets, tighten `tests/validate.rb`, update `fake_podway.py`, and update/pass all affected existing unit tests (`test_inspect_tools.py`, `test_inspect_global_tools.py`, `test_procedure_alignment_contracts.py`, `test_adaptive_*_unit.py`). | Completed | TASK-236 |
| TASK-238 | Align skills, shared references, release policy, architecture, and canonical/public documentation | Update the 8 Podway workflow skills, setup skills, leaf skill boundaries, shared references (including `formal-agent-orchestration-v1.md`, `epic-squad-execution.md`, `plan-handoff.md`, `haepari-integration.md`), `docs/ops/release-policy.md`, root `AGENTS.md` line 64 (`aquarium-*.yaml`, `12,246 B <= 12,288 B`), `docs/architecture/{workflow-runtime,components,state-and-evidence}.md`, `docs/specs/*`, `docs/implementation-tips/changing-procedures.md` exemplar index, `CHANGELOG.md`, `TESTING.md`, and public/legal docs (reconciling `EPIC-030` if already completed); pass `inspect_docs.py`, `validate.rb`, and doc tests. | Completed | TASK-237 |
| TASK-239 | Upgrade compatibility gate, runtime qualification, new fixtures, and VM harness (9 suites) | Update `verify_podway_compatibility.py` (`v12`), `podway_runtime_qualification.py` (5 managed pairs including Design/War Room Base `approve-diff`, packaged Epic/Squad pairs, all 5 Design Regression paths, Store 15 refusal + fenced/unfenced `reset --all`, `v0.2.19` HANDS, `delegated-example-v3`), port `agent-interaction` + add `delegated-example-v3` fixtures (`*-default-v3.yaml`), update `tests/vm/{host_bundle,adaptive_cases,run_acceptance}.py` (sealing `v0.2.19` + `use-podway` + `create-podway-procedure` and `v0.2.17` previous across all 9 Podway suites), all VM recipes/scenarios, `Makefile` `PYTHON_FILES`, and update/pass all compatibility/VM unit tests. | Completed | TASK-238 |
| TASK-240 | Run full local and disposable `/tmp` official v0.2.19 artifact gates, record VM/manual handoff, and close out | Execute full local gates (via Gaori/Make) and disposable `/tmp` checkout official `v0.2.19` `make test-podway-compat` after verified archive fetch, execute or hand off separately authorized UTM VM installed suites and Master manual verification without overclaiming, obtain Master acceptance, promote Canonical Outcomes, and settle the dossier. | Completed | TASK-239 |

## EPIC-051: Adopt Sorage v0.1.6 and redesign Channel and Exchange collaboration

**Status:** `Completed`

**Target Release:** v0.1.24

**Depends On:** External Sorage `v0.1.6` release; EPIC-035; EPIC-044; EPIC-049; EPIC-050

Raise Aquarium's minimum supported stable Sorage floor from `v0.1.4` to `v0.1.6`
(within `v0.1.x`, native Apple Silicon macOS) and update Aquarium's setup
inspectors, tool catalog, workflow skills and references, documentation,
regression suites, and active UTM VM recipes for every added, changed, and
restricted feature across Sorage `v0.1.5` and `v0.1.6`. Co-manage all three
Sorage `v0.1.6` paired skills (`use-sorage`, `start-exchange`, `join-exchange`)
under the multi-skill inspector convention established in `EPIC-050`:
`inspect_global_tools.py` (`.v11`, `tools.sorage.paired_skills` plus a retained
`paired_skill` alias) and `inspect_tools.py` (`.v27`, 17-entry
`trusted_global_skills`, `tools.sorage.agent_skills`, an `agent_skill` alias,
and `global_skill_readiness`, keeping `use-sorage` as the sole skill gate for
repository `readiness_status`). Adopt the 59-tool MCP catalogue (`35` M9 and
`24` Exchange tools with `readOnlyHint: true`, 15-second MCP join budget, and
an automatic MCP session keeper), `HND-027` self-handoff prohibition,
`ADR-0041` root-safe `VAULT_CONTAINMENT`, legacy `/` binding isolation, `web`
and `daemon` CLI JSON cutover, `CHN_TOO_LARGE` and `CHN_INVALID_INPUT` staging
error parity, Project archive and last-binding Exchange claim revocation,
Exchange backup and restore (`material-revalidate`) boundaries, and `ADR-0038`
plus `ADR-0039` baseline notes.

Redesign Aquarium's Sorage Channel and Exchange integration through one shared
workflow reference (`plugins/aquarium/references/sorage-collaboration.md`) that
delegates broker operations to installed upstream `$use-sorage`,
`$start-exchange`, and `$join-exchange` without adding an `$aquarium:exchange`
wrapper skill, duplicating Sorage manuals, or adding Aquarium-only limits.
Integrate concise explicit-authorization Exchange hooks across Design
(`new-feature`, `refactor`, `new-project`), Diagnosis (`war-room`), Delivery
(`epic-squad` CO, `epic-handler`, `task-handler`), Validation (`epic-validator`),
and Release (`release-handler`) while keeping single-repo leaves and standalone
reviews out of Exchange initiation, respecting AGY's 24 KB skill-body validator
warning without creating a quota, and keeping all 21 Podway v3 YAML files, 8
reusable JSON files, and `known-sources-v3.json` untouched. Reconcile
post-`EPIC-049` and `EPIC-050` `epic-squad` (and planned `EPIC-045`
`release-squad`) around Sorage `v0.1.6` Channel across `herdr-tui`, `herdr-core`,
read-only `herdr-zcode` SO, and linked `herdr-review`, with Coordinator-only
Exchange ownership wired into Podway v3 Design Regression multi-surface
settlement gates. Keep root `AGENTS.md` within its `<= 12,288`-byte target and
reconcile multi-host skill and MCP boundaries bidirectionally with `EPIC-030`
(`TASK-162`). Every member Task carries its own regression tests so `make test`
stays green on every commit.

This change is breaking: existing Sorage `v0.1.4` and `v0.1.5` installations
must complete a matching-prior-binary backup, verification, and separate restore
drill (using published GitHub Release assets only) before the one-way
`schema 12/16` to `17` and `format 4` to `5 notices` upgrade, install
`start-exchange` and `join-exchange` alongside updated `use-sorage`, and
reconnect Sorage MCP (`35` to `59` tools). Keep host state untouched during
development and complete installed UTM VM verification (`sorage-adoption` with
both `v0.1.4` to `v0.1.6` and `v0.1.5` to `v0.1.6` rollback drills,
`squad-channel`, and pre-release `release-acceptance`) plus Master's separate
skill functional verification before release.

**Canonical Outcomes:** [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [capabilities](../specs/capabilities.md), [workflow contracts](../specs/workflow-contracts.md), [safety and evidence](../specs/safety-and-evidence.md), [architecture overview](../architecture/README.md), [components architecture](../architecture/components.md), [Sorage collaboration contract](../../plugins/aquarium/references/sorage-collaboration.md), [tool catalog](../../plugins/aquarium/references/tool-catalog.md), [production status](../../plugins/aquarium/references/production-status.md), [evidence residency](../../plugins/aquarium/references/evidence-residency.md), [global setup skill](../../plugins/aquarium/skills/dev-setup-global/SKILL.md), [AGENTS.md](../../AGENTS.md), [testing contract](../../TESTING.md), [VM verification guide](../../tests/vm/README.md), [sorage-adoption scenario](../../tests/vm/recipes/scenarios/sorage-adoption.md), [squad-channel scenario](../../tests/vm/recipes/scenarios/squad-channel.md), [README](../../README.md), [README.ko](../../README.ko.md), [PRIVACY](../../PRIVACY.md), [TERMS](../../TERMS.md), and [CHANGELOG](../../CHANGELOG.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-241 | Adopt Sorage v0.1.6 floor, 3-skill inspection (`v11`/`v27`), setup contracts, and inspector tests | Raise the Sorage floor to `v0.1.6` (`v0.1.x`), update `tool-catalog.md` and `production-status.md` with published `v0.1.6` digests, 59-tool MCP, one-way schema-17/format-5 upgrade, `HND-027`, `ADR-0041`, `ADR-0038`/`ADR-0039`, and Exchange claim/backup rules; upgrade `inspect_global_tools.py` (`.v11`, `paired_skills`) and `inspect_tools.py` (`.v27`, 17 `trusted_global_skills`, `agent_skills`, `global_skill_readiness`, preserving `use-sorage` as the `readiness_status` gate); update `dev-setup*`, `test_inspect_tools.py`, `test_inspect_global_tools.py`, `mulgae_adoption.py` (`.v11`), and `test_mulgae_adoption_unit.py`; pass `make test`. | Completed | External Sorage `v0.1.6` release; EPIC-035; EPIC-050 |
| TASK-242 | Establish shared Sorage collaboration contract and integrate non-Squad workflows | Add `plugins/aquarium/references/sorage-collaboration.md` defining Channel, Exchange (same-Installation `>= 2` Projects, `exchange_join` resume, unanimous voting + all-requests disposition, 15s join / 30s notice slot), non-self Handoff, and Memo selection, explicit authorization, untrusted peer data, Plan Mode MCP + session keeper versus CLI fallback, Design Regression, and multi-host boundaries; wire concise hooks into Design, Diagnosis, Delivery, Validation, and Release skills plus `evidence-residency.md` without modifying shipped Podway v3 assets; pass `make test`. | Completed | TASK-241 |
| TASK-243 | Reconcile post-`EPIC-049`/`EPIC-050` `epic-squad`, v3 Channel tests, and `release-squad` dossier with Sorage v0.1.6 | Update `adaptive_channel.py:105` (`v0.1.6+`) while preserving dual-Herdr, `herdr-zcode` SO, and `CHN_TOO_LARGE`/`CHN_INVALID_INPUT` handling; add v3 refusal coverage to `test_adaptive_channel_v3_unit.py` and clean the `0.1.4` fixture in `test_adaptive_channel_unit.py`; update `epic-squad` and `workflow-roles.md` around Sorage `v0.1.6+` Channel and Coordinator-only Exchange with Podway v3 Design Regression settlement gates; reconcile `docs/todo/TODO-RELEASE-PROCEDURES.md` (`EPIC-045`); pass `make test`. | Completed | TASK-242; EPIC-049; EPIC-050 |
| TASK-244 | Synchronize governance, canonical/public docs, and active VM suites | Update root `AGENTS.md` (`<= 12,288` bytes), canonical specs, architecture/ops docs, `README.md`, `README.ko.md`, `PRIVACY.md`, `TERMS.md`, and `TESTING.md` with prose passes; upgrade `sorage_adoption.py` (3-skill `observe_installation()` shared with `squad_channel.py`), `squad_channel.py`, `host_suites.json`, `fixtures/squad-channel/cases.json`, scenarios (`v0.1.4` to `v0.1.6` and `v0.1.5` to `v0.1.6` drills), `test_vm_recipes_unit.py`, and `test_vm_host_bundle_unit.py` while keeping historical `TASK-100` combination pins untouched; pass `make test`. | Completed | TASK-243 |
| TASK-245 | Qualify installed Sorage v0.1.6 adoption and collaboration in UTM VM and close out | Run `sorage-adoption` and `squad-channel` in the dedicated UTM macOS VM under separate VM authority (verifying `v0.1.4` to `v0.1.6` and `v0.1.5` to `v0.1.6` upgrades and published-binary rollback drills, 3 skills, 59-tool MCP, Plan Mode Exchange, `HND-027`, `ADR-0041`, Squad Channel, and zero-drift restoration; document `mulgae-adoption` `.v11` re-run or reuse rationale); record limits, reconcile `CHANGELOG.md`, promote Canonical Outcomes, and settle the dossier after Master acceptance. | Completed | TASK-244 |

## EPIC-052: Unify Aquarium across AGY, Claude Code, Codex, and ZCode

**Status:** `Completed`

**Depends On:** EPIC-047; EPIC-048; EPIC-049; EPIC-050; EPIC-051

Supersedes cancelled [EPIC-030](#epic-030-unify-aquarium-delivery-across-five-agent-hosts). Deliver official first-class Aquarium plugins for **AGY (1st)**, **Claude Code (2nd)**, **Codex (3rd)**, and **ZCode/GLM (4th)** from `irootkernel/aquarium` using independent per-host manifests and isolated hooks (`hooks.json` for AGY and `hosts/{claude,codex,zcode}/hooks.json`, removing the conflicting default `hooks/hooks.json`) while sharing workflow contracts, Podway `v3` procedures, Sorage `v0.1.6+` Channel/Exchange semantics, and stdlib/Python helpers. Grok is removed, and separate `aquarium-for-*` repositories retire cleanly without temporary mirrors or sync redirects after distribution cutover. Execute `EPIC-052` ahead of [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad); per Master's `2026-12-04` scope split, `TASK-253` completes local four-host release-contract alignment and defines planned [EPIC-053](#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories), while actual `v0.1.24` release execution, pre-publication `release-acceptance`, post-publication distribution verification, and `aquarium-for-*` repository retirement belong to `EPIC-053` (`EPIC-045` retains its `v0.1.24` coordination target and reconciles Release Procedures and Release Squad against `EPIC-052`'s four-host package pipeline).

Upfront `TASK-246` completed disposable/static host baselines (`mulgae`/`gaori`/`sorage v0.1.4`/`uvx ooo` MCP stdio protocol/schema/env probes; AGY `-p` 3-way hook response + `exit 2` block + `.agents/mcp_config.json` + subfolder `validate` + install-source check (no host install); Claude `--strict`/`directory` + `--plugin-dir` E5 checks without `--bare`; Codex isolated `CODEX_HOME` install + frontmatter tolerance + `[features].hooks` + static `${CLAUDE_PLUGIN_ROOT}` fallback check; ZCode `zcode plugins validate`, `ZCODE_STORAGE_DIR` repo-root add, root `hooks.json` ignore, `zcode plugins uninstall ... --force`, and `zcode.cjs` frontmatter check) and deferred interactive/host-install-gated probes (AGY `swarm` `PreToolUse` & interactive `default`/`auto`, live `hosts/codex/hooks.json` trust/execution & `${CLAUDE_PLUGIN_ROOT}` fallback, ZCode `zcode hooks trust`/`-p`/Plan Mode MCP & live `disable-model-invocation` runtime behavior, global `mcp_config.json` `cwd` & `HAEPARI_HOME`, `gaori` `type-array`, live `agy plugin install` local/populated directory or release `.zip`, AGY & Claude Plan Mode Sorage `v0.1.6` 59-tool write checks, `@aquarium-for-claude` coexistence, and VM guest auth) to `TASK-252` (with Partner Marketplace live install originally routed to `TASK-253` and moved to planned `EPIC-053` on 2026-12-04; the stalled interactive ZCode advisory turn is deferred to `TASK-250` Gate Z per Master's 2026-12-02 approval). Host-native implementation and cross-host tasks (`TASK-248`, `TASK-249`, `TASK-250`, `TASK-251`/`252`) apply a bounded 2-step advisory contract (1 pre-implementation host optimization proposal and 1 post-implementation host review, strictly advisory to Coordinator and single Writer); `TASK-246` executed its bounded post-probe / pre-implementation advisory pass across AGY, Claude Code, and Codex with Master-approved deferral of the stalled interactive ZCode turn to `TASK-250` Gate Z. Factor oversized and boundary skills (`385,178` decimal body bytes across 32 files) into `skills/<name>/references/` so every skill body complies with AGY's decimal `24,000`-byte cap (`<= 20,000` B target) and 20,000-token budget; prohibit `define_subagent`, `--agent`, `.agents/agents/*`, `plugins/aquarium/agents/`, and `/teamwork` via the AGY Issue `#1890` 2-Track delegation contract (`research` plus native `swarm`). Extend `dev-setup-global` with independent `host_companions` excluding Aquarium (`agy-fast` + `gemini-frontend-design` for AGY; empty initial lists for Codex, Claude Code, and ZCode while preserving `herdr-zcode` as a shared global tool), unify `humanize-korean` inside the `17` trusted global skills under `~/.agents/skills/`, and prevent dot-dir sibling shadowing.

This migration is **breaking** for prior separate-edition users (`@aquarium-for-claude`, `@aquarium-for-glm`, manual `v0.1.23` AGY snapshots, `@aquarium-for-grok`) and shifts primary E2E (`make test-e2e`) and Haepari UTM macOS VM qualification (`20` -> `17` consolidated suites) from Codex to **AGY**. Structural checks, local compatibility gates, and planning consultations prove zero installed behavior; dedicated UTM VM execution, host plugin installations, external releases, and `aquarium-for-*` repository retirement require separate explicit authorizations.

**Canonical Outcomes:** [ADR-0013](../architecture-decision-records/0013-single-repo-four-host-plugin-unification.md), [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md), [ADR-0001](../architecture-decision-records/0001-codex-primary-runtime-and-defined-toolchain.md), [capabilities](../specs/capabilities.md), [workflow contracts](../specs/workflow-contracts.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [safety and evidence](../specs/safety-and-evidence.md), [agent orchestration](../specs/agent-orchestration.md), [review routing](../specs/review-routing.md), [architecture overview](../architecture/README.md), [components architecture](../architecture/components.md), [workflow runtime](../architecture/workflow-runtime.md), [verification architecture](../architecture/verification.md), [state and evidence](../architecture/state-and-evidence.md), [AGY runtime rule](../../plugins/aquarium/rules/aquarium-agy-runtime.md), [host companions reference](../../plugins/aquarium/skills/dev-setup-global/references/host-companions.md), [skill invocation gating](../../plugins/aquarium/references/skill-invocation-gating.md), [Claude host adapter](../../plugins/aquarium/hosts/claude/adapter.md), [release policy](../ops/release-policy.md), [Haepari VM operations](../ops/haepari-vm-verification.md), [AGENTS.md](../../AGENTS.md), [TESTING.md](../../TESTING.md), [VM verification guide](../../tests/vm/README.md), [four-host-qualification scenario](../../tests/vm/recipes/scenarios/four-host-qualification.md), [README](../../README.md), [README.ko](../../README.ko.md), [bundled plugin README](../../plugins/aquarium/README.md), [PRIVACY](../../PRIVACY.md), [TERMS](../../TERMS.md), and [CHANGELOG](../../CHANGELOG.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-246 | Freeze four-host capabilities and run early MCP, hook, and frontmatter compatibility probes | Freeze AGY/Claude/Codex/ZCode CLI and paired-tool baselines post-`EPIC-047`–`051` (dropping Grok); complete disposable/static Day-1 MCP, hook, validator, and frontmatter probes plus bounded AGY, Claude Code, and Codex advisory reviews and static ZCode CLI/desktop/bundle checks; defer `vm_only`/host-install-gated probes to `TASK-252` and the stalled interactive ZCode advisory turn to `TASK-250` Gate Z (Master-approved 2026-12-02). | Completed | EPIC-047; EPIC-048; EPIC-049; EPIC-050; EPIC-051 |
| TASK-247 | Separate shared instructions (<24,000 B), define host-neutral gating, and unify runtime/commit-gate contracts | Refactor oversized/boundary skills (`epic-validator`, `release-qa`, `task-handler`, `task-commit`, `dev-setup`, `epic-handler`, plus `release-handler` headroom) into `skills/<name>/references/` (`< 24,000` decimal B bodies), define explicit `references/` subagent handoff contracts, apply host-neutral 3-class gating (`disable-model-invocation: true`, accepting ZCode `0.18.0` non-enforcement as a documented Master-approved host limitation), merge multi-payload `task_commit_gate.py`, and replace all `.codex-plugin/plugin.json` hardcodes (`status`, `version`, `Makefile`, `release-policy`, VM scripts, tests) with a fail-closed multi-manifest resolver (`>= 1` present) while keeping Podway `v3` assets byte-identical. | Completed | TASK-246 |
| TASK-248 | Build single-repo four-host packaging, isolate hooks/manifests, preserve Codex, and enforce strict validation | Establish `.antigravity-plugin/`, `.claude-plugin/`, `.codex-plugin/`, and `.zcode-plugin/` manifests (`"logo": "assets/logo.svg"` for AGY; omitting Claude `"agents"` pointer until `TASK-250`) and marketplaces (repo-root directory source for ZCode) with bounded Step 1/2 four-host optimization and review; remove shared `hooks/hooks.json` in favor of independent root `hooks.json` (named AGY top-level hook key) + `hosts/{claude,codex,zcode}/hooks.json` (updating `validate.rb` default-hook checks); add `logo.svg`, square PNG icon for Claude directory profile, and `plugins/aquarium/README.md` (`>= 40` words); forbid `plugins/aquarium/agents/`; generalize `candidate_artifact.py` deterministic `git ls-tree` builders with 4-manifest `-dev.<sha>` stamping; extend `validate.rb` (no `codex plugin validate` CLI) and offline `tests/e2e/` while preserving Codex behavior. | Completed | TASK-247 |
| TASK-249 | Integrate AGY primary runtime, Issue #1890 2-Track delegation, and per-host global companion contracts | Apply bounded Step 1/2 AGY review; finalize `rules/aquarium-agy-runtime.md` (`trigger: model_decision`), authorize native `swarm` in `epic-squad`/`release-qa`, wire Issue `#1890` 2-Track delegation, upgrade `inspect_global_tools.py`/`inspect_tools.py`/`inspect_ouroboros.py` for host-scoped MCP timeouts (preserving Codex `3600s` `gaori` / `7501s` `mulgae`, updating `[features].hooks`, and running Ouroboros MCP via `uvx`), unify `humanize-korean` inside the `17` trusted global skills under `~/.agents/skills/`, relink legacy non-symlink copies across all `17` canonical trusted skills under `$CLAUDE_CONFIG_DIR/skills/` with absolute symlink targets (Master-approved 2026-12-02), externalize backups with dot-dir shadowing detection, keep `herdr-zcode` shared globally, and enforce AGY `agy-fast` + `gemini-frontend-design` (`enabled != false` `demolab`) companions (`[]` initial for Codex/Claude/ZCode). | Completed | TASK-248 |
| TASK-250 | Integrate Claude Code (2nd) and ZCode (4th) native plugin support | Deliver isolated **Gate C** (Claude `hosts/claude/agents/*.md` without default `isolation: worktree`, `.claude-plugin/plugin.json` `"agents"` array, `adapter.md`, `hosts/claude/hooks.json`, `$CLAUDE_CONFIG_DIR/skills/` symlinks, MCP dedup) and **Gate Z** (independent `.zcode-plugin/`, `hosts/zcode/hooks.json`, built-in `Agent` role routing without `<plugin>/agents/`, MCP timeout & `HAEPARI_HOME` contracts, `zcode hooks trust` / `ZCODE_STORAGE_DIR` / `aquarium-for-glm` orphan detection, preserved `$use-herdr-zcode` Support-Operator scoping, completing the Master-approved deferred ZCode advisory review from `TASK-246` and documenting the ZCode `0.18.0` `disable-model-invocation` host limitation), each with bounded Step 1/2 host optimization and review. | Completed | TASK-248; TASK-249 |
| TASK-251 | Migrate E2E and Haepari UTM VM harness to AGY primary and consolidate redundant Codex suites | With bounded Step 1/2 AGY and cross-host harness review, generalize `host_suites.json` (`AQUARIUM_GUEST_HOST=agy`), build multi-host `tests/vm/` bundle/recipe adapters (`[features].hooks` for Codex) and AGY native observer (`native_observation.py`, using `agy -p="..."` / headless `--dangerously-skip-permissions` and retaining Codex observer), extend zero-drift restore (`settings.json`, `PLUGIN_DATA`, Codex hook trust), migrate 6 core gates + 7 active suites to AGY primary, retain 3 neutral Haepari probes, consolidate/retire 4 redundant Codex suites (`haepari-combination`, `role-foundations`, `epic-squad`, `epic-role-procedures`) under explicit assertion handoff mapping, and add `four-host-qualification` (`20` -> `17` suites). | Completed | TASK-249; TASK-250 |
| TASK-252 | Qualify four-host installation, AGY Plan Mode MCP, and clean recovery in dedicated UTM VM | Execute `four-host-qualification` (`6/6` `PASS` incl. `zcode hooks trust` and `zcode plugins uninstall ... --force`), Master-attended Codex `0.172.0` interactive `Hooks need review` re-trust UI + live DENY/ALLOW verification (`hosts/codex/hooks.json`), and full `2026-12-04` AGY-primary UTM re-verification (`sorage-adoption` `12/12`, `squad-channel` `15/15`, `herdr-runtimes` `10/10` with `GLM-5.4$max`, `release-orchestration` `13/13`, `mulgae-adoption` `11/11` with `GLM-5.4$max`, `release-acceptance` `12/12` `PASS` on `36ab3c5a` with `consumer_cleanup: verified` and zero `.pyc` bytecode, alongside `podway-upgrade`, `project-setup`, and core probes) in the dedicated UTM macOS VM under separate authorization, verifying prior-edition replacement and zero-drift restoration while keeping final pre-publication `v0.1.24` `release-acceptance` under planned `EPIC-053`. | Completed | TASK-251 |
| TASK-253 | Align four-host release contracts locally and plan `EPIC-053` `v0.1.24` release cutover | Update `docs/ops/release-policy.md`, `TESTING.md`, `release-handler` references, and remaining deferred `EPIC-030` references (`tool-catalog.md`, `epic-squad-collaboration.md`, `release-orchestration.md`, `tests/vm/fixtures/release-orchestration/cases.json`) for four-host validation and AGY-primary VM gates; per Master's `2026-12-04` scope split, register planned `EPIC-053` (`TASK-255`–`TASK-257`) and `docs/todo/TODO-RELEASE-V0.1.24.md` to own actual `v0.1.24` release execution, pre-publication `SUITE=release-acceptance`, post-publication four-host verification, and `aquarium-for-{claude,glm,grok}` retirement. | Completed | TASK-252 |
| TASK-254 | Promote canonical documentation, reconcile `EPIC-045`, and close `EPIC-052` | Promote accepted four-host specs, architecture, ADR(s), guides, ops runbooks, and public/legal docs with prose passes; reconcile `EPIC-045` (`docs/roadmap/README.md` + `docs/todo/TODO-RELEASE-PROCEDURES.md` including stale `EPIC-049`/`EPIC-051` cross-references) to AGY-primary packages; obtain Master's overall acceptance; replace `Detailed SOT` with `Canonical Outcomes` and delete `TODO-FOUR-HOST-UNIFICATION.md` cleanly. | Completed | TASK-253 |

## EPIC-053: Release Aquarium v0.1.24 and Retire Legacy aquarium-for-* Repositories

**Status:** `Planned`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-052; EPIC-054; EPIC-056; EPIC-057; EPIC-058

Execute the separately authorized **Aquarium `v0.1.24`** four-host release cutover and legacy repository retirement split out of `EPIC-052` `TASK-253` on `2026-12-04`, following completed `EPIC-052`, [EPIC-054](#epic-054-adopt-haeryong-v01x-and-stack-diagram-authoring-integration), [EPIC-055](#epic-055-adopt-gaori-v02x-i4-observation-dual-read-across-four-hosts), completed [EPIC-056](#epic-056-add-aquariumtool-adoption-skill-for-aquarium-ecosystem-tool-releases), completed non-breaking [EPIC-057](#epic-057-establish-unified-four-host-runtime-adapter-and-align-epic-handler-and-epic-squad), and [EPIC-058](#epic-058-adopt-podway-v0220-store-18-xrefs-and-dirws-standalone-directory-workspaces). Master's `2026-12-11` ordering (`EPIC-058` -> `EPIC-053` -> [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad)) settles the release cadence: `v0.1.24` releases after `EPIC-058` and ahead of `EPIC-045`. Covers every breaking change since `v0.1.23` (`aquarium:setup`, Mulgae `v0.1.28`, Herdr Core, Podway `v0.2.20` Store 18 / Procedure v3 / Execution Group v1 / `XREFS` / `DIRWS` from `EPIC-050` and `EPIC-058`, Sorage `v0.1.6` 3-skill / 59-tool MCP / schema 17 / format 5, `EPIC-052` four-host single-repo cutover + Grok removal + `aquarium-for-*` retirement, and `EPIC-054` Haeryong `v0.1.x` / `stack-diagram` `.v13`/`.v29` 19-skill cutover + `aquarium-status` scoped-component runtime update) alongside additive `EPIC-055`, `EPIC-056` (`33` bundled skills), and `EPIC-057` (unified four-host runtime adapter + `ADR-0015`). Post-`v0.1.24` `EPIC-045`, [EPIC-059](#epic-059-implement-auto-dossier-creation-independent-review-and-commit-podway-v3-workflow), and [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) sit strictly outside `v0.1.24`. This planned Epic grants no release, VM, commit, push, tag, GitHub Release, host-install, or repository archival/deletion authority; each boundary requires explicit authorization under [`docs/ops/release-policy.md`](../ops/release-policy.md) and `$aquarium:release-handler`.

**Detailed SOT:** [Aquarium v0.1.24 release and legacy repository retirement dossier](../todo/TODO-RELEASE-V0.1.24.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-255 | Prepare `v0.1.24` candidate, run Podway `v0.2.20` compat gate, reconcile `CHANGELOG.md`, and run offline Release QA | Verify official Apple Silicon Podway `v0.2.20` archive/checksum and run `PODWAY_BIN=<extracted> make test-podway-compat` in a disposable `/tmp` checkout with zero live `.podway/runtime/`; semantically reconcile `CHANGELOG.md` against `v0.1.23..HEAD` (including `EPIC-057` and `EPIC-058`) with Master's exact diff approval and `$aquarium:task-commit` (`intentional no-note`); prove live `origin/main` ancestry without fetching; complete offline `$aquarium:release-qa` full pass with frozen confirmation evidence. | Planned | EPIC-052; EPIC-054; EPIC-056; EPIC-057; EPIC-058 |
| TASK-256 | Run pre-publication VM acceptance, full `v0.1.24` gate, four-host artifacts, and ordered GitHub publication | Run AGY-primary `make test-vm-host SUITE=release-acceptance MODE=manual` and required `SUITE=four-host-qualification MODE=manual` (covering post-`TASK-252` four-host payload updates from `EPIC-054`, `EPIC-056`'s 33-skill package, `EPIC-057`'s four-host runtime adapter + `ADR-0015`, and `EPIC-058`'s four-host Podway `v0.2.20` inspector and paired-skill pins, while `EPIC-058` `TASK-281` owns Store 18/`XREFS`/`DIRWS` functional evidence) in the dedicated UTM macOS VM under explicit Haepari authority (pinning guest `agy` alongside `aquarium-plugin 0.1.23`, `codex`, and `podway 0.2.17` in `AQUARIUM_VM_BASELINE_PROFILE`, plus sealed `v0.2.20`/`v0.2.17` Podway inputs for `release-acceptance`); synchronize `0.1.24` across all four host manifests, `tests/validate.rb`, and `CHANGELOG.md` heading; pass uninterrupted `RELEASE_TAG=v0.1.24 make test`, diff check, mismatch rejection, and optional `AQUARIUM_VALIDATE_NATIVE_CLIS=1`; check uncompressed `-dev.<sha12>` per-host reproducibility via `candidate_artifact.py`, separately package the distributable `v0.1.24` AGY `.zip` archive, and prepare AGY Partner Marketplace submission readiness; create `[REL] Release v0.1.24` and execute ordered `inspect_publication_state.py` publication plus next-cycle `Unreleased` decision. | Planned | TASK-255 |
| TASK-257 | Verify four-host live distribution, retire `aquarium-for-*` repositories, and close `EPIC-053` | Verify post-publication installs across AGY (`.zip` + Partner Marketplace), Claude Code (`--sparse`), Codex (`.agents/plugins/marketplace.json`), and ZCode (repo-root `.claude-plugin/marketplace.json`); confirm live `aquarium-for-glm` `origin/main` against `9af63ec` and record live `origin/main` at execution time for `aquarium-for-claude` and `aquarium-for-grok` (`031e88c` and `f7a78d2` observed during `2026-12-04` `TASK-253` discovery); archive or delete `irootkernel/aquarium-for-{claude,glm,grok}` under separate explicit authorization with zero mirrors or sync redirects; verify retired status and close out `EPIC-053` and its dossier. | Planned | TASK-256 |

## EPIC-054: Adopt Haeryong v0.1.x and stack-diagram authoring integration

**Status:** `Completed`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-052; External Haeryong `v0.1.0` release; External `caru-ini/stack-diagram` `v0.8.0` release

Adopt **Haeryong `>=v0.1.0`** (`v0.1.x`, native Apple Silicon macOS headless archive as primary release path with optional Companion disclosure) and **`caru-ini/stack-diagram` `>=v0.8.0`** as optional user-global integrations across all four supported Aquarium hosts (`agy`, `claude`, `codex`, `zcode`), without adding either to the production-binary baseline (`Podway`, `Mulgae`, `Gaori`) or registering an MCP server. Deliver exact double-checksum (`SHA256SUMS` + `compatibility.json` + `haeryong version --json` envelope `data.binary`/`data.skill_sha256` pairing) global setup and upstream versioned-extract/backup/stop/reinstall upgrade guidance for `haeryong` and `use-haeryong`, exact GitHub release-tag + `inspect_skill_inventory.py` global setup for `stack-diagram` (`--component stack-diagram`, independent Python 3.9+ / optional Playwright+Chromium authoring-host prerequisite checks, zero `npm`/`npx` install dependency), atomic `17` -> `19` `CANONICAL_TRUSTED_SKILLS` + `.v13`/`.v29` inspector cutover (classifying absent optional canonical skills as `not_installed` in Claude `host_skill_links` so non-adopters stay `configured` while enforcing absolute symlinks whenever installed, plus shadowing tables and advisory external skill size / ZCode `skills.metadataBudget` diagnostics), opt-in `--include-haeryong` repository setup, additive `dev-setup-bundle` `v2` tool tokens, `aquarium-status` scoped component tokens, consumer `agents-guidance.md` routing, and one shared explicit-authorization workflow contract (`plugins/aquarium/references/haeryong-integration.md`) strictly allowlisting the `8` workflow-owner skills — Design (`plan`), Delivery (`plan`/`result_report`, Coordinator-only in `epic-squad`), Diagnosis (`war-room` post-Group -> `investigation`), and Validation (`epic-validator` -> `result_report`) — to invoke `$use-haeryong` (`features.drafts` default under `ai.enabled: false`, non-blocking `$stack-diagram` inline-SVG/local-static fallback, pass-through of `haeryong context refs --json` only when `features.context_refs == true` without setting `AQUARIUM_CONTEXT`, zero Gul cockpit integration, zero Podway `v3` asset changes, and every skill body `< 24,000` decimal bytes). Reconcile overlapping `epic-handler`/`epic-squad` references, VM suite registry/count (`17` -> `18`), `TESTING.md` `SUITE=all` exclusions, and suite-count assertions with planned [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad) depending on completion order.

This change is **breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md): adding `haeryong` and `stack-diagram` to `aquarium-status` (`status_contract.py` `COMPONENTS`) requires existing users to apply an approved managed `aquarium-status` runtime update before submitting new scoped `haeryong`/`stack-diagram` setup records, advances global/repository inspector schemas from `.v12`/`.v28` to `.v13`/`.v29`, and expands `CANONICAL_TRUSTED_SKILLS` / `trusted_global_skills` from `17` to `19` (enforcing Claude Code absolute symlinks under `$CLAUDE_CONFIG_DIR/skills/` whenever optional skills are installed while classifying absent optional skills as `not_installed`). Keep host state untouched during development, treat `v0.1.1+` live behavior as `unverified` until published, and complete installed AGY-primary UTM macOS VM `haeryong-adoption` qualification (with host-sealed `AQUARIUM_VM_HAERYONG_ADOPTION_INPUT` `v0.1.0`/`v0.8.0` inputs, isolated foreground `haeryong daemon run`, and headless CLI pairing) plus Master's separate manual skill verification before closeout.

**Canonical Outcomes:** [tool-catalog.md](../../plugins/aquarium/references/tool-catalog.md), [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md), [evidence-residency.md](../../plugins/aquarium/references/evidence-residency.md), [production-status.md](../../plugins/aquarium/references/production-status.md), [host-companions.md](../../plugins/aquarium/skills/dev-setup-global/references/host-companions.md), [agents-guidance.md](../../plugins/aquarium/skills/dev-setup/references/agents-guidance.md), [dev-setup-bundle manifest](../../plugins/aquarium/skills/dev-setup-bundle/references/manifest.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [capabilities](../specs/capabilities.md), [workflow contracts](../specs/workflow-contracts.md), [safety and evidence](../specs/safety-and-evidence.md), [production status spec](../specs/production-status.md), [architecture overview](../architecture/README.md), [components architecture](../architecture/components.md), [verification architecture](../architecture/verification.md), [AGENTS.md](../../AGENTS.md), [TESTING.md](../../TESTING.md), [VM verification guide](../../tests/vm/README.md#task-263-installed-haeryong-v010-and-stack-diagram-v080-observations), [haeryong-adoption scenario](../../tests/vm/recipes/scenarios/haeryong-adoption.md), [README](../../README.md), [README.ko](../../README.ko.md), [PRIVACY](../../PRIVACY.md), [TERMS](../../TERMS.md), and [CHANGELOG](../../CHANGELOG.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-258 | Adopt Haeryong (`>=v0.1.0`) and `stack-diagram` (`>=v0.8.0`) global setup, atomic `.v13`/`.v29` 19-skill cutover, and version inventory | Re-verify both Haeryong (`v0.1.0` assets / latest `v0.1.x` tag) and `caru-ini/stack-diagram` (`>=v0.8.0`) upstream metadata; add `Haeryong` (upstream versioned-extract/backup/stop/reinstall upgrade flow) and `stack-diagram` to `tool-catalog.md`, `dev-setup-global`, `host-companions.md`, and `inspect_versions.py` (with dedicated Haeryong `--json` envelope parsers reading `data.binary`/`data.skill`/`data.skill_sha256`/`data.target == "darwin/arm64"` in `inspect_versions.py` and `inspect_global_tools.py`); execute the atomic `17` -> `19` `CANONICAL_TRUSTED_SKILLS` (`+trusted_global_skills` dict, optional Claude `not_installed` symlink handling, shadowing tables) and `.v12`/`.v28` -> `.v13`/`.v29` cutover and update all affected `.v12`/`.v28`/17-skill docs (`claude/adapter.md`, `dev-setup/SKILL.md`, `tool-integrations.md`, `capabilities.md`, `PRIVACY.md` download sources, `local-interfaces.md`, `production-status.md`, `sorage-collaboration.md`) and tests (`mulgae_adoption.py`, `sorage-adoption.md`, unit tests); pass `make test`. | Completed | EPIC-052; External Haeryong `v0.1.0` release; External `caru-ini/stack-diagram` `v0.8.0` release |
| TASK-259 | Add repository-level Haeryong inspection, bundle v2 tokens, `aquarium-status` scoped tokens, and consumer guidance | Add opt-in `--include-haeryong` / `--haeryong-profile` bounded read-only probes to `inspect_tools.py` (`.v29`), update `dev-setup` skills/references (`agents-guidance.md` consumer routing) and `docs/specs/local-interfaces.md`, add `haeryong` and `stack-diagram` to `dev-setup-bundle` `v2` (`normalize_manifest.py`, `manifest.md`, `plugins/aquarium/assets/templates/aquarium-dev-setup-bundle.template.yaml`; `stack-diagram` global-only) and `aquarium-status` (`status_contract.py`, `production-status.md`, `docs/specs/production-status.md` breaking upgrade contract) with unit/integration/e2e tests; pass `make test`. | Completed | TASK-258 |
| TASK-260 | Author shared Haeryong workflow contract and integrate explicit-authorization workflow hooks | Create `plugins/aquarium/references/haeryong-integration.md` (document-purpose mapping, closed 8-skill owner allowlist with CO-only Squad writes, strict Plan Mode read-only, `war-room` post-Group approval, `features.drafts` default under `ai.enabled: false`, non-blocking `stack-diagram` fallback, `features.context_refs` pass-through without `AQUARIUM_CONTEXT` or Gul cockpit); wire concise hooks into the 8 allowlisted workflow skills and `evidence-residency.md` keeping skill bodies `< 24,000` B and Podway `v3` assets byte-identical; update workflow/evidence specs and run structural/link checks (no prose-pinning); pass `make test`. | Completed | TASK-259 |
| TASK-261 | Synchronize cross-cutting architecture, root `AGENTS.md`, and public/legal documentation | Update `docs/specs/tool-integrations.md`, `docs/architecture/{README,components}.md`, Aquarium root `AGENTS.md` (`<= 12,288` B), `README.md`, `README.ko.md`, `PRIVACY.md` (completing `stack-diagram` authoring icon-fetch endpoint disclosures and tag+inventory install distinction), and `TERMS.md` with `$humanizer` / `$humanize-korean` prose passes; pass `inspect_docs.py`, `ruby tests/validate.rb`, `git diff --check`, and `make test`. | Completed | TASK-260 |
| TASK-262 | Add offline integration tests and AGY-primary UTM VM `haeryong-adoption` verification suite | Add envelope-faithful fake-binary offline tests (`v0.1.0` double-checksum/`data.skill_sha256`, synthetic `v0.1.1+` `companion_skills`/`context_refs`, `stack-diagram` 19-file tree, Claude `not_installed`/absolute-symlink checks, dot-dir shadowing); register AGY-primary `haeryong-adoption` (`epic-054-task263-explicit-vm-test-authority`, `AQUARIUM_VM_HAERYONG_ADOPTION_INPUT`, `17` -> `18` suites) across `tests/vm/{host_suites.json,host_wrapper.py,host_bundle.py,README.md}`, `recipes/{guest_main.py,haeryong_adoption.py}` (foreground `haeryong daemon run`, headless `auth connect`/`pairings`/`approve` + drafts smoke, scoped `aquarium-status` upgrade, zero-drift restoration), `scenarios/haeryong-adoption.md`, `TESTING.md` (`SUITE=all` exclusions), `docs/architecture/verification.md`, `Makefile` `PYTHON_FILES`, and VM unit tests (`test_vm_host_bundle_unit.py:768-803,:1471`, `test_vm_squad_unit.py:23-24`, `test_vm_recipes_unit.py`, `test_vm_host_wrapper_unit.py`); pass `make test`. | Completed | TASK-261 |
| TASK-263 | Execute installed Haeryong + `stack-diagram` UTM VM qualification and record observations | Seal official `v0.1.0` headless archive and `stack-diagram` `v0.8.0` on host via `AQUARIUM_VM_HAERYONG_ADOPTION_INPUT` without mutating host state; execute separately authorized AGY-primary `make test-vm-host SUITE=haeryong-adoption MODE=manual` in the dedicated UTM macOS VM; record exact observations and explicit limits (LaunchAgent graphical-session boundary, `v0.1.1+` `unverified`, Companion UI excluded) in `tests/vm/README.md`. | Completed | TASK-262 |
| TASK-264 | Record `CHANGELOG.md` Unreleased entry, obtain Master acceptance, and close `EPIC-054` | Add `EPIC-054` entries under `## v0.1.24 - Unreleased` in `CHANGELOG.md` (leaving full reconciliation to `EPIC-053` `TASK-255`), reconcile `TODO-RELEASE-V0.1.24.md` and `TODO-RELEASE-PROCEDURES.md` (including line `77`'s suite count if `EPIC-045` is still `Planned`), hand off Master's separate manual skill verification, obtain overall `EPIC-054` acceptance, promote `Canonical Outcomes`, and delete `TODO-HAERYONG-ADOPTION.md` cleanly. | Completed | TASK-263 |

## EPIC-055: Adopt Gaori v0.2.x I4 observation dual-read across four hosts

**Status:** `Completed`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-052; External Gaori `OBSRV-001` (`ADR-0025`) locked schema contract (`gaori` `ded736c` / `bc7370b`)

Prepare the unified single-repository four-host Aquarium plugin (**AGY, Claude Code, Codex, and ZCode**) to consume Gaori read-only `--json` outputs across both currently released flat shapes (`v0.1.20` and planned Stage 1 `v0.1.21`) and the planned Stage 2 `v0.2.0` (`v0.2.x`) I4 observation envelope cutover (`OBSRV-006`) under Aquarium Interface Set v1 Rev 1.5.0 (D2, D3, D8, D51, R1-07) and Gaori `ADR-0025`. Widens `supported_gaori_version` across all four `--host` modes to accept stable `v0.1.20+` (`v0.1.x`) and `v0.2.x`, upgrades Gaori compatibility verification and repository-wide references/skills/canonical docs to exact-schema-value dual-read decoding across all nine locked `gaori.<document>/v1` schemas plus `gaori.error/v1` fail-closed handling, preserves non-I4 surfaces (`run`, `summarize`, `rules`, `clean`, `mcp`) and `.v13`/`.v29` inspector schemas without breaking changes, and satisfies Gaori's D3 consumer-first gate ahead of `v0.1.24` (`EPIC-053`, superseding deprecated `aquarium-for-claude`).

**Canonical Outcomes:** [tool-catalog.md](../../plugins/aquarium/references/tool-catalog.md), [gaori-integration.md](../../plugins/aquarium/references/gaori-integration.md), [test-setup SKILL.md](../../plugins/aquarium/skills/test-setup/SKILL.md), [test-setup profiles](../../plugins/aquarium/skills/test-setup/references/profiles.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [safety and evidence](../specs/safety-and-evidence.md), [TESTING.md](../../TESTING.md), and [CHANGELOG](../../CHANGELOG.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-265 | Widen Gaori version admission (`v0.1.20+` through `v0.2.x`) and implement R1-07 dual-read in inspectors and compatibility harness | Widen `supported_gaori_version` in `inspect_tools.py` (shared with `inspect_global_tools.py`) across all four `--host` modes (`agy`, `claude`, `codex`, `zcode`) while keeping `.v13`/`.v29` schemas non-breaking; audit `inspect_tools.py`, `inspect_global_tools.py`, `inspect_versions.py`, and `inspect_testing.py` for additive `version --json` `read_schemas`/`errors` and dual-read JSON decoding; upgrade `tests/verify_gaori_compatibility.py` and unit/integration tests across all nine locked `gaori.<document>/v1` schemas, released flat shapes (`gaori-command-stats.v1`, `gaori-command-estimate.v1`), `gaori.error/v1`, and unknown-major fail-closed rejection; verify against isolated `gaori-v0.1.20` and `gaori-obsrv005` (`v0.1.21`) plus synthetic `v0.2.0` fixtures and pass `make test`. | Completed | EPIC-052; External Gaori `ADR-0025` |
| TASK-266 | Synchronize four-host Gaori references, skills, and canonical documentation for I4 dual-read | Complete the repository-wide Gaori reference audit across `tool-catalog.md`, `gaori-integration.md`, `test-setup` (`SKILL.md`, `references/profiles.md`), `hosts/claude/adapter.md`, `host-companions.md`, `agents-guidance.md`, `component-configuration.md`, and affected canonical specs/architecture docs; document exact-schema-value dual-read decoding, `gaori.error/v1`, `v0.2.0` `runs list` bounds/`--limit 0`, unchanged non-I4 surfaces, and four-host coverage superseding `aquarium-for-claude`; keep every skill body `< 24,000` decimal bytes; pass `make test`, `inspect_docs.py`, `ruby tests/validate.rb`, and `git --no-pager diff --check`. | Completed | TASK-265 |
| TASK-267 | Record `CHANGELOG.md` Unreleased entry, qualify end-to-end, complete Handoff, and close `EPIC-055` | Record concise additive `EPIC-055` entry under `## v0.1.24 - Unreleased` in `CHANGELOG.md` (preserving released sections byte-for-byte; leaving full reconciliation to `EPIC-053` `TASK-255`), verify final `make test` plus isolated `gaori-v0.1.20` and `gaori-obsrv005` `make test-gaori-compat`, mark Sorage Handoff `5d1ada31-f051-4cf7-b7af-2f9daaf6a99f` `processing complete`, promote `Canonical Outcomes`, and delete `TODO-GAORI-DUAL-READ.md` cleanly at closeout. | Completed | TASK-266 |

## EPIC-056: Add `$aquarium:tool-adoption` skill for Aquarium ecosystem tool releases

**Status:** `Completed`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-052; EPIC-054

Add a dedicated Class 1 four-host public Aquarium plugin skill, `$aquarium:tool-adoption` (`plugins/aquarium/skills/tool-adoption/`, `disable-model-invocation: true`, `description <= 250` chars, expanding bundled skills from `32` to `33`, Class 1 from `13` to `14`, and Class 1/2 from `26` to `27`), paired with a bundled stdlib-only read-only AST/consistency/budget/diff audit helper (`audit_tool_adoption.py`, `aquarium-tool-adoption-audit/v1`) for adopting newly released versions of the closed 9 `irootkernel/*` Aquarium ecosystem tools (`podway`, `mulgae`, `gaori`, `sorage`, `sanho`, `dolgorae`, `haepari`, `haeryong`, `herdr-zcode`) into `irootkernel/aquarium`.

Adopt Option 2 non-breaking Podway `v3` composition and `CO/EE/TE/TO/SO` role-based delivery without duplicating Procedure families or modifying `adaptive_*.py` runtime ownership checks: Stage 0 enforces a fail-closed Aquarium-source-repository admission guard (compensating for ZCode `0.18.0`'s unenforced `disable-model-invocation: true`) and selects among `execute` (default), `plan-only` (strictly zero-write), `register-only`, `audit-only`, and `resume`; Stage 1 performs read-only upstream release-delta intake plus `audit_tool_adoption.py --mode baseline` and runs existing `aquarium-design-v3` (via a narrow `tool-adoption` contract exception in `ouroboros-integration.md`, `new-feature/SKILL.md`, and `epic-execution-sot.md`, omitting `target.design.caller`, with opt-out parity) to register one Roadmap Epic (or single `EPIC-000` Task), always create its Work Dossier (`docs/todo/TODO-<SLUG>.md` + `docs/todo/README.md` entry) with pinned tool-adoption acceptance criteria, commit that registration via `$aquarium:task-commit` (`Aquarium-Workflow: aquarium:new-feature`), and finalize the Design session (`completed`); Stage 2 then immediately starts in the same conversation after obtaining separate Delivery plan/envelope approval (including prior-session auto-archive disclosure), defaulting to role-aware `$aquarium:epic-handler` (`epic-handler-goal-v3` + `epic-handler-validation-v3` with `CO`, continuous `EE`, independent `TE`, single-Writer `TO`, and factual `SO`; `$aquarium:epic-squad` on explicit opt-in; `$aquarium:task-handler` for single `EPIC-000` Tasks), preserving each executing handler's native `Aquarium-Workflow:` attribution (recording `$aquarium:tool-adoption` as invocation context), running checkout-local `audit_tool_adoption.py --mode post-change` plus profile-declared compat/VM/doc gates, and deleting the temporary Dossier after promoting `Canonical Outcomes` (at Epic closeout for `EPIC-NNN`, or inside the pre-review Task documentation candidate per `epic-execution-sot.md` for `EPIC-000`).

This change is **non-breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md): it leaves all 21 shipped Podway `v3` YAML files, 8 JSON files, `known-sources-v3.json`, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS` (`19`), and `aquarium-status` untouched. `EPIC-056` is a prerequisite for `EPIC-053` (`v0.1.24`). Keep host state untouched during development and preserve Master's separate manual four-host skill verification boundary.

**Canonical Outcomes:** [tool-adoption SKILL.md](../../plugins/aquarium/skills/tool-adoption/SKILL.md), [tool-profiles.md](../../plugins/aquarium/skills/tool-adoption/references/tool-profiles.md), [adoption-lifecycle.md](../../plugins/aquarium/skills/tool-adoption/references/adoption-lifecycle.md), [skill-invocation-gating.md](../../plugins/aquarium/references/skill-invocation-gating.md), [ouroboros-integration.md](../../plugins/aquarium/references/ouroboros-integration.md), [epic-execution-sot.md](../../plugins/aquarium/references/epic-execution-sot.md), [capabilities](../specs/capabilities.md), [workflow contracts](../specs/workflow-contracts.md), [local interfaces](../specs/local-interfaces.md), [workflow runtime](../architecture/workflow-runtime.md), [VM guide](../../tests/vm/README.md#tool-adoption-four-host-qualification-epic-056), [PRIVACY](../../PRIVACY.md), and [TERMS](../../TERMS.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-268 | Scaffold `$aquarium:tool-adoption` (`32` -> `33`), implement stdlib-only `audit_tool_adoption.py`, and add unit suite | Scaffold valid `plugins/aquarium/skills/tool-adoption/{SKILL.md,agents/openai.yaml}` (`disable-model-invocation: true`, `description <= 250` chars) and update `skill-invocation-gating.md` + `tests/e2e/test_agy_plugin_package_cli.py` (`32` -> `33`) so every Task commits green; implement read-only zero-write stdlib Python auditor `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` (`aquarium-tool-adoption-audit/v1`) with AST extraction (literals, `frozenset(...)`, `REPOSITORIES` dict unpacking, `unknown` fallback), fail-closed Aquarium-source-repo and 9-tool admission, monotonic Roadmap ID scan, partial ZCode budget reporting, `git ls-files -ci --exclude-standard` ignored-runtime check, non-prose-pinning schema-ID/set-membership checks, advisory skill-count locations, and `post-change` touchpoint/stale-token checks; add `tests/unit/test_tool_adoption_audit_unit.py` (structure-only on live repo, drift on fixtures); register both in `Makefile` `PYTHON_FILES`; pass focused pytest, `make test-prepare`, `ruby tests/validate.rb`, and `make test-e2e`. | Completed | EPIC-052; EPIC-054 |
| TASK-269 | Author complete `$aquarium:tool-adoption` skill, references, and narrow Stage 1/2 contract exceptions | Finalize `plugins/aquarium/skills/tool-adoption/SKILL.md` (`< 12,000` B target, strictly `< 24,000` B, `description <= 250` chars, plugin-contained links only), `references/tool-profiles.md` (9 tools with exact VM suite names and breaking-adoption VM planning for `—` tools), and `references/adoption-lifecycle.md` (5 modes: `execute`/`plan-only`/`register-only`/`audit-only`/`resume`, Stage 1 `completed` finalization + separate Stage 2 envelope approval, handler-native `Aquarium-Workflow:` attribution, checkout-local `post-change` auditor preference, `EPIC-NNN` vs `EPIC-000` dossier closeout order); add narrow `tool-adoption` Stage 1/single-Task/mandatory-dossier exceptions to `ouroboros-integration.md`, `new-feature/SKILL.md`, and `epic-execution-sot.md`; update `rules/aquarium-agy-runtime.md` and `plugins/aquarium/README.md`; pass `ruby tests/validate.rb` (+ `AQUARIUM_VALIDATE_NATIVE_CLIS=1`) and `make test-e2e`. | Completed | TASK-268 |
| TASK-270 | Synchronize canonical, maintainer, privacy, and public documentation and update `CHANGELOG.md` Unreleased | Update `docs/specs/{capabilities,workflow-contracts,local-interfaces}.md` (`aquarium-tool-adoption-audit/v1`, `32` -> `33`, `13` -> `14`, `26` -> `27`, narrow `tool-adoption` Stage 1/2 exception), `docs/architecture/workflow-runtime.md`, `docs/implementation-tips/changing-skills.md`, `PRIVACY.md` (read-only upstream release/tag/skill-tree lookup disclosure), `TERMS.md` and `TESTING.md` (if affected), root `AGENTS.md` (strictly `<= 12,288` bytes), `README.md`, `README.ko.md` (with `$humanizer` / `$humanize-korean` prose passes), and `CHANGELOG.md` under `## v0.1.24 - Unreleased` (add `EPIC-056` entry and update line 35 `"32 Aquarium skill bodies"` -> `"33"`, preserving all released sections byte-for-byte); pass `inspect_docs.py`, `ruby tests/validate.rb`, and `git --no-pager diff --check`. | Completed | TASK-269 |
| TASK-271 | Verify end-to-end local gates, promote `Canonical Outcomes`, and close `EPIC-056` | Run full local `make test`, `AQUARIUM_VALIDATE_NATIVE_CLIS=1 ruby tests/validate.rb`, `inspect_docs.py`, `audit_tool_adoption.py --mode baseline` across all 9 ecosystem tools, `wc -c` byte-budget checks, and `git --no-pager diff --check`; record Master's separate manual four-host verification boundaries without overclaiming; obtain Master's overall acceptance, replace `Detailed SOT` with `Canonical Outcomes`, remove `docs/todo/README.md` entry, delete `docs/todo/TODO-TOOL-ADOPTION.md`, and close `EPIC-056`. | Completed | TASK-270 |

## EPIC-057: Establish Unified Four-Host Runtime Adapter and Align epic-handler and epic-squad

**Status:** `Completed`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-052; EPIC-054; EPIC-056

Author `ADR-0015` (explicitly amending [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md) Decision 3 before runtime changes so single-host AGY-native `$aquarium:epic-handler` may use Master-authorized selective `swarm` role pinning while keeping Invoke-First as default), then extract host-specific native agent delegation rules into one canonical host-neutral runtime adapter (`plugins/aquarium/references/host-runtime-adapter.md`, covering Delivery `CO`/`EE`/`TE`/`TO`/`SO` and Release `EX`/`EV` role slots) backed by four explicit host variation references (`plugins/aquarium/references/hosts/{agy,claude,codex,zcode}.md`), grounded in `ADR-0015`, amended `ADR-0014`, [ordinary-agent-orchestration.md](../../plugins/aquarium/references/ordinary-agent-orchestration.md), [hosts/claude/adapter.md](../../plugins/aquarium/hosts/claude/adapter.md), [native-agent-mappings.md](../../plugins/aquarium/references/native-agent-mappings.md) (formal v1 scope), and [ADR-0012](../architecture-decision-records/0012-herdr-tui-and-core-runtime-selection.md) / [ADR-0013](../architecture-decision-records/0013-single-repo-four-host-plugin-unification.md). Align `$aquarium:epic-handler` and `$aquarium:epic-squad` to consume this adapter (preserving Herdr routing for all explicit `CLI + model` profiles per `epic-squad-collaboration.md`, supporting optional non-authoritative `supervision_hints`, enforcing strict `CO` -> `TO`/`EX` diagnosis/repair vs. `SO` factual vs. report-only `TE`/`EE`/`EV` boundaries, and requiring dependency-aware exact-SHA check reuse, with zero speculative Commander hooks ahead of `EPIC-060`).

This change is **non-breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md) and targets **`v0.1.24`** (coordinated into [EPIC-053](#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) `TASK-255`–`TASK-256`, including required UTM VM `four-host-qualification` per `release-policy.md`): it leaves all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, `.v13`/`.v29` inspector schemas, `CANONICAL_TRUSTED_SKILLS` (`19`), `aquarium-status`, and the `33`-skill count unchanged, and does not depend on Podway `v0.2.20` (`EPIC-058`). If `EPIC-057` completes ahead of [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad), `EPIC-045` (`TASK-198` and `TASK-212`) consumes `references/host-runtime-adapter.md` directly.

**Canonical Outcomes:** [ADR-0015](../architecture-decision-records/0015-unified-four-host-runtime-adapter.md), [ADR-0014](../architecture-decision-records/0014-agy-two-track-native-delegation.md), [host-runtime-adapter.md](../../plugins/aquarium/references/host-runtime-adapter.md), [AGY adapter](../../plugins/aquarium/references/hosts/agy.md), [Claude adapter](../../plugins/aquarium/references/hosts/claude.md), [Codex adapter](../../plugins/aquarium/references/hosts/codex.md), [ZCode adapter](../../plugins/aquarium/references/hosts/zcode.md), [ordinary-agent-orchestration.md](../../plugins/aquarium/references/ordinary-agent-orchestration.md), [aquarium-agy-runtime.md](../../plugins/aquarium/rules/aquarium-agy-runtime.md), [epic-handler SKILL.md](../../plugins/aquarium/skills/epic-handler/SKILL.md), [packaged-handler-execution.md](../../plugins/aquarium/skills/epic-handler/references/packaged-handler-execution.md), [epic-squad SKILL.md](../../plugins/aquarium/skills/epic-squad/SKILL.md), [epic-squad-collaboration.md](../../plugins/aquarium/references/epic-squad-collaboration.md), [capabilities](../specs/capabilities.md), [workflow contracts](../specs/workflow-contracts.md), [agent orchestration](../specs/agent-orchestration.md), [components](../architecture/components.md), [workflow runtime](../architecture/workflow-runtime.md), [changing-skills](../implementation-tips/changing-skills.md), [AGENTS.md](../../AGENTS.md), [VM guide](../../tests/vm/README.md#four-host-runtime-adapter-qualification-epic-057), [README](../../README.md), [README.ko](../../README.ko.md), [PRIVACY](../../PRIVACY.md), and [TERMS](../../TERMS.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-272 | Author `ADR-0015` amending `ADR-0014` Decision 3 and update ADR index | Author `docs/architecture-decision-records/0015-unified-four-host-runtime-adapter.md` explicitly amending `ADR-0014` Decision 3 to permit Master-authorized AGY selective `swarm` role pinning in single-host `$aquarium:epic-handler` (Invoke-First default, `plugins/aquarium/agents/` and `/teamwork` forbidden), add amendment note in `0014-agy-two-track-native-delegation.md`, and register in `docs/architecture-decision-records/README.md`. | Completed | EPIC-052; EPIC-054; EPIC-056 |
| TASK-273 | Author host-neutral runtime adapter, four host variation references, and structural validation checks | Create `plugins/aquarium/references/host-runtime-adapter.md` (Delivery + Release `EX`/`EV` role slots, accurate four-host matrix, explicit `CLI + model` -> Herdr routing) and `plugins/aquarium/references/hosts/{agy,claude,codex,zcode}.md` grounded in `ADR-0015`, amended `ADR-0014`, `ordinary-agent-orchestration.md`, `hosts/claude/adapter.md`, `native-agent-mappings.md` (formal v1), and `ADR-0012`/`ADR-0013`; reconcile `ordinary-agent-orchestration.md`, `rules/aquarium-agy-runtime.md`, and `hosts/claude/adapter.md`; in the same commit add structural non-prose-pinning checks in `tests/validate.rb` and `test_setup_package_contracts.py` and pass `make test`. | Completed | TASK-272 |
| TASK-274 | Align `epic-handler` and `epic-squad` with four-host adapter, `supervision_hints`, and operational guardrails | Route `epic-handler` (Invoke-First default + Master-authorized AGY selective `swarm` role pinning per `ADR-0015` & explicit completion review route) and `epic-squad` through `host-runtime-adapter.md`; add optional non-authoritative `supervision_hints` and guardrails (`CO` -> `TO` diagnosis/repair, `SO` factual, `TE`/`EE` strictly report-only, dependency-aware exact-SHA reuse, zero speculative Commander hooks); keep `SKILL.md` `< 24,000` B and Podway `v3` assets untouched; pass `make test`. | Completed | TASK-273 |
| TASK-275 | Synchronize canonical docs, compact root `AGENTS.md`, and update public disclosures | Update `docs/specs/{capabilities,workflow-contracts,agent-orchestration}.md`, `docs/architecture/{components,workflow-runtime}.md`, `changing-skills.md`, `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md`; update and compact root `AGENTS.md` (currently `12,259` B) strictly `<= 12,288` B with headroom; pass `inspect_docs.py`, `ruby tests/validate.rb`, and focused checks (full `make test` deferred per approved execution plan to `TASK-276`). | Completed | TASK-274 |
| TASK-276 | Verify local gates, run or coordinate UTM VM `four-host-qualification`, record CHANGELOG entry, and close `EPIC-057` | Pass `make test`, `ruby tests/validate.rb` (+ `AQUARIUM_VALIDATE_NATIVE_CLIS=1`), `inspect_docs.py`, and `git --no-pager diff --check`; execute or explicitly coordinate required UTM VM `SUITE=four-host-qualification` (`release-policy.md`) under separate Haepari authority; record `CHANGELOG.md` `v0.1.24 - Unreleased` entry; hand off Master's separate four-host manual verification; obtain Master acceptance, promote `Canonical Outcomes`, and delete `TODO-HOST-RUNTIME-ADAPTER.md`. | Completed | TASK-275 |

## EPIC-058: Adopt Podway v0.2.20 (Store 18, XREFS, and DIRWS Standalone Directory Workspaces)

**Status:** `Completed`

**Target Release:** `v0.1.24`

**Depends On:** EPIC-050; EPIC-052; EPIC-056; External Podway `v0.2.20` release (`XREFS` Store 17 + `DIRWS` Store 18)

Raise Aquarium's supported Podway floor from `v0.2.19` (Store 16) to **`>= v0.2.20`** on native Apple Silicon macOS, adopting upstream **`XREFS`** (Podway `ADR-0046`, Store generation 17: `--context-ref`, ambient `AQUARIUM_CONTEXT`, write-free `context show`) and **`DIRWS`** (Podway `ADR-0047`, Store generation 18: opt-in standalone non-Git directory workspaces `workspace_kind: directory`, `podway.workspace/v4`, global `--workspace <PATH>`, `init --workspace-kind directory --workspace <PATH>` strictly outside `.git` trees, pre-canonicalization symlink-leaf refusal, and kind-tagged maintenance markers). Unlocks collision-free Initiative Podway directories for [EPIC-060](#epic-060-add-initiative-commander-skill-and-cross-project-initiative-governance) and cross-tool correlation for Gul `INIT-07`. Per Master's `2026-12-11` ordering (`EPIC-058` -> [EPIC-053](#epic-053-release-aquarium-v0124-and-retire-legacy-aquarium-for--repositories) -> [EPIC-045](#epic-045-adopt-common-release-procedures-and-release-squad)), `EPIC-058` lands ahead of `EPIC-053` and ships in `v0.1.24`. Aquarium develops `v0.1.24` on the released `v0.1.23` workflows installed in AGY and Codex, and [`$aquarium:tool-adoption`](../../plugins/aquarium/skills/tool-adoption/SKILL.md) (`EPIC-056`) first ships in `v0.1.24`, so `EPIC-058` runs on `v0.1.23` `$aquarium:epic-handler` (or `$aquarium:epic-squad`). Epic planning verifies the published `Podway v0.2.20` tag and commit (the external prerequisite) and records the pre-Epic base commit; `TASK-277` pins archive and skill-tree provenance and runs the checkout's read-only auditor baseline, and `TASK-281` runs its post-change mode against that base commit.

This change is **breaking (Tier 3)** under [`docs/ops/release-policy.md`](../ops/release-policy.md): Podway `v0.2.20` advances SQLite storage to Store generation 18 without automatic in-place migration from generation 17 or earlier (users must settle active sessions with their original writer before upgrading; released `v0.1.23` users run Podway `v0.2.17`) and pins both paired skill trees (`use-podway`, `create-podway-procedure`) to `v0.2.20`. Shipping it in `v0.1.24` leaves no Store-16 ceiling and gives released users a single Store settlement. It requires disposable `/tmp` official `v0.2.20` `make test-podway-compat` plus AGY-primary UTM macOS VM upgrade qualification from the released `v0.2.17` baseline to `v0.2.20` (Store 18) before release.

**Canonical Outcomes:** [tool-catalog.md](../../plugins/aquarium/references/tool-catalog.md), [podway-integration.md](../../plugins/aquarium/references/podway-integration.md), [adaptive-execution.md](../../plugins/aquarium/references/adaptive-execution.md), [haeryong-integration.md](../../plugins/aquarium/references/haeryong-integration.md), [dev-setup-global SKILL.md](../../plugins/aquarium/skills/dev-setup-global/SKILL.md), [dev-setup SKILL.md](../../plugins/aquarium/skills/dev-setup/SKILL.md), [tool integrations](../specs/tool-integrations.md), [local interfaces](../specs/local-interfaces.md), [workflow contracts](../specs/workflow-contracts.md), [safety and evidence](../specs/safety-and-evidence.md), [workflow runtime](../architecture/workflow-runtime.md), [state and evidence](../architecture/state-and-evidence.md), [verification](../architecture/verification.md), [release policy](../ops/release-policy.md), [AGENTS.md](../../AGENTS.md), [TESTING.md](../../TESTING.md), [VM verification guide](../../tests/vm/README.md#podway-v0220-store-18-xrefs-and-dirws-qualification-epic-058), [podway-upgrade scenario](../../tests/vm/recipes/scenarios/podway-upgrade.md), [Podway fixtures](../../tests/fixtures/podway/README.md), [README](../../README.md), [README.ko](../../README.ko.md), [PRIVACY](../../PRIVACY.md), [TERMS](../../TERMS.md), and [CHANGELOG](../../CHANGELOG.md).

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-277 | Update Podway `v0.2.20` floor, paired skill trees, and four-host inspectors (starting with official provenance and baseline audit) | Pin the Apple Silicon archive checksum and paired skill trees against the published tag and commit verified in Epic planning, and run the checkout's read-only `audit_tool_adoption.py --repository . --tool podway --mode baseline`, then update `tool-catalog.md`, `inspect_global_tools.py`, `inspect_tools.py`, `inspect_versions.py`, and `host-companions.md` across all four hosts; pass `make test`. | Completed | EPIC-050; EPIC-052; EPIC-056; External Podway `v0.2.20` release |
| TASK-278 | Adopt `DIRWS` (`--workspace`, `workspace_kind: directory`) and `XREFS` (`--context-ref`, `context show`) in runtime helpers and contracts | Update `podway-integration.md`, `adaptive-execution.md`, `adaptive_*.py`, `manage_adaptive_procedure.py`, `{prepare,qualify,promote}_adaptive_procedure.py`, and `fake_podway.py` for Store 18, `podway.workspace/v4`, `--workspace <PATH>`, `workspace_kind: directory` containment/symlink/`.git` guards, `--context-ref` / `context show`, and `$use-podway`-only ownership of `workspace remove` while preserving existing `git_worktree` behavior and shipped `v3` Procedure YAML/JSON assets; pass `make test`. | Completed | TASK-277 |
| TASK-279 | Synchronize workflow skills, `haeryong-integration.md` `AQUARIUM_CONTEXT` boundary, canonical specs, architecture, release policy, and public docs | Reconcile `haeryong-integration.md` (`Haeryong` never sets `AQUARIUM_CONTEXT`; Podway `XREFS`/Commander owns it) and update affected workflow references, `docs/specs/{tool-integrations,local-interfaces,workflow-contracts,safety-and-evidence}.md`, `docs/architecture/{workflow-runtime,state-and-evidence,verification}.md`, `docs/ops/release-policy.md`, `TESTING.md`, root `AGENTS.md` (`<= 12,288` B), `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md`; pass `inspect_docs.py`, `ruby tests/validate.rb`, and `git --no-pager diff --check`. | Completed | TASK-278 |
| TASK-280 | Upgrade Podway compatibility gate, runtime qualification, and VM harness for `v0.2.20` | Upgrade `verify_podway_compatibility.py`, `podway_runtime_qualification.py` (Store 18, Store 16/17 refusal, `XREFS`, `DIRWS` lifecycle), and `tests/vm/` Podway suites sealing `v0.2.20` + released `v0.2.17` previous baseline; pass `make test` and disposable `/tmp` official `v0.2.20` `make test-podway-compat`. | Completed | TASK-279 |
| TASK-281 | Execute UTM VM `v0.2.17`→`v0.2.20` (Store 18) upgrade qualification, post-change audit, and close `EPIC-058` | Run separately authorized AGY-primary UTM macOS VM Podway upgrade from the released `v0.2.17` baseline to `v0.2.20` (Store 18) and `DIRWS`/`XREFS` suites and record observations in `tests/vm/README.md`; run `audit_tool_adoption.py --repository . --tool podway --mode post-change --base-ref <pre-Epic base commit>`; add `CHANGELOG.md` entry under `## v0.1.24 - Unreleased`; hand off Master manual checks; obtain Master acceptance, promote `Canonical Outcomes`, and delete `TODO-PODWAY-V0.2.20.md`. | Completed | TASK-280 |

## EPIC-059: Implement Auto-Dossier Creation, Independent Review, and Commit Podway v3 Workflow

**Status:** `Planned`

**Target Release:** Unscheduled (post-`v0.1.24`)

**Depends On:** EPIC-053; EPIC-057; EPIC-058

Upgrade [`epic-execution-sot.md`](../../plugins/aquarium/references/epic-execution-sot.md) and `$aquarium:epic-handler` / `$aquarium:epic-squad` pre-planning (`P01 → DOSSIER_PREP → P01/P02 → P03`) so `execute`-mode missing dossiers meeting threshold execute an in-flow **subagent/Herdr synthesis → independent review → Master exact-diff approval & `$aquarium:task-commit` → caller-owned post-completion `archive` → seamless same-session `P01`/`P02`/`P03` continuation** by **generalizing `EPIC-056`'s proven `aquarium-design-v3` same-conversation continuation pattern** (with optional `XREFS` `--context-ref` on `Podway v0.2.20` Store 18), without adding a new Podway Procedure family or altering `procedure-binding-v3.schema.json`. Strictly `execute`-only outside Plan Mode (`plan-only` reports missing dossier gaps with zero mutations), preserves composite-SOT waiver fallback on decline, enforces fail-closed semantic-gap stop with `.podway/` slot release before routing to full Design/Master, keeps below-threshold small Epics lightweight, and provides identical native `P01.5` parity on Podway opt-out.

This change is **non-breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md): all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, and `procedure-binding-v3.schema.json` remain **100% byte-identical**. Later [EPIC-046](#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows) planning will align `epic-validator` and remaining workflows with this revised Auto-Dossier contract.

**Detailed SOT:** [Auto-Dossier creation, independent review, and commit Podway v3 workflow dossier](../todo/TODO-AUTO-DOSSIER.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-282 | Revise `epic-execution-sot.md` and pre-planning/design/commit contracts for `execute`-only in-flow Auto-Dossier via `aquarium-design-v3` | Update `epic-execution-sot.md`, `podway-integration.md`, `ouroboros-integration.md`, `new-feature/SKILL.md`, `task-commit/references/roadmap-reconciliation.md`, `epic-handler/references/planning-and-approval.md`, `epic-squad-collaboration.md`, `epic-squad-execution.md`, and `plan-handoff.md` for `execute`-only `aquarium-design-v3` same-conversation continuation (omitting `target.design.caller` so `design_return` continues cleanly; `P01` confirmation -> `DOSSIER_PREP` -> Master exact-diff commit -> caller-owned `archive` -> `P01`/`P02`/`P03` re-entry, waiver fallback, semantic-gap abort disposition rationale & slot release, `plan-only` zero mutation, Podway opt-out `P01.5` parity) while keeping `SKILL.md < 24,000` B and all shipped `v3` assets byte-identical; pass `make test`. | Planned | EPIC-053; EPIC-057; EPIC-058 |
| TASK-283 | Add unit and Podway `v0.2.20` compat/qualification coverage and synchronize canonical documentation | Verify all `21` shipped Podway `v3` YAML files, `8` JSON files, `known-sources-v3.json`, and `procedure-binding-v3.schema.json` remain byte-identical; extend `test_adaptive_*_v3_unit.py`, `verify_podway_compatibility.py`, and `podway_runtime_qualification.py` for `aquarium-design-v3` (`+ XREFS --context-ref`) → caller-owned `archive` → `T01` zero-collision transition and semantic-gap slot release; update `docs/specs/{workflow-contracts,agent-orchestration}.md`, `docs/architecture/workflow-runtime.md`, and `changing-procedures.md`; pass `make test`, `ruby tests/validate.rb`, `inspect_docs.py`, and disposable `/tmp` official `v0.2.20` `make test-podway-compat`. | Planned | TASK-282 |
| TASK-284 | Complete qualification handoff, CHANGELOG entry, and close `EPIC-059` | Execute any separately authorized VM verification and hand off Master's manual functional checks (`execute`-only Auto-Dossier synthesis/review/exact-diff commit, `P01`/`P02`/`P03` re-entry, waiver fallback, semantic-gap slot release, `plan-only` zero mutation, Podway opt-out parity); add post-`v0.1.24` `CHANGELOG.md` Unreleased entry; obtain Master acceptance, promote `Canonical Outcomes`, and delete `TODO-AUTO-DOSSIER.md`. | Planned | TASK-283 |

## EPIC-060: Add initiative-commander Skill and Cross-Project Initiative Governance

**Status:** `Planned`

**Target Release:** Unscheduled (post-`v0.1.24`)

**Depends On:** EPIC-057; EPIC-058; EPIC-059

Add a new Class 1 User-Only Entrypoint skill, **`$aquarium:initiative-commander`** (`plugins/aquarium/skills/initiative-commander/`, `disable-model-invocation: true`, expanding bundled skills by `baseline + 1`: `33 -> 34`, Class 1 `14 -> 15`, Class 1/2 `27 -> 28`, or `34 -> 35` if `EPIC-045` lands earlier), enabling a top-level **Commander** to orchestrate multi-project, multi-epic **Initiatives** (`INIT-*`) across participating Git repositories. Synthesizes the proven Initiative models from `sudal-server` (`docs/project/initiatives/`, index-only Single Status SOT, whole-Task Stage Pause/Resume checkpoints, pre-start Design Verification table, `Demo`/`Demo-E2E` separation, `live-unverified` carryover) and `gul` (`docs/initiatives/` hub-owned home, `;` cross-repo parallel waves, `[non-member predecessor]`, structured Acceptance scenarios and negative/security checks, pinned commit/binary digests, Sorage Handoff coordination).

Performs read-only cross-repo discovery and upfront Master approval before any Podway session or commit (`plan-only` reports missing SOT gaps with zero mutation), then runs a dedicated reusable Podway `v3` package (`initiative-v3.yaml`, ID `aquarium-initiative-v3`) natively inside a caller-owned `Podway v0.2.20` `DIRWS` standalone non-Git directory workspace (`~/.aquarium/initiative_podways/<INITIATIVE_ID>/`, `0700`, zero `.git`, backed by non-Git `adaptive_bundles.py` lock/retention and per-repo evidence provenance separation, with live Git/roadmap re-read on `resume` per `ADR-0003`) linked to child Epic Podway sessions via `XREFS` `--context-ref`, with full Podway opt-out parity. Preserves non-breaking v1 `source == "user"` contracts by escalating child Epic `P06` plan approvals (with exact plan path + `plan_sha256`, delivered via direct Master reply in the child session or verbatim Master-response relay with explicit provenance), child Epic final acceptance/closeout, child CLI interactive permission prompts (`herdr-supervision.md`), missing-SOT commits, scope drift, remote pushes, destructive Git, and final Initiative acceptance to Master; enforces `ADR-0012` (`herdr-zcode` excluded from `commander_launch`), persist-before-dispatch nested Herdr TUI/Core supervision, parallel-wave partial-failure & shared-resource serialization, layered Sorage Exchange participation (Commander initiates; envelope-named child Coordinators/owners join as their Project's participant with unanimous voting), dependency-aware exact-SHA Tier-1 reuse, and pre-Validation `In Review` child holds (terminating the final member-Task Goal session with `completed` + `handed_off` disposition and leaving it unarchived for the next approved eligible `start` to archive per `adaptive-execution.md`, remediating Tier-2 defects via `pre-validation-remediation` Goal + correction grant, then running Validation — including archived-predecessor proof when multiple Epics share a repo — and Master closeout after Tier-2 passes).

This change is **non-breaking** under [`docs/ops/release-policy.md`](../ops/release-policy.md): it adds one Class 1 skill, additively extends `procedure-binding-v3.schema.json` (`initiative` family / `initiative-commander` entrypoint) and `adaptive_bundles.py` (`DIRWS`), and adds one additive reusable Podway `v3` package while keeping existing single-repo `source == "user"` runtime contracts and managed `.podway/procedures/` byte-identical, remaining independent of [EPIC-046](#epic-046-improve-podway-orchestration-across-task-validation-design-and-diagnosis-workflows).

**Detailed SOT:** [`$aquarium:initiative-commander` skill and cross-project Initiative governance dossier](../todo/TODO-INITIATIVE-COMMANDER.md)

| Task | Title | Summary | Status | Depends On |
| --- | --- | --- | --- | --- |
| TASK-285 | Author `ADR-0016` defining cross-project Initiative orchestration, `DIRWS` runtime, `XREFS`, and v1 Master escalation boundary | Author `docs/architecture-decision-records/0016-cross-project-initiative-commander-and-dirws-runtime.md` (`~/.aquarium/initiative_podways/` non-central-state `ADR-0003` reconciliation + live Git/roadmap `resume` re-read, `XREFS`, v1 non-breaking Master escalation with exact plan path + `plan_sha256` and direct-answer or verbatim-provenance relay for child `P06`/closeout, envelope-authorized child Class 1 skill launch under `skill-invocation-gating.md`, `ADR-0012` `herdr-zcode` exclusion, whole-Task-only Stage Pause/Resume, and pre-Validation `In Review` hold -> `pre-validation-remediation` Goal -> post-Tier-2 Validation & acceptance) and register in `docs/architecture-decision-records/README.md`. | Planned | EPIC-057; EPIC-058; EPIC-059 |
| TASK-286 | Author `$aquarium:initiative-commander` skill entrypoint, domain references, gating updates, and same-commit package tests | Create Class 1 `plugins/aquarium/skills/initiative-commander/{SKILL.md,agents/openai.yaml}` (`<= 12,000` B target / `< 24,000` B, `description <= 250` chars, `disable-model-invocation: true`, `allow_implicit_invocation: false`) and `references/{initiative-sot.md,commander-orchestration.md,provisioning-profiles.md,cross-project-e2e.md}` (pre-session discovery + zero-mutation `plan-only`, v1 Master escalation with exact plan path/`plan_sha256` & direct/verbatim relay, persist-before-dispatch Herdr + parallel-wave partial-failure/shared-resource rules, layered Sorage Exchange where Commander starts and envelope-named child Coordinators/owners join as their Project's participant, legacy status-write rule, `ADR-0012` `herdr-zcode` guard, `TO`-only repair / `TE`/`EE` report-only, whole-Task Stage Pause/Resume, dependency-aware Tier-1 reuse, pre-Validation `In Review` hold + `pre-validation-remediation` Goal for Tier-2 defects); in the same commit update `skill-invocation-gating.md` (`baseline + 1` + envelope-authorized child Class 1 launch path), `tests/validate.rb`, `test_agy_plugin_package_cli.py` (`baseline + 1`), and `test_setup_package_contracts.py` and pass `make test`. | Planned | TASK-285 |
| TASK-287 | Extend Podway v3 schema/admission, non-Git `DIRWS` `adaptive_bundles.py`, and reusable `initiative-v3` assets | Additively extend `procedure-binding-v3.schema.json` (`family: "initiative"`, `entrypoint: "initiative-commander"`), `shared/adaptive_definitions.py` (`FAMILY_ENTRYPOINTS`), `shared/adaptive_execution.py` (`ACTIVATED` + archived-predecessor Validation `start` verification for multi-Epic same-repo Initiatives), `adaptive_admission.py`, `qualify_adaptive_procedure.py`, `manage_adaptive_procedure.py`, and `shared/adaptive_bundles.py` (non-Git `DIRWS` lock/retention without `git rev-parse`/`ls-files`/`check-ignore` + per-repo evidence provenance separation); create `plugins/aquarium/assets/adaptive/reusable/{initiative-v3.yaml,initiative-default-v3.yaml,initiative-v3.binding.json}` (ID `aquarium-initiative-v3`, `known-sources-v3.json`, caller-owned post-closeout `archive`, `$use-podway`-delegated workspace removal) keeping existing single-repo `v3` assets byte-identical; in the same commit update `tests/validate.rb` (reusable-inventory assertions + `initiative` governance-suffix branch) + unit tests and pass `make test`. | Planned | TASK-286 |
| TASK-288 | Align cross-cutting governance and child-workflow contracts (`sorage-collaboration`, `herdr-supervision`, `aquarium-agy-runtime`, `documentation-governance`, `epic-handler`/`epic-squad`, `docs-setup`) | Update `sorage-collaboration.md` (Commander initiates Initiative-level Exchanges/Handoffs; envelope-named child `epic-squad` Coordinators/`epic-handler` owners join as their Project's participant with unanimous voting while unnamed children/delegated roles stay excluded), `herdr-supervision.md` (cross-repo launch `cwd`, persist-before-dispatch handles, Level-2-before-Level-1 cleanup, mandatory Master prompt escalation), `rules/aquarium-agy-runtime.md`, `documentation-governance.md` (optional hub-owned & multi-scope Initiative Homes preserving single-repo roadmap sole authority and `ADR-0003`), `epic-handler`/`epic-squad` references (`ADR-0016` `XREFS`, pre-Validation `In Review` hold -> `pre-validation-remediation` Goal -> post-Tier-2 Validation, and `source == "user"` verification requiring exact plan path/`plan_sha256` + direct Master reply or verbatim-provenance relay), and verify `inspect_docs.py` on both layouts; pass `make test`. | Planned | TASK-287 |
| TASK-289 | Synchronize specifications, architecture, root `AGENTS.md`, and public/legal documentation | Update `docs/specs/{capabilities,workflow-contracts,agent-orchestration,local-interfaces}.md`, `docs/architecture/{components,workflow-runtime,state-and-evidence}.md`, `plugins/aquarium/README.md`, root `AGENTS.md` (`<= 12,288` B), `README.md`, `README.ko.md`, `PRIVACY.md`, and `TERMS.md` with prose passes; pass `inspect_docs.py`, `ruby tests/validate.rb`, and `make test`. | Planned | TASK-288 |
| TASK-290 | Add Podway `v0.2.20` `DIRWS`+`XREFS` compat/qualification tests and VM scenario documentation | Extend `verify_podway_compatibility.py` and `podway_runtime_qualification.py` (verifying `aquarium-initiative-v3` in a `DIRWS` directory alongside a concurrent child Git worktree `.podway/` session linked via `XREFS`, non-Git retention/lock hygiene, and multi-Epic same-repo A-held-`handed_off` -> B-run -> A-Validation-`start` from archived proof); add `tests/vm/recipes/scenarios/initiative-commander.md` and update `TESTING.md`/`tests/vm/README.md`; pass `make test`, `ruby tests/validate.rb` (+ `AQUARIUM_VALIDATE_NATIVE_CLIS=1`), and disposable `/tmp` official `v0.2.20` `make test-podway-compat`. | Planned | TASK-289 |
| TASK-291 | Complete qualification handoff, CHANGELOG entry, and close `EPIC-060` | Run separately authorized UTM VM checks (`four-host-qualification` `baseline + 1` skills / `DIRWS`+`XREFS` coexistence) and record observations; hand off Master's manual functional verification across four hosts and real multi-repo Initiatives (`sudal-server` / `gul`); record post-`v0.1.24` `CHANGELOG.md` Unreleased entry; obtain Master acceptance, promote `Canonical Outcomes`, and delete `TODO-INITIATIVE-COMMANDER.md`. | Planned | TASK-290 |
