"""Exercise the Mulgae suite's offline guest and host completion boundary."""

from __future__ import annotations

import base64
import gzip
import io
import json
import os
import shutil
import subprocess
import sys
from contextlib import redirect_stdout
from pathlib import Path

import pytest

VM = Path(__file__).parents[1] / "vm"
sys.path[:0] = [str(VM / "recipes"), str(VM)]
import guest_main
import host_wrapper as host
import mulgae_adoption as suite

p = suite.payload


def put(root, name, raw, *, executable=False):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    if executable:
        path.chmod(0o700)
    return path


def git_repository(tree, files):
    tree.mkdir(parents=True)
    for name, raw in files.items():
        put(tree, name, raw)

    def git(*argv):
        return subprocess.check_output(
            [
                "git",
                "-c",
                "user.name=Fixture",
                "-c",
                "user.email=test@example.invalid",
                *argv,
            ],
            cwd=tree,
            text=True,
        ).strip()

    git("init", "-q", "--initial-branch=main")
    git("add", "--", ".")
    git("commit", "-qm", "sealed fixture")
    return git


GUEST_UUID = "00000000-0000-0000-0000-000000000001"
CONTROLLER_PID = 2**30 + 1
PARENT = json.dumps(
    [
        {
            "installation_id": "vm-controller",
            "job_id": "job-one",
            "lease_generation": 7,
            "nonce": "a" * 64,
        }
    ]
)


