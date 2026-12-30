# Local Interfaces

Aquarium ships declarative skill contracts, Podway Procedure definitions, local structural inspectors, one commit hook, and verification helpers. JSON schema identifiers are compatibility surfaces for their owning workflows.

## Production Status Interfaces

`TASK-048` froze and `TASK-049` shipped the original production setup-status interfaces.
The ledger now uses
`aquarium-production-status/v2`; the record input and receipt use
`aquarium-production-status-record/v1` and
`aquarium-production-status-record-receipt/v2`; JSON show output uses
`aquarium-production-status-report/v2`; language refresh uses
`aquarium-production-status-language-refresh-receipt/v1`; exact deletion uses
`aquarium-production-status-forget-receipt/v1`; and failures use
`aquarium-production-status-error/v1`. Setup handoff and recording results use
`aquarium-production-status-attempt/v1` and
`aquarium-production-status-recording-result/v1`. Installation and diagnosis use
`aquarium-status-runtime/v1`, `aquarium-status-runtime-inspection/v1`, and
`aquarium-status-runtime-error/v1`.

The CLI is `aquarium-status show --format text|json [--refresh]
[--source-root <absolute-path>]`, closed-JSON `record` on standard input,
`refresh-languages [--git-root <recorded-absolute-path>]`, and
`forget --git-root <absolute-path> [--if-file-revision <revision>
--if-row-revision <revision> --if-row-sha256 <digest>]`. Exit 0 is a
successful result, exit 1 is owned-state failure, exit 2 is invalid caller input,
and exit 3 is a revision or attempt conflict. The exact fields, write timing,
locking, runtime installation, and retention rules are owned by the
[production-status specification](production-status.md).

## Managed Podway Procedures

The managed Design and War Room Bases have native document version `"2"`.
The other managed Bases and all Default Groups have version `"1"`.
The member IDs are their filename stems. The v3 binding pins both native
tuples and both raw sources. Managed source updates apply only to successors.

| Base | Default Group | Default consumer |
| --- | --- | --- |
| `aquarium-task-v3.yaml` | `aquarium-task-default-v3.yaml` | `task-handler` |
| `aquarium-goal-v3.yaml` | `aquarium-goal-default-v3.yaml` | Managed Goal |
| `aquarium-validation-v3.yaml` | `aquarium-validation-default-v3.yaml` | `epic-validator` and managed Validation |
| `aquarium-design-v3.yaml` | `aquarium-design-default-v3.yaml` | `new-project`, `new-feature`, `refactor` |
| `aquarium-war-room-v3.yaml` | `aquarium-war-room-default-v3.yaml` | `war-room` |

