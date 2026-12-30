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
    "guest_host": "agy",
    "guest_agy": "/Users/synthetic/.local/bin/agy",
    "guest_claude": "/Users/synthetic/.local/bin/claude",
    "guest_codex": "/Users/synthetic/.local/bin/codex",
    "guest_zcode": "/Users/synthetic/.local/bin/zcode",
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
        agy_plugin = cls.repository / "plugins/aquarium/.antigravity-plugin"
        agy_plugin.mkdir(parents=True)
        (agy_plugin / "plugin.json").write_text(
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
        (cls.harness / "herdr_runtimes.py").write_text("# sealed Herdr recipe\n")
        (cls.harness / "scenarios/herdr-runtimes.md").write_text("Herdr cases\n")
        (cls.harness / "scenarios/squad-channel.md").write_text("Squad channel cases\n")
        (cls.harness / "scenarios/four-host-qualification.md").write_text(
            "Four-host qualification cases\n"
        )
        (cls.harness / "scenarios/single-host-qualification.md").write_text(
            "Single-host cases\n"
        )
        (cls.harness / "scenarios/haeryong-adoption.md").write_text(
            "Haeryong adoption cases\n"
        )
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
        agy_prebuilt = cls.artifact.parent / "host-artifacts/agy/plugin"
        shutil.copytree(cls.artifact / "plugins/aquarium", agy_prebuilt)
        (agy_prebuilt / ".antigravity-plugin").mkdir(parents=True, exist_ok=True)
        (agy_prebuilt / ".antigravity-plugin/plugin.json").write_text(
            json.dumps({"name": "aquarium", "version": f"0.1.21-dev.{sha12}"}, indent=2)
            + "\n"
        )
        cls.module = load_module("vm_host_bundle_unit", BUNDLE_PATH)
        cls.module.HARNESS_ROOT = cls.harness
        builder = cls.module._load_candidate_artifact()
        cls.manifest = {
            "schema": "aquarium-dev-artifact-manifest/v1",
            "git_sha": cls.git_sha,
            "development_version": f"v0.1.21-dev.{sha12}",
            "artifact_path": "marketplace",
            "host_artifacts": {
                "agy": {
                    "schema": "aquarium-dev-artifact-manifest/v1",
                    "git_sha": cls.git_sha,
                    "development_version": f"v0.1.21-dev.{sha12}",
                    "artifact_kind": "agy-plugin",
                    "artifact_path": "plugin",
                    "sha256": builder.artifact_digest(agy_prebuilt),
                }
            },
        }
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
                "release-acceptance",
                "release-orchestration",
                "four-host-qualification",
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
                        "release-acceptance",
                        "release-orchestration",
                    },
                ),
                (
                    "podway_previous_release",
                    "PODWAY_PREVIOUS_RELEASE_FILES",
                    {"podway-upgrade", "all"},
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
            record = self.module.build_bundle(**parameters)
        return run_dir, record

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
            "release-acceptance",
            "release-orchestration",
            "four-host-qualification",
            "single-host-qualification",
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

    def test_host_neutral_probes_and_agy_default_host_context(self):
        neutral_context = {
            key: value
            for key, value in GUEST_CONTEXT.items()
            if key
            not in {
                "guest_host",
                "guest_agy",
                "guest_claude",
                "guest_codex",
                "guest_zcode",
            }
        }
        neutral_path = self.work / "guest-context-neutral.json"
        neutral_path.write_text(json.dumps(neutral_context))
        for probe in ("guard-failure-probe", "immutability-probe", "vm-blocked-probe"):
            with self.subTest(probe=probe):
                run_dir, _record = self.build(probe, context_path=neutral_path)
                spec = json.loads((run_dir / "spec-0.json").read_text())
                env = spec["workload"]["environment"]
                self.assertEqual(env["AQUARIUM_GUEST_HOST"], "agy")
                for key in (
                    "AQUARIUM_GUEST_AGY",
                    "AQUARIUM_GUEST_CLAUDE",
                    "AQUARIUM_GUEST_CODEX",
                    "AQUARIUM_GUEST_ZCODE",
                ):
                    self.assertNotIn(key, env)
        with self.assertRaisesRegex(self.module.BundleError, "guest_agy is required"):
            self.build("install", context_path=neutral_path)
        for invalid_host in ("invalid", "claude", "zcode"):
            bad_host = self.work / f"guest-context-bad-host-{invalid_host}.json"
            bad_host.write_text(
                json.dumps({**neutral_context, "guest_host": invalid_host})
            )
            with (
                self.subTest(guest_host=invalid_host),
                self.assertRaisesRegex(self.module.BundleError, "guest_host must be"),
            ):
                self.build("guard-failure-probe", context_path=bad_host)

    def test_selected_host_seals_only_requested_binary_and_package(self):
        clean = Path(tempfile.mkdtemp(prefix="selected-host-", dir=self.work))
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        builder = self.module._load_candidate_artifact()
        for host in self.module.SUPPORTED_GUEST_HOSTS:
            path = clean.parent / f"selected-{host}.json"
            config_env = self.module.SELECTED_HOST.CONFIG_ENV.get(host)
            custom = GUEST_CONTEXT["guest_home"] + "/isolated"
            extra = {"guest_" + config_env.lower(): custom} if config_env else {}
            package = self.work / f"selected-{host}" / "marketplace"
            shutil.copytree(self.artifact, package)
            kind = "plugin" if host == "agy" else "marketplace"
            stage = package.parent / "host-artifacts" / host / kind
            shutil.copytree(
                self.artifact / "plugins/aquarium" if host == "agy" else self.artifact,
                stage,
            )
            manifest = {
                **self.manifest,
                "host_artifacts": {
                    host: {
                        "artifact_path": kind,
                        "sha256": builder.artifact_digest(stage),
                    }
                },
            }
            for suite in self.module.SELECTED_HOST.SUITES:
                overrides = extra if suite == "haeryong-adoption" else {}
                path.write_text(
                    json.dumps({**GUEST_CONTEXT, "guest_host": host, **overrides})
                )
                with (
                    self.subTest(host=host, suite=suite),
                    mock.patch.object(
                        self.module, "HARNESS_ROOT", clean / "tests/vm/recipes"
                    ),
                    mock.patch.object(
                        self.module, "seal_haeryong_adoption", return_value=([], {})
                    ),
                ):
                    run, _ = self.build(
                        suite,
                        mode="manual",
                        repository=clean,
                        artifact_dir=package,
                        artifact_manifest=manifest,
                        context_path=path,
                        baseline_profile=self.baseline(),
                        haeryong_adoption_input=clean
                        if suite == "haeryong-adoption"
                        else None,
                    )
                    spec = json.loads((run / "spec-0.json").read_text())
                    env = spec["workload"]["environment"]
                    assert env["AQUARIUM_GUEST_HOST"] == host
                    for other in self.module.SUPPORTED_GUEST_HOSTS:
                        assert (f"AQUARIUM_GUEST_{other.upper()}" in env) == (
                            other == host
                        )
                    inputs = json.loads(
                        (run / "bundle/harness/inputs.json").read_text()
                    )
                    assert inputs["requested_host"] == host
                    if overrides:
                        assert inputs["config_root"] == env[config_env] == custom
                    elif config_env:
                        assert "config_root" not in inputs and config_env not in env
                    assert set(inputs["host_artifact_tree_sha256"]) == {host}
                    assert (
                        f"host-artifacts/{host}.tar.gz"
                        in spec["input"]["selected_files"]
                    )

    def test_four_host_qualification_requires_all_four_hosts_and_clean_checkout(self):
        clean = Path(tempfile.mkdtemp(prefix="four-host-bundle-", dir=self.work))
        self.module._git(
            self.repository, "clone", "-q", str(self.repository), str(clean)
        )
        host_artifacts_dir = self.artifact.parent / "host-artifacts"
        builder = self.module._load_candidate_artifact()
        four_host_entries: dict[str, dict[str, str]] = {
            "agy": dict(self.manifest["host_artifacts"]["agy"])
        }
        for host in ("claude", "codex", "zcode"):
            d = host_artifacts_dir / host / "marketplace"
            d.mkdir(parents=True, exist_ok=True)
            (d / "marker.txt").write_text(f"sealed-{host}\n")
            four_host_entries[host] = {
                "schema": "aquarium-dev-artifact-manifest/v1",
                "git_sha": self.git_sha,
                "development_version": self.manifest["development_version"],
                "artifact_kind": f"{host}-plugin",
                "artifact_path": "marketplace",
                "sha256": builder.artifact_digest(d),
            }
        four_manifest = {**self.manifest, "host_artifacts": four_host_entries}
        try:
            with mock.patch.object(
                self.module, "HARNESS_ROOT", clean / "tests/vm/recipes"
            ):
                run_dir, record = self.build(
                    "four-host-qualification",
                    mode="manual",
                    repository=clean,
                    artifact_manifest=four_manifest,
                )
                self.assertEqual(record["declared_suites"], ["four-host-qualification"])
                spec = json.loads((run_dir / "spec-0.json").read_text())
                self.assertEqual(spec["mode"], "manual")
                self.assertEqual(
                    spec["manual"]["required_scenarios"],
                    [
                        "four-host-coexistence-discovery",
                        "prior-edition-replacement",
                        "commit-gate-enforcement",
                        "direct-execution",
                        "delegated-execution",
                        "zero-drift-restoration",
                    ],
                )
                inputs_doc = json.loads(
                    (run_dir / "bundle/harness/inputs.json").read_text()
                )
                for host in ("agy", "claude", "codex", "zcode"):
                    archive_rel = f"host-artifacts/{host}.tar.gz"
                    self.assertIn(archive_rel, spec["input"]["selected_files"])
                    self.assertFalse(
                        any(
                            entry.startswith(f"host-artifacts/{host}/")
                            for entry in spec["input"]["selected_files"]
                        )
                    )
                    self.assertIn(host, inputs_doc["host_artifact_tree_sha256"])
                    self.assertIn(host, inputs_doc["host_artifact_archive_sha256"])
                    archive_bytes = (run_dir / "bundle" / archive_rel).read_bytes()
                    self.assertEqual(
                        inputs_doc["host_artifact_archive_sha256"][host],
                        hashlib.sha256(archive_bytes).hexdigest(),
                    )
                # F1: Prebuilt manifest host_artifacts `sha256` mismatch AND missing host entry fail closed.
                bad_sha_manifest = {
                    **four_manifest,
                    "host_artifacts": {
                        **four_host_entries,
                        "agy": {
                            **four_host_entries["agy"],
                            "sha256": "sha256:" + "0" * 64,
                        },
                    },
                }
                with self.assertRaisesRegex(
                    self.module.BundleError, "digest differs from manifest"
                ):
                    self.build(
                        "four-host-qualification",
                        mode="manual",
                        repository=clean,
                        artifact_manifest=bad_sha_manifest,
                    )
                missing_entry_manifest = {
                    **four_manifest,
                    "host_artifacts": {
                        k: v for k, v in four_host_entries.items() if k != "zcode"
                    },
                }
                with self.assertRaisesRegex(
                    self.module.BundleError, "missing host_artifacts entries for: zcode"
                ):
                    self.build(
                        "four-host-qualification",
                        mode="manual",
                        repository=clean,
                        artifact_manifest=missing_entry_manifest,
                    )
                missing_one = dict(GUEST_CONTEXT)
                del missing_one["guest_zcode"]
                missing_path = self.work / "guest-context-missing-zcode.json"
                missing_path.write_text(json.dumps(missing_one))
                with self.assertRaisesRegex(
                    self.module.BundleError, "all four host binaries"
                ):
                    self.build(
                        "four-host-qualification",
                        mode="manual",
                        repository=clean,
                        context_path=missing_path,
                        artifact_manifest=four_manifest,
                    )
                shutil.rmtree(host_artifacts_dir / "zcode")
                with self.assertRaisesRegex(self.module.BundleError, "missing: zcode"):
                    self.build(
                        "four-host-qualification",
                        mode="manual",
                        repository=clean,
                        artifact_manifest=four_manifest,
                    )
            with self.assertRaisesRegex(
                self.module.BundleError, "clean exact candidate"
            ):
                self.build(
                    "four-host-qualification",
                    mode="manual",
                    artifact_manifest=four_manifest,
                )
        finally:
            for host in ("claude", "codex", "zcode"):
                shutil.rmtree(host_artifacts_dir / host, ignore_errors=True)

    def test_prebuilt_agy_requires_sealed_agy_host_artifact(self):
        # L1 prebuilt path: missing host-artifacts/agy fails closed for guest_host=agy.
        isolated = self.work / "prebuilt-no-agy/marketplace"
        shutil.copytree(self.artifact, isolated)
        with self.assertRaisesRegex(
            self.module.BundleError, "guest_host=agy requires sealed host-artifacts"
        ):
            self.build(
                "install", artifact_dir=isolated, artifact_manifest=self.manifest
            )

    def test_host_artifact_tar_gz_selection_determinism_and_unconditional_size_cap(
        self,
    ):
        # 1. Neutral suite seals 0 host artifacts even when prebuilt host-artifacts/agy exists.
        neutral_dir, _ = self.build("guard-failure-probe")
        neutral_spec = json.loads((neutral_dir / "spec-0.json").read_text())
        neutral_inputs = json.loads(
            (neutral_dir / "bundle/harness/inputs.json").read_text()
        )
        self.assertFalse(
            any(
                entry.startswith("host-artifacts/")
                for entry in neutral_spec["input"]["selected_files"]
            )
        )
        self.assertNotIn("host_artifact_tree_sha256", neutral_inputs)
        self.assertNotIn("host_artifact_archive_sha256", neutral_inputs)
        self.assertFalse((neutral_dir / "bundle/host-artifacts").exists())

        # 2. Single-host AGY suite seals ONLY host-artifacts/agy.tar.gz with deterministic bytes & digests.
        agy_dir_1, _ = self.build("install")
        agy_dir_2, _ = self.build("install")
        spec_1 = json.loads((agy_dir_1 / "spec-0.json").read_text())
        inputs_1 = json.loads((agy_dir_1 / "bundle/harness/inputs.json").read_text())
        inputs_2 = json.loads((agy_dir_2 / "bundle/harness/inputs.json").read_text())
        host_entries = [
            entry
            for entry in spec_1["input"]["selected_files"]
            if entry.startswith("host-artifacts/")
        ]
        self.assertEqual(host_entries, ["host-artifacts/agy.tar.gz"])
        self.assertEqual(list(inputs_1["host_artifact_tree_sha256"]), ["agy"])
        self.assertEqual(list(inputs_1["host_artifact_archive_sha256"]), ["agy"])
        self.assertEqual(
            (agy_dir_1 / "bundle/host-artifacts/agy.tar.gz").read_bytes(),
            (agy_dir_2 / "bundle/host-artifacts/agy.tar.gz").read_bytes(),
        )
        self.assertEqual(
            inputs_1["host_artifact_archive_sha256"]["agy"],
            inputs_2["host_artifact_archive_sha256"]["agy"],
        )

        # 3. build_bundle enforces require_selected_size unconditionally on non-Mulgae suites.
        with (
            mock.patch.object(
                self.module,
                "require_selected_size",
                side_effect=self.module.BundleError(
                    "install selected input is 50331649 bytes; native aggregate maximum is 50331648"
                ),
            ) as size_check,
            self.assertRaisesRegex(self.module.BundleError, "50331648"),
        ):
            self.build("install")
        size_check.assert_called_once()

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
                "archive_sha256": hashes["archive.tar.gz"],
                "binary_sha256": hashes["bin/podway"],
                "contract_generation": 2,
                "extract_binary": True,
            },
        )
        spec = json.loads((run_dir / "spec-0.json").read_text())
        prefix = upgrade["previous_payload_root"]
        self.assertNotIn(prefix + "/bin/podway", spec["input"]["selected_files"])
        for relative in hashes:
            if relative != "bin/podway":
                self.assertIn(prefix + "/" + relative, spec["input"]["selected_files"])

    def test_all_keeps_podway_upgrade_profile_separate(self):
        registry = self.module.load_suites()["suites"]
        self.assertEqual(len(registry), 19)
        excluded = {
            "squad-channel",
            "mulgae-adoption",
            "herdr-runtimes",
            "four-host-qualification",
            "single-host-qualification",
            "haeryong-adoption",
        }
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
            with (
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
                    "four-host-qualification",
                    mode="manual",
                    repository=clean,
                    candidate_sha=self.git_sha,
                )
            materialize.assert_not_called()
            dirty.unlink()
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
                "v0.2.20" if name == "podway-candidate" else "v0.2.14",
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
            if name in {
                "podway-upgrade",
                "release-acceptance",
                "release-orchestration",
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

    def test_agy_host_artifact_pins_host_filtered_skill_tree(self):
        custom_root = Path(tempfile.mkdtemp(prefix="vm-agy-pin-", dir=str(self.work)))
        self.addCleanup(shutil.rmtree, custom_root, True)
        marketplace = custom_root / "marketplace"
        shutil.copytree(self.artifact, marketplace)
        extra_agents = marketplace / "plugins/aquarium/skills/task-handler/agents"
        extra_agents.mkdir(parents=True, exist_ok=True)
        (extra_agents / "openai.yaml").write_text("interface:\n  display_name: T\n")
        agy_prebuilt = custom_root / "host-artifacts/agy/plugin"
        shutil.copytree(
            self.artifact.parent / "host-artifacts/agy/plugin", agy_prebuilt
        )

        builder = self.module._load_candidate_artifact()
        manifest = {
            **self.manifest,
            "host_artifacts": {
                "agy": {
                    **self.manifest["host_artifacts"]["agy"],
                    "sha256": builder.artifact_digest(agy_prebuilt),
                }
            },
        }
        expected_agy_skills = self.module.skill_tree_digest_from_directory(
            agy_prebuilt / "skills"
        )
        expected_codex_skills = self.module.skill_tree_digest_from_directory(
            marketplace / "plugins/aquarium/skills"
        )
        self.assertNotEqual(expected_agy_skills, expected_codex_skills)

        run_dir, _ = self.build(
            suite="podway-upgrade",
            mode="manual",
            artifact_dir=marketplace,
            artifact_manifest=manifest,
        )
        for profile_name in ("profile/candidate.json", "profile/podway-candidate.json"):
            profile = json.loads((run_dir / "bundle" / profile_name).read_text())
            plugin = next(
                c for c in profile["components"] if c["name"] == "aquarium-plugin"
            )
            self.assertEqual(plugin["skill_tree"]["sha256"], expected_agy_skills)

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
        # L1: AGY host artifact is required, built alone, and sealed as `.tar.gz` for guest_host=agy.
        self.assertTrue((run_dir / "bundle/host-artifacts/agy.tar.gz").is_file())
        self.assertFalse((run_dir / "bundle/host-artifacts/agy").exists())
        self.assertEqual(
            sorted(p.name for p in (run_dir / "build-output/host-artifacts").iterdir()),
            ["agy"],
        )
        self.assertEqual(
            sorted(p.name for p in (run_dir / "bundle/host-artifacts").iterdir()),
            ["agy.tar.gz"],
        )
        # L1: If candidate_artifact.build_host fails for agy under guest_host=agy, build fails closed.
        broken_repo = self.work / "broken-agy-repo"
        shutil.copytree(self.repository, broken_repo)
        shutil.rmtree(broken_repo / "plugins/aquarium/.antigravity-plugin")
        subprocess.run(["git", "-C", str(broken_repo), "add", "-A"], check=True)
        subprocess.run(
            ["git", "-C", str(broken_repo), "commit", "-qm", "drop agy manifest"],
            check=True,
        )
        broken_run = Path(
            tempfile.mkdtemp(prefix="vm-build-broken-", dir=str(self.work))
        )
        broken_run.chmod(0o700)
        with (
            mock.patch.object(
                self.module, "HARNESS_ROOT", broken_repo / "tests/vm/recipes"
            ),
            self.assertRaisesRegex(
                self.module.BundleError, "candidate agy artifact build failed"
            ),
        ):
            self.module.build_bundle(
                run_dir=broken_run,
                context_path=self.context_path,
                suites_selection="install",
                resource_id="synthetic-resource",
                mode="auto",
                repository=broken_repo,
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


def test_four_host_qualification_registry_uses_exact_manual_authority():
    host = load_module("four_host_bundle", REPOSITORY / "tests/vm/host_bundle.py")
    cases = json.loads(
        (
            REPOSITORY / "tests/vm/fixtures/four-host-qualification/cases.json"
        ).read_bytes()
    )["cases"]
    registry = host.load_suites()
    assert len(registry["suites"]) == 19
    row = registry["suites"]["four-host-qualification"]
    assert row["modes"] == ["manual"]
    assert (
        row["authorization_reference"] == "epic-052-task251-explicit-vm-test-authority"
    )
    assert row["environment_profile"] == "candidate"
    assert row["manual"]["required_scenarios"] == list(cases)
    assert {
        f"results/four-host-qualification/{name}"
        for name in (
            "originals.tar",
            "originals.manifest.json",
            *(case + ".json" for case in cases),
        )
    } <= set(row["required_outputs"])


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
    assert "v014-upgrade" not in scenarios
    assert "v015-upgrade" not in scenarios
    assert {"v016-upgrade", "exchange-plan-mode"} <= set(scenarios)


def test_task262_haeryong_adoption_registry_and_sealing(tmp_path):
    import io
    import tarfile

    host = load_module(
        "haeryong_adoption_bundle", REPOSITORY / "tests/vm/host_bundle.py"
    )
    cases = json.loads(
        (REPOSITORY / "tests/vm/fixtures/haeryong-adoption/cases.json").read_bytes()
    )["cases"]
    registry = host.load_suites()
    assert len(registry["suites"]) == 19
    row = registry["suites"]["haeryong-adoption"]
    assert row["modes"] == ["manual"]
    assert (
        row["authorization_reference"] == "epic-054-task263-explicit-vm-test-authority"
    )
    assert row["environment_profile"] == "candidate"
    assert row["manual"]["required_scenarios"] == list(cases)
    assert {
        f"results/haeryong-adoption/{name}"
        for name in (
            "originals.tar",
            "originals.manifest.json",
            *(case + ".json" for case in cases),
        )
    } <= set(row["required_outputs"])

    # Build a synthetic AQUARIUM_VM_HAERYONG_ADOPTION_INPUT directory and seal it.
    source = (tmp_path / "haeryong-input").resolve()
    source.mkdir(parents=True)
    skill_bytes = b"---\nname: use-haeryong\ndescription: Synthetic.\n---\n"
    binary_bytes = b"#!/bin/sh\necho synthetic\n"
    compat_bytes = (
        json.dumps({"schema": "haeryong-macos-distribution/v1", "version": "0.1.1"})
        + "\n"
    ).encode("utf-8")
    inner_files = {
        "compatibility.json": compat_bytes,
        "haeryong": binary_bytes,
        "skills/use-haeryong/SKILL.md": skill_bytes,
    }
    inner_sums = "".join(
        f"{hashlib.sha256(raw).hexdigest()}  {rel}\n"
        for rel, raw in sorted(inner_files.items())
    ).encode("utf-8")
    inner_files["SHA256SUMS"] = inner_sums

    archive_path = source / host.HAERYONG.HAERYONG_ARCHIVE_NAME
    with tarfile.open(archive_path, "w:gz") as tar:
        for rel, raw in sorted(inner_files.items()):
            info = tarfile.TarInfo(name=rel)
            info.size = len(raw)
            info.mode = 0o755 if rel == "haeryong" else 0o644
            tar.addfile(info, io.BytesIO(raw))

    archive_sha = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    outer_sums = source / "SHA256SUMS"
    outer_sums.write_text(
        f"{archive_sha}  {host.HAERYONG.HAERYONG_ARCHIVE_NAME}\n", encoding="utf-8"
    )
    outer_sha = hashlib.sha256(outer_sums.read_bytes()).hexdigest()
    skill_sha = hashlib.sha256(skill_bytes).hexdigest()

    for rel in host.HAERYONG.STACK_DIAGRAM_FILES:
        dest = source / "skills/stack-diagram" / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(
            "---\nname: stack-diagram\ndescription: Synthetic.\n---\n"
            if rel == "SKILL.md"
            else "fixture\n",
            encoding="utf-8",
        )

    bundle = tmp_path / "bundle"
    bundle.mkdir()
    with (
        mock.patch.object(host.HAERYONG, "HAERYONG_OUTER_SHA256SUMS_SHA256", outer_sha),
        mock.patch.object(host.HAERYONG, "HAERYONG_ARCHIVE_SHA256", archive_sha),
        mock.patch.object(host.HAERYONG, "HAERYONG_SKILL_SHA256", skill_sha),
    ):
        copied, metadata = host.seal_haeryong_adoption(source, bundle)
        assert len(copied) == 2 + 19
        assert metadata["payload_root"] == host.HAERYONG.PAYLOAD_ROOT
        assert metadata["archive_sha256"] == archive_sha
        assert metadata["skill_sha256"] == skill_sha
        assert metadata["stack_diagram_file_count"] == 19
        assert metadata["compatibility_schema"] == "haeryong-macos-distribution/v1"

        # Extra unexpected file in input directory must be refused.
        extra = source / "unexpected.txt"
        extra.write_text("nope\n", encoding="utf-8")
        try:
            host.seal_haeryong_adoption(source, tmp_path / "bundle-extra")
        except host.BundleError as error:
            assert "exact SHA256SUMS" in str(error)
        else:
            raise AssertionError("extra input file was accepted")
        extra.unlink()

        # Tampered outer SHA256SUMS must be refused.
        outer_sums.write_text(
            f"{'0' * 64}  {host.HAERYONG.HAERYONG_ARCHIVE_NAME}\n", encoding="utf-8"
        )
        try:
            host.seal_haeryong_adoption(source, tmp_path / "bundle-tampered")
        except host.BundleError as error:
            assert "Haeryong adoption input refused" in str(error)
        else:
            raise AssertionError("tampered outer SHA256SUMS was accepted")


@pytest.mark.parametrize("suite", ["haeryong-adoption", "single-host-qualification"])
@pytest.mark.parametrize("selected", [None, "agy", "codex", "claude", "zcode", "other"])
def test_only_development_suites_can_select_one_of_four_hosts(
    tmp_path, suite, selected
):
    host = load_module("vm_selectable", BUNDLE_PATH)
    path = tmp_path / "context.json"
    context = dict(GUEST_CONTEXT)
    if selected is None:
        context.pop("guest_host")
    else:
        context["guest_host"] = selected
    path.write_text(json.dumps(context))
    if selected == "other":
        with pytest.raises(host.BundleError, match="guest_host must be"):
            host.load_guest_context(path, suite=suite)
        return
    requested = selected or "agy"
    parsed = host.load_guest_context(path, suite=suite)
    assert parsed["guest_host"] == requested
    assert set(parsed) & host.OPTIONAL_HOST_TOKENS == {"guest_" + requested}
    if requested in ("claude", "zcode"):
        field = "guest_" + host.SELECTED_HOST.CONFIG_ENV[requested].lower()
        home = context["guest_home"]
        assert field not in parsed
        path.write_text(json.dumps({**context, field: None}))
        assert field not in host.load_guest_context(path, suite=suite)
        default = f"{home}/.{requested}"
        path.write_text(json.dumps({**context, field: default}))
        assert host.load_guest_context(path, suite=suite)[field] == default
        for invalid in (home, "relative", "/outside", f"{home}/../other"):
            path.write_text(json.dumps({**context, field: invalid}))
            with pytest.raises(host.BundleError, match=field):
                host.load_guest_context(path, suite=suite)
        path.write_text(json.dumps(context))
        for other in ("all", "release-acceptance", "four-host-qualification"):
            with pytest.raises(host.BundleError, match="guest_host must be"):
                host.load_guest_context(path, suite=other)
    del context["guest_" + requested]
    path.write_text(json.dumps(context))
    with pytest.raises(host.BundleError, match="guest_" + requested + " is required"):
        host.build_bundle(tmp_path / "run", path, suite, "vm-1", "manual")


def write_herdr_package(mulgae, root, monkeypatch, fault=None):
    import io
    import tarfile

    metadata = {
        "name": "herdr-zcode",
        "version": "0.2.1",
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
            f"\tmod\t{mulgae.MODULE}\t{'v0.1.27' if fault == 'mod' else tag}\th1:{'a' * 43}=",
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
    assert input_data["herdr_zcode_skill_commit"] == mulgae.HERDR_SKILL_COMMIT
    copied = bundle / input_data["payload_root"]
    assert mulgae.inventory(copied) == input_data["files"].keys()
    assert all(
        mulgae.file_digest(copied, name) == pin
        for name, pin in input_data["files"].items()
    )
    components = {row["name"]: row for row in profile["components"]}
    assert components["mulgae"]["version"] == mulgae.NEW
    assert components["herdr-zcode"]["version"] == "0.2.1"
    assert components["use-herdr-zcode"]["pin"]["commit"] == mulgae.HERDR_SKILL_COMMIT
    assert {row["name"] for row in stable["components"]}.isdisjoint({"herdr-zcode"})


@pytest.mark.parametrize(
    "fault", ["baseline", "malformed-pin", "unexpected-file", "skill-extra"]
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
    elif fault == "unexpected-file":
        (source / "historical-leftover.json").write_text("unexpected")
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
        version="0.1.24",
        provenance={
            "release_tag": "v0.1.24",
            "tag_commit": "d51e8035c0634fff6e003d703ab7cb74da6d85bf",
        },
    )
    plugin["skill_tree"] = {
        "name": "aquarium",
        "installation_scope": "codex-plugin-cache",
        "sha256": "a118fa357ca89bab7898c9add73080d5500bed8873a141ab41993ec9c214ec13",
        "digest_algorithm": "aquarium-skill-tree-sha256/v1",
    }
    profile["components"] = [
        row for row in profile["components"] if row["name"] != "podway"
    ]
    assert host.mulgae_baseline(profile) == pins[mulgae.OLD]
    cli = next(row for row in profile["components"] if row["name"] == "mulgae")
    new_commit, _, new_skill_sha = mulgae.RELEASES[mulgae.NEW]
    cli.update(
        version=mulgae.NEW,
        executable_sha256="sha256:" + pins[mulgae.NEW],
        provenance={"release_tag": mulgae.NEW, "tag_commit": new_commit},
    )
    use_mulgae = next(
        row for row in profile["components"] if row["name"] == "use-mulgae"
    )
    use_mulgae["pin"]["commit"] = new_commit
    use_mulgae["skill_tree"]["sha256"] = new_skill_sha
    assert host.mulgae_baseline(profile) == pins[mulgae.NEW]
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


def _create_worktree_bundle_fixture(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    for argv in (
        ["init", "-q", "-b", "main"],
        ["config", "user.name", "T"],
        ["config", "user.email", "t@example.invalid"],
    ):
        subprocess.run(["git", "-C", str(repo), *argv], check=True)
    files = {
        ".agents/plugins/marketplace.json": '{"name": "synthetic-market"}\n',
        ".claude-plugin/marketplace.json": '{"name": "synthetic-market"}\n',
        "plugins/aquarium/.antigravity-plugin/plugin.json": '{"name": "aquarium", "version": "0.1.21"}\n',
        "plugins/aquarium/.claude-plugin/plugin.json": '{"name": "aquarium", "version": "0.1.21"}\n',
        "plugins/aquarium/.codex-plugin/plugin.json": '{"name": "aquarium", "version": "0.1.21"}\n',
        "plugins/aquarium/.zcode-plugin/plugin.json": '{"name": "aquarium", "version": "0.1.21"}\n',
        "plugins/aquarium/skills/dev-setup/SKILL.md": "---\nname: dev-setup\ndescription: fixture\n---\nbody\n",
        "plugins/aquarium/skills/dev-setup/agents/openai.yaml": "interface:\n  display_name: Dev Setup\n",
        "plugins/aquarium/tools/aquarium-status/install.py": "# synthetic\n",
        "tests/vm/recipes/guest_main.py": "print('ok')\n",
        "tests/vm/recipes/guest_entry.sh": "#!/bin/sh\nexit 0\n",
        "tests/vm/recipes/scenarios/manual-hold.md": "manual\n",
        "tests/vm/recipes/scenarios/single-host-qualification.md": "single\n",
        "tests/vm/recipes/scenarios/four-host-qualification.md": "four\n",
        "tests/vm/recipes/scenarios/release-acceptance.md": "ra\n",
        "tests/vm/recipes/scenarios/podway-upgrade.md": "pw\n",
        "tests/vm/recipes/scenarios/mulgae-adoption.md": "mu\n",
        "tests/vm/recipes/scenarios/sorage-adoption.md": "so\n",
        "tests/vm/recipes/scenarios/haeryong-adoption.md": "ha\n",
    }
    for rel, content in files.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    (repo / "tests/vm/recipes/guest_entry.sh").chmod(0o755)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-qm", "base"], check=True)
    base_sha = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True
    ).strip()
    subprocess.run(["git", "-C", str(repo), "tag", "v0.1.21"], check=True)
    subprocess.run(
        ["git", "-C", str(repo), "checkout", "-qb", "feat/pre-commit-vm"], check=True
    )
    # Introduce uncommitted working-tree changes.
    (repo / "plugins/aquarium/skills/dev-setup/SKILL.md").write_text(
        "---\nname: dev-setup\ndescription: dirty\n---\nworktree-edit\n",
        encoding="utf-8",
    )
    (repo / "plugins/aquarium/skills/dev-setup/notes.md").write_text(
        "untracked candidate note\n", encoding="utf-8"
    )
    context_path = tmp_path / "guest-context.json"
    context_path.write_text(json.dumps(GUEST_CONTEXT), encoding="utf-8")
    validator = load_validator()
    stable = json.loads(
        (
            PROFILES_ROOT
            / "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0-podway-0.2.14.json"
        ).read_text()
    )
    # Rebind prior skill tree digest to this synthetic fixture's v0.1.21 tag.
    for comp in stable["components"]:
        if comp["name"] == "aquarium-plugin":
            comp["provenance"] = {"release_tag": "v0.1.21", "tag_commit": base_sha}
            prior_dir = tmp_path / "prior-skills"
            (prior_dir / "dev-setup/agents").mkdir(parents=True)
            (prior_dir / "dev-setup/SKILL.md").write_text(
                "---\nname: dev-setup\ndescription: fixture\n---\nbody\n",
                encoding="utf-8",
            )
            (prior_dir / "dev-setup/agents/openai.yaml").write_text(
                "interface:\n  display_name: Dev Setup\n",
                encoding="utf-8",
            )
            comp["skill_tree"]["sha256"] = validator.tree_digest_from_directory(
                prior_dir
            )
    baseline_path = tmp_path / "baseline.json"
    baseline_path.write_text(json.dumps(stable), encoding="utf-8")
    return repo, base_sha, context_path, baseline_path, validator


def test_worktree_source_mode_seals_dev_suites_and_refuses_committed_only_gates(
    tmp_path,
):
    host = load_module("vm_host_bundle_worktree_test", BUNDLE_PATH)
    repo, base_sha, context_path, baseline_path, validator = (
        _create_worktree_bundle_fixture(tmp_path)
    )

    with mock.patch.object(host, "HARNESS_ROOT", repo / "tests/vm/recipes"):
        run_install = tmp_path / "run-install"
        run_install.mkdir()
        record = host.build_bundle(
            run_install,
            context_path,
            "install",
            "utm-macos-main",
            "auto",
            repository=repo,
            source_mode="worktree",
        )
        binding = record["installation_binding"]
        assert binding["source_mode"] == "worktree"
        assert binding["candidate_git_sha"] == base_sha
        assert binding["dirty_harness_snapshot"] is True
        payload_sha = binding["payload_tree_sha256"]
        assert len(payload_sha) == 64
        assert (
            binding["development_version"] == f"v0.1.21-dev.worktree.{payload_sha[:12]}"
        )
        builder = host._load_candidate_artifact()
        expected_unified = builder.compute_payload_digest(repo, source="worktree")
        expected_agy = builder.compute_payload_digest(
            repo, source="worktree", host="agy"
        )
        assert (
            expected_unified["skill_tree_sha256"] != expected_agy["skill_tree_sha256"]
        )
        assert binding["payload_tree_sha256"] == expected_unified["payload_tree_sha256"]
        assert binding["skill_tree_sha256"] == expected_unified["skill_tree_sha256"]
        assert (
            binding["host_payload_tree_sha256"]["agy"]
            == expected_agy["payload_tree_sha256"]
        )
        assert (
            binding["host_skill_tree_sha256"]["agy"]
            == expected_agy["skill_tree_sha256"]
        )

        inputs = json.loads(
            (run_install / "bundle/harness/inputs.json").read_text(encoding="utf-8")
        )
        assert inputs["candidate"]["source_mode"] == "worktree"
        assert inputs["candidate"]["worktree_dirty"] is True
        assert inputs["candidate"]["payload_tree_sha256"] == payload_sha
        assert (
            inputs["candidate"]["skill_tree_sha256"]
            == expected_unified["skill_tree_sha256"]
        )
        assert (
            inputs["host_payload_tree_sha256"]["agy"]
            == expected_agy["payload_tree_sha256"]
        )
        assert (
            inputs["host_skill_tree_sha256"]["agy"] == expected_agy["skill_tree_sha256"]
        )
        assert (
            inputs["host_artifacts"]["agy"]["development_version"]
            == binding["development_version"]
        )
        assert (
            run_install / "bundle/artifact/plugins/aquarium/skills/dev-setup/notes.md"
        ).is_file()

        candidate_profile = json.loads(
            (run_install / "bundle/profile/candidate.json").read_text(encoding="utf-8")
        )
        assert f"-dev-worktree-{payload_sha[:12]}" in candidate_profile["profile_id"]
        plugin_component = next(
            row
            for row in candidate_profile["components"]
            if row["name"] == "aquarium-plugin"
        )
        assert (
            plugin_component["skill_tree"]["sha256"]
            == expected_agy["skill_tree_sha256"]
        )
        assert validator.validate_profile(candidate_profile) == []

        spec = json.loads((run_install / "spec-0.json").read_text(encoding="utf-8"))
        assert set(spec) <= host.SPEC_SCHEMA_KEYS
        assert spec["provenance"]["evidence_class"] == "development"

        # Single-host-qualification succeeds in worktree mode on a dirty worktree.
        run_single = tmp_path / "run-single"
        run_single.mkdir()
        single_record = host.build_bundle(
            run_single,
            context_path,
            "single-host-qualification",
            "utm-macos-main",
            "manual",
            repository=repo,
            baseline_profile=baseline_path,
            source_mode="worktree",
        )
        assert single_record["installation_binding"]["source_mode"] == "worktree"

        # Committed-only official release & tool-adoption gates plus SUITE=all fail closed.
        for blocked_suite in (
            "all",
            "release-acceptance",
            "four-host-qualification",
            "podway-upgrade",
            "mulgae-adoption",
            "sorage-adoption",
            "haeryong-adoption",
        ):
            blocked_run = tmp_path / f"run-blocked-{blocked_suite}"
            blocked_run.mkdir()
            with pytest.raises(
                host.BundleError, match="SOURCE=committed|committed-only"
            ):
                host.build_bundle(
                    blocked_run,
                    context_path,
                    blocked_suite,
                    "utm-macos-main",
                    "manual",
                    repository=repo,
                    source_mode="worktree",
                )

        # Non-HEAD candidate_sha is refused in worktree mode.
        bad_sha_run = tmp_path / "run-bad-sha"
        bad_sha_run.mkdir()
        with pytest.raises(host.BundleError, match="non-HEAD"):
            host.build_bundle(
                bad_sha_run,
                context_path,
                "install",
                "utm-macos-main",
                "auto",
                repository=repo,
                candidate_sha="0" * 40,
                source_mode="worktree",
            )

        # Prebuilt manifest source_mode mismatch is refused.
        bad_prebuilt = tmp_path / "run-bad-prebuilt"
        bad_prebuilt.mkdir()
        with pytest.raises(host.BundleError, match="source_mode"):
            host.build_bundle(
                bad_prebuilt,
                context_path,
                "install",
                "utm-macos-main",
                "auto",
                repository=repo,
                candidate_sha=base_sha,
                artifact_dir=run_install / "bundle/artifact",
                artifact_manifest={
                    "schema": "aquarium-dev-artifact-manifest/v1",
                    "git_sha": base_sha,
                    "source_mode": "committed",
                    "development_version": f"v0.1.21-dev.{base_sha[:12]}",
                },
                source_mode="worktree",
            )
