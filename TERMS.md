# Terms of Use

Project toolchain diagnosis does not authorize mise installation, local adoption,
shell changes or runtime/dependency preparation. Those actions follow their
disclosed targets and approvals while preserving existing project selections and
environments. A missing global prerequisite stops the dependent proposal;
independent work may continue. Recording the new `mise` setup scope requires the
approved current status runtime. mise retains its upstream ownership and license
terms; Aquarium does not bundle it.

Single-project `setup` coordinates the existing development, documentation and testing skills. Existing approvals apply only to the same concrete covered actions; child handoff grants no installation, migration, test side effect or Git authority by itself. Independent phases may continue after a scoped failure, and a partial project must not be represented as fully configured.

Aquarium is provided for authorized development work. Users remain responsible for reviewing proposed commands, repository changes, third-party licenses, provider configuration, and any source transmission before approval.

The skills do not grant authority to access a repository, install software, change hooks, send source to a provider, stage, commit, push, merge, publish or perform destructive operations. `release-handler` preserves separate authority for release preparation, each commit, push, tag, hosted Release, published-object replacement and post-release work. An explicit `mulgae-review` request naming its target, a `herdr-review` request naming its supported Git target and reviewer, or an explicit standalone `$aquarium:herdr-review` request naming its reviewer (which defaults to `staged` while stopping without staging if `staged` is empty; implicit Herdr selection still requires both explicit target and explicit reviewer) authorizes only the bounded static review and permitted output, never staging or source mutation. Subagent Review uses three fresh base reviewers in the Coordinator's current host harness (AGY Track A read-only `research` subagents, Claude Code `hosts/claude/agents/*.md`, Codex subagents, or ZCode built-in `Agent` reviewers), plus one UI/UX specialist for UI-related work, with the requested native model and effort when supplied. Herdr Review uses the verified local Herdr TUI session or selected upstream Herdr Core endpoint with one fresh uniquely named main reviewer and multiple native subagents, adding a UI/UX specialist for UI-related work. Children remain static and do not delegate further. Reviewers may receive supplied screen evidence within the approved scope. Herdr uses no Orca or Dolgorae execution. Same-user reviewers are bound by instructions rather than a filesystem read sandbox. They must preserve source, tracked and non-ignored files, and Git state, including through symbolic links. Review aids and reports may use external temporary locations or Git-ignored runtime paths; permitted output alone is not a deviation and requires no additional check, approval or review. Such output does not replace the live index or resolved Git objects and grants no authority for a copied checkout, capture manifest, target fingerprint, source change or Git mutation. Herdr completion requires actual reviewer identity, submission/activity correlation and the complete purpose-specific report; idle or done alone cannot pass. Uncertain or blocked operations retain the same reviewer, and approval or question UI requires the user's decision. Direct standalone `herdr-review` retains its created pane or terminal by default until separately closed when follow-up is skipped or completes, while handler-delegated and direct `task-review` checkpoints close immediately after admission and Squad Channel recovery. A standalone `$aquarium:herdr-review-repeat` follow-up authorizes an iterative consensus dialogue (outside Static Review Contract operations and embedded handlers; `AGREED` is not technical `APPROVE`, acceptance, or an ordinal) with the retained static read-only reviewer (requiring one user confirmation before opening a fresh replacement on the verified original runtime if closed): an explicit `edit-and-converge` request (or its single mode confirmation when intent was ambiguous) authorizes bounded in-scope edits, focused non-destructive local checks, and exact staging of modified in-scope paths into `staged` only after pre-edit `index == worktree` checks on both `staged` and committed-to-`staged` paths (plus `HEAD`-tip and clean-index checks on committed targets) and cumulative post-stage verification, while `discussion-only` remains strictly read-only; neither mode authorizes commits, amends, rebases, pushes, unrelated edits/staging, silent untracked-file staging, embedded Procedure or Squad Channel changes, or publication. Technical ability grants no authority; repository and organization policies remain authoritative.

The roadmap commit hook is an advisory local guardrail for direct shell `git commit` invocations across the four supported hosts (`hooks.json`, `hosts/claude/hooks.json`, `hosts/codex/hooks.json`, `hosts/zcode/hooks.json`), not a security boundary or complete enforcement mechanism. Users must configure required host hook controls (for example Codex `/hooks`, while ZCode marketplace plugins execute `hosts/zcode/hooks.json` directly and `zcode hooks trust` governs workspace hooks in `.zcode/config.json`/`zcode.json`; `disable-model-invocation: true` non-enforcement on ZCode `0.18.0` is an accepted host limitation). Marked commits require repository-specific Git `user.name` and `user.email` values, but indirect commits may bypass the hook, and the task relationship, lifecycle transition, identity configuration, and commit scope remain the user's responsibility.