@pytest.fixture
def sealed_guest(tmp_path, monkeypatch):
    base = tmp_path.resolve()
    native = base / "jobs/job-one"
    workspace = native / "workspace"
    home = base / "home"
    home.mkdir()
    results = workspace / suite.RESULTS
    harness = workspace / "harness"
    vm = VM.resolve()
    source = base / "candidate-source"
    git = git_repository(
        source,
        {
            ".gitignore": b"ignored\n",
            "tests/vm/run_acceptance.py": b"# exact test checkout\n",
            "tests/vm/profiles/validate_profiles.py": (
                vm / "profiles/validate_profiles.py"
            ).read_bytes(),
        },
    )
    development = "v0.1.25-dev." + git("rev-parse", "--short=12", "HEAD")
    monkeypatch.setattr(sys, "path", list(sys.path))
    pin_entries = {}
    for name in (
        "guest_entry.sh",
        "guest_main.py",
        "mulgae_adoption.py",
        "recipe_lib.py",
    ):
        put(harness, f"tests/vm/recipes/{name}", (vm / "recipes" / name).read_bytes())
    git("bundle", "create", str(workspace / "checkout.bundle"), "--all")
    binary = put(
        home,
        ".local/bin/mulgae",
        bytes.fromhex("cffaedfe0c000001") + b"mulgae fixture",
        executable=True,
    )
    source_inputs = workspace / p.PAYLOAD
    put(source_inputs, p.BINARY, gzip.compress(binary.read_bytes(), mtime=0))
    put(
        source_inputs,
        f"baseline/{p.BINARY}",
        gzip.compress(binary.read_bytes(), mtime=0),
    )
    bin_info = {
        "binary_sha256": p.digest(binary.read_bytes()),
        "binary_size": binary.stat().st_size,
        "binary_gzip_sha256": p.file_digest(source_inputs, p.BINARY),
    }
    skill_data = {name: name.encode() for name in p.SKILL}
    for name, raw in skill_data.items():
        put(home, f".agents/skills/use-mulgae/{name}", raw)
    put(
        home,
        ".local/lib/node_modules/herdr-zcode/package.json",
        b'{"name":"herdr-zcode","version":"0.2.1"}',
    )
    package = home / ".local/lib/node_modules/herdr-zcode"
    pin_skill = p.skill_digest(home, ".agents/skills/use-mulgae", p.SKILL)
    monkeypatch.setattr(
        p,
        "RELEASES",
        {tag: (*p.RELEASES[tag][:2], pin_skill) for tag in (p.OLD, p.NEW)},
    )
    for kind, profile_name, version in (
        ("prior-artifact", "stable", "0.1.24"),
        ("artifact", p.PROFILE, development.removeprefix("v")),
    ):
        artifact = workspace / kind / "plugins/aquarium"
        for name in (
            "dev-setup-global/scripts/inspect_global_tools.py",
            "version/scripts/inspect_versions.py",
        ):
            put(artifact, f"skills/{name}", name.encode())
        shutil.copytree(
            artifact, home / f".codex/plugins/cache/test-market/aquarium/{version}"
        )
        put(
            workspace,
            f"profile/{profile_name}.json",
            p.canonical(
                {
                    "profile_id": "mulgae-test",
                    "components": [
                        {
                            "name": "aquarium-plugin",
                            "version": version,
                            "skill_tree": {
                                "sha256": p.skill_digest(
                                    artifact, "skills", p.inventory(artifact / "skills")
                                )
                            },
                        }
                    ],
                }
            ),
        )
        pin_entries[kind] = suite.lib.tree_sha256_from_directory(workspace / kind)
    candidate = {
        "git_sha": git("rev-parse", "HEAD"),
        "development_version": development,
        "artifact_tree_sha256": pin_entries["artifact"],
    }
    profile_sha = p.file_digest(workspace, f"profile/{p.PROFILE}.json")
    inputs = {
        "schema": suite.lib.INPUTS_SCHEMA,
        "candidate": candidate,
        "prior": {"artifact_tree_sha256": pin_entries["prior-artifact"]},
        "harness_tree_sha256": suite.lib.tree_sha256_from_directory(
            harness / "tests/vm/recipes"
        ),
        "mulgae_adoption": {
            "payload_root": p.PAYLOAD,
            "profile_sha256": profile_sha,
            "baseline_binary_sha256": bin_info["binary_sha256"],
            "stable_profile_sha256": p.file_digest(workspace, "profile/stable.json"),
            "checkout_bundle_sha256": p.file_digest(workspace, "checkout.bundle"),
            "target": bin_info,
            "baseline": bin_info,
            "package_files": {
                name: p.file_digest(package, name) for name in p.inventory(package)
            },
            "files": {
                name: p.file_digest(source_inputs, name)
                for name in p.inventory(source_inputs)
            },
        },
    }
    put(harness, "inputs.json", p.canonical(inputs))
    selected = sorted(p.inventory(workspace))
    native_digest = "sha256:" + host.host_bundle.tree_sha256(workspace, selected)
    put(workspace, "operator-parent-context.json", PARENT.encode())
    put(
        native,
        "guest.json",
        p.canonical(
            {
                "schema": "haepari.guest-request/v2",
                "job_root": str(native.parent),
                "request": {
                    "identity": {
                        "JobID": "job-one",
                        "LeaseGeneration": 7,
                        "Nonce": "a" * 64,
                    }
                },
                "input_digest": native_digest,
                "profile_digest": "sha256:" + profile_sha,
                "inventory": base64.b64encode(
                    p.canonical(
                        {
                            "tree_sha256": native_digest,
                            "entries": [
                                {
                                    "path": name,
                                    "size": (workspace / name).stat().st_size,
                                    "executable": p.read(workspace, name)[1],
                                    "sha256": "sha256:"
                                    + p.file_digest(workspace, name),
                                }
                                for name in selected
                            ],
                        }
                    )
                ).decode(),
            }
        ),
    )
    for key, value in {
        "HAEPARI_PARENT_CONTEXT": PARENT,
        "AQUARIUM_VM_JOB_ID": "job-one",
        "AQUARIUM_VM_LEASE_GENERATION": "7",
        "AQUARIUM_EXPECTED_GUEST_UUID": GUEST_UUID,
        "AQUARIUM_GUEST_HOME": str(home),
        "AQUARIUM_GUEST_CODEX": "/fixture/codex",
        "AQUARIUM_GUEST_PYTHON": sys.executable,
        "AQUARIUM_MARKETPLACE_NAME": "test-market",
        "PATH": f"{binary.parent}{os.pathsep}{os.environ['PATH']}",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.chdir(harness)
    tools = {
        "version": p.OLD,
        "plugin": "0.1.24",
        "registrations": {},
        "controller_running": False,
        "global": {
            "schema_version": "aquarium-dev-setup-global-inspection.v13",
            "tools": {
                "herdr-zcode": {
                    "selection_state": "path_matches_canonical",
                    "cli": {
                        "installed": True,
                        "status": "installed",
                        "version": "0.2.1",
                    },
                    "desktop": {"status": "missing", "compatible": None},
                    "installation_prerequisites": {
                        "node": {"supported": True},
                        "npm": {"supported": True},
                    },
                    "paired_skill": {
                        "status": "configured",
                        "duplicate": False,
                        "files": [
                            {"path": name, "sha256": pin, "present": True}
                            for name, pin in sorted(p.HERDR_SKILL.items())
                        ],
                    },
                }
            },
        },
        "version_report": {
            "schema": "aquarium-version-report/v1",
            "components": [
                {
                    "name": name,
                    "local": {"status": "observed", "version": "0.2.1"},
                    "latest": {"status": "not_requested"},
                }
                for name in ["herdr-zcode", *(f"component-{i}" for i in range(18))]
            ],
        },
    }
    real_run = subprocess.run

    def probe(argv, **kwargs):
        if argv[0] == "/usr/sbin/sysctl":
            return subprocess.CompletedProcess(argv, 0, "1\n", "")
        if argv[0] == "/usr/sbin/ioreg":
            return subprocess.CompletedProcess(
                argv, 0, f'"IOPlatformUUID" = "{GUEST_UUID}"\n', ""
            )
        if argv[0] == "/bin/ps":
            assert argv == [
                "/bin/ps",
                "-ww",
                "-p",
                str(CONTROLLER_PID),
                "-o",
                "lstart=",
                "-o",
                "command=",
            ]
            if tools["controller_running"]:
                return subprocess.CompletedProcess(
                    argv,
                    0,
                    "Sat Nov 28 08:00:00 2026 /fixture/haepari daemon run\n",
                    "",
                )
            return subprocess.CompletedProcess(argv, 1, "", "")
        if argv[0] == str(binary):
            output = {"name": "mulgae", "version": tools["version"]}
        elif argv[:4] == ["/fixture/codex", "plugin", "marketplace", "list"]:
            output = {
                "marketplaces": [
                    {
                        "name": name,
                        "marketplaceSource": {"sourceType": "local", "source": value},
                    }
                    for name, value in tools["registrations"].items()
                ]
            }
        elif argv[:4] == ["/fixture/codex", "plugin", "marketplace", "add"]:
            tools["registrations"]["test-market"] = argv[4]
            output = {}
        elif argv[:3] == ["/fixture/codex", "plugin", "list"]:
            output = {"installed": [{"name": "aquarium", "version": tools["plugin"]}]}
        elif len(argv) >= 3 and argv[2].endswith("/inspect_global_tools.py"):
            assert argv[3:] == ["--component", "herdr-zcode"]
            output = tools["global"]
        elif len(argv) >= 3 and argv[2].endswith("/inspect_versions.py"):
            assert argv[3:] == ["--offline"]
            output = tools["version_report"]
        else:
            return real_run(argv, **kwargs)
        return subprocess.CompletedProcess(argv, 0, json.dumps(output), "")

    monkeypatch.setattr(subprocess, "run", probe)
    monkeypatch.setattr(suite.lib.platform, "system", lambda: "Darwin")
    return guest_main.Context(), results, tools


def guest_phase(monkeypatch, phase, fixture=None):
    args = ["guest_main.py", "--suite", p.SUITE, "--phase", phase]
    if fixture is not None:
        args.extend(("--fixture", fixture))
    with monkeypatch.context() as patch:
        patch.setattr(sys, "argv", args)
        return guest_main.main()


@pytest.fixture
def environment(sealed_guest, monkeypatch):
    assert guest_phase(monkeypatch, "ready") == 0
    return sealed_guest


def as_candidate(context, tools):
    suite.run(context, "prepare")
    tools.update(version=p.NEW, plugin=context.dev_version.removeprefix("v"))
    suite.run(context, "candidate")


def put_case(root, results, name, status):
    artifact = results / "originals" / f"{name}.json"
    suite.emit(artifact, {"observed": name})
    suite.emit(
        root / "receipts" / f"case-{name}.json",
        {
            "status": status,
            "reason": "fixture observation",
            "evidence_references": [f"{suite.RESULTS}/originals/{artifact.name}"],
        },
    )


def consumer_identity():
    return {
        "name": "review",
        "session_id": "s_fixture",
        "run_id": "r_fixture",
        "invocation_id": "invocation-fixture",
        "installation_id": "isolated-controller",
        "lock_id": "mulgae-review",
        "request_id": "lock-ticket",
        "grant_id": "lock-grant",
        "generation": 2,
        "pids": [2**30],
        "controller_pid": CONTROLLER_PID,
    }


def start_consumer(context, root, tools, *, running=False):
    name = "recovery/consumer.json"
    suite.emit(root / name, consumer_identity())
    tools["controller_running"] = True
    suite.run(context, "register-consumer", name)
    tools["controller_running"] = running


def settlement_fixture(root, fault=None):
    consumer = consumer_identity()
    time = "2026-07-23T06:00:01.123Z"
    run = {key: consumer[key] for key in ("session_id", "run_id")}
    grant = {
        key: consumer[key]
        for key in (
            "installation_id",
            "lock_id",
            "request_id",
            "grant_id",
            "generation",
        )
    }
    release = {
        "operation": "release",
        "state": "released",
        "request_id": consumer["request_id"],
        "grant_id": consumer["grant_id"],
        "recorded_at": time,
    }
    current = {**grant, "state": "released", "ended_at": time}
    originals = {
        "invocation": {
            **run,
            "schema_version": "mulgae-runtime-invocation-status.v2",
            "invocation_id": "wrong"
            if fault == "wrong-invocation"
            else consumer["invocation_id"],
            "process_state": "running" if fault == "non-terminal" else "succeeded",
            "completed_at": time,
            "attempt_id": "a_fixture",
            "ordinal": 1,
        },
        "run": {
            **run,
            "schema_version": "mulgae-runtime-run-status.v3",
            "state": "completed",
            "completed_at": time,
        },
        "coordination": {
            **run,
            "schema_version": "mulgae-haepari-lock-intent.v2",
            "local_drain_state": "verified",
            "installation_id": consumer["installation_id"],
            "resource_id": consumer["lock_id"],
            "observed_receipt": release,
            "observed_request": current,
        },
        "release": {
            "schema": "haepari.envelope/v1",
            "operation": "lock.release",
            "ok": True,
            "data": {
                "receipt": release,
                "current": {
                    **current,
                    **(
                        {"installation_id": "foreign"}
                        if fault == "wrong-controller"
                        else {}
                    ),
                },
            },
        },
    }
    record = {"name": consumer["name"], "originals": {}}
    for name, body in originals.items():
        path = f"recovery/{name}.json"
        suite.emit(root / path, body)
        record["originals"][name] = {"path": path, "sha256": p.file_digest(root, path)}
    suite.emit(root / "recovery/settle.json", record)
    return record


def provision(context, root, destination, source=None, consumer=None, *, mutable=False):
    request = "recovery/creation.json"
    suite.emit(
        root / request,
        {
            "path": destination,
            "source": source,
            "consumer": consumer,
            "mutable": mutable,
        },
    )
    suite.run(context, "register-owned", request)
    return root / destination


def test_mutable_project_and_npm_cache_are_disposed(environment):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    project = provision(context, root, "fixtures/mutable-project", mutable=True)
    cache = provision(context, root, "scratch/npm-cache", mutable=True)
    git_repository(project / "repo", {"tracked.md": b"project fixture"})
    put(project, "repo/.mulgae/local.yaml", b"generated local configuration")
    put(cache, "_cacache/content-v2/sha512/cache-entry", b"offline npm cache")
    keep = put(root, "recovery/pending.json", b"pending input to preserve")
    suite.run(context, "preserve-path", "recovery/pending.json")
    suite.run(context, "consumer-cleanup")
    receipt = suite.read(results / "consumer-cleanup.json")
    assert receipt["remaining_disposable"] == [] and receipt["status"] == "verified"
    assert not project.exists() and not cache.exists()
    assert suite.scan_work(root) == {}
    assert keep.read_bytes() == b"pending input to preserve"


def test_retained_upgrade_cleanly_excludes_custody(environment, monkeypatch):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    put(root, "recovery/source", b"owned")
    provision(context, root, "scratch/input", "recovery/source")
    marker = root / "recovery/keep"
    marker.write_bytes(b"recoverable")
    suite.run(context, "preserve-path", "recovery/keep")
    entry = {
        "relative_path": f"{suite.CUSTODY}/{root.name}/ownership.json",
        "installation_scope": "user-global",
        "sha256": "d" * 64,
        "executable": False,
    }
    # Real Context inventories omit this entire external tree.
    assert entry not in suite.snapshot(context)
    suite.run(context, "consumer-cleanup")
    assert (
        suite.read(results / "consumer-cleanup.json")["consumer_cleanup"] == "verified"
    )
    assert not any((root / name).exists() for name in suite.WORK)
    assert marker.read_bytes() == b"recoverable"
    assert suite.read(root / "ownership.json")["entries"] == {}
    assert tools["version"] == p.NEW


@pytest.mark.parametrize("fault", ["unowned", "replaced", "unsettled"])
def test_refusal_prevents_deletion(environment, fault):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    put(root, "recovery/source", b"owned")
    item = provision(context, root, "fixtures/owned", "recovery/source")
    if fault == "unowned":
        (root / "fixtures/unowned").write_bytes(b"unowned")
    if fault == "replaced":
        replacement = root / "fixtures/other"
        replacement.write_bytes(b"replacement")
        replacement.replace(item)
    if fault == "unsettled":
        start_consumer(context, root, tools)
    with pytest.raises(suite.lib.RecipeError):
        suite.run(context, "consumer-cleanup")
    assert item.is_file()
    assert not (results / "consumer-cleanup.json").exists()
    assert len(list((root / "receipts").glob("consumer-cleanup-*.json"))) == 1


def test_manual_deadline_removes_only_job_directory(environment, tmp_path, monkeypatch):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    pending = root / "fixtures/pending.json"
    pending.write_bytes(b"pending")
    recovery = root / "recovery/recovery.json"
    suite.emit(recovery, {"resume": True})
    start_consumer(context, root, tools)
    suite.run(context, "stage-evidence")
    with pytest.raises(suite.lib.RecipeError, match="settlement unconfirmed"):
        suite.run(context, "complete-template")
    (receipt,) = (root / "receipts").glob("completion-refusal-*.json")
    saved = {
        path: path.read_bytes()
        for path in (pending, recovery, receipt, root / "ownership.json")
    }
    assert not (results / "result.json").exists()
    _, calls, _ = host_fixture(tmp_path, monkeypatch, context, results)

    with pytest.raises(host.Refusal, match="guest did not verify"):
        host.main()
    assert not native_completions(calls)

    native = context.root.parent
    assert context.root.name == "workspace"
    shutil.rmtree(native)
    assert not native.exists()
    assert {path: path.read_bytes() for path in saved} == saved


@pytest.mark.parametrize("kind", ["missing-baseline", "cleanup-refusal", "pass"])
def test_nonpass_and_pass_finalize_with_all_declared_receipts(environment, kind):
    context, results, tools = environment
    root, _ = suite.custody(context)
    if kind == "missing-baseline":
        tools["version"] = "v0.1.27"
        suite.run(context, "prepare")
    else:
        as_candidate(context, tools)
        for name in p.CASES[:-1]:
            put_case(root, results, name, "pass")
        if kind == "cleanup-refusal":
            (root / "scratch/stale").write_bytes(b"retained")
            suite.run(context, "preserve-path", "scratch/stale")
            with pytest.raises(suite.lib.RecipeError):
                suite.run(context, "consumer-cleanup")
        else:
            suite.run(context, "consumer-cleanup")
    suite.run(context, "stage-evidence")
    suite.run(context, "complete-template")
    result, template = suite.validate_final(context, results)
    assert all((results / name).is_file() for name in p.OUTPUTS)
    expected = {
        "missing-baseline": ("incomplete", "unverified"),
        "cleanup-refusal": ("fail", "failed"),
        "pass": ("pass", "verified"),
    }
    assert (result["outcome"], result["consumer_cleanup"]) == expected[kind]
    if kind == "missing-baseline":
        assert suite.read(results / "candidate.json")["status"] == "not_run"
    assert len(template["scenarios"]) == len(p.CASES)


def host_fixture(tmp_path, monkeypatch, context, results, *, controls=None):
    run = tmp_path.resolve() / "host-run"
    run.mkdir(mode=0o700)
    bind = suite.binding(context)
    record = {
        "schema": host.RUN_SCHEMA,
        "suite": p.SUITE,
        "controller_home": str(tmp_path / "controller"),
        "installation_id": "installed",
        "installation_binding": {
            "candidate_git_sha": bind["candidate"]["git_sha"],
            "artifact_tree_sha256": bind["candidate"]["artifact_tree_sha256"],
            "development_version": bind["candidate"]["development_version"],
        },
        "jobs": [
            {
                "suite": p.SUITE,
                "job_id": "job-one",
                "mode": "manual",
                "spec": "spec.json",
            }
        ],
    }
    selected = [
        "harness/inputs.json",
        *(
            f"harness/tests/vm/recipes/{name}"
            for name in (
                "guest_entry.sh",
                "guest_main.py",
                "mulgae_adoption.py",
                "recipe_lib.py",
            )
        ),
    ]
    bundle = run / "bundle"
    for name in selected:
        raw, executable = p.read(context.root, name)
        put(bundle, name, raw, executable=executable)
    spec = {
        "suite": p.SUITE,
        "mode": "manual",
        "resource_id": "vm",
        "input": {
            "root": str(bundle),
            "selected_files": selected,
            "inventory_digest": host.host_bundle.tree_sha256(bundle, selected),
        },
        "environment": {
            "profile_id": bind["profile_id"],
            "profile_digest": bind["profile_sha256"],
        },
        "manual": {"required_scenarios": list(p.CASES)},
        "workload": {
            "environment": {},
            "required_outputs": [f"{suite.RESULTS}/{name}" for name in p.OUTPUTS],
        },
    }
    host.save(run / "spec.json", spec)
    record["jobs"][0]["spec_sha256"] = p.digest((run / "spec.json").read_bytes())
    host.save(run / "run.json", record)
    fake = put(run, "haepari-fixture", b"fixture process boundary", executable=True)
    monkeypatch.setenv("HAEPARI_HOME", record["controller_home"])
    monkeypatch.setenv("HAEPARI", str(fake))
    monkeypatch.delenv("HAEPARI_PARENT_CONTEXT", raising=False)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "host_wrapper.py",
            "submit-complete",
            "--run-dir",
            str(run),
            "--guest-ssh-target",
            "fake",
            "--guest-workspace",
            str(context.root),
            "--observer",
            "fixture",
        ],
    )
    calls = []
    if controls is None:
        controls = {}
    real_run = subprocess.run

    def ssh_process(argv, **kwargs):
        if argv[0] != "ssh":
            return real_run(argv, **kwargs)
        calls.append(("ssh",))
        if controls.pop("disconnect", False):
            return subprocess.CompletedProcess(argv, 255, "", "ssh disconnected")
        script = kwargs["input"]
        preflight, command = script.split("exec /usr/bin/env -i", 1)
        assert (
            "tests/vm/recipes/guest_entry.sh --suite mulgae-adoption --phase verify-completion"
            in command
        )
        shell = real_run(["/bin/sh", "-s"], **{**kwargs, "input": preflight})
        if shell.returncode:
            return shell
        calls.append(("guest-verifier",))
        with (
            monkeypatch.context() as patch,
            redirect_stdout(io.StringIO()) as output,
        ):
            patch.setenv("HAEPARI_PARENT_CONTEXT", PARENT)
            code = guest_phase(patch, "verify-completion")
        return subprocess.CompletedProcess(argv, code, output.getvalue(), "")

    def haepari_invoke(binary, *arguments, timeout=120, mutating=False):
        assert binary == str(fake)
        command = tuple(arguments)
        calls.append(command)
        current = {
            "job_id": "job-one",
            "lease_generation": 7,
            "job_revision": controls.get("revision", 8),
            "job_state": controls.get("state", "awaiting_manual"),
            "verdict": controls.get("verdict", ""),
            "admission": {
                "input_digest": "sha256:" + spec["input"]["inventory_digest"],
                "resource_id": spec["resource_id"],
                "environment_profile_id": spec["environment"]["profile_id"],
                "environment_profile_digest": "sha256:"
                + spec["environment"]["profile_digest"],
            },
        }
        if command[0] == "doctor":
            data = {"installation_id": "installed"}
        elif command[0] == "inspect":
            data = {"receipt": current}
            if "result" in controls:
                data["result"] = controls["result"]
        elif command[0] == "events":
            data = {
                "snapshot": current,
                "events": [
                    {
                        "job_id": "job-one",
                        "kind": "manual_preparation_stopped",
                        "payload": {
                            "workspace": str(context.root),
                            "backend": "utm-macos",
                        },
                    },
                    *controls.get("events", []),
                ],
            }
        else:
            assert mutating
            assert command[:3] == ("manual", "complete", "job-one")
            raw = Path(command[4]).read_bytes()
            assert json.loads(raw)["expected_revision"] == current["job_revision"]
            controls.setdefault("sent", []).append(raw)
            if controls.pop("uncertain", False):
                raise host.Refusal(
                    "Haepari caller deadline expired; reconnect with the original "
                    "run directory, spec and key"
                )
            data = current
        return 0, {"schema": host.ENVELOPE_SCHEMA, "ok": True, "data": data}

    monkeypatch.setattr(subprocess, "run", ssh_process)
    monkeypatch.setattr(host, "invoke", haepari_invoke)
    return run, calls, spec


