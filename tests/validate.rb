# frozen_string_literal: true

require "json"
require "open3"
require "pathname"
require "tmpdir"
require "yaml"
require_relative "support/local_references"

ROOT = Pathname.new(__dir__).parent.expand_path
PLUGIN = ROOT.join("plugins/aquarium")
MAX_SKILL_BODY_BYTES = 24_000
MAX_SKILL_DESCRIPTION_CHARS = 1024
EXPECTED_CLAUDE_AGENTS = %w[
  ./hosts/claude/agents/evaluator.md
  ./hosts/claude/agents/operator.md
  ./hosts/claude/agents/support-operator.md
  ./hosts/claude/agents/subagent-reviewer.md
].freeze
EXPECTED_CLAUDE_AGENT_NAMES = %w[
  aquarium:evaluator
  aquarium:operator
  aquarium:subagent-reviewer
  aquarium:support-operator
].freeze
FORBIDDEN_CLAUDE_AGENT_FRONTMATTER = %w[
  isolation
  permissionMode
  hooks
  mcpServers
  skills
].freeze
FORBIDDEN_READONLY_AGENT_TOOLS = %w[Write Edit MultiEdit NotebookEdit].freeze
HOST_MANIFESTS = {
  "agy" => ".antigravity-plugin/plugin.json",
  "claude" => ".claude-plugin/plugin.json",
  "codex" => ".codex-plugin/plugin.json",
  "zcode" => ".zcode-plugin/plugin.json"
}.freeze
FORBIDDEN_PLUGIN_PATHS = %w[
  hooks/hooks.json
  agents
  CLAUDE.md
  commands
  .mcp.json
  settings.json
  bin
  .lsp.json
  output-styles
].freeze

def assert(condition, message)
  raise message unless condition
end

def local_path(path)
  LocalReferences.local_path(path, ROOT)
end

def read_file(path)
  assert(local_path(path).file?, "expected a regular file: #{path}")
  path.read
end

def nonempty_string(value)
  value.is_a?(String) && !value.strip.empty?
end

def assert_absent(path, message)
  assert(!path.exist? && !path.symlink?, "#{message}: #{path}")
end

def assert_forbidden_keys(hash, keys, label)
  present = keys.select { |key| hash.key?(key) }
  assert(present.empty?, "#{label} must omit forbidden keys: #{present.join(', ')}")
end

# Keep this validator structural. Master separately verifies skill behavior.
manifests = HOST_MANIFESTS.transform_values do |relative|
  JSON.parse(read_file(PLUGIN.join(relative)))
end
manifest = manifests.fetch("codex")
manifests.each do |host, data|
  assert(data.is_a?(Hash), "#{host} manifest must be a JSON object")
  assert(data.fetch("name") == "aquarium", "#{host} plugin name must be aquarium")
  assert(data.fetch("version") == "0.1.24", "#{host} plugin version must be 0.1.24")
  assert(nonempty_string(data.fetch("description")), "#{host} plugin description is missing")
end
assert(manifests.values.map { |data| data.fetch("name") }.uniq.length == 1,
       "host manifests disagree on plugin name")
assert(manifests.values.map { |data| data.fetch("version") }.uniq.length == 1,
       "host manifests disagree on plugin version")

release_tag = ENV.fetch("RELEASE_TAG", "")
assert(release_tag.empty? || release_tag == "v#{manifest.fetch('version')}",
       "release tag must match plugin version v#{manifest.fetch('version')}")

agy_manifest = manifests.fetch("agy")
assert(agy_manifest.fetch("$schema") == "https://antigravity.google/schemas/v1/plugin.json",
       "AGY manifest must declare v1 plugin schema")
assert(nonempty_string(agy_manifest.fetch("displayName")), "AGY displayName is missing")
assert(agy_manifest.fetch("logo") == "assets/logo.svg", "AGY manifest logo must be assets/logo.svg")
assert(local_path(PLUGIN.join(agy_manifest.fetch("logo"))).file?, "AGY logo asset is missing")
suggested_prompts = agy_manifest.fetch("suggestedPrompts")
assert(suggested_prompts.is_a?(Array) && suggested_prompts.length.between?(1, 3) &&
       suggested_prompts.all? { |prompt| nonempty_string(prompt) },
       "AGY suggestedPrompts must have 1 to 3 nonempty strings")
assert_forbidden_keys(agy_manifest, %w[icon skills interface hooks], "AGY manifest")

claude_manifest = manifests.fetch("claude")
assert(claude_manifest.fetch("hooks") == "./hosts/claude/hooks.json",
       "Claude manifest hooks must point to ./hosts/claude/hooks.json")
assert(local_path(PLUGIN.join(claude_manifest.fetch("hooks"))).file?, "Claude hooks file is missing")
assert(claude_manifest.fetch("agents") == EXPECTED_CLAUDE_AGENTS,
       "Claude manifest agents must equal the exact 4-element ./hosts/claude/agents/*.md array")
assert_forbidden_keys(
  claude_manifest,
  %w[skills interface mcpServers commands icon channels lspServers outputStyles settings],
  "Claude manifest"
)

