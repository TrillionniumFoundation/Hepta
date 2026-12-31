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


RESPONSE_ID_SERVER = r'''
import json,sys
mode, record = sys.argv[1:]
for line in sys.stdin:
    request = json.loads(line)
    if "id" not in request:
        continue
    with open(record, "a") as stream:
        stream.write(json.dumps(request) + "\n")
    if mode.startswith("boolean-"):
        bad = {"jsonrpc":"2.0", "id":True}
        if mode == "boolean-error":
            bad["error"] = {"code":-32603,"message":"unmatched boolean error"}
        else:
            bad["result"] = {"selected":"boolean"}
        print(json.dumps(bad), flush=True)
        if mode == "boolean-only":
            continue
    else:
        for other in (None, "1", False, 0, 1.25):
            print(json.dumps({"jsonrpc":"2.0", "id":other,
                              "result":{"selected":"unmatched"}}), flush=True)
    reply_id = float(request["id"]) if mode == "numeric-float" else request["id"]
    print(json.dumps({"jsonrpc":"2.0", "id":reply_id,
                      "result":{"selected":"numeric"}}), flush=True)
'''


class NativeResponseIdentityTests(unittest.TestCase):
    """Correlate actual wire responses using JSON types, not Python bool equality."""

    @contextmanager
    def fixture(self, mode):
        with tempfile.TemporaryDirectory(prefix="hia-response-identity-") as directory:
            record = Path(directory) / "requests.jsonl"
            yield [sys.executable, "-I", "-B", "-c", RESPONSE_ID_SERVER, mode, str(record)], record

    def assert_single_original_request(self, record):
        requests = [json.loads(line) for line in record.read_text().splitlines()]
        self.assertEqual(len(requests), 1, "response matching must not resend the original request")
        self.assertEqual(requests[0]["method"], "initialize")
        self.assertIs(type(requests[0]["id"]), int)
        self.assertEqual(requests[0]["id"], 1)

    def test_boolean_result_cannot_complete_numeric_request(self):
        events = []
        with self.fixture("boolean-result") as (command, record):
            with transport.MCPStdio(command, timeout=2, observer=events.append) as client:
                self.assertEqual(client.initialized, {"selected":"numeric"})
                self.assertEqual(len(client.protocol_records), 2)
                self.assertIs(client.protocol_records[0]["response"]["id"], True)
                self.assertIs(type(client.protocol_records[1]["response"]["id"]), int)
            self.assert_single_original_request(record)
        received = [event for event in events if event["event"] == "response_received"]
        self.assertEqual([event["response_id_matches"] for event in received], [False, True])

    def test_boolean_error_cannot_fail_numeric_request(self):
        with self.fixture("boolean-error") as (command, record):
            with transport.MCPStdio(command, timeout=2) as client:
                self.assertEqual(client.initialized, {"selected":"numeric"})
                self.assertEqual(len(client.protocol_records), 2)
            self.assert_single_original_request(record)

    def test_boolean_only_response_expires_original_request_without_resend(self):
        with self.fixture("boolean-only") as (command, record):
            with self.assertRaisesRegex(TimeoutError, "outcome is unknown"):
                with transport.MCPStdio(command, timeout=0.25):
                    pass
            self.assert_single_original_request(record)

    def test_numeric_float_keeps_json_number_compatibility(self):
        with self.fixture("numeric-float") as (command, record):
            with transport.MCPStdio(command, timeout=2) as client:
                self.assertEqual(client.initialized, {"selected":"numeric"})
                self.assertEqual(len(client.protocol_records), 6)
                self.assertIs(type(client.protocol_records[-1]["response"]["id"]), float)
            self.assert_single_original_request(record)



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