def native_completions(calls):
    return [argv for argv in calls if argv[:2] == ("manual", "complete")]


def test_transient_ssh_retry_keeps_guest_receipts_and_submits_once(
    environment, tmp_path, monkeypatch
):
    context, results, tools = environment
    tools["version"] = "v0.1.27"
    suite.run(context, "prepare")
    suite.run(context, "complete-template")
    run, calls, _ = host_fixture(
        tmp_path, monkeypatch, context, results, controls={"disconnect": True}
    )
    root, _ = suite.custody(context)
    immutable = (
        *suite.physical_tree(results),
        *suite.physical_tree(root),
        run / "run.json",
    )
    saved = {path: path.read_bytes() for path in immutable if path.is_file()}
    with pytest.raises(host.Refusal, match="retry on the same Job"):
        host.main()
    assert not native_completions(calls)
    assert {path: path.read_bytes() for path in saved} == saved
    assert not list((root / "receipts").glob("completion-refusal-*"))
    assert (
        json.loads((run / "mulgae-completion-transport.jsonl").read_text())["retryable"]
        is True
    )
    assert host.main() == 0
    assert host.main() == 0
    assert calls.count(("ssh",)) == 2
    assert len(native_completions(calls)) == 1
    assert all(
        path.read_bytes() == raw
        for path, raw in saved.items()
        if path.name != "run.json"
    )