def parse_agent_tool_list(value)
  case value
  when String
    value.split(",").map(&:strip).reject(&:empty?)
  when Array
    value.map { |item| item.is_a?(String) ? item.strip : "" }.reject(&:empty?)
  else
    []
  end
end

EXPECTED_CLAUDE_AGENTS.each do |relative_agent|
  agent_path = PLUGIN.join(relative_agent)
  assert(!agent_path.symlink? && local_path(agent_path).file?,
         "Claude agent definition must exist as a regular non-symlink file: #{agent_path}")
  agent_content = read_file(agent_path)
  agent_fm = agent_content.match(/\A---\r?\n(.*?)\r?\n---(?:\r?\n|\z)/m)
  assert(agent_fm, "Claude agent definition is missing YAML frontmatter: #{agent_path}")
  agent_meta = YAML.safe_load(agent_fm[1], aliases: false)
  assert(agent_meta.is_a?(Hash), "Claude agent frontmatter must be a mapping: #{agent_path}")
  stem = agent_path.basename(".md").to_s
  assert(agent_meta.fetch("name") == stem,
         "Claude agent name must match filename stem (#{stem}): #{agent_path}")
  assert(nonempty_string(agent_meta.fetch("description")),
         "Claude agent description is missing: #{agent_path}")
  assert(agent_meta.fetch("model") == "inherit",
         "Claude agent model must be inherit: #{agent_path}")
  assert_forbidden_keys(
    agent_meta,
    FORBIDDEN_CLAUDE_AGENT_FRONTMATTER,
    "Claude agent frontmatter (#{stem})"
  )
  if %w[operator support-operator].include?(stem)
    disallowed = parse_agent_tool_list(agent_meta["disallowedTools"])
    assert(disallowed.include?("Agent"),
           "Claude #{stem} agent must include Agent in disallowedTools: #{agent_path}")
  elsif %w[evaluator subagent-reviewer].include?(stem)
    tools = parse_agent_tool_list(agent_meta["tools"])
    assert(!tools.empty?, "Claude #{stem} agent must declare read-only tools allowlist: #{agent_path}")
    forbidden_tools = tools & FORBIDDEN_READONLY_AGENT_TOOLS
    assert(forbidden_tools.empty?,
           "Claude #{stem} agent tools must omit mutating tools (#{forbidden_tools.join(', ')}): #{agent_path}")
  end
  LocalReferences.check(agent_path, PLUGIN)
end

claude_adapter_path = PLUGIN.join("hosts/claude/adapter.md")
assert(!claude_adapter_path.symlink? && local_path(claude_adapter_path).file?,
       "Claude runtime adapter must exist as a regular non-symlink file: #{claude_adapter_path}")
LocalReferences.check(claude_adapter_path, PLUGIN)

host_runtime_adapter_path = PLUGIN.join("references/host-runtime-adapter.md")
host_profile_paths = HOST_MANIFESTS.keys.map do |host|
  [host, PLUGIN.join("references/hosts/#{host}.md")]
end

assert(!host_runtime_adapter_path.symlink? && local_path(host_runtime_adapter_path).file?,
       "Host runtime adapter contract must exist as a regular non-symlink file: #{host_runtime_adapter_path}")
host_profile_paths.each do |host, host_profile_path|
  assert(!host_profile_path.symlink? && local_path(host_profile_path).file?,
         "Host runtime profile (#{host}) must exist as a regular non-symlink file: #{host_profile_path}")
end

LocalReferences.check(host_runtime_adapter_path, PLUGIN)
host_profile_paths.each do |_host, host_profile_path|
  LocalReferences.check(host_profile_path, PLUGIN)
end

assert(local_path(PLUGIN.join(manifest.fetch("skills"))) == PLUGIN.join("skills"),
       "plugin skills path must resolve to its skill directory")
assert(manifest.fetch("hooks") == "./hosts/codex/hooks.json",
       "Codex manifest hooks must point to ./hosts/codex/hooks.json")
assert(local_path(PLUGIN.join(manifest.fetch("hooks"))).file?, "Codex hooks file is missing")

zcode_manifest = manifests.fetch("zcode")
assert(zcode_manifest.fetch("hooks") == "./hosts/zcode/hooks.json",
       "ZCode manifest hooks must point to ./hosts/zcode/hooks.json")
assert(local_path(PLUGIN.join(zcode_manifest.fetch("hooks"))).file?, "ZCode hooks file is missing")
assert_forbidden_keys(
  zcode_manifest,
  %w[agents channels lspServers outputStyles settings userConfig],
  "ZCode manifest"
)

mcp_path = manifest["mcpServers"]
if manifest.key?("mcpServers")
  assert(nonempty_string(mcp_path), "MCP declaration path must be a nonempty string")
  mcp = JSON.parse(read_file(PLUGIN.join(mcp_path)))
  servers = mcp.fetch("mcpServers")
  assert(servers.is_a?(Hash), "MCP servers must be a map")
  servers.each do |name, server|
    assert(nonempty_string(name) && server.is_a?(Hash), "MCP server must be a named object")
    command = server.fetch("command")
    assert(nonempty_string(command) && command.start_with?("./"), "bundled MCP command must be plugin-relative: #{name}")
    executable = local_path(PLUGIN.join(command))
    assert(executable.to_s.start_with?("#{PLUGIN}/"), "MCP command escapes plugin: #{name}")
    assert(executable.file? && executable.executable?, "MCP command is not executable: #{name}")
    assert(server.fetch("args").is_a?(Array), "MCP arguments must be an array: #{name}")
  end
