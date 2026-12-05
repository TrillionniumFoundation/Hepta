"""Bounded normal-auth refresh controls, no official client or model."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT / "study"), str(ROOT / "study/tests"), str(ROOT)]
from tools import hia_maintenance_client_configuration as profile
from test_hia_maintenance_app_server_protocol import configuration
from test_original_thread_usage_query import usage_value
import normal_auth_refresh_protocol as protocol

def ready():
    c = protocol.Conversation(model="gpt-6.1-sol", cwd="/tmp/private-fixture", prompt=b"Not submitted.\n", response_schema={"type":"object"})
    c.start()
    for number, result in ((0,{"userAgent":"synthetic-auth-query"}),
        (5,{"providerId":profile.PROVIDER_ID,"providerName":"OpenAI","required":False,"status":None,"error":None}),
        (2,{"requirements":None}), (1,configuration())):
        rows = c.receive(protocol.wire({"id":number,"result":result}))
    assert rows == [{"id":7,"method":"account/read","params":{"refreshToken":True}}]
    return c

ACCOUNT = {"account":{"type":"chatgpt","email":"private-fixture@example.invalid","planType":"fixture"},
           "requiresOpenaiAuth":True,"workspaceRouting":None}

class RefreshControls(unittest.TestCase):
    def test_normal_refresh_precedes_exact_original_query_and_sends_no_model(self):
        c = ready()
        rows = c.receive(protocol.wire({"id":7,"result":ACCOUNT}))
        self.assertEqual(rows,[{"id":6,"method":"account/usage/read","params":{"threadId":protocol.ORIGINAL_THREAD_ID}}])
        c.receive(protocol.wire({"id":6,"result":usage_value()}))
        result = c.result(stream_complete=True)
        self.assertTrue(result["stream_valid"])
        self.assertEqual(result["model_requests"],0)
        self.assertNotIn("private-fixture@example.invalid",json.dumps(result))
        self.assertFalse(result["normal_account_refresh"]["auth_token_requested_or_exported"])

    def test_missing_normal_account_does_not_query_usage(self):
        for account in (None,{}, {"type":"apiKey"}, {"type":"amazonBedrock"}):
            c = ready(); value=deepcopy(ACCOUNT);value["account"]=account
            with self.subTest(account=account), self.assertRaises(ValueError):
                c.receive(protocol.wire({"id":7,"result":value}))
            self.assertNotIn(6,c.request_ids)

    def test_permanent_refresh_rpc_error_is_not_retried(self):
        c=ready()
        with self.assertRaises(ValueError):
            c.receive(protocol.wire({"id":7,"error":{"code":-32600,"message":"synthetic expired normal login"}}))
        self.assertNotIn(6,c.request_ids)
        with self.assertRaises(ValueError):
            c._request(7,"account/read",{"refreshToken":True})

    def test_no_token_export_or_alternate_auth_request(self):
        c=ready()
        for method,params in (("getAuthStatus",{"includeToken":True}),
                              ("account/login/start",{"type":"apiKey","apiKey":"fixture"}),
                              ("account/read",{"refreshToken":True,"includeToken":True})):
            with self.subTest(method=method),self.assertRaises(ValueError):
                c._request(7,method,params)

    def test_unknown_original_usage_after_refresh_is_not_zero(self):
        c=ready();c.receive(protocol.wire({"id":7,"result":ACCOUNT}))
        value=usage_value();value["threadUsage"]=None
        c.receive(protocol.wire({"id":6,"result":value}))
        result=c.result(stream_complete=True)
        self.assertTrue(result["stream_valid"])
        self.assertIsNone(result["estimated_thread_usage"])
        self.assertFalse(result["original_six_counters_recovered"])

if __name__=="__main__":
    paths=[Path(__file__),Path(protocol.__file__),Path(profile.__file__),ROOT/"normal_auth_refresh_main.py"]
    def capture(path):
        raw=path.read_bytes();s=path.stat()
        return {"bytes":len(raw),"sha256":sha256(raw).hexdigest(),"physical":[s.st_dev,s.st_ino,s.st_size,str(s.st_mtime_ns),str(s.st_ctime_ns)]}
    before={str(p):capture(p) for p in paths};started=time.monotonic_ns()
    with (ROOT/"normal-auth-refresh-controls.stderr").open("x") as out:
        result=unittest.TextTestRunner(stream=out,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(RefreshControls))
    after={str(p):capture(p) for p in paths}
    report={"passed":result.wasSuccessful() and before==after,"tests":result.testsRun,"errors":len(result.errors),
        "failures":len(result.failures),"skipped":len(result.skipped),"elapsed_ns":str(time.monotonic_ns()-started),
        "sources_before":before,"sources_after":after,"official_client_launches":0,"model_requests":0}
    (ROOT/"normal-auth-refresh-controls-RESULT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("sources_before","sources_after")}))
    raise SystemExit(0 if report["passed"] else 1)
