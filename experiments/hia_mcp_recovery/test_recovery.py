"""Public boundary tests. Optionally rerun the private evidence and in-memory substitution tests."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock


HERE = Path(__file__).resolve().parent
qualify = runpy.run_path(str(HERE / "qualify.py"))
review = qualify["review"]
require = review["require"]


class ReaderBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.backend = Mock()
        self.guard = qualify["ExistingOnly"](self.backend, "original")
        self.host = {"host": "loopback"}
        self.status = {**self.host, "job_id": "original"}
        self.read = {**self.status, "limit": 16384, "stdout_offset": 0, "stderr_offset": 0}

    def refused(self, name, arguments, method="tools/call"):
        with self.assertRaises(ValueError):
            self.guard.rpc(method, {"name": name, "arguments": arguments})
        self.backend.rpc.assert_not_called()
        self.assertEqual(self.guard.calls, [])

    def test_exact_read_methods(self):
        methods = [("process_list", self.host), ("process_status", self.status), ("process_read", self.read)]
        for name, arguments in methods:
            self.guard.rpc("tools/call", {"name": name, "arguments": arguments})
        self.assertEqual(self.guard.calls, [name for name, _ in methods])
        self.assertEqual(self.backend.rpc.call_count, 3)

    def test_cannot_issue_another_observation_or_launch(self):
        for tool in ("hia_describe", "hia_execute", "process_start", "process_cancel", "process_wait", "pty_start"):
            self.refused(tool, self.status)
        self.refused("process_status", self.status, method="tools/list")

    def test_cannot_read_another_host_or_job(self):
        self.refused("process_status", {**self.status, "job_id": "somebody_else"})
        self.refused("process_read", {**self.read, "job_id": "somebody_else"})
        self.refused("process_list", {"host": "other"})
        self.refused("process_list", {**self.host, "all": True})

    def test_cursor_and_limit(self):
        for field in ("stdout_offset", "stderr_offset"):
            for n in (-1, True, 1.5, 512 * 1024 + 1):
                self.refused("process_read", {**self.read, field: n})
        for n in (16384.0, 16385, 0):
            self.refused("process_read", {**self.read, "limit": n})

    def test_cannot_look_up_a_missing_job_or_mismatched_request(self):
        for name, value in (("other", "sha"), ("original", "another-sha")):
            with self.assertRaises(ValueError):
                review["lookup"]([("original", {"status": "unknown"}, {})], {}, "sha", name, value)

    def test_cannot_reclassify_completed_owner(self):
        with self.assertRaises(ValueError):
            review["lookup"]([("original", {"status": "completed"}, {})], {}, "sha", "original", "sha")

    def test_reject_ambiguous_or_errored_owner_frame(self):
        for result in ({"isError": True}, {"isError": False, "content": []},
                       {"isError": False, "content": [{"type": "text", "text": "{}"}] * 2}):
            with self.assertRaises(ValueError):
                review["owner_reply"]({"result": result})


def expect_refusal(function, *args, **kwargs):
    try:
        function(*args, **kwargs)
    except ValueError:
        return
    raise ValueError("altered evidence accepted")


def verify_private(parallel, directory, live):
    """Do not contact a controller or write to the supplied archive."""
    root = directory.resolve()
    summary = review["review_one"](parallel, root, live=live)
    report = json.loads((root / "report.json").read_bytes())
    profile = summary["profile_sha256"]
    rows, peer, request = review["correlate"](report, profile)
    selected = [row for row in rows if row[1]["status"] == "unknown"]
    require(selected, "this negative test requires a contended request")
    for job, response, _ in selected:
        result = review["review_one"](parallel, root, job=job, request=response["operation"]["request_sha256"],
                                      expected_report=summary["original_report_sha256"], include_result=True)
        require(result["original"]["original_job_sha256"] == review["digest"](job.encode())
                and result["original"]["controller_status"] == "unknown"
                and result["original"]["worker_status"] == "rejected"
                and result["peer_response"] == peer and result["original_changed"] is False
                and result["execution_authority"] is False, "private lookup returned a different owner")
    job, _, first = selected[0]
    expect_refusal(review["review_one"], parallel, root, job=job, request=request, expected_report="wrong")
    expect_refusal(review["lookup"], rows, peer, request, job, "another-request")
    expect_refusal(review["lookup"], rows, peer, request, "another-job", request)
    expect_refusal(review["correlate"], report, "another-profile")
    identity = report["installation"]
    original = next(r for r in report["rounds"] if r["label"] == "race-original")
    lane = first["lane"]
    for section, field, replacement in (
            ("status", "job_id", "different-owner"), ("status", "terminal_publication_confirmed", False),
            ("status", "output_durable", False), ("owner", "idempotency_key", "changed"),
            ("capture", "job_id", "changed"), ("worker", "tool", "hia_execute"),
            ("worker", "request_sha256", "changed"), ("worker", "profile_sha256", "changed")):
        item = deepcopy(first)
        item[section][field] = replacement
        expect_refusal(review["verify_original"], item, original["responses"][lane], identity, profile)
    for section, field, replacement in (
            ("error", "code", "HIA_WORKER_TERMINATED"), ("error", "retry_action", "retry"),
            ("operation", "job_id", "other-owner"), ("operation", "request_sha256", "other-request")):
        response = deepcopy(original["responses"][lane])
        response[section][field] = replacement
        expect_refusal(review["verify_original"], first, response, identity, profile)
    # Removing every completed peer must leave the original observation unresolved.
    sample = {"profile": report["profile"], "installation": identity,
              "receipts": deepcopy([x for x in report["receipts"] if x["key"] == "race"]),
              "rounds": deepcopy([x for x in report["rounds"] if x["label"].startswith("race-")])}
    sample["rounds"][2]["responses"][lane]["operation"]["job_id"] = "changed-after-restart"
    expect_refusal(review["correlate"], sample, profile)
    sample["rounds"][2]["responses"][lane] = deepcopy(original["responses"][lane])
    for i, (other_job, outcome, _) in enumerate(rows):
        if outcome["status"] != "completed":
            continue
        for entry in sample["receipts"]:
            if entry["lane"] == i:
                entry["worker"] = deepcopy(first["worker"])
        for stage in sample["rounds"]:
            response = deepcopy(original["responses"][lane])
            response["operation"]["job_id"] = other_job
            stage["responses"][i] = response
    with unittest.TestCase().assertRaisesRegex(ValueError, "no completed peer"):
        review["correlate"](sample, profile)
    require(summary == review["review_one"](parallel, root, live=live), "original evidence changed")
    print(json.dumps({"report": summary["original_report_sha256"], "private_lookup_matches": len(selected),
                      "rejected_substitutions": 18, "original_unchanged": True}, sort_keys=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--parallel", type=Path, default=HERE.parent / "hia_mcp_parallel")
    parser.add_argument("--live-evidence", action="store_true")
    parser.add_argument("runs", type=Path, nargs="*")
    args = parser.parse_args()
    if not unittest.main(argv=["boundary-tests"], exit=False).result.wasSuccessful():
        sys.exit(1)
    for path in args.runs:
        verify_private(args.parallel, path, args.live_evidence)