@pytest.mark.parametrize(
    "transition", ["completed", "same-revision", "changed-revision", "changed-evidence"]
)
def test_uncertain_native_completion_reconciles_original_job(
    environment, tmp_path, monkeypatch, transition
):
    context, results, tools = environment
    tools["version"] = "v0.1.27"
    suite.run(context, "prepare")
    suite.run(context, "complete-template")
    root, _ = suite.custody(context)
    controls = {"uncertain": True}
    run, calls, _ = host_fixture(
        tmp_path, monkeypatch, context, results, controls=controls
    )
    with pytest.raises(host.Refusal, match="caller deadline expired"):
        host.main()
    original = (run / "mulgae-manual-completion.json").read_bytes()
    assert controls["sent"] == [original]
    if transition == "completed":
        controls.update(
            state="collecting",
            revision=9,
            events=[
                {
                    "cursor": 11,
                    "job_id": "job-one",
                    "kind": "manual_completed",
                    "payload": json.loads(original),
                }
            ],
        )
        assert host.main() == 0
        assert calls.count(("ssh",)) == 1
        assert controls["sent"] == [original]
        assert (
            host.load_record(run)["jobs"][0]["mulgae_manual_completion"][
                "completion_event_cursor"
            ]
            == 11
        )
    elif transition == "same-revision":
        assert host.main() == 0
        assert calls.count(("ssh",)) == 2
        assert controls["sent"] == [original, original]
    elif transition == "changed-revision":
        controls["revision"] = 9
        with pytest.raises(host.Refusal, match="revision or lease changed"):
            host.main()
        assert calls.count(("ssh",)) == 1
        with pytest.raises(host.Refusal, match="renew the guest completion admission"):
            host.main()
        with monkeypatch.context() as patch:
            patch.setenv("HAEPARI_PARENT_CONTEXT", PARENT)
            assert guest_phase(patch, "complete-template", "renew-admission") == 0
        assert host.main() == 0
        assert [json.loads(raw)["expected_revision"] for raw in controls["sent"]] == [
            8,
            9,
        ]
    else:
        suite.emit(root / "receipts/completion-refusal-new.json", {"reason": "new"})
        with pytest.raises(host.Refusal, match="guest did not verify"):
            host.main()
        assert controls["sent"] == [original]
        return
    completion = host.load_record(run)["jobs"][0]["mulgae_manual_completion"]
    assert completion["state"] == "acknowledged"
    assert (run / "mulgae-manual-completion.json").read_bytes() == original


@pytest.mark.parametrize(
    ("reason", "verdict", "status", "exit_code"),
    [
        ("manual_deadline", "INCOMPLETE", "deadline-expired", 3),
        ("manual_cancelled", "CANCELLED", "cancelled", 4),
        ("manual_cancelled", "INCOMPLETE", "cancelled", 3),
        (None, "PASS", "job-advanced", 2),
    ],
)
def test_uncertain_completion_requires_native_event_matching_saved_request(
    environment, tmp_path, monkeypatch, reason, verdict, status, exit_code
):
    context, results, tools = environment
    tools["version"] = "v0.1.27"
    suite.run(context, "prepare")
    suite.run(context, "complete-template")
    controls = {"uncertain": True}
    run, calls, _ = host_fixture(
        tmp_path, monkeypatch, context, results, controls=controls
    )
    with pytest.raises(host.Refusal, match="caller deadline expired"):
        host.main()
    original = (run / "mulgae-manual-completion.json").read_bytes()
    kind, body = (
        ("manual_aborted", {"reason": reason})
        if reason
        else (
            "manual_completed",
            {**json.loads(original), "observer": "another observer"},
        )
    )
    controls.update(
        state="finished",
        revision=9,
        verdict=verdict,
        result={"job_id": "job-one", "final_verdict": verdict},
        events=[{"cursor": 11, "job_id": "job-one", "kind": kind, "payload": body}],
    )
    assert host.main() == exit_code
    assert host.main() == exit_code
    attempt = host.load_record(run)["jobs"][0]["mulgae_manual_completion"]
    assert attempt["state"] == status and attempt["native_verdict"] == verdict
    assert attempt["exit_code"] == exit_code
    assert calls.count(("ssh",)) == 1 and controls["sent"] == [original]
    assert (run / "mulgae-manual-completion.json").read_bytes() == original


@pytest.mark.parametrize(
    "fault",
    [
        "new-refusal",
        "unconfirmed",
        "native-sibling",
        "workspace-residue",
        "inside-results",
        "wrong-workspace",
        "changed-verifier",
        "unsealed-module",
        "host-verifier",
    ],
)
def test_submit_entrypoint_blocks_stale_or_unsafe_completion(
    environment, tmp_path, monkeypatch, fault
):
    context, results, tools = environment
    tools["version"] = "v0.1.27"
    suite.run(context, "prepare")
    suite.run(context, "complete-template")
    run, calls, _ = host_fixture(tmp_path, monkeypatch, context, results)
    root, ledger = suite.custody(context)
    if fault == "new-refusal":
        suite.emit(root / "receipts/completion-refusal-new.json", {"reason": "new"})
    elif fault == "unconfirmed":
        ledger["consumers"]["review"] = consumer_identity()
        suite.emit(root / "ownership.json", ledger)
    elif fault == "wrong-workspace":
        sys.argv[sys.argv.index("--guest-workspace") + 1] = str(
            context.root.with_name("unexpected")
        )
    elif fault == "host-verifier":
        (run / "bundle/harness/tests/vm/recipes/guest_entry.sh").write_bytes(
            b"unsealed"
        )
    elif fault == "changed-verifier":
        (context.root / "harness/tests/vm/recipes/guest_entry.sh").write_bytes(
            b"unsealed"
        )
    elif fault == "unsealed-module":
        put(
            context.root,
            "harness/tests/vm/recipes/json.py",
            b"raise RuntimeError('unsealed')\n",
        )
    else:
        misplaced = {
            "native-sibling": context.root.parent / "recovery/pending.json",
            "workspace-residue": context.root / "some-other-path/requests/input.json",
            "inside-results": results / "originals/misplaced/pending.json",
        }[fault]
        put(misplaced.parent, misplaced.name, b"pending recovery bytes")
    refused_before_ssh = fault in {"wrong-workspace", "host-verifier"}
    match = "native Job workspace" if refused_before_ssh else "guest did not verify"
    with pytest.raises(host.Refusal, match=match):
        host.main()
    assert not native_completions(calls)
    assert (("ssh",) in calls) is not refused_before_ssh
    if fault == "unsealed-module":
        assert ("guest-verifier",) not in calls


