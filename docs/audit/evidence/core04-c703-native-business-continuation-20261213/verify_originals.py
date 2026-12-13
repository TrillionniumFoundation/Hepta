"""Reconstruct and verify immutable original evidence; execute no artifact."""
import argparse
import base64
import hashlib
import io
import json
import lzma
from pathlib import Path, PurePosixPath
import tarfile

def digest(data):
    return hashlib.sha256(data).hexdigest()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    published = json.loads((root / "PUBLISHED_FILES.json").read_bytes())
    for entry in published["files"]:
        raw = (root / entry["path"]).read_bytes()
        assert len(raw) == entry["bytes"] and digest(raw) == entry["sha256"], entry["path"]
    archive = json.loads((root / "ARCHIVE-XZ.json").read_bytes())
    pieces = []
    for entry in archive["parts"]:
        encoded = (root / entry["path"]).read_bytes()
        assert len(encoded) == entry["encoded_bytes"] and digest(encoded) == entry["encoded_sha256"]
        raw = base64.b64decode(encoded, validate=True)
        assert len(raw) == entry["bytes"] and digest(raw) == entry["sha256"]
        pieces.append(raw)
    packed = b"".join(pieces)
    assert len(packed) == archive["bytes"] and digest(packed) == archive["sha256"]
    raw_tar = lzma.decompress(packed)
    assert len(raw_tar) == archive["tar_bytes"] and digest(raw_tar) == archive["tar_sha256"]
    manifest_raw = (root / "ORIGINALS-MANIFEST.json").read_bytes()
    assert digest(manifest_raw) == archive["originals_manifest_sha256"]
    manifest = json.loads(manifest_raw)
    expected = {entry["path"]: entry for entry in manifest["entries"]}
    assert len(expected) == len(manifest["entries"])
    with tarfile.open(fileobj=io.BytesIO(raw_tar), mode="r:") as stream:
        members = stream.getmembers()
        assert len(members) == len(expected) and {x.name for x in members} == set(expected)
        args.output.mkdir(mode=0o700)
        for member in members:
            name = PurePosixPath(member.name)
            assert member.isfile() and not name.is_absolute() and ".." not in name.parts
            data = stream.extractfile(member).read()
            entry = expected[member.name]
            assert len(data) == entry["bytes"] and digest(data) == entry["sha256"]
            path = args.output.joinpath(*name.parts)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as output:
                output.write(data)
    print(json.dumps({"status": "ORIGINAL_BYTES_VERIFIED", "members": len(expected),
                      "archive_sha256": archive["sha256"], "business_executed": False}))

if __name__ == "__main__":
    main()
