"""Bound discovery across real MCP pagination and hostile catalog responses."""
import importlib.util
import base64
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
from hashlib import sha256
mode = sys.argv[1]
count = 0
owners = {}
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
        if mode.startswith("unknown-"):
            original = json.dumps(request["params"], sort_keys=True, separators=(",", ":"))
            if original not in owners:
                owners[original] = "original-job" if not owners else "replacement-job"
            digest = sha256(original.encode()).hexdigest()
            value = {"contract_version":"hepta.hia.agent-native.v1",
                     "request_id":"hia_" + digest, "status":"unknown",
                     "operation":{"host":"worker", "job_id":owners[original],
                                  "request_sha256":digest, "report_artifact":None},
                     "error":{"code":"HIA_OPERATION_UNKNOWN", "phase":"runtime_observation",
                              "retry_action":"observe_original"}}
            if mode == "unknown-late-complete" and count > 1:
                time.sleep(0.25)
            if mode == "unknown-closed-stream" and count > 1:
                break
            if count > 1 and mode in ("unknown-complete", "unknown-late-complete"):
                value = {"contract_version":"hepta.hia.agent-native.v1",
                         "request_id":"original-domain-result", "status":"completed",
                         "result":{"owner_count":len(owners), "original_arguments":request["params"]["arguments"]}}
            elif count > 1 and mode == "unknown-accepted":
                value["status"] = "accepted"
                del value["error"]
            elif count > 1 and mode.startswith("unknown-drift-"):
                field = mode[len("unknown-drift-"):]
                if field == "contract":
                    value["contract_version"] = "changed-contract"
                elif field == "request_sha256":
                    value["operation"][field] = "b" * 64
                    value["request_id"] = "hia_" + "b" * 64
                else:
                    value["operation"][field] = "changed-" + field
            elif mode == "unknown-unbound":
                del value["operation"]["request_sha256"]
            elif mode == "unknown-wrong-request-id":
                value["request_id"] = "unbound"
            elif mode == "unknown-wrong-phase":
                value["error"]["phase"] = "other_phase"
            elif mode == "unknown-wrong-action":
                value["error"]["retry_action"] = "allocate_new_key"
            elif mode.startswith("unknown-error-"):
                value["error"]["code"] = mode[len("unknown-error-"):]
            elif mode == "unknown-other-error-after" and count > 1:
                value["error"]["code"] = "HIA_REPORT_INVALID"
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


