"""Read and verify one completed cold artifact; never execute product code."""
import collections
import hashlib
import json
from pathlib import Path, PurePosixPath
import stat
import zipfile

ROOT = Path(__file__).resolve().parent
ARCHIVE = ROOT / "original-artifact.zip"
EXPECTED_ARCHIVE = {
    "bytes": 61946206,
    "sha256": "b653676ebd21aa70c5473f40b3b084438d8f2c4fa00735018b6aade9b0753c30",
    "git_blob": "5c1d865ef51db7f3a1233f8ad93f755eb5cc6559",
}
SOURCE_HEAD = "19a1453e6b3c06feafd3def2b02bdb4302030d59"
SOURCE_TREE = "917cc7e4328d8b85398cc3a306a66d098f73ec8d"
REMOTE_EVIDENCE = "/home/runner/work/Hepta/Hepta/evidence/"
EXPECTED_MISSING = {
    "cold.cold/source/.github/workflows/hia-core.yml",
    "cold.cold/source/.github/workflows/hia-formal.yml",
    "cold.cold/source/.github/workflows/hia-ndu-feedback.yml",
}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def pin(raw):
    return {
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
    }


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode()


def rel_path(value):
    require(isinstance(value, str) and value, "empty archive path")
    require(not value.startswith("/") and "\\" not in value, "non-relative archive path")
    require(all(part not in ("", ".", "..") for part in value.split("/")), "noncanonical archive path")
    require(str(PurePosixPath(value)) == value, "normalized archive path differs")
    return value


def member_path(absolute):
    require(absolute.startswith(REMOTE_EVIDENCE), "foreign path in original receipt")
    return rel_path(absolute[len(REMOTE_EVIDENCE):])


def git_tree(source_map):
    top = {}
    for path, row in source_map.items():
        parts = rel_path(path).split("/")
        node = top
        for part in parts[:-1]:
            node = node.setdefault(part, {})
            require(isinstance(node, dict), "file/directory collision")
        require(parts[-1] not in node, "duplicate path in source map")
        require(row["mode"] in ("100644", "100755"), "unexpected source Git mode")
        require(len(row["git_blob"]) == 40, "source Git digest length")
        node[parts[-1]] = (row["mode"], row["git_blob"])

    def tree(node):
        rows = []
        for name, value in node.items():
            if isinstance(value, dict):
                rows.append((name.encode() + b"/", b"40000", name.encode(), tree(value)))
            else:
                mode, sha = value
                rows.append((name.encode(), mode.encode(), name.encode(), bytes.fromhex(sha)))
        payload = b"".join(mode + b" " + name + b"\0" + sha for _, mode, name, sha in sorted(rows))
        return hashlib.sha1(b"tree " + str(len(payload)).encode() + b"\0" + payload).digest()

    return tree(top).hex()


