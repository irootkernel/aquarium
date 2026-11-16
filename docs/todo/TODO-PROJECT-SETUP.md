# Project setup and test interfaces

Consumer: EPIC-047 in the [canonical roadmap](../roadmap/README.md).
The roadmap owns task membership, ordering, dependencies and lifecycle.
This dossier owns the detailed execution requirements until accepted closeout.

## Goal and baseline

Give each project the same Make test entrypoints, consistent language-specific
test tools and output, and independently selected development toolchains.
Add `aquarium:setup` for one project's development, documentation and test setup.

Use released Aquarium v0.1.23, commit
`695fe30cd403daaea88c81156340c4aa546127f3`, as the baseline.
Apply the current [tool catalog](../../plugins/aquarium/references/tool-catalog.md)
and paired skills when execution begins. Preserve the accepted development-channel
retirement and the current setup/status, Python runtime and Haepari contracts.
EPIC-042 through EPIC-046 remain separate work; their future role and Procedure
changes are not prerequisites for this Epic.

Master approved the planning-document change on 2026-11-16. It authorizes this
dossier, roadmap registration and documentation navigation. Implementation,
staging, commits, candidate installation, project adoption and publication retain
their own authority. This planning change reports no new installed qualification.

## Planning observations

The read-only planning survey found 24 existing repository paths among 41 stored
status rows. The ledger includes moved paths and historical setup observations;
it is not an inventory of live sessions. Recheck relevant identities and handlers
before using the survey during implementation.

- Sudal Web and Admin Dashboard had no root Makefile. Sorage already used Make,
  but the current TypeScript profile rejected its Make-owned orchestration.
- Go used both standard `testing` and Ginkgo; Python used unittest and pytest;
  TypeScript used Bun test and Vitest. Existing layers need a migration or an
  approved exception.
- Five surveyed projects had a root `mise.toml`. Existing declarations included
  different versions, multiple tool versions and values resolved from manifests.
- The test inspector missed nested product languages in some workspaces and
  could classify a project from its Python helper scripts alone.
- Gaori configuration and completed-run metadata were inspected. This survey
  ran no new project tests and did not prove proposed output options or parser
  compatibility. A passing child with `no_match` is not parser qualification.

Treat configuration discovery, historical execution and fresh output observations
as separate evidence. Keep credentials and raw logs out of this dossier.

## Project toolchain contract

`dev-setup` owns repository toolchain discovery and proposals. `dev-setup-global`
owns mise executable installation and updates. Follow the existing local/global
handoff and action-approval contracts.

Use root `mise.toml` for new project declarations and exact development versions
for Go, Rust, Python, Bun and Node where needed. TypeScript compiler and test
packages stay in the project's package manifest and lockfile. Preserve existing
mise files, lockfiles, templates and deliberate multi-version configurations.
Diagnose unresolved values without executing arbitrary project code.

Adopt the project's current selected versions first. A later upgrade changes the
project declaration, prepares the selected runtime, reconciles affected native
declarations and lockfiles, then runs the affected checks. Projects may select
different versions. Do not upgrade them all to the same or latest release.

Keep the Go minimum, Rust MSRV and Python support range distinct from the
development runtime pin. Preserve project dependency environments and their native
locking rules. Conflicts require an evidence-based proposal; differing declaration
roles alone are not conflicts.

The shared [Aquarium Python runtime](../../plugins/aquarium/references/python-runtime.md)
supplies Aquarium helpers with YAML and JSON Schema dependencies. It contains no
project development tools. Preserve dependency-free bootstrap and `python3 -I`
invocation; use the shared runtime for helpers that need it. Do not repoint it at
a project's mise Python or install helper dependencies into that project.

Document project-version selection for interactive and noninteractive execution.
Test handlers must fail on missing preparation instead of implicitly installing
runtimes or dependencies. Extend structured inspection and the closed setup
scope vocabulary with the mise facts needed for this flow, preserving historical
status records and distinguishing declarations from actual installed versions.
Do not add a new toolchain-state store.

## Test interface and output contract

Update [test-setup](../../plugins/aquarium/skills/test-setup/SKILL.md),
its [contract](../../plugins/aquarium/skills/test-setup/references/contract.md),
[profiles](../../plugins/aquarium/skills/test-setup/references/profiles.md)
and inspector together.

Every project exposes `make test`, `make test-prepare`, `make test-unit`,
`make test-int` and `make test-e2e`. New configurations use Make to run the
four stages once, in order, stopping on failure even under parallel Make.
Bun remains the TypeScript package manager and may run individual stage scripts.
Accept an existing correct Make-to-Bun aggregate adapter. Preserve existing
profile declarations while removing the rule that TypeScript alone requires
Bun-owned orchestration. Reject cycles and duplicate execution.

Discover product workspaces and actual stage handlers before selecting a profile.
Distinguish product modules, test harnesses, documentation tools and vendored or
generated fixtures. In polyglot projects, group each language's tests within the
common stages. Reuse handlers; do not repeat the aggregate for each language.
Retain existing Dart/Flutter guidance and report unsupported product languages.

| Language | Default unit and integration tools |
| --- | --- |
| Go | Ginkgo v2 and Gomega |
| Rust | Cargo's built-in test harness |
| Python | pytest with native assertions |
| TypeScript | Vitest executed through Bun |

Propose migration for an existing noncanonical layer. Retain a concrete approved
legacy exception and its revalidation triggers when warranted; do not fragment
that layer by adding a second framework. Keep current product-surface E2E
policies, meaningful coverage, stage isolation and production refusal rules.

Use native noninteractive output options to reduce color and dynamic progress
while preserving failure details, diagnostics and a final result summary.
Choose consistent options within each language and layer. Do not build a common
reporter or force identical console text across languages. Confirm exact
commands with representative passing and failing suites before adopting them.

