"""Restore the complete original Actions ZIP from bounded text carriers as data."""
import argparse
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    manifest = json.loads((root / "original-zip/manifest.json").read_bytes())
    assert manifest["artifact_id"] == 15821170158
    assert manifest["run_id"] == 47292223429 and manifest["job_id"] == 144903111854
    assert manifest["bytes"] == 6306951
    assert manifest["sha256"] == "d3ab480535f6ab396bd6477251e1cb7d2b028c80784feb3ac60bddf99a15889c"
    assert len(manifest["chunks"]) == 17
    whole = bytearray()
    for index, row in enumerate(manifest["chunks"]):
        name = PurePosixPath(row["path"])
        assert str(name) == f"original-zip/chunks/{index:04d}.base64"
        assert not name.is_absolute() and ".." not in name.parts
        encoded = (root / name).read_bytes()
        assert pin(encoded) == {key: row[key] for key in pin(encoded)}
        assert encoded.endswith(b"\n") and encoded.count(b"\n") == 1
        raw = base64.b64decode(encoded[:-1], validate=True)
        assert row["offset"] == len(whole)
        assert len(raw) == row["decoded_bytes"]
        assert hashlib.sha256(raw).hexdigest() == row["decoded_sha256"]
        assert len(raw) == 393216 if index < 16 else len(raw) == 15495
        whole.extend(raw)
    identity = pin(whole)
    assert identity == {key: manifest[key] for key in identity}
    with args.output.open("xb") as output:
        output.write(whole)
    assert args.output.read_bytes() == whole
    print(json.dumps({"restored_original_zip": identity, "chunks_full_bytes_verified": 17,
                      "artifact_execution": False}, sort_keys=True))


if __name__ == "__main__":
    main()
