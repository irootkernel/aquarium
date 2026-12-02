from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest import mock

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
BUNDLE_PATH = REPOSITORY / "tests/vm/host_bundle.py"
PROFILES_ROOT = REPOSITORY / "tests/vm/profiles"
STABLE_PROFILE_NAME = "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0.json"

GUEST_CONTEXT = {
    "schema": "aquarium.vm-guest-context/v1",
    "expected_guest_uuid": "11111111-2222-3333-4444-555555555555",
    "guest_home": "/Users/synthetic",
    "guest_path": "/Users/synthetic/.local/bin:/usr/bin:/bin",
    "guest_python": "/Users/synthetic/.local/share/uv/python/synthetic/bin/python3.14",
    "guest_codex": "/Users/synthetic/.local/bin/codex",
    "guest_podway": "/Users/synthetic/.local/bin/podway",
    "guest_marketplace_name": "synthetic-market",
}


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def load_validator():
    return load_module(
        "vm_profile_validator_bundle_unit",
        PROFILES_ROOT / "validate_profiles.py",
    )


class HostBundleTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-host-bundle-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        cls.repository = cls.work / "repository"
        cls.repository.mkdir()
        for argv in (
            ["init", "-q"],
            ["config", "user.name", "T"],
            ["config", "user.email", "t@example.invalid"],
        ):
            subprocess.run(["git", "-C", str(cls.repository), *argv], check=True)
        marketplace = cls.repository / ".agents/plugins"
        marketplace.mkdir(parents=True)
        (marketplace / "marketplace.json").write_text('{"name": "synthetic-market"}\n')
        plugin = cls.repository / "plugins/aquarium/.codex-plugin"
        plugin.mkdir(parents=True)
        (plugin / "plugin.json").write_text(
            '{"name": "aquarium", "version": "0.1.21"}\n'
        )
        status = cls.repository / "plugins/aquarium/tools/aquarium-status"
        status.mkdir(parents=True)
        (status / "install.py").write_text("# synthetic installer\n")
        # The harness lives inside the fixture repository: tracked files
        # are committed, and candidate-style untracked files appear after
        # the commit, exactly like development reality.
        cls.harness = cls.repository / "tests/vm/recipes"
        (cls.harness / "scenarios").mkdir(parents=True)
        (cls.harness / ".gitignore").write_text(".omc/\n__pycache__/\n")
        (cls.harness / "guest_main.py").write_text("print('synthetic')\n")
        (cls.harness / "recipe_lib.py").write_text("# synthetic library\n")
        (cls.harness / "guest_entry.sh").write_text("#!/bin/sh\nexit 0\n")
        (cls.harness / "guest_entry.sh").chmod(0o755)
        (cls.harness / "tracked.md").write_text("tracked harness input\n")
        (cls.harness / "scenarios/probe.md").write_text("scenario\n")
        (cls.harness / "scenarios/manual-hold.md").write_text("hold scenario\n")
        (cls.harness / "scenarios/podway-upgrade.md").write_text(
            "manual Podway upgrade\n"
        )
        (cls.harness / "scenarios/sorage-adoption.md").write_text("Sorage cases\n")
        (cls.harness / "scenarios/mulgae-adoption.md").write_text("Mulgae cases\n")
        (cls.harness / "scenarios/project-setup.md").write_text("Project setup cases\n")
        (cls.harness / "scenarios/haepari-combination.md").write_text(
            "Combination cases\n"
        )
        (cls.harness / "scenarios/epic-squad.md").write_text("native Squad cases\n")
        (cls.harness / "herdr_runtimes.py").write_text("# sealed Herdr recipe\n")
        (cls.harness / "scenarios/herdr-runtimes.md").write_text("Herdr cases\n")
        (cls.harness / "scenarios/epic-role-procedures.md").write_text(
            "Handler cases\n"
        )
        (cls.harness / "scenarios/role-foundations.md").write_text("foundation cases\n")
        (cls.harness / "scenarios/release-orchestration.md").write_text(
            "release role cases\n"
        )
        skills = cls.repository / "plugins/aquarium/skills/dev-setup"
        skills.mkdir(parents=True)
        (skills / "SKILL.md").write_text("synthetic released setup\n")
        (cls.harness / "scenarios/release-acceptance.md").write_text(
            "release-acceptance runbook\n"
        )
        subprocess.run(["git", "-C", str(cls.repository), "add", "."], check=True)
        subprocess.run(
            ["git", "-C", str(cls.repository), "commit", "-qm", "fixture"],
            check=True,
        )
        subprocess.run(
            ["git", "-C", str(cls.repository), "tag", "-a", "v0.1.21", "-m", "prior"],
            check=True,
        )
        (cls.harness / "untracked-notes.txt").write_text("untracked but visible\n")
        ignored = cls.harness / ".omc/state/sessions/s1/pre-tool-advisory-throttle.json"
        ignored.parent.mkdir(parents=True)
        ignored.write_text("{}\n")
        pycache = cls.harness / "__pycache__/guest_main.cpython-314.pyc"
        pycache.parent.mkdir(parents=True)
        pycache.write_bytes(b"\x00")
        cls.git_sha = subprocess.run(
            ["git", "-C", str(cls.repository), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        cls.artifact = cls.work / "artifact/marketplace"
        for relative, content in (
            (".agents/plugins/marketplace.json", '{"name": "synthetic-market"}\n'),
            ("plugins/aquarium/.codex-plugin/plugin.json", "{}\n"),
            ("plugins/aquarium/tools/aquarium-status/install.py", "# candidate\n"),
            ("plugins/aquarium/skills/dev-setup/SKILL.md", "# dev-setup\n"),
        ):
            target = cls.artifact / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content)
        sha12 = cls.git_sha[:12]
        (cls.artifact / "plugins/aquarium/.codex-plugin/plugin.json").write_text(
            json.dumps({"name": "aquarium", "version": f"0.1.21-dev.{sha12}"}, indent=2)
            + "\n"
        )
        cls.manifest = {
            "schema": "aquarium-dev-artifact-manifest/v1",
            "git_sha": cls.git_sha,
            "development_version": f"v0.1.21-dev.{sha12}",
            "artifact_path": "marketplace",
        }
        cls.module = load_module("vm_host_bundle_unit", BUNDLE_PATH)
        cls.module.HARNESS_ROOT = cls.harness
        cls.context_path = cls.work / "guest-context.json"
        cls.context_path.write_text(json.dumps(GUEST_CONTEXT))

    def build(self, suite: str = "install", **overrides):
        run_dir = Path(tempfile.mkdtemp(prefix="vm-run-", dir=str(self.work)))
        run_dir.chmod(0o700)
        parameters = {
            "run_dir": run_dir,
            "context_path": self.context_path,
            "suites_selection": suite,
            "resource_id": "synthetic-resource",
            "mode": "auto",
            "repository": self.repository,
            "candidate_sha": self.git_sha,
            "artifact_dir": self.artifact,
            "artifact_manifest": self.manifest,
        }
        parameters.update(overrides)
        if (
            suite
            in {
                "all",
                "podway-upgrade",
                "epic-squad",
                "epic-role-procedures",
                "release-acceptance",
                "release-orchestration",
                "haepari-combination",
                "role-foundations",
            }
            and "baseline_profile" not in overrides
        ):
            parameters["baseline_profile"] = self.baseline()
        with ExitStack() as patches:
            for argument, inventory, suites in (
                (
                    "podway_release",
                    "PODWAY_RELEASE_FILES",
                    {
                        "podway-upgrade",
                        "epic-squad",
                        "epic-role-procedures",
                        "release-acceptance",
                        "release-orchestration",
                        "haepari-combination",
                        "role-foundations",
                    },
                ),
                (
                    "podway_previous_release",
                    "PODWAY_PREVIOUS_RELEASE_FILES",
                    {"podway-upgrade", "all", "epic-role-procedures"},
                ),
            ):
                if suite not in suites or argument in overrides:
                    continue
                release = (run_dir / argument).resolve()
                hashes = {}
                for relative in getattr(self.module, inventory):
                    path = release / relative
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(f"synthetic {relative}\n".encode())
                    hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
                parameters[argument] = release
                patches.enter_context(mock.patch.object(self.module, inventory, hashes))
            if (
                suite in {"all", "haepari-combination"}
                and "combination_profile" not in overrides
            ):
                profile, source = self.combination(
                    parameters["baseline_profile"], parameters["podway_release"]
                )
                parameters.update(combination_profile=profile, combination_input=source)
            record = self.module.build_bundle(**parameters)
        return run_dir, record

    def combination(self, baseline, podway_release):
        document = json.loads(baseline.read_text())
        components = {row["name"]: row for row in document["components"]}
        if "guest-python" not in components:
            document["components"].append(
                {
                    "name": "guest-python",
                    "role": "guest",
                    "installation_scope": "guest-path",
                    "version": "3.14.8",
                }
            )
        source = Path(tempfile.mkdtemp(dir=self.work)).resolve()
        for name, relative in self.module.combination_binary_paths("0.1.0").items():
            path = source / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("synthetic " + name)
            path.chmod(0o755)
            digest = "sha256:" + hashlib.sha256(path.read_bytes()).hexdigest()
            if name == "haepari":
                components[name]["executable_sha256"] = digest
                components[name]["controller_service"]["binary_sha256"] = digest
                document_baseline = json.loads(baseline.read_text())
                row = next(
                    row
                    for row in document_baseline["components"]
                    if row["name"] == name
                )
                row.update(components[name])
                baseline.write_text(json.dumps(document_baseline))
            else:
                row = {
                    "name": name,
                    "role": "guest",
                    "installation_scope": "guest-path",
                    "executable_sha256": digest,
                    "pin": {"commit": "a" * 40},
                }
                document["components"].append(row)
        for name in self.module.COMBINATION_SKILLS:
            path = source / "skills" / name
            path.mkdir(parents=True)
            (path / "SKILL.md").write_text("synthetic " + name)
            skill = {
                "name": name,
                "installation_scope": "shared-agents-skills",
                "sha256": self.module.skill_tree_digest_from_directory(path),
                "digest_algorithm": "aquarium-skill-tree-sha256/v1",
            }
            if name == "use-haepari":
                components["haepari"]["skill_tree"] = skill
                document_baseline = json.loads(baseline.read_text())
                next(
                    row
                    for row in document_baseline["components"]
                    if row["name"] == "haepari"
                )["skill_tree"] = skill
                baseline.write_text(json.dumps(document_baseline))
            else:
                document["components"].append(
                    {
                        "name": name,
                        "role": "guest",
                        "installation_scope": "shared-agents-skills",
                        "pin": {"commit": "a" * 40},
                        "skill_tree": skill,
                    }
                )
        # Use the same release derivation as existing fixtures to create the
        # expected private profile without copying any real installed tool.
        sandbox = source.parent / (source.name + "-podway")
        self.module.seal_podway_release(podway_release, sandbox, document)
        shutil.rmtree(sandbox)
        document["profile_id"] = "proposed-stable-synthetic-combination"
        profile = source.parent / (source.name + "-profile.json")
        profile.write_text(json.dumps(document))
        return profile, source

    def slim_combination(self, run):
        raw = run / "bundle/dependencies/combination"
        profile = run / "bundle/profile/combination-original.json"
        components = {
            row["name"]: row for row in json.loads(profile.read_text())["components"]
        }
        slim = Path(tempfile.mkdtemp(dir=self.work)).resolve()
        shutil.copytree(raw / "skills", slim / "skills")
        custody = "/Users/synthetic/haepari-artifact-custody/task100-unit"
        tools = {}
        delivery = {}
        for name, relative in self.module.combination_binary_paths("0.1.0").items():
            component = components[name]
            row = {
                "binary_sha256": component["executable_sha256"].removeprefix("sha256:"),
                "binary_bytes": (raw / relative).stat().st_size,
                "source_commit": component.get("provenance", {}).get("tag_commit")
                or component.get("pin", {}).get("commit"),
            }
            if name in {"haepari", "sorage"}:
                url = (
                    "https://github.com/irootkernel/haepari/releases/download/v0.1.0/haepari-0.1.0-darwin-arm64.tar.gz"
                    if name == "haepari"
                    else self.module.SORAGE_COMBINATION_URL
                )
                delivery[name] = {
                    **row,
                    "mode": "official-download",
                    "url": url,
                    "checksum_url": url + ".sha256",
                    "download_sha256": component.get("archive_sha256")
                    if name == "haepari"
                    else row["binary_sha256"],
                    "member": "haepari-0.1.0-darwin-arm64/haepari"
                    if name == "haepari"
                    else None,
                }
            else:
                tools[name] = row
                delivery[name] = {
                    **row,
                    "mode": "guest-custody",
                    "custody_root": custody,
                    "manifest_file": "custody-manifest.json",
                }
        manifest = slim / "custody-manifest.json"
        manifest.write_text(json.dumps({"custody_root": custody, "tools": tools}))
        digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
        for row in delivery.values():
            if row["mode"] == "guest-custody":
                row["manifest_sha256"] = digest
        (slim / "delivery.json").write_text(json.dumps(delivery))
        return profile, slim

    def test_slim_delivery_seals_declarations_and_full_skills_without_raw_binaries(
        self,
    ):
        run, _ = self.build("haepari-combination", mode="manual")
        profile, slim = self.slim_combination(run)
        loaded = self.module.load_combination(profile, slim)
        self.assertEqual(
            set(self.module.combination_binary_paths("0.1.0")), set(loaded["delivery"])
        )
        self.assertFalse(
            any(
                name.startswith(("bin/", "official/", "containers/"))
                for name in loaded["files"]
            )
        )
        new, _ = self.build(
            "haepari-combination",
            mode="manual",
            baseline_profile=run / "bundle/profile/stable.json",
            combination_profile=profile,
            combination_input=slim,
        )
        inputs = json.loads((new / "bundle/harness/inputs.json").read_text())
        self.assertEqual(loaded["delivery"], inputs["combination"]["delivery"])
        self.assertEqual(
            json.loads(profile.read_text())["components"],
            json.loads((new / "bundle/profile/combination-original.json").read_text())[
                "components"
            ],
        )

    def test_slim_delivery_rejects_invalid_pins_urls_and_unsealed_custody(self):
        run, _ = self.build("haepari-combination", mode="manual")
        for fault in ("binary", "source", "url", "manifest"):
            with self.subTest(fault=fault):
                profile, slim = self.slim_combination(run)
                path = slim / "delivery.json"
                delivery = json.loads(path.read_text())
                if fault == "binary":
                    delivery["mulgae"]["binary_sha256"] = "a" * 64
                elif fault == "source":
                    delivery["sanho"]["source_commit"] = "b" * 40
                elif fault == "url":
                    delivery["sorage"]["url"] = "https://example.invalid/artifact"
                else:
                    delivery["gaori"]["manifest_sha256"] = "c" * 64
                path.write_text(json.dumps(delivery))
                with self.assertRaises(self.module.BundleError):
                    self.module.load_combination(profile, slim)

    def test_combination_uses_selected_haepari_release(self):
        run, _ = self.build("haepari-combination", mode="manual")
        profile, slim = self.slim_combination(run)
        document = json.loads(profile.read_text())
        haepari = next(
            row for row in document["components"] if row["name"] == "haepari"
        )
        haepari["version"] = "0.1.1"
        haepari["provenance"]["release_tag"] = "v0.1.1"
        haepari["provenance"]["tag_commit"] = "c" * 40
        haepari["archive_sha256"] = haepari["provenance"]["archive_sha256"] = "d" * 64
        haepari["controller_service"]["plan"]["schema"] = (
            "haepari.release-service-plan/v2"
        )
        profile.write_text(json.dumps(document))
        path = slim / "delivery.json"
        delivery = json.loads(path.read_text())
        legacy = delivery["haepari"]
        url = "https://github.com/irootkernel/haepari/releases/download/v0.1.1/haepari-0.1.1-darwin-arm64.tar.gz"
        selected = {
            **legacy,
            "url": url,
            "checksum_url": url + ".sha256",
            "download_sha256": "d" * 64,
            "member": "haepari-0.1.1-darwin-arm64/haepari",
            "source_commit": "c" * 40,
        }
        delivery["haepari"] = selected
        path.write_text(json.dumps(delivery))
        self.assertEqual(
            self.module.load_combination(profile, slim)["delivery"]["haepari"], selected
        )
        for field in (
            "url",
            "checksum_url",
            "member",
            "download_sha256",
            "source_commit",
            "binary_sha256",
        ):
            with self.subTest(field=field):
                delivery["haepari"] = {**selected, field: "mismatch"}
                path.write_text(json.dumps(delivery))
                with self.assertRaises(self.module.BundleError):
                    self.module.load_combination(profile, slim)
        delivery["haepari"] = legacy
        path.write_text(json.dumps(delivery))
        with self.assertRaises(self.module.BundleError):
            self.module.load_combination(profile, slim)

    def test_slim_delivery_refuses_malformed_json_and_wrong_object_shapes(self):
        run, _ = self.build("haepari-combination", mode="manual")
        for fault in (
            "delivery-json",
            "delivery-object",
            "delivery-row",
            "custody-json",
            "custody-object",
            "custody-tools",
            "custody-row",
        ):
            with self.subTest(fault=fault):
                profile, slim = self.slim_combination(run)
                path = slim / "delivery.json"
                delivery = json.loads(path.read_text())
                if fault == "delivery-json":
                    path.write_text("{")
                elif fault == "delivery-object":
                    path.write_text("[]")
                elif fault == "delivery-row":
                    delivery["mulgae"] = []
                    path.write_text(json.dumps(delivery))
                else:
                    manifest = slim / "custody-manifest.json"
                    value = json.loads(manifest.read_text())
                    if fault == "custody-json":
                        manifest.write_text("{")
                    elif fault == "custody-object":
                        manifest.write_text("[]")
                    else:
                        if fault == "custody-tools":
                            value["tools"] = []
                        else:
                            value["tools"]["mulgae"] = []
                        manifest.write_text(json.dumps(value))
                    digest = hashlib.sha256(manifest.read_bytes()).hexdigest()
                    for row in delivery.values():
                        if row["mode"] == "guest-custody":
                            row["manifest_sha256"] = digest
                    path.write_text(json.dumps(delivery))
                with self.assertRaises(self.module.BundleError):
                    self.module.load_combination(profile, slim)

    def test_slim_delivery_rejects_raw_duplicate_payload_and_modified_skill(self):
        run, _ = self.build("haepari-combination", mode="manual")
        for fault in ("payload", "skill"):
            with self.subTest(fault=fault):
                profile, slim = self.slim_combination(run)
                if fault == "payload":
                    (slim / "bin").mkdir()
                    (slim / "bin/mulgae").write_text("undeclared duplicate")
                else:
                    (slim / "skills/use-gaori/reference-extra.md").write_text(
                        "unmatched full tree"
                    )
                with self.assertRaises(self.module.BundleError):
                    self.module.load_combination(profile, slim)

    def test_combination_requires_both_explicit_inputs(self):
        with self.assertRaisesRegex(
            self.module.BundleError, "profile and complete input"
        ):
            self.build("haepari-combination", mode="manual", combination_profile=None)

    def test_combination_seals_full_inputs_and_separate_host_provenance(self):
        run, record = self.build("haepari-combination", mode="manual")
        inputs = json.loads((run / "bundle/harness/inputs.json").read_text())
        profile = json.loads(
            (run / "bundle/profile/combination-candidate.json").read_text()
        )
        self.assertEqual([], load_validator().validate_profile(profile))
        self.assertEqual(
            {"product_absent", "prior_version"},
            {state["kind"] for state in profile["starting_states"]},
        )
        self.assertEqual(
            inputs["combination"]["candidate_profile_sha256"],
            hashlib.sha256(
                (run / "bundle/profile/combination-candidate.json").read_bytes()
            ).hexdigest(),
        )
        for relative, digest in inputs["combination"]["files"].items():
            self.assertEqual(
                digest,
                hashlib.sha256(
                    (run / "bundle/dependencies/combination" / relative).read_bytes()
                ).hexdigest(),
            )
        self.assertEqual(
            {
                "host_bundle.py",
                "host_wrapper.py",
                "host_suites.json",
                "candidate_artifact.py",
            },
            set(inputs["host_harness_sha256"]),
        )
        spec = json.loads((run / record["jobs"][0]["spec"]).read_text())
        self.assertEqual(profile["profile_id"], spec["environment"]["profile_id"])
        self.assertNotIn(
            "results/haepari-combination/q-result.json",
            spec["workload"]["required_outputs"],
        )

    def test_combination_refuses_changed_binary_skill_and_unsafe_members(self):
        for fault in ("binary", "skill-reference", "symlink", "missing-component"):
            with self.subTest(fault=fault):
                run, _record = self.build("haepari-combination", mode="manual")
                source = run / "bundle/dependencies/combination"
                profile = run / "bundle/profile/combination-original.json"
                if fault == "binary":
                    (source / "bin/gaori").write_text("other candidate")
                elif fault == "skill-reference":
                    (source / "skills/use-gaori/unpinned-reference.md").write_text(
                        "changed complete tree"
                    )
                elif fault == "symlink":
                    (source / "foreign-link").symlink_to(source / "bin/gaori")
                else:
                    document = json.loads(profile.read_text())
                    document["components"] = [
                        row
                        for row in document["components"]
                        if row["name"] != "use-gaori-status"
                    ]
                    profile.write_text(json.dumps(document))
                with self.assertRaises(self.module.BundleError):
                    self.module.load_combination(profile, source)

    def test_combination_consumes_current_explicit_codex_version(self):
        baseline = self.baseline()
        document = json.loads(baseline.read_text())
        next(row for row in document["components"] if row["name"] == "codex")[
            "version"
        ] = "0.167.2"
        baseline.write_text(json.dumps(document))
        run, _record = self.build(
            "haepari-combination", mode="manual", baseline_profile=baseline
        )
        profile = json.loads(
            (run / "bundle/profile/combination-candidate.json").read_text()
        )
        self.assertEqual(
            "0.167.2",
            next(row for row in profile["components"] if row["name"] == "codex")[
                "version"
            ],
        )

    def test_baseline_still_requires_released_plugin_provenance(self):
        profile = self.baseline()
        document = json.loads(profile.read_text())
        next(row for row in document["components"] if row["name"] == "aquarium-plugin")[
            "provenance"
        ] = {}
        profile.write_text(json.dumps(document))
        with self.assertRaises(self.module.BundleError):
            self.build("install", baseline_profile=profile)

    def baseline(self):
        document = json.loads(
            (PROFILES_ROOT / self.module.STABLE_PROFILE_NAME).read_text()
        )
        plugin = next(
            row for row in document["components"] if row["name"] == "aquarium-plugin"
        )
        plugin["provenance"]["tag_commit"] = self.git_sha
        plugin["skill_tree"]["sha256"] = self.module.skill_tree_digest_from_directory(
            self.repository / "plugins/aquarium/skills"
        )
        path = Path(tempfile.mkdtemp(dir=self.work)).resolve() / "baseline.json"
        path.write_text(json.dumps(document, indent=2) + "\n")
        return path

    def test_task211_squad_channel_rejects_dirty_harness_before_sealing(self):
        with self.assertRaisesRegex(self.module.BundleError, "clean exact candidate"):
            self.build("squad-channel", mode="manual", baseline_profile=None)

    def test_squad_channel_refuses_older_or_unsealed_podway_baseline(self):
        clean = Path(tempfile.mkdtemp(prefix="squad-baseline-", dir=self.work))
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        profile = self.baseline()
        baseline = json.loads(profile.read_text())
        podway = next(row for row in baseline["components"] if row["name"] == "podway")
        current_release = (self.work / "sealed-podway").resolve()
        older_release = (self.work / "unsealed-podway").resolve()
        older_release.mkdir()
        for version, previous in (
            ("v0.2.14", None),
            ("v0.2.16", None),
            ("v0.2.16", older_release),
        ):
            with self.subTest(version=version, input=previous):
                podway.update(version=version, executable_sha256="sha256:" + "a" * 64)
                profile.write_text(json.dumps(baseline))
                with self.assertRaisesRegex(
                    self.module.BundleError, "matching sealed Podway"
                ):
                    self.build(
                        "squad-channel",
                        mode="manual",
                        repository=clean,
                        baseline_profile=profile,
                        podway_release=current_release,
                        podway_previous_release=previous,
                    )
        podway["version"] = "v0.2.17"
        podway["executable_sha256"] = (
            "sha256:" + self.module.PODWAY_PREVIOUS_RELEASE_FILES["bin/podway"]
        )
        profile.write_text(json.dumps(baseline))
        hashes = {}
        for relative in self.module.PODWAY_RELEASE_FILES:
            path = current_release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f"synthetic {relative}\n")
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        with (
            mock.patch.object(self.module, "PODWAY_RELEASE_FILES", hashes),
            self.assertRaisesRegex(
                self.module.BundleError, "exact archive, provenance"
            ),
        ):
            self.build(
                "squad-channel",
                mode="manual",
                repository=clean,
                baseline_profile=profile,
                podway_release=current_release,
                podway_previous_release=older_release,
            )

    def test_upgrade_suites_require_explicit_released_baseline(self):
        for suite in (
            "podway-upgrade",
            "epic-squad",
            "release-acceptance",
            "release-orchestration",
        ):
            with self.subTest(suite=suite), self.assertRaises(self.module.BundleError):
                self.build(suite, mode="manual", baseline_profile=None)

    def test_upgrade_requires_previous_input_before_sealing(self):
        with self.assertRaises(self.module.BundleError):
            self.build("podway-upgrade", mode="manual", podway_previous_release=None)

    def test_release_baseline_refuses_missing_or_mismatched_writer_input(self):
        for fault in ("missing", "wrong-digest"):
            profile = self.baseline()
            document = json.loads(profile.read_text())
            podway = next(
                row for row in document["components"] if row["name"] == "podway"
            )
            podway.update(version="v0.2.16", executable_sha256="sha256:" + "a" * 64)
            profile.write_text(json.dumps(document))
            parameters = {"baseline_profile": profile}
            release = self.work / f"baseline-{fault}-previous"
            hashes = {}
            for relative in self.module.PODWAY_PREVIOUS_RELEASE_FILES:
                path = release / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f"previous {relative}\n".encode())
                hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
            if fault == "wrong-digest":
                parameters["podway_previous_release"] = release
            with (
                self.subTest(fault=fault),
                mock.patch.object(self.module, "PODWAY_PREVIOUS_RELEASE_FILES", hashes),
                self.assertRaises(self.module.BundleError),
            ):
                self.build("release-acceptance", mode="manual", **parameters)

    def test_feature_and_release_acceptance_seal_exact_optional_profile(self):
        for name in ("release-orchestration", "release-acceptance", "manual-hold"):
            profile = self.baseline()
            run_dir, record = self.build(name, mode="manual", baseline_profile=profile)
            self.assertEqual(
                (run_dir / "bundle/profile/stable.json").read_bytes(),
                profile.read_bytes(),
            )
            spec = json.loads((run_dir / "spec-0.json").read_text())
            self.assertEqual(record["declared_suites"], [name])
            self.assertIn("profile/stable.json", spec["input"]["selected_files"])
            if name == "release-orchestration":
                self.assertEqual(len(spec["workload"]["required_outputs"]), 34)

    def test_optional_profile_refuses_symlink_version_and_source_pin_drift(self):
        for fault in ("symlink", "version", "commit", "tree"):
            profile = self.baseline()
            document = json.loads(profile.read_text())
            plugin = next(
                row
                for row in document["components"]
                if row["name"] == "aquarium-plugin"
            )
            if fault == "symlink":
                link = profile.with_name("link.json")
                link.symlink_to(profile)
                profile = link
            elif fault == "version":
                plugin["version"] = "0.1.22"
            elif fault == "commit":
                plugin["provenance"]["tag_commit"] = "f" * 40
            else:
                plugin["skill_tree"]["sha256"] = "0" * 64
            if fault != "symlink":
                profile.write_text(json.dumps(document))
            with self.assertRaises(self.module.BundleError):
                self.build("manual-hold", mode="manual", baseline_profile=profile)

    def test_release_acceptance_requires_verified_podway_input(self):
        with self.assertRaises(self.module.BundleError):
            self.build(suite="release-acceptance", mode="manual", podway_release=None)

    def test_role_foundations_seals_manual_entrypoint_and_refuses_invalid_inputs(self):
        clean = Path(tempfile.mkdtemp(prefix="role-bundle-", dir=self.work))
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        self.module._git(clean, "config", "status.showUntrackedFiles", "no")
        harness = clean / "tests/vm/recipes"
        ignored = harness / ".omc/local.txt"
        ignored.parent.mkdir()
        ignored.write_text("ignored fixture\n")
        hidden = harness / "guest_main.py"
        committed = hidden.read_bytes()
        self.module._git(
            clean,
            "update-index",
            "--assume-unchanged",
            "tests/vm/recipes/guest_main.py",
        )
        hidden.write_bytes(b"# hidden worktree change\n")
        self.assertEqual(
            self.module._git(
                clean, "status", "--porcelain=v1", "--untracked-files=all"
            ),
            "",
        )
        with mock.patch.object(self.module, "HARNESS_ROOT", clean / "tests/vm/recipes"):
            run, record = self.build(
                "role-foundations", mode="manual", repository=clean
            )
            spec = json.loads((run / "spec-0.json").read_text())
            bundle = run / "bundle"
            inputs = json.loads((bundle / "harness/inputs.json").read_text())
            self.assertIs(inputs["candidate"]["dirty_harness_snapshot"], False)
            sealed = bundle / "harness/tests/vm/recipes"
            self.assertEqual((sealed / hidden.name).read_bytes(), committed)
            self.assertFalse((sealed / ".omc").exists())
            self.assertEqual(record["declared_suites"], ["role-foundations"])
            self.assertEqual(spec["mode"], "manual")
            self.assertEqual(
                spec["effects"],
                {
                    "mode": "live",
                    "authorization_reference": "epic-042-task193-explicit-vm-test-authority",
                },
            )
            self.assertEqual(
                spec["workload"]["argv"],
                [
                    "/bin/sh",
                    "tests/vm/recipes/guest_entry.sh",
                    "--suite",
                    "role-foundations",
                    "--phase",
                    "prepare",
                ],
            )
            manual = spec["manual"]
            self.assertEqual(
                manual["required_scenarios"],
                [
                    "legacy-non-regression",
                    "document-update-discovery",
                    "installed-role-helper",
                    "scoped-design",
                ],
            )
            self.assertIn(manual["scenario_document"], spec["input"]["selected_files"])
            self.assertIn(
                "harness/tests/vm/recipes/guest_entry.sh",
                spec["input"]["selected_files"],
            )
            self.assertIn(
                "profile/podway-candidate.json", spec["input"]["selected_files"]
            )
            self.assertEqual(
                {Path(path).name for path in spec["workload"]["required_outputs"]},
                {
                    "prepared.json",
                    "fixture.json",
                    "legacy-baseline.json",
                    "candidate.json",
                    "legacy-non-regression.json",
                    "document-update-discovery.json",
                    "installed-role-helper.json",
                    "scoped-design.json",
                    "stage-evidence.json",
                    "consumer-cleanup.json",
                    "inventories.json",
                    "result.json",
                },
            )
            for argument in ("baseline_profile", "podway_release"):
                with (
                    self.subTest(argument=argument),
                    self.assertRaises(self.module.BundleError),
                ):
                    self.build(
                        "role-foundations",
                        mode="manual",
                        repository=clean,
                        **{argument: None},
                    )
            profile = self.baseline()
            baseline = json.loads(profile.read_text())
            podway = next(
                row for row in baseline["components"] if row["name"] == "podway"
            )
            podway.update(version="v0.2.17", executable_sha256="sha256:" + "0" * 64)
            profile.write_text(json.dumps(baseline))
            with self.assertRaisesRegex(
                self.module.BundleError, "matching sealed Podway"
            ):
                self.build(
                    "role-foundations",
                    mode="manual",
                    repository=clean,
                    baseline_profile=profile,
                )
            declarations = self.module.load_suites()
            declarations["suites"]["role-foundations"]["authorization_reference"] = ""
            with (
                mock.patch.object(
                    self.module, "load_suites", return_value=declarations
                ),
                self.assertRaisesRegex(
                    self.module.BundleError, "authorization_reference is required"
                ),
            ):
                self.build("role-foundations", mode="manual", repository=clean)
        with self.assertRaisesRegex(self.module.BundleError, "clean exact candidate"):
            self.build("role-foundations", mode="manual")

    def test_build_seals_inputs_and_builds_v2_specs(self):
        run_dir, record = self.build()
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertEqual(spec["schema"], "haepari.job/v2")
        self.assertEqual(spec["resource_id"], "synthetic-resource")
        self.assertEqual(spec["effects"]["mode"], "live")
        self.assertEqual(spec["provenance"]["evidence_class"], "development")
        self.assertEqual(
            record["installation_binding"]["development_version"],
            self.manifest["development_version"],
        )
        for name in spec["input"]["selected_files"]:
            self.assertTrue((run_dir / "bundle" / name).is_file(), name)
        self.assertEqual(
            spec["input"]["inventory_digest"],
            record["installation_binding"]["inventory_digest"],
        )
        inputs = json.loads((run_dir / "bundle/harness/inputs.json").read_text())
        self.assertIn("harness/inputs.json", spec["input"]["selected_files"])
        self.assertEqual(
            inputs["candidate"]["artifact_tree_sha256"],
            spec["provenance"]["candidate_digest"],
        )
        self.assertEqual(
            inputs["harness_tree_sha256"], spec["provenance"]["tests_digest"]
        )
        self.assertTrue((run_dir / "bundle/checkout.bundle").is_file())
        sealed_manifest = json.loads(
            (run_dir / "bundle/artifact-manifest.json").read_text()
        )
        self.assertEqual(sealed_manifest["git_sha"], self.git_sha)
        self.assertIn("artifact-manifest.json", spec["input"]["selected_files"])

        self.assertTrue(
            (
                run_dir
                / "bundle/prior-artifact/plugins/aquarium/.codex-plugin/plugin.json"
            ).is_file()
        )
        candidate_profile = (run_dir / "bundle/profile/candidate.json").read_bytes()
        self.assertEqual(
            hashlib.sha256(candidate_profile).hexdigest(),
            spec["environment"]["profile_digest"],
        )

    def test_candidate_binary_is_derived_from_the_sealed_archive(self):
        run_dir, _ = self.build("podway-upgrade", mode="manual")
        spec = json.loads((run_dir / "spec-0.json").read_text())
        inputs = json.loads((run_dir / "bundle/harness/inputs.json").read_text())
        release = inputs["podway_upgrade"]
        prefix = release["payload_root"]
        selected = spec["input"]["selected_files"]
        self.assertTrue(release["extract_binary"])
        self.assertNotIn(prefix + "/bin/podway", selected)
        for relative in ("archive.tar.gz", "archive.tar.gz.sha256", "provenance.json"):
            self.assertIn(prefix + "/" + relative, selected)
        archive = run_dir / "bundle" / prefix / "archive.tar.gz"
        self.assertEqual(
            release["archive_sha256"], hashlib.sha256(archive.read_bytes()).hexdigest()
        )
        binary = run_dir / "bundle" / prefix / "bin/podway"
        self.assertEqual(
            release["binary_sha256"], hashlib.sha256(binary.read_bytes()).hexdigest()
        )

    def test_previous_release_identity_is_bound_to_sealed_inputs(self):
        release = Path(
            tempfile.mkdtemp(prefix="previous-input-", dir=self.work)
        ).resolve()
        hashes = {}
        for relative in self.module.PODWAY_PREVIOUS_RELEASE_FILES:
            path = release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"previous {relative}\n".encode())
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        profile = self.baseline()
        document = json.loads(profile.read_text())
        podway = next(row for row in document["components"] if row["name"] == "podway")
        podway.update(
            version="v0.2.17", executable_sha256="sha256:" + hashes["bin/podway"]
        )
        next(row for row in document["components"] if row["name"] == "use-podway")[
            "skill_tree"
        ]["sha256"] = self.module.skill_tree_digest_from_directory(
            release / "skills/use-podway"
        )
        profile.write_text(json.dumps(document))
        with mock.patch.object(self.module, "PODWAY_PREVIOUS_RELEASE_FILES", hashes):
            run_dir, _ = self.build(
                "release-acceptance",
                mode="manual",
                podway_previous_release=release,
                baseline_profile=profile,
            )
        inputs = json.loads((run_dir / "bundle/harness/inputs.json").read_text())
        upgrade = inputs["podway_upgrade"]
        self.assertEqual(
            upgrade["previous_release"],
            {
                "version": "v0.2.17",
                "source_commit": self.module.PODWAY_PREVIOUS_RELEASE_COMMIT,
                "contract_manifest_digest": self.module.PODWAY_PREVIOUS_RELEASE_MANIFEST,
                "binary_sha256": hashes["bin/podway"],
                "contract_generation": 2,
            },
        )
        spec = json.loads((run_dir / "spec-0.json").read_text())
        prefix = upgrade["previous_payload_root"]
        for relative in hashes:
            self.assertIn(prefix + "/" + relative, spec["input"]["selected_files"])

    def test_all_keeps_podway_upgrade_profile_separate(self):
        registry = self.module.load_suites()["suites"]
        excluded = {
            "epic-role-procedures",
            "squad-channel",
            "mulgae-adoption",
            "herdr-runtimes",
        }
        authority = "epic-043-task220-explicit-vm-test-authority"
        release = Path(
            tempfile.mkdtemp(prefix="release-input-", dir=self.work)
        ).resolve()
        hashes = {}
        for relative in self.module.PODWAY_RELEASE_FILES:
            path = release / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"synthetic {relative}\n".encode())
            hashes[relative] = hashlib.sha256(path.read_bytes()).hexdigest()
        clean = Path(tempfile.mkdtemp(prefix="role-all-bundle-", dir=self.work))
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        with (
            mock.patch.object(self.module, "PODWAY_RELEASE_FILES", hashes),
            mock.patch.object(self.module, "HARNESS_ROOT", clean / "tests/vm/recipes"),
        ):
            run_dir, record = self.build(
                "all",
                repository=clean,
                candidate_sha=self.git_sha,
                podway_release=release,
            )
            self.assertEqual(
                record["declared_suites"], sorted(set(registry) - excluded)
            )
            self.assertEqual(len(record["jobs"]), len(registry) - len(excluded))
            self.assertTrue(excluded.isdisjoint(job["suite"] for job in record["jobs"]))
            self.module._git(clean, "config", "status.showUntrackedFiles", "no")
            dirty = clean / "tests/vm/recipes/untracked-recipe.py"
            dirty.write_text("dirty aggregate harness\n")
            self.assertEqual(self.module._git(clean, "status", "--porcelain=v1"), "")
            self.assertIn(
                "?? tests/vm/recipes/untracked-recipe.py",
                self.module._git(
                    clean, "status", "--porcelain=v1", "--untracked-files=all"
                ),
            )
            for selection in ("role-foundations", "all"):
                with (
                    self.subTest(selection=selection),
                    mock.patch.object(
                        self.module,
                        "_materialize_tree_at",
                        wraps=self.module._materialize_tree_at,
                    ) as materialize,
                    self.assertRaisesRegex(
                        self.module.BundleError, "clean exact candidate"
                    ),
                ):
                    self.build(
                        selection,
                        mode="manual",
                        repository=clean,
                        candidate_sha=self.git_sha,
                        podway_release=release,
                    )
                materialize.assert_not_called()
            dirty.unlink()
            self.module._git(
                clean,
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=fixture@example.invalid",
                "commit",
                "--allow-empty",
                "-qm",
                "Other clean checkout",
            )
            self.assertEqual(self.module._git(clean, "status", "--porcelain=v1"), "")
            with self.assertRaisesRegex(
                self.module.BundleError, "clean exact candidate"
            ):
                self.build(
                    "all",
                    repository=clean,
                    candidate_sha=self.git_sha,
                    podway_release=release,
                )
        profiles = {
            name: json.loads((run_dir / f"bundle/profile/{name}.json").read_text())
            for name in ("stable", "candidate", "podway-candidate")
        }
        for name, profile in profiles.items():
            podway = next(
                row for row in profile["components"] if row["name"] == "podway"
            )
            self.assertEqual(
                podway["version"],
                "v0.2.19" if name == "podway-candidate" else "v0.2.14",
            )
        for index, name in enumerate(record["declared_suites"]):
            spec = json.loads((run_dir / f"spec-{index}.json").read_text())
            suite = registry[name]
            self.assertEqual(spec["suite"], name)
            self.assertEqual(spec["mode"], suite["modes"][0])
            self.assertEqual(
                spec["effects"],
                {
                    "mode": suite["effects_mode"],
                    "authorization_reference": suite["authorization_reference"],
                },
            )
            self.assertNotEqual(spec["effects"]["authorization_reference"], authority)
            if name == "epic-squad":
                outputs = spec["workload"]["required_outputs"]
                cases = registry[name]["manual"]["required_scenarios"]
                self.assertEqual(len(outputs), 34)
                for case in cases:
                    for suffix in ("tar", "manifest.json"):
                        self.assertIn(
                            f"results/epic-squad/evidence/{case}.{suffix}", outputs
                        )
                self.assertIn("results/epic-squad/consumer-result.json", outputs)
                self.assertIn("results/epic-squad/stage-evidence.json", outputs)
            if name in {
                "podway-upgrade",
                "epic-squad",
                "release-acceptance",
                "release-orchestration",
                "role-foundations",
            }:
                self.assertEqual(spec["mode"], "manual")
                self.assertEqual(
                    spec["environment"]["profile_id"],
                    profiles["podway-candidate"]["profile_id"],
                )
            else:
                self.assertNotEqual(
                    spec["environment"]["profile_id"],
                    profiles["podway-candidate"]["profile_id"],
                )

    def test_t232_manual_herdr_bundle_requires_both_released_pins(self):
        suite = "herdr-runtimes"
        clean = (self.work / "herdr-clean").resolve()
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        release = (self.work / "herdr-release").resolve()
        hashes = {}
        for name in self.module.PODWAY_RELEASE_FILES:
            path = release / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"synthetic {name}\n".encode())
            hashes[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        previous = (self.work / "herdr-previous").resolve()
        previous_hashes = {}
        for name in self.module.PODWAY_PREVIOUS_RELEASE_FILES:
            old = previous / name
            old.parent.mkdir(parents=True, exist_ok=True)
            old.write_bytes(f"previous {name}\n".encode())
            previous_hashes[name] = hashlib.sha256(old.read_bytes()).hexdigest()
        profile = self.baseline()
        baseline = json.loads(profile.read_text())
        components = {row["name"]: row for row in baseline["components"]}
        components["podway"].update(
            version="v0.2.17",
            executable_sha256="sha256:" + previous_hashes["bin/podway"],
        )
        skill = components["use-podway"]["skill_tree"]
        skill["sha256"] = self.module.skill_tree_digest_from_directory(
            previous / "skills/use-podway"
        )
        profile.write_text(json.dumps(baseline))
        arguments = {
            "repository": clean,
            "baseline_profile": profile,
            "podway_release": release,
            "podway_previous_release": previous,
        }
        with (
            mock.patch.object(self.module, "PODWAY_RELEASE_FILES", hashes),
            mock.patch.object(
                self.module, "PODWAY_PREVIOUS_RELEASE_FILES", previous_hashes
            ),
        ):
            run_dir, record = self.build(suite, mode="manual", **arguments)
            with pytest.raises(self.module.BundleError, match="mode is not declared"):
                self.build(suite, mode="auto", **arguments)
            with pytest.raises(
                self.module.BundleError, match="verified Podway release input"
            ):
                self.build(
                    suite, mode="manual", **{**arguments, "podway_release": None}
                )
            with pytest.raises(self.module.BundleError, match="clean exact candidate"):
                self.build(suite, mode="manual", candidate_sha="f" * 40, **arguments)
            for component, field, error in (
                (
                    components["podway"],
                    "executable_sha256",
                    "release baseline requires its matching sealed Podway input",
                ),
                (skill, "sha256", "herdr-runtimes baseline Podway skill differs"),
            ):
                previous = component[field]
                component[field] = (
                    "sha256:" if field == "executable_sha256" else ""
                ) + "f" * 64
                profile.write_text(json.dumps(baseline))
                with (
                    self.subTest(field=field),
                    pytest.raises(self.module.BundleError, match=error),
                ):
                    self.build(suite, mode="manual", **arguments)
                component[field] = previous
        self.assertEqual(record["declared_suites"], [suite])
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertEqual(spec["mode"], "manual")
        self.assertEqual(
            spec["workload"]["argv"][-4:], ["--suite", suite, "--phase", "prepare"]
        )
        self.assertEqual(
            spec["effects"],
            {
                "mode": "live",
                "authorization_reference": "epic-049-task233-explicit-vm-test-authority",
            },
        )
        manual = spec["manual"]
        self.assertIn(manual["scenario_document"], spec["input"]["selected_files"])
        self.assertIn(
            "harness/tests/vm/recipes/herdr_runtimes.py",
            spec["input"]["selected_files"],
        )
        self.assertEqual(
            tuple(manual["required_scenarios"]), self.module.HERDR_RUNTIMES.CASE_IDS
        )
        self.assertEqual(
            spec["workload"]["required_outputs"],
            [f"results/{suite}/{name}" for name in self.module.HERDR_RUNTIMES.OUTPUTS],
        )
        environment = run_dir / "bundle/profile/podway-candidate.json"
        self.assertEqual(
            spec["environment"]["profile_digest"],
            hashlib.sha256(environment.read_bytes()).hexdigest(),
        )

    def test_epic_role_procedures_production_manual_job(self):
        name = "epic-role-procedures"
        clean = Path(tempfile.mkdtemp(prefix="epic-role-named-", dir=self.work))
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        profile = self.baseline()
        document = json.loads(profile.read_text())
        previous_bytes = b"synthetic bin/podway\n"
        podway = next(row for row in document["components"] if row["name"] == "podway")
        podway.update(
            version="v0.2.17",
            executable_sha256="sha256:" + hashlib.sha256(previous_bytes).hexdigest(),
        )
        runtime = Path(tempfile.mkdtemp(prefix="epic-role-skill-", dir=self.work))
        for member in self.module.PODWAY_PREVIOUS_RELEASE_FILES:
            if member.startswith("skills/use-podway/"):
                path = runtime / member
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(f"synthetic {member}\n".encode())
        next(row for row in document["components"] if row["name"] == "use-podway")[
            "skill_tree"
        ]["sha256"] = self.module.skill_tree_digest_from_directory(
            runtime / "skills/use-podway"
        )
        profile.write_text(json.dumps(document))
        with mock.patch.object(self.module, "HARNESS_ROOT", clean / "tests/vm/recipes"):
            with pytest.raises(self.module.BundleError, match="matching sealed Podway"):
                self.build(name, mode="manual", repository=clean)
            with pytest.raises(self.module.BundleError, match="mode is not declared"):
                self.build(
                    name, mode="auto", repository=clean, baseline_profile=profile
                )
            run_dir, record = self.build(
                name, mode="manual", repository=clean, baseline_profile=profile
            )
        self.assertEqual(record["declared_suites"], [name])
        self.assertEqual(len(record["jobs"]), 1)
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertEqual(spec["mode"], "manual")
        self.assertEqual(
            spec["effects"],
            {
                "mode": "live",
                "authorization_reference": "epic-043-task220-explicit-vm-test-authority",
            },
        )
        self.assertEqual(
            spec["workload"]["argv"][-4:], ["--suite", name, "--phase", "prepare"]
        )
        for filename in ("originals.tar", "originals.manifest.json"):
            self.assertIn(
                f"results/{name}/{filename}", spec["workload"]["required_outputs"]
            )
        inputs = json.loads((run_dir / "bundle/harness/inputs.json").read_text())
        self.assertEqual(
            inputs["podway_upgrade"]["previous_release"]["version"], "v0.2.17"
        )

    def test_candidate_profile_binds_sealed_artifact_bytes(self):
        run_dir, record = self.build()
        candidate = json.loads((run_dir / "bundle/profile/candidate.json").read_text())
        sha12 = self.git_sha[:12]
        stable = json.loads(
            (PROFILES_ROOT / self.module.STABLE_PROFILE_NAME).read_text()
        )
        self.assertEqual(
            candidate["profile_id"],
            (
                "proposed-candidate-haepari-0.1.0-aquarium-0.1.21-"
                f"codex-0.164.0-podway-0.2.14-dev-{sha12}"
            ),
        )
        self.assertTrue(
            candidate["profile_id"].startswith(
                candidate["profile_id"].split("-dev-")[0]
            ),
        )
        plugin = next(
            component
            for component in candidate["components"]
            if component["name"] == "aquarium-plugin"
        )
        self.assertEqual(plugin["version"], f"0.1.21-dev.{sha12}")
        self.assertEqual(
            plugin["sealed_artifact"]["development_version"],
            self.manifest["development_version"],
        )
        self.assertEqual(
            plugin["sealed_artifact"]["tree_sha256"],
            record["installation_binding"]["artifact_tree_sha256"],
        )
        # The candidate's own skill-tree pin comes from the sealed artifact's
        # skills tree, never the stable profile's pin.
        self.assertEqual(
            plugin["skill_tree"]["sha256"],
            self.module.skill_tree_digest_from_directory(
                run_dir / "bundle/artifact/plugins/aquarium/skills"
            ),
        )
        self.assertNotEqual(
            plugin["skill_tree"]["sha256"],
            next(
                component
                for component in stable["components"]
                if component["name"] == "aquarium-plugin"
            )["skill_tree"]["sha256"],
        )
        # Unchanged dependency pins stay verbatim; the plugin component
        # changes only its version, provenance (dropped), sealed artifact
        # (added) and skill pin.
        stable_by_name = {
            component["name"]: component for component in stable["components"]
        }
        for component in candidate["components"]:
            if component["name"] == "aquarium-plugin":
                self.assertEqual(
                    set(component),
                    (set(stable_by_name["aquarium-plugin"]) - {"provenance"})
                    | {"sealed_artifact"},
                )
                continue
            self.assertEqual(component, stable_by_name[component["name"]])
        validator = load_validator()
        self.assertEqual(validator.validate_profile(candidate), [])

    def test_abort_preimage_is_a_declared_output(self):
        run_dir, _record = self.build(suite="release-acceptance", mode="manual")
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertIn(
            "results/release-acceptance/abort-normalization.json",
            spec["workload"]["required_outputs"],
        )

    def test_sealing_is_deterministic_across_builds(self):
        # Two seals of the same committed inputs produce byte-identical
        # profile files, so a committed copy equals every fresh seal.
        first_dir, _first = self.build()
        second_dir, _second = self.build()
        for name in ("profile/stable.json", "profile/candidate.json"):
            self.assertEqual(
                (first_dir / "bundle" / name).read_bytes(),
                (second_dir / "bundle" / name).read_bytes(),
                name,
            )

    def test_release_acceptance_spec_declares_the_fixed_contract(self):
        run_dir, _record = self.build(suite="release-acceptance", mode="manual")
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertEqual(spec["mode"], "manual")
        self.assertEqual(spec["workload"]["argv"][-1], "machine-prepare")
        self.assertEqual(spec["deadlines"]["run_seconds"], 0)
        self.assertEqual(spec["deadlines"]["manual_seconds"], 21600)
        self.assertEqual(spec["deadlines"]["prepare_seconds"], 1800)
        self.assertEqual(
            spec["manual"]["required_scenarios"],
            [
                "released-baseline",
                "candidate-upgrade",
                "runtime-approval",
                "python-runtime-approval",
                "skill-identity",
                "task-startup",
                "epic-startup",
                "release-startup",
                "stale-skill-failure",
                "stale-skill-restoration",
                "evidence-staging",
                "consumer-cleanup",
            ],
        )
        self.assertEqual(
            spec["manual"]["scenario_document"].split("/")[-1],
            "release-acceptance.md",
        )
        outputs = spec["workload"]["required_outputs"]
        for output in outputs:
            self.assertTrue(output.startswith("results/release-acceptance/"), output)
        for case in (
            "baseline",
            "upgrade",
            "task-setup",
            "epic-setup",
            "preservation-setup",
            "runtime-update",
            "python-runtime-update",
            "task-startup",
            "epic-startup",
            "stale-skill",
        ):
            self.assertIn(f"results/release-acceptance/evidence/{case}.tar", outputs)
            self.assertIn(
                f"results/release-acceptance/evidence/{case}.manifest.json", outputs
            )
        self.assertTrue(
            spec["environment"]["profile_id"].startswith("proposed-candidate-")
        )

    def test_inventory_digest_is_deterministic(self):
        _first_dir, first = self.build()
        _second_dir, second = self.build()
        self.assertEqual(
            first["installation_binding"]["inventory_digest"],
            second["installation_binding"]["inventory_digest"],
        )

    def test_mode_must_be_declared_for_suite(self):
        with self.assertRaises(self.module.BundleError):
            self.build(suite="vm-blocked-probe", mode="manual")

    def test_symlink_in_harness_refuses_sealing(self):
        # An untracked symlink is git-visible, so the listing seals it and
        # the existing symlink refusal fires.
        link = self.harness / "link.py"
        link.symlink_to(self.harness / "guest_main.py")
        try:
            with self.assertRaises(self.module.BundleError):
                self.build()
        finally:
            link.unlink()

    def test_c31_ancestor_symlink_directory_refused(self):
        # A tracked directory replaced by a symlink to an external tree
        # holding the same names — hidden from the untracked listing by an
        # ignore rule — must be refused: sealing may never follow a
        # symlinked ancestor.
        original_ignore = (self.harness / ".gitignore").read_bytes()
        originals = {
            path.name: path.read_bytes()
            for path in sorted((self.harness / "scenarios").iterdir())
        }
        external = self.work / "external-scenarios"
        external.mkdir()
        for name, payload in originals.items():
            (external / name).write_bytes(payload)
        shutil.rmtree(self.harness / "scenarios")
        (self.harness / "scenarios").symlink_to(external)
        (self.harness / ".gitignore").write_text(
            original_ignore.decode() + "scenarios\n"
        )
        try:
            with self.assertRaises(self.module.BundleError) as raised:
                self.build()
            self.assertIn("symlink in sealed input source", str(raised.exception))
        finally:
            (self.harness / "scenarios").unlink()
            scenarios = self.harness / "scenarios"
            scenarios.mkdir()
            for name, payload in originals.items():
                (scenarios / name).write_bytes(payload)
            (self.harness / ".gitignore").write_bytes(original_ignore)

    def test_c30_git_visibility_governs_harness_sealing(self):
        run_dir, _record = self.build()
        spec = json.loads((run_dir / "spec-0.json").read_text())
        sealed_root = run_dir / "bundle/harness/tests/vm/recipes"
        listing = subprocess.run(
            [
                "git",
                "-C",
                str(self.repository),
                "ls-files",
                "-z",
                "--cached",
                "--others",
                "--exclude-standard",
                "--",
                "tests/vm/recipes",
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        visible = sorted(
            Path(entry).relative_to("tests/vm/recipes").as_posix()
            for entry in listing.split("\0")
            if entry
        )
        # A tracked file and untracked non-ignored files are sealed;
        # ignored local tool state never is.
        self.assertIn("tracked.md", visible)
        self.assertIn("guest_entry.sh", visible)
        self.assertIn("untracked-notes.txt", visible)
        self.assertNotIn(
            ".omc/state/sessions/s1/pre-tool-advisory-throttle.json", visible
        )
        self.assertNotIn("__pycache__/guest_main.cpython-314.pyc", visible)
        sealed = sorted(
            path.relative_to(sealed_root).as_posix()
            for path in sealed_root.rglob("*")
            if path.is_file()
        )
        self.assertEqual(sealed, visible)
        # The harness digest covers exactly the git-visible files.
        self.assertEqual(
            spec["provenance"]["tests_digest"],
            self.module.tree_sha256(self.harness, visible),
        )

    def test_c30_missing_listed_input_refused(self):
        # A tracked file deleted on disk without staging stays listed, and
        # the build refuses it explicitly instead of silently skipping it.
        missing = self.harness / "tracked.md"
        original = missing.read_bytes()
        missing.unlink()
        try:
            with self.assertRaises(self.module.BundleError) as raised:
                self.build()
            self.assertIn("missing on disk", str(raised.exception))
        finally:
            missing.write_bytes(original)

    def test_fixture_lock_requires_hash_pins(self):
        lock = self.work / "requirements.lock"
        lock.write_text("pytest>=8.3.5\n")
        with self.assertRaises(self.module.BundleError):
            self.build(fixture_requirements=lock)
        good_lock = (
            "pytest==8.3.5 "
            + chr(92)
            + "\n    --hash=sha256:"
            + "a" * 64
            + " "
            + chr(92)
            + "\n    --hash=sha256:"
            + "c" * 64
            + "\nruff==0.12.0 --hash=sha256:"
            + "b" * 64
            + "\n"
        )
        lock.write_text(good_lock)
        run_dir, _record = self.build(fixture_requirements=lock)
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertIn(
            "requirements/fixture-requirements.lock", spec["input"]["selected_files"]
        )
        inputs = json.loads((run_dir / "bundle/harness/inputs.json").read_text())
        self.assertEqual(
            inputs["fixture_requirements"], "requirements/fixture-requirements.lock"
        )

    def test_guest_context_requires_absolute_machine_values(self):
        context = dict(GUEST_CONTEXT)
        context["guest_python"] = "python3"
        path = self.work / "bad-context.json"
        path.write_text(json.dumps(context))
        with self.assertRaises(self.module.BundleError):
            self.build(context_path=path)

    def test_queue_override_reaches_spec(self):
        run_dir, _record = self.build(queue_override=78300)
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertEqual(spec["deadlines"]["queue_seconds"], 78300)

    def test_tree_sha256_matches_native_admission_vector(self):
        root = Path(tempfile.mkdtemp(prefix="vm-tree-", dir=str(self.work)))
        (root / "source").mkdir()
        (root / "source/input.txt").write_bytes(b"t086 fixture input\n")
        # Digest reproduced from a real TASK-086 controller admission.
        self.assertEqual(
            self.module.tree_sha256(root, ["source/input.txt"]),
            "9bd639f14f7dd2e712eba85b40dc9ccb0924b98b65d17c8a55312ee626a7ba3c",
        )

    def test_real_scratch_build_path_produces_a_dev_artifact(self):
        run_dir = Path(tempfile.mkdtemp(prefix="vm-build-", dir=str(self.work)))
        run_dir.chmod(0o700)
        self.module.build_bundle(
            run_dir=run_dir,
            context_path=self.context_path,
            suites_selection="install",
            resource_id="synthetic-resource",
            mode="auto",
            repository=self.repository,
        )
        manifest = json.loads((run_dir / "bundle/artifact-manifest.json").read_text())
        self.assertEqual(manifest["git_sha"], self.git_sha)
        branch = subprocess.run(
            ["git", "-C", str(run_dir / "scratch"), "symbolic-ref", "--short", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(branch.stdout.strip(), "main")
        self.assertIn("0.1.21-dev.", manifest["development_version"])
        plugin = json.loads(
            (
                run_dir / "bundle/artifact/plugins/aquarium/.codex-plugin/plugin.json"
            ).read_text()
        )
        self.assertEqual(plugin["version"], manifest["development_version"][1:])
        self.assertTrue(
            (run_dir / "build-output/marketplace/plugins/aquarium").is_dir()
        )

    def test_manual_spec_uses_the_native_setup_object(self):
        run_dir, _record = self.build(suite="manual-hold", mode="manual")
        spec = json.loads((run_dir / "spec-0.json").read_text())
        # Setup only persists the genuine managed context for the
        # operator; the workload argv itself stays the preparation
        # entrypoint and run_seconds is pinned to zero. The token-free
        # command survives resolve_tokens unchanged.
        self.assertEqual(
            spec["setup"]["argv"],
            [
                "/bin/sh",
                "-c",
                (
                    "umask 077 && printf '%s' \"$HAEPARI_PARENT_CONTEXT\""
                    " > ../operator-parent-context.json"
                ),
            ],
        )
        self.assertIn("--phase", spec["workload"]["argv"])
        self.assertIn("smoke", spec["workload"]["argv"])
        self.assertEqual(spec["deadlines"]["run_seconds"], 0)
        self.assertEqual(
            spec["manual"]["scenario_document"].split("/")[-1], "manual-hold.md"
        )
        for output in spec["workload"]["required_outputs"]:
            self.assertTrue(output.startswith("results/manual-hold/"), output)

    def test_c29_setup_argv_persists_genuine_context(self):
        # Executing the resolved setup argv from the harness cwd, as the
        # managed runner does, persists the context bytes into the Job root
        # with mode 0600.
        run_dir, _record = self.build(suite="manual-hold", mode="manual")
        spec = json.loads((run_dir / "spec-0.json").read_text())
        job = self.work / "c29-operator-job"
        harness = job / "harness"
        harness.mkdir(parents=True)
        context = json.dumps(
            [{"job_id": "job-c29", "lease_generation": 3, "nonce": "ab" * 32}]
        )
        result = subprocess.run(
            spec["setup"]["argv"],
            cwd=harness,
            env={**os.environ, "HAEPARI_PARENT_CONTEXT": context},
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        persisted = job / "operator-parent-context.json"
        self.assertTrue(persisted.is_file())
        self.assertEqual(stat.S_IMODE(persisted.stat().st_mode), 0o600)
        self.assertEqual(persisted.read_bytes(), context.encode())

    def test_c29_auto_suites_carry_no_setup(self):
        run_dir, _record = self.build()
        spec = json.loads((run_dir / "spec-0.json").read_text())
        self.assertNotIn("setup", spec)


if __name__ == "__main__":
    unittest.main()


def test_epic_role_procedures_mock_registration(tmp_path):
    host = load_module(
        "epic_role_procedures_mock_bundle", REPOSITORY / "tests/vm/host_bundle.py"
    )
    cases = json.loads(
        (REPOSITORY / "tests/vm/fixtures/epic-role-procedures/cases.json").read_bytes()
    )
    registry_path = tmp_path / "host_suites.json"
    pre_enrollment = {
        "schema": host.SUITES_SCHEMA,
        "common_env": {},
        "suites": {
            "fixture-probe": {
                "modes": ["auto"],
                "environment_profile": "stable",
                "argv": ["/bin/true"],
                "cwd": "harness",
                "required_outputs": ["results/fixture-probe.json"],
                "effects_mode": "offline",
                "authorization_reference": "mock-only-no-vm",
                "deadlines": {"run_seconds": 60},
            }
        },
    }
    registry_path.write_text(json.dumps(pre_enrollment))
    registry = host.load_suites(registry_path)
    name = "epic-role-procedures"
    assert name not in registry["suites"]
    row = {
        "modes": ["manual"],
        "environment_profile": "podway-candidate",
        "argv": [
            "/bin/sh",
            "tests/vm/recipes/guest_entry.sh",
            "--suite",
            name,
            "--phase",
            "prepare",
        ],
        "cwd": "harness",
        "required_outputs": [
            f"results/{name}/{case}.json"
            for case in (
                "prepared",
                "fixture",
                "released-baseline",
                "candidate",
                *cases["cases"],
                "stage-evidence",
                "consumer-cleanup",
                "inventories",
                "result",
            )
        ],
        "manual": {
            "scenario_document": f"harness/tests/vm/recipes/scenarios/{name}.md",
            "required_scenarios": list(cases["cases"]),
        },
        "effects_mode": "live",
        "deadlines": {"run_seconds": 0, "manual_seconds": 60},
        "authorization_reference": None,
    }
    files = {
        row["manual"]["scenario_document"],
        "harness/tests/vm/recipes/guest_entry.sh",
    }
    with pytest.raises(host.BundleError, match="authorization_reference"):
        host.validate_suite(name, row, files)
    mock_row = {**row, "authorization_reference": "mock-only-no-vm"}
    registry["suites"][name] = mock_row
    registry_path.write_text(json.dumps(registry))
    enrolled = host.load_suites(registry_path)
    assert enrolled["suites"].pop(name) == mock_row
    assert enrolled == pre_enrollment
    host.validate_suite(name, mock_row, files)


def test_task211_squad_channel_registry_uses_exact_manual_authority():
    host = load_module("squad_channel_bundle", REPOSITORY / "tests/vm/host_bundle.py")
    cases = json.loads(
        (REPOSITORY / "tests/vm/fixtures/squad-channel/cases.json").read_bytes()
    )["cases"]
    registry = host.load_suites()
    row = registry["suites"]["squad-channel"]
    assert row["modes"] == ["manual"]
    assert (
        row["authorization_reference"] == "epic-051-task245-explicit-vm-test-authority"
    )
    assert row["environment_profile"] == "podway-candidate"
    assert row["manual"]["required_scenarios"] == list(cases)
    assert {
        f"results/squad-channel/{name}"
        for name in (
            "originals.tar",
            "originals.manifest.json",
            *(case + ".json" for case in cases),
        )
    } <= set(row["required_outputs"])


def test_task244_sorage_adoption_registry_uses_v016_scenarios_and_authority():
    host = load_module("sorage_adoption_bundle", REPOSITORY / "tests/vm/host_bundle.py")
    registry = host.load_suites()
    row = registry["suites"]["sorage-adoption"]
    assert row["modes"] == ["manual"]
    assert row["authorization_reference"] == "epic-051-explicit-vm-test-authority"
    scenarios = row["manual"]["required_scenarios"]
    assert "v013-update" not in scenarios
    assert {"v014-upgrade", "v015-upgrade", "exchange-plan-mode"} <= set(scenarios)


def write_herdr_package(mulgae, root, monkeypatch, fault=None):
    import io
    import tarfile

    metadata = {
        "name": "herdr-zcode",
        "version": "0.2.0",
        "private": True,
        "license": "UNLICENSED",
        "engines": {"node": ">=20"},
        "bin": {"herdr-zcode": "bin/herdr-zcode"},
    }
    if fault == "lifecycle":
        metadata["scripts"] = {"preinstall": "unexpected"}
    elif fault == "dependencies":
        metadata["dependencies"] = {"external": "1.0.0"}
    elif fault == "metadata":
        metadata["license"] = "MIT"
    members = {
        "package/package.json": mulgae.canonical(metadata),
        "package/bin/herdr-zcode": b"#!/bin/sh\n",
    }
    if fault == "traversal":
        members["package/../escape"] = b"unexpected"
    elif fault == "casefold":
        members["package/BIN/another"] = b"aliasing directory"
    root.mkdir(parents=True, exist_ok=True)
    archive = root / mulgae.HERDR_ARCHIVE
    with tarfile.open(archive, "w:gz") as tar:
        for name, data in members.items():
            entry = tarfile.TarInfo(name)
            entry.size = len(data)
            tar.addfile(entry, io.BytesIO(data))
        if fault == "link":
            link = tarfile.TarInfo("package/linked")
            link.type = tarfile.SYMTYPE
            link.linkname = "../target"
            tar.addfile(link)
    pin = mulgae.digest(archive.read_bytes())
    sums = f"{pin}  {mulgae.HERDR_ARCHIVE}\n".encode()
    (root / "SHA256SUMS").write_bytes(sums)
    monkeypatch.setattr(mulgae, "HERDR_ARCHIVE_SIZE", archive.stat().st_size)
    monkeypatch.setattr(mulgae, "HERDR_ARCHIVE_SHA", pin)
    monkeypatch.setattr(mulgae, "HERDR_SUMS_SHA", mulgae.digest(sums))


def go_build_text(mulgae, path, tag, fault=None):
    return "\n".join(
        (
            f"{path}: {'go1.27.0' if fault == 'go-version' else 'go1.27.1'}",
            f"\tpath\t{mulgae.MODULE}",
            f"\tmod\t{mulgae.MODULE}\t{'v0.1.26' if fault == 'mod' else tag}\th1:{'a' * 43}=",
            f"\tbuild\tGOOS={'linux' if fault == 'goos' else 'darwin'}",
            f"\tbuild\tGOARCH={'amd64' if fault == 'goarch' else 'arm64'}",
            "\tbuild\tCGO_ENABLED=0",
            "",
        )
    )


@pytest.mark.parametrize("fault", [None, "mod", "goos", "goarch", "go-version"])
def test_real_mulgae_go_build_provenance(tmp_path, monkeypatch, fault):
    mulgae = load_module("mulgae_go_build_fixture", BUNDLE_PATH).MULGAE
    path = tmp_path / "sealed binary"

    def run(argv, **kwargs):
        assert argv == ["go", "version", "-m", str(path)]
        assert (
            kwargs["env"]["GOTOOLCHAIN"] == "local" and kwargs["env"]["GOWORK"] == "off"
        )
        return subprocess.CompletedProcess(
            argv, 0, go_build_text(mulgae, path, mulgae.NEW, fault), ""
        )

    monkeypatch.setattr(subprocess, "run", run)
    info = {
        "mulgae_tag": mulgae.NEW,
        "mulgae_module_sum": "h1:" + "a" * 43 + "=",
        "go_version": "go1.27.1",
    }
    if fault:
        with pytest.raises(ValueError, match="Go build provenance"):
            mulgae.verify_go_build(path, info)
    else:
        mulgae.verify_go_build(path, info)


@pytest.mark.parametrize(
    ("fault", "diagnostic"),
    [
        (None, None),
        ("traversal", "relative path"),
        ("casefold", "archive inventory"),
        ("link", "archive inventory"),
        ("lifecycle", "npm package"),
        ("dependencies", "npm package"),
        ("metadata", "npm package"),
    ],
)
def test_real_herdr_package_archive_refusals(tmp_path, monkeypatch, fault, diagnostic):
    mulgae = load_module("herdr_archive_fixture", BUNDLE_PATH).MULGAE
    root = tmp_path.resolve()
    write_herdr_package(mulgae, root, monkeypatch, fault)
    if fault:
        with pytest.raises(ValueError, match=diagnostic):
            mulgae.herdr_package(root)
    else:
        assert mulgae.herdr_package(root).keys() == {"package.json", "bin/herdr-zcode"}


@pytest.fixture
def mulgae_input(tmp_path, monkeypatch):
    import gzip

    host = load_module("mulgae_host_payload_test", BUNDLE_PATH)
    mulgae = host.MULGAE
    root = tmp_path.resolve()
    source = root / "input"
    local = root / "skill"

    def put(tree, name, data):
        path = tree / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    digest = mulgae.digest
    entry = b"fixture historical blob"
    blob = digest(entry)
    cases = [
        {
            "id": name,
            "files": [
                {
                    "path": "run/example.json",
                    "data": f"bytes/{blob}",
                    "sha256": "sha256:" + blob,
                    "byte_length": len(entry),
                }
            ],
        }
        for name in mulgae.CORPUS_CASES
    ]
    corpus = mulgae.canonical({"cases": cases})
    monkeypatch.setattr(mulgae, "CORPUS_SHA", digest(corpus))
    monkeypatch.setattr(
        mulgae,
        "CORPUS_CASES",
        {case["id"]: digest(mulgae.canonical(case)) for case in cases},
    )
    put(source, "historical/corpus.json", corpus)
    put(source, f"historical/bytes/{blob}", entry)
    monkeypatch.setattr(
        mulgae,
        "HERDR_SKILL",
        {name: digest(name.encode()) for name in mulgae.HERDR_SKILL},
    )
    for name in mulgae.HERDR_SKILL:
        put(local, name, name.encode())
    write_herdr_package(mulgae, source, monkeypatch)
    native_run = subprocess.run

    def process(argv, **kwargs):
        if argv[:3] == ["go", "version", "-m"]:
            path = Path(argv[3])
            tag = path.read_bytes()[8:].decode()
            return subprocess.CompletedProcess(
                argv, 0, go_build_text(mulgae, path, tag), ""
            )
        return native_run(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", process)
    releases = {}
    pins = {}
    for tag, prefix in ((mulgae.NEW, ""), (mulgae.OLD, "baseline/")):
        binary = bytes.fromhex("cffaedfe0c000001") + tag.encode()
        packed = gzip.compress(binary, mtime=0)
        put(source, prefix + mulgae.BINARY, packed)
        for name in mulgae.SKILL:
            put(
                source,
                prefix + "skills/use-mulgae/" + name,
                tag.encode() + name.encode(),
            )
        commit, tree, _ = mulgae.RELEASES[tag]
        skill = mulgae.skill_digest(source, prefix + "skills/use-mulgae", mulgae.SKILL)
        releases[tag] = (commit, tree, skill)
        info = {
            "mulgae_tag": tag,
            "mulgae_tag_commit": commit,
            "mulgae_module": mulgae.MODULE,
            "mulgae_module_sum": "h1:" + "a" * 43 + "=",
            "go_version": "go1.27.1",
            "platform": "darwin-arm64",
            "binary_gzip_sha256": digest(packed),
            "binary_sha256": digest(binary),
            "binary_size": len(binary),
            "mulgae_skill_git_tree": tree,
            "mulgae_skill_tree_sha256": skill,
        }
        if tag == mulgae.NEW:
            info.update(
                herdr_zcode_tag=mulgae.HERDR_TAG,
                herdr_zcode_tag_commit=mulgae.HERDR_COMMIT,
            )
        put(source, prefix + "provenance.json", mulgae.canonical(info))
        pins[tag] = info["binary_sha256"]
    monkeypatch.setattr(mulgae, "RELEASES", releases)
    stable = json.loads((PROFILES_ROOT / STABLE_PROFILE_NAME).read_text())
    stable["components"].extend(
        [
            {
                "name": "mulgae",
                "role": "guest",
                "installation_scope": "guest-path",
                "version": mulgae.OLD,
                "executable_sha256": "sha256:" + pins[mulgae.OLD],
                "provenance": {
                    "release_tag": mulgae.OLD,
                    "tag_commit": releases[mulgae.OLD][0],
                },
            },
            {
                "name": "use-mulgae",
                "role": "guest",
                "installation_scope": "shared-agents-skills",
                "pin": {"commit": releases[mulgae.OLD][0]},
                "skill_tree": {
                    "name": "use-mulgae",
                    "installation_scope": "shared-agents-skills",
                    "sha256": releases[mulgae.OLD][2],
                    "digest_algorithm": "aquarium-skill-tree-sha256/v1",
                },
            },
        ]
    )
    return host, source, local, root / "bundle", stable, pins


def test_mulgae_payload_seals_optional_baseline_and_local_skill(mulgae_input):
    host, source, local, bundle, stable, pins = mulgae_input
    mulgae = host.MULGAE
    profile, input_data = host.seal_mulgae(
        source, local, bundle, pins[mulgae.OLD], stable
    )
    assert input_data["baseline"]["binary_sha256"] == pins[mulgae.OLD]
    assert input_data["target"]["binary_sha256"] == pins[mulgae.NEW]
    assert input_data["local_skill_commit"] == mulgae.HERDR_SKILL_COMMIT
    copied = bundle / input_data["payload_root"]
    assert mulgae.inventory(copied) == input_data["files"].keys()
    assert all(
        mulgae.file_digest(copied, name) == pin
        for name, pin in input_data["files"].items()
    )
    components = {row["name"]: row for row in profile["components"]}
    assert components["mulgae"]["version"] == mulgae.NEW
    assert components["use-herdr-zcode"]["pin"]["commit"] == mulgae.HERDR_SKILL_COMMIT
    assert {row["name"] for row in stable["components"]}.isdisjoint({"herdr-zcode"})


@pytest.mark.parametrize(
    "fault", ["baseline", "malformed-pin", "retired-blob", "skill-extra"]
)
def test_mulgae_payload_rejects_invalid_inputs(mulgae_input, fault):
    host, source, local, bundle, stable, pins = mulgae_input
    mulgae = host.MULGAE
    if fault == "baseline":
        pins[mulgae.OLD] = "f" * 64
    elif fault == "malformed-pin":
        path = source / "provenance.json"
        info = json.loads(path.read_bytes())
        info["binary_sha256"] = "A" * 64
        path.write_bytes(mulgae.canonical(info))
    elif fault == "retired-blob":
        next((source / "historical/bytes").iterdir()).write_text("changed")
    else:
        (local / "SHA256SUMS").touch()
    with pytest.raises((host.BundleError, ValueError)):
        host.seal_mulgae(source, local, bundle, pins[mulgae.OLD], stable)


def test_mulgae_baseline_gate_requires_plain_independent_profile(mulgae_input):
    host, _, _, _, profile, pins = mulgae_input
    mulgae = host.MULGAE
    plugin = next(
        row for row in profile["components"] if row["name"] == "aquarium-plugin"
    )
    plugin.update(
        version="0.1.23",
        provenance={
            "release_tag": "v0.1.23",
            "tag_commit": "695fe30cd403daaea88c81156340c4aa546127f3",
        },
    )
    plugin["skill_tree"] = {
        "name": "aquarium",
        "installation_scope": "codex-plugin-cache",
        "sha256": "abf0156d80b7030755ed4aa0185701508d177ec206aa5a8724d39170fc702337",
        "digest_algorithm": "aquarium-skill-tree-sha256/v1",
    }
    profile["components"] = [
        row for row in profile["components"] if row["name"] != "podway"
    ]
    assert host.mulgae_baseline(profile) == pins[mulgae.OLD]
    cli = next(row for row in profile["components"] if row["name"] == "mulgae")
    cli["executable_sha256"] = "sha256:" + "A" * 64
    with pytest.raises(ValueError):
        host.mulgae_baseline(profile)


def test_mulgae_selected_transfer_limit_is_inclusive(tmp_path):
    host = load_module("mulgae_size_test", BUNDLE_PATH)
    bundle = tmp_path / "bundle"
    bundle.mkdir()
    archive = bundle / "checkout.bundle"
    with archive.open("wb") as stream:
        stream.truncate(48 * 1024 * 1024)
    host.require_selected_size(bundle, [archive.name], "mulgae-adoption")
    (bundle / "one-more").write_bytes(b"x")
    with pytest.raises(host.BundleError, match="50331649 bytes"):
        host.require_selected_size(
            bundle, [archive.name, "one-more"], "mulgae-adoption"
        )