DIAGNOSTIC_SERVER = r'''
import json,os,sys
from hashlib import sha256
mode, record = sys.argv[1:3]
for line in sys.stdin:
    request = json.loads(line)
    if 'id' not in request:
        continue
    if request['method'] == 'initialize':
        value = {}
    else:
        with open(record, 'a') as stream:
            stream.write(json.dumps(request) + '\n')
        if mode == 'exit':
            sys.exit(0)
        if mode == 'half':
            os.write(1, b'{"jsonrpc":"2.0","id":2,"result":')
            sys.exit(0)
        envelope = {'contract_version':'hepta.hia.agent-native.v1',
            'request_id':'original-result', 'status':'completed',
            'result':{'password':'response-secret-never-journalled'}}
        if mode == 'unknown':
            raw = json.dumps(request['params'], sort_keys=True, separators=(',', ':'))
            digest = sha256(raw.encode()).hexdigest()
            envelope = {'contract_version':'hepta.hia.agent-native.v1',
                'request_id':'hia_' + digest, 'status':'unknown',
                'operation':{'host':'worker', 'job_id':'original-job', 'request_sha256':digest},
                'error':{'code':'HIA_OPERATION_UNKNOWN', 'phase':'runtime_observation',
                         'retry_action':'observe_original'}}
        value = {'structuredContent':envelope}
    print(json.dumps({'jsonrpc':'2.0', 'id':request['id'], 'result':value}), flush=True)
'''


