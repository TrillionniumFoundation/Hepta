"""Independently decode every original Source33 artifact member and receipt.

Only archive data, JSON, and source declarations are read. No product or archived
executable is run. The original failed gate is preserved as failed.
"""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import time
import zipfile

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "raw"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def source_tree(rows):
    root = {}
    for name, row in rows.items():
        parts = PurePosixPath(name).parts
        assert parts and not PurePosixPath(name).is_absolute() and ".." not in parts
        assert re.fullmatch(r"[0-9a-f]{40}", row["git_blob"])
        assert row["mode"] in ("100644", "100755", "120000")
        node = root
        for part in parts[:-1]:
            node = node.setdefault(part, {})
        assert parts[-1] not in node
        node[parts[-1]] = (row["mode"], row["git_blob"])
    def encode(node):
        entries = []
        for name, value in node.items():
            if isinstance(value, dict):
                entries.append((name + "/", "40000", name, encode(value)))
            else:
                entries.append((name, value[0], name, value[1]))
        body = b"".join(mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(sha)
                        for _, mode, name, sha in sorted(entries, key=lambda entry: entry[0].encode()))
        return hashlib.sha1(b"tree " + str(len(body)).encode() + b"\0" + body).hexdigest()
    return encode(root)


def api(name):
    response = json.loads((ROOT / "api" / name).read_bytes())
    assert not response.get("isError", False)
    obj = response["structuredContent"]
    return json.loads(obj["content"]) if isinstance(obj.get("content"), str) else obj


def main():
    start = time.monotonic_ns()
    archive = (ROOT / "original.zip").read_bytes()
    assert len(archive) == 2944781
    assert hashlib.sha256(archive).hexdigest() == "893bade5daf77e8567b58b86519f5382edb610f2dc85db18ae34ad16fd283f8d"
    prior = json.loads((ROOT / "full-raw-readback.json").read_bytes())
    expected = {row["path"]: row for row in prior["members"]}
    checked = {}
    with zipfile.ZipFile(ROOT / "original.zip") as container:
        for item in container.infolist():
            path = PurePosixPath(item.filename)
            assert not path.is_absolute() and ".." not in path.parts and "\\" not in item.filename
            assert item.filename not in checked and not item.is_dir() and not item.flag_bits & 1
            raw = container.read(item)
            assert raw == (RAW / path).read_bytes()
            p = pin(raw)
            assert all(p[k] == expected[item.filename][k] for k in p)
            assert item.file_size == len(raw) and expected[item.filename]["crc32"] == "%08x" % item.CRC
            checked[item.filename] = p
    assert checked.keys() == expected.keys() and len(checked) == 14
    assert sum(row["bytes"] for row in checked.values()) == 13351552
    artifact, = [row for row in api("artifacts.json")["artifacts"] if row["id"] == 15855885104]
    assert artifact["size_in_bytes"] == len(archive) and artifact["digest"] == "sha256:" + pin(archive)["sha256"]
    assert artifact["workflow_run"]["id"] == 47348539922
    assert artifact["workflow_run"]["head_sha"] == "3e09c2e943706e049a8bfdc65a85aaa705ce9e6b"
    source_commit = api("source_commit.json")
    assert source_commit["sha"] == artifact["workflow_run"]["head_sha"]
    job, = [j for j in api("jobs.json")["jobs"] if j["id"] == 145094544439]
    steps = {step["number"]: step for step in job["steps"]}
    assert steps[33]["conclusion"] == "failure" and steps[34]["conclusion"] == "success"
    assert job["status"] == "in_progress" and job["conclusion"] is None
    # This API observation predates the terminal outcome of the overall Source job.
    report = json.loads((RAW / "report.json").read_bytes())
    physical = json.loads((RAW / "physical-before.json").read_bytes())
    assert len(physical) == 8602 and sum(row["bytes"] for row in physical.values()) == 563875787
    assert (RAW / "physical-before.json").read_bytes() == (RAW / "physical-after.json").read_bytes()
    assert (RAW / "reviewed-before.json").read_bytes() == (RAW / "reviewed-after.json").read_bytes()
    tree_sha = source_tree(physical)
    assert tree_sha == source_commit["tree"]["sha"] == report["physical_git"]["tree"] == "a1e9a0546f6a5a4c5932a4d1535f991f50087266"
    assert report["physical_git"]["head"] == source_commit["sha"]
    assert report["status"] == "HOLD" and not report["reviewed_reference_controls_passed"]
    assert report["current_proof_controls_passed"]
    outcomes = []
    for label, count, failures, code in (("original-reference", 977, 1, 1), ("physical-current-proof", 24, 0, 0)):
        command = json.loads((RAW / (label + ".command.json")).read_bytes())
        suite = json.loads((RAW / (label + ".suite.json")).read_bytes())
        assert command["suite"] == suite
        assert command["suite_receipt"] == {k: checked[label + ".suite.json"][k] for k in ("bytes", "sha256")}
        assert suite["nonce"] == command["nonce"] and command["label"] == label
        assert command["returncode"] == suite["original_exit_code"] == code
        assert not command["timed_out"] and command["error"] is None
        assert command["owned_child_reaped"] and command["owned_group_absent"] and command["cleanup_seconds"] == 3
        for stream in ("stdout", "stderr"):
            assert command[stream] == {k: checked[label + "." + stream][k] for k in ("bytes", "sha256")}
        observation, = suite["observations"]
        assert observation["actual_test_ids"] == observation["planned_test_ids"]
        assert observation["tests_run"] == len(observation["actual_test_ids"]) == count
        assert observation["failures"] == failures and observation["errors"] == observation["skipped"] == 0
        assert observation["expected_failures"] == observation["unexpected_successes"] == 0
        assert suite["passed"] == command["passed"] == (code == 0)
        assert suite["runner_not_replaced_by_suite"] and suite["runner_restored"]
        outcomes.append({"label": label, "tests_run": count, "failures": failures,
                         "exit_code": code, "elapsed_seconds": command["elapsed_seconds"],
                         "cleanup_seconds": 3, "owned_child_reaped": True, "owned_group_absent": True})
    original_stderr = (RAW / "original-reference.stderr").read_text()
    assert original_stderr.count("\nFAIL:") == 1
    assert "test_sdist_manifest_explicitly_preserves_every_agent_resource" in original_stderr
    assert "Items in the second set but not the first:\n'\u0074ools/hia_core_static_policy.py'" in original_stderr
    result = {
        "schema": "hepta.f26.original-source33.independent-full-read.v1",
        "source_commit": source_commit["sha"], "source_tree_from_full_inventory": tree_sha,
        "artifact_id": artifact["id"], "container": pin(archive), "members": checked,
        "member_count": 14, "decoded_bytes": 13351552, "complete_raw_read_and_crc_verified": True,
        "source_inventory_entries": 8602, "source_inventory_bytes": 563875787,
        "all_physical_source_file_bytes_reread_by_this_reader": False,
        "physical_inventory_full_before_after_equal": True, "reviewed_inventory_full_before_after_equal": True,
        "original_outcomes": outcomes, "original_gate_failure_preserved": True,
        "original_only_failure": "missing explicit MANIFEST.in declaration for tools/hia_core_static_policy.py",
        "source_job_terminal_at_api_capture": False,
        "candidate_source_tests_executed": False, "whole_native_stack_qualified": False,
        "elapsed_ns": time.monotonic_ns() - start,
    }
    (ROOT / "independent-readback.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
    print(json.dumps({k: v for k, v in result.items() if k != "members"}, sort_keys=True))


if __name__ == "__main__":
    main()