end

FORBIDDEN_PLUGIN_PATHS.each do |relative|
  assert_absent(PLUGIN.join(relative), "forbidden plugin root path must be absent")
end

marketplace = JSON.parse(read_file(ROOT.join(".agents/plugins/marketplace.json")))
entries = marketplace.fetch("plugins")
assert(entries.is_a?(Array) && entries.length == 1, "marketplace must publish one plugin")
entry = entries.first
assert(entry.fetch("name") == manifest.fetch("name"), "marketplace plugin name mismatch")
assert(entry.dig("source", "source") == "local", "marketplace plugin source must be local")
assert(local_path(ROOT.join(entry.fetch("source").fetch("path"))) == PLUGIN,
       "marketplace source must resolve to the plugin directory")

claude_marketplace = JSON.parse(read_file(ROOT.join(".claude-plugin/marketplace.json")))
assert(claude_marketplace.fetch("name") == "root-kernel",
       "Claude/ZCode marketplace name must be root-kernel")
owner = claude_marketplace.fetch("owner")
assert(owner.is_a?(Hash) && nonempty_string(owner["name"]) && nonempty_string(owner["email"]),
       "Claude/ZCode marketplace owner must include name and email")
meta = claude_marketplace.fetch("metadata")
assert(meta.is_a?(Hash) && nonempty_string(meta["description"]),
       "Claude/ZCode marketplace metadata.description is missing")
assert_forbidden_keys(
  claude_marketplace,
  %w[version strict hooks commands agents $schema description],
  "Claude/ZCode marketplace"
)
claude_entries = claude_marketplace.fetch("plugins")
assert(claude_entries.is_a?(Array) && claude_entries.length == 1,
       "Claude/ZCode marketplace must publish one plugin")
claude_entry = claude_entries.first
assert(claude_entry.fetch("name") == manifest.fetch("name"),
       "Claude/ZCode marketplace plugin name mismatch")
assert(claude_entry.fetch("source") == "./plugins/aquarium",
       "Claude/ZCode marketplace plugin source must be ./plugins/aquarium")
assert(local_path(ROOT.join(claude_entry.fetch("source"))) == PLUGIN,
       "Claude/ZCode marketplace source must resolve to the plugin directory")
assert(nonempty_string(claude_entry.fetch("description")),
       "Claude/ZCode marketplace plugin description is missing")
assert_forbidden_keys(
  claude_entry,
  %w[version strict hooks commands agents],
  "Claude/ZCode marketplace entry"
)

skill_directories = Dir[PLUGIN.join("skills/*")].sort.map { |path| Pathname.new(path) }
assert(!skill_directories.empty?, "plugin has no skills")
skill_directories.each do |directory|
  path = directory.join("SKILL.md")
  content = read_file(path)
  frontmatter = content.match(/\A---\r?\n(.*?)\r?\n---(?:\r?\n|\z)/m)
  assert(frontmatter, "missing skill frontmatter: #{path}")
  metadata = YAML.safe_load(frontmatter[1], aliases: false)
  assert(metadata.is_a?(Hash), "skill metadata must be a mapping: #{path}")
  assert(metadata.fetch("name") == directory.basename.to_s, "skill name/path mismatch: #{path}")
  description = metadata.fetch("description")
  assert(nonempty_string(description), "skill description is missing: #{path}")
  assert(description.length <= MAX_SKILL_DESCRIPTION_CHARS,
         "skill description must be <= #{MAX_SKILL_DESCRIPTION_CHARS} chars (#{description.length}): #{path}")
  body_bytes = frontmatter.post_match.bytesize
  assert(body_bytes < MAX_SKILL_BODY_BYTES,
         "skill body must be under #{MAX_SKILL_BODY_BYTES} decimal bytes (#{body_bytes}): #{path}")

  ui_path = directory.join("agents/openai.yaml")
  ui = YAML.safe_load(read_file(ui_path), aliases: false)
  assert(nonempty_string(ui.fetch("interface").fetch("default_prompt")),
         "default prompt is missing: #{ui_path}")
  assert([true, false].include?(ui.fetch("policy").fetch("allow_implicit_invocation")),
         "implicit invocation policy must be boolean: #{ui_path}")
  if directory.basename.to_s == "dev-setup"
    assert(ui.fetch("policy").fetch("allow_implicit_invocation") == true,
           "repository setup must support natural-language selection: #{ui_path}")
  end
  if directory.basename.to_s == "mulgae-review"
    assert(ui.fetch("policy").fetch("allow_implicit_invocation") == false,
           "standalone Mulgae review must require explicit invocation: #{ui_path}")
  end
  if directory.basename.to_s == "herdr-review-repeat"
    assert(ui.fetch("policy").fetch("allow_implicit_invocation") == true,
           "standalone Herdr review follow-up must support implicit invocation: #{ui_path}")
  end
  if directory.basename.to_s == "initiative-commander"
    assert(metadata["disable-model-invocation"] == true,
           "initiative commander must disable model invocation: #{path}")
    assert(ui.fetch("policy").fetch("allow_implicit_invocation") == false,
           "initiative commander must require explicit invocation: #{ui_path}")
  end