Gaori remains optional. Map single-format commands to their supported parser
and mixed stages to `generic`. Add language-specific leaf commands only when
they call existing handlers without duplicating coverage. Verify output family
and extraction independently of the child exit code.

Follow the [Gaori integration](../../plugins/aquarium/references/gaori-integration.md):
v0.1.20 analyzes the complete raw log, including failures before the final
256 KiB. Log size alone does not degrade extraction; extraction memory grows
with input. Preserve native limits and paired-skill lifecycle rules without
changing Gaori source or imposing a new evidence cap.

## Single-project setup contract

Add `aquarium:setup` as a short coordinator for one Git repository.
Keep detailed rules with the existing development, documentation and test skills,
and preserve their standalone entrypoints.

Begin with repository identity, applicable guidance and worktree state.
Perform detailed discovery as each phase begins, in the order development,
documentation, then tests. Carry only the established authorities, relevant
version facts, changed files, checks and unresolved prerequisites forward.
Recheck facts affected by changes or conflicting evidence.

Existing documentation defaults to preserving paths and IDs through adoption;
use bootstrap where no authority exists. Path or ID migration requires its own
explicit selection. Each child retains its approval and effect boundaries.
Reuse approval that covers the concrete action, reconcile overlapping proposals,
and refresh affected snapshots before writing. Preserve unrelated user work.

A product without testable implementation may complete independent development
and documentation work while reporting test setup's missing prerequisites.
Similarly, continue independent work after a scoped prerequisite failure.
Report each area's outcome, changed paths, verification and exact continuation;
do not turn partial results into aggregate success.

Keep development setup's native attempt and recording ownership. Its status row
does not establish documentation or test completion, and the umbrella must not
record the same attempt again. Preserve the original workflow attribution for
later separately authorized commits. Add no persistent umbrella state.

`dev-setup-bundle` retains development-only delegation across an explicit
manifest. Preserve its selected component scope, manifest vocabulary and recording
contract. Do not make it invoke `setup`, adopt mise for unselected targets or
add `setup-bundle`.

## Task acceptance

### TASK-221: Project-local mise setup

- [ ] Diagnose missing mise, existing configurations, unresolved declarations,
  multiple selected versions and declaration/runtime differences without mutation.
- [ ] Propose local adoption and the scoped global prerequisite separately;
  preserve project environments and Aquarium's shared Python runtime.
- [ ] Verify distinct project pins and noninteractive selection using disposable
  fixtures; diagnosis and test handlers perform no installation.
- [ ] Update affected inspectors, status scope handling, setup guidance and
  canonical interface documentation with focused tests and compatibility coverage.

### TASK-222: Make entrypoints and native output

- [ ] Verify serial single execution and failure propagation for Make-owned,
  existing Bun-adapter and polyglot configurations, including `make -j`.
- [ ] Cover missing targets, reverse calls, repeated stages, nested workspace
  discovery and unknown handlers without claiming unproved conformance.
- [ ] Check passing and failing native output for all four language profiles,
  mixed-stage fallback and the selected Gaori parser mappings.
- [ ] Preserve approved waivers, stage isolation, diagnostics and E2E safety;
  complete affected contract, inspector and test documentation.

### TASK-223: Single-project orchestration

- [ ] Deliver the entrypoint and scoped child handoffs with shared facts,
  affected-state refresh, preserved approvals and separate area results.
- [ ] Cover an existing project, a polyglot project and a planning-only project;
  test setup must report missing implementation without a passing facade.
- [ ] Verify independent child use, development-only bundle behavior, original
  change attribution and exactly-once development status recording.
- [ ] Prepare committed installed/upgrade fixtures and manual scenarios before
  TASK-224, using existing Haepari suite and evidence-residency contracts.

### TASK-224: Installed qualification and outcome promotion

- [ ] Verify the exact committed candidate in the dedicated UTM macOS VM,
  observing the actual released baseline before upgrading.
- [ ] Exercise mise adoption, preservation of existing settings, native output,
  standalone skills and the complete single-project setup flow. Retain original
  failures, resource cleanup and any unverified cases.
- [ ] Obtain actual manual functional results and independent evaluation.
  Static checks and helper tests do not prove skill decisions or installed behavior.
- [ ] Promote accepted durable outcomes and prepare dossier settlement for
  Master's overall acceptance and the approved Epic closeout.

## Compatibility, verification and closeout

Treat this Epic as breaking: existing users need deliberate setup-contract
adoption, mise/runtime preparation and any required status-runtime update.
Do not overwrite active sessions, existing toolchain files or legacy test
arrangements implicitly. Document migration and recovery before release.
The planning documents neither install the candidate nor authorize host changes.

Each implementation Task owns focused behavioral checks and affected
documentation. TASK-224 owns remaining installed and upgrade qualification,
reusing applicable earlier evidence. Use the current
[Haepari integration](../../plugins/aquarium/references/haepari-integration.md)
and [VM runbook](../ops/haepari-vm-verification.md) for separately authorized
candidate installation, occupancy, same-Job recovery and cleanup. Master controls
VM power. Preparation fixtures do not establish installed acceptance.

Before candidate review, maintain the changed skill contracts and the affected
specifications, architecture, operations, testing and public documentation.
Keep inspection results, native execution, parser extraction and manual skill
verification separate. Report skipped checks and their reasons.

At accepted EPIC-047 closeout, promote all remaining durable statements, replace
its Detailed SOT link with Canonical Outcomes, and remove this sole-consumer
dossier and its TODO index entry under the approved deletion authority.
Keep original runtime evidence under the existing
[evidence-residency contract](../../plugins/aquarium/references/evidence-residency.md).
Do not archive a duplicate dossier or change other Epics' lifecycle.
