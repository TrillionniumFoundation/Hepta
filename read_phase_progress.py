"""Diagnostic readback of existing failed CI bytes, never qualification execution.

The official pure specification decode() AST is used without importing its module
or native Codec class. Journals are streamed in bounded chunks; each complete
node reconstructs its original plan bytes. Partial files stay explicitly partial.
This report does not replace the original whole cold acceptance gate.
"""
import argparse
import ast
from collections import Counter, deque
import hashlib
import json
from pathlib import Path
import struct
import time
import zipfile

ROOT = Path(__file__).resolve().parent
CODEC_BLOB = "5ee1ef7bf39559a083ce61c1777e4104442356b9"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def codec():
    raw = (ROOT / "official-source/qualify_hia_cold_qualification_codec_lz.py").read_bytes()
    assert pin(raw)["git_blob"] == CODEC_BLOB
    tree = ast.parse(raw)
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "decode"]
    assert len(nodes) == 1
    body = ast.Module(body=nodes, type_ignores=[])
    scope = {"struct": struct, "OLD": b"HIAQAZ01", "NEW": b"HIAQAZ02",
             "MAX_RAW": 65504, "MAX_ENCODED": 65536}
    exec(compile(body, "exact-official-data-only-decode", "exec"), scope)
    return scope["decode"], pin(raw)


class Records:
    def __init__(self, expected):
        self.expected = expected
        self.plan = hashlib.sha256(b"HIAQPL01" + struct.pack("<3Q", expected["node_count"], 0, 0))
        self.header = bytearray()
        self.current = None
        self.plan_left = self.result_left = 0
        self.plan_prefix = bytearray()
        self.result_prefix = bytearray()
        self.count = self.logical_bytes = 0
        self.ops = Counter()
        self.tail = deque(maxlen=8)
        self.failures = []
        self.result_hash = None

    def consume(self, block):
        self.logical_bytes += len(block)
        at = 0
        while at < len(block):
            if self.current is None:
                amount = min(64 - len(self.header), len(block) - at)
                self.header += block[at:at + amount]
                at += amount
                if len(self.header) < 64:
                    continue
                h = struct.unpack("<8Q", self.header)
                assert h[0] == int.from_bytes(b"HIAQJL01", "little")
                assert h[1] == self.count and 1 <= h[2] <= 17 and h[3] <= 4096
                assert h[4] <= 128 and h[5] <= 1048576 and h[6] <= 9223372036853726207
                self.current = h
                self.plan_left = h[4] * 8 + h[5]
                self.result_left = h[6]
                self.plan.update(struct.pack("<4Q", *h[2:6]))
                self.plan_prefix = bytearray()
                self.result_prefix = bytearray()
                self.result_hash = hashlib.sha256()
                self.header.clear()
            if self.plan_left:
                amount = min(self.plan_left, len(block) - at)
                part = block[at:at + amount]
                self.plan.update(part)
                if len(self.plan_prefix) < 1200:
                    self.plan_prefix += part[:1200 - len(self.plan_prefix)]
                self.plan_left -= amount
                at += amount
            if not self.plan_left and self.result_left:
                amount = min(self.result_left, len(block) - at)
                part = block[at:at + amount]
                self.result_hash.update(part)
                if len(self.result_prefix) < 256:
                    self.result_prefix += part[:256 - len(self.result_prefix)]
                self.result_left -= amount
                at += amount
            if not self.plan_left and not self.result_left:
                h = self.current
                arg_bytes = h[4] * 8
                row = {"index": h[1], "op": h[2], "id": h[3], "args_count": h[4],
                       "payload_bytes": h[5], "result_bytes": h[6], "failure": h[7],
                       "args": list(struct.unpack_from("<" + "Q" * h[4], self.plan_prefix)),
                       "payload_prefix_hex": bytes(self.plan_prefix[arg_bytes:arg_bytes + 128]).hex(),
                       "result_prefix_hex": bytes(self.result_prefix).hex(),
                       "result_sha256": self.result_hash.hexdigest()}
                self.tail.append(row)
                if h[7]:
                    self.failures.append(row)
                self.ops[h[2]] += 1
                self.count += 1
                self.current = None

    def report(self):
        complete = self.current is None and not self.header
        return {"complete_record_count": self.count, "expected_node_count": self.expected["node_count"],
                "logical_bytes": self.logical_bytes, "records_end_at_boundary": complete,
                "partial_header_bytes": len(self.header),
                "partial_record_header": list(self.current) if self.current else None,
                "partial_plan_bytes_remaining": self.plan_left,
                "partial_result_bytes_remaining": self.result_left,
                "reconstructed_plan_sha256": self.plan.hexdigest(),
                "complete_plan_pin_matches": complete and self.count == self.expected["node_count"]
                    and self.plan.hexdigest() == self.expected["plan_sha256"],
                "failure_records": self.failures, "operation_counts": dict(self.ops),
                "last_complete_records": list(self.tail)}