def main():
    archive_raw = ARCHIVE.read_bytes()
    require(pin(archive_raw) == EXPECTED_ARCHIVE, "original ZIP identity differs")
    del archive_raw
    checked = []
    with zipfile.ZipFile(ARCHIVE) as archive:
        infos = archive.infolist()
        names = [rel_path(info.filename) for info in infos]
        require(len(names) == len(set(names)), "duplicate ZIP members")
        require(all(not info.is_dir() for info in infos), "unexpected directory member")
        raw_manifest = archive.read("MANIFEST.json")
        manifest = json.loads(raw_manifest)
        declared = {rel_path(row["path"]): row for row in manifest["files"]}
        require(len(declared) == len(manifest["files"]), "duplicate manifest rows")
        missing = set(declared) - set(names)
        extra = set(names) - set(declared)
        require(missing == EXPECTED_MISSING, "transport omissions changed")
        require(extra == {"MANIFEST.json"}, "undeclared ZIP members")
        for info in infos:
            raw = archive.read(info)  # Also performs the ZIP CRC check.
            actual = pin(raw)
            mode = info.external_attr >> 16
            require(stat.S_ISREG(mode), "nonordinary ZIP member")
            if info.filename in declared:
                expected = declared[info.filename]
                require(actual == {k: expected[k] for k in actual}, "member content differs: " + info.filename)
                require(stat.S_IMODE(mode) == int(expected["mode"], 8), "member mode differs: " + info.filename)
            checked.append({"path": info.filename, "mode": oct(stat.S_IMODE(mode)), **actual})
        verified = {row["path"]: row for row in checked}
        before_raw = archive.read("before.source-map.json")
        after_raw = archive.read("after.source-map.json")
        before_physical_raw = archive.read("before.physical-map.json")
        after_physical_raw = archive.read("after.physical-map.json")
        require(before_raw == after_raw, "source maps differ")
        require(before_physical_raw == after_physical_raw, "physical maps differ")
        source = json.loads(before_raw)
        physical = json.loads(before_physical_raw)
        require(set(source) == set(physical), "source/physical path set differs")
        require(len(source) == 3335 and sum(row["bytes"] for row in source.values()) == 89197178,
                "source extent differs")
        require(git_tree(source) == SOURCE_TREE, "independent source Merkle tree differs")
        for path, row in physical.items():
            require(stat.S_ISREG(row["mode"]) and row["nlink"] == 1, "source physical kind/link differs")
            require(row["bytes"] == source[path]["bytes"], "source physical size differs")
            require(row["mode"] == int(source[path]["mode"], 8), "source physical mode differs")

        result = json.loads(archive.read("RESULT.json"))
        cold = json.loads(archive.read("cold.json"))
        owner = json.loads(archive.read("cold.cold/process-owner.json"))
        owner_request_raw = archive.read("cold.cold/process-owner.json.request.json")
        owner_request = json.loads(owner_request_raw)
        qualification_raw = archive.read("cold.cold/qualification.json")
        qualification = json.loads(qualification_raw)
        phase_index = json.loads(archive.read("cold.cold/qualification.evidence/phase-index.json"))
        require(result["status"] == "PASS" and result["source_head"] == SOURCE_HEAD and result["source_tree"] == SOURCE_TREE,
                "wrapper source or outcome differs")
        require(result["product_call_count"] == 1 and result["production_activated"] is False and result["whole_runtime_qualified"] is False,
                "wrapper scope differs")
        require(cold["status"] == "COLD_SELFHOST_REPLAY_PASS" and len(cold["checks"]) == 11
                and all(v is True for v in cold["checks"].values()), "cold checks differ")
        require(qualification["status"] == "SELF_HOSTED_FIXED_CORE_PASS"
                and len(qualification["checks"]) == 5049
                and all(v is True for v in qualification["checks"].values()), "qualification checks differ")
        require(hashlib.sha256(qualification_raw).hexdigest() == cold["nested_report_sha256"], "nested report binding differs")
        require(owner["request_sha256"] == hashlib.sha256(owner_request_raw).hexdigest(), "original owner request binding differs")
        owner_source = "cold.cold/source/tools/hia_selfhost_process_owner.py"
        require(owner["implementation_sha256"] == verified[owner_source]["sha256"]
                == owner_request["implementation_sha256"], "original owner implementation binding differs")
        require(owner["qualification_seconds"] == owner_request["qualification_seconds"] == 180
                and owner["cleanup_seconds"] == owner_request["cleanup_seconds"] == 3,
                "original owner budget differs")
        require(owner["status"] == "OWNED_PROCESS_COMPLETED" and owner["returncode"] == 0
                and owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True,
                "original owner terminal differs")
        require(owner["cleanup"]["complete"] is True and owner["cleanup"]["leader_reaped"] is True
                and owner["cleanup"]["observed_echild"] is True
                and owner["cleanup"]["remaining_direct_children"] == [] and owner["cleanup"]["errors"] == [],
                "original cleanup differs")
        require(owner["historical_descendant_inventory_complete"] is False, "historical inventory claim changed")

        export_paths = set(cold["source_manifest"])
        archive_export_paths = {n[len("cold.cold/source/"):] for n in names if n.startswith("cold.cold/source/")}
        require(len(export_paths) == 1135 and len(archive_export_paths) == 1132, "export extent differs")
        missing_export = {path[len("cold.cold/source/"):] for path in missing}
        require(export_paths - archive_export_paths == missing_export and not (archive_export_paths - export_paths),
                "export transport scope differs")
        for path in sorted(export_paths):
            expected_sha = cold["source_manifest"][path]
            require(path in source and source[path]["sha256"] == expected_sha, "export/current-source binding differs")
            declared_row = declared["cold.cold/source/" + path]
            require(all(declared_row[k] == source[path][k] for k in ("bytes", "sha256", "git_blob")),
                    "producer manifest/current-source binding differs")
            if path in archive_export_paths:
                require(verified["cold.cold/source/" + path]["sha256"] == expected_sha, "archived export bytes differ")

        require(phase_index["completed"] == 38 and phase_index["exceptions"] == 0
                and len(phase_index["phases"]) == 38, "phase completion extent differs")
        phases = []
        for row in phase_index["phases"]:
            require(row["state"] == "completed" and row["report_status"] == "PASS", "phase state differs")
            request_path = member_path(row["request"])
            process_path = member_path(row["process_receipt"])
            report_path = member_path(row["report"])
            request = json.loads(archive.read(request_path))
            process = json.loads(archive.read(process_path))
            report = json.loads(archive.read(report_path))
            require(process["returncode"] == 0 and report["status"] == "PASS", "phase return differs")
            require(process["report_sha256"] == verified[report_path]["sha256"], "phase report binding differs")
            require(request["family"] == process["family"] == report["family"] == row["family"]
                    and request["compiler_label"] == process["compiler_label"] == report["compiler_label"] == row["compiler_label"],
                    "phase identity differs")
            require(all(v is True for v in report["checks"].values()), "phase check is false")
            phases.append({
                "family": row["family"], "compiler_label": row["compiler_label"],
                "checks": len(report["checks"]), "returncode": process["returncode"],
                "wall_elapsed_ns": process["wall_elapsed_ns"],
                "started_monotonic_ns": process["started_monotonic_ns"],
                "completed_monotonic_ns": process["completed_monotonic_ns"],
                "archive_completed_monotonic_ns": process["archive_completed_monotonic_ns"],
                "report": {"path": report_path, **{k: verified[report_path][k] for k in ("bytes", "sha256", "git_blob")}},
            })
        generations = {}
        for field in ("generations", "modified_generations"):
            rows = []
            for row in qualification[field]:
                path = member_path(row["produced_image"])
                require(verified[path]["bytes"] == row["produced_bytes"]
                        and verified[path]["sha256"] == row["produced_sha256"], "generation binary differs")
                rows.append({"case": row["case"], "path": path,
                             **{k: verified[path][k] for k in ("bytes", "sha256", "git_blob")}})
            require(len(rows) == 3, "generation count differs")
            generations[field] = rows

        inventory = {
            "schema": "hepta.audit.original-zip-verified-inventory.v1",
            "archive": EXPECTED_ARCHIVE,
            "files": checked,
            "missing_manifest_members": [declared[path] for path in sorted(missing)],
        }
        inventory_raw = canonical(inventory)
        (ROOT / "ZIP-VERIFIED-INVENTORY.json").write_bytes(inventory_raw)
        readback = {
            "schema": "hepta.audit.disposable-child-cold-original-readback.v1",
            "status": "ALL_PRESENT_MEMBERS_VERIFIED_WITH_THREE_SOURCE_UPLOAD_OMISSIONS",
            "scope": "Pure data readback of the completed run; no product import, generator, native execution, or replay.",
            "run_id": 49458292500, "job_id": 152248736788, "artifact_id": 16842349300,
            "archive": EXPECTED_ARCHIVE,
            "members": len(infos), "expanded_bytes": sum(info.file_size for info in infos),
            "producer_manifest": pin(raw_manifest), "declared_members": len(declared),
            "present_declared_members": len(declared) - len(missing),
            "verified_member_count_including_manifest": len(checked),
            "verified_member_content_crc_git_sha256_and_mode": True,
            "duplicate_zip_or_manifest_names": False,
            "zip_complete_relative_to_producer_manifest": False,
            "producer_claim_native_artifact_tree_complete": manifest["native_artifact_tree_complete"],
            "missing_manifest_members": [declared[path] for path in sorted(missing)],
            "missing_member_explanation": "All three are source files under .github; Actions upload omitted hidden files. Exact bytes were not present in this ZIP. Their original manifest SHA/Git/size agree with the captured full source map. No substitute bytes have been inserted into the original archive.",
            "source": {"head": SOURCE_HEAD, "tree": SOURCE_TREE, "files": len(source),
                       "bytes": sum(row["bytes"] for row in source.values()),
                       "map": pin(before_raw), "physical_map": pin(before_physical_raw),
                       "map_before_after_byte_identical": True,
                       "physical_before_after_byte_identical": True,
                       "independent_merkle_tree": git_tree(source),
                       "export_manifest_paths": len(export_paths),
                       "actual_archived_export_bytes_verified": len(archive_export_paths),
                       "export_rows_bound_to_full_source_map": True},
            "outcome": {
                "wrapper_status": result["status"], "cold_status": cold["status"],
                "cold_predicates": len(cold["checks"]), "qualification_status": qualification["status"],
                "qualification_predicates": len(qualification["checks"]), "all_predicates_true": True,
                "original_owner_request_bound": True, "original_owner_implementation_bound": True,
                "qualification_seconds": 180, "cleanup_seconds": 3,
                "qualification_workers": result["qualification_workers"],
                "product_call_count": result["product_call_count"],
                "cold_wall_elapsed_ns": cold["wall_elapsed_ns"],
                "qualification_elapsed_ns": qualification["elapsed_ns"],
                "entry_wall_seconds": result["entry_wall_seconds"],
                "observer_elapsed_seconds": result["elapsed_seconds"],
                "original_owner": owner,
                "generation_binary_bytes_verified": generations,
                "original_claims": qualification["claims"],
                "production_activated": False, "whole_runtime_qualified": False,
            },
            "phase_evidence": {"completed": 38, "exceptions": 0, "all_returncodes_zero": True,
                               "all_report_digests_bound": True, "phases": phases},
            "verified_inventory": {"path": "ZIP-VERIFIED-INVENTORY.json", **pin(inventory_raw)},
            "scope_limits": [
                "Original Runtime70ff 180-second failure remains a separate preserved result.",
                "No claim that all elapsed-time reduction is attributable to the four I/O substitutions.",
                "Historical descendant inventory remains explicitly incomplete in the original owner receipt.",
                "Current-source port 6a55dda is source-only; this run does not qualify that tree.",
                "The raw ZIP and this local readback have not been publicly uploaded while GitHub API quota is exhausted.",
            ],
        }
        readback_raw = canonical(readback)
        (ROOT / "READBACK.json").write_bytes(readback_raw)
        summary = {
            "status": readback["status"], "readback": pin(readback_raw),
            "verified_inventory": pin(inventory_raw), "archive": EXPECTED_ARCHIVE,
            "members": len(checked), "present_declared_members": len(declared)-len(missing),
            "missing_source_upload_members": [declared[p] for p in sorted(missing)],
            "source_files": len(source), "independent_tree": git_tree(source),
            "source_and_physical_maps_before_after_identical": True,
            "actual_exported_source_members_verified": len(archive_export_paths),
            "cold_checks": 11, "qualification_checks": 5049, "completed_phases": 38,
            "binary_generations_verified": 6, "original_product_replayed": False,
            "cold_wall_elapsed_ns": cold["wall_elapsed_ns"],
            "original_historical_descendant_inventory_complete": False,
            "public_upload_pending_api_quota": True,
        }
        (ROOT / "SUMMARY.json").write_bytes(canonical(summary))
        print(json.dumps(summary, sort_keys=True))


if __name__ == "__main__":
    main()
