"""Retain the exact failed original authoring result without running artifacts."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent
READER = ROOT.parent / "archive-forward-authoring-readback/read_authoring_artifact.py"
spec = importlib.util.spec_from_file_location("artifact_data_reader", READER)
reader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(reader)
members = ROOT / "readback/members"


def data(name):
    return json.loads((members / name).read_bytes())


readback = json.loads((ROOT / "readback/readback.json").read_bytes())
assert readback["zip"]["sha256"] == "c9fde0e220f0fc5373f80f76e2cc0e86644a5f951f53770416071e6171c96a87"
assert readback["all_members_full_CRC_SHA_verified"] is True
assert readback["passed"] is False
report = data("report.json")
assert report["passed"] is False and report["base_commit"] == reader.BASE
assert report["author_script"]["git_blob"] == reader.AUTHOR
assert report["overlays"]["git_blob"] == reader.OVERLAYS
before_raw = (members / "source-before.json").read_bytes()
before = json.loads(before_raw)
assert reader.pin(before_raw) == report["source_before"]
assert len(before) == 8597 and reader.merkle(before) == reader.BASE_TREE
assert sum(row["bytes"] for row in before) == report["before_bytes"] == 563607201
expected = [("archive-source", "OWNED_PROCESS_COMPLETED", 0),
            ("archive-source-repeat", "OWNED_PROCESS_COMPLETED", 0),
            ("archive-source-controls", "QUALIFICATION_FAILED", 1)]
assert [(row["label"], row["result"]["status"], row["result"]["returncode"])
        for row in report["stages"]] == expected
owners = []
for stage in report["stages"]:
    label = stage["label"]
    assert data(label + ".stage.json") == stage
    owner_raw = (members / (label + ".owner.json")).read_bytes()
    owner = json.loads(owner_raw)
    request_raw = (members / (label + ".owner.json.request.json")).read_bytes()
    request = json.loads(request_raw)
    assert owner["request_sha256"] == hashlib.sha256(request_raw).hexdigest()
    assert owner["implementation_sha256"] == request["implementation_sha256"] == "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
    assert request["qualification_seconds"] == owner["qualification_seconds"] == 60
    assert request["cleanup_seconds"] == owner["cleanup_seconds"] == 3
    assert request["deadline_ns"] - request["started_ns"] == 60_000_000_000
    supervisor_code = 0 if owner["status"] == "OWNED_PROCESS_COMPLETED" else 1
    assert stage["result"] == {**owner, "receipt_sha256": hashlib.sha256(owner_raw).hexdigest(),
                                "supervisor_returncode": supervisor_code}
    assert owner["exit_observed_before_deadline"] and not owner["timed_out"] and not owner["event_overflow"]
    assert owner["qualification_started"] and owner["subreaper_enabled"] and not owner["interrupted_signals"]
    cleanup = owner["cleanup"]
    assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
    assert cleanup["remaining_direct_children"] == [] and cleanup["errors"] == []
    assert not cleanup["deadline_exceeded"] and 0 <= cleanup["elapsed_ns"] <= 3_000_000_000
    children = {(child["pid"], child["start_ticks"]) for child in owner["direct_and_adopted_children"]}
    reaped = [(event["pid"], event["start_ticks"]) for event in owner["events"] if event["kind"] == "owned_child_reaped"]
    assert len(reaped) == len(set(reaped)) and set(reaped) == children
    owners.append({"label": label, "status": owner["status"], "returncode": owner["returncode"],
                   "qualification_seconds": 60, "wrapper_elapsed_ns": stage["wrapper_elapsed_ns"],
                   "cleanup_elapsed_ns": cleanup["elapsed_ns"], "owner": reader.pin(owner_raw),
                   "request": reader.pin(request_raw), "all_observed_PID_starttime_identities_reaped": True})
stream_raw = (members / "archive-source-controls.stderr").read_bytes()
stream = stream_raw.decode()
tests = [{"method": match.group(1), "test_id": match.group(2), "outcome": match.group(3)}
         for match in re.finditer(r"^(test_\S+) \(([^\n]+)\) \.\.\. (ok|ERROR|FAIL)$", stream, re.M)]
assert len(tests) == 23
assert len([row for row in tests if "ArchiveForwardReadTests" in row["test_id"] and row["outcome"] == "ok"]) == 20
assert [row["method"] for row in tests if row["outcome"] == "ERROR"] == ["test_all_four_native_sources_are_reproducible"]
assert len([row for row in tests if "ColdCodecLoopScopeTests" in row["test_id"] and row["outcome"] == "ok"]) == 2
assert "KeyError: 'word_store'" in stream and "Ran 23 tests in 17.221s" in stream
assert not (members / "native-preseed.owner.json").exists() and not (members / "preparation").exists()
generation = (members / "archive-source.stdout").read_bytes()
assert generation == (members / "archive-source-repeat.stdout").read_bytes()
result = {"schema": "hepta.archive-forward.original-authoring-failure-readback.v1",
          "original_run_id": 47286672385, "original_job_id": 144884888651,
          "artifact_id": 15818042581, "original_head": "efc2370693243b548d707635326a4f7086e0d180",
          "original_conclusion": "failure", "original_failure_preserved": True,
          "all_captured_data_verified": True, "zip": readback["zip"],
          "members": readback["members"], "decoded_bytes": readback["decoded_bytes"],
          "source_before_tree": reader.merkle(before), "source_before_files": len(before),
          "source_before_bytes": sum(row["bytes"] for row in before),
          "author_report": reader.pin((members / "report.json").read_bytes()),
          "full_control_stream": reader.pin(stream_raw), "tests": tests, "owners": owners,
          "actual_first_failure": "Original codec reproducibility control calls bulk_document for archive.source(), which contains word_store; Builder.expr raises KeyError('word_store').",
          "new_archive_twenty_controls": "20 actual PASS in this original CI invocation",
          "original_codec_three_controls": "2 PASS, 1 ERROR; full three-control gate remains failed",
          "preseed_and_prepare": "NOT_RUN after original source-control failure",
          "archive_generation_stdout_twice_identical": reader.pin(generation),
          "root_review": reader.pin((ROOT / "root-source-review.json").read_bytes()),
          "success_reader_refusal_preserved": "Independent complete-artifact reader raised AssertionError on original passed=false after retaining all bytes; it did not upgrade the original result.",
          "artifact_execution": False, "native_execution_by_this_reader": False,
          "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
          "installed_package_qualified": False}
(ROOT / "failure-readback.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
print(json.dumps({"original_conclusion": result["original_conclusion"], "all_captured_data_verified": True,
                  "members": result["members"], "decoded_bytes": result["decoded_bytes"],
                  "source_before_tree": result["source_before_tree"],
                  "report": reader.pin((ROOT / "failure-readback.json").read_bytes())}, sort_keys=True))