See the [managed inventory](../../plugins/aquarium/assets/podway/procedures/)
and the [dedicated Handler and Squad packages](../../plugins/aquarium/references/adaptive-procedures.md#packaged-epic-handler-task-goal).
Alongside the five managed single-repo pairs (which stay byte-identical), Aquarium bundles the additive reusable `aquarium-initiative-v3` pair ([`initiative-v3.yaml`](../../plugins/aquarium/assets/adaptive/reusable/initiative-v3.yaml), [`initiative-default-v3.yaml`](../../plugins/aquarium/assets/adaptive/reusable/initiative-default-v3.yaml), and [`initiative-v3.binding.json`](../../plugins/aquarium/assets/adaptive/reusable/initiative-v3.binding.json), `family: "initiative"`, `entrypoint: "initiative-commander"`) exclusively for isolated non-Git `DIRWS` workspaces (`workspace_kind: directory`).
Active admission requires `podway.procedure/v3` plus
`podway.execution-group/v1` and refuses legacy bindings.

## Inspectors and Helpers

Repository inspection with `--include-project-toolchains` adds
`project_toolchains` to its `.v29` result (introduced in `.v27`). General setup and a scoped mise
request select it; unrelated component and bundle continuations omit it. It
contains configuration states, exact or unresolved declarations,
separate native minimum/support declarations, inherited-PATH observations, mise
availability and local/global continuation facts. `selection_verified` stays
false: diagnosis never evaluates project configuration. Existing fields retain
their meaning. Global `.v13` inspection (introduced in `.v11`) accepts the additional `mise` component and
returns only its CLI observation for that scoped request, with
`native_capabilities_verified: false`; native capability checks retain their
separate evidence. These
are additive optional members; existing required fields, meanings and schema
identities are preserved. No incompatible shape change is introduced. See
[project toolchains](../../plugins/aquarium/references/project-toolchains.md).

| Entrypoint | Input | Success schema | Behavior |
| --- | --- | --- | --- |
| `dev-setup-global/scripts/inspect_global_tools.py` | Optional existing working directory, `--host agy\|claude\|codex\|zcode`, repeatable component scope and Codex homes, command timeout, Ouroboros release verification, and Sorage initialization diagnosis | `aquarium-dev-setup-global-inspection.v13` | Selected user-global CLI, paired-skill, service, global MCP, writing-skill, Lore, Haeryong, `stack-diagram`, Ouroboros (including `$CLAUDE_CONFIG_DIR/.claude.json` and ZCode `cli/config.json`), `aquarium-status`, and `aquarium-python` inspection alongside top-level `host`, `host_companions`, `skill_shadowing`, `host_skill_links`, `host_hooks`, `host_legacy_plugins`, and `backup_roots` without requiring or reading repository configuration |
| `tools/aquarium-python/runtime.py` | `inspect`, approved `install --approve-install`, or `run <plugin-relative-script> [args]` | `aquarium-python-runtime/v1` | Shared user-global dependency environments keyed by lock digest; structured runtime results use stdout and failures exit 2. Only missing/broken environment status carries a global setup continuation. Helper process streams and status pass through after exec. See [runtime contract](../../plugins/aquarium/references/python-runtime.md). |
| `dev-setup-global/scripts/inspect_skill_inventory.py` | Official recursive tree JSON on stdin, resolved `--tree-sha`, `--skill-path`, optional `--kind skill\|plugin`, and repeatable `--exclude` | `aquarium-skill-inventory/v1` | Selects every regular file in the complete skill or companion plugin subtree (applying explicit path exclusions such as user-owned `rules/AGENTS.local.md`); rejects invalid metadata or selection with `error.code=invalid_inventory` and exit 2. Commit provenance, fetch and payload digest verification remain caller-owned. |
| `dev-setup/scripts/inspect_tools.py` | Repository, optional `--host agy\|claude\|codex\|zcode`, and component/MCP flags including Haepari readiness, optional `--include-haeryong` / `--haeryong-profile <name>`, optional `--include-codegraph`, and explicit `--include-project-toolchains`, or selected Podway source/resume flags described below | `aquarium-dev-setup-inspection.v29` | Default repository/tool inventory, selected project toolchain facts, optional bounded read-only Haeryong repository probes (`out_of_scope` when absent), optional read-only CodeGraph probe (`tools.codegraph`, omitted from `aquarium-status` and `normalize_manifest.py`), or selected-only Podway admission, with separate native runtime, managed-library, unified `~/.agents/skills/humanize-korean`, 21-entry `trusted_global_skills`, and selected-definition results. Gaori timeout readiness is structural: positive finite or absent values do not prove a command fits the host deadline. |
| `docs-setup/scripts/inspect_docs.py` | Exact absolute Git root | `aquarium-docs-inspection/v2` | Minimal read-only discovery of documentation roles, explicit roadmap units and lifecycle links, exclusions, and unambiguous structural conflicts |
| `test-setup/scripts/inspect_testing.py` | Exact absolute Git root | `aquarium-test-setup-inspection.v2` (`ERROR_SCHEMA_VERSION` `.v1`) | Single-file stdlib-only (`python3 -I`) static `aquarium-test-contract/v2` inspector (`2,596` lines, `<= 2,600`): 3 disjoint tiers, dieted `release`/`release-patch` (zero prereqs, `release-preflight`/`release-patch-preflight` first, zero `test`/`test-*` re-aggregation, `release_aggregate_invalid` on violation), `dist*`/`test-offline`/`typescript-bun` ban, `.NOTPARALLEL:`, read-only `test-prepare`, `go-test`/`playwright` + `$(RUN_STAGE)`/`$(RUN_PREPARED)`/`--substages`/`--no-mise` unwrapping and `make.stage_timing_enrolled`, `.gaori/tester.yaml` `version: 2` (7 required short IDs, multi-stage aggregate timeout hierarchy, and standalone positive `release.timeout_sec`), `.gitignore` rules, and non-blocking `pyramid_summary` |
| `test-setup/scripts/run_prepared.py` | Approved repository root, optional `--stage <target>`, `--substages <make-bin>`, `--no-mise`, and command/sub-stages after `--` | Native command streams and exit status (plus one post-order `[YYYY-MM-DD HH:MM:SS -> YYYY-MM-DD HH:MM:SS ±HH:MM \| %10s] exit: %3d, <stage>` line when `--stage` is set); preflight refusal exits 2 | Physical repository-membership refusal and explicit missing-runtime check before non-installing `mise` execution; stage-timed leaf/aggregate mode (`time.monotonic()` `0.0s`..`999h59m59s`, DST start offset only when changed, TTY-inherited / non-TTY column-0 newlines, `128 + signum` on signals, fail-fast `--substages`); flag-less legacy `os.execvpe` unchanged |
| `dev-setup-bundle/scripts/normalize_manifest.py` | External `aquarium.dev-setup-bundle/v2` YAML manifest | `aquarium-dev-setup-bundle-plan.v2` | Validates target MCP scopes, Sorage slug and Mulgae artist intent, then emits ordered targets and the needed global MCP union |
| `subagent-review/scripts/inspect_review_target.py` | Repository and one workspace, staged, dirty, HEAD, commit, or range selector | `aquarium-subagent-review-target/v1` | Read-only target identity and state inspector used before and after all expected host reviewer reports; its fingerprint is not an immutable capture |
| `release-handler/scripts/inspect_release_notes.py` | Repository, expected version, and release baseline | `aquarium-release-notes-inspection/v1` | Inventories cumulative release-note enrollment and candidate delta |
| `release-qa/scripts/manage_release_qa.py` | Versioned full-pass, preparation, admission, or finish JSON *(legacy `v1` only; retained for quarantine until Wave 4B/4C)* | `aquarium-release-qa-confirmation-record/v3`, `aquarium-release-qa-confirmation-manifest/v3`, `aquarium-release-qa-confirmation-claim/v2`, `aquarium-release-qa-confirmation-settlement-admission/v1`, or `aquarium-release-qa-confirmation-result/v2` | Creates immutable legacy `v1` QA matrices, binds exact remediation and finding-to-scenario coverage, admits one digest-bound settlement per claim, and persists one immutable terminal result; decoupled from `v2` `$aquarium:release-handler` execution paths |
| `release-handler/scripts/inspect_publication_state.py` | `aquarium-release-publication-observation/v5` JSON on standard input | `aquarium-release-publication-state/v5` | Checks the repository-resolved expected title, local main, both remote ancestry relations, tag, stable hosted Release, `gate_evidence_release_commit_sha == release_sha`, and `exact` (`equal`, `0`) or pure `tests/manual-e2e/**`-only `approved_qa_neutral_descendant` (`direct_parent`, `1`) binding; a proven remote descendant can finish publication at the original release SHA |
| `tests/verify_podway_compatibility.py` | Official Podway `PODWAY_BIN` (`v0.2.20`) selected by Make in a disposable physical Git checkout | `aquarium-podway-compatibility.v15` | Runs the single Direct CLI in at most four disposable fixtures, binds source/manifest/CLI and Aquarium identities, preserves the full five-Procedure correction and lifecycle scenario inventory, and qualifies generation-2 lifecycle templates, Store 18 (`XREFS` `--context-ref`/`context show`, `DIRWS` standalone directory workspace guards, `auto_dossier_transition`, and `initiative_dirws_coexistence` covering `aquarium-initiative-v3` in `0700` non-Git `DIRWS`, non-Git `adaptive_bundles.py` lock/retention/provenance, concurrent child Git worktree `XREFS`, and multi-Epic archived-predecessor Validation `start`), stale start fences and archival replay, citation diagnostics, declaration rejection, workspace/session outcome recovery, Store 1–17 refusal contract (generations `13`, `15`, `16`, and `17` plus `v0.2.19` Store 18 writer refusal and reset), and fenced workspace removal with already-absent readback |
| `tests/vm/profiles/validate_profiles.py` | Explicit profile or inventory JSON paths | `aquarium.vm-profile-validation/v1` | Validates `aquarium.vm-profile/v1` component, capability, provenance, starting-state and cleanup contracts, and `aquarium.vm-inventory/v1` inventories; profile filenames confer no acceptance |
| `tests/vm/host_wrapper.py` and `tests/vm/host_bundle.py` | Explicit host `make test-vm-host` parameters (`HAEPARI`, `RESOURCE`, `MODE`, `SUITE`, `RUN_DIR`, `GUEST_CONTEXT`, optional `SOURCE=committed\|worktree`) and environment (`AQUARIUM_VM_SOURCE`) | `aquarium.vm-host-run/v1` in `run.json`, `aquarium.vm-host-inputs/v1` in sealed `harness/inputs.json`, and frozen `haepari.job/v2` specs | Seals committed or (for development suites only) git-visible worktree plugin payloads alongside prior-release artifacts, Git history, recipes, profiles, stamp-free `payload_tree_sha256`, and locked requirements; refuses `worktree` on committed-only official release/tool-adoption gates; persists keys/specs before submission; reconnects to the same Job with matching `source_mode`; emits stdout observations and verifies exported native and consumer results |
| `tests/vm/candidate_artifact.py` | Host-only committed/worktree builders and read-only CLI `payload-digest --repository <root> [--source committed\|worktree] [--rev HEAD] [--host <host>] [--expect-payload-sha256 <hex>] [--expect-skill-sha256 <hex>]` | `aquarium-dev-artifact-manifest/v1` and `aquarium-payload-digest/v1` (`aquarium-payload-tree-sha256/v1` + `aquarium-skill-tree-sha256/v1`) | Builds deterministic `-dev.<sha12>` committed or `-dev.worktree.<payload_sha12>` pre-commit worktree per-host payloads and verifies stamp-free payload/skill-tree equality across pre-commit verification and `$aquarium:task-commit` (`0` match, `1` mismatch, `2` invalid input) |
| `tool-adoption/scripts/audit_tool_adoption.py` | `--repository <repo-root>`, `--tool <9-tools>`, optional `--mode baseline\|post-change`, `--base-ref <git-ref>`, `--previous-version <semver>`, `--previous-global-schema`, `--previous-local-schema` | `aquarium-tool-adoption-audit/v1` | Read-only, stdlib-only (`python3 -I -B`) fail-closed Aquarium ecosystem tool-adoption auditor with zero target imports, writes, bytecode, or network calls; reports `auditor_origin`, AST constants (`"unknown"` fallback), monotonic Roadmap IDs, and 8 objective consistency/budget/diff checks |

The compatibility gate checks 25 unique YAML documents and 13 joined pairs,
including six packaged bindings (adding reusable `initiative-v3.yaml` / `initiative-default-v3.yaml` / `initiative-v3.binding.json`). It qualifies the v0.2.20 scoped Store 18 runtime in
disposable fixtures (`aquarium-podway-compatibility.v15`, adding `store18_runtime`,
`xrefs`, `dirws`, `auto_dossier_transition`, and `initiative_dirws_coexistence`). Follow [TESTING](../../TESTING.md#podway-v0220-adoption)
for runtime coverage and separate installed verification.

The v11 compatibility result includes `agent_interaction`, `outcome_recovery` and `upgrade_scenarios` beside the retained lifecycle, correction-matrix and workspace-removal results. These are native disposable-fixture assertions, not installed skill acceptance.

Every inspector also has a versioned error schema where applicable. Consumers use normalized fields and reason codes rather than parsing human stderr or exposing raw configuration and credential material.

The v1 test inspector exposes `make.output_unverifiable` for output uncertainty when Make reads the file, and `make.targets.<target>.definitions[].execution_unverifiable` for target execution uncertainty. Parser recommendations are computed per stage; formatting and unrelated declarations do not invalidate a known command. Semantic correctness and waiver equivalence remain `not_evaluated`.

The global Gaori entry exposes `status_skill` for the optional `use-gaori-status` installation, using the same inspection shape as `paired_skill`. Its health does not change `cli`, `paired_skill`, or `global_mcp`. Repository inspection checks only its canonical path in `trusted_global_skills`. Both `.v13` global and `.v29` repository inspectors keep their schemas unchanged while enforcing `GAORI_MINIMUM_VERSION = (0, 2, 1)` (`v0.2.1` through `v0.2.x`, overflow-safe patch comparison rejecting `<= v0.1.x`, `v0.2.0`, `v0.3.0+`, `1.0.0+`, prereleases, `+build`, leading zeros, and malformed strings) and the 8-file `GAORI_SKILL_FILES` inventory (adding `references/read-json.md`) across all four `--host` modes (`agy`, `claude`, `codex`, `zcode`). Version probes accept additive `capabilities[]`, `read_schemas[]`, and `errors[]` fields on `gaori version --json`. Repository `gaori --json config check` probes apply R1-07 exact-schema-value dual-read decoding (`gaori.config-check/v1` envelope or flat payload, validating integer `data.schema_version`) and fail closed on unrecognized schemas or nonzero stdout `gaori.error/v1` envelopes.

The global `.v13` payload separates shared components from host-scoped integration (with `--host agy|claude|codex|zcode`, top-level `host_companions`, `skill_shadowing`, `host_skill_links`, `host_hooks`, `host_legacy_plugins`, and `backup_roots`). Sanho, Mulgae, Gaori, Sorage, Podway, Dolgorae, Haepari, and Haeryong are wrapped objects with a normalized `cli` member and any applicable `paired_skill`, `paired_skills` (on multi-skill tools Podway and Sorage, where `paired_skill` aliases the primary runtime skill), `skill_pairing` / `service` / `skill_size_diagnostics` (on Haeryong), `global_mcp`, `installation_prerequisites`, `identity`, `identity_probe`, `initialization_status`, or `initialization_probe` members. A paired skill is `configured` only when its single valid installation is the canonical `~/.agents/skills/<name>` target (and linked cleanly via absolute symlinks under `$CLAUDE_CONFIG_DIR/skills/<name>` for Claude Code whenever installed; optional canonical skills `use-dolgorae`, `use-haepari`, `use-herdr-zcode`, `use-haeryong`, and `stack-diagram` report `not_installed` without degrading `host_skill_links` only when absent from both roots, while any stray Claude-side copy or broken/relative/wrong symlink still degrades `host_skill_links`); an installation found only in another host skill root or duplicated across roots is `degraded` (with backups relocated under `~/.aquarium/backups/` and dot-dir shadowing surfaced via `skill_shadowing`). Lora, Deslop, Humanizer, im-not-ai, and `stack-diagram` remain flat component objects with a top-level `status` and component-specific `skills`, `agent_skill`, `runtime_prerequisites`, `skill_size_diagnostics`, `probes`, MCP, or runtime fields. Lora requires its single valid `lore-commits` and `lore-query` installations at `~/.agents/skills/lore-commits` and `~/.agents/skills/lore-query`, Deslop requires its single valid installation at `~/.agents/skills/deslop`, im-not-ai requires unified `~/.agents/skills/humanize-korean`, and `stack-diagram` requires its single valid 19-file installation at `~/.agents/skills/stack-diagram` across the 21 trusted canonical skills (`$CLAUDE_CONFIG_DIR/skills/<name>` absolute symlinks on Claude; legacy `$CODEX_HOME/skills/humanize-korean` backed up under `~/.aquarium/backups/`); alternate-root or duplicate copies degrade the component.

Humanizer exposes `supported_range: ">=2.11.1"` and accepts a stable frontmatter version at or above that floor. im-not-ai exposes `supported_range: ">=2.3.2"`; its generated Codex skill has no version field, so offline `version` and `version_supported` remain null and exact-tree freshness belongs to global setup's selected-release comparison. Both structural inspections permit additional regular skill files because the selected upstream release owns the exact file set; setup compares the full selected source and target trees. A sole active-home Humanizer copy is a valid structural candidate, and a sole shared copy remains the fallback. The inspector cannot establish which target the selected Humanizer release documents. A Humanizer copy at both targets is a duplicate; copies in inactive Codex homes are independent. Ouroboros reports `legacy_shared_skills` for shared copies matching a selected package skill name and separate same-name `shared_skill_conflicts`; either degrades home readiness.

Dolgorae also exposes local file-safety, identity-stability, and capability fields beside `cli`, plus `paired_skill` for the single-file `use-dolgorae` (`SKILL.md`). It does not expose release verification or official-executable fields. Its CLI and skill statuses are independent. Local skill structure and `SKILL.md` hash do not establish same-release freshness; global setup compares the complete `skills/use-dolgorae/` subtree at the selected release commit under the tool catalog's inventory contract. Under unchanged `.v13`/`.v29` schemas, `inspect_dolgorae()` runs only offline `dolgorae version --json` (never the removed v0.1 `runtime capabilities` command, daemon connections, or external-CLI-probing `dolgorae driver list`), requiring exact 3-field `{name, version, api_version}` JSON with stable `version >= v0.2.1` within `0.2.x` and `api_version == "v2"` (binding `capabilities_compatible` and `capability_sha256` to that canonical envelope and marking `probes.capabilities` skipped with `verified_via_version_api_v2`, or `reason: "unsupported_api_version"` with `error_code: "incompatible_capabilities"` / `reason: "version_unknown"` on drift).

Under unchanged `.v13`/`.v29` schemas, Sanho inspection enforces `SANHO_MINIMUM_VERSION = (0, 2, 11)` within `0.2.x` using overflow-safe numeric patch comparison (rejecting `<= v0.2.10`, `v0.3.0+`, `1.0.0+`, prereleases, `+build`, and leading zeros) alongside the unchanged 5-file `use-sanho` inventory (`SKILL.md` plus `references/{authoring,inspection,lifecycle,recovery}.md`). Repository `normalize_sanho_status()` keeps its existing typed field selection and accepts additive `siblings_status` on `status --json` without exposing private paths, URLs, emails, workspace IDs, or doctor details.

Haepari exposes the same file-safety, identity-stability, and capability fields beside `cli`, plus `paired_skill` for `use-haepari`, a separate `controller` member, and `backend_capabilities`. The controller member reports the explicit `HAEPARI_HOME` root when selected, reachability through the VM-free `doctor --projection --section queue --limit 1 --json` probe, and its `installation_id`; an unselected root, a missing or unsafe executable, an unreachable controller, and an unreported installation ID are distinct gaps that never degrade the CLI or skill verdicts, `resources list` is never read for the installation identity, and an executable rejected by the CLI safety checks is never invoked again. The CLI verdict also compares the version envelope's self-reported executable digest with the inspected file and degrades on mismatch. `backend_capabilities` carries the observed `capabilities`, `compiled_backends`, `qualified_backends`, and `protocol_versions` string lists from a validated capabilities envelope and is absent when that envelope is invalid. Repository inspection adds an opt-in `tools.haepari` member through `--include-haepari`, reporting the same dimensions plus the resource inventory keyed by `resource_id` with kind and configuration revision, where a truncated page is reported as partial and a failed, malformed, or non-native page as `inventory_unavailable` rather than absence; `--haepari-resource <id>` requires `--include-haepari` and narrows to one registered resource through the read-only `doctor --resource` answer, accepting the valid exit-2 gap envelope. `ready` requires the doctor's ready flag, matching projection and doctor installation IDs, and doctor resource identities equal to the requested id; otherwise the member reports `not_ready` with gap codes, `installation_id_unobserved`, `installation_id_mismatch`, `resource_identity_mismatch`, `inventory_unavailable` when no valid inventory exists, `resource_unknown` when a complete page lacks the id, `resource_unknown_partial_inventory` when a truncated page lacks it, `executable_missing` or `executable_unsafe` when the CLI is absent or failed its safety checks, or `doctor_unavailable`. That doctor path is the only repository probe that reaches the guest, without guest writes.

Repository inspection also adds an opt-in `.v29` `tools.haeryong` member through `--include-haeryong` (omitted from `tools` unless explicitly requested) and optional `--haeryong-profile <name>`, which requires `--include-haeryong` and rejects blank, leading-`-`, whitespace, or control-character profile names with `invalid_arguments` (exit 2). When both the `haeryong` executable and canonical `~/.agents/skills/use-haeryong` are absent, `tools.haeryong` reports non-degrading `status: "out_of_scope"`, `global_skill_readiness: "out_of_scope"`, and `readiness_status: "out_of_scope"` with all dependent probes skipped (`out_of_scope`), never `missing`. When present, it validates the regular non-symlink safe arm64 Mach-O executable and `haeryong version --json` closed envelope (`darwin/arm64`, `data.binary`, `data.skill`, `data.skill_sha256`), records presence-only `agent_skill` (`trusted_global_skills["use-haeryong"]`) without reading global skill bytes, skips dependent probes on unsafe or unsupported executables, and otherwise runs bounded read-only `service status [--profile <name>] --json` and `status [--profile <name>] --json` probes. Only when `daemon_status.status` is `connected` does it run read-only `projects list [--profile <name>] --json` and, when `projects.status` is `observed` and a registered project matches the repository with a valid project ID, `sources status --project <id> [--profile <name>] --json` (reporting `sources.status: "not_registered"` when `repository_registered` is `false`, `"not_observed"` with `project_binding_unobserved` when `projects list` omits path fields or `projects_not_observed` when `projects list` did not succeed, or `"invalid_response"` with `invalid_project_id` when a matched project lacks a valid ID). `tools.haeryong` uses nested containers `service.*`, `daemon_status.*`, `projects.*`, and `sources.*`, with `readiness_status` drawn from `ready`, `degraded`, `stopped`, `not_configured`, `unavailable`, `executable_missing`, `executable_unsafe`, `unsupported_platform`, `unsupported_version`, and `out_of_scope`. It emits non-sensitive executable identity fields (`executable_sha256`, `file_identity`, `identity_stable`, `arm64_macho`, `regular_file`, `safe_location`, `symlinked`), redacted readiness fields (`service.running`, `service.installed`, `daemon_status.connected`, `daemon_status.ai_enabled`, boolean `daemon_status.features`, `projects.count`, `projects.repository_registered`, `sources.count`), and normalized probes (`version`, `service_status`, `status`, `projects`, `sources`), while excluding credentials, tokens, SQLite DB files, and raw stdout/stderr/result strings.

Ouroboros exposes `cli`, `freshness`, `current_home`, `current_home_readiness`, `all_discovered_homes_readiness`, `homes`, `legacy_shared_skills`, and `shared_skill_conflicts`. Its top-level `status` is the current home's configuration readiness. Each home reports independent `rules`, `skills`, `codex_integration`, `mcp_registration`, `mcp_runtime`, `runtime_package`, `home_binding`, and `live_runtime` results. Completed artifact comparisons include relative missing, extra, and changed file paths; `unverifiable` and `unsafe` results may contain only a status and reason. The live result remains `not_observed`; configuration checks do not verify a running process. A recognized unpinned launcher has an unverifiable package version and cannot establish complete home readiness.

Repeatable `--codex-home` adds locations to active, default, and discovered homes; aliases are merged. Blank home arguments return `invalid_arguments` before probes; nonblank paths retain their spaces. Explicit homes that are regular files return `invalid_codex_home`. An automatically selected active home that is a regular file instead produces a `degraded` row with reason `home_not_a_directory`; its component results are `unverifiable`, its doctor and MCP probes are skipped, and other homes and components remain in the payload.

Automatic home resolution failures retain the original path spelling with `home_resolution_failed` and skip home probes. Discovery failures and otherwise unhandled path errors during home inspection produce `home_inspection_failed` for the affected home; artifact read failures use `artifact_read_failed` on the affected component. Healthy homes and other components remain available. Shared skill discovery skips an unresolvable active root, and im-not-ai reports `unverifiable` with a null `expected_target` when that root cannot be resolved. Only invalid explicit home arguments become `invalid_codex_home`.

`--verify-ouroboros-release` opts into official PyPI stable-release comparison, with installed, latest stable, and latest supported versions kept distinct. The supported floor is `0.51.1` with no upper bound; `latest_supported` is null when stable releases exist but none meets it. The obsolete `compatibility_review_required` field is absent. Both options require Ouroboros to be selected. Freshness without the flag is `not_checked`; lookup failure, including an HTTP protocol error, is `freshness_unverifiable` without discarding other results. An installed CLI whose version probe fails or cannot be parsed produces `freshness_unverifiable` with reason `cli_version_unverifiable`, while any successfully fetched release metadata remains available. Only an absent CLI is `missing` after a successful lookup.

The native package resolver runs once through the uv-tool interpreter beside the selected CLI, with isolated Python imports; unresolved or mismatched package assets cannot establish rules/skills health. Rules and skills are compared separately from the aggregate Codex doctor.

The global `.v13` inspector selects among 19 components (plus top-level `host_companions` for host-specific required companions excluding Aquarium: `agy-fast` + `gemini-frontend-design`/`demolab` for AGY), adding optional `tools["codegraph"]` (`cli`, `global_mcp`) via `shared/probe_codegraph.py` without changing the `.v13` schema. `tools["haeryong"]` inspects the regular non-symlink arm64 Mach-O `haeryong` CLI (requiring stable `v0.1.1` through `v0.1.x` and validating Haeryong's closed `{"data": ..., "error": null, "request_id": "..."}` envelope while tolerating optional `warnings` and reading `data.binary`, `data.skill`, `data.skill_sha256`, and `data.target == "darwin/arm64"`), canonical `paired_skill` (`use-haeryong`), independent `skill_pairing` comparing `data.skill_sha256` against canonical `SKILL.md` without auto-overwriting, graceful read-only `service` status (`haeryong service status --json`), and report-only `skill_size_diagnostics` (where `use-haeryong v1.4.1`'s `24,555`-byte body reports `exceeds_24000_bytes: true` as advisory only without degrading `status`). `tools["stack-diagram"]` inspects the canonical 19-file `agent_skill` (`~/.agents/skills/stack-diagram`), independent read-only `runtime_prerequisites` (`python` `>=3.9` and optional `playwright`/Chromium cache without auto-installing), and report-only `skill_size_diagnostics` (never degrading `status`). The `tools["herdr-zcode"]` member contains `selection_state`, `cli`, `desktop`, `installation_prerequisites` and `paired_skill`. Selection distinguishes `missing`, `path_only`, `canonical_only`, `path_matches_canonical`, `path_shadows_canonical`, `unsafe_path`, `unsafe_canonical` and `path_with_unsafe_canonical`. The canonical launcher may link to its expected npm package. Installation acceptance requires the effective PATH launcher to match the canonical package.

The `cli` fields are `catalog_status`, `setup_supported`, `installed`, `status`, `version`, `version_supported`, `native_capabilities_verified`, `min_zcode_app_version` and `version_probe`. A selected safe executable sets `installed`. `status=installed` requires stable `v0.2.1` through `v0.2.x` (`+build` preserved; `<0.2.1`, `0.3.0+`, `1.0.0+`, and prereleases rejected), valid `minZcodeAppVersion` ≥4.2.1, `"core"` present with legacy `"tui"` excluded in `runtimes`, `osc7501=true` and the `core`, `osc7501`, `catalogFile`, `prepareIsolated` and `checkDesktop` capabilities. `--check-desktop --json` runs independently of `--version --json`. `desktop` contains `status`, `compatible`, `app_version`, `min_zcode_app_version`, `node_version`, `electron_version` and `probe`. Contradictory verified minimums set `desktop.probe.reason=desktop_minimum_mismatch`, `probe.ok=false` and Desktop `status=unverifiable` with null compatibility. CLI results remain independent.

Each `installation_prerequisites.node/npm` row has `installed`, `version`, `supported`, `minimum` and `probe`. Node requires 20.0.0 or later. npm requires an observable version with a null minimum. Probes use neutral cwd `/`, no stdin, sanitized absolute PATH and preserved `HOME`. Strip `NVM_DIR`, `HERDR_ZCODE_APP_BUNDLE`, Node/shell/Perl startup overrides and all inherited `NPM_CONFIG_*` variables case-insensitively. Set `NPM_CONFIG_UPDATE_NOTIFIER=false` and mise `MISE_AUTO_INSTALL=0` and `MISE_EXEC_AUTO_INSTALL=0`. Probe fields are `attempted`, `ok`, `exit_code`, `timed_out` and `reason`. Strict UTF-8 and JSON reject duplicate keys, non-finite numbers, unescaped string controls and recursion failure. Decoded absolute paths independently reject C0, DEL and C1 controls.

The `paired_skill` fields are `status`, `canonical_present`, `duplicate`, `unsafe_tree`, `unexpected_entries`, `frontmatter_valid` and `files`. Each file has `path`, `present` and `sha256`. Deduplicate identical roots, count a second observed copy regardless of contents, and scan files only at the canonical shared tree. The inspector observes the canonical two-file structure and hashes. `dev-setup-global` verifies the complete `skills/use-herdr-zcode/` subtree directly from the official release tag commit (`freshness_unverifiable` when absent, incomplete, or invalid, with no local-source fallback).

The global inspector's repeatable `--component` option selects only the named components and returns only those `tools` entries in catalog order; omitting it selects all supported global components. A Sorage initialization diagnosis is invalid unless its component is selected. The `--repository` option validates only an existing compatibility directory; every selected global CLI, Codex, Podway, Sorage, Go, Dolgorae, and Ouroboros probe runs from a neutral filesystem root so repository-local configuration cannot affect its result. `--timeout-seconds` bounds ordinary commands. The Podway `identity` member contains the validated Direct CLI version-result v2 identity, and `identity_probe` contains its normalized probe result. CLI readiness requires the supported stable version, Apple Silicon target and native identity contract; global diagnosis opens no workspace and probes no service.

`dev-setup-global` starts with version-only Sorage inspection. Global `.v13` `tools.sorage.paired_skills` inspects all five Sorage skills (`use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, `report-channel`) independently so missing Exchange or Channel skills do not hide healthy `cli` or `use-sorage` readiness, while `tools.sorage.paired_skill` aliases `use-sorage`; dynamic release-tag subtree verification runs in `dev-setup-global` against the selected `v0.2.0+` commit. Selected initialization/readiness diagnosis calls native preflight and exposes a sanitized `preflight_probe` globally or `probes.preflight` locally. Reports retain status and severity counts, without private messages or IDs. Native success-envelope exits 75/78 are valid diagnostic outcomes. Only compatible storage admits doctor and subsequent repository resolution. The existing preparation-confirmation flag changes only the upgrade preparation reason; it never bypasses native preflight. The [catalog](../../plugins/aquarium/references/tool-catalog.md#sorage) owns upgrade and recovery. Repository `--expected-sorage-mcp global|local|none` uses the existing three-view requested-scope contract, with `tools.sorage.mcp_registration`; global Sorage exposes `global_mcp`.

The repository inspector's `.v29` `tools.podway` entry exposes `identity`,
`probes.identity`, `managed_procedures` and five `managed_pairs` with `base`,
`group`, `interface_compatible` and `status`. `migration_kinds.runtime_contract`
reports native legacy Store/writer refusal. `procedure_v3` diagnoses old
managed paths and can coexist with ready v3 pairs. `product_rename` blocks
aggregate readiness.

`trusted_global_skills` contains 21 presence-only entries:
`use-sanho`, `use-dolgorae`, `use-mulgae`, `use-herdr-zcode`, `use-gaori`,
`use-gaori-status`, `use-sorage`, `start-exchange`, `join-exchange`,
`supervise-channel`, `report-channel`, `use-podway`, `create-podway-procedure`,
`use-haepari`, `use-haeryong`, `lore-commits`, `lore-query`, `deslop`,
`humanizer`, `humanize-korean` and `stack-diagram`. Each object
contains `canonical_path`, `present` and `verification_scope: "presence_only"`.
Unified `humanize-korean` uses `~/.agents/skills/humanize-korean` alongside the rest of the 21 trusted entries (linked under `$CLAUDE_CONFIG_DIR/skills/` on Claude Code whenever installed, with optional canonical skills reporting `not_installed` when absent from both roots and legacy copies migrated to `~/.aquarium/backups/`). Humanizer uses its sole active-home copy when present and otherwise the shared target. Other entries use `~/.agents/skills`. Repository tools retain their existing ownership boundaries.
Podway `agent_skills` contains both entries, `agent_skill` aliases `use-podway`
and `global_skill_readiness` checks both. Global `.v13` `tools.podway.paired_skills`
verifies the fixed v0.2.20 file lists and hashes. The singular `paired_skill`
retains the runtime skill view. Later supported CLI releases keep the same two
pins.

Each `tools.podway.managed_procedures` member reports source provenance
and `handler_contract_status` as `compatible`, `incompatible` or
`not_checked`, with `handler_contract_reasons`. Pair readiness requires
both member shapes, compatible interfaces, tracked files and canonical or
valid-customization state. It is reported under `managed_pairs`. Aggregate
readiness requires all five pairs, tracked configuration, healthy runtime
and absence of `product_rename`. When v3 files are absent, detected migration
still makes readiness `degraded`. `procedure_v3` can coexist with ready v3 pairs.

Each member's `review_route_readiness` has `mulgae`, `herdr`,
`subagent-review` and `waived` entries. The inspector sets them to `ready`
only with a qualified pair in a healthy, tracked workspace and the pinned
`review-route-binding-check` in both applicable scopes. Otherwise they are
`unverified`. Design and War Room report the same four `unverified` entries.
Actual selected execution independently verifies that route and binding.

When a repository component depends on a missing or degraded user-global MCP registration, the inspector reports the recommendation `continue_with_dev_setup_global`. Repository workflows use the same continuation for unavailable or unready user-global services and do not repair either class locally.

The additive `tools.sorage` member reports the common tool fields plus `version_supported`, `platform`, `agent_skills` (`use-sorage`, `start-exchange`, `join-exchange`, `supervise-channel`, `report-channel`), `agent_skill` (alias for `use-sorage`), `global_skill_readiness` (`ready` when all five canonical paths exist, else `degraded`), `initialization_status`, `project_registration`, and `readiness_status`. It keeps `use-sorage` (`agent_skill`) as the sole skill gate for `readiness_status` and `status` so existing non-Exchange/non-Channel repositories do not degrade solely because companion skills are absent, while missing companion skills route to `$aquarium:dev-setup-global`. It also reports whether the repository root `.gitignore` matches `.sorage/` with a non-negated rule, tracking and symlink state, and normalized `version`, `doctor`, and `project_resolve` probes. A local or global exclude rule alone does not satisfy the reported ignore policy. The `ignored` field reports root-rule coverage independently of index state, so a tracked `.sorage/` path may have both `ignored` and `tracked` set to `true`; tracking still blocks readiness. The version probe validates the bare name/version object. The supported floor is stable `v0.2.0` within `v0.2.x`; `v0.1.6`, `v0.1.5`, `v0.1.4`, and older `v0.1.x` degrade before readiness probes, and `v0.3.0+` is rejected. Doctor and Project probes validate Sorage envelopes, and doctor state is accepted only for the complete ordered 21-check catalog (with `bindings.nested` covering legacy `/` isolation).

The inspector exposes only doctor severity counts and the resolved Project slug, status, and binding kind. It excludes Installation IDs, Workspace keys, request IDs, display names, Vault and binding paths, check messages, Handoff metadata, and Artifact content.

`status` describes supported CLI health and becomes `configured` only at complete readiness. `readiness_status` describes initialization, registration, and repository preparation. Default inventory leaves a supported Sorage CLI's readiness `not_inspected`; an unsupported version or platform is `degraded` without running a readiness probe.

A successful unregistered result is `registration_required`. A valid native resolution failure is `resolution_error` and cannot authorize Project creation or binding. `--include-sorage` runs doctor after selection and runs Project resolution only when doctor has no blocking check. The repository inspector owns `tools.sorage` repository readiness; the global inspector owns user-global installation and update evidence.

The candidate has no shared development-channel CLI or bundled MCP declaration. Source-only artifact production lives in `tests/vm/candidate_artifact.py`, called by the host adapter with a clean disposable local-main clone in default `committed` mode (`-dev.<sha12>`) or against git-visible working-tree files in development `worktree` mode (`-dev.worktree.<payload_sha12>`), plus read-only `payload-digest` (`aquarium-payload-digest/v1`) for stamp-free `aquarium-payload-tree-sha256/v1` post-commit succession checks. The `aquarium-dev-artifact-manifest/v1` data contract retains its exact SHA, `source_mode`, stamped version, `payload_tree_sha256`, `skill_tree_sha256`, and checksum; it is not an installed channel or distribution claim.

The legacy `v1` release-QA evidence lifecycle (decoupled from `v2` `$aquarium:release-handler`, which uses `tests/manual-e2e/` and 5-stage pre-freeze convergence, and retained on disk until Wave 4B/4C) accepts `aquarium-release-qa-cluster-result/v1` executor results and the `aquarium-release-qa-full-pass/v2`, `aquarium-release-qa-confirmation-prepare/v2`, `aquarium-release-qa-confirmation-begin/v2`, and `aquarium-release-qa-confirmation-finish/v2` command inputs. Full-pass v2 and record/manifest v3 explicitly bind a previous-release or first-release baseline; the latter retains every reachable commit and current tree path with null previous-release identity. They freeze the active Design Gate inventory and positive/failure scenario matrix separately from delta coverage. Confirmation preserves those exact fields, and claim, admission, and result schemas remain unchanged. These inputs and artifacts use closed shapes, create-once outputs with physically normalized parents and byte-bounded basenames, canonical bytes, and exact digests. Before a settlement admission exists, repeating an identical begin verifies the existing artifact and returns the same successful claim receipt without replacing it; begin cannot authorize another executor dispatch after admission. Finish creates one claim-keyed settlement admission that binds the canonical request, submitted evidence bytes, and terminal output path, matches scenario identities independently of array order, and computes its verdict from the same cluster bytes verified against the admission before converging on one terminal `PASS`, `FINDINGS`, `INCOMPLETE`, or `REJECTED` result. A canonical admission with a malformed snapshot shape settles as `REJECTED`. A changed request or output path reports `settlement_pending` before a terminal exists and `settlement_replay` afterward; neither can replace an artifact. Unexpected transient settlement failures remain recoverable by the exact admitted request and output path. Contract failures return `aquarium-release-qa-error/v1` with a nonzero exit.

## Adaptive definition interfaces

The [shared adaptive contract](../../plugins/aquarium/references/adaptive-procedures.md)
owns `aquarium.procedure-binding/v3`, `aquarium.procedure-fragment/v3`, their
closed JSON schemas and necessary native declaration signatures. The shared
Python helper parses definitions, calculates canonical UTF-8 JSON identities,
extracts native recovery tuples and checks declaration slices with typed aliases.
It preserves native operation IDs/digests and accepts explicit verified signature
extensions. These checks establish neither whole-graph qualification nor actual
agent execution. The shared `adaptive_admission.py` and `adaptive_bundles.py`
helpers admit exact known sources and implement atomic locally ignored
retention and exact native `(id, version, digest)` recovery across all approved
searched roots. Their retained complete source/binding does not depend on mutable
origin libraries. For `family: "initiative"` / `entrypoint: "initiative-commander"`, `procedure-binding-v3.schema.json`, `adaptive_definitions.py`, `adaptive_admission.py`, `adaptive_entrypoint.py` (opt-out parity returning `podway-inapplicable` with zero `~/.aquarium/initiative_podways/` writes), `adaptive_preparation.py`, `adaptive_qualification.py`, `adaptive_suitability.py`, `manage_adaptive_procedure.py`, and `adaptive_execution.py` additively support `aquarium-initiative-v3` with fail-closed `workspace_kind == "directory"` enforcement on non-inspect Initiative actions, `review_route: "not-applicable"`, `source == "user"` `master-final-acceptance` and record-only `achieved` closeout gates, guarded `group.return` verification, and multi-Epic same-repo archived-predecessor Validation `start` verification (admitting post-Tier-2 child Validation from pinned archived terminal, `handed_off` disposition, and commit proof when another Epic executed in the same checkout in between). In `adaptive_bundles.py`, non-Git `DIRWS` workspaces (`workspace_kind: directory`) skip Git commands (`git rev-parse`, `git ls-files`, `git check-ignore`) on the `DIRWS` root, enforce strict `0700` directory and `0600` file permissions on publish and reuse, use bounded non-blocking advisory locking, and maintain physical symlink-safe per-repository provenance separation across participating Git repositories. Fit selection and source-only preparation now use ordinary
Executor assignment/plan data and retain ignored `.candidates` bundles without
adoption. `adaptive_composition.py` expands explicit whole/fragment inputs and
typed ports through that same preparation CLI. It retains operation identities,
resolves native references and dependencies, and rejects unresolved/private
rework or unavailable required evidence. The explicit helpers below implement
guarded whole-graph qualification and exact suitability/bootstrap. Task, Goal, Validation, Design, Diagnosis, and Initiative activation is implemented.

The [preparation CLI](../../plugins/aquarium/shared/prepare_adaptive_procedure.py)
takes `--repository` (or `--workspace` / `--worktree` with optional `--workspace-kind git_worktree|directory`, where `directory` requires `--workspace`), `--assignment <file-or->`, optional `--podway-opt-out` for supported opt-out entrypoints (`new-project`, `new-feature`, `refactor`, `epic-squad`, `initiative-commander`), and, for approved native preparation,
`--podway <exact-binary>`. The ordinary assignment's `target.procedure_plan.mode`
selects read-only `plan-only` or approved source-only `prepare`. Its full input,
coverage identities, output and exit contract are in the
[shared adaptive contract](../../plugins/aquarium/references/adaptive-procedures.md#selection-and-source-only-preparation).
Exit 0 returns JSON `planned`, `prepared`, or `podway-inapplicable`. That status skips source selection/rendering and native imports for explicit `--podway-opt-out` on those five entrypoints or non-Git `new-project`; no binary or runtime dependency is needed. `--podway-opt-out` rejects unsupported or absent entrypoints as `invalid-arguments` JSON with exit 2 before native/source work. The API uses `opt_out=True` with the same boundary. Other failures exit 2 with a distinct status. A prepared target names exact source and binding paths, native tuple,
source SHA, coverage plan and outstanding qualification. This interface performs
no session operation or generated-source adoption and changes no handler default.

The [adaptive launcher](../../plugins/aquarium/shared/manage_adaptive_procedure.py)
accepts `inspect`, `retain`, `resume`, `context`, `transition-plan`, `apply` or `transition-recover` with `--repository` (or `--workspace` / `--worktree` with optional `--workspace-kind git_worktree|directory`, where `directory` requires `--workspace`) and the invoking entrypoint. The native path requires every approved root and applicable selected review route. Explicit `--podway-opt-out` on supported entrypoints (`new-project`, `new-feature`, `refactor`, `epic-squad`, `initiative-commander`) and non-Git `new-project` return `podway-inapplicable` before native imports or discovery, without roots, source, qualification, binary, `~/.aquarium/initiative_podways/` creation, or session. Inspect/retain take a source;
retention also takes an approved write root. It emits JSON with source/binding,
retention disposition and actual session context, or a distinct failure status.
An optional bootstrap reference is a cross-check. It uses native check/preview for
the actual canonical digest, separately verifies source-file SHA-256, and requires
the supported frozen known-source/reference contract. Changed/new qualification
uses exact binding and ordinary suitability context. Task, Goal, Validation, Design and Diagnosis use the activated mapped consumer. Inspect/retain/resume/context perform no session mutation. Explicit transition actions follow the consented atomic contract below; no action installs tools. On the native path, invoke helpers through the [shared Aquarium Python runtime](../../plugins/aquarium/references/python-runtime.md), which supplies YAML and `jsonschema` without project packages. Missing/broken environments return `missing-prerequisite` with a scoped global setup continuation. Direct stdlib opt-out/non-Git entrypoints remain available before runtime lookup.
The setup inspector's explicit selected-source mode lazily imports these helpers
and invokes the Podway inspector with `check_managed=False`, skipping the full
managed library inventory. It reports selected and native runtime readiness
separately. Selected-provider readiness stays with its existing review-route owner.

`inspect --graph` with explicit sources requires `--source`, `--group`
and `--binding`. `retain` additionally requires `--qualification` and
`--write-root`. The static registered-package form of `inspect --graph
--installed-package <base-locator>` pins Base, Group and binding using
`known-sources-v3.json` and `mapping_version: "3"`. Use
`adaptive/reusable/epic-{handler,squad}-{goal,validation}-v3.yaml` or
`adaptive/reusable/initiative-v3.yaml` with
the matching entrypoint (`epic-handler`, `epic-squad`, or `initiative-commander`), repository (or `DIRWS` workspace) and roots. It rejects explicit source,
Group, binding, qualification and review-route flags. Both graph forms
return `qualified-graph` with `generation: 3`, exact member keys, structural
proof, native previews, documents, artifact pins and `activation: not-performed`.
The graph does not probe live workspace, session or retention state.
A retained bundle contains `procedure.yaml`, `group.yaml` and `binding.json`.

The [atomic transition interface](../../plugins/aquarium/references/adaptive-execution.md#consented-atomic-supersede)
plans with `transition-plan --transition-input <request>` and returns
`consent-required` with the exact frame, successor bundle ID and input digest.
Approved preserve-start uses `apply --operation-input` with actual consent.
`transition-recover --transition-input <same-request>` finds the retained
outcome under the original key and verifies current readback. The v3 wrapper
rejects `--replay`. A lookup miss holds `outcome-unknown`. Keep the exact
operation in the ordinary local record. Begin the successor separately.

### Scoped v3 requests and results

Native helper `--generation 3` is the only supported Aquarium generation.
Supply `--source` and `--group` with the exact v3 binding for explicit source
inspection or retention. `apply --operation-input` accepts closed
`aquarium.adaptive-apply-input/v1` with `schema`, `command`, `expected`,
`idempotency_key` and `input`. `expected` contains `workspace_uuid`, `cursor`,
`bundle_id` and `operation`. The cursor contains `session`, `session_revision`,
`attempt`, `goal_revision` and `selected_group`. A scoped operation pins `node`
and `digest`. See the [apply and receipt contract](../../plugins/aquarium/references/adaptive-execution.md#scoped-apply-and-effect-receipts)
for null lifecycle fields and command-specific input. Verify declared contracts
before mutation and actual responses afterward. For a mismatch, recover
by original key and current readback. `--replay` is refused and missing
outcomes hold as `outcome-unknown`.

`podway --contract-generation 2 version --json` reports flat version inventory.
`podway --contract-generation 2 --json version --identity` supplies the
structured version-result v2 and writer manifest (`podway.contract-manifest/v2`,
digest `sha256:313a71b0c85195731a364ec61b7ebc2477d6a6568a439cc8391633e979d22804`
at `v0.2.20`), and `--json version --read-schemas` returns
`podway.read-profile-result/v1` (advertising `(route: "session.context", command: "context show")`
for `XREFS`). Workspace routes accept global `--workspace <absolute-root>`
(`--worktree <absolute-root>` remains a mutually exclusive Git-worktree alias;
static routes reject both). Gen2 `observe` returns `podway.observation-result/v8`
and its supported wrapped mutations use `podway.mutation-observation-result/v2`.
Setup status uses observation v7 or scoped compact/verbose v1. Start, cursor
changes and authoring report `podway.successor-session-start-result/v1`,
`podway.successor-cursor-mutation-result/v1` and
`podway.successor-authoring-result/v1` where applicable. Use `--if-cursor` for
current cursor-fenced argv. Atomic recording and assessment take
`podway.scoped-item-record-many-input/v1` and
`podway.scoped-criterion-assessment-input/v1` with the scoped stdin context.

`evidence read --source <node|@plan|@execution-result> --item <id>` returns
`podway.scoped-evidence-read-result/v1` under Gen2 JSON in the exact workspace.
Check consumer, source attempt, session and item revisions and digest before
composing pages. On a stale token, re-observe and restart.

Podway v0.2.20 (Store 18) `init` omits `default_preset`, and opt-in standalone
non-Git directory workspaces use `init --workspace-kind directory --workspace <PATH>`
writing closed `podway.workspace/v4` (`workspace_kind: directory`) strictly
outside any enclosing `.git` tree and `/` with pre-canonicalization symlink-leaf
refusal (`WORKSPACE_PATH_UNSAFE`, exit 5), kind-tagged maintenance markers
(`podway.workspace-maintenance-details/v2`), workspace-kind-scoped `publication_lock` (default `git_worktree` lock path vs. explicit `workspace_kind="directory"` bounded-timeout non-blocking advisory lock via `fcntl.flock` in `adaptive_bundles.py`), and
`$use-podway`-only `workspace remove`. `start --context-ref` and bounded ambient
`AQUARIUM_CONTEXT` record attribution-only correlation refs outside request
digests, journals, templates, and prompts; write-free `context show` returns
`podway.session-context-result/v1` for observers only. Store 18 refuses Store
1–17 with `LEGACY_RUNTIME_STATE_UNSUPPORTED` (`v4` details, exit 5) without
auto-migration. `start --procedure` and `procedure preview` accept contained
absolute paths. The minimal `procedure scaffold --template minimal` emits
`custom-procedure-v3` with a distinct digest. Human `status` and `next`
summarize guidance, while automation uses machine output. Read the original
expected/actual digest and refresh recipes in dry-run
`podway.procedure-digest-mismatch-details/v3`. The v0.2.20 compatibility gate
exercises these behaviors in disposable fixtures.

## Selected Podway CLI contract

The repository inspector enters selected mode only with one of
`--selected-podway-source <base>` or `--resume-selected-podway`. For an explicit
source supply `--podway-group <group>` and `--podway-binding <binding>`. Supply
`--repository <path-inside-worktree>`, repeated `--podway-root <root>` for every
approved searched root, and `--podway-entrypoint <handler>`. The eight entrypoint
values are `task-handler`, `epic-handler`, `epic-squad`, `epic-validator`, `new-feature`,
`new-project`, `refactor` and `war-room`. Task, Goal and Validation also require
`--podway-review-route` with `mulgae`, `herdr`, `subagent-review` or `waived`.
The applicable Squad path also accepts `not-required`.
`--podway-bootstrap <binding-path>` optionally cross-checks native-tuple recovery;
`--podway-customization-basis <existing-envelope-disposition>` carries the current
adopted-customization decision. `--timeout-seconds` retains the inspector's
documented command timeout. Selected mode does not require `--include-podway` and
does not probe other providers. Supplying selected-only options without a selected
mode, or omitting roots/entrypoint, is an argument error.

Selected mode returns `schema_version: aquarium-dev-setup-inspection.v29`,
`inspection_scope: selected-podway`, Git `repository` inventory,
`tools.podway` and `selected_procedure`. It has no `trusted_global_skills`
inventory. Missing adaptive dependencies instead return the schema version,
`selected_procedure` with dependency/interpreter and empty `tools`, before native
work. `tools.podway.runtime_readiness` always has `state`, `session_procedure`,
`session_lifecycle` and `session_contract_supported`. State is `ready`, `degraded`
or `unavailable`; unobserved session fields are null and an unchecked session
contract is null, without claiming incompatibility. A checked no-session response
can establish the session contract while retaining null identity/lifecycle.

Successful selected results expose source, binding, interpreter, invocation mode,
customization disposition and selected-provider ownership. `retention_status` and
`retention.status` report lookup disposition; `retention.diagnostics` contains
historical failures and their key-association limits, and `retention.aliases`
contains equivalent retained locations. `session` exposes the actual current
tuple/lifecycle, definition conflict and remaining work-identity reconciliation.
Failure results contain `status`, `message`, interpreter and `details`. Runtime
failure details retain normalized version/identity/doctor/session probes, native
error codes, timeout/exit evidence, runtime readiness and migration diagnosis.
Selected-key damage retains resolver diagnostics and stops; `missing` means no
associated retained candidate was found, while associated missing files or an
empty exact candidate location are `corrupt`.

The inspector exits 0 for selected `ready`, 2 for selected conflicts or failed
admission. Typed repository/inspection errors use the `.v29` `error.code`
and `error.message` shape and their declared exit status (2 for invalid arguments
or repository selection, 1 for failed Git-status inspection). These results never
authorize repair, replacement or session mutation.

The adaptive launcher takes positional `inspect`, `retain`, `resume`, `context`, `transition-plan`, `apply` or `transition-recover`, target `--repository` (or `--workspace` / `--worktree` with optional `--workspace-kind git_worktree|directory`, where `directory` requires `--workspace`) and `--entrypoint` (the eight single-repo entrypoints plus `initiative-commander`, which enforces fail-closed `workspace_kind: directory` on non-inspect actions with `--review-route not-applicable`), plus applicable `--review-route`. Repeated `--root` is required only on the native path. Optional `--podway-opt-out` supports `new-project`, `new-feature`, `refactor`, `epic-squad`, and `initiative-commander`, returning `podway-inapplicable` and exit 0 (alongside non-Git `new-project`) without native imports, dependencies, `~/.aquarium/initiative_podways/` creation, or session requirements; an unsupported or absent entrypoint with this flag returns `invalid-arguments` JSON and exit 2 before native imports, discovery or source work. Inspect/retain require `--source`; retain also requires
`--write-root`. `--bootstrap` is optional for resume and context with applicable original evidence. `--podway <executable>` overrides PATH discovery. Repository paths resolve
through `expanduser().resolve()` before applicability checks; native Git-worktree repository paths then resolve to their owning Git root, while `DIRWS` directory workspaces remain outside any `.git` tree. The launcher emits source/binding, byte size/hash for
source bytes, lookup diagnostics and actual session context. `retain` returns
`retained` and may prepare material while disclosing an existing session conflict;
it does not resolve that conflict. The v3 `context` returns the current scoped frame and affordances. The
non-native branch returns `podway-inapplicable`. Use `apply` or readback-only
`transition-recover` with the exact operation and required consent. Conflicts and
failures return status/message/interpreter/details JSON and exit 2; success exits
0. Native runtime diagnostics appear in `details.probes`, and conflicting tuple
and lifecycle in `details.session`. Argument-parser usage errors exit 2 with
stderr usage text; `--help` exits 0 with help text. Missing adaptive dependencies
instead return status, dependency and interpreter before native work. An
unresolved resume returns its lookup failure status, including `missing`.

Admission statuses distinguish `missing-prerequisite`, `missing-session`,
`runtime-unavailable`, `unsupported-runtime`, `runtime-failure`, `native-invalid`,
`incompatible`, `not-established`, `route-unavailable` and `session-conflict`.
Storage failures include `corrupt`, `ambiguous`, `unsupported`, `unsafe`,
`tracked-conflict`, `ignore-conflict`, `publication-conflict` and `git-error`.
Direct native failures retain their Error v2 code. No status establishes actual
agent execution or installed behavior. Ordinary handlers admit their selected
source independently of whether all five managed files are present.

## Commit attribution trailers

The [live-source identity helper](../../plugins/aquarium/skills/task-commit/scripts/source_identity_digest.py) reads one UTF-8 native identity JSON object from stdin and prints its `sha256:<64-hex>` metadata digest. It uses Mulgae's field order and Go JSON escaping, independently of input formatting, key order or stdin text encoding. Invalid JSON, missing or extra fields, incorrect field types and invalid UTF-8 encoding return exit 2 without a digest. Schema validation and equality with retained preflight and receipt-bound run evidence remain caller responsibilities under the [evidence contract](../../plugins/aquarium/references/evidence-residency.md#promote-live-source-evidence-v2). It reads no native runtime files and writes no state.

The [commit attribution contract](../../plugins/aquarium/references/commit-attribution.md) requires each of the Git trailers `Aquarium-Workflow`, `Aquarium-Epic`, and `Aquarium-Task` to occur once. It defines verified `none` values, native ID preservation, and the change-origin handoff. `task-commit` parses both the prepared and post-hook message with Git. These fields describe workflow ownership; they do not replace native evidence or prove authorization.

## Roadmap Commit Hook

`plugins/aquarium/hooks/task_commit_gate.py` is the shared four-host PreToolUse guard for direct shell `git commit` commands, registered per host through root [`hooks.json`](../../plugins/aquarium/hooks.json) for AGY (`toolCall.args.CommandLine`/`command` and `Cwd`/`cwd`, exit `0` + `stdout` JSON `{"decision": "deny", "reason": "..."}` on deny) and isolated [`hosts/claude/hooks.json`](../../plugins/aquarium/hosts/claude/hooks.json), [`hosts/codex/hooks.json`](../../plugins/aquarium/hosts/codex/hooks.json) (requiring `[features].hooks = true` plus one-time interactive `Hooks need review` trust), and [`hosts/zcode/hooks.json`](../../plugins/aquarium/hosts/zcode/hooks.json) (executed directly for installed marketplace plugins without `workspace-hook-trust-v1.json`, while `zcode hooks trust` governs workspace hooks in `.zcode/config.json`/`zcode.json`; `tool_input.command`, exit `0` + `hookSpecificOutput` JSON `permissionDecision: "deny"` on deny; exit `0` + empty stdout/stderr on allow across all four hosts). It resolves the Git root, inventories tracked roadmap candidates, and denies a direct commit when an active roadmap lifecycle requires the `AQUARIUM_COMMIT_GATE=task-commit-v1` marker. It also performs bounded recursive unwrapping (`MAX_SHELL_DEPTH = 16`, failing closed on excessive depth containing `git` and `commit` tokens) for `sh`/`bash`/`zsh`/`dash`/`ksh` `-c` and `eval`, denying subshell- or `eval`-wrapped commits targeting roadmap repositories even when the marker is set. Before segmentation and option inspection it strips unquoted shell I/O redirections (including `N>&M` and heredoc headers) prior to `&`-splitting, splits mixed parenthesis/separator punctuation tokens, and extracts quote-aware balanced `$(...)` substitutions. For marked commits in roadmap repositories, it rejects forbidden post-`commit` flags and pathspec operands (`-n`/`--no-verify`, `-a`/`--all`, `-i`/`--include`, `-o`/`--only`, `--interactive`, `-p`/`--patch`, `--author`, `--pathspec-from-file`, and positional pathspecs before or after `--`), while treating `-u[mode]` and `-S[keyid]` as attached-only optional-value flags and stopping short-flag cluster scans at the first value-consuming option (`-m`/`-F`/`-c`/`-C`/`-t`/`-u`/`-S`) so `-uno` and `-mnote` remain valid. A marked commit also requires non-empty effective `user.name` and `user.email` values from Git local or worktree configuration; system, global, and command-scope values are not repository identity. Non-roadmap repositories remain exempt from these roadmap-only restrictions.

The hook is a deterministic anti-sloppiness guardrail, not a security boundary (`ADR-0018`). Known limits include stdin-fed shells (e.g., `bash <<'EOF'`), shell or Git aliases, dynamic command words outside literal parsing, and indirect commits outside shell hooks; the caller-controlled marker does not prove task ownership, correct lifecycle transition, safe staging, user authorization, or final commit identity (`DF-002` tracks Wave 4B `receipt_gate.py` `tide.receipt/v1` `tree_oid` verification under `ADR-0018`); `task-commit` remains responsible for pinning and verifying both author and committer.

## Interface Change Rules

- Change a schema identifier when a consumer-visible JSON contract changes incompatibly; update every consumer and fixture in the same change.
- Preserve structured error envelopes and nonzero exits for invalid arguments, unsafe paths, unsupported versions, malformed external output, and unverifiable authority.
- Keep inspection read-only and bounded. Mutation belongs to the owning skill after an exact proposal and approval.
- Treat a green parser or schema validator as proof of only that structural contract; add scenario coverage for approval, lifecycle, ownership, and handoff behavior.

All four synchronized host plugin manifests omit `mcpServers` and the package has no bundled MCP declaration. The package validator (`plugin_manifest.py` + `tests/validate.rb`) supports absence while validating any advertised declaration's file, server map, plugin-relative executable and arguments. Installed discovery remains a separate exact-candidate observation.

The repository inspector excludes `.mulgaeignore` from Mulgae configuration. It admits stable v0.1.29 or later within `0.1.x`, command-result v27 or later, and Doctor v9 or later (`version --json` additively carries `read_schemas` and `errors`). Config v5 at v0.1.29 retains `config_v3` as the native member name. `local_configuration`, `provider_identity`, `configured_readiness` and `role_route_readiness` remain independent. The normalized readiness pairs are `ready/0`, `degraded/0`, `unverified/4` and `unsafe/8`. `ready` has no reason codes. Every other state needs at least one `[a-z][a-z0-9_]{0,63}` reason, and the top-level exit must match the process. Configured status requires a compatible CLI/platform, admitted successful Doctor, ready config and controlling readiness states, verified local config, applicable MCP readiness, and at least one configured provider. Each configured row must be `eligible` with a verified binary and verified eligible applicable CLI and application checks. `degraded/0` in a controlling state is valid Doctor evidence and blocks configured status. All provider rows carry `binary_available`, `cli_compatible` and `application_compatible`, including Grok's `not_applicable/not_evaluated`. An unfamiliar string state normalizes to `not_observed` while retaining sibling rows.

After admitting Doctor, v25 adds sorted, deduplicated `tools.mulgae.health.prerequisite_gaps` arrays for `herdr_zcode` and `herdr_core`. The ZCode codes are `herdr_zcode_missing`, `herdr_zcode_unsafe_identity`, `herdr_zcode_observation_failed`, `herdr_zcode_cli_observation_failed` and `herdr_zcode_desktop_observation_failed`. The Core codes are `herdr_core_missing`, `herdr_core_unsafe_identity` and `herdr_core_observation_failed`. The six sources are `provider_inventory[*].reason`, `provider_inventory[*].binary_available.reason_codes[*]`, `provider_inventory[*].cli_compatible.reason_code`, `provider_inventory[*].application_compatible.reason_code`, `readiness.reason_codes[*]` and `diagnostics[*].code`. A nonempty ZCode array adds `prerequisite_continuations.herdr_zcode = {"skill":"aquarium:dev-setup-global","component":"herdr-zcode"}`. Core-only gaps remain upstream. The canonical `use-herdr-zcode` entry under `trusted_global_skills` is `presence_only`. Repository setup preserves retired configs and carries `config_provider_retired` into manual migration. Review preflight v14 and separately authorized heartbeat v6 remain outside setup probes.

The [qualification CLI](../../plugins/aquarium/shared/qualify_adaptive_procedure.py)
accepts `--repository`, `--assignment <file-or->`, `--podway <exact-binary>`,
optional `--assessment <ordinary-report-file>`, `--combined-task-plan` and
`--retain`. The preparation CLI's optional `--bootstrap` adds recording topology
for changed/new sources without modifying known reuse or plan-only behavior.
Qualification returns exact target and ordinary Evaluator assignment when assessment
is due (exit 3), `qualified` or `qualified-known` on current passage (exit 0), and
a distinct JSON failure (exit 2). The shared adaptive contract defines scoped
phase/global criteria, bootstrap artifact representation, current retention
authority and in-session reassessment. No helper starts a session or activates a
handler. Closed optional binding semantic/capability maps retain static custom
operation definitions inside the exact Base/Group and binding hash boundary.

Adequate unchanged adaptive reuse uses a candidate's actual `prior_suitability`
ordinary report together with its exact retained binding/source, current native
and structural proof and original-source fit. It returns `qualified-known`
without a new Evaluator assignment. Bootstrap timing is `established-reuse`; its
artifact evidence is an ordinary selection checkpoint carrying prior definition
evidence and current applicability, never an old report relabeled as current.
Plan-only cannot run the retained native proof and reports not-established
without writing or generating an alternative. A material in-session basis change
uses the existing reassessment route. Live review ordinals, remaining grants and
native retrieval handles alone do not invalidate an unchanged definition.

`assignment.target.qualification_context` supports only `operation_contracts`,
`signatures`, `goal_kind`, `workflow_owner`, `due_capabilities`,
`required_endpoints`, `criterion_capacity`, `review_required` and
`expected_outcome`. The [selection contract](../../plugins/aquarium/references/adaptive-procedures.md#selection-and-source-only-preparation)
defines their values and conditional use. Handlers supply actual acceptance
scope, conditionally due capabilities and required optional producer endpoints
when original obligations depend on them; absent context supplies no waiver.
Static custom definitions stay in the exact binding, while independent capacity
proof and actual assessment remain ordinary report evidence.
For a new discriminator or planning-output operation, the same exact ordinary
report can supply `applicability.operation_contracts`: operation-definition
digest to `{contract, evidence}`, with the exact retained semantic contract and
readable supporting evidence. This is distinct from the declaration input
`qualification_context.operation_contracts`. The helper verifies the current
report target before consuming semantic proof. Unresolved semantic/capacity
proof alone can return `assessment-required` / exit 3, with no execution claim;
real independent violations still stop. Prior exact proof supports unchanged
reuse, and current proof survives context/handoff recovery. No universal report
format, extra assessment cycle or agent authentication is introduced. The
existing affected reassessment route includes `assessment_requirements` with
exact retained semantic contracts and bounded criterion-count fields for that
same current ordinary assessment. This descriptive context supplies neither
proof nor authority and does not request another pre-start bootstrap.

When qualification discloses `authority.preparation.roots`, selected admission,
retention, resume and supersede search that complete domain before replacement. A caller cannot hide an
exact-key conflict by omitting a disclosed root. Read-only recovery requires no
write or native-authoring grant; sessions without this disclosure retain their
existing contract. Managed-source currency is rechecked before adoption, not by
re-reading mutable origin templates to resume an intact bundle.

## Activated adaptive execution consumer

Selection and qualification check applicable `procedure_plan.phase_skills`,
`design_phases` and `diagnosis_phases` mappings before authoring or adoption,
including configured future placements and application-boundary relabeling.
`phase_skills` values are lists of supported family leaf-name strings, such as
`quality: ["qa"]`; `design_phases` and `diagnosis_phases` values are single
supported phase-name strings.
Runtime dispatch rechecks them. Defaults and inert other-family maps remain
supported.

`manage_adaptive_procedure.py` also accepts positional `context`, `--qualification`
(ordinary assignment plus actual due assessment JSON), `--binding` for selected
inspection/retention, and optional exact `--session` for continuation. The setup
inspector forwards corresponding `--podway-binding` and
`--podway-qualification` values only in selected mode. Resume resolves its
binding path from the retained native tuple before qualification; it does not
require a bootstrap item to be selected.

Native `context` reads the approved v3 work and pair. It reports
`start-required` for an absent session or `terminal-predecessor` for an
eligible disposed predecessor. In a selected session it reports lifecycle
or the scoped status, including `active`, `group-activate`, `group-return`,
`group-replan` and `await-direction`, with `expected`, operation, plan,
items, selected evidence, Group selection and affordances. The Coordinator
binds current assignment and independent role results before apply. Context
grants no mutation, document approval or commit. Shipped default Markdown
handoff holds before start or file creation because both endpoints are absent.

Before start, qualification keeps exact raw requirement-source pins. On
in-session re-entry, it compares the complete extracted criterion/part basis
with the approved coverage basis while retaining original provenance and report
targets. Non-affecting edits outside that basis do not force another assessment;
real requirement, authority, plan, review or execution-definition changes retain
their stop or reassessment route. A handoff boundary uses native selected
artifact evidence when declared, and otherwise the previously verified ordinary
checkpoint metadata with current session/attempt and exact-byte checks.

The [shared execution helpers](../../plugins/aquarium/references/adaptive-execution.md#shared-acceptance-and-capability-lookup)
are Python functions. Give `handler_acceptance()` the approved assessment basis
and the original assignments for the verified candidate. It checks the reports,
acceptance and grant, then returns the attributed evidence with an empty effects
list. `capability_skills()` resolves skill names for the current Action. A due
technical review requires a supported route or an explicit `waived` or
`not-required` selection. Each skill still owns its admission. These functions
add no CLI operation.

`target.procedure_plan.due_operations` maps retained placement IDs to distinct
operation names. The supported names are `goal-evaluator`, `task-commit`,
`technical-review`, `release-qa` and `document-update`. A key must name a
Coordinator Action or an Action with admitted role slots. Commit, technical
review and Release QA require Coordinator ownership. Document update requires
an Executor delivery slot. A Coordinator Action
exposes `active_operation`, `phase_skills` and `current_evidence` at the top
level of its existing `coordinator-owned` context. A worker gets the definition
and evidence in `target.active_operation` and `target.current_evidence`, with
due names in `procedure.phase_skills`.

`qualification.current_action_checkpoint.originals` carries the Coordinator's
ordinary checkpoint records for the selected `{source, artifact}` pairs.
`source` carries `session_id`, `placement`, `attempt_id`, `item_id`,
`value_digest`, `producer`, `work`, `target` and `scope`. Its `work` keys are
`repository`, `workflow_owner`, `epic` and `task`. The `artifact` keys are
`path`, `media_type`, `sha256` and `bytes`. `qualification.selected_originals`
can supply the same identity with `mode` and, for `body`, the complete UTF-8
`body`.

An external read requires one exact matching entry in both
`authority.external_evidence` and the approved checkpoint's
`external_evidence`. The entry carries `approval_reference`, `source`,
`artifact`, `modes`, `root` (`path`, `device`, `inode`) and `consumer`
(`session_id`, `placement`, `attempt_id`, `scope`). A body uses the original's
`safe_capture`, which binds the root, artifact, producer and file `uid`,
`mode` and `links`. A reference requires `readable_by` to match the consumer.
An original tagged with `support_for` uses the same consumer identity for
non-author facts from its own Action. See the
[current-Action contract](../../plugins/aquarium/references/adaptive-execution.md#opted-in-current-actions).

The checkpoint carries the issued `assignment` for ordinary originals used
in failure, assessment availability or factual support. For a referenced
assignment, provide the exact `reference` and captured UTF-8 `body`. An
`affected-epic` assessment needs typed rows covering the assigned criteria
and applicability for the current candidate and producer. If supplied,
`unknown_impact` must be false. Pin checkpoint applicability to the report's
`report_sha256`. For an opted-in SO original at a later revision, the current
role evidence's `support_originals` maps the selector to the issued
`assignment` and `applicability`. That proof carries `status: preserved`,
`before_revision`, `current_revision`, `target` and the canonical
`report_sha256`. When an SO report relies on pinned producer proof, include
the original settled `role_reservation` in the same selector's
`support_originals` entry. This also applies at the current revision. The
handoff rechecks assignment, full actor identity, original report and settlement.

The approved `procedure_plan.manual_rework` map binds the semantic
`task-implement`, `task-correct` and `task-plan` placements. The checkpoint's
`rework` entry carries the original failure's `source`, its `settlement` and
the exact `plan_change` from Coordinator authority. Settlement binds the
original operation and source to observed execution and descendant settlement.
Current eligibility uses fresh guidance and the complete typed artifact on
the active failure Action. Selected candidate and assessment states must
agree with the original failure. For historical intake, supply the predecessor
`observation`, the native `transition` result and a separate
`successor_observation`. The result appears in `current_evidence.rework`.
`check-state=not-designed-not-run` is diagnostic and grants no check credit.

Optional `qualification.applied_source_recovery` reconciles already applied,
exactly approved source edits or deletion before the next due assessment exists.
It uses pinned capture/Git originals, actual approval and the current ordinary
checkpoint. Only a running session with a valid current native attempt can return
its existing mapped Executor/Evaluator dispatch or Coordinator ownership. Original criteria,
coverage, selected reviews and grants remain unchanged. Dispatched
`target.applied_source_context` includes readable original references and the
existing approval evidence; the helper supplies no new effect or acceptance.
Design and Diagnosis remain user-only. Other families retain their applicable
source-edit delegation, separate from final user acceptance.

For successive separately approved edits, the same recovery input accepts ordered
`changes` entries, each with its actual `proposal` and `approval`, in place of the
single pair. Each recovered original starts at its original pin. Successive
approved images of every target must connect to its current last postimage or
absence. Targets omitted from later changes remain checked. Each step retains
the family's approval authority. Dispatched source context
preserves the ordered approvals and a derived last-image target map; original
requirements and grants do not change.

Optional `qualification.finalization_recovery` remains the separate settled path:
it reconciles approved source edits or deletion using exact original bytes, the
current affected Evaluator assessment and selected native evidence. Both inputs
cannot be supplied together.
Its `finalization-resolved` response has no dispatch and preserves current authority
and pending operations; it establishes no achievement. The execution contract
defines the exact recovery inputs, chain-wide current assessment coverage and checks.

The [execution contract](../../plugins/aquarium/references/adaptive-execution.md)
owns invocation mappings, actual independent assessment/bootstrap import, due
Task leaf loading, plan artifact verification, same-operation retrieval and
commit-success/finalization recovery. Original source coverage and applicable
review/acceptance/grants remain ordinary workflow responsibilities.

## Herdr operation handles

The [shared supervision contract](../../plugins/aquarium/references/herdr-supervision.md#shared-runtime-selection-and-operation-handles)
defines single-runtime **`herdr-core` (`hc`)** selection, delivery, recovery,
and cleanup (`ADR-0019`, partially superseding `ADR-0012` dual-runtime
selection; legacy `herdr-tui`, `dev-herdr`, omitted-adapter Herdr claims, and
`{herdr_session, pane}` handles fail closed). Herdr Review and handler
checkpoints record the verified `herdr-core` handle. Standalone Repeat uses that
binding. Squad Channel participants and linked review checkpoints require
`adapter: "herdr-core"`.

The Channel participant `runtime` is `{adapter, public_handle,
runtime_session, address}` with exactly those four keys, `adapter:
"herdr-core"`, and `address: {endpoint, terminal, occupant}`. Role identity,
reservation, Writer-fence, and producer evidence use the flat projection for
`route: "herdr"`.

| Channel field | `herdr-core` projection |
| --- | --- |
| `adapter` | Required `adapter: "herdr-core"` (omitted or `"herdr-tui"` fails closed) |
| `public_handle` | `public_handle` |
| `runtime_session` | `runtime_session` |
| `address` | `{endpoint, terminal, occupant}` becomes flat `endpoint`, `terminal`, `occupant` |

`HERDR_FIELDS` in `adaptive_channel.py` retains `"herdr_session"` and `"pane"`
strictly as forbidden legacy keys so contaminated `native` actors and legacy
Herdr payloads fail closed. For re-entry, `retained_assessment_actor_keys`
requires explicit `adapter: "herdr-core"`, `endpoint`, and `occupant` (it may
omit `terminal`). The observed route can be in `route` or `execution.route`;
both must agree when supplied.

Reservation, Writer-fence, and producer evidence must match the complete
recorded identity. Deduplication and author separation compare
`public_handle` and `runtime_session` across routes. Scope the native occupant
key to `("herdr-core", endpoint, occupant)` and check concurrent seat
collisions on `("herdr-core", endpoint, terminal)`.

For standalone and handler reviews, `public_handle` identifies the reviewer in
the original operation evidence and `runtime_session` identifies the reviewer
instance, including across Repeat turns. The verified `core.id` from
`server.status` is the canonical `endpoint` in standalone, Repeat and handler
evidence and in Core Channel records. Resolve any session alias
(including `HC_SESSION` or the default session) to that ID before persisting or
comparing records. Keep raw socket paths and routing aliases in private native
routing context under the [evidence residency contract](../../plugins/aquarium/references/evidence-residency.md).

The Core `terminal` is the launch receipt's returned `address`. Pin the receipt
and live occupant evidence. Before reading recovery output and again before
admission, verify the original daemon through non-starting checks and match a
fresh `hc get --json` on the pinned endpoint to `address`, `argv`, canonical
`cwd`, `created_ms`, program `pid`, and `program_started_ms`. Prompting and
Repeat reuse require `state: "live"`. Receipt-proven `finished` permits
readback and admission of the original complete report. Corroborate the agent
and cwd through native foreground evidence when available. Hold if the original
occupant cannot be established. A terminal name alone is a recovery lead.

Persist Core `occupant` as a stable key for the verified program instance. Use
a native instance ID if Core exposes one for that program. Otherwise derive
the key from the pinned `terminal`, `created_ms`, `pid`, and
`program_started_ms`. Channel, reservation, Writer-fence, and producer records
for the same live instance must carry the identical `occupant` value.

### Non-starting Core endpoint probe (`probe_herdr_core.py`)

Run `python3 -I -S -B <plugin-root>/shared/probe_herdr_core.py` (stdlib-only,
zero subprocesses or daemon starts) to verify an already-running local
`herdr-core` (`hc`) endpoint on macOS/Unix. Flags: mutually exclusive
`--socket <path>` or `--session <name>`, repeatable `--require-method <name>`
(extending the default 9-method set: `hello`, `server.status`, `terminal.run`,
`terminal.get`, `terminal.send`, `terminal.wait`, `terminal.read`,
`terminal.kill`, `terminal.rm`), `--expected-core-id <id>`,
`--expected-pid <pid>`, and bounded finite `--timeout <seconds>` (default
`3.0`, max `30.0`).

Resolution follows native `hc` 5-level precedence: `--socket` > `--session` >
`HC_SOCKET` > `HC_SESSION` > implicit `"default"`. Session names reject empty
values, `..`, NUL, control characters, and `./\:*?"<>|`. For non-explicit
targets (`--session`, `HC_SESSION`, `"default"`), a non-empty `socket` in
`${XDG_CONFIG_HOME:-~/.config}/herdr-core/config.toml` fails closed with
`unavailable` / `config_socket_override` (unreadable or unparseable configs fail
closed with `config_unreadable`), and non-empty `XDG_RUNTIME_DIR` fails closed
with `unavailable` / `xdg_runtime_dir_ambiguous`. `HC_TERMINAL_SOCKET` never
overrides `--socket`, `--session`, `HC_SOCKET`, or `HC_SESSION`; when resolving
implicit `"default"` and its normalized real path differs from the default
socket, the probe fails closed with `mismatch` / `terminal_socket_ambiguity`.

Output conforms to `aquarium.herdr-core-probe/v1` (`schema`, `status` in
`ready|unavailable|incompatible|mismatch|invalid_arguments`, `reason` on
non-ready outcomes only, `socket_source`, `core_id`, `core_name`, `pid`,
`version`, `generation`, `methods_verified`, `missing_methods`, `live`,
`finished`, `uptime_ms`, and `caller_context` booleans `herdr_env_enabled`,
`tui_identity_claim_present`, `hc_terminal_id_present`,
`hc_terminal_socket_present`, `hc_terminal_socket_matches_resolved`). Raw socket
paths and raw environment values are omitted from stdout. Exit codes: `0` ready
and continuity matched; `1` unavailable, incompatible, or mismatch; `2`
invalid CLI arguments.

### Dual-name planning and non-focus UI adoption (`herdr_core_pane.py`)

Run `python3 -I -S -B <plugin-root>/shared/herdr_core_pane.py` (stdlib-only,
`RETAINED` across Wave 4B alongside `probe_herdr_core.py`, never auto-starting
`hc`, never invoking focus commands, and never emitting raw socket paths) to
plan and adopt `herdr-core` agent panes under `ADR-0019`:

- `normalize --role <rev|ee|te|to|so|co|ex|tether> --id <token> [--seat <seat>] [--owner tether]`:
  maps valid identifiers deterministically onto lowercase ASCII `core_slug`
  (`^c-(rev|ee|te|to|so|co|ex|tether)-[a-z0-9_-]{1,28}$`, `<= 32` chars) and
  `ui_title` (`[C] <role>-<suffix>` for top-level panes; `c-rev-<suffix>-<seat>`
  for `--parent` specialist children), always emitting `subagent_pane=1` plus
  `owner=tether` when `--owner tether` is supplied.
- `plan-spawn --role <role> --id <token> --cwd <abs-path> [--seat <seat> --parent <terminal>] [--owner tether] [--session <name> | --socket <path>]`:
  validates readiness via `probe_herdr_core.py`, emits deterministic `hc_argv`
  (`hc run --bg --json`, `--no-parent` or `--parent`, `--no-notify`, `--name`,
  `--cwd`, `--label`), adds `herdr.space` and `herdr.tab` (`tb<32-hex>`) labels
  only for top-level `"default"`-session spawns matching a local `Herdr.app`
  Space (`ui_adoption_mode: "herdr_app_space_tab"` vs. `"headless_noop"`), and
  reports path-free `endpoint_pin_required` and `endpoint_env_key` (`HC_SESSION`
  or `HC_SOCKET`) so callers pin the spawned `hc` subprocess to match the probed
  endpoint.
- `adopt-ui --terminal <id-or-slug> --ui-title <title> [--tab-id <id>] [--session <name> | --socket <path>] [--retries <1..20>] [--retry-delay <0..5>]`:
  performs bounded `herdr-app ls` lookup retries against local Spaces
  (`machine == null`) on the `"default"` session only, then one non-focus
  `herdr-app do tab.rename` and, when a pane ID is present, one `pane.rename`
  (returning `rename_failed` with exit `1` immediately on rename failure); on
  non-`"default"` endpoints, absent/unreachable `herdr-app`, or un-adopted
  terminals after retries, returns `status: "headless_noop"` with exit `0`.

Output conforms to `aquarium.herdr-core-pane/v1`. Exit codes: `0` success or
`headless_noop`; `1` precondition, probe, or rename failure; `2` invalid CLI
arguments or grammar.

Legacy pre-envelope `fec27ba` standalone `herdr-tui` Repeat records fail closed
under the
[Repeat continuity contract](../../plugins/aquarium/references/herdr-review-repeat.md#prior-binding-continuity-and-closed-pane-recovery)
and require a fresh `$aquarium:herdr-review` on `herdr-core`.

Epic Squad applies the shared selector to explicitly profiled Herdr roles.
Omitted profiles run natively. Keep the original `herdr-core` transport through
recovery. `Release Evaluator` and `Release Executor` remain valid shared
descriptors, and ordinary Release Handler roles remain native.

### Read-only CodeGraph probe (`probe_codegraph.py`)

Run `python3 -I -S -B <plugin-root>/shared/probe_codegraph.py` (stdlib-only,
`RETAINED` across Wave 4B) to inspect optional `codegraph` CLI, four-host MCP
registration, forbidden install markers, and repository `.codegraph/` readiness
without executing `codegraph install`, `init`, `index`, or `sync`. Flags:
`--repository <path>`, `--host agy|claude|codex|zcode`, and bounded finite
`--timeout <seconds>` (default `5.0`, max `30.0`). Every subprocess sets
`DO_NOT_TRACK=1` and `CODEGRAPH_TELEMETRY=0`.

- `cli`: neutral `cwd="/"` `codegraph version` probe (`observed`,
  `not_installed`, or degraded error state without raw stderr/exceptions).
- `mcp`: reads host config (`agy` `mcp_config.json`, `claude` `.claude.json`,
  `codex` `config.toml`, `zcode` `cli/config.json`) with lexical `os.lstat()`
  symlink rejection on each path component strictly beneath `base_dir` (the
  configured host/config/repo root; `base_dir` and ancestors above it are
  outside the lexical walk) and requires
  `args == ["serve", "--mcp", "--no-telemetry"]` plus `env.DO_NOT_TRACK == "1"`
  (degrading missing/wrong opt-out as `telemetry_not_disabled` and altered args
  containing `--no-telemetry` as `unexpected_mcp_args`).
- `install_markers`: read-only scan of `AGENTS.md`, `CLAUDE.md`, and `GEMINI.md`
  for forbidden `<!-- CODEGRAPH_START -->` blocks.
- `repository`: when `--repository` is supplied, checks `.codegraph/` with
  `os.lstat()`, verifies non-negated root `.gitignore` coverage via
  `git check-ignore -v --no-index .codegraph` and zero tracked files via
  `git ls-files`, and parses `codegraph status --json` strictly
  (`type(initialized) is bool`, `pendingChanges`, `rebuildInProgress`,
  `worktreeMismatch`, `index.reindexRecommended`, `index.filesNeedingReindex`,
  `index.filesWithParseErrors`, `index.builtWithVersion`).

Output conforms to `aquarium.codegraph-probe/v1` (`schema`, `status` in
`ready|absent|degraded|invalid_arguments`, `cli`, `mcp`, `install_markers`,
`repository`). Exit codes: `0` completed report; `2` invalid CLI arguments.

## Standalone role commands

Run [`adaptive_roles.py`](../../plugins/aquarium/shared/adaptive_roles.py) with
`prepare-role-dispatch`, `reserve`, `intake` or `settle`.

```text
python3 -I <plugin-root>/tools/aquarium-python/runtime.py run shared/adaptive_roles.py <command>
python3 -I -S -B <plugin-root>/shared/adaptive_roles.py <command>
```

The installed helper runner checks its Python environment before invoking the
command. Use that runner for `prepare-role-dispatch`. The direct invocation
of the other three commands uses the Python standard library and works
without PyYAML or `jsonschema`. The helper reads one JSON object from stdin
and writes one to stdout. It requires no Podway executable, roots, admitted
entrypoint or health check.

| Command | Top-level input | Success result |
| --- | --- | --- |
| `prepare-role-dispatch` | `assignment`, `operation`, `issued_assignment` | Exact `request` and captured `issued_assignment` for the native Handler Task investigation |
| `reserve` | `assignment`, `context`, `instance`, `request` | `reserved` with `reservation`, or `recover-original` with the unchanged pending reservation |
| `intake` | `reservation`, `original`, optional `selection` | `intaken` with the reservation and complete original |
| `settle` | `reservation`, `observation` | `settled` with the original reservation and observed settlement |

An evaluated request exits 0. A refusal or missing proof returns `held` with
a `reason` and the existing `pending_operations` or `reservation`. An
unsupported command, malformed JSON or invalid input shape exits 2 with
`status: invalid-input`, `message` and `details`. A failure to select the
installed Python environment uses the
[runner's own result contract](../../plugins/aquarium/references/python-runtime.md).

### Prepare a native investigation request

Save the current `task-investigate` Task Operator assignment as a regular
file inside its worktree. Supply the file's exact UTF-8 text in
`issued_assignment.body` and pin it with `path`, `bytes` and `sha256` in
`issued_assignment.reference`. The helper reads the pinned file with the
contained path rules. It refuses external paths, Git metadata, symlinks and
bytes that differ from the capture. `operation` names the original role
operation. Reserve the returned request and send its `bytes` unchanged. The
returned issued reference includes `investigation_protocol` with the value
`aquarium.task-investigation-reference/v1`. Keep it in the request, intake
capture and report reference. See the
[mapped Handler role contract](../../plugins/aquarium/references/epic-orchestration.md#mapped-handler-roles-and-evidence)
for selection and later author readback.

The rendered read-only investigation instructions require leaving
`changed_artifacts` empty and leaving `outputs` empty when no files were
created; any file actually created must be reported in `outputs` with `path`
and the investigator's own `creator` (public handle) for corroborated
disposition at settlement. They direct investigators to cite pre-existing
sources in top-level `evidence` and `results[].evidence` as readable strings
without a leading `/` or citation-only objects with `reference` or `id` and no
`path` key, and to record verified byte or SHA-256 facts in `results[].fact`.
`path` objects and leading-`/` strings in `evidence` or `outputs` remain output
inventory entries at `settle`, preserving `creator` provenance, output path
checks and observed disposition alongside independent verification of worker
filesystem effects.

At `task-team`, current evidence includes `investigation_author_proof` only when
the selected investigator original has a versioned `assignment` reference,
a `native_completion` pin and a verified `role_reservation`. Carry that proof in
the native-recorded Task delivery
under `work_authors.investigation_proofs[public_handle]`. It carries the
selected `source` and `artifact`, the source `attempt_number`, the
`team_attempt_id`, the `native_completion` pin and the settled reservation.
It also carries `investigation_protocol` from the original report.
Task-null Validation reads the bare pin in
`work_authors.reports` from the accepted delivery and requires the matching
proof for a versioned reference. It looks up the original investigation
completion and rechecks settlement against the captured assignment and raw
report. Earlier unversioned full-reference reports keep their accepted
delivery provenance without a read of the issued file.

### Reserve an instance

Supply the current `dispatch` or an entry in `dispatches`, its native
`procedure` status and the open `pending_operations` list. Set
`observation_basis` to `fresh-observe` or `first-success` after verifying
the observation. An exact duplicate returns the pending reservation for
recovery. Keep that reservation open while its original operation is unsettled.

The packaged Squad execution context carries both v3 checkpoint Channel
fields through the current Action and successors. Channel-activated callers
pass `native.squad_channel.invocation` into
`reserve()` as `context.channel_invocation`. A new Herdr reservation with
`contract: channel` also takes `context.channel_delivery = {channel, handle}`.
The Channel must be open and its active handle must match the actual instance.
The reservation pins `{invocation_id, channel_id, installation, actor, from}`
as `channel_delivery`. For an approved embedded Herdr Review Brief, put its
`linked_review` record in both `assignment.target` and `context.channel_delivery`.
The two records must match. Include `operation`, the exact native `target`,
`expected_children`, `route: herdr`, the positive `ordinal`, native `session`
and `attempt`, and the full review `scope`. Scope carries the assignment's
repository, workflow owner, Epic and Task in `work`, plus its current
`candidate` and `goal_revision`. Reserve and intake check the binding against
the issued assignment and its Action. Native and retained callers omit
`channel_delivery`. An existing reservation keeps its delivery route through
recovery, including when the Channel has since closed.

The instance claim carries `expected`, `observation`, `original_operation`
and, for eligible reuse, `eligible_successor`. The observation establishes
initialization, readiness and actual identity. An identity has `route`
(`native` or `herdr`), `public_handle` and `runtime_session`. Herdr reservation
and producer evidence use the complete [flat projection](#herdr-operation-handles).
For an independent seat, `context.original_authors` must cover each declared
author handle with one consistent identity. Repeated observations of the same
identity are valid.

A slotted Writer uses the projected `authority.writer_grant` and the plan
selected separately in `target.plan` or `target.squad.plan`. For a retained
Writer, pass the Coordinator's separately verified active grant in
`context.authority.writer_grants`, for both a provisional dispatch and an
already-issued exact dispatch. A retained grant carries the following fields.

| Fields | Value |
| --- | --- |
| `active`, `source`, `decision`, `reference` | `true`, `coordinator`, `approved` and the original grant reference |
| `workflow_session`, `revision`, `node`, `attempt` | The observed native frame |
| `selector`, `assignment_scope`, `work_scope` | The retained dispatch checkpoint, its assignment scope and its correlated role work scope |
| `public_handle`, `runtime_session`, Herdr identity fields | The actual selected instance. The Herdr Writer fence uses the complete [flat projection](#herdr-operation-handles). |
| `plan`, `paths`, `before` for a correction | The approved plan and exact write paths. The correction's `before` matches the assigned candidate. |
| `authority`, `scope` | The complete issued assignment authority and exact `target.writer_scope` |

For a provisional dispatch, the verified grant supplies the issued
`allowed`, `excluded` and `writer_scope`; all other assignment fields must
match the dispatch. A second active grant or a pending Writer holds admission.

### Reserve a native batch

The flat request examples below describe retained original-release role receipts.
Active v3 mutation uses the scoped stdin schemas and `apply` above.

Keep the operation `reference` and exact UTF-8 request string in `bytes`,
including whitespace and entry order. For a fenced mutation supply
`command`, `idempotency_key`, `fences` and `response_mode`. For the two
batch routes also supply the actual `argv`. Include generation 2, JSON
output and the assignment's exact absolute worktree. Set `response_mode`
to `plain` or use `successor-observation` with `--with-observation`.
The batch key and native identity fences go on stdin.

```text
podway --contract-generation 2 --json --worktree /repo record --stdin --with-observation
podway --contract-generation 2 --json --worktree /repo goal assess-criteria --stdin
```

For `item.record_many`, take the workspace UUID from `context.workspace.uuid`
or the concrete observation templates. Use the session and attempt from the
same observation. Each of the 1–128 unique operations uses an
`active_items[].revision` and carries either a typed `record` matching that
item's observed type or `clear: true`. The valid record types are `confirm`,
`text`, `choice`, `integer`, `list`, `artifact` and `check_result`.
When using the literal check-result template, the wrapper's `fences` may
also carry its `item_revision`. Keep the template's item, operation ID and
operation digest. In stdin, item revisions belong in the operation rows.

```json
{
  "schema": "podway.item-record-many-input/v1",
  "workspace_uuid": "00000000-0000-4000-8000-000000000001",
  "session_id": "00000000-0000-4000-8000-000000000002",
  "session_revision": 19,
  "attempt_id": "00000000-0000-4000-8000-000000000003",
  "idempotency_key": "record-summary-19",
  "operations": [
    {"item_id": "summary", "expected_item_revision": 1, "record": {"type": "text", "value": "Observed failure."}},
    {"item_id": "draft", "expected_item_revision": 2, "clear": true}
  ]
}
```

Derive `goal.assess_criteria` from the current single-criterion
`goal.assess_criterion` template and the unassessed
`guidance.goal.criteria` rows. Include the goal revision in the wrapper
fences and stdin. Supply 1–16 unique assessments with a reason and status
`satisfied`, `unsatisfied` or `not_applicable`. A batch can carry an
optional `actor` and at most four distinct citations per criterion across
`evidence` and `items`. Cite resolved reference nodes or recorded
decision-local items. Submit `not_applicable` rows in their own batch with
no citations. Both stdin schemas reject unknown fields and explicit nulls
in optional fields.

```json
{
  "schema": "podway.criterion-assessment-many-input/v1",
  "workspace_uuid": "00000000-0000-4000-8000-000000000001",
  "session_id": "00000000-0000-4000-8000-000000000002",
  "session_revision": 20,
  "attempt_id": "00000000-0000-4000-8000-000000000004",
  "goal_revision": 1,
  "idempotency_key": "assess-intake-20",
  "assessments": [
    {"criterion_id": "complete-intake", "status": "unsatisfied", "reason": "The original output is missing."}
  ]
}
```

### Intake the original report

Supply `status: complete`, `mode`, `media_type`, the full UTF-8
`body`, actual `instance`, original `request` and `receipt` with the matching
operation `reference`. Keep any caller `summary` separate. A JSON report
includes its issued assignment or a reference to it. For the reference form,
provide `issued_assignment: {reference, body}` with the captured assignment
bytes. For Markdown, provide the attributed `assignment` alongside the body.

For a Channel reservation, add `original.channel_observation` with `channel`,
`messages_observation`, `seq`, `body_readback`, `assignment_evidence` and
`decision`. Intake checks the complete message, the reservation binding and a
`final-result` decision. A replay must match the original `channel_id`, `from`,
`seq`, `body` and decision. Role intake requires a running Action. The Channel
may be open or closed. Successful Channel intake returns `intake_evidence`
for the ack planner.
For linked review, also supply `review_children` and, when established,
`review_recovery`. A missing child holds intake with
`review_recovery.state: pending` and retains the original body and sequence.
An established unrecoverable gap returns `review_recovery.state: unavailable`.

The native read-only `task-investigate` Task Operator can omit `work`,
`target`, `procedure` and `authority` when the report repeats the published
assignment reference and intake can verify the captured issued bytes. Any
supplied field must match the issued value. Investigation reports must
have an empty `changed_artifacts` array. Keep the raw report and pass its
settled `role_reservation` with the selected original evidence. The Task
delivery's author inventory uses the bare report pin. Retain the issued
assignment bytes in the settled reservation for later author readback.
Other roles and inline reports keep their existing field requirements.

When a JSON report's `native` record omits any required actor field, or the
body is Markdown, supply `original.producer_proof` with these four fields.

| Field | Value |
| --- | --- |
| `instance` | The complete observed producer identity |
| `operation` | The reserved request's `reference` |
| `report` | `{bytes, sha256}` for the complete report body |
| `observation` | `{path, bytes, sha256}` for the verified actor and report readback |

The caller verifies that the readback attributes those exact report bytes to
the actor and operation. Any actor data present in the report must agree. For
a selected artifact, supply `selection: {source, artifact, consumer, mode}`
and copy the same fields into `original`. Reference mode still carries the
complete verified body. The native value digest identifies the selected value,
and the artifact SHA-256 identifies the body bytes.

Assessments retain the original global verdict and criterion rows alongside the
judgment for the issued checkpoint. A global `pass` requires a passing checkpoint
and original rows that are met or justifiably inapplicable. An original unmet row
requires `rework`. If the only global gaps are unverified rows, use `evidence-needed`.

Use the issued `assignment_scope` as the phase of `checkpoint_assessment`.
The checkpoint covers exactly the criterion and part IDs in `success_criteria`.
An unsplit row has part ID `whole`. Compound summaries must agree with their
parts. Each scoped negative must have the same state in the original row.

| `checkpoint_result` | Checkpoint `state` | Required scoped rows |
| --- | --- | --- |
| `pass` | `met` | Every row is met or justifiably inapplicable. |
| `fail` | `unmet` | At least one unmet row. Other rows may be unverified. |
| `inconclusive` | `unverified` | At least one unverified row. Other rows may be unmet. |

For a nonmember report without `checkpoint_assessment`, the issued original rows
supply the due states. A passing checkpoint in this form requires a global pass.

For any checkpoint result, an original negative whose scoped row is met or
justifiably inapplicable needs a readable `applicability` or `reason` on that
original part. The same rule applies to a separate original row whose criterion
ID starts with `global-remaining::`. The ID after the prefix and the original part
ID must identify the same issued criterion and part.

| Issued scope | Basis for retaining a global gap beside a positive scoped row |
| --- | --- |
| Task or Epic plan | The original explanation can identify implementation that remains due. |
| Member `task-result`, `epic-contribution`, `affected-result` or `affected-epic` | The original explanation accompanies an issued `member_scope` `later` or `gates` entry for the same criterion and part. The report can explain the obligation in its own words. |
| Nonmember integration or affected assessment, and other issued nonmember Evaluator scopes | The original part explains why the gap remains outside this checkpoint. The rule applies to Evaluator assessments and to Task Operator handoffs in their admitted assessment scopes. |

Intake retains the complete attributed report. Criterion settlement, Task or
Epic closeout, and acceptance each follow their own workflow decisions.

Squad Validation accepts an optional, source-pinned
[`procedure_plan.validation_scope`](../../plugins/aquarium/references/epic-squad-execution.md#validation-phase-scope).
Preparation retains the exact scope with the original requirements. An
affirmative mapped part needs the same issued scope and due clause evidence
from the independent checkpoint, including when the global part is already met.
Pre-acceptance closeout readiness leaves actual user acceptance pending. The
final commit handoff requires the exact user decision and the matching
unconsumed conditional-closeout grant.

A `candidate-state: no-candidate` result must name the reserved request's
`reference` in `original_operation`.

### Settle the original operation

Supply the completed intake and an observation with
`basis: current-observation`, the actual `instance`, the exact `request`,
`ready: true` and an `operation` with the matching `reference` and
`settled: true`. Include `modifying_descendants` and `outputs` arrays, even
when empty. Descendant rows carry `reference` and `settled`. A failed native
operation holds settlement for a published investigation reference.

For a Channel reservation, supply `channel_handling = {channel, operation,
observation, decision}`. The helper revalidates intake and the original ack,
including an ack confirmed by readback. Settlement requires the original
`final-result` decision, including for `alreadyHandled`. The ack must carry the
same `intake_evidence` returned by the complete role intake. Handling a support
request, question, relay request or stale message keeps the role reservation open.

Record output ownership in original evidence or output rows. Use
`{path, creator}` for an owned output and include `sha256` and `bytes` for
borrowed evidence. A contained repository-relative path matches its absolute
spelling. The helper compares them lexically and preserves the original
strings, creator and byte pins. A disposition is required for every owned
output and for any borrowed output with `creator_settled: false` or
`consumers_settled: false`. For borrowed evidence, keep the original byte pins
and record creator and consumer settlement with `disposition: retained`, plus
`consumer`, `reason` and `retention_end`. See the
[role disposition rules](../../plugins/aquarium/references/workflow-roles.md#placement-role-slots).

The caller verifies observation provenance, completeness and freshness and
retains the reservation in the existing orchestration records. The commands
compare the supplied data in memory. The existing owners read evidence files,
persist records, dispatch requests, transfer authority and advance the workflow.

## Standalone Channel commands

Run [`adaptive_channel.py`](../../plugins/aquarium/shared/adaptive_channel.py)
through the Aquarium Python runner or directly with the standard library.

```text
python3 -I <plugin-root>/tools/aquarium-python/runtime.py run shared/adaptive_channel.py <command>
python3 -I -S -B <plugin-root>/shared/adaptive_channel.py <command>
```

The commands read one JSON object and write one JSON line. They validate
supplied evidence and construct call descriptors without executing native
tools. The caller verifies provenance and freshness, retains the state, and
executes a descriptor under the applicable communication authority.

| Command | Top-level input | Result |
| --- | --- | --- |
| `plan` | `invocation`, `channel`, `pending`, `admission`, `request` | A decision or one native operation intent |
| `observe` | `invocation`, `channel`, `pending`, `observation` | The decision from an original response or linked recovery readback |
| `correlate-sender` | `channel`, `reservation`, `receipt` | `{status, reason}`, with `matched`, `stale` or `held` |
| `inspect-upstream` | `channel`, `reservation`, `messages_observation`, `seq`, `body_readback`, `assignment_evidence` | Correlation with the observed receipt, message and readback, plus `intake_evidence` for a matched report outside a session |
| `plan-participant-post` | `invocation`, `channel`, `participant`, `pending`, `admission`, `request` | Participant post or recovery read intent, or a held decision |
| `observe-participant-post` | `invocation`, `channel`, `participant`, `pending`, `observation` | Post outcome with actual receipt and duplicate status when known |
| `inspect-review-children` | `review`, `children`, optional `recovery` | `{status, missing}`, with `complete`, `pending` or `unavailable` |

`plan` and `observe` return `{status, reason, invocation, channel, pending,
operation, native}`. Only an `intent` carries a new `operation`. `native`
carries the original observation, including diagnostics and any transport
error. Other statuses are `omitted`, `ready`, `held`, `recover-original`,
`blocked`, `messages`, `timed-out`, `acknowledged` and `closed`.

The existing `aquarium.orchestration-checkpoint/v3` carries
`native.squad_channel = {invocation, channel}`. `invocation` is
`{id, contract, history, disposition}`. The contract is `channel` or
`retained`, history is `never-created`, `retained` or `unknown`, and
disposition is `active`, `stopped-resumable` or `terminal`. `channel` is
null until confirmed, then carries `{invocation_id, id, name, main,
installation, actor, state, participants}`. `id` is the native Channel UUID.
State is `open`, `missing` or `closed`. An exact `CHN_NOT_FOUND` refusal
marks an open UUID `missing` and holds it for `channel_show` on that UUID.
A matching open readback restores readiness. `CHN_CLOSED` on the tracked
UUID records `closed` and blocks Herdr readiness. Both refusals preserve
the UUID and its bindings.
Participants are keyed by exact handle and carry `{role, runtime, status}`
with `active` or `removed` status. The `herdr-core` runtime is `{adapter:
"herdr-core", public_handle, runtime_session, address: {endpoint, terminal,
occupant}}` under the same [runtime envelope](#herdr-operation-handles). Legacy
`"herdr-tui"` and omitted-adapter Herdr envelopes fail closed (`ADR-0019`). The
main row and rows without verified runtime evidence use null runtime. The caller
carries the same checkpoint through successor and resume in
`qualification.current_action_checkpoint`.

`native.squad_channel_pending` holds only an unresolved call, shaped
`{kind: "sorage-channel", operation}`. Supply null `pending` when no call
is outstanding. This record belongs to CO. A participant keeps its own
`{kind: "sorage-participant-post", operation}` with its original work
evidence. Keep these Channel fields outside role `pending_operations`.
Keep original results and refusals in checkpoint evidence.

`request` names an `action` and supplies a distinct dispatch `ref` for
each call intent. Add the fields for the selected action.

| Action | Fields |
| --- | --- |
| `ensure` | `route`, `due`, `main`, `continuity` (`current`, `successor` or `resume`), optional `title` |
| `show` | Optional create `recovery: {uuid, identity_evidence}`, where the evidence carries `{uuid, invocation_id, operation_ref, reference}` |
| `bind` | `brief`, `handle`, `runtime`, `evidence` and optional `correlation` (maps display roles to Sorage roles: `Coordinator`/`Commander` -> `main`, rejected by `bind`; `Epic Evaluator`/`Task Evaluator`/`Release Evaluator`/`Initiative Evaluator` -> `judge`; `Task Operator`/`Release Executor`/`Support Operator`/`Epic Coordinator` -> `worker`) |
| `retire` | `handle`, `cause` (`task-team-retired`, `failed-participant-replaced` or `stage-participant-retired`), `settlement` |
| `messages` | Optional `all`, `after`, `from`, `kind`, `limit`, `wait`, `timeout`, `interval` |
| `ack` | Nonempty `items` of verified messages with CO decisions, optional `note` |
| `close` | `settlement` and `roster`, the current original `channel_show` observation |

A proven never-created Channel omits `close` and holds `bind`, `retire`
and `messages` with `channel-not-created`. Uncertain creation stays on the
original recovery path.

For initial binding, `evidence` carries the exact `brief`, actual
`observation` and evidence `reference`. Capture the selected Herdr profile
in `observation.settings.requested`. Reuse requires `correlation` with
`{brief, expected, observation, original_operation, eligible_successor,
result, evidence}` from the same TASK-203 call. For `correlate-sender`,
use the actual role `reservation.instance` and the Sorage receipt's
`{channel_id, from, seq}`. Both UUIDs must be valid. Different valid UUIDs
return `stale` with `channel-mismatch`. `inspect-upstream` also fails closed
with `stale` and `channel-mismatch` when a disjoint Channel UUID observation on
the same installation matches `seq`. The caller retains the full native
message.

Settlement identifies `invocation_id`, `channel_id` and a nonempty
`evidence` list of original references. Retirement also identifies `handle`
and `runtime` and requires true `intake_settled`, `execution_settled`,
`descendants_settled`, `outputs_settled` and `communication_settled`.
Terminal close requires true `producers_settled`, `communication_settled`
and `effects_settled`, plus a matching open roster with no unhandled messages.
If close confirms the UUID is closed with an unhandled backlog, the helper
records `closed` in the Channel state and blocks completion. A later
`close` requires terminal settlement and a current matching closed
`channel_show` with zero unhandled messages. It returns `closed` without
issuing another mutation.

`admission` carries `{authorized, mode, installation, actor, cwd, mcp, cli}`.
Host `mode` is `plan` or `execute`. Each transport has `status` and an
`evidence` reference, and available CLI capability includes its absolute
`executable`. Check actual permissions for the original context. MCP takes
precedence. CLI is available only when the needed MCP capability is absent.
The mode and a release version alone carry no permission.
Reusing a retained Channel or participant requires the same Installation
and actor, including when no call is needed.

A call uses `{ref, invocation_id, installation, actor, cwd, transport, tool,
arguments, argv, subject}`. MCP uses `arguments` including `cwd` and null
`argv`. CLI uses `argv` and the separate working directory. Each CLI
descriptor uses an absolute executable and must match the command rendered
from `tool` and `arguments`, including positional IDs and option values.
The renderer sorts option keys and preserves the order of positional values,
including ack sequences. Reordering JSON keys leaves the command unchanged.
An observation uses `{operation, basis, outcome, envelope, exit_code, rpc_error,
diagnostics, evidence}`. The basis is `original-response`, `same-channel-readback` or
`later-observation`. The outcome is `response`, `denied`, `unknown` or
`not-dispatched`. Use null for inapplicable transport fields. To settle an
uncertain call by show, supply that exact original descriptor in `operation`
and a nested `readback` with the distinct show observation and its
`original_ref`. A later refusal leaves the original call pending.
An `INTERNAL_ERROR` envelope, a process failure without a definitive
response, or an unrecognized failure leaves the exact call pending and
returns `recover-original`. Recognized native refusals settle the observed
call. A coded CLI refusal must carry its expected native exit status.

Wait uses native defaults of 30 seconds on MCP and 60 seconds on CLI, both
with a 2-second interval. An empty success with `meta.timedOut: true` is
`timed-out` with the native page intact.

Evaluation exits 0, including blocked native outcomes. Invalid local input
exits 2 with `{status: "invalid-input", message, details}`. A native Sorage
usage refusal such as invalid kind stays in `native` as CLI exit 2 or MCP
`-32602`. Native coded refusals keep their original envelope and diagnostics.

### Participant posting and lost-call recovery

Supply the observed participant context as
`{handle, installation, actor, cwd, instance, evidence}`. A `post` request adds
`from`, `kind`, `original_operation`, and exactly one of `body` and `bodyFile`
to `action` and `ref`. Use `to` only for a relay request. The optional
`message_ref` maps to native `ref`. Post admission checks the active participant
binding, open Channel and distinct participant actor. With `bodyFile`, supply
`source: {path, cwd, resolved_cwd, resolved_path, body, evidence}` from the
participant's workspace. An original MCP `SOURCE_OUTSIDE_WORKSPACE` response
ends only that post call. The role remains reserved. Retain the original
success and any warnings, including a committed post with a pending body.
Sorage v0.2.0 removes fixed `ack` note, `limit`, `message_ref`, and inline-only body caps; deprecated `artifact.maxBytes` is optional and omitted from fresh config defaults (pre-existing entries accepted and ignored).
If the successful response identifies a committed message whose body differs
from the planned `bodyFile` bytes, the helper clears post pending and returns
`blocked` with reason `body-mismatch`. Retain the actual receipt and duplicate
flag. The altered body is ineligible for intake under the original assignment
evidence, and the committed post must not be retried.

For a pending ack, plan `messages` with `recovery: {original_ref}`. For a
pending participant post, use the same recovery field with action `readback`
in `plan-participant-post`. Give each page a distinct `ref`. The helper sets
`all: true`, omits `from` and accepts omitted or false `wait`. Page with
`after` and `limit` as needed. Send the original descriptor and
`basis: same-channel-readback` to the owner-specific observer, with
`readback: {original_ref, pages}`. Each page carries its descriptor and
original response. The read uses the original UUID, Installation, actor and
working directory. A removed handle can recover its original post using
current read admission. It cannot emit a new post.

Lost post recovery also takes `body_readback` and `post_provenance`.
Provenance carries `{original_ref, invocation_id, installation, actor, cwd,
channel_id, from, seq, evidence}` from the original submission. Matching text
alone does not identify a post. Failed, partial or unverified recovery keeps
the original call pending.

### Message evidence and acknowledgment

Sorage message rows supply `from` and `seq`. Take `channel_id` from the
verified `channel_messages` descriptor. `body_readback` carries
`{channel_id, from, seq, body, body_path, evidence}` and
`assignment_evidence` carries
`{operation_ref, assignment, channel_id, from, seq, sha256, evidence}`.
Use the lowercase hexadecimal SHA-256 of the full UTF-8 message body. Both
intake and ack planning compare the pin with the observed row.
New Sorage v0.2.0+ inline bodies are at most 16,384 UTF-8 bytes with null `body_path`.
Bodies from 16,385 through 65,536 UTF-8 bytes accept either an absolute managed `bodyPath`
(new file-backed writes) or null `body_path` (historical inline rows preserved without repacking).
Above 65,536 UTF-8 bytes, read the managed `bodyPath` without changing it.
Compare the complete readback with the native body. A message with
`bodyPending: true` remains pending for intake, even when its post succeeded.

An ack item supplies `messages_observation`, `body_readback`, `assignment_evidence`
and `decision`.
The decision carries `{kind, assignment, node, attempt, candidate, scope,
original_operation, channel_id, from, seq, evidence}`. Its kind is
`final-result`, `support-request`, `question`, `relay-request` or
`stale-excluded`. With a running Procedure, `node` and `attempt` match its
current native graph node and attempt. With `procedure: null`, as in pre-session
P04 or the non-Podway path, use the issued `checkpoint` for `node` and null
for `attempt`. Match the issued assignment scope and the target selected by
that assignment. An assigned plan or candidate must match exactly even when
the assignment also has a base.

For a final result, supply the completed intake's
`intake_evidence: {status: intaken, channel_id, from, seq, sha256, operation_ref, evidence}`.
The proof identifies the exact message and original operation. For a
pre-session P04 or non-Podway POPT assignment with `procedure: null`, use the
`intake_evidence` returned by `inspect-upstream`. It returns that proof after
matching the sender, complete report body and assignment evidence to the
original operation. Pending, missing and unmatched reports yield no proof.
For a running Action, use the proof from complete role intake. Pending role
intake, including a linked review awaiting child reports, yields no proof.
The CO's handling decision still determines whether the report is a final result.

For a question, supply `turn_end: {ended, from, original_operation, seq, evidence}` from
before the response. For questions and relays, also supply
`effect: {status, original_operation, seq, evidence}` with `completed` or
`declined`. A relay effect includes `target` and completed delivery also
needs `target_ready: true`.

The helper emits actual sequences, deduplicated and sorted. Native ack is
atomic on an unknown sequence. `CHN_MESSAGE_NOT_FOUND` ends the ack call and
leaves the Channel state unchanged. Reads and ack remain available after
close. `note` must be a string without NUL (fixed 8,000-byte cap removed in Sorage `v0.2.0`). For `alreadyHandled` and lost-ack
readback, supply exactly one `first_handling` entry per applicable sequence
with `{decision, evidence}`. Include `note` when the first handling recorded
an earlier value, including null. Readback compares each row's `handleNote`
with that proof's `note`, using the current request note when the proof omits
it. Recovery requires all requested sequences and holds on a mismatch or
conflicting proofs.

### Linked review child readback

Child readback uses `operation`, `target` and `expected_children` from the
bound review, with expected child seats mapped to roles. Child observations carry `{seat, role, handle,
operation, target, status, evidence}` and either the full `report` or a
`native_reference` with `readable: true`. Verify each native handle and
its output under the original review operation. A reused handle or native
reference across seats leaves both seats missing. Unrecoverable gaps carry
`recovery: {state: unavailable, operation, target, missing, evidence}` for
that same review and its missing seats.

## Reusable Procedure preservation

`shared/promote_adaptive_procedure.py offer|apply --repository <worktree>
--input <closeout-json-or-dash> --podway <explicit-binary>` uses the
[ordinary closeout input and exact content consent](../../plugins/aquarium/references/procedure-promotion.md).
`offer` is read-only and returns grouped `preservation-offer` source/binding or
fragment/mapping/representative payloads, proposed diffs and native checks.
`apply` returns `preservation-declined` for an empty accepted subset, or
`promotion-applied` for exact consented content after original accepted commit or
verified no-commit and required native finalization. Optional matching promotion
commit authority produces a task-commit handoff; the helper never stages or
commits. Success returns exit 0; typed input, consent, finalization, path,
prerequisite and native failures return JSON status/message/details and exit 2.
A supplied mismatching/consumed promotion grant returns exit 2
`commit-authority-required` with `details.applied`: consented files already exist
uncommitted, and no commit handoff is produced. Same-proposal recovery preserves
those files and can accept a matching grant. Local recovery material and original
lifecycle remain unchanged.

The guest-only driver adds `seed-development` and `development` for the
[seven-entrypoint case inventory](../../tests/vm/fixtures/adaptive/cases.json).
Its fixed canonical release regressions remain separate. Exact candidate/tools,
public native role/result and selected evidence, original criteria, application
approval and case oracles must pass; helper tests do not establish installed
behavior. The host-submitted managed VM wrapper (`make test-vm-host`) seals
committed (default `SOURCE=committed`) or pre-commit development working-tree
(`SOURCE=worktree`, refused on official release/tool-adoption gates) candidate
artifacts via the host-only `tests/vm/candidate_artifact.py` builder, resolves `$(PYTHON)`
through `Makefile`'s `override PYTHON` rule (`.venv/bin/python` when present in
the working tree or `python3` from `PATH`, requiring the verified repository Python environment on `PATH` for disposable
clones
rather than `PYTHON=<path>` on the Make command line), emits JSON-line stdout
reports and retains per-Job observations in `RUN_DIR/run.json`. Capture the
wrapper process exit separately from GNU Make exit `2`. It passes
the manual operator channel through `<workspace>/operator-parent-context.json`
(`0600`) to `tests/vm/recipes/guest_entry.sh`. See [VM usage](../../tests/vm/README.md)
and [Haepari VM operations](../ops/haepari-vm-verification.md).

## Mulgae adoption host inputs

The named manual host suite requires a released baseline profile, an exact external Mulgae adoption payload and the approved two-file skill from its canonical path or an explicit external source. The host seals `mulgae_adoption` inside `aquarium.vm-host-inputs/v1` with per-file, stable/target profile and Git bundle digests. The guest verifies them before capture or installation. The host's `submit-complete` subcommand rechecks live guest custody and evidence for the original Job and submits the revision-fenced native completion. See the [operator scenario](../../tests/vm/recipes/scenarios/mulgae-adoption.md).

## Version inspection helper

Run `python3 <version-skill-directory>/scripts/inspect_versions.py` for JSON
`aquarium-version-report/v1`; add `--offline` to omit GitHub requests. The
[version skill](../../plugins/aquarium/skills/version/SKILL.md) owns invocation
and presentation. The 19 `components` rows retain `name`, `repository`, `local`, `latest` and `comparison`. Haeryong reads its closed `--json` envelope (`data.binary`, `data.target == "darwin/arm64"`), `stack-diagram` checks installed skill structure (`version_unverifiable` without a frontmatter version field), `codegraph` delegates to `shared/probe_codegraph.py` (`DO_NOT_TRACK=1`, `CODEGRAPH_TELEMETRY=0`) and reads GitHub releases from `colbymchenry/codegraph`, `herdr-core` checks `hc` (preferred) or `herdr-core` `--version` locally and canonical stable Git tags from `herdrdev/herdr-core` (`kind: "tag"`, `no_release`/`no_stable_release` when absent without commit fallback), and herdr-zcode uses hardened PATH `--version --json` and stable GitHub Releases metadata from `irootkernel/herdr-zcode`. `--offline` makes remote status `not_requested`. Rows retain local and remote failure states independently;
invalid CLI arguments exit 2 and a completed report exits 0.

## Tool-adoption auditor helper

Run `python3 -I -B <auditor-script> --repository <repo-root> --tool <podway|mulgae|gaori|sorage|sanho|dolgorae|haepari|haeryong|herdr-zcode> [--mode baseline|post-change] [--base-ref <git-ref>] [--previous-version <semver>] [--previous-global-schema <vN|aquarium-dev-setup-global-inspection.vN>] [--previous-local-schema <vN|aquarium-dev-setup-inspection.vN>]` for JSON schema `aquarium-tool-adoption-audit/v1`. Prefer checkout-local `plugins/aquarium/skills/tool-adoption/scripts/audit_tool_adoption.py` when present and verified; otherwise fall back to `<skill-directory>/scripts/audit_tool_adoption.py`. The helper uses the Python standard library only, imports nothing from the target repository, writes no files or `.pyc` bytecode, and makes no network requests.

A completed report exits `0` with top-level keys `schema_version`, `status` (`"ok"` or `"findings"` when any non-advisory finding exists), `auditor_origin` (`{script_path, kind}`), `tool`, `mode`, `repository`, `ast_constants` (`inspect_tools`, `inspect_global_tools`, `inspect_versions`, `status_contract` extracted via AST over literals, `frozenset({...})`, and `REPOSITORIES` dict unpacking, reporting unrecognized or relocated symbols as `"unknown"`), `roadmap` (`max_epic_number`, `next_epic_id`, `max_task_number`, `next_task_id`, `active_release_dossiers`), `checks`, and `findings`. Invalid arguments, non-Aquarium repositories (missing any of the four host manifests, `docs/roadmap/README.md`, or `inspect_tools.py`), symlink/path escapes, unsupported tools, or UTF-8/Git/I/O failures exit `2` with `{"schema_version": "aquarium-tool-adoption-audit/v1", "error": {"code", "message"}}`.

The `checks` object contains eight objective checks without prose pinning:

1. `four_host_manifest_parity`: verifies all four host manifests exist, carry `name == "aquarium"`, and share one `version`.
2. `agents_md_byte_budget`: checks exact UTF-8 bytes of `AGENTS.md` against the `12,288`-byte ceiling.
3. `skill_budgets`: verifies every bundled `SKILL.md` body `< 24,000` decimal bytes and description `<= 1,024` chars, flags advisory `> 250`-char ZCode listing truncation, and reports `combined_plugin_description_chars` explicitly as a partial advisory metric toward ZCode's `20,000`-char `skills.metadataBudget`.
4. `schema_version_consistency`: compares full AST schema IDs (`aquarium-dev-setup-inspection.vN` and `aquarium-dev-setup-global-inspection.vN`) against `dev-setup/SKILL.md`, `dev-setup-global/SKILL.md`, `host-companions.md`, `plugins/aquarium/references/production-status.md`, and active-member set membership in `tests/vm/recipes/mulgae_adoption.py` (short shorthands such as `.v13`/`.v29` are checked manually).
5. `trusted_skills_count_references`: reports `canonical_trusted_skills_count` and advisory location hints across `dev-setup-global/SKILL.md`, `host-companions.md`, and `hosts/claude/adapter.md` (`advisory_only: true`).
6. `ignored_runtime_leakage`: inspects `git ls-files -ci --exclude-standard` and staged ignored paths so intentionally tracked `.mulgae/config.yaml` and `.gaori/tester.yaml` do not false-positive.
7. `touchpoint_coverage`: in `post-change` mode, classifies `changed`, `unchanged`, and `absent` paths across merged tool categories (`inspectors`, `contracts_and_skills`, `canonical_and_public_docs`, `tests_and_compat`, `vm_suites`) relative to `--base-ref` or working tree.
8. `stale_reference_scan`: when `--previous-version`, `--previous-global-schema`, or `--previous-local-schema` is supplied, scans curated active tool touchpoints and active roadmap sections (excluding `CHANGELOG.md`, ADRs, completed/cancelled roadmap sections, and schema tokens in `mulgae_adoption.py`) and returns `{path, line, token}` matches; pair with repository-wide case-insensitive `rg` when retiring versions.
