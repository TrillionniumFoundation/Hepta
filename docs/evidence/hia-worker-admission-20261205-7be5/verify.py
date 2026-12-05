#!/usr/bin/env python3
"""Check the complete evidence archive without executing any included program."""
import hashlib, io, json, pathlib, sys, tarfile
root = pathlib.Path(sys.argv[1]) if len(sys.argv) == 2 else pathlib.Path(__file__).resolve().parent
pins = {
    "manifest.json": "63cf01ad5420bcdff52ead08e6a9a9fe69673dfc0212af3d74384adb928bfd08",
    "archive-index.json": "d19541f38bb70bac34455b8c7f9110412b09eaea286c4ab2ac093392af8a0781",
    "inventory.json": "0714a0d5f3ee35102925e6e5e946e8b0717623261976effc152f9c58353ac2dd",
}
def digest(raw): return hashlib.sha256(raw).hexdigest()
values = {}
for name, expected in pins.items():
    raw = (root / name).read_bytes()
    if digest(raw) != expected: raise ValueError("metadata identity mismatch: " + name)
    values[name] = json.loads(raw)
index = values["archive-index.json"]
if values["manifest.json"]["archive"] != index:
    raise ValueError("manifest/archive relationship differs")
pieces = []
for item in index["archive"]["parts"]:
    path = pathlib.PurePosixPath(item["path"])
    if path.name != item["path"]: raise ValueError("unsafe part path")
    raw = (root / path.name).read_bytes()
    if len(raw) != item["bytes"] or digest(raw) != item["sha256"]:
        raise ValueError("archive part differs: " + path.name)
    pieces.append(raw)
raw = b"".join(pieces)
if len(raw) != index["archive"]["bytes"] or digest(raw) != index["archive"]["sha256"]:
    raise ValueError("complete archive differs")
expected = values["inventory.json"]["files"]
if len({x["path"] for x in expected}) != len(expected):
    raise ValueError("duplicate inventory path")
with tarfile.open(fileobj=io.BytesIO(raw), mode="r:gz") as archive:
    members = archive.getmembers()
    if len({x.name for x in members}) != len(members):
        raise ValueError("duplicate archive path")
    if sorted(x.name for x in members) != sorted(x["path"] for x in expected):
        raise ValueError("archive path set differs")
    for item in expected:
        path = pathlib.PurePosixPath(item["path"])
        member = archive.getmember(item["path"])
        if path.is_absolute() or ".." in path.parts or not member.isfile():
            raise ValueError("non-regular or unsafe raw path")
        data = archive.extractfile(member).read()
        if member.mode != int(item["mode"], 8):
            raise ValueError("raw mode differs: " + item["path"])
        if len(data) != item["bytes"] or digest(data) != item["sha256"]:
            raise ValueError("raw bytes differ: " + item["path"])
if len(expected) != index["raw_files"] or sum(x["bytes"] for x in expected) != index["raw_bytes"]:
    raise ValueError("raw totals differ")
print(json.dumps({"integrity_verified": True, "files": len(expected),
                  "raw_bytes": index["raw_bytes"],
                  "archive_sha256": digest(raw),
                  "scope": values["manifest.json"]["scope"]}, sort_keys=True))
