"""Original-owner observation never creates a new business request or deadline."""
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools.hia_agent_native_transport import (
    MCPStdio, MCPTransportFailure, QualificationFailure, json_bytes)


def unknown(*, host="loopback", job="owned-original-1", digest="a" * 64):
    return {"contract_version": "hepta.hia.agent-native.v1", "status": "unknown",
            "request_id": "hia_" + digest,
            "operation": {"host": host, "job_id": job, "report_artifact": None,
                          "request_sha256": digest},
            "error": {"code": "HIA_OPERATION_UNKNOWN", "phase": "runtime_observation",
                      "retry_action": "observe_original", "details_artifact": None,
                      "message": "Observe this same original request."}}


COMPLETED = {"contract_version": "hepta.hia.agent-native.v1", "status": "completed",
             "request_id": "original-domain-receipt", "result": {"value": 7}}
ARGUMENTS = {"request_key": "campaign/requests/1/call", "source": {"text": "original"}}


class Clock:
    def __init__(self):
        self.value = 10.0

    def monotonic(self):
        return self.value

    def monotonic_ns(self):
        return int(self.value * 1_000_000_000)

    def sleep(self, seconds):
        self.value += seconds


class OriginalOwnerObservationTests(unittest.TestCase):
    def client(self, replies, *, clock=None, elapsed=0.1, on_request=None):
        client = object.__new__(MCPStdio)
        client.timeout = 1.0
        client.protocol_records = []
        client.observation_records = []
        requests = []
        iterator = iter(replies)

        def rpc(method, params, *, deadline=None):
            requests.append((method, deepcopy(params), deadline))
            if on_request:
                on_request(params)
            if clock:
                clock.value += elapsed
                if clock.value >= deadline:
                    raise TimeoutError("original observation deadline expired")
            value = next(iterator)
            if isinstance(value, BaseException):
                raise value
            return {"structuredContent": value}

        client.rpc = rpc
        return client, requests

    def test_completed_observation_keeps_tool_body_key_owner_and_cost(self):
        clock = Clock()
        client, requests = self.client([unknown(), COMPLETED], clock=clock)
        with patch("tools.hia_agent_native_transport.time", clock):
            result = client.call("hia_artifact", ARGUMENTS)
        self.assertEqual(result, COMPLETED)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0], requests[1])
        self.assertEqual(requests[0][1],
                         {"name": "hia_artifact", "arguments": ARGUMENTS})
        self.assertEqual([x["phase"] for x in client.observation_records],
                         ["request", "observe_original"])
        self.assertEqual({x["deadline_monotonic_ns"]
                          for x in client.observation_records}, {"11000000000"})
        self.assertTrue(all(int(x["wall_ns"]) > 0 for x in client.observation_records))
        self.assertGreater(int(client.observation_records[0]["observation_wait_ns"]), 0)

    def test_elapsed_deadline_returns_original_unknown_without_restarting(self):
        clock = Clock()
        original = unknown()
        client, requests = self.client([original] * 5, clock=clock, elapsed=0.4)
        with patch("tools.hia_agent_native_transport.time", clock):
            result = client.call("hia_artifact", ARGUMENTS)
        self.assertEqual(result, original)
        self.assertEqual(len(requests), 3)
        self.assertEqual({row[2] for row in requests}, {11.0})
        self.assertEqual({json_bytes(row[1]) for row in requests},
                         {json_bytes({"name": "hia_artifact", "arguments": ARGUMENTS})})
        self.assertEqual(client.observation_records[-1]["error_type"], "TimeoutError")

    def test_other_unknown_errors_and_malformed_handles_are_not_polled(self):
        controls = []
        for field, value in [("code", "HIA_REQUEST_UNKNOWN"),
                             ("code", "HIA_WORKER_TERMINATED"),
                             ("code", "HIA_REPORT_INVALID"),
                             ("phase", "domain"),
                             ("retry_action", "retry_new_request")]:
            value_ = unknown()
            value_["error"][field] = value
            controls.append(value_)
        for mutation in [lambda r: r["operation"].update(job_id=""),
                         lambda r: r["operation"].update(request_sha256="bad"),
                         lambda r: r.update(request_id="different"),
                         lambda r: r.update(extra=True),
                         lambda r: r["operation"].update(report_artifact={})]:
            value_ = unknown()
            mutation(value_)
            controls.append(value_)
        for result in controls:
            with self.subTest(result=result):
                client, requests = self.client([result])
                self.assertEqual(client.call("hia_artifact", ARGUMENTS), result)
                self.assertEqual(len(requests), 1)
        client, requests = self.client([unknown()])
        self.assertEqual(client.call("hia_describe", {}), unknown())
        self.assertEqual(len(requests), 1)

    def test_changed_owner_host_job_or_request_digest_stops_observation(self):
        for changed in [unknown(host="other"), unknown(job="replacement"),
                        unknown(digest="b" * 64)]:
            with self.subTest(changed=changed):
                clock = Clock()
                client, requests = self.client([unknown(), changed], clock=clock)
                with patch("tools.hia_agent_native_transport.time", clock):
                    with self.assertRaisesRegex(QualificationFailure, "owner changed"):
                        client.call("hia_artifact", ARGUMENTS)
                self.assertEqual(len(requests), 2)
                self.assertEqual(requests[0][1], requests[1][1])

    def test_observation_disconnect_keeps_original_handle_without_relaunch(self):
        clock = Clock()
        original = unknown()
        client, requests = self.client(
            [original, MCPTransportFailure("observation disconnected")], clock=clock)
        with patch("tools.hia_agent_native_transport.time", clock):
            self.assertEqual(client.call("hia_artifact", ARGUMENTS), original)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0][1], requests[1][1])

    def test_rpc_mutation_cannot_change_the_frozen_body_or_caller_input(self):
        clock = Clock()
        arguments = deepcopy(ARGUMENTS)
        client, requests = self.client(
            [unknown(), COMPLETED], clock=clock,
            on_request=lambda params: params["arguments"]["source"].update(text="changed"))
        with patch("tools.hia_agent_native_transport.time", clock):
            self.assertEqual(client.call("hia_artifact", arguments), COMPLETED)
        self.assertEqual(arguments, ARGUMENTS)
        self.assertEqual(requests[0][1], requests[1][1])

    def test_preexisting_accepted_observation_keeps_one_deadline(self):
        clock = Clock()
        accepted = unknown()
        accepted["status"] = "accepted"
        del accepted["error"]
        client, requests = self.client([accepted, COMPLETED], clock=clock)
        with patch("tools.hia_agent_native_transport.time", clock):
            self.assertEqual(client.call("hia_artifact", ARGUMENTS), COMPLETED)
        self.assertEqual(len(requests), 2)
        self.assertEqual(requests[0], requests[1])

    def test_actual_stdio_fixture_allocates_only_one_original_owner(self):
        server = r"""
import json, pathlib, sys
owners = {}
requests = []
for line in sys.stdin:
    request = json.loads(line)
    if request.get('method') == 'notifications/initialized':
        continue
    if request['method'] == 'initialize':
        result = {}
    else:
        body = request['params']
        key = (body['name'], body['arguments']['request_key'])
        encoded = json.dumps(body, sort_keys=True, separators=(',', ':'))
        requests.append(encoded)
        if key not in owners:
            owners[key] = encoded
            response = json.loads(sys.argv[2])
        else:
            assert owners[key] == encoded
            response = json.loads(sys.argv[3])
        result = {'structuredContent': response}
        pathlib.Path(sys.argv[1]).write_text(json.dumps({
            'owner_count': len(owners), 'requests': requests}))
    print(json.dumps({'jsonrpc': '2.0', 'id': request['id'], 'result': result}), flush=True)
"""
        with tempfile.TemporaryDirectory(prefix="hia-owner-observe-") as directory:
            path = Path(directory) / "original.json"
            with MCPStdio([sys.executable, "-I", "-B", "-u", "-c", server,
                           str(path), json.dumps(unknown()), json.dumps(COMPLETED)],
                          timeout=3) as client:
                self.assertEqual(client.call("hia_artifact", ARGUMENTS), COMPLETED)
                self.assertEqual(len(client.observation_records), 2)
            result = json.loads(path.read_bytes())
        self.assertEqual(result["owner_count"], 1)
        self.assertEqual(len(result["requests"]), 2)
        self.assertEqual(result["requests"][0], result["requests"][1])


if __name__ == "__main__":
    unittest.main()
