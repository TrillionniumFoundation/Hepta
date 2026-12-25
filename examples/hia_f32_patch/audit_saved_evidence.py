"""Inspect retained F32 patch evidence without loading a native library or model."""
import argparse
import base64
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sqlite3
import struct


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def read(path):
    raw = path.read_bytes()
    return raw, json.loads(raw)


def checked(path, identity):
    raw = path.read_bytes()
    assert pin(raw) == identity, "identity mismatch: " + path.name
    return raw


def words(raw):
    assert len(raw) % 4 == 0
    return struct.unpack("<" + "I" * (len(raw) // 4), raw)


def finite(word):
    return word & 0x7f800000 != 0x7f800000


def patch_records(raw, count):
    assert raw[:4] == b"P321" and len(raw) >= 12
    n, width = struct.unpack("<II", raw[4:12])
    assert width == count and 1 <= width <= 4096 and 0 <= n <= width
    assert len(raw) == 12 + 12 * n
    records = [struct.unpack_from("<III", raw, 12 + 12 * i) for i in range(n)]
    assert [r[0] for r in records] == sorted(set(r[0] for r in records))
    assert all(i < width and finite(new) for i, old, new in records)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("study-root", "compiler-root", "checkpoint-copy", "evidence-root", "logs-root", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    study, evidence = args.study_root, args.evidence_root
    protocol_raw, p = read(study / "PROTOCOL.json")
    fixture_raw, fixture = read(study / "SYNTHETIC_FIXTURE.json")
    result_raw, result = read(evidence / "RESULT.json")
    terminal_raw, terminal = read(args.logs_root / "TERMINAL.json")
    command_raw, command = read(args.logs_root / "COMMAND.json")
    _, stdout = read(args.logs_root / "stdout.log")
    assert terminal["exit_code"] == 0 and result["status"] == stdout["status"] == "passed"
    assert (args.logs_root / "stderr.log").read_bytes() == b""
    assert p["frozen_utc"] < command["start_utc"] < terminal["end_utc"]
    assert terminal["wall_seconds"] >= result["wall_seconds"] > 0
    assert result["protocol"] == pin(protocol_raw)
    for name, identity in p["local_files"].items():
        checked(study / name, identity)
    for name, identity in p["installation_source"].items():
        checked(args.compiler_root / name, identity)
    original = checked(args.checkpoint_copy, p["checkpoint"])
    assert result["checkpoint"] == result["whole_checkpoint_rollback"] == pin(original)
    data_offset = 8 + struct.unpack_from("<Q", original)[0]
    header_raw, payload = original[:data_offset], original[data_offset:]
    header = json.loads(header_raw[8:])
    descriptors = {k: v for k, v in header.items() if k != "__metadata__"}
    assert len(descriptors) == 6 and len(payload) == 9516 and data_offset == 472
    offset = 0
    for name, spec in sorted(descriptors.items(), key=lambda kv: kv[1]["data_offsets"][0]):
        assert spec["dtype"] == "F32" and spec["data_offsets"][0] == offset
        offset += math.prod(spec["shape"]) * 4
        assert spec["data_offsets"][1] == offset
    assert offset == len(payload) and all(map(finite, words(payload)))
    assert result["header"] == pin(header_raw) and result["payload"] == pin(payload)
    site = descriptors["model.act_head.2.B"]
    assert site["shape"] == [2, 1]
    support = list(range(site["data_offsets"][0] // 4, site["data_offsets"][1] // 4))
    assert len(support) == 2
    binding_raw, binding = read(evidence / "ADAPTER_BINDING.private.json")
    assert binding["checkpoint"] == pin(original) and binding["header"] == pin(header_raw)
    assert binding["data_offset"] == data_offset and binding["indices"] == support
    assert binding["site"] == "model.act_head.2.B" and binding["model_quality_claim"] is False
    stage_patch = (evidence / "stage.patch.bin").read_bytes()
    inverse_patch = (evidence / "inverse.patch.bin").read_bytes()
    records, inverse = patch_records(stage_patch, 2379), patch_records(inverse_patch, 2379)
    assert records == [tuple(v) for v in binding["records"]]
    assert inverse == [tuple(v) for v in binding["inverse"]] == [(i, new, old) for i, old, new in records]
    assert [i for i, old, new in records] == support
    assert all(old == words(payload)[i] and old & 0x7fffffff and new == 0 for i, old, new in records)
    staged = (evidence / "adapter.staged.safetensors").read_bytes()
    restored = (evidence / "adapter.restored.safetensors").read_bytes()
    assert len(staged) == len(restored) == len(original) == 9988
    assert staged[:data_offset] == restored[:data_offset] == header_raw and restored == original
    staged_payload = staged[data_offset:]
    assert all(map(finite, words(staged_payload)))
    assert [i for i, (a, b) in enumerate(zip(words(payload), words(staged_payload))) if a != b] == support
    assert all(words(staged_payload)[i] == 0 for i in support)

    checked(evidence / "patch_f32.so", result["native_image"])
    adoption = result["adoption"]
    assert adoption["active_artifact"]["sha256"] == result["native_image"]["sha256"]
    assert adoption["previous"] == {"generation": "0", "epoch": "0"}
    assert adoption["current"] == {"generation": "1", "epoch": "1"}
    assert all(check["status"] == "proved" for check in result["core_checks"] + result["encoding_checks"])
    evaluation = result["evaluation"]
    assert evaluation["outcome"] == "unchanged" and evaluation["termination_confirmed"]
    assert evaluation["planned_workload_complete"] and evaluation["report_complete"]
    assert evaluation["candidate_artifact"] == evaluation["baseline_artifact"] == adoption["active_artifact"]
    journal_raw = (evidence / "tool_calls.jsonl").read_bytes()
    journal = [json.loads(line) for line in journal_raw.splitlines()]
    assert len(journal) % 2 == 0
    responses = []
    for i in range(0, len(journal), 2):
        intent, response = journal[i:i + 2]
        assert intent["phase"] == "intent" and response["phase"] == "response"
        assert intent["sequence"] == response["sequence"] and intent["tool"] == response["tool"]
        assert intent["arguments"] == response["arguments"] and response["response"]["status"] == "completed"
        responses.append(response)
    assert any(x["tool"] == "hia_evaluate" and x["response"]["result"] == evaluation for x in responses)
    assert any(x["tool"] == "hia_adopt" and x["response"]["result"] == adoption for x in responses)

    snapshot = evidence / "owned_state.sqlite"
    snapshot_raw = checked(snapshot, result["sqlite_snapshot"])
    db = sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    db.row_factory = sqlite3.Row
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    owners = [dict(row) for row in db.execute("SELECT * FROM hia_owned_lease_owners_v1")]
    assert len(owners) == 1 and owners[0]["owner"] == "native-f32-patch/owner" and owners[0]["state"] == "closed"
    owner_binding = json.loads(owners[0]["binding"])
    assert owner_binding["implementation"] == result["installation"]
    assert owner_binding["session"] == {"protocol": pin(protocol_raw), "checkpoint": pin(original), "adoption": adoption["current"]}
    leases = [dict(row) for row in db.execute("SELECT * FROM hia_owned_leases_v1")]
    assert len(leases) == 1
    lease = leases[0]
    descriptor = json.loads(lease["lease"])
    assert lease["owner"] == owners[0]["owner"] and lease["request_id"] == "patch" and lease["state"] == "released"
    assert descriptor["id"] == lease["lease_id"] and descriptor["artifact"] == adoption["active_artifact"]
    assert descriptor["generation"] == "1" and descriptor["slot"] == adoption["target_slot"]
    assert json.loads(lease["request"]) == {"target_slot": adoption["target_slot"], "expected_generation": "1", "expected_artifact": adoption["active_artifact"]}
    assert json.loads(lease["release_result"]) == {"released": True, "generation": "1", "artifact_retained": True}
    raw_lease = dict(db.execute("SELECT * FROM leases").fetchone())
    assert db.execute("SELECT COUNT(*) FROM leases").fetchone()[0] == 1
    assert raw_lease["active"] == 0 and raw_lease["id"] == descriptor["id"]
    assert raw_lease["slot"] == descriptor["slot"] and raw_lease["generation"] == "1"
    assert json.loads(raw_lease["artifact"]) == descriptor["artifact"]
    calls = {row["request_id"]: dict(row) for row in db.execute("SELECT * FROM hia_owned_lease_calls_v1")}
    assert len(calls) == 33
    artifacts = {row["id"]: dict(row) for row in db.execute("SELECT * FROM artifacts")}
    seen = set()

    def invocation(key, patch, before, after, status, response):
        assert key not in seen
        seen.add(key)
        row = calls[key]
        assert row["owner"] == owners[0]["owner"] and row["acquire_request_id"] == "patch" and row["state"] == "complete"
        assert int(lease["acquired_ns"]) <= int(row["started_ns"]) <= int(row["completed_ns"]) <= int(lease["released_ns"])
        assert json.loads(row["request"]) == {"acquire_request_id": "patch", "function": "patch_f32",
            "arguments": [{"bytes_hex": patch.hex()}, {"bytes_hex": before.hex()}], "lease": descriptor}
        assert json.loads(row["result"]) == response
        assert response["status"] == "returned" and response["values"] == [status] and response["termination_confirmed"]
        assert response["generation"] == "1" and response["artifact"] == adoption["active_artifact"]
        assert [(v["argument"], v["kind"]) for v in response["buffers"]] == [(0, "readbuf"), (1, "mutbuf")]
        for buffer, raw in zip(response["buffers"], (patch, after)):
            assert buffer["byte_length"] == len(raw) and buffer["sha256"] == pin(raw)["sha256"]
            entry = buffer["artifact"]
            assert entry["sha256"] == buffer["sha256"]
            assert artifacts[entry["id"]]["sha256"] == entry["sha256"] and artifacts[entry["id"]]["uri"] == entry["uri"]
        if status:
            assert after == before

    assert len(fixture["cases"]) == len(result["cases"]) == p["synthetic_owned_calls"] == 29
    synthetic_summary = []
    for case, item in zip(fixture["cases"], result["cases"]):
        assert case["label"] == item["label"] and case["status"] == item["status"]
        patch = bytes.fromhex(case["patch_hex"])
        before = bytes.fromhex(case["payload_hex"])
        after = checked(evidence / ("synthetic_" + case["label"] + ".bin"), item["after"])
        assert after == bytes.fromhex(case["expected_hex"]) and item["byte_exact"]
        assert item["patch"] == pin(patch) and item["before"] == pin(before)
        invocation("synthetic/" + case["label"], patch, before, after, case["status"], item["native_result"])
        if case["status"] == 0:
            entries = patch_records(patch, len(before) // 4)
            old_words, new_words = words(before), words(after)
            assert all(map(finite, old_words)) and all(map(finite, new_words))
            selected = {i: (old, new) for i, old, new in entries}
            for i, (old, new) in enumerate(zip(old_words, new_words)):
                if i in selected:
                    assert selected[i] == (old, new)
                else:
                    assert old == new
        synthetic_summary.append({"label": case["label"], "status": case["status"],
                                  "after": pin(after), "all_output_bytes_checked": True})
    counts = Counter(c["status"] for c in result["cases"])
    assert counts[0] == p["synthetic_accept"] == 7
    assert sum(n for code, n in counts.items() if code) == p["synthetic_refuse"] == 22
    expected_steps = [
        ("stage", stage_patch, payload, staged_payload, 0, support),
        ("stale_stage", stage_patch, staged_payload, staged_payload, 13, []),
        ("inverse", inverse_patch, staged_payload, payload, 0, support),
        ("stale_inverse", inverse_patch, payload, payload, 13, []),
    ]
    assert len(result["adapter_cases"]) == p["adapter_copy_calls"] == 4
    adapter_summary = []
    for item, (label, patch, before, after, status, changed) in zip(result["adapter_cases"], expected_steps):
        assert item["label"] == label and item["status"] == status
        assert item["before"] == pin(before) and item["after"] == pin(after)
        assert item["changed_words"] == changed
        assert [i for i, (old, new) in enumerate(zip(words(before), words(after))) if old != new] == changed
        invocation("adapter-copy/" + label, patch, before, after, status, item["native_result"])
        if not status:
            entries = patch_records(patch, 2379)
            assert all(words(before)[i] == old and words(after)[i] == new for i, old, new in entries)
        else:
            entries = patch_records(patch, 2379)
            assert any(words(before)[i] != old for i, old, new in entries)
        adapter_summary.append({"label": label, "status": status, "changed_word_count": len(changed),
                                "unselected_words_unchanged": True,
                                "all_payload_bytes_and_native_receipt_checked": True})
    assert seen == set(calls)
    assert result["synthetic_calls"] == 29 and result["adapter_copy_calls"] == 4 and result["owned_calls"] == 33
    assert result["confirmed_replay_without_extra_call"] is True
    assert result["source_checkpoint_copy_unchanged"] is True
    assert result["active_leases"] == db.execute("SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM hia_owned_lease_calls_v1 WHERE state!='complete'").fetchone()[0] == 0
    assert result["closed"] == {"active": [], "blocked": [], "closed": True,
                                "owner": "native-f32-patch/owner", "released": ["patch"], "state": "closed"}
    # The frozen driver backs up SQLite before exporting the already-adopted
    # image.  The final read has a journal receipt but is outside that snapshot.
    image_read = responses[-1]
    assert image_read["tool"] == "hia_read"
    assert image_read["arguments"]["artifact"] == adoption["active_artifact"]
    exported = image_read["response"]["result"]
    assert exported["artifact"] == adoption["active_artifact"] and exported["next_cursor"] is None
    assert exported["encoding"] == "base64"
    assert pin(base64.b64decode(exported["content"], validate=True)) == result["native_image"]
    assert Counter(r[0] for r in db.execute("SELECT tool FROM costs")) == Counter(r["tool"] for r in responses[:-1])
    db.close()
    assert snapshot.read_bytes() == snapshot_raw
    assert result["model_forward_backward_calls"] == 0
    assert all(result[k] is False for k in ("model_quality_evaluated", "live_checkpoint_modified", "production_adoption"))
    assert result["patch_is_mechanism_test_not_an_improvement_proposal"] is True
    audit = {
        "schema": "hepta.native-f32-patch-independent-saved-evidence-audit.v1",
        "status": "passed", "reviewer": "repo_audit", "audit_source": pin(Path(__file__).read_bytes()),
        "new_native_or_model_calls_by_reviewer": 0, "live_checkpoint_reads_by_reviewer": 0,
        "isolated_checkpoint_copy_reads_by_reviewer": 1, "original_files_modified": False,
        "protocol": pin(protocol_raw), "synthetic_fixture": pin(fixture_raw), "raw_result": pin(result_raw),
        "raw_terminal": pin(terminal_raw), "raw_command_record": pin(command_raw),
        "private_tool_journal": pin(journal_raw), "compiler_files_checked": len(p["installation_source"]),
        "compiler_commit": p["compiler_commit"], "native_image": result["native_image"],
        "sqlite_snapshot": pin(snapshot_raw), "sqlite_open_mode": "ro+immutable",
        "private_adapter_binding": pin(binding_raw), "checkpoint_copy": pin(original),
        "whole_restored_checkpoint": pin(restored), "whole_header_unchanged": True,
        "adapter_payload_words": 2379, "edited_words_in_shadow_copy": 2,
        "unselected_payload_words_unchanged": 2377, "owned_complete_calls_checked": 33,
        "synthetic_calls_checked": 29, "synthetic_accept": 7, "synthetic_refuse": 22,
        "synthetic_status_counts": {str(k): v for k, v in sorted(counts.items())},
        "shadow_adapter_calls_checked": 4, "refusal_buffers_checked": 24,
        "closed_owners": 1, "released_leases": 1, "pending_calls": 0, "active_leases": 0,
        "formal_evaluation_workload_cases_excluded_from_owned_count": p["formal_workload_cases"],
        "journal_completed_tools": len(responses), "sqlite_completed_tool_cost_rows": len(responses) - 1,
        "post_snapshot_export_reads": 1,
        "snapshot_boundary": "SQLite backup precedes the final image-export hia_read; its receipt and image bytes are independently checked outside the database cost-row count.",
        "synthetic_cases": synthetic_summary,
        "shadow_adapter_steps": adapter_summary,
        "replay_evidence": "Frozen driver makes one same-key stage replay and asserts unchanged native-owned count; passed terminal and final 33 completed rows are retained. No separate replay timestamp is present.",
        "privacy": "Raw adapter payload, old/new bit records, patch bytes, original invocation JSON and database contents are not embedded in this audit output.",
        "scope": "Saved-byte, request/receipt and SQLite consistency review only. No new native execution, model forward/backward or quality evaluation. Byte rollback of an isolated copy is not production adoption or proof of model improvement.",
    }
    with args.output.open("xb") as stream:
        stream.write((json.dumps(audit, sort_keys=True, indent=2) + "\n").encode())
    print(json.dumps({"status": audit["status"], "owned_calls": 33, "synthetic_accept": 7,
                      "synthetic_refuse": 22, "shadow_steps": 4, "whole_rollback_bytes": len(restored),
                      "active_leases": 0, "new_native_or_model_calls": 0}))


if __name__ == "__main__":
    main()
