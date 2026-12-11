"""Bound discovery across real MCP pagination and hostile catalog responses."""
import importlib.util
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import os
import sys
import json
import tempfile
import threading
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

PATH = Path(__file__).resolve().parents[1] / "tools/hia_agent_native_transport.py"
SPEC = importlib.util.spec_from_file_location("hia_discovery_transport", PATH)
transport = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(transport)

SERVER = r'''
import json,sys,time
mode = sys.argv[1]
count = 0
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    if len(sys.argv) > 2:
        with open(sys.argv[2], "a") as stream:
            stream.write(json.dumps(request) + "\n")
    if request["method"] == "initialize":
        result = {}
    elif request["method"] == "tools/call":
        count += 1
        if mode == "accepted-slow" and count > 1:
            time.sleep(0.6)
        if mode == "first-timeout":
            time.sleep(0.18)
        value = {"contract_version":"hepta.hia.agent-native.v1",
                 "status":"accepted" if count == 1 and mode != "first-timeout" else "completed",
                 "operation":{"host":"worker","job_id":"original-job"}}
        result = {"structuredContent":value}
    else:
        count += 1
        if mode == "deadline":
            time.sleep(0.08)
        result = {"tools":[{"name":"tool-" + str(count)}]}
        if count == 1 or mode == "repeated":
            result["nextCursor"] = {"repeated":"next", "empty-cursor":"",
                                    "null-cursor":None}.get(mode, str(count))
    print(json.dumps({"jsonrpc":"2.0","id":request["id"],"result":result}),flush=True)
    if mode == "repeated" and count == 3:
        break
'''


class NativeDiscoveryPaginationTests(unittest.TestCase):
    def server(self, mode, timeout=1, record=None):
        command = [sys.executable, "-I", "-B", "-c", SERVER, mode]
        if record is not None:
            command.append(str(record))
        client = transport.MCPStdio(command, timeout=max(2, timeout))
        client.timeout = timeout
        return client

    def test_real_two_page_catalog_is_preserved(self):
        with self.server("valid") as client:
            self.assertEqual([row["name"] for row in client.list_tools()], ["tool-1", "tool-2"])
            requests = [row["request"] for row in client.protocol_records
                        if row["request"]["method"] == "tools/list"]
            self.assertEqual([row["params"] for row in requests], [{}, {"cursor": "1"}])
        self.assertTrue(client.process.stdout.closed)

    def test_real_repeated_cursor_is_rejected_before_a_third_page(self):
        with self.server("repeated") as client:
            with self.assertRaisesRegex(transport.QualificationFailure, "cursor"):
                client.list_tools()
            self.assertEqual(sum(row["request"]["method"] == "tools/list"
                                 for row in client.protocol_records), 2)

    def test_real_empty_opaque_cursor_is_forwarded_without_ending_discovery(self):
        with self.server("empty-cursor") as client:
            self.assertEqual([row["name"] for row in client.list_tools()], ["tool-1", "tool-2"])
            requests = [row["request"] for row in client.protocol_records
                        if row["request"]["method"] == "tools/list"]
            self.assertEqual([row["params"] for row in requests], [{}, {"cursor": ""}])

    def test_real_null_cursor_is_not_a_complete_observation(self):
        with self.server("null-cursor") as client:
            with self.assertRaisesRegex(transport.QualificationFailure, "cursor"):
                client.list_tools()
            pages = [row for row in client.protocol_records
                     if row["request"]["method"] == "tools/list"]
            self.assertEqual(len(pages), 1)
            self.assertIn("nextCursor", pages[0]["response"]["result"])
            self.assertIsNone(pages[0]["response"]["result"]["nextCursor"])

    def test_real_slow_pages_share_one_original_deadline(self):
        with self.server("deadline", timeout=0.12) as client:
            with self.assertRaises(TimeoutError):
                client.list_tools()

    def test_accepted_replay_keeps_original_key_and_total_deadline(self):
        arguments = {"request_key":"same-original-key", "payload":"unchanged"}
        with tempfile.TemporaryDirectory() as directory:
            record = Path(directory) / "requests.jsonl"
            with self.server("accepted-slow", timeout=0.5, record=record) as client:
                result = client.call("hia_emit", arguments)
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(result["operation"]["job_id"], "original-job")
            requests = [json.loads(line) for line in record.read_text().splitlines()]
            calls = [row for row in requests if row["method"] == "tools/call"]
            self.assertEqual(len(calls), 2)
            self.assertEqual([row["params"] for row in calls],
                             [{"name":"hia_emit", "arguments":arguments}] * 2)

    def test_accepted_replay_can_finish_within_original_deadline(self):
        with self.server("accepted-complete") as client:
            self.assertEqual(client.call("hia_emit", {"request_key":"same"})["status"], "completed")

    def test_timeout_before_any_accepted_result_stays_unknown(self):
        with self.server("first-timeout", timeout=0.12) as client:
            with self.assertRaises(TimeoutError):
                client.call("hia_emit", {"request_key":"same"})

    def client(self, responses):
        client = object.__new__(transport.MCPStdio)
        client.timeout = 1
        rows = iter(responses)
        client.rpc = lambda *args, **kwargs: next(rows)
        return client

    def test_malformed_pages_cursors_and_duplicate_names_are_refused(self):
        for page in (None, {}, {"tools":{}}, {"tools":[None]}, {"tools":[{"name":""}]},
                     {"tools":[], "nextCursor":3}, {"tools":[], "nextCursor":None},
                     {"tools":[{"name":"same"},{"name":"same"}]}):
            with self.subTest(page=page), self.assertRaises(transport.QualificationFailure):
                self.client([page]).list_tools()
        with self.assertRaisesRegex(transport.QualificationFailure, "tool name"):
            self.client([{"tools":[{"name":"same"}],"nextCursor":"one"},
                         {"tools":[{"name":"same"}]}]).list_tools()

    def test_repeated_empty_cursor_keeps_the_existing_cycle_bound(self):
        with self.assertRaisesRegex(transport.QualificationFailure, "cursor"):
            self.client([{"tools":[], "nextCursor":""},
                         {"tools":[], "nextCursor":""}]).list_tools()

    def test_fresh_cursor_pages_still_have_a_finite_limit(self):
        pages = [{"tools":[], "nextCursor":str(index)} for index in range(4)]
        with patch.object(transport, "MAX_CATALOG_PAGES", 3):
            with self.assertRaisesRegex(transport.QualificationFailure, "page limit"):
                self.client(pages).list_tools()

    def test_complete_catalog_bytes_and_tool_count_are_bounded(self):
        pages = [{"tools":[{"name":"one"}],"nextCursor":"one"},
                 {"tools":[{"name":"two"}]}]
        with patch.object(transport, "MAX_CATALOG_TOOLS", 1):
            with self.assertRaises(transport.QualificationFailure):
                self.client(pages).list_tools()
        with patch.object(transport, "MAX_CATALOG_BYTES", 20):
            with self.assertRaises(transport.QualificationFailure):
                self.client(pages).list_tools()


