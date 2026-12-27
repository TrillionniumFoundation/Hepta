"""Exercise real stdio processes with the supplied Hepta transport and strict modern schemas."""
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import select
import subprocess
import sys
import tempfile
import time
from types import ModuleType

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent / "agent-contract"
ROOT = Path(sys.argv[1]).resolve(strict=True)
COMMAND = [sys.executable, "-I", "-S", "-B", str(HERE / "preview.py"), "--checkout", str(ROOT)]
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
HEAD = "9628db1b819d5b7c1d2ea5fdb2836c347795802a"
TRANSPORT = "86c100d949c1740f040e2aa3759b2709a0e5fb153a6c9860931fc67720e06dc4"
PREFIX = "hepta_preview_"
tempfile.tempdir = str(HERE)
actions = ("catalog", "inspect", "repair", "apply", "package", "validate_package")


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fixture(action):
    req = json.loads((ORIGINAL / (action + ".request.json")).read_bytes())
    assert req.pop("action") == action
    return req


def params(action, arguments, token=None):
    value = {"name": PREFIX + action, "arguments": arguments}
    if token is not None:
        value["_meta"] = {"progressToken": token}
    return value


def frame(ident, method, args=None):
    return {"jsonrpc": "2.0", "method": method, "params": args or {}, **({} if ident is None else {"id": ident})}


def answer(result, schema=None):
    text, = result["content"]
    assert text["type"] == "text"
    data = json.loads(text["text"])
    assert type(data["ok"]) is bool and result["isError"] is not data["ok"]
    assert data["hepta"] == HEAD and data["schema"] == "hia.read-only-agent-contract.v1"
    assert all(data[key] is False for key in ("executed", "published", "deployment_authority"))
    if schema:
        assert data == result["structuredContent"]
        Draft202012Validator(schema).validate(data)
    else:
        assert "structuredContent" not in result
    return data


def names(tools, modern):
    assert [t["name"] for t in tools] == [PREFIX + k for k in actions]
    for tool in tools:
        assert tool["annotations"] == {"readOnlyHint": True, "destructiveHint": False,
                                       "idempotentHint": True, "openWorldHint": False}
        spec = tool["inputSchema"]
        assert spec["additionalProperties"] is False
        Draft202012Validator.check_schema(spec)
        Draft202012Validator(spec).validate(fixture(tool["name"][len(PREFIX):]))
        if modern:
            Draft202012Validator.check_schema(tool["outputSchema"])
        else:
            assert "outputSchema" not in tool
    return {t["name"]: t for t in tools}


class Session:
    def __init__(self):
        self.left = bytearray()
        self.start = time.monotonic()
        self.process = subprocess.Popen(COMMAND, cwd=HERE, env=ENV, stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)

    def send(self, *messages):
        for msg in messages:
            self.process.stdin.write((msg if isinstance(msg, bytes) else wire(msg)) + b"\n")
        self.process.stdin.flush()

    def read(self):
        end = time.monotonic() + 65
        while b"\n" not in self.left:
            left = end - time.monotonic()
            assert left > 0 and select.select([self.process.stdout], [], [], left)[0], "response deadline"
            data = os.read(self.process.stdout.fileno(), 65536)
            assert data, "unexpected EOF"
            self.left.extend(data)
            assert len(self.left) < 4 * 1024 * 1024
        raw, _, self.left = self.left.partition(b"\n")
        result = json.loads(raw)
        assert result["jsonrpc"] == "2.0"
        assert str(HERE).encode() not in raw and str(ROOT).encode() not in raw
        return result

    def rpc(self, ident, method, args=None):
        self.send(frame(ident, method, args))
        result = self.read()
        assert result["id"] == ident and "error" not in result, (method, result.get("error"))
        return result["result"]

    def call(self, ident, params, expected=None):
        schema = self.tools[params["name"]]
        Draft202012Validator(schema["inputSchema"]).validate(params["arguments"])
        data = answer(self.rpc(ident, "tools/call", params), schema["outputSchema"])
        if expected:
            assert data["diagnostic"]["code"] == expected
            return data["diagnostic"]
        return data["result"]

    def denied(self, request, code, ident):
        self.send(request)
        res = self.read()
        assert res.get("id") == ident and res["error"]["code"] == code, res

    def initialize(self):
        self.denied(frame(1, "tools/list"), -32600, 1)
        pm = {"clientInfo": {"name": "offline-test", "version": "1"}, "capabilities": {},
              "protocolVersion": "2025-06-18"}
        response = self.rpc(2, "initialize", pm)
        assert response["protocolVersion"] == pm["protocolVersion"]
        self.elapsed = round((time.monotonic() - self.start) * 1000)
        self.denied(frame(3, "tools/list"), -32600, 3)
        self.send(frame(None, "notifications/initialized"))
        self.denied(frame(4, "initialize", pm), -32600, 4)
        self.tools = names(self.rpc(5, "tools/list")["tools"], True)
        assert self.tools == names(json.loads((HERE / "tools.json").read_bytes())["tools"], True)

    def close(self):
        self.process.stdin.close()
        try:
            assert self.process.wait(timeout=10) == 0
            assert not self.left and not self.process.stdout.read(), "unexpected late reply"
            assert not self.process.stderr.read()
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()


