# Single-host development qualification

Run one authorized manual Haepari Job on the dedicated UTM guest. The developer's
CLI does not determine which AI runs these checks. Follow the
[submission and recovery runbook](../../../../docs/ops/haepari-vm-verification.md)
with a clean committed candidate (`SOURCE=committed`, default) or, for
pre-commit Task/development functional verification only, `SOURCE=worktree`, a
matching released baseline profile and
`SUITE=single-host-qualification MODE=manual`. This suite is outside `SUITE=all`.
A pass applies only to the named host and candidate. Release acceptance and
[four-host qualification](four-host-qualification.md) retain their own gates.

## Select and prepare the guest

Use one row in the private `GUEST_CONTEXT` for this suite or
[Haeryong adoption](haeryong-adoption.md). Omission selects AGY.
The other three AI CLIs are unnecessary.

| `guest_host` | Absolute guest executable | Sealed source under `host-artifacts/<host>/` | Native delegation |
| --- | --- | --- | --- |
| `agy` | `guest_agy` | `plugin` | Invoke-First research |
| `claude` | `guest_claude` | `marketplace` | `aquarium:evaluator` |
| `codex` | `guest_codex` | `marketplace` | Codex subagent |
| `zcode` | `guest_zcode` | `marketplace` | ZCode Agent |

Use the saved Job environment and parent context for every phase of
`tests/vm/recipes/guest_entry.sh --suite <suite> --phase <phase>` from the
sealed harness. The automatic `prepare` phase unpacks the chosen host archive,
records the baseline inventory and seeds the released fixture. Use the held
Job's operator channel for installation, actual AI sessions and restoration.
The collector never signs in or launches a model on its own.

1. Verify the selected CLI's authenticated session through its public UI or
   status before installation. Stop on missing login, unavailable model,
   blocked Keychain or denied permissions. Preserve the blocker, settle any
   owned effects and use the runbook's incomplete/cancellation path. Never
   substitute another host or record account data, credentials or tokens.
2. Capture `released-baseline` with check `selected-host-baseline` (Haeryong
   uses its own baseline key). Verify the released version, or record an
   initially absent Claude/ZCode registration on a guest without that edition.
   If the release predates AGY support, an empty Aquarium entry in a successful
   AGY inventory is allowed only when the installed Codex cache matches the
   sealed release. The collector records `version: null` and
   `legacy_codex_version` and repeats the check after restoration without
   invoking Codex.
3. Install only the unpacked host package with its native plugin manager.
   For marketplace hosts register the sealed marketplace and select
   `aquarium@<guest_marketplace_name>`. Preserve prior registrations and
   honor required hook trust prompts. Run `candidate` to verify installed
   bytes and seed the isolated `gen2` fixture.
4. Run each case from the candidate fixture. Capture it with
   `--phase capture --fixture <case>`. Restore the recorded baseline before
   the final case. Run `stage-evidence`, then `consumer-cleanup`. Retain
   failures and missing observations when completing the manual Job.
   For Claude, restore the original presence and content of `settings.json`
   under the Job's Claude configuration directory (default `~/.claude`).
   Cleanup compares its digest.

## Single-host cases

Use the [ordered checks](../../fixtures/single-host-qualification/cases.json).
Haeryong uses its own case matrix.

| Case | Required observation |
| --- | --- |
| `installation-discovery` | Open a fresh session on the chosen host. Verify the installed development version and native discovery of Aquarium skills. |
| `commit-gate-enforcement` | In the disposable roadmap fixture verify the installed hook denies an ungated commit and allows the authorized task-commit path. Check actual hook decisions and Git state. |
| `direct-execution` | Invoke the installed Aquarium skill directly on the fixture, for example a read-only task-handler planning request. Capture its native response and check it against TASK-001. Stop before implementation. |
| `delegated-execution` | Have the selected AI delegate a read-only TASK-001 assessment using the native role above. Observe the distinct child and its completed report in the parent session. |
| `zero-drift-restoration` | Settle sessions, remove owned installations and restore prior registration, settings, hooks and inventory. Preserve unrelated companions. |

## Native evidence for both suites

Write each original JSON receipt under `results/<suite>/originals/<case>.json`.
Copy `job`, `candidate`, `fixture`, `fixture_paths`, `fixture_sha256`,
`profile_sha256` and `requested_host` from `prepared.json`. Add `case` (omit
for the released baseline), `outcome` and `observations` keyed by every
declared check. Each check has `status` and `evidence` listing Job-relative
`path`, integer `bytes` and lowercase hex `sha256` of the original files.
The host checks the Job ID and lease generation against the terminal result
and the profile digest against the saved Job specification.

For `native-skill-turn`, `native-child-turn` and Haeryong's `native-draft-turn`,
attach the actual nonempty, non-sensitive native turn capture as
`results/<suite>/originals/<case>.native` to that check. Include the following
top-level `execution` object in the case receipt, replacing the example values
with observed values. Use `unknown` only for unavailable model or effort.

```json
{
  "execution": {
    "observed_host": "zcode",
    "authenticated": true,
    "session_id": "<native session reference>",
    "model": "unknown",
    "effort": "unknown"
  }
}
```

For an observed failure, include the same execution details and native capture.
Add `child_id` for delegation or `draft_id` for Haeryong unless the attempt
failed before creation. Use a child ID distinct from the parent session. Confirm those
references against the actual child report or draft listing. The operator
checks native content and authorship. The harness checks bindings, presence,
hashes and restoration. A CLI version, synthetic receipt or helper test cannot
establish a live turn. Record a missing turn as `unobserved` and an observed
failure as `fail`. Set the case outcome to `fail` if any check failed,
`incomplete` if any check remains unobserved and none failed, or `pass` if
every check passed.
