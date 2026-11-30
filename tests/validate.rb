# frozen_string_literal: true

require "json"
require "open3"
require "pathname"
require "yaml"
require_relative "support/local_references"

ROOT = Pathname.new(__dir__).parent.expand_path
PLUGIN = ROOT.join("plugins/aquarium")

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

# Keep this validator structural. Master separately verifies skill behavior.
manifest = JSON.parse(read_file(PLUGIN.join(".codex-plugin/plugin.json")))
assert(manifest.fetch("name") == "aquarium", "plugin name must be aquarium")
assert(manifest.fetch("version") == "0.1.23", "plugin version must be 0.1.23")
release_tag = ENV.fetch("RELEASE_TAG", "")
assert(release_tag.empty? || release_tag == "v#{manifest.fetch('version')}",
       "release tag must match plugin version v#{manifest.fetch('version')}")
assert(nonempty_string(manifest.fetch("description")), "plugin description is missing")
assert(local_path(PLUGIN.join(manifest.fetch("skills"))) == PLUGIN.join("skills"),
       "plugin skills path must resolve to its skill directory")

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

marketplace = JSON.parse(read_file(ROOT.join(".agents/plugins/marketplace.json")))
entries = marketplace.fetch("plugins")
assert(entries.is_a?(Array) && entries.length == 1, "marketplace must publish one plugin")
entry = entries.first
assert(entry.fetch("name") == manifest.fetch("name"), "marketplace plugin name mismatch")
assert(entry.dig("source", "source") == "local", "marketplace plugin source must be local")
assert(local_path(ROOT.join(entry.fetch("source").fetch("path"))) == PLUGIN,
       "marketplace source must resolve to the plugin directory")

skill_directories = Dir[PLUGIN.join("skills/*")].sort.map { |path| Pathname.new(path) }
assert(!skill_directories.empty?, "plugin has no skills")
skill_directories.each do |directory|
  path = directory.join("SKILL.md")
  frontmatter = read_file(path).match(/\A---\r?\n(.*?)\r?\n---(?:\r?\n|\z)/m)
  assert(frontmatter, "missing skill frontmatter: #{path}")
  metadata = YAML.safe_load(frontmatter[1], aliases: false)
  assert(metadata.is_a?(Hash), "skill metadata must be a mapping: #{path}")
  assert(metadata.fetch("name") == directory.basename.to_s, "skill name/path mismatch: #{path}")
  assert(nonempty_string(metadata.fetch("description")), "skill description is missing: #{path}")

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
end

# Parse package data without inspecting Python source or duplicating workflow prose.
Dir[PLUGIN.join("**/*.{json,yaml,yml}")].sort.each do |filename|
  path = Pathname.new(filename)
  content = read_file(path)
  path.extname == ".json" ? JSON.parse(content) : YAML.safe_load(content, aliases: false)
end

hooks = JSON.parse(read_file(PLUGIN.join("hooks/hooks.json")))
hooks.fetch("hooks").fetch("PreToolUse").each do |hook_group|
  Regexp.new(hook_group.fetch("matcher"))
  hook_group.fetch("hooks").each do |hook|
    assert(hook.fetch("type") == "command", "expected a command hook")
    assert(nonempty_string(hook.fetch("command")), "hook command is missing")
    hook.fetch("command").scan(/\$\{PLUGIN_ROOT\}\/([^"\s]+)/).each do |(relative)|
      assert(local_path(PLUGIN.join(relative)).file?, "hook script is missing: #{relative}")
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
end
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
           when "design", "war-room" then []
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

puts "validated #{skill_directories.length} skill packages, metadata, local references, and procedure structure; skill behavior is not evaluated"
