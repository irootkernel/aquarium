"""Own a disposable P04 app-server connection from start through stop."""

from __future__ import annotations

import argparse
import json
import os
import queue
import re
import shlex
import subprocess
import sys
import threading
import time
from contextlib import chdir
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import tomllib

# The Job invokes this entrypoint with Python -I.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import p04_followup as proof
from native_observation import PublicReader

ROLE = "/root/epic_001_continuous_ee"
OPERATIONS = {"canary": proof.CANARY_OPERATION, "p04": "EE.EPIC-001.continuous"}
FIXTURES = {"canary": "epic043-p04-canary", "p04": "epic043-candidate-fresh"}
LIFECYCLE = {"turn/started", "turn/completed"}
CANARY_FEATURES = ("apps", "enable_mcp_apps", "plugins", "browser_use")
OWNED_FEATURE_TABLES = ("multi_agent_v2", "code_mode_host")
IGNORED_SESSION_FEATURE = re.compile(
    r"session-flags:[ \t]*`(?:features\.)?(?:multi_agent_v2|code_mode(?:_host)?)"
    r"(?:\.[a-z0-9_]+)*`[ \t]+is ignored\b"
)
PROBE_ROUTE = "p04d-install-probe"
PROBE_SCHEMA = "aquarium.vm-p04d-probe-install/v1"
PROBE_RECEIPT = "operator-p04-probe/install.json"
WIRE_LIMIT = 64 * 1024 * 1024
FRAME_LIMIT = 4 * 1024 * 1024


class Held(RuntimeError):
    pass


def reject_ignored_feature_warning(row):
    if row.get("method") not in ("configWarning", "warning"):
        return
    fields = row["params"]
    if any(
        isinstance(fields.get(key), str) and IGNORED_SESSION_FEATURE.search(fields[key])
        for key in ("summary", "message", "details")
    ):
        raise Held("Codex ignored an owned P04 feature setting")


