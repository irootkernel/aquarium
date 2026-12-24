---
name: status
description: "Report Aquarium production setup history, declared languages, and freshness; explicitly refresh recorded language declarations or official release metadata; or forget one exact recorded repository after approval. Use when the user invokes $aquarium:status or asks for Aquarium production setup status."
disable-model-invocation: true
---

# Production Setup Status

Read [commit-attribution.md](../../references/commit-attribution.md) for message formatting and change origins, within this skill's existing effect boundaries.

Use the installed `aquarium-status` runtime to report the local production setup
ledger of development setup attempts. A development `ready` outcome does not
establish documentation, testing or coordinator-wide readiness. This skill does
not run setup, infer live tool health, repair a checkout, or remove records
implicitly.

For the current plugin and tool versions alongside GitHub latest releases, use
[`aquarium:version`](../version/SKILL.md). The reporter version here identifies
the separately installed status runtime, not the currently loaded plugin.

## Establish Runtime Readiness

First run the `dev-setup-global` inspector scoped to `aquarium-status` so its
bundled inspector compares the installed and current packaged identities. Run
`aquarium-status show --format json` only after that result is `current`.
Report any other exact diagnosis and route installation, update, or repair to a
separate `$aquarium:dev-setup-global` action. An unsafe or unknown launcher
requires explicit owner resolution or removal; it is never a replacement
target. Do not work around the managed runtime by importing the plugin cache
directly.

## Report Status

- Use `show --format text` for an ordinary human report and `--format json` when
  structured evidence is useful.
- Add `--refresh` only after disclosing the read of the official GitHub latest
  Release endpoint and when the user requested current release freshness.
- Add `--source-root <absolute-path>` only for an explicitly named Aquarium
  source checkout.
- Describe a recorded attempt as setup history, not current tool health.
- Describe language declarations as repository snapshots, not installed or
  active toolchain versions. Null means not yet observed; an empty declaration
  list means that language has no recognized version declaration.
- Keep configuration freshness, release freshness, live root identity, and
  historical optional-component records independent. Preserve partial-report warnings. The compatible `enrollment` field reports `retired`; it performs no legacy filesystem observation and proves no host cleanup.
- **Test Contract & Gaori Adoption summary (read-only, symlink-safe):** For each
  returned ledger row where `root_state == "present"`, inspect only regular
  non-symlink `<git_root>/TESTING.md` (`v2` when declaring
  `aquarium-test-contract/v2`, `v1` when declaring `aquarium-test-contract/v1`,
  else `absent`) and regular non-symlink `<git_root>/.gaori/tester.yaml`
  (`present` vs `absent`), skipping symlinks or unreadable paths cleanly, and
  render a compact **Test Contract & Gaori Adoption** summary table alongside
  the ledger output (`git_root`, `test_contract`, `gaori_tester_config`). Do
  not modify the `aquarium-status` ledger, runtime files, or any inspected
  repository.

## Refresh Declared Languages

On an explicit request, run `aquarium-status refresh-languages` for every
recorded root or add `--git-root <canonical-absolute-path>` for one named row.
This is a local ledger write; state the selected scope and report each observed
or unavailable root from its JSON receipt. It does not run setup, invoke a
toolchain, contact a network, or discover unrecorded repositories. Do not run
it as a side effect of `show`, release freshness refresh, or row deletion.
If the managed runtime is not current, route its separate update through
`$aquarium:dev-setup-global` before this write.

## Forget One Exact Row

Deletion is destructive and requires an explicit approval for the exact current
row.

1. Run `aquarium-status show --format json` and select one exact canonical
   `git_root`. Use its stored spelling even if the live path has been reused or
   replaced by a symlink. Never scan for moved or deleted repositories.
2. Present the full selected row and current `ledger.file_revision` and
   `row_revision`. Remove only the derived `root_state`,
   `configuration_freshness`, `enrollment`, and `language_inventory` fields, then compute the row
   SHA-256 with the specification's canonical-JSON algorithm: NFC-normalize all
   strings, sort object keys, use compact UTF-8 JSON with no ASCII escaping, and
   append one newline. Explain that deletion removes only local history and
   cannot be reconstructed except from an external backup or Git history of a
   separately recorded report.
3. Obtain approval naming that exact row. Re-run JSON show after approval.
4. If any displayed field, file revision, row revision, or digest changed,
   invalidate approval and stop.
5. Invoke `forget` with `--git-root`, `--if-file-revision`,
   `--if-row-revision`, and `--if-row-sha256`. Report the receipt. A conflict
   requires a new show and new approval; never weaken the preconditions.

Do not edit the YAML ledger, runtime receipt, selector, or launcher directly.

## Report

Lead with the status or exact deletion result. Include warnings, observations
that were not checked, network access performed, and any runtime or row conflict.
State explicitly that reporting did not run setup and that forgetting did not
change repository files, enrollment, tools, commits, or publication.

The [packaged status contract](../../references/production-status.md) owns deletion
semantics. `forget` selects the stored path without inspecting or resolving the
live replacement and removes only the row and its language inventory.