class NativeUnknownObservationTests(unittest.TestCase):
    """Real stdio protocol controls; durable owner execution is tested by Runtime."""

    server = NativeDiscoveryPaginationTests.server

    def calls(self, client):
        return [row for row in client.protocol_records
                if row["request"]["method"] == "tools/call"]

    def test_unknown_original_owner_can_complete_without_a_new_execution(self):
        arguments = {"request_key":"same-original-key", "payload":{"value":7}}
        with self.server("unknown-complete") as client:
            result = client.call("hia_emit", arguments)
            rows = self.calls(client)
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["result"], {"owner_count":1, "original_arguments":arguments})
        self.assertEqual(len(rows), 2)
        self.assertEqual([row["request"]["params"] for row in rows],
                         [{"name":"hia_emit", "arguments":arguments}] * 2)
        self.assertEqual(rows[0]["response"]["result"]["structuredContent"]["status"], "unknown")

    def test_unknown_and_later_accepted_remain_unknown_at_original_deadline(self):
        for mode in ("unknown-persist", "unknown-accepted"):
            with self.subTest(mode=mode), self.server(mode, timeout=0.16) as client:
                started = time.monotonic()
                result = client.call("hia_emit", {"request_key":"same"})
                elapsed = time.monotonic() - started
                rows = self.calls(client)
            self.assertLess(elapsed, 0.5)
            self.assertEqual(result["status"], "unknown")
            self.assertEqual(result["operation"]["job_id"], "original-job")
            self.assertGreaterEqual(len(rows), 2)
            self.assertTrue(all(row["request"]["params"] == rows[0]["request"]["params"]
                                for row in rows))

    def test_late_completion_or_closed_stream_keeps_original_unknown(self):
        for mode in ("unknown-late-complete", "unknown-closed-stream"):
            with self.subTest(mode=mode), self.server(mode, timeout=0.12) as client:
                result = client.call("hia_emit", {"request_key":"same"})
                first = self.calls(client)[0]["response"]["result"]["structuredContent"]
            self.assertEqual(result, first)
            self.assertEqual(result["status"], "unknown")

    def test_original_job_request_host_and_contract_cannot_drift(self):
        for field in ("job_id", "request_sha256", "host", "contract"):
            with self.subTest(field=field), self.server("unknown-drift-" + field) as client:
                with self.assertRaisesRegex(transport.MCPTransportFailure, "original operation") as caught:
                    client.call("hia_emit", {"request_key":"same"})
                rows = self.calls(client)
            self.assertEqual(len(rows), 2)
            first = rows[0]["response"]["result"]["structuredContent"]["operation"]
            self.assertEqual(caught.exception.original_operation,
                             {key:first[key] for key in ("host", "job_id", "request_sha256")})

    def test_unbound_unknown_and_other_errors_do_not_repeat(self):
        modes = ("unknown-unbound", "unknown-wrong-request-id", "unknown-wrong-phase",
                 "unknown-wrong-action", "unknown-error-HIA_REPORT_INVALID",
                 "unknown-error-HIA_WORKER_TERMINATED", "unknown-error-HIA_OBSERVATION_UNAVAILABLE")
        for mode in modes:
            with self.subTest(mode=mode), self.server(mode) as client:
                result = client.call("hia_emit", {"request_key":"same"})
                rows = self.calls(client)
            self.assertEqual(len(rows), 1)
            self.assertEqual(result, rows[0]["response"]["result"]["structuredContent"])
            self.assertEqual(result["status"], "unknown")

    def test_other_error_after_unknown_is_returned_without_further_observation(self):
        with self.server("unknown-other-error-after") as client:
            result = client.call("hia_emit", {"request_key":"same"})
            rows = self.calls(client)
        self.assertEqual(len(rows), 2)
        self.assertEqual(result["error"]["code"], "HIA_REPORT_INVALID")

    def unknown(self):
        digest = "a" * 64
        return {"contract_version":"hepta.hia.agent-native.v1", "request_id":"hia_" + digest,
                "status":"unknown", "operation":{"host":"worker", "job_id":"original-job",
                "request_sha256":digest}, "error":{"code":"HIA_OPERATION_UNKNOWN",
                "phase":"runtime_observation", "retry_action":"observe_original"}}

    def test_caller_mutation_cannot_change_the_original_json_call(self):
        client = object.__new__(transport.MCPStdio)
        client.timeout = 1
        arguments = {"request_key":"same", "nested":{"value":7}}
        calls = []
        def rpc(method, params, *, deadline):
            calls.append(json.loads(json.dumps(params)))
            if len(calls) == 1:
                arguments["request_key"] = "changed-key"
                arguments["nested"]["value"] = 9
                return {"structuredContent":self.unknown()}
            return {"structuredContent":{"contract_version":"hepta.hia.agent-native.v1",
                    "status":"completed", "result":{"original":True}}}
        client.rpc = rpc
        self.assertEqual(client.call("hia_emit", arguments)["status"], "completed")
        self.assertEqual(calls, [{"name":"hia_emit", "arguments":{
            "request_key":"same", "nested":{"value":7}}}] * 2)

    def test_an_unbound_previous_pending_result_cannot_authorize_unknown_replay(self):
        client = object.__new__(transport.MCPStdio)
        client.timeout = 1
        replies = [{"contract_version":"hepta.hia.agent-native.v1", "status":"accepted"},
                   self.unknown()]
        calls = []
        def rpc(*args, **kwargs):
            calls.append((args, kwargs))
            return {"structuredContent":replies[len(calls)-1]}
        client.rpc = rpc
        self.assertEqual(client.call("hia_emit", {"request_key":"same"}), replies[-1])
        self.assertEqual(len(calls), 2)

    def test_unknown_observations_share_one_deadline(self):
        client = object.__new__(transport.MCPStdio)
        client.timeout = 0.13
        clock, deadlines = [0.0], []
        def rpc(method, params, *, deadline):
            deadlines.append(deadline)
            clock[0] += 0.01
            return {"structuredContent":self.unknown()}
        def sleep(seconds):
            clock[0] += seconds
        client.rpc = rpc
        with patch.object(transport, "time", SimpleNamespace(monotonic=lambda:clock[0], sleep=sleep)):
            result = client.call("hia_emit", {"request_key":"same"})
        self.assertEqual(result, self.unknown())
        self.assertEqual(deadlines, [0.13] * 3)
        self.assertAlmostEqual(clock[0], 0.13)

    def test_domain_decode_cannot_admit_a_late_completion_after_unknown(self):
        client = object.__new__(transport.MCPStdio)
        client.timeout = 1
        clock, calls = [0.0], []
        def rpc(method, params, *, deadline):
            calls.append(deadline)
            return {"structuredContent":self.unknown() if len(calls) == 1 else {
                "contract_version":"hepta.hia.agent-native.v1", "status":"completed"}}
        original = client._domain_result
        def decode(result):
            value = original(result)
            if value["status"] == "completed":
                clock[0] = 2.0
            return value
        def sleep(seconds):
            clock[0] += seconds
        client.rpc = rpc
        client._domain_result = decode
        with patch.object(transport, "time", SimpleNamespace(monotonic=lambda:clock[0], sleep=sleep)):
            result = client.call("hia_emit", {"request_key":"same"})
        self.assertEqual(result, self.unknown())
        self.assertEqual(calls, [1.0, 1.0])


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


