from __future__ import annotations

import hashlib
import io
import json
import os
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest import mock

REPOSITORY = Path(__file__).resolve().parents[2]
WRAPPER_PATH = REPOSITORY / "tests/vm/host_wrapper.py"
EXPORT_SKELETON_PATH = (
    REPOSITORY
    / "tests/unit/fixtures/vm_host/haepari-v0.1.0-export-manifest-skeleton.json"
)
INSPECT_SKELETON_PATH = (
    REPOSITORY
    / "tests/unit/fixtures/vm_host/haepari-v0.1.0-inspect-queued-skeleton.json"
)


def inspect_envelope(job_revision: int) -> dict:
    """A real-shaped queued-Job inspect envelope: data.receipt."""
    return envelope(
        "inspect",
        {
            "receipt": {
                "admission": {
                    "admitted_at": "2026-10-24T00:00:00Z",
                    "environment_profile_digest": "a" * 64,
                    "environment_profile_id": "synthetic-profile",
                    "input_digest": "b" * 64,
                    "object_id": "c" * 64,
                    "request_key": "rk-synthetic",
                    "resource_config_revision": 1,
                    "resource_id": "synthetic-resource",
                    "sequence": 1,
                    "submitted_digest": "d" * 64,
                },
                "capacity_delta": 1,
                "event_cursor": 0,
                "global_occupancy": 1,
                "job_id": "job-synthetic-1",
                "job_revision": job_revision,
                "job_state": "queued",
                "lease_generation": 1,
                "resource_availability": "available",
                "resource_availability_revision": 1,
                "resource_config_revision": 1,
                "resource_id": "synthetic-resource",
                "resource_occupancy": 1,
                "slot": 0,
            }
        },
    )


def export_manifest_skeleton(value):
    """The committed real-manifest skeleton: dict → the same keys
    recursively, non-empty list → the skeleton of element 0, empty list →
    [], scalar → its Python type name."""
    if isinstance(value, dict):
        return {key: export_manifest_skeleton(item) for key, item in value.items()}
    if isinstance(value, list):
        return [export_manifest_skeleton(value[0])] if value else []
    return type(value).__name__


GUEST_CONTEXT = {
    "schema": "aquarium.vm-guest-context/v1",
    "expected_guest_uuid": "11111111-2222-3333-4444-555555555555",
    "guest_home": "/Users/synthetic",
    "guest_path": "/Users/synthetic/.local/bin:/usr/bin:/bin",
    "guest_python": "/Users/synthetic/.local/bin/python3.14",
    "guest_host": "agy",
    "guest_agy": "/Users/synthetic/.local/bin/agy",
    "guest_claude": "/Users/synthetic/.local/bin/claude",
    "guest_codex": "/Users/synthetic/.local/bin/codex",
    "guest_zcode": "/Users/synthetic/.local/bin/zcode",
    "guest_podway": "/Users/synthetic/.local/bin/podway",
    "guest_marketplace_name": "synthetic-market",
}

FAKE_CLI = """#!/usr/bin/env python3
import json
import os
import sys

arguments = sys.argv[1:]
state = os.environ["FAKE_HAEPARI_STATE"]
run_dir = os.environ.get("AQUARIUM_VM_RUN_DIR", "")
entry = {"argv": arguments}
if arguments[:2] == ["submit", "--spec"]:
    entry["spec_exists"] = os.path.isfile(arguments[2])
    entry["run_json_exists"] = os.path.isfile(os.path.join(run_dir, "run.json"))
with open(os.path.join(state, "log.jsonl"), "a") as stream:
    stream.write(json.dumps(entry) + "\\n")
defaults = {
    "doctor": {
        "schema": "haepari.envelope/v1", "operation": "doctor", "ok": True,
        "data": {"schema": "haepari.doctor/v1", "installation_id": "local-synthetic",
                 "ready": True, "gaps": []},
    },
    "events-heartbeat": [
        {
            "schema": "haepari.observer/v1",
            "type": "page",
            "job_id": "job-synthetic-1",
            "events": {
                "events": [],
                "current_cursor": 4,
                "next_cursor": 4,
                "snapshot": {
                    "job_id": "job-synthetic-1",
                    "job_revision": 6,
                    "job_state": "running",
                },
                "more": False,
            },
            "cursor": 4,
        },
    ],
    "events-awaiting": [
        {
            "schema": "haepari.observer/v1",
            "type": "page",
            "job_id": "job-synthetic-1",
            "events": {
                "events": [],
                "current_cursor": 9,
                "next_cursor": 9,
                "snapshot": {
                    "job_id": "job-synthetic-1",
                    "job_revision": 6,
                    "job_state": "awaiting_manual",
                    "result_status": "available",
                },
                "more": False,
            },
            "cursor": 9,
        },
    ],
    "events-finished": [
        {
            "schema": "haepari.observer/v1",
            "type": "page",
            "job_id": "job-synthetic-1",
            "events": {
                "events": [],
                "current_cursor": 9,
                "next_cursor": 9,
                "snapshot": {
                    "job_id": "job-synthetic-1",
                    "job_revision": 6,
                    "job_state": "finished",
                    "result_status": "available",
                },
                "more": False,
            },
            "cursor": 9,
        },
        {
            "schema": "haepari.observer/v1",
            "type": "end",
            "job_id": "job-synthetic-1",
            "reason": "finished",
            "cursor": 9,
        },
    ],
    "jobs": {
        "schema": "haepari.envelope/v1", "operation": "jobs-list", "ok": True,
        "data": {"jobs": [], "more": False},
    },
    "resources": {
        "schema": "haepari.envelope/v1", "operation": "resources-list", "ok": True,
        "data": {"resources": [{"resource_id": "synthetic-resource", "occupancy": 0}],
                 "more": False},
    },
}
if "events" not in defaults:
    defaults["events"] = defaults["events-finished"]

queue = sorted(name for name in os.listdir(state) if name.startswith("response-"))
selected = None
for name in queue:
    with open(os.path.join(state, name)) as handle:
        scripted = json.load(handle)
    if scripted.get("match", arguments[0]) == arguments[0]:
        selected = (name, scripted)
        break
terminal = None
if selected is not None:
    os.unlink(os.path.join(state, selected[0]))
    payload = selected[1]["stdout"]
    if isinstance(payload, dict) and "__stream__" in payload:
        stream_name = payload["__stream__"]
        for record in defaults[stream_name]:
            print(json.dumps(record), flush=True)
        import time as _time
        while True:
            _time.sleep(0.2)
            print(
                json.dumps(
                    {
                        "schema": "haepari.observer/v1",
                        "type": "heartbeat",
                        "job_id": "job-synthetic-1",
                        "cursor": 9,
                    }
                ),
                flush=True,
            )
    if arguments[0] == "wait" and isinstance(payload, dict) and payload.get("ok"):
        terminal = payload
    else:
        for record in payload if isinstance(payload, list) else [payload]:
            print(json.dumps(record))
        raise SystemExit(selected[1]["exit"])
if terminal is not None or (arguments[0] == "export" and "--to" in arguments):
    import hashlib
    destination = None if terminal is not None else arguments[arguments.index("--to") + 1]
    if destination:
        os.makedirs(os.path.join(destination, "artifacts"), exist_ok=True)
    record_path = os.path.join(run_dir, "run.json")
    suites = []
    if os.path.isfile(record_path):
        record = json.load(open(record_path))
        suites = [entry["suite"] for entry in record.get("jobs", [])]
    files = []
    result_artifacts = []
    consumer = os.environ.get("FAKE_EXPORT_CONSUMER", "verified")
    if os.environ.get("FAKE_EXPORT_CONSUMER_LIST"):
        # Fixture-side fault: a malformed claim value in the suite result.
        consumer = []
    elif os.environ.get("FAKE_EXPORT_CONSUMER_DICT"):
        consumer = {}
    incomplete = os.environ.get("FAKE_EXPORT_INCOMPLETE")
    binding = record.get("installation_binding", {}) if record else {}
    candidate = {
        "git_sha": binding.get("candidate_git_sha"),
        "development_version": binding.get("development_version"),
        "artifact_tree_sha256": binding.get("artifact_tree_sha256"),
    }
    mismatch = os.environ.get("FAKE_EXPORT_CANDIDATE_MISMATCH")
    missing_artifact = os.environ.get("FAKE_EXPORT_MISSING_ARTIFACT")
    digest_drift = os.environ.get("FAKE_EXPORT_DIGEST_DRIFT")
    disagree = os.environ.get("FAKE_EXPORT_DISAGREE")
    bad_prefix = os.environ.get("FAKE_EXPORT_BAD_PREFIX")
    symlinked = os.environ.get("FAKE_EXPORT_SYMLINK")
    result_mismatch = os.environ.get("FAKE_EXPORT_RESULT_JOB_MISMATCH")
    guest_log_gap = os.environ.get("FAKE_EXPORT_GUEST_LOG_GAP")
    for index, suite in enumerate(suites):
        spec_path = os.path.join(run_dir, f"spec-{index}.json")
        spec = json.load(open(spec_path)) if os.path.isfile(spec_path) else {}
        outputs = spec.get("workload", {}).get("required_outputs", [])
        if incomplete is not None and index == 0 and len(outputs) > 1:
            outputs = outputs[:-1]
        for position, relative in enumerate(outputs):
            if relative.endswith("result.json"):
                carried = dict(candidate)
                if mismatch:
                    carried["git_sha"] = "0" * 40
                content = json.dumps(
                    {
                        "suite": suite,
                        "consumer_cleanup": consumer,
                        "candidate": carried,
                    }
                )
            else:
                content = json.dumps({"synthetic": relative})
            if destination:
                export_path = os.path.join(destination, "artifacts", relative)
                os.makedirs(os.path.dirname(export_path), exist_ok=True)
                open(export_path, "w").write(content)
            digest = hashlib.sha256(content.encode()).hexdigest()
            size_bytes = len(content.encode())
            first = not position and not index
            files.append(
                {
                    "path": "artifacts/" + relative,
                    "sha256": "0" * 64 if digest_drift and first else digest,
                    "size_bytes": size_bytes,
                }
            )
            if not (missing_artifact and first):
                result_artifacts.append(
                    {
                        "path": relative,
                        "size_bytes": size_bytes + 1 if disagree and first else size_bytes,
                        "sha256": digest,
                    }
                )
            if destination and symlinked and first:
                os.unlink(export_path)
                os.symlink("output.log", export_path)
    log = "synthetic workload log\\n"
    log_digest = hashlib.sha256(log.encode()).hexdigest()
    log_size = len(log.encode())
    if not guest_log_gap:
        if destination:
            open(os.path.join(destination, "output.log"), "w").write(log)
        files.append(
            {"path": "output.log", "sha256": log_digest, "size_bytes": log_size}
        )
    if destination and bad_prefix:
        body = "flatly exported file\\n"
        open(os.path.join(destination, "flat-output.txt"), "w").write(body)
        files.append(
            {
                "path": "flat-output.txt",
                "sha256": hashlib.sha256(body.encode()).hexdigest(),
                "size_bytes": len(body.encode()),
            }
        )
    result = {
        "schema": "haepari.result/v2",
        "job_id": "job-someone-else" if result_mismatch else arguments[1],
        "job_state": "finished",
        "final_verdict": "PASS",
        "workload_outcome": "pass",
        "cleanup_outcome": "verified",
        "evidence_completeness": "complete",
        "resource_availability": "available",
        "resource_id": "synthetic-resource",
        "lease_generation": 1,
        "native_exit_code": 0,
        "resource_revision": 1,
        "artifacts": result_artifacts,
        "logs": [
            {"path": "output.log", "sha256": log_digest, "size_bytes": log_size}
        ],
        "timings": {
            "admitted_at": "2026-10-24T00:00:00Z",
            "reserved_at": "2026-10-24T00:00:00Z",
            "adapter_steps": [{"step": "ssh-ready", "duration_millis": 1}],
            "phases": [
                {
                    "phase": "run",
                    "started_at": "2026-10-24T00:00:00Z",
                    "ended_at": "2026-10-24T00:00:01Z",
                }
            ],
        },
    }
    if guest_log_gap:
        result["evidence_completeness"] = "partial"
        if guest_log_gap != "undeclared":
            result["evidence_gaps"] = [{"path": "output.log", "reason": "guest_log_uncollected"}]
    if terminal is not None:
        result.update(terminal["data"])
        terminal["data"] = result
        with open(os.path.join(state, "terminal-" + arguments[1] + ".json"), "w") as stream:
            json.dump(result, stream)
        print(json.dumps(terminal))
        raise SystemExit(selected[1]["exit"])
    saved_terminal = os.path.join(state, "terminal-" + arguments[1] + ".json")
    if os.path.isfile(saved_terminal):
        result = json.load(open(saved_terminal))
    if os.environ.get("FAKE_EXPORT_CHANGED_VERDICT"):
        result["final_verdict"] = "PASS"
    open(os.path.join(destination, "result.json"), "w").write(json.dumps(result))
    manifest = {
        "schema": "haepari.artifact-manifest/v1",
        "job_id": arguments[1],
        "result": result,
        "files": files,
        "supplementary": [],
    }
    open(os.path.join(destination, "manifest.json"), "w").write(
        json.dumps(manifest))
    print(json.dumps({"schema": "haepari.envelope/v1", "operation": "export",
                      "ok": True, "data": {"destination": destination}}))
    raise SystemExit(0)
default = defaults.get(arguments[0])
if default is not None:
    import sys as _sys
    import time as _time
    if (
        arguments[0] == "events"
        and "--follow" in arguments
        and os.environ.get("FAKE_RESISTANT_GRANDCHILD")
    ):
        # A grandchild that ignores SIGTERM and inherits stdout; only the
        # always-SIGKILL escalation with an unreaped leader can end it.
        import signal as _signal
        import subprocess as _sp

        ready = os.path.join(run_dir, "resistant-grandchild.ready")
        resistant = _sp.Popen(
            [
                _sys.executable,
                "-c",
                "import os, signal, time"
                + chr(10)
                + "signal.signal(signal.SIGTERM, signal.SIG_IGN)"
                + chr(10)
                + "open(r'"
                + ready
                + "', 'w').close()"
                + chr(10)
                + "while True: time.sleep(0.2)",
            ],
            stdout=_sys.stdout,
            stderr=_sys.stderr,
        )
        with open(os.path.join(run_dir, "resistant-grandchild.pid"), "w") as pidf:
            pidf.write(str(resistant.pid))
        # Do not report readiness before the SIG_IGN handler is installed,
        # so teardown signals always land after it.
        import time as _rtime

        for _ in range(50):
            if os.path.exists(ready):
                break
            _rtime.sleep(0.1)
        print(
            json.dumps(
                {
                    "schema": "haepari.observer/v1",
                    "type": "page",
                    "job_id": "job-synthetic-1",
                    "events": {
                        "events": [],
                        "current_cursor": 8,
                        "next_cursor": 8,
                        "snapshot": {
                            "job_id": "job-synthetic-1",
                            "job_revision": 6,
                            "job_state": "awaiting_manual",
                        },
                        "more": False,
                    },
                    "cursor": 8,
                }
            ),
            flush=True,
        )
        while True:
            _time.sleep(0.2)
    if (
        arguments[0] == "events"
        and "--follow" in arguments
        and os.environ.get("FAKE_GRANDCHILD_STREAM")
    ):
        # Spawn a grandchild that inherits stdout and keeps it open after
        # this process exits; only a group-wide teardown closes the pipe.
        import subprocess as _sp

        _sp.Popen(
            [_sys.executable, "-c", "import time" + chr(10) + "while True: time.sleep(0.2)"],
            stdout=_sys.stdout,
            stderr=_sys.stderr,
        )
        print(
            json.dumps(
                {
                    "schema": "haepari.observer/v1",
                    "type": "page",
                    "job_id": "job-synthetic-1",
                    "events": {
                        "events": [],
                        "current_cursor": 8,
                        "next_cursor": 8,
                        "snapshot": {
                            "job_id": "job-synthetic-1",
                            "job_revision": 6,
                            "job_state": "awaiting_manual",
                        },
                        "more": False,
                    },
                    "cursor": 8,
                }
            ),
            flush=True,
        )
        while True:
            _time.sleep(0.2)
    if (
        arguments[0] == "events"
        and "--follow" in arguments
        and os.environ.get("FAKE_EOF_STREAM")
    ):
        # Close stdout, then stay alive: EOF without process exit.
        import os as _os
        import time as _eof_time

        _os.close(1)
        while True:
            _eof_time.sleep(0.2)
    if arguments[0] == "events" and "--follow" in arguments:
        if os.environ.get("FAKE_SILENT_STREAM"):
            # A truly silent open stream: emit nothing, ever.
            import time as _silent_time

            while True:
                _silent_time.sleep(0.2)
    for record in default if isinstance(default, list) else [default]:
        print(json.dumps(record), flush=True)
    if arguments[0] == "events" and "--follow" in arguments:
        if default is defaults.get("events-awaiting"):
            while True:
                _time.sleep(0.2)
                print(
                    json.dumps(
                        {
                            "schema": "haepari.observer/v1",
                            "type": "heartbeat",
                            "job_id": "job-synthetic-1",
                            "cursor": 9,
                        }
                    ),
                    flush=True,
                )
    raise SystemExit(0)
print(json.dumps({"schema": "haepari.envelope/v1", "operation": "fallback", "ok": False,
                  "error": {"code": "INVALID_REQUEST", "message": "no scripted response",
                            "retry": "none"}}))
raise SystemExit(2)
"""


def envelope(operation: str, data: dict) -> dict:
    return {
        "schema": "haepari.envelope/v1",
        "operation": operation,
        "ok": True,
        "data": data,
    }


def error_envelope(code: str, retry: str = "none") -> dict:
    return {
        "schema": "haepari.envelope/v1",
        "operation": "error",
        "ok": False,
        "error": {"code": code, "message": code, "retry": retry},
    }


class HostWrapperTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.work = Path(tempfile.mkdtemp(prefix="vm-host-wrapper-")).resolve()
        cls.addClassCleanup(shutil.rmtree, cls.work, True)
        cls.fake = cls.work / "fake-haepari"
        cls.fake.write_text(FAKE_CLI)
        cls.fake.chmod(0o755)
        cls.context = cls.work / "guest-context.json"
        cls.context.write_text(json.dumps(GUEST_CONTEXT))
        cls.git_sha = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=REPOSITORY,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
        cls.artifact = cls.work / "artifact/marketplace"
        plugin = cls.artifact / "plugins/aquarium/.codex-plugin"
        plugin.mkdir(parents=True)
        (plugin / "plugin.json").write_text(
            json.dumps({"version": f"0.1.21-dev.{cls.git_sha[:12]}"}, indent=2) + "\n"
        )
        (cls.artifact / ".agents/plugins").mkdir(parents=True)
        (cls.artifact / ".agents/plugins/marketplace.json").write_text(
            '{"name": "synthetic-market"}\n'
        )
        agy_prebuilt = cls.artifact.parent / "host-artifacts/agy/plugin"
        shutil.copytree(cls.artifact / "plugins/aquarium", agy_prebuilt)
        (agy_prebuilt / ".antigravity-plugin").mkdir(parents=True, exist_ok=True)
        (agy_prebuilt / ".antigravity-plugin/plugin.json").write_text(
            json.dumps(
                {"name": "aquarium", "version": f"0.1.21-dev.{cls.git_sha[:12]}"},
                indent=2,
            )
            + "\n"
        )
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "vm_host_wrapper_candidate_artifact",
            REPOSITORY / "tests/vm/candidate_artifact.py",
        )
        assert spec is not None and spec.loader is not None
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        cls.manifest = {
            "schema": "aquarium-dev-artifact-manifest/v1",
            "git_sha": cls.git_sha,
            "development_version": f"v0.1.21-dev.{cls.git_sha[:12]}",
            "artifact_path": "marketplace",
            "host_artifacts": {
                "agy": {
                    "schema": "aquarium-dev-artifact-manifest/v1",
                    "git_sha": cls.git_sha,
                    "development_version": f"v0.1.21-dev.{cls.git_sha[:12]}",
                    "artifact_kind": "agy-plugin",
                    "artifact_path": "plugin",
                    "sha256": builder.artifact_digest(agy_prebuilt),
                }
            },
        }
        cls.manifest_path = cls.work / "artifact-manifest.json"
        cls.manifest_path.write_text(json.dumps(cls.manifest))

    def scenario(self, name: str) -> tuple[Path, Path]:
        run_dir = Path(tempfile.mkdtemp(prefix=f"run-{name}-", dir=str(self.work)))
        run_dir.chmod(0o700)
        state = Path(tempfile.mkdtemp(prefix=f"state-{name}-", dir=str(self.work)))
        return run_dir, state

    def respond(
        self, state: Path, exit_code: int, stdout: dict, match: str | None = None
    ) -> None:
        index = len(list(state.glob("response-*")))
        (state / f"response-{index:03d}.json").write_text(
            json.dumps(
                {"exit": exit_code, "stdout": stdout, "match": match or "scripted"}
            )
        )

    def invoke_wrapper(
        self,
        run_dir: Path,
        state: Path,
        *,
        suite_declarations: Path | None = None,
        **overrides,
    ) -> subprocess.CompletedProcess:
        environment = {
            **os.environ,
            "HAEPARI": str(self.fake),
            "HAEPARI_HOME": str(self.work / "controller"),
            "FAKE_HAEPARI_STATE": str(state),
            "AQUARIUM_VM_RESOURCE": "synthetic-resource",
            "AQUARIUM_VM_MODE": "auto",
            "AQUARIUM_VM_SUITE": "install",
            "AQUARIUM_VM_RUN_DIR": str(run_dir),
            "AQUARIUM_VM_GUEST_CONTEXT": str(self.context),
            "AQUARIUM_VM_ARTIFACT_DIR": str(self.artifact),
            "AQUARIUM_VM_ARTIFACT_MANIFEST": str(self.manifest_path),
            "AQUARIUM_VM_WAIT_TIMEOUT": "1",
            "AQUARIUM_VM_WAIT_ROUNDS": "2",
            "AQUARIUM_VM_FIXTURE_REQUIREMENTS": "",
            "AQUARIUM_VM_PODWAY_RELEASE": "",
            "AQUARIUM_VM_CANDIDATE_SHA": "",
            "AQUARIUM_VM_QUEUE_SECONDS": "",
            "AQUARIUM_VM_PROBE": "",
            "AQUARIUM_VM_CANCEL": "",
        }
        environment.pop("HAEPARI_PARENT_CONTEXT", None)
        environment.update({key: str(value) for key, value in overrides.items()})
        command = [sys.executable, "-B", str(WRAPPER_PATH)]
        if suite_declarations is not None:
            # Isolate generic queue behavior from release-input provisioning.
            command = [
                sys.executable,
                "-B",
                "-c",
                (
                    "import sys; from pathlib import Path; "
                    f"sys.path.insert(0, {str(WRAPPER_PATH.parent)!r}); "
                    "import host_bundle, host_wrapper; "
                    "load_suites = host_bundle.load_suites; "
                    f"host_bundle.load_suites = lambda: load_suites(Path({str(suite_declarations)!r})); "
                    "sys.exit(host_wrapper.main())"
                ),
            ]
        return subprocess.run(
            command,
            capture_output=True,
            text=True,
            env=environment,
            timeout=600,
            check=False,
        )

    def doctor_ok(self, state: Path, ready: bool = True, exit_code: int = 0) -> None:
        self.respond(
            state,
            exit_code,
            envelope(
                "doctor",
                {
                    "schema": "haepari.doctor/v1",
                    "installation_id": "local-synthetic",
                    "ready": ready,
                    "gaps": []
                    if ready
                    else [
                        {
                            "code": "running_vm_unavailable",
                            "message": (
                                "The registered VM is not currently running; "
                                "select an already-running authorized VM. No VM "
                                "or environment repair was performed."
                            ),
                        }
                    ],
                },
            ),
            match="doctor",
        )

    def submit_ok(self, state: Path, job_id: str = "job-synthetic-1") -> None:
        self.respond(state, 0, envelope("submit", {"job_id": job_id}), match="submit")

    def log_entries(self, state: Path) -> list[dict]:
        log = state / "log.jsonl"
        if not log.is_file():
            return []
        return [json.loads(line) for line in log.read_text().splitlines() if line]

    def test_mulgae_make_refuses_symlinked_input_ancestor_before_submit(self):
        for field in (
            "AQUARIUM_VM_MULGAE_ADOPTION_INPUT",
            "AQUARIUM_VM_USE_HERDR_ZCODE_SOURCE",
        ):
            with self.subTest(field=field):
                run_dir, state = self.scenario("mulgae-linked-input")
                self.doctor_ok(state)
                root = Path(tempfile.mkdtemp(dir=self.work)).resolve()
                (root / "real/source").mkdir(parents=True)
                (root / "linked").symlink_to(root / "real", target_is_directory=True)
                env = {
                    **os.environ,
                    "HAEPARI_HOME": str(self.work / "controller"),
                    "FAKE_HAEPARI_STATE": str(state),
                    "AQUARIUM_VM_BASELINE_PROFILE": str(self.manifest_path),
                    "AQUARIUM_VM_MULGAE_ADOPTION_INPUT": str(root / "real/source"),
                    "AQUARIUM_VM_USE_HERDR_ZCODE_SOURCE": str(root / "real/source"),
                    field: str(root / "linked/source"),
                }
                env.pop("HAEPARI_PARENT_CONTEXT", None)
                result = subprocess.run(
                    [
                        "make",
                        "test-vm-host",
                        "SUITE=mulgae-adoption",
                        "MODE=manual",
                        f"HAEPARI={self.fake}",
                        "RESOURCE=synthetic-resource",
                        f"RUN_DIR={run_dir}",
                        f"GUEST_CONTEXT={self.context}",
                    ],
                    cwd=REPOSITORY,
                    env=env,
                    capture_output=True,
                    text=True,
                    timeout=30,
                    check=False,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(
                    "unsafe linked or nonregular input path",
                    result.stdout + result.stderr,
                )
                self.assertFalse((run_dir / "run.json").exists())
                self.assertFalse(
                    any(row["argv"][0] == "submit" for row in self.log_entries(state))
                )

    def test_fresh_submission_persisted_before_submit(self):
        run_dir, state = self.scenario("fresh")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 0, result.stderr)
        submits = [e for e in self.log_entries(state) if e["argv"][0] == "submit"]
        self.assertEqual(len(submits), 1)
        self.assertTrue(submits[0]["spec_exists"])
        self.assertTrue(submits[0]["run_json_exists"])
        record = json.loads((run_dir / "run.json").read_text())
        self.assertEqual(record["jobs"][0]["job_id"], "job-synthetic-1")
        self.assertEqual(record["installation_id"], "local-synthetic")

    def test_reconnect_reuses_job_without_resubmission(self):
        run_dir, state = self.scenario("reconnect")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        first = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1")
        self.assertEqual(first.returncode, 5)
        self.doctor_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        second = self.invoke_wrapper(run_dir, state)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual(
            len([e for e in self.log_entries(state) if e["argv"][0] == "submit"]), 1
        )

    def test_verdict_and_exit_mapping(self):
        for verdict, expected in (
            ("FAIL", 1),
            ("INCOMPLETE", 3),
            ("CANCELLED", 4),
        ):
            run_dir, state = self.scenario(f"verdict-{verdict}")
            self.doctor_ok(state)
            self.submit_ok(state)
            self.respond(
                state,
                expected,
                envelope("wait", {"final_verdict": verdict}),
                match="wait",
            )
            self.respond(
                state,
                0,
                envelope("export", {"destination": "synthetic"}),
                match="export",
            )
            result = self.invoke_wrapper(run_dir, state)
            self.assertEqual(result.returncode, expected, verdict)

    def test_uncertain_observation_preserves_native_exit(self):
        run_dir, state = self.scenario("unknown")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 6, error_envelope("TRANSPORT_UNCERTAIN", "reconcile"), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 6)
        self.assertIn('"UNKNOWN"', result.stdout)

    def test_result_unavailable_is_classified_not_uncertain(self):
        run_dir, state = self.scenario("unavailable")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state,
            2,
            error_envelope("RESULT_UNAVAILABLE", "reconcile"),
            match="wait",
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 2)
        self.assertIn('"UNAVAILABLE"', result.stdout)
        self.assertNotIn('"UNKNOWN"', result.stdout)

    def test_all_reports_skipped_suites_after_failure(self):
        run_dir, state = self.scenario("all")
        declarations = json.loads(
            (REPOSITORY / "tests/vm/host_suites.json").read_text()
        )
        declarations["suites"] = {
            name: declarations["suites"][name] for name in ("baseline", "manual-hold")
        }
        suites = state / "suites.json"
        suites.write_text(json.dumps(declarations))
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 1, envelope("wait", {"final_verdict": "FAIL"}), match="wait"
        )
        result = self.invoke_wrapper(
            run_dir, state, suite_declarations=suites, AQUARIUM_VM_SUITE="all"
        )
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.count('"kind": "skipped"'), 1)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertEqual(record["declared_suites"], ["baseline", "manual-hold"])

    def test_all_missing_podway_release_refuses_before_submission(self):
        run_dir, state = self.scenario("all-missing-podway")
        self.doctor_ok(state)
        result = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_SUITE="all")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((run_dir / "run.json").exists())
        self.assertFalse(
            any(row["argv"][:1] == ["submit"] for row in self.log_entries(state))
        )

    def test_changed_survivor_probe_conflicts_and_stays_pending(self):
        run_dir, state = self.scenario("conflict")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 2, error_envelope("CONFLICT", "none"), match="submit")
        result = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_PROBE="changed-survivor-replay"
        )
        self.assertEqual(result.returncode, 5)
        self.assertIn('"changed-survivor-replay"', result.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertTrue(record["probe_class"])

    def test_cancel_refusal_keeps_terminal_disposition(self):
        run_dir, state = self.scenario("cancel-refused")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        pending = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1")
        self.assertEqual(pending.returncode, 5)
        self.doctor_ok(state)
        self.respond(state, 0, inspect_envelope(3), match="inspect")
        self.respond(state, 2, error_envelope("STALE_REVISION", "none"), match="cancel")
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_CANCEL="1")
        self.assertEqual(result.returncode, 0, result.stdout)
        self.assertIn("cancel-refused", result.stdout)
        self.assertIn('"cancellation": "refused", "outcome": "PASS"', result.stdout)
        self.assertNotIn('"CANCELLED"', result.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertEqual(record["jobs"][0]["cancellation"]["state"], "refused")
        self.assertEqual(record["jobs"][0]["cancellation"]["expected_revision"], 3)
        self.assertEqual(
            record["jobs"][0]["observation"]["consumer_cleanup"], "verified"
        )
        self.assertTrue(
            (run_dir / f"export-{record['jobs'][0]['suite']}/manifest.json").is_file()
        )

    def test_cancel_race_blocks_missing_or_failed_consumer_evidence(self):
        for fault in ("unavailable", "incomplete", "failed"):
            with self.subTest(fault=fault):
                run_dir, state = self.scenario(f"cancel-consumer-{fault}")
                self.doctor_ok(state)
                self.submit_ok(state)
                self.respond(
                    state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait"
                )
                pending = self.invoke_wrapper(
                    run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1"
                )
                self.assertEqual(pending.returncode, 5)
                self.doctor_ok(state)
                self.respond(state, 0, inspect_envelope(3), match="inspect")
                self.respond(
                    state, 2, error_envelope("STALE_REVISION", "none"), match="cancel"
                )
                self.respond(
                    state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
                )
                environment = {}
                if fault == "unavailable":
                    self.respond(
                        state, 2, error_envelope("RESULT_UNAVAILABLE"), match="export"
                    )
                elif fault == "incomplete":
                    environment["FAKE_EXPORT_INCOMPLETE"] = "1"
                else:
                    environment["FAKE_EXPORT_CONSUMER"] = "failed"
                result = self.invoke_wrapper(
                    run_dir, state, AQUARIUM_VM_CANCEL="1", **environment
                )
                self.assertEqual(result.returncode, 3, result.stdout)
                self.assertIn('"status": "ACCEPTANCE-BLOCKED"', result.stdout)
                record = json.loads((run_dir / "run.json").read_text())
                observation = record["jobs"][0]["observation"]
                self.assertEqual(observation["outcome"], "PASS")
                self.assertEqual(observation["acceptance"], "blocked")
                self.assertEqual(
                    observation["consumer_cleanup"],
                    "failed" if fault == "failed" else "unverified",
                )

    def test_cancel_uncertainty_preserves_replay_payload(self):
        run_dir, state = self.scenario("cancel-uncertain")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        pending = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1")
        self.assertEqual(pending.returncode, 5)
        self.doctor_ok(state)
        self.respond(state, 0, inspect_envelope(5), match="inspect")
        self.respond(
            state,
            6,
            error_envelope("TRANSPORT_UNCERTAIN", "reconcile"),
            match="cancel",
        )
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        uncertain = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_CANCEL="1", AQUARIUM_VM_WAIT_ROUNDS="1"
        )
        self.assertEqual(uncertain.returncode, 5, uncertain.stdout)
        self.assertIn("cancel-uncertain", uncertain.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertEqual(
            record["jobs"][0]["cancellation"]["state"], "prepared-uncertain"
        )
        self.assertEqual(record["jobs"][0]["cancellation"]["expected_revision"], 5)
        # Byte-identical replay after uncertainty: same revision and key.
        self.respond(
            state, 0, envelope("cancel", {"acknowledged": True}), match="cancel"
        )
        self.respond(
            state, 4, envelope("wait", {"final_verdict": "CANCELLED"}), match="wait"
        )
        settled = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_CANCEL="1")
        self.assertEqual(settled.returncode, 4, settled.stdout)
        log = [
            entry for entry in self.log_entries(state) if entry["argv"][0] == "cancel"
        ]
        self.assertEqual(len(log), 2)
        self.assertEqual(
            log[0]["argv"][log[0]["argv"].index("--expected-revision") + 1 :],
            log[1]["argv"][log[1]["argv"].index("--expected-revision") + 1 :],
        )

    def test_export_failure_blocks_acceptance(self):
        run_dir, state = self.scenario("export-fail")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        self.respond(
            state, 2, error_envelope("STORAGE_UNAVAILABLE", "reconcile"), match="export"
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)
        self.assertIn('"acceptance": "blocked"', result.stdout)

    def test_cancel_terminates_admitted_job(self):
        run_dir, state = self.scenario("cancel")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        pending = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1")
        self.assertEqual(pending.returncode, 5)
        self.respond(state, 0, inspect_envelope(4), match="inspect")
        self.respond(
            state, 0, envelope("cancel", {"acknowledged": True}), match="cancel"
        )
        self.respond(
            state, 4, envelope("wait", {"final_verdict": "CANCELLED"}), match="wait"
        )
        cancelled = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_CANCEL="1")
        self.assertEqual(cancelled.returncode, 4, cancelled.stdout)

    def test_c35_cancel_record_carries_full_native_observation(self):
        run_dir, state = self.scenario("c35-cancel-record")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        pending = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1")
        self.assertEqual(pending.returncode, 5)
        self.doctor_ok(state)
        self.respond(state, 0, inspect_envelope(7), match="inspect")
        self.respond(
            state, 0, envelope("cancel", {"acknowledged": True}), match="cancel"
        )
        self.respond(
            state,
            4,
            envelope(
                "wait",
                {
                    "final_verdict": "CANCELLED",
                    "workload_outcome": "cancelled",
                    "evidence_completeness": "not_needed",
                    "cleanup_outcome": "not_needed",
                },
            ),
            match="wait",
        )
        cancelled = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_CANCEL="1")
        self.assertEqual(cancelled.returncode, 4, cancelled.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        observation = record["jobs"][0]["observation"]
        self.assertEqual(observation["outcome"], "CANCELLED")
        self.assertEqual(observation["final_verdict"], "CANCELLED")
        self.assertEqual(observation["workload_outcome"], "cancelled")
        self.assertEqual(observation["evidence_completeness"], "not_needed")
        self.assertEqual(observation["cleanup_outcome"], "not_needed")

    def test_c35_probe_observations_accumulate_on_one_run(self):
        run_dir, state = self.scenario("c35-probes")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        ordinary = self.invoke_wrapper(run_dir, state)
        self.assertEqual(ordinary.returncode, 0, ordinary.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertFalse(record.get("probe_class"))
        self.assertNotIn("probe_observations", record["jobs"][0])
        # Identical replay on the same run: the run becomes probe-class and
        # keeps its first observation.
        self.doctor_ok(state)
        self.respond(
            state,
            0,
            envelope("submit", {"job_id": "job-synthetic-1"}),
            match="submit",
        )
        replay = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_PROBE="identical-replay"
        )
        self.assertEqual(replay.returncode, 0, replay.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertTrue(record["probe_class"])
        self.assertEqual(len(record["jobs"][0]["probe_observations"]), 1)
        # Changed survivor on the same run: the earlier observation stays
        # and the conflict appends after it.
        self.doctor_ok(state)
        self.respond(state, 2, error_envelope("CONFLICT", "none"), match="submit")
        conflict = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_PROBE="changed-survivor-replay"
        )
        self.assertEqual(conflict.returncode, 0, conflict.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertTrue(record["probe_class"])
        self.assertEqual(
            [item["probe"] for item in record["jobs"][0]["probe_observations"]],
            ["identical-replay", "changed-survivor-replay"],
        )

    def test_manual_hold_reports_pending_with_completion_guidance(self):
        run_dir, state = self.scenario("manual")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        # The stream stays open (heartbeats) after the awaiting snapshot;
        # readiness must return promptly via the intentional local stop.
        self.respond(
            state,
            0,
            {"__stream__": "events-awaiting"},
            match="events",
        )
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(result.returncode, 5)
        self.assertIn("manual complete", result.stdout)
        self.assertIn("manual-hold", result.stdout)

    def test_admit_despite_gap_probe_proceeds(self):
        run_dir, state = self.scenario("gap")
        self.doctor_ok(state, ready=False, exit_code=2)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_PROBE="admit-despite-gap"
        )
        self.assertEqual(result.returncode, 0, result.stdout)
        record = json.loads((run_dir / "run.json").read_text())
        self.assertEqual(record["installation_id"], "local-synthetic")
        self.assertTrue(record["probe_class"])
        observations = record["jobs"][0]["probe_observations"]
        self.assertEqual(len(observations), 1)
        observation = observations[0]
        self.assertEqual(observation["probe"], "admit-despite-gap")
        self.assertEqual(observation["doctor_exit"], 2)
        self.assertTrue(observation["doctor_ok"])
        self.assertFalse(observation["ready"])
        self.assertEqual(observation["gaps"][0]["code"], "running_vm_unavailable")
        self.assertEqual(
            observation["gaps"][0]["message"],
            "The registered VM is not currently running; select an "
            "already-running authorized VM. No VM or environment repair was "
            "performed.",
        )
        self.assertTrue(observation["ok"])
        self.assertIn('"probe": "admit-despite-gap"', result.stdout)
        self.assertIn('"doctor_exit": 2', result.stdout)
        self.assertIn("running_vm_unavailable", result.stdout)

    def test_c40_admit_despite_gap_without_gap_refused(self):
        run_dir, state = self.scenario("c40-ready")
        self.doctor_ok(state)
        result = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_PROBE="admit-despite-gap"
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn(
            "the probe needs a doctor gap or error to admit despite", result.stdout
        )
        self.assertIn(
            "an ordinary run is submitted without AQUARIUM_VM_PROBE", result.stdout
        )
        self.assertFalse((run_dir / "run.json").exists())

    def test_c39_admit_despite_gap_error_envelope_recorded(self):
        run_dir, state = self.scenario("c39-gap-error")
        self.respond(
            state,
            2,
            {
                "schema": "haepari.envelope/v1",
                "operation": "doctor",
                "ok": False,
                "error": {"code": "DIAGNOSTIC_FAILED", "message": "unreachable"},
            },
            match="doctor",
        )
        result = self.invoke_wrapper(
            run_dir, state, AQUARIUM_VM_PROBE="admit-despite-gap"
        )
        # The probe line records the error envelope before the existing
        # identity-binding refusal stops the submission.
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn('"probe": "admit-despite-gap"', result.stdout)
        self.assertFalse(json.loads(result.stdout.splitlines()[1])["doctor_ok"])
        self.assertIn("DIAGNOSTIC_FAILED", result.stdout)
        self.assertIn("installation identity", result.stdout)

    def test_c39_gap_without_probe_still_refused(self):
        run_dir, state = self.scenario("c39-gap-refused")
        self.doctor_ok(state, ready=False, exit_code=2)
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 2)
        self.assertIn("PREREQUISITE_UNAVAILABLE", result.stdout)
        record_path = run_dir / "run.json"
        self.assertFalse(record_path.exists())

    def test_missing_guest_context_refuses_at_host_boundary(self):
        run_dir, state = self.scenario("nocontext")
        self.doctor_ok(state)
        result = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_GUEST_CONTEXT="")
        self.assertEqual(result.returncode, 2)
        self.assertIn("GUEST_CONTEXT", result.stdout)

    def test_insecure_run_dir_refuses(self):
        run_dir, state = self.scenario("mode")
        run_dir.chmod(0o755)
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 2)
        run_dir.chmod(0o700)

    def test_queue_budget_refuses_when_two_jobs_are_ahead(self):
        run_dir, state = self.scenario("queue")
        self.doctor_ok(state)
        self.respond(
            state,
            0,
            envelope("jobs-list", {"jobs": [{"job_id": "a"}], "more": False}),
            match="jobs",
        )
        self.respond(
            state,
            0,
            envelope(
                "resources-list",
                {"resources": [{"resource_id": "synthetic-resource", "occupancy": 1}]},
            ),
            match="resources",
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 2)
        self.assertIn("tagged minimum", result.stdout)
        self.assertEqual(
            len([e for e in self.log_entries(state) if e["argv"][0] == "submit"]), 0
        )

    def test_unavailable_resource_inventory_preserves_unsubmitted_request(self):
        module = self._load_host_wrapper_module("hw_resource_inventory_error")
        for exit_code, code in (
            (6, "STORAGE_UNAVAILABLE"),
            (6, "TRANSPORT_UNCERTAIN"),
            (2, "INVALID_REQUEST"),
        ):
            with self.subTest(code=code):
                run = Path(tempfile.mkdtemp(prefix="queue-unavailable-", dir=self.work))
                spec = run / "spec-0.json"
                spec.write_text(
                    json.dumps(
                        {
                            "resource_id": "synthetic-resource",
                            "deadlines": {"queue_seconds": 26100},
                        }
                    )
                )
                entry = {
                    "suite": "release-acceptance",
                    "spec": spec.name,
                    "spec_sha256": hashlib.sha256(spec.read_bytes()).hexdigest(),
                    "request_key": "saved-queue-request",
                    "submission_started": False,
                }
                record = {"jobs": [entry]}
                module.save(run / "run.json", record)
                before = (run / "run.json").read_bytes()
                native_error = error_envelope(
                    code, "reconcile" if exit_code == 6 else "none"
                )
                responses = [
                    (0, envelope("jobs.list", {"jobs": [], "more": False})),
                    (exit_code, native_error),
                ]
                with (
                    mock.patch.object(module, "invoke", side_effect=responses) as calls,
                    self.assertRaises(module.Refusal) as raised,
                ):
                    module.submit_suite(
                        "fixture-haepari",
                        run,
                        record,
                        entry,
                        types.SimpleNamespace(resource="synthetic-resource"),
                    )
                self.assertTrue(raised.exception.native)
                self.assertEqual(raised.exception.exit_code, exit_code)
                message = str(raised.exception)
                self.assertEqual(
                    json.loads(message[message.index("{") :]), native_error["error"]
                )
                self.assertNotIn(
                    "submit", [call.args[1] for call in calls.call_args_list]
                )
                self.assertFalse(entry["submission_started"])
                self.assertNotIn("job_id", entry)
                self.assertEqual((run / "run.json").read_bytes(), before)

    def test_s5_2_kill_and_reconnect_same_job_and_export_reuse(self):
        run_dir, state = self.scenario("reconnect-hold")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        self.respond(state, 0, {"__stream__": "events-awaiting"}, match="events")
        first = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(first.returncode, 5)
        self.assertIn("manual complete", first.stdout)
        # The operator completes the manual scenario natively; the wrapper is
        # "killed" (its process ended above) and reconnects with the same
        # RUN_DIR: same Job ID, no new submission, terminal verdict + export.
        self.doctor_ok(state)
        self.respond(
            state, 3, envelope("wait", {"final_verdict": "INCOMPLETE"}), match="wait"
        )
        second = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(second.returncode, 3, second.stdout)
        self.assertIn('"kind": "reconnect"', second.stdout)
        self.assertIn('"kind": "export"', second.stdout)
        submits = [
            entry for entry in self.log_entries(state) if entry["argv"][0] == "submit"
        ]
        self.assertEqual(len(submits), 1)
        # A third invocation reconnects to the settled Job and reuses the
        # receipt-verified export from the second invocation.
        self.doctor_ok(state)
        self.respond(
            state, 3, envelope("wait", {"final_verdict": "INCOMPLETE"}), match="wait"
        )
        third = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(third.returncode, 3, third.stdout)
        self.assertIn('"kind": "reconnect"', third.stdout)
        self.assertIn("export-reuse", third.stdout)

    def test_c8_f1_heartbeat_stream_past_budget_returns(self):
        import time

        run_dir, state = self.scenario("budget-heartbeat")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        # Heartbeats forever; no awaiting snapshot, no end.
        self.respond(state, 0, {"__stream__": "events-heartbeat"}, match="events")
        started = time.monotonic()
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_TIMEOUT="2",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        elapsed = time.monotonic() - started
        # Budget expiry ends observation with PENDING; the wrapper returns
        # within the budget plus a small margin, never hanging.
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertLess(elapsed, 60)
        self.assertIn('"reason": "budget"', result.stdout)

    def test_c8_f1_silent_stream_returns_within_budget(self):
        import time

        run_dir, state = self.scenario("budget-silent")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        # A truly silent stream: the fake emits nothing and stays open
        # until terminated; the wrapper must still return within budget.
        started = time.monotonic()
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_TIMEOUT="2",
            AQUARIUM_VM_WAIT_ROUNDS="1",
            FAKE_SILENT_STREAM="1",
        )
        elapsed = time.monotonic() - started
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertLess(elapsed, 60)

    def test_c9_f1_eof_before_process_exit_returns_within_bounds(self):
        import time

        run_dir, state = self.scenario("eof-stall")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        started = time.monotonic()
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_TIMEOUT="2",
            AQUARIUM_VM_WAIT_ROUNDS="1",
            FAKE_EOF_STREAM="1",
        )
        elapsed = time.monotonic() - started
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertLess(elapsed, 60)
        self.assertIn('"reason": "eof"', result.stdout)

    def test_c10_f3_reader_lifecycle_verified_on_stop_paths(self):
        # Readiness path: reader ended, stream closed, no teardown report.
        run_dir, state = self.scenario("lifecycle-ready")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        self.respond(state, 0, {"__stream__": "events-awaiting"}, match="events")
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertIn("observer-stopped-locally", result.stdout)
        self.assertNotIn("observer-teardown-incomplete", result.stdout)

    def test_c10_f3_budget_stop_reader_lifecycle_verified(self):
        run_dir, state = self.scenario("lifecycle-budget")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        self.respond(state, 0, {"__stream__": "events-heartbeat"}, match="events")
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_TIMEOUT="2",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertIn('"reason": "budget"', result.stdout)
        self.assertNotIn("observer-teardown-incomplete", result.stdout)

    def test_c10_f3_grandchild_stdout_tears_down_cleanly(self):
        run_dir, state = self.scenario("lifecycle-grandchild")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
            FAKE_GRANDCHILD_STREAM="1",
        )
        # Group-aware teardown: readiness returns promptly, the reader ended
        # and the stream closed — no teardown-incomplete classification.
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertIn("manual complete", result.stdout)
        self.assertIn('"reason": "readiness"', result.stdout)
        self.assertNotIn("observer-teardown-incomplete", result.stdout)
        self.assertNotIn("follow-teardown-incomplete", result.stdout)

    def test_c11_d10_sigterm_ignoring_grandchild_torn_down(self):
        run_dir, state = self.scenario("lifecycle-resistant")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        started = time.time()
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
            FAKE_RESISTANT_GRANDCHILD="1",
        )
        elapsed = time.time() - started
        # The always-SIGKILL escalation (leader unreaped, pgid pinned)
        # kills the resistant grandchild: bounded completion, reader ended,
        # stream closed, readiness still reported.
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertLess(elapsed, 60)
        self.assertIn('"reason": "readiness"', result.stdout)
        self.assertNotIn("observer-teardown-incomplete", result.stdout)
        self.assertNotIn("follow-teardown-incomplete", result.stdout)
        # Behavioral assertion: the SIGTERM-ignoring grandchild is dead —
        # the always-SIGKILL escalation reached it while the unreaped
        # leader still pinned the process group.
        pid_file = run_dir / "resistant-grandchild.pid"
        self.assertTrue(pid_file.is_file())
        grandchild = int(pid_file.read_text())
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                os.kill(grandchild, 0)
            except (ProcessLookupError, PermissionError):
                break
            time.sleep(0.2)
        else:
            os.kill(grandchild, signal.SIGKILL)
            raise AssertionError(f"resistant grandchild {grandchild} survived teardown")

    def _kill_unreaped_children(self, processes):
        # Ownership-aware test cleanup: a child whose returncode is set was
        # already reaped (by Observer.stop() or an earlier cleanup pass) and
        # is never signalled — its pid may already have been reused.
        for process in processes:
            if process.returncode is not None:
                continue
            try:
                os.kill(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            deadline = time.time() + 5
            while time.time() < deadline:
                try:
                    waited, status = os.waitpid(process.pid, os.WNOHANG)
                except (ChildProcessError, OSError):
                    break
                if waited == process.pid:
                    process.returncode = os.waitstatus_to_exitcode(status)
                    break
                time.sleep(0.05)

    def _join_observers(self, observers):
        # Join each production reader and close any fd teardown retained.
        for observer in observers:
            if observer.reader is not None:
                observer.reader.join(timeout=5)
            if observer.read_fd is not None:
                os.close(observer.read_fd)
                observer.read_fd = None

    def _close_open_fds(self, fds):
        # Fallback for a regression: close recorded descriptors still open.
        for fd in fds:
            try:
                os.fstat(fd)
            except OSError:
                continue
            try:
                os.close(fd)
            except OSError:
                pass

    def test_c11_d10_blocked_reader_real_pipe_incomplete(self):
        # Blocked reader via the production code path: the reader blocks
        # inside its patched select() call on the real pipe (fault
        # injection in the module namespace, never substituting the reader
        # or the teardown); teardown must report the incomplete
        # classification and keep the fd open.
        import threading as _threading

        module = self._load_host_wrapper_module("hw_blocked_reader")

        state = self.work / "blocked-reader-fake"
        state.mkdir(exist_ok=True)
        os.environ["HAEPARI"] = str(self.fake)
        os.environ["FAKE_HAEPARI_STATE"] = str(state)
        self.addCleanup(os.environ.pop, "HAEPARI", None)
        self.addCleanup(os.environ.pop, "FAKE_HAEPARI_STATE", None)
        self.respond(state, 0, {"__stream__": "events-awaiting"}, match="events")

        release = _threading.Event()
        entered = _threading.Event()
        observer_holder = {}
        real_select = module.select.select
        real_observer = module.Observer
        real_thread = module.threading.Thread

        def stuck_select(*args, **kwargs):
            # Block only the production reader inside its real select call;
            # the main thread's selects pass through. entered records that
            # the reader verifiably reached this call.
            if _threading.current_thread() is observer_holder.get("reader_thread"):
                entered.set()
                release.wait()
            return real_select(*args, **kwargs)

        def capturing_thread(*args, **kwargs):
            # Record the reader object before it starts, so its very first
            # select call is identified — no start-up race.
            thread = real_thread(*args, **kwargs)
            observer_holder["reader_thread"] = thread
            return thread

        def capturing_observer(arguments):
            observer = real_observer(arguments)
            observer_holder["observer"] = observer
            # Return only once the reader sits inside the patched select,
            # so the stop below always meets a blocked reader.
            if not entered.wait(timeout=5):
                raise AssertionError("production reader never entered select")
            return observer

        def cleanup_blocked_reader():
            release.set()
            observer = observer_holder.get("observer")
            if observer is None:
                return
            if observer.reader is not None:
                observer.reader.join(timeout=5)
            if observer.read_fd is not None:
                os.close(observer.read_fd)
                observer.read_fd = None

        # Registered before the fault path: a failing assertion below still
        # releases, joins and closes what the test created.
        self.addCleanup(cleanup_blocked_reader)
        module.select.select = stuck_select
        module.Observer = capturing_observer
        try:
            with mock.patch.object(module.threading, "Thread", capturing_thread):
                outcome = module.follow_to_awaiting(
                    str(self.fake), "job-synthetic-1", 3
                )
        finally:
            module.select.select = real_select
            module.Observer = real_observer
        observer = observer_holder.get("observer")
        self.assertIsNotNone(observer)
        self.assertIsInstance(outcome, dict)
        self.assertEqual(outcome.get("code"), "OBSERVER_TEARDOWN_INCOMPLETE")
        self.assertIn("reader thread did not terminate", outcome.get("problem", ""))
        self.assertIsNotNone(observer.read_fd, "fd closed under a live reader")

    def _load_host_wrapper_module(self, name: str):
        import importlib.util

        spec = importlib.util.spec_from_file_location(name, WRAPPER_PATH)
        module = importlib.util.module_from_spec(spec)
        tests_vm = str(WRAPPER_PATH.parent)
        if tests_vm not in sys.path:
            sys.path.insert(0, tests_vm)
            self.addCleanup(sys.path.remove, tests_vm)
        spec.loader.exec_module(module)
        return module

    def test_c12_d11_spawn_failure_closes_both_fds(self):
        # Behavioral through the production entry: a spawn failure must not
        # leak the allocated pipe descriptors.
        module = self._load_host_wrapper_module("hw_spawn_fail")
        created = []
        real_pipe = os.pipe

        def recording_pipe():
            fds = real_pipe()
            created.extend(fds)
            return fds

        def fd_open(fd):
            try:
                os.fstat(fd)
                return True
            except OSError:
                return False

        # Registered before the fault path: a failing assertion below still
        # closes descriptors a regression leaked.
        self.addCleanup(self._close_open_fds, created)
        with (
            mock.patch.object(module.os, "pipe", recording_pipe),
            mock.patch.object(
                module.subprocess, "Popen", side_effect=OSError("spawn failed")
            ),
            self.assertRaises(OSError),
        ):
            module.follow_to_awaiting(str(self.fake), "job-s", 2)
        self.assertTrue(created)
        leaked = [fd for fd in created if fd_open(fd)]
        self.assertEqual(leaked, [])

    def test_c12_d11_reader_start_failure_tears_observer_down(self):
        module = self._load_host_wrapper_module("hw_reader_fail")
        started = []
        created = []
        real_popen = module.subprocess.Popen
        real_pipe = os.pipe

        def recording_popen(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            started.append(process)
            return process

        def recording_pipe():
            fds = real_pipe()
            created.extend(fds)
            return fds

        def failing_start(self_thread):
            raise RuntimeError("no thread")

        # Registered before the fault path: a failing assertion below still
        # reaps the observer child and closes anything left open.
        self.addCleanup(self._close_open_fds, created)
        self.addCleanup(self._kill_unreaped_children, started)
        with (
            mock.patch.object(module.os, "pipe", recording_pipe),
            mock.patch.object(module.subprocess, "Popen", recording_popen),
            mock.patch.object(module.threading.Thread, "start", failing_start),
            self.assertRaises(RuntimeError),
        ):
            module.follow_to_awaiting(str(self.fake), "job-r", 2)
        self.assertEqual(len(started), 1)
        # The observer must have been torn down: reaped (returncode set),
        # not left running.
        self.assertIsNotNone(started[0].returncode)

    def test_c12_d11_bounded_reap_failure_reported(self):
        module = self._load_host_wrapper_module("hw_reap_fail")
        observers = []
        real_observer = getattr(module, "Observer", None)
        if real_observer is not None:
            real = real_observer

            def capturing(arguments):
                observer = real(arguments)
                observers.append(observer)
                return observer

            module.Observer = capturing
            self.addCleanup(setattr, module, "Observer", real)
        started = []
        real_popen = module.subprocess.Popen

        def recording_popen(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            started.append(process)
            return process

        # Registered before the fault path: a failing assertion below still
        # reaps the observer child, joins its reader and closes the fd.
        self.addCleanup(self._join_observers, observers)
        self.addCleanup(self._kill_unreaped_children, started)
        with (
            mock.patch.object(module.subprocess, "Popen", recording_popen),
            mock.patch.object(module.os, "waitpid", return_value=(0, 0)),
        ):
            outcome = module.follow_to_awaiting(str(self.fake), "job-b", 2)
        self.assertIsInstance(outcome, dict)
        self.assertEqual(outcome.get("code"), "OBSERVER_TEARDOWN_INCOMPLETE")
        self.assertIn("not reaped within bounds", outcome.get("problem", ""))

    def test_c12_d11_lost_ownership_reported(self):
        module = self._load_host_wrapper_module("hw_owner_lost")
        observers = []
        real_observer = getattr(module, "Observer", None)
        if real_observer is not None:
            real = real_observer

            def capturing(arguments):
                observer = real(arguments)
                observers.append(observer)
                return observer

            module.Observer = capturing
            self.addCleanup(setattr, module, "Observer", real)
        started = []
        real_popen = module.subprocess.Popen

        def recording_popen(*args, **kwargs):
            process = real_popen(*args, **kwargs)
            started.append(process)
            return process

        # Registered before the fault path: a failing assertion below still
        # reaps the observer child, joins its reader and closes the fd.
        self.addCleanup(self._join_observers, observers)
        self.addCleanup(self._kill_unreaped_children, started)
        with (
            mock.patch.object(module.subprocess, "Popen", recording_popen),
            mock.patch.object(
                module.os, "waitid", side_effect=ChildProcessError("gone")
            ),
        ):
            outcome = module.follow_to_awaiting(str(self.fake), "job-o", 2)
        self.assertIsInstance(outcome, dict)
        self.assertEqual(outcome.get("code"), "OBSERVER_TEARDOWN_INCOMPLETE")
        self.assertIn("no longer an owned child", outcome.get("problem", ""))

    def test_c10_f3_forced_teardown_failure_classified(self):
        # In-process fault injection: import the wrapper module and call
        # follow_to_awaiting directly with a monkeypatched reader that can
        # never finish — no environment hook the production code reads.
        import importlib.util
        import threading as _threading

        tests_vm = str(WRAPPER_PATH.parent)
        if tests_vm not in sys.path:
            sys.path.insert(0, tests_vm)
            self.addCleanup(sys.path.remove, tests_vm)
        spec = importlib.util.spec_from_file_location(
            "host_wrapper_under_test", WRAPPER_PATH
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        state = self.work / "stuck-reader-fake"
        state.mkdir(exist_ok=True)
        os.environ["HAEPARI"] = str(self.fake)
        os.environ["FAKE_HAEPARI_STATE"] = str(state)
        self.addCleanup(os.environ.pop, "HAEPARI", None)
        self.addCleanup(os.environ.pop, "FAKE_HAEPARI_STATE", None)
        self.respond(state, 0, {"__stream__": "events-awaiting"}, match="events")
        original_thread = module.threading.Thread
        release = _threading.Event()

        def stuck_reader(*args, **kwargs):
            kwargs["target"] = lambda *a, **k: release.wait()
            return original_thread(*args, **kwargs)

        module.threading.Thread = stuck_reader
        try:
            outcome = module.follow_to_awaiting(str(self.fake), "job-synthetic-1", 3)
        finally:
            module.threading.Thread = original_thread
            release.set()
        self.assertIsInstance(outcome, dict)
        self.assertEqual(outcome.get("code"), "OBSERVER_TEARDOWN_INCOMPLETE")
        self.assertIn("reader thread did not terminate", outcome.get("problem", ""))

    def test_c8_f3_real_sigterm_reconnect_same_job_no_resubmit(self):
        self._c8_kill_and_reconnect(signal.SIGTERM)

    def test_c8_f3_real_sigkill_reconnect_same_job_no_resubmit(self):
        self._c8_kill_and_reconnect(signal.SIGKILL)

    def _c8_kill_and_reconnect(self, sig):
        run_dir, state = self.scenario(f"kill-{sig.name}")
        self.doctor_ok(state)
        self.submit_ok(state)
        # Long wait so the wrapper is still blocking when we signal it.
        self.respond_many(
            state,
            "wait",
            [(5, error_envelope("WAIT_TIMEOUT", "none")) for _ in range(50)],
        )
        environment = self._environment_for(run_dir, state)
        process = subprocess.Popen(
            [sys.executable, "-B", str(WRAPPER_PATH)],
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        try:
            deadline = time.time() + 420
            record_path = run_dir / "run.json"
            while time.time() < deadline:
                if record_path.is_file():
                    try:
                        record = json.loads(record_path.read_text())
                    except ValueError:
                        record = None
                    if record and record.get("jobs", [{}])[0].get("job_id"):
                        break
                time.sleep(0.2)
            else:
                self.fail("wrapper never persisted the Job ID")
            killed = record["jobs"][0]["job_id"]
            key = record["jobs"][0]["request_key"]
            process.send_signal(sig)
            process.wait(timeout=30)
        finally:
            if process.poll() is None:
                process.kill()
                process.wait(timeout=10)
        # Drain any leftover wait responses from the killed phase (a fake
        # child of the killed wrapper may consume one late), then queue the
        # settled sequence for the reconnection.
        time.sleep(1.0)
        for response in sorted(state.glob("response-*")):
            response.unlink()
        # Reconnect with the same RUN_DIR: same Job, no new submit.
        self.doctor_ok(state)
        self.respond(
            state,
            3,
            envelope("wait", {"final_verdict": "INCOMPLETE"}),
            match="wait",
        )
        settled = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(settled.returncode, 3, settled.stdout)
        after = json.loads(record_path.read_text())
        self.assertEqual(after["jobs"][0]["job_id"], killed)
        self.assertEqual(after["jobs"][0]["request_key"], key)
        submits = [
            entry for entry in self.log_entries(state) if entry["argv"][0] == "submit"
        ]
        self.assertEqual(len(submits), 1)
        # Third invocation reuses the receipt-verified export.
        for response in sorted(state.glob("response-*")):
            response.unlink()
        self.doctor_ok(state)
        self.respond(
            state,
            3,
            envelope("wait", {"final_verdict": "INCOMPLETE"}),
            match="wait",
        )
        third = self.invoke_wrapper(run_dir, state, AQUARIUM_VM_WAIT_ROUNDS="1")
        self.assertEqual(third.returncode, 3, third.stdout)
        self.assertIn("export-reuse", third.stdout)

    def respond_many(self, state: Path, match: str, responses):
        for exit_code, payload in responses:
            self.respond(state, exit_code, payload, match=match)

    def _environment_for(self, run_dir: Path, state: Path):
        environment = dict(os.environ)
        environment.update(
            {
                "HAEPARI": str(self.fake),
                "HAEPARI_HOME": str(self.work / "controller"),
                "FAKE_HAEPARI_STATE": str(state),
                "AQUARIUM_VM_RESOURCE": "synthetic-resource",
                "AQUARIUM_VM_MODE": "auto",
                "AQUARIUM_VM_SUITE": "install",
                "AQUARIUM_VM_RUN_DIR": str(run_dir),
                "AQUARIUM_VM_GUEST_CONTEXT": str(self.context),
                "AQUARIUM_VM_ARTIFACT_DIR": str(self.artifact),
                "AQUARIUM_VM_ARTIFACT_MANIFEST": str(self.manifest_path),
                "AQUARIUM_VM_WAIT_TIMEOUT": "1",
                "AQUARIUM_VM_WAIT_ROUNDS": "480",
                "AQUARIUM_VM_FIXTURE_REQUIREMENTS": "",
                "AQUARIUM_VM_CANDIDATE_SHA": "",
                "AQUARIUM_VM_QUEUE_SECONDS": "",
                "AQUARIUM_VM_PROBE": "",
                "AQUARIUM_VM_CANCEL": "",
            }
        )
        return environment

    def test_c6_f3_readiness_returns_promptly_with_open_stream(self):
        import time

        run_dir, state = self.scenario("readiness-open")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        # The stream heartbeats forever after the awaiting_manual snapshot.
        self.respond(state, 0, {"__stream__": "events-awaiting"}, match="events")
        started = time.monotonic()
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        elapsed = time.monotonic() - started
        self.assertEqual(result.returncode, 5, result.stdout)
        self.assertLess(elapsed, 30, "readiness must return promptly")
        self.assertIn("manual complete", result.stdout)
        self.assertIn("observer-stopped-locally", result.stdout)
        self.assertIn('"reason": "readiness"', result.stdout)

    def test_c5_f6_follow_permanent_error_is_terminal(self):
        run_dir, state = self.scenario("follow-error")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(state, 5, error_envelope("WAIT_TIMEOUT", "none"), match="wait")
        # The follow stream emits a permanent error record and exits 2.
        self.respond(
            state,
            2,
            [
                {
                    "schema": "haepari.observer/v1",
                    "type": "error",
                    "job_id": "job-synthetic-1",
                    "error": {"code": "RESULT_UNAVAILABLE", "message": "gone"},
                    "cursor": 3,
                }
            ],
            match="events",
        )
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("follow-terminal-error", result.stdout)
        self.assertIn("RESULT_UNAVAILABLE", result.stdout)

    def test_c5_f5_export_candidate_mismatch_blocks_acceptance(self):
        run_dir, state = self.scenario("candidate-mismatch")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state, FAKE_EXPORT_CANDIDATE_MISMATCH="1")
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("export-unverified", result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)

    def test_incomplete_export_manifest_blocks_acceptance(self):
        run_dir, state = self.scenario("export-incomplete")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state,
            0,
            envelope("wait", {"final_verdict": "PASS"}),
            match="wait",
        )
        result = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_MODE="manual",
            FAKE_EXPORT_INCOMPLETE="1",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("export-unverified", result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)
        self.assertIn('"acceptance": "blocked"', result.stdout)

    def test_failed_consumer_cleanup_blocks_acceptance(self):
        run_dir, state = self.scenario("consumer")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state, FAKE_EXPORT_CONSUMER="failed")
        self.assertEqual(result.returncode, 3)
        self.assertIn('"consumer_cleanup": "failed"', result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)
        self.assertIn('"acceptance": "blocked"', result.stdout)

    def test_c32_fake_inspect_envelopes_match_haepari_skeleton(self):
        # Every fake inspect envelope the tests use is built by
        # inspect_envelope and must carry the real v0.1.0 queued shape.
        skeleton = json.loads(INSPECT_SKELETON_PATH.read_text())
        for revision in (3, 4, 5):
            self.assertEqual(
                export_manifest_skeleton(inspect_envelope(revision)), skeleton
            )

    def _real_layout_export(
        self, name: str, suite="baseline"
    ) -> tuple[Path, dict, list, dict]:
        """A trimmed static export of the real J-BASE #2 v0.1.0 layout."""
        destination = self.work / f"export-fixture-{name}"
        (destination / f"artifacts/results/{suite}").mkdir(parents=True)
        sealed = {
            "git_sha": "1" * 40,
            "development_version": "v0.1.21-dev.synthetic",
            "artifact_tree_sha256": "2" * 64,
        }
        entries = [
            (
                f"results/{suite}/result.json",
                json.dumps(
                    {
                        "schema": "aquarium.vm-suite-result/v1",
                        "suite": suite,
                        "outcome": "pass",
                        "consumer_cleanup": "verified",
                        "candidate": sealed,
                    }
                ),
            ),
            (
                f"results/{suite}/inventory-before.json",
                json.dumps({"synthetic": "inventory-before"}),
            ),
        ]
        files = []
        result_artifacts = []
        for relative, content in entries:
            (destination / "artifacts" / relative).write_text(content)
            digest = hashlib.sha256(content.encode()).hexdigest()
            size_bytes = len(content.encode())
            files.append(
                {
                    "path": f"artifacts/{relative}",
                    "sha256": digest,
                    "size_bytes": size_bytes,
                }
            )
            result_artifacts.append(
                {"path": relative, "sha256": digest, "size_bytes": size_bytes}
            )
        log = "synthetic workload log\n"
        log_digest = hashlib.sha256(log.encode()).hexdigest()
        log_size = len(log.encode())
        (destination / "output.log").write_text(log)
        files.append(
            {"path": "output.log", "sha256": log_digest, "size_bytes": log_size}
        )
        result = {
            "schema": "haepari.result/v2",
            "job_id": "job-fixture-synthetic",
            "job_state": "finished",
            "final_verdict": "PASS",
            "workload_outcome": "pass",
            "cleanup_outcome": "verified",
            "evidence_completeness": "complete",
            "resource_availability": "available",
            "resource_id": "synthetic-resource",
            "lease_generation": 1,
            "native_exit_code": 0,
            "resource_revision": 1,
            "artifacts": result_artifacts,
            "logs": [
                {"path": "output.log", "sha256": log_digest, "size_bytes": log_size}
            ],
            "timings": {
                "admitted_at": "2026-10-24T00:00:00Z",
                "reserved_at": "2026-10-24T00:00:00Z",
                "adapter_steps": [{"step": "ssh-ready", "duration_millis": 1}],
                "phases": [
                    {
                        "phase": "run",
                        "started_at": "2026-10-24T00:00:00Z",
                        "ended_at": "2026-10-24T00:00:01Z",
                    }
                ],
            },
        }
        (destination / "result.json").write_text(json.dumps(result))
        (destination / "manifest.json").write_text(
            json.dumps(
                {
                    "schema": "haepari.artifact-manifest/v1",
                    "job_id": "job-fixture-synthetic",
                    "result": result,
                    "files": files,
                    "supplementary": [],
                }
            )
        )
        entry = {"job_id": "job-fixture-synthetic", "suite": suite}
        return destination, entry, [relative for relative, _ in entries], sealed

    def _squad_channel_export(self, fault):
        suite = "squad-channel"
        destination, entry, _, sealed = self._real_layout_export(fault, suite)
        prefix = f"results/{suite}"
        directory = destination / "artifacts" / prefix
        (directory / "inventory-before.json").unlink()

        def write(name, body):
            path = directory / name
            path.write_text(json.dumps(body))
            return hashlib.sha256(path.read_bytes()).hexdigest()

        case = "resume-review-evidence"
        fixture = "/guest/job/fixtures/squad-channel"
        binding = {
            "job": {"job_id": entry["job_id"]},
            "candidate": sealed,
            "fixture": fixture,
            "fixture_paths": {
                "released": fixture + "/released",
                "generation_2": fixture + "/gen2",
            },
            "fixture_sha256": "3" * 64,
            "profile_sha256": "4" * 64,
        }
        if fault == "all-fixture-paths":
            binding["fixture_paths"]["generation_2"] = fixture + "/released"
        aquarium = {"version": "0.1.23", "registration": "prior"}
        podway = {"binary_sha256": "5" * 64, "skill_tree_sha256": "6" * 64}
        before, after_upgrade = [{"path": "original"}], [{"path": "upgraded"}]
        paths = f"{prefix}/originals"
        evidence = b"original native evidence"
        evidence_ref = {
            "path": f"{paths}/evidence.log",
            "bytes": len(evidence),
            "sha256": hashlib.sha256(evidence).hexdigest(),
        }
        observations = {"captured": {"status": "pass", "evidence": [evidence_ref]}}
        baseline = {**binding, "outcome": "pass", "observations": observations}
        case_receipt = {**baseline, "case": case}
        if fault == "case-job":
            case_receipt["job"] = {"job_id": "foreign-job"}
        if fault == "case-fixture-paths":
            case_receipt["fixture_paths"] = {
                **binding["fixture_paths"],
                "released": "/foreign",
            }
        receipts = {
            "prepared.json": write(
                "prepared.json", {**binding, "aquarium": aquarium, "inventory": before}
            ),
            "fixture.json": write("fixture.json", binding),
            "released-baseline.json": write(
                "released-baseline.json",
                {**baseline, "aquarium": aquarium, "podway_release": podway},
            ),
            "candidate.json": write(
                "candidate.json", {**binding, "inventory": after_upgrade}
            ),
        }
        case_sha = write(f"{case}.json", case_receipt)
        originals = {
            f"{paths}/released-baseline.json": json.dumps(baseline).encode(),
            f"{paths}/{case}.json": json.dumps(case_receipt).encode(),
            evidence_ref["path"]: evidence,
        }
        members = [
            {"path": name, "size": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
            for name, raw in originals.items()
        ]
        if fault == "archive-count":
            members.extend(
                {"path": f"{paths}/{index}.log", "size": 0, "sha256": "7" * 64}
                for index in range(254)
            )
        if fault == "archive-size":
            members[0]["size"] = 64 * 1024 * 1024
        archive = directory / "originals.tar"
        with tarfile.open(archive, "w") as payload:
            for name, raw in originals.items():
                if fault == "archive-missing" and name == evidence_ref["path"]:
                    continue
                if fault == "archive-tamper" and name == evidence_ref["path"]:
                    raw = b"x" * len(raw)
                info = tarfile.TarInfo(name)
                info.size = len(raw)
                payload.addfile(info, io.BytesIO(raw))
        archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
        manifest_sha = write(
            "originals.manifest.json",
            {
                "schema": "aquarium.vm-evidence-archive/v1",
                "archive": "originals.tar",
                "archive_present": True,
                "sha256": archive_sha,
                "members": members,
                "missing_required": [],
                "required": sorted(row["path"] for row in members),
            },
        )
        stage_sha = write(
            "stage-evidence.json",
            {
                **binding,
                "receipts": receipts,
                "originals": {
                    "archive_sha256": archive_sha,
                    "manifest_sha256": manifest_sha,
                },
                "cases": {case: {"outcome": "pass", "sha256": case_sha}},
            },
        )
        cleanup_sha = write(
            "consumer-cleanup.json",
            {
                **binding,
                "stage_evidence_sha256": stage_sha,
                "consumer_cleanup": "verified",
                "aquarium": aquarium
                if fault != "aquarium-restore"
                else {"version": "candidate"},
                "podway_tools": podway
                if fault != "podway-restore"
                else {**podway, "skill_tree_sha256": "foreign"},
            },
        )
        inventories_sha = write(
            "inventories.json",
            {
                "before": before,
                "candidate": after_upgrade,
                "after": before if fault != "inventory-restore" else after_upgrade,
            },
        )
        write(
            "result.json",
            {
                **binding,
                "schema": "aquarium.vm-suite-result/v1",
                "suite": suite,
                "outcome": "pass",
                "consumer_cleanup": "verified",
                "evidence_sha256": {
                    "stage-evidence.json": stage_sha,
                    "consumer-cleanup.json": cleanup_sha,
                    "inventories.json": inventories_sha,
                },
            },
        )
        native_manifest = json.loads((destination / "manifest.json").read_bytes())
        native = native_manifest["result"]
        artifacts = [
            {
                "path": f"{prefix}/{file.name}",
                "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                "size_bytes": file.stat().st_size,
            }
            for file in sorted(directory.iterdir())
        ]
        native["artifacts"] = artifacts
        native_manifest["files"] = [
            *(
                {**artifact, "path": "artifacts/" + artifact["path"]}
                for artifact in artifacts
            ),
            *native["logs"],
        ]
        (destination / "result.json").write_text(json.dumps(native))
        (destination / "manifest.json").write_text(json.dumps(native_manifest))
        if fault == "missing-output":
            (directory / "originals.manifest.json").unlink()
        return (
            destination,
            entry,
            [artifact["path"] for artifact in artifacts],
            sealed,
            native,
        )

    def test_squad_channel_export_reconciles_originals_and_cleanup(self):
        module = self._load_host_wrapper_module("hw_squad_channel_export")
        for fault in (
            "none",
            "archive-count",
            "archive-size",
            "archive-tamper",
            "archive-missing",
            "missing-output",
            "case-job",
            "case-fixture-paths",
            "all-fixture-paths",
            "aquarium-restore",
            "podway-restore",
            "inventory-restore",
        ):
            with self.subTest(fault=fault):
                args = self._squad_channel_export(fault)
                with mock.patch.object(
                    module.tarfile, "open", wraps=module.tarfile.open
                ) as archive:
                    result = module._verify_export(*args)
                if fault in {"archive-count", "archive-size"}:
                    archive.assert_not_called()
                if fault == "none":
                    self.assertIsNotNone(result)
                    self.assertEqual(result[1]["outcome"], "pass")
                else:
                    self.assertIsNone(result)

    def _t232_runtime_export(self, module, fault):
        recipe = module.host_bundle.HERDR_RUNTIMES
        destination, entry, _, sealed = self._real_layout_export(
            f"herdr-{fault}", recipe.SUITE
        )
        prefix = f"results/{recipe.SUITE}"
        results = destination / "artifacts" / prefix
        work = results.with_name(recipe.WORK)
        work.mkdir()
        target = work
        candidate = {
            **sealed,
            "base_commit": sealed["git_sha"],
            "dirty_harness_snapshot": False,
        }
        profile = "a" * 64
        sealed["environment"] = {"profile_digest": profile}
        binding = {
            "job": {"job_id": entry["job_id"], "lease_generation": "1"},
            "candidate": candidate,
            "profile_sha256": profile,
        }

        def write(name, value):
            (target / name).write_text(json.dumps(value))

        entries = []
        phase = {
            "candidate_sha": candidate["git_sha"],
            "skills": {"herdr_runtime_binding": binding},
        }
        write("prepared.json", {**phase, "inventory": entries})
        if fault != "partial-candidate":
            write("candidate.json", phase)
        write(
            "consumer-cleanup.json",
            {
                **phase,
                "phase": "consumer-cleanup",
                "inventory": entries,
                "consumer_cleanup": "verified",
                "codex_owned_cache_observations": [],
            },
        )
        write(
            recipe.RECOVERED_INVENTORY,
            {
                **binding,
                "inventories": {
                    "post_cleanup": {
                        "entries": entries,
                        "phase": "post_cleanup",
                        "herdr_runtime_binding": binding,
                    }
                },
            },
        )
        write(
            "consumer-result.json",
            {
                **binding,
                "phase": "consumer-cleanup",
                "suite": recipe.SUITE,
                "outcome": "pass",
                "consumer_cleanup": "verified",
                "cleanup_sha256": recipe.digest(work / "consumer-cleanup.json"),
                "inventories_sha256": recipe.digest(work / recipe.RECOVERED_INVENTORY),
            },
        )
        cases = {}
        for case in recipe.CASE_IDS:
            member = f"originals/{case}/original.txt"
            path = work / member
            path.parent.mkdir(parents=True)
            path.write_text(f"{case} observed")
            cases[case] = [
                {
                    "outcome": "pass",
                    "reason": "",
                    "originals": {
                        member: {
                            "bytes": path.stat().st_size,
                            "sha256": recipe.digest(path),
                        }
                    },
                }
            ]
        if fault == "missing-case":
            del cases["standalone-core"]
        if fault == "unverified-case":
            cases["standalone-core"][0].update(
                outcome="unverified", reason="missing endpoint"
            )
        if fault == "unverified-restoration":
            receipt = recipe.document(work / "consumer-result.json")
            write("consumer-result.json", {**receipt, "consumer_cleanup": "unverified"})
        write(recipe.INDEX, {**binding, "cases": cases})
        with mock.patch.object(
            sys, "path", [str(REPOSITORY / "tests/vm/recipes"), *sys.path]
        ):
            recipe.stage_evidence(results, binding)
        target = results
        shutil.rmtree(work)

        native = json.loads((destination / "result.json").read_text())
        if fault == "foreign-job":
            native["job_id"] = "foreign"
            entry["job_id"] = native["job_id"]
        if fault == "foreign-lease":
            native["lease_generation"] = 2
        if fault == "foreign-profile":
            sealed["environment"]["profile_digest"] = "f" * 64
        if fault == "native-cleanup":
            native["cleanup_outcome"] = "failed"
        if fault == "stale-stage":
            stage = recipe.document(results / recipe.STAGE)
            stage["job"]["lease_generation"] = "2"
            write(recipe.STAGE, stage)
        if fault in {"restoration-job", "restoration-lease", "restoration-profile"}:
            cleanup = recipe.document(results / "consumer-cleanup.json")
            receipt = recipe.document(results / "consumer-result.json")
            inventories = recipe.document(results / "inventories.json")
            if fault == "restoration-job":
                cleanup["skills"]["herdr_runtime_binding"]["job"]["job_id"] = (
                    "other-job-on-same-candidate"
                )
                write("consumer-cleanup.json", cleanup)
                receipt["cleanup_sha256"] = recipe.digest(
                    results / "consumer-cleanup.json"
                )
            elif fault == "restoration-lease":
                receipt["job"]["lease_generation"] = "2"
            else:
                inventories["inventories"]["post_cleanup"]["herdr_runtime_binding"][
                    "profile_sha256"
                ] = "f" * 64
                write("inventories.json", inventories)
                receipt["inventories_sha256"] = recipe.digest(
                    results / "inventories.json"
                )
            write("consumer-result.json", receipt)
            # Keep every archive and file digest valid. The original scope is foreign.
            stage = recipe.document(results / recipe.STAGE)
            stage["evidence_sha256"].update(
                {name: recipe.digest(results / name) for name in recipe.RESTORATION}
            )
            write(recipe.STAGE, stage)
            result = recipe.document(results / "result.json")
            result["evidence_sha256"].update(
                {
                    **stage["evidence_sha256"],
                    recipe.STAGE: recipe.digest(results / recipe.STAGE),
                }
            )
            write("result.json", result)
        if fault == "member-pin":
            # Re-pin the delivery envelope while leaving an invalid member digest.
            manifest = recipe.document(results / recipe.MANIFEST)
            manifest["members"][0]["sha256"] = "f" * 64
            write(recipe.MANIFEST, manifest)
            stage = recipe.document(results / recipe.STAGE)
            stage["evidence_sha256"][recipe.MANIFEST] = recipe.digest(
                results / recipe.MANIFEST
            )
            write(recipe.STAGE, stage)
            result = recipe.document(results / "result.json")
            result["evidence_sha256"].update(
                {
                    name: recipe.digest(results / name)
                    for name in (recipe.STAGE, recipe.MANIFEST)
                }
            )
            write("result.json", result)

        required = [f"{prefix}/{name}" for name in recipe.OUTPUTS]
        missing = f"{prefix}/consumer-result.json"
        if fault in {
            "partial",
            "unexplained",
            "undelivered",
            "partial-tamper",
            "missing-stage",
            "partial-candidate",
        }:
            if fault == "missing-stage":
                missing = f"{prefix}/{recipe.STAGE}"
            else:
                if fault == "partial-candidate":
                    missing = f"{prefix}/candidate.json"
                native.update(
                    final_verdict="INCOMPLETE",
                    evidence_completeness="partial",
                    native_exit_code=3,
                )
                if fault != "unexplained":
                    native["evidence_gaps"] = [
                        {"path": missing, "reason": "required_output_absent"}
                    ]
            if fault not in {"undelivered", "partial-candidate"}:
                (destination / "artifacts" / missing).unlink()

        manifest_path = destination / "manifest.json"
        manifest = json.loads(manifest_path.read_text())
        native["artifacts"] = []
        manifest["files"] = list(native["logs"])
        for relative in required:
            path = destination / "artifacts" / relative
            if path.is_file():
                item = {
                    "path": relative,
                    "sha256": recipe.digest(path),
                    "size_bytes": path.stat().st_size,
                }
                native["artifacts"].append(item)
                if not (fault == "undelivered" and relative == missing):
                    manifest["files"].append({**item, "path": f"artifacts/{relative}"})
        if fault == "partial-tamper":
            (destination / "output.log").write_text("bad log")
        manifest.update(job_id=entry["job_id"], result=native)
        manifest_path.write_text(json.dumps(manifest))
        (destination / "result.json").write_text(json.dumps(native))
        return destination, entry, required, sealed, native

    def test_herdr_partial_install_restoration_is_independently_verified(self):
        module = self._load_host_wrapper_module("hw_herdr_partial_candidate")
        partial, result = module._verify_export(
            *self._t232_runtime_export(module, "partial-candidate")
        )
        self.assertTrue(partial)
        self.assertEqual(result["outcome"], "incomplete")
        self.assertEqual(result["candidate_verification"], "unobserved")
        self.assertEqual(result["consumer_cleanup"], "verified")

    def test_podway_partial_install_restoration_is_independently_verified(self):
        module = self._load_host_wrapper_module("hw_podway_partial_candidate")
        suite = "podway-upgrade"
        for fault in ("none", "changed-inventory", "foreign-lease", "forged-baseline"):
            with self.subTest(fault=fault):
                destination, entry, _, candidate = self._real_layout_export(
                    f"podway-partial-{fault}", suite
                )
                prefix = f"results/{suite}"
                rows = destination / "artifacts" / prefix
                (rows / "inventory-before.json").unlink()
                native_path = destination / "result.json"
                native = json.loads(native_path.read_text())
                run = destination.parent
                bundle = run / "bundle"
                profile = "profile/stable.json"
                (bundle / profile).parent.mkdir(parents=True, exist_ok=True)
                (bundle / profile).write_text('{"profile_id":"sealed-stable"}')
                candidate_profile = "a" * 64
                stable_profile = hashlib.sha256(
                    (bundle / profile).read_bytes()
                ).hexdigest()
                sealed = {
                    **candidate,
                    "environment": {"profile_digest": candidate_profile},
                    "input": {
                        "root": str(bundle),
                        "selected_files": [profile],
                        "inventory_digest": module.host_bundle.tree_sha256(
                            bundle, [profile]
                        ),
                    },
                }
                if fault == "forged-baseline":
                    stable_profile = "b" * 64
                phase = {
                    "job": {"job_id": entry["job_id"], "lease_generation": "1"},
                    "candidate_sha": candidate["git_sha"],
                    "suite": suite,
                    "stable_profile_sha256": stable_profile,
                    "candidate_profile_sha256": candidate_profile,
                    "inventory": [{"path": "podway", "sha256": "c" * 64}],
                    "tools": dict.fromkeys(
                        (
                            "binary_sha256",
                            "skill_tree_sha256",
                            "paired_skill_tree_sha256",
                        ),
                        "pinned",
                    ),
                    "skills": {
                        "scopes": [{"scope": "codex-rules"}],
                        "effective_configuration": {"skill": True},
                    },
                }
                outcome = {
                    "consumer_cleanup": "verified",
                    "candidate_verification": "unobserved",
                }
                cleanup = {**phase, **outcome, "phase": "consumer-cleanup"}
                if fault == "changed-inventory":
                    cleanup["inventory"] = []
                if fault == "foreign-lease":
                    cleanup["job"] = {**phase["job"], "lease_generation": "2"}
                documents = {
                    "prepared.json": {**phase, "phase": "prepare"},
                    "consumer-cleanup.json": cleanup,
                    "inventories.json": {
                        "inventories": {
                            key: {
                                "phase": key,
                                "entries": row["inventory"],
                                "profile_digest": stable_profile,
                            }
                            for key, row in (
                                ("before", phase),
                                ("post_cleanup", cleanup),
                            )
                        }
                    },
                    "result.json": {
                        "schema": "aquarium.vm-suite-result/v1",
                        "suite": suite,
                        "candidate": candidate,
                        "outcome": "fail",
                        **outcome,
                    },
                }
                artifacts = []
                for name, row in documents.items():
                    raw = json.dumps(row).encode()
                    (rows / name).write_bytes(raw)
                    artifacts.append(
                        {
                            "path": f"{prefix}/{name}",
                            "sha256": hashlib.sha256(raw).hexdigest(),
                            "size_bytes": len(raw),
                        }
                    )
                missing = f"{prefix}/candidate.json"
                native.update(
                    artifacts=artifacts,
                    evidence_gaps=[
                        {"path": missing, "reason": "required_output_absent"}
                    ],
                    evidence_completeness="partial",
                    workload_outcome="fail",
                    final_verdict="FAIL",
                    native_exit_code=1,
                )
                native_path.write_text(json.dumps(native))
                manifest_path = destination / "manifest.json"
                manifest = json.loads(manifest_path.read_text())
                manifest.update(
                    result=native,
                    files=native["logs"]
                    + [
                        {**row, "path": f"artifacts/{row['path']}"} for row in artifacts
                    ],
                )
                manifest_path.write_text(json.dumps(manifest))
                result = module._verify_export(
                    destination,
                    entry,
                    [*(row["path"] for row in artifacts), missing],
                    sealed,
                    native,
                )
                if fault == "none":
                    self.assertEqual(result, (True, documents["result.json"]))
                else:
                    self.assertIsNone(result)
                if fault in {"none", "forged-baseline"}:
                    outputs = [*(row["path"] for row in artifacts), missing]

                    def verify_export(
                        _binary,
                        _run,
                        entry,
                        required,
                        candidate_input,
                        detail,
                        destination=destination,
                    ):
                        verified = module._verify_export(
                            destination, entry, required, candidate_input, detail
                        )
                        return None if verified is None else verified[1]

                    with (
                        mock.patch.object(module, "save"),
                        mock.patch.object(
                            module,
                            "read_spec",
                            return_value={
                                "workload": {"required_outputs": outputs},
                                "environment": sealed["environment"],
                                "input": sealed["input"],
                            },
                        ),
                        mock.patch.object(
                            module, "export_results", side_effect=verify_export
                        ),
                    ):
                        module.settle_suite_result(
                            "unused",
                            run,
                            {
                                "installation_binding": {
                                    "candidate_git_sha": candidate["git_sha"],
                                    "development_version": candidate[
                                        "development_version"
                                    ],
                                    "artifact_tree_sha256": candidate[
                                        "artifact_tree_sha256"
                                    ],
                                }
                            },
                            entry,
                            "FAIL",
                            1,
                            native,
                        )
                    self.assertEqual(
                        entry["observation"]["consumer_cleanup"],
                        "verified" if fault == "none" else "unverified",
                    )

    def test_t232_runtime_export_reconciles_staging_restoration_and_native_identity(
        self,
    ):
        module = self._load_host_wrapper_module("hw_herdr_runtime_export")
        for fault in (
            "none",
            "missing-case",
            "unverified-case",
            "unverified-restoration",
            "restoration-job",
            "restoration-lease",
            "restoration-profile",
            "foreign-job",
            "foreign-lease",
            "foreign-profile",
            "native-cleanup",
            "stale-stage",
            "member-pin",
            "missing-stage",
        ):
            with self.subTest(fault=fault):
                verified = module._verify_export(
                    *self._t232_runtime_export(module, fault)
                )
                if fault == "none":
                    self.assertEqual(verified[1]["outcome"], "pass")
                    self.assertFalse(verified[0])
                else:
                    self.assertIsNone(verified)

    def test_t232_native_partial_export_retains_guest_log_and_available_originals(self):
        module = self._load_host_wrapper_module("hw_herdr_runtime_partial")
        for fault in ("partial", "unexplained", "undelivered", "partial-tamper"):
            with self.subTest(fault=fault):
                args = self._t232_runtime_export(module, fault)
                self.assertEqual(
                    module._verify_export(*args),
                    (True, None) if fault == "partial" else None,
                )
                if fault != "partial":
                    continue
                destination, entry, required, sealed, native = args
                run = self.work / "herdr-runtime-resume"
                run.mkdir()
                destination.rename(run / f"export-{entry['suite']}")
                record = {
                    "jobs": [entry],
                    "installation_binding": {
                        "candidate_git_sha": sealed["git_sha"],
                        "development_version": sealed["development_version"],
                        "artifact_tree_sha256": sealed["artifact_tree_sha256"],
                    },
                }
                spec = {
                    "workload": {"required_outputs": required},
                    "environment": sealed["environment"],
                }
                with (
                    mock.patch.object(module, "read_spec", return_value=spec),
                    mock.patch.object(module, "invoke") as invoke,
                    mock.patch.object(module, "report") as report,
                ):
                    self.assertEqual(
                        module.settle_suite_result(
                            "no-controller", run, record, entry, "INCOMPLETE", 3, native
                        ),
                        ("INCOMPLETE", 3),
                    )
                invoke.assert_not_called()
                report.assert_any_call(
                    "export-reuse",
                    suite=entry["suite"],
                    destination=str(run / f"export-{entry['suite']}"),
                    partial=True,
                )
                self.assertEqual(
                    entry["observation"]["evidence_gaps"], native["evidence_gaps"]
                )
                self.assertEqual(entry["observation"]["consumer_cleanup"], "unverified")

    def test_c21_real_layout_export_fixture_accepted(self):
        module = self._load_host_wrapper_module("hw_export_verify")
        destination, entry, required, sealed = self._real_layout_export("accept")
        terminal = json.loads((destination / "result.json").read_text())
        self.assertIsNotNone(
            module._verify_export(destination, entry, required, sealed, terminal)
        )

    def test_native_partial_export_preserves_original_result_and_run(self):
        run_dir, state = self.scenario("partial-export")
        self.doctor_ok(state)
        self.submit_ok(state)
        detail = {"final_verdict": "INCOMPLETE"}
        self.respond(state, 3, envelope("wait", detail), match="wait")
        result = self.invoke_wrapper(run_dir, state, FAKE_EXPORT_GUEST_LOG_GAP="1")
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn('"kind": "export"', result.stdout)
        self.assertIn('"partial": true', result.stdout)
        before = json.loads((run_dir / "run.json").read_text())
        observation = before["jobs"][0]["observation"]
        self.assertEqual(observation["final_verdict"], "INCOMPLETE")
        self.assertEqual(observation["evidence_completeness"], "partial")
        self.assertEqual(observation["consumer_cleanup"], "verified")
        self.assertEqual(
            observation["evidence_gaps"],
            [{"path": "output.log", "reason": "guest_log_uncollected"}],
        )
        self.respond(state, 3, envelope("wait", detail), match="wait")
        resumed = self.invoke_wrapper(
            run_dir,
            state,
            FAKE_EXPORT_GUEST_LOG_GAP="1",
            HAEPARI_HOME=self.work / "relocated-controller",
        )
        self.assertEqual(resumed.returncode, 3, resumed.stdout)
        self.assertIn('"kind": "export-reuse"', resumed.stdout)
        after = json.loads((run_dir / "run.json").read_text())
        self.assertEqual(after["controller_home"], before["controller_home"])
        self.assertEqual(after["installation_id"], before["installation_id"])
        self.assertEqual(
            after["jobs"][0]["request_key"], before["jobs"][0]["request_key"]
        )
        self.assertEqual(after["jobs"][0]["job_id"], before["jobs"][0]["job_id"])
        self.assertEqual(
            sum(row["argv"][0] == "submit" for row in self.log_entries(state)), 1
        )

    def test_partial_export_refuses_unexplained_loss_and_preserves_missing_outputs(
        self,
    ):
        for fault, overrides, expected_kind in (
            (
                "no-gap",
                {"FAKE_EXPORT_GUEST_LOG_GAP": "undeclared"},
                "export-unverified",
            ),
            (
                "changed-result",
                {"FAKE_EXPORT_CHANGED_VERDICT": "1"},
                "export-unverified",
            ),
            ("changed-file", {"FAKE_EXPORT_DIGEST_DRIFT": "1"}, "export-unverified"),
            ("missing-output", {"FAKE_EXPORT_INCOMPLETE": "1"}, "export"),
        ):
            with self.subTest(fault=fault):
                run_dir, state = self.scenario(fault)
                self.doctor_ok(state)
                self.submit_ok(state)
                self.respond(
                    state,
                    3,
                    envelope("wait", {"final_verdict": "INCOMPLETE"}),
                    match="wait",
                )
                result = self.invoke_wrapper(
                    run_dir,
                    state,
                    **{"FAKE_EXPORT_GUEST_LOG_GAP": "1", **overrides},
                )
                self.assertEqual(result.returncode, 3, result.stdout)
                self.assertIn(f'"kind": "{expected_kind}"', result.stdout)
                self.assertTrue((run_dir / "export-install/manifest.json").is_file())
                record = json.loads((run_dir / "run.json").read_text())
                self.assertEqual(
                    record["jobs"][0]["observation"]["consumer_cleanup"], "unverified"
                )

    def test_submission_requires_explicit_root_and_observed_installation(self):
        for home in ("", "relative-controller"):
            with self.subTest(home=home):
                run_dir, state = self.scenario("unselected-controller")
                result = self.invoke_wrapper(run_dir, state, HAEPARI_HOME=home)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("HAEPARI_HOME", result.stdout)
                self.assertFalse((state / "log.jsonl").exists())
        run_dir, state = self.scenario("unobserved-controller")
        self.respond(
            state,
            0,
            envelope("doctor", {"schema": "haepari.doctor/v1", "ready": True}),
            match="doctor",
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("installation identity", result.stdout)
        self.assertEqual(
            [entry["argv"][0] for entry in self.log_entries(state)], ["doctor"]
        )
        self.assertFalse((run_dir / "run.json").exists())

    def test_c22_export_manifests_match_haepari_skeleton(self):
        # The committed skeleton is the real v0.1.0 manifest's key shape;
        # both the static fixture and the fake CLI's export must match it
        # exactly, so the offline tests stay bound to the real layout.
        skeleton = json.loads(EXPORT_SKELETON_PATH.read_text())
        destination, _entry, _required, _sealed = self._real_layout_export("skeleton")
        fixture_manifest = json.loads((destination / "manifest.json").read_text())
        self.assertEqual(export_manifest_skeleton(fixture_manifest), skeleton)
        run_dir = self.work / "skeleton-fake-run"
        run_dir.mkdir()
        run_dir.joinpath("run.json").write_text(
            json.dumps(
                {
                    "jobs": [{"suite": "baseline", "job_id": "job-skeleton"}],
                    "installation_binding": {},
                }
            )
        )
        run_dir.joinpath("spec-0.json").write_text(
            json.dumps(
                {"workload": {"required_outputs": ["results/baseline/result.json"]}}
            )
        )
        state = self.work / "skeleton-fake-state"
        state.mkdir(exist_ok=True)
        export_dir = self.work / "skeleton-fake-export"
        environment = dict(
            os.environ,
            HAEPARI=str(self.fake),
            FAKE_HAEPARI_STATE=str(state),
            AQUARIUM_VM_RUN_DIR=str(run_dir),
        )
        result = subprocess.run(
            [
                sys.executable,
                str(self.fake),
                "export",
                "job-skeleton",
                "--to",
                str(export_dir),
                "--json",
            ],
            env=environment,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        fake_manifest = json.loads((export_dir / "manifest.json").read_text())
        self.assertEqual(export_manifest_skeleton(fake_manifest), skeleton)

    def _rewrite_manifest(self, destination: Path, mutate) -> None:
        path = destination / "manifest.json"
        manifest = json.loads(path.read_text())
        mutate(manifest)
        path.write_text(json.dumps(manifest))

    def _verify_fixture(self, name: str, plant=None) -> bool:
        module = self._load_host_wrapper_module(f"hw_reject_{name}")
        destination, entry, required, sealed = self._real_layout_export(name)
        terminal = json.loads((destination / "result.json").read_text())
        if plant is not None:
            plant(destination)
        return (
            module._verify_export(destination, entry, required, sealed, terminal)
            is not None
        )

    def _append_file_entry(self, destination: Path, entry: dict) -> None:
        self._rewrite_manifest(
            destination, lambda manifest: manifest["files"].append(entry)
        )

    def test_c23_traversal_path_rejected(self):
        def plant(destination):
            outside = destination.parent / "outside.json"
            outside.write_text("outside\n")
            self.addCleanup(outside.unlink)
            self._append_file_entry(
                destination,
                {
                    "path": "artifacts/../../outside.json",
                    "sha256": hashlib.sha256(b"outside\n").hexdigest(),
                    "size_bytes": len(b"outside\n"),
                },
            )

        self.assertFalse(self._verify_fixture("c23-traversal", plant))

    def test_c23_artifacts_directory_symlink_rejected(self):
        def plant(destination):
            tree = destination / "artifacts"
            moved = destination.parent / f"{destination.name}-moved-artifacts"
            tree.rename(moved)
            (destination / "artifacts").symlink_to(moved)

        self.assertFalse(self._verify_fixture("c23-dirsymlink", plant))

    def test_c23_symlinked_leaf_rejected(self):
        def plant(destination):
            leaf = destination / "artifacts/results/baseline/inventory-before.json"
            leaf.unlink()
            leaf.symlink_to("../../../../output.log")

        self.assertFalse(self._verify_fixture("c23-leafsym", plant))

    def test_c23_absolute_path_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-absolute",
                lambda destination: self._append_file_entry(
                    destination,
                    {"path": "/outside.json", "sha256": "0" * 64, "size_bytes": 1},
                ),
            )
        )

    def test_c23_backslash_path_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-backslash",
                lambda destination: self._append_file_entry(
                    destination,
                    {
                        "path": "artifacts/Results\\Baseline\\result.json",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    },
                ),
            )
        )

    def test_c23_nul_path_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-nul",
                lambda destination: self._append_file_entry(
                    destination,
                    {
                        "path": "artifacts/Results\x00Baseline/result.json",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    },
                ),
            )
        )

    def test_c23_dot_slash_path_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-dotslash",
                lambda destination: self._append_file_entry(
                    destination,
                    {
                        "path": "artifacts/./baseline/result.json",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    },
                ),
            )
        )

    def test_c23_trailing_slash_path_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-trailing",
                lambda destination: self._append_file_entry(
                    destination,
                    {
                        "path": "artifacts/results/baseline/result.json/",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    },
                ),
            )
        )

    def test_c23_case_folded_duplicate_paths_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-casedup",
                lambda destination: self._append_file_entry(
                    destination,
                    {
                        "path": "artifacts/Results/baseline/result.json",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    },
                ),
            )
        )

    def test_c23_list_manifest_rejected(self):
        def plant(destination):
            (destination / "manifest.json").write_text("[]")

        self.assertFalse(self._verify_fixture("c23-listmanifest", plant))

    def test_c23_null_file_entry_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-nullentry",
                lambda destination: self._rewrite_manifest(
                    destination, lambda manifest: manifest.__setitem__("files", [None])
                ),
            )
        )

    def test_c23_non_dict_result_rejected(self):
        self.assertFalse(
            self._verify_fixture(
                "c23-badresult",
                lambda destination: self._rewrite_manifest(
                    destination,
                    lambda manifest: manifest.__setitem__("result", "not-a-dict"),
                ),
            )
        )

    def test_c23_string_size_bytes_rejected(self):
        def plant(destination):
            self._rewrite_manifest(
                destination,
                lambda manifest: manifest["files"][1].__setitem__("size_bytes", "12"),
            )

        self.assertFalse(self._verify_fixture("c23-strsize", plant))

    def test_c23_bool_size_bytes_rejected(self):
        def plant(destination):
            self._rewrite_manifest(
                destination,
                lambda manifest: manifest["result"]["artifacts"][1].__setitem__(
                    "size_bytes", True
                ),
            )
            # Keep the exported result equal so the rejection comes from
            # the entry's type check, not from result equality.
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c23-boolsize", plant))

    def test_c25_invalid_artifact_path_rejected(self):
        # An invalid result.artifacts[] path is rejected even when no
        # required output uses it.
        def plant(destination):
            def mutate(manifest):
                manifest["result"]["artifacts"].append(
                    {"path": "../outside.json", "sha256": "0" * 64, "size_bytes": 1}
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c25-badartpath", plant))

    def test_c25_case_folded_duplicate_artifact_paths_rejected(self):
        def plant(destination):
            def mutate(manifest):
                manifest["result"]["artifacts"].append(
                    {
                        "path": "Results/baseline/inventory-before.json",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    }
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c25-artcasedup", plant))

    def test_c26_non_required_file_size_mismatch_rejected(self):
        # output.log carries a correct digest but a wrong size_bytes: the
        # manifest is inconsistent evidence even for non-required files.
        def plant(destination):
            self._rewrite_manifest(
                destination,
                lambda manifest: next(
                    item for item in manifest["files"] if item["path"] == "output.log"
                ).__setitem__("size_bytes", 999999),
            )

        self.assertFalse(self._verify_fixture("c26-logsiz", plant))

    def test_c26_undeclared_delivery_missing_from_files_rejected(self):
        # A declared non-required artifact that files[] does not deliver is
        # inconsistent evidence.
        def plant(destination):
            def mutate(manifest):
                manifest["result"]["artifacts"].append(
                    {
                        "path": "results/baseline/extra.json",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    }
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c26-undelivered", plant))

    def test_c26_artifact_digest_disagreement_rejected(self):
        # A declared non-required artifact is delivered by files[] with the
        # matching on-disk digest, but result.artifacts[] disagrees with it.
        def plant(destination):
            content = "extra output\n"
            leaf = destination / "artifacts/results/baseline/extra.json"
            leaf.write_text(content)
            digest = hashlib.sha256(content.encode()).hexdigest()
            size = len(content.encode())

            def mutate(manifest):
                manifest["files"].append(
                    {
                        "path": "artifacts/results/baseline/extra.json",
                        "sha256": digest,
                        "size_bytes": size,
                    }
                )
                manifest["result"]["artifacts"].append(
                    {
                        "path": "results/baseline/extra.json",
                        "sha256": "0" * 64,
                        "size_bytes": size,
                    }
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c26-artdisagree", plant))

    def test_c27_undeclared_artifact_delivery_rejected(self):
        # files[] delivers an artifact with a correct digest and size that
        # result.artifacts[] never declared: not a closed mapping.
        def plant(destination):
            content = "undeclared output\n"
            leaf = destination / "artifacts/results/baseline/extra.json"
            leaf.write_text(content)

            self._append_file_entry(
                destination,
                {
                    "path": "artifacts/results/baseline/extra.json",
                    "sha256": hashlib.sha256(content.encode()).hexdigest(),
                    "size_bytes": len(content.encode()),
                },
            )

        self.assertFalse(self._verify_fixture("c27-undeclared-art", plant))

    def test_c27_undeclared_log_delivery_rejected(self):
        # files[] carries output.log while result.logs declares nothing:
        # an undeclared delivery.
        def plant(destination):
            self._rewrite_manifest(
                destination,
                lambda manifest: manifest["result"].__setitem__("logs", []),
            )
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c27-undeclared-log", plant))

    def test_c27_declared_log_missing_from_files_rejected(self):
        # A declared log that files[] does not deliver.
        def plant(destination):
            def mutate(manifest):
                manifest["result"]["logs"].append(
                    {
                        "path": "recovery-scratch.log",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    }
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c27-missing-log", plant))

    def test_c27_declared_log_digest_disagreement_rejected(self):
        # A declared log is delivered by files[] with the matching on-disk
        # digest and size, but result.logs[] disagrees with the digest.
        def plant(destination):
            content = "scratch log\n"
            (destination / "recovery-scratch.log").write_text(content)
            digest = hashlib.sha256(content.encode()).hexdigest()
            size = len(content.encode())

            def mutate(manifest):
                manifest["files"].append(
                    {
                        "path": "recovery-scratch.log",
                        "sha256": digest,
                        "size_bytes": size,
                    }
                )
                manifest["result"]["logs"].append(
                    {
                        "path": "recovery-scratch.log",
                        "sha256": "0" * 64,
                        "size_bytes": size,
                    }
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c27-logdisagree", plant))

    def test_c27_non_list_logs_rejected(self):
        def plant(destination):
            self._rewrite_manifest(
                destination,
                lambda manifest: manifest["result"].__setitem__("logs", "none"),
            )
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c27-badlogs", plant))

    def test_c28_declared_log_under_artifacts_accepted(self):
        # A log declared at artifacts/extra.log and delivered with matching
        # size and digest is a permitted membership: accepted.
        def plant(destination):
            content = "extra log\n"
            (destination / "artifacts/extra.log").write_text(content)
            digest = hashlib.sha256(content.encode()).hexdigest()
            size = len(content.encode())

            def mutate(manifest):
                manifest["files"].append(
                    {
                        "path": "artifacts/extra.log",
                        "sha256": digest,
                        "size_bytes": size,
                    }
                )
                manifest["result"]["logs"].append(
                    {
                        "path": "artifacts/extra.log",
                        "sha256": digest,
                        "size_bytes": size,
                    }
                )

            self._rewrite_manifest(destination, mutate)
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        module = self._load_host_wrapper_module("hw_export_log_under_artifacts")
        destination, entry, required, sealed = self._real_layout_export(
            "c28-logunderart"
        )
        plant(destination)
        terminal = json.loads((destination / "result.json").read_text())
        self.assertIsNotNone(
            module._verify_export(destination, entry, required, sealed, terminal)
        )

    def test_c28_malformed_consumer_claim_records_unverified(self):
        # A bound, checksummed suite result with a non-string
        # consumer_cleanup claim records unverified and blocks acceptance
        # through the normal result path (exit 3), never exit 2.
        for index, knob in enumerate(
            ("FAKE_EXPORT_CONSUMER_LIST", "FAKE_EXPORT_CONSUMER_DICT")
        ):
            with self.subTest(knob=knob):
                run_dir, state = self.scenario(f"c28-claim{index}")
                self.doctor_ok(state)
                self.submit_ok(state)
                self.respond(
                    state,
                    0,
                    envelope("wait", {"final_verdict": "PASS"}),
                    match="wait",
                )
                result = self.invoke_wrapper(run_dir, state, **{knob: "1"})
                self.assertEqual(result.returncode, 3, result.stdout)
                self.assertIn('"consumer_cleanup": "unverified"', result.stdout)
                self.assertIn('"final_verdict": "PASS"', result.stdout)
                self.assertIn('"acceptance": "blocked"', result.stdout)

    def test_c25_surrogate_path_rejected(self):
        # A lone surrogate passes lexical checks but cannot be encoded for
        # the filesystem; verification must reject it without raising.
        self.assertFalse(
            self._verify_fixture(
                "c25-surrogate",
                lambda destination: self._append_file_entry(
                    destination,
                    {
                        "path": "artifacts/\ud800",
                        "sha256": "0" * 64,
                        "size_bytes": 1,
                    },
                ),
            )
        )

    def test_c25_surrogate_manifest_reconnect_falls_back_to_fresh(self):
        run_dir, state = self.scenario("c25-fallback")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        first = self.invoke_wrapper(run_dir, state)
        self.assertEqual(first.returncode, 0, first.stdout)
        # Plant a lone-surrogate path in the verified export's manifest,
        # then reconnect: the wrapper must preserve it untouched and export
        # fresh to -r2 instead of crashing.
        rejected = run_dir / "export-install"
        self._append_file_entry(
            rejected,
            {"path": "artifacts/\ud800", "sha256": "0" * 64, "size_bytes": 1},
        )
        before = sorted(
            path.read_bytes() for path in rejected.rglob("*") if path.is_file()
        )
        self.doctor_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 0, result.stdout)
        after = sorted(
            path.read_bytes() for path in rejected.rglob("*") if path.is_file()
        )
        self.assertEqual(after, before)
        fresh = run_dir / "export-install-r2"
        self.assertTrue((fresh / "manifest.json").is_file())
        self.assertIn("export-install-r2", result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)

    def test_c35_changed_spec_on_reconnect_refused(self):
        run_dir, state = self.scenario("c35-spec-drift")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 0, result.stdout)
        entry = json.loads((run_dir / "run.json").read_text())["jobs"][0]
        spec_path = run_dir / entry["spec"]
        spec_path.write_text(spec_path.read_text() + "\n")
        module = self._load_host_wrapper_module("hw_refusal_spec")
        with self.assertRaises(module.Refusal) as raised:
            module.read_spec(run_dir, entry)
        self.assertIn("the saved spec changed", str(raised.exception))

    def test_c35_resume_and_record_mismatches_refused(self):
        module = self._load_host_wrapper_module("hw_refusal_record")
        args = types.SimpleNamespace(
            resource="synthetic-resource", suite="install", mode="auto"
        )
        record = {
            "resource": "synthetic-resource",
            "suite": "install",
            "mode": "auto",
            "declared_suites": ["install"],
            "jobs": [
                {
                    "suite": "install",
                    "spec": "spec-0.json",
                    "request_key": "key-0",
                    "submission_started": True,
                    "spec_sha256": "a" * 64,
                }
            ],
        }
        module.validate_record(record, args)
        mismatched = dict(record, resource="another-resource")
        with self.assertRaises(module.Refusal) as raised:
            module.validate_record(mismatched, args)
        self.assertIn("resume requires the original resource", str(raised.exception))
        incomplete = dict(record, declared_suites=["install", "baseline"])
        with self.assertRaises(module.Refusal) as raised:
            module.validate_record(incomplete, args)
        self.assertIn("membership is incomplete", str(raised.exception))
        broken_binding = json.loads(json.dumps(record))
        broken_binding["jobs"][0]["request_key"] = "not a key!"
        with self.assertRaises(module.Refusal) as raised:
            module.validate_record(broken_binding, args)
        self.assertIn("saved Job binding is invalid", str(raised.exception))

    def test_optional_baseline_profile_keeps_exact_sealed_bytes_on_resume(self):
        module = self._load_host_wrapper_module("hw_baseline_profile")
        root = Path(tempfile.mkdtemp(dir=self.work)).resolve()
        source = root / "baseline.json"
        source.write_bytes(b'{"explicitly":"synthetic profile"}\n')
        sealed = root / "bundle/profile/stable.json"
        sealed.parent.mkdir(parents=True)
        sealed.write_bytes(source.read_bytes())
        args = types.SimpleNamespace(
            resource="r",
            suite="manual-hold",
            mode="manual",
            run_dir=str(root),
            baseline_profile=str(source),
        )
        record = {
            "resource": "r",
            "suite": "manual-hold",
            "mode": "manual",
            "declared_suites": ["manual-hold"],
            "jobs": [
                {
                    "suite": "manual-hold",
                    "spec": "spec-0.json",
                    "request_key": "saved-key",
                    "submission_started": True,
                    "spec_sha256": "a" * 64,
                }
            ],
        }
        module.validate_record(record, args)
        source.write_bytes(source.read_bytes() + b" ")
        with self.assertRaises(module.Refusal):
            module.validate_record(record, args)
        with mock.patch.dict(
            os.environ,
            {
                "AQUARIUM_VM_BASELINE_PROFILE": str(source),
                "AQUARIUM_VM_MODE": "manual",
                "AQUARIUM_VM_SUITE": "manual-hold",
            },
        ):
            self.assertEqual(module.parse_arguments().baseline_profile, str(source))

    def test_four_host_qualification_export_reconciles_hosts_and_cleanup(self):
        module = self._load_host_wrapper_module("hw_four_host_export")
        suite = "four-host-qualification"
        for fault in (
            "none",
            "host-restore",
            "aquarium-restore",
            "inventory-restore",
        ):
            with self.subTest(fault=fault):
                destination, entry, _, sealed = self._real_layout_export(fault, suite)
                prefix = f"results/{suite}"
                directory = destination / "artifacts" / prefix
                (directory / "inventory-before.json").unlink()

                def write(name, body, target_dir=directory):
                    path = target_dir / name
                    path.write_text(json.dumps(body))
                    return hashlib.sha256(path.read_bytes()).hexdigest()

                case = "four-host-coexistence-discovery"
                fixture = f"/guest/job/fixtures/{suite}"
                binding = {
                    "job": {"job_id": entry["job_id"]},
                    "candidate": sealed,
                    "fixture": fixture,
                    "fixture_paths": {
                        "released": fixture + "/released",
                        "generation_2": fixture + "/gen2",
                    },
                    "fixture_sha256": "3" * 64,
                    "profile_sha256": "4" * 64,
                }
                aquarium = {"primary_host": "agy", "version": "0.1.23"}
                hosts = {
                    "agy": {"version": "agy 1.0"},
                    "claude": {"version": "claude 1.0"},
                    "codex": {"version": "codex-cli 0.172.0"},
                    "zcode": {"version": "zcode 0.18.0"},
                }
                before, after_upgrade = [{"path": "original"}], [{"path": "upgraded"}]
                paths = f"{prefix}/originals"
                evidence = b"original four-host evidence"
                evidence_ref = {
                    "path": f"{paths}/evidence.log",
                    "bytes": len(evidence),
                    "sha256": hashlib.sha256(evidence).hexdigest(),
                }
                observations = {
                    "captured": {"status": "pass", "evidence": [evidence_ref]}
                }
                baseline = {**binding, "outcome": "pass", "observations": observations}
                case_receipt = {**baseline, "case": case}
                receipts = {
                    "prepared.json": write(
                        "prepared.json",
                        {
                            **binding,
                            "aquarium": aquarium,
                            "hosts": hosts,
                            "inventory": before,
                        },
                    ),
                    "fixture.json": write("fixture.json", binding),
                    "released-baseline.json": write(
                        "released-baseline.json",
                        {**baseline, "aquarium": aquarium, "hosts": hosts},
                    ),
                    "candidate.json": write(
                        "candidate.json",
                        {**binding, "inventory": after_upgrade},
                    ),
                }
                case_sha = write(f"{case}.json", case_receipt)
                originals = {
                    f"{paths}/released-baseline.json": json.dumps(baseline).encode(),
                    f"{paths}/{case}.json": json.dumps(case_receipt).encode(),
                    evidence_ref["path"]: evidence,
                }
                members = [
                    {
                        "path": name,
                        "size": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest(),
                    }
                    for name, raw in originals.items()
                ]
                archive = directory / "originals.tar"
                with tarfile.open(archive, "w") as payload:
                    for name, raw in originals.items():
                        info = tarfile.TarInfo(name)
                        info.size = len(raw)
                        payload.addfile(info, io.BytesIO(raw))
                archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
                manifest_sha = write(
                    "originals.manifest.json",
                    {
                        "schema": "aquarium.vm-evidence-archive/v1",
                        "archive": "originals.tar",
                        "archive_present": True,
                        "sha256": archive_sha,
                        "members": members,
                        "missing_required": [],
                        "required": sorted(row["path"] for row in members),
                    },
                )
                stage_sha = write(
                    "stage-evidence.json",
                    {
                        **binding,
                        "receipts": receipts,
                        "originals": {
                            "archive_sha256": archive_sha,
                            "manifest_sha256": manifest_sha,
                        },
                        "cases": {case: {"outcome": "pass", "sha256": case_sha}},
                    },
                )
                cleanup_sha = write(
                    "consumer-cleanup.json",
                    {
                        **binding,
                        "stage_evidence_sha256": stage_sha,
                        "consumer_cleanup": "verified",
                        "aquarium": aquarium
                        if fault != "aquarium-restore"
                        else {"primary_host": "agy", "version": "candidate"},
                        "hosts": hosts
                        if fault != "host-restore"
                        else {**hosts, "zcode": {"version": "drifted"}},
                    },
                )
                inventories_sha = write(
                    "inventories.json",
                    {
                        "before": before,
                        "candidate": after_upgrade,
                        "after": before
                        if fault != "inventory-restore"
                        else after_upgrade,
                    },
                )
                write(
                    "result.json",
                    {
                        **binding,
                        "schema": "aquarium.vm-suite-result/v1",
                        "suite": suite,
                        "outcome": "pass",
                        "consumer_cleanup": "verified",
                        "evidence_sha256": {
                            "stage-evidence.json": stage_sha,
                            "consumer-cleanup.json": cleanup_sha,
                            "inventories.json": inventories_sha,
                        },
                    },
                )
                native_manifest = json.loads(
                    (destination / "manifest.json").read_bytes()
                )
                native = native_manifest["result"]
                artifacts = [
                    {
                        "path": f"{prefix}/{file.name}",
                        "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                        "size_bytes": file.stat().st_size,
                    }
                    for file in sorted(directory.iterdir())
                ]
                native["artifacts"] = artifacts
                native_manifest["files"] = [
                    *(
                        {**artifact, "path": "artifacts/" + artifact["path"]}
                        for artifact in artifacts
                    ),
                    *native["logs"],
                ]
                (destination / "result.json").write_text(json.dumps(native))
                (destination / "manifest.json").write_text(json.dumps(native_manifest))
                result = module._verify_export(
                    destination,
                    entry,
                    [artifact["path"] for artifact in artifacts],
                    sealed,
                    native,
                )
                if fault == "none":
                    self.assertIsNotNone(result)
                    self.assertEqual(result[1]["outcome"], "pass")
                else:
                    self.assertIsNone(result)

    def test_task262_haeryong_adoption_input_env_and_export_reconciliation(self):
        module = self._load_host_wrapper_module("hw_haeryong_adoption_export")
        input_dir = (self.work / "haeryong-input").resolve()
        input_dir.mkdir(parents=True, exist_ok=True)
        with mock.patch.dict(
            os.environ,
            {
                "AQUARIUM_VM_MODE": "manual",
                "AQUARIUM_VM_SUITE": "haeryong-adoption",
                "AQUARIUM_VM_HAERYONG_ADOPTION_INPUT": str(input_dir),
            },
            clear=False,
        ):
            parsed = module.parse_arguments()
            self.assertEqual(parsed.haeryong_adoption_input, str(input_dir))

        suite = "haeryong-adoption"
        for fault in (
            "none",
            "haeryong-restore",
            "aquarium-restore",
            "inventory-restore",
            "wrong-host",
            "wrong-turn",
            "wrong-profile",
            "wrong-lease",
            "missing-lease",
            "wrong-root",
            "wrong-artifact",
            "missing-candidate-aquarium",
            "missing-baseline-key",
            "missing-candidate-payload",
            "missing-sealed-payload",
            "empty-sealed-payload",
            "mismatched-sealed-payload",
        ):
            with self.subTest(fault=fault):
                destination, entry, _, sealed = self._real_layout_export(fault, suite)
                prefix = f"results/{suite}"
                directory = destination / "artifacts" / prefix
                (directory / "inventory-before.json").unlink()

                def write(name, body, target_dir=directory):
                    path = target_dir / name
                    path.write_text(json.dumps(body))
                    return hashlib.sha256(path.read_bytes()).hexdigest()

                case = "local-non-ai-drafts-smoke"
                fixture = f"/guest/job/fixtures/{suite}"
                binding = {
                    "requested_host": "zcode",
                    "job": {"job_id": entry["job_id"]},
                    "candidate": sealed,
                    "fixture": fixture,
                    "fixture_paths": {
                        "released": fixture + "/released",
                        "generation_2": fixture + "/gen2",
                    },
                    "fixture_sha256": "3" * 64,
                    "profile_sha256": "4" * 64,
                }
                if fault != "missing-lease":
                    binding["job"]["lease_generation"] = (
                        "2" if fault == "wrong-lease" else "1"
                    )
                aquarium = {
                    "config_root": "/guest/.zcode",
                    "config_explicit": False,
                    "primary_host": "codex" if fault == "wrong-host" else "zcode",
                    "host_version": "zcode 0.18.0",
                    "version": "0.1.23",
                }
                haeryong_baseline = {
                    "local_bin_haeryong": {"present": False},
                    "shared_use_haeryong": {"present": False},
                    "shared_stack_diagram": {"present": False},
                    "claude_use_haeryong": {"present": False},
                    "claude_stack_diagram": {"present": False},
                    "launch_agents_haeryong": {"present": False, "entries": []},
                    "app_support_haeryong": {"present": False},
                }
                if fault == "missing-baseline-key":
                    haeryong_baseline.pop("app_support_haeryong")
                haeryong_payload = {
                    "haeryong_version": "v0.1.1",
                    "archive_sha256": "a" * 64,
                    "skill_sha256": "b" * 64,
                    "stack_diagram_version": "v0.8.0",
                    "stack_diagram_tree_sha256": "c" * 64,
                }
                sealed_for_verify = dict(
                    sealed,
                    requested_host="zcode",
                    host_artifact_sha256="e" * 64,
                    profile_sha256=("5" if fault == "wrong-profile" else "4") * 64,
                    config_explicit=False,
                    config_root="/guest/other"
                    if fault == "wrong-root"
                    else "/guest/.zcode",
                )
                if fault == "mismatched-sealed-payload":
                    sealed_for_verify["haeryong_payload"] = {
                        **haeryong_payload,
                        "archive_sha256": "d" * 64,
                    }
                elif fault == "empty-sealed-payload":
                    sealed_for_verify["haeryong_payload"] = {}
                elif fault != "missing-sealed-payload":
                    sealed_for_verify["haeryong_payload"] = haeryong_payload
                before, after_upgrade = [{"path": "original"}], [{"path": "upgraded"}]
                paths = f"{prefix}/originals"
                evidence = b"original haeryong evidence"
                evidence_ref = {
                    "path": f"{paths}/{case}.native",
                    "bytes": len(evidence),
                    "sha256": hashlib.sha256(evidence).hexdigest(),
                }
                observations = {
                    "captured": {"status": "pass", "evidence": [evidence_ref]}
                }
                baseline = {**binding, "outcome": "pass", "observations": observations}
                case_receipt = {
                    **baseline,
                    "case": case,
                    "observations": {
                        "native-draft-turn": {
                            "status": "pass",
                            "evidence": [evidence_ref],
                        }
                    },
                    "execution": {
                        "observed_host": "agy" if fault == "wrong-turn" else "zcode",
                        "authenticated": True,
                        "session_id": "session",
                        "model": "unknown",
                        "effort": "unknown",
                        "draft_id": "draft",
                    },
                }
                candidate_doc = {
                    **binding,
                    "aquarium": (
                        None
                        if fault == "missing-candidate-aquarium"
                        else {
                            **aquarium,
                            "version": sealed["development_version"].removeprefix("v"),
                            "artifact_sha256": (
                                "a" if fault == "wrong-artifact" else "e"
                            )
                            * 64,
                        }
                    ),
                    "inventory": after_upgrade,
                }
                if fault != "missing-candidate-payload":
                    candidate_doc["haeryong_payload"] = haeryong_payload
                receipts = {
                    "prepared.json": write(
                        "prepared.json",
                        {
                            **binding,
                            "aquarium": aquarium,
                            "haeryong_baseline": haeryong_baseline,
                            "inventory": before,
                        },
                    ),
                    "fixture.json": write("fixture.json", binding),
                    "released-baseline.json": write(
                        "released-baseline.json",
                        {
                            **baseline,
                            "aquarium": aquarium,
                            "haeryong_baseline": haeryong_baseline,
                        },
                    ),
                    "candidate.json": write("candidate.json", candidate_doc),
                }
                case_sha = write(f"{case}.json", case_receipt)
                originals = {
                    f"{paths}/released-baseline.json": json.dumps(baseline).encode(),
                    f"{paths}/{case}.json": json.dumps(case_receipt).encode(),
                    evidence_ref["path"]: evidence,
                }
                members = [
                    {
                        "path": name,
                        "size": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest(),
                    }
                    for name, raw in originals.items()
                ]
                archive = directory / "originals.tar"
                with tarfile.open(archive, "w") as payload:
                    for name, raw in originals.items():
                        info = tarfile.TarInfo(name)
                        info.size = len(raw)
                        payload.addfile(info, io.BytesIO(raw))
                archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
                manifest_sha = write(
                    "originals.manifest.json",
                    {
                        "schema": "aquarium.vm-evidence-archive/v1",
                        "archive": "originals.tar",
                        "archive_present": True,
                        "sha256": archive_sha,
                        "members": members,
                        "missing_required": [],
                        "required": sorted(row["path"] for row in members),
                    },
                )
                stage_sha = write(
                    "stage-evidence.json",
                    {
                        **binding,
                        "receipts": receipts,
                        "originals": {
                            "archive_sha256": archive_sha,
                            "manifest_sha256": manifest_sha,
                        },
                        "cases": {case: {"outcome": "pass", "sha256": case_sha}},
                    },
                )
                cleanup_sha = write(
                    "consumer-cleanup.json",
                    {
                        **binding,
                        "stage_evidence_sha256": stage_sha,
                        "consumer_cleanup": "verified",
                        "aquarium": aquarium
                        if fault != "aquarium-restore"
                        else {"primary_host": "agy", "version": "candidate"},
                        "haeryong_baseline": haeryong_baseline
                        if fault != "haeryong-restore"
                        else {
                            **haeryong_baseline,
                            "local_bin_haeryong": {"present": True, "kind": "file"},
                        },
                    },
                )
                inventories_sha = write(
                    "inventories.json",
                    {
                        "before": before,
                        "candidate": after_upgrade,
                        "after": before
                        if fault != "inventory-restore"
                        else after_upgrade,
                    },
                )
                write(
                    "result.json",
                    {
                        **binding,
                        "schema": "aquarium.vm-suite-result/v1",
                        "suite": suite,
                        "outcome": "pass",
                        "consumer_cleanup": "verified",
                        "evidence_sha256": {
                            "stage-evidence.json": stage_sha,
                            "consumer-cleanup.json": cleanup_sha,
                            "inventories.json": inventories_sha,
                        },
                    },
                )
                native_manifest = json.loads(
                    (destination / "manifest.json").read_bytes()
                )
                native = native_manifest["result"]
                artifacts = [
                    {
                        "path": f"{prefix}/{file.name}",
                        "sha256": hashlib.sha256(file.read_bytes()).hexdigest(),
                        "size_bytes": file.stat().st_size,
                    }
                    for file in sorted(directory.iterdir())
                ]
                native["artifacts"] = artifacts
                native_manifest["files"] = [
                    *(
                        {**artifact, "path": "artifacts/" + artifact["path"]}
                        for artifact in artifacts
                    ),
                    *native["logs"],
                ]
                (destination / "result.json").write_text(json.dumps(native))
                (destination / "manifest.json").write_text(json.dumps(native_manifest))
                result = module._verify_export(
                    destination,
                    entry,
                    [artifact["path"] for artifact in artifacts],
                    sealed_for_verify,
                    native,
                )
                if fault == "none":
                    self.assertIsNotNone(result)
                    self.assertEqual(result[1]["outcome"], "pass")
                else:
                    self.assertIsNone(result)

    def test_c35_run_dir_symlink_and_wrong_mode_refused(self):
        module = self._load_host_wrapper_module("hw_refusal_rundir")
        real = tempfile.mkdtemp(prefix="vm-real-", dir=str(self.work))
        linked = self.work / "c35-run-link"
        linked.symlink_to(real)
        self.addCleanup(linked.unlink)
        try:
            module.require_run_dir(str(linked))
        except module.Refusal as error:
            self.assertIn("absolute physical directory", str(error))
        else:
            self.fail("a symlinked RUN_DIR was accepted")
        wrong_mode = self.work / "c35-run-mode"
        wrong_mode.mkdir(mode=0o755)
        try:
            module.require_run_dir(str(wrong_mode))
        except module.Refusal as error:
            self.assertIn("mode 0700", str(error))
        else:
            self.fail("a wrong-mode RUN_DIR was accepted")
        physical = self.work / "c35-run-ok"
        physical.mkdir(mode=0o700)
        self.assertEqual(module.require_run_dir(str(physical)), physical)

    def test_c35_caller_lock_contention_refused(self):
        import fcntl

        run_dir = Path(tempfile.mkdtemp(prefix="vm-lock-", dir=str(self.work)))
        run_dir.chmod(0o700)
        state = self.work / "state-c35-lock"
        state.mkdir()
        lock_path = run_dir / "caller.lock"
        with open(lock_path, "a+") as holder:
            fcntl.flock(holder, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = self.invoke_wrapper(run_dir, state)
            fcntl.flock(holder, fcntl.LOCK_UN)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("another caller owns this run", result.stdout)

    def test_c35_queue_ceiling_and_minimum_refused(self):
        module = self._load_host_wrapper_module("hw_refusal_queue")
        with self.assertRaises(module.Refusal) as raised:
            module.require_queue_budget(78300, 3)
        self.assertIn("queue ceiling never admits a third", str(raised.exception))
        with self.assertRaises(module.Refusal) as raised:
            module.require_queue_budget(52200, 2)
        self.assertIn("below the tagged minimum", str(raised.exception))
        with self.assertRaises(module.Refusal) as raised:
            module.require_queue_budget(86401, 0)
        self.assertIn("exceeds the 86400 ceiling", str(raised.exception))
        module.require_queue_budget(78300, 2)

    def test_c35_invoke_malformed_envelopes_refused(self):
        cases = {
            "multi-line stdout": [
                {"schema": "haepari.envelope/v1"},
                {"schema": "haepari.envelope/v1"},
            ],
            "wrong schema": {"schema": "wrong/v1", "operation": "doctor"},
            "payload not a dict": {
                "schema": "haepari.envelope/v1",
                "operation": "doctor",
                "ok": True,
                "data": "not-a-dict",
            },
        }
        needles = {
            "multi-line stdout": "response unavailable",
            "wrong schema": "unsupported Haepari response",
            "payload not a dict": "malformed Haepari payload",
        }
        for label, payload in cases.items():
            with self.subTest(case=label):
                run_dir, state = self.scenario(f"c35-envelope-{abs(hash(label))}")
                index = len(list(state.glob("response-*")))
                (state / f"response-{index:03d}.json").write_text(
                    json.dumps({"exit": 0, "stdout": payload, "match": "doctor"})
                )
                result = self.invoke_wrapper(run_dir, state)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn(needles[label], result.stdout)

    def test_c24_non_dict_consumed_result_rejected(self):
        # The consumed suite result is listed with correct sizes and
        # digests but its content is a JSON list: verification must return
        # False without raising.
        def plant(destination):
            leaf = destination / "artifacts/results/baseline/result.json"
            content = "[]"
            leaf.write_text(content)
            digest = hashlib.sha256(content.encode()).hexdigest()
            size = len(content.encode())

            def update(item):
                if item["path"].endswith("results/baseline/result.json"):
                    item["sha256"] = digest
                    item["size_bytes"] = size

            def mutate(manifest):
                for item in manifest["files"]:
                    update(item)
                for item in manifest["result"]["artifacts"]:
                    update(item)

            self._rewrite_manifest(destination, mutate)
            # Keep the exported result equal to the mutated manifest result
            # so the rejection comes from the consumed document's shape.
            manifest = json.loads((destination / "manifest.json").read_text())
            (destination / "result.json").write_text(json.dumps(manifest["result"]))

        self.assertFalse(self._verify_fixture("c24-listresult", plant))

    def test_c23_malformed_existing_export_falls_back_to_fresh(self):
        run_dir, state = self.scenario("c23-fallback")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        first = self.invoke_wrapper(run_dir, state)
        self.assertEqual(first.returncode, 0, first.stdout)
        # Corrupt the verified export, then reconnect: the wrapper must
        # preserve it untouched and export fresh to -r2.
        rejected = run_dir / "export-install"
        (rejected / "manifest.json").write_text("[]")
        before = sorted(
            path.read_bytes() for path in rejected.rglob("*") if path.is_file()
        )
        self.doctor_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        result = self.invoke_wrapper(run_dir, state)
        self.assertEqual(result.returncode, 0, result.stdout)
        after = sorted(
            path.read_bytes() for path in rejected.rglob("*") if path.is_file()
        )
        # The rejected directory is preserved untouched.
        self.assertEqual(after, before)
        fresh = run_dir / "export-install-r2"
        self.assertTrue((fresh / "manifest.json").is_file())
        self.assertIn("export-install-r2", result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)

    def _export_probe(self, name: str, knob: str):
        run_dir, state = self.scenario(name)
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state, 0, envelope("wait", {"final_verdict": "PASS"}), match="wait"
        )
        return self.invoke_wrapper(run_dir, state, **{knob: "1"})

    def _assert_export_rejected(self, result):
        self.assertEqual(result.returncode, 3, result.stdout)
        self.assertIn("export-unverified", result.stdout)
        self.assertIn('"final_verdict": "PASS"', result.stdout)
        self.assertIn('"acceptance": "blocked"', result.stdout)

    def test_c21_export_missing_result_artifact_rejected(self):
        self._assert_export_rejected(
            self._export_probe("c21-missing", "FAKE_EXPORT_MISSING_ARTIFACT")
        )

    def test_c21_export_digest_drift_rejected(self):
        self._assert_export_rejected(
            self._export_probe("c21-drift", "FAKE_EXPORT_DIGEST_DRIFT")
        )

    def test_c21_export_list_disagreement_rejected(self):
        self._assert_export_rejected(
            self._export_probe("c21-disagree", "FAKE_EXPORT_DISAGREE")
        )

    def test_c21_export_path_outside_prefixes_rejected(self):
        self._assert_export_rejected(
            self._export_probe("c21-prefix", "FAKE_EXPORT_BAD_PREFIX")
        )

    def test_c21_export_symlinked_file_rejected(self):
        self._assert_export_rejected(
            self._export_probe("c21-symlink", "FAKE_EXPORT_SYMLINK")
        )

    def test_c21_export_result_job_mismatch_rejected(self):
        self._assert_export_rejected(
            self._export_probe("c21-jobmismatch", "FAKE_EXPORT_RESULT_JOB_MISMATCH")
        )

    def test_nested_guest_context_refuses(self):
        run_dir, state = self.scenario("nested")
        result = self.invoke_wrapper(
            run_dir, state, HAEPARI_PARENT_CONTEXT='[{"job_id": "x"}]'
        )
        self.assertEqual(result.returncode, 2)
        self.assertIn("managed guest context", result.stdout)

    def _wait_for_pid_file(self, path: Path, timeout: float = 15.0) -> int:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if path.is_file():
                text = path.read_text(encoding="utf-8").strip()
                if text.isdigit():
                    return int(text)
            time.sleep(0.05)
        self.fail(f"pid file {path} was not created within {timeout}s")

    def _assert_pid_dead(self, pid: int, timeout: float = 10.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                return
            except PermissionError:
                # Re-check briefly in case the OS is reaping a zombie.
                time.sleep(0.05)
                continue
            time.sleep(0.05)
        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass
        self.fail(f"child process {pid} survived teardown")

    def _write_blocking_fake_cli(
        self,
        state: Path,
        *,
        block_op: str,
        pid_file: Path,
        descendant_pid_file: Path | None = None,
        ignore_sigterm: bool = False,
        emit_events_heartbeat: bool = False,
    ) -> Path:
        script = state / "blocking-fake-haepari"
        ignore_code = (
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n" if ignore_sigterm else ""
        )
        spawn_desc = (
            f"""
    desc = subprocess.Popen(
        [sys.executable, "-c",
         "import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    open({str(descendant_pid_file)!r}, "w").write(str(desc.pid))
"""
            if descendant_pid_file is not None
            else ""
        )
        heartbeat_code = (
            """
    print(json.dumps({
        "schema": "haepari.observer/v1",
        "type": "page",
        "job_id": "job-synthetic-1",
        "events": {
            "events": [],
            "current_cursor": 1,
            "next_cursor": 1,
            "snapshot": {"job_id": "job-synthetic-1", "job_revision": 1, "job_state": "running"},
            "more": False,
        },
        "cursor": 1,
    }), flush=True)
"""
            if emit_events_heartbeat
            else ""
        )
        body = f"""#!/usr/bin/env python3
import json
import os
import signal
import subprocess
import sys
import time

arguments = sys.argv[1:]
state = os.environ["FAKE_HAEPARI_STATE"]
with open(os.path.join(state, "log.jsonl"), "a") as stream:
    stream.write(json.dumps({{"argv": arguments}}) + "\\n")

is_events_follow = arguments[:1] == ["events"] and "--follow" in arguments
matches = (
    is_events_follow if {block_op!r} == "events-follow" else arguments[:1] == [{block_op!r}]
)
if matches:
    {ignore_code}
    {spawn_desc}
    open({str(pid_file)!r}, "w").write(str(os.getpid()))
    {heartbeat_code}
    while True:
        time.sleep(0.2)

os.execv({str(self.fake)!r}, [{str(self.fake)!r}, *arguments])
"""
        script.write_text(body, encoding="utf-8")
        script.chmod(0o755)
        return script

    def test_df003_signal_tears_down_wait_and_observer_without_cancel(self):
        for sig in (signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=sig.name):
                # 1) Read-only `haepari wait` interruption.
                run_dir, state = self.scenario(f"df003-wait-{sig.name}")
                self.doctor_ok(state)
                self.submit_ok(state)
                wait_pid_file = state / "wait.pid"
                wait_desc_file = state / "wait-desc.pid"
                fake_cli = self._write_blocking_fake_cli(
                    state,
                    block_op="wait",
                    pid_file=wait_pid_file,
                    descendant_pid_file=wait_desc_file,
                    ignore_sigterm=True,
                )
                env = self._environment_for(run_dir, state)
                env["HAEPARI"] = str(fake_cli)
                proc = subprocess.Popen(
                    [sys.executable, "-B", str(WRAPPER_PATH)],
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                try:
                    child_pid = self._wait_for_pid_file(wait_pid_file)
                    desc_pid = self._wait_for_pid_file(wait_desc_file)
                    proc.send_signal(sig)
                    stdout, stderr = proc.communicate(timeout=20)
                finally:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=5)
                self.assertEqual(
                    proc.returncode, 2, f"stdout={stdout}\nstderr={stderr}"
                )
                self.assertIn(
                    f"wrapper interrupted by signal {sig.value}; in-flight "
                    "observation children stopped; reconnect with the original "
                    "run directory",
                    stdout,
                )
                self._assert_pid_dead(child_pid)
                self._assert_pid_dead(desc_pid)
                cancels = [
                    e for e in self.log_entries(state) if e["argv"][:1] == ["cancel"]
                ]
                self.assertEqual(cancels, [])

                # 2) Read-only `haepari events --follow` Observer interruption.
                obs_run, obs_state = self.scenario(f"df003-obs-{sig.name}")
                self.doctor_ok(obs_state)
                self.submit_ok(obs_state)
                self.respond(
                    obs_state,
                    5,
                    error_envelope("WAIT_TIMEOUT", "none"),
                    match="wait",
                )
                obs_pid_file = obs_state / "obs.pid"
                obs_desc_file = obs_state / "obs-desc.pid"
                obs_cli = self._write_blocking_fake_cli(
                    obs_state,
                    block_op="events-follow",
                    pid_file=obs_pid_file,
                    descendant_pid_file=obs_desc_file,
                    ignore_sigterm=True,
                    emit_events_heartbeat=True,
                )
                obs_env = self._environment_for(obs_run, obs_state)
                obs_env["HAEPARI"] = str(obs_cli)
                obs_env["AQUARIUM_VM_MODE"] = "manual"
                obs_env["AQUARIUM_VM_SUITE"] = "manual-hold"
                obs_proc = subprocess.Popen(
                    [sys.executable, "-B", str(WRAPPER_PATH)],
                    env=obs_env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True,
                )
                try:
                    obs_child_pid = self._wait_for_pid_file(obs_pid_file)
                    obs_desc_pid = self._wait_for_pid_file(obs_desc_file)
                    obs_started = time.monotonic()
                    obs_proc.send_signal(sig)
                    obs_out, obs_err = obs_proc.communicate(timeout=20)
                    obs_elapsed = time.monotonic() - obs_started
                finally:
                    if obs_proc.poll() is None:
                        obs_proc.kill()
                        obs_proc.wait(timeout=5)
                self.assertEqual(
                    obs_proc.returncode, 2, f"stdout={obs_out}\nstderr={obs_err}"
                )
                # Signal unwind uses _SIGNAL_STOP_GRACE (2s), not default 10s.
                self.assertLess(
                    obs_elapsed, 6.0, f"observer teardown took {obs_elapsed:.2f}s"
                )
                self.assertIn(
                    "in-flight observation children stopped; reconnect with the "
                    "original run directory",
                    obs_out,
                )
                self.assertNotIn("Traceback", obs_err)
                self._assert_pid_dead(obs_child_pid)
                self._assert_pid_dead(obs_desc_pid)
                obs_cancels = [
                    e
                    for e in self.log_entries(obs_state)
                    if e["argv"][:1] == ["cancel"]
                ]
                self.assertEqual(obs_cancels, [])

    def test_df003_signal_during_mutating_invoke_reports_uncertainty(self):
        run_dir, state = self.scenario("df003-mutating-submit")
        self.doctor_ok(state)
        submit_pid_file = state / "submit.pid"
        submit_desc_file = state / "submit-desc.pid"
        fake_cli = self._write_blocking_fake_cli(
            state,
            block_op="submit",
            pid_file=submit_pid_file,
            descendant_pid_file=submit_desc_file,
            ignore_sigterm=True,
        )
        env = self._environment_for(run_dir, state)
        env["HAEPARI"] = str(fake_cli)
        proc = subprocess.Popen(
            [sys.executable, "-B", str(WRAPPER_PATH)],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            child_pid = self._wait_for_pid_file(submit_pid_file)
            desc_pid = self._wait_for_pid_file(submit_desc_file)
            proc.send_signal(signal.SIGTERM)
            stdout, stderr = proc.communicate(timeout=20)
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait(timeout=5)
        self.assertEqual(proc.returncode, 2, f"stdout={stdout}\nstderr={stderr}")
        self.assertIn("mutating Haepari request", stdout)
        self.assertIn("mutation outcome is uncertain", stdout)
        self.assertIn(
            "reconcile original request key and Job state before retrying", stdout
        )
        self.assertNotIn("in-flight observation children stopped", stdout)
        self.assertNotIn("Traceback", stderr)
        self._assert_pid_dead(child_pid)
        self._assert_pid_dead(desc_pid)
        saved = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
        self.assertTrue(saved["jobs"][0]["submission_started"])
        self.assertIsNone(saved["jobs"][0].get("job_id"))

        # Verify classification helper for all three mutating operations.
        module = self._load_host_wrapper_module("hw_df003_mutating_classify")
        self.assertTrue(module._is_mutating_command(("submit", "--spec", "x")))
        self.assertTrue(module._is_mutating_command(("cancel", "job-1")))
        self.assertTrue(module._is_mutating_command(("manual", "complete", "job-1")))
        self.assertFalse(module._is_mutating_command(("wait", "job-1")))
        self.assertFalse(module._is_mutating_command(("inspect", "job-1")))
        self.assertFalse(module._is_mutating_command(("events", "job-1")))
        self.assertFalse(module._is_mutating_command(("export", "job-1")))

    def test_df003_invoke_timeout_reaps_timed_out_descendant(self):
        module = self._load_host_wrapper_module("hw_df003_timeout")
        state = self.work / "df003-timeout-state"
        state.mkdir(exist_ok=True)
        pid_file = state / "timeout-leader.pid"
        desc_file = state / "timeout-desc.pid"
        script = state / "hang.py"
        script.write_text(
            "import os, signal, subprocess, sys, time\n"
            "signal.signal(signal.SIGTERM, signal.SIG_IGN)\n"
            "desc = subprocess.Popen([sys.executable, '-c', "
            "'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)'], "
            "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
            f"open({str(desc_file)!r}, 'w').write(str(desc.pid))\n"
            f"open({str(pid_file)!r}, 'w').write(str(os.getpid()))\n"
            "time.sleep(60)\n",
            encoding="utf-8",
        )
        started = time.monotonic()
        with self.assertRaises(module.Refusal) as ctx:
            module.invoke(sys.executable, str(script), timeout=1)
        elapsed = time.monotonic() - started
        self.assertIn("Haepari caller deadline expired", str(ctx.exception))
        self.assertLess(elapsed, 15.0)
        leader_pid = self._wait_for_pid_file(pid_file)
        desc_pid = self._wait_for_pid_file(desc_file)
        self._assert_pid_dead(leader_pid)
        self._assert_pid_dead(desc_pid)

    def test_df003_main_restores_signal_handlers_and_skips_worker_thread(self):
        import threading as _threading

        module = self._load_host_wrapper_module("hw_df003_handlers")
        before = {
            sig: signal.getsignal(sig)
            for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
        }
        with (
            mock.patch.object(module, "_run_main", return_value=0),
            mock.patch.dict(os.environ, {}, clear=False),
        ):
            self.assertEqual(module.main(), 0)
        after = {
            sig: signal.getsignal(sig)
            for sig in (signal.SIGTERM, signal.SIGHUP, signal.SIGINT)
        }
        self.assertEqual(before, after)

        result_box = []
        error_box = []

        def worker():
            try:
                with mock.patch.object(module, "_run_main", return_value=0):
                    result_box.append(module.main())
            except ValueError as exc:  # pragma: no cover
                error_box.append(exc)

        thread = _threading.Thread(target=worker)
        thread.start()
        thread.join(timeout=5)
        self.assertEqual(error_box, [])
        self.assertEqual(result_box, [0])

        # F7: Inherited SIG_IGN must never be overwritten (nohup compatibility).
        previous_hup = signal.getsignal(signal.SIGHUP)
        observed_hup = {}
        try:
            signal.signal(signal.SIGHUP, signal.SIG_IGN)

            def check_hup():
                observed_hup["handler"] = signal.getsignal(signal.SIGHUP)
                return 0

            with mock.patch.object(module, "_run_main", side_effect=check_hup):
                self.assertEqual(module.main(), 0)
            self.assertEqual(observed_hup["handler"], signal.SIG_IGN)
            self.assertEqual(signal.getsignal(signal.SIGHUP), signal.SIG_IGN)
        finally:
            signal.signal(signal.SIGHUP, previous_hup)

    def test_df003_defer_unregister_problems_and_broken_stdout(self):
        import contextlib
        import io

        module = self._load_host_wrapper_module("hw_df003_hardening")
        registry = module._ActiveChildRegistry()
        # F2: Signal arriving inside defer_signals() raises on exit.
        raised_inside = {"value": False}
        with (
            self.assertRaises(module._WrapperSignalInterrupt) as ctx,
            registry.defer_signals(),
        ):
            raised_inside["value"] = registry.handle_signal(signal.SIGTERM)
        self.assertFalse(raised_inside["value"])
        self.assertEqual(ctx.exception.signum, signal.SIGTERM)

        # F2: unregister() keeps unreaped, un-torn-down entries registered.
        class FakeProc:
            returncode = None

        entry = registry.register_process(FakeProc(), mutating=False)
        registry.unregister(entry)
        self.assertIn(entry.entry_id, registry._entries)
        entry.torn_down = True
        registry.unregister(entry)
        self.assertNotIn(entry.entry_id, registry._entries)

        # F3: Teardown problems prevent false "stopped" claim in both read-only
        # and mutating signal reports and in timeout Refusal messages.
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = module._report_signal_interruption(
                signal.SIGTERM,
                {"mutating_interrupted": False, "problems": ["reap timed out"]},
                mutating_hint=False,
            )
        self.assertEqual(code, 2)
        out = buf.getvalue()
        self.assertIn("signal-teardown-incomplete", out)
        self.assertIn("child teardown incomplete (reap timed out)", out)
        self.assertNotIn("in-flight observation children stopped", out)

        buf_mut = io.StringIO()
        with contextlib.redirect_stdout(buf_mut):
            code_mut = module._report_signal_interruption(
                signal.SIGTERM,
                {"mutating_interrupted": True, "problems": []},
                mutating_hint=False,
                extra_problems=["pipe close failed"],
            )
        self.assertEqual(code_mut, 2)
        out_mut = buf_mut.getvalue()
        self.assertIn("signal-teardown-incomplete", out_mut)
        self.assertIn("child teardown incomplete (pipe close failed)", out_mut)
        self.assertIn("mutation outcome is uncertain", out_mut)

        # F3: Timeout path includes teardown problems honestly.
        real_teardown = module._teardown_invoke_process
        timeout_script = self.work / "df003-timeout-problem.py"
        timeout_script.write_text("import time; time.sleep(60)\n", encoding="utf-8")

        def teardown_with_problem(process, handle, **kwargs):
            real_teardown(process, handle, **kwargs)
            return ["forced teardown problem"]

        with (
            mock.patch.object(
                module, "_teardown_invoke_process", side_effect=teardown_with_problem
            ),
            self.assertRaises(module.Refusal) as tctx,
        ):
            module.invoke(sys.executable, str(timeout_script), timeout=1)
        self.assertIn(
            "teardown incomplete (forced teardown problem)", str(tctx.exception)
        )

        # F6: Broken/closed stdout during signal report still exits 2 cleanly.
        real_stdout = sys.stdout
        try:
            with (
                mock.patch.object(
                    module, "report", side_effect=BrokenPipeError(32, "Broken pipe")
                ),
            ):
                broken_code = module._report_signal_interruption(
                    signal.SIGHUP,
                    {"mutating_interrupted": False, "problems": []},
                    mutating_hint=False,
                )
            self.assertEqual(broken_code, 2)
        finally:
            if sys.stdout is not real_stdout:
                with contextlib.suppress(OSError):
                    sys.stdout.close()
                sys.stdout = real_stdout

    def test_df008_darwin_terminal_end_zero_eperm_false_positives(self):
        module = self._load_host_wrapper_module("hw_df008_terminal_end")
        end_record = json.dumps(
            {
                "schema": "haepari.observer/v1",
                "type": "end",
                "job_id": "job-synthetic-1",
                "reason": "finished",
                "cursor": 9,
            }
        )
        script = self.work / "df008-emit-end.py"
        script.write_text(
            f"print({end_record!r}, flush=True)\n",
            encoding="utf-8",
        )
        for iteration in range(25):
            with self.subTest(iteration=iteration):
                observer = module.Observer([sys.executable, str(script)])
                line = observer.records.get(timeout=5)
                self.assertIsNotNone(line)
                record = json.loads(line)
                self.assertEqual(record["type"], "end")
                # Wait for the child to exit into the unreaped zombie state
                # so stop() exercises Darwin's zombie-group killpg EPERM path
                # rather than SIGTERMing the Python interpreter during shutdown.
                deadline = time.monotonic() + 5.0
                while time.monotonic() < deadline:
                    if module._leader_exited_unreaped(observer.process.pid):
                        break
                    time.sleep(0.005)
                else:
                    self.fail("terminal-end child did not exit within 5s")
                problem = observer.stop(grace=2.0, reap_bound=2.0, join_bound=2.0)
                self.assertIsNone(problem, f"unexpected teardown problem: {problem}")
                self.assertEqual(observer.returncode, 0)

    def test_df008_leader_exits_first_sigkill_sweeps_same_pgid_descendant(self):
        module = self._load_host_wrapper_module("hw_df008_leader_first")
        desc_file = self.work / "df008-pgid-desc.pid"
        if desc_file.exists():
            desc_file.unlink()
        leader_script = self.work / "df008-leader-exit.py"
        leader_script.write_text(
            "import signal, subprocess, sys, time\n"
            "desc = subprocess.Popen(\n"
            "    [sys.executable, '-c', "
            "'import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)'],\n"
            "    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,\n"
            ")\n"
            f"open({str(desc_file)!r}, 'w').write(str(desc.pid))\n"
            'print(\'{"schema":"haepari.observer/v1","type":"end","job_id":"j","cursor":1}\', flush=True)\n',
            encoding="utf-8",
        )
        observer = module.Observer([sys.executable, str(leader_script)])
        desc_pid = self._wait_for_pid_file(desc_file)
        # Wait until the leader itself exits while still unreaped, pinning PGID.
        deadline = time.monotonic() + 5.0
        while time.monotonic() < deadline:
            if module._leader_exited_unreaped(observer.process.pid):
                break
            time.sleep(0.01)
        else:
            self.fail("leader never entered exited-unreaped zombie state")
        problem = observer.stop(grace=1.0, reap_bound=2.0, join_bound=2.0)
        self.assertIsNone(problem, f"unexpected teardown problem: {problem}")
        self.assertEqual(observer.returncode, 0)
        self._assert_pid_dead(desc_pid)

    def test_df008_settle_window_and_live_eperm_then_reconnect_pass(self):
        module = self._load_host_wrapper_module("hw_df008_eperm")

        # 1) Delayed zombie exit within the 0.25s settle window is accepted.
        calls = {"count": 0}

        def delayed_exit(_pid):
            calls["count"] += 1
            return calls["count"] >= 3

        self.assertTrue(
            module._confirm_eperm_zombie_exit(
                12345, delayed_exit, settle_seconds=0.25, poll_interval=0.01
            )
        )
        self.assertGreaterEqual(calls["count"], 3)

        # 2) ChildProcessError fails immediately (never inferred as exited).
        def lost_child(_pid):
            raise ChildProcessError("gone")

        self.assertFalse(
            module._confirm_eperm_zombie_exit(
                12345, lost_child, settle_seconds=0.25, poll_interval=0.01
            )
        )

        # 3) Live/unconfirmed PermissionError produces OBSERVER_TEARDOWN_INCOMPLETE (exit 2),
        # and a distinct subsequent same-RUN_DIR reconnect recovers PASS + export.
        run_dir, state = self.scenario("df008-eperm-reconnect")
        self.doctor_ok(state)
        self.submit_ok(state)
        self.respond(
            state,
            5,
            error_envelope("WAIT_TIMEOUT", "none"),
            match="wait",
        )
        self.respond(
            state,
            0,
            {"__stream__": "events-awaiting"},
            match="events",
        )
        env = self._environment_for(run_dir, state)
        env["AQUARIUM_VM_MODE"] = "manual"
        env["AQUARIUM_VM_SUITE"] = "manual-hold"
        env["AQUARIUM_VM_WAIT_ROUNDS"] = "1"
        env["AQUARIUM_VM_WAIT_TIMEOUT"] = "10"
        real_killpg = module.os.killpg
        real_waitid = module.os.waitid
        real_stop = module.Observer.stop
        spawned_observers = []
        real_observer = module.Observer

        def capturing_observer(arguments):
            observer = real_observer(arguments)
            spawned_observers.append(observer)
            return observer

        def short_grace_stop(self_obs, *, grace=10.0, reap_bound=10.0, join_bound=5.0):
            return real_stop(
                self_obs,
                grace=min(grace, 0.2),
                reap_bound=min(reap_bound, 2.0),
                join_bound=min(join_bound, 2.0),
            )

        import contextlib
        import io

        def cleanup_spawned_observers():
            for obs in spawned_observers:
                proc = obs.process
                if (
                    proc is not None
                    and obs.returncode is None
                    and proc.returncode is None
                ):
                    with contextlib.suppress(OSError):
                        real_killpg(proc.pid, signal.SIGKILL)
                    with contextlib.suppress(subprocess.TimeoutExpired, OSError):
                        proc.wait(timeout=5)
                        obs.returncode = proc.returncode
                if obs.reader is not None:
                    obs.reader.join(timeout=2)
                if obs.read_fd is not None:
                    with contextlib.suppress(OSError):
                        os.close(obs.read_fd)
                    obs.read_fd = None

        self.addCleanup(cleanup_spawned_observers)

        def eperm_on_killpg(pid, sig):
            raise PermissionError(1, "Operation not permitted")

        def still_live_waitid(idtype, idval, options):
            return None

        buf = io.StringIO()
        with (
            mock.patch.dict(os.environ, env, clear=False),
            mock.patch.object(real_observer, "stop", short_grace_stop),
            mock.patch.object(module, "Observer", capturing_observer),
            mock.patch.object(module.os, "killpg", side_effect=eperm_on_killpg),
            mock.patch.object(module.os, "waitid", side_effect=still_live_waitid),
            contextlib.redirect_stdout(buf),
        ):
            exit_code = module.main()
        first_out = buf.getvalue()
        self.assertEqual(exit_code, 2, first_out)
        self.assertIn("OBSERVER_TEARDOWN_INCOMPLETE", first_out)
        self.assertIn("refused", first_out)
        # Ensure original functions are restored before reconnect.
        self.assertIs(module.os.killpg, real_killpg)
        self.assertIs(module.os.waitid, real_waitid)

        # Clean leftover responses and reconnect on the same RUN_DIR.
        for response in sorted(state.glob("response-*")):
            response.unlink()
        self.doctor_ok(state)
        self.respond(
            state,
            0,
            envelope("wait", {"final_verdict": "PASS"}),
            match="wait",
        )
        settled = self.invoke_wrapper(
            run_dir,
            state,
            AQUARIUM_VM_MODE="manual",
            AQUARIUM_VM_SUITE="manual-hold",
            AQUARIUM_VM_WAIT_ROUNDS="1",
        )
        self.assertEqual(settled.returncode, 0, settled.stdout)
        self.assertIn('"status": "PASS"', settled.stdout)
        self.assertIn('"kind": "export"', settled.stdout)
        # Real delayed-exit case through _signal_group() directly: first EPERM
        # arrives while the owned child is still alive, then the child exits
        # ~0.05s later inside the 0.25s settle window with zero problems.
        delayed_script = self.work / "df008-delayed-exit.py"
        delayed_script.write_text("import time; time.sleep(0.05)\n", encoding="utf-8")
        delayed_proc = subprocess.Popen(
            [sys.executable, str(delayed_script)],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            problems = []
            with mock.patch.object(
                module.os,
                "killpg",
                side_effect=PermissionError(1, "Operation not permitted"),
            ):
                module._signal_group(
                    delayed_proc.pid,
                    signal.SIGTERM,
                    problems,
                    label="observer",
                )
            self.assertEqual(problems, [])
            delayed_proc.wait(timeout=5)
        finally:
            if delayed_proc.poll() is None:
                delayed_proc.kill()
                delayed_proc.wait(timeout=5)

        submits = [e for e in self.log_entries(state) if e["argv"][:1] == ["submit"]]
        self.assertEqual(len(submits), 1)

    def test_worktree_source_mode_parse_resume_export_and_makefile_wiring(self):
        module = self._load_host_wrapper_module("hw_worktree_mode")
        with mock.patch.dict(
            os.environ,
            {
                "AQUARIUM_VM_MODE": "manual",
                "AQUARIUM_VM_SUITE": "single-host-qualification",
                "AQUARIUM_VM_SOURCE": "worktree",
            },
            clear=False,
        ):
            self.assertEqual(module.parse_arguments().source, "worktree")
        with (
            mock.patch.dict(
                os.environ,
                {
                    "AQUARIUM_VM_MODE": "auto",
                    "AQUARIUM_VM_SUITE": "install",
                    "AQUARIUM_VM_SOURCE": "dirty",
                },
                clear=False,
            ),
            self.assertRaises(module.Refusal),
        ):
            module.parse_arguments()

        # validate_record enforces source_mode match on reconnect while keeping
        # legacy records without source_mode compatible with committed.
        legacy_record = {
            "resource": "r",
            "suite": "install",
            "mode": "auto",
            "declared_suites": ["install"],
            "jobs": [
                {
                    "suite": "install",
                    "spec": "spec-0.json",
                    "request_key": "key-0",
                    "submission_started": True,
                    "spec_sha256": "a" * 64,
                }
            ],
        }
        module.validate_record(
            legacy_record,
            types.SimpleNamespace(
                resource="r", suite="install", mode="auto", source="committed"
            ),
        )
        with self.assertRaises(module.Refusal):
            module.validate_record(
                legacy_record,
                types.SimpleNamespace(
                    resource="r", suite="install", mode="auto", source="worktree"
                ),
            )
        worktree_record = {**legacy_record, "source_mode": "worktree"}
        module.validate_record(
            worktree_record,
            types.SimpleNamespace(
                resource="r", suite="install", mode="auto", source="worktree"
            ),
        )
        with self.assertRaises(module.Refusal):
            module.validate_record(
                worktree_record,
                types.SimpleNamespace(
                    resource="r", suite="install", mode="auto", source="committed"
                ),
            )

        # _verify_export rejects source_mode or payload_tree_sha256 mismatch.
        export_dir = Path(tempfile.mkdtemp(dir=self.work)).resolve()
        (export_dir / "artifacts/results/install").mkdir(parents=True)
        (export_dir / "output.log").write_bytes(b"ok\n")
        suite_result_bytes = json.dumps(
            {
                "suite": "install",
                "consumer_cleanup": "verified",
                "candidate": {
                    "git_sha": "a" * 40,
                    "source_mode": "worktree",
                    "development_version": "v0.1.24-dev.worktree.0123456789ab",
                    "artifact_tree_sha256": "b" * 64,
                    "payload_tree_sha256": "c" * 64,
                },
            }
        ).encode("utf-8")
        res_path = export_dir / "artifacts/results/install/result.json"
        res_path.write_bytes(suite_result_bytes)
        res_sha = hashlib.sha256(suite_result_bytes).hexdigest()
        log_sha = hashlib.sha256(b"ok\n").hexdigest()
        terminal = {
            "schema": "haepari.result/v2",
            "job_id": "job-wt",
            "final_verdict": "PASS",
            "evidence_completeness": "complete",
            "artifacts": [
                {
                    "path": "results/install/result.json",
                    "sha256": res_sha,
                    "size_bytes": len(suite_result_bytes),
                }
            ],
            "logs": [{"path": "output.log", "sha256": log_sha, "size_bytes": 3}],
            "evidence_gaps": [],
        }
        manifest = {
            "schema": "haepari.artifact-manifest/v1",
            "job_id": "job-wt",
            "result": terminal,
            "files": [
                {
                    "path": "artifacts/results/install/result.json",
                    "sha256": res_sha,
                    "size_bytes": len(suite_result_bytes),
                },
                {"path": "output.log", "sha256": log_sha, "size_bytes": 3},
            ],
        }
        (export_dir / "manifest.json").write_text(json.dumps(manifest))
        (export_dir / "result.json").write_text(json.dumps(terminal))
        entry = {"suite": "install", "job_id": "job-wt"}
        sealed = {
            "git_sha": "a" * 40,
            "source_mode": "worktree",
            "development_version": "v0.1.24-dev.worktree.0123456789ab",
            "artifact_tree_sha256": "b" * 64,
            "payload_tree_sha256": "c" * 64,
        }
        verified = module._verify_export(
            export_dir, entry, ["results/install/result.json"], sealed, terminal
        )
        self.assertIsNotNone(verified)
        self.assertIsNone(
            module._verify_export(
                export_dir,
                entry,
                ["results/install/result.json"],
                {**sealed, "source_mode": "committed"},
                terminal,
            )
        )
        self.assertIsNone(
            module._verify_export(
                export_dir,
                entry,
                ["results/install/result.json"],
                {**sealed, "payload_tree_sha256": "d" * 64},
                terminal,
            )
        )

        # Makefile forwards explicit SOURCE=worktree without clobbering env AQUARIUM_VM_SOURCE.
        make_with_param = subprocess.run(
            ["make", "-n", "test-vm-host", "SOURCE=worktree"],
            cwd=str(REPOSITORY),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn('AQUARIUM_VM_SOURCE="worktree"', make_with_param.stdout)
        make_without_param = subprocess.run(
            ["make", "-n", "test-vm-host"],
            cwd=str(REPOSITORY),
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertNotIn("AQUARIUM_VM_SOURCE=", make_without_param.stdout)


if __name__ == "__main__":
    unittest.main()
