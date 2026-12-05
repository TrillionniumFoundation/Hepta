"""Real local processes with a labelled synthetic endpoint, no Codex or model.

The original unchanged process owner supervises every fixture. These controls
exercise duplex writes, protocol failures, late usage and complete cleanup.
They do not qualify the official client or any maintenance task.
"""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest

from tools import hia_maintenance_app_server_driver as driver
from tools import hia_maintenance_app_server_protocol as protocol
from tools import hia_maintenance_client_configuration as profile
from test_hia_maintenance_app_server_protocol import configuration, counters

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "tools/hia_selfhost_process_owner.py"
ARTIFACTS = Path(os.environ["HIA_APP_SERVER_CONTROL_OUTPUT"]) if "HIA_APP_SERVER_CONTROL_OUTPUT" in os.environ else None
FIXTURE = r'''
import json,os,sys,time
DATA=__DATA__
if DATA["case"]=="disabled_servers" and "mcp_servers.fixture.enabled=false" not in sys.argv:
    raise SystemExit(91)
def send(value):
    raw=(json.dumps(value,separators=(",",":"))+"\n").encode()
    for offset in range(0,len(raw),23):
        os.write(1,raw[offset:offset+23])
def response(number,value):send({"id":number,"result":value})
def notification(method,params):send({"method":method,"params":params,"emittedAtMs":1700000000000})
def turn(status):return {"id":"turn-1","status":status,"items":[],"itemsView":"notLoaded","error":None}
def emit_item(item,done):
    key="completedAtMs" if done else "startedAtMs"
    notification("item/completed" if done else "item/started",{"threadId":"thread-1","turnId":"turn-1","item":item,key:1700000000000})
thread=None
os.write(2,b"PRIVATE-STDERR-CANARY-do-not-publish\n")
for line in sys.stdin.buffer:
    row=json.loads(line);method=row["method"]
    if method=="initialize":
        response(row["id"],{"userAgent":"synthetic-endpoint-control"})
    elif method=="initialized":
        notification("remoteControl/status/changed",{})
    elif method=="account/gatewayOAuth/read":
        response(row["id"],{"providerId":DATA["provider"],"providerName":"OpenAI","required":False,"status":None,"error":None})
    elif method=="configRequirements/read":
        response(row["id"],{"requirements":None})
    elif method=="config/read":
        response(row["id"],DATA["configuration"])
    elif method=="thread/start":
        cwd=row["params"]["cwd"]
        thread={"id":"thread-1","ephemeral":True,"forkedFromId":None,"parentThreadId":None,"preview":"","turns":[],"modelProvider":DATA["provider"],"model":"gpt-6.1-sol","reasoningEffort":"low","cwd":cwd}
        response(row["id"],{"thread":thread,"model":"gpt-6.1-sol","modelProvider":DATA["provider"],"cwd":cwd,"approvalPolicy":"never","reasoningEffort":"low","sandbox":{"type":"readOnly","networkAccess":False},"instructionSources":[]})
        notification("thread/started",{"thread":thread})
        notification("warning",{"threadId":"thread-1","message":"Public synthetic startup warning."})
        if DATA["case"]=="broken_input":
            os.close(0)
            break
    elif method=="turn/start":
        response(row["id"],{"turn":turn("inProgress")})
        notification("turn/started",{"threadId":"thread-1","turn":turn("inProgress")})
        if DATA["case"]=="tool_then_usage":
            emit_item({"type":"commandExecution","id":"forbidden-tool"},False)
        else:
            user={"type":"userMessage","id":"u","clientId":None,"content":row["params"]["input"]}
            emit_item(user,False);emit_item(user,True)
            message={"type":"agentMessage","id":"a","text":"","phase":"final_answer"}
            emit_item(message,False)
            text='{"assembly":null,"reason":"synthetic retained"}'
            notification("item/agentMessage/delta",{"threadId":"thread-1","turnId":"turn-1","itemId":"a","delta":text})
            message["text"]=text;emit_item(message,True)
        notification("thread/tokenUsage/updated",{"threadId":"thread-1","turnId":"turn-1","tokenUsage":{"total":DATA["usage"],"last":DATA["usage"],"modelContextWindow":100000}})
        if DATA["case"]!="tool_then_usage":
            notification("turn/completed",{"threadId":"thread-1","turn":turn("completed")})
    else:
        raise ValueError("unexpected fixture request")
'''


class DriverControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = OWNER.read_bytes()
        assert len(raw) == 17601 and sha256(raw).hexdigest() == driver.OWNER_SHA256
        specification = importlib.util.spec_from_file_location("control_original_owner", OWNER)
        cls.owner = importlib.util.module_from_spec(specification)
        specification.loader.exec_module(cls.owner)
        cls.temporary = None if ARTIFACTS is not None else tempfile.TemporaryDirectory(prefix="hia-app-server-controls-")
        cls.artifacts = ARTIFACTS if ARTIFACTS is not None else Path(cls.temporary.name) / "observations"
        cls.artifacts.mkdir(mode=0o700, parents=True, exist_ok=False)

    @classmethod
    def tearDownClass(cls):
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def execute(self, case):
        root = self.artifacts / case
        root.mkdir(mode=0o700)
        for name in ("cwd", "state", "logs", "native"):
            (root / name).mkdir(mode=0o700)
        value = configuration()
        if case == "config_refused":
            value["config"]["mcp_servers"] = {"fixture": {"enabled": True,
                "env": {"PRIVATE_CONFIG_CANARY": "must-never-publish"}}}
        if case == "disabled_servers":
            value["config"]["mcp_servers"] = {"fixture": {"enabled": False}}
        data = {"provider": profile.PROVIDER_ID, "configuration": value,
                "usage": counters(), "case": case}
        source = "#!" + sys.executable + "\n" + FIXTURE.replace("__DATA__", repr(data))
        native = root / "synthetic-endpoint"
        native.write_text(source)
        native.chmod(0o500)
        started = time.monotonic_ns()
        cfg = {"schema": driver.SCHEMA, "binary": {"path": str(native), "pin": driver.pin(native.read_bytes())},
               "model": "gpt-6.1-sol", "cwd": str(root / "cwd"), "output": str(root),
               "prompt": "x" * 200000 if case == "broken_input" else "Synthetic endpoint control.\n",
               "response_schema": {"type": "object"},
               "disabled_mcp_servers": ["fixture"] if case == "disabled_servers" else [],
               "driver_pin": driver.pin(Path(driver.__file__).read_bytes()),
               "invocation_started_ns": started, "invocation_deadline_ns": started + 25_000_000_000}
        for key, module in (("profile", profile), ("protocol", protocol)):
            cfg[key] = {"path": str(Path(module.__file__).absolute()), "pin": driver.pin(Path(module.__file__).read_bytes())}
        request = root / "request.json"
        request.write_bytes(profile.encoded(cfg) + b"\n")
        owner_path = root / "native/owner.json"
        result = self.owner.run_owned([sys.executable, "-I", "-B", str(Path(driver.__file__).absolute()),
            str(request), str(owner_path) + ".request.json"], cwd=root, env={"PATH": os.environ["PATH"]},
            stdout_path=root / "native/stdout", stderr_path=root / "native/stderr", receipt_path=owner_path,
            qualification_seconds=15, cleanup_seconds=3)
        raw = (root / "native/stdout").read_bytes()
        observed = json.loads(raw)
        (root / "CONTROL.json").write_text(json.dumps({"original_owner": result, "driver": observed,
            "synthetic_endpoint": True, "official_client_launches": 0, "model_requests": 0},sort_keys=True,indent=2)+"\n")
        self.assertTrue(result["cleanup"]["complete"])
        self.assertTrue(result["cleanup"]["observed_echild"])
        self.assertEqual(result["cleanup"]["remaining_direct_children"], [])
        self.assertEqual(result["cleanup"]["errors"], [])
        self.assertNotIn(b"PRIVATE-STDERR-CANARY", raw)
        self.assertNotIn(b"PRIVATE_CONFIG_CANARY", raw)
        self.assertNotIn(b"must-never-publish", raw)
        wire_record = observed["private_post_configuration_wire"]
        private_wire = Path(wire_record["path"]).read_bytes()
        self.assertEqual(driver.pin(private_wire), {key: wire_record[key] for key in ("bytes", "sha256")})
        self.assertNotIn(b"PRIVATE_CONFIG_CANARY", private_wire)
        self.assertNotIn(b"PRIVATE-STDERR-CANARY", private_wire)
        self.assertEqual(sha256(OWNER.read_bytes()).hexdigest(), driver.OWNER_SHA256)
        return result, observed

    def test_duplex_single_process_complete(self):
        owner, observed = self.execute("success")
        self.assertEqual(owner["status"], "OWNED_PROCESS_COMPLETED")
        self.assertTrue(observed["passed"])
        self.assertTrue(observed["fixed_inputs_before_after_equal"])
        self.assertTrue(observed["streams_complete"])
        self.assertEqual(observed["protocol"]["charged_model_tokens"], 14)
        self.assertEqual(observed["client_launches"], 1)
        self.assertEqual(sum(row["method"] == "turn/start" for row in observed["wire_requests"]), 1)

    def test_native_argv_disables_only_the_frozen_observed_names(self):
        owner, observed = self.execute("disabled_servers")
        self.assertTrue(observed["passed"])
        self.assertIn("mcp_servers.fixture.enabled=false", observed["argv"])
        self.assertEqual(observed["protocol"]["configuration"]["disabled_mcp_servers"], ["fixture"])
        self.assertEqual(observed["protocol"]["charged_model_tokens"], 14)

    def test_effective_configuration_failure_sends_no_turn(self):
        owner, observed = self.execute("config_refused")
        self.assertFalse(observed["passed"])
        self.assertTrue(observed["streams_complete"])
        self.assertFalse(any(row["method"] in ("thread/start", "turn/start") for row in observed["wire_requests"]))
        self.assertEqual(observed["protocol"]["capability_observations"]["mcp_enabled_counts"]["true"], 1)
        descriptor = observed["private_mcp_names_file"]
        raw = Path(descriptor["path"]).read_bytes()
        self.assertEqual(driver.pin(raw), descriptor["pin"])
        self.assertEqual(json.loads(raw), {"schema": "hepta.private-observed-mcp-names.v1", "names": ["fixture"]})

    def test_rejected_tool_does_not_discard_late_original_usage(self):
        owner, observed = self.execute("tool_then_usage")
        self.assertFalse(observed["passed"])
        self.assertEqual(len(observed["protocol"]["original_usage_records"]), 1)
        self.assertIsNone(observed["protocol"]["charged_model_tokens"])

    def test_closed_input_never_restarts_or_resends_original_turn(self):
        owner, observed = self.execute("broken_input")
        self.assertFalse(observed["passed"])
        self.assertEqual(observed["client_launches"], 1)
        self.assertEqual(sum(row["method"] == "turn/start" for row in observed["wire_requests"]), 1)
        self.assertIsNone(observed["protocol"]["charged_model_tokens"])


if __name__ == "__main__":
    unittest.main()