def legacy():
    path = ROOT / "tools/hia_agent_native_transport.py"
    raw = path.read_bytes()
    assert digest(raw) == TRANSPORT
    transport = ModuleType("hepta_transport")
    exec(compile(raw, path, "exec"), vars(transport))
    started = time.monotonic()
    with transport.MCPStdio(COMMAND, cwd=HERE, env=ENV, timeout=65) as client:
        assert client.initialized["protocolVersion"] == "2025-03-26"
        cold = round((time.monotonic() - started) * 1000)
        tools = names(client.list_tools(), False)
        output = client.rpc("tools/call", params("catalog", {}))
        data = answer(output)["result"]
        assert len(data["profiles"]) == 6 and sum(p["in_memory_check"] for p in data["profiles"].values()) == 4
        assert data["mcp_example"] == params("inspect", fixture("inspect"))
        assert not client.stderr()
    assert client.process.returncode == 0
    return dict(transport_sha256=TRANSPORT, tools=list(tools), cold_ms=cold,
                protocol="2025-03-26", catalog_profiles=len(data["profiles"]))


def interleave(s, prior):
    # Back-to-back requests are in the same input pipe before either worker has verified its checkout.
    job = params("inspect", fixture("inspect"), "job-a")
    other = params("repair", fixture("repair"), "job-b")
    started = time.monotonic()
    s.send(frame(20, "tools/call", job), frame("B", "tools/call", other),
           frame(21, "tools/call", job), frame(20, "tools/call", job), frame(22, "ping"))
    events = []
    answers = {}
    for _ in range(7):
        r = s.read()
        if r.get("method") == "notifications/progress":
            assert r["params"]["progress"] == 1
            events.append(r["params"]["progressToken"])
        elif "error" in r:
            assert (r["id"], r["error"]["code"]) in ((21, -32001), (None, -32600))
            events.append("busy" if r["id"] else "duplicate")
        elif r["id"] == 22:
            assert r["result"] == {}
            events.append("ping")
        else:
            ident = r["id"]
            action = "inspect" if ident == 20 else "repair"
            answers[ident] = answer(r["result"], s.tools[PREFIX + action]["outputSchema"])["result"]
            events.append(action)
    assert events[:3] == ["busy", "duplicate", "ping"]
    assert sorted(events[3:]) == sorted(["job-a", "job-b", "inspect", "repair"])
    assert set(answers) == {20, "B"}
    assert answers[20]["subject"] == prior["reproduced"]["native"]
    assert answers[20]["location"] == prior["object_location"]
    assert answers["B"]["proposal"] == prior["opcode_recovery"]["proposal"]
    return {"events": events, "elapsed_ms": round((time.monotonic() - started)*1000)}, answers["B"]["proposal"]


def cancellation(s):
    # Cancel a real, admitted call only after the worker's first full source check.
    s.send(frame("cancel-me", "tools/call", params("inspect", fixture("inspect"), 10)))
    progress = s.read()
    assert progress["method"] == "notifications/progress" and progress["params"]["progressToken"] == 10
    s.send(frame(None, "notifications/cancelled", {"requestId": "cancel-me", "reason": "test"}),
           frame(None, "notifications/cancelled", {"requestId": "unknown"}),
           frame(30, "ping"))
    assert s.read() == {"jsonrpc": "2.0", "result": {}, "id": 30}
    # Both slots must be available again; no cancelled result may surface later.
    s.send(frame(31, "tools/call", params("catalog", {"opcode": "int.add.wrap"})),
           frame(32, "tools/call", params("package", fixture("package"))))
    out = {}
    for _ in range(2):
        r = s.read()
        assert r["id"] in (31, 32)
        action = "catalog" if r["id"] == 31 else "package"
        out[action] = answer(r["result"], s.tools[PREFIX + action]["outputSchema"])["result"]
    assert len(out["catalog"]["profiles"]) == 6
    return out


