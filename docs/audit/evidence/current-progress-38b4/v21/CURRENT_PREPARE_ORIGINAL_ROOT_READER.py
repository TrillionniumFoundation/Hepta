"""Independent data-only readback of the one retained normal preparation run."""
from pathlib import Path
import gzip
import hashlib
import io
import json
import struct
import zipfile

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def unique(rows):
    value = {}
    for key, item in rows:
        if key in value:
            raise ValueError("duplicate JSON key: " + key)
        value[key] = item
    return value

def document(raw):
    return json.loads(raw, object_pairs_hook=unique)

def tree(rows):
    root = {}
    for row in rows:
        parts = row["path"].split("/")
        assert all(p and p not in (".", "..") for p in parts)
        at = root
        for part in parts[:-1]:
            at = at.setdefault(part, {})
        assert parts[-1] not in at
        at[parts[-1]] = (row["mode"], row["git_blob"])
    def walk(at):
        entries = []
        for name, value in at.items():
            is_directory = isinstance(value, dict)
            mode, digest = ("40000", walk(value)) if is_directory else value
            entries.append(((name + ("/" if is_directory else "")).encode(),
                            mode.encode() + b" " + name.encode() + b"\0" + bytes.fromhex(digest)))
        raw = b"".join(item[1] for item in sorted(entries))
        return hashlib.sha1(b"tree " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
    return walk(root)

def check_pin(raw, expected):
    actual = pin(raw)
    assert all(actual[key] == expected[key] for key in ("bytes", "sha256"))
    if "git_blob" in expected:
        assert actual["git_blob"] == expected["git_blob"]

def main():
    archive = (ROOT / "original.zip").read_bytes()
    assert pin(archive) == {"bytes": 29634351,
        "sha256": "289f6e005b828bc92809e5bb9770f9c0b3b0de88843f48949020b39dca1b6ea6",
        "git_blob": "387d53c5a6cb9bfaa9caafef22731dac4ed96c5e"}
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        assert len(z.namelist()) == len(set(z.namelist())) == 108
        data = {name: z.read(name) for name in z.namelist()}
    assert sum(map(len, data.values())) == 35405457
    outer, inner = map(document, (data["RESULT.json"], data["preparation/report.json"]))
    assert outer["status"] == "PASS" and inner["passed"] is True
    assert outer["source_head"] == inner["base_commit"] == "4a53fcfef34719ba55cb6491a5e1b84117e1d40f"
    assert outer["postflight_errors"] == []
    assert outer["captured_inputs_before"] == outer["captured_inputs_after"]
    assert len(outer["captured_inputs_before"]) == 369
    assert outer["runner_before"] == outer["runner_after"]
    for key in ("all_captured_inputs_attempted", "all_changes_within_original_native_prepare_outputs",
                "authority_unchanged", "head_index_unchanged", "preseed_unchanged", "runner_unchanged"):
        assert outer[key] is True, key
    for key in ("whole_cold_qualified", "whole_native_delivery_qualified", "fresh_preseed_attempted",
                "fresh_preseed_passed", "source_control_tests_reexecuted", "prior_qualification_transferred",
                "old_physical_identity_reused"):
        assert outer[key] is False, key
    check_pin(data["preparation/report.json"], outer["preparation_report"])
    before = document(gzip.decompress(data["SOURCE_BEFORE.json.gz"]))
    after = document(gzip.decompress(data["SOURCE_AFTER.json.gz"]))
    assert len(before) == len(after) == 11433
    assert tree(before) == outer["before_source_tree"] == "3e75f39c640164cfe4ae28f704fa4421aca18662"
    assert tree(after) == outer["prepared_tree"] == "f5212c4d84bb02460389f7dc5a150d892e716ed1"
    a, b = ({row["path"]: row for row in rows} for rows in (before, after))
    assert set(a) == set(b)
    changes = [{"path": name, "before": a[name], "after": b[name]}
               for name in sorted(a) if a[name] != b[name]]
    assert changes == outer["changed_sources"] and len(changes) == 16
    assert {"generated/" + row["path"] for row in changes} == {n for n in data if n.startswith("generated/")}
    for row in changes:
        check_pin(data["generated/" + row["path"]], row["after"])
    before_pins, after_pins = map(document, (data["preparation/before-source-pins.json"],
                                           data["preparation/after-source-pins.json"]))
    assert set(before_pins) == set(after_pins) and len(before_pins) == 1919
    for name in before_pins:
        for expected, rows in ((before_pins[name], a), (after_pins[name], b)):
            assert all(rows[name][key] == expected[key] for key in ("bytes", "sha256")), name
    sources = document(data["preparation/source-manifest.json"])
    assert len(sources) == inner["source_count"] == outer["native_source_count"] == 1917
    assert all(b[name]["sha256"] == value for name, value in sources.items())
    assert sum(b[name]["bytes"] for name in sources) == inner["source_bytes"] == 351715243
    wire = data["preparation/source-manifest.hiasxm"]
    assert wire[:8] == b"HIASXM01" and struct.unpack_from("<3Q", wire, 8) == (1917, 1, 0)
    position, decoded = 32, {}
    for unused in range(1917):
        length, size = struct.unpack_from("<2Q", wire, position)
        digest = wire[position + 16:position + 48].hex()
        position += 48
        name = wire[position:position + length].decode("utf-8")
        position += length
        assert name not in decoded and b[name]["bytes"] == size
        decoded[name] = digest
    assert position == len(wire) and list(decoded) == sorted(decoded) and decoded == sources
    check_pin(wire, inner["source_manifest"])
    support_path = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
    support_raw = data["generated/" + support_path]
    assert support_raw == data["preparation/native-contract-producer.stdout"]
    check_pin(support_raw, inner["native_contract"])
    check_pin(support_raw, outer["native_contract"])
    support = document(support_raw)
    support_sources = support["source_identity"]["files"]
    assert set(sources) - set(support_sources) == {support_path}
    assert not set(support_sources) - set(sources)
    assert all(sources[name] == digest for name, digest in support_sources.items())
    assert inner["phase_count"] == len(support["native_cold_qualification"]["phase_plan_catalog"]) == 60
    assert sum(row["node_count"] for row in support["native_cold_qualification"]["phase_plan_catalog"]) == inner["qualification_nodes"] == 479890
    assert inner["gate"]["source_count"] == 1917 and inner["gate"]["native_checks"] == 14
    assert inner["gate"]["qualification_families"] == 19
    calls = []
    assert len(inner["calls"]) == outer["normal_preparation_calls"] == 11
    for call in inner["calls"]:
        label = call["label"]
        prefix = "preparation/" + label
        owner_raw, request_raw = data[prefix + ".owner.json"], data[prefix + ".owner.json.request.json"]
        owner, request = document(owner_raw), document(request_raw)
        receipt = call["process_ownership"]
        assert all(receipt[key] == value for key, value in owner.items())
        assert receipt["receipt_sha256"] == pin(owner_raw)["sha256"]
        assert owner["request_sha256"] == pin(request_raw)["sha256"]
        assert call["returncode"] == owner["returncode"] == 0
        assert owner["status"] == "OWNED_PROCESS_COMPLETED" and not owner["timed_out"]
        assert owner["cleanup"]["complete"] and owner["cleanup"]["observed_echild"]
        assert owner["cleanup"]["leader_reaped"] and not owner["cleanup"]["remaining_direct_children"]
        assert not owner["cleanup"]["errors"] and not owner["cleanup"]["deadline_exceeded"]
        expected_seconds = 30 if label == "native-contract-producer" else 120
        assert owner["qualification_seconds"] == request["qualification_seconds"] == expected_seconds
        assert owner["cleanup_seconds"] == request["cleanup_seconds"] == 3
        for stream in ("stdout", "stderr"):
            check_pin(data[prefix + "." + stream], call[stream])
        calls.append({"label": label, "returncode": 0, "wall_elapsed_ns": call["wall_elapsed_ns"],
                      "qualification_seconds": expected_seconds, "cleanup_ns": owner["cleanup"]["elapsed_ns"],
                      "observed_echild": True})
    assert len(outer["calls"]) == 1
    owned = outer["calls"][0]
    assert owned["returncode"] == 0 and not owned["timed_out"]
    assert owned["echild"] and owned["leader_reaped"] and owned["process_group_absent"]
    for stream in ("stdout", "stderr"):
        check_pin(data[stream], owned[stream])
    value = {"schema": "hepta.audit.root.current-core-normal-prepare-readback.v1",
             "status": "COMPLETE_ORIGINAL_DATA_READBACK_PASS", "run_id": 49794570173,
             "job_id": 153410539679, "attempt": 1, "archive": pin(archive),
             "archive_members": len(data), "archive_expanded_bytes": sum(map(len, data.values())),
             "result": pin(data["RESULT.json"]), "preparation_report": pin(data["preparation/report.json"]),
             "source_head": outer["source_head"], "before_tree": tree(before), "after_tree": tree(after),
             "source_files": len(before), "before_bytes": sum(x["bytes"] for x in before),
             "after_bytes": sum(x["bytes"] for x in after), "changed_sources": changes,
             "full_input_physical_maps_equal": True, "physical_inputs": 369,
             "whole_source_manifests_and_native_contract_agree": True, "source_count": len(sources),
             "native_support_contract": pin(support_raw), "normal_calls": calls,
             "preparation_wall_seconds": owned["wall_seconds"], "outer_wall_seconds": outer["wall_seconds"],
             "retained_preseed_is_historical": True, "new_preseed_execution": False,
             "cold_qualified": False, "whole_native_delivery_qualified": False,
             "new_product_execution_by_reader": False}
    (ROOT / "ROOT_READBACK.json").write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")
    print(json.dumps({key: value[key] for key in ("status", "source_head", "before_tree", "after_tree",
        "source_files", "before_bytes", "after_bytes", "physical_inputs", "source_count",
        "native_support_contract", "preparation_wall_seconds", "outer_wall_seconds")}, indent=2))

if __name__ == "__main__":
    main()
