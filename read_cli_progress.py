"""Read actual F22 CLI journals; never execute an artifact or native program."""
import gzip
import json
from pathlib import Path
import read_phase_progress as progress
import profile_cli_processes as profile

ROOT = Path(__file__).resolve().parent
selected = json.loads((ROOT / "phase-read/selected-read.json").read_bytes())
by_path = {r["path"]: r for r in selected["selected"]}
catalog_path = next(path for path in by_path if path.endswith("HIA_COLD_PLAN_CATALOG.json"))
catalog_raw = (ROOT / "phase-read/selected" / catalog_path).read_bytes()
assert all(progress.pin(catalog_raw)[key] == by_path[catalog_path][key] for key in ("bytes", "sha256", "git_blob"))
catalog = json.loads(catalog_raw)
assert len(catalog) == 60 and sum(p["node_count"] for p in catalog) == 479882
decoder, decoder_pin = progress.codec()
rows = []
carriers = []
old = progress.Records
try:
    progress.Records = profile.ProfileRecords
    for expected in catalog:
        if expected["id"] not in ("original-cli", "modified-cli"):
            continue
        name = next(path for path in by_path if path.endswith("/" + expected["id"] + "/evidence.hiaqj"))
        raw = (ROOT / "phase-read/selected" / name).read_bytes()
        assert all(progress.pin(raw)[key] == by_path[name][key] for key in ("bytes", "sha256", "git_blob"))
        result = progress.journal(raw, expected, decoder)
        assert result["decode_error"] is None and result["encoded_bytes_remaining"] == 0
        carrier = gzip.compress(raw, mtime=0)
        destination = ROOT / (expected["id"] + ".journal.gz")
        destination.write_bytes(carrier)
        assert gzip.decompress(destination.read_bytes()) == raw
        carriers.append({"member": name, "original": progress.pin(raw), "gzip_path": destination.name,
                         "gzip": progress.pin(carrier), "full_original_crc_verified": True})
        rows.append({**expected, "member": name, "profile": result})
finally:
    progress.Records = old
inventory = json.loads((ROOT / "central-inventory.json").read_bytes())
archives = [r for r in inventory if "/cold/qualification/" in r["path"] and r["path"].endswith(".hiaqar")]
report = {"schema": "hepta.f22.formal.retained-cli-progress.v1", "head": "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9",
          "run_id": 47280066178, "job_id": 144863205463,
          "scope": "Two complete original CLI journal members decoded with CRC/SHA readback. Archive extents below are inventory facts only, not a full validation of their content.",
          "catalog": {**progress.pin(catalog_raw), "complete_original_CRC_verified": True,
                      "phase_count": len(catalog), "planned_nodes": sum(p["node_count"] for p in catalog)},
          "decoder_source": decoder_pin, "data_reader": progress.pin((ROOT / "read_phase_progress.py").read_bytes()),
          "process_profile_reader": progress.pin((ROOT / "profile_cli_processes.py").read_bytes()),
          "archives_in_original_central_inventory": archives,
          "nonempty_archive_inventory_count": sum(r["bytes"] > 0 for r in archives),
          "empty_archive_inventory": [r for r in archives if r["bytes"] == 0],
          "journals": rows, "lossless_original_carriers": carriers,
          "whole_original_zip_sha_independently_verified": False,
          "native_execution": False, "acceptance_rerun": False}
(ROOT / "cli-progress.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
print(json.dumps({"report": progress.pin((ROOT / "cli-progress.json").read_bytes()),
                  "journals": [{"id": p["id"], "complete_records": p["profile"]["complete_record_count"],
                                "expected_records": p["node_count"], "failure_count": len(p["profile"]["failure_records"]),
                                "end_at_record_boundary": p["profile"]["records_end_at_boundary"],
                                "complete_process_calls": len(p["profile"]["process_calls"]),
                                "last_record": p["profile"]["last_complete_records"][-1],
                                "recorded_process_elapsed_ns_sum": p["profile"]["recorded_process_elapsed_ns_sum"]}
                               for p in rows], "nonempty_archive_inventory_count": report["nonempty_archive_inventory_count"],
                  "empty_archive_inventory": report["empty_archive_inventory"]}, sort_keys=True))
