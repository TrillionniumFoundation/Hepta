"""Decode existing official CI owner receipts as data; execute no producer or artifact."""
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
SOURCE_BLOB = "37283df71cac4ed842bd8545f56c7ee159452094"
SOURCE_SHA256 = "15cc60850ab6514f7123c0e3fda7fe762ca46415a0da3f026d0b8f1b00152954"
FIELDS = (
    "magic", "status", "owner_pid", "expected_parent_pid", "request_start_ns",
    "request_deadline_ns", "request_seconds", "cleanup_budget_ns", "leader_pid",
    "leader_returncode_u64", "request_timed_out", "leader_observed_before_cleanup",
    "final_children_empty", "kernel_echild", "error_phase", "caught_signal",
    "event_count", "event_overflow", "identity_count", "cleanup_start_ns",
    "cleanup_deadline_ns", "cleanup_timed_out", "leader_reaped", "report_ns",
    "final_child_count", "child_limit", "proc_entry_limit", "stat_byte_limit",
    "fixed_header_word_28", "reserved_29", "reserved_30", "reserved_31",
)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def signed(value):
    return value if value < (1 << 63) else value - (1 << 64)

def decode(path, selected_pin):
    raw = path.read_bytes()
    actual = pin(raw)
    assert all(actual[key] == selected_pin[key] for key in ("bytes", "sha256", "git_blob"))
    assert selected_pin["complete_version_read_verified"] is True
    assert len(raw) >= 256 and raw[:8] == b"HIACOR01"
    w = struct.unpack_from("<32Q", raw)
    assert w[18] <= 4096 and w[16] <= 16384
    assert len(raw) == 256 + w[18] * 48 + w[16] * 40
    assert w[6:8] == (180, 3000000000)
    assert w[25:] == (4096, 16384, 65536, 1, 0, 0, 0)
    assert w[5] == w[4] + w[6] * 1000000000
    assert w[20] == w[19] + w[7]
    assert w[4] <= w[19] <= w[23] <= w[20]
    children = [struct.unpack_from("<6Q", raw, 256 + i * 48) for i in range(w[18])]
    events = [struct.unpack_from("<5Q", raw, 256 + w[18] * 48 + i * 40) for i in range(w[16])]
    identities = {(c[0], c[1]): c for c in children}
    assert len(identities) == len(children)
    assert all(c[4] == w[2] and c[5] & 2 and c[5] <= 3 for c in children)
    assert all(w[4] <= e[1] <= w[23] and 1 <= e[0] <= 5 for e in events)
    assert [e[1] for e in events] == sorted(e[1] for e in events)
    assert sum(e[0] == 1 and e[2] == w[8] and e[3:] == (0, 0) for e in events) == 1
    assert sum(e[0] == 3 and e[2] == w[8] for e in events) == w[11]
    for key, child in identities.items():
        assert sum(e[0] == 2 and (e[2], e[3]) == key and e[4] == child[2] for e in events) == 1
        assert sum(e[0] == 5 and (e[2], e[3]) == key for e in events) == 1
        assert sum(e[0] == 4 and (e[2], e[3]) == key and e[4] == 9 for e in events) == bool(child[5] & 1)
    assert all((e[2], e[3]) in identities for e in events if e[0] in (2, 4, 5))
    main_reaps = [e for e in events if e[0] == 5 and e[2] == w[8]]
    assert len(main_reaps) == 1 and main_reaps[0][4] == w[9]
    derived_status = 0
    if w[9] != 0 or w[11] != 1 or w[22] != 1:
        derived_status = 1
    if w[10] != 0:
        derived_status = 2
    if w[15] != 0:
        derived_status = 3
    if w[14] != 0:
        derived_status = 4
    if w[12] != 1 or w[13] != 1 or w[21] != 0 or w[17] != 0:
        derived_status = 5
    assert w[1] == derived_status
    assert w[12:16] == (1, 1, 0, 0) and w[17] == 0
    assert w[21:23] == (0, 1) and w[24] == 0
    if w[10]:
        assert w[19] >= w[5]
    return {
        "path": str(path.relative_to(ROOT)), **actual,
        "original_file_version": selected_pin["version"],
        "complete_version_read_verified": True,
        "header": dict(zip(FIELDS, w)),
        "header_word_1": "Original publish status, not a format version.",
        "derived_status_matches_official_source": True,
        "request_wall_ns": w[19] - w[4],
        "cleanup_wall_ns": w[23] - w[19],
        "leader_returncode_signed": signed(w[9]),
        "children": [{"pid": c[0], "starttime_ticks": c[1], "pgrp": c[2], "session": c[3],
                      "parent_pid": c[4], "flags": c[5]} for c in children],
        "events": [{"kind": e[0], "clock_ns": e[1], "pid": e[2], "a": e[3],
                    "b_u64": e[4], "returncode_signed_if_reap": signed(e[4]) if e[0] == 5 else None}
                   for e in events],
        "all_PID_starttime_identity_reap_pairs_exact": True,
        "final_children_empty_and_kernel_ECHILD": True,
        "cleanup_within_original_3_seconds": True,
        "original_request_success": w[1] == 0,
        "original_request_timeout": bool(w[10]),
        "artifact_executed": False,
    }

def main():
    source_path = ROOT / "official-owner-source.py"
    source = source_path.read_bytes()
    assert pin(source)["git_blob"] == SOURCE_BLOB and pin(source)["sha256"] == SOURCE_SHA256
    records = []
    observers = []
    for lane in ("formal", "verified"):
        selection = json.loads((ROOT / lane / "selected-read.json").read_text())
        for entry in selection["selected"]:
            path = ROOT / lane / "selected" / entry["path"]
            if path.name == "process-owner.receipt":
                records.append({"lane": lane, **decode(path, entry)})
            elif entry["path"].endswith("observer/build.json"):
                raw = path.read_bytes()
                assert all(pin(raw)[key] == entry[key] for key in ("bytes", "sha256", "git_blob"))
                observers.append({"lane": lane, "path": str(path.relative_to(ROOT)), **pin(raw),
                                  "full_member_crc_verified": entry["full_crc_verified"],
                                  "value": json.loads(raw)})
    assert len(records) == 4 and len(observers) == 2
    report = {"schema": "hepta.hia.f21.original-ci-owner-data-readback.v1",
              "head_sha": "398a5507e1b141028d8df4c5348bc968c4817dc9",
              "official_owner_source": {"path": "tools/generate_hia_cold_replay_owner.py", **pin(source),
                                        "exact_current_head_file_verified": True},
              "execution": "Pure data decode of existing official CI artifacts; no native or product execution.",
              "whole_archive_hash_independently_verified": False,
              "receipts": records, "observers": observers}
    target = ROOT / "owner-decoded.json"
    target.write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps({"output": pin(target.read_bytes()), "receipts": [
        {key: row[key] for key in ("lane", "path", "request_wall_ns", "cleanup_wall_ns",
                                   "leader_returncode_signed", "original_request_success",
                                   "original_request_timeout")}
        for row in records]}, sort_keys=True))

if __name__ == "__main__":
    main()