def journal(raw, expected, decode):
    records = Records(expected)
    at = chunks = backrefs = 0
    prior = {}
    recent = {}
    modes = Counter()
    error = None
    try:
        while at < len(raw):
            if len(raw) - at < 32:
                raise ValueError("partial encoded chunk header")
            magic, size, payload, mode = struct.unpack_from("<8s3Q", raw, at)
            assert 0 < size <= 65504
            end = at + 32 + payload
            if end > len(raw):
                raise ValueError("partial encoded chunk payload")
            if magic == b"HIAQAZ03":
                assert payload == 8 and mode == 3
                offset, = struct.unpack_from("<Q", raw, at + 32)
                assert offset in prior and offset < at and at - offset >= 64
                prior_size, prior_end = prior[offset]
                assert prior_size == size and prior_end <= at and prior_end - offset >= 64
                decoded = recent.get(offset)
                if decoded is None:
                    decoded = decode(raw[offset:prior_end])
                backrefs += 1
            else:
                assert magic in (b"HIAQAZ01", b"HIAQAZ02")
                decoded = decode(raw[at:end])
                prior[at] = (size, end)
                recent[at] = decoded
                if len(recent) > 64:
                    del recent[next(iter(recent))]
            assert len(decoded) == size
            records.consume(decoded)
            modes[str(mode)] += 1
            chunks += 1
            at = end
    except (ValueError, AssertionError, struct.error) as exc:
        error = type(exc).__name__ + ": " + str(exc)
    return {**pin(raw), "encoded_chunks": chunks, "backref_chunks": backrefs,
            "modes": dict(modes), "encoded_bytes_consumed": at, "encoded_bytes_remaining": len(raw) - at,
            "decode_error": error, **records.report()}


def archive(raw, expected, z, directory):
    if not raw:
        return {**pin(raw), "structurally_complete": False, "state": "created_empty"}
    at = 64
    members = []
    error = None
    try:
        assert len(raw) >= 64 and raw[:8] == b"HIAQAR01"
        count, nodes, plan_bytes = struct.unpack_from("<3Q", raw, 8)
        assert 1 <= count <= 4096 and nodes == expected["node_count"]
        assert raw[32:64].hex() == expected["plan_sha256"] and 32 <= plan_bytes <= 67108864
        for _ in range(count):
            assert len(raw) - at >= 176
            length, size = struct.unpack_from("<2Q", raw, at)
            digest = raw[at + 16:at + 48].hex()
            name_bytes = raw[at + 48:at + 176]
            assert 0 < length < 128 and name_bytes[length:] == bytes(128 - length)
            name = name_bytes[:length].decode("ascii")
            assert "/" not in name and name not in (".", "..")
            at += 176
            assert size <= len(raw) - at
            data = memoryview(raw)[at:at + size]
            assert hashlib.sha256(data).hexdigest() == digest
            matching = z.read(directory + name)
            assert len(matching) == size and hashlib.sha256(matching).hexdigest() == digest
            members.append({"name": name, "bytes": size, "sha256": digest, "matches_original_standalone_file": True})
            at += size
        assert at == len(raw)
        assert [m["name"] for m in members] == sorted({m["name"] for m in members})
    except (ValueError, AssertionError, struct.error, KeyError) as exc:
        error = type(exc).__name__ + ": " + str(exc)
    return {**pin(raw), "structurally_complete": error is None, "parse_error": error,
            "bytes_parsed": at, "members": members}


def run(kind, decode, decoder_pin):
    began = time.monotonic_ns()
    catalog = json.loads((ROOT / (kind + "-phase-catalog.json")).read_bytes())
    report = {"schema": "hia.f20.original-ci-phase-progress.v1", "kind": kind,
              "decoder_source": decoder_pin, "catalog": catalog,
              "scope": "Read original failed artifacts only. No native execution or original acceptance claim.",
              "phases": []}
    with zipfile.ZipFile(ROOT / (kind + ".zip")) as z:
        names = set(z.namelist())
        cold = next(n.rsplit("/", 1)[0] + "/" for n in names if n.endswith("/cold/process-owner.receipt"))
        q = cold + "qualification/"
        report["final_cold_report_present"] = cold + "final-cold.json" in names
        report["generation_index_paths"] = sorted(n for n in names if n.endswith(".generations.json"))
        for index, expected in enumerate(catalog["phase_catalog"]):
            identity = expected["id"]
            jpath = q + identity + "/evidence.hiaqj"
            apath = q + identity + ".hiaqar"
            row = {"order": index, **expected, "journal_path": jpath, "archive_path": apath,
                   "journal_present": jpath in names, "archive_present": apath in names}
            if jpath in names:
                row["journal"] = journal(z.read(jpath), expected, decode)
            if apath in names:
                row["archive"] = archive(z.read(apath), expected, z, q + identity + "/")
            if not row["journal_present"] and not row["archive_present"]:
                row["observed_state"] = "no_retained_phase_output"
            elif row.get("archive", {}).get("structurally_complete") and row.get("journal", {}).get("complete_plan_pin_matches"):
                row["observed_state"] = "complete_archive_and_full_plan_journal"
            elif row.get("journal", {}).get("complete_plan_pin_matches"):
                row["observed_state"] = "full_plan_journal_archive_incomplete_or_absent"
            else:
                row["observed_state"] = "partial_or_failed_journal"
            report["phases"].append(row)
            print(kind, index, identity, row["observed_state"],
                  row.get("journal", {}).get("complete_record_count"), flush=True)
        report["states"] = dict(Counter(p["observed_state"] for p in report["phases"]))
        report["full_journal_nodes"] = sum(p["node_count"] for p in report["phases"] if p.get("journal", {}).get("complete_plan_pin_matches"))
        report["retained_complete_journal_records"] = sum(p.get("journal", {}).get("complete_record_count", 0) for p in report["phases"])
    report["reader_elapsed_ns"] = time.monotonic_ns() - began
    path = ROOT / (kind + "-phase-progress.json")
    path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"kind": kind, "states": report["states"], "full_journal_nodes": report["full_journal_nodes"],
                      "retained_complete_journal_records": report["retained_complete_journal_records"],
                      "reader_elapsed_ns": report["reader_elapsed_ns"]}), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("kind", choices=("formal", "verified"))
    args = parser.parse_args()
    decoder, decoder_pin = codec()
    run(args.kind, decoder, decoder_pin)