WRITE_SERVER = r'''
import json,sys,time
from hashlib import sha256
from pathlib import Path
mode,parked,record = sys.argv[1:]
notifications = []
for line in sys.stdin.buffer:
    request = json.loads(line)
    if request['method'] == 'initialize':
        print(json.dumps({'jsonrpc':'2.0','id':request['id'],'result':{}}),flush=True)
        continue
    if request['method'] == 'notifications/initialized':
        if mode == 'stall':
            Path(parked).write_text('not-reading')
            time.sleep(30)
        continue
    arguments = request['params'].get('arguments',request['params'])
    payload = arguments.get('payload','')
    observed = {'id':request.get('id'), 'method':request['method'],
                'request_key':arguments.get('request_key'), 'payload_size':len(payload),
                'payload_sha256':sha256(payload.encode()).hexdigest()}
    with open(record,'a') as stream:
        stream.write(json.dumps(observed)+'\n')
    if 'id' not in request:
        notifications.append(observed)
        continue
    if mode == 'accepted-stall':
        result = {'structuredContent':{'contract_version':'hepta.hia.agent-native.v1',
                  'status':'accepted','operation':{'host':'worker','job_id':'original-job'}}}
    else:
        result = {'observed':observed,'notifications':notifications}
    print(json.dumps({'jsonrpc':'2.0','id':request['id'],'result':result}),flush=True)
    if mode == 'accepted-stall':
        Path(parked).write_text('not-reading')
        time.sleep(30)
'''


