"""Exercise loss of an existing accepted handle after a real stdio pipe break.

This uses a small JSON-RPC fixture, not HIA native execution. Fixture cleanup
does not undo its recorded accepted event, and the client must not claim it did.
"""
from pathlib import Path
from hashlib import sha256
import importlib.util
import json
import subprocess
import sys
import tempfile
import time


SERVER = r'''
import json, os, sys, time
for line in sys.stdin.buffer:
    request = json.loads(line)
    if "id" not in request:
        continue
    if request["method"] == "initialize":
        result = {}
    else:
        with open(sys.argv[1], "a") as record:
            record.write(json.dumps(request, sort_keys=True) + "\n")
        value = {"contract_version": "hepta.hia.agent-native.v1",
                 "status": "accepted",
                 "operation": {"host": "fixture", "job_id": "original-job"}}
        result = {"structuredContent": value}
        os.close(0)
    print(json.dumps({"jsonrpc": "2.0", "id": request["id"], "result": result}), flush=True)
    if request["method"] != "initialize":
        time.sleep(10)
        break
'''


def probe(subject_path):
    spec = importlib.util.spec_from_file_location("transport_review_subject", subject_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    arguments = {"request_key": "original-request-key", "payload": "unchanged"}
    with tempfile.TemporaryDirectory() as directory:
        record = Path(directory) / "accepted-events.jsonl"
        client = module.MCPStdio([sys.executable, "-I", "-B", "-c", SERVER, str(record)],
                                 timeout=2)
        client.timeout = 0.2
        started = time.monotonic()
        try:
            try:
                result = {"returned": client.call("hia_emit", arguments)}
            except Exception as exc:
                result = {"exception": type(exc).__name__, "message": str(exc)}
            elapsed = time.monotonic() - started
            fenced = client.process.stdin.closed
            try:
                reused = {"returned": client.rpc("tools/list", {})}
            except Exception as exc:
                reused = {"exception": type(exc).__name__, "message": str(exc)}
        finally:
            # Terminate only this fixture. The recorded accepted event remains;
            # process cleanup is not evidence that an accepted effect vanished.
            if client.process.poll() is None:
                client.process.kill()
            client.close()
        events = [json.loads(line) for line in record.read_text().splitlines()]
        expected = {"contract_version": "hepta.hia.agent-native.v1", "status": "accepted",
                    "operation": {"host": "fixture", "job_id": "original-job"}}
        passed = (result == {"returned": expected} and fenced
                  and "exception" in reused and len(events) == 1
                  and events[0]["params"] == {"name": "hia_emit", "arguments": arguments})
        return {"schema": "hepta.hia.audit.accepted-pipe-break.v1",
                "scope": "Real stdio JSON-RPC fixture; not HIA native execution.",
                "subject_sha256": sha256(Path(subject_path).read_bytes()).hexdigest(),
                "passed": passed, "result": result, "stdin_closed_after_failure": fenced,
                "elapsed_seconds": elapsed, "operation_timeout_seconds": client.timeout,
                "reuse_result": reused, "recorded_events_after_fixture_cleanup": events,
                "fixture_process_reaped": client.process.poll() is not None,
                "cleanup_proves_operation_revoked": False}


if __name__ == "__main__":
    subject, output = map(Path, sys.argv[1:])
    observed = probe(subject)
    output.write_text(json.dumps(observed, indent=2, sort_keys=True) + "\n")
    print(json.dumps(observed, sort_keys=True))
