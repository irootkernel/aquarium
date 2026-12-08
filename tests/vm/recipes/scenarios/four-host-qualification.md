# Four-host installed qualification

This manual suite qualifies Aquarium's unified four-host plugin package across
AGY (`agy`, primary), Claude Code (`claude`), Codex (`codex`), and ZCode
(`zcode`) in one held Haepari UTM macOS VM Job.

Select `make test-vm-host SUITE=four-host-qualification MODE=manual` under
Master's explicit VM-test authority and the
[host runbook](../../../../docs/ops/haepari-vm-verification.md).
`four-host-qualification` is excluded from `SUITE=all` and requires a clean
exact candidate checkout, an explicit matching released baseline profile, and
all four guest host binaries (`guest_agy`, `guest_claude`, `guest_codex`,
`guest_zcode`).

## Sealed per-host artifacts

`host_bundle.py` seals isolated host-compatible payloads via
`candidate_artifact.build_host` under `host-artifacts/{agy,claude,codex,zcode}`:

- `host-artifacts/agy/plugin`: AGY root plugin directory for `agy plugin install`.
- `host-artifacts/claude/marketplace`: Claude marketplace root (with
  `.claude-plugin/marketplace.json`) for `claude plugin marketplace add`.
- `host-artifacts/codex/marketplace`: Codex marketplace root (with
  `.agents/plugins/marketplace.json`) for `codex plugin marketplace add`.
- `host-artifacts/zcode/marketplace`: ZCode marketplace root (with
  `.claude-plugin/marketplace.json`) for `zcode plugins marketplace add`.

## Required manual scenarios

| Case | Observe in the held Job |
| --- | --- |
| `four-host-coexistence-discovery` | Install all four sealed host packages simultaneously and verify discovery (`agy plugin list --json`, `agy plugin validate --strict --json`, Claude/Codex/ZCode discovery), including `aquarium:document-update` across all four hosts while unrelated companions (`agy-fast`, `demolab`, `AGENTS.local.md`) remain untouched. |
| `prior-edition-replacement` | Verify clean replacement of prior editions: `@aquarium-for-claude`, `@aquarium-for-glm` plus orphaned `~/.zcode/cli/plugins/marketplaces/aquarium-for-glm/`, manual `v0.1.23` AGY root `plugin.json`, and Codex `@root-kernel`. |
| `commit-gate-enforcement` | Verify `task_commit_gate.py` allow and deny paths across all four hosts: AGY `run_command` hook, Claude `PreToolUse ^Bash$`, Codex `[features].hooks` (distinguishing omitted vs explicit `false` vs `true`, flagging deprecated `codex_hooks`) plus relocated `./hosts/codex/hooks.json` re-trust, and ZCode `zcode hooks trust`. |
| `direct-execution` | Verify direct native skill execution across all four hosts, using locked AGY headless syntax `agy -p="<prompt>" --output-format=stream-json --mode=plan --dangerously-skip-permissions` with recorded `--mode=auto` fallback when required. |
| `delegated-execution` | Verify live delegated native execution across all four hosts: AGY per-path evidence (`research`, narrowed `define_subagent`, sole-Writer `self`, explicit `workspace: "share"` patch-harvest, selective `swarm`, and live `task_commit_gate.py` deny inside `define_subagent` and `self`), Claude explicit plugin agents, Codex subagents, and ZCode delegated execution. |
| `zero-drift-restoration` | Uninstall/restore all four hosts (including `zcode plugins uninstall ... --force`), verify exact zero-drift inventory restoration across AGY, Claude, Codex, ZCode, `~/.agents/skills`, `~/.aquarium`, `~/.local/bin/aquarium-status`, and `~/.aquarium-vm-marketplaces`, while excluding Keychain, AGY auth/history/conversation DBs, and unrelated companions. |

For each case, use its
[required observation keys](../../fixtures/four-host-qualification/cases.json)
and store exact native originals under `results/four-host-qualification/originals/`.

## Phases

1. `prepare` (automatic): verifies all four host binaries, baseline identity,
   and seeds `fixtures/four-host-qualification/released`.
2. `released-baseline`: verifies the original baseline capture (`originals/released-baseline.json`
   with check `four-host-baseline`).
3. `candidate`: verifies the installed candidate and all four sealed
   `host-artifacts/<host>` trees and seeds `fixtures/four-host-qualification/gen2`.
4. `capture --fixture <case-id>`: freezes each observed case receipt.
5. `stage-evidence`: seals `originals.tar` and `originals.manifest.json`.
6. `consumer-cleanup`: verifies exact four-host zero-drift restoration and emits
   `consumer-cleanup.json`, `inventories.json`, and `result.json`.
