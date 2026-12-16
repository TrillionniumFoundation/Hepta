"""Pure data decoder for the original 49869637611 HIACOR01 receipt.

This imports only the Python standard library. The fixed product author is read
as bytes, never imported or executed. The first in-memory reader mislabeled
identity/header words; its actual output is retained as ATTEMPT001 below.
"""
import hashlib
import json
import pathlib
import struct

ROOT = pathlib.Path(__file__).resolve().parent
SOURCE = "352d4edc034859c31fc18eb33c47b36e7d79ee65"
PRODUCER = (28345, "cc5a678d05c20cbf4e835ca3209dc4774f8bbccfd2bce2157a822ddec89428b1",
            "66381098f066c542fa45d2f014547269ca998a63")
RECEIPT = (848, "89a575b0c1ef885052bbaf29f6eb86b876ace1448fc56f77ef7b0ae07886761b",
           "3ea0beb2410a0996215c0832d2b3b085c9789934")


def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest())


def check(raw, expected):
    result = pin(raw)
    assert tuple(result.values()) == expected, (result, expected)
    return result


def write_json(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
    if path.exists():
        assert path.read_bytes() == raw, str(path)
    else:
        path.write_bytes(raw)
    return pin(raw)


def signed(word):
    return word - (1 << 64) if word >= (1 << 63) else word


def main():
    producer = (ROOT / "reader-inputs/generate_hia_cold_replay_owner.py").read_bytes()
    producer_pin = check(producer, PRODUCER)
    raw = (ROOT / "selected/chain/cold/process-owner.receipt").read_bytes()
    receipt_pin = check(raw, RECEIPT)
    text = producer.decode()
    for snippet in [
        "put(w, at + 8, get(w, 224))\n    put(w, at + 16, get(w, 208))\n    put(w, at + 24, get(w, 216))\n    put(w, at + 32, get(w, 200))",
        "if field == 1:\n                put(w, 200, value)",
        "if field == 2:\n                put(w, 208, value)",
        "if field == 3:\n                put(w, 216, value)",
        "if field == 19:\n                put(w, 224, value)",
        "if p == 411:\n        if get(w, 128) != 0:\n            put(w, 88, 411)\n        else:\n            put(w, 72, 1)",
        "if r == get(w, 40):\n            put(w, 48, code)\n            put(w, 304, 1)",
    ]:
        assert snippet in text, snippet
    names = ["magic", "status", "owner_pid", "request_parent_pid", "started_ns",
             "deadline_ns", "timeout_seconds", "cleanup_budget_ns", "leader_pid",
             "leader_returncode_raw", "deadline_expired", "leader_terminal_notice",
             "final_empty_scan", "kernel_echild", "internal_error_phase", "external_signal",
             "event_count", "event_overflow", "identity_count", "cleanup_started_ns",
             "cleanup_deadline_ns", "cleanup_expired", "leader_reaped", "report_time_ns",
             "final_owned_count", "max_owned_scan", "max_identities_and_events",
             "max_proc_stat_bytes", "format_version", "reserved29", "reserved30", "reserved31"]
    words = list(struct.unpack_from("<32Q", raw))
    assert raw[:8] == b"HIACOR01"
    header = dict(zip(names, words))
    header["magic"] = raw[:8].decode()
    header["leader_returncode"] = signed(header["leader_returncode_raw"])
    assert words[28] == 1 and words[29:] == [0, 0, 0]
    assert words[25:28] == [4096, 16384, 65536]
    count = words[18]
    events_n = words[16]
    assert len(raw) == 256 + count * 48 + events_n * 40
    identities = []
    for i in range(count):
        row = struct.unpack_from("<6Q", raw, 256 + 48 * i)
        identities.append(dict(zip(["pid", "starttime_ticks", "pgrp", "session",
                                    "parent_pid_at_capture", "flags"], row)))
    events = []
    for i in range(events_n):
        row = struct.unpack_from("<5Q", raw, 256 + 48 * count + 40 * i)
        event = dict(zip(["kind", "monotonic_ns", "pid", "a", "b_raw"], row))
        if row[0] == 5:
            event["wait_returncode"] = signed(row[4])
        events.append(event)
    assert len({(x["pid"], x["starttime_ticks"]) for x in identities}) == count
    assert all(x["parent_pid_at_capture"] == words[2] for x in identities)
    assert all(words[4] <= x["monotonic_ns"] <= words[23] for x in events)
    result = {
        "schema": "hepta.audit.cold-owner-receipt-static-decode.v2",
        "source_commit": SOURCE, "producer": producer_pin, "receipt": receipt_pin,
        "header": header, "header_words_raw": words, "identities": identities, "events": events,
        "field_provenance": {
            "identity_order": "remember(): [w192,w224,w208,w216,w200,flags] = pid,starttime,pgrp,session,parent,flags",
            "word11": "w64: waitid leader terminal notification observed before cleanup",
            "word12": "w72: final owned-child scan empty",
            "word14": "w88: internal error phase, not a terminal boolean",
            "word15": "w96: signalfd signal number",
            "word22": "w304: original leader reaped during cleanup",
            "event5_b": "signed wait return code encoded modulo 2^64",
        },
        "derived": {"workload_window_ns": words[5] - words[4],
                    "observed_stop_minus_start_ns": words[19] - words[4],
                    "cleanup_duration_ns": words[23] - words[19],
                    "total_owner_observed_ns": words[23] - words[4]},
        "scope": "Only original data decode against fixed author bytes; original timeout remains FAIL. No project import, process creation, or product rerun.",
    }
    attempt = ROOT / "OWNER_DECODE_ATTEMPT001.json"
    original = ROOT / "OWNER_DECODE.json"
    if original.exists() and not attempt.exists():
        old = json.loads(original.read_text())
        assert old["schema"] == "hepta.audit.cold-owner-receipt-static-decode.v1"
        original.rename(attempt)
    if attempt.exists():
        result["prior_data_reader_correction"] = {
            "original_output": pin(attempt.read_bytes()),
            "reason": "Initial data reader mislabeled identity parent/pgrp/session and four header semantics; raw bytes and time arithmetic were unchanged. This v2 follows the complete fixed author.",
            "product_execution_repeated": False,
        }
    rp = write_json(original, result)
    chain = json.loads((ROOT / "selected/chain/qualification.json").read_text())
    row = chain["commands"][0]
    assert len(chain["commands"]) == 1 and chain["passed"] is False
    assert row["label"] == "full-cold" and row["returncode"] == 1
    assert row["terminal"] and row["leader_terminal"] and row["process_group_terminal"]
    assert words[1] == 2 and words[10] == 1 and signed(words[9]) == 124
    assert words[7] == 3000000000 and words[5] - words[4] == 180000000000
    assert words[12] == words[13] == words[22] == 1
    assert words[14] == words[15] == words[17] == words[21] == words[24] == 0
    failure = {
        "schema": "hepta.audit.cold-first-failure.v1", "source_commit": SOURCE,
        "original_result": "FAIL", "native_owner_result": "ORIGINAL_180_SECOND_DEADLINE_EXPIRED",
        "owner_decode": rp, "raw_receipt": receipt_pin,
        "full_cold_call_elapsed_ns": row["elapsed_ns"],
        "outer_call_timeout_seconds": row["observer_timeout_seconds"],
        "native_owner": {k: header[k] for k in ["status", "deadline_expired", "leader_returncode",
            "leader_terminal_notice", "final_empty_scan", "kernel_echild", "leader_reaped",
            "internal_error_phase", "external_signal", "cleanup_expired", "event_overflow"]},
        "timing": result["derived"],
        "limits_preserved": {"work_seconds": 180, "cleanup_seconds": 3, "outer_seconds": 360},
        "interpretation": "The original native owner reached its own fixed deadline; outer 360-second observer did not expire. This receipt does not identify the last semantic node or a CPU bottleneck. Those require separate original journal/trace data. The chain flag native_descendants_only was not certified because its earlier rc==0 assertion failed.",
        "post_stages_executed": False, "product_rerun": False,
    }
    fp = write_json(ROOT / "FIRST_FAILURE.json", failure)
    print(json.dumps({"owner_decode": rp, "first_failure": fp, "timing": result["derived"],
                      "identity_order_corrected": True, "original_result": "FAIL"}, sort_keys=True))


if __name__ == "__main__":
    main()