@pytest.mark.parametrize(
    ("kind", "reported"),
    [
        ("missing", "INCOMPLETE"),
        ("refused", "FAIL"),
        ("verified", "PASS"),
        ("stale-index", "PASS"),
        ("missing", "PASS"),
        ("refused", "PASS"),
    ],
)
def test_real_host_collection_preserves_nonpass_and_blocks_promotions(
    environment, tmp_path, monkeypatch, kind, reported
):
    context, results, tools = environment
    root, _ = suite.custody(context)
    if kind == "missing":
        tools["version"] = "v0.1.27"
        suite.run(context, "prepare")
    else:
        as_candidate(context, tools)
        for case in p.CASES[:-1]:
            put_case(root, results, case, "pass")
        if kind == "refused":
            (root / "scratch/recovery").touch()
            suite.run(context, "preserve-path", "scratch/recovery")
            with pytest.raises(suite.lib.RecipeError):
                suite.run(context, "consumer-cleanup")
        else:
            suite.run(context, "consumer-cleanup")
    suite.run(context, "complete-template")
    if kind == "stale-index":
        index = suite.read(results / "case-index.json")
        index["cases"]["native-input"]["reason"] = "changed after staging"
        suite.emit(results / "case-index.json", index)
    run, _, spec = host_fixture(tmp_path, monkeypatch, context, results)
    record = host.load_record(run)
    entry = record["jobs"][0]
    listed = [
        {
            "path": name,
            "size_bytes": (context.root / name).stat().st_size,
            "sha256": p.digest((context.root / name).read_bytes()),
        }
        for name in spec["workload"]["required_outputs"]
    ]
    terminal = {
        "schema": "haepari.result/v2",
        "job_id": "job-one",
        "lease_generation": 7,
        "final_verdict": reported,
        "artifacts": listed,
    }

    def export(binary, *arguments, timeout=120, mutating=False):
        assert binary == "fake"
        assert not mutating
        assert arguments[:3] == ("export", "job-one", "--to")
        destination = Path(arguments[3])
        for row in listed:
            target = destination / "artifacts" / row["path"]
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(context.root / row["path"], target)
        (destination / "output.log").write_text("fixture")
        host.save(destination / "result.json", terminal)
        host.save(
            destination / "manifest.json",
            {
                "schema": "haepari.artifact-manifest/v1",
                "job_id": "job-one",
                "result": terminal,
                "files": [{**row, "path": "artifacts/" + row["path"]} for row in listed]
                + [
                    {
                        "path": "output.log",
                        "sha256": p.digest(b"fixture"),
                        "size_bytes": 7,
                    }
                ],
            },
        )
        # Haepari's log is a native declaration too.
        terminal["logs"] = [
            {"path": "output.log", "sha256": p.digest(b"fixture"), "size_bytes": 7}
        ]
        host.save(destination / "result.json", terminal)
        manifest = json.loads((destination / "manifest.json").read_text())
        manifest["result"] = terminal
        host.save(destination / "manifest.json", manifest)
        return 0, {"schema": host.ENVELOPE_SCHEMA, "ok": True, "data": {}}

    monkeypatch.setattr(host, "invoke", export)
    actual, code = host.settle_suite_result(
        "fake", run, record, entry, reported, host.VERDICT_EXITS[reported], terminal
    )
    if reported == "PASS" and kind != "verified":
        assert (actual, code) == ("ACCEPTANCE-BLOCKED", 3)
    else:
        assert (actual, code) == (reported, host.VERDICT_EXITS[reported])
        assert (
            entry["observation"]["consumer_cleanup"]
            == {
                "missing": "unverified",
                "refused": "failed",
                "verified": "verified",
            }[kind]
        )


def assert_staged_generation(results):
    marker = suite.read(results / "stage-evidence.json")
    assert all(
        p.file_digest(results, name) == pin for name, pin in marker["files"].items()
    )
    archive = results / "case-evidence.tar"
    manifest = suite.read(results / "case-evidence.manifest.json")
    p.verify_tar(archive, manifest, results)
    return suite.read(results / "case-index.json")


@pytest.mark.parametrize(
    "target", (".stage-pending", *suite.STAGE_FILES, ".stage-committed")
)
@pytest.mark.parametrize("timing", ["before", "after"])
def test_interrupted_restage_recovers_consistent_generation(
    environment, monkeypatch, target, timing
):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    suite.run(context, "stage-evidence")
    initial = assert_staged_generation(results)
    put_case(root, results, "native-input", "pass")
    original = Path.replace

    def replace(self, destination):
        if destination == results / target:
            if timing == "after":
                original(self, destination)
            raise OSError(f"interrupted {timing} {target}")
        return original(self, destination)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "replace", replace)
        with pytest.raises(OSError, match="interrupted"):
            suite.run(context, "stage-evidence")
    marker = results / "stage-evidence.json"
    if marker.exists():
        visible = assert_staged_generation(results)
        assert (
            visible == initial or visible["cases"]["native-input"]["status"] == "pass"
        )
    assert not (results / "result.json").exists()
    suite.run(context, "stage-evidence")
    assert (
        assert_staged_generation(results)["cases"]["native-input"]["status"] == "pass"
    )
    assert not list(results.glob(".stage-*"))
    suite.run(context, "consumer-cleanup")
    suite.run(context, "complete-template")
    assert suite.validate_final(context, results)[0]["outcome"] == "incomplete"


@pytest.mark.parametrize("fault", ["staged", "dirty", "ignored", "skip-worktree"])
def test_read_only_guard_refuses_changed_sealed_checkout(
    environment, monkeypatch, capsys, fault
):
    context, results, _ = environment
    checkout = context.checkout
    tracked = checkout / "tests/vm/run_acceptance.py"
    if fault == "ignored":
        (checkout / "ignored").touch()
    elif fault == "skip-worktree":
        subprocess.run(
            [
                "git",
                "-C",
                str(checkout),
                "update-index",
                "--skip-worktree",
                str(tracked),
            ],
            check=True,
        )
    else:
        tracked.write_text("changed")
        if fault == "staged":
            subprocess.run(
                ["git", "-C", str(checkout), "add", str(tracked)], check=True
            )
    assert guest_phase(monkeypatch, "prepare") == 2
    assert "sealed checkout" in capsys.readouterr().out
    assert not (results / "prepare.json").exists()


@pytest.mark.parametrize(
    "mutation",
    [
        "candidate.json",
        "consumer-cleanup.json",
        "stage-evidence.json",
        "case-index.json",
        "case-evidence.manifest.json",
    ],
)
def test_pass_final_receipts_cannot_be_missing(environment, mutation):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    for name in p.CASES[:-1]:
        put_case(root, results, name, "pass")
    suite.run(context, "consumer-cleanup")
    suite.run(context, "complete-template")
    assert suite.validate_final(context, results)[0]["outcome"] == "pass"
    (results / mutation).unlink()
    with pytest.raises(OSError):
        suite.validate_final(context, results)


@pytest.mark.parametrize(
    "fault", ["wrong-invocation", "non-terminal", "wrong-controller"]
)
def test_invalid_native_settlement_blocks_deletion_and_submission(
    environment, tmp_path, monkeypatch, capsys, fault
):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    start_consumer(context, root, tools)
    item = provision(context, root, "scratch/owned", consumer="review")
    receipt = settlement_fixture(root, fault)
    with pytest.raises(suite.lib.RecipeError, match="terminal state"):
        suite.run(context, "settle-consumer", "recovery/settle.json")
    # A forged normalized receipt with matching original hashes still cannot
    # bypass the independent native-content checks at deletion or finalization.
    _, ledger = suite.custody(context)
    ledger["consumers"]["review"]["settlement"] = receipt
    suite.emit(root / "receipts/review-settlement.json", receipt)
    suite.emit(root / "ownership.json", ledger)
    with pytest.raises(suite.lib.RecipeError, match="terminal state"):
        suite.run(context, "consumer-cleanup")
    assert guest_phase(monkeypatch, "complete-template") == 2
    assert "terminal state" in capsys.readouterr().out
    assert item.is_dir()
    assert not (results / "manual-complete-template.json").exists()
    _, calls, _ = host_fixture(tmp_path, monkeypatch, context, results)
    with pytest.raises(host.Refusal, match="guest did not verify"):
        host.main()
    assert not native_completions(calls)


