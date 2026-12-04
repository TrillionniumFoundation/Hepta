"""Read retained CLI journals and profile their original recorded process receipts.

This module never executes an artifact or imports HIA producers. It uses only
the already retained pure data decoder, immutable operation records, and the
documented result headers. Missing/incomplete operations receive no invented time.
"""
import argparse
from collections import Counter, defaultdict, deque
import hashlib
import json
from pathlib import Path
import struct
import time
import zipfile

import read_phase_progress as progress

ROOT = Path(__file__).resolve().parent
OWNER_BLOB = "37283df71cac4ed842bd8545f56c7ee159452094"
SUBPROCESS_BLOB = "0a62c83f75cd09333f9bb6ff453811253786df85"
PARTS_BLOB = "6e5efc9050e2540ec34a369998d5561dac576e9b"


def signed(value):
    return value if value < 1 << 63 else value - (1 << 64)


def value_ref(row):
    return {"node_index": row["index"], "operation": row["op"],
            "bytes": row["result_bytes"], "sha256": row["result_sha256"],
            "import_name": row.get("import_name"),
            "prefix_hex": row["result_prefix_hex"][:128]}


class Capture(deque):
    def __init__(self, owner):
        super().__init__(maxlen=8)
        self.owner = owner

    def append(self, row):
        self.owner.record(row)
        super().append(row)


class ProfileRecords(progress.Records):
    def __init__(self, expected):
        super().__init__(expected)
        self.tail = Capture(self)
        self.live = {}
        self.rows = []
        self.calls = []

    def record(self, raw_row):
        row = dict(raw_row)
        op, args = row["op"], row["args"]
        if op in (3, 7, 8, 9, 10, 12, 13, 14, 15, 16, 17):
            referenced = args[:1]
        elif op in (4, 11):
            referenced = args
        elif op == 5:
            referenced = args[:2] + ([args[3]] if args[3] else []) + args[5:]
        elif op == 6:
            referenced = args[:2]
        else:
            referenced = []
        assert all(h in self.live for h in referenced), (row["index"], op, referenced)
        row["parent_nodes"] = [self.live[h]["index"] for h in referenced]
        if op == 1:
            row["import_name"] = bytes.fromhex(row["payload_prefix_hex"]).decode("ascii")
        if op == 5:
            self.calls.append(self.process(row))
        if op == 11:
            for handle in args:
                del self.live[handle]
        if row["id"]:
            assert row["id"] not in self.live, (row["index"], row["id"])
            self.live[row["id"]] = row
        self.rows.append(row)

    def process(self, row):
        args = row["args"]
        image, data = self.live[args[0]], self.live[args[1]]
        head = bytes.fromhex(row["result_prefix_hex"])
        assert len(head) >= 64 and head[:8] == b"HIAQRR01", row["index"]
        words = list(struct.unpack_from("<8Q", head))
        mode = args[4]
        assert words[5] == mode
        assert row["result_bytes"] == 64 + sum(words[i] for i in (1, 2, 3, 4, 6))
        item = {"node_index": row["index"], "operation": 5, "journal_failure": row["failure"],
                "requested_seconds": args[2], "owned_mode": mode,
                "image": value_ref(image), "input": value_ref(data),
                "result_bytes": row["result_bytes"], "result_sha256": row["result_sha256"],
                "result_header_words": words, "input_kind": "direct-kernel-cli" if mode else "other-tool"}
        wire = bytes.fromhex(data["result_prefix_hex"])
        if wire.startswith((b"HIAOBS02", b"HIAOBS03")):
            assert data["op"] == 4 and len(data["parent_nodes"]) == 8
            target = self.rows[data["parent_nodes"][6]]
            source = self.rows[data["parent_nodes"][7]]
            item.update(input_kind="flat-observer" if wire[:8] == b"HIAOBS02" else "linked-observer",
                        observed_program=value_ref(target), observed_source=value_ref(source))
            packet = list(struct.unpack_from("<6Q", wire, 8))
            assert packet[0] == target["result_bytes"] and packet[1] == source["result_bytes"]
            item["observer_packet_words_after_magic"] = packet
        elif wire.startswith((b"HIAQFV01", b"HIAQLV01")):
            item.update(input_kind="flat-checker" if wire[:8] == b"HIAQFV01" else "linked-checker",
                        checker_mode=struct.unpack_from("<Q", wire, 8)[0])
        elif wire.startswith(b"HIAQUT01"):
            item.update(input_kind="byte-utility", utility_mode=struct.unpack_from("<Q", wire, 8)[0])
        elif wire.startswith(b"HIAQCF01"):
            item.update(input_kind="kernel-fault-wrapper", fault_mode=struct.unpack_from("<Q", wire, 8)[0])
        if mode == 0:
            assert words[3] == 128 and len(head) >= 192 and head[64:72] == b"HIASBR01"
            receipt = list(struct.unpack_from("<16Q", head, 64))
            item.update(receipt_kind="HIASBR01", receipt_header_words=receipt,
                        child_returncode=signed(receipt[1]), request_timed_out=receipt[2],
                        child_pid=receipt[4], elapsed_ns=receipt[14])
            request_offset = 64 + sum(words[i] for i in (3, 1, 2, 4))
            if request_offset + 24 <= len(head):
                assert head[request_offset:request_offset + 8] == b"HIASUB01"
                item["retained_request_deadline_ns"] = struct.unpack_from("<Q", head, request_offset + 16)[0]
        else:
            assert mode == 1 and words[3] >= 256 and len(head) == 256 and head[64:72] == b"HIACOR01"
            receipt = list(struct.unpack_from("<24Q", head, 64))
            assert receipt[6] == args[2] and receipt[5] == receipt[4] + args[2] * 1_000_000_000
            assert receipt[19] <= receipt[23] <= receipt[20]
            item.update(receipt_kind="HIACOR01-prefix-for-timing-only", receipt_header_words_0_through_23=receipt,
                        receipt_full_identity_terminal_audit="not performed by this timing profile",
                        status=receipt[1], child_returncode=signed(receipt[9]),
                        request_timed_out=receipt[10], child_pid=receipt[8],
                        elapsed_ns=receipt[19] - receipt[4], cleanup_ns=receipt[23] - receipt[19],
                        start_ns=receipt[4], cleanup_start_ns=receipt[19], report_ns=receipt[23])
        return item

    def report(self):
        grouped = defaultdict(lambda: {"count": 0, "elapsed_ns_sum": 0, "timed_out": 0, "max_elapsed_ns": 0})
        for item in self.calls:
            group = item["input_kind"]
            if "utility_mode" in item:
                group += ":" + str(item["utility_mode"])
            if "checker_mode" in item:
                group += ":" + str(item["checker_mode"])
            aggregate = grouped[group]
            aggregate["count"] += 1
            aggregate["elapsed_ns_sum"] += item["elapsed_ns"]
            aggregate["timed_out"] += bool(item["request_timed_out"])
            aggregate["max_elapsed_ns"] = max(aggregate["max_elapsed_ns"], item["elapsed_ns"])
        return {**super().report(), "process_calls": self.calls, "operation_records": self.rows,
                "process_call_groups": dict(grouped),
                "recorded_process_elapsed_ns_sum": sum(c["elapsed_ns"] for c in self.calls),
                "largest_recorded_process_calls": sorted(self.calls, key=lambda c: c["elapsed_ns"], reverse=True)[:12]}


