"""Finite exact-thread query controls; no official client or model execution."""
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "study"), str(ROOT / "study/tests"), str(ROOT)]
from tools import hia_maintenance_client_configuration as profile
from test_hia_maintenance_app_server_protocol import configuration
import test_hia_maintenance_app_server_driver as base_driver_controls
import original_thread_usage_protocol as protocol
import original_thread_usage_driver as driver

def usage_value():
    return {"summary": {key: None for key in ("lifetimeTokens", "peakDailyTokens", "longestRunningTurnSec", "currentStreakDays", "longestStreakDays")},
        "dailyUsageBuckets": None, "threadUsage": {"threadId": protocol.ORIGINAL_THREAD_ID,
        "estimatedUsageCreditsMicros": 3, "estimatedUsageUsdMicros": None, "groups": [{
            "model": "public-fixture-model", "reasoningEffort": "low", "speed": None,
            "estimatedUsageCreditsMicros": 3, "netNewInputTokens": 7, "cachedInputTokens": 3,
            "inputTokens": 10, "outputTokens": 4, "totalTokens": 14}]}}

def ready():
    c = protocol.Conversation(model="gpt-6.1-sol", cwd="/tmp/private-fixture", prompt=b"Unused.\n", response_schema={"type": "object"})
    c.start()
    for number, value in ((0, {"userAgent": "synthetic-query"}),
        (5, {"providerId": profile.PROVIDER_ID, "providerName": "OpenAI", "required": False, "status": None, "error": None}),
        (2, {"requirements": None}), (1, configuration())):
        rows = c.receive(protocol.wire({"id": number, "result": value}))
    assert rows == [{"id": 6, "method": "account/usage/read", "params": {"threadId": protocol.ORIGINAL_THREAD_ID}}]
    return c

