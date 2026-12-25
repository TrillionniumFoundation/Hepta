"""Read retained native max-margin evidence without importing or running kernels.

The evidence directory and SQLite backup come from the private qualification
bundle. This audit uses only the Python standard library and never opens a
live service, loads a shared library, or invokes the archived scientific code.
"""
import argparse
from collections import Counter
from fractions import Fraction as F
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


def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("example-root", "evidence-root", "log-root", "compiler-root",
                 "theory-root", "old-fixture", "reference-root", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    source, evidence = args.example_root, args.evidence_root
    protocol_raw, protocol = read(source / "PROTOCOL.json")
    fixture_raw, fixture = read(source / "FIXTURE.private.json")
    result_raw, result = read(evidence / "RESULT.json")
    terminal_raw, terminal = read(args.log_root / "TERMINAL.json")
    _, stdout = read(args.log_root / "stdout.log")
    command_raw, command = read(args.log_root / "COMMAND.json")
    assert terminal["exit_code"] == 0 and result["status"] == stdout["status"] == "passed"
    assert (args.log_root / "stderr.log").read_bytes() == b""
    assert terminal["wall_seconds"] >= result["wall_seconds"] > 0
    assert result["protocol"] == pin(protocol_raw) and result["fixture"] == pin(fixture_raw)
    assert protocol["native_qualification_runs_at_freeze"] == 0
    assert command["start_utc"] > protocol["frozen_utc"]
    for name, identity in protocol["local_files"].items():
        checked(source / name, identity)
    for name, identity in protocol["reference_files"].items():
        checked(args.reference_root / name, identity)
    for name, identity in protocol["installation_source"].items():
        checked(args.compiler_root / name, identity)
    git_raw, git_identity = read(source / "COMPILER_GIT_IDENTITY.json")
    assert git_identity["files_checked"] == len(git_identity["files"]) == len(protocol["installation_source"]) == 324
    assert not git_identity["truncated"] and git_identity["mismatches"] == []
    for entry in git_identity["files"]:
        raw = checked(args.compiler_root / entry["path"], {k: entry[k] for k in ("bytes", "sha256")})
        assert git_blob(raw) == entry["git_blob"]
    theory = args.theory_root / "results"
    theory_result = json.loads(checked(theory / "RESULT.json", fixture["study_result"]))
    proof = json.loads(checked(theory / "MAXMARGIN_CERTIFICATE.json", fixture["proof"]))
    saved_scores = json.loads(checked(theory / "SELECTED_SCORES.private.json", fixture["scores"]))
    old_fixture = json.loads(checked(args.old_fixture, fixture["old_rows"]))
    checked(args.reference_root / "codec.py", fixture["codec"])
    parameters = checked(evidence / "maxmargin.native.f64le", fixture["parameters"])
    assert parameters == checked(theory / "maxmargin.f64le", fixture["parameters"])
    assert result["native_constructed_parameters"] == fixture["parameters"]
    words = struct.unpack("<159Q", parameters)
    assert all(word == 0 for i, word in enumerate(words) if i != 101)
    assert F(struct.unpack("<159d", parameters)[101]) == F(theory_result["selected"]["bias"])
    assert int(theory_result["selected"]["k"]) == 19129849214024
    fields = list(map(int, fixture["fields"]))
    assert fields[:3] == [int(F(proof[k]) * 2**53) for k in ("L", "U", "fixed_ceiling_C")]
    assert fields[3:5] == list(map(int, proof["Q48_domain"]))
    assert fields[5] == F(proof["rounding_absolute_error_bound"]) * 2**53 == 1

    journal_raw = (evidence / "tool_calls.jsonl").read_bytes()
    journal = [json.loads(line) for line in journal_raw.splitlines()]
    assert len(journal) == 56
    responses = []
    for i in range(0, len(journal), 2):
        intent, response = journal[i:i + 2]
        assert intent["phase"] == "intent" and response["phase"] == "response"
        assert intent["sequence"] == response["sequence"]
        assert intent["tool"] == response["tool"] and intent["arguments"] == response["arguments"]
        assert response["response"]["status"] == "completed"
        responses.append(response)
    for role, build in result["builds"].items():
        checked(evidence / (role + ".so"), build["image"])
        assert build["image"]["sha256"] == build["adoption"]["active_artifact"]["sha256"]
        assert build["adoption"]["previous"] == {"generation": "0", "epoch": "0"}
        assert build["adoption"]["current"] == {"generation": "1", "epoch": "1"}
        assert all(check["status"] == "proved" for check in build["core_checks"] + build["encoding_checks"])
        evaluation = build["evaluation"]
        assert evaluation["outcome"] == "unchanged" and evaluation["termination_confirmed"]
        assert evaluation["planned_workload_complete"] and evaluation["report_complete"]
        assert evaluation["baseline_artifact"] == evaluation["candidate_artifact"] == build["adoption"]["active_artifact"]
        assert any(item["tool"] == "hia_evaluate" and item["response"]["result"] == evaluation for item in responses)
        assert any(item["tool"] == "hia_adopt" and item["response"]["result"] == build["adoption"] for item in responses)
    assert sum(build["formal_cases"] for build in result["builds"].values()) == 5

    snapshot = evidence / "owned_state.sqlite"
    snapshot_raw = checked(snapshot, result["sqlite_snapshot"])
    db = sqlite3.connect(snapshot.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
    db.row_factory = sqlite3.Row
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    owners = [dict(row) for row in db.execute("SELECT * FROM hia_owned_lease_owners_v1")]
    assert len(owners) == 1 and owners[0]["owner"] == "native-maxmargin/owner" and owners[0]["state"] == "closed"
    binding = json.loads(owners[0]["binding"])
    assert binding["implementation"] == result["installation"]
    assert binding["session"] == {"protocol": pin(protocol_raw), "fixture": pin(fixture_raw),
                                  "parameter": fixture["parameters"],
                                  "role_artifacts": {role: build["adoption"]["active_artifact"]
                                                     for role, build in result["builds"].items()}}
    leases = {row["request_id"]: dict(row) for row in db.execute("SELECT * FROM hia_owned_leases_v1")}
    assert set(leases) == {"optimizer", "affine"}
    for role, lease in leases.items():
        assert lease["owner"] == owners[0]["owner"] and lease["state"] == "released"
        assert int(lease["released_ns"]) >= int(lease["acquired_ns"])
        assert json.loads(lease["release_result"])["released"] is True
        descriptor, request = json.loads(lease["lease"]), json.loads(lease["request"])
        assert descriptor["id"] == lease["lease_id"] and descriptor["generation"] == "1"
        assert descriptor["slot"] == "native-maxmargin/" + role
        assert descriptor["artifact"] == result["builds"][role]["adoption"]["active_artifact"]
        assert request == {"target_slot": descriptor["slot"], "expected_generation": "1", "expected_artifact": descriptor["artifact"]}
        raw = dict(db.execute("SELECT * FROM leases WHERE id=?", (descriptor["id"],)).fetchone())
        assert raw["active"] == 0 and raw["slot"] == descriptor["slot"]
        assert raw["generation"] == descriptor["generation"] and json.loads(raw["artifact"]) == descriptor["artifact"]
    assert db.execute("SELECT COUNT(*) FROM leases WHERE active=1").fetchone()[0] == 0
    assert db.execute("SELECT COUNT(*) FROM leases").fetchone()[0] == 2
    calls = {row["request_id"]: dict(row) for row in db.execute("SELECT * FROM hia_owned_lease_calls_v1")}
    assert len(calls) == 40
    assert Counter(row["acquire_request_id"] for row in calls.values()) == {"optimizer": 32, "affine": 8}
    artifacts = {row["id"]: dict(row) for row in db.execute("SELECT * FROM artifacts")}
    seen = set()

    def check_invocation(key, role, target, raw, output, status, receipt):
        assert key not in seen
        seen.add(key)
        row = calls[key]
        assert row["owner"] == owners[0]["owner"] and row["state"] == "complete"
        assert row["acquire_request_id"] == role
        assert int(row["completed_ns"]) >= int(row["started_ns"]) >= int(leases[role]["acquired_ns"])
        assert int(row["completed_ns"]) <= int(leases[role]["released_ns"])
        request = json.loads(row["request"])
        assert request == {"acquire_request_id": role, "function": target,
                           "arguments": [{"bytes_hex": raw.hex()}, {"byte_length": len(output), "fill_byte": 165}],
                           "lease": json.loads(leases[role]["lease"])}
        assert json.loads(row["result"]) == receipt
        assert receipt["status"] == "returned" and receipt["termination_confirmed"] is True
        assert receipt["values"] == [status] and receipt["generation"] == "1"
        assert receipt["artifact"] == result["builds"][role]["adoption"]["active_artifact"]
        assert [(b["argument"], b["kind"]) for b in receipt["buffers"]] == [(0, "readbuf"), (1, "mutbuf")]
        for buffer, data in zip(receipt["buffers"], (raw, output)):
            assert buffer["byte_length"] == len(data) and buffer["sha256"] == pin(data)["sha256"]
            descriptor = buffer["artifact"]
            assert descriptor["sha256"] == buffer["sha256"]
            stored = artifacts[descriptor["id"]]
            assert stored["sha256"] == descriptor["sha256"] and stored["uri"] == descriptor["uri"]

    assert len(fixture["cases"]) == len(result["cases"]) == protocol["native_optimizer_calls"] == 32
    optimizer_summary = []
    for case, item in zip(fixture["cases"], result["cases"]):
        key = case["label"]
        assert item["label"] == key
        raw = bytes.fromhex(case["input_hex"])
        output = checked(evidence / (key + ".output.bin"), item["output"])
        status = case["expected_status"]
        assert item["status"] == status and item["input"] == pin(raw) and item["byte_exact"]
        assert output == bytes.fromhex(case["expected_hex"]) and len(output) == case["output_length"]
        check_invocation(key, "optimizer", "program_maxmargin", raw, output, status, item["native_result"])
        if status:
            assert output == b"\xa5" * len(output)
        else:
            assert len(raw) == 56 and raw[:8] == b"M531" + bytes(4)
            l, u, c, lo, hi, error = struct.unpack("<6q", raw[8:])
            k, margin, lower, competitor, stored_l, stored_u, stored_c, stored_error = struct.unpack("<8q", output[:64])
            assert list(struct.unpack("<6q", raw[8:])) == case["fields"]
            assert (stored_l, stored_u, stored_c, stored_error) == (l, u, c, error)
            assert lo <= k <= hi and margin == min(l + 32 * k, u - 32 * k, c)
            assert lower == margin - error > 0
            neighbors = [min(l + 32 * j, u - 32 * j, c) for j in (k - 1, k + 1) if lo <= j <= hi]
            assert competitor == max(neighbors, default=-2**62) and lower > competitor
            assert [str(v) for v in struct.unpack("<8q", output[:64])] == item["metadata_signed64"]
            parameter_words = struct.unpack("<159Q", output[64:])
            assert all(word == 0 for i, word in enumerate(parameter_words) if i != 101)
            assert F(struct.unpack("<159d", output[64:])[101]) == F(k, 2**48)
            if key == "source_maxmargin":
                assert output[64:] == parameters and list(struct.unpack("<6q", raw[8:])) == fields
                assert k == int(theory_result["selected"]["k"])
                assert F(margin, 2**53) == F(theory_result["selected"]["minimum_joint_margin"])
                assert lower - competitor == 21
                assert item["metadata_signed64"] == result["source_native_metadata"]
        optimizer_summary.append({"label": key, "status": status, "output": pin(output), "all_bytes_checked": True})
    status_counts = Counter(item["status"] for item in result["cases"])
    assert status_counts[0] == protocol["valid_optimizer_cases"] == 17
    assert sum(n for status, n in status_counts.items() if status) == protocol["refusals"] == 15

    scores_by_node = {row["node"]: row for row in saved_scores}
    old_by_node = {row["node"]: row for row in old_fixture["rows"] if row["arm"] == "eta1_selected_bias"}
    row_summary, minimum_gaps = [], []
    assert len(fixture["rows"]) == len(result["rows"]) == protocol["native_affine_calls"] == 8
    for row, item in zip(fixture["rows"], result["rows"]):
        node, saved = row["node"], scores_by_node[row["node"]]
        old = old_by_node[node]
        assert item["node"] == node and row["features_hex"] == old["phi_f64le_hex"]
        assert row["base_hex"] == old["base_f64le_hex"] and row["mask"] == old["mask_u8"]
        assert row["tick"] == old["tick"] and row["target"] == old["target_action"]
        key, raw = "row-" + str(node), bytes.fromhex(row["input_hex"])
        assert raw[:8] == b"A1" + bytes((row["tick"], row["mask"])) + bytes(4) and len(raw) == 3496
        f64_words = struct.unpack("<218d", parameters + bytes.fromhex(row["features_hex"]) + bytes.fromhex(row["base_hex"]))
        integers = [int.from_bytes(raw[8 + i * 16:24 + i * 16], "little", signed=True) for i in range(218)]
        for word, integer in zip(f64_words, integers):
            assert math.isfinite(word) and abs(word) <= 32
            assert F(word) == F(integer, 2**96)
        output = checked(evidence / (key + ".output.bin"), item["output"])
        assert len(output) == 232 and output[:200] == bytes.fromhex(row["expected_hex"])
        assert output[2:8] == bytes(6) and pin(output[:200]) == item["semantic_output"]
        score_numerators = [int.from_bytes(output[8 + a * 32:40 + a * 32], "little", signed=True) for a in range(6)]
        exact = [F(n, 2**192) for n in score_numerators]
        assert exact == list(map(F, row["exact_scores"])) == list(map(F, saved["exact_scores"]))
        # Check the saved arithmetic identity directly over the transport words.
        # This is byte/certificate verification, not an invocation of the actor.
        derived = [integers[212 + a] * 2**96 for a in range(6)]
        for a in range(1, 4):
            derived[a] += sum(integers[(a - 1) * 53 + j] * integers[159 + j] for j in range(53))
        assert derived == score_numerators
        legal = [a for a in range(6) if row["mask"] & (1 << a)]
        best = max(exact[a] for a in legal)
        ties = [a for a in legal if exact[a] == best]
        action, tie_mask = min(ties), sum(1 << a for a in ties)
        assert output[0] == item["action"] == row["target"] == saved["exact_action"] == action
        assert output[1] == item["ties"] == saved["exact_ties"] == tie_mask
        f64_scores = struct.unpack("<6d", bytes.fromhex(saved["F64_scores_hex"]))
        f64_action = max(legal, key=lambda a: f64_scores[a])
        f64_ties = sum(1 << a for a in legal if f64_scores[a] == f64_scores[f64_action])
        assert f64_action == row["F64_action"] == saved["F64_action"] == action
        assert f64_ties == row["F64_ties"] == saved["F64_ties"] == tie_mask
        minimum_gaps.extend(exact[action] - exact[a] for a in legal if a != action)
        check_invocation(key, "affine", "affine159_q96", raw, output, 0, item["native_result"])
        assert item["input"] == pin(raw) and item["six_scores_exact"] is True
        row_summary.append({"node": node, "action": action, "ties": tie_mask,
                            "six_Q192_numerators": [str(n) for n in score_numerators],
                            "output": pin(output), "semantic_output": pin(output[:200])})
    assert set(calls) == seen
    assert min(minimum_gaps) == F(theory_result["selected"]["minimum_exact_margin"])
    assert result["optimizer_calls"] == 32 and result["affine_calls"] == 8 and result["owned_calls"] == 40
    assert result["confirmed_replays_without_extra_calls"] == 2
    assert result["active_leases"] == 0 and result["closed"] == {
        "active": [], "blocked": [], "closed": True, "owner": "native-maxmargin/owner",
        "released": ["affine", "optimizer"], "state": "closed"}
    assert Counter(row[0] for row in db.execute("SELECT tool FROM costs")) == Counter(x["tool"] for x in responses)
    assert db.execute("SELECT COUNT(*) FROM hia_owned_lease_calls_v1 WHERE state!='complete'").fetchone()[0] == 0
    db.close()
    assert snapshot.read_bytes() == snapshot_raw
    for key in ("production_adoption", "full_native_WSP_controller", "new_source_J_gain"):
        assert result[key] is False
    assert result["new_model_backward_LP_DP_world_calls"] == 0 and result["same_eight_exposed_rows_only"]
    audit = {
        "schema": "hepta.native-maxmargin-independent-saved-evidence-audit.v1",
        "status": "passed", "reviewer": "repo_audit", "audit_source": pin(Path(__file__).read_bytes()),
        "new_native_or_model_or_encoder_or_backward_or_LP_DP_world_calls": 0,
        "original_files_modified": False, "sqlite_open_mode": "ro+immutable",
        "raw_result": pin(result_raw), "raw_terminal": pin(terminal_raw), "command_record": pin(command_raw),
        "protocol": pin(protocol_raw), "fixture": pin(fixture_raw), "tool_journal": pin(journal_raw),
        "compiler_identity": pin(git_raw), "compiler_commit": git_identity["commit"],
        "compiler_files_matching_SHA256_Git_blob_and_size": 324,
        "theory_result": fixture["study_result"], "proof": fixture["proof"], "scores": fixture["scores"],
        "native_parameters": pin(parameters), "sqlite_snapshot": pin(snapshot_raw),
        "owned_complete_calls_checked": 40, "optimizer_calls_checked": 32,
        "valid_optimizer_cases": 17, "refusals_with_every_output_byte_unchanged": 15,
        "optimizer_status_counts": {str(k): v for k, v in sorted(status_counts.items())},
        "full_affine_score_rows": 8, "Q96_transport_words_decoded": 1744,
        "Q192_scores_compared": 48, "closed_owners": 1, "released_leases": 2,
        "active_leases": 0, "pending_calls": 0, "formal_workload_cases_excluded_from_owned_count": 5,
        "journal_completed_tools": 28, "source_native_metadata": result["source_native_metadata"],
        "source_native_strict_joint_dominance_lower": "21/9007199254740992",
        "source_actual_joint_margin": theory_result["selected"]["minimum_joint_margin"],
        "replay_evidence": "Frozen driver performs two same-key invokes and asserts unchanged count; its successful terminal and final 40-call database are retained. Individual replay attempts have no separate timestamped journal entries.",
        "scope": "Saved-byte and arithmetic-certificate verification only. No dynamic rerun, no independently new model forwards, no new source J or population claim. Host envelope/error proof and codec remain prerequisites; this is not a complete native WSP controller.",
        "optimizer_cases": optimizer_summary, "affine_rows": row_summary,
    }
    with args.output.open("xb") as stream:
        stream.write((json.dumps(audit, sort_keys=True, indent=2) + "\n").encode())
    print(json.dumps({k: audit[k] for k in ("status", "owned_complete_calls_checked", "valid_optimizer_cases", "refusals_with_every_output_byte_unchanged", "Q192_scores_compared", "active_leases")}))


if __name__ == "__main__":
    main()