def test_settlement_rechecks_native_receipt_and_observed_process_exit(
    environment, monkeypatch
):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    start_consumer(context, root, tools)
    item = provision(context, root, "scratch/owned", consumer="review")
    settlement_fixture(root)
    suite.run(context, "settle-consumer", "recovery/settle.json")
    kill = os.kill
    with monkeypatch.context() as patch:
        patch.setattr(
            os,
            "kill",
            lambda pid, sig: kill(pid, sig) if pid == CONTROLLER_PID else None,
        )
        with pytest.raises(suite.lib.RecipeError, match="still present"):
            suite.run(context, "consumer-cleanup")
    original = root / "recovery/invocation.json"
    original.write_bytes(b"different native receipt")
    with pytest.raises(suite.lib.RecipeError, match="evidence differs"):
        suite.run(context, "consumer-cleanup")
    assert item.is_dir()
    assert not (results / "consumer-cleanup.json").exists()


def test_live_controller_after_grant_release_blocks_cleanup_and_completion(
    environment, monkeypatch, capsys
):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    start_consumer(context, root, tools, running=True)
    item = provision(context, root, "scratch/owned", consumer="review")
    settlement_fixture(root)
    suite.run(context, "settle-consumer", "recovery/settle.json")
    consumer = suite.read(root / "ownership.json")["consumers"]["review"]
    assert consumer["controller_pid"] == CONTROLLER_PID
    assert consumer["controller_start"] == "2026-11-28T08:00:00+00:00"
    assert guest_phase(monkeypatch, "consumer-cleanup") == 2
    assert "isolated controller process is still present" in capsys.readouterr().out
    assert item.is_dir() and not (results / "consumer-cleanup.json").exists()
    assert guest_phase(monkeypatch, "complete-template") == 2
    assert "isolated controller process is still present" in capsys.readouterr().out
    assert not (results / "manual-complete-template.json").exists()

    tools["controller_running"] = False
    assert guest_phase(monkeypatch, "consumer-cleanup") == 0
    assert guest_phase(monkeypatch, "complete-template") == 0
    assert not item.exists()


def test_post_hoc_registration_blocks_cleanup_and_completion(
    environment, monkeypatch, capsys
):
    context, results, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    start_consumer(context, root, tools)
    residue = put(root, "fixtures/foreign", b"existing unowned residue")
    assert guest_phase(monkeypatch, "register-owned", "recovery/consumer.json") == 2
    with pytest.raises(suite.lib.RecipeError, match="pre-existing"):
        provision(context, root, "fixtures/foreign", consumer="review")
    settlement_fixture(root)
    suite.run(context, "settle-consumer", "recovery/settle.json")
    with pytest.raises(suite.lib.RecipeError, match="unregistered"):
        suite.run(context, "consumer-cleanup")
    assert guest_phase(monkeypatch, "complete-template") == 2
    assert "unresolved residue" in capsys.readouterr().out
    assert residue.read_bytes() == b"existing unowned residue"
    assert not (results / "result.json").exists()


def bytes_and_mtimes(root):
    return {
        path.relative_to(root): (
            path.stat().st_mtime_ns,
            path.read_bytes() if path.is_file() else None,
        )
        for path in suite.physical_tree(root)
    }


@pytest.mark.parametrize("version", range(1, 6))
def test_native_guest_schema_through_ready_dispatcher(
    sealed_guest, monkeypatch, capsys, version
):
    context, results, _ = sealed_guest
    owner_path = context.root.parent / "guest.json"
    owner = suite.read(owner_path)
    owner["schema"] = f"haepari.guest-request/v{version}"
    suite.emit(owner_path, owner)
    if version <= 4:
        assert guest_phase(monkeypatch, "ready") == 0
        assert suite.read(results / "ready.json")["status"] == "verified"
    else:
        before = bytes_and_mtimes(context.root.parent)
        assert guest_phase(monkeypatch, "ready") == 2
        assert "native guest Job directory receipt differs" in capsys.readouterr().out
        assert bytes_and_mtimes(context.root.parent) == before


def test_initial_ready_refuses_symlinked_results_parent_without_writes(
    sealed_guest, tmp_path, monkeypatch, capsys
):
    context, results, _ = sealed_guest
    outside = tmp_path.resolve() / "other-results"
    outside.mkdir()
    put(outside, "keep.json", b"original outside evidence")
    results.parent.symlink_to(outside, target_is_directory=True)
    assert not results.exists()
    outside_before = bytes_and_mtimes(outside), outside.stat().st_mtime_ns
    home_before = bytes_and_mtimes(context.home)
    assert guest_phase(monkeypatch, "ready") == 2
    assert "unsafe linked or nonregular input path" in capsys.readouterr().out
    assert (bytes_and_mtimes(outside), outside.stat().st_mtime_ns) == outside_before
    assert bytes_and_mtimes(context.home) == home_before
    assert not (context.root / "checkout").exists()


@pytest.mark.parametrize(
    ("fault", "message"),
    [
        ("parent", "saved native parent context"),
        ("lease", "Job/lease identity differs"),
        ("payload", "sealed Mulgae input inventory"),
        ("input-seal", "native workspace input differs"),
        ("profile", "sealed profile/"),
        ("bundle-digest", "sealed checkout.bundle differs"),
        ("bundle-head", "does not advertise"),
        ("replay-ready", "preserve the original ready observation"),
        ("overlapping-home", "external custody overlaps"),
    ],
)
def test_prevalidation_dispatch_refuses_without_writes(
    sealed_guest, monkeypatch, capsys, fault, message
):
    context, results, _ = sealed_guest
    if fault == "replay-ready":
        assert guest_phase(monkeypatch, "ready") == 0
    elif fault == "parent":
        monkeypatch.setenv(
            "HAEPARI_PARENT_CONTEXT", PARENT.replace("job-one", "foreign")
        )
    elif fault == "lease":
        monkeypatch.setenv("AQUARIUM_VM_LEASE_GENERATION", "8")
    elif fault == "payload":
        (context.root / p.PAYLOAD / p.BINARY).write_bytes(b"changed delivery bytes")
    elif fault == "profile":
        (context.root / f"profile/{p.PROFILE}.json").write_bytes(b"changed profile")
    elif fault == "bundle-digest":
        (context.root / "checkout.bundle").write_bytes(b"changed bundle")
    elif fault in {"input-seal", "bundle-head"}:
        file = context.root / "harness/inputs.json"
        value = suite.read(file)
        value["candidate"]["git_sha"] = "0" * 40
        suite.emit(file, value)
        if fault == "bundle-head":
            # Simulate native admission of an internally inconsistent seal.
            owner_path = context.root.parent / "guest.json"
            owner = suite.read(owner_path)
            inventory = p.document(base64.b64decode(owner["inventory"]))
            for entry in inventory["entries"]:
                if entry["path"] == "harness/inputs.json":
                    entry.update(
                        size=file.stat().st_size,
                        sha256="sha256:" + p.digest(file.read_bytes()),
                    )
            selected = [entry["path"] for entry in inventory["entries"]]
            inventory["tree_sha256"] = "sha256:" + host.host_bundle.tree_sha256(
                context.root, selected
            )
            owner["input_digest"] = inventory["tree_sha256"]
            owner["inventory"] = base64.b64encode(p.canonical(inventory)).decode()
            suite.emit(owner_path, owner)
    elif fault == "overlapping-home":
        nested = context.root.parent / "unrelated-home"
        nested.mkdir()
        monkeypatch.setenv("AQUARIUM_GUEST_HOME", str(nested))
    result = put(results, "result.json", b"original result bytes\n")
    roots = (context.root.parent, context.home)
    before = [bytes_and_mtimes(root) for root in roots]
    assert guest_phase(monkeypatch, "ready") == 2
    assert message in capsys.readouterr().out
    assert result.read_bytes() == b"original result bytes\n"
    assert [bytes_and_mtimes(root) for root in roots] == before