class QueryControls(unittest.TestCase):
    def test_exact_read_only_sequence_has_no_thread_or_turn_submission(self):
        c = ready()
        self.assertEqual([row["method"] for row in c.sent], ["initialize", "account/gatewayOAuth/read", "configRequirements/read", "config/read", "account/usage/read"])
        self.assertFalse(c.turn_requested)

    def test_original_response_is_explicitly_estimated_not_original_six_counters(self):
        c = ready()
        c.receive(protocol.wire({"id": 6, "result": usage_value()}))
        result = c.result(stream_complete=True)
        self.assertTrue(result["stream_valid"])
        self.assertEqual(result["estimated_thread_usage"], usage_value()["threadUsage"])
        self.assertFalse(result["original_six_counters_recovered"])

    def test_unavailable_route_stays_unknown_not_zero(self):
        c = ready()
        value = usage_value(); value["threadUsage"] = None
        c.receive(protocol.wire({"id": 6, "result": value}))
        result = c.result(stream_complete=True)
        self.assertTrue(result["stream_valid"])
        self.assertIsNone(result["estimated_thread_usage"])
        self.assertFalse(result["missing_usage_means_zero"])

    def test_other_thread_is_refused(self):
        value = usage_value(); value["threadUsage"]["threadId"] = "other-thread"
        with self.assertRaises(ValueError):
            ready().receive(protocol.wire({"id": 6, "result": value}))

    def test_account_wide_activity_is_refused(self):
        for key in usage_value()["summary"]:
            value = usage_value(); value["summary"][key] = 0
            with self.subTest(key=key), self.assertRaises(ValueError):
                ready().receive(protocol.wire({"id": 6, "result": value}))
        value = usage_value(); value["dailyUsageBuckets"] = []
        with self.assertRaises(ValueError):
            ready().receive(protocol.wire({"id": 6, "result": value}))

    def test_missing_and_noninteger_original_counter_are_not_filled(self):
        for invalid in (False, -1, 1.5, "4", 1 << 63):
            value = usage_value(); value["threadUsage"]["groups"][0]["outputTokens"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                ready().receive(protocol.wire({"id": 6, "result": value}))
        value = usage_value(); del value["threadUsage"]["groups"][0]["outputTokens"]
        with self.assertRaises(ValueError):
            ready().receive(protocol.wire({"id": 6, "result": value}))

    def test_unknown_optional_counter_remains_null(self):
        value = usage_value(); value["threadUsage"]["groups"][0]["inputTokens"] = None
        self.assertIsNone(protocol.selected_thread_usage(value)["groups"][0]["inputTokens"])

    def test_query_cannot_resend_or_switch_to_generation(self):
        c = ready()
        for number, method, params in ((6, "account/usage/read", {"threadId": protocol.ORIGINAL_THREAD_ID}),
                                      (3, "thread/start", {}), (4, "turn/start", {}),
                                      (6, "account/usage/read", {})):
            with self.subTest(method=method, params=params), self.assertRaises(ValueError):
                c._request(number, method, params)

    def test_action_and_foreign_thread_warning_are_refused(self):
        for method, params in (("thread/started", {}), ("thread/tokenUsage/updated", {}),
                               ("warning", {"threadId": "other-thread", "message": "x"})):
            with self.subTest(method=method), self.assertRaises(ValueError):
                ready().receive(protocol.wire({"method": method, "params": params}))

    def test_rpc_error_remains_failed_without_zero_usage(self):
        c = ready()
        with self.assertRaises(ValueError):
            c.receive(protocol.wire({"id": 6, "error": {"code": -32603, "message": "synthetic unavailable"}}))
        result = c.result(stream_complete=True)
        self.assertFalse(result["stream_valid"])
        self.assertIsNone(result["estimated_thread_usage"])

    def test_partial_stream_does_not_qualify_completed_query(self):
        c = ready(); c.receive(protocol.wire({"id": 6, "result": usage_value()}))
        self.assertFalse(c.result(stream_complete=False)["stream_valid"])

FIXTURE = r'''
import json,os,sys
DATA=__DATA__
VALUE=__VALUE__
def send(value):
    raw=(json.dumps(value,separators=(",",":"))+"\n").encode()
    for offset in range(0,len(raw),23):os.write(1,raw[offset:offset+23])
for line in sys.stdin.buffer:
    row=json.loads(line);method=row["method"]
    if method=="initialize":value={"userAgent":"synthetic-read-only-query"}
    elif method=="initialized":continue
    elif method=="account/gatewayOAuth/read":value={"providerId":DATA["provider"],"providerName":"OpenAI","required":False,"status":None,"error":None}
    elif method=="configRequirements/read":value={"requirements":None}
    elif method=="config/read":value=DATA["configuration"]
    elif method=="account/usage/read":
        assert row["params"]=={"threadId":"01a24424-7079-7030-8a88-fc1d2a6b26d6"}
        value=VALUE
        if DATA["case"]=="unavailable":value["threadUsage"]=None
    else:raise ValueError("diagnostic attempted an unallowed request")
    send({"id":row["id"],"result":value})
'''

class QueryDriverControls(base_driver_controls.DriverControls):
    def test_original_owned_query_completes_without_model_or_new_thread(self):
        owner, observed = self.execute("selected_query")
        self.assertEqual(owner["status"], "OWNED_PROCESS_COMPLETED")
        self.assertTrue(observed["passed"])
        self.assertEqual(observed["protocol"]["model_requests"], 0)
        self.assertEqual(observed["protocol"]["estimated_thread_usage"], usage_value()["threadUsage"])
        self.assertEqual(len(observed["wire_requests"]), 6)
        self.assertTrue(all(row["complete"] for row in observed["wire_requests"]))

    def test_unavailable_route_completes_only_query_not_original_model_usage(self):
        owner, observed = self.execute("unavailable")
        self.assertTrue(observed["passed"])
        self.assertIsNone(observed["protocol"]["estimated_thread_usage"])
        self.assertFalse(observed["protocol"]["original_six_counters_recovered"])

if __name__ == "__main__":
    base_driver_controls.driver = driver
    base_driver_controls.protocol = protocol
    base_driver_controls.ARTIFACTS = ROOT / "original-thread-usage-owned-controls"
    base_driver_controls.FIXTURE = FIXTURE.replace("__VALUE__", repr(usage_value()))
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(QueryControls)
    for name in ("test_original_owned_query_completes_without_model_or_new_thread",
                 "test_unavailable_route_completes_only_query_not_original_model_usage"):
        suite.addTest(QueryDriverControls(name))
    paths = [Path(__file__).resolve(), Path(driver.__file__), Path(protocol.__file__), Path(profile.__file__),
             Path(base_driver_controls.__file__), base_driver_controls.OWNER]
    def capture(path):
        raw = path.read_bytes(); stat = path.stat()
        return {"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":[stat.st_dev,stat.st_ino,stat.st_size,str(stat.st_mtime_ns),str(stat.st_ctime_ns)]}
    before = {str(p):capture(p) for p in paths}
    started = time.monotonic_ns()
    with (ROOT / "original-thread-usage-controls.stderr").open("x") as stream:
        result = unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    after = {str(p):capture(p) for p in paths}
    report = {"schema":"hepta.original-thread-usage-query-controls.v1","passed":result.wasSuccessful() and before==after,
              "tests":result.testsRun,"failures":len(result.failures),"errors":len(result.errors),"skipped":len(result.skipped),
              "elapsed_ns":str(time.monotonic_ns()-started),"sources_before":before,"sources_after":after,
              "official_client_launches":0,"model_requests":0}
    raw = json.dumps(report,sort_keys=True,indent=2)+"\n"
    (ROOT / "original-thread-usage-controls-RESULT.json").write_text(raw)
    print(json.dumps({k:v for k,v in report.items() if k not in ("sources_before","sources_after")}))
    raise SystemExit(0 if report["passed"] else 1)
