"""Read three existing cold archive datasets and derive explicit component metadata."""
from pathlib import Path
import hashlib
import json
import os
import stat
import struct
import zipfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / "archive-inputs"
ZIP = HERE.parent / "original.zip"
INPUT_GIT = "25fc0edb1d319d9a4b9d1e6258d2262b5e6ab378"
ZIP_SHA = "cb0b96e42d8d64050312a657a34911c05d2086013990c1a29570a13e058ae0bf"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def identity(path):
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and not path.is_symlink()
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def read(path):
    first = identity(path)
    raw = path.read_bytes()
    assert identity(path) == first and len(raw) == first[6]
    return raw, first


def save(name, raw):
    path = HERE / name
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    assert path.read_bytes() == raw
    return {"path": str(path), **pin(raw), "mode": stat.S_IMODE(path.stat().st_mode)}


def main():
    input_raw, _ = read(BASE / "INPUTS.json")
    assert pin(input_raw)["git_blob"] == INPUT_GIT
    config = json.loads(input_raw)
    assert config["run_id"] == 49697254040 and config["artifact_id"] == 16952804621
    assert config["selected_actual_phases"] == ["reference-signed", "reference-scalar-casts", "base"]
    assert len(config["files"]) == 23
    zip_raw, zip_before = read(ZIP)
    assert len(zip_raw) == 142397104 and hashlib.sha256(zip_raw).hexdigest() == ZIP_SHA
    del zip_raw
    raw_files, physical = {}, {}
    with zipfile.ZipFile(ZIP) as z:
        assert len(z.infolist()) == 2027
        assert not [x.filename for x in z.infolist() if x.file_size == 64]
        for row in config["files"]:
            path = Path(row["local_path"])
            raw, physical[str(path)] = read(path)
            assert pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
            assert z.read(row["original_member"]) == raw
            assert row["original_member"] not in raw_files
            raw_files[row["original_member"]] = raw
    phases = []
    for phase in config["selected_actual_phases"]:
        phase_dir = BASE / "qualification" / phase
        plan_name = "chain/cold/source/examples/hia_bootstrap/cold_plans/" + phase + ".hiacases"
        archive_name = "chain/cold/qualification/" + phase + ".hiaqar"
        journal_name = "chain/cold/qualification/" + phase + "/evidence.hiaqj"
        plan, archive, journal = (raw_files[n] for n in (plan_name, archive_name, journal_name))
        assert plan[:8] == b"HIAQPL01" and len(plan) >= 32
        nodes = struct.unpack_from("<Q", plan, 8)[0]
        assert 1 <= nodes <= 65536
        assert archive[:8] == b"HIAQAR01" and len(archive) >= 64
        count, archive_nodes, plan_bytes = struct.unpack_from("<3Q", archive, 8)
        assert archive_nodes == nodes and plan_bytes == len(plan)
        assert archive[32:64] == hashlib.sha256(plan).digest()
        at, members = 64, {}
        for _ in range(count):
            assert len(archive) - at >= 176
            name_bytes, payload_bytes = struct.unpack_from("<2Q", archive, at)
            assert 1 <= name_bytes <= 127 and payload_bytes <= len(archive) - at - 176
            encoded = archive[at + 48:at + 176]
            assert encoded[name_bytes:] == bytes(128 - name_bytes)
            name = encoded[:name_bytes].decode("ascii")
            assert name not in members and "/" not in name and name not in (".", "..")
            payload = archive[at + 176:at + 176 + payload_bytes]
            assert hashlib.sha256(payload).digest() == archive[at + 16:at + 48]
            actual_name = "chain/cold/qualification/" + phase + "/" + name
            assert actual_name in raw_files and payload == raw_files[actual_name]
            assert payload == (phase_dir / name).read_bytes()
            members[name] = pin(payload)
            at += 176 + payload_bytes
        assert at == len(archive)
        assert set(members) == {p.name for p in phase_dir.iterdir()}
        assert members["evidence.hiaqj"] == pin(journal)
        reconstructed = b"HIAQOK01" + struct.pack("<3Q", nodes, len(plan), len(journal)) + hashlib.sha256(journal).digest()
        assert len(reconstructed) == 64
        receipt = save(phase + ".reconstructed-component-input.hiaqok", reconstructed)
        phases.append({
            "phase": phase, "nodes": nodes, "plan": pin(plan), "journal": pin(journal),
            "golden_archive": pin(archive), "golden_members": members,
            "archive_member_count": count, "full_archive_extent_consumed": True,
            "archive_header_matches_actual_plan": True,
            "all_members_equal_actual_original_zip_and_local_inputs": True,
            "reconstructed_component_metadata": receipt,
            "receipt_provenance": "Derived from the actual plan node count, plan bytes, journal bytes and journal SHA256; not a retained native driver stdout.",
            "driver_qualification_claimed": False, "whole_cold_qualification_claimed": False,
        })
    for row in config["files"]:
        path = Path(row["local_path"])
        raw, after = read(path)
        assert after == physical[str(path)] and pin(raw) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
    assert identity(ZIP) == zip_before
    result = {
        "schema": "hepta.actual-cold-archive-input-data-relation.v1",
        "status": "COMPLETE_DATA_RELATION_PASS", "run_id": 49697254040,
        "artifact_id": 16952804621, "source_head": "27cf72205df9af0c740f13c1f54acc078ee2b0df",
        "input_manifest": pin(input_raw), "input_file_count": 23,
        "input_bytes": sum(row["bytes"] for row in config["files"]),
        "original_zip_sha256": ZIP_SHA,
        "all_original_input_bytes_and_physical_identity_unchanged": True,
        "phases": phases, "product_executed": False,
        "native_driver_stdout_retained": False,
        "reconstructed_component_metadata_is_native_receipt": False,
        "driver_qualification_claimed": False, "whole_cold_qualified": False,
        "archive_candidate_executed": False,
    }
    raw = (json.dumps(result, indent=2, sort_keys=True) + "\n").encode()
    saved = save("DATA_RELATION.json", raw)
    print(json.dumps({"status": result["status"], "report": saved,
                      "phases": [{"phase": row["phase"], "nodes": row["nodes"],
                                  "archive_members": row["archive_member_count"],
                                  "reconstructed_component_metadata": row["reconstructed_component_metadata"]}
                                 for row in phases]}))


if __name__ == "__main__":
    main()
