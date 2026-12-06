from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import types
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "plugins/aquarium/skills/dev-setup-bundle/scripts/normalize_manifest.py"


class NormalizeManifestTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary_directory.name)
        self.repository_a = self.create_repository("repository-a")
        self.repository_b = self.create_repository("repository-b")
        (self.repository_a / "nested").mkdir()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def create_repository(self, name: str) -> Path:
        repository = self.base / name
        subprocess.run(
            ["git", "init", "--quiet", str(repository)],
            check=True,
            capture_output=True,
            text=True,
        )
        return repository

    def write_manifest(self, name: str, body: str) -> Path:
        path = self.base / name
        path.write_text(textwrap.dedent(body).lstrip(), encoding="utf-8")
        return path

    def run_script(
        self, manifest: Path | None = None, *, environment: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess[str]:
        arguments = [sys.executable, str(SCRIPT)]
        if manifest is not None:
            arguments.extend(["--manifest", str(manifest)])
        return subprocess.run(
            arguments,
            env=environment,
            check=False,
            capture_output=True,
            text=True,
        )

    def load_normalizer(self) -> types.ModuleType:
        spec = importlib.util.spec_from_file_location("normalize_manifest", SCRIPT)
        if spec is None or spec.loader is None:
            self.fail("could not load normalize_manifest.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def assert_error(
        self, result: subprocess.CompletedProcess[str], code: str
    ) -> dict[str, object]:
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        payload = json.loads(result.stderr)
        self.assertEqual(
            payload["schema_version"], "aquarium-dev-setup-bundle-error.v2"
        )
        self.assertEqual(payload["error"]["code"], code)
        return payload

    def test_sorage_mcp_global_union_and_local_override(self) -> None:
        manifest = self.write_manifest(
            "sorage.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [sorage]
              global_mcp: [sorage]
              agents_guidance: skip
            targets:
              - path: repository-a
              - path: repository-b
                local_mcp: [sorage]
        """,
        )
        result = self.run_script(manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["required_global_mcp"], ["sorage"])
        self.assertEqual(plan["targets"][0]["global_mcp"], ["sorage"])
        self.assertEqual(plan["targets"][1]["global_mcp"], [])
        self.assertEqual(plan["targets"][1]["local_mcp"], ["sorage"])

    def test_normalizes_ready_and_invalid_targets(self) -> None:
        manifest = self.write_manifest(
            "bundle.yaml",
            f"""
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [dolgorae, mulgae, gaori, sorage, podway, haepari, ouroboros, lora, deslop, humanizer, im-not-ai]
              global_mcp: [mulgae, gaori]
              agents_guidance: skip
            targets:
              - path: repository-a
                include: [sanho]
                exclude: [ouroboros]
                local_mcp: [mulgae]
                agents_guidance: propose
              - path: {self.repository_b}
              - path: missing-repository
            """,
        )

        result = self.run_script(manifest)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        plan = json.loads(result.stdout)
        self.assertEqual(plan["schema_version"], "aquarium-dev-setup-bundle-plan.v2")
        self.assertEqual(plan["manifest"]["path"], str(manifest.resolve()))
        self.assertEqual(
            plan["manifest"]["sha256"],
            hashlib.sha256(manifest.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            [target["status"] for target in plan["targets"]],
            ["ready", "ready", "invalid"],
        )
        first = plan["targets"][0]
        self.assertEqual(first["repository"], str(self.repository_a.resolve()))
        self.assertIn("sanho", first["tools"])
        self.assertIn("dolgorae", first["tools"])
        self.assertNotIn("ouroboros", first["tools"])
        self.assertEqual(first["local_mcp"], ["mulgae"])
        self.assertEqual(first["global_mcp"], ["gaori"])
        self.assertEqual(plan["required_global_mcp"], ["mulgae", "gaori"])
        self.assertEqual(first["agents_guidance"], "propose")
        self.assertEqual(plan["targets"][2]["reason_codes"], ["target_not_found"])
        self.assertEqual(
            plan["shared_tools"],
            [
                "sanho",
                "dolgorae",
                "mulgae",
                "gaori",
                "sorage",
                "podway",
                "haepari",
                "ouroboros",
                "lora",
                "deslop",
                "humanizer",
                "im-not-ai",
            ],
        )

    def test_v2_scopes_and_target_intent(self) -> None:
        manifest = self.write_manifest(
            "scopes.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae, gaori, sorage]
              global_mcp: [mulgae, gaori]
              mulgae_artist: false
              agents_guidance: skip
            targets:
              - path: repository-a
                local_mcp: [mulgae]
                sorage_project_slug: project-a
                mulgae_artist: true
              - path: repository-b
                local_mcp: [mulgae, gaori]
                sorage_project_slug: 웹-앱
            """,
        )
        plan = json.loads(self.run_script(manifest).stdout)
        self.assertEqual(plan["required_global_mcp"], ["gaori"])
        self.assertEqual(plan["targets"][0]["global_mcp"], ["gaori"])
        self.assertEqual(plan["targets"][0]["local_mcp"], ["mulgae"])
        self.assertTrue(plan["targets"][0]["mulgae_artist"])
        self.assertEqual(plan["targets"][1]["global_mcp"], [])
        self.assertEqual(plan["targets"][1]["local_mcp"], ["mulgae", "gaori"])
        self.assertFalse(plan["targets"][1]["mulgae_artist"])
        self.assertEqual(plan["targets"][1]["sorage_project_slug"], "웹-앱")

    def test_local_only_and_unselected_defaults_need_no_global_registration(
        self,
    ) -> None:
        manifest = self.write_manifest(
            "local-only.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: [mulgae, gaori]
              agents_guidance: skip
            targets:
              - path: repository-a
                local_mcp: [mulgae]
              - path: missing-repository
            """,
        )
        plan = json.loads(self.run_script(manifest).stdout)
        self.assertEqual(plan["required_global_mcp"], [])
        self.assertEqual(plan["targets"][0]["global_mcp"], [])
        self.assertEqual(plan["targets"][0]["local_mcp"], ["mulgae"])
        self.assertEqual(plan["targets"][1]["status"], "invalid")
        self.assertEqual(plan["targets"][1]["global_mcp"], ["mulgae"])

    def test_rejects_v1_scope_and_invalid_target_intent(self) -> None:
        base = textwrap.dedent("""
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae, sorage]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
        """).lstrip()
        cases = {
            "v1": ("schema: aquarium.dev-setup-bundle/v1", "unsupported_schema"),
            "old-default": ("  project_mcp: []", "unknown_key"),
            "old-target": ("    project_mcp_include: [mulgae]", "unknown_key"),
            "invalid-slug": (
                "    sorage_project_slug: Bad Slug",
                "invalid_sorage_slug",
            ),
            "null-slug": ("    sorage_project_slug: null", "invalid_sorage_slug"),
            "non-list": ("    local_mcp: mulgae", "invalid_type"),
            "duplicate": ("    local_mcp: [mulgae, mulgae]", "duplicate_value"),
            "unknown-mcp": ("    local_mcp: [unknown]", "unsupported_value"),
            "haepari-mcp": ("    local_mcp: [haepari]", "unsupported_value"),
            "haeryong-mcp": ("    local_mcp: [haeryong]", "unsupported_value"),
            "stack-diagram-mcp": (
                "    local_mcp: [stack-diagram]",
                "unsupported_value",
            ),
            "non-bool": ("    mulgae_artist: yes-ish", "invalid_type"),
            "old-mcp-map": ("    mcp: {mulgae: local}", "unknown_key"),
        }
        for name, (line, code) in cases.items():
            with self.subTest(name=name):
                if name == "v1":
                    body = base.replace("schema: aquarium.dev-setup-bundle/v2", line)
                elif name == "old-default":
                    body = base.replace("  global_mcp: []", "  global_mcp: []\n" + line)
                else:
                    body = base + line + "\n"
                self.assert_error(
                    self.run_script(self.write_manifest(f"{name}.yaml", body)), code
                )

        without_sorage = base.replace("[mulgae, sorage]", "[mulgae]")
        self.assert_error(
            self.run_script(
                self.write_manifest(
                    "slug-without-tool.yaml",
                    without_sorage + "    sorage_project_slug: project-a\n",
                )
            ),
            "invalid_sorage_selection",
        )
        without_mulgae = base.replace("[mulgae, sorage]", "[sorage]")
        self.assert_error(
            self.run_script(
                self.write_manifest(
                    "artist-without-tool.yaml",
                    without_mulgae + "    mulgae_artist: true\n",
                )
            ),
            "invalid_artist_selection",
        )

    def test_writing_skills_keep_installation_and_guidance_selection_separate(
        self,
    ) -> None:
        manifest = self.write_manifest(
            "writing-skills.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [humanizer, im-not-ai]
              global_mcp: []
              agents_guidance: propose
            targets:
              - path: repository-a
                exclude: [im-not-ai]
              - path: repository-b
                agents_guidance: skip
            """,
        )

        result = self.run_script(manifest)

        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["targets"][0]["tools"], ["humanizer"])
        self.assertEqual(plan["targets"][0]["agents_guidance"], "propose")
        self.assertEqual(plan["targets"][1]["tools"], ["humanizer", "im-not-ai"])
        self.assertEqual(plan["targets"][1]["agents_guidance"], "skip")
        self.assertEqual(plan["shared_tools"], ["humanizer", "im-not-ai"])

    def test_manifest_change_changes_digest(self) -> None:
        manifest = self.write_manifest(
            "digest.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
            """,
        )
        first = json.loads(self.run_script(manifest).stdout)
        manifest.write_text(
            manifest.read_text(encoding="utf-8").replace("skip", "propose"),
            encoding="utf-8",
        )
        second = json.loads(self.run_script(manifest).stdout)
        self.assertNotEqual(first["manifest"]["sha256"], second["manifest"]["sha256"])

    def test_duplicate_git_roots_are_all_invalid(self) -> None:
        manifest = self.write_manifest(
            "duplicate-root.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
              - path: repository-a/nested
            """,
        )
        result = self.run_script(manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["shared_tools"], [])
        self.assertTrue(
            all(
                target["status"] == "invalid"
                and target["reason_codes"] == ["duplicate_git_root"]
                for target in plan["targets"]
            )
        )

    def test_linked_worktrees_are_duplicate_git_roots(self) -> None:
        subprocess.run(
            [
                "git",
                "-C",
                str(self.repository_a),
                "-c",
                "user.name=Aquarium Test",
                "-c",
                "user.email=aquarium@example.invalid",
                "commit",
                "--quiet",
                "--allow-empty",
                "-m",
                "initial",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        linked_worktree = self.base / "repository-a-linked"
        subprocess.run(
            [
                "git",
                "-C",
                str(self.repository_a),
                "worktree",
                "add",
                "--quiet",
                "--detach",
                str(linked_worktree),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        manifest = self.write_manifest(
            "linked-worktrees.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
              - path: repository-a-linked
            """,
        )

        result = self.run_script(manifest)

        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertTrue(
            all(
                target["status"] == "invalid"
                and target["reason_codes"] == ["duplicate_git_root"]
                for target in plan["targets"]
            )
        )

    def test_ignores_repository_scoping_git_environment(self) -> None:
        plain_directory = self.base / "plain-directory"
        plain_directory.mkdir()
        manifest = self.write_manifest(
            "ambient-git.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: plain-directory
              - path: repository-a/nested
            """,
        )
        environment = os.environ.copy()
        invalid_config = self.base / "invalid-git-config"
        invalid_config.write_text("[invalid\n", encoding="utf-8")
        environment.update(
            {
                "GIT_CEILING_DIRECTORIES": str(self.repository_a),
                "GIT_COMMON_DIR": str(self.repository_b / ".git"),
                "GIT_CONFIG_GLOBAL": str(invalid_config),
                "GIT_CONFIG_SYSTEM": str(invalid_config),
                "GIT_DIR": str(self.repository_b / ".git"),
                "GIT_WORK_TREE": "/",
            }
        )

        result = self.run_script(manifest, environment=environment)

        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(
            [target["status"] for target in plan["targets"]],
            ["invalid", "ready"],
        )
        self.assertEqual(
            plan["targets"][0]["reason_codes"], ["target_not_git_repository"]
        )
        self.assertEqual(
            plan["targets"][1]["repository"], str(self.repository_a.resolve())
        )

    def test_selection_errors_do_not_probe_targets(self) -> None:
        git_call_log = self.base / "git-calls.log"
        shim_directory = self.base / "shim"
        shim_directory.mkdir()
        git_shim = shim_directory / "git"
        git_shim.write_text(
            '#!/bin/sh\nprintf called >> "$GIT_CALL_LOG"\nexit 1\n',
            encoding="utf-8",
        )
        git_shim.chmod(0o755)
        manifest = self.write_manifest(
            "late-selection-error.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae]
              global_mcp: []
              agents_guidance: skip
            targets:
              - path: repository-a
              - path: repository-b
                include: [gaori]
                exclude: [gaori]
            """,
        )
        environment = os.environ.copy()
        environment["GIT_CALL_LOG"] = str(git_call_log)
        environment["PATH"] = f"{shim_directory}{os.pathsep}{environment['PATH']}"

        result = self.run_script(manifest, environment=environment)

        self.assert_error(result, "conflicting_override")
        self.assertFalse(git_call_log.exists())

    def test_rejects_unsafe_or_ambiguous_yaml(self) -> None:
        cases = {
            "alias": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults: &defaults
                  tools: [mulgae]
                  global_mcp: []
                  agents_guidance: skip
                targets: *defaults
                """,
                "invalid_yaml",
            ),
            "duplicate-key": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults:
                  tools: [mulgae]
                  tools: [gaori]
                  global_mcp: []
                  agents_guidance: skip
                targets:
                  - path: repository-a
                """,
                "invalid_yaml",
            ),
            "merge-key": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults:
                  <<: {tools: [mulgae]}
                  global_mcp: []
                  agents_guidance: skip
                targets:
                  - path: repository-a
                """,
                "invalid_yaml",
            ),
            "unknown-key": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults:
                  tools: [mulgae]
                  global_mcp: []
                  agents_guidance: skip
                targets:
                  - path: repository-a
                unexpected: true
                """,
                "unknown_key",
            ),
            "conflicting-override": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults:
                  tools: [mulgae]
                  global_mcp: []
                  agents_guidance: skip
                targets:
                  - path: repository-a
                    include: [gaori]
                    exclude: [gaori]
                """,
                "conflicting_override",
            ),
            "unsupported-mcp": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults:
                  tools: [mulgae]
                  global_mcp: []
                  agents_guidance: skip
                targets:
                  - path: repository-a
                    local_mcp: [gaori]
                """,
                "invalid_mcp_selection",
            ),
            "unsupported-tool-mcp": (
                """
                schema: aquarium.dev-setup-bundle/v2
                defaults:
                  tools: [sorage]
                  global_mcp: [unknown]
                  agents_guidance: skip
                targets:
                  - path: repository-a
                """,
                "unsupported_value",
            ),
        }
        for name, (body, expected_code) in cases.items():
            with self.subTest(name=name):
                manifest = self.write_manifest(f"{name}.yaml", body)
                self.assert_error(self.run_script(manifest), expected_code)

    def test_rejects_missing_pyyaml_with_json_error(self) -> None:
        blocker = self.base / "missing-pyyaml"
        blocker.mkdir()
        (blocker / "yaml.py").write_text(
            'raise ModuleNotFoundError("No module named yaml", name="yaml")\n',
            encoding="utf-8",
        )
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(blocker)
        result = self.run_script(self.base / "unused.yaml", environment=environment)
        self.assert_error(result, "runtime_dependency_missing")

    def test_rejects_unsupported_pyyaml_with_json_error(self) -> None:
        blocker = self.base / "unsupported-pyyaml"
        blocker.mkdir()
        (blocker / "yaml.py").write_text('__version__ = "7.0.0"\n', encoding="utf-8")
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(blocker)
        result = self.run_script(self.base / "unused.yaml", environment=environment)
        payload = self.assert_error(result, "runtime_dependency_unsupported")
        self.assertIn("7.0.0", payload["error"]["message"])

    def test_rejects_unsupported_python(self) -> None:
        normalizer = self.load_normalizer()
        with (
            mock.patch.object(normalizer.sys, "version_info", (3, 9, 6)),
            self.assertRaises(normalizer.ManifestError) as raised,
        ):
            normalizer.require_python()
        self.assertEqual(raised.exception.code, "runtime_dependency_unsupported")
        self.assertIn("3.9.6", str(raised.exception))

    def test_argument_errors_are_json_only(self) -> None:
        self.assert_error(self.run_script(), "invalid_arguments")

    def test_v2_admits_haeryong_and_stack_diagram_tools_not_mcp(self) -> None:
        manifest = self.write_manifest(
            "haeryong-bundle.yaml",
            """
            schema: aquarium.dev-setup-bundle/v2
            defaults:
              tools: [mulgae, haeryong, stack-diagram]
              global_mcp: [mulgae]
              agents_guidance: propose
            targets:
              - path: repository-a
                exclude: [haeryong]
              - path: repository-b
                include: [sanho]
                agents_guidance: skip
            """,
        )
        result = self.run_script(manifest)
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual(plan["schema_version"], "aquarium-dev-setup-bundle-plan.v2")
        self.assertEqual(
            plan["shared_tools"], ["sanho", "mulgae", "haeryong", "stack-diagram"]
        )
        self.assertEqual(plan["required_global_mcp"], ["mulgae"])
        self.assertEqual(plan["targets"][0]["tools"], ["mulgae", "stack-diagram"])
        self.assertEqual(plan["targets"][0]["agents_guidance"], "propose")
        self.assertEqual(
            plan["targets"][1]["tools"],
            ["sanho", "mulgae", "haeryong", "stack-diagram"],
        )
        self.assertEqual(plan["targets"][1]["agents_guidance"], "skip")

        for tool_name in ("haeryong", "stack-diagram"):
            with self.subTest(global_mcp=tool_name):
                bad_manifest = self.write_manifest(
                    f"bad-global-mcp-{tool_name}.yaml",
                    f"""
                    schema: aquarium.dev-setup-bundle/v2
                    defaults:
                      tools: [{tool_name}]
                      global_mcp: [{tool_name}]
                      agents_guidance: skip
                    targets:
                      - path: repository-a
                    """,
                )
                self.assert_error(self.run_script(bad_manifest), "unsupported_value")


if __name__ == "__main__":
    unittest.main()