class NativeDurableObservationTests(unittest.TestCase):
    """Synthetic original pipe owners; no native HIA or SSH qualification."""

    @contextmanager
    def observed_server(self, mode='complete', *, fail_event=None, timeout=0.2, diagnostics_enabled=True):
        with tempfile.TemporaryDirectory(prefix='hia-observation-control-') as temporary:
            root = Path(temporary)
            original = root / 'original-requests.jsonl'
            journal_type = getattr(transport, 'MCPDiagnosticJournal', None)
            # Baseline-only path: the durable-witness assertion must fail on
            # the old transport. Production never contains this fallback.
            journal = journal_type(root) if journal_type is not None and diagnostics_enabled else None
            def observe(event):
                journal(event)
                if event.get('rpc_id') == 2 and event['event'] == fail_event:
                    raise OSError('synthetic diagnostic sink failure')
            options = {'observer': observe} if journal is not None else {}
            client = transport.MCPStdio([sys.executable, '-I', '-B', '-c', DIAGNOSTIC_SERVER,
                                        mode, str(original)], timeout=2, **options)
            client.timeout = timeout
            try:
                yield client, root / 'transport-observations.jsonl', original, journal
            finally:
                if client.process.poll() is None:
                    client.process.kill()
                client.close()
                if journal is not None:
                    journal.close()

    @staticmethod
    def events(path):
        return [json.loads(line) for line in path.read_bytes().splitlines()] if path.exists() else []

    def test_live_sent_protocol_is_durable_before_controller_close(self):
        with self.observed_server('exit') as (client, path, original, journal):
            with self.assertRaisesRegex(transport.MCPTransportFailure, 'outcome is unknown'):
                client.rpc('tools/call', {'name':'hia_read', 'arguments':{'request_key':'original'}})
            rows = self.events(path)
            sent = [row for row in rows if row['event'] == 'request_written' and row.get('rpc_id') == 2]
            self.assertEqual(len(sent), 1, 'last original RPC has no durable send witness before close')
            self.assertEqual(sent[0]['written_bytes'], sent[0]['frame_bytes'])
            self.assertFalse(any(row['event'] == 'response_received' and row.get('rpc_id') == 2 for row in rows))
            self.assertEqual(len(original.read_text().splitlines()), 1)

    def test_partial_response_records_bytes_without_inventing_a_response(self):
        with self.observed_server('half') as (client, path, original, journal):
            with self.assertRaisesRegex(transport.MCPTransportFailure, 'outcome is unknown'):
                client.rpc('tools/call', {'name':'hia_read', 'arguments':{}})
            rows = [row for row in self.events(path) if row.get('rpc_id') == 2]
            self.assertTrue(any(row['event'] == 'response_read_progress' and row['chunk_bytes'] > 0 for row in rows))
            self.assertFalse(any(row['event'] == 'response_received' for row in rows))
            self.assertEqual(len(original.read_text().splitlines()), 1)

    def test_enabling_the_metadata_sink_adds_no_rpc_or_owner_operation(self):
        transcripts = []
        for enabled in (False, True):
            with self.subTest(enabled=enabled), self.observed_server(diagnostics_enabled=enabled) as (client, path, original, journal):
                arguments = {'request_key':'same-original', 'payload':{'value':7}}
                result = client.call('hia_emit', arguments)
                self.assertEqual(result['status'], 'completed')
                before = original.read_bytes()
                if enabled:
                    for _ in range(3):
                        journal({'event':'owner_observed', 'owner_reference': {
                            'host':'worker', 'job_id':'original-job', 'request_sha256':'a' * 64},
                            'owner_state':'unknown', 'terminal_publication_confirmed':False})
                self.assertEqual(original.read_bytes(), before)
                rows = [json.loads(line) for line in before.splitlines()]
                self.assertEqual(len(rows), 1)
                self.assertEqual(rows[0]['method'], 'tools/call')
                self.assertEqual(rows[0]['params'], {'name':'hia_emit', 'arguments':arguments})
                transcripts.append(rows)
        self.assertEqual(transcripts[0], transcripts[1])

    def test_received_protocol_is_bound_before_close_without_secret_bodies(self):
        arguments = {'password':'request-secret-never-journalled', 'request_key':'original'}
        with self.observed_server() as (client, path, original, journal):
            result = client.call('hia_emit', arguments)
            self.assertEqual(result['status'], 'completed')
            rows = self.events(path)
            sent = next(row for row in rows if row['event'] == 'request_written' and row.get('rpc_id') == 2)
            received = next(row for row in rows if row['event'] == 'response_received' and row.get('rpc_id') == 2)
            protocol = client.protocol_records[-1]
            self.assertEqual(sent['request_sha256'], sha256(transport.json_bytes(protocol['request']) + b'\n').hexdigest())
            self.assertEqual(received['response_sha256'], sha256(transport.json_bytes(protocol['response'])).hexdigest())
            self.assertTrue(received['response_id_matches'])
            self.assertEqual(received['domain_status'], 'completed')
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
            self.assertNotIn(b'never-journalled', path.read_bytes())
            self.assertNotIn(b'password', path.read_bytes())
            self.assertFalse(any('qualification_status' in row or 'terminal_publication_confirmed' in row for row in rows))

    def test_unknown_owner_observation_keeps_original_key_and_deadline(self):
        arguments = {'request_key':'same-original', 'payload':{'value':7}}
        with self.observed_server('unknown', timeout=0.13) as (client, path, original, journal):
            result = client.call('hia_emit', arguments)
            self.assertEqual(result['status'], 'unknown')
            calls = [json.loads(line) for line in original.read_text().splitlines()]
            self.assertGreaterEqual(len(calls), 1)
            self.assertTrue(all(row['params'] == {'name':'hia_emit', 'arguments':arguments} for row in calls))
            owners = [row for row in self.events(path) if row['event'] == 'response_received' and 'owner_reference' in row]
            self.assertTrue(owners)
            self.assertTrue(all(row['owner_reference'] == result['operation'] for row in owners))
            self.assertTrue(all(row['owner_envelope_identity_consistent'] is True for row in owners))
            self.assertTrue(all(row['domain_status'] == 'unknown' for row in owners))

    def test_envelope_consistency_does_not_claim_current_rpc_or_owner_binding(self):
        request = {'id':7, 'method':'tools/call', 'params':{'name':'hia_emit', 'arguments':{}}}
        envelope = {'contract_version':'hepta.hia.agent-native.v1',
            'request_id':'hia_' + 'b' * 64, 'status':'unknown',
            'operation':{'host':'other-worker', 'job_id':'other-job', 'request_sha256':'b' * 64}}
        response = {'id':999, 'result':{'structuredContent':envelope}}
        client = object.__new__(transport.MCPStdio)
        metadata = client._response_metadata(request, response)
        self.assertFalse(metadata['response_id_matches'])
        self.assertNotIn('owner_binding_checked', metadata)
        self.assertTrue(metadata['owner_envelope_identity_consistent'])
        self.assertNotIn('terminal_publication_confirmed', metadata)
        self.assertEqual(metadata['owner_reference'], envelope['operation'])
        envelope['request_id'] = 'hia_' + 'c' * 64
        self.assertFalse(client._response_metadata(request, response)['owner_envelope_identity_consistent'])
        for reply_id, expected in ((1, True), (True, False), (1.0, True), ('1', False), (None, False)):
            with self.subTest(response_id_type=type(reply_id).__name__):
                metadata = client._response_metadata({**request, 'id':1}, {'id':reply_id, 'result':{}})
                self.assertIs(metadata['response_id_matches'], expected)

    def test_sink_failure_after_send_or_receive_fences_without_resubmission(self):
        for phase in ('request_written', 'response_received'):
            with self.subTest(phase=phase), self.observed_server(fail_event=phase) as (client, path, original, journal):
                arguments = {'request_key':'same-original'}
                with self.assertRaisesRegex(transport.MCPTransportFailure, 'diagnostic sink failed'):
                    client.call('hia_emit', arguments)
                self.assertTrue(client.write_failed)
                self.assertTrue(client.process.stdin.closed)
                before = path.read_bytes()
                with self.assertRaisesRegex(transport.MCPTransportFailure, 'outcome is unknown'):
                    client.call('hia_emit', arguments)
                self.assertEqual(path.read_bytes(), before)
                calls = original.read_text().splitlines() if original.exists() else []
                self.assertLessEqual(len(calls), 1)
                if phase == 'response_received':
                    self.assertEqual(len(calls), 1)
                    self.assertEqual(client.protocol_records[-1]['response']['result']['structuredContent']['status'], 'completed')

    def test_partial_write_is_not_reported_as_a_complete_dispatch(self):
        with self.observed_server() as (client, path, original, journal):
            descriptor, actual, attempts = client.process.stdin.fileno(), os.write, []
            def partial(fd, raw):
                if fd != descriptor:
                    return actual(fd, raw)
                attempts.append(len(raw))
                if len(attempts) == 1:
                    return actual(fd, raw[:17])
                raise BrokenPipeError('synthetic original pipe failure')
            with patch.object(transport.os, 'write', side_effect=partial):
                with self.assertRaisesRegex(transport.MCPTransportFailure, 'outcome is unknown'):
                    client.rpc('tools/call', {'name':'hia_emit', 'arguments':{'payload':'x' * 32768}})
            rows = [row for row in self.events(path) if row.get('rpc_id') == 2]
            progress = [row for row in rows if row['event'] == 'request_write_progress']
            self.assertEqual([row['written_bytes'] for row in progress], [17])
            self.assertLess(17, progress[0]['frame_bytes'])
            self.assertFalse(any(row['event'] == 'request_written' for row in rows))
            self.assertTrue(client.write_failed)
            with self.assertRaises(transport.MCPTransportFailure):
                client.rpc('tools/call', {'name':'hia_emit', 'arguments':{'payload':'x' * 32768}})

    def test_sink_interrupt_fences_the_stream_without_swallowing_interrupt(self):
        with self.observed_server() as (client, path, original, journal):
            def interrupt(event):
                journal(event)
                if event['event'] == 'request_written' and event.get('rpc_id') == 2:
                    raise KeyboardInterrupt('synthetic stop')
            client.observer = interrupt
            with self.assertRaises(KeyboardInterrupt):
                client.rpc('tools/call', {'name':'hia_emit', 'arguments':{'request_key':'same'}})
            self.assertTrue(client.write_failed)
            self.assertTrue(client.process.stdin.closed)
            with self.assertRaises(transport.MCPTransportFailure):
                client.rpc('tools/call', {'name':'hia_emit', 'arguments':{'request_key':'same'}})

    def test_phase_preserves_sink_interrupt_and_original_stream_fence(self):
        for error_type in (KeyboardInterrupt, SystemExit):
            with self.subTest(error_type=error_type.__name__), self.observed_server() as (client, path, original, journal):
                interruption = error_type('synthetic interruption never journalled')
                def observe(event):
                    if event['event'] == 'request_written' and event.get('rpc_id') == 2:
                        with patch.object(transport.os, 'fsync', side_effect=interruption):
                            journal(event)
                    else:
                        journal(event)
                client.observer = observe
                with self.assertRaises(error_type) as raised:
                    with journal.phase('transport_call', tool='hia_emit'):
                        client.rpc('tools/call', {'name':'hia_emit', 'arguments':{'request_key':'same'}})
                self.assertIs(raised.exception, interruption)
                self.assertTrue(journal.failed)
                self.assertTrue(client.write_failed)
                self.assertTrue(client.process.stdin.closed)
                before = path.read_bytes()
                with self.assertRaises(transport.MCPTransportFailure):
                    client.rpc('tools/call', {'name':'hia_emit', 'arguments':{'request_key':'same'}})
                self.assertEqual(path.read_bytes(), before)
                self.assertFalse(any(row['event'] == 'phase_completed' for row in self.events(path)))
                calls = original.read_text().splitlines() if original.exists() else []
                self.assertLessEqual(len(calls), 1)

    def test_phase_keeps_original_error_when_its_secondary_marker_fails(self):
        for error_type in (KeyboardInterrupt, SystemExit, RuntimeError):
            with self.subTest(error_type=error_type.__name__), tempfile.TemporaryDirectory() as temporary:
                with transport.MCPDiagnosticJournal(Path(temporary)) as journal:
                    original = error_type('private original error never journalled')
                    actual, calls = os.fsync, []
                    def fail_second_sync(descriptor):
                        calls.append(descriptor)
                        if len(calls) == 2:
                            raise OSError('synthetic secondary sink failure')
                        return actual(descriptor)
                    with patch.object(transport.os, 'fsync', side_effect=fail_second_sync):
                        with self.assertRaises(error_type) as raised:
                            with journal.phase('source_check_before', tool='hia_read'):
                                raise original
                    self.assertIs(raised.exception, original)
                    self.assertTrue(journal.failed)
                    self.assertEqual(len(calls), 2)
                    self.assertEqual(journal.sequence, 1)
                    raw = (Path(temporary) / journal.name).read_bytes()
                    self.assertNotIn(b'private original error', raw)
                    self.assertFalse(any(row['event'] == 'phase_completed' for row in self.events(Path(temporary) / journal.name)))

    def test_creation_syncs_original_file_and_directory_before_events(self):
        with tempfile.TemporaryDirectory() as temporary:
            calls, actual = [], os.fsync
            def record_sync(descriptor):
                info = os.fstat(descriptor)
                calls.append(('directory' if transport.stat.S_ISDIR(info.st_mode) else 'file',
                              info.st_dev, info.st_ino))
                return actual(descriptor)
            with patch.object(transport.os, 'fsync', side_effect=record_sync):
                with transport.MCPDiagnosticJournal(Path(temporary)) as journal:
                    self.assertEqual([item[0] for item in calls], ['file', 'directory'])
                    self.assertEqual(calls[0][1:], (journal.file_identity.st_dev, journal.file_identity.st_ino))
                    self.assertEqual(calls[1][1:], (journal.directory_identity.st_dev, journal.directory_identity.st_ino))
                    self.assertEqual(journal.sequence, 0)
                    journal({'event':'phase_started', 'phase':'source_check_before'})
                    self.assertEqual([item[0] for item in calls], ['file', 'directory', 'file'])

    def test_creation_sync_failure_closes_original_fds_without_replacing_file(self):
        for fail_kind in ('file', 'directory'):
            with self.subTest(fail_kind=fail_kind), tempfile.TemporaryDirectory() as temporary:
                root, descriptors, actual = Path(temporary), [], os.fsync
                failure = OSError('synthetic creation sync failure')
                def fail_sync(descriptor):
                    descriptors.append(descriptor)
                    kind = 'directory' if transport.stat.S_ISDIR(os.fstat(descriptor).st_mode) else 'file'
                    if kind == fail_kind:
                        raise failure
                    return actual(descriptor)
                with patch.object(transport.os, 'fsync', side_effect=fail_sync):
                    with self.assertRaises(OSError) as raised:
                        transport.MCPDiagnosticJournal(root)
                self.assertIs(raised.exception, failure)
                for descriptor in descriptors:
                    with self.assertRaises(OSError):
                        os.fstat(descriptor)
                path = root / 'transport-observations.jsonl'
                self.assertEqual(path.read_bytes(), b'')
                with self.assertRaises(FileExistsError):
                    transport.MCPDiagnosticJournal(root)
                self.assertEqual(path.read_bytes(), b'')

    def test_creation_rechecks_original_inode_and_directory_after_sync(self):
        for mutation in ('file', 'directory'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                parent = Path(temporary)
                root = parent / 'private'
                root.mkdir(mode=0o700)
                actual = os.fsync
                def mutate_after_directory_sync(descriptor):
                    result = actual(descriptor)
                    if transport.stat.S_ISDIR(os.fstat(descriptor).st_mode):
                        if mutation == 'directory':
                            root.rename(parent / 'original-directory')
                            root.mkdir(mode=0o700)
                        else:
                            path = root / 'transport-observations.jsonl'
                            path.rename(root / 'original-file')
                            path.write_bytes(b'')
                            path.chmod(0o600)
                    return result
                with patch.object(transport.os, 'fsync', side_effect=mutate_after_directory_sync):
                    with self.assertRaises(OSError):
                        transport.MCPDiagnosticJournal(root)
                retained = ((parent / 'original-directory' / 'transport-observations.jsonl')
                            if mutation == 'directory' else root / 'original-file')
                self.assertEqual(retained.read_bytes(), b'')

    def test_partial_journal_io_failure_retains_tail_and_refuses_new_records(self):
        with tempfile.TemporaryDirectory() as temporary:
            with transport.MCPDiagnosticJournal(Path(temporary)) as journal:
                event = {'event':'phase_started', 'phase':'source_check_before'}
                journal(event)
                path, actual, attempts = Path(temporary) / journal.name, os.write, []
                prefix = path.read_bytes()
                def partial(fd, raw):
                    if fd != journal.fd:
                        return actual(fd, raw)
                    attempts.append(len(raw))
                    if len(attempts) == 1:
                        return actual(fd, raw[:13])
                    raise OSError('synthetic storage exhaustion')
                with patch.object(transport.os, 'write', side_effect=partial):
                    with self.assertRaises(OSError):
                        journal(event)
                self.assertTrue(journal.failed)
                retained = path.read_bytes()
                self.assertTrue(retained.startswith(prefix))
                self.assertEqual(len(retained) - len(prefix), 13)
                with self.assertRaises(OSError):
                    journal(event)
                self.assertEqual(path.read_bytes(), retained)

    def test_directory_file_identity_and_extent_are_not_rebound(self):
        for mutation in ('file', 'directory', 'hardlink', 'mode', 'extent', 'same-size-edit'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temporary:
                parent = Path(temporary)
                root = parent / 'private'
                root.mkdir(mode=0o700)
                with transport.MCPDiagnosticJournal(root) as journal:
                    event = {'event':'phase_started', 'phase':'source_check_before'}
                    journal(event)
                    path = root / journal.name
                    if mutation == 'file':
                        path.rename(root / 'original-retained')
                        path.write_bytes(b'')
                    elif mutation == 'directory':
                        root.rename(parent / 'original-directory')
                        root.mkdir(mode=0o700)
                    elif mutation == 'hardlink':
                        os.link(path, root / 'other-link')
                    elif mutation == 'mode':
                        path.chmod(0o644)
                    elif mutation == 'same-size-edit':
                        with path.open('r+b') as stream:
                            stream.write(b'!')
                    else:
                        with path.open('ab') as stream:
                            stream.write(b'outside-journal')
                    with self.assertRaises(OSError):
                        journal(event)
                    self.assertTrue(journal.failed)
                    if mutation == 'file':
                        self.assertEqual(path.read_bytes(), b'')
                    elif mutation == 'directory':
                        self.assertFalse(path.exists())

    def test_private_create_only_journal_refuses_unsafe_directory_or_existing_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            weak = root / 'weak'
            weak.mkdir(mode=0o755)
            weak.chmod(0o755)
            self.assertEqual(weak.stat().st_mode & 0o777, 0o755)
            with self.assertRaises(OSError):
                transport.MCPDiagnosticJournal(weak)
            private = root / 'private'
            private.mkdir(mode=0o700)
            link = root / 'link'
            link.symlink_to(private, target_is_directory=True)
            with self.assertRaises(ValueError):
                transport.MCPDiagnosticJournal(link)
            existing = private / 'transport-observations.jsonl'
            existing.write_bytes(b'original')
            with self.assertRaises(FileExistsError):
                transport.MCPDiagnosticJournal(private)
            self.assertEqual(existing.read_bytes(), b'original')

    def test_schema_bounds_refuse_credentials_and_untyped_owner_fields(self):
        bad = [
            {'event':'phase_started', 'phase':'source_check_before', 'message':'credential-value'},
            {'event':'session_opened', 'controller_pid':True},
            {'event':'owner_observed', 'owner_reference':None},
            {'event':'owner_observed', 'owner_reference':{'host':True, 'job_id':'id'}},
            {'event':'owner_observed', 'owner_reference':{'host':'host', 'job_id':[]}},
            {'event':'owner_observed', 'owner_reference':{'host':'h' * 129, 'job_id':'id'}},
            {'event':'owner_observed', 'owner_reference':{'host':'host', 'job_id':'id', 'password':'credential-value'}},
            {'event':'owner_observed', 'owner_reference':{'host':'host', 'job_id':'id', 'request_sha256':'no'}},
        ]
        for event in bad:
            with self.subTest(event=event), tempfile.TemporaryDirectory() as temporary:
                with transport.MCPDiagnosticJournal(Path(temporary)) as journal:
                    with self.assertRaises(ValueError):
                        journal(event)
                    self.assertTrue(journal.failed)
                    self.assertEqual((Path(temporary) / journal.name).read_bytes(), b'')
        for name in ('MAX_OBSERVATION_EVENT_BYTES', 'MAX_OBSERVATION_JOURNAL_BYTES'):
            with self.subTest(bound=name), tempfile.TemporaryDirectory() as temporary:
                with transport.MCPDiagnosticJournal(Path(temporary)) as journal:
                    with patch.object(transport, name, 1), self.assertRaises(OSError):
                        journal({'event':'session_opened', 'controller_pid':1})
                    self.assertEqual((Path(temporary) / journal.name).read_bytes(), b'')

    def test_harness_source_phases_distinguish_before_and_after_rpc_failures(self):
        observer_path = PATH.parents[1] / 'experiments/hia_compiler_modules_v9_worker/run_mcp_qualification.py'
        spec = importlib.util.spec_from_file_location('hia_observation_harness_control', observer_path)
        observer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(observer)
        for fail_at in (1, 2, None):
            with self.subTest(fail_at=fail_at), tempfile.TemporaryDirectory() as temporary:
                checks, calls = [], []
                response = {'status':'completed'}
                def check():
                    checks.append('source')
                    if len(checks) == fail_at:
                        raise KeyboardInterrupt('credential-value-never-journalled')
                def call(tool, arguments):
                    calls.append((tool, arguments))
                    return response
                with transport.MCPDiagnosticJournal(Path(temporary)) as journal:
                    if fail_at is None:
                        self.assertIs(observer.observed_source_call(journal, 'hia_read', {'value':7}, check, call), response)
                    else:
                        with self.assertRaises(KeyboardInterrupt):
                            observer.observed_source_call(journal, 'hia_read', {'value':7}, check, call)
                    raw = (Path(temporary) / journal.name).read_bytes()
                    rows = [json.loads(line) for line in raw.splitlines()]
                    completed = [row['phase'] for row in rows if row['event'] == 'phase_completed']
                    self.assertNotIn(b'credential-value', raw)
                    self.assertEqual(len(calls), 0 if fail_at == 1 else 1)
                    self.assertEqual(completed, [] if fail_at == 1 else
                        ['source_check_before', 'transport_call'] if fail_at == 2 else
                        ['source_check_before', 'transport_call', 'source_check_after'])
                    self.assertEqual(len(checks), 1 if fail_at == 1 else 2)


if __name__ == "__main__":
    unittest.main()