class NativeWriteDeadlineTests(unittest.TestCase):
    @contextmanager
    def server(self, mode, timeout=1):
        with tempfile.TemporaryDirectory(prefix='hia-write-deadline-') as directory:
            parked, record = Path(directory) / 'parked', Path(directory) / 'requests.jsonl'
            client = transport.MCPStdio(
                [sys.executable,'-I','-B','-c',WRITE_SERVER,mode,str(parked),str(record)], timeout=2)
            client.timeout = timeout
            fired = []
            def guard_stop():
                fired.append(True)
                client.process.kill()
            guard = threading.Timer(0.75, guard_stop)
            try:
                if mode == 'stall':
                    deadline = time.monotonic() + 2
                    while not parked.exists():
                        if time.monotonic() >= deadline:
                            raise AssertionError('server did not finish initialization')
                        time.sleep(0.001)
                guard.start()
                yield client, record, fired
            finally:
                guard.cancel()
                if client.process.poll() is None:
                    client.process.kill()
                client.close()

    def test_stalled_rpc_and_notify_obey_deadline_and_fence_partial_frames(self):
        for method in ('rpc','notify'):
            with self.subTest(method=method), self.server('stall', timeout=0.1) as (client, record, fired):
                started = time.monotonic()
                with self.assertRaisesRegex(TimeoutError, 'outcome is unknown'):
                    getattr(client,method)('tools/call',{'request_key':'same-key','payload':'x'*(1<<20)})
                self.assertLess(time.monotonic()-started,0.5)
                self.assertFalse(fired, 'external guard must not implement the transport deadline')
                self.assertTrue(client.process.stdin.closed)
                with self.assertRaisesRegex(transport.MCPTransportFailure, 'outcome is unknown'):
                    client.rpc('tools/call',{'request_key':'same-key'})
                self.assertFalse(record.exists())

    def test_partial_writes_preserve_complete_rpc_and_notification_frames(self):
        arguments = {'request_key':'same-original-key','payload':'x'*(1<<20)}
        writes = []
        original = os.write
        def partial(descriptor, raw):
            written = original(descriptor, raw[:4096])
            writes.append((len(raw),written))
            return written
        with self.server('echo') as (client, record, fired):
            with patch.object(transport.os,'write',side_effect=partial):
                client.notify('notifications/large',arguments)
                result = client.rpc('tools/call',arguments)
            self.assertFalse(fired)
            self.assertTrue(any(written < requested for requested,written in writes))
            rows = [json.loads(line) for line in record.read_text().splitlines()]
            self.assertEqual(len(rows),2)
            self.assertEqual([row['method'] for row in rows],['notifications/large','tools/call'])
            self.assertEqual([row['request_key'] for row in rows],['same-original-key']*2)
            for row in rows:
                self.assertEqual(row['payload_size'],len(arguments['payload']))
                self.assertEqual(row['payload_sha256'],sha256(arguments['payload'].encode()).hexdigest())
            self.assertEqual(result['observed'],rows[1])
            self.assertEqual(result['notifications'],[rows[0]])

    def test_accepted_replay_write_timeout_keeps_original_operation(self):
        arguments = {'request_key':'same-original-key','payload':'x'*(1<<20)}
        with self.server('accepted-stall',timeout=0.15) as (client, record, fired):
            started = time.monotonic()
            result = client.call('hia_emit',arguments)
            self.assertLess(time.monotonic()-started,0.5)
            self.assertFalse(fired)
            self.assertEqual(result['status'],'accepted')
            self.assertEqual(result['operation'],{'host':'worker','job_id':'original-job'})
            self.assertTrue(client.process.stdin.closed)
            rows = [json.loads(line) for line in record.read_text().splitlines()]
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]['request_key'],arguments['request_key'])
            self.assertEqual(client.protocol_records[-1]['request']['params'],
                             {'name':'hia_emit','arguments':arguments})

    def test_writable_poll_cannot_admit_bytes_after_deadline(self):
        with self.server('echo') as (client, record, fired):
            clock = [1.0]
            original = transport.select.select
            def late_ready(*args):
                result = original(*args)
                clock[0] = 3.0
                return result
            with patch.object(transport,'time',SimpleNamespace(monotonic=lambda:clock[0])), \
                    patch.object(transport.select,'select',side_effect=late_ready), \
                    patch.object(transport.os,'write',side_effect=AssertionError('expired ready wrote bytes')) as write:
                with self.assertRaises(TimeoutError):
                    client.rpc('tools/call',{'request_key':'same-key'})
            write.assert_not_called()
            self.assertTrue(client.process.stdin.closed)
            self.assertFalse(record.exists())
            self.assertFalse(fired)

    def test_buffered_frames_share_deadline_and_skip_blank_lines(self):
        client = object.__new__(transport.MCPStdio)
        client.pending_bytes = b'{"id":1,"result":{}}\n'
        with self.assertRaises(TimeoutError):
            client._read_message(time.monotonic()-1)
        client.pending_bytes = b' \n\n{"id":1,"result":{}}\n'
        self.assertEqual(client._read_message(time.monotonic()+1),{'id':1,'result':{}})

    def test_response_decode_cost_cannot_admit_late_completion(self):
        client = object.__new__(transport.MCPStdio)
        client.timeout, client.counter, client.write_failed = 1, 0, False
        client.protocol_records = []
        client.pending_bytes = b'{"id":1,"result":{"completed":true}}\n'
        client._write_message = lambda message,deadline: None
        clock = [1.0]
        original = json.loads
        def late_decode(raw):
            value = original(raw)
            clock[0] = 3.0
            return value
        with patch.object(transport,'time',SimpleNamespace(monotonic=lambda:clock[0])), \
                patch.object(transport.json,'loads',side_effect=late_decode):
            with self.assertRaisesRegex(TimeoutError, 'outcome is unknown'):
                client.rpc('tools/call',{'request_key':'same-key'})
        self.assertEqual(client.protocol_records[-1]['response']['result'],{'completed':True})


if __name__ == "__main__":
    unittest.main()