@pytest.mark.parametrize("schema", ["v9", "v10", "v11", "v12", "v99"])
@pytest.mark.parametrize(
    "fault", [None, "liar-version", "non-offline", "skill-digest", "unverifiable-cli"]
)
def test_observe_candidate_uses_installed_inspector_and_offline_version(
    environment, fault, schema
):
    context, _, tools = environment
    tools.update(version=p.NEW, plugin=context.dev_version.removeprefix("v"))
    tools["global"]["schema_version"] = f"aquarium-dev-setup-global-inspection.{schema}"
    row = tools["global"]["tools"]["herdr-zcode"]
    if fault == "liar-version":
        tools["version_report"]["components"][0]["local"]["version"] = "0.2.2"
    elif fault == "non-offline":
        tools["version_report"]["components"][0]["latest"]["status"] = "observed"
    elif fault == "skill-digest":
        row["paired_skill"]["files"][0]["sha256"] = "0" * 64
    elif fault == "unverifiable-cli":
        row["cli"]["status"] = "unverifiable"
    actual = suite.observe_candidate(context)
    assert actual["plugin"] and actual["package"]
    if schema == "v99":
        assert actual["herdr_zcode"] == {}
    else:
        assert actual["herdr_zcode"]["desktop"]["status"] == "missing"
    assert actual["status"] == (
        "unobserved" if fault or schema == "v99" else "verified"
    )


@pytest.mark.parametrize(
    "fault", [None, "unrelated-registration", "changed-owner", "unrelated-config"]
)
def test_normal_install_sidecar_and_native_readback(environment, fault):
    context, results, tools = environment
    suite.run(context, "prepare")
    tools.update(version=p.NEW, plugin=context.dev_version.removeprefix("v"))
    root, _ = suite.custody(context)
    target = suite.lib.establish_marketplace(
        context.codex,
        context.home,
        context.root / "artifact",
        "artifact",
        suite.lib.RunLedger(root / "recovery/install-ledger.json"),
        context.marketplace,
    )
    if fault == "changed-owner":
        path = suite.lib.owner_sidecar_path(context.home, "artifact")
        owner = suite.read(path)
        owner["artifact_tree_sha256"] = "0" * 64
        suite.emit(path, owner)
    config = f'[marketplaces."{context.marketplace}"]\nsource_type = "local"\nsource = "{target}"\n[plugins."aquarium@{context.marketplace}"]\nenabled = true\n'
    if fault == "unrelated-registration":
        tools["registrations"]["foreign"] = "/unrelated/marketplace"
    if fault == "unrelated-config":
        config = 'sandbox_mode = "changed"\n' + config
    put(context.home, ".codex/config.toml", config.encode())
    suite.run(context, "candidate")
    observed = suite.read(results / "candidate.json")
    assert observed["status"] == ("unobserved" if fault else "verified")
    if fault is None:
        suite.run(context, "consumer-cleanup")
        assert (
            suite.read(results / "consumer-cleanup.json")["consumer_cleanup"]
            == "verified"
        )


@pytest.mark.parametrize(
    ("tag", "fault", "message"),
    [
        ("baseline", "v0.1.30", "newer installed Mulgae"),
        ("baseline", "v1.0.0-beta.1", "newer installed Mulgae"),
        ("baseline", "v0.1.27", "identity changed"),
        ("candidate", "v0.1.29+build.1", "newer installed Mulgae"),
        ("candidate", "changed-executable", "identity changed"),
        ("candidate", "unverified-baseline", "requires a verified released baseline"),
    ],
)
def test_live_payload_guard_before_creation(
    environment, monkeypatch, capsys, tag, fault, message
):
    context, _, tools = environment
    if fault == "unverified-baseline":
        tools["version"] = "v0.1.27"
    if tag == "candidate":
        suite.run(context, "prepare")
    if fault == "changed-executable":
        (context.home / ".local/bin/mulgae").write_bytes(b"replacement binary")
    elif fault != "unverified-baseline":
        tools["version"] = fault
    root, _ = suite.custody(context)
    original = (root / "ownership.json").read_bytes()
    assert guest_phase(monkeypatch, "prepare-payload", tag) == 2
    assert message in capsys.readouterr().out
    assert not list((root / "scratch").iterdir())
    assert (root / "ownership.json").read_bytes() == original


def test_git_sentinel_records_then_refuses_mutation_via_dispatcher(
    environment, monkeypatch, capsys
):
    context, _, tools = environment
    suite.run(context, "prepare")
    root, _ = suite.custody(context)
    git_repository(root / "recovery/original-repo", {"tracked.md": b"original"})
    owned = provision(context, root, "fixtures/sentinel", "recovery/original-repo")
    assert guest_phase(monkeypatch, "record-git-sentinel", "fixtures/sentinel") == 0
    _, ledger = suite.custody(context)
    assert "fixtures/sentinel" in ledger["git_sentinels"]
    (owned / "tracked.md").write_bytes(b"mutated after capture")
    tools.update(version=p.NEW, plugin=context.dev_version.removeprefix("v"))
    assert guest_phase(monkeypatch, "candidate") == 2
    assert "protected fixture Git state drifted" in capsys.readouterr().out


def test_record_case_refuses_symlinked_original_destination(environment, monkeypatch):
    context, results, _ = environment
    suite.run(context, "prepare")
    root, _ = suite.custody(context)
    external = root / "recovery/outside"
    external.mkdir()
    ancestor = results / "originals/native-input/recovery"
    ancestor.mkdir(parents=True)
    (ancestor / "alias").symlink_to(external, target_is_directory=True)
    first = "recovery/first.json"
    second = "recovery/alias/subdirectory/second.json"
    for original in (first, second):
        put(root, original, b"native proof")
    suite.emit(
        root / "recovery/case.json",
        {
            "id": "native-input",
            "status": "pass",
            "reason": "fixture",
            "originals": [first, second],
        },
    )
    original = external.stat().st_mtime_ns
    assert guest_phase(monkeypatch, "record-case", "recovery/case.json") == 2
    assert list(external.iterdir()) == [] and external.stat().st_mtime_ns == original
    assert not (ancestor / "first.json").exists()
    assert not (root / "receipts/case-native-input.json").exists()


@pytest.mark.parametrize(
    ("run_schema", "intent_schema", "extra_intent", "expected_error"),
    [
        ("mulgae-runtime-run-status.v3", "mulgae-haepari-lock-intent.v2", {}, None),
        (
            "mulgae-runtime-run-status.v4",
            "mulgae-haepari-lock-intent.v4",
            {"send_attribution": True, "context_refs": ["aq:test:ref:1"]},
            None,
        ),
        (
            "mulgae-runtime-run-status.v5",
            "mulgae-haepari-lock-intent.v4",
            {"send_attribution": False},
            None,
        ),
        (
            "mulgae-runtime-run-status.v5",
            "mulgae-haepari-lock-intent.v4",
            {"send_attribution": "yes"},
            "attribution fields are invalid",
        ),
        (
            "mulgae-runtime-run-status.v5",
            "mulgae-haepari-lock-intent.v4",
            {"send_attribution": True, "context_refs": [""]},
            "attribution fields are invalid",
        ),
    ],
)
def test_native_settlement_accepts_v5_run_and_v4_attribution_intent(
    environment, run_schema, intent_schema, extra_intent, expected_error
):
    context, _, tools = environment
    as_candidate(context, tools)
    root, _ = suite.custody(context)
    start_consumer(context, root, tools)
    record = settlement_fixture(root)
    for key, schema_val, extra in (
        ("run", run_schema, {}),
        ("coordination", intent_schema, extra_intent),
    ):
        rel = record["originals"][key]["path"]
        doc = suite.read(root / rel)
        doc["schema_version"] = schema_val
        doc.update(extra)
        suite.emit(root / rel, doc)
        record["originals"][key]["sha256"] = p.file_digest(root, rel)
    suite.emit(root / "recovery/settle.json", record)
    if expected_error:
        with pytest.raises(suite.lib.RecipeError, match=expected_error):
            suite.run(context, "settle-consumer", "recovery/settle.json")
    else:
        suite.run(context, "settle-consumer", "recovery/settle.json")
        _, ledger = suite.custody(context)
        assert ledger["consumers"]["review"]["settlement"] == record