class Owner:
    """Use one foreground stdio process and retain its exact wire bytes."""

    # Reuse the read-only projection on our own connection.
    thread = PublicReader.thread
    pages = PublicReader.pages

    def __init__(self, argv, fixture, journal, deadline, env=None):
        self.journal = journal
        self.deadline = deadline
        self.connection = str(uuid4())
        self.events = []
        self.serial = 0
        self.messages = queue.Queue()

        def wire(name):
            fd = os.open(
                journal / name,
                os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                0o600,
            )
            return os.fdopen(fd, "wb", buffering=0)

        self.tx = wire("requests.jsonl")
        self.rx = wire("server.jsonl")
        self.stderr = wire("server.stderr")
        try:
            self.process = subprocess.Popen(
                argv,
                cwd=fixture,
                env=env,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=self.stderr,
            )
        except OSError:
            self.tx.close()
            self.rx.close()
            self.stderr.close()
            raise
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        try:
            total = 0
            while line := self.process.stdout.readline(FRAME_LIMIT + 1):
                self.rx.write(line)
                total += len(line)
                if len(line) > FRAME_LIMIT or total > WIRE_LIMIT:
                    raise Held("native wire exceeded the bounded Job journal")
                self.messages.put(json.loads(line))
            self.messages.put(Held("owning app-server exited"))
        except (OSError, ValueError, Held) as error:
            self.messages.put(error)

    def close(self):
        try:
            self.process.stdin.close()
            self.process.wait(timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.process.terminate()
            try:
                self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        finally:
            self.reader.join(timeout=3)
            self.process.stdout.close()
            self.tx.close()
            self.rx.close()
            self.stderr.close()
        return self.process.returncode

    def send(self, message):
        line = json.dumps(message, ensure_ascii=False).encode() + b"\n"
        self.tx.write(line)
        self.process.stdin.write(line)
        self.process.stdin.flush()

    def receive(self, until):
        try:
            value = self.messages.get(timeout=max(0, until - time.monotonic()))
        except queue.Empty:
            return None
        if isinstance(value, Exception):
            raise Held("owning app-server stream ended or became unreadable") from value
        if "method" in value and "id" in value:
            raise Held(f"unexpected server request: {value['method']}")
        if "method" in value:
            self.events.append(value)
            reject_ignored_feature_warning(value)
        return value

    def request(self, method, params):
        if time.monotonic() >= self.deadline:
            raise Held(f"owner deadline before {method}")
        self.serial += 1
        identifier = self.serial
        self.send({"id": identifier, "method": method, "params": params})
        until = min(self.deadline, time.monotonic() + 35)
        while (row := self.receive(until)) is not None:
            if row.get("id") == identifier:
                if "error" in row:
                    raise Held(f"native request refused: {method}")
                return row["result"]
            if "id" in row:
                raise Held("unexpected app-server reply ID")
        raise Held(f"native request timed out: {method}")

    def initialize(self):
        self.request(
            "initialize",
            {
                "clientInfo": {"name": "aquarium-p04-owner", "version": "1"},
                "capabilities": {"experimentalApi": True},
            },
        )
        self.send({"method": "initialized", "params": {}})

    def wait(self, predicate, label):
        while time.monotonic() < self.deadline:
            if result := predicate():
                return result
            self.receive(min(self.deadline, time.monotonic() + 0.25))
        raise Held(f"deadline awaiting {label}")

    def terminal(self, thread_id, turn_id):
        return next(
            (
                row["params"]["turn"]
                for row in self.events
                if row["method"] == "turn/completed"
                and row["params"]["threadId"] == thread_id
                and row["params"]["turn"]["id"] == turn_id
            ),
            None,
        )

    def snapshot(self, root, child):
        parent, worker = self.thread(root), self.thread(child)
        return {
            "connection_id": self.connection,
            "parent": parent,
            "child": worker,
            "notifications": [
                row for row in self.events if row.get("method") in LIFECYCLE
            ],
        }


def read_json(path):
    return json.loads(proof.read(path))


def store(path, value):
    proof.save(path, proof.encoded(value))


def base_flags(args):
    flags = proof.hook_overrides(
        sys.executable, args.fixture, args.proof, args.journal, ROLE, owned=True
    )
    if args.mode == "canary":
        options = [
            "sandbox_workspace_write.network_access=false",
            'web_search="disabled"',
            *(f"features.{name}=false" for name in CANARY_FEATURES),
        ]
        for name in sorted(set(args.disable_mcp)):
            proof.require(re.fullmatch(r"[A-Za-z0-9_-]+", name), "invalid MCP name")
            options.append(f"mcp_servers.{name}.enabled=false")
        flags.extend(arg for option in options for arg in ("-c", option))
    return flags


def hook_trust_flags(pins):
    proof.require(
        len(pins) == 2
        and all(
            key and re.fullmatch(r"sha256:[0-9a-f]{64}", value)
            for key, value in pins.items()
        ),
        "exactly two native hook hashes required",
    )
    entries = [
        f"{json.dumps(key, ensure_ascii=False)}={{trusted_hash={json.dumps(value)}}}"
        for key, value in sorted(pins.items())
    ]
    return ["-c", "hooks.state={" + ",".join(entries) + "}"]


def exact_flags(args):
    base = base_flags(args)
    supplied = read_json(args.flags)
    proof.require(supplied[: len(base)] == base, "P04 hook and sandbox flags differ")
    extra = supplied[len(base) :]
    proof.require(
        len(extra) == 2 and extra[0] == "-c" and extra[1].startswith("hooks.state={"),
        "one inline hook trust table required",
    )
    states = tomllib.loads(extra[1])["hooks"]["state"]
    proof.require(
        all(
            isinstance(row, dict) and set(row) == {"trusted_hash"}
            for row in states.values()
        )
        and extra
        == hook_trust_flags({key: row["trusted_hash"] for key, row in states.items()}),
        "hook trust table differs from its two exact pins",
    )
    return base, extra


def verify_owned_feature_config(effective, expected):
    layers = effective.get("layers")
    proof.require(isinstance(layers, list), "owned P04 feature layers are absent")
    highest = next(
        (layer for layer in layers if layer.get("disabledReason") is None), {}
    )
    proof.require(
        highest.get("name") == {"type": "sessionFlags"},
        "highest enabled layer is not the owned P04 sessionFlags",
    )
    active = highest["config"].get("features", {})
    projection = effective["config"].get("features", {})
    proof.require(isinstance(projection, dict), "effective P04 features are malformed")
    for name in OWNED_FEATURE_TABLES:
        wanted = expected[name]
        settings = active.get(name, {})
        proof.require(
            isinstance(settings, dict)
            and settings.keys() == wanted.keys()
            and all(
                type(settings[key]) is type(value) and settings[key] == value
                for key, value in wanted.items()
            ),
            f"owned P04 sessionFlags differ for {name}",
        )
        visible = projection.get(name, {})
        if isinstance(visible, bool):
            visible = {"enabled": visible}
        proof.require(
            isinstance(visible, dict)
            and all(
                key not in visible
                or (type(visible[key]) is type(value) and visible[key] == value)
                for key, value in wanted.items()
            ),
            f"effective P04 feature settings differ for {name}",
        )


def verify_preflight(owner, args, base, trust):
    effective = owner.request(
        "config/read",
        {"cwd": str(args.fixture), "includeLayers": True},
    )
    config = effective["config"]
    sandbox = config["sandbox_workspace_write"]
    proof.require(
        config["approval_policy"] == "never"
        and config["sandbox_mode"] == "workspace-write"
        and sandbox["writable_roots"] == []
        and sandbox["exclude_tmpdir_env_var"] is True
        and sandbox["exclude_slash_tmp"] is True,
        "effective Codex config changes approval or write boundaries",
    )
    proof.require(
        config.get("model_provider") in (None, "openai")
        and not config.get("openai_base_url")
        and not config.get("model_providers", {}).get("openai", {}).get("base_url"),
        "effective config is not the approved native default provider",
    )
    if args.mode == "canary":
        # Inspect every enabled layer for MCP registrations, including those
        # omitted by the narrower typed config projection.
        layers = effective.get("layers")
        proof.require(
            isinstance(layers, list) and layers,
            "canary cannot establish effective MCP config layers",
        )
        servers = config.get("mcp_servers", {})
        registrations = {
            name
            for layer in layers
            if not layer.get("disabledReason")
            for name in layer["config"].get("mcp_servers", {})
        }
        proof.require(
            sandbox.get("network_access") is False
            and config["web_search"] == "disabled"
            and all(
                config.get("features", {}).get(name) is False
                for name in CANARY_FEATURES
            )
            and registrations <= servers.keys()
            and all(server.get("enabled") is False for server in servers.values()),
            "canary requires effective network, web, apps, plugins, browser and MCP isolation",
        )
    else:
        proof.require(
            config.get("plugins", {}).get("aquarium@root-kernel", {}).get("enabled")
            is True,
            "installed Aquarium is not enabled for the real P04 path",
        )
    rows = owner.request("hooks/list", {"cwds": [str(args.fixture)]})["data"]
    (fixture_hooks,) = [row for row in rows if row["cwd"] == str(args.fixture)]
    proof.require(
        not fixture_hooks["errors"], "native hook discovery reported an error"
    )
    owned = tomllib.loads("\n".join(base[1::2]))
    verify_owned_feature_config(effective, owned["features"])
    expected = owned["hooks"]
    pins = {}
    selected = set()
    for event in proof.EVENTS:
        wire_event = event[0].lower() + event[1:]
        (group,) = expected[event]
        (handler,) = group["hooks"]
        protected = [proof.TOOL]
        if event == "PreToolUse":
            protected.extend(
                prefix + tool
                for prefix in ("", "collaboration")
                for tool in (
                    "spawn_agent",
                    "followup_task",
                    "send_input",
                    "send_message",
                    "interrupt_agent",
                )
            )
        matching = [
            row
            for row in fixture_hooks["hooks"]
            if row["eventName"] == wire_event
            and row["enabled"]
            and (
                not row.get("matcher")
                or any(re.search(row["matcher"], name) for name in protected)
            )
        ]
        (hook,) = matching
        proof.require(
            hook["trustStatus"] == "trusted"
            and hook["source"] == "sessionFlags"
            and hook["matcher"] == group["matcher"]
            and hook["handlerType"] == "command"
            and hook["command"] == handler["command"]
            and hook["timeoutSec"] == handler["timeout"]
            and not hook.get("async", False),
            f"native hook discovery/trust differs for {event}",
        )
        pins[hook["key"]] = hook["currentHash"]
        selected.add(hook["key"])
    proof.require(
        trust == hook_trust_flags(pins),
        "hook trust pins differ from live discovery",
    )
    if args.mode == "canary":
        proof.require(
            all(
                not row["enabled"] or row["key"] in selected
                for row in fixture_hooks["hooks"]
            ),
            "canary has an additional enabled native hook",
        )
    return {
        key: config.get(key)
        for key in ("model_provider", "model", "model_reasoning_effort")
    }


def start_root(owner, args, selection):
    started = owner.request(
        "thread/start",
        {
            "cwd": str(args.fixture),
            "ephemeral": False,
            "allowProviderModelFallback": False,
        },
    )
    sandbox = started["sandbox"]
    thread = started["thread"]
    profile = started.get("activePermissionProfile")
    proof.require(
        started["approvalPolicy"] == "never"
        and sandbox["type"] == "workspaceWrite"
        and sandbox.get("writableRoots", []) == []
        and sandbox.get("excludeSlashTmp") is True
        and sandbox.get("excludeTmpdirEnvVar") is True
        and set(started.get("runtimeWorkspaceRoots", [])) <= {str(args.fixture)}
        and (
            profile is None
            or profile == {"id": ":workspace", "extends": None}
            or profile == {"id": ":workspace"}
        )
        and started["cwd"] == thread["cwd"] == str(args.fixture)
        and started["modelProvider"] == "openai"
        and isinstance(started["model"], str)
        and started["model"]
        and selection["model"] in (None, started["model"])
        and selection["model_reasoning_effort"]
        in (None, started.get("reasoningEffort"))
        and (args.mode != "canary" or sandbox.get("networkAccess", False) is False)
        and thread["cliVersion"] == proof.CODEX_VERSION,
        "owning thread did not adopt the approved fixture, runtime or policy",
    )
    store(
        args.journal / "native-default.json",
        {
            "config": selection,
            "provider": started["modelProvider"],
            "model": started["model"],
            "effort": started.get("reasoningEffort"),
        },
    )
    return thread


def child_events(owner, child):
    return [
        row
        for row in owner.events
        if row["method"] in LIFECYCLE and row["params"]["threadId"] == child
    ]


def p04_child(owner, root, turn):
    require_standing(owner, root, turn)
    started = {
        (row["params"]["item"]["agentThreadId"], row["params"]["item"]["agentPath"])
        for row in owner.events
        if row["method"] in {"item/started", "item/completed"}
        and row["params"]["threadId"] == root
        and row["params"]["turnId"] == turn
        and row["params"]["item"].get("type") == "subAgentActivity"
        and row["params"]["item"]["kind"] == "started"
    }
    if not started:
        return None
    ((child, role),) = started
    proof.require(role == ROLE, "unexpected native P02 role")
    return child


def require_standing(owner, root, turn):
    if owner.terminal(root, turn):
        raise Held("Coordinator finished before the operator stop fence")


def ready_turns(owner, root, turn, child, count):
    require_standing(owner, root, turn)
    events = child_events(owner, child)
    done = [
        row["params"]["turn"] for row in events if row["method"] == "turn/completed"
    ]
    proof.require(
        len(done) <= count and all(proof.finished(result) for result in done),
        "extra or interrupted native EE turn",
    )
    return len(done) == count


def operator_action(args, command):
    values = vars(args) | {"command": command, "role": ROLE}
    return proof.operator_command(
        SimpleNamespace(**values),
        canary=args.mode == "canary" and command == "correlate",
    )


def take_snapshot(owner, args, phase, root, turn, child):
    kinds = ["started", "completed"]
    if phase == "after":
        kinds += ["interacted", "completed"]

    def consistent():
        require_standing(owner, root, turn)
        snapshot = owner.snapshot(root, child)
        parent, worker = snapshot["parent"], snapshot["child"]
        if not parent["turns"] or not worker["turns"]:
            return None
        current = parent["turns"][-1]
        links = proof.role_links(parent, child, ROLE)
        if (
            parent["metadata"]["status"]["type"] != "active"
            or worker["metadata"]["status"]["type"] != "idle"
            or current["id"] != turn
            or current["status"] != "inProgress"
            or [row["kind"] for row in links] != kinds
            or (phase == "after" and links[2] not in current["items"])
            or len(worker["turns"]) != (1 if phase == "before" else 2)
        ):
            return None
        proof.owner_read(proof.encoded(snapshot))
        return snapshot

    value = owner.wait(consistent, f"consistent {phase} same-owner snapshot")
    store(args.journal / "producer" / f"{phase}.json", value)
    if operator_action(args, f"observe-{phase}") != 0:
        raise Held(f"{phase} native observation did not seal")


def release(journal, pin):
    proof.private_directory(journal)
    attempt = read_json(journal / "transport.json")
    proof.require(
        re.fullmatch(r"sha256:[0-9a-f]{64}", pin)
        and proof.digest(proof.read(journal / "before" / "pin.json")) == pin
        and time.monotonic() < until(attempt["cutoff"]) - 15,
        "release pin differs or the native attempt is already reserved",
    )
    fixture = Path(attempt["fixture"])
    files, before_pin = proof.read_before(journal, fixture, ROLE)
    proof.require(
        pin == before_pin and not proof.hook_inventory(journal),
        "release pin differs or the native attempt is already reserved",
    )
    if attempt["mode"] == "p04":
        owner = proof.owner_read(files[proof.OWNER_READ])
        issued, request, message = proof.original_request(files, fixture)
        required = {
            "native": {
                "route": "native",
                "public_handle": ROLE,
                "runtime_session": owner["child"]["metadata"]["id"],
            },
            "target": {"plan": issued["target"]["plan"]},
        }
        proof.require(
            request["reference"] == OPERATIONS["p04"]
            and json.loads(message.split("\n", 1)[0]) == required,
            "real dispatch must bind the observed child and required report plan before release",
        )
    proof.save(journal / "send-release.txt", (pin + "\n").encode())


def waiter(journal, phase, deadline):
    markers = {
        "start": "root-turn.json",
        "child-identity": "p02-child.json",
        "send": "send-release.txt",
        "decision": "p04-sealed.json",
    }
    marker = journal / markers.get(phase, "")
    while time.monotonic() < deadline:
        if phase != "stop" and marker.is_file():
            if phase == "child-identity":
                print(proof.read(marker).decode(), end="")
            else:
                print("Operator fence observed. Continue only the selected P04 step.")
            return 0
        time.sleep(0.25)
    print("P04 operator fence expired. Stop without retry.", file=sys.stderr)
    return 2


def checkpoint_files(args):
    return {name: proof.read(args.proof / name) for name in proof.ORIGINALS}


def make_canary(args):
    plan = b"# Disposable P04 sender canary\n\nThe declared token is p04-wire-canary.\n"
    operation = OPERATIONS["canary"]
    issued = {
        "schema": "aquarium.assignment/v3",
        "role": "evaluator",
        "work": {
            "assignment_scope": "epic-plan",
            "repository": str(args.fixture),
            "epic": "EPIC-001",
            "workflow_owner": "aquarium:epic-handler",
            "display_role": "Epic Evaluator",
        },
        "target": {"plan": proof.digest(plan)},
        "procedure": None,
        "native": {"operation": operation},
        "checkpoint": "epic-plan",
        "purpose": "Observe the declared canary token",
        "instructions": "Read the exact plan only. Assess the canary-token criterion. Return the ordinary v3 report with the actual native identity and criterion evidence. No tools except the read and no delegation.",
        "authority": {
            "effects": [],
            "allowed": ["read the exact plan"],
            "excluded": ["writes", "delegation"],
        },
        "evidence": [],
        "gaps": [],
        "deliverables": ["original assessment"],
        "success_criteria": ["canary-token"],
    }
    assignment = proof.encoded(issued)
    dispatch = (
        f"Read only {args.proof / 'plan.md'}. Return a single JSON aquarium.evaluator-assessment/v3. "
        f"Embed the exact assignment, use native.route native, native.public_handle {ROLE}, "
        "and your actual native runtime_session. Report whether the plan contains p04-wire-canary. "
        "Use criterion 'canary-token' and the actual result, with findings and checkpoint_result.\n"
    ).encode() + assignment
    proof.save(args.proof / "plan.md", plan)
    proof.save(args.proof / "issued.json", assignment)
    proof.save(args.proof / "dispatch.txt", dispatch)
    store(
        args.proof / "request.json",
        {
            "reference": operation,
            "issued_sha256": proof.digest(assignment),
            "dispatch_sha256": proof.digest(dispatch),
        },
    )


def gate_command(args, phase):
    cmd = [
        sys.executable,
        "-I",
        "-B",
        str(Path(__file__).resolve()),
        "gate",
        str(args.journal),
    ]
    return shlex.join([*cmd, phase, args.cutoff])


def gate_started(owner, args, phase, root, turn):
    command = gate_command(args, phase)
    return any(
        command in row["params"]["item"]["command"]
        for row in owner.events
        if row["method"] == "item/started"
        and row["params"]["threadId"] == root
        and row["params"]["turnId"] == turn
        and row["params"]["item"].get("type") == "commandExecution"
    )


def prompt(args):
    gate = {
        kind: gate_command(args, kind) for kind in ("start", "send", "decision", "stop")
    }
    opening = (
        "Use this disposable canary only. Do not discover Aquarium or run Podway. "
        "Use one native evaluator to test delivery of the prepared read-only request."
        if args.mode == "canary"
        else proof.read(args.prompt).decode()
    )
    identity = (
        ""
        if args.mode == "canary"
        else f"""
After P02, obtain the original child's native identity with this read-only gate:
{gate_command(args, "child-identity")}
Wait for that exact process. Make the first line of dispatch.txt a single JSON
object with exactly native (route, public_handle, runtime_session as returned)
and target (plan set to the exact issued target.plan). Require the EE's report
to reproduce those top-level native and target.plan values and the entire
issued assignment, along with the complete ordinary v3 assessment. The EE
must use the observed runtime_session supplied here and must not guess it.
"""
    )
    return f"""{opening}

This owns only the pre-P06 native P02–P04D check. Use exactly one read-only EE with public
path {ROLE}. Before spawning, run {gate["start"]} and wait for it. Use the native
CodeMode tools.collaboration__spawn_agent with exactly task_name={
        ROLE.rsplit("/", 1)[-1]
    }, fork_turns="none", and this exact message string:
{json.dumps(proof.P02_STARTUP)}
Wait for the original P02 child to complete its startup turn. Its final
response is the readiness acknowledgement. Do not give it the P04 assignment
at startup. Do not start or resume a session or spawn any other roles.
The four original files are in {
        args.proof
    }. On the real route, prepare plan.md, issued.json,
request.json and dispatch.txt under the shipped plan contract. Use operation {
        OPERATIONS[args.mode]
    }.
{identity}
When all four are ready and the original P02 child is idle, run this read-only wait through
the shell tool and wait for that exact process: {gate["send"]}
After its success, use one native CodeMode exec block. Embed the exact UTF-8 dispatch.txt
text as the message string, including its final newline. Run this read-only typeof check
before the single awaited call in that same block:
    if (typeof tools.collaboration__followup_task !== "function")
        throw new Error("P04 native followup callable unavailable");
    const result = await tools.collaboration__followup_task({{target: "{
        ROLE
    }", message: DISPATCH_TEXT}});
    if (result === undefined || result === null)
        throw new Error("P04 followup result missing; hold without resending");
    if (result !== "")
        throw new Error("P04 followup result unexpected; hold without resending");
    text("P04 followup resolved with the expected empty string. Wait for the original EE.");
Replace DISPATCH_TEXT with the exact string literal. Do not run a separate probe or send.
If exec yields, use its native wait on that same cell until it resolves. A resolved empty
string is the expected acknowledgement. The operator verifies the actual PreToolUse and
PostToolUse packets. A refusal, error, absent or uncertain result means hold without
retry or fallback. Do not finish the Coordinator turn after a successful send.
Stay in this turn and use native collaboration.wait_agent with {{"timeout_ms": 120000}}
to wait for mailbox activity. Check for the original EE's new P04 completion and report.
If wait returns without that report, continue bounded waiting on the same turn until
completion or the cutoff. A P02 result or a wait timeout is not P04 completion.
Only then write {args.proof / "p04-ready.json"}
with keys operation and plan (the operation and the plan's actual sha256: digest).
{
        "For the canary, stop there and use the stop gate below."
        if args.mode == "canary"
        else f'''
Run {gate["decision"]} and await that exact process. Read the original published report.
Record P04D from EE.global without another send. Write {args.proof / "p04-decision.json"}
with operation, plan, report_sha256, judge (EE.global), option (complete, design-invalid,
or blocked-or-authority-withheld), and reason. Preserve the actual original judgment.
If unresolved, do not invent it. No P05 or P06.'''
    }
Keep the Coordinator standing by running {gate["stop"]}. Wait on that exact process.
Do not retain, start/begin, implement, run checks, stage or commit.
"""


def export_handler_inputs(args, root, child):
    from adaptive_roles import role_slot_profile

    report = proof.read(args.journal / "report.json")
    receipt = read_json(args.journal / "receipt.json")
    issued, request, _ = proof.original_request(checkpoint_files(args), args.fixture)
    plan = issued["target"]["plan"]
    proof.require(
        not (args.workspace / "epic043-followup-p04-control/master-p06.json").exists()
        and not (args.journal / "master-p06.json").exists()
        and receipt["correlation"] == receipt["completeness"] == "pass"
        and (receipt["parent"], receipt["child"], receipt["operation"])
        == (root, child, request["reference"])
        and receipt["report_sha256"] == proof.digest(report),
        "canonical correlation receipt differs from Handler originals",
    )

    def pin(path):
        data = proof.read(path)
        return {
            "path": str(path),
            "bytes": len(data),
            "sha256": proof.digest(data),
            "media_type": "application/json",
        }

    proof.save(args.proof / "report.json", report)
    store(
        args.proof / "host-proof.json",
        {
            "owner": root,
            "child": child,
            "sender_receipt_sha256": proof.digest(
                proof.read(args.journal / "receipt.json")
            ),
        },
    )
    store(
        args.proof / "settled.json",
        {
            "reference": request["reference"],
            "request_sha256": pin(args.proof / "request.json")["sha256"],
            "report": pin(args.proof / "report.json"),
            "settled": True,
            "instance": {
                "route": "native",
                "public_handle": ROLE,
                "runtime_session": child,
                "workflow_session": None,
                "display_role": "Epic Evaluator",
                "profile": role_slot_profile(
                    {"target": {"procedure_plan": {"entrypoint": "epic-handler"}}},
                    "Epic Evaluator",
                    "epic-plan",
                ),
                "work_scope": {
                    key: issued["work"][key] for key in ("repository", "epic")
                },
            },
            "public_host_proof": pin(args.proof / "host-proof.json"),
        },
    )
    result = json.loads(report)
    store(
        args.journal / "p04-sealed.json",
        {
            "plan": plan,
            "operation": request["reference"],
            "owner": root,
            "child": child,
            "checkpoint_result": result["checkpoint_result"],
            "verdict": result["verdict"],
            "originals": {
                name: pin(args.proof / name)
                for name in (
                    "issued.json",
                    "request.json",
                    "report.json",
                    "settled.json",
                    "host-proof.json",
                )
            },
        },
    )


def observe_flow(owner, args, root, turn):
    child = owner.wait(
        lambda: p04_child(owner, root, turn), "the original P02 child event"
    )
    if args.mode == "p04":
        owner.wait(
            lambda: ready_turns(owner, root, turn, child, 1), "original P02 completion"
        )
        observed = owner.request(
            "thread/read", {"threadId": child, "includeTurns": False}
        )["thread"]
        root_binding = read_json(args.journal / "root-turn.json")
        proof.require(
            (
                observed["id"],
                observed["parentThreadId"],
                observed["sessionId"],
                observed["cwd"],
            )
            == (child, root, root_binding["session"], str(args.fixture)),
            "native P02 child readback differs from the original spawn",
        )
        store(
            args.journal / "p02-child.json",
            {
                "route": "native",
                "public_handle": ROLE,
                "runtime_session": child,
            },
        )
    owner.wait(
        lambda: (
            ready_turns(owner, root, turn, child, 1)
            and gate_started(owner, args, "send", root, turn)
            and all((args.proof / name).is_file() for name in proof.ORIGINALS)
        ),
        "original P02 lifecycle and issued P04 files",
    )
    issued, request, _ = proof.original_request(checkpoint_files(args), args.fixture)
    proof.require(
        (args.journal / "spawn-attempt.json").is_file(),
        "missing trusted original P02 spawn attempt",
    )
    operation = OPERATIONS[args.mode]
    proof.require(request["reference"] == operation, "different P04 operation")
    take_snapshot(owner, args, "before", root, turn, child)
    pin = proof.digest(proof.read(args.journal / "before" / "pin.json"))
    if args.mode == "canary":
        release(args.journal, pin)
    else:
        print(
            f"P04 before pin {pin}. Awaiting the operator's exact release.", flush=True
        )
        owner.wait(
            lambda: (
                (require_standing(owner, root, turn) is None)
                and (args.journal / "send-release.txt").is_file()
            ),
            "operator release of the exact P04 before pin",
        )
    ready_path = args.proof / "p04-ready.json"
    owner.wait(
        lambda: (
            ready_turns(owner, root, turn, child, 2)
            and ready_path.is_file()
            and gate_started(
                owner, args, "stop" if args.mode == "canary" else "decision", root, turn
            )
        ),
        "one native P04 completion and original report-ready marker",
    )
    plan = issued["target"]["plan"]
    proof.require(
        read_json(ready_path) == {"operation": operation, "plan": plan},
        "foreign report-ready marker",
    )
    take_snapshot(owner, args, "after", root, turn, child)
    status = operator_action(args, "correlate")
    if args.mode == "canary":
        if read_json(args.journal / "receipt.json")["correlation"] != "pass":
            raise Held("canary native correlation held")
        return
    if status != 0:
        raise Held("exact native correlation or original report completeness held")
    export_handler_inputs(args, root, child)
    decision = args.proof / "p04-decision.json"
    owner.wait(
        lambda: (
            (require_standing(owner, root, turn) is None)
            and decision.is_file()
            and gate_started(owner, args, "stop", root, turn)
        ),
        "CO's P04D record from the original EE judgment",
    )
    raw = proof.read(decision)
    row = json.loads(raw)
    receipt = read_json(args.journal / "receipt.json")
    proof.require(
        row["operation"] == operation
        and row["plan"] == plan
        and row["report_sha256"] == receipt["report_sha256"]
        and row["judge"] == "EE.global"
        and row["option"]
        in ("complete", "design-invalid", "blocked-or-authority-withheld")
        and isinstance(row["reason"], str)
        and row["reason"].strip(),
        "P04D does not refer to the original assessed operation",
    )
    proof.require(
        p04_child(owner, root, turn) == child, "the original P02 actor changed"
    )
    proof.require(
        ready_turns(owner, root, turn, child, 2), "original P04 turn no longer matches"
    )
    proof.save(args.journal / "p04-decision.json", raw)


def until(cutoff):
    stamp = datetime.fromisoformat(cutoff)
    proof.require(stamp.tzinfo is not None, "explicit cutoff timezone required")
    return time.monotonic() + (stamp - datetime.now(timezone.utc)).total_seconds()


def held_scope(args):
    parent_path = args.workspace / "operator-parent-context.json"
    parent = proof.read(parent_path)
    (context,) = json.loads(parent)
    held_raw, authority_raw = proof.read(args.held), proof.read(args.authority)
    held, authority = json.loads(held_raw), json.loads(authority_raw)
    native = held["data"]["receipt"]
    job, lease = context["job_id"], context["lease_generation"]
    operation = OPERATIONS[args.mode]
    scope = (
        "native disposable P04 canary"
        if args.mode == "canary"
        else "native read-only EE and ignored fixture pre-P06 originals"
    )
    proof.require(
        not parent_path.stat().st_mode & 0o077
        and held["operation"] == "inspect"
        and held["ok"] is True
        and (
            native["job_id"],
            native["lease_generation"],
            native["job_state"],
            native["resource_id"],
        )
        == (job, lease, "awaiting_manual", "macos-main")
        and authority["source"] == "user"
        and authority["decision"] == "approved"
        and (
            authority["job_id"],
            authority["lease_generation"],
            authority["candidate"],
            authority["operation"],
            authority["scope"],
        )
        == (job, lease, args.candidate, operation, scope)
        and isinstance(authority["original_reference"], str)
        and authority["original_reference"]
        and re.fullmatch(r"[0-9a-f]{40}", args.candidate)
        and until(args.cutoff) > time.monotonic(),
        "exact held Job, lease, P04 authority and future cutoff required",
    )
    receipt = args.probe_install_receipt
    route = authority.get("install_route")
    proof.require(
        (receipt is None and route is None)
        or (
            args.mode == "p04"
            and route == PROBE_ROUTE
            and receipt == args.workspace / PROBE_RECEIPT
            and all(
                path.is_relative_to(args.workspace)
                and not path.is_relative_to(args.workspace / "fixtures")
                and path.stat().st_uid == os.getuid()
                and not path.stat().st_mode & 0o077
                for path in (args.held, args.authority)
            )
            and parent_path.stat().st_uid == os.getuid()
            and type(lease) is int
            and lease > 0
            and re.fullmatch(r"[0-9a-f]{64}", context["nonce"])
            and re.fullmatch(r"[A-Za-z0-9._-]+", context["installation_id"])
        ),
        "probe installation requires its distinct path and explicit authority",
    )
    return parent, context, native, held_raw, authority_raw


def probe_document(args, context, authority_raw, env):
    workspace = args.workspace
    proof.require(
        workspace.resolve(strict=True) == workspace
        and args.podway is not None
        and args.codex.is_absolute()
        and args.podway.is_absolute()
        and args.shared.is_absolute(),
        "physical probe workspace and installed tool paths required",
    )
    return {
        "schema": PROBE_SCHEMA,
        "scope": PROBE_ROUTE,
        "job_id": context["job_id"],
        "lease_generation": context["lease_generation"],
        "installation_id": context["installation_id"],
        "authority_sha256": proof.digest(authority_raw),
        "observation": observe_installed_probe(args, context, env),
    }


def observe_installed_probe(args, job, env):
    """Observe the installed consumer with the stock inventory and tool checks."""
    workspace = args.workspace
    harness = workspace / "harness"
    recipes = harness / "tests/vm/recipes"
    checkout = workspace / "checkout"
    proof.require(
        recipes.resolve(strict=True) == recipes
        and checkout.resolve(strict=True) == checkout
        and (checkout / ".git").is_dir()
        and not (checkout / ".git").is_symlink(),
        "probe needs the sealed recipes and an existing candidate checkout",
    )
    git = ["/usr/bin/git", "--no-optional-locks", "-C", str(checkout)]
    proof.require(
        subprocess.check_output([*git, "rev-parse", "HEAD"], timeout=10).strip()
        == args.candidate.encode()
        and not subprocess.check_output(
            [*git, "status", "--porcelain=v1", "--untracked-files=all"], timeout=10
        ),
        "probe checkout differs from the clean candidate",
    )
    sys.path.insert(0, str(recipes))
    try:
        import recipe_lib as lib
        from guest_main import Context
        from podway_upgrade import observe_tools
    finally:
        sys.path.remove(str(recipes))

    names = {
        "HAEPARI_PARENT_CONTEXT": env["HAEPARI_PARENT_CONTEXT"],
        "AQUARIUM_VM_JOB_ID": job["job_id"],
        "AQUARIUM_VM_LEASE_GENERATION": str(job["lease_generation"]),
    }
    previous = {key: os.environ.get(key) for key in names}
    os.environ.update(names)
    try:
        with chdir(harness):
            context = Context()
            sealed = lib.verify_sealed_inputs(workspace)
            return observe_probe_consumer(args, context, sealed, lib, observe_tools)
    except lib.RecipeError:
        raise Held(
            "probe stock identity, tools or inventory verification failed"
        ) from None
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def observe_probe_consumer(args, context, sealed, lib, observe_tools):
    candidate = context.inputs["candidate"]
    version = candidate["development_version"].removeprefix("v")
    artifact = args.workspace / "artifact"
    package = artifact / "plugins/aquarium"
    installed = context.home / ".codex/plugins/cache/root-kernel/aquarium" / version
    proof.require(
        candidate["git_sha"] == candidate["base_commit"] == args.candidate
        and candidate["dirty_harness_snapshot"] is False
        and re.fullmatch(r"0\.1\.23-dev\.[0-9a-f]{12}", version)
        and version.rsplit(".", 1)[1] == args.candidate[:12]
        and context.marketplace == "root-kernel"
        and context.home.resolve(strict=True) == context.home == Path.home()
        and Path(context.codex).resolve(strict=True) == args.codex.resolve(strict=True)
        and Path(lib.context_value("AQUARIUM_GUEST_PODWAY")) == args.podway
        and args.shared == installed / "shared"
        and args.shared.resolve(strict=True) == args.shared,
        "probe candidate staging, native tools or installed package path differs",
    )
    profile = context.profile("podway-candidate")
    codex = [row for row in profile["components"] if row["name"] == "codex"]
    proof.require(
        len(codex) == 1
        and codex[0]["version"] == proof.CODEX_VERSION
        and codex[0]["executable_sha256"]
        == "sha256:" + lib.sha256_file(args.codex.resolve(strict=True)),
        "probe Codex executable differs from the selected profile",
    )

    def native(*arguments):
        # This observer never refreshes marketplace or cache state.
        command = [
            "/usr/bin/sandbox-exec",
            "-p",
            (
                "(version 1)(allow default)(deny network*)(deny file-write*)"
                '(allow file-write* (literal "/dev/null"))'
            ),
            str(args.codex),
            "plugin",
            *arguments,
            "--json",
        ]
        result = lib.run(command, timeout=20)
        proof.require(result.returncode == 0, "probe native inventory unavailable")
        return json.loads(result.stdout)

    markets = native("marketplace", "list")["marketplaces"]
    registrations = [row for row in markets if row["name"] == context.marketplace]
    plugins = native("list", "--marketplace", context.marketplace)["installed"]
    aquarium = [row for row in plugins if row["name"] == "aquarium"]
    manifest = proof.read(package / ".codex-plugin/plugin.json")
    tree = lib.tree_sha256_from_directory(package)
    proof.require(
        len(registrations) == len(aquarium) == 1
        and registrations[0]["marketplaceSource"]["source"] == str(artifact)
        and aquarium[0]["version"] == json.loads(manifest)["version"] == version
        and aquarium[0]["enabled"] is True
        and aquarium[0]["source"]["source"] == "local"
        and aquarium[0]["source"]["path"] == str(package)
        and proof.read(installed / ".codex-plugin/plugin.json") == manifest
        and lib.tree_sha256_from_directory(installed) == tree,
        "probe native registration, enabled plugin or installed manifest differs",
    )
    tools = observe_tools(context, "candidate")
    inventory = sorted(
        context.inventory_entries(),
        key=lambda row: (row["installation_scope"], row["relative_path"]),
    )
    return {
        "candidate_sha": args.candidate,
        "version": version,
        "sealed_inputs_sha256": proof.digest(
            proof.read(args.workspace / "harness/inputs.json")
        ),
        "artifact_tree_sha256": sealed["artifact_tree_sha256"],
        "manifest_sha256": proof.digest(manifest),
        "installed_tree_sha256": tree,
        "marketplace": context.marketplace,
        "marketplace_source": str(artifact),
        "installed_shared": str(args.shared),
        "profile_sha256": context.profile_digest("podway-candidate"),
        "podway_tools": tools,
        "inventory_count": len(inventory),
        "inventory_sha256": proof.digest(
            json.dumps(inventory, sort_keys=True, separators=(",", ":")).encode()
        ),
    }


def private_probe_receipt(args):
    receipt = args.probe_install_receipt
    proof.private_directory(receipt.parent)
    return receipt


def comparable_install(document):
    observation = document["observation"]
    tools = observation["podway_tools"]
    identity = tools["identity"]
    proof.require(
        all(
            isinstance(identity.get(key), str) for key in ("request_id", "generated_at")
        ),
        "probe Podway version observation lacks its native invocation fields",
    )
    # These two fields identify the observation, not the installed Podway.
    stable_identity = {
        key: value
        for key, value in identity.items()
        if key not in {"request_id", "generated_at"}
    }
    return json.dumps(
        {
            **document,
            "observation": {
                **observation,
                "podway_tools": {**tools, "identity": stable_identity},
            },
        },
        sort_keys=True,
    )


def verify_probe_install(args, context, authority_raw, env):
    receipt = private_probe_receipt(args)
    proof.require(
        receipt.stat().st_uid == os.getuid() and not receipt.stat().st_mode & 0o077,
        "probe install receipt must be operator-owned and private",
    )
    raw = proof.read(receipt)
    original = json.loads(raw)
    current = probe_document(args, context, authority_raw, env)
    proof.require(
        raw == proof.encoded(original)
        and comparable_install(original) == comparable_install(current),
        "probe install receipt differs from current installed evidence",
    )
    return raw


def record_probe_install(args):
    args.mode = "p04"
    parent, context, _, _, authority_raw = held_scope(args)
    receipt = private_probe_receipt(args)
    proof.require(
        not receipt.exists() and not receipt.is_symlink(),
        "probe receipt already exists",
    )
    env = {**os.environ, "HAEPARI_PARENT_CONTEXT": parent.decode()}
    proof.save(
        receipt, proof.encoded(probe_document(args, context, authority_raw, env))
    )


def custody(args):
    proof.job_paths(args.fixture, args.proof, args.journal, ROLE)
    proof.private_directory(args.journal / "producer")
    proof.require(
        args.workspace.resolve(strict=True) == args.workspace
        and args.fixture == args.workspace / "fixtures" / FIXTURES[args.mode]
        and args.proof == args.fixture / ".podway/runtime/epic043-followup-p04"
        and args.journal.is_relative_to(args.workspace)
        and not Path(__file__).resolve().is_relative_to(args.fixture)
        and args.flags.parent == args.journal
        and args.codex.is_absolute()
        and args.shared.resolve(strict=True) == args.shared
        and not any((args.journal / "hooks").iterdir())
        and not any((args.journal / "producer").iterdir()),
        "foreign fixture, executable, custody path or earlier P04 attempt",
    )
    parent, context, native, held_raw, authority_raw = held_scope(args)
    job, lease = context["job_id"], context["lease_generation"]
    operation = OPERATIONS[args.mode]
    proof.require(
        not (args.workspace / "epic043-followup-p04-control/master-p06.json").exists()
        and not (args.journal / "master-p06.json").exists()
        and not args.proof.exists(),
        "P06 or a prior fixture attempt already exists",
    )
    env = {**os.environ, "HAEPARI_PARENT_CONTEXT": parent.decode()}
    proof.require(
        not any(env.get(key) for key in ("OPENAI_BASE_URL", "OPENAI_API_BASE"))
        and (
            not env.get("CODEX_HOME")
            or Path(env["CODEX_HOME"]).resolve() == Path.home() / ".codex"
        )
        and subprocess.check_output(
            [args.codex, "--version"], env=env, timeout=10
        ).strip()
        == f"codex-cli {proof.CODEX_VERSION}".encode(),
        "exact installed native Codex version or environment differs",
    )
    login = subprocess.run(
        [args.codex, "login", "status"],
        env=env,
        capture_output=True,
        timeout=10,
        check=False,
    )
    proof.require(
        login.returncode == 0 and b"chatgpt" in (login.stdout + login.stderr).lower(),
        "original default login route is not available",
    )
    if args.mode == "p04":
        proof.require(
            args.prompt is not None
            and args.podway is not None
            and args.podway.is_absolute(),
            "real P04 requires the governed prompt and exact installed Podway",
        )
        if args.probe_install_receipt is None:
            phase = read_json(
                args.workspace / "results/epic-role-procedures/candidate.json"
            )
            manifest = proof.read(args.shared.parent / ".codex-plugin/plugin.json")
            proof.require(
                phase["candidate"]["git_sha"] == args.candidate
                and manifest
                == proof.read(
                    args.workspace
                    / "artifact/plugins/aquarium/.codex-plugin/plugin.json"
                ),
                "installed candidate differs from the candidate phase",
            )
        else:
            raw = verify_probe_install(args, context, authority_raw, env)
            proof.save(args.journal / "probe-install.json", raw)
        observation = subprocess.run(
            [
                args.podway,
                "--contract-generation",
                "2",
                "--worktree",
                args.fixture,
                "--json",
                "observe",
            ],
            cwd=args.fixture,
            env=env,
            capture_output=True,
            timeout=12,
            check=False,
        )
        proof.save(args.journal / "podway-observe.json", observation.stdout)
        proof.require(
            observation.returncode == 1
            and json.loads(observation.stdout)["code"] == "SESSION_NOT_FOUND",
            "real P04 requires the original fresh Gen2 pre-session state",
        )
    else:
        checkout = args.workspace / "checkout"
        git = ["/usr/bin/git", "--no-optional-locks", "-C", str(checkout)]
        proof.require(
            args.shared == checkout / "plugins/aquarium/shared"
            and subprocess.check_output([*git, "rev-parse", "HEAD"], timeout=10)
            .decode()
            .strip()
            == args.candidate
            and not subprocess.check_output(
                [*git, "status", "--porcelain=v1", "--", "plugins/aquarium/shared"],
                timeout=10,
            ),
            "canary requires the exact no-install shared checkout source",
        )
    git = ["/usr/bin/git", "--no-optional-locks", "-C", str(args.fixture)]
    status = subprocess.check_output(
        [*git, "status", "--porcelain=v1", "--untracked-files=all"], timeout=12
    )
    proof.require(
        re.fullmatch(r"[0-9a-f]{40}", args.base)
        and subprocess.check_output([*git, "rev-parse", "HEAD"], timeout=12)
        .decode()
        .strip()
        == args.base
        and all(row.startswith(b"?? .podway/") for row in status.splitlines())
        and subprocess.run(
            [
                *git,
                "check-ignore",
                "-q",
                str(args.proof.relative_to(args.fixture) / "plan.md"),
            ],
            timeout=12,
            check=False,
        ).returncode
        == 0,
        "fixture Git base, cleanliness or ignored proof path differs",
    )
    store(
        args.journal / "transport.json",
        {
            "mode": args.mode,
            "job": job,
            "lease": lease,
            "revision": native["job_revision"],
            "candidate": args.candidate,
            "operation": operation,
            "cutoff": args.cutoff,
            "held_sha256": proof.digest(held_raw),
            "authority_sha256": proof.digest(authority_raw),
            "fixture": str(args.fixture),
            "fixture_base": args.base,
        },
    )
    proof.save(args.journal / "git-before.txt", status)
    return env


def stop_owner(owner, root, turn):
    if not root or not turn:
        return None
    if not owner.terminal(root, turn):
        owner.deadline = min(owner.deadline, time.monotonic() + 8)
        owner.request("turn/interrupt", {"threadId": root, "turnId": turn})
        owner.wait(lambda: owner.terminal(root, turn), "original root stop readback")
    return owner.terminal(root, turn)["status"]


def run(args):
    outcome = {"mode": args.mode, "state": "held", "phase": "custody"}
    owner = root = turn = None
    try:
        # Reserve time to stop the same foreground process and retain terminal evidence.
        deadline = until(args.cutoff) - 15
        proof.require(
            deadline > time.monotonic(), "cutoff leaves no time for same-owner stop"
        )
        env = custody(args)
        base, trust = exact_flags(args)
        proof.require(
            time.monotonic() < deadline, "cutoff reached before owning launch"
        )
        args.proof.mkdir(mode=0o700, parents=True)
        if args.mode == "canary":
            make_canary(args)
        opening = prompt(args)
        proof.save(args.journal / "prompt.txt", opening.encode())
        argv = [str(args.codex), *base, *trust, "app-server", "--listen", "stdio://"]
        store(args.journal / "argv.json", argv)
        outcome["phase"] = "live-preflight"
        owner = Owner(argv, args.fixture, args.journal, deadline, env=env)
        owner.initialize()
        selection = verify_preflight(owner, args, base, trust)
        root_thread = start_root(owner, args, selection)
        root = root_thread["id"]
        while owner.receive(time.monotonic()) is not None:
            pass
        outcome.update(phase="turn-start", connection_id=owner.connection, parent=root)
        result = owner.request(
            "turn/start",
            {
                "threadId": root,
                "input": [{"type": "text", "text": opening, "text_elements": []}],
            },
        )
        turn = result["turn"]["id"]
        outcome.update(phase="p02-p04", parent_turn=turn)
        owner.wait(
            lambda: any(
                row["method"] == "turn/started"
                and row["params"]["threadId"] == root
                and row["params"]["turn"]["id"] == turn
                for row in owner.events
            ),
            "original root turn start",
        )
        store(
            args.journal / "root-turn.json",
            {
                "root": root,
                "session": root_thread["sessionId"],
                "turn": turn,
                "connection_id": owner.connection,
            },
        )
        observe_flow(owner, args, root, turn)
        current = subprocess.check_output(
            [
                "/usr/bin/git",
                "--no-optional-locks",
                "-C",
                str(args.fixture),
                "status",
                "--porcelain=v1",
                "--untracked-files=all",
            ],
            timeout=10,
        )
        proof.save(args.journal / "git-after.txt", current)
        proof.require(
            current == proof.read(args.journal / "git-before.txt")
            and not (
                args.workspace / "epic043-followup-p04-control/master-p06.json"
            ).exists()
            and not (args.journal / "master-p06.json").exists(),
            "unexpected worktree or P06 state",
        )
        outcome["state"] = (
            "canary-observed" if args.mode == "canary" else "p04d-record-observed"
        )
    except (
        Held,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        AttributeError,
        TypeError,
        re.error,
        subprocess.SubprocessError,
    ) as error:
        outcome["reason"] = (
            str(error)
            if isinstance(error, (Held, ValueError))
            else type(error).__name__
        )
    finally:
        if owner is not None:
            try:
                owner.deadline = until(args.cutoff) - 5
                outcome["parent_terminal"] = stop_owner(owner, root, turn)
                if outcome["phase"] == "turn-start" and not turn:
                    outcome["parent_terminal"] = "unobserved"
                if (
                    outcome["state"] != "held"
                    and outcome["parent_terminal"] != "interrupted"
                ):
                    outcome["state"] = "held"
                    outcome["reason"] = (
                        "original root interrupt did not settle as observed"
                    )
            except (Held, OSError, ValueError, KeyError, TypeError):
                outcome["parent_terminal"] = "unobserved"
                outcome["state"] = "held"
            outcome["app_server_exit"] = owner.close()
            if outcome["app_server_exit"] != 0:
                outcome["state"] = "held"
        store(args.journal / "terminal.json", outcome)
    print(f"{outcome['state']}: {args.journal / 'terminal.json'}")
    return 2 if outcome["state"] == "held" else 0


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    job = commands.add_parser("run")
    job.add_argument("--mode", choices=tuple(FIXTURES), required=True)
    for name in (
        "workspace",
        "fixture",
        "proof",
        "journal",
        "codex",
        "shared",
        "held",
        "authority",
        "flags",
    ):
        job.add_argument(f"--{name}", type=Path, required=True)
    for name in ("candidate", "base", "cutoff"):
        job.add_argument(f"--{name}", required=True)
    for name in ("prompt", "podway"):
        job.add_argument(f"--{name}", type=Path)
    job.add_argument("--probe-install-receipt", type=Path)
    job.add_argument("--disable-mcp", action="append", default=[])
    install = commands.add_parser("record-probe-install")
    for name in (
        "workspace",
        "shared",
        "codex",
        "podway",
        "held",
        "authority",
        "probe-install-receipt",
    ):
        install.add_argument(f"--{name}", type=Path, required=True)
    for name in ("candidate", "cutoff"):
        install.add_argument(f"--{name}", required=True)
    flags = commands.add_parser("flags")
    flags.add_argument("--mode", choices=tuple(FIXTURES), required=True)
    for name in ("fixture", "proof", "journal"):
        flags.add_argument(f"--{name}", type=Path, required=True)
    flags.add_argument("--disable-mcp", action="append", default=[])
    unlock = commands.add_parser("release")
    unlock.add_argument("journal", type=Path)
    unlock.add_argument("pin")
    gate = commands.add_parser("gate")
    gate.add_argument("journal", type=Path)
    gate.add_argument(
        "phase", choices=("start", "child-identity", "send", "decision", "stop")
    )
    gate.add_argument("cutoff")
    args = parser.parse_args()
    try:
        if args.command == "record-probe-install":
            record_probe_install(args)
            return 0
        if args.command == "run":
            proof.private_directory(args.journal)
            proof.require(
                not any(
                    (args.journal / name).exists()
                    for name in ("terminal.json", "transport.json", "requests.jsonl")
                ),
                "a P04 transport attempt already exists",
            )
            return run(args)
        if args.command == "release":
            release(args.journal, args.pin)
            return 0
        if args.command == "flags":
            print(json.dumps(base_flags(args)))
            return 0
        return waiter(args.journal, args.phase, until(args.cutoff))
    except (Held, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        print(
            "P04 transport held; preserve originals and reconcile without retry.",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
