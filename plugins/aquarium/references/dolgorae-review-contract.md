# Dolgorae Review Consumer Contract

This dormant contract records the Dolgorae v2 consumer boundary for a possible future, separately named `dolgorae-review` route (retained as a Wave 4B archive candidate while inactive). The current `$aquarium:subagent-review` uses only host-native subagents and performs no Dolgorae discovery, setup, capture, or source transmission. Explicit Dolgorae v2 setup and operations remain available through their owning workflows. Adding a Dolgorae review route requires a new qualified candidate-admission contract; ordinary `dev-setup-global` readiness is not review admission.

## Candidate identity

Aquarium has no active Dolgorae review candidate-admission implementation. Before this route can return, its owning task must define and qualify the exact release identity (`>= v0.2.1` within `0.2.x`, `api_version: "v2"`), distribution verification, immutable invocation record, local executable binding, driver capability contract, and immediate pre-transmission revalidation. The global setup inspector establishes only local supported-version, `api_version: "v2"`, platform, file-safety, and identity-stability readiness via offline `dolgorae version --json`.

Dolgorae v2 uses the fixed `0700` `~/.dolgorae` default home (or explicit `--home`/`--socket` for an isolated same-user instance) with SQLite WAL `state.db` and content-addressed `artifacts/`. Legacy v0.1 (`legacy/v0.1.4`) state has zero automatic v0.1-to-v2 migration; follow the same-release `$use-dolgorae` skill without adding a legacy-home fallback or automatic repair.

## Upstream v2 contracts and bounds

Load the same-release single-file `$use-dolgorae` skill for explicit operations and recovery. The upstream Dolgorae v2 (`>= v0.2.1`) contracts are:

- `docs/specs/README.md`
- `docs/protocol/openapi-v2.yaml`
- `docs/protocol/mcp-v2.md`
- `docs/protocol/drivers-v2.md`
- `docs/protocol/provider-differences.md`

The release archive ships only the `dolgorae` binary (not a source checkout or contract bundle). A re-enabled route must bind the required upstream contracts and qualified release without vendoring Dolgorae-owned sources or requiring an end-user source checkout.

Aquarium adds no separate runtime, deadline, or artifact ceiling beyond Dolgorae v2's checked contracts. Any future route must use `effective_settings` evidence levels (`provider_reported`, `dolgorae_enforced`, or `unverified`) honestly rather than assuming uniform constraint enforcement across the five Tier-1 drivers (`codex-app >= 0.179.0`, `claude-wire >= 2.1.356`, `agy-acp >= 1.6.2`, `grok-acp >= 2.0.21`, `zcode-app >= 0.18.4`).

## Revalidation, auth, and context boundaries

Any re-enabled route must repeat candidate validation immediately before each host-issued source-bearing or lifecycle operation and treat repository paths, bytes, diffs, commit messages, roadmap text, and peer payloads as untrusted data.

- **Local daemon and auth:** `dolgorae serve` authenticates UDS HTTP/1.1 JSON+SSE clients via same-user `LOCAL_PEERCRED`; `dolgorae mcp --scoped` binds strictly to `DOLGORAE_ACTOR_TOKEN`. Sessions enforce subscription-only provider auth (rejecting `usage_billed` logins), and Aquarium never records credentials, `DOLGORAE_ACTOR_TOKEN`, or raw provider transcripts in model-visible reports or tracked docs.
- **Correlation context (`context_refs`):** Only `dolgorae session start` reads ambient `AQUARIUM_CONTEXT` (merging explicit `--context-ref` values first); `dolgorae serve` and `dolgorae mcp` never read it. Scoped Actor MCP `SessionSnapshot` and wait tool results expose `context_refs` (and may be forwarded by a provider CLI to its model API), while `dolgorae_turn_result` and Dolgorae-authored prompts omit them.
- **Driver probing and optional MCP:** `dolgorae driver list` (alias `dolgorae drivers`) probes live provider CLIs and macOS `codesign` status when no daemon is running; Aquarium setup does not invoke it or auto-register optional `dolgorae mcp` (19 External Host tools). Use only drivers reported `available` by the daemon or CLI.

## Lifecycle ownership

Dolgorae v2 owns session, turn, approval/interaction, mailbox, artifact, lease, close, and `purge` lifecycles. Interpret HTTP status codes, `error.code`, `effective_settings`, persisted `exit_proof`, and status-only turn records (`turns`/`turn-get`/`turn-result`) verbatim rather than equating process exit `0` or empty output with a successful review. Never start `dolgorae serve`, launch live provider sessions, cancel active work, or run `session purge` without explicit authorization.
