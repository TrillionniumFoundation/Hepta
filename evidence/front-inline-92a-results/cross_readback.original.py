"""Cross-read the original pure CI inspector's complete retained text outputs."""
from collections import Counter, defaultdict
from hashlib import sha256
import ast
import json
from pathlib import Path
import struct
import time

ROOT = Path(__file__).resolve().parent
TEXT = ROOT / "text/readback"
SOURCE = ROOT.parent / "artifact-reader-v1/source/evidence/front-inline-92a-readback"


def need(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def read(name, expected=None):
    raw = (TEXT / name).read_bytes()
    if expected is not None:
        need(pin(raw) == {key: expected[key] for key in ("bytes", "sha256")}, "derived full file differs: " + name)
    return json.loads(raw)


def main():
    began = time.monotonic_ns()
    report = read("READBACK.json", {"bytes": 1905503,
        "sha256": "4e19815e97f4c4007ee1e7abb44a4127c723c1b44206d401e4aad0e07dc805cb"})
    need(report["readback_complete"] is True and report["qualification"] is False
         and report["native_images_executed"] == 0 and report["jobs_replayed"] == 0,
         "original readback scope differs")
    inventory = read(report["inventory"]["name"], report["inventory"])
    source = read(report["source_readback"]["name"], report["source_readback"])
    catalog = read(report["catalog"]["name"], report["catalog"])
    expected = json.loads((SOURCE / "EXPECTED-SOURCES.json").read_bytes())
    need(report["artifact"] == expected["artifact"] and report["source"] == expected["source"],
         "source/artifact identities differ")
    need(len(source) == 1907 and len(catalog) == 60
         and sum(row["node_count"] for row in catalog) == 479882, "complete expected domain differs")
    for name, row in source.items():
        need(all(row[key] == expected["sources"][name][key] for key in ("bytes", "sha256", "git_blob")),
             "source tuple differs")
        need(all(row[key] == inventory[row["member"]][key] for key in ("bytes", "sha256", "git_blob")),
             "source physical member differs")
    previous = (SOURCE / "analyze_91.original.py.txt").read_bytes()
    need(sha256(previous).hexdigest() == "31422b671856c51d728acac9db2f6263d5753adad26ffc0cd2e325c9bc283e55", "owner reader pin")
    functions = [node for node in ast.parse(previous).body
                 if isinstance(node, ast.FunctionDef) and node.name in ("owner", "signed")]
    need({node.name for node in functions} == {"owner", "signed"}, "owner reader inventory")
    namespace = {"struct": struct, "pin": pin}
    exec(compile(ast.Module(body=functions, type_ignores=[]), "<exact-pure-owner-reader>", "exec"), namespace)
    owners = {}
    for scope, row in report["owners"].items():
        raw = bytes.fromhex(row["raw_hex"])
        value = namespace["owner"](raw)
        need(value == {key: row[key] for key in value}, "original owner decode differs")
        need(pin(raw) == {key: inventory[row["member"]][key] for key in ("bytes", "sha256")}, "owner physical full pin differs")
        owners[scope] = row
    grouped = {scope: defaultdict(lambda: {"calls": 0, "elapsed_ns": 0, "returncodes": Counter()})
               for scope in ("cold", "construction")}
    native = defaultdict(lambda: {"calls": 0, "native_elapsed_ns": 0, "outer_elapsed_ns": 0})
    by_observer = defaultdict(lambda: {"calls": 0, "native_elapsed_ns": 0, "outer_elapsed_ns": 0})
    phase_rows = []
    files = {}
    for phase in report["phases"]:
        need("diagnostic_error" not in phase, "original decoder error remains")
        need(phase["physical_sha256"] == inventory[phase["member"]]["sha256"]
             and phase["physical_bytes"] == inventory[phase["member"]]["bytes"], "journal physical identity differs")
        runs = read(phase["runs_file"]["name"], phase["runs_file"])
        files[phase["runs_file"]["name"]] = {key: phase["runs_file"][key] for key in ("bytes", "sha256")}
        need(len(runs) == phase["complete_run_records"]
             and sum(row["elapsed_ns"] for row in runs) == phase["complete_target_elapsed_ns"], "per-phase run aggregate differs")
        per_image = defaultdict(lambda: {"count": 0, "elapsed_ns": 0})
        for run in runs:
            need(type(run["elapsed_ns"]) is int and run["elapsed_ns"] >= 0, "child elapsed domain")
            origin = run.get("image_origin") or {}
            digest = origin.get("sha256", "unresolved-import-handle:" + str(run["image_handle"]))
            local = per_image[digest]
            local["count"] += 1
            local["elapsed_ns"] += run["elapsed_ns"]
            group = grouped[phase["scope"]][digest]
            group["calls"] += 1
            group["elapsed_ns"] += run["elapsed_ns"]
            group["returncodes"][str(run["returncode"])] += 1
            inner = run.get("native_inner_clock")
            if inner is not None:
                need(type(inner["elapsed_ns"]) is int and 0 <= inner["elapsed_ns"] <= run["elapsed_ns"], "inner clock domain")
                packet = run["source_origin"]["native_byte_abi"]
                need(all(inner[key] == packet[key] for key in ("image_sha256", "image_bytes", "source_sha256", "source_bytes")), "inner full input identity")
                if phase["scope"] == "cold":
                    for item in (native[inner["image_sha256"]], by_observer[digest]):
                        item["calls"] += 1
                        item["native_elapsed_ns"] += inner["elapsed_ns"]
                        item["outer_elapsed_ns"] += run["elapsed_ns"]
        need(set(per_image) == set(phase["image_groups"]), "per-phase image identity inventory")
        need(all(all(value[key] == phase["image_groups"][digest][key] for key in ("count", "elapsed_ns"))
                 for digest, value in per_image.items()), "per-phase image aggregation")
        phase_rows.append({key: phase[key] for key in ("scope", "phase", "complete_records", "expected_node_count",
            "complete_expected_records", "complete_run_records", "complete_target_elapsed_ns") if key in phase})
    by_digest = defaultdict(list)
    for name, row in inventory.items():
        if not row["is_directory"]:
            by_digest[row["sha256"]].append({"member": name, "bytes": row["bytes"]})
    sorted_groups = {}
    for scope, groups in grouped.items():
        sorted_groups[scope] = [dict(sha256=digest, artifact_members=by_digest.get(digest, []),
            **{key: dict(value) if isinstance(value, Counter) else value for key, value in row.items()})
            for digest, row in sorted(groups.items(), key=lambda pair: pair[1]["elapsed_ns"], reverse=True)]
    raw_empty = [row for row in report["phase_archives"] if not row["complete_byte_inventory_verified"]]
    need(len(raw_empty) == 1 and raw_empty[0]["bytes"] == 0
         and raw_empty[0]["sha256"] == sha256(b"").hexdigest()
         and raw_empty[0]["phase"] == "original-keyword", "unsealed archive original facts differ")
    need(inventory[raw_empty[0]["member"]]["bytes"] == 0, "unsealed artifact extent differs")
    result = {"schema": "hepta.hia.front-inline-92a-text-cross-binding.v1",
        "cross_readback_passed": True, "source_qualification": False, "native_images_executed": 0,
        "original_read_only_ci_conclusion": "failure", "original_read_only_ci_reason": "zero-byte original unsealed archive rejected",
        "source": report["source"], "artifact": report["artifact"],
        "original_text_artifact": {"id": 15830484739, "bytes": 4775341,
            "sha256": "76bf02bd03856fdb9bf8ffe262efc2cf6e0f8c02cc9b61bf4151501d012eaed1"},
        "original_text_report": {"bytes": 1905503, "sha256": "4e19815e97f4c4007ee1e7abb44a4127c723c1b44206d401e4aad0e07dc805cb"},
        "source_count": len(source), "source_bytes": sum(row["bytes"] for row in source.values()),
        "original_zip_members_read_in_ci": len(inventory), "original_zip_member_bytes_read_in_ci": sum(row["bytes"] for row in inventory.values()),
        "original_owners": owners, "original_all_phase_rows": phase_rows,
        "complete_cold_phase_journals": report["complete_expected_phase_journals"],
        "complete_original_archives": report["complete_sealed_archives"],
        "original_zero_byte_archive": raw_empty[0], "absent_phases": report["absent_phases"],
        "run_file_inventory": files, "direct_child_elapsed": sorted_groups,
        "nested_native_elapsed": [dict(sha256=digest, artifact_members=by_digest.get(digest, []), **row)
            for digest, row in sorted(native.items(), key=lambda pair: pair[1]["native_elapsed_ns"], reverse=True)],
        "matched_subset_by_observer": dict(by_observer),
        "sum_child_elapsed_is_not_wall": True, "inner_elapsed_is_nested_not_additive": True,
        "same_machine_AB_performance_comparison": False, "original_native_timeout_preserved": True,
        "readback_elapsed_ns": time.monotonic_ns() - began}
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (ROOT / "CROSS-BINDING.json").open('xb') as output:
        output.write(raw)
    print(json.dumps({"report": pin(raw), "source_count":len(source), "journals":len(phase_rows),
        "cold_runs":sum(row['calls'] for row in sorted_groups['cold']),
        "cold_child_elapsed_ns":sum(row['elapsed_ns'] for row in sorted_groups['cold']),
        "top_direct":sorted_groups['cold'][:8],"top_native":result['nested_native_elapsed'][:3],
        "original_timeout":{key:owners['cold'][key] for key in ('work_ns','cleanup_ns','returncode','timed_out','echild','remaining')},
        "qualification":False},indent=2))


if __name__ == '__main__':
    main()