class NativeArtifactReadTests(unittest.TestCase):
    """Apply the existing artifact byte contract to complete page sequences."""

    def reader(self, raw, pages):
        from tools.hia_agent_native_qualification import Session, QualificationFailure
        artifact = {"id": "artifact-read-control", "sha256": sha256(raw).hexdigest()}
        requests = []
        pending = iter(pages)

        def result(tool, arguments):
            self.assertEqual(tool, "hia_read")
            self.assertEqual(arguments["artifact"], artifact)
            self.assertEqual(arguments["catalog_sha256"], "a" * 64)
            requests.append(dict(arguments))
            return {"artifact": artifact, **next(pending)}

        session = object.__new__(Session)
        session.client = SimpleNamespace(result=result)
        session.catalog_sha256 = "a" * 64
        return session, artifact, requests, QualificationFailure

    def page(self, raw, cursor=None, *, encoding="base64"):
        return {"encoding": encoding,
                "content": (raw.decode("utf-8") if encoding == "utf8"
                            else base64.b64encode(raw).decode("ascii")),
                "next_cursor": cursor}

    def test_complete_utf8_binary_and_empty_artifacts_keep_exact_bytes(self):
        cases = [("汉字abc".encode(), ["汉".encode(), "字abc".encode()], "utf8"),
                 (bytes(range(256)), [bytes(range(97)), bytes(range(97, 256))], "base64"),
                 (b"", [b""], "utf8")]
        for raw, chunks, encoding in cases:
            with self.subTest(encoding=encoding, size=len(raw)):
                pages = [self.page(chunk, "original-page" if index + 1 < len(chunks) else None,
                                   encoding=encoding) for index, chunk in enumerate(chunks)]
                session, artifact, requests, _ = self.reader(raw, pages)
                self.assertEqual(session.read(artifact), raw)
                self.assertEqual(len(requests), len(pages))
                self.assertNotIn("cursor", requests[0])
                if len(pages) > 1:
                    self.assertEqual(requests[1]["cursor"], "original-page")
                self.assertTrue(all(item["max_bytes"] == 65536 for item in requests))

    def test_exact_eight_mib_bound_preserves_every_original_page(self):
        chunk = b"x" * 65536
        raw = chunk * 128
        pages = [self.page(chunk, str(index) if index < 127 else None)
                 for index in range(128)]
        session, artifact, requests, _ = self.reader(raw, pages)
        self.assertEqual(session.read(artifact), raw)
        self.assertEqual(len(requests), 128)

    def test_final_page_cannot_exceed_the_existing_total_byte_limit(self):
        chunk = b"x" * 65536
        raw = chunk * 128 + b"y"
        pages = [self.page(chunk, str(index)) for index in range(128)]
        pages.append(self.page(b"y"))
        session, artifact, requests, failure = self.reader(raw, pages)
        with self.assertRaisesRegex(failure, "declared maximum"):
            session.read(artifact)
        self.assertEqual(len(requests), 129)

    def test_each_page_keeps_the_requested_decoded_byte_bound(self):
        for encoding in ("utf8", "base64"):
            with self.subTest(encoding=encoding):
                exact = b"x" * 512
                session, artifact, requests, _ = self.reader(
                    exact, [self.page(exact, encoding=encoding)])
                self.assertEqual(session.read(artifact, max_bytes=512), exact)
                self.assertEqual(requests[0]["max_bytes"], 512)
                oversized = exact + b"y"
                session, artifact, requests, failure = self.reader(
                    oversized, [self.page(oversized, encoding=encoding)])
                with self.assertRaisesRegex(failure, "requested byte limit"):
                    session.read(artifact, max_bytes=512)
                self.assertEqual(len(requests), 1)

    def test_nonterminal_page_requires_bytes_and_a_fresh_cursor(self):
        for pages, message, expected_calls in (
                ([self.page(b"", "next")], "no byte progress", 1),
                ([self.page(b"a", "same"), self.page(b"b", "same")], "repeated", 2),
                ([self.page(b"a", 1)], "cursor", 1)):
            with self.subTest(message=message):
                session, artifact, requests, failure = self.reader(b"ab", pages)
                with self.assertRaisesRegex(failure, message):
                    session.read(artifact)
                self.assertEqual(len(requests), expected_calls)

    def test_invalid_requested_limit_does_not_start_an_artifact_read(self):
        for limit in (0, -1, 1, 511, 65537, True, 1.5, "65536"):
            with self.subTest(limit=limit):
                session, artifact, requests, failure = self.reader(b"", [])
                with self.assertRaisesRegex(failure, "byte limit"):
                    session.read(artifact, max_bytes=limit)
                self.assertEqual(requests, [])

    def test_completion_still_requires_original_identity_encoding_and_digest(self):
        pages = [
            {**self.page(b"a"), "artifact": {"id": "different", "sha256": "a" * 64}},
            {**self.page(b"a"), "encoding": "other"},
            {**self.page(b"a"), "content": "%%%"},
            {"encoding": "utf8", "content": "a"},
            self.page(b"b"),
        ]
        for page in pages:
            with self.subTest(page=page):
                session, artifact, requests, failure = self.reader(b"a", [page])
                with self.assertRaises(failure):
                    session.read(artifact)
                self.assertEqual(len(requests), 1)


if __name__ == "__main__":
    unittest.main()