end
assert(skill_directories.map { |d| d.basename.to_s }.include?("initiative-commander"),
       "plugin must bundle initiative-commander skill")

# Parse package data without inspecting Python source or duplicating workflow prose.
Dir[PLUGIN.join("**/*.{json,yaml,yml}")].sort.each do |filename|
  path = Pathname.new(filename)
  content = read_file(path)
  path.extname == ".json" ? JSON.parse(content) : YAML.safe_load(content, aliases: false)
end

agy_hooks = JSON.parse(read_file(PLUGIN.join("hooks.json")))
assert(agy_hooks.is_a?(Hash) && !agy_hooks.key?("hooks"),
       "AGY root hooks.json must use named top-level hook entries")
agy_gate = agy_hooks.fetch("aquarium-task-commit-gate")
assert(agy_gate.is_a?(Hash) && agy_gate.fetch("enabled") == true,
       "AGY aquarium-task-commit-gate hook must be enabled")
agy_pretool = agy_gate.fetch("PreToolUse")
assert(agy_pretool.is_a?(Array) && !agy_pretool.empty?, "AGY PreToolUse hooks are missing")
agy_pretool.each do |hook_group|
  assert(hook_group.is_a?(Hash), "AGY PreToolUse hook group must be an object")
  assert(hook_group.fetch("matcher") == "run_command", "AGY hook matcher must be run_command")
  Regexp.new(hook_group.fetch("matcher"))
  agy_group_hooks = hook_group.fetch("hooks")
  assert(agy_group_hooks.is_a?(Array) && !agy_group_hooks.empty?,
         "AGY PreToolUse hook group must contain at least one command hook")
  agy_group_hooks.each do |hook|
    assert(hook.fetch("type") == "command", "expected a command hook in AGY hooks.json")
    command = hook.fetch("command")
    assert(nonempty_string(command), "AGY hook command is missing")
    assert(!command.include?("${"), "AGY hook command must not use template variables")
    assert(!hook.key?("statusMessage"), "AGY hook must omit statusMessage")
    referenced = command.scan(/\.\/([^"\s]+)/).map(&:first)
    assert(!referenced.empty?, "AGY hook command must reference a plugin-relative script")
    referenced.each do |relative|
      assert(local_path(PLUGIN.join(relative)).file?, "AGY hook script is missing: #{relative}")
    end
  end
end

HOST_HOOK_VARS = {
  "hosts/claude/hooks.json" => "${CLAUDE_PLUGIN_ROOT}",
  "hosts/codex/hooks.json" => "${PLUGIN_ROOT}",
  "hosts/zcode/hooks.json" => "${ZCODE_PLUGIN_ROOT}"
}.freeze
ALL_HOOK_VARS = HOST_HOOK_VARS.values.freeze

HOST_HOOK_VARS.each do |relative_path, expected_var|
  hooks = JSON.parse(read_file(PLUGIN.join(relative_path)))
  pretool = hooks.fetch("hooks").fetch("PreToolUse")
  assert(pretool.is_a?(Array) && !pretool.empty?, "PreToolUse hooks are missing: #{relative_path}")
  pretool.each do |hook_group|
    matcher = hook_group.fetch("matcher")
    assert(matcher == "^Bash$", "host hook matcher must be ^Bash$: #{relative_path}")
    Regexp.new(matcher)
    group_hooks = hook_group.fetch("hooks")
    assert(group_hooks.is_a?(Array) && !group_hooks.empty?,
           "PreToolUse hook group has no command hooks: #{relative_path}")
    group_hooks.each do |hook|
      assert(hook.fetch("type") == "command", "expected a command hook: #{relative_path}")
      command = hook.fetch("command")
      assert(nonempty_string(command), "hook command is missing: #{relative_path}")
      assert(command.include?(expected_var),
             "hook command must use #{expected_var}: #{relative_path}")
      (ALL_HOOK_VARS - [expected_var]).each do |foreign_var|
        assert(!command.include?(foreign_var),
               "hook command must not reference #{foreign_var}: #{relative_path}")
      end
      escaped_var = Regexp.escape(expected_var)
      targets = command.scan(/#{escaped_var}\/([^"\s]+)/).map(&:first)
      assert(!targets.empty?, "hook command must reference a script under #{expected_var}: #{relative_path}")
      targets.each do |target|
        assert(local_path(PLUGIN.join(target)).file?, "hook script is missing: #{target}")
      end
    end
  end
end

managed = PLUGIN.join("assets/podway/procedures")
reusable = PLUGIN.join("assets/adaptive/reusable")
managed_counts = { "goal" => 15, "validation" => 17, "task" => 17,
                   "design" => 9, "war-room" => 9 }
managed_pairs = managed_counts.keys.map { |family| managed.join("aquarium-#{family}-v3.yaml") }
packaged_pairs = %w[handler squad].product(%w[goal validation]).map do |owner, family|
  reusable.join("epic-#{owner}-#{family}-v3.yaml")
end + [reusable.join("initiative-v3.yaml")]
control = reusable.join("task-goal-control-v3.yaml")
group_path = ->(base) { base.sub_ext("").to_s.sub(/-v3\z/, "-default-v3") + ".yaml" }
v3_bases = managed_pairs + packaged_pairs + [control]
v3_sources = v3_bases.map(&:to_s) + (managed_pairs + packaged_pairs).map(&group_path)
managed_sources = managed_pairs.map(&:to_s) + managed_pairs.map(&group_path)
assert(Dir.children(managed).map { |name| managed.join(name).to_s }.sort == managed_sources.sort,
       "unexpected managed Procedure inventory")
reusable_sources = v3_sources - managed_sources
reusable_bindings = (packaged_pairs + [control]).map { |path| path.sub_ext(".binding.json").to_s }
fragments = %w[common-epic-goal-v3.fragment.yaml common-epic-validation-v3.fragment.yaml
               conditional-ui-v3.fragment.json technical-review-v3.fragment.json documentation-v3.fragment.json]
assert(Dir.children(reusable).map { |name| reusable.join(name).to_s }.sort ==
       (reusable_sources + reusable_bindings + fragments.map { |name| reusable.join(name).to_s }).sort,
       "unexpected reusable Procedure inventory")
(reusable_bindings + fragments.map { |name| reusable.join(name).to_s }).each do |filename|
  definition = YAML.safe_load(read_file(Pathname.new(filename)), aliases: false)
  schema = reusable_bindings.include?(filename) ? "aquarium.procedure-binding/v3" : "aquarium.procedure-fragment/v3"
  assert(definition.fetch("schema") == schema, "unsupported reusable definition: #{filename}")
end
procedures = v3_sources.sort
parsed = {}
procedures.each do |filename|
  path = Pathname.new(filename)
  procedure = YAML.safe_load(read_file(path), aliases: false)
  parsed[filename] = procedure
  stem = path.basename(".yaml").to_s
  expected_schema = v3_bases.include?(path) ? "podway.procedure/v3" : "podway.execution-group/v1"
  assert(procedure.fetch("schema") == expected_schema, "unsupported procedure schema: #{path}")
  expected_id = path.dirname == reusable ? "aquarium-#{stem}" : stem
  assert(procedure.fetch("id") == expected_id, "procedure ID/path mismatch: #{path}")
  nodes = procedure.fetch("graph").fetch("nodes")
  ids = nodes.map { |node| node.fetch("id") }
  assert(!ids.empty? && ids.uniq == ids, "missing or duplicate procedure nodes: #{path}")
  targets = [procedure.fetch("graph").fetch("entry")]
  manual_rework = procedure.fetch("manual_rework", { "allowed_targets" => [] })
  targets.concat(manual_rework.fetch("allowed_targets"))
  nodes.each do |node|
    definition = procedure.fetch("node_definitions")[node.fetch("use")]
    assert(definition,
           "unknown node definition: #{path}:#{node.fetch('id')}")
    if definition.fetch("type") == "action"
      instructions = definition["instructions"]
      assert(instructions.is_a?(Array) && !instructions.empty? &&
             instructions.all? { |instruction| nonempty_string(instruction) },
             "action instructions are missing: #{path}:#{node.fetch('id')}")
    end
    targets << node["next"] if node.key?("next")
    node.fetch("routes", {}).each do |option, route|
      if route["effect"] == "replan"
        guards = definition.fetch("options").find { |entry| entry.fetch("id") == option }.fetch("guards")
        assert(route.keys == ["effect"] && !guards.empty?, "unguarded or targeted replan: #{path}")
        if expected_schema == "podway.procedure/v3"
          assert(procedure.fetch("execution_group").fetch("replan_decisions").include?(node.fetch("id")),
                 "unlisted Base replan: #{path}:#{node.fetch('id')}")
        end
      else
        targets << route.fetch("to")
      end
    end
    node.fetch("evidence_from", []).each do |evidence|
      if evidence.fetch("scope") == "local"
        targets << evidence.fetch("node")
      end
    end
    definition.fetch("options", []).each do |option|
      option.fetch("guards", []).each do |guard|
        selector = guard.fetch("evidence")
        assert(node.fetch("evidence_from", []).any? do |evidence|
          evidence["scope"] == selector.fetch("scope") && evidence["node"] == selector["node"] &&
            evidence.fetch("required", true) && evidence.fetch("items", []).include?(selector.fetch("item"))
        end, "unbound v3 guard: #{path}:#{node.fetch('id')}")
      end
    end
  end
  assert((targets - ids).empty?, "unresolved procedure node reference: #{path}")
end

def v3_suffix_ids(nodes, entry)
  by_id = nodes.to_h { |node| [node.fetch("id"), node] }
  reached = {}
  pending = [entry]
  until pending.empty?
    id = pending.pop
    next if reached[id]

    reached[id] = true
    placement = by_id.fetch(id)
    pending << placement["next"] if placement.key?("next")
    placement.fetch("routes", {}).each_value do |route|
      pending << route.fetch("to") if route.fetch("effect") == "advance"
    end
  end
  reached.keys
end

def validate_v3_roles(source, document, procedure)
  rows = source.fetch("binding").fetch("nodes").fetch(document)
  placements = procedure.fetch("graph").fetch("nodes")
  definitions = procedure.fetch("node_definitions")
  label = procedure.fetch("id")
  assert(rows.keys.sort == placements.map { |node| node.fetch("id") }.sort,
         "v3 binding placements do not match: #{label}")
  placements.each do |placement|
    id = placement.fetch("id")
    binding = rows.fetch(id)
    definition = definitions.fetch(placement.fetch("use"))
    kind = definition.fetch("type")
    fields = definition.fetch("items", []).map { |item| item.fetch("id") }
    assert(binding.fetch("kind") == kind, "v3 binding kind mismatch: #{label}:#{id}")
    if kind == "decision"
      assert(binding.fetch("role") == "coordinator", "v3 Decision must be Coordinator-owned: #{label}:#{id}")
    elsif fields.include?("assessment-verdict") || fields.include?("evaluator-applicability") ||
          id == "task-epic-contribution"
      assert(binding.fetch("role") == "evaluator" && binding.fetch("effects") == ["assessment"],
             "v3 assessment must be independently owned: #{label}:#{id}")
    elsif fields.include?("local-settlement-authority")
      assert(binding.fetch("role") == "coordinator", "v3 live settlement authority must be Coordinator-owned: #{label}")
    end
    definition.fetch("options", []).each do |option|
      option.fetch("guards", []).each do |guard|
        evidence = guard.fetch("evidence")
        next unless evidence.fetch("scope") == "local" && evidence.fetch("item").start_with?("assessment-", "evaluator-")

        assert(rows.fetch(evidence.fetch("node")).fetch("role") == "evaluator",
               "v3 evaluation guard must read an Evaluator: #{label}:#{id}")
      end
    end
    next unless document == "group"

    assert(!definition.key?("assessment") && !binding.fetch("effects").include?("finalization"),
           "v3 Group owns a Base-only effect or goal assessment: #{label}:#{id}")
    if %w[design diagnosis].include?(source.fetch("family"))
      assert(!binding.fetch("effects").include?("work"), "v3 research Group must be read-only: #{label}:#{id}")
    end
  end
end

asset_root = PLUGIN.join("assets")
v3_catalog = JSON.parse(read_file(asset_root.join("adaptive/known-sources-v3.json")))
assert(v3_catalog.fetch("schema") == "aquarium.known-procedure-sources/v3", "wrong known v3 source schema")
v3_records = v3_catalog.fetch("sources")
v3_bindings = v3_records.to_h { |source| [asset_root.join(source.fetch("package").fetch("base")), source] }
assert(v3_bindings.size == v3_records.size && v3_bindings.keys.sort == v3_bases.sort,
       "known v3 bindings do not cover exact Base inventory")

v3_bases.each do |base_path|
  base = parsed.fetch(base_path.to_s)
  paired_path = group_path.call(base_path == control ? managed.join("aquarium-task-v3.yaml") : base_path)
  group = parsed.fetch(paired_path)
  source = v3_bindings.fetch(base_path)
  package = source.fetch("package")
  assert(asset_root.join(package.fetch("group")).to_s == paired_path, "known v3 Group mismatch: #{base_path}")
  if package.key?("binding")
    file_binding = JSON.parse(read_file(asset_root.join(package.fetch("binding"))))
    assert(file_binding == source.fetch("binding"), "packaged v3 binding differs from catalog: #{base_path}")
  end
  validate_v3_roles(source, "base", base)
  validate_v3_roles(source, "group", group)
  boundary = base.fetch("execution_group")
  base_nodes = base.fetch("graph").fetch("nodes")
  group_nodes = group.fetch("graph").fetch("nodes")
  anchor = base_nodes.find { |node| node.fetch("id") == boundary.fetch("anchor") }
  assert(anchor && !anchor.key?("skip") && anchor["next"] == boundary.fetch("success_return"),
         "invalid execution Anchor: #{base_path}")
  anchor_definition = base.fetch("node_definitions").fetch(anchor.fetch("use"))
  assert(anchor_definition.fetch("type") == "action", "Anchor must be an Action: #{base_path}")
  anchor_items = anchor_definition.fetch("items").to_h { |item| [item.fetch("id"), item] }
  assert(boundary.fetch("plan_inputs").map { |id| anchor_items.fetch(id) } == group.fetch("plan_inputs"),
         "execution plan contract mismatch: #{base_path}")
  terminals = group_nodes.select { |node| node["terminal"] == true }
  assert(terminals.size == 1 && !terminals.first.key?("next"), "invalid Group terminal: #{base_path}")
  terminal = group.fetch("node_definitions").fetch(terminals.first.fetch("use"))
  assert(terminal.fetch("type") == "action" && terminal.fetch("items") == boundary.fetch("result_items"),
         "execution result contract mismatch: #{base_path}")
  family = base_path.basename(".yaml").to_s.delete_prefix("aquarium-").delete_suffix("-v3")
  governance = case family
               when "design"
                 %w[approve-diff apply-documents approve-application assess-goal closeout]
               when "war-room"
                 %w[approve-diff document approve-documentation assess-goal closeout]
               when /\Aepic-(handler|squad)-goal\z/
                 %w[task-acceptance task-commit-decision task-apply-records task-commit task-postcommit task-goal-outcome task-closeout]
               when /\Aepic-(handler|squad)-validation\z/
                 %w[epic-correction-acceptance epic-correction-commit-decision epic-correction-apply-records
                    epic-correction-commit epic-correction-postcommit epic-master-acceptance epic-master-decision
                    epic-apply-records epic-closeout-commit epic-postcommit epic-goal-outcome epic-closeout]
               when "initiative"
                 %w[master-final-acceptance assess-goal closeout]
               else
                 %w[approve-closeout assess-goal closeout]
               end
  suffix = v3_suffix_ids(base_nodes, boundary.fetch("success_return"))
  group_ids = group_nodes.map { |placement| placement.fetch("id") }
  base_binding = source.fetch("binding").fetch("nodes").fetch("base")
  governance.each do |id|
    assert(suffix.include?(id) && !group_ids.include?(id) && base_binding.fetch(id).fetch("role") == "coordinator",
           "v3 governance node must be Coordinator-owned in the Base suffix: #{base_path}:#{id}")
  end
  if family == "epic-squad-validation"
    integration = source.fetch("binding").fetch("nodes").fetch("group").fetch("epic-integration-assessment")
    slots = integration.fetch("role_slots")
    assert(slots.map { |slot| slot.fetch("role") }.sort == ["Epic Evaluator", "Task Operator", "Task Operator"] &&
           slots.map { |slot| slot.fetch("selector") }.uniq.size == 3,
           "Squad Validation must bind distinct EE and two TO integration slots")
  end
  checks = case family
           when "design", "war-room", "initiative" then []
           when "epic-squad-goal" then %w[task-plan-assessment-check epic-plan-assessment-check]
           else ["plan-assessment-check"]
           end
  assert(anchor_items.keys.grep(/plan-assessment-check\z/).sort == checks.sort,
         "wrong Anchor assessment items: #{base_path}")
  checks.each do |id|
    item = anchor_items.fetch(id)
    assert(item.fetch("type") == "check_result" && item.fetch("required") &&
           item.fetch("accepted_outcomes") == ["pass"], "unfenced plan check: #{base_path}:#{id}")
  end
  next unless managed_counts.key?(family)

  assert(base_nodes.size == 10 && group_nodes.size == managed_counts.fetch(family),
         "managed v3 node count mismatch: #{base_path}")
end

# This repository's installed Procedures follow the Aquarium release installed
# on the host, so each copy must be the package source of a released version.
tags, status = Open3.capture2("git", "-C", ROOT.to_s, "tag", "--list", "v*")
assert(status.success?, "could not list release tags")
released_procedures = Hash.new { |hash, name| hash[name] = [] }
tags.split.each do |tag|
  listing, status = Open3.capture2("git", "-C", ROOT.to_s, "ls-tree", tag, "--",
                                   "plugins/aquarium/assets/podway/procedures/")
  assert(status.success?, "could not list released procedures: #{tag}")
  listing.each_line do |line|
    entry, source = line.chomp.split("\t", 2)
    released_procedures[File.basename(source)] << entry.split.last
  end
end
Dir[ROOT.join(".podway/procedures/aquarium-*.yaml")].sort.each do |filename|
  installed, status = Open3.capture2("git", "-C", ROOT.to_s, "hash-object", "--no-filters", "--", filename)
  assert(status.success?, "could not hash installed procedure: #{filename}")
  assert(released_procedures[File.basename(filename)].include?(installed.strip),
         "installed procedure is not a released package source: #{filename}")
end

hero = local_path(PLUGIN.join("assets/hero.png"))
bytes = hero.binread(24)
assert(bytes.start_with?("\x89PNG\r\n\x1a\n".b), "hero asset must be PNG")
assert(bytes.byteslice(16, 8)&.unpack("NN") == [2172, 724], "hero asset dimensions are incorrect")

logo_svg = read_file(PLUGIN.join("assets/logo.svg"))
assert(logo_svg.include?("<svg") && logo_svg.include?("</svg>"), "logo.svg must be a valid SVG document")
viewbox_match = logo_svg.match(/viewBox="0 0 (\d+) (\d+)"/)
assert(viewbox_match && viewbox_match[1] == viewbox_match[2] && viewbox_match[1].to_i >= 128,
       "logo.svg must have a square 1:1 viewBox >= 128")
width_match = logo_svg.match(/\bwidth="(\d+)"/)
height_match = logo_svg.match(/\bheight="(\d+)"/)
assert(width_match && height_match && width_match[1] == height_match[1] && width_match[1].to_i >= 128,
       "logo.svg must have square 1:1 width and height >= 128")
assert(logo_svg.downcase.include?("#10c4be"), "logo.svg must use Aquarium brand color #10C4BE")

icon = local_path(PLUGIN.join(".claude-plugin/icon.png"))
icon_bytes = icon.binread(24)
assert(icon_bytes.start_with?("\x89PNG\r\n\x1a\n".b), "Claude directory icon must be PNG")
icon_w, icon_h = icon_bytes.byteslice(16, 8)&.unpack("NN")
assert(icon_w && icon_h && icon_w == icon_h && icon_w.between?(512, 2048),
       "Claude directory icon must be a 512..2048px square PNG")

plugin_readme = PLUGIN.join("README.md")
readme_words = read_file(plugin_readme).scan(/\b[\w'-]+\b/).length
assert(readme_words >= 40, "plugins/aquarium/README.md must contain at least 40 words (#{readme_words})")
LocalReferences.check(plugin_readme, PLUGIN)

agy_rule_path = PLUGIN.join("rules/aquarium-agy-runtime.md")
assert(!agy_rule_path.symlink? && local_path(agy_rule_path).file?,
       "AGY runtime adapter rule must exist as a regular file: #{agy_rule_path}")
agy_rule_content = read_file(agy_rule_path)
agy_rule_frontmatter = agy_rule_content.match(/\A---\r?\n(.*?)\r?\n---(?:\r?\n|\z)/m)
assert(agy_rule_frontmatter, "AGY runtime adapter rule is missing YAML frontmatter: #{agy_rule_path}")
agy_rule_meta = YAML.safe_load(agy_rule_frontmatter[1], aliases: false)
assert(agy_rule_meta.is_a?(Hash) && agy_rule_meta.fetch("trigger") == "model_decision",
       "AGY runtime adapter rule must set trigger: model_decision")
assert(nonempty_string(agy_rule_meta.fetch("description")),
       "AGY runtime adapter rule description is missing")
assert(!agy_rule_content.include?("~/.gemini/"),
       "AGY runtime adapter rule must not hardcode ~/.gemini/ paths")
LocalReferences.check(agy_rule_path, PLUGIN)

# Check tracked documentation present in the working tree, including staged additions.
# Untracked notes and ignored runtime evidence are not documentation authorities.
output, status = Open3.capture2("git", "-C", ROOT.to_s, "ls-files", "--cached",
                               "-z", "--", "*.md")
assert(status.success?, "cannot list source documentation")
output.split("\0").each do |relative|
  path = ROOT.join(relative)
  next unless path.exist? || path.symlink?
  boundary = path.to_s.start_with?("#{PLUGIN}/") ? PLUGIN : ROOT
  LocalReferences.check(path, boundary)
end

if ENV["AQUARIUM_VALIDATE_NATIVE_CLIS"] == "1"
  native_checks = [
    ["agy", %w[plugin validate --strict --json], PLUGIN.to_s, lambda { |stdout|
      report = JSON.parse(stdout)
      assert(report.fetch("findings").empty?, "agy plugin validate reported findings: #{stdout}")
    }],
    ["claude", %w[plugin validate --strict --json], PLUGIN.to_s, lambda { |stdout|
      report = JSON.parse(stdout)
      assert(report.fetch("success") == true && report.dig("manifest", "errors").empty? &&
             report.dig("manifest", "warnings").empty? && report.fetch("advice").empty?,
             "claude plugin validate failed: #{stdout}")
      provided_agents = report.dig("provides", "agents")
      assert(provided_agents.is_a?(Array) && provided_agents.sort == EXPECTED_CLAUDE_AGENT_NAMES,
             "claude plugin validate provides.agents mismatch: #{provided_agents.inspect}")
    }],
    ["claude", %w[plugin validate --profile directory --strict --json], PLUGIN.to_s, lambda { |stdout|
      report = JSON.parse(stdout)
      assert(report.fetch("success") == true && report.dig("directory", "findings").empty?,
             "claude directory validate failed: #{stdout}")
    }],
    ["claude", %w[plugin validate --strict --json], ROOT.to_s, lambda { |stdout|
      report = JSON.parse(stdout)
      assert(report.fetch("success") == true && report.dig("manifest", "errors").empty? &&
             report.dig("manifest", "warnings").empty?, "claude marketplace validate failed: #{stdout}")
    }],
    ["zcode", %w[plugins validate --json], PLUGIN.to_s, lambda { |stdout|
      report = JSON.parse(stdout)
      assert(report.fetch("ok") == true && report.fetch("diagnostics").empty?,
             "zcode plugin validate failed: #{stdout}")
    }],
    ["zcode", %w[plugins validate --json], ROOT.join(".claude-plugin/marketplace.json").to_s, lambda { |stdout|
      report = JSON.parse(stdout)
      assert(report.fetch("ok") == true && report.fetch("diagnostics").empty?,
             "zcode marketplace validate failed: #{stdout}")
    }]
  ]
  native_checks.each do |binary, args, target, verifier|
    _, which_status = Open3.capture2("which", binary)
    next unless which_status.success?

    if binary == "zcode"
      Dir.mktmpdir("aquarium-validate-zcode") do |zcode_storage|
        stdout, stderr, status = Open3.capture3({ "ZCODE_STORAGE_DIR" => zcode_storage }, binary, *args, target)
        assert(status.success?, "#{binary} #{args.join(' ')} #{target} failed: #{stderr}#{stdout}")
        verifier.call(stdout)
      end
    else
      stdout, stderr, status = Open3.capture3(binary, *args, target)
      assert(status.success?, "#{binary} #{args.join(' ')} #{target} failed: #{stderr}#{stdout}")
      verifier.call(stdout)
    end
  end
end

puts "validated #{skill_directories.length} skill packages, 4 host manifests, isolated hooks, local references, and procedure structure; skill behavior is not evaluated"