def main(kind):
    began = time.monotonic_ns()
    decoder, decoder_pin = progress.codec()
    source_pins = {}
    for name, expected in (("generate_hia_cold_replay_owner.py", OWNER_BLOB),
                           ("generate_hia_subprocess.py", SUBPROCESS_BLOB),
                           ("hia_cold_qualification_plan_parts.py", PARTS_BLOB)):
        raw = (ROOT / "official-source" / name).read_bytes()
        assert progress.pin(raw)["git_blob"] == expected
        source_pins[name] = progress.pin(raw)
    catalog = json.loads((ROOT / (kind + "-phase-catalog.json")).read_bytes())
    report = {"schema": "hia.f20.original-cli-recorded-process-times.v1", "kind": kind,
              "scope": "Pure data readback of original retained journals; no artifact execution or qualification rerun.",
              "clock_scope": "Elapsed receipt times include the original subprocess execution; sums are within each sequential phase. Phases overlap, so sums across phases are not a wall-time decomposition. Missing records have no inferred elapsed time.",
              "decoder_source": decoder_pin, "receipt_and_wire_sources": source_pins, "phases": []}
    old_records = progress.Records
    try:
        progress.Records = ProfileRecords
        with zipfile.ZipFile(ROOT / (kind + ".zip")) as z:
            for expected in catalog["phase_catalog"]:
                if expected["id"] not in ("original-cli", "modified-cli"):
                    continue
                path = next(n for n in z.namelist() if n.endswith("/qualification/" + expected["id"] + "/evidence.hiaqj"))
                raw = z.read(path)
                result = progress.journal(raw, expected, decoder)
                assert result["decode_error"] is None and result["encoded_bytes_remaining"] == 0
                report["phases"].append({**expected, "journal_path": path, "profile": result})
                print(json.dumps({"kind": kind, "phase": expected["id"], "records": result["complete_record_count"],
                                  "call_count": len(result["process_calls"]), "groups": result["process_call_groups"],
                                  "top_calls": [{k: c.get(k) for k in ("node_index", "input_kind", "elapsed_ns", "child_returncode", "request_timed_out", "observed_source")} for c in result["largest_recorded_process_calls"][:6]]}), flush=True)
    finally:
        progress.Records = old_records
    report["reader_elapsed_ns"] = time.monotonic_ns() - began
    destination = ROOT / (kind + "-cli-process-profile.json")
    destination.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"report": destination.name, **progress.pin(destination.read_bytes()), "reader_elapsed_ns": report["reader_elapsed_ns"]}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("formal", "verified"))
    main(parser.parse_args().kind)
