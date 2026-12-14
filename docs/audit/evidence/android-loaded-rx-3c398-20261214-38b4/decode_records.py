"""Restore pinned original JSON records without producer or device execution."""
import base64
from hashlib import sha256
import json
import lzma
from pathlib import Path
root = Path(__file__).resolve().parent / "retained"
manifest = json.loads((root / "MANIFEST.json").read_bytes())
assert manifest["compressed_bytes"] == 539552
assert manifest["compressed_sha256"] == "26fb0c5cddfc1ad27fdd48caf05b0d707d3555d19c9add69b289c5011faed6bc"
assert manifest["wire_bytes"] == 4903401 and manifest["wire_sha256"] == "f78507c22e569a96c63663e39a4df93a9b91aa2cb3d0ab06b650d200188948d0"
assert len(manifest["parts"]) == 22
parts = []
for index, item in enumerate(manifest["parts"]):
    name = Path(item["path"]).name
    assert name == "part-%03d.b64" % index
    raw = (root / name).read_bytes()
    assert len(raw) == item["bytes"] <= 32768 and sha256(raw).hexdigest() == item["sha256"]
    parts.append(raw)
packed = base64.b64decode(b"".join(parts), validate=True)
assert len(packed) == manifest["compressed_bytes"] and sha256(packed).hexdigest() == manifest["compressed_sha256"]
decoder = lzma.LZMADecompressor(memlimit=64*1024*1024)
wire = decoder.decompress(packed, max_length=4903402)
assert decoder.eof and not decoder.unused_data
assert len(wire) == manifest["wire_bytes"] and sha256(wire).hexdigest() == manifest["wire_sha256"]
document = json.loads(wire)
assert len(document["members"]) == manifest["members"] == 80
for item in document["members"].values():
    data = base64.b64decode(item["base64"], validate=True)
    assert len(data) == item["bytes"] and sha256(data).hexdigest() == item["sha256"]
path = root / "ORIGINAL_RECORDS.json"
if path.exists():
    assert path.read_bytes() == wire
else:
    path.write_bytes(wire)
print("80 complete original records verified:", path)
