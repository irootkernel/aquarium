from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import pytest

REPOSITORY = Path(__file__).resolve().parents[2]
RECIPES_ROOT = REPOSITORY / "tests/vm/recipes"
if str(RECIPES_ROOT) not in sys.path:
    sys.path.insert(0, str(RECIPES_ROOT))
ENTRY_PATH = RECIPES_ROOT / "guest_entry.sh"
MAIN_PATH = RECIPES_ROOT / "guest_main.py"
TREE_DIGEST_PATH = RECIPES_ROOT / "tree_digest.py"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


FAKE_INSTALLER_STAGE = """#!/usr/bin/env python3
import os
import sys
import time

home = os.environ["FAKE_HOME"]
versions = os.path.join(home, ".aquarium/status-runtime/versions")
os.makedirs(versions, exist_ok=True)
if os.environ.get("FAKE_INSTALLER_MODE") == "miss":
    raise SystemExit(0)
os.makedirs(os.path.join(versions, ".generation.staging"), exist_ok=True)
time.sleep(120)
"""

FAKE_INSTALLER_REFUSE = """#!/usr/bin/env python3
import json
import sys

print(json.dumps({
    "schema": "aquarium-status-runtime-error/v1",
    "error": {"code": "runtime_install_failed"},
}), file=sys.stderr)
raise SystemExit(1)
"""


class CombinationRecipeTest(unittest.TestCase):
    def setUp(self):
        import types

        self.work = Path(tempfile.mkdtemp(prefix="vm-combination-")).resolve()
        self.addCleanup(shutil.rmtree, self.work, True)
        self.module = load_module(
            "vm_combination_recipe_unit", RECIPES_ROOT / "haepari_combination.py"
        )
        self.results = self.work / "results/haepari-combination"
        self.results.mkdir(parents=True)
        self.context = types.SimpleNamespace(
            root=self.work,
            home=self.work / "login-home",
            checkout=REPOSITORY,
            job={"job_id": "p-original", "lease_generation": "1"},
            inputs={"candidate": {"git_sha": "a" * 40}},
            profile_digest=lambda _name: "b" * 64,
            profile=lambda _name: {"profile_id": "combination-unit", "components": []},
        )

    def index(self, status="pass"):
        module = self.module
        document = {**module.binding(self.context), "cases": {}}
        for name, variants in module.CASES.items():
            path = self.results / "originals" / name / "original.txt"
            path.parent.mkdir(parents=True)
            path.write_text(
                "actual-shaped fixture original including negative outcomes"
            )
            document["cases"][name] = {
                "observations": [
                    {
                        "variant": variant,
                        "status": status,
                        "evidence_class": "native-installed",
                        "decision_reference": "unit-operator",
                        "required": [path.relative_to(self.work).as_posix()],
                    }
                    for variant, _native in variants
                ]
            }
        module.lib.write_document(self.results / "case-index.json", document)
        for name in (
            "baseline",
            "target",
            "clean-home-ready",
            "clean-install",
            "transition-upgrade",
            "tools",
            "busy",
            "locks",
            "assessments",
            "resource-p",
            "consumer-cleanup",
            "inventory-post-cleanup",
        ):
            module.lib.write_document(
                self.results / (name + ".json"), {"fixture": True}
            )
        return document

    def archive(self, name="mulgae", data=b"exact executable", kind=None):
        path = self.work / (name.replace("/", "-") + ".tar.gz")
        with tarfile.open(path, "w:gz") as handle:
            item = tarfile.TarInfo(name)
            item.mode = 0o755
            if kind is None:
                item.size = len(data)
                handle.addfile(item, io.BytesIO(data))
            else:
                item.type = kind
                item.linkname = "../foreign"
                handle.addfile(item)
        row = {
            "archive_sha256": self.module.lib.sha256_file(path),
            "member": "mulgae",
            "binary_bytes": len(data),
            "binary_sha256": hashlib.sha256(data).hexdigest(),
        }
        return path, row

    def test_whole_archive_extracts_exact_executable_only(self):
        path, row = self.archive()
        target = self.work / "owned/bin/mulgae"
        self.module.extract_executable(path, target, row, whole=True)
        self.assertEqual(b"exact executable", target.read_bytes())
        self.assertTrue(target.stat().st_mode & 0o111)
        with self.assertRaises(FileExistsError):
            self.module.extract_executable(path, target, row, whole=True)

    def test_archive_refuses_traversal_links_wrong_size_and_hash(self):
        for fault in ("traversal", "symlink", "hardlink", "size", "hash"):
            with self.subTest(fault=fault):
                name = "../mulgae" if fault == "traversal" else "mulgae"
                kind = (
                    tarfile.SYMTYPE
                    if fault == "symlink"
                    else tarfile.LNKTYPE
                    if fault == "hardlink"
                    else None
                )
                path, row = self.archive(name=name, kind=kind)
                if fault == "size":
                    row["binary_bytes"] += 1
                if fault == "hash":
                    row["binary_sha256"] = "a" * 64
                target = self.work / ("refused-" + fault)
                with self.assertRaises(self.module.lib.RecipeError):
                    self.module.extract_executable(path, target, row, whole=True)
        self.assertFalse((self.work.parent / "mulgae").exists())

    def test_guest_materializes_selected_haepari_archive_and_checks_full_skill(self):
        archive_root = "haepari-0.1.1-darwin-arm64"
        binary = b"exact executable"
        skill = b"---\nname: use-haepari\n---\n"
        for fault in (None, "sidecar", "skill"):
            with self.subTest(fault=fault):
                root = self.work / (fault or "match")
                payload = root / "payload"
                skill_path = payload / "skills/use-haepari/SKILL.md"
                skill_path.parent.mkdir(parents=True)
                skill_path.write_bytes(skill)
                results = root / "results"
                results.mkdir()
                archive = io.BytesIO()
                member = f"{archive_root}/haepari"
                with tarfile.open(fileobj=archive, mode="w:gz") as handle:
                    for name, data, mode in (
                        (member, binary, 0o755),
                        (f"{archive_root}/skill/use-haepari/SKILL.md", skill, 0o644),
                    ):
                        entry = tarfile.TarInfo(name)
                        entry.size, entry.mode = len(data), mode
                        handle.addfile(entry, io.BytesIO(data))
                    if fault == "skill":
                        handle.addfile(
                            tarfile.TarInfo(
                                f"{archive_root}/skill/use-haepari/extra.md"
                            )
                        )
                filename = f"{archive_root}.tar.gz"
                url = f"https://github.com/irootkernel/haepari/releases/download/v0.1.1/{filename}"
                digest = hashlib.sha256(archive.getvalue()).hexdigest()
                delivery = {
                    "haepari": {
                        "mode": "official-download",
                        "member": member,
                        "url": url,
                        "checksum_url": url + ".sha256",
                        "download_sha256": digest,
                        "source_commit": "a" * 40,
                        "binary_bytes": len(binary),
                        "binary_sha256": hashlib.sha256(binary).hexdigest(),
                    }
                }
                self.context.root = root
                self.context.inputs["combination"] = {
                    "payload_root": "payload",
                    "delivery": delivery,
                }
                self.module.lib.write_document(payload / "delivery.json", delivery)
                self.module.lib.write_document(
                    results / "baseline.json", self.module.binding(self.context)
                )
                downloads = {
                    url: archive.getvalue(),
                    url
                    + ".sha256": f"{digest}  {'wrong.tar.gz' if fault == 'sidecar' else filename}\n".encode(),
                }

                def download(argv, *, assets=downloads, **_kwargs):
                    Path(argv[-2]).write_bytes(assets[argv[-1]])
                    return subprocess.CompletedProcess(argv, 0, "", "")

                with mock.patch.object(self.module.lib, "run", side_effect=download):
                    if fault:
                        with self.assertRaises(self.module.lib.RecipeError):
                            self.module.materialize(self.context, results)
                    else:
                        self.assertEqual(
                            self.module.materialize(self.context, results), 0
                        )
                        report = json.loads(
                            (results / "materialization.json").read_text()
                        )
                        self.assertTrue(
                            report["binaries"]["haepari"][
                                "archive_skill_matches_sealed"
                            ]
                        )

    def test_custody_receipt_and_actual_binary_must_both_match(self):
        root = self.context.home / "haepari-artifact-custody/task100-unit"
        (root / "bin").mkdir(parents=True)
        binary = root / "bin/mulgae"
        binary.write_bytes(b"exact")
        digest = self.module.lib.sha256_file(binary)
        row = {
            "custody_root": str(root),
            "manifest_sha256": "a" * 64,
            "binary_sha256": digest,
            "binary_bytes": 5,
        }
        receipt = {
            "custody_root": str(root),
            "manifest_sha256": "a" * 64,
            "complete": True,
            "native_job": {
                "installation_id": "unit-installation",
                "job_id": "custody-original",
                "lease_generation": 4,
            },
            "tools": {"mulgae": {"sha256": digest}},
        }
        marker = root.with_name(root.name + ".owner.json")
        self.module.lib.write_document(
            marker,
            {
                "custody_root": str(root),
                "native_job": receipt["native_job"],
                "input_manifest_sha256": "a" * 64,
                "current_last_consumer": "TASK-102",
                "cleanup_owner": "CO",
                "cleanup_state": "intentionally retained; not removed",
            },
        )
        receipt["ownership_marker"] = str(marker)
        receipt["ownership_sha256"] = self.module.lib.sha256_file(marker)
        path = root / "custody-receipt.json"
        self.module.lib.write_document(path, receipt)
        with mock.patch.dict(
            os.environ,
            {
                "HAEPARI_PARENT_CONTEXT": json.dumps(
                    [
                        {
                            "installation_id": "unit-installation",
                            "job_id": "p-original",
                            "lease_generation": 1,
                            "nonce": "c" * 64,
                        }
                    ]
                )
            },
        ):
            self.assertEqual(
                binary, self.module.custody_binary(self.context, "mulgae", row)
            )
            self.context.inputs["combination"] = {
                "delivery": {"mulgae": {**row, "mode": "guest-custody"}}
            }
            retained = self.module.retained_custody(self.context)
            self.assertEqual(str(root), retained[0]["custody_root"])
            self.assertEqual("custody-original", retained[0]["native_job"]["job_id"])
            self.assertEqual(
                self.module.lib.sha256_file(marker), retained[0]["ownership_sha256"]
            )
            self.assertEqual("TASK-102", retained[0]["current_last_consumer"])
            receipt["manifest_sha256"] = "b" * 64
            self.module.lib.write_document(path, receipt)
            with self.assertRaisesRegex(self.module.lib.RecipeError, "receipt/pin"):
                self.module.custody_binary(self.context, "mulgae", row)
            receipt["manifest_sha256"] = "a" * 64
            self.module.lib.write_document(path, receipt)
            binary.write_bytes(b"other")
            with self.assertRaisesRegex(
                self.module.lib.RecipeError, "executable differs"
            ):
                self.module.custody_binary(self.context, "mulgae", row)

    def custody_fixture(self, suffix="six"):
        root = self.context.home / "haepari-artifact-custody" / ("task100-" + suffix)
        payload = self.work / ("custody-input-" + suffix)
        payload.mkdir()
        tools = {}
        for name in (
            "mulgae",
            "gaori",
            "sanho",
            "seongge",
            "schema-decode",
            "gaebokchi",
        ):
            data = name.encode()
            path = payload / (name + ".tar.gz")
            with tarfile.open(path, "w:gz") as handle:
                item = tarfile.TarInfo(name)
                item.size = len(data)
                item.mode = 0o755
                handle.addfile(item, io.BytesIO(data))
            tools[name] = {
                "archive": path.name,
                "archive_sha256": self.module.lib.sha256_file(path),
                "member": name,
                "binary_bytes": len(data),
                "binary_sha256": hashlib.sha256(data).hexdigest(),
                "source_commit": "a" * 40,
            }
        manifest = payload / "manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "custody_root": str(root),
                    "expected_guest_uuid": "unit-uuid",
                    "tools": tools,
                }
            )
        )
        parent = [
            {
                "installation_id": "unit-installation",
                "job_id": "custody-original",
                "lease_generation": 4,
                "nonce": "c" * 64,
            }
        ]
        return root, payload, tools, manifest, parent

    def test_six_whole_archives_create_custody_without_installing_baseline(self):
        root, payload, tools, manifest, parent = self.custody_fixture()
        extract = self.module.extract_executable

        def owned_extract(archive, target, row, *, whole):
            marker = root.with_name(root.name + ".owner.json")
            self.assertTrue(marker.is_file())
            owner = json.loads(marker.read_text())
            self.assertEqual("custody-original", owner["native_job"]["job_id"])
            self.assertEqual(
                self.module.lib.sha256_file(manifest), owner["input_manifest_sha256"]
            )
            self.assertNotIn("nonce", owner["native_job"])
            self.assertEqual("d" * 64, owner["declared_selected_input_digest"])
            self.assertNotIn("native_selected_input_digest", owner)
            return extract(archive, target, row, whole=whole)

        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.dict(
                os.environ,
                {
                    "HAEPARI_PARENT_CONTEXT": json.dumps(parent),
                    "AQUARIUM_CUSTODY_INPUT_DIGEST": "d" * 64,
                },
            ),
            mock.patch.object(
                self.module, "extract_executable", side_effect=owned_extract
            ),
        ):
            receipt = self.module.prepare_artifact_custody(
                manifest, payload, self.context.home
            )
        self.assertTrue(receipt["complete"])
        self.assertFalse(receipt["installed_tools"])
        self.assertEqual(set(tools), set(receipt["tools"]))
        self.assertFalse((self.context.home / ".local").exists())
        for name, row in tools.items():
            self.assertEqual(
                row["binary_sha256"], self.module.lib.sha256_file(root / "bin" / name)
            )

    def test_malformed_custody_inputs_refuse_before_persistent_root(self):
        for fault in ("json", "object", "tools", "row", "size", "hash", "parent"):
            with self.subTest(fault=fault):
                root, payload, _tools, manifest, parent = self.custody_fixture(fault)
                document = json.loads(manifest.read_text())
                if fault == "json":
                    manifest.write_text("{")
                elif fault == "object":
                    manifest.write_text("[]")
                else:
                    if fault == "tools":
                        document["tools"] = []
                    elif fault == "row":
                        document["tools"]["mulgae"] = []
                    elif fault == "size":
                        document["tools"]["mulgae"]["binary_bytes"] = None
                    elif fault == "hash":
                        document["tools"]["mulgae"]["archive_sha256"] = "not-a-digest"
                    manifest.write_text(json.dumps(document))
                with (
                    mock.patch.object(
                        self.module.lib, "verify_guest_identity"
                    ) as guard,
                    mock.patch.dict(
                        os.environ,
                        {
                            "HAEPARI_PARENT_CONTEXT": "{"
                            if fault == "parent"
                            else json.dumps(parent)
                        },
                    ),
                    self.assertRaises(self.module.lib.RecipeError),
                ):
                    self.module.prepare_artifact_custody(
                        manifest, payload, self.context.home
                    )
                guard.assert_not_called()
                self.assertFalse(root.exists())
                self.assertFalse(root.with_name(root.name + ".owner.json").exists())

    def test_extraction_failure_retains_owned_partial_root_and_original_facts(self):
        root, payload, _tools, manifest, parent = self.custody_fixture("partial")
        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.dict(os.environ, {"HAEPARI_PARENT_CONTEXT": json.dumps(parent)}),
            mock.patch.object(
                self.module,
                "extract_executable",
                side_effect=self.module.lib.RecipeError("original fixture fault"),
            ),
            self.assertRaisesRegex(self.module.lib.RecipeError, "tracked partial root"),
        ):
            self.module.prepare_artifact_custody(manifest, payload, self.context.home)
        self.assertTrue(root.is_dir())
        marker = root.with_name(root.name + ".owner.json")
        self.assertTrue(marker.is_file())
        failure = json.loads((root / "custody-failure.json").read_text())
        self.assertFalse(failure["complete"])
        self.assertEqual("original fixture fault", failure["error"])
        self.assertEqual(
            self.module.lib.sha256_file(marker), failure["ownership_sha256"]
        )
        self.assertEqual("TASK-102", failure["retention"]["current_last_consumer"])
        self.assertEqual(
            "CO after verified last-consumer settlement",
            failure["retention"]["cleanup_owner"],
        )

    def test_official_download_records_manifest_and_rejects_empty_checksum(self):
        import types

        for fault in ("none", "checksum", "manifest", "signature"):
            with self.subTest(fault=fault):
                folder = self.work / ("download-" + fault)
                results = folder / "results"
                results.mkdir(parents=True)
                payload = folder / "payload"
                payload.mkdir()
                data = b"official binary fixture"
                sha = hashlib.sha256(data).hexdigest()
                row = {
                    "mode": "official-download",
                    "url": "https://github.com/irootkernel/sorage/releases/download/v0.1.4/sorage-v0.1.4-darwin-arm64",
                    "checksum_url": "https://github.com/irootkernel/sorage/releases/download/v0.1.4/sorage-v0.1.4-darwin-arm64.sha256",
                    "download_sha256": sha,
                    "binary_sha256": sha,
                    "binary_bytes": len(data),
                    "source_commit": "a" * 40,
                    "member": None,
                }
                delivery = {"sorage": row}
                (payload / "delivery.json").write_text(json.dumps(delivery))
                self.context.root = folder
                self.context.inputs["combination"] = {
                    "payload_root": "payload",
                    "delivery": delivery,
                }
                self.module.lib.write_document(
                    results / "baseline.json", self.module.binding(self.context)
                )

                def native(argv, *, fault=fault, sha=sha, data=data, **_kwargs):
                    if argv[0] == "/usr/bin/codesign":
                        return types.SimpleNamespace(
                            returncode=1 if fault == "signature" else 0,
                            stdout="",
                            stderr="retained signature negative"
                            if fault == "signature"
                            else "",
                        )
                    target = Path(argv[argv.index("--output") + 1])
                    url = argv[-1]
                    if url.endswith(".sha256"):
                        target.write_text(
                            ""
                            if fault == "checksum"
                            else sha + "  sorage-v0.1.4-darwin-arm64\n"
                        )
                    elif url.endswith(".manifest.json"):
                        target.write_text(
                            json.dumps(
                                {
                                    "version": "0.1.4",
                                    "revision": ("b" if fault == "manifest" else "a")
                                    * 40,
                                    "target": "darwin-arm64",
                                    "binary": "sorage-v0.1.4-darwin-arm64",
                                    "sha256": sha,
                                    "signature": "ad-hoc",
                                }
                            )
                        )
                    else:
                        target.write_bytes(data)
                    return types.SimpleNamespace(returncode=0, stdout="", stderr="")

                with mock.patch.object(self.module.lib, "run", side_effect=native):
                    if fault != "none":
                        with self.assertRaisesRegex(
                            self.module.lib.RecipeError,
                            {
                                "checksum": "checksum differs",
                                "manifest": "manifest differs",
                                "signature": "signature verification failed",
                            }[fault],
                        ):
                            self.module.materialize(self.context, results)
                    else:
                        self.assertEqual(
                            0, self.module.materialize(self.context, results)
                        )
                        observed = json.loads(
                            (results / "materialization.json").read_text()
                        )
                        self.assertEqual(sha, observed["binaries"]["sorage"]["sha256"])
                        signature = json.loads(
                            (
                                results
                                / "originals/identity/delivery/sorage-signature.json"
                            ).read_text()
                        )
                        self.assertEqual(0, signature["exit_code"])

    def test_native_case_cannot_pass_with_stub_or_missing_original(self):
        index = self.index()
        entry = index["cases"]["clean-install"]
        self.assertTrue(self.module.case_complete(self.context, "clean-install", entry))
        entry["observations"][0]["evidence_class"] = "fixture-helper"
        self.assertFalse(
            self.module.case_complete(self.context, "clean-install", entry)
        )
        entry["observations"][0]["evidence_class"] = "native-installed"
        entry["observations"][0]["required"] = ["missing-original"]
        self.assertFalse(
            self.module.case_complete(self.context, "clean-install", entry)
        )

    def test_duplicate_coverage_and_unbound_reuse_are_incomplete(self):
        index = self.index()
        entry = index["cases"]["locks"]
        entry["observations"][0]["evidence_class"] = "reused-with-applicability"
        self.assertFalse(self.module.case_complete(self.context, "locks", entry))
        entry["observations"][0]["applicability"] = {"binary_sha256": "c" * 64}
        self.assertTrue(self.module.case_complete(self.context, "locks", entry))
        entry["observations"].append(entry["observations"][0])
        self.assertFalse(self.module.case_complete(self.context, "locks", entry))

    def test_evidence_traversal_and_symlinks_refused(self):
        target = self.work / "original"
        target.write_text("preserve")
        (self.work / "link").symlink_to(target)
        for relative in ("../outside", "/outside", "link"):
            with (
                self.subTest(relative=relative),
                self.assertRaises(self.module.lib.RecipeError),
            ):
                self.module.regular_member(self.work, relative)
        self.assertEqual("preserve", target.read_text())

    def test_fresh_home_never_reuses_login_or_foreign_home(self):
        self.context.home.mkdir()
        sentinel = self.context.home / "history"
        sentinel.write_text("preserve runtime history")
        home = self.module.fresh_home(self.context)
        self.assertNotEqual(home, self.context.home)
        self.assertEqual([], list(home.iterdir()))
        self.assertEqual(home, self.module.fresh_home(self.context))
        owner = home.parent / "haepari-combination-clean-home.owner.json"
        owner.write_text("{}")
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.fresh_home(self.context)
        self.assertEqual("preserve runtime history", sentinel.read_text())

    def test_clean_install_cannot_borrow_ambient_tool(self):
        component = {
            "name": "gaori",
            "role": "guest",
            "executable_sha256": "sha256:" + "a" * 64,
        }
        self.context.profile = lambda _name: {"components": [component]}
        home = self.module.fresh_home(self.context)
        with mock.patch.object(
            self.module.shutil, "which", return_value="/bin/sh"
        ) as lookup:
            with self.assertRaises(self.module.lib.RecipeError):
                self.module.observe_tools(self.context, home, self.module.PROFILE)
            lookup.assert_not_called()

    def test_installed_plugin_metadata_and_complete_skill_bytes_are_observed(self):
        self.context.marketplace = "unit-market"
        cache = self.context.home / ".codex/plugins/cache/unit-market/aquarium/0.1.22"
        (cache / "skills/example").mkdir(parents=True)
        (cache / "skills/example/SKILL.md").write_text("complete installed fixture")
        (cache / ".codex-plugin").mkdir()
        metadata = cache / ".codex-plugin/plugin.json"
        metadata.write_text('{"version":"0.1.22"}')
        digest = self.module.lib.skill_tree_digest(REPOSITORY, cache / "skills")
        component = {
            "name": "aquarium-plugin",
            "role": "guest",
            "version": "0.1.22",
            "skill_tree": {"sha256": digest},
        }
        self.context.profile = lambda _name: {"components": [component]}
        observed = self.module.observe_tools(self.context, self.context.home, "stable")
        self.assertEqual(digest, observed["aquarium-plugin"]["skill_tree_sha256"])
        metadata.write_text('{"version":"0.1.21"}')
        with self.assertRaisesRegex(self.module.lib.RecipeError, "metadata differs"):
            self.module.observe_tools(self.context, self.context.home, "stable")

    def test_staging_carries_failures_and_all_fixed_archive_pairs(self):
        self.index(status="fail")
        with mock.patch.object(
            self.module.lib, "results_directory", return_value=self.results
        ):
            result = self.module.stage(self.context, self.results)
        self.assertEqual(2, result)
        for name in self.module.CASES:
            archive = self.results / "evidence" / (name + ".tar")
            manifest = json.loads(archive.with_suffix(".manifest.json").read_text())
            self.assertFalse(manifest["case_complete"])
            with tarfile.open(archive) as handle:
                self.assertTrue(
                    any("/originals/" in item.name for item in handle.getmembers())
                )
        self.assertFalse(
            json.loads((self.results / "stage-evidence.json").read_text())["ok"]
        )

    def test_completion_requires_cleanup_and_current_archive_bytes(self):
        self.index()
        with mock.patch.object(
            self.module.lib, "results_directory", return_value=self.results
        ):
            self.assertEqual(0, self.module.stage(self.context, self.results))
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.complete_template(self.context, self.results)
        self.module.lib.write_document(
            self.results / "consumer-cleanup.json",
            {
                **self.module.binding(self.context),
                "consumer_cleanup": "verified",
            },
        )
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.complete_template(self.context, self.results)
        with mock.patch.object(
            self.module.lib, "results_directory", return_value=self.results
        ):
            self.assertEqual(0, self.module.stage(self.context, self.results))
        self.module.complete_template(self.context, self.results)
        template = json.loads(
            (self.results / "manual-complete-template.json").read_text()
        )
        self.assertEqual("p-original", template["job_id"])
        self.assertEqual(
            set(self.module.CASES), {row["id"] for row in template["scenarios"]}
        )
        (self.results / "evidence/locks.tar").write_text("changed after staging")
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.complete_template(self.context, self.results)

    def test_payload_verification_refuses_extra_files_or_profile_drift(self):
        payload = self.work / "dependencies/combination"
        payload.mkdir(parents=True)
        (payload / "binary").write_text("selected")
        original = self.work / "profile/combination-original.json"
        original.parent.mkdir()
        original.write_text("{}")
        self.context.inputs["combination"] = {
            "payload_root": "dependencies/combination",
            "candidate_profile_sha256": "b" * 64,
            "profile_sha256": self.module.lib.sha256_file(original),
            "files": {"binary": self.module.lib.sha256_file(payload / "binary")},
        }
        self.module.verify_payload(self.context)
        (payload / "extra").write_text("unsealed")
        with self.assertRaisesRegex(self.module.lib.RecipeError, "membership differs"):
            self.module.verify_payload(self.context)
        (payload / "extra").unlink()
        self.context.profile_digest = lambda _name: "c" * 64
        with self.assertRaisesRegex(self.module.lib.RecipeError, "profile differs"):
            self.module.verify_payload(self.context)

    def test_unsettled_cleanup_preserves_owned_home(self):
        self.index(status="unobserved")
        (self.results / "consumer-cleanup.json").unlink()
        (self.results / "inventory-post-cleanup.json").unlink()
        home = self.module.fresh_home(self.context)
        (home / "runtime-history").write_text("original")
        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.object(self.module.lib, "verify_sealed_inputs"),
            mock.patch.object(self.module.lib, "guard"),
            mock.patch.object(self.module, "verify_payload"),
            mock.patch.object(
                self.module.lib, "results_directory", return_value=self.results
            ),
            self.assertRaisesRegex(self.module.lib.RecipeError, "settlement/cleanup"),
        ):
            self.module.run(self.context, "consumer-cleanup")
        self.assertEqual("original", (home / "runtime-history").read_text())

    def test_cleanup_preserves_real_snapshot_and_keeps_custody_separate(self):
        import copy

        driver = load_module("vm_combination_snapshot_unit", MAIN_PATH)
        self.index()
        (self.results / "consumer-cleanup.json").unlink()
        (self.results / "inventory-post-cleanup.json").unlink()
        root, payload, tools, manifest, parent = self.custody_fixture("snapshot")
        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.dict(os.environ, {"HAEPARI_PARENT_CONTEXT": json.dumps(parent)}),
        ):
            self.module.prepare_artifact_custody(manifest, payload, self.context.home)
        self.context.inputs["combination"] = {
            "delivery": {
                name: {
                    **row,
                    "mode": "guest-custody",
                    "custody_root": str(root),
                    "manifest_sha256": self.module.lib.sha256_file(manifest),
                }
                for name, row in tools.items()
            }
        }
        self.context.inputs["harness_tree_sha256"] = "e" * 64
        clean_home = self.module.fresh_home(self.context)
        clean_home.rmdir()
        installed = self.context.home / ".agents/skills/example"
        installed.mkdir(parents=True)
        (installed / "SKILL.md").write_text("original installed skill fixture")
        self.context.scope_roots = lambda: [
            ("shared-agents-skills", installed, ".agents/skills/example")
        ]
        prior = {"phase": "before", "original": True}
        aggregate_path = self.results / "inventories.json"
        self.module.lib.write_document(
            aggregate_path,
            {
                "schema": "aquarium.vm-suite-inventories/v1",
                "inventories": {"before": prior},
            },
        )
        observed = {}

        def snapshot(*args, **kwargs):
            entries = driver.Context.snapshot(self.context, *args, **kwargs)
            observed["snapshot"] = (
                self.results / "inventory-post-cleanup.json"
            ).read_bytes()
            observed["aggregate"] = aggregate_path.read_bytes()
            observed["recorded"] = copy.deepcopy(self.module.lib.RECORDED_INVENTORIES)
            return entries

        self.context.snapshot = snapshot
        parent[0]["job_id"] = self.context.job["job_id"]
        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.object(self.module.lib, "verify_sealed_inputs"),
            mock.patch.object(self.module.lib, "guard"),
            mock.patch.object(self.module, "verify_payload"),
            mock.patch.object(self.module, "observe_tools", return_value={}),
            mock.patch.object(
                self.module.lib, "results_directory", return_value=self.results
            ),
            mock.patch.dict(
                self.module.lib.RECORDED_INVENTORIES,
                {self.module.SUITE: {"before": prior}},
                clear=True,
            ),
            mock.patch.dict(os.environ, {"HAEPARI_PARENT_CONTEXT": json.dumps(parent)}),
        ):
            self.assertEqual(0, self.module.run(self.context, "consumer-cleanup"))
            self.assertEqual(observed["recorded"], self.module.lib.RECORDED_INVENTORIES)
        self.assertEqual(
            observed["snapshot"],
            (self.results / "inventory-post-cleanup.json").read_bytes(),
        )
        self.assertEqual(observed["aggregate"], aggregate_path.read_bytes())
        snapshot_document = json.loads(observed["snapshot"])
        aggregate = json.loads(aggregate_path.read_text())
        self.assertEqual(snapshot_document, aggregate["inventories"]["post-cleanup"])
        self.assertEqual(
            self.module.lib.sha256_file(MAIN_PATH), snapshot_document["recipe_digest"]
        )
        self.assertNotEqual(
            self.context.inputs["harness_tree_sha256"],
            snapshot_document["recipe_digest"],
        )
        cleanup = json.loads((self.results / "consumer-cleanup.json").read_text())
        self.assertEqual(snapshot_document["entries"], cleanup["inventory"])
        retained = cleanup["intentionally_retained_custody"][0]
        self.assertEqual(str(root), retained["custody_root"])
        self.assertEqual("custody-original", retained["native_job"]["job_id"])
        self.assertEqual(
            self.module.lib.sha256_file(Path(retained["ownership_marker"])),
            retained["ownership_sha256"],
        )
        self.assertEqual(set(tools), set(retained["binaries"]))
        self.assertEqual("TASK-102", retained["current_last_consumer"])

    def test_ready_holds_manual_job_without_claiming_functional_pass(self):
        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.object(self.module.lib, "verify_sealed_inputs"),
            mock.patch.object(self.module.lib, "guard"),
            mock.patch.object(self.module, "verify_payload"),
            mock.patch.object(
                self.module.lib, "results_directory", return_value=self.results
            ),
        ):
            self.context.inputs["combination"] = {"fixture": "only"}
            self.assertEqual(0, self.module.run(self.context, "ready"))
        result = json.loads((self.results / "result.json").read_text())
        self.assertEqual("incomplete", result["outcome"])
        self.assertEqual("unverified", result["consumer_cleanup"])
        index = json.loads((self.results / "case-index.json").read_text())
        self.assertTrue(
            all(
                row["status"] == "unobserved"
                for entry in index["cases"].values()
                for row in entry["observations"]
            )
        )

    def test_repeated_phase_refuses_before_replacing_inventory(self):
        (self.results / "baseline.json").write_text('{"original":"failed"}')
        with (
            mock.patch.object(self.module.lib, "verify_guest_identity"),
            mock.patch.object(self.module.lib, "verify_sealed_inputs"),
            mock.patch.object(self.module.lib, "guard"),
            mock.patch.object(self.module, "verify_payload"),
            mock.patch.object(
                self.module.lib, "results_directory", return_value=self.results
            ),
            mock.patch.object(self.module, "observe_tools") as observe,
        ):
            with self.assertRaisesRegex(
                self.module.lib.RecipeError, "preserve original phase"
            ):
                self.module.run(self.context, "baseline")
            observe.assert_not_called()

    def test_original_phase_is_never_overwritten(self):
        path = self.results / "baseline.json"
        self.module.write_once(path, {"original": "failed"})
        with self.assertRaises(FileExistsError):
            self.module.write_once(path, {"original": "pass"})
        self.assertEqual({"original": "failed"}, json.loads(path.read_text()))


class TreeDigestVectorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-tree-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        (cls.work / "source").mkdir()
        (cls.work / "source/input.txt").write_bytes(b"t086 fixture input\n")

    def test_native_admission_vector(self):
        module = load_module("vm_tree_digest_vector", TREE_DIGEST_PATH)
        self.assertEqual(
            module.tree_sha256(self.work, ["source/input.txt"]),
            "9bd639f14f7dd2e712eba85b40dc9ccb0924b98b65d17c8a55312ee626a7ba3c",
        )

    def test_executable_bit_changes_the_digest(self):
        module = load_module("vm_tree_digest_bit", TREE_DIGEST_PATH)
        base = module.tree_sha256(self.work, ["source/input.txt"])
        target = self.work / "source/input.txt"
        target.chmod(0o755)
        try:
            self.assertNotEqual(
                module.tree_sha256(self.work, ["source/input.txt"]), base
            )
        finally:
            target.chmod(0o644)


class InventoryWalkTest(unittest.TestCase):
    """The symlink-aware walk used for guest-state inventories."""

    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-walk-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        cls.digest = load_module("vm_tree_digest_walk", TREE_DIGEST_PATH)
        cls.lib = load_module("vm_recipe_lib_walk", RECIPES_ROOT / "recipe_lib.py")

    def _scoped(self, tree: Path):
        return self.digest.inventory_entries(tree, "user-global", "scope")

    def test_c14_symlink_entry_encoding_and_sealed_walker_stays_strict(self):
        tree = self.work / "encoding"
        (tree / "bin").mkdir(parents=True)
        (tree / "bin/tool").write_text("#!/bin/sh\n")
        (tree / "bin/tool").chmod(0o755)
        (tree / "codex").symlink_to("bin/tool")
        entries = {entry["relative_path"]: entry for entry in self._scoped(tree)}
        self.assertEqual(set(entries), {"scope/bin/tool", "scope/codex"})
        self.assertTrue(entries["scope/bin/tool"]["executable"])
        self.assertEqual(
            entries["scope/codex"],
            {
                "installation_scope": "user-global",
                "relative_path": "scope/codex",
                "executable": False,
                "sha256": hashlib.sha256(
                    b"aquarium-symlink/v1\x00" + b"bin/tool"
                ).hexdigest(),
            },
        )
        with self.assertRaises(self.digest.TreeDigestError):
            self.digest.directory_files(tree)
        with self.assertRaises(self.digest.TreeDigestError):
            self.digest.tree_sha256_from_directory(tree)

    def test_c14_walk_never_descends_into_symlinked_directory(self):
        tree = self.work / "nodescend"
        (tree / "real").mkdir(parents=True)
        (tree / "real/inner.txt").write_text("inner\n")
        (tree / "alias").symlink_to("real")
        paths = {entry["relative_path"] for entry in self._scoped(tree)}
        self.assertEqual(paths, {"scope/real/inner.txt", "scope/alias"})

    def test_c14_symlink_retarget_detected_as_change(self):
        tree = self.work / "retarget"
        tree.mkdir()
        (tree / "one.txt").write_text("one\n")
        (tree / "two.txt").write_text("two\n")
        (tree / "link").symlink_to("one.txt")
        before = self._scoped(tree)
        (tree / "link").unlink()
        (tree / "link").symlink_to("two.txt")
        after = self._scoped(tree)
        violations = self.lib.postcondition_violations(
            before, after, lambda _scope, _path: False
        )
        self.assertEqual(
            violations,
            ["changed outside declared end state: user-global:scope/link"],
        )

    def test_c14_file_replaced_by_symlink_detected(self):
        tree = self.work / "swap"
        tree.mkdir()
        (tree / "target.txt").write_text("target\n")
        (tree / "entry").write_text("was a file\n")
        before = self._scoped(tree)
        (tree / "entry").unlink()
        (tree / "entry").symlink_to("target.txt")
        after = self._scoped(tree)
        violations = self.lib.postcondition_violations(
            before, after, lambda _scope, _path: False
        )
        self.assertTrue(
            any("changed outside declared end state" in item for item in violations),
            violations,
        )

    def test_c14_special_file_in_scope_raises(self):
        tree = self.work / "special"
        tree.mkdir()
        fifo = tree / "pipe"
        os.mkfifo(fifo)
        try:
            with self.assertRaises(self.digest.TreeDigestError) as raised:
                self._scoped(tree)
            self.assertIn("special file inside inventory scope", str(raised.exception))
        finally:
            fifo.unlink()

    def test_c14_component_digest_uses_the_walk(self):
        tree = self.work / "component"
        (tree / "bin").mkdir(parents=True)
        (tree / "bin/codex").write_text("#!/bin/sh\n")
        (tree / "codex").symlink_to("bin/codex")
        base = self.digest.inventory_tree_sha256_from_directory(tree)
        self.assertEqual(len(base), 64)
        (tree / "codex").unlink()
        (tree / "codex").symlink_to("bin/other")
        self.assertNotEqual(
            self.digest.inventory_tree_sha256_from_directory(tree), base
        )

    def test_c15_walk_digest_order_matches_the_strict_digest(self):
        # `a-c` sorts before `a/b` by UTF-8 bytes but after it in a plain
        # depth-first walk, so a symlink-free tree with such a name pair
        # proves the walk's entry order matches the strict digest's order.
        tree = self.work / "order"
        (tree / "a").mkdir(parents=True)
        (tree / "a/b").write_text("nested\n")
        (tree / "a-c").write_text("flat\n")
        self.assertEqual(
            self.digest.inventory_tree_sha256_from_directory(tree),
            self.digest.tree_sha256_from_directory(tree),
        )

    def test_c16_streamed_walk_matches_whole_content_hashing(self):
        # Independent in-test framing: the streamed, bounded-chunk walk must
        # produce exactly the digest and entry values that hashing whole
        # contents here produces, including a file larger than one chunk.
        tree = self.work / "streaming"
        (tree / "bin").mkdir(parents=True)
        (tree / "bin/tool").write_text("#!/bin/sh\n")
        (tree / "bin/tool").chmod(0o755)
        (tree / "nested").mkdir()
        big = bytes(range(256)) * 6144  # 1.5 MiB, spans two 1 MiB chunks
        (tree / "nested/big.bin").write_bytes(big)
        (tree / "codex").symlink_to("bin/tool")
        expected = hashlib.sha256(b"haepari-tree-sha256/v1\x00")
        for relative, executable, content in (
            ("bin/tool", True, b"#!/bin/sh\n"),
            ("codex", False, b"aquarium-symlink/v1\x00bin/tool"),
            ("nested/big.bin", False, big),
        ):
            name = relative.encode("utf-8")
            expected.update(
                len(name).to_bytes(8, "big")
                + name
                + (b"\x01" if executable else b"\x00")
                + len(content).to_bytes(8, "big")
            )
            expected.update(hashlib.sha256(content).digest())
        self.assertEqual(
            self.digest.inventory_tree_sha256_from_directory(tree),
            expected.hexdigest(),
        )
        entries = {entry["relative_path"]: entry for entry in self._scoped(tree)}
        self.assertEqual(
            entries["scope/codex"]["sha256"],
            hashlib.sha256(b"aquarium-symlink/v1\x00bin/tool").hexdigest(),
        )
        self.assertEqual(
            entries["scope/nested/big.bin"]["sha256"],
            hashlib.sha256(big).hexdigest(),
        )
        self.assertTrue(entries["scope/bin/tool"]["executable"])


class RecipeLibTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-recipes-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        cls.lib = load_module("vm_recipe_lib_unit", RECIPES_ROOT / "recipe_lib.py")
        cls.home = cls.work / "home"
        (cls.home / ".aquarium/status-runtime/versions").mkdir(parents=True)
        harness = cls.work / "harness"
        harness.mkdir(exist_ok=True)

    def setUp(self):
        harness = self.work / "harness"
        self._previous_cwd = os.getcwd()
        os.chdir(harness)

    def tearDown(self):
        os.chdir(self._previous_cwd)

    def fake_installer(self, body: str) -> Path:
        source = Path(tempfile.mkdtemp(prefix="source-", dir=str(self.work)))
        source.joinpath("install.py").write_text(body)
        return source

    def ledger(self, name: str = "suite"):
        ledger = self.lib.run_ledger(name)
        return ledger

    def test_identity_check_rejects_wrong_uuid_before_writes(self):
        identity = {
            "platform": "Darwin",
            "hypervisor_present": "1",
            "hardware_uuid": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee",
        }
        with self.assertRaises(self.lib.RecipeError):
            self.lib.verify_guest_identity(
                "11111111-2222-3333-4444-555555555555", identity
            )
        marker = self.work / "identity-probe-marker"
        try:
            self.lib.verify_guest_identity(
                "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", identity
            )
        finally:
            self.assertFalse(marker.exists())

    def test_identity_check_rejects_physical_host(self):
        with self.assertRaises(self.lib.RecipeError):
            self.lib.verify_guest_identity(
                "11111111-2222-3333-4444-555555555555",
                {"platform": "Darwin", "hypervisor_present": "0", "hardware_uuid": "x"},
            )

    def test_postcondition_compares_bits_and_rejects_duplicates(self):
        target = [
            {
                "installation_scope": "user-global",
                "relative_path": "a",
                "executable": False,
                "sha256": "0" * 64,
            }
        ]
        actual = json.loads(json.dumps(target))
        actual[0]["executable"] = True
        violations = self.lib.postcondition_violations(
            target, actual, lambda scope, path: False
        )
        self.assertTrue(
            any("executable bit changed" in v for v in violations), violations
        )
        duplicate = target + json.loads(json.dumps(target))
        with self.assertRaises(self.lib.RecipeError):
            self.lib.postcondition_violations(
                duplicate, actual, lambda scope, path: False
            )

    def test_interrupted_update_records_owned_staging_and_preserves_foreign(self):
        source = self.fake_installer(FAKE_INSTALLER_STAGE)
        versions = self.home / ".aquarium/status-runtime/versions"
        (versions / ".generation.foreign").mkdir(exist_ok=True)
        ledger = self.lib.run_ledger("interrupt-suite")
        os.environ["FAKE_HOME"] = str(self.home)
        os.environ.pop("FAKE_INSTALLER_MODE", None)
        try:
            observation = self.lib.interrupted_update(
                sys.executable, source, self.home, ledger, deadline_seconds=30
            )
        finally:
            os.environ.pop("FAKE_HOME", None)
        self.assertTrue(observation["interrupted"])
        self.assertNotEqual(observation["staging_directory"], ".generation.foreign")
        self.assertIn(".generation.foreign", observation["foreign_staging_preserved"])
        self.assertTrue((versions / ".generation.foreign").is_dir())
        self.assertTrue(ledger.owns("staging", observation["staging_directory"]))

    def test_interrupted_update_reports_missed_checkpoint(self):
        source = self.fake_installer(FAKE_INSTALLER_STAGE)
        ledger = self.lib.run_ledger("miss-suite")
        os.environ["FAKE_HOME"] = str(self.home)
        os.environ["FAKE_INSTALLER_MODE"] = "miss"
        try:
            observation = self.lib.interrupted_update(
                sys.executable, source, self.home, ledger, deadline_seconds=30
            )
        finally:
            os.environ.pop("FAKE_HOME", None)
            os.environ.pop("FAKE_INSTALLER_MODE", None)
        self.assertFalse(observation["interrupted"])
        self.assertIn("interruption checkpoint missed", observation["reason"])

    def test_owned_generation_removal_preserves_foreign_state(self):
        ledger = self.lib.run_ledger("generation-suite")
        versions = self.home / ".aquarium/status-runtime/versions"
        foreign = versions / "aaa-py3.14"
        foreign.mkdir(parents=True, exist_ok=True)
        (foreign / "runtime.json").write_text("{}")
        self.assertFalse(
            self.lib.remove_owned_generation(self.home, "aaa-py3.14", ledger)
        )
        self.assertTrue(foreign.is_dir())
        ledger.record_generation("bbb-py3.14")
        owned = versions / "bbb-py3.14"
        owned.mkdir(parents=True, exist_ok=True)
        (owned / "runtime.json").write_text("{}")
        self.assertTrue(
            self.lib.remove_owned_generation(self.home, "bbb-py3.14", ledger)
        )
        self.assertFalse(owned.exists())

    def test_marketplace_registrations_accepts_curated_root(self):
        curated_root = "/fixture/plugin-marketplaces/openai-curated"
        local_source = "/fixture/released-aquarium"
        rows = [
            {"name": "openai-curated", "root": curated_root},
            {
                "name": "root-kernel",
                "root": local_source,
                "marketplaceSource": {"sourceType": "local", "source": local_source},
            },
        ]
        output = subprocess.CompletedProcess(
            [], 0, json.dumps({"marketplaces": rows}), ""
        )
        with mock.patch.object(self.lib, "run", return_value=output):
            for strict in (False, True):
                with self.subTest(strict=strict):
                    self.assertEqual(
                        self.lib.marketplace_registrations("codex", strict=strict),
                        {
                            "openai-curated": {"root": curated_root},
                            "root-kernel": local_source,
                        },
                    )
            self.lib.assert_registration("codex", "root-kernel", local_source)
            for expected in (curated_root, None):
                with self.assertRaises(self.lib.RecipeError):
                    self.lib.assert_registration("codex", "openai-curated", expected)

    def test_marketplace_registrations_refuses_invalid_rows(self):
        root = "/fixture/plugin-marketplaces/openai-curated"
        curated = {"name": "openai-curated", "root": root}
        invalid = (
            [None],
            [{"root": root}],
            [{**curated, "name": ""}],
            [{"name": "openai-curated"}],
            [{**curated, "root": ""}],
            [{**curated, "root": "  "}],
            [{**curated, "root": 42}],
            [{**curated, "marketplaceSource": None}],
            [{**curated, "marketplaceSource": root}],
            [{**curated, "marketplaceSource": {}}],
            [{**curated, "marketplaceSource": {"source": ""}}],
            [{**curated, "marketplaceSource": {"source": 42}}],
            [curated, {**curated, "marketplaceSource": {"source": root}}],
        )
        for rows in invalid:
            output = subprocess.CompletedProcess(
                [], 0, json.dumps({"marketplaces": rows}), ""
            )
            with mock.patch.object(self.lib, "run", return_value=output):
                for strict in (False, True):
                    with (
                        self.subTest(rows=rows, strict=strict),
                        self.assertRaisesRegex(
                            self.lib.RecipeError, "registration identity is unverified"
                        ),
                    ):
                        self.lib.marketplace_registrations("codex", strict=strict)

    def test_marketplace_absence_and_removal_require_verified_inventory(self):
        error = "native marketplace registration list is unverified"
        for case, returncode, payload in (
            ("missing", 0, {}),
            ("null", 0, {"marketplaces": None}),
            ("failed", 1, {"marketplaces": []}),
        ):
            output = subprocess.CompletedProcess(
                [], returncode, json.dumps(payload), ""
            )
            with mock.patch.object(self.lib, "run", return_value=output):
                with (
                    self.subTest(case=case, check="absence"),
                    self.assertRaisesRegex(self.lib.RecipeError, error),
                ):
                    self.lib.assert_registration("codex", "root-kernel", None)

                with (
                    self.subTest(case=case, check="removal"),
                    tempfile.TemporaryDirectory(dir=self.work) as directory,
                ):
                    home = Path(directory)
                    target = self.lib.marketplace_dir(home, "artifact")
                    target.mkdir(parents=True)
                    marker = target / "original.txt"
                    marker.write_bytes(b"owned marketplace\n")
                    sidecar = self.lib.owner_sidecar_path(home, "artifact")
                    artifact_digest = self.lib.tree_sha256_from_directory(target)
                    owner = {
                        "schema": self.lib.OWNERSHIP_SCHEMA,
                        "kind": "artifact",
                        "job_id": "fixture-job",
                        "artifact_tree_sha256": artifact_digest,
                    }
                    sidecar.write_text(json.dumps(owner))
                    ledger = self.lib.RunLedger(home / "ledger.json")
                    ledger.record_marketplace("artifact")
                    self.assertTrue(self.lib._harness_directory_owned(home, "artifact"))
                    with self.assertRaisesRegex(self.lib.RecipeError, error):
                        self.lib.remove_owned_marketplace(
                            "codex", home, "artifact", ledger, "root-kernel"
                        )
                    self.assertEqual(marker.read_bytes(), b"owned marketplace\n")
                    self.assertEqual(json.loads(sidecar.read_text()), owner)

    def test_mulgae_registration_snapshot_protects_curated_root(self):
        recipe = load_module(
            "vm_mulgae_snapshot_unit", RECIPES_ROOT / "mulgae_adoption.py"
        )
        curated = {"name": "openai-curated", "root": "/fixture/curated"}
        selected = {
            "name": "root-kernel",
            "root": "/fixture/aquarium",
            "marketplaceSource": {"sourceType": "local", "source": "/fixture/aquarium"},
        }
        context = mock.Mock(codex="codex", home=self.home, marketplace="root-kernel")

        def list_registrations(*args, **kwargs):
            return subprocess.CompletedProcess(
                [], 0, json.dumps({"marketplaces": [selected, curated]}), ""
            )

        with mock.patch.object(recipe.lib, "run", side_effect=list_registrations):
            original = recipe.registration_snapshot(context)
            self.assertEqual(original["source"], "/fixture/aquarium")
            curated["marketplaceSource"] = {"source": curated["root"]}
            self.assertNotEqual(
                recipe.registration_snapshot(context)["protected_sha256"],
                original["protected_sha256"],
            )
            del curated["marketplaceSource"]
            curated["root"] = "/fixture/curated-new"
            self.assertNotEqual(
                recipe.registration_snapshot(context)["protected_sha256"],
                original["protected_sha256"],
            )
            del selected["marketplaceSource"]
            with self.assertRaises(recipe.lib.RecipeError):
                recipe.registration_snapshot(context)

    def write_fake_codex(self) -> Path:
        fake_codex = self.work / "fake-codex"
        fake_codex.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "state = json.load(open(os.environ['FAKE_CODEX_STATE']))\n"
            "arguments = sys.argv[1:]\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'list']:\n"
            "    print(json.dumps({'marketplaces': state['marketplaces']}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'add']:\n"
            "    directory = arguments[3]\n"
            "    name = json.load(open(os.path.join(directory,\n"
            "        '.agents/plugins/marketplace.json')))['name']\n"
            "    for row in state['marketplaces']:\n"
            "        if row['name'] == name and row['root'] != directory:\n"
            "            print('already added from a different source',\n"
            "                  file=sys.stderr)\n"
            "            raise SystemExit(1)\n"
            "    if not any(row['name'] == name for row in state['marketplaces']):\n"
            "        state['marketplaces'].append({'name': name, 'root': directory,\n"
            "            'marketplaceSource': {'sourceType': 'local',\n"
            "                                  'source': directory}})\n"
            "    json.dump(state, open(os.environ['FAKE_CODEX_STATE'], 'w'))\n"
            "    print(json.dumps({'marketplaceName': name,\n"
            "                      'alreadyAdded': True}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'remove']:\n"
            "    state['marketplaces'] = [row for row in state['marketplaces']\n"
            "                             if row['name'] != arguments[3]]\n"
            "    json.dump(state, open(os.environ['FAKE_CODEX_STATE'], 'w'))\n"
            "    raise SystemExit(0)\n"
            "print('unsupported', file=sys.stderr)\n"
            "raise SystemExit(2)\n"
        )
        fake_codex.chmod(0o755)
        return fake_codex

    def test_marketplace_ownership_boundary(self):
        fake_codex = self.write_fake_codex()
        codex_state = self.work / "codex-state.json"
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        sealed = self.work / "sealed-artifact"
        marketplace_json = sealed / ".agents/plugins"
        marketplace_json.mkdir(parents=True, exist_ok=True)
        (marketplace_json / "marketplace.json").write_text(
            json.dumps({"name": "synthetic-market"})
        )
        plugin = sealed / "plugins/aquarium/.codex-plugin"
        plugin.mkdir(parents=True, exist_ok=True)
        (plugin / "plugin.json").write_text(json.dumps({"version": "0.1.21"}))
        marketplace = self.work / "harness" / ".agents" / "plugins"
        marketplace.mkdir(parents=True, exist_ok=True)
        (marketplace / "marketplace.json").write_text(
            json.dumps({"name": "synthetic-market"})
        )
        ledger = self.lib.run_ledger("marketplace-suite")
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-marketplace"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        target = self.lib.marketplace_dir(self.home, "artifact")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.mkdir()
        (target / "FOREIGN.txt").write_text("foreign\n")
        with self.assertRaises(self.lib.RecipeError):
            self.lib.establish_marketplace(
                str(fake_codex),
                self.home,
                sealed,
                "artifact",
                ledger,
                "synthetic-market",
            )
        self.assertTrue((target / "FOREIGN.txt").is_file())
        shutil.rmtree(target)
        established = self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            sealed,
            "artifact",
            ledger,
            "synthetic-market",
        )
        self.assertEqual(established, target)
        sidecar = self.lib.read_owner_sidecar(self.home, "artifact")
        self.assertIsNotNone(sidecar)
        self.assertIn("job_id", sidecar)
        with self.assertRaises(self.lib.RecipeError):
            self.lib.marketplace_dir(self.home, "unknown-kind")
        # Removal unregisters only while the registration points at the kind.
        removal = self.lib.remove_owned_marketplace(
            str(fake_codex), self.home, "artifact", ledger, "synthetic-market"
        )
        self.assertTrue(removal["removed"])
        self.assertTrue(removal.get("unregistered"))
        self.assertFalse(target.exists())

    def test_c5_f1_target_replacement_frees_predecessor_first(self):
        """Reproduce the real swap: candidate predecessor registered first,
        then the prior target must free the name through the fully-owned
        predecessor before the target directory is replaced."""
        fake_codex = self.write_fake_codex()
        codex_state = self.work / "codex-state-f1.json"
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-f1"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)

        def sealed(name: str, version: str) -> Path:
            tree = self.work / f"sealed-f1-{name}"
            if tree.exists():
                shutil.rmtree(tree)
            market = tree / ".agents/plugins"
            market.mkdir(parents=True)
            (market / "marketplace.json").write_text(
                json.dumps({"name": "synthetic-market"})
            )
            plugin = tree / "plugins/aquarium/.codex-plugin"
            plugin.mkdir(parents=True)
            (plugin / "plugin.json").write_text(json.dumps({"version": version}))
            return tree

        marketplaces = self.home / ".aquarium-vm-marketplaces"
        self.addCleanup(shutil.rmtree, marketplaces, True)
        candidate_sealed = sealed("candidate", "0.1.22")
        prior_sealed = sealed("prior", "0.1.21")
        # 1. Establish and register the candidate predecessor.
        self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            candidate_sealed,
            "artifact",
            self.lib.run_ledger("f1-candidate"),
            "synthetic-market",
        )
        registrations = self.lib.marketplace_registrations(str(fake_codex))
        self.assertTrue(registrations["synthetic-market"].endswith("/artifact"))
        # 2. Establish the prior target: the name must be freed through the
        # fully-owned candidate predecessor before prior replaces it.
        restored = self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            prior_sealed,
            "prior-artifact",
            self.lib.run_ledger("f1-restore"),
            "synthetic-market",
            declared_predecessors=("artifact",),
        )
        self.assertTrue(restored.is_dir())
        self.assertEqual(
            self.lib.marketplace_registrations(str(fake_codex)).get("synthetic-market"),
            str(restored),
        )

    def test_c8_f4_ineffective_unregister_preserves_target(self):
        """Failure path: `marketplace remove` reports success but the
        registration persists. The real preservation behavior is asserted:
        the prior-artifact target directory and its sidecar stay absent,
        the candidate predecessor directory and its sidecar are unchanged,
        and the final registration still points at the predecessor."""
        fake_codex = self.write_fake_codex()
        sticky = self.work / "fake-codex-sticky"
        sticky.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "state = json.load(open(os.environ['FAKE_CODEX_STATE']))\n"
            "arguments = sys.argv[1:]\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'list']:\n"
            "    print(json.dumps({'marketplaces': state['marketplaces']}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'add']:\n"
            "    directory = arguments[3]\n"
            "    name = json.load(open(os.path.join(directory,\n"
            "        '.agents/plugins/marketplace.json')))['name']\n"
            "    existing = next((row for row in state['marketplaces']\n"
            "                     if row['name'] == name), None)\n"
            "    if existing is not None and existing['root'] != directory:\n"
            "        # Native duplicate-name rejection (facts §B).\n"
            "        message = ('Error: marketplace ' + name +\n"
            "                   ' is already added from a different source')\n"
            "        print(message, file=sys.stderr)\n"
            "        raise SystemExit(1)\n"
            "    if existing is None:\n"
            "        state['marketplaces'].append({\n"
            "            'name': name, 'root': directory,\n"
            "            'marketplaceSource': {'sourceType': 'local',\n"
            "                                  'source': directory}})\n"
            "    json.dump(state, open(os.environ['FAKE_CODEX_STATE'], 'w'))\n"
            "    print(json.dumps({'marketplaceName': name,\n"
            "                      'alreadyAdded': existing is not None}))\n"
            "    raise SystemExit(0)\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'remove']:\n"
            "    # Reports success but silently keeps the registration.\n"
            "    print(json.dumps({'removed': arguments[3]}))\n"
            "    raise SystemExit(0)\n"
            "print('unsupported', file=sys.stderr)\n"
            "raise SystemExit(2)\n"
        )
        sticky.chmod(0o755)
        codex_state = self.work / "codex-state-f4.json"
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-f4"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)

        def sealed(name: str, version: str) -> Path:
            tree = self.work / f"sealed-f4-{name}"
            if tree.exists():
                shutil.rmtree(tree)
            market = tree / ".agents/plugins"
            market.mkdir(parents=True)
            (market / "marketplace.json").write_text(
                json.dumps({"name": "synthetic-market"})
            )
            plugin = tree / "plugins/aquarium/.codex-plugin"
            plugin.mkdir(parents=True)
            (plugin / "plugin.json").write_text(json.dumps({"version": version}))
            return tree

        marketplaces = self.home / ".aquarium-vm-marketplaces"
        self.addCleanup(shutil.rmtree, marketplaces, True)
        candidate = sealed("candidate", "0.1.22")
        prior = sealed("prior", "0.1.21")
        self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            candidate,
            "artifact",
            self.lib.run_ledger("f4-candidate"),
            "synthetic-market",
        )
        predecessor_dir = self.lib.marketplace_dir(self.home, "artifact")
        predecessor_digest = self.lib.tree_sha256_from_directory(predecessor_dir)
        predecessor_sidecar = self.lib.read_owner_sidecar(self.home, "artifact")
        target = self.lib.marketplace_dir(self.home, "prior-artifact")
        with self.assertRaises(self.lib.RecipeError):
            self.lib.establish_marketplace(
                str(sticky),
                self.home,
                prior,
                "prior-artifact",
                self.lib.run_ledger("f4-restore"),
                "synthetic-market",
                declared_predecessors=("artifact",),
            )
        # The prior target directory and its sidecar stay absent.
        self.assertFalse(target.exists())
        self.assertIsNone(self.lib.read_owner_sidecar(self.home, "prior-artifact"))
        # The predecessor directory and its sidecar are unchanged.
        self.assertTrue(predecessor_dir.is_dir())
        self.assertEqual(
            self.lib.tree_sha256_from_directory(predecessor_dir),
            predecessor_digest,
        )
        self.assertEqual(
            self.lib.read_owner_sidecar(self.home, "artifact"),
            predecessor_sidecar,
        )
        # The final registration still points at the predecessor.
        self.assertEqual(
            self.lib.marketplace_registrations(str(sticky)).get("synthetic-market"),
            str(predecessor_dir),
        )

    def test_mutated_predecessor_registration_is_refused(self):
        fake_codex = self.work / "fake-codex"
        codex_state = self.work / "codex-state-mutated.json"
        # Register the prior-artifact directory as an owned predecessor.
        target = self.lib.marketplace_dir(self.home, "prior-artifact")
        if target.exists():
            shutil.rmtree(target)
        sealed_prior = self.work / "sealed-prior"
        marketplace_json = sealed_prior / ".agents/plugins"
        marketplace_json.mkdir(parents=True, exist_ok=True)
        (marketplace_json / "marketplace.json").write_text(
            json.dumps({"name": "synthetic-market"})
        )
        plugin = sealed_prior / "plugins/aquarium/.codex-plugin"
        plugin.mkdir(parents=True, exist_ok=True)
        (plugin / "plugin.json").write_text(json.dumps({"version": "0.1.21"}))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-mutated"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(codex_state)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_JOB_ID", None)
        self.addCleanup(os.environ.pop, "AQUARIUM_VM_LEASE_GENERATION", None)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)
        ledger = self.lib.run_ledger("mutated-suite")
        codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        self.lib.establish_marketplace(
            str(fake_codex),
            self.home,
            sealed_prior,
            "prior-artifact",
            ledger,
            "synthetic-market",
        )
        # Mutate the predecessor payload after the sidecar was written.
        (target / "MUTATED.txt").write_text("drift\n")
        sealed_candidate = self.work / "sealed-candidate"
        shutil.copytree(sealed_prior, sealed_candidate, dirs_exist_ok=True)
        (sealed_candidate / "plugins/aquarium/.codex-plugin/plugin.json").write_text(
            json.dumps({"version": "0.1.22"})
        )
        candidate_ledger = self.lib.run_ledger("mutated-candidate")
        with self.assertRaises(self.lib.RecipeError):
            self.lib.establish_marketplace(
                str(fake_codex),
                self.home,
                sealed_candidate,
                "artifact",
                candidate_ledger,
                "synthetic-market",
                declared_predecessors=("prior-artifact",),
            )
        self.assertTrue((target / "MUTATED.txt").is_file())

    def test_runtime_receipt_identity_uses_bare_hex(self):
        receipt = {
            "source_sha256": "a" * 64,
            "plugin_version": "0.1.21",
            "python_executable_sha256": "b" * 64,
        }
        self.assertEqual(
            self.lib.assert_runtime_identity(
                receipt,
                source_sha256="sha256:" + "a" * 64,
                plugin_version="0.1.21",
                python_sha256="sha256:" + "b" * 64,
            ),
            [],
        )
        self.assertTrue(
            self.lib.assert_runtime_identity(
                receipt, source_sha256="sha256:" + "c" * 64
            )
        )

    def test_unsafe_launcher_refusal_is_explicit_safe_failure(self):
        source = self.fake_installer(FAKE_INSTALLER_REFUSE)
        launcher = self.home / ".local/bin/aquarium-status"
        launcher.parent.mkdir(parents=True, exist_ok=True)
        launcher.write_text("#!/bin/sh\n")
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-refusal"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        observation = self.lib.unsafe_launcher_refusal(
            sys.executable, source, self.home
        )
        os.environ.pop("AQUARIUM_VM_JOB_ID", None)
        os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)
        self.assertTrue(observation["refused"])
        self.assertTrue(launcher.is_file())
        self.assertFalse(launcher.is_symlink())

    def test_pip_install_uses_require_hashes_and_no_deps(self):
        venv_python = self.work / "fake-venv-python"
        captured = self.work / "pip-argv.json"
        venv_python.write_text(
            "#!/usr/bin/env python3\n"
            "import json, sys\n"
            f"open({str(captured)!r}, 'w').write(json.dumps(sys.argv[1:]))\n"
        )
        venv_python.chmod(0o755)
        lock = self.work / "requirements.lock"
        lock.write_text("pytest==8.3.5 --hash=sha256:" + "a" * 64 + "\n")
        result = self.lib.pip_install_locked(venv_python, lock)
        self.assertEqual(result["exit"], 0)
        argv = json.loads(captured.read_text())
        self.assertIn("--require-hashes", argv)
        self.assertIn("--no-deps", argv)
        self.assertIn("-r", argv)

    def test_verify_sealed_inputs_detects_mutation(self):
        root = self.work / "sealed-root"
        recipes = root / "harness/tests/vm/recipes"
        (root / "artifact/plugins").mkdir(parents=True)
        (root / "prior-artifact/plugins").mkdir(parents=True)
        recipes.mkdir(parents=True)
        (recipes / "guest_main.py").write_text("body\n")
        (root / "artifact/plugins/plugin.json").write_text("candidate\n")
        (root / "prior-artifact/plugins/plugin.json").write_text("prior\n")
        module = load_module("vm_tree_digest_sealed", TREE_DIGEST_PATH)

        def subtree(directory: Path) -> str:
            return module.tree_sha256_from_directory(directory)

        inputs = {
            "schema": "aquarium.vm-host-inputs/v1",
            "candidate": {
                "git_sha": "0" * 40,
                "development_version": "v0.1.21-dev.000000000000",
                "artifact_tree_sha256": subtree(root / "artifact"),
            },
            "prior": {
                "version": "0.1.21",
                "tag": "v0.1.21",
                "tag_commit": "1" * 40,
                "artifact_tree_sha256": subtree(root / "prior-artifact"),
            },
            "harness_tree_sha256": subtree(recipes),
        }
        (recipes.parent / "inputs.json").write_text(json.dumps(inputs, indent=2) + "\n")
        original = self.lib.load_inputs
        self.lib.load_inputs = lambda: inputs
        try:
            verified = self.lib.verify_sealed_inputs(root)
            self.assertEqual(len(verified), 3)
            (root / "artifact/plugins/plugin.json").write_text("mutated\n")
            with self.assertRaises(self.lib.RecipeError):
                self.lib.verify_sealed_inputs(root)
        finally:
            self.lib.load_inputs = original

    def test_c19_finish_requires_consumer_cleanup_claim(self):
        # finish has no default consumer_cleanup; every suite must
        # state its claim, so a missing one fails loudly at call time.
        with self.assertRaises(TypeError):
            self.lib.finish("suite", "pass", {})

    def test_c36_read_current_generation_requires_object_receipt(self):
        # Malformed JSON and non-object receipts raise the same
        # incomplete RecipeError as the existing guards; a valid object
        # receipt still returns (name, receipt).
        home = self.work / "c36-receipt-home"
        runtime_root, _launcher = self.lib.runtime_locations(home)
        versions = runtime_root / "versions"
        generation = versions / "c36-generation"
        generation.mkdir(parents=True)
        (runtime_root / "current").write_text("versions/c36-generation\n")
        valid = {"schema": "aquarium-status-runtime/v1", "plugin_version": "v0.1.21"}
        receipt_path = generation / "runtime.json"
        for raw, needle in (
            ("null", "not a JSON object"),
            ("[1, 2]", "not a JSON object"),
            ("{not json", "malformed receipt"),
        ):
            receipt_path.write_text(raw)
            with self.assertRaises(self.lib.RecipeError) as raised:
                self.lib.read_current_generation(home)
            self.assertEqual(raised.exception.outcome, "incomplete")
            self.assertIn(needle, str(raised.exception))
        receipt_path.write_text(json.dumps(valid))
        name, receipt = self.lib.read_current_generation(home)
        self.assertEqual(name, "c36-generation")
        self.assertEqual(receipt, valid)

    def test_c38_read_current_generation_undecodable_bytes(self):
        # The current marker and the receipt are read inside the error
        # boundary, so undecodable bytes become the structured incomplete
        # RecipeError instead of a UnicodeDecodeError traceback.
        home = self.work / "c38-current-home"
        runtime_root, _launcher = self.lib.runtime_locations(home)
        versions = runtime_root / "versions"
        generation = versions / "c38-generation"
        generation.mkdir(parents=True)
        (runtime_root / "current").write_text("versions/c38-generation\n")
        receipt_path = generation / "runtime.json"
        receipt_path.write_text('{"plugin_version": "v0.1.21"}')
        current = runtime_root / "current"
        original = current.read_bytes()
        try:
            current.write_bytes(b"versions/\xffgeneration\n")
            with self.assertRaises(self.lib.RecipeError) as raised:
                self.lib.read_current_generation(home)
            self.assertEqual(raised.exception.outcome, "incomplete")
            self.assertIn("unreadable", str(raised.exception))
        finally:
            current.write_bytes(original)
        receipt_path.write_bytes(b'{"plugin_version": "\xff"}')
        with self.assertRaises(self.lib.RecipeError) as raised:
            self.lib.read_current_generation(home)
        self.assertEqual(raised.exception.outcome, "incomplete")
        self.assertIn("malformed receipt", str(raised.exception))

    def test_c38_generation_receipts_unreadable_receipts_refused(self):
        # A malformed, undecodable or non-object receipt names its
        # generation in an incomplete RecipeError; a bad receipt is never
        # skipped, and a valid set still returns every receipt.
        home = self.work / "c38-receipts-home"
        runtime_root, _launcher = self.lib.runtime_locations(home)
        versions = runtime_root / "versions"
        good = versions / "aaaa-good"
        good.mkdir(parents=True)
        (good / "runtime.json").write_text('{"plugin_version": "v0.1.20"}')
        valid = {"aaaa-good": {"plugin_version": "v0.1.20"}}
        self.assertEqual(self.lib.generation_receipts(home), valid)
        for name, raw, needle in (
            ("bbbb-malformed", "{not json", "unreadable"),
            ("cccc-nonobject", "null", "not a"),
        ):
            bad = versions / name
            bad.mkdir()
            (bad / "runtime.json").write_text(raw)
            with self.assertRaises(self.lib.RecipeError) as raised:
                self.lib.generation_receipts(home)
            self.assertEqual(raised.exception.outcome, "incomplete")
            self.assertIn(name, str(raised.exception))
            self.assertIn(needle, str(raised.exception))
            shutil.rmtree(bad)
        undecodable = versions / "dddd-raw"
        undecodable.mkdir()
        (undecodable / "runtime.json").write_bytes(b'{"x": "\xff"}')
        with self.assertRaises(self.lib.RecipeError) as raised:
            self.lib.generation_receipts(home)
        self.assertEqual(raised.exception.outcome, "incomplete")
        self.assertIn("dddd-raw", str(raised.exception))
        shutil.rmtree(undecodable)
        self.assertEqual(self.lib.generation_receipts(home), valid)

    def test_c38_read_owner_sidecar_unparsable_returns_none(self):
        # An unreadable, undecodable, malformed or non-object sidecar
        # returns None under the existing "missing or unparsable"
        # contract, so ownership fails closed as not owned.
        home = self.work / "c38-sidecar-home"
        home.mkdir()
        path = self.lib.owner_sidecar_path(home, "prior-artifact")
        path.parent.mkdir(parents=True, exist_ok=True)
        valid = {
            "schema": self.lib.OWNERSHIP_SCHEMA,
            "kind": "prior-artifact",
            "artifact_tree_sha256": "a" * 64,
            "job_id": "job-c38",
        }
        for raw in ("{not json", "[1]", "null", '"x"'):
            path.write_text(raw)
            self.assertIsNone(self.lib.read_owner_sidecar(home, "prior-artifact"))
        path.write_bytes(b'{"kind": "\xff"}')
        self.assertIsNone(self.lib.read_owner_sidecar(home, "prior-artifact"))
        path.write_text(json.dumps(valid))
        self.assertEqual(self.lib.read_owner_sidecar(home, "prior-artifact"), valid)

    def test_c17_owned_directory_with_unsafe_object_is_not_owned(self):
        # A strict-digest failure means "cannot be byte-identical to a
        # sealed artifact", so ownership fails closed as not owned instead
        # of crashing the caller.
        home = self.work / "c17-owned-home"
        marketplace = self.lib.marketplace_dir(home, "artifact")
        (marketplace / "plugins").mkdir(parents=True)
        (marketplace / "plugins/payload.txt").write_text("payload\n")
        sidecar = {
            "schema": self.lib.OWNERSHIP_SCHEMA,
            "kind": "artifact",
            "artifact_tree_sha256": self.lib.tree_sha256_from_directory(marketplace),
            "job_id": "job-c17-owned",
        }
        self.lib.owner_sidecar_path(home, "artifact").write_text(json.dumps(sidecar))
        self.assertTrue(self.lib._harness_directory_owned(home, "artifact"))
        fifo = marketplace / "stuck-pipe"
        os.mkfifo(fifo)
        try:
            self.assertFalse(self.lib._harness_directory_owned(home, "artifact"))
        finally:
            fifo.unlink()
        link = marketplace / "plugins/link"
        link.symlink_to("payload.txt")
        try:
            self.assertFalse(self.lib._harness_directory_owned(home, "artifact"))
        finally:
            link.unlink()
        self.assertTrue(self.lib._harness_directory_owned(home, "artifact"))


class GuestEntryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-entry-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)

    def invoke(self, environment: dict) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["/bin/sh", str(ENTRY_PATH), "--suite", "probe"],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin", **environment},
            timeout=60,
            check=False,
        )

    def context(self, job="job-1", lease="1", nonce=None):
        nonce = nonce or "ab" * 32
        return json.dumps([{"job_id": job, "lease_generation": lease, "nonce": nonce}])

    def test_entry_requires_managed_context(self):
        result = self.invoke({})
        self.assertEqual(result.returncode, 2)
        self.assertIn("Job/lease context", result.stderr)

    def test_entry_rejects_malformed_context(self):
        for bad in (
            {"HAEPARI_PARENT_CONTEXT": self.context(nonce="xyz")},
            {"HAEPARI_PARENT_CONTEXT": self.context(lease="0")},
            {"HAEPARI_PARENT_CONTEXT": "not-a-plist"},
        ):
            result = self.invoke(bad)
            self.assertEqual(result.returncode, 2, bad)

    def test_entry_requires_guest_interpreter_selection(self):
        result = self.invoke(
            {"HAEPARI_PARENT_CONTEXT": self.context(), "AQUARIUM_GUEST_PYTHON": ""}
        )
        self.assertEqual(result.returncode, 2)


class GuestMainTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-guest-main-"))
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        if str(RECIPES_ROOT) not in sys.path:
            sys.path.insert(0, str(RECIPES_ROOT))
        import guest_main

        cls.guest_main = guest_main

    def test_main_requires_managed_context(self):
        result = subprocess.run(
            [sys.executable, "-B", str(MAIN_PATH), "--suite", "immutability-probe"],
            capture_output=True,
            text=True,
            env={"PATH": "/usr/bin:/bin"},
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("managed runner context", result.stderr)

    def _safety_run(self, error: Exception) -> tuple[int, dict]:
        # job_root() accepts a cwd named exactly "harness".
        harness = self.work / f"case-{type(error).__name__}" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        (harness / "inputs.json").write_text(
            json.dumps(
                {
                    "schema": "aquarium.vm-host-inputs/v1",
                    "candidate": {"development_version": "v0.1.21-dev.test"},
                }
            )
        )

        class StubContext:
            def __init__(self):
                self.root = harness
                self.inputs = {}

        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            with (
                mock.patch.object(self.guest_main, "Context", StubContext),
                mock.patch.object(self.guest_main.lib, "guard", lambda _root: {}),
                mock.patch.object(self.guest_main, "run_baseline", side_effect=error),
                mock.patch.dict(os.environ, {"HAEPARI_PARENT_CONTEXT": "[{}]"}),
                mock.patch.object(
                    sys, "argv", ["guest_main.py", "--suite", "baseline"]
                ),
            ):
                exit_code = self.guest_main.main()
            # job_root() is the harness directory's parent, so results are
            # written beside the harness, not inside it.
            result = json.loads(
                (harness.parent / "results/baseline/result.json").read_text()
            )
        finally:
            os.chdir(previous_cwd)
        return exit_code, result

    def test_c17_safety_net_converts_tree_digest_error(self):
        # A strict-validation error escaping a runner still writes a
        # structured incomplete result instead of a traceback.
        exit_code, result = self._safety_run(
            self.guest_main.lib.TreeDigestError(
                "special file inside inventory scope: /synthetic/pipe"
            )
        )
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(
            result["problem"],
            "TreeDigestError: special file inside inventory scope: /synthetic/pipe",
        )
        self.assertEqual(result["consumer_cleanup"], "unverified")

    def test_c17_safety_net_converts_os_error(self):
        exit_code, result = self._safety_run(OSError("disk gone"))
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(result["problem"], "OSError: disk gone")
        self.assertEqual(result["consumer_cleanup"], "unverified")

    def test_c38_safety_net_converts_value_error(self):
        # Decoding failures outside the structured readers produce the
        # same structured incomplete result as OSError and TreeDigestError.
        exit_code, result = self._safety_run(ValueError("'utf-8' codec can't decode"))
        self.assertEqual(exit_code, 2)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(result["problem"], "ValueError: 'utf-8' codec can't decode")
        self.assertEqual(result["consumer_cleanup"], "unverified")

    def test_c20_generation_replaced_by_regular_file_is_residue(self):
        # A ledger generation replaced by a regular file is residue only a
        # type-independent absence check can see. The codex observations
        # are stubbed so the unit exercises the absence checks directly;
        # run_install turns any problem into consumer_cleanup failed, which
        # the c18 and c20 simulation tests cover end-to-end.
        module = self.guest_main
        home = self.work / "c20-file-generation-home"
        versions = home / ".aquarium/status-runtime/versions"
        versions.mkdir(parents=True)
        name = f"{'b' * 64}-py3.14"
        (versions / name).write_text("not a generation directory\n")

        class StubContext:
            def __init__(self, home):
                self.home = home
                self.codex = "/synthetic/codex"
                self.marketplace = "root-kernel"

            def marketplace_path(self, kind):
                return self.home / ".aquarium-vm-marketplaces" / kind

        ledger = module.lib.RunLedger(self.work / "c20-ledger.json")
        ledger.record_generation(name)
        with (
            mock.patch.object(
                module.lib, "installed_aquarium", lambda codex, marketplace: None
            ),
            mock.patch.object(
                module.lib, "assert_registration", lambda codex, marketplace, x: None
            ),
        ):
            problems = module.install_cleanup_problems(
                StubContext(home),
                ledger,
                {"marketplace": {"kind": "artifact", "removed": False}},
            )
        self.assertEqual(problems, [f"run-owned generation remains: {name}"])


@pytest.fixture
def role_foundations_fixture(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import guest_main

    job_root = tmp_path.resolve()
    repository = job_root / "fixtures/disposable"
    repository.mkdir(parents=True)
    (repository / "retained.yaml").write_text("retained source")
    (repository / "sentinel").write_text("unrelated")
    context = SimpleNamespace(
        root=job_root,
        home=job_root / "home",
        marketplace="root-kernel",
        python="/fixture/python3",
        inputs={
            "candidate": {"git_sha": "candidate-sha"},
            "prior": {"version": "0.1.23", "tag_commit": "release-sha"},
        },
        dev_version="v0.1.24-dev.fixture",
        established_plugin_version=mock.Mock(return_value="0.1.24-dev.fixture"),
    )
    plugin = context.home / ".codex/plugins/cache/root-kernel/aquarium"
    for artifact, version in (
        ("prior-artifact", "0.1.23"),
        ("artifact", "0.1.24-dev.fixture"),
    ):
        for relative in (
            "shared/manage_adaptive_procedure.py",
            "shared/adaptive_entrypoint.py",
            "tools/aquarium-python/runtime.py",
            "shared/adaptive_roles.py",
            "skills/document-update/SKILL.md",
        ):
            for root in (
                job_root / artifact / "plugins/aquarium",
                plugin / version,
            ):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"{version} {relative}\n")
    monkeypatch.setenv("HOME", str(context.home))
    podway = context.home / ".local/bin/podway"
    podway.parent.mkdir(parents=True)
    podway.write_bytes(b"fixture podway")
    monkeypatch.setenv("AQUARIUM_GUEST_PODWAY", str(podway))
    monkeypatch.setattr(guest_main.lib, "job_root", lambda: job_root)
    monkeypatch.setattr(guest_main.lib, "guard", mock.Mock())
    monkeypatch.setattr(guest_main.lib, "verify_sealed_inputs", mock.Mock())
    monkeypatch.setattr(
        guest_main.lib,
        "job_identity",
        lambda: {"job_id": "fixture", "lease_generation": "1"},
    )
    monkeypatch.setattr(
        guest_main.lib,
        "run",
        mock.Mock(side_effect=AssertionError("unexpected command")),
    )
    return guest_main, context, repository, plugin / "0.1.24-dev.fixture"


@pytest.mark.parametrize(
    "fault",
    [
        None,
        "non-git",
        "replacement",
        "revision",
        "baseline-scope-missing",
        "baseline-scope-invalid",
        "baseline-scope-changed",
        "baseline-home-wrong-path",
        "baseline-uid-changed",
        "installed-helper-changed",
        "managed-write",
        "native-write",
        "tool-write",
        "stderr",
        "response",
    ],
)
def test_role_foundations_legacy_preserves_released_comparison(
    role_foundations_fixture, monkeypatch, fault
):
    module, context, repository, plugin = role_foundations_fixture
    context.python = sys.executable
    podway = context.home / ".local/bin/podway"
    protected_branch = context.home / "unrelated-protected"
    protected_branch.mkdir()
    (protected_branch / "foreign.log").write_text("outside observation")
    native_listdir = os.listdir
    native_open = Path.open

    def listdir(path):
        if not isinstance(path, int) and (
            Path(path) == context.home or Path(path).is_relative_to(protected_branch)
        ):
            raise PermissionError("outside the managed observation roots")
        return native_listdir(path)

    def open_path(path, *args, **kwargs):
        if path.is_relative_to(protected_branch):
            raise PermissionError("unrelated file bytes are unreadable")
        return native_open(path, *args, **kwargs)

    monkeypatch.setattr(os, "listdir", listdir)
    monkeypatch.setattr(Path, "open", open_path)
    git_env = {
        **{
            key: value
            for key, value in os.environ.items()
            if not key.startswith("GIT_")
        },
        "HOME": str(context.home),
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CONFIG_GLOBAL": os.devnull,
    }

    def git(*argv):
        return subprocess.check_output(
            ["git", *argv], cwd=repository, env=git_env, text=True
        ).strip()

    git("init", "-q")
    git("add", "--", "retained.yaml")
    git(
        "-c",
        "user.name=Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-qm",
        "Fixture baseline",
    )
    revision = git("rev-parse", "HEAD")
    args = {"legacy_files": ("retained.yaml", "sentinel"), "legacy_revision": revision}
    for artifact, version in (("prior-artifact", "0.1.23"), ("artifact", plugin.name)):
        for name in ("adaptive_entrypoint.py", "manage_adaptive_procedure.py"):
            source = REPOSITORY / "plugins/aquarium/shared" / name
            for root in (
                context.root / artifact / "plugins/aquarium",
                plugin.parent / version,
            ):
                shutil.copyfile(source, root / "shared" / name)

    def run(argv, *, cwd, env, input_text=None, timeout):
        return subprocess.run(
            argv,
            cwd=cwd,
            env=env,
            input=input_text,
            timeout=timeout,
            text=True,
            capture_output=True,
            check=False,
        )

    module.lib.run.side_effect = run
    with pytest.raises(module.lib.RecipeError, match="legacy-baseline.json"):
        module.role_foundations_case(
            context, repository, "legacy-non-regression", **args
        )
    assert all(call.args[0][0] == "git" for call in module.lib.run.call_args_list)
    context.established_plugin_version.return_value = "0.1.23"
    baseline = module.role_foundations_case(
        context, repository, "released-legacy-baseline", **args
    )
    assert baseline["outcome"] == "pass"
    assert baseline["state_before"] == baseline["state_after"]
    assert baseline["state_before"]["fixture"]["head"] == revision
    assert baseline["state_before"]["fixture"]["git_dir"]["path"] == str(
        repository / ".git"
    )
    context.established_plugin_version.return_value = plugin.name
    if fault in ("non-git", "replacement"):
        old = repository.rename(repository.with_name("original"))
        ignore = shutil.ignore_patterns(".git") if fault == "non-git" else None
        shutil.copytree(old, repository, ignore=ignore)
        for name in args["legacy_files"]:
            assert (repository / name).read_bytes() == (old / name).read_bytes()
        if fault == "replacement":
            assert git("rev-parse", "HEAD") == revision
    elif fault == "revision":
        args["legacy_revision"] = "0" * len(revision)
    elif fault and fault.startswith("baseline-"):
        if fault == "baseline-home-wrong-path":
            baseline["command"]["home"] = str(context.root / "other-home")
        elif fault == "baseline-scope-changed":
            baseline["state_after"]["managed"][".aquarium"] = "0" * 64
        else:
            for state in ("state_before", "state_after"):
                if fault == "baseline-scope-missing":
                    del baseline[state]["managed"][".aquarium"]
                elif fault == "baseline-scope-invalid":
                    baseline[state]["managed"][".aquarium"] = "g" * 64
                else:
                    baseline[state]["account"]["uid"] = os.getuid() + 1
        baseline_path = context.root / "results/role-foundations/legacy-baseline.json"
        baseline_path.write_text(json.dumps(baseline))
    elif fault == "installed-helper-changed":
        (plugin / "shared/adaptive_entrypoint.py").write_text("unsealed")
    elif fault is None:
        (plugin / "candidate-marker").write_text("candidate installation payload")
    refusals = {
        "non-git": "physical Git fixture",
        "replacement": "baseline evidence is missing or mismatched",
        "revision": "expected revision differs",
        "installed-helper-changed": "installed content differs from sealed input",
    }
    if fault and fault.startswith("baseline-"):
        refusals[fault] = refusals["replacement"]
    if fault in refusals:
        module.lib.run.reset_mock()
        with pytest.raises(module.lib.RecipeError, match=refusals[fault]):
            module.role_foundations_case(
                context, repository, "legacy-non-regression", **args
            )
        assert all(call.args[0][0] == "git" for call in module.lib.run.call_args_list)
        return

    def observe(argv, **kwargs):
        outcome = run(argv, **kwargs)
        if argv[0] != "git":
            assert kwargs["env"]["HOME"] == str(context.home)
            if fault in ("managed-write", "native-write"):
                root = repository if fault == "managed-write" else context.home
                state = root / ".podway/session.json"
                state.parent.mkdir()
                state.write_text("{}")
            elif fault == "tool-write":
                podway.write_bytes(b"changed podway")
            elif fault == "stderr":
                outcome.stderr = "changed stderr"
            elif fault == "response":
                output = json.loads(outcome.stdout)
                output["requirements"] = []
                outcome.stdout = json.dumps(output)
        return outcome

    module.lib.run.side_effect = observe
    result = module.role_foundations_case(
        context, repository, "legacy-non-regression", **args
    )
    assert result["outcome"] == ("pass" if fault is None else "fail")
    assert result["command"]["argv"] == [
        context.python,
        "-E",
        "-s",
        "-B",
        str(plugin / "shared/manage_adaptive_procedure.py"),
        "context",
        "--repository",
        str(repository),
        "--entrypoint",
        "new-feature",
        "--podway-opt-out",
    ]
    assert result["state_before"]["fixture"] == baseline["state_after"]["fixture"]
    assert result["state_before"]["protected"] == baseline["state_after"]["protected"]
    assert result["state_after"]["protected"] == baseline["state_after"]["protected"]
    if fault is None:
        assert result["state_before"]["managed"] != baseline["state_after"]["managed"]
    assert (result["state_before"] == result["state_after"]) == (
        fault not in ("managed-write", "native-write", "tool-write")
    )
    assert (
        result["state_before"]["account"]
        == baseline["state_after"]["account"]
        == {"home": str(context.home), "uid": os.getuid()}
    )
    assert (result["command"]["output"] == baseline["command"]["output"]) == (
        fault != "response"
    )
    path = context.root / "results/role-foundations/legacy-non-regression.json"
    assert json.loads(path.read_bytes()) == result
    with pytest.raises(module.lib.RecipeError, match="already captured"):
        module.role_foundations_case(
            context, repository, "legacy-non-regression", **args
        )


@pytest.mark.parametrize(
    "observation, expected",
    [
        ("installed", "pass"),
        ("disabled", "fail"),
        ("missing-enabled", "fail"),
        ("missing", "fail"),
        ("duplicate", "fail"),
        ("checkout", "fail"),
    ],
)
def test_role_foundations_discovery_requires_unique_installed_identity(
    role_foundations_fixture, monkeypatch, observation, expected
):
    module, context, repository, plugin = role_foundations_fixture
    skill = "skills/document-update/SKILL.md"
    row = {
        "name": "aquarium:document-update",
        "path": str(plugin / skill),
        "enabled": True,
    }
    rows = {
        "installed": [row],
        "disabled": [{**row, "enabled": False}],
        "missing-enabled": [{"name": row["name"], "path": row["path"]}],
        "missing": [],
        "duplicate": [row, row],
        "checkout": [{**row, "path": str(repository / skill)}],
    }[observation]
    discovery = mock.Mock(return_value={"data": [{"skills": rows}]})
    monkeypatch.setattr(module, "discovery", discovery)
    result = module.role_foundations_case(
        context, repository, "document-update-discovery"
    )
    discovery.assert_called_once_with(context, repository)
    assert result["outcome"] == expected
    assert (
        json.loads(
            (
                context.root / "results/role-foundations/document-update-discovery.json"
            ).read_bytes()
        )
        == result
    )


@pytest.mark.parametrize("fault", [None, "conflict", "stale"])
def test_role_foundations_reserve_uses_installed_runner_and_original_request(
    role_foundations_fixture, fault
):
    from test_adaptive_roles_unit import reservation_case, reserve

    module, context, repository, plugin = role_foundations_fixture
    request = reservation_case("native")
    request["assignment"]["work"]["repository"] = str(repository)
    request["context"]["dispatches"][0]["work"]["repository"] = str(repository)
    for field in ("expected", "observation"):
        request["instance"][field]["work_scope"]["repository"] = str(repository)

    def run(argv, *, input_text, **_):
        value = reserve(**json.loads(input_text))
        reason = {
            "conflict": "conflicting-pending-operation",
            "stale": "current-worker-assignment-unverified",
        }.get(fault)
        if reason is not None and value.get("reason") == reason:
            value["status"] = "reserved"
        return subprocess.CompletedProcess(argv, 0, json.dumps(value), "")

    module.lib.run.side_effect = run
    result = module.role_foundations_case(
        context, repository, "installed-role-helper", request=request
    )
    assert result["outcome"] == ("pass" if fault is None else "fail")
    assert list(result["commands"]) == ["initial", "repeat", "conflict", "stale"]
    for call in module.lib.run.call_args_list:
        assert call.args[0] == [
            context.python,
            "-I",
            str(plugin / "tools/aquarium-python/runtime.py"),
            "run",
            "shared/adaptive_roles.py",
            "reserve",
        ]
        assert call.kwargs["cwd"] == repository
    initial, repeat, conflict, stale = [
        json.loads(call.kwargs["input_text"]) for call in module.lib.run.call_args_list
    ]
    original = result["commands"]["initial"]["output"]["reservation"]
    assert initial == request
    assert repeat["request"] == request["request"]
    assert repeat["context"]["pending_operations"] == [original]
    assert conflict["request"] == {
        **request["request"],
        "bytes": request["request"]["bytes"] + " ",
    }
    assert conflict["context"]["pending_operations"] == [original]
    assert stale == {
        **request,
        "context": {**request["context"], "observation_basis": "lookup"},
    }
    assert stale["context"]["pending_operations"] == []
    assert result["commands"]["stale"]["output"] == {
        "status": "reserved" if fault == "stale" else "held",
        "reason": "current-worker-assignment-unverified",
        "pending_operations": [],
    }


@pytest.mark.parametrize(
    "fault", ["fixture-link", "result-link", "installed-bytes", "wrong-version"]
)
def test_role_foundations_refuses_unsafe_scope_before_capture(
    role_foundations_fixture, monkeypatch, fault
):
    module, context, repository, plugin = role_foundations_fixture
    discover = mock.Mock()
    monkeypatch.setattr(module, "discovery", discover)
    expected = {
        "fixture-link": "physical Job-owned fixture",
        "result-link": "unsafe or already captured",
        "installed-bytes": "differs from sealed input",
        "wrong-version": "differs from the selected profile",
    }[fault]
    if fault == "fixture-link":
        alias = repository.with_name("alias")
        alias.symlink_to(repository)
        repository = alias
    elif fault == "result-link":
        (context.root / "results").symlink_to(repository)
    elif fault == "installed-bytes":
        (plugin / "skills/document-update/SKILL.md").write_text("different bytes")
    else:
        context.established_plugin_version.return_value = "0.0.0"
    with pytest.raises(module.lib.RecipeError, match=expected):
        module.role_foundations_case(context, repository, "document-update-discovery")
    discover.assert_not_called()
    assert not (repository / "role-foundations").exists()


@pytest.mark.parametrize("runtime_ready", [True, False])
def test_scoped_design_reservation_uses_verified_shared_python(
    role_foundations_fixture, monkeypatch, runtime_ready
):
    module, context, repository, plugin = role_foundations_fixture
    runner = plugin / "tools/aquarium-python/runtime.py"
    interpreter = str(context.home / ".aquarium/python-runtime/selected/bin/python")
    request = {"binding": {}, "observation": {}}
    inspect = {
        "exit_code": 0 if runtime_ready else 2,
        "output": {
            "status": "current" if runtime_ready else "missing-prerequisite",
            "interpreter": interpreter,
        },
    }
    reserved = {"exit_code": 0, "output": {"stale_attempt": "authority-required"}}
    run = mock.Mock(side_effect=[inspect, reserved])
    monkeypatch.setattr(module, "_role_foundations_command", run)
    args = (context, lambda path: plugin / path, repository, request)
    if runtime_ready:
        assert module._role_foundations_scoped_reserve(*args) == reserved
        assert run.call_args_list[1] == mock.call(
            [
                interpreter,
                "-B",
                "-I",
                "-c",
                module._ROLE_FOUNDATIONS_SCOPED_RESERVE,
                str(plugin / "shared"),
            ],
            repository,
            context.home,
            request,
        )
    else:
        with pytest.raises(
            module.lib.RecipeError, match="verified Aquarium Python runtime"
        ):
            module._role_foundations_scoped_reserve(*args)
        assert run.call_count == 1
    assert run.call_args_list[0] == mock.call(
        [context.python, "-I", str(runner), "inspect"],
        repository,
        context.home,
    )


def test_podway_upgrade_install_failure_leaves_no_candidate_and_retries(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import guest_main
    import podway_upgrade

    monkeypatch.syspath_prepend(str(REPOSITORY / "tests/vm"))
    import run_acceptance as driver

    root = tmp_path.resolve()
    results = root / "results"
    results.mkdir()
    (results / "capture.json").write_text('{"exit":0}')
    request = root / "request.json"
    request.write_text('{"separate_candidate_fixtures":false}')
    before = request.read_bytes()
    run_root = root / "acceptance-run"
    run_root.mkdir()
    for name in driver.FIXTURES:
        fixture = run_root / name
        (fixture / ".git").mkdir(parents=True)
        (fixture / "README.md").write_text(name)
    lock = root / "fixture-requirements.txt"
    lock.write_text("pinned\n")
    context = SimpleNamespace(
        root=root,
        python="/fixture/python",
        inputs={
            "fixture_requirements": lock.name,
            "podway_upgrade": {"version": "v0.2.19"},
        },
    )
    observed = {"identity": {"result": {"version": "v0.2.19"}}}
    monkeypatch.setattr(guest_main.lib, "guard", lambda *_: None)
    monkeypatch.setattr(guest_main.lib, "results_directory", lambda *_: results)
    monkeypatch.setattr(guest_main, "acceptance_request", lambda *_: request)
    monkeypatch.setattr(podway_upgrade, "observe_tools", lambda *_: observed)
    monkeypatch.setattr(
        driver, "git", lambda *args: "README.md\0" if "--others" not in args else ""
    )

    def create_venv(python, destination):
        assert python == context.python
        destination.mkdir()
        return destination / "bin/python"

    def install(interpreter, requirements):
        assert requirements == lock
        assert not (run_root / "candidate-fixtures").exists()
        fixture = interpreter.parents[2]
        if fixture.name == failure:
            return {"exit": 17, "tail": "simulated install failure"}
        (fixture / ".venv/installed").write_text("locked dependencies")
        return {"exit": 0, "tail": ""}

    monkeypatch.setattr(guest_main.lib, "create_venv", create_venv)
    monkeypatch.setattr(guest_main.lib, "pip_install_locked", install)
    failure = driver.FIXTURES[1]
    with pytest.raises(
        guest_main.lib.RecipeError, match=r"fixture dependencies failed.*exit 17"
    ):
        guest_main.run_release_acceptance(context, "podway-upgrade", "")
    assert request.read_bytes() == before
    assert not (results / "podway-upgrade.json").exists()
    assert {path.name for path in run_root.iterdir()} == set(driver.FIXTURES)

    failure = None
    assert guest_main.run_release_acceptance(context, "podway-upgrade", "") == 0
    assert json.loads(request.read_bytes())["separate_candidate_fixtures"] is True
    assert json.loads((results / "podway-upgrade.json").read_bytes()) == observed
    for name in driver.FIXTURES:
        assert (run_root / "candidate-fixtures" / name / ".venv/installed").is_file()
        assert not (run_root / name / ".venv").exists()
    assert not list(run_root.glob(".candidate-fixtures-*"))


def test_role_foundations_guest_dispatch_and_fixture_lifecycle(
    role_foundations_fixture, monkeypatch
):
    import podway_upgrade
    from test_adaptive_roles_unit import reserve

    module, context, _, plugin = role_foundations_fixture
    suite = "role-foundations"
    repository = context.root / "fixtures" / suite
    results = context.root / "results" / suite
    context.checkout = REPOSITORY
    context.inputs["candidate"]["dirty_harness_snapshot"] = False
    context.inputs["podway_upgrade"] = {"contract_generation": 2}
    context.established_plugin_version.return_value = "0.1.23"
    retained = (
        context.root
        / "prior-artifact/plugins/aquarium/assets/podway/procedures"
        / "aquarium-design-v2.yaml"
    )
    retained.parent.mkdir(parents=True)
    retained.write_text("retained: fixture\n")
    monkeypatch.setenv("HAEPARI_PARENT_CONTEXT", "offline-stub")
    monkeypatch.setattr(module.lib, "verify_guest_identity", mock.Mock())
    observer = mock.Mock(
        side_effect=lambda _context, stage: {
            "binary_sha256": f"{stage}-binary",
            "skill_tree_sha256": f"{stage}-skill",
        }
    )
    monkeypatch.setattr(podway_upgrade, "observe_tools", observer)
    skill_observation = {
        "comparisons": {"all_passed": True},
        "effective_configuration": {"marketplaces": {}, "installed_plugin": {}},
        "scopes": [{"scope": "codex-rules"}],
    }

    def discover(_context, _repository):
        return {
            "data": [
                {
                    "skills": [
                        {
                            "name": "aquarium:document-update",
                            "path": str(plugin / "skills/document-update/SKILL.md"),
                            "enabled": True,
                        }
                    ]
                }
            ],
        }

    expected = {
        "status": "podway-inapplicable",
        "reason": "explicit-opt-out",
        "entrypoint": "new-feature",
        "dispatch": None,
        "next_owner": "Coordinator",
        "document_write_mode": "scoped-worktree",
        "requirements": [
            "Original entrypoint artifacts and independent grouped assessment",
            "Approved upstream leaves and separate PM clipboard authority",
            "Actual document scope, current target snapshots, same-scope corrections and final applied-content acceptance",
            "Separate delivery-input commit authority; no product implementation",
        ],
    }

    def run(argv, *, cwd=None, env=None, input_text=None, timeout=1800):
        if argv[0] == "git":
            return subprocess.run(
                argv,
                cwd=cwd,
                env=env,
                timeout=timeout,
                capture_output=True,
                text=True,
                check=False,
            )
        assert argv[0] == context.python
        if input_text:
            assert argv[3:] == ["run", "shared/adaptive_roles.py", "reserve"]
            output = reserve(**json.loads(input_text))
        else:
            assert argv[-1] == "--podway-opt-out"
            output = expected
        return subprocess.CompletedProcess(argv, 0, json.dumps(output), "")

    module.lib.run.side_effect = run

    def dispatch(phase, interrupted_receipt=None):
        driver = load_module("vm_role_foundations_phase", MAIN_PATH)
        with monkeypatch.context() as patches:

            def init(phase_context):
                phase_context.__dict__.update(vars(context))
                phase_context._checkout = REPOSITORY

            patches.setattr(driver.Context, "__init__", init)
            patches.setattr(
                driver.Context, "profile_digest", lambda _self, profile: profile
            )
            patches.setattr(driver, "discovery", discover)
            patches.setattr(
                driver,
                "_role_foundations_scoped_design",
                lambda owner, _installed: {
                    "outcome": "pass",
                    "scoped_fixture": str(
                        owner.root / "fixtures/role-foundations-store16"
                    ),
                    "store_generation": 16,
                    "role_checks": {
                        "reservation": "accepted-current",
                        "role": "executor",
                        "stale_attempt": "authority-required",
                    },
                },
            )
            patches.setattr(
                driver,
                "skill_identity_document",
                lambda *_args, **_kw: skill_observation,
            )
            patches.setattr(driver.lib, "RECORDED_INVENTORIES", {})
            write = driver._write_role_evidence

            def write_with_interruption(path, document, **options):
                if path == results / interrupted_receipt:
                    assert repository.is_dir()
                    assert (results / "prepare-publication.json").is_file()
                    raise OSError(f"interrupted publication of {path.name}")
                return write(path, document, **options)

            if interrupted_receipt is not None:
                patches.setattr(driver, "_write_role_evidence", write_with_interruption)
            patches.setattr(
                sys, "argv", ["guest_main.py", "--suite", suite, "--phase", phase]
            )
            return driver.main()

    marker = context.home / ".agents/skills/installed/SKILL.md"
    marker.parent.mkdir(parents=True)
    marker.write_text("released inventory fixture")

    seed = module.lib.seed_fixture

    def interrupted_seed(checkout, pending):
        seed(checkout, pending)
        raise OSError("interrupted fixture creation")

    with monkeypatch.context() as patches:
        patches.setattr(module.lib, "seed_fixture", interrupted_seed)
        assert dispatch("prepare") == 2
    assert not repository.exists()
    assert not (results / "prepare-publication.json").exists()
    observer.assert_not_called()

    assert dispatch("prepare", "fixture.json") == 2
    aggregate_path = results / "inventories.json"
    original_aggregate = aggregate_path.read_bytes()
    original_journal = (results / "prepare-publication.json").read_bytes()
    assert not (results / "fixture.json").exists()
    assert not (results / "prepared.json").exists()
    physical = repository.stat()
    git = repository / ".git"
    git_physical = git.stat()
    observer.assert_called_once()

    with monkeypatch.context() as patches:
        patches.setattr(
            module.lib, "seed_fixture", mock.Mock(side_effect=AssertionError("reseed"))
        )
        mismatched = json.loads(original_aggregate)
        mismatched["inventories"]["before"]["phase"] = "candidate"
        aggregate_path.write_text(json.dumps(mismatched))
        mismatched_bytes = aggregate_path.read_bytes()
        assert dispatch("prepare") != 0
        assert aggregate_path.read_bytes() == mismatched_bytes
        assert not (results / "fixture.json").exists()
        aggregate_path.write_bytes(original_aggregate)

        owned = repository.with_name("saved-owned-fixture")
        repository.rename(owned)
        shutil.copytree(owned, repository)
        foreign = repository.stat()
        assert dispatch("prepare") != 0
        assert os.path.samestat(foreign, repository.stat())
        assert not (results / "fixture.json").exists()
        repository.rename(repository.with_name("saved-foreign-fixture"))
        owned.rename(repository)

        assert dispatch("prepare", "prepared.json") == 2
        original_fixture = (results / "fixture.json").read_bytes()
        assert not (results / "prepared.json").exists()
        assert dispatch("released-legacy-baseline") != 0
        assert not (results / "legacy-baseline.json").exists()
        assert dispatch("prepare") == 0
        module.lib.seed_fixture.assert_not_called()
    observer.assert_called_once()
    assert os.path.samestat(physical, repository.stat())
    assert os.path.samestat(git_physical, git.stat())
    assert aggregate_path.read_bytes() == original_aggregate
    assert (results / "fixture.json").read_bytes() == original_fixture
    assert (results / "prepare-publication.json").read_bytes() == original_journal
    assert (
        json.loads((results / "prepared.json").read_text())
        == json.loads(original_journal)["prepared"]
    )

    before = json.loads(aggregate_path.read_text())["inventories"]["before"]
    assert before["profile_digest"] == "stable"
    fixture = json.loads((results / "fixture.json").read_text())
    assert fixture["fixture"] == str(repository)
    assert (
        repository / module.ROLE_FOUNDATIONS_RETAINED
    ).read_bytes() == retained.read_bytes()
    assert dispatch("candidate") != 0
    assert not (results / "candidate.json").exists()
    assert dispatch("released-legacy-baseline") == 0
    assert dispatch("stage-evidence") == 0
    partial = json.loads((results / "stage-evidence.json").read_text())
    assert [row["status"] for row in partial["scenarios"]] == ["unobserved"] * 4
    context.established_plugin_version.return_value = context.dev_version.removeprefix(
        "v"
    )
    marker.write_text("candidate inventory fixture")
    for phase in (
        "candidate",
        "legacy-non-regression",
        "document-update-discovery",
        "installed-role-helper",
        "scoped-design",
        "stage-evidence",
    ):
        assert dispatch(phase) == 0
    stage = json.loads((results / "stage-evidence.json").read_text())
    assert [row["status"] for row in stage["scenarios"]] == ["pass"] * 4
    design = json.loads((results / "scoped-design.json").read_text())
    assert design["fixture"] == str(repository)
    assert design["scoped_fixture"] != design["fixture"]
    assert design["store_generation"] == 16
    for path, digest in stage["sha256"].items():
        assert module.lib.sha256_file(context.root / path) == digest
    assert dispatch("consumer-cleanup") == 2
    failed_bytes = aggregate_path.read_bytes()
    failed = json.loads(failed_bytes)
    assert set(failed["inventories"]) == {"before", "candidate"}
    candidate = failed["inventories"]["candidate"]
    assert candidate["profile_digest"] == "podway-candidate"
    for capture, phase, body in (
        (before, "prepared", b"released inventory fixture"),
        (candidate, "candidate", b"candidate inventory fixture"),
    ):
        assert (
            capture["entries"]
            == json.loads((results / f"{phase}.json").read_text())["inventory"]
        )
        assert (
            next(
                row["sha256"]
                for row in capture["entries"]
                if row["relative_path"] == ".agents/skills/installed/SKILL.md"
            )
            == hashlib.sha256(body).hexdigest()
        )
    history = failed["failed_cleanup_observations"]
    assert len(history) == 1
    assert history[0]["violations"]
    marker.write_text("released inventory fixture")
    replace = Path.replace

    def interrupt_pending_write(source, destination):
        if destination == aggregate_path:
            assert json.loads(source.read_text())["inventories"]["post_cleanup"]
            raise OSError("interrupted inventory publication")
        return replace(source, destination)

    with monkeypatch.context() as patches:
        patches.setattr(Path, "replace", interrupt_pending_write)
        assert dispatch("consumer-cleanup") == 2
    assert aggregate_path.read_bytes() == failed_bytes
    assert not (results / "consumer-cleanup.json").exists()
    assert (
        json.loads((results / "result.json").read_text())["consumer_cleanup"]
        == "unverified"
    )

    def interrupt_result_write(source, destination):
        if (
            destination == results / "result.json"
            and json.loads(source.read_text())["consumer_cleanup"] == "verified"
        ):
            raise OSError("interrupted cleanup result publication")
        return replace(source, destination)

    with monkeypatch.context() as patches:
        patches.setattr(Path, "replace", interrupt_result_write)
        assert dispatch("consumer-cleanup") == 2
    cleanup_path = results / "consumer-cleanup.json"
    cleanup_bytes = cleanup_path.read_bytes()
    assert (
        json.loads((results / "result.json").read_text())["consumer_cleanup"]
        == "unverified"
    )
    assert dispatch("consumer-cleanup") == 0
    assert cleanup_path.read_bytes() == cleanup_bytes
    final = json.loads(aggregate_path.read_text())
    assert final["inventories"] == {
        "before": before,
        "candidate": candidate,
        "post_cleanup": {**before, "phase": "post_cleanup"},
    }
    assert final["failed_cleanup_observations"] == history
    receipt = json.loads((results / "consumer-cleanup.json").read_text())
    assert receipt["consumer_cleanup"] == "verified"
    assert receipt["inventory"] == final["inventories"]["post_cleanup"]["entries"]
    assert (
        json.loads((results / "result.json").read_text())["consumer_cleanup"]
        == "verified"
    )
    required = json.loads((REPOSITORY / "tests/vm/host_suites.json").read_text())[
        "suites"
    ][suite]["required_outputs"]
    assert len(required) == 12
    assert f"results/{suite}/scoped-design.json" in required
    assert all((context.root / path).is_file() for path in required)


class ReleaseAcceptanceUnitTest(unittest.TestCase):
    """Offline unit coverage for the J-RA recipe helpers and phases."""

    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-jra-unit-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        if str(RECIPES_ROOT) not in sys.path:
            sys.path.insert(0, str(RECIPES_ROOT))
        import guest_main

        cls.guest_main = guest_main
        cls.home = cls.work / "home"
        (cls.home / ".codex/skills").mkdir(parents=True)
        (cls.home / ".codex/skills/system-skill").mkdir()
        (cls.home / ".codex/skills/system-skill/SKILL.md").write_text("system\n")
        cls.codex_state = cls.work / "residue-codex-state.json"
        cls.codex_state.write_text(json.dumps({"marketplaces": [], "installed": []}))
        cls._fake_codex = cls.work / "residue-fake-codex"
        cls._fake_codex.write_text(
            "#!/usr/bin/env python3\n"
            "import json, os, sys\n"
            "arguments = sys.argv[1:]\n"
            "if arguments[:3] == ['plugin', 'marketplace', 'list']:\n"
            "    print(json.dumps({'marketplaces': json.load(\n"
            "        open(os.environ['FAKE_CODEX_STATE']))['marketplaces']}))\n"
            "    raise SystemExit(0)\n"
            "print('unsupported', file=sys.stderr)\n"
            "raise SystemExit(2)\n"
        )
        cls._fake_codex.chmod(0o755)

    def context_stub(self):
        class Stub:
            root = self.work / "job"
            home = self.home

        return Stub()

    def test_retained_upgrade_cleanup_checks_unrelated_inventory(self):
        import copy

        import podway_upgrade

        module = self.guest_main
        context = mock.MagicMock()
        context.dev_version = "0.1.21-dev.fixture"
        context.inputs = {
            "candidate": {"git_sha": "a" * 40},
            "podway_upgrade": {"version": "v0.2.19"},
        }
        records = {
            "machine-prepare.json": {},
            "record-setup-task.json": {},
            "record-setup-epic.json": {},
            "record-setup-preservation.json": {},
            "capture.json": {"exit": 0},
            "podway-upgrade.json": {"identity": {"result": {"version": "v0.2.19"}}},
            "candidate-install.json": {},
            "skill-identity.json": {
                "comparisons": {"all_passed": True},
                "prior_stage": {"comparisons": {"all_passed": True}},
            },
            "runtime-update.json": {
                "approval_completed": True,
                "workflow_exit": 0,
                "receipt_plugin_version": "v0.1.21-dev.fixture",
            },
            "python-runtime-update.json": {
                "approval_completed": True,
                "workflow_exit": 0,
                "recipe_ran_installer": False,
                "selected_environment": "env-" + "e" * 32,
                "environments_before_initial": ["env-" + "d" * 32],
                "replies": [
                    {"environments_created_in_reply_window": ["env-" + "e" * 32]}
                ],
            },
            "managed-update-task.json": {"exit": 0},
            "managed-update-epic.json": {"exit": 0},
            "managed-update-preservation.json": {"exit": 0},
            "startup-smokes.json": {"outcome": "pass", "exit": 0},
            "release-startup.json": {
                "outcome": "pass",
                "exit": 0,
                "candidate_sha": "a" * 40,
            },
            "stale-skill.json": {
                "observation": {"outcome": "shadowing"},
                "restoration": {"verified": True},
            },
            "stage-evidence.json": {"ok": True},
        }
        before = [
            {
                "installation_scope": scope,
                "relative_path": path,
                "sha256": "a" * 64,
                "executable": False,
            }
            for scope, path in (
                ("user-global", ".aquarium/user-settings.json"),
                ("user-global", ".aquarium/status-runtime/current"),
                ("shared-agents-skills", ".agents/skills/use-podway/SKILL.md"),
                ("user-global", ".aquarium/status.yaml"),
                (
                    "user-global",
                    ".aquarium/python-runtime/"
                    + "f" * 64
                    + "/env-"
                    + "d" * 32
                    + "/runtime.json",
                ),
            )
        ]
        prior_python = len(before) - 1
        retained = copy.deepcopy(before)
        for entry in retained[1:prior_python]:
            entry["sha256"] = "b" * 64
        retained.append(
            {
                "installation_scope": "user-global",
                "relative_path": ".aquarium/status.lock",
                "sha256": hashlib.sha256(b"").hexdigest(),
                "executable": False,
            }
        )
        python_digest = "f" * 64
        for relative in ("env-" + "e" * 32 + "/runtime.json", "current"):
            retained.append(
                {
                    "installation_scope": "user-global",
                    "relative_path": f".aquarium/python-runtime/{python_digest}/"
                    + relative,
                    "sha256": "e" * 64,
                    "executable": False,
                }
            )
        variants = {"retained-upgrade": retained}
        for name in (
            "content",
            "missing",
            "extra",
            "executable",
            "python-family",
            "python-prior-content",
            "python-unrecorded",
        ):
            entries = copy.deepcopy(retained)
            if name == "content":
                entries[0]["sha256"] = "c" * 64
            elif name == "missing":
                entries.pop(0)
            elif name == "extra":
                entries.append(
                    {**before[0], "relative_path": ".aquarium/unowned-leftover.txt"}
                )
            elif name == "python-prior-content":
                # A pre-existing same-lock environment keeps its identity.
                entries[prior_python]["sha256"] = "c" * 64
            elif name == "python-unrecorded":
                entries.append(
                    {
                        **before[0],
                        "relative_path": f".aquarium/python-runtime/{python_digest}/"
                        + "env-"
                        + "0" * 32
                        + "/runtime.json",
                    }
                )
            elif name == "python-family":
                # Only the candidate lock's environment family may change.
                entries.append(
                    {
                        **before[0],
                        "relative_path": ".aquarium/python-runtime/"
                        + "0" * 64
                        + "/current",
                    }
                )
            else:
                entries[0]["executable"] = True
            variants[name] = entries

        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(module, "acceptance_request"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(podway_upgrade, "observe_tools", return_value={}),
            mock.patch.object(
                module,
                "skill_identity_document",
                return_value={"comparisons": {"all_passed": True}},
            ),
            mock.patch.object(
                module.lib,
                "read_current_generation",
                return_value=(
                    "candidate-generation",
                    {"plugin_version": "v0.1.21-dev.fixture"},
                ),
            ),
            mock.patch.object(module.lib, "assert_registration"),
            mock.patch.object(
                module, "python_runtime_digest", return_value=python_digest
            ),
            mock.patch.object(
                module,
                "python_environments",
                return_value=["env-" + "d" * 32, "env-" + "e" * 32],
            ) as environments,
            mock.patch.object(
                module,
                "python_runtime_inspection",
                return_value={
                    "status": "current",
                    "requirements_sha256": python_digest,
                    "selected_environment": "env-" + "e" * 32,
                },
            ) as inspection,
            mock.patch.object(
                module.lib,
                "finish",
                side_effect=lambda _suite, outcome, _detail, **_kwargs: (
                    0 if outcome == "pass" else 1
                ),
            ) as finish,
        ):
            root = Path(directory)
            for name, record in records.items():
                (root / name).write_text(json.dumps(record))
            baseline = root / "inventory-prior-baseline.json"
            baseline.write_text(
                json.dumps({"schema": module.lib.INVENTORY_SCHEMA, "entries": before})
            )
            for name, entries in variants.items():
                with self.subTest(variant=name):
                    context.snapshot.return_value = entries
                    expected = "verified" if name == "retained-upgrade" else "failed"
                    code = module.run_release_acceptance(
                        context, "consumer-cleanup", "task"
                    )
                    self.assertEqual(code, 0 if expected == "verified" else 1)
                    self.assertEqual(
                        finish.call_args.kwargs["consumer_cleanup"], expected
                    )
                    observed = json.loads((root / "consumer-cleanup.json").read_text())
                    self.assertEqual(bool(observed["violations"]), expected == "failed")
            context.snapshot.return_value = retained
            healthy = (inspection.return_value, environments.return_value)
            for name, inspected, listed in (
                (
                    "python-missing",
                    {"status": "missing-prerequisite", "selected_environment": None},
                    healthy[1],
                ),
                (
                    "python-unapproved-selection",
                    {**healthy[0], "selected_environment": "env-" + "d" * 32},
                    healthy[1],
                ),
                ("python-prior-removed", healthy[0], ["env-" + "e" * 32]),
            ):
                with self.subTest(variant=name):
                    inspection.return_value = inspected
                    environments.return_value = listed
                    try:
                        code = module.run_release_acceptance(
                            context, "consumer-cleanup", "task"
                        )
                    finally:
                        inspection.return_value, environments.return_value = healthy
                    self.assertEqual(code, 1)
                    self.assertEqual(
                        finish.call_args.kwargs["consumer_cleanup"], "failed"
                    )
            baseline.unlink()
            with self.assertRaises(module.lib.RecipeError) as error:
                module.run_release_acceptance(context, "consumer-cleanup", "task")
            self.assertEqual(error.exception.outcome, "incomplete")

    def test_python_runtime_inspection_requires_a_consistent_exit(self):
        module = self.guest_main
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            context = mock.MagicMock()
            context.root = root / "job"
            context.home = root / "home"
            context.python = "/fixture/python"
            installed = root / "home/marketplace/artifact"
            context.marketplace_path.return_value = installed
            for base in (context.root / "artifact", installed):
                tool = base / module.PYTHON_RUNTIME_TOOL
                tool.mkdir(parents=True)
                (tool / "requirements.txt").write_text("pinned==1 --hash=sha256:00\n")
            current = json.dumps(
                {
                    "status": "current",
                    "environment": "/fixture/env-" + "a" * 32,
                    "requirements_sha256": module.python_runtime_digest(context),
                }
            )
            for code, expected_problem in ((0, False), (1, True), (-15, True)):
                with (
                    self.subTest(exit=code),
                    mock.patch(
                        "subprocess.run",
                        return_value=subprocess.CompletedProcess([], code, current, ""),
                    ),
                ):
                    document = module.python_runtime_inspection(context, root)
                    self.assertEqual("problem" in document, expected_problem, document)
                    self.assertEqual(document["exit"], code)

    def test_codex_identity_records_only_login_mode_from_either_stream(self):
        context = self.context_stub()
        context.codex = "/fixture/codex"
        for stream in ("stdout", "stderr"):
            with self.subTest(stream=stream):
                output = {"stdout": "", "stderr": ""}
                output[stream] = "private account detail\nLogged in using ChatGPT\n"
                with mock.patch.object(
                    self.guest_main.lib,
                    "run",
                    side_effect=[
                        subprocess.CompletedProcess([], 0, "codex-cli 0.164.0\n", ""),
                        subprocess.CompletedProcess([], 0, **output),
                    ],
                ):
                    identity = self.guest_main.codex_identity_record(context)
                self.assertEqual(
                    identity["login_status"],
                    {"exit": 0, "mode": "chatgpt", "line": "Logged in using ChatGPT"},
                )
                self.assertNotIn("private account detail", json.dumps(identity))

    def test_codex_identity_refuses_unverified_or_failed_login(self):
        context = self.context_stub()
        context.codex = "/fixture/codex"
        for exit_code, stdout, stderr in (
            (0, "", ""),
            (0, "opaque account detail", ""),
            (0, "", "Logged in using an API key - private fixture value"),
            (1, "", "Logged in using ChatGPT"),
        ):
            with self.subTest(exit_code=exit_code, stdout=stdout, stderr=stderr):
                with (
                    mock.patch.object(
                        self.guest_main.lib,
                        "run",
                        side_effect=[
                            subprocess.CompletedProcess(
                                [], 0, "codex-cli 0.164.0\n", ""
                            ),
                            subprocess.CompletedProcess([], exit_code, stdout, stderr),
                        ],
                    ),
                    self.assertRaises(self.guest_main.lib.RecipeError) as error,
                ):
                    self.guest_main.codex_identity_record(context)
                self.assertEqual(error.exception.outcome, "incomplete")

    def test_numeric_startup_reports_are_preserved_without_becoming_windows(self):
        root = Path(tempfile.mkdtemp(prefix="startup-reports-", dir=self.work))
        self.addCleanup(shutil.rmtree, root, True)
        for case in ("task-startup", "epic-startup"):
            with self.subTest(case=case):
                directory = root / case
                directory.mkdir()
                fields = (
                    "executor_assignment",
                    "evaluator_assignment",
                    "executor_result",
                    "evaluator_assessment",
                )
                reports = {}
                for field, suffix in zip(fields, ("input", "jsonl", "stderr", "last")):
                    path = directory / f"001.{suffix}"
                    path.write_text(f"original {field}\n")
                    reports[field] = path.relative_to(root).as_posix()
                (directory / "startup-evidence.json").write_text(json.dumps(reports))
                name = case.removesuffix("-startup")
                for suffix in ("native-observation", "checks"):
                    (root / f"{name}-{suffix}.json").write_text("{}")
                operations = root / "operations" / case
                operations.mkdir(parents=True)
                for suffix in ("invocation.json", "input", "jsonl", "stderr", "last"):
                    (operations / f"000.{suffix}").write_text("original window\n")
                members, required, gaps = self.guest_main.evidence_members(root, case)
                manifest = self.guest_main.lib.stage_evidence_archive(
                    root / f"{case}.tar",
                    root,
                    members,
                    required,
                )
                self.assertEqual(gaps, [])
                self.assertEqual(manifest["missing_required"], [])
                with tarfile.open(root / f"{case}.tar") as archive:
                    for relative in reports.values():
                        self.assertEqual(
                            archive.extractfile(relative).read(),
                            (root / relative).read_bytes(),
                        )
                (operations / "001.input").write_text("interrupted invocation\n")
                members, required, _ = self.guest_main.evidence_members(root, case)
                self.assertIn(f"operations/{case}/001.invocation.json", required)
                self.assertIn(f"operations/{case}/001.input", members)

    def test_restage_bounds_every_publication_and_invalidates_interrupted_attempt(self):
        root = Path(tempfile.mkdtemp(prefix="publication-", dir=self.work)).resolve()
        self.addCleanup(shutil.rmtree, root, True)
        run_root = root / "acceptance-run"
        run_root.mkdir()
        results = root / "results/release-acceptance"
        evidence = results / "evidence"
        evidence.mkdir(parents=True)
        cases = ["baseline", "upgrade", "task-setup"]
        for case, size in zip(cases, (100, 12000, 12000), strict=True):
            (run_root / f"{case}.bin").write_bytes(b"x" * size)
        foreign = evidence / "unrelated.tar"
        foreign.write_bytes(b"preserve this unrelated output")
        context = self.context_stub()
        context.root = root

        def stage():
            with (
                mock.patch.object(self.guest_main.lib, "guard"),
                mock.patch.object(
                    self.guest_main.lib, "results_directory", return_value=results
                ),
                mock.patch.object(
                    self.guest_main,
                    "acceptance_request",
                    return_value=root / "unused.json",
                ),
                mock.patch.object(self.guest_main, "EVIDENCE_CASES", cases),
                mock.patch.object(
                    self.guest_main,
                    "evidence_members",
                    side_effect=lambda _root, case: ([f"{case}.bin"], [], []),
                ),
                mock.patch.object(self.guest_main, "ARCHIVE_BYTES_BOUND", 30720),
                mock.patch.object(self.guest_main, "ARCHIVE_TOTAL_BYTES_BOUND", 51200),
            ):
                return self.guest_main.run_release_acceptance(
                    context, "stage-evidence", ""
                )

        def exposed():
            return sum(
                (evidence / f"{case}.tar").stat().st_size
                for case in cases
                if (evidence / f"{case}.tar").is_file()
            )

        self.assertEqual(stage(), 0)
        self.assertEqual(exposed(), 51200)
        (run_root / "baseline.bin").write_bytes(b"y" * 12000)
        replace = Path.replace
        publications = []

        def observe(path, target):
            result = replace(path, target)
            if path.name.endswith(".tar.partial"):
                publications.append(exposed())
            return result

        with mock.patch.object(Path, "replace", observe):
            self.assertEqual(stage(), 2)
        self.assertTrue(publications)
        self.assertTrue(all(size <= 51200 for size in publications), publications)
        for case in cases:
            manifest = json.loads((evidence / f"{case}.manifest.json").read_text())
            self.assertEqual(
                manifest["archive_present"], (evidence / f"{case}.tar").is_file()
            )
        (run_root / "baseline.bin").write_bytes(b"x" * 100)
        self.assertEqual(stage(), 0)
        (run_root / "baseline.bin").write_bytes(b"y" * 12000)

        def interrupt(path, target):
            observe(path, target)
            if path.name.endswith(".tar.partial"):
                raise KeyboardInterrupt

        with (
            mock.patch.object(Path, "replace", interrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            stage()
        self.assertLessEqual(exposed(), 51200)
        self.assertIs(
            json.loads((results / "stage-evidence.json").read_text())["ok"], False
        )
        self.assertEqual(foreign.read_bytes(), b"preserve this unrelated output")

    def test_setup_capture_transport_binds_baseline_update_and_recovery_originals(self):
        root = Path(tempfile.mkdtemp(prefix="capture-", dir=self.work)).resolve()
        self.addCleanup(shutil.rmtree, root, True)
        driver = load_module(
            "setup_capture_producer", REPOSITORY / "tests/vm/run_acceptance.py"
        )
        baseline = {"setup": {}}
        for fixture in ("task", "epic", "preservation"):
            baseline["setup"][fixture] = driver.save_setup_observation(
                root, fixture, "baseline", {"fixture": fixture, "phase": "baseline"}
            )
            for suffix in ("last", "jsonl"):
                (root / f"released-{fixture}.{suffix}").write_text("original\n")
        (root / "baseline.json").write_text(json.dumps(baseline))
        update = driver.save_setup_observation(
            root, "task", "update", {"phase": "update"}
        )
        recovery = driver.save_setup_observation(
            root, "task", "recovery", {"phase": "recovery"}
        )
        upgrades = {"task": {"setup": update}}
        for fixture in ("epic", "preservation"):
            upgrades[fixture] = {
                "setup": driver.save_setup_observation(
                    root, fixture, "update", {"fixture": fixture, "phase": "update"}
                )
            }
        upgrade = root / "upgrade-observation.json"
        upgrade.write_text(json.dumps({"setup": upgrades}))
        (root / "result.json").write_text("{}\n")
        self.assertEqual(self.guest_main.evidence_members(root, "upgrade")[2], [])
        upgrades["task"]["setup"] = {
            **update,
            "observation_sha256": "sha256:" + "0" * 64,
        }
        upgrade.write_text(json.dumps({"setup": upgrades}))
        self.assertTrue(self.guest_main.evidence_members(root, "upgrade")[2])
        upgrades["task"]["setup"] = update
        upgrade.write_text(json.dumps({"setup": upgrades}))
        window = root / "operations/task-setup"
        window.mkdir(parents=True)
        for suffix in ("input", "jsonl", "stderr", "last"):
            (window / f"000.{suffix}").write_text("original\n")
        (window / "000.invocation.json").write_text('{"exit": 0}')
        (window / "000.setup-before.json").write_text(
            json.dumps({"basis": baseline["setup"]["task"]})
        )
        after = window / "000.setup-after.json"
        after.write_text(json.dumps({"setup": update}))
        (window / "000.reconciled-000.json").write_text(
            json.dumps({"setup": update, "settlement": recovery})
        )
        for case in ("baseline", "task-setup"):
            members, required, gaps = self.guest_main.evidence_members(root, case)
            self.assertEqual(gaps, [])
            archive = root / f"{case}.tar"
            manifest = self.guest_main.lib.stage_evidence_archive(
                archive, root, members, required
            )
            self.assertEqual(manifest["missing_required"], [])
            expected = (
                list(baseline["setup"].values())
                if case == "baseline"
                else [update, recovery]
            )
            with tarfile.open(archive) as handle:
                for record in expected:
                    relative = (
                        Path(record["public_observation"]).relative_to(root).as_posix()
                    )
                    stream = handle.extractfile(relative)
                    self.assertIsNotNone(stream)
                    self.assertEqual(
                        "sha256:" + hashlib.sha256(stream.read()).hexdigest(),
                        record["observation_sha256"],
                    )
        capture = Path(update["public_observation"])
        original = capture.read_bytes()
        capture.unlink()
        members, required, gaps = self.guest_main.evidence_members(root, "task-setup")
        self.assertIn(capture.relative_to(root).as_posix(), required)
        self.assertTrue(gaps)
        self.assertIn("operations/task-setup/000.jsonl", members)
        capture.write_bytes(b"changed capture")
        self.assertTrue(self.guest_main.evidence_members(root, "task-setup")[2])
        capture.write_bytes(original)
        (window / "000.stderr").unlink()
        members, required, gaps = self.guest_main.evidence_members(root, "task-setup")
        self.assertNotIn("operations/task-setup/000.stderr", members)
        self.assertIn("operations/task-setup/000.stderr", required)
        outside = root.parent / "outside-observation.json"
        outside.write_text("never read this outside the run root")
        self.addCleanup(outside.unlink)
        after.write_text(
            json.dumps({"setup": {**update, "public_observation": str(outside)}})
        )
        digest = self.guest_main.lib.sha256_file

        def bounded_digest(path):
            self.assertNotEqual(Path(path), outside)
            return digest(path)

        with mock.patch.object(
            self.guest_main.lib, "sha256_file", side_effect=bounded_digest
        ):
            self.assertTrue(self.guest_main.evidence_members(root, "task-setup")[2])

    def test_scope_roots_cover_the_active_codex_home_skills(self):
        scopes = self.guest_main.Context.scope_roots(self.context_stub())
        names = [scope[0] for scope in scopes]
        self.assertIn("codex-home-skills", names)
        self.assertIn("shared-agents-skills", names)
        codex_home = next(scope for scope in scopes if scope[0] == "codex-home-skills")
        self.assertEqual(codex_home[1], self.home / ".codex/skills")

    def test_baseline_combination_uses_the_driver_reported_shapes(self):
        stable = {
            "components": [
                {"name": "aquarium-plugin", "version": "0.1.21"},
                {"name": "codex", "version": "0.164.0"},
                {"name": "podway", "version": "0.2.14"},
            ]
        }
        self.assertEqual(
            self.guest_main.baseline_combination_from_profile(stable),
            {"aquarium": "0.1.21", "codex": "0.164.0", "podway": "v0.2.14"},
        )
        broken = {"components": [{"name": "podway", "version": "0.2.14"}]}
        with self.assertRaises(self.guest_main.lib.RecipeError):
            self.guest_main.baseline_combination_from_profile(broken)

    def test_candidate_install_requires_completed_upgrade_before_touching_baseline(
        self,
    ):
        from types import SimpleNamespace

        for case, marker, version in (
            ("baseline-generation-two", False, None),
            ("marker-without-evidence", True, None),
            ("wrong-release", True, "v0.2.16"),
            ("complete-upgrade", True, "v0.2.17"),
        ):
            with self.subTest(case=case):
                root = self.work / f"install-prerequisite-{case}"
                results = root / "results/release-acceptance"
                results.mkdir(parents=True)
                request = root / "acceptance/request.json"
                request.parent.mkdir()
                request.write_text(
                    json.dumps(
                        {
                            "podway_contract_generation": 2,
                            "separate_candidate_fixtures": marker,
                        }
                    )
                )
                baseline = root / "acceptance-run/task/unrelated-work.txt"
                baseline.parent.mkdir(parents=True)
                baseline.write_bytes(b"original baseline fixture")
                if version is not None:
                    (results / "podway-upgrade.json").write_text(
                        json.dumps({"identity": {"result": {"version": version}}})
                    )
                reached_installer = RuntimeError()
                installer = mock.Mock(side_effect=reached_installer)
                context = SimpleNamespace(
                    root=root,
                    inputs={"podway_upgrade": {"version": "v0.2.17"}},
                    ensure_candidate_installed=installer,
                )
                with (
                    mock.patch.object(self.guest_main.lib, "guard"),
                    mock.patch.object(
                        self.guest_main.lib, "results_directory", return_value=results
                    ),
                    mock.patch.object(self.guest_main.lib, "run_ledger"),
                ):
                    if case == "complete-upgrade":
                        with self.assertRaises(RuntimeError) as raised:
                            self.guest_main.run_release_acceptance(
                                context, "candidate-install", ""
                            )
                        self.assertIs(raised.exception, reached_installer)
                        installer.assert_called_once()
                    else:
                        with self.assertRaises(self.guest_main.lib.RecipeError):
                            self.guest_main.run_release_acceptance(
                                context, "candidate-install", ""
                            )
                        installer.assert_not_called()
                self.assertEqual(baseline.read_bytes(), b"original baseline fixture")

    def test_acceptance_request_retains_sealed_original_generation(self):
        from types import SimpleNamespace

        driver = load_module(
            "request_generation_driver", REPOSITORY / "tests/vm/run_acceptance.py"
        )
        for name, version, digest, generation in (
            ("legacy", "v0.2.14", "b" * 64, 1),
            ("previous", "v0.2.16", "c" * 64, 2),
            ("current", "v0.2.17", "a" * 64, 2),
        ):
            stable = {
                "components": [
                    {"name": "aquarium-plugin", "version": "0.1.22"},
                    {"name": "codex", "version": "0.164.0"},
                    {
                        "name": "podway",
                        "version": version,
                        "executable_sha256": "sha256:" + digest,
                    },
                ]
            }
            context = SimpleNamespace(
                root=self.work / name,
                home=self.home,
                marketplace="fixture",
                python=sys.executable,
                codex="synthetic-codex",
                inputs={
                    "prior": {"version": "0.1.22"},
                    "podway_upgrade": {
                        "version": "v0.2.17",
                        "binary_sha256": "a" * 64,
                        "contract_generation": 2,
                        "previous_release": {
                            "version": "v0.2.16",
                            "binary_sha256": "c" * 64,
                            "contract_generation": 2,
                        },
                    },
                },
                profile=lambda _, stable=stable: stable,
                marketplace_path=lambda _: self.work / "prior-marketplace",
            )
            with (
                mock.patch.object(
                    self.guest_main.lib, "context_value", return_value="synthetic"
                ),
                mock.patch.dict(sys.modules, {"run_acceptance": driver}),
            ):
                path = self.guest_main.acceptance_request(context)
            original = path.read_bytes()
            request = json.loads(original)
            self.assertEqual(request["podway_contract_generation"], generation)
            self.assertEqual(request["baseline_combination"]["podway"], version)
            self.assertEqual(
                request["released_plugin_root"],
                str(self.home / ".codex/plugins/cache/fixture/aquarium/0.1.22"),
            )
            context.profile = lambda _: self.fail(
                "must retain existing request on reconnect"
            )
            context.inputs["podway_upgrade"]["contract_generation"] = 1
            self.assertEqual(self.guest_main.acceptance_request(context), path)
            self.assertEqual(path.read_bytes(), original)

    def test_baseline_without_matching_sealed_generation_refuses(self):
        from types import SimpleNamespace

        driver = load_module(
            "current_baseline_generation_driver",
            REPOSITORY / "tests/vm/run_acceptance.py",
        )

        for previous in (False, True):
            stable = {
                "components": [
                    {"name": "aquarium-plugin", "version": "0.1.22"},
                    {"name": "codex", "version": "0.164.0"},
                    {
                        "name": "podway",
                        "version": "v0.2.16" if previous else "v0.2.17",
                        "executable_sha256": "sha256:" + "a" * 64,
                    },
                ]
            }
            for fault in ("wrong-bytes", "invalid-generation", "missing-release"):
                release = {
                    "version": "v0.2.17",
                    "binary_sha256": "a" * 64,
                    "contract_generation": 2,
                    "previous_release": {
                        "version": "v0.2.16",
                        "binary_sha256": "a" * 64,
                        "contract_generation": 2,
                    },
                }
                selected = release["previous_release"] if previous else release
                if fault == "wrong-bytes":
                    selected["binary_sha256"] = "b" * 64
                elif fault == "invalid-generation":
                    selected["contract_generation"] = True
                else:
                    selected["version"] = "v0.2.18"
                context = SimpleNamespace(
                    root=self.work / f"generation-{previous}-{fault}",
                    profile=lambda _, stable=stable: stable,
                    inputs={"podway_upgrade": release},
                )
                with (
                    mock.patch.dict(sys.modules, {"run_acceptance": driver}),
                    self.assertRaises(
                        (self.guest_main.lib.RecipeError, driver.GateError)
                    ),
                ):
                    self.guest_main.acceptance_request(context)
                self.assertFalse(context.root.exists())

    def test_skill_tree_digest_uses_the_profile_algorithm(self):
        # The digest comes from the candidate checkout's validator, so a
        # changed file, an added file or a flipped bit changes the value —
        # aquarium-skill-tree-sha256/v1, not haepari-tree-sha256/v1.
        tree = self.work / "skills" / "task-handler"
        tree.mkdir(parents=True)
        (tree / "SKILL.md").write_text("# task-handler\n")
        base = self.guest_main.lib.skill_tree_digest(REPOSITORY, tree)
        (tree / "SKILL.md").write_text("# task-handler changed\n")
        self.assertNotEqual(
            self.guest_main.lib.skill_tree_digest(REPOSITORY, tree), base
        )
        (tree / "SKILL.md").write_text("# task-handler\n")
        self.assertEqual(self.guest_main.lib.skill_tree_digest(REPOSITORY, tree), base)
        (tree / "SKILL.md").chmod(0o755)
        try:
            self.assertNotEqual(
                self.guest_main.lib.skill_tree_digest(REPOSITORY, tree), base
            )
        finally:
            (tree / "SKILL.md").chmod(0o644)

    def test_archive_is_deterministic_and_manifest_binds_members(self):
        source = self.work / "originals"
        source.mkdir()
        (source / "a.json").write_text('{"a": 1}\n')
        (source / "b.jsonl").write_text('{"b": 2}\n')
        archive = self.work / "evidence" / "case.tar"
        first = self.guest_main.lib.stage_evidence_archive(
            archive, source, ["a.json", "b.jsonl"], ["a.json"]
        )
        self.assertEqual(first["required"], ["a.json"])
        self.assertEqual(
            [record["path"] for record in first["members"]], ["a.json", "b.jsonl"]
        )
        self.assertEqual(
            first["sha256"],
            hashlib.sha256(archive.read_bytes()).hexdigest(),
        )
        second = self.guest_main.lib.stage_evidence_archive(
            archive, source, ["a.json", "b.jsonl"], ["a.json"]
        )
        self.assertEqual(first, second)

    def test_missing_required_record_archives_with_named_gap(self):
        # Partial staging: the existing original still travels in the
        # archive, the manifest names the missing required record, and the
        # caller keeps `ok` false while the gap remains.
        source = self.work / "originals-missing"
        source.mkdir()
        (source / "a.json").write_text("{}\n")
        archive = self.work / "evidence" / "missing.tar"
        document = self.guest_main.lib.stage_evidence_archive(
            archive, source, ["a.json"], ["b.json"]
        )
        self.assertTrue(archive.is_file())
        self.assertEqual(document["missing_required"], ["b.json"])
        self.assertEqual([record["path"] for record in document["members"]], ["a.json"])

    def test_evidence_members_pin_the_required_originals(self):
        run_root = self.work / "run-root"
        run_root.mkdir()
        for fixture in ("task", "epic", "preservation"):
            (run_root / f"released-{fixture}.last").write_text("last\n")
        (run_root / "operations/runtime-update").mkdir(parents=True)
        (run_root / "operations/runtime-update/000.invocation.json").write_text("{}")
        (run_root / "operations/runtime-update/000.input").write_text("prompt\n")
        (run_root / "operations/runtime-update/000.last").write_text("proposal\n")
        _members, required, _excluded = self.guest_main.evidence_members(
            run_root, "baseline"
        )
        self.assertEqual(
            required,
            [
                "released-task.last",
                "released-epic.last",
                "released-preservation.last",
                "released-task.jsonl",
                "released-epic.jsonl",
                "released-preservation.jsonl",
            ],
        )
        _members, required, _excluded = self.guest_main.evidence_members(
            run_root, "runtime-update"
        )
        self.assertIn("operations/runtime-update/000.invocation.json", required)
        self.assertIn("operations/runtime-update/000.input", required)
        self.assertIn("operations/runtime-update/000.last", required)
        # A setup case without a complete operation window names its
        # missing window class as a gap; the required class is defined by
        # the producer, not by discovery.
        (run_root / "operations/task-setup").mkdir(parents=True)
        _members, required, gaps = self.guest_main.evidence_members(
            run_root, "task-setup"
        )
        self.assertIn("operations/task-setup/ operation window", required)
        self.assertEqual(gaps, [])

    def _residue_home(self, selected: str, dev_names: tuple[str, ...]) -> Path:
        home = self.work / f"residue-{selected[:8]}-{len(dev_names)}"
        versions = home / ".aquarium/status-runtime/versions"
        versions.mkdir(parents=True, exist_ok=True)
        (home / ".aquarium/status-runtime/current").write_text(
            f"versions/{selected}\n", encoding="utf-8"
        )
        stable = versions / "stable-gen"
        stable.mkdir(exist_ok=True)
        (stable / "runtime.json").write_text(json.dumps({"plugin_version": "v0.1.21"}))
        for name in dev_names:
            dev = versions / name
            dev.mkdir(exist_ok=True)
            (dev / "runtime.json").write_text(
                json.dumps({"plugin_version": "v0.1.21-dev.db132845624c"})
            )
        (home / ".codex/skills").mkdir(parents=True, exist_ok=True)
        return home

    def _residue_stub(self, home: Path):
        stub_home = home
        fake_codex = self._fake_codex

        class Stub:
            root = self.work / "residue-job"
            home = stub_home
            codex = fake_codex
            marketplace = "root-kernel"
            dev_version = "v0.1.21-dev.db132845624c"

            def marketplace_path(self, kind):
                return self.home / ".aquarium-vm-marketplaces" / kind

        return Stub()

    def test_selected_dev_generation_is_preimaged_and_normalized(self):
        # The approved-update generation left SELECTED by the abort
        # checkpoint is recorded in the preimage and, after prior selection
        # is restored, removed with the disposition verified.
        home = self._residue_home(f"{'c' * 64}-py3.14", (f"{'c' * 64}-py3.14",))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-residue"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "residue-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            self.assertEqual(len(record["runtime_generations"]), 1)
            self.assertTrue(record["runtime_generations"][0]["selected_at_preimage"])
            preimage_path = (
                harness.parent / "results/release-acceptance/abort-normalization.json"
            )
            persisted = json.loads(preimage_path.read_text())
            self.assertEqual(
                persisted["runtime_generations"][0]["generation"],
                f"{'c' * 64}-py3.14",
            )
            # ensure_prior_stable has restored the prior selection.
            (home / ".aquarium/status-runtime/current").write_text(
                "versions/stable-gen\n", encoding="utf-8"
            )
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertEqual(
                finished["runtime_generations_removed"], [f"{'c' * 64}-py3.14"]
            )
            self.assertTrue(finished["residue_disposition_verified"])
            self.assertFalse(
                (
                    home / ".aquarium/status-runtime/versions" / f"{'c' * 64}-py3.14"
                ).exists()
            )
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_unreadable_selection_refuses_without_mutation(self):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        current = home / ".aquarium/status-runtime/current"
        current.write_bytes(b"versions/\xffgeneration\n")
        with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
            self.guest_main.abort_preimage(self._residue_stub(home))
        self.assertIn("unreadable", str(raised.exception))
        # No mutation: the dev-stamped generation survives.
        self.assertTrue(
            (home / ".aquarium/status-runtime/versions" / f"{'c' * 64}-py3.14").is_dir()
        )

    def test_preimage_persists_before_each_deletion(self):
        home = self._residue_home(
            "stable-gen", (f"{'c' * 64}-py3.14", f"{'d' * 64}-py3.14")
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-residue-loop"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "residue-job-loop" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            calls = {"count": 0}

            def flaky_rmtree(path, *args, **kwargs):
                calls["count"] += 1
                if calls["count"] == 2:
                    raise OSError("injected mid-loop failure")
                return shutil.rmtree(path, *args, **kwargs)

            with (
                mock.patch.object(
                    self.guest_main.shutil, "rmtree", side_effect=flaky_rmtree
                ),
                self.assertRaises(OSError),
            ):
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            persisted = json.loads(
                (
                    harness.parent
                    / "results/release-acceptance/abort-normalization.json"
                ).read_text()
            )
            # The preimage naming both generations was durable before the
            # first deletion ran.
            self.assertEqual(len(persisted["runtime_generations"]), 2)
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def _identity_context(self, home: Path, checkout: Path):
        """A stub context for skill-identity document tests."""
        stub_home = home
        stub_checkout = checkout
        stub_root = self.work / "identity-job"
        stub_fake = self._fake_codex

        class Stub:
            root = stub_root
            home = stub_home
            checkout = stub_checkout
            codex = stub_fake
            python = "/synthetic/python"
            marketplace = "root-kernel"
            dev_version = "v0.1.21-dev.db132845624c"

            def __init__(self):
                (self.root / "profile").mkdir(parents=True, exist_ok=True)
                self.inputs = {
                    "candidate": {"development_version": "v0.1.21-dev.db132845624c"}
                }

            def profile(self, name):
                return json.loads((self.root / "profile" / f"{name}.json").read_text())

            def profile_digest(self, name):
                return "0" * 64

            def established_plugin_version(self):
                cache = self.home / ".codex/plugins/cache/root-kernel/aquarium"
                if not cache.is_dir():
                    return None
                for entry in sorted(cache.iterdir(), reverse=True):
                    if entry.is_dir():
                        return entry.name
                return None

        return Stub()

    def _identity_fixture(self, with_plugin: bool, use_podway: str | None):
        """home with an installed plugin skills tree and a use-podway tree;
        use_podway is None (absent), 'match' or 'mismatch'."""
        base = Path(tempfile.mkdtemp(prefix="vm-identity-", dir=str(self.work)))
        self.addCleanup(shutil.rmtree, base, True)
        home = base / "home"
        checkout = base / "checkout"
        (checkout / "tests/vm/profiles").mkdir(parents=True)
        shutil.copyfile(
            REPOSITORY / "tests/vm/profiles/validate_profiles.py",
            checkout / "tests/vm/profiles/validate_profiles.py",
        )
        if with_plugin:
            skills = home / ".codex/plugins/cache/root-kernel/aquarium/0.1.21/skills"
            skills.mkdir(parents=True)
            (skills / "task-handler").mkdir()
            (skills / "task-handler/SKILL.md").write_text("# task-handler\n")
        if use_podway is not None:
            tree = home / ".agents/skills/use-podway"
            tree.mkdir(parents=True)
            if use_podway == "match":
                (tree / "SKILL.md").write_text("# synthetic use-podway\n")
            else:
                (tree / "SKILL.md").write_text("# drifted\n")
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        self.addCleanup(os.environ.pop, "FAKE_CODEX_STATE", None)
        context = self._identity_context(home, checkout)
        context.codex = str(self._fake_codex)
        return context, home

    def _stable_profile_for(
        self, context, skill_scope: str = "shared-agents-skills"
    ) -> None:
        stable = json.loads(
            (
                REPOSITORY
                / "tests/vm/profiles"
                / "proposed-stable-haepari-0.1.0-aquarium-0.1.21-codex-0.164.0"
                "-podway-0.2.14.json"
            ).read_text()
        )
        # Point the plugin pin at the fixture's own tree so the plugin
        # comparison is meaningful in isolation.
        plugin_skills = (
            context.home / ".codex/plugins/cache/root-kernel/aquarium/0.1.21/skills"
        )
        if plugin_skills.is_dir():
            stable_plugin_pin = self.guest_main.lib.skill_tree_digest(
                context.checkout, plugin_skills
            )
            for component in stable["components"]:
                if component["name"] == "aquarium-plugin":
                    component["skill_tree"]["sha256"] = stable_plugin_pin
        reference = self.work / "synthetic-podway-reference"
        reference.mkdir(exist_ok=True)
        (reference / "SKILL.md").write_text("# synthetic use-podway\n")
        for component in stable["components"]:
            if component["name"] == "use-podway":
                component["installation_scope"] = skill_scope
                component["skill_tree"]["installation_scope"] = skill_scope
                component["skill_tree"]["sha256"] = (
                    self.guest_main.lib.skill_tree_digest(context.checkout, reference)
                )
        (context.root / "profile/stable.json").write_text(
            json.dumps(stable, indent=2) + "\n"
        )
        candidate = json.loads(json.dumps(stable))
        candidate["profile_id"] = "sim-candidate"
        (context.root / "profile/candidate.json").write_text(
            json.dumps(candidate, indent=2) + "\n"
        )

    def test_missing_plugin_skills_at_prior_stage_fails(self):
        context, _home = self._identity_fixture(with_plugin=False, use_podway="match")
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "prior")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertTrue(
            any(
                "tree not found" in problem
                for problem in document["comparisons"]["problems"]
            )
        )

    def test_missing_plugin_skills_at_candidate_stage_fails(self):
        context, _home = self._identity_fixture(with_plugin=False, use_podway="match")
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)

    def test_missing_use_podway_fails(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway=None)
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertTrue(
            any(
                "use-podway" in problem
                for problem in document["comparisons"]["problems"]
            )
        )

    def test_mismatched_use_podway_fails(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="mismatch")
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertTrue(
            any(
                "differs from the pin" in problem
                for problem in document["comparisons"]["problems"]
            )
        )

    def test_matching_trees_pass_and_host_pin_stays_out(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        # The host use-haepari tree is absent from the guest home; the
        # predicate must still pass because host pins are excluded.
        self._stable_profile_for(context)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], True)
        self.assertNotIn("use-haepari", document["comparisons"]["required"])
        podway = document["skill_trees"]["use-podway"]
        self.assertTrue(podway["found"])
        self.assertIs(podway["match"], True)

    def test_pinned_codex_home_skill_passes_at_prior_and_candidate(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        tree = home / ".codex/skills/use-podway"
        tree.parent.mkdir(parents=True)
        shutil.move(home / ".agents/skills/use-podway", tree)
        self._stable_profile_for(context, skill_scope="codex-home-skills")
        for stage in ("prior", "candidate"):
            with self.subTest(stage=stage):
                document = self.guest_main.skill_identity_document(context, stage)
                self.assertIs(document["comparisons"]["all_passed"], True)
                self.assertEqual(
                    document["skill_trees"]["use-podway"]["root"], str(tree)
                )
                self.assertIs(document["skill_trees"]["use-podway"]["match"], True)

    def test_pinned_codex_home_skill_does_not_use_shared_tree(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context, skill_scope="codex-home-skills")
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(
            document["skill_trees"]["use-podway"]["root"],
            str(home / ".codex/skills/use-podway"),
        )
        self.assertIs(document["skill_trees"]["use-podway"]["found"], False)

    def test_qualified_plugin_name_coexists_with_unrelated_global_name(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        plugin_skills = (
            context.home / ".codex/plugins/cache/root-kernel/aquarium/0.1.21/skills"
        )
        shutil.rmtree(plugin_skills / "task-handler")
        renamed_plugin_dir = plugin_skills / "plugin-dir-renamed"
        renamed_plugin_dir.mkdir(parents=True)
        (renamed_plugin_dir / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# plugin skill with distinct dir name\n"
        )
        self._stable_profile_for(context)
        clean_document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(clean_document["comparisons"]["all_passed"], True)
        self.assertEqual(clean_document["duplicates"], [])
        planted = context.home / ".codex/skills/renamed-handler"
        planted.mkdir(parents=True)
        (planted / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# unrelated global skill\n"
        )
        self.addCleanup(shutil.rmtree, planted)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], True)
        self.assertEqual(document["duplicates"], [])

    def test_global_qualified_name_collides_with_plugin_identity(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        collision = home / ".codex/skills/plugin-name-copy"
        collision.mkdir(parents=True)
        (collision / "SKILL.md").write_text(
            "---\nname: aquarium:task-handler\n---\n# conflicting global skill\n"
        )
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(document["comparisons"]["problems"], [])
        self.assertEqual(len(document["duplicates"]), 1)
        self.assertTrue(all(tree["match"] for tree in document["skill_trees"].values()))
        shutil.rmtree(collision)
        restored = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(restored["comparisons"]["all_passed"], True)
        self.assertEqual(restored["comparisons"]["problems"], [])
        self.assertEqual(restored["duplicates"], [])
        self.assertTrue(all(tree["match"] for tree in restored["skill_trees"].values()))

    def test_same_unqualified_name_in_global_scopes_fails_the_predicate(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        for scope in (".codex/skills/home-copy", ".agents/skills/shared-copy"):
            tree = home / scope
            tree.mkdir(parents=True)
            (tree / "SKILL.md").write_text(
                "---\nname: task-handler\n---\n# global skill\n"
            )
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(document["comparisons"]["problems"], [])
        self.assertEqual(len(document["duplicates"]), 1)
        self.assertTrue(all(tree["match"] for tree in document["skill_trees"].values()))
        shutil.rmtree(home / ".agents/skills/shared-copy")
        restored = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(restored["comparisons"]["all_passed"], True)
        self.assertEqual(restored["comparisons"]["problems"], [])
        self.assertEqual(restored["duplicates"], [])
        self.assertTrue(all(tree["match"] for tree in restored["skill_trees"].values()))

    def test_effective_configuration_records_the_measured_shape(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        config = home / ".codex/config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            "\n"
            'notify = ["terminal-command"]\n'
            "\n"
            "[desktop]\n"
            'frame = "none"\n'
            "\n"
            "[hooks.session-start]\n"
            'trusted_hash = "<redacted-example>"\n'
            "\n"
            '[marketplaces."root-kernel"]\n'
            'source_type = "local"\n'
            'source = "/Users/synthetic/marketplace"\n'
            "\n"
            '[plugins."aquarium@root-kernel"]\n'
            "enabled = true\n"
            "\n"
            '[plugins."formatter@openai-bundled"]\n'
            "enabled = false\n"
            "\n"
            "[features]\n"
            "shell = true\n"
            "\n"
            "[mcp_servers.example]\n"
            'command = "/usr/bin/example"\n'
            "\n"
            '[projects."/Users/synthetic/project"]\n'
            'trust_level = "trusted"\n'
            "\n"
            'api_key = "should-not-be-recorded"\n',
            encoding="utf-8",
        )
        document = self.guest_main.effective_configuration_record(context)
        self.assertIn("config_sha256", document)
        self.assertEqual(document["settings"], {"notify": ["terminal-command"]})
        self.assertEqual(
            document["enabled_plugins"],
            {
                "aquarium@root-kernel": True,
                "formatter@openai-bundled": False,
            },
        )
        self.assertEqual(document["features"], {"shell": True})
        self.assertIn("api_key", " ".join(document["redacted_key_names"]))
        self.assertNotIn("should-not-be-recorded", json.dumps(document))
        # The config names no skills: recorded explicitly.
        self.assertEqual(
            document.get("skill_settings_note"),
            "no key or table names skills",
        )

    def test_explicit_absence_of_features_and_skill_settings(self):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        config = home / ".codex/config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text('notify = ["noop"]\n', encoding="utf-8")
        document = self.guest_main.effective_configuration_record(context)
        self.assertEqual(document["features_note"], "no [features] table in the config")
        self.assertEqual(
            document["skill_settings_note"], "no key or table names skills"
        )

    def test_merge_keeps_attempts_detached(self):
        results = self.work / "merge-results"
        results.mkdir(exist_ok=True)
        self.guest_main._merge_phase_record(
            results, "managed-update-task.json", {"exit": 2, "problem": "first"}
        )
        self.guest_main._merge_phase_record(
            results, "managed-update-task.json", {"exit": 0, "driver_outcome": "ok"}
        )
        document = json.loads((results / "managed-update-task.json").read_text())
        self.assertEqual(document["exit"], 0)
        self.assertEqual(len(document["attempts"]), 1)
        self.assertEqual(document["attempts"][0]["exit"], 2)
        self.assertNotIn("attempts", document["attempts"][0])

    def test_absent_generation_recorded_separately(self):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-absent-generation"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "absent-generation-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            # The generation directory disappears before normalization.
            shutil.rmtree(
                home / ".aquarium/status-runtime/versions" / f"{'c' * 64}-py3.14"
            )
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertEqual(finished["runtime_generations_removed"], [])
            self.assertEqual(
                finished["runtime_generations_already_absent"],
                [f"{'c' * 64}-py3.14"],
            )
            self.assertTrue(finished["residue_disposition_verified"])
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_malformed_startup_evidence_records_its_gap(self):
        work = Path(
            tempfile.mkdtemp(prefix="vm-malformed-evidence-", dir=str(self.work))
        )
        self.addCleanup(shutil.rmtree, work, True)
        run_root = work / "run-root"
        case = run_root / "task-startup"
        case.mkdir(parents=True)
        window = run_root / "operations/task-startup"
        window.mkdir(parents=True)
        (window / "000.invocation.json").write_text("{}")
        (window / "000.input").write_text("prompt\n")
        (window / "000.last").write_text("done\n")
        for label, raw in (
            ("malformed", "{not json"),
            ("array", "[]"),
            ("null", "null"),
        ):
            with self.subTest(evidence=label):
                (case / "startup-evidence.json").write_text(raw)
                _members, _required, gaps = self.guest_main.evidence_members(
                    run_root, "task-startup"
                )
                self.assertTrue(any("cannot be validated" in gap for gap in gaps), gaps)

    def test_podway_digest_mismatch_refuses(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        fake = self.work / "podway-executable"
        fake.write_text("#!/bin/sh\n")
        fake.chmod(0o755)
        os.environ["AQUARIUM_GUEST_PODWAY"] = str(fake)
        self.addCleanup(os.environ.pop, "AQUARIUM_GUEST_PODWAY", None)
        # A marker proves the mismatched binary is never executed.
        marker = self.work / "podway-executed-marker"
        marker.unlink(missing_ok=True)
        fake.write_text(f"#!/bin/sh\ntouch {json.dumps(str(marker))}\n")
        fake.chmod(0o755)
        with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
            self.guest_main.podway_identity_record(context)
        self.assertIn(
            "the unverified executable is never executed", str(raised.exception)
        )
        self.assertFalse(marker.exists())
        # A same-path executable whose digest matches the pin passes.
        import hashlib as _hashlib

        matching_digest = "sha256:" + _hashlib.sha256(fake.read_bytes()).hexdigest()
        profile_path = context.root / "profile/stable.json"
        profile = json.loads(profile_path.read_text())
        for component in profile["components"]:
            if component.get("name") == "podway":
                component["executable_sha256"] = matching_digest
        profile_path.write_text(json.dumps(profile, indent=2) + "\n")
        record = self.guest_main.podway_identity_record(context)
        self.assertIs(record["match"], True)

    def test_project_local_duplicate_fails_the_predicate(self):
        context, _home = self._identity_fixture(with_plugin=True, use_podway="match")
        self._stable_profile_for(context)
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        global_skill = context.home / ".codex/skills/global-handler"
        global_skill.mkdir(parents=True)
        (global_skill / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# global skill\n"
        )
        fixture_skills = (
            context.root / "acceptance-run/task/.agents/skills/task-handler"
        )
        fixture_skills.mkdir(parents=True)
        (fixture_skills / "SKILL.md").write_text(
            "---\nname: task-handler\n---\n# local copy\n"
        )
        self.addCleanup(shutil.rmtree, fixture_skills, True)
        document = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(document["comparisons"]["all_passed"], False)
        self.assertEqual(document["comparisons"]["problems"], [])
        self.assertEqual(len(document["duplicates"]), 1)
        self.assertTrue(all(tree["match"] for tree in document["skill_trees"].values()))
        shutil.rmtree(fixture_skills)
        restored = self.guest_main.skill_identity_document(context, "candidate")
        self.assertIs(restored["comparisons"]["all_passed"], True)
        self.assertEqual(restored["comparisons"]["problems"], [])
        self.assertEqual(restored["duplicates"], [])
        self.assertTrue(all(tree["match"] for tree in restored["skill_trees"].values()))

    def test_foreign_dev_selection_after_restoration_refuses(self):
        home = self._residue_home("stable-gen", ())
        versions = home / ".aquarium/status-runtime/versions"
        foreign = versions / f"{'e' * 64}-py3.14"
        foreign.mkdir()
        (foreign / "runtime.json").write_text(
            json.dumps({"plugin_version": "v0.1.20-dev.aaaaaaaaaaaa"})
        )
        # The foreign dev generation is SELECTED after restoration.
        (home / ".aquarium/status-runtime/current").write_text(
            f"versions/{'e' * 64}-py3.14\n", encoding="utf-8"
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-dev-selection"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "dev-selection-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            self.assertIn("selection is dev-stamped", str(raised.exception))
            persisted = json.loads(
                (
                    harness.parent
                    / "results/release-acceptance/abort-normalization.json"
                ).read_text()
            )
            self.assertIs(persisted["residue_disposition_verified"], False)
            self.assertEqual(
                persisted["runtime_selection_plugin_version"],
                "v0.1.20-dev.aaaaaaaaaaaa",
            )
            # The foreign generation survives untouched.
            self.assertTrue(foreign.is_dir())
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_absent_selection_refuses(self):
        home = self._residue_home("stable-gen", ())
        (home / ".aquarium/status-runtime/current").unlink()
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-absent-selection"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
            self.guest_main.abort_preimage(self._residue_stub(home))
        self.assertIn("no current selection", str(raised.exception))

    def test_foreign_dev_generation_preserved_and_listed(self):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        versions = home / ".aquarium/status-runtime/versions"
        foreign = versions / f"{'e' * 64}-py3.14"
        foreign.mkdir()
        (foreign / "runtime.json").write_text(
            json.dumps({"plugin_version": "v0.1.19-dev.aaaaaaaaaaaa"})
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-generation-ownership"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "generation-ownership-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            foreign_listed = record["foreign_dev_generations_preserved"]
            self.assertEqual(
                [entry["generation"] for entry in foreign_listed],
                [f"{'e' * 64}-py3.14"],
            )
            self.assertTrue(foreign.is_dir())
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertTrue(foreign.is_dir())
            self.assertEqual(
                finished["runtime_generations_removed"], [f"{'c' * 64}-py3.14"]
            )
            self.assertTrue(finished["residue_disposition_verified"])
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_remaining_own_generation_refuses(self):
        home = self._residue_home(
            "stable-gen",
            (f"{'c' * 64}-py3.14", f"{'d' * 64}-py3.14"),
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-owned-generation"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "owned-generation-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))

            real_rmtree = shutil.rmtree

            def selective_rmtree(path, *args, **kwargs):
                # The first own generation silently fails to delete, so it
                # remains after normalization.
                if str(path).endswith(f"{'c' * 64}-py3.14"):
                    return None
                return real_rmtree(path, *args, **kwargs)

            with (
                mock.patch.object(
                    self.guest_main.shutil, "rmtree", side_effect=selective_rmtree
                ),
                self.assertRaises(self.guest_main.lib.RecipeError) as raised,
            ):
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            self.assertIn("refuses to continue", str(raised.exception))
            persisted = json.loads(
                (
                    harness.parent
                    / "results/release-acceptance/abort-normalization.json"
                ).read_text()
            )
            self.assertIs(persisted["residue_disposition_verified"], False)
            self.assertEqual(
                persisted["dev_stamped_generations_remaining"],
                [f"{'c' * 64}-py3.14"],
            )
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_preimage_file_present_after_midloop_failure(self):
        home = self._residue_home(
            "stable-gen", (f"{'c' * 64}-py3.14", f"{'d' * 64}-py3.14")
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-abort-preimage"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "abort-preimage-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            declared = (
                harness.parent / "results/release-acceptance/abort-normalization.json"
            )
            self.assertTrue(declared.is_file())
            with (
                mock.patch.object(
                    self.guest_main.shutil,
                    "rmtree",
                    side_effect=OSError("injected mid-loop failure"),
                ),
                self.assertRaises(OSError),
            ):
                self.guest_main.finish_abort_normalization(
                    self._residue_stub(home), record
                )
            # The declared file survives the mid-loop failure.
            self.assertTrue(declared.is_file())
            persisted = json.loads(declared.read_text())
            self.assertEqual(len(persisted["runtime_generations"]), 2)
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)

    def test_foreign_residue_refuses_without_mutation(self):
        home = self._residue_home("stable-gen", ())
        planted = home / ".codex/skills/task-handler"
        planted.mkdir(parents=True)
        (planted / "SKILL.md").write_text("# stale planted skill\n")
        try:
            with self.assertRaises(self.guest_main.lib.RecipeError) as raised:
                self.guest_main.abort_preimage(self._residue_stub(home))
            self.assertIn("refuses to start", str(raised.exception))
            self.assertTrue(planted.is_dir())
        finally:
            shutil.rmtree(planted)

    def test_effective_configuration_normalizes_reordered_tables_and_ignores_non_plugin_sections(
        self,
    ):
        context, home = self._identity_fixture(with_plugin=True, use_podway="match")
        config = home / ".codex/config.toml"
        config.parent.mkdir(parents=True, exist_ok=True)
        config.write_text(
            'notify = ["noop"]\n'
            '[plugins."aquarium@root-kernel"]\n'
            "enabled = true\n"
            '[plugins."formatter@openai-bundled"]\n'
            "enabled = false\n"
            "[features]\n"
            "shell = true\n",
            encoding="utf-8",
        )
        first = self.guest_main.effective_configuration_record(context)
        config.write_text(
            "# comment line\n"
            'notify = [ "noop" ] # formatting and inline comment\n\n'
            '[plugins."formatter@openai-bundled"]\n'
            "enabled = false\n\n"
            '[plugins."aquarium@root-kernel"]\n'
            "enabled = true\n\n"
            "[features]\n"
            "shell = true\n\n"
            '[projects."/Users/synthetic/plugins/repo"]\n'
            'trust_level = "trusted"\n\n'
            "[mcp_servers.plugin_helper]\n"
            "enabled = true\n",
            encoding="utf-8",
        )
        second = self.guest_main.effective_configuration_record(context)
        for field in ("enabled_plugins", "features", "skill_settings", "settings"):
            self.assertEqual(first[field], second[field], field)
        # Explicit skill table is recorded when present.
        config.write_text(
            '[skills]\ndefault_scope = "home"\n',
            encoding="utf-8",
        )
        with_skills = self.guest_main.effective_configuration_record(context)
        self.assertEqual(
            with_skills["skill_settings"], {"skills": {"default_scope": "home"}}
        )
        # Invalid TOML records parse_error and does not crash.
        config.write_text("[broken\nenabled = true\n", encoding="utf-8")
        broken = self.guest_main.effective_configuration_record(context)
        self.assertIn("parse_error", broken)
        self.assertTrue(broken["parse_error"])

    def test_evidence_members_includes_stale_result_only_when_present(self):
        work = Path(tempfile.mkdtemp(prefix="vm-stale-result-", dir=str(self.work)))
        self.addCleanup(shutil.rmtree, work, True)
        run_root = work / "run-root"
        run_root.mkdir(parents=True)
        (run_root / "result.json").write_text("{}\n")
        driver = load_module(
            "stale_result_capture_producer", REPOSITORY / "tests/vm/run_acceptance.py"
        )
        setup = {
            fixture: {
                "setup": driver.save_setup_observation(
                    run_root, fixture, "update", {"fixture": fixture}
                )
            }
            for fixture in ("task", "epic", "preservation")
        }
        (run_root / "upgrade-observation.json").write_text(json.dumps({"setup": setup}))
        members_absent, required_absent, gaps_absent = self.guest_main.evidence_members(
            run_root, "upgrade"
        )
        self.assertEqual(
            members_absent,
            ["baseline.json", "upgrade-observation.json", "result.json"],
        )
        self.assertEqual(
            required_absent,
            ["baseline.json", "upgrade-observation.json", "result.json"],
        )
        self.assertEqual(gaps_absent, [])
        (run_root / "result.stale.json").write_text('{"stale": true}\n')
        members_present, required_present, gaps_present = (
            self.guest_main.evidence_members(run_root, "upgrade")
        )
        self.assertEqual(
            members_present,
            [
                "baseline.json",
                "upgrade-observation.json",
                "result.json",
                "result.stale.json",
            ],
        )
        self.assertEqual(
            required_present,
            ["baseline.json", "upgrade-observation.json", "result.json"],
        )
        self.assertEqual(gaps_present, [])

    def test_null_and_non_string_plugin_version_guarded_in_abort_normalization(
        self,
    ):
        home = self._residue_home("stable-gen", (f"{'c' * 64}-py3.14",))
        versions = home / ".aquarium/status-runtime/versions"
        null_gen = versions / f"{'1' * 64}-py3.14"
        null_gen.mkdir()
        (null_gen / "runtime.json").write_text(json.dumps({"plugin_version": None}))
        int_gen = versions / f"{'2' * 64}-py3.14"
        int_gen.mkdir()
        (int_gen / "runtime.json").write_text(json.dumps({"plugin_version": 123}))
        # Also set the stable selected generation's plugin_version to null to
        # verify the post-restoration selection check does not raise TypeError.
        (versions / "stable-gen/runtime.json").write_text(
            json.dumps({"plugin_version": None})
        )
        os.environ["AQUARIUM_VM_JOB_ID"] = "sim-job-version-types"
        os.environ["AQUARIUM_VM_LEASE_GENERATION"] = "1"
        os.environ["FAKE_CODEX_STATE"] = str(self.codex_state)
        harness = self.work / "version-types-job" / "harness"
        harness.mkdir(parents=True, exist_ok=True)
        previous_cwd = os.getcwd()
        os.chdir(harness)
        try:
            record = self.guest_main.abort_preimage(self._residue_stub(home))
            self.assertEqual(
                [row["generation"] for row in record["runtime_generations"]],
                [f"{'c' * 64}-py3.14"],
            )
            finished = self.guest_main.finish_abort_normalization(
                self._residue_stub(home), record
            )
            self.assertEqual(
                finished["runtime_generations_removed"], [f"{'c' * 64}-py3.14"]
            )
            self.assertIsNone(finished["runtime_selection_plugin_version"])
            self.assertTrue(finished["residue_disposition_verified"])
            # Neither non-string generation was deleted as own residue.
            self.assertTrue(null_gen.is_dir())
            self.assertTrue(int_gen.is_dir())
        finally:
            os.chdir(previous_cwd)
            os.environ.pop("AQUARIUM_VM_JOB_ID", None)
            os.environ.pop("AQUARIUM_VM_LEASE_GENERATION", None)


class SorageAdoptionRecipeTest(unittest.TestCase):
    @staticmethod
    def candidate_capture(module):
        return {
            "candidate_sha": "a" * 40,
            "capture": "candidate",
            "tools": {
                "version": "v0.1.6",
                "binary_sha256": module.RELEASE_SHA256,
                "skill_tree_sha256": module.RELEASE_SKILL_TREE_SHA256,
                "skill_tree_sha256s": dict(module.RELEASE_SKILL_TREE_SHA256S),
            },
            "inventory": [
                {
                    "installation_scope": "shared-agents-skills",
                    "relative_path": ".agents/skills/use-sorage/SKILL.md",
                    "executable": False,
                    "sha256": "b" * 64,
                }
            ],
        }

    def test_cleanup_refuses_malformed_or_stale_candidate_capture(self):
        import copy

        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe") as observe,
            mock.patch.object(module.lib, "finish") as finish,
        ):
            root = Path(directory)
            (root / "prepare.json").write_text(json.dumps({"candidate_sha": "a" * 40}))
            cases = ["{bad", "{}"]
            for key, value in (
                ("candidate_sha", "c" * 40),
                ("capture", "prepare"),
                ("inventory", []),
                ("inventory", None),
                ("tools", {}),
            ):
                document = self.candidate_capture(module)
                document[key] = value
                cases.append(json.dumps(document))
            for key in (
                "version",
                "binary_sha256",
                "skill_tree_sha256",
                "skill_tree_sha256s",
            ):
                document = copy.deepcopy(self.candidate_capture(module))
                document["tools"][key] = "wrong"
                cases.append(json.dumps(document))
            for stale_skill in ("start-exchange", "join-exchange"):
                document = copy.deepcopy(self.candidate_capture(module))
                document["tools"]["skill_tree_sha256s"][stale_skill] = "wrong"
                cases.append(json.dumps(document))
            for old_version in ("v0.1.3", "v0.1.4", "v0.1.5"):
                old_capture = copy.deepcopy(self.candidate_capture(module))
                old_capture["tools"]["version"] = old_version
                cases.append(json.dumps(old_capture))
            for body in cases:
                with self.subTest(body=body):
                    (root / "candidate.json").write_text(body)
                    with self.assertRaises(module.lib.RecipeError):
                        module.run(context, "consumer-cleanup")
                    self.assertEqual((root / "candidate.json").read_text(), body)
                    self.assertFalse((root / "consumer-cleanup.json").exists())
            observe.assert_not_called()
            context.snapshot.assert_not_called()
            finish.assert_not_called()

    def test_valid_candidate_capture_allows_verified_restoration(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        tools = {
            "version": "v0.1.4",
            "binary_sha256": module.PRIOR_RELEASE_SHA256S["v0.1.4"],
            "skill_tree_sha256": module.PRIOR_RELEASE_SKILL_TREE_SHA256S["v0.1.4"][
                "use-sorage"
            ],
            "skill_tree_sha256s": dict(
                module.PRIOR_RELEASE_SKILL_TREE_SHA256S["v0.1.4"]
            ),
        }
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe", return_value=tools),
            mock.patch.object(module.lib, "postcondition_violations", return_value=[]),
            mock.patch.object(module.lib, "finish", return_value=0) as finish,
        ):
            root = Path(directory)
            (root / "prepare.json").write_text(
                json.dumps({"candidate_sha": "a" * 40, "tools": tools, "inventory": []})
            )
            (root / "candidate.json").write_text(
                json.dumps(self.candidate_capture(module))
            )
            self.assertEqual(module.run(context, "consumer-cleanup"), 0)
            cleaned = json.loads((root / "consumer-cleanup.json").read_text())
            self.assertEqual(cleaned["consumer_cleanup"], "verified")
            self.assertEqual(
                cleaned["published_prior_release_pins"],
                module.PRIOR_RELEASE_SHA256S,
            )
            self.assertEqual(finish.call_args.kwargs["consumer_cleanup"], "verified")

    def test_prepare_preserves_actual_baseline_identity(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = [
            {"relative_path": "baseline", "sha256": "b" * 64}
        ]
        tools = {
            "version": "v0.1.4",
            "binary_sha256": module.PRIOR_RELEASE_SHA256S["v0.1.4"],
            "skill_tree_sha256": "mixed-skill",
            "skill_tree_sha256s": {
                "use-sorage": "mixed-skill",
                "start-exchange": None,
                "join-exchange": None,
            },
            "published_release": {
                "release_role": "prior",
                "published_release_known": True,
                "binary_matches_published": True,
                "skills_match_published": False,
                "matched_release": None,
                "prior_release_match": "v0.1.4",
            },
            "storage_inventory": {"entries": []},
        }
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe", return_value=tools),
        ):
            self.assertEqual(module.run(context, "prepare"), 0)
            saved = (Path(directory) / "prepare.json").read_bytes()
            parsed = json.loads(saved)
            self.assertEqual(parsed["tools"], tools)
            self.assertEqual(
                parsed["published_prior_release_pins"],
                module.PRIOR_RELEASE_SHA256S,
            )
            with self.assertRaises(module.lib.RecipeError):
                module.run(context, "prepare")
            self.assertEqual((Path(directory) / "prepare.json").read_bytes(), saved)

    def test_baseline_observation_rejects_invalid_native_version(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            binary = root / "sorage"
            binary.write_text("synthetic installed executable")
            (root / ".agents/skills/use-sorage").mkdir(parents=True)
            context = mock.MagicMock(home=root, checkout=root)
            with (
                mock.patch.object(module.shutil, "which", return_value=str(binary)),
                mock.patch.object(module.lib, "run") as run,
                mock.patch.object(
                    module.lib, "skill_tree_digest", return_value="baseline-skill"
                ) as skill,
                mock.patch.object(
                    module, "storage_inventory", return_value={}
                ) as storage,
            ):
                for payload in (
                    {"name": "sorage"},
                    {"name": "sorage", "version": None},
                    {"name": "sorage", "version": ""},
                    {"name": "sorage", "version": 16},
                ):
                    with self.subTest(payload=payload):
                        run.return_value = mock.Mock(
                            returncode=0, stdout=json.dumps(payload)
                        )
                        with self.assertRaises(module.lib.RecipeError):
                            module.observe(context)
                skill.assert_not_called()
                storage.assert_not_called()
                for version in ("v0.1.4", "v0.1.5", "v0.1.6"):
                    with self.subTest(version=version):
                        run.return_value = mock.Mock(
                            returncode=0,
                            stdout=json.dumps({"name": "sorage", "version": version}),
                        )
                        observed = module.observe(context)
                        self.assertEqual(observed["version"], version)
                        self.assertEqual(
                            observed["skill_tree_sha256s"],
                            {
                                "use-sorage": "baseline-skill",
                                "start-exchange": None,
                                "join-exchange": None,
                            },
                        )

    def test_candidate_installation_requires_all_three_v016_skills(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            binary = root / "sorage"
            binary.write_text("candidate binary")
            skills_root = root / ".agents/skills"
            for name in module.RELEASE_SKILL_TREE_SHA256S:
                (skills_root / name).mkdir(parents=True)
            context = mock.MagicMock(home=root, checkout=root)

            def fake_digest(_checkout, path):
                return module.RELEASE_SKILL_TREE_SHA256S[path.name]

            with (
                mock.patch.object(module.shutil, "which", return_value=str(binary)),
                mock.patch.object(
                    module.lib, "sha256_file", return_value=module.RELEASE_SHA256
                ),
                mock.patch.object(
                    module.lib,
                    "run",
                    return_value=mock.Mock(
                        returncode=0,
                        stdout=json.dumps({"name": "sorage", "version": "v0.1.6"}),
                    ),
                ),
                mock.patch.object(
                    module.lib, "skill_tree_digest", side_effect=fake_digest
                ) as digest_mock,
            ):
                observed = module.observe_installation(context, candidate=True)
                self.assertEqual(observed["version"], "v0.1.6")
                self.assertEqual(
                    observed["skill_tree_sha256"], module.RELEASE_SKILL_TREE_SHA256
                )
                self.assertEqual(
                    observed["skill_tree_sha256s"], module.RELEASE_SKILL_TREE_SHA256S
                )
                self.assertEqual(
                    observed["published_release"]["matched_release"], "v0.1.6"
                )

                # Missing Exchange skill must fail closed in candidate mode.
                (skills_root / "join-exchange").rmdir()
                with self.assertRaises(module.lib.RecipeError):
                    module.observe_installation(context, candidate=True)
                (skills_root / "join-exchange").mkdir()

                # Symlinked skill must fail closed.
                (skills_root / "start-exchange").rmdir()
                (skills_root / "start-exchange").symlink_to(skills_root / "use-sorage")
                with self.assertRaises(module.lib.RecipeError):
                    module.observe_installation(context, candidate=True)
                (skills_root / "start-exchange").unlink()
                (skills_root / "start-exchange").mkdir()

                # Wrong digest on any skill must fail closed.
                digest_mock.side_effect = lambda _checkout, path: (
                    "0" * 64
                    if path.name == "start-exchange"
                    else module.RELEASE_SKILL_TREE_SHA256S[path.name]
                )
                with self.assertRaises(module.lib.RecipeError):
                    module.observe_installation(context, candidate=True)

    def test_prior_release_classification_and_rollback_drill(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        for prior_version in ("v0.1.4", "v0.1.5"):
            classified = module.classify_published_release(
                prior_version,
                module.PRIOR_RELEASE_SHA256S[prior_version],
                module.PRIOR_RELEASE_SKILL_TREE_SHA256S[prior_version],
            )
            self.assertEqual(classified["release_role"], "prior")
            self.assertTrue(classified["binary_matches_published"])
            self.assertTrue(classified["skills_match_published"])
            self.assertEqual(classified["matched_release"], prior_version)
            self.assertEqual(classified["prior_release_match"], prior_version)

        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(
                module,
                "storage_inventory",
                return_value={"roots_sha256": "r", "entries": []},
            ),
        ):
            root = Path(directory)
            (root / "prepare.json").write_text(json.dumps({"candidate_sha": "a" * 40}))
            # Wrong prior digest must never be executed.
            bad_bin = root / "sorage-bad"
            bad_bin.write_text("unverified prior")
            with (
                mock.patch.object(module.lib, "run") as run_mock,
                self.assertRaises(module.lib.RecipeError),
            ):
                module.observe_prior_release(bad_bin, "v0.1.4")
            run_mock.assert_not_called()

            # Valid v0.1.4 and v0.1.5 rollback drills record pinned prior digests.
            for prior_version in ("v0.1.4", "v0.1.5"):
                prior_bin = root / f"sorage-{prior_version}"
                prior_bin.write_text(f"synthetic {prior_version}")
                with (
                    mock.patch.object(
                        module.lib,
                        "sha256_file",
                        return_value=module.PRIOR_RELEASE_SHA256S[prior_version],
                    ),
                    mock.patch.object(
                        module.lib,
                        "run",
                        return_value=mock.Mock(
                            returncode=0,
                            stdout=json.dumps(
                                {"name": "sorage", "version": prior_version}
                            ),
                        ),
                    ),
                    mock.patch.dict(
                        os.environ,
                        {
                            "AQUARIUM_VM_SORAGE_PRIOR_BINARY": str(prior_bin),
                            "AQUARIUM_VM_SORAGE_PRIOR_VERSION": prior_version,
                        },
                    ),
                ):
                    self.assertEqual(module.run(context, "rollback-drill"), 0)
                    recorded = json.loads(
                        (root / f"rollback-drill-{prior_version}.json").read_text()
                    )
                    self.assertEqual(
                        recorded["prior_release"]["version"], prior_version
                    )
                    self.assertEqual(
                        recorded["prior_release"]["binary_sha256"],
                        module.PRIOR_RELEASE_SHA256S[prior_version],
                    )
                    self.assertEqual(
                        recorded["published_prior_release_pins"],
                        module.PRIOR_RELEASE_SHA256S,
                    )
                    # Duplicate drill capture refuses overwrite.
                    with self.assertRaises(module.lib.RecipeError):
                        module.run(context, "rollback-drill")

    def test_wrong_candidate_digest_is_not_executed(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            binary = Path(directory) / "sorage"
            binary.write_text("unqualified candidate")
            with (
                mock.patch.object(module.shutil, "which", return_value=str(binary)),
                mock.patch.object(module.lib, "run") as run,
            ):
                with self.assertRaises(module.lib.RecipeError):
                    module.observe(mock.MagicMock(), candidate=True)
                run.assert_not_called()

    def test_ready_does_not_inspect_storage_or_execute_sorage(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        with (
            tempfile.TemporaryDirectory(dir="/tmp") as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
            mock.patch.object(module, "observe") as observe,
        ):
            self.assertEqual(module.run(context, "ready"), 0)
            observe.assert_not_called()
            self.assertFalse((Path(directory) / "prepare.json").exists())
            self.assertEqual(
                json.loads((Path(directory) / "ready.json").read_text())[
                    "candidate_sha"
                ],
                "a" * 40,
            )

    def test_storage_inventory_detects_changed_body_without_copying_content(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        with tempfile.TemporaryDirectory(dir="/tmp") as directory:
            root = Path(directory)
            home, vault = root / "home", root / "vault"
            home.mkdir()
            vault.mkdir()
            (home / "config.yaml").write_text("synthetic configuration")
            (vault / "body").write_text("PRIVATE BODY")
            with mock.patch.dict(
                os.environ,
                {"SORAGE_HOME": str(home), "AQUARIUM_VM_SORAGE_VAULT": str(vault)},
            ):
                before = module.storage_inventory()
                self.assertNotIn("PRIVATE BODY", json.dumps(before))
                (vault / "body").write_text("changed body")
                self.assertNotEqual(before, module.storage_inventory())
            with (
                mock.patch.dict(os.environ, {"SORAGE_HOME": "relative"}),
                self.assertRaises(module.lib.RecipeError),
            ):
                module.storage_inventory()

    def test_missing_baseline_cannot_capture_candidate_or_finish(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        with (
            tempfile.TemporaryDirectory() as directory,
            mock.patch.object(module.lib, "verify_guest_identity"),
            mock.patch.object(module.lib, "verify_sealed_inputs"),
            mock.patch.object(module.lib, "guard"),
            mock.patch.object(
                module.lib, "results_directory", return_value=Path(directory)
            ),
        ):
            for phase in ("candidate", "consumer-cleanup"):
                with (
                    self.subTest(phase=phase),
                    self.assertRaises(module.lib.RecipeError),
                ):
                    module.run(context, phase)
            context.snapshot.assert_not_called()

    def test_changed_binary_cannot_pass_restoration(self):
        module = load_module(
            "sorage_adoption_test", RECIPES_ROOT / "sorage_adoption.py"
        )
        context = mock.MagicMock()
        context.inputs = {"candidate": {"git_sha": "a" * 40}}
        context.snapshot.return_value = []
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "prepare.json").write_text(
                json.dumps(
                    {
                        "candidate_sha": "a" * 40,
                        "inventory": {},
                        "tools": {"binary_sha256": "before"},
                    }
                )
            )
            (root / "candidate.json").write_text(
                json.dumps(self.candidate_capture(module))
            )
            with (
                mock.patch.object(module.lib, "verify_guest_identity"),
                mock.patch.object(module.lib, "verify_sealed_inputs"),
                mock.patch.object(module.lib, "guard"),
                mock.patch.object(module.lib, "results_directory", return_value=root),
                mock.patch.object(
                    module, "observe", return_value={"binary_sha256": "changed"}
                ),
                mock.patch.object(
                    module.lib, "postcondition_violations", return_value=[]
                ),
                mock.patch.object(module.lib, "finish") as finish,
            ):
                with self.assertRaises(module.lib.RecipeError):
                    module.run(context, "consumer-cleanup")
                finish.assert_not_called()
                self.assertFalse((root / "consumer-cleanup.json").exists())
                failures = list(root.glob("consumer-cleanup-*.json"))
                self.assertEqual(len(failures), 1)
                self.assertTrue(json.loads(failures[0].read_text())["violations"])


class PodwayArchiveMaterializationTest(unittest.TestCase):
    def setUp(self):
        import podway_upgrade

        self.module = podway_upgrade
        self.root = Path(tempfile.mkdtemp(prefix="vm-podway-archive-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.payload = self.root / "dependencies/podway-0.2.19"
        self.payload.mkdir(parents=True)
        self.binary = b"official candidate fixture"
        self.release = {
            "payload_root": "dependencies/podway-0.2.19",
            "binary_sha256": hashlib.sha256(self.binary).hexdigest(),
        }

    def archive(self, *, kind=tarfile.REGTYPE, duplicate=False):
        path = self.payload / "archive.tar.gz"
        with tarfile.open(path, "w:gz") as package:
            for _ in range(2 if duplicate else 1):
                member = tarfile.TarInfo(
                    "podway-0.2.19-aarch64-apple-darwin/bin/podway"
                )
                member.type = kind
                member.mode = 0o755
                if kind == tarfile.REGTYPE:
                    member.size = len(self.binary)
                    package.addfile(member, io.BytesIO(self.binary))
                else:
                    member.linkname = "../../../outside"
                    package.addfile(member)
        self.release["archive_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        return path

    def test_extracts_pinned_binary_and_reuses_it_without_writes(self):
        self.archive()
        path = self.module.materialize_candidate_binary(self.root, self.release)
        self.assertEqual(path.read_bytes(), self.binary)
        self.assertEqual(path.stat().st_mode & 0o777, 0o755)
        stamp = path.stat().st_mtime_ns
        self.assertEqual(
            self.module.materialize_candidate_binary(self.root, self.release), path
        )
        self.assertEqual(path.stat().st_mtime_ns, stamp)

    def test_refuses_changed_archive_before_creating_binary(self):
        self.archive().write_bytes(b"changed")
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertFalse((self.payload / "bin").exists())

    def test_refuses_wrong_extracted_hash_before_creating_binary(self):
        self.archive()
        self.release["binary_sha256"] = "0" * 64
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertFalse((self.payload / "bin").exists())

    def test_preserves_an_existing_mismatched_binary(self):
        self.archive()
        path = self.payload / "bin/podway"
        path.parent.mkdir()
        path.write_bytes(b"existing")
        path.chmod(0o755)
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertEqual(path.read_bytes(), b"existing")

    def test_refuses_link_and_duplicate_archive_members(self):
        for kind, duplicate in (
            (tarfile.SYMTYPE, False),
            (tarfile.LNKTYPE, False),
            (tarfile.REGTYPE, True),
        ):
            with self.subTest(kind=kind, duplicate=duplicate):
                self.archive(kind=kind, duplicate=duplicate)
                with self.assertRaises(self.module.lib.RecipeError):
                    self.module.materialize_candidate_binary(self.root, self.release)
                self.assertFalse((self.payload / "bin").exists())

    def test_refuses_escaped_destination_and_symlinked_parent(self):
        self.archive()
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(
                self.root, {**self.release, "payload_root": "../outside"}
            )
        outside = self.root / "outside"
        outside.mkdir()
        (self.payload / "bin").symlink_to(outside, target_is_directory=True)
        with self.assertRaises(self.module.lib.RecipeError):
            self.module.materialize_candidate_binary(self.root, self.release)
        self.assertEqual(list(outside.iterdir()), [])


if __name__ == "__main__":
    unittest.main()


@pytest.fixture
def epic_role_procedures_fixture(tmp_path, monkeypatch):
    from types import SimpleNamespace

    import epic_role_procedures as recipe

    root = tmp_path.resolve()
    content = (REPOSITORY / recipe.MANIFEST).read_text()
    candidate = {"git_sha": "a" * 40, "dirty_harness_snapshot": False}
    context = SimpleNamespace(
        root=root,
        checkout=root / "checkout",
        inputs={
            "candidate": candidate,
            "prior": {"version": "v0.1.23"},
            "podway_upgrade": {
                "version": "v0.2.19",
                "source_commit": "fixture-source",
                "contract_manifest_digest": "fixture-contract",
            },
        },
        dev_version="v0.1.23-dev.fixture",
        home=root / "home",
        job={"job_id": "fixture-job", "lease_generation": "fixture-lease"},
        profile_digest=lambda name: "fixture-profile",
        inventory_entries=list,
    )
    manifest = context.checkout / recipe.MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text(content)
    monkeypatch.setattr(recipe.lib, "guard", lambda _: None)
    monkeypatch.setattr(recipe.lib, "verify_sealed_inputs", lambda _: None)
    binary = context.home / ".local/bin/podway"
    binary.parent.mkdir(parents=True)
    prior, upgraded = b"fixture CLI v0.2.17", b"fixture CLI v0.2.19"
    binary.write_bytes(prior)
    binary.chmod(0o755)
    monkeypatch.setenv("AQUARIUM_GUEST_PODWAY", str(binary))
    skill = context.home / ".agents/skills/use-podway/SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_bytes(b"fixture paired skill v0.2.17")
    profile_validator = Path("tests/vm/profiles/validate_profiles.py")
    (context.checkout / profile_validator).parent.mkdir(parents=True)
    shutil.copyfile(
        REPOSITORY / profile_validator, context.checkout / profile_validator
    )

    def profile(version, data):
        return {
            "components": [
                {
                    "name": "podway",
                    "version": version,
                    "executable_sha256": "sha256:" + hashlib.sha256(data).hexdigest(),
                },
                {
                    "name": "use-podway",
                    "skill_tree": {
                        "sha256": recipe.lib.skill_tree_digest(
                            context.checkout, skill.parent
                        )
                    },
                },
            ]
        }

    authoring = context.home / ".agents/skills/create-podway-procedure/SKILL.md"
    authoring.parent.mkdir()
    authoring.write_bytes(b"synthetic stable and candidate authoring skill")
    stable = profile("v0.2.17", prior)
    skill.write_bytes(b"fixture paired skill v0.2.19")
    candidate_profile = profile("v0.2.19", upgraded)
    candidate_profile["components"].append(
        {
            "name": "create-podway-procedure",
            "skill_tree": {
                "sha256": recipe.lib.skill_tree_digest(
                    context.checkout, authoring.parent
                )
            },
        }
    )
    context.inputs["podway_upgrade"]["paired_skill_tree_sha256"] = {
        row["name"]: row["skill_tree"]["sha256"]
        for row in candidate_profile["components"]
        if "skill_tree" in row
    }
    skill.write_bytes(b"fixture paired skill v0.2.17")
    context.profile = {
        "stable": stable,
        "podway-candidate": candidate_profile,
    }.__getitem__
    context.installed_version = "0.1.23"
    context.established_plugin_version = lambda: context.installed_version
    tool_argv = []

    def native_fixture(argv, **kwargs):
        if argv == ["git", "show", f"{candidate['git_sha']}:{recipe.MANIFEST}"]:
            assert kwargs["cwd"] == context.checkout
            return SimpleNamespace(returncode=0, stdout=content)
        tool_argv.append(argv)
        if argv == [
            str(binary),
            "--contract-generation",
            "2",
            "--json",
            "version",
            "--identity",
        ]:
            assert binary.read_bytes() in {prior, upgraded}
            result = (
                {"version": "v0.2.17"}
                if binary.read_bytes() == prior
                else {"version": "v0.2.19", **context.inputs["podway_upgrade"]}
            )
        else:
            pytest.fail(f"Unexpected command: {argv}")
        return SimpleNamespace(
            returncode=0,
            stdout=json.dumps(
                {
                    "schema": "podway.output/v4",
                    "request_id": f"fixture-request-{len(tool_argv)}",
                    "result": {"schema": "podway.version-result/v2", **result},
                }
            ),
        )

    monkeypatch.setattr(recipe.lib, "run", native_fixture)
    return recipe, context, manifest, binary, skill, tool_argv


def test_epic_role_procedures_scenario_preparation(epic_role_procedures_fixture):
    recipe, context, manifest, _, _, tool_argv = epic_role_procedures_fixture
    root = context.root
    content = manifest.read_text()
    candidate = context.inputs["candidate"]
    assert recipe.run(context, "prepare") == 0
    assert recipe.run(context, "prepare") == 0
    result = root / "results" / recipe.SUITE
    prepared = json.loads((result / "prepared.json").read_bytes())
    assert prepared["candidate"] == candidate
    assert len(tool_argv) == 1
    assert prepared["fixture_sha256"] == hashlib.sha256(content.encode()).hexdigest()
    assert not (result / "result.json").exists()
    released = Path(prepared["fixture_paths"]["released"])
    successor = Path(prepared["fixture_paths"]["generation_2"])
    assert (released / "list.html").is_file()
    assert released != successor and not successor.exists()
    with pytest.raises(recipe.lib.RecipeError, match="Missing or foreign original"):
        recipe.run(context, "stage-evidence")
    manifest.write_text(content + "\n")
    with pytest.raises(
        recipe.lib.RecipeError, match="differs from the sealed candidate"
    ):
        recipe.run(context, "prepare")


def test_epic_role_procedures_rejects_foreign_case_evidence(tmp_path):
    import epic_role_procedures as recipe

    root = tmp_path.resolve()
    relative = f"results/{recipe.SUITE}/originals/native.json"
    path = root / relative
    path.parent.mkdir(parents=True)
    path.write_text('{"command":"session.observe"}\n')
    ref = {
        "path": relative,
        "bytes": path.stat().st_size,
        "sha256": recipe.lib.sha256_file(path),
    }
    receipt = {
        "outcome": "pass",
        "observations": {"exact": {"status": "pass", "evidence": [ref]}},
    }
    recipe.verify_case(root, receipt, ["exact"])
    path.write_text('{"command":"outcome.lookup"}\n')
    with pytest.raises(recipe.lib.RecipeError, match="differs from its pin"):
        recipe.verify_case(root, receipt, ["exact"])


@pytest.mark.parametrize(
    ("fault", "cleanup", "outcome"),
    [
        ("none", "verified", "pass"),
        ("failed-case", "verified", "fail"),
        ("unobserved-case", "verified", "incomplete"),
        ("dispatch-before-cleanup", "verified", "pass"),
        ("dispatch-after-cleanup", "verified", "pass"),
        ("receipt-before-cleanup", "verified", "pass"),
        ("stage-before-cleanup", "verified", "pass"),
        ("receipt-after-cleanup", "verified", "pass"),
        ("stage-after-cleanup", "verified", "pass"),
        ("candidate-binary-left", "unverified", "fail"),
        ("candidate-skill-left", "unverified", "fail"),
    ],
)
def test_epic_role_procedures_collects_originals_and_checks_restoration(
    epic_role_procedures_fixture, monkeypatch, capsys, fault, cleanup, outcome
):
    recipe, context, manifest, binary, skill, tool_argv = epic_role_procedures_fixture
    assert recipe.run(context, "prepare") == 0
    results = context.root / "results" / recipe.SUITE
    prepared = json.loads((results / "prepared.json").read_bytes())
    binding = {
        key: prepared[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_sha256",
            "profile_sha256",
            "fixture_paths",
        )
    }
    originals = results / "originals"
    originals.mkdir()
    expected = {}

    def write_original(name, data):
        path = originals / name
        path.write_bytes(data)
        relative = path.relative_to(context.root).as_posix()
        expected[relative] = data
        return {
            "path": relative,
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    def receipt(case, checks, *, failed=False):
        native_id = f"fixture-native-{case}"
        evidence = write_original(f"{case}.log", f"{native_id}\n".encode())
        states = {
            check: {"status": "fail" if failed else "pass", "evidence": [evidence]}
            for check in checks
        }
        row = {
            **binding,
            "case": case,
            "native_receipt_id": native_id,
            "outcome": "fail" if failed else "pass",
            "observations": states,
        }
        write_original(f"{case}.json", (json.dumps(row, indent=4) + "\n").encode())

    def refuse_capture(case, problem):
        import guest_main

        harness = context.root / "harness"
        harness.mkdir()
        (harness / "inputs.json").write_text(
            json.dumps({"schema": recipe.lib.INPUTS_SCHEMA, **context.inputs})
        )
        with monkeypatch.context() as patch:
            patch.chdir(harness)
            patch.setenv("HAEPARI_PARENT_CONTEXT", "[{}]")
            patch.setattr(guest_main, "Context", lambda: context)
            patch.setattr(
                sys,
                "argv",
                [
                    "guest_main.py",
                    "--suite",
                    recipe.SUITE,
                    "--phase",
                    "capture",
                    "--fixture",
                    case,
                ],
            )
            assert guest_main.main() == 1

        diagnostic = json.loads(capsys.readouterr().out)
        assert diagnostic["schema"] == recipe.lib.RESULT_SCHEMA
        assert diagnostic["suite"] == recipe.SUITE
        assert diagnostic["outcome"] == "fail"
        assert diagnostic["consumer_cleanup"] == "unverified"
        assert diagnostic["candidate"] == binding["candidate"]
        assert diagnostic["problem"] == problem

    receipt("released-baseline", ["released-retained-and-opt-out"])
    assert recipe.run(context, "released-baseline") == 0
    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.19")
    skill.write_bytes(b"fixture paired skill v0.2.19")
    assert recipe.run(context, "candidate") == 0
    if fault == "dispatch-before-cleanup":
        case = recipe.CASE_IDS[0]
        refuse_capture(case, f"Missing or foreign original receipt: {case}.json")
    for case, checks in json.loads(manifest.read_bytes())["cases"].items():
        if fault == "unobserved-case" and case == recipe.CASE_IDS[0]:
            continue
        receipt(
            case, checks, failed=fault == "failed-case" and case == recipe.CASE_IDS[0]
        )
        assert recipe.run(context, "capture", case) == 0

    if fault == "none":
        for limit, value in (
            ("MAX_ORIGINAL_FILES", 1),
            ("MAX_ORIGINAL_BYTES", max(map(len, expected.values()))),
        ):
            with monkeypatch.context() as m:
                m.setattr(recipe, limit, value)
                with pytest.raises(recipe.lib.RecipeError, match="suite export bounds"):
                    recipe.run(context, "stage-evidence")
                assert not (results / "originals.tar").exists()
                assert not (results / "stage-evidence.json").exists()

    assert recipe.run(context, "stage-evidence") == 0
    assert recipe.run(context, "stage-evidence") == 0
    registry = json.loads((REPOSITORY / "tests/vm/host_suites.json").read_bytes())
    declared = registry["suites"][recipe.SUITE]["required_outputs"]
    with tarfile.open(
        context.root
        / next(path for path in declared if path.endswith("/originals.tar")),
        "r:",
    ) as handle:
        assert {row.name for row in handle} == set(expected)
        for name, data in expected.items():
            with handle.extractfile(name) as content:
                assert content.read() == data
    manifest_path = context.root / next(
        path for path in declared if path.endswith("/originals.manifest.json")
    )
    export = json.loads(manifest_path.read_bytes())
    assert {row["path"]: row["sha256"] for row in export["members"]} == {
        name: hashlib.sha256(data).hexdigest() for name, data in expected.items()
    }

    if fault != "candidate-binary-left":
        binary.write_bytes(b"fixture CLI v0.2.17")
    if fault != "candidate-skill-left":
        skill.write_bytes(b"fixture paired skill v0.2.17")
    target = results / f"{recipe.CASE_IDS[0]}.json"

    def substitute_receipt():
        original = target.read_bytes()
        replacement = json.loads(original)
        replacement["native_receipt_id"] = "substituted-fixture-receipt"
        target.write_text(json.dumps(replacement))
        return original

    def substitute_stage():
        path = results / "stage-evidence.json"
        original = path.read_bytes()
        stage = json.loads(original)
        stage["cases"][recipe.CASE_IDS[0]]["sha256"] = recipe.lib.sha256_file(target)
        path.write_text(json.dumps(stage))
        return path, original

    if fault in {"receipt-before-cleanup", "stage-before-cleanup"}:
        intact = substitute_receipt()
        changed_stage = substitute_stage() if fault == "stage-before-cleanup" else None
        with pytest.raises(
            recipe.lib.RecipeError,
            match="differs from its archived original"
            if changed_stage
            else "differs from its pin",
        ):
            recipe.run(context, "consumer-cleanup")
        assert not (results / "result.json").exists()
        target.write_bytes(intact)
        if changed_stage:
            path, original = changed_stage
            path.write_bytes(original)

    assert recipe.run(context, "consumer-cleanup") == recipe.lib.OUTCOME_EXITS[outcome]
    result = json.loads((results / "result.json").read_bytes())
    actual_cleanup = json.loads((results / "consumer-cleanup.json").read_bytes())
    assert result["outcome"] == outcome
    assert actual_cleanup["consumer_cleanup"] == cleanup
    assert len(tool_argv) == (3 if cleanup == "verified" else 2)
    if cleanup == "verified":
        assert (
            actual_cleanup["podway_tools"]["identity"]["result"]["version"] == "v0.2.17"
        )
    else:
        expected_problem = (
            "installed Podway differs"
            if fault == "candidate-binary-left"
            else "installed use-podway tree differs"
        )
        assert expected_problem in actual_cleanup["violations"][0]
    assert all((context.root / name).is_file() for name in declared)
    if fault == "unobserved-case":
        staged = json.loads((results / "stage-evidence.json").read_bytes())
        marker = json.loads(target.read_bytes())
        assert marker == {
            **binding,
            "case": recipe.CASE_IDS[0],
            "outcome": "unobserved",
        }
        assert staged["cases"][recipe.CASE_IDS[0]] == {
            "outcome": "unobserved",
            "sha256": recipe.lib.sha256_file(target),
        }
        raw_receipt = f"results/{recipe.SUITE}/originals/{target.name}"
        assert raw_receipt not in export["required"]

    if fault == "dispatch-after-cleanup":
        outputs = [context.root / name for name in declared]
        before = {path: path.read_bytes() for path in outputs}
        refuse_capture("unknown-case", "Select one declared Epic Handler manual case")
        assert [
            path.name for path, data in before.items() if path.read_bytes() != data
        ] == []

    if fault in {"receipt-after-cleanup", "stage-after-cleanup"}:
        substitute_receipt()
        if fault == "stage-after-cleanup":
            substitute_stage()

    # Model native collection of Workload.RequiredOutputs, then use the actual
    # host export verifier. No fixture terminal result has native authority.
    if cleanup == "verified":
        monkeypatch.syspath_prepend(str(REPOSITORY / "tests/vm"))
        wrapper = load_module(
            "epic_role_fixture_host_wrapper", REPOSITORY / "tests/vm/host_wrapper.py"
        )
        destination = context.root / f"export-{recipe.SUITE}"
        artifacts, listed = [], []
        for relative in declared:
            source = context.root / relative
            delivered = destination / "artifacts" / relative
            delivered.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(source, delivered)
            pin = {
                "size_bytes": source.stat().st_size,
                "sha256": recipe.lib.sha256_file(source),
            }
            artifacts.append({"path": relative, **pin})
            listed.append({"path": f"artifacts/{relative}", **pin})
        log = b"offline fixture export\n"
        (destination / "output.log").write_bytes(log)
        log_entry = {
            "path": "output.log",
            "size_bytes": len(log),
            "sha256": hashlib.sha256(log).hexdigest(),
        }
        listed.append(log_entry)
        job_id = context.job["job_id"]
        terminal = {
            "schema": "haepari.result/v2",
            "job_id": job_id,
            "artifacts": artifacts,
            "logs": [log_entry],
            "final_verdict": outcome.upper(),
            "workload_outcome": "inconclusive" if outcome == "incomplete" else outcome,
            "evidence_completeness": "partial"
            if outcome == "incomplete"
            else "complete",
            "cleanup_outcome": "verified",
        }
        if outcome == "incomplete":
            terminal["evidence_gaps"] = [
                {
                    "path": registry["suites"][recipe.SUITE]["manual"][
                        "scenario_document"
                    ],
                    "reason": "manual_observation_unobserved",
                }
            ]
        (destination / "result.json").write_text(json.dumps(terminal))
        (destination / "manifest.json").write_text(
            json.dumps(
                {
                    "schema": "haepari.artifact-manifest/v1",
                    "job_id": job_id,
                    "result": terminal,
                    "files": listed,
                }
            )
        )
        raw_spec = json.dumps(
            {
                "resource_id": "fixture-resource",
                "workload": {"required_outputs": declared},
            }
        ).encode()
        (context.root / "spec.json").write_bytes(raw_spec)
        entry = {
            "job_id": job_id,
            "suite": recipe.SUITE,
            "spec": "spec.json",
            "spec_sha256": hashlib.sha256(raw_spec).hexdigest(),
        }
        sealed = binding["candidate"]
        record = {
            "jobs": [entry],
            "installation_binding": {"candidate_git_sha": sealed["git_sha"]},
        }
        substituted = fault in {"receipt-after-cleanup", "stage-after-cleanup"}
        verified = wrapper._verify_export(
            destination, entry, declared, sealed, terminal
        )
        assert verified == (None if substituted else (False, result))

        def export_fixture(*args, **kwargs):
            assert substituted and args[1:4] == ("export", job_id, "--to")
            shutil.copytree(destination, args[4])
            return 0, {"ok": True}

        monkeypatch.setattr(wrapper, "invoke", export_fixture)
        verdict = terminal["final_verdict"]
        settled = wrapper.settle_suite_result(
            "offline-fixture",
            context.root,
            record,
            entry,
            verdict,
            wrapper.VERDICT_EXITS[verdict],
            terminal,
        )
        assert settled == (
            ("ACCEPTANCE-BLOCKED", 3)
            if substituted
            else (verdict, wrapper.VERDICT_EXITS[verdict])
        )
        assert entry["observation"]["consumer_cleanup"] == (
            "unverified" if substituted else "verified"
        )
        if substituted:
            return
        if outcome == "incomplete":
            assert entry["observation"]["evidence_gaps"] == terminal["evidence_gaps"]
            assert (
                destination / "artifacts" / target.relative_to(context.root)
            ).read_bytes() == target.read_bytes()
        (destination / "artifacts" / f"results/{recipe.SUITE}/originals.tar").unlink()
        assert (
            wrapper._verify_export(
                destination, entry, declared, binding["candidate"], terminal
            )
            is None
        )


@pytest.mark.parametrize(
    "version, allowed", [("herdr 0.9.2", False), ("herdr 0.9.3", True)]
)
def test_task211_squad_channel_herdr_floor(monkeypatch, version, allowed):
    from types import SimpleNamespace

    import squad_channel

    monkeypatch.setattr(squad_channel.shutil, "which", lambda _: "/fixture/bin/herdr")
    monkeypatch.setattr(
        squad_channel.lib,
        "run",
        lambda *args, **kwargs: SimpleNamespace(stdout=version, returncode=0),
    )
    if allowed:
        assert squad_channel.observe_herdr()["version"] == "0.9.3"
    else:
        with pytest.raises(squad_channel.lib.RecipeError, match="Herdr v0.9.3"):
            squad_channel.observe_herdr()


def test_task244_squad_channel_candidate_requires_sorage_v016_and_three_skills(
    tmp_path, monkeypatch
):
    from types import SimpleNamespace

    import guest_main
    import podway_upgrade
    import sorage_adoption
    import squad_channel

    home = tmp_path / "home"
    root = tmp_path / "job"
    bundle = root / "artifact/plugins/aquarium"
    installed = home / ".codex/plugins/cache/root-kernel/aquarium/0.1.24"
    for directory in (bundle, installed):
        directory.mkdir(parents=True)
        (directory / "plugin.json").write_text("{}")

    binary = tmp_path / "sorage"
    binary.write_text("sorage v0.1.6")
    skills_root = home / ".agents/skills"
    for name in sorage_adoption.RELEASE_SKILL_TREE_SHA256S:
        (skills_root / name).mkdir(parents=True)

    context = SimpleNamespace(
        home=home,
        root=root,
        checkout=tmp_path,
        marketplace="root-kernel",
        dev_version="v0.1.24",
        inputs={"prior": {"version": "v0.1.23"}},
        established_plugin_version=lambda: "0.1.24",
    )

    monkeypatch.setattr(
        guest_main,
        "skill_identity_document",
        lambda *args, **kwargs: {
            "skill_trees": {
                "installed-plugin-skills": {"match": True, "sha256": "a" * 64}
            }
        },
    )
    monkeypatch.setattr(podway_upgrade, "restoration_state", lambda _: "candidate")
    monkeypatch.setattr(
        squad_channel,
        "observe_herdr",
        lambda: {"executable": "/fixture/bin/herdr", "version": "0.9.3"},
    )
    monkeypatch.setattr(sorage_adoption.shutil, "which", lambda _: str(binary))
    monkeypatch.setattr(
        sorage_adoption.lib, "sha256_file", lambda _: sorage_adoption.RELEASE_SHA256
    )
    monkeypatch.setattr(
        sorage_adoption.lib,
        "skill_tree_digest",
        lambda _checkout, path: sorage_adoption.RELEASE_SKILL_TREE_SHA256S[path.name],
    )
    sorage_version = {"value": "v0.1.6"}
    monkeypatch.setattr(
        sorage_adoption.lib,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout=json.dumps({"name": "sorage", "version": sorage_version["value"]}),
        ),
    )

    env = squad_channel.observe_environment(context, "candidate")
    assert env["sorage"]["version"] == "v0.1.6"
    assert (
        env["sorage"]["skill_tree_sha256s"]
        == sorage_adoption.RELEASE_SKILL_TREE_SHA256S
    )

    # Missing Exchange skill must fail closed in squad-channel via shared observe_installation().
    (skills_root / "start-exchange").rmdir()
    with pytest.raises(squad_channel.lib.RecipeError, match="start-exchange"):
        squad_channel.observe_environment(context, "candidate")
    (skills_root / "start-exchange").mkdir()

    # Prior Sorage version must fail closed with the v0.1.6 floor message.
    for old_version in ("v0.1.4", "v0.1.5"):
        sorage_version["value"] = old_version
        with pytest.raises(squad_channel.lib.RecipeError, match="Sorage v0.1.6"):
            squad_channel.observe_environment(context, "candidate")


def test_task211_squad_channel_shares_original_case_validation(tmp_path):
    import epic_role_procedures as recipe

    suite = "squad-channel"
    scope = tmp_path / "results" / suite
    originals = scope / "originals"
    originals.mkdir(parents=True)
    path = originals / "native.txt"
    path.write_bytes(b"original")
    receipt = {
        "outcome": "pass",
        "observations": {
            "native": {
                "status": "pass",
                "evidence": [
                    {
                        "path": path.relative_to(tmp_path).as_posix(),
                        "bytes": 8,
                        "sha256": hashlib.sha256(b"original").hexdigest(),
                    }
                ],
            }
        },
    }
    assert recipe.verify_case(tmp_path, receipt, ["native"], suite=suite)
    with pytest.raises(recipe.lib.RecipeError, match="this Job"):
        recipe.verify_case(tmp_path, receipt, ["native"])
    path.write_bytes(b"tampered")
    with pytest.raises(recipe.lib.RecipeError, match="differs from its pin"):
        recipe.verify_case(tmp_path, receipt, ["native"], suite=suite)
    receipt["observations"]["native"] = {"status": "unobserved", "evidence": []}
    with pytest.raises(recipe.lib.RecipeError):
        recipe.verify_case(tmp_path, receipt, ["native"], suite=suite)
    receipt["outcome"] = "incomplete"
    assert recipe.verify_case(tmp_path, receipt, ["native"], suite=suite) == {}


def test_task211_squad_channel_guest_keeps_case_and_final_receipt(
    epic_role_procedures_fixture, monkeypatch, capsys
):
    import guest_main
    import squad_channel

    recipe, context, _, _, _, _ = epic_role_procedures_fixture
    harness = context.root / "harness"
    harness.mkdir()
    (harness / "inputs.json").write_text(
        json.dumps({"schema": recipe.lib.INPUTS_SCHEMA, **context.inputs})
    )
    final = context.root / "results" / squad_channel.SUITE / "result.json"
    final.parent.mkdir(parents=True)
    final.write_bytes(b"frozen-result")
    calls = []

    def refuse(current, phase, case):
        calls.append((current, phase, case))
        raise recipe.lib.RecipeError("case evidence missing", "incomplete")

    monkeypatch.chdir(harness)
    monkeypatch.setenv("HAEPARI_PARENT_CONTEXT", "[{}]")
    monkeypatch.setattr(guest_main, "Context", lambda: context)
    monkeypatch.setattr(squad_channel, "run", refuse)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "guest_main.py",
            "--suite",
            "squad-channel",
            "--phase",
            "capture",
            "--fixture",
            "resume-review-evidence",
        ],
    )
    assert guest_main.main() == recipe.lib.OUTCOME_EXITS["incomplete"]
    assert calls == [(context, "capture", "resume-review-evidence")]
    assert final.read_bytes() == b"frozen-result"
    assert json.loads(capsys.readouterr().out)["problem"] == "case evidence missing"


def test_task211_squad_channel_collects_same_job_and_requires_restoration(
    epic_role_procedures_fixture,
    monkeypatch,
):
    import squad_channel

    recipe, context, _, binary, skill, _ = epic_role_procedures_fixture
    manifest = json.loads(
        (REPOSITORY / "tests/vm/fixtures/squad-channel/cases.json").read_bytes()
    )
    monkeypatch.setattr(
        recipe,
        "load_cases",
        lambda *args, **kwargs: (manifest, "verified-fixture-digest"),
    )
    monkeypatch.setattr(recipe, "seed_squad_fixture", recipe.seed)

    def environment(current, phase):
        return {
            "aquarium": {
                "version": current.established_plugin_version(),
                "registration": "released" if phase != "candidate" else "candidate",
            }
        }

    monkeypatch.setattr(squad_channel, "observe_environment", environment)
    assert squad_channel.run(context, "prepare") == 0
    results = context.root / "results" / "squad-channel"
    prepared = json.loads((results / "prepared.json").read_bytes())
    binding = {
        key: prepared[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    paths = binding["fixture_paths"]
    assert Path(paths["released"]).is_dir()
    assert not Path(paths["generation_2"]).exists()
    originals = results / "originals"
    originals.mkdir()
    evidence = originals / "native.txt"
    evidence.write_bytes(b"original")
    pin = {
        "path": evidence.relative_to(context.root).as_posix(),
        "bytes": 8,
        "sha256": hashlib.sha256(b"original").hexdigest(),
    }

    def publish(name, checks, *, case=None):
        recipe.publish(
            originals / f"{name}.json",
            {
                **binding,
                **({"case": case} if case else {}),
                "outcome": "pass",
                "observations": {
                    key: {"status": "pass", "evidence": [pin]} for key in checks
                },
            },
        )

    publish("released-baseline", ["released-retained-and-opt-out"])
    assert squad_channel.run(context, "released-baseline") == 0
    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.19")
    skill.write_bytes(b"fixture paired skill v0.2.19")
    assert squad_channel.run(context, "candidate") == 0
    assert Path(paths["generation_2"]).is_dir()
    case = "resume-review-evidence"
    publish(case, manifest["cases"][case], case=case)
    assert squad_channel.run(context, "capture", case) == 0
    assert squad_channel.run(context, "stage-evidence") == 0
    assert (results / "originals.tar").is_file()
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    context.installed_version = "0.1.23"
    assert (
        squad_channel.run(context, "consumer-cleanup")
        == recipe.lib.OUTCOME_EXITS["incomplete"]
    )
    result = json.loads((results / "result.json").read_bytes())
    assert (result["outcome"], result["consumer_cleanup"]) == ("incomplete", "verified")


def test_squad_channel_same_job_resumes_git_seed_after_init_and_before_receipt(
    epic_role_procedures_fixture, monkeypatch
):
    import squad_channel

    recipe, context, _, binary, skill, _ = epic_role_procedures_fixture
    manifest = json.loads(
        (REPOSITORY / "tests/vm/fixtures/squad-channel/cases.json").read_bytes()
    )
    monkeypatch.setattr(
        recipe, "load_cases", lambda *args, **kwargs: (manifest, "fixture")
    )
    monkeypatch.setattr(
        squad_channel,
        "observe_environment",
        lambda *_: {"aquarium": {"identity": "sealed"}},
    )
    original_run = recipe.lib.run

    def run(argv, **kwargs):
        if argv[0] == "git":
            return subprocess.run(
                argv, text=True, capture_output=True, check=False, **kwargs
            )
        return original_run(argv, **kwargs)

    monkeypatch.setattr(recipe.lib, "run", run)
    suite_root = context.root / "fixtures" / "squad-channel"
    released, gen2 = suite_root / "released", suite_root / "gen2"
    released.mkdir(parents=True)
    subprocess.run(
        ["git", "init", "--initial-branch=main"],
        cwd=released,
        check=True,
        capture_output=True,
    )
    assert squad_channel.run(context, "prepare") == 0
    assert squad_channel.run(context, "prepare") == 0

    results = context.root / "results" / "squad-channel"
    prepared = json.loads((results / "prepared.json").read_bytes())
    binding = {
        key: prepared[key]
        for key in (
            "job",
            "candidate",
            "fixture",
            "fixture_paths",
            "fixture_sha256",
            "profile_sha256",
        )
    }
    recipe.publish(results / "released-baseline.json", binding)
    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.19")
    skill.write_bytes(b"fixture paired skill v0.2.19")
    gen2.mkdir()
    subprocess.run(
        ["git", "init", "--initial-branch=main"],
        cwd=gen2,
        check=True,
        capture_output=True,
    )
    publish = recipe.publish

    def interrupted(path, body):
        if path.name == "candidate.json":
            raise OSError("interrupted before candidate receipt")
        publish(path, body)

    with monkeypatch.context() as patch:
        patch.setattr(recipe, "publish", interrupted)
        with pytest.raises(OSError, match="interrupted"):
            squad_channel.run(context, "candidate")
    assert squad_channel.run(context, "candidate") == 0
    assert squad_channel.run(context, "candidate") == 0
    for fixture in (released, gen2):
        assert run(["git", "status", "--porcelain"], cwd=fixture).stdout == ""
        assert (
            run(["git", "rev-list", "--count", "HEAD"], cwd=fixture).stdout.strip()
            == "1"
        )
        assert (fixture / "docs/roadmap/README.md").read_text() == manifest["fixture"][
            "docs/roadmap/README.md"
        ]


@pytest.fixture
def t232_runtime_guest(epic_role_procedures_fixture, monkeypatch):
    import guest_main
    import herdr_runtimes as recipe
    import squad_channel

    existing, context, _, binary, skill, calls = epic_role_procedures_fixture
    lib = existing.lib
    context.inputs["podway_upgrade"]["contract_generation"] = 2
    context.marketplace = "fixture"
    context.job["lease_generation"] = "1"
    results = context.root / "results" / recipe.SUITE
    work = results.with_name(recipe.WORK)
    fixture = context.root / "fixtures" / recipe.SUITE
    observed = [
        {
            "installation_scope": "user-global",
            "relative_path": "sentinel",
            "sha256": "f" * 64,
        }
    ]

    def snapshot(suite, phase, profile):
        inventory = lib.write_inventory(
            work / f"inventory-{phase}.json",
            phase,
            observed,
            context.profile_digest(profile),
            "f" * 64,
        )
        lib.record_inventory(suite, phase, inventory)
        return inventory["entries"]

    context.snapshot = snapshot
    monkeypatch.setattr(lib, "RECORDED_INVENTORIES", {})
    monkeypatch.setattr(lib, "verify_guest_identity", dict)
    monkeypatch.setattr(lib, "load_inputs", lambda: context.inputs)
    monkeypatch.setattr(
        lib, "results_directory", lambda suite: results.with_name(suite)
    )
    monkeypatch.setattr(
        squad_channel,
        "verify_installed_payload",
        lambda bundle, installed: "same-payload",
    )
    monkeypatch.setattr(
        recipe,
        "seed_fixtures",
        lambda current, path: existing.seed(
            path, {"review/list.html": "review", "squad/checks.json": "{}"}
        ),
    )
    monkeypatch.setattr(
        guest_main,
        "skill_identity_document",
        lambda *args, **kwargs: {
            "comparisons": {"all_passed": True},
            "effective_configuration": {"marketplaces": {}, "installed_plugin": {}},
            "scopes": [{"scope": "codex-rules", "entries": []}],
        },
    )
    monkeypatch.setattr(guest_main, "Context", lambda: context)
    monkeypatch.setenv("HAEPARI_PARENT_CONTEXT", "[{}]")
    monkeypatch.setattr(
        sys, "argv", ["guest_main.py", "--suite", recipe.SUITE, "--phase", "prepare"]
    )
    assert guest_main.main() == 0
    assert (fixture / "review/list.html").is_file()
    assert len(calls) == 1 and calls[0][0] == str(binary)
    assert recipe.run(context, "prepare") == 0 and len(calls) == 1

    context.installed_version = context.dev_version.removeprefix("v")
    binary.write_bytes(b"fixture CLI v0.2.19")
    skill.write_bytes(b"fixture paired skill v0.2.19")
    assert recipe.run(context, "candidate") == 0
    return recipe, context, results, work, binary, skill, calls, lib


def test_t232_herdr_runtimes_same_job_capture_restore_and_stage(
    t232_runtime_guest, monkeypatch, capsys
):
    recipe, context, results, work, binary, skill, calls, lib = t232_runtime_guest
    registry = json.loads((REPOSITORY / "tests/vm/host_suites.json").read_text())[
        "suites"
    ]
    assert (
        tuple(registry[recipe.SUITE]["manual"]["required_scenarios"]) == recipe.CASE_IDS
    )
    assert set(registry[recipe.SUITE]["required_outputs"]) == {
        f"results/{recipe.SUITE}/{name}" for name in recipe.OUTPUTS
    }

    binding = recipe.document(work / "binding.json")
    case = "caller-refusal"
    with pytest.raises(lib.RecipeError, match="declared Herdr runtime case"):
        recipe.run(context, "capture", "unknown")
    with pytest.raises(lib.RecipeError, match="caller-refusal"):
        recipe.run(context, "capture", case)

    def observation(case, *, outcome="pass", foreign=False):
        relative = f"originals/{case}/original.txt"
        path = work / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("original runtime report")
        recipe.publish(
            work / "observations" / f"{case}.json",
            {
                **binding,
                "case": case,
                "outcome": outcome,
                "files": [relative],
                **(
                    {"reason": "Interactive caller unavailable"}
                    if outcome == "unverified"
                    else {}
                ),
                **({"profile_sha256": "foreign"} if foreign else {}),
            },
        )

    observation(case, foreign=True)
    with pytest.raises(lib.RecipeError, match="another Job, candidate or profile"):
        recipe.run(context, "capture", case)
    observation(case, outcome="unverified")
    assert recipe.run(context, "capture", case) == 0
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    partial = recipe.document(results / recipe.STAGE)
    original = recipe.digest(results / recipe.ARCHIVE)
    assert partial["evidence_sha256"][recipe.ARCHIVE] == original
    assert case in partial["gaps"]
    assert "guest restoration unverified" in partial["gaps"]
    assert (results / recipe.ARCHIVE).is_file()

    checkpoint = {path.name: path.read_bytes() for path in results.iterdir()}

    def assert_previous_checkpoint():
        assert {
            path.name: path.read_bytes() for path in results.iterdir()
        } == checkpoint
        prior_result = recipe.document(results / "result.json")
        assert prior_result["evidence_sha256"] == {
            name: recipe.digest(results / name)
            for name in checkpoint
            if name != "result.json"
        }
        assert recipe.case_outcomes(
            recipe.document(results / recipe.INDEX),
            binding,
            recipe.archive_members(
                results / recipe.ARCHIVE, recipe.document(results / recipe.MANIFEST)
            ),
        ) == {case: "unverified"}

    original_file = work / "originals" / case / "original.txt"
    original_file.write_text("drift")
    with pytest.raises(lib.RecipeError, match="differs from its capture pin"):
        recipe.run(context, "stage-evidence")
    assert_previous_checkpoint()

    original_file.write_text("original runtime report")
    observation(case)
    assert recipe.run(context, "capture", case) == 0
    assert_previous_checkpoint()

    def interrupted_exchange(draft, published):
        assert published == results
        new = recipe.document(draft / "result.json")
        assert new["evidence_sha256"] == {
            path.name: recipe.digest(path)
            for path in draft.iterdir()
            if path.name != "result.json"
        }
        assert (
            recipe.document(draft / recipe.INDEX)["cases"][case][-1]["outcome"]
            == "pass"
        )
        assert_previous_checkpoint()
        raise OSError("interrupted checkpoint exchange")

    with monkeypatch.context() as patch:
        patch.setattr(recipe, "commit_checkpoint", interrupted_exchange)
        with pytest.raises(lib.RecipeError, match="interrupted checkpoint exchange"):
            recipe.run(context, "stage-evidence")
    assert_previous_checkpoint()

    for name in recipe.CASE_IDS:
        if name != "restoration":
            observation(name)
            assert recipe.run(context, "capture", name) == 0

    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    assert recipe.run(context, "consumer-cleanup") == 0
    receipt = (work / "consumer-result.json").read_bytes()
    assert_previous_checkpoint()
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    observation("restoration")
    assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "stage-evidence") == 0
    assert recipe.run(context, "consumer-cleanup") == 0
    final = recipe.document(results / "result.json")
    assert final["outcome"] == "pass"
    assert final["consumer_cleanup"] == "verified"
    assert final["evidence_sha256"][recipe.STAGE] == recipe.digest(
        results / recipe.STAGE
    )
    assert set(recipe.document(results / recipe.STAGE)["evidence_sha256"]) == set(
        recipe.OUTPUTS
    ) - {recipe.STAGE, "result.json"}
    assert (results / "consumer-result.json").read_bytes() == receipt
    assert (
        recipe.document(results / recipe.STAGE)["attempts"][0]["outcome"]
        == "incomplete"
    )
    assert len(calls) == 3
    assert json.loads(capsys.readouterr().out.splitlines()[-1]) == final


@pytest.mark.parametrize("capture_first", [True, False])
def test_t232_herdr_runtimes_stages_recorded_restoration_failure(
    t232_runtime_guest, capture_first, monkeypatch
):
    import tarfile

    import guest_main

    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    skill_identity = guest_main.skill_identity_document

    def drifted_configuration(*args, **kwargs):
        evidence = skill_identity(*args, **kwargs)
        evidence["effective_configuration"]["installed_plugin"]["fixture"] = False
        return evidence

    monkeypatch.setattr(guest_main, "skill_identity_document", drifted_configuration)
    violation = "effective configuration, native registration or Codex rules differ from the baseline"
    reason = f"consumer restoration failed: {violation}"
    with pytest.raises(lib.RecipeError, match=reason):
        recipe.run(context, "consumer-cleanup")
    assert not (work / "consumer-cleanup.json").exists()
    inventory = work / "inventories.json"
    [failure] = recipe.document(inventory)["failed_cleanup_observations"]
    assert failure["violations"] == [violation]
    original = inventory.read_bytes()

    if capture_first:
        assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["fail"]
    assert recipe.run(context, "capture", "restoration") == 0
    result = recipe.document(results / "result.json")
    assert (result["outcome"], result["consumer_cleanup"]) == ("fail", "unverified")
    stage = recipe.document(results / recipe.STAGE)
    assert stage["case_gaps"] == {"restoration": reason}
    assert "guest restoration unverified" not in stage["gaps"]
    index = recipe.document(results / recipe.INDEX)
    [capture] = index["cases"]["restoration"]
    assert recipe.document(work / recipe.INDEX) == index
    assert (capture["outcome"], capture["reason"]) == ("fail", reason)
    [member] = capture["originals"]
    with (
        tarfile.open(results / recipe.ARCHIVE) as archive,
        archive.extractfile(member) as staged,
    ):
        assert staged.read() == original
    assert inventory.read_bytes() == original


@pytest.mark.parametrize("retry", [False, True], ids=["capture", "retry-after-repair"])
def test_t232_herdr_runtimes_captures_codex_cache_observations(
    t232_runtime_guest, monkeypatch, retry
):
    import tarfile

    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    snapshot = context.snapshot
    path = ".codex/plugins/cache/other-market/plugin/1/SKILL.md"

    def cache_drift(suite, phase, profile):
        snapshot(suite, phase, profile)
        target = work / f"inventory-{phase}.json"
        inventory = recipe.document(target)
        inventory["entries"].append(
            {
                "installation_scope": "codex-plugin-cache",
                "relative_path": path,
                "sha256": "a" * 64,
                "executable": False,
            }
        )
        recipe.publish(target, inventory)
        return inventory["entries"]

    with monkeypatch.context() as patch:
        patch.setattr(context, "snapshot", cache_drift)
        with pytest.raises(
            lib.RecipeError, match="inventory differs from its released baseline"
        ):
            recipe.run(context, "consumer-cleanup")
    receipt = work / "consumer-cleanup.json"
    [violation] = recipe.document(receipt)["codex_owned_cache_observations"]
    assert (
        violation == f"leftover outside declared end state: codex-plugin-cache:{path}"
    )
    assert not recipe.document(work / "inventories.json").get(
        "failed_cleanup_observations"
    )
    assert not (work / "consumer-result.json").exists()

    if retry:
        rejected = receipt.read_bytes()
        assert recipe.run(context, "consumer-cleanup") == 0
        refreshed = recipe.document(receipt)
        assert refreshed["codex_owned_cache_observations"] == []
        baseline = recipe.document(work / "prepared.json")["inventory"]
        assert (
            recipe.document(work / "inventory-post_cleanup.json")["entries"] == baseline
        )
        [failure] = recipe.document(work / recipe.INDEX)["cases"]["restoration"]
        assert failure["outcome"] == "fail" and violation in failure["reason"]
        [backup] = failure["originals"]
        assert (work / backup).read_bytes() == rejected

        member = "originals/restoration/cache-retry.txt"
        (work / member).write_text(
            "Operator verified cleanup after clearing cache drift.\n"
        )
        recipe.publish(
            work / "observations/restoration.json",
            {
                **recipe.document(work / "binding.json"),
                "case": "restoration",
                "outcome": "pass",
                "files": [member],
            },
        )
        assert recipe.run(context, "capture", "restoration") == 0
        assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
        previous, latest = recipe.document(results / recipe.INDEX)["cases"][
            "restoration"
        ]
        assert previous == failure and latest["outcome"] == "pass"
        with (
            tarfile.open(results / recipe.ARCHIVE) as archive,
            archive.extractfile(backup) as staged,
        ):
            assert staged.read() == rejected
        return

    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["fail"]
    assert recipe.run(context, "capture", "restoration") == 0
    [capture] = recipe.document(results / recipe.INDEX)["cases"]["restoration"]
    assert recipe.document(work / recipe.INDEX)["cases"]["restoration"] == [capture]
    assert capture["outcome"] == "fail"
    assert capture["reason"] == f"consumer restoration failed: {violation}"
    [member] = capture["originals"]
    with (
        tarfile.open(results / recipe.ARCHIVE) as archive,
        archive.extractfile(member) as staged,
    ):
        assert staged.read() == receipt.read_bytes()


def test_t232_herdr_runtimes_records_operator_observation_after_cleanup_retry(
    t232_runtime_guest, monkeypatch
):
    import guest_main

    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    skill_identity = guest_main.skill_identity_document

    def drifted_configuration(*args, **kwargs):
        evidence = skill_identity(*args, **kwargs)
        evidence["effective_configuration"]["installed_plugin"]["fixture"] = False
        return evidence

    with monkeypatch.context() as patch:
        patch.setattr(guest_main, "skill_identity_document", drifted_configuration)
        with pytest.raises(lib.RecipeError, match="consumer restoration failed"):
            recipe.run(context, "consumer-cleanup")
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["fail"]
    [failure] = recipe.document(results / recipe.INDEX)["cases"]["restoration"]
    assert failure["outcome"] == "fail"

    assert recipe.run(context, "consumer-cleanup") == 0
    assert recipe.document(work / recipe.RECOVERED_INVENTORY)[
        "failed_cleanup_observations"
    ]
    member = "originals/restoration/operator-retry.txt"
    original = work / member
    original.write_text("Operator verified the restored guest after retry.\n")
    recipe.publish(
        work / "observations/restoration.json",
        {
            **recipe.document(work / "binding.json"),
            "case": "restoration",
            "outcome": "pass",
            "files": [member],
        },
    )
    assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "capture", "restoration") == 0
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    previous, latest = recipe.document(results / recipe.INDEX)["cases"]["restoration"]
    assert previous == failure
    assert latest["outcome"] == "pass"
    assert latest["originals"][member]["sha256"] == recipe.digest(original)
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"


def test_herdr_restoration_needs_only_original_baseline_after_partial_install(
    t232_runtime_guest,
):
    recipe, context, results, work, binary, skill, _, lib = t232_runtime_guest
    (work / "candidate.json").unlink()
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    assert recipe.run(context, "consumer-cleanup") == 0
    assert (
        recipe.document(work / "consumer-cleanup.json")["candidate_verification"]
        == "unobserved"
    )
    assert recipe.restoration_verified(
        work,
        recipe.document(work / "binding.json"),
        inventory_name=recipe.RECOVERED_INVENTORY,
    )
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"
    assert not (work / "candidate.json").exists()
    stage = recipe.document(results / recipe.STAGE)
    assert [attempt["outcome"] for attempt in stage["attempts"]] == ["incomplete"]
    assert "guest restoration unverified" not in stage["gaps"]
    assert "candidate.json" not in stage["evidence_sha256"]


def test_t232_herdr_runtimes_cleanup_retries_without_aggregate_result(
    t232_runtime_guest, monkeypatch
):
    recipe, context, results, work, binary, skill, calls, lib = t232_runtime_guest
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    checkpoint = (results / "result.json").read_bytes()
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")

    malformed_aggregate = b'{ "inventories": '

    def interrupted_finish(*args, **kwargs):
        (work / "inventories.json").write_bytes(malformed_aggregate)
        raise OSError("interrupted before aggregate result")

    with monkeypatch.context() as patch:
        patch.setattr(lib, "finish", interrupted_finish)
        with pytest.raises(
            lib.RecipeError, match="interrupted before aggregate result"
        ):
            recipe.run(context, "consumer-cleanup")
    cleanup = work / "consumer-cleanup.json"
    original = cleanup.read_bytes()
    assert (work / "inventory-post_cleanup.json").is_file()
    assert not (work / "result.json").exists()
    assert not (work / "consumer-result.json").exists()

    foreign = recipe.document(cleanup)
    foreign["skills"]["herdr_runtime_binding"]["job"]["job_id"] = (
        "other-job-on-same-candidate"
    )
    recipe.publish(cleanup, foreign)
    with pytest.raises(lib.RecipeError, match="another Job, candidate or profile"):
        recipe.run(context, "consumer-cleanup")
    assert not (work / "consumer-result.json").exists()
    cleanup.write_bytes(original)
    inventory = work / "inventory-post_cleanup.json"
    original_inventory = inventory.read_bytes()
    foreign_inventory = recipe.document(inventory)
    foreign_inventory["herdr_runtime_binding"]["job"]["lease_generation"] = "2"
    recipe.publish(inventory, foreign_inventory)
    with pytest.raises(lib.RecipeError, match="another Job, candidate or profile"):
        recipe.run(context, "consumer-cleanup")
    assert not (work / "consumer-result.json").exists()
    inventory.write_bytes(original_inventory)
    assert recipe.run(context, "consumer-cleanup") == 0
    assert cleanup.read_bytes() == original
    assert recipe.restoration_verified(
        work,
        recipe.document(work / "binding.json"),
        inventory_name=recipe.RECOVERED_INVENTORY,
    )
    assert (work / "inventories.json").read_bytes() == malformed_aggregate
    assert len(calls) == 3
    assert (results / "result.json").read_bytes() == checkpoint
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"


@pytest.mark.parametrize(
    "partial",
    [
        b'{"phase": "consumer-cleanup", "inventory": [',
        b'{"phase": "consumer-cleanup"}',
    ],
)
def test_t232_herdr_runtimes_retries_partial_cleanup_receipt(
    t232_runtime_guest, monkeypatch, partial
):
    import podway_upgrade

    recipe, context, results, work, binary, skill, calls, lib = t232_runtime_guest
    context.installed_version = "0.1.23"
    binary.write_bytes(b"fixture CLI v0.2.17")
    skill.write_bytes(b"fixture paired skill v0.2.17")
    cleanup = work / "consumer-cleanup.json"
    cleanup.write_bytes(partial)
    write_document = lib.write_document

    def interrupted_write(path, value):
        if path == cleanup.with_suffix(".json.pending"):
            assert not cleanup.exists()
            path.write_bytes(b'{"phase":')
            raise OSError("interrupted receipt write")
        return write_document(path, value)

    with monkeypatch.context() as patch:
        patch.setattr(lib, "write_document", interrupted_write)
        with pytest.raises(lib.RecipeError, match="interrupted receipt write"):
            recipe.run(context, "consumer-cleanup")
    assert podway_upgrade.lib is lib
    assert not cleanup.exists()
    assert not (work / "consumer-result.json").exists()
    [preserved] = work.glob("consumer-cleanup.json.*.partial")
    assert preserved.read_bytes() == partial
    assert recipe.run(context, "consumer-cleanup") == 0
    binding = recipe.document(work / "binding.json")
    assert recipe.document(cleanup)["skills"]["herdr_runtime_binding"] == binding
    assert recipe.restoration_verified(
        work, binding, inventory_name=recipe.RECOVERED_INVENTORY
    )
    assert preserved.read_bytes() == partial
    assert len(calls) == 4
    assert recipe.run(context, "stage-evidence") == lib.OUTCOME_EXITS["incomplete"]
    assert recipe.document(results / "result.json")["consumer_cleanup"] == "verified"


def test_squad_channel_payload_ignores_extra_cache_metadata_and_refuses_changed_files(
    tmp_path,
):
    import squad_channel

    bundle, installed = tmp_path / "sealed", tmp_path / "cache"
    bundle.mkdir()
    installed.mkdir()
    (bundle / "plugin.json").write_text("sealed")
    selected = installed / "plugin.json"
    selected.write_text("sealed")
    (installed / "cache-metadata.json").write_text("unrelated")
    fingerprint = squad_channel.verify_installed_payload(bundle, installed)
    assert fingerprint == squad_channel.lib.inventory_tree_sha256_from_directory(bundle)
    selected.write_text("changed")
    with pytest.raises(squad_channel.lib.RecipeError, match="differs from its seal"):
        squad_channel.verify_installed_payload(bundle, installed)
    selected.unlink()
    with pytest.raises(squad_channel.lib.RecipeError, match="unsafe or missing"):
        squad_channel.verify_installed_payload(bundle, installed)
