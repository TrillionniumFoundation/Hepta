"""Reconstruct selected CI data bytes from pinned carriers; execute nothing."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath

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
    assert index["schema"] == "hepta.hia.f21.original-ci-selected-data-index.v1"
    expected = {item["path"]: item for item in index["files"]}
    assert len(expected) == index["members"]
    args.output.mkdir(parents=True, exist_ok=False)
    seen = set()
    total = 0
    for number, entry in enumerate(index["carriers"]):
        raw = (args.custody / entry["path"]).read_bytes()
        assert pin(raw) == {key: entry[key] for key in ("bytes", "sha256", "git_blob")}
        carrier = json.loads(raw)
        assert carrier["schema"] == "hepta.hia.f21.original-ci-selected-data-carrier.v1"
        assert carrier["part"] == number and carrier["artifact_executed"] is False
        assert len(carrier["files"]) == entry["files"]
        for item in carrier["files"]:
            name = item["path"]
            path = PurePosixPath(name)
            assert not path.is_absolute() and ".." not in path.parts and name not in seen
            assert item["encoding"] == "gzip-base64"
            assert {k: v for k, v in item.items() if k != "data_base64"} == expected[name]
            packed = base64.b64decode(item["data_base64"], validate=True)
            assert len(packed) == item["gzip_bytes"]
            assert hashlib.sha256(packed).hexdigest() == item["gzip_sha256"]
            data = gzip.decompress(packed)
            assert pin(data) == {key: item[key] for key in ("bytes", "sha256", "git_blob")}
            target = args.output.joinpath(*path.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            assert target.read_bytes() == data
            seen.add(name)
            total += len(data)
    assert seen == set(expected) and total == index["decoded_bytes"]
    report = {"schema": "hepta.hia.f21.original-ci-carrier-readback.v1",
              "index": pin(index_raw), "files": len(seen), "decoded_bytes": total,
              "all_full_raw_bytes_verified": True, "artifact_executed": False,
              "whole_official_ZIP_SHA256_independently_verified": False}
    (args.output / "carrier-readback.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps(report, sort_keys=True))

if __name__ == "__main__":
    main()
