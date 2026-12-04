"""Count original encoded chunks; no execution and no altered journal bytes."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import struct
import zipfile

ROOT = Path(__file__).resolve().parent


def counts(raw):
    offset = 0
    sizes = Counter()
    modes = Counter()
    raw_bytes = 0
    encoded_headers = 0
    physical_min_reads = 0
    while offset < len(raw):
        assert len(raw) - offset >= 32
        magic, size, payload, mode = struct.unpack_from("<8s3Q", raw, offset)
        assert 0 < size <= 65504 and offset + 32 + payload <= len(raw)
        assert magic in (b"HIAQAZ01", b"HIAQAZ02", b"HIAQAZ03")
        assert mode in (0, 1, 2, 3)
        if mode == 3:
            assert magic == b"HIAQAZ03" and payload == 8
            prior, = struct.unpack_from("<Q", raw, offset + 32)
            assert prior < offset and offset - prior >= 64
            physical_min_reads += 4
        else:
            assert magic != b"HIAQAZ03" and payload > 0
            physical_min_reads += 2
        if size <= 64:
            band = "raw_1_through_64"
        elif size <= 256:
            band = "raw_65_through_256"
        elif size <= 1024:
            band = "raw_257_through_1024"
        elif size < 65504:
            band = "raw_1025_through_65503"
        else:
            band = "raw_65504"
        sizes[band] += 1
        modes[str(mode)] += 1
        encoded_headers += 32
        raw_bytes += size
        offset += 32 + payload
    assert offset == len(raw)
    return {"encoded_bytes": len(raw), "encoded_sha256": hashlib.sha256(raw).hexdigest(),
            "complete_chunks": sum(modes.values()), "raw_bytes": raw_bytes,
            "encoded_header_bytes": encoded_headers, "modes": dict(modes),
            "raw_chunk_size_bands": dict(sizes),
            "archive_scan_minimum_pread_calls_from_exact_source": physical_min_reads,
            "archive_scan_clock_checks_from_exact_source": sum(modes.values()),
            "full_64KiB_forward_read_count_arithmetic_only": (len(raw) + 65535) // 65536,
            "complete_forward_stream_read_ahead_with_unchanged_two_backref_reads_arithmetic_only": (len(raw) + 65535) // 65536 + 2 * modes["3"]}


def main():
    report = {"schema": "hia.f20.retained-encoded-chunk-cost-inventory.v1",
              "scope": "Counts of actual retained journal headers. Read/write call counts are static lower bounds from the exact archive/driver state machines, not measured CPU times or a claimed speedup. EOF, short I/O and interruptions may add calls. Every byte and original logical record is retained.",
              "source": {"archive": "991a617a949744a648a3f1def9033f0aaf2f55ea", "driver": "eda61b122aff1cfc5423c4971a4e6340ebc5f55f"},
              "kinds": {}}
    for kind in ("formal", "verified"):
        original = json.loads((ROOT / (kind + "-phase-progress.json")).read_bytes())
        rows = []
        with zipfile.ZipFile(ROOT / (kind + ".zip")) as z:
            for phase in original["phases"]:
                if not phase["journal_present"]:
                    continue
                row = {"id": phase["id"], "order": phase["order"], "observed_state": phase["observed_state"],
                       "journal_path": phase["journal_path"], **counts(z.read(phase["journal_path"]))}
                assert row["encoded_sha256"] == phase["journal"]["sha256"]
                assert row["complete_chunks"] == phase["journal"]["encoded_chunks"]
                assert row["raw_bytes"] == phase["journal"]["logical_bytes"]
                rows.append(row)
        keys = ("encoded_bytes", "complete_chunks", "raw_bytes", "encoded_header_bytes", "archive_scan_minimum_pread_calls_from_exact_source", "archive_scan_clock_checks_from_exact_source", "full_64KiB_forward_read_count_arithmetic_only", "complete_forward_stream_read_ahead_with_unchanged_two_backref_reads_arithmetic_only")
        totals = {key: sum(row[key] for row in rows) for key in keys}
        complete = [row for row in rows if row["observed_state"] == "complete_archive_and_full_plan_journal"]
        completed_totals = {key: sum(row[key] for row in complete) for key in keys}
        completed_totals["complete_archive_count"] = len(complete)
        bands = Counter()
        for row in rows:
            bands.update(row["raw_chunk_size_bands"])
        totals["raw_chunk_size_bands"] = dict(bands)
        report["kinds"][kind] = {"totals_of_retained_journals": totals, "totals_of_completed_archives_only": completed_totals, "phases": rows}
        print(kind, json.dumps({"retained": totals, "complete_archives": completed_totals}), flush=True)
    (ROOT / "journal-chunk-cost-profile.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
