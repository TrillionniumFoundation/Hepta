"""Read existing receipts only; execute no producer, HIA image, or native code."""
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
SOURCE_SHA = "37283df71cac4ed842bd8545f56c7ee159452094"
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


def signed(value):
    return value if value < 1 << 63 else value - (1 << 64)


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def decode(path):
    raw = path.read_bytes()
    assert raw[:8] == b"HIACOR01" and len(raw) >= 256
    w = struct.unpack_from("<32Q", raw)
    assert len(raw) == 256 + w[18] * 48 + w[16] * 40
    assert w[18] <= 4096 and w[16] <= 16384
    assert w[6:8] == (180, 3000000000)
    assert w[25:] == (4096, 16384, 65536, 1, 0, 0, 0)
    assert w[5] == w[4] + 180000000000
    assert w[20] == w[19] + 3000000000
    assert w[19] <= w[23] <= w[20]
    children = [struct.unpack_from("<6Q", raw, 256 + i * 48) for i in range(w[18])]
    events = [struct.unpack_from("<5Q", raw, 256 + w[18] * 48 + i * 40) for i in range(w[16])]
    identities = {(c[0], c[1]): c for c in children}
    assert len(identities) == len(children)
    assert all(c[4] == w[2] and c[5] & 2 and c[5] <= 3 for c in children)
    assert all(w[4] <= e[1] <= w[23] and 1 <= e[0] <= 5 for e in events)
    assert [e[1] for e in events] == sorted(e[1] for e in events)
    assert sum(e[0] == 1 and e[2] == w[8] and e[3:] == (0, 0) for e in events) == 1
    for key, c in identities.items():
        assert sum(e[0] == 2 and (e[2], e[3]) == key and e[4] == c[2] for e in events) == 1
        assert sum(e[0] == 5 and (e[2], e[3]) == key for e in events) == 1
        assert sum(e[0] == 4 and (e[2], e[3]) == key and e[4] == 9 for e in events) == bool(c[5] & 1)
    assert all((e[2], e[3]) in identities for e in events if e[0] in (2, 4, 5))
    main_reaps = [e for e in events if e[0] == 5 and e[2] == w[8]]
    assert len(main_reaps) == 1 and main_reaps[0][4] == w[9]
    assert w[1] == 2 and w[10] == 1 and w[19] >= w[5]
    assert w[12:16] == (1, 1, 0, 0) and w[17] == 0
    assert w[21:23] == (0, 1) and w[24] == 0
    return {"path": str(path.relative_to(ROOT)), **pin(raw), "header": dict(zip(FIELDS, w)),
            "note": "Header word 1 is status, not a format version; 2 is original publish timeout status.",
            "nested_wall_elapsed_ns": w[19] - w[4],
            "cleanup_wall_elapsed_ns": w[23] - w[19],
            "leader_returncode_signed": signed(w[9]),
            "children": [{"pid": c[0], "starttime_ticks": c[1], "pgrp": c[2], "session": c[3],
                          "parent_pid": c[4], "flags": c[5]} for c in children],
            "events": [{"kind": e[0], "clock_ns": e[1], "pid": e[2], "a": e[3], "b_u64": e[4],
                        "returncode_signed_if_reap": signed(e[4]) if e[0] == 5 else None} for e in events],
            "all_identity_reap_pairs_exact": True, "original_success": False,
            "failure": "Original request deadline reached; cleanup completed within the original 3 seconds."}


def main():
    source = (ROOT / "official-source/generate_hia_cold_replay_owner.py").read_bytes()
    assert pin(source)["git_blob"] == SOURCE_SHA
    records = [decode(p) for p in sorted(ROOT.glob("*/**/cold/process-owner.receipt"))]
    assert len(records) == 2
    report = {"schema": "hia.f20.original-ci-owner-readback.v1", "official_owner_source": pin(source),
              "execution": "Read existing source and receipt bytes only; no native invocation.", "receipts": records}
    (ROOT / "owner-decoded.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps([{k: r[k] for k in ("path", "nested_wall_elapsed_ns", "cleanup_wall_elapsed_ns",
                                       "leader_returncode_signed", "all_identity_reap_pairs_exact")} for r in records]))


if __name__ == "__main__":
    main()
