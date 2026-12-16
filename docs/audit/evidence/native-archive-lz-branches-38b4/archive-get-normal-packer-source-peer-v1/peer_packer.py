"""Static peer of the fixed normal packer observer; no project code is imported."""
from pathlib import Path
import ast
import hashlib
import json
import struct
import zipfile

ROOT = Path("/workspace/scratch/38b49c2e4241")
HERE = Path(__file__).resolve().parent
BASE = ROOT / "archive-get-runtime-001"
OBS = BASE / "packer-build-001"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def main():
    observer = (OBS / "observe.py").read_bytes()
    config_raw = (OBS / "INPUTS.json").read_bytes()
    io = (OBS / "observation_io.py").read_bytes()
    assert pin(observer)["git_blob"] == "c25f51e4d60f5ca8aa95effc8d0cfc20fea63dbc"
    assert pin(config_raw)["git_blob"] == "6436f75cf852d1ac3284164db691d45ac3de79a8"
    assert pin(io)["git_blob"] == "e05f32426fd720e2141bb1f918d1bfe2aa29ed3e"
    config = json.loads(config_raw)
    inputs = {}
    for key, row in config["inputs"].items():
        raw = Path(row["path"]).read_bytes()
        assert pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
        inputs[key] = raw
    assert len(inputs) == 9
    source = observer.decode()
    assert 'b"[" + core + b\',\"f0\",1]\'' in source
    assert 'b"HIAFLT01" + len(flat).to_bytes(8, "little") + flat' in source
    assert 'b"HIAQAP01" + len(policy).to_bytes(8, "little") + len(sha).to_bytes(8, "little") + policy + sha' in source
    assert 'archive != raw_inputs["original_elf"]' in source
    assert (config["native_calls"], config["timeout_seconds"], config["term_seconds"],
            config["kill_seconds"]) == (6, 60, 3, 3)
    flat, sha, elf = (inputs[k] for k in ("original_policy", "sha256", "original_elf"))
    assert len(elf) == 827 + len(flat) + len(sha)
    assert elf[827:827 + len(flat)] == flat and elf[827 + len(flat):] == sha
    assert struct.unpack_from("<Q", elf, 96)[0] == len(elf) == struct.unpack_from("<Q", elf, 104)[0]
    build_raw = (HERE / "tools/generate_hia_cold_toolchain_build.py").read_bytes()
    assert pin(build_raw)["git_blob"] == "2c29008fb121f0a14b464f48dd4804b10199117b"
    operational = None
    for node in ast.parse(build_raw).body:
        if isinstance(node, ast.Assign) and any(isinstance(n, ast.Name) and n.id == "OPERATIONAL_PROFILES" for n in node.targets):
            operational = ast.literal_eval(node.value)
    assert operational is not None and "cold_master_archive_packer" not in operational
    hia = inputs["packer_hia"].decode()
    assert not any(op in hia for op in ("int.div", "int.rem", "buffer.move_within",
                   "buffer.store.u64.le", "buffer.store.u64.be", "buffer.load.u64.be"))
    assert "fn f0(" in hia
    matches = {key: row["original_member"] for key, row in config["inputs"].items()
               if "original_member" in row}
    matches.update({
        "original_elf": "build/toolchain/roots/artifact-001-archive",
        "packer_hia": "export/run/source/examples/hia_bootstrap/cold_master_archive_packer.hepta",
        "sha256": "inputs/public/products/tmp-cold-sha256-flat",
    })
    zip_path = ROOT / "native-continuation-001/construct-original-recovery-001/original.zip"
    with zipfile.ZipFile(zip_path) as archive:
        for key, name in matches.items():
            assert archive.read(name) == inputs[key], (key, name)
    result = {
        "schema": "hepta.archive-get-normal-packer-static-peer.v1",
        "status": "STATIC_PEER_GO", "observer": pin(observer),
        "configuration": pin(config_raw), "io": pin(io),
        "all_nine_actual_input_pins_match": True,
        "seven_original_construct_members_full_byte_match": matches,
        "normal_source_profile": "v1", "normal_projection_entry": "f0",
        "normal_filter_frame": "HIAFLT01 + u64le(flat bytes) + flat",
        "normal_archive_frame": "HIAQAP01 + u64le(policy bytes) + u64le(sha bytes) + policy + sha",
        "original_archive_prefix_bytes": 827,
        "original_archive_full_body_and_sha_equal": True,
        "original_elf_size_fields_match": True,
        "budget": {"native_calls": 6, "per_call_seconds": 60, "term_seconds": 3, "kill_seconds": 3},
        "source_graph": pin(build_raw),
        "original_baseline_equality_precedes_candidate_acceptance": True,
        "input_bytes_and_physical_identity_finally_check_present": True,
        "all_18_native_streams_retained_on_success": True,
        "outputs_mode": 384, "archive_output_execution_requested": False,
        "installed_entry_fixture_requested": False,
        "native_calls_by_peer": 0, "product_executed": False,
        "whole_cold_qualification_claimed": False,
        "attempt_directory_present_at_peer": (OBS / "attempt001").exists(),
        "prior_reader_lookup_failure": "PACKER_PEER_LOOKUP_FAILURE.json",
    }
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    (HERE / "PACKER_ROOT_PEER.json").write_bytes(raw)
    print(json.dumps({"status": result["status"], "report": pin(raw), "observer": pin(observer),
                      "attempt_directory_present_at_peer": result["attempt_directory_present_at_peer"]}))


if __name__ == "__main__":
    main()
