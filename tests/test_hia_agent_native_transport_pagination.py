"""Bound discovery across real MCP pagination and hostile catalog responses."""
import importlib.util
from pathlib import Path
import sys
import json
import tempfile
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
            result["nextCursor"] = "next" if mode == "repeated" else str(count)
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
                     {"tools":[], "nextCursor":3}, {"tools":[], "nextCursor":""},
                     {"tools":[{"name":"same"},{"name":"same"}]}):
            with self.subTest(page=page), self.assertRaises(transport.QualificationFailure):
                self.client([page]).list_tools()
        with self.assertRaisesRegex(transport.QualificationFailure, "tool name"):
            self.client([{"tools":[{"name":"same"}],"nextCursor":"one"},
                         {"tools":[{"name":"same"}]}]).list_tools()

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


if __name__ == "__main__":
    unittest.main()

