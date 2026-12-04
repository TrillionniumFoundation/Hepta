"""Verify and reconstruct the owned Source48 full ZIP from complete Git data carriers."""
import argparse
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile
import zlib

EXPECTED_ZIP_BYTES = 11408076
EXPECTED_ZIP_SHA256 = "54c4dc612120e95c3fd90f5d6cd6a7449d4f8bea0a4ccbfab0fd4cf9b6c9f1de"
EXPECTED_INVENTORY_SHA256 = "3d9ac387e1f0be2d422c1ca88692390b9782453052e958438780913496875da0"
EXPECTED_INVENTORY_BLOB = "e6ecab104c2b3034b013b67eaf104c3ba6469f72"

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("custody", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    index_raw = (args.custody / "index.json").read_bytes()
    index = json.loads(index_raw)
    assert index["schema"] == "hepta.hia.owned-source48-full-zip-custody.v2"
    assert index["source_base_commit"] == "4f50c998f1f8495327e412fc7722f8fb7cdc7943"
    assert index["candidate_source_relation_git_blob"] == "1c359d837f4e3f0c412ea6e7c9939118ea3a76b7"
    assert index["zip_bytes"] == EXPECTED_ZIP_BYTES and index["zip_sha256"] == EXPECTED_ZIP_SHA256
    assert len(index["parts"]) == index["expected_parts"] == 30
    inventory_raw = (args.custody / "all-inventory.json").read_bytes()
    inventory_pin = pin(inventory_raw)
    assert inventory_pin["sha256"] == EXPECTED_INVENTORY_SHA256
    assert inventory_pin["git_blob"] == EXPECTED_INVENTORY_BLOB
    inventory = json.loads(inventory_raw)
    assert len(inventory) == 181 and sum(row["bytes"] for row in inventory) == 692914430
    args.output.mkdir(parents=True, exist_ok=False)
    archive = args.output / "source48-complete-v2.zip"
    total = 0
    digest = hashlib.sha256()
    complete_parts = []
    with archive.open("xb") as stream:
        for number, row in enumerate(index["parts"]):
            raw = (args.custody / Path(row["path"]).name).read_bytes()
            raw_pin = pin(raw)
            assert raw_pin["git_blob"] == row["git_blob"] and len(raw) == row["carrier_bytes"]
            carrier = json.loads(raw)
            assert carrier["schema"] == "hepta.hia.owned-source48-zip-carrier.v2"
            assert carrier["part_index"] == number and carrier["artifact_executed"] is False
            assert carrier["source_base_commit"] == index["source_base_commit"]
            assert carrier["source_relation_git_blob"] == index["candidate_source_relation_git_blob"]
            assert carrier["zip_bytes"] == EXPECTED_ZIP_BYTES
            assert carrier["zip_sha256"] == EXPECTED_ZIP_SHA256
            assert carrier["offset"] == row["zip_offset"] == total
            encoded = carrier["data_base64"].encode("ascii")
            assert hashlib.sha256(encoded).hexdigest() == carrier["base64_sha256"]
            data = base64.b64decode(encoded, validate=True)
            assert base64.b64encode(data) == encoded
            assert len(data) == carrier["bytes"] == row["zip_bytes"]
            assert hashlib.sha256(data).hexdigest() == carrier["sha256"] == row["zip_part_sha256"]
            stream.write(data)
            total += len(data)
            digest.update(data)
            complete_parts.append({"number": number, "carrier": raw_pin,
                                   "offset": row["zip_offset"], "bytes": len(data),
                                   "sha256": carrier["sha256"]})
    assert total == EXPECTED_ZIP_BYTES and digest.hexdigest() == EXPECTED_ZIP_SHA256
    expected = {row["path"]: row for row in inventory}
    assert len(expected) == len(inventory)
    actual_files = []
    with zipfile.ZipFile(archive) as source:
        members = source.infolist()
        assert len(members) == len(expected) and {item.filename for item in members} == set(expected)
        for member in members:
            name = member.filename
            path = PurePosixPath(name)
            assert not path.is_absolute() and ".." not in path.parts and not member.is_dir()
            row = expected[name]
            assert member.file_size == row["bytes"] and f"{member.CRC:08x}" == row["crc32"]
            h = hashlib.sha256()
            git = hashlib.sha1(b"blob " + str(member.file_size).encode() + b"\0")
            size = 0
            crc = 0
            with source.open(member) as stream:
                while True:
                    data = stream.read(1 << 20)
                    if not data:
                        break
                    size += len(data)
                    h.update(data)
                    git.update(data)
                    crc = zlib.crc32(data, crc)
            assert size == row["bytes"] and h.hexdigest() == row["sha256"]
            assert git.hexdigest() == row["git_blob"] and f"{crc & 0xffffffff:08x}" == row["crc32"]
            actual_files.append({"path": name, "bytes": size, "sha256": h.hexdigest(),
                                 "git_blob": git.hexdigest(), "crc32": row["crc32"],
                                 "complete_original_bytes_verified": True})
    report = {"schema": "hepta.hia.owned-source48-full-zip-readback.v2",
              "source_base_commit": index["source_base_commit"],
              "candidate_source_relation_git_blob": index["candidate_source_relation_git_blob"],
              "index": pin(index_raw), "inventory": inventory_pin,
              "zip": {"bytes": total, "sha256": digest.hexdigest()},
              "all30_complete_carriers_verified": True, "parts": complete_parts,
              "members": len(actual_files), "decoded_bytes": sum(x["bytes"] for x in actual_files),
              "all181_complete_original_member_crc_sha_git_verified": True,
              "files": actual_files, "artifact_executed": False,
              "original_F17_GitHub_failure_unchanged": True}
    raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
    (args.output / "readback.json").write_bytes(raw)
    print(json.dumps({"report": pin(raw), "zip": report["zip"], "members": report["members"],
                      "decoded_bytes": report["decoded_bytes"], "artifact_executed": False}, sort_keys=True))

if __name__ == "__main__":
    main()