def test_errors(s):
    s.denied(b'{"jsonrpc":"2.0","method":"ping","method":"tools/list","id":1}', -32700, None)
    s.denied(b'{"jsonrpc":"2.0","method":"ping","id":1,"params":{"x":1e999}}', -32700, None)
    s.denied(b" " * (256 * 1024 + 1), -32600, None)
    s.denied([], -32600, None)
    s.denied(frame(True, "tools/list"), -32600, None)
    s.denied(frame(10, "unknown"), -32601, 10)
    s.denied(frame(11, "tools/call", {"name": "hia_execute", "arguments": {}}), -32602, 11)
    denied = ["path", "machine_plan", "command", "checkout", "selfhost_module_profile", "host", "url", "action"]
    for index, key in enumerate(denied, 100):
        arg = {**fixture("inspect"), key: "forbidden"}
        s.denied(frame(index, "tools/call", params("inspect", arg)), -32602, index)
    for index, changes in enumerate(({"core_path": "../../outside"}, {"core_path": "/tmp/x"},
                                    {"source": "s"*32769}, {"source": ["not text"]}), 110):
        arg = {**fixture("inspect"), **changes}
        s.denied(frame(index, "tools/call", params("inspect", arg)), -32602, index)
    assert s.rpc(12, "ping") == {}
    return denied


def main():
    if not __debug__:
        raise RuntimeError("do not disable assertions")
    log = json.loads((ORIGINAL / "observed.json").read_bytes())
    assert digest((ORIGINAL / "observed.json").read_bytes()) == "f802ba5b865fcf4972e9f345a29fcedbe14f2f73913ff287e7ee501a4cd23604"
    for cmd,env in [(COMMAND[:-1]+[str(HERE)],ENV), (COMMAND,{**ENV, "HIA_SELECTOR": "denied"})]:
        result = subprocess.run(cmd, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=12)
        assert result.returncode == 2 and not result.stdout and b"rejected" in result.stderr
    report = dict(hepta=HEAD, adapter_sha256=digest((HERE / "preview.py").read_bytes()),
                  original_sha256=digest((ORIGINAL / "agent_contract.py").read_bytes()), legacy=legacy())
    s = Session()
    try:
        s.initialize()
        report["cold_ms"] = s.elapsed
        report["protocol"] = "2025-06-18"
        report["catalog_sha256"] = digest(wire(s.tools))
        report["denied_fields"] = test_errors(s)
        report["two_workers"], proposal = interleave(s, log)
        found = cancellation(s)
        report["cancelled_after_precheck"] = True
        example = found["catalog"]["mcp_example"]
        inspected = s.call(40, example)
        assert inspected["subject"] == log["reproduced"]["native"]
        applied = s.call(41, params("apply", {**fixture("repair"), "proposal": proposal}))
        assert applied["candidate_source"] == example["arguments"]["source"]
        report["recovered_core_sha256"] = proposal["expected_core_sha256"]
        broken = copy.deepcopy(proposal)
        broken["after"] = "int.sub.wrap"
        failures = []
        failures.append(s.call(42, params("apply", {**fixture("repair"), "proposal": broken}), "E_STALE_EDIT"))
        failures.append(s.call(43, params("inspect", {**example["arguments"], "source": fixture("repair")["source"]}), "E_ASSEMBLY"))
        bundle = found["package"]["bundle"]
        assert bundle == log["package"]["bundle"]
        checked = s.call(44, params("validate_package", {**fixture("package"), "bundle": bundle}))
        assert checked["package_parsed"] and not checked["graph_linked"] and not checked["lock_generated"]
        report["workspace_sha256"] = checked["bundle"]["snapshot"]["workspace_sha256"]
        tampered = copy.deepcopy(bundle)
        tampered["manifest"]["modules"][0]["path"] = "../../not-opened"
        failures.append(s.call(45, params("validate_package", {**fixture("package"), "bundle": tampered}), "E_PACKAGE_CHANGED"))
        report["objects"] = {}
        for ident,(key,previous) in enumerate(log["reproduced"].items(),50):
            args = {**example["arguments"], "backend": key, "target": previous["target"]}
            subject = s.call(ident, params("inspect", args))["subject"]
            assert subject == previous
            report["objects"][key] = subject["object_sha256"]
        failures.append(s.call(60, params("inspect", {**fixture("inspect"), "target": "aarch64-linux-android"}), "E_TARGET_PAIR"))
        report["diagnostics"] = [dict(code=f["code"], phase=f["phase"]) for f in failures]
        report["caps"] = dict(executed=False,published=False,deployment_authority=False)
    finally:
        s.close()
    report["cancelled_response_observed"] = False
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
