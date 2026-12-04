"""Read only complete existing F22 formal CI receipt and observer bytes."""
import json
from pathlib import Path
import decode_owner_source as original

ROOT = Path(__file__).resolve().parent
assert original.pin((ROOT / "decode_owner_source.py").read_bytes())["git_blob"] == "42b1c6100568665a8fa340d2ff04e1e6dff681cc"
source = (ROOT / "official-owner-source.py").read_bytes()
assert original.pin(source)["git_blob"] == original.SOURCE_BLOB
assert original.pin(source)["sha256"] == original.SOURCE_SHA256
selected = json.loads((ROOT / "selected-read.json").read_bytes())
receipts = []
observers = []
for item in selected["selected"]:
    path = ROOT / "selected" / item["path"]
    if path.name == "process-owner.receipt":
        receipts.append(original.decode(path, item))
    elif path.name == "build.json":
        raw = path.read_bytes()
        assert all(original.pin(raw)[k] == item[k] for k in ("bytes", "sha256", "git_blob"))
        value = json.loads(raw)
        assert value["source_head"] == "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9"
        observers.append({"path": item["path"], **original.pin(raw), "full_crc_verified": True, "value": value})
assert len(receipts) == 2 and len(observers) == 1
report = {"schema": "hepta.f22.formal.original-owner-readback.v1", "head": "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9",
          "run_id": 47280066178, "job_id": 144863205463, "artifact_id": 15816310381,
          "original_job_conclusion": "failure", "original_failed_step": 7,
          "artifact_zip_bytes": 317684366,
          "official_artifact_digest": "706acb948486744945f1efdf75435e1af81a3e91bd87608d39419584de70c93e",
          "whole_archive_hash_independently_verified": False,
          "selected_members_full_CRC_SHA_verified": True,
          "official_owner_source": original.pin(source),
          "original_decoder": original.pin((ROOT / "decode_owner_source.py").read_bytes()),
          "receipts": receipts, "observers": observers,
          "scope": "Existing original data only. No native/artifact execution, rerun, timeout modification or inherited phase/opcode attribution."}
(ROOT / "owner-result.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
print(json.dumps({"receipts": [{k: item[k] for k in ("path", "request_wall_ns", "cleanup_wall_ns", "leader_returncode_signed", "original_request_timeout", "all_PID_starttime_identity_reap_pairs_exact")} for item in receipts],
                  "report": original.pin((ROOT / "owner-result.json").read_bytes())}, sort_keys=True))
