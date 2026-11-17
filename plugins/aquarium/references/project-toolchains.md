# Project development toolchains

`dev-setup` owns project discovery and proposals. `dev-setup-global` owns the
mise executable. Test handlers consume prepared environments and fail when a
runtime or dependency is missing; they never install either.

## Diagnosis and adoption

General development setup and mise-scoped requests select the repository
inspector's `--include-project-toolchains` option. Unrelated scoped requests and
development-only bundle targets omit it. The unchanged bundle manifest does not
select mise adoption; use a separate scoped `dev-setup` request for the project.
The `project_toolchains` result reads known mise TOML layouts and
environment/fragment files
without evaluating templates, hooks, tasks or environment expressions. It reports
exact Go, Rust, Python, Bun and Node versions, including deliberate multiple
versions. Unresolved values are reported without printing the expression.
Alternate files and locks are preserved. Static inspection does not resolve
configuration precedence or prove that a pin is installed or active. It preserves
presence or unresolved states for unsafe, inaccessible or unsupported inputs so
that discovering a different layout never becomes a proposal to override it.
Native selection sources include `.tool-versions`, Python/Node version files,
Rust toolchain files and Bun's `packageManager`; their selections are distinct
from Go minimum/preferred declarations, workspace MSRV and support ranges.

Available versions are observed through inherited PATH with working directory
`/`, automatic mise installation, Go downloads and Rustup automatic installation
disabled. Relative executable selections and paths whose lexical location,
physical containing directory or final target belongs to the repository are
refused without execution. An accepted selection retains its original executable
name under the physical containing directory so multicall dispatch is preserved.
Other inherited environment settings remain in effect. A difference from a pin
needs explanation, not an automatic update.

Missing mise or a degraded external version probe produces a scoped
`aquarium:dev-setup-global` continuation for `mise`. An unsafe or unverifiable PATH
selection instead requires reconciliation of the selected path and its owner;
`selection_state` identifies that refusal, and `global_prerequisite` remains null.
A cwd-independent global version check cannot repair a relative selection or
establish project provenance. Reinspect after the path or ownership problem is
resolved, without probing the refused executable or installing a replacement as
a side effect. Stop the dependent toolchain proposal until its prerequisite is
verified; unrelated independent work can continue. A proposed local action is a
diagnosis result, not authority to write a declaration before that stop is resolved.

Inspect product and native authorities before choosing versions. Adopt current
selected versions first. New declarations use root `mise.toml` and exact versions
for only the tools needed. TypeScript compiler and test packages remain in package
manifests and lockfiles. Preserve existing mise files, locks, templates and
multiple versions; reconcile ambiguous selections before proposing a write.

Keep the Go minimum and preferred toolchain, Rust MSRV and Python support range
separate from development pins. Different declaration roles alone are not a
conflict. Preserve project environments and locking rules. Root observations do
not establish workspace-wide compatibility; inspect affected member authorities
when preparing adoption.

## Preparation and selection

Global setup installs or updates mise from its official distribution under its
action-specific approval and backup rules. Disclose the version, exact commands,
endpoints, destinations and verification. Local setup proposes the declaration
diff separately from global preparation and project runtime/dependency
installation. Reuse approval only for concrete covered actions.

mise is optional development tooling, outside production-binary readiness.
An unscoped global request diagnoses it with the other selected components; a
scoped repair selects only `mise`. A version observation establishes identity,
not execution capability. Verify native help and disposable selection/refusal
behavior for the selected binary before accepting its supported APIs. There is
no fixed version floor, paired Aquarium skill or mise MCP registration.

If mise refuses untrusted project configuration, keep execution stopped. Review
the exact configuration and the selected binary's native help, then propose its
native trust action separately, disclosing that it enables configuration
evaluation. Runtime or dependency preparation approval alone does not cover that
effect. For reversal, use the same binary's native untrust action under approval
covering the exact trust change; preserve prior unrelated trust and configuration.
Reinspect after approved trust or recovery before preparing runtimes or executing
the handler. Diagnosis never trusts configuration implicitly.

Interactive development can use native shell activation after separately
approved shell configuration. Noninteractive commands use a child environment:

```sh
MISE_AUTO_INSTALL=0 MISE_EXEC_AUTO_INSTALL=0 mise exec -- <existing-stage-command>
```

Keep both automatic-install settings disabled in test handlers. Missing runtime
or dependency preparation must fail. Before `exec`, run
`MISE_AUTO_INSTALL=0 MISE_EXEC_AUTO_INSTALL=0 mise ls --current --missing --json`
in the approved project environment. Require successful JSON output with an empty
tool mapping; refuse execution on a missing selection, failed inspection or
unrecognized result. Disabling installation alone is insufficient: `mise exec`
can otherwise fall back to a PATH runtime. Confirm selected versions through actual
runtime version commands before accepting the environment. The
[test handler profile](../skills/test-setup/references/profiles.md#runtime-and-dependency-preparation)
applies this guard through an approved repository-owned helper or equivalent
existing handler. TASK-221's native fixture observations cover selection and
missing-pin fallback/refusal only. Native execution can
evaluate approved project environment configuration; static diagnosis does not
authorize that effect or trust unresolved configuration.

## Migration and recovery

An upgrade proposes the declaration change, prepares the runtime, reconciles
affected native declarations and locks, then runs affected checks. Projects may
keep different versions. Preserve previous declarations and runtimes until their
consumers settle; recover only the approved owned change after failure. A failed
or unrecognized selection inspection is not a missing-runtime mapping: resolve
its bounded diagnosis first, including untrusted configuration when reported.
Only a successful nonempty missing mapping identifies runtimes to prepare.
Repeat the availability guard after separately approved recovery.

`mise` is a scoped production-status component, using the existing attempt and
recorder without a new component observation payload or state store. Historical
rows and record schemas remain readable. An older recorder rejects the new scope:
prepare the candidate status runtime under its own approval before recording it.
The development bundle's manifest vocabulary remains unchanged and does not
select mise adoption for any target.

The [shared Aquarium Python runtime](python-runtime.md) supplies helper
dependencies only. Preserve bootstrap and helper invocation through `python3 -I`.
Do not repoint it at mise Python or install helper dependencies into a project.
Installation-dependent candidate verification runs only in the dedicated VM
under explicit VM-test authority.