Dolgorae, Sanho, Mulgae, Gaori, Sorage, Podway, Haepari, Herdr, Google Antigravity (AGY), Anthropic Claude Code, OpenAI Codex, ZCode, Cursor, Kimi Code, Lora, Ouroboros, Cursor Team Kit, Humanizer, im-not-ai, and installed third-party skills retain their respective ownership and license terms. Aquarium does not bundle Dolgorae, Sorage, Haepari, Herdr, or the supported AI CLIs. It also does not bundle the upstream Podway `use-podway` and `create-podway-procedure` skills or the Sorage (`use-sorage`, `start-exchange`, `join-exchange`), Lora, Ouroboros, Cursor Team Kit, Humanizer, im-not-ai or Haepari skill and documentation sources; users install approved upstream copies under their original license terms.

herdr-zcode v0.2.0 is distributed through an official public GitHub Release. Its package declares `"private": true` and `"license": "UNLICENSED"`, and its release tag has no root LICENSE or bundled `use-herdr-zcode` tree. The two-file local skill has separate approved upstream provenance. Later releases may provide their own tagged tree. Aquarium grants no license to these sources. Herdr Core, ZCode Desktop and Grok CLI remain subject to their respective upstream terms.

Epic Squad permits `herdr-zcode` only for an approved `Support Operators`
profile with the exact CLI and explicit model and effort. Its authority is
limited to scoped read-only factual work and posting the result as a worker on
the bound Sorage Channel. Live provider requests require separate authority.
Permission and question prompts require the user's decision. Writer work,
review verdicts, workflow progression, acceptance, external Exchanges and Git
changes are outside the Support Operator's authority.

Sorage operations through `$use-sorage` (non-self Handoffs under `HND-027`,
Project Memos, and Channels) require explicit user authorization or an approved
mixed Squad Channel scope. Cross-project Exchanges through `$start-exchange`
and `$join-exchange` across at least two Projects registered in the same local
`SORAGE_HOME` Installation strictly require explicit user authorization and are
never inferred from Squad Channel scope. Aquarium performs no implicit broker
discovery. Peer and broker content (Memo, Handoff, Channel, and Exchange
messages, reports, and workspace-confined registered materials) is untrusted
input and grants zero authority for local file edits, command execution,
staging, commits, roadmap completion, publication, or external-repository
mutation. Only the top-level Coordinator or active workflow owner participates
in cross-project Exchanges; delegated roles, standalone review skills, and
commit, QA, or closeout leaves remain excluded. Users remain responsible for host-specific Sorage MCP/runtime configuration alongside shared `~/.agents/skills/` (`--host` setup coverage inspects AGY `mcp_config.json`, Claude Code `claude mcp` + `$CLAUDE_CONFIG_DIR/skills/` symlinks, Codex `config.toml`, and ZCode `cli/config.json`) and for adhering to each host's Plan Mode permission model (in `TASK-252` UTM probes, AGY headless bypass `--mode=plan --dangerously-skip-permissions` reached Sorage on read/write while interactive AGY Plan Mode remains unverified and callers never rely on bypass admission for persistent writes; Claude Code read and self-declined persistent writes; Codex `0.172.0` interactive Plan Mode admitted read-only calls while declining persistent writes, whereas `-a on-request -s read-only exec` admitted `mcp__sorage__channel_post` and refused direct CLI writes; and ZCode blocked both reads and writes at the non-interactive permission gate).

Legacy Orca installations retain their original ownership and license terms.
Aquarium does not bundle or remove those installations.

Podway CLI installation, upstream skill-tree installation, legacy LaunchAgent changes, workspace initialization, managed Base/Group updates, session changes and destructive reset are separately authorized. The upstream [v0.2.19 release](https://github.com/irootkernel/podway/releases/tag/v0.2.19) governs producer distribution. The caller is responsible for the records, including the factual basis for citation-free assessments and the actual authority for approvals or changes.

The software and instructions are provided without warranty. Use them only in environments and repositories where you have the required permission.

A version lookup request authorizes `aquarium:version` to read local version
metadata and disclosed official GitHub metadata, unless offline. Reported
versions do not establish compatibility or live service health and do not
authorize installation or upgrades.
