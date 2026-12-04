"""Collect actual source-control outcomes and exact unchanged assertion scope."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


name = "tests/test_hia_cold_codec_loops.py"
before = (ROOT / "baseline" / name).read_bytes()
after = (ROOT / "profile-fixed" / name).read_bytes()
assert pin(before)["git_blob"] == "3d67cee897aeacb7dcc0f90d3f570ff6f84dd83d"
assert pin(after)["git_blob"] == "84a3e5d7cb41a148acfea934e9b39aa6168ed949"
assert before.count(b"bulk_document") == after.count(b"bulk_word_document") == 2
assert after.replace(b"bulk_word_document", b"bulk_document") == before
assert ast.dump(ast.parse(after.replace(b"bulk_word_document", b"bulk_document"))) == ast.dump(ast.parse(before))
old_class = next(node for node in ast.parse(before).body if isinstance(node, ast.ClassDef))
new_class = next(node for node in ast.parse(after).body if isinstance(node, ast.ClassDef))
assert len(old_class.body) == len(new_class.body) == 3
assert [ast.dump(node) for node in old_class.body[1:]] == [ast.dump(node) for node in new_class.body[1:]]
cases = []
for label, expected, count, elapsed in (
    ("original-f22-codec-three", "QUALIFICATION_FAILED", 3, "2.324"),
    ("profile-fixed-original-three", "OWNED_PROCESS_COMPLETED", 3, "4.952"),
    ("combined-candidate-original-23", "OWNED_PROCESS_COMPLETED", 23, "14.712"),
    ("candidate-source-author", "QUALIFICATION_FAILED", None, None),
    ("candidate-source-author-complete-inputs", "OWNED_PROCESS_COMPLETED", None, None),
):
    directory = ROOT / "evidence" / label
    result = json.loads((directory / "result.json").read_bytes())
    owner_raw = (directory / "owner.json").read_bytes()
    owner = json.loads(owner_raw)
    request_raw = (directory / "owner.json.request.json").read_bytes()
    request = json.loads(request_raw)
    assert result["request_sha256"] == hashlib.sha256(request_raw).hexdigest()
    assert result["receipt_sha256"] == hashlib.sha256(owner_raw).hexdigest()
    assert result == {**owner, "supervisor_returncode": 0 if expected == "OWNED_PROCESS_COMPLETED" else 1,
                       "receipt_sha256": hashlib.sha256(owner_raw).hexdigest()}
    assert result["status"] == expected and not result["timed_out"]
    assert request["qualification_seconds"] == result["qualification_seconds"] == 60
    assert request["cleanup_seconds"] == result["cleanup_seconds"] == 3
    assert request["deadline_ns"] - request["started_ns"] == 60_000_000_000
    cleanup = result["cleanup"]
    assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
    assert not cleanup["deadline_exceeded"] and cleanup["errors"] == [] and cleanup["remaining_direct_children"] == []
    assert 0 <= cleanup["elapsed_ns"] <= 3_000_000_000
    stream_raw = (directory / "stderr").read_bytes()
    stream = stream_raw.decode()
    tests = [{"method": m.group(1), "id": m.group(2), "outcome": m.group(3)}
             for m in re.finditer(r"^(test_\S+) \(([^\n]+)\) \.\.\. (ok|ERROR|FAIL)$", stream, re.M)]
    if count is not None:
        assert len(tests) == count and f"Ran {count} tests in {elapsed}s" in stream
        if expected == "OWNED_PROCESS_COMPLETED":
            assert all(row["outcome"] == "ok" for row in tests) and stream.endswith("OK\n")
        else:
            assert [row["method"] for row in tests if row["outcome"] == "ERROR"] == ["test_all_four_native_sources_are_reproducible"]
            assert "KeyError: 'word_store'" in stream
    cases.append({"label": label, "status": result["status"], "returncode": result["returncode"],
                  "qualification_seconds": 60, "cleanup_seconds": 3,
                  "cleanup_elapsed_ns": cleanup["elapsed_ns"], "tests": tests,
                  "reported_test_seconds": elapsed, "owner": pin(owner_raw), "request": pin(request_raw),
                  "stdout": pin((directory / "stdout").read_bytes()), "stderr": pin(stream_raw)})
original_author = (ROOT / "baseline/tools/generate_hia_cold_master_archive.py").read_bytes()
assert pin(original_author)["git_blob"] == "991a617a949744a648a3f1def9033f0aaf2f55ea"
assert b"bulk_word_document as document" in original_author and b"accelerate(text,bulk=True,word=True)" in original_author
graph = json.loads((ROOT / "fixture-authority.json").read_bytes())
initial = json.loads((ROOT / "fixture-authority-before-extra-inputs.json").read_bytes())
assert graph["complete"] and len(graph["required"]) == 350
assert initial["complete"] and len(initial["required"]) == 348
for row in graph["required"]:
    assert pin((ROOT / "baseline" / row["path"]).read_bytes()) == {key: row[key] for key in ("bytes", "sha256", "git_blob")}
archive_path = "examples/hia_bootstrap/cold_master_archive.hepta"
archive = (ROOT / "candidate" / archive_path).read_bytes()
assert len(archive) == 205820 and pin(archive)["sha256"] == "783c8a42b0be771dd642ff1ef19dd4db75d0f5bba2143348e3a409eeea28e727"
packer_path = "examples/hia_bootstrap/cold_master_archive_packer.hepta"
assert (ROOT / "candidate" / packer_path).read_bytes() == (ROOT / "baseline" / packer_path).read_bytes()
report = {"schema": "hepta.archive-original-codec-profile-repair.v1", "before": pin(before), "after": pin(after),
          "exact_two_identifier_replacements": True, "inverse_restores_whole_original_file": True,
          "other_two_original_methods_whole_AST_unchanged": True,
          "all_four_complete_checked_source_byte_equalities_retained": True,
          "original_author_profile": "bulk_word_document, bulk=True, word=True",
          "original_test_profile": "bulk_document", "repaired_test_profile": "bulk_word_document",
          "cases": cases, "initial_exact_F22_fixture_files": 348, "complete_authoring_fixture_files": 350,
          "fixture_scope": "Exact original Python dependencies plus four checked source files for the first two controls. The subsequent original archive main additionally consumes its original syscall .S and packer source; both exact originals were then materialized before the complete candidate run. This is a source fixture, not a complete Git checkout or native qualification.",
          "incomplete_fixture_failure_preserved": "The first local original archive main call reached as with its .S input absent; its actual failed owner and full stderr are retained. Adding the exact original .S and packer files made the unchanged call complete. No production source or original gate was changed for that fixture repair.",
          "local_candidate_archive": pin(archive), "matches_first_CI_generation_stdout_SHA": True,
          "original_packer_whole_bytes_unchanged": True,
          "native_prepare_retention_executed": False, "native_preseed_or_prepare_executed": False,
          "whole_cold_qualified": False, "whole_native_delivery_qualified": False,
          "installed_package_qualified": False}
(ROOT / "CONTROL_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
print(json.dumps({"report": pin((ROOT / "CONTROL_REPORT.json").read_bytes()),
                  "after_test": pin(after), "combined_23": "PASS 14.712s / 60", "original_baseline": "ERROR preserved"}, sort_keys=True))
