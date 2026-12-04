#!/usr/bin/env python3
"""Reconcile the complete, pinned text output of the original cold byte reader.

This reads data only. It does not run any product, replay any original job, or
grant installation qualification. The large original ZIP was read by the
separately frozen CI inspector; this second stage checks its returned full
inventory, source map, raw owner bytes, all 67 run tables and report links.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import struct
import time
import zipfile
from pathlib import Path


HEAD = "85a66ead02ef996a2988be86e8522a2afe434549"
TREE = "1bf17dacfd25c56bc6f08ee8aa68d4ccb970ca2b"
TEXT_ZIP_SIZE = 4924295
TEXT_ZIP_SHA = "2c34471efdfd28fadffce45b605eea941bbd56b77b06febc0da752a950e05c7c"
EXPECTED_SHA = "e7df2c572fe3c43cb1a0a1e7ccbfb1cea5d767325bb7ed0250f7b69800568f02"
COMPILER_SHA = "acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9"


def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def blob(raw: bytes) -> str:
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def checked(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def pin(raw: bytes) -> dict:
    return {"bytes": len(raw), "sha256": sha(raw), "git_blob": blob(raw)}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", required=True, type=Path)
    parser.add_argument("--expected", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    started = time.monotonic_ns()
    archive_raw = args.archive.read_bytes()
    expected_raw = args.expected.read_bytes()
    checked(len(archive_raw) == TEXT_ZIP_SIZE and sha(archive_raw) == TEXT_ZIP_SHA,
            "returned text artifact complete pin mismatch")
    checked(sha(expected_raw) == EXPECTED_SHA, "frozen expected source map mismatch")
    expected = json.loads(expected_raw)
    files: dict[str, bytes] = {}
    with zipfile.ZipFile(args.archive) as archive:
        entries = archive.infolist()
        checked(len(entries) == len({row.filename for row in entries}) == 76,
                "returned text artifact has an unexpected file inventory")
        for row in entries:
            checked(not row.is_dir(), "unexpected directory entry")
            checked(not Path(row.filename).is_absolute() and ".." not in Path(row.filename).parts,
                    "non-relative text member")
            files[row.filename] = archive.read(row)  # Full ZIP CRC verification.

    def raw(name: str) -> bytes:
        return files["readback/" + name]

    def document(name: str):
        return json.loads(raw(name))

    report = document("READBACK.json")
    inventory = document("COMPLETE-INVENTORY.json")
    sources = document("SOURCE-READBACK.json")
    catalog = document("PLAN-CATALOG.json")
    metadata = document("ORIGINAL-METADATA.json")
    owners = document("OWNERS.json")
    checked(report["source"] == {"head": HEAD, "tree": TREE} == expected["source"],
            "original source identity mismatch")
    checked(report["artifact"] == expected["artifact"], "original artifact mismatch")
    checked(report["readback_complete"] is True and report["input_unchanged"] is True
            and report["whole_zip_bytes_verified"] is True, "incomplete original byte read")
    checked(report["native_images_executed"] == report["jobs_replayed"] == 0
            and report["budgets_changed"] is False, "observer scope mismatch")
    checked(report["qualification"] is False and report["source_qualification_claimed"] is False
            and report["complete_cold_boundary"]["installation_authority_granted"] is False,
            "observer must not grant product qualification")
    checked(report["archive_errors"] == report["decode_errors"] == report["absent_phases"] == [],
            "original partial or rejected evidence remains")
    checked(len(inventory) == report["whole_member_count"] == 4684, "original ZIP member count")
    checked(sum(row["bytes"] for row in inventory.values()) == report["whole_member_bytes"]
            == 2145854800, "original complete member bytes")
    for field in ("inventory", "catalog", "original_metadata", "source_readback"):
        reference = report[field]
        actual = raw(reference["name"])
        checked(len(actual) == reference["bytes"] and sha(actual) == reference["sha256"],
                "returned report reference mismatch: " + field)
    checked(owners == report["owners"], "raw owner projection differs from complete report")

    checked(set(sources) == set(expected["sources"]) and len(sources) == report["source_count"] == 1910,
            "source closure mismatch")
    checked(sum(row["bytes"] for row in sources.values()) == report["source_bytes"] == 346761421,
            "source complete bytes mismatch")
    for path, row in sources.items():
        want = expected["sources"][path]
        for field in ("bytes", "sha256", "git_blob"):
            checked(row[field] == want[field], "source mismatch: " + path + " / " + field)
        checked(row["expected_git_mode"] == want["git_mode"], "expected source Git mode")
        # The original exported files are read-only; do not call their 0400
        # filesystem mode identical to the 100644 Git source mode.
        actual_member = inventory[row["member"]]
        checked(all(row[key] == actual_member[key] for key in actual_member),
                "source to original member mismatch: " + path)

    for label, owner in owners.items():
        owner_raw = bytes.fromhex(owner["raw_hex"])
        checked(owner_raw[:8] == b"HIACOR01", "original owner magic")
        checked(len(owner_raw) == owner["bytes"] and sha(owner_raw) == owner["sha256"],
                "complete owner raw bytes mismatch")
        words = list(struct.unpack_from("<32Q", owner_raw))
        checked(words == owner["header_words"], "owner header decode mismatch")
        checked(words[6:8] == [180, 3000000000] and words[5] - words[4] == 180000000000,
                "original absolute owner interval changed")
        checked(owner["returncode"] == 0 and owner["status"] == 0
                and owner["timed_out"] is False and owner["echild"] is True and owner["remaining"] == 0,
                "owner did not complete successfully")
        checked(owner["work_ns"] == words[19] - words[4] <= 180000000000,
                "owner original work duration")
        checked(owner["cleanup_ns"] == words[23] - words[19] <= 3000000000,
                "owner original cleanup duration")
        entry = inventory[owner["member"]]
        checked(all(entry[k] == pin(owner_raw)[k] for k in ("bytes", "sha256", "git_blob")),
                "raw owner to original ZIP member mismatch")

    cold_phases = [row for row in report["phases"] if row["scope"] == "cold"]
    construction = [row for row in report["phases"] if row["scope"] == "construction"]
    planned = {row["id"]: row for row in catalog}
    checked(len(catalog) == len(planned) == len(cold_phases) == report["planned_phases"] == 60,
            "original sixty-phase domain mismatch")
    checked(len(construction) == 7 and {row["phase"] for row in construction}
            == {"s" + str(i) for i in range(7)}, "seven-stage construction mismatch")
    checked(len({row["phase"] for row in cold_phases}) == 60
            and {row["phase"] for row in cold_phases} == set(planned), "phase identity mismatch")
    checked(sum(row["node_count"] for row in catalog) == report["planned_nodes"] == 479882,
            "original node domain mismatch")
    run_tables = []
    for phase in report["phases"]:
        checked(phase["diagnostic_complete"] is True and phase["partial_physical_chunk"] is None
                and phase["partial_record"] is None, "partial original phase: " + phase["phase"])
        entry = inventory[phase["member"]]
        checked(phase["physical_bytes"] == phase["complete_physical_bytes"] == entry["bytes"]
                and phase["physical_sha256"] == entry["sha256"], "journal physical mismatch")
        if phase["scope"] == "cold":
            checked(phase["complete_records"] == planned[phase["phase"]]["node_count"],
                    "phase original node count")
        table_pin = phase["runs_file"]
        table_raw = raw(table_pin["name"])
        checked(len(table_raw) == table_pin["bytes"] and sha(table_raw) == table_pin["sha256"],
                "complete run table pin mismatch")
        rows = json.loads(table_raw)
        checked(len(rows) == phase["complete_run_records"], "original child run count mismatch")
        checked(sum(row["elapsed_ns"] for row in rows) == phase["complete_target_elapsed_ns"],
                "original child elapsed sum mismatch")
        checked(sum(row["cleanup_ns"] or 0 for row in rows) == phase["complete_target_cleanup_ns"],
                "original child cleanup sum mismatch")
        indices = [row["index"] for row in rows]
        checked(indices == sorted(set(indices)), "original child indices are not unique and ordered")
        run_tables.append({"scope": phase["scope"], "phase": phase["phase"],
                           "complete_records": phase["complete_records"], "run_count": len(rows),
                           "file": table_pin, "child_elapsed_ns": phase["complete_target_elapsed_ns"]})
    archives = report["phase_archives"]
    checked(len(archives) == len({row["phase"] for row in archives}) == 60
            and {row["phase"] for row in archives} == set(planned), "sealed phase domain mismatch")
    for archive in archives:
        checked(archive["complete_byte_inventory_verified"] is True, "incomplete sealed archive")
        plan = planned[archive["phase"]]
        checked(archive["plan_sha256"] == plan["plan_sha256"]
                and archive["node_count"] == plan["node_count"], "sealed archive plan mismatch")
        entry = inventory[archive["member"]]
        checked(all(entry[k] == archive[k] for k in entry), "archive original ZIP member mismatch")
        prefix = archive["member"][:-len(".hiaqar")] + "/"
        for name, member in archive["members"].items():
            checked(member["ordinary_member_present"] is True, "sealed member ordinary copy missing")
            actual = inventory[prefix + name]
            checked(actual["bytes"] == member["bytes"] and actual["sha256"] == member["sha256"],
                    "sealed versus ordinary full member mismatch")
    for generation in ("B1", "B2", "B3"):
        checked(report["compiler_generations"][generation]
                == {"bytes": 641344, "sha256": COMPILER_SHA}, "compiler complete byte identity")
        entry = inventory["cold-chain/cold/qualification/base/" + generation + ".flat"]
        checked(entry["bytes"] == 641344 and entry["sha256"] == COMPILER_SHA,
                "compiler original ZIP member mismatch")
    for name, row in metadata.items():
        entry = inventory[name]
        checked(all(entry[k] == row[k] for k in entry), "original metadata inventory mismatch")
    outcomes = metadata["ci-outcomes.json"]["original"]
    checked(outcomes["expected_head"] == HEAD and len(outcomes["steps"]) == 13
            and all(v == {"conclusion": "success", "outcome": "success"}
                    for v in outcomes["steps"].values()), "original CI outcomes mismatch")
    current = metadata["current-cold-readback.json"]["original"]
    checked(current["source_head"] == HEAD and current["passed"] is True
            and current["scope"] == "NATIVE_COLD_COMPILER_ONLY"
            and current["nested_wall_elapsed_ns"] == owners["cold"]["work_ns"]
            and current["cleanup_wall_elapsed_ns"] == owners["cold"]["cleanup_ns"],
            "original current report versus actual owner mismatch")
    final = metadata["cold-chain/cold/final-cold.json"]["original"]
    checked(len(final["checks"]) == 14 and all(v is True for v in final["checks"].values()),
            "original fourteen checks incomplete")
    checked(final["source_manifest"] == {k: v["sha256"] for k, v in sources.items()},
            "final cold report source map mismatch")
    checked(args.archive.read_bytes() == archive_raw and args.expected.read_bytes() == expected_raw,
            "readback inputs changed")
    result = {
        "schema": "hepta.hia.front-word-returned-evidence-crosscheck.v1", "passed": True,
        "source": report["source"], "original_artifact": report["artifact"],
        "returned_artifact": {"artifact_id": 15841082161, **pin(archive_raw)},
        "original_members": len(inventory), "original_member_bytes": report["whole_member_bytes"],
        "complete_source_count": len(sources), "complete_source_bytes": report["source_bytes"],
        "complete_cold_phases": 60, "complete_sealed_archives": 60, "original_nodes": 479882,
        "original_checks": final["checks"], "original_compilers": report["compiler_generations"],
        "owners": {k: {f: v[f] for f in ("sha256", "bytes", "returncode", "timed_out", "echild",
                    "remaining", "work_ns", "cleanup_ns")} for k, v in owners.items()},
        "complete_run_tables": run_tables,
        "cold_run_count": sum(v["run_count"] for v in run_tables if v["scope"] == "cold"),
        "construction_run_count": sum(v["run_count"] for v in run_tables if v["scope"] == "construction"),
        "all_returned_files": {name: pin(value) for name, value in files.items()},
        "elapsed_ns": time.monotonic_ns() - started,
        "native_images_executed": 0, "jobs_replayed": 0, "budgets_changed": False,
        "scope": "post-read-only cross-binding of original complete CI byte-reader output",
        "large_original_archive_read_by": {"commit": "08871a73a440894aa3966835109a3d8a128b50cd",
                                           "run": 47333843972, "job": 145044042511},
        "installation_authority_granted": False, "whole_native_delivery_qualified": False,
        "elapsed_sums_are_not_wall_time": True,
    }
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: result[k] for k in ("passed", "complete_cold_phases", "complete_sealed_archives",
          "original_nodes", "cold_run_count", "construction_run_count", "complete_source_count",
          "original_members", "original_member_bytes", "elapsed_ns", "native_images_executed")}))


if __name__ == "__main__":
    main()