def test_agy_primary_plugin_and_registration_without_codex(
    environment, monkeypatch, tmp_path
):
    context, _, _ = environment
    monkeypatch.delenv("AQUARIUM_GUEST_CODEX", raising=False)
    fake_agy = tmp_path / "fake-agy"
    version = context.dev_version.removeprefix("v")
    agy_plugin = context.home / ".gemini/config/plugins/aquarium"
    shutil.copytree(context.root / "artifact/plugins/aquarium", agy_plugin)
    helper = agy_plugin / "skills/dev-setup/scripts/echo_ok.py"
    helper.parent.mkdir(parents=True, exist_ok=True)
    helper.write_text("print('agy-helper-ok')\n")
    # Sync sealed artifact to include the helper file for exact inventory match.
    sealed_helper = (
        context.root / "artifact/plugins/aquarium/skills/dev-setup/scripts/echo_ok.py"
    )
    sealed_helper.parent.mkdir(parents=True, exist_ok=True)
    sealed_helper.write_text("print('agy-helper-ok')\n")
    # Rebind candidate profile skill pin to include the added helper script.
    profile_path = context.root / f"profile/{p.PROFILE}.json"
    prof = json.loads(profile_path.read_text())
    for comp in prof["components"]:
        if comp["name"] == "aquarium-plugin":
            comp["skill_tree"]["sha256"] = p.skill_digest(
                agy_plugin, "skills", p.inventory(agy_plugin / "skills")
            )
    profile_path.write_text(json.dumps(prof))

    fake_agy.write_text(
        f"#!{sys.executable}\n"
        "import json, sys\n"
        "assert sys.argv[1:] == ['plugin', 'list', '--json']\n"
        f"print(json.dumps([{{'name': 'aquarium', 'version': {version!r}, 'installed': True, 'enabled': True, 'source': {str(agy_plugin)!r}}}]))\n"
    )
    fake_agy.chmod(0o755)
    monkeypatch.setenv("AQUARIUM_GUEST_HOST", "agy")
    monkeypatch.setenv("AQUARIUM_GUEST_AGY", str(fake_agy))
    context.host = "agy"
    context.agy = str(fake_agy)
    context._codex = ""
    context.codex_called = False

    snap = suite.registration_snapshot(context)
    assert snap["plugin_enabled"] is True
    assert snap["source"] == str(agy_plugin)
    assert suite.plugin_verified(context, p.PROFILE) is True
    res = suite.installed_helper(context, "dev-setup", "echo_ok.py")
    assert res.returncode == 0 and res.stdout.strip() == "agy-helper-ok"

    # Rebind sealed candidate envelope digest after adding echo_ok.py, then verify
    # approved_marketplace() and upgrade_violations() with AGY staged sources.
    context.inputs["candidate"]["artifact_tree_sha256"] = (
        suite.lib.tree_sha256_from_directory(context.root / "artifact")
    )
    ledger = suite.lib.RunLedger(context.root / "ledger.json")
    before = {
        "inventory": guest_main.Context.inventory_entries(context),
        "registration": snap,
    }
    staged = suite.lib.establish_agy_source(
        context.home, context.agy_source_dir("artifact"), "artifact", ledger
    )
    assert suite.approved_marketplace(context, "artifact") is True
    after_inventory = guest_main.Context.inventory_entries(context)
    after_reg = {**snap, "source": str(staged), "configured_source": str(staged)}
    assert (
        suite.upgrade_violations(
            context, before, after_inventory, after_reg, "artifact"
        )
        == []
    )
    # Tampering with the staged AGY source fails approved_marketplace and upgrade_violations.
    (staged / "tampered.txt").write_text("drift\n")
    assert suite.approved_marketplace(context, "artifact") is False
    assert (
        suite.upgrade_violations(
            context, before, after_inventory, after_reg, "artifact"
        )
        != []
    )
    # L7 nit: corrupt installed AGY manifest raises typed RecipeError.
    corrupt_manifest = agy_plugin / ".antigravity-plugin/plugin.json"
    corrupt_manifest.parent.mkdir(parents=True, exist_ok=True)
    corrupt_manifest.write_text("{corrupt")
    with pytest.raises(suite.lib.RecipeError, match="manifest is unreadable"):
        suite.registration_snapshot(context)


def test_prepare_accepts_v0_1_29_minimum_baseline_when_prior_is_absent(environment):
    context, results, tools = environment
    tools["version"] = p.NEW
    context.inputs["mulgae_adoption"]["baseline"] = None
    assert suite.run(context, "prepare") == 0
    prepared = json.loads((results / "prepare.json").read_text())
    assert prepared["status"] == "verified"
    assert prepared["retained_only"] is False
    assert prepared["tools"]["version"] == p.NEW


def _seal_host_artifact_archive(context, host_name="agy"):
    import io
    import tarfile

    stage = context.root.parent / f"stage-{host_name}"
    plugin_file = stage / "plugin/README.md"
    plugin_file.parent.mkdir(parents=True, exist_ok=True)
    plugin_file.write_bytes(b"sealed-host-artifact\n")
    tree_sha = suite.lib.tree_sha256_from_directory(stage)
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as archive:
        archive.add(stage / "plugin", arcname="plugin")
    raw = buf.getvalue()
    archive_rel = f"host-artifacts/{host_name}.tar.gz"
    put(context.root, archive_rel, raw)
    context.inputs["host_artifact_tree_sha256"] = {host_name: tree_sha}
    context.inputs["host_artifact_archive_sha256"] = {host_name: p.digest(raw)}
    put(context.root, "harness/inputs.json", p.canonical(context.inputs))
    guest_path = context.root.parent / "guest.json"
    guest = json.loads(guest_path.read_text())
    existing = json.loads(base64.b64decode(guest["inventory"], validate=True))
    selected = sorted({entry["path"] for entry in existing["entries"]} | {archive_rel})
    native_digest = "sha256:" + host.host_bundle.tree_sha256(context.root, selected)
    guest["input_digest"] = native_digest
    guest["inventory"] = base64.b64encode(
        p.canonical(
            {
                "tree_sha256": native_digest,
                "entries": [
                    {
                        "path": name,
                        "size": (context.root / name).stat().st_size,
                        "executable": p.read(context.root, name)[1],
                        "sha256": "sha256:" + p.file_digest(context.root, name),
                    }
                    for name in selected
                ],
            }
        )
    ).decode()
    guest_path.write_bytes(p.canonical(guest))
    shutil.rmtree(stage)


def test_native_scope_clear_accepts_verified_unpacked_host_artifact(environment):
    context, results, _ = environment
    root, _ = suite.custody(context)
    _seal_host_artifact_archive(context, "agy")
    # Read-only when unpacked cache is absent: must not extract anything.
    suite.native_scope_clear(context, root, results)
    assert not (context.root / "host-artifacts/agy").exists()
    unpacked = suite.lib.ensure_host_artifact(context.root, "agy", context.inputs)
    before = {
        path.relative_to(unpacked).as_posix(): p.file_digest(
            unpacked, path.relative_to(unpacked).as_posix()
        )
        for path in unpacked.rglob("*")
        if path.is_file()
    }
    suite.native_scope_clear(context, root, results)
    after = {
        path.relative_to(unpacked).as_posix(): p.file_digest(
            unpacked, path.relative_to(unpacked).as_posix()
        )
        for path in unpacked.rglob("*")
        if path.is_file()
    }
    assert after == before


@pytest.mark.parametrize("fault", ["extra-file", "symlink", "undeclared-host"])
def test_native_scope_clear_rejects_tampered_or_undeclared_host_artifact(
    environment, fault
):
    context, results, _ = environment
    root, _ = suite.custody(context)
    _seal_host_artifact_archive(context, "agy")
    if fault == "extra-file":
        unpacked = suite.lib.ensure_host_artifact(context.root, "agy", context.inputs)
        (unpacked / "plugin/extra.txt").write_bytes(b"tampered\n")
        match = "digest differs"
    elif fault == "symlink":
        outside = context.root.parent.parent / "outside-agy"
        outside.mkdir()
        (context.root / "host-artifacts/agy").symlink_to(outside)
        match = "unsafe"
    else:
        put(context.root, "host-artifacts/rogue/file.txt", b"rogue\n")
        match = "preserved work remains inside the native Job directory"
    with pytest.raises(suite.lib.RecipeError, match=match):
        suite.native_scope_clear(context, root, results)
