"""Real stdio regressions for the original per-operation MCP deadline."""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "bounded_hia_mcp_transport", ROOT / "tools/hia_agent_native_transport.py")
transport = importlib.util.module_from_spec(spec)
spec.loader.exec_module(transport)

# This peer implements only JSON-RPC transport. It never executes HIA code.
PEER = r'''
import hashlib,json,pathlib,sys,time
mode,path=sys.argv[1:]
counter=0
with open(path,'xb',buffering=0) as log:
 for raw in sys.stdin.buffer:
  log.write(raw)
  request=json.loads(raw)
  method=request['method']
  if method=='notifications/initialized':
   if mode=='blocked-write':
    time.sleep(0.8)
    break
   continue
  if method=='initialize':
   result={'protocolVersion':request['params']['protocolVersion'],'capabilities':{},'serverInfo':{'name':'transport-only','version':'1'}}
  elif method=='tools/list':
   counter+=1
   if mode=='slow-pages':time.sleep(0.18)
   result={'tools':[{'name':'page-'+str(counter)}]}
   if counter==1:result['nextCursor']='second'
  else:
   counter+=1
   if mode=='slow-accepted':time.sleep(0.18)
   envelope={'contract_version':'transport-only','status':'accepted' if mode in ('accepted','slow-accepted') and counter==1 else 'completed','result':{'sequence':counter,'request_sha256':hashlib.sha256(raw).hexdigest()}}
   if mode=='ambiguous-domain':
    result={'content':[{'type':'text','text':'{"contract_version":"transport-only","status":"unknown","status":"completed"}'}]}
   elif mode=='overflow-domain':
    result={'content':[{'type':'text','text':'{"contract_version":"transport-only","status":"completed","result":{"cost":1e999}}'}]}
   else:result={'structuredContent':envelope}
  reply=json.dumps({'jsonrpc':'2.0','id':request['id'],'result':result},separators=(',',':')).encode()+b'\n'
  if mode=='blank-prefix':reply=b'\n'+reply
  sys.stdout.buffer.write(reply)
  sys.stdout.buffer.flush()
'''


class NativeTransportDeadlineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-mcp-deadline-")
        self.root = Path(self.temp.name)
        self.clients = []

    def tearDown(self):
        for client in self.clients:
            client.close()
            self.assertIsNotNone(client.process.returncode)
        self.temp.cleanup()

    def peer(self, mode, timeout=2):
        log = self.root / (mode + ".jsonl")
        client = transport.MCPStdio(
            [sys.executable, "-I", "-B", "-c", PEER, mode, str(log)], timeout=timeout)
        self.clients.append(client)
        return client, log

    def test_actual_accepted_replay_keeps_the_original_body(self):
        client, log = self.peer("accepted")
        arguments = {"request_key": "transport-only/original", "text": "héllø"}
        result = client.call("fixture", arguments)
        self.assertEqual(result["status"], "completed")
        requests = [json.loads(line) for line in log.read_bytes().splitlines()]
        calls = [row for row in requests if row["method"] == "tools/call"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["params"], calls[1]["params"])
        self.assertNotEqual(calls[0]["id"], calls[1]["id"])

    def test_blank_line_and_reply_in_one_write_do_not_wait_for_more_bytes(self):
        started = time.monotonic()
        client, _ = self.peer("blank-prefix", timeout=0.30)
        self.assertEqual(client.call("fixture", {})["status"], "completed")
        self.assertLess(time.monotonic() - started, 0.35)

    def test_replay_does_not_restart_the_operation_deadline(self):
        client, log = self.peer("slow-accepted", timeout=0.30)
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            client.call("fixture", {"request_key": "transport-only/original"})
        self.assertLess(time.monotonic() - started, 0.40)
        calls = [json.loads(line) for line in log.read_bytes().splitlines()
                 if json.loads(line)["method"] == "tools/call"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["params"], calls[1]["params"])

    def test_paginated_discovery_uses_one_operation_deadline(self):
        client, _ = self.peer("slow-pages", timeout=0.30)
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            client.list_tools()
        self.assertLess(time.monotonic() - started, 0.40)

    def test_blocked_input_pipe_is_bounded_and_cannot_be_reused(self):
        client, _ = self.peer("blocked-write", timeout=0.20)
        started = time.monotonic()
        with self.assertRaises(TimeoutError):
            client.call("fixture", {"request_key": "transport-only/original", "source": "x" * (2 << 20)})
        self.assertLess(time.monotonic() - started, 0.40)
        with self.assertRaises(transport.QualificationFailure):
            client.notify("fixture/next", {})

    def test_multimegabyte_actual_request_arrives_with_every_byte(self):
        client, log = self.peer("complete-write", timeout=3)
        arguments = {"source": "aπ" * (1 << 19)}
        result = client.call("fixture", arguments)
        wire = log.read_bytes().splitlines()[-1] + b"\n"
        self.assertGreater(len(wire), 1 << 20)
        self.assertEqual(json.loads(wire)["params"]["arguments"], arguments)
        self.assertEqual(result["result"]["request_sha256"], hashlib.sha256(wire).hexdigest())

    def test_queued_reply_is_not_accepted_after_its_deadline(self):
        client, _ = self.peer("expired-buffer")
        client.pending_bytes = b'{"jsonrpc":"2.0","id":2,"result":{}}\n'
        with self.assertRaises(TimeoutError):
            client._read_message(time.monotonic() - 1)

    def test_ambiguous_embedded_hia_envelope_is_rejected(self):
        client, _ = self.peer("ambiguous-domain")
        with self.assertRaises(transport.QualificationFailure):
            client.call("fixture", {})

    def test_overflowed_embedded_cost_is_rejected(self):
        client, _ = self.peer("overflow-domain")
        with self.assertRaises(transport.QualificationFailure):
            client.call("fixture", {})

    def test_overflowed_outer_number_is_rejected(self):
        with self.assertRaises(transport.QualificationFailure):
            transport.strict_jsonrpc_message('{"jsonrpc":"2.0","id":1,"result":{"cost":1e999}}')

    def test_original_default_timeout_is_unchanged(self):
        self.assertEqual(transport.MCPStdio.__init__.__kwdefaults__["timeout"], 180)


if __name__ == "__main__":
    unittest.main()
