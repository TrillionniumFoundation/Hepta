"""Restore original ZIP/member bytes from checked base64 carriers; never execute them."""
import base64
import hashlib
import json
from pathlib import Path, PurePosixPath
import zipfile

ROOT = Path(__file__).resolve().parent
index = json.loads((ROOT / "carrier-index.json").read_bytes())
blocks = []
for row in index["parts"]:
    raw = (ROOT / row["path"]).read_bytes()
    assert len(raw) == row["bytes"] and hashlib.sha256(raw).hexdigest() == row["sha256"]
    assert raw.endswith(b"\n")
    block = base64.b64decode(raw[:-1], validate=True)
    assert len(block) == row["decoded_bytes"]
    blocks.append(block)
original = b"".join(blocks)
assert len(original) == index["original"]["bytes"]
assert hashlib.sha256(original).hexdigest() == index["original"]["sha256"]


def create_or_compare(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.is_file() and not path.is_symlink() and path.read_bytes() == raw
    else:
        with path.open("xb") as stream:
            stream.write(raw)


create_or_compare(ROOT / "original.zip", original)
seen = set()
with zipfile.ZipFile(ROOT / "original.zip") as container:
    for item in container.infolist():
        path = PurePosixPath(item.filename)
        assert not path.is_absolute() and ".." not in path.parts and "\\" not in item.filename
        assert item.filename not in seen and not item.is_dir() and not item.flag_bits & 1
        seen.add(item.filename)
        raw = container.read(item)
        assert len(raw) == item.file_size
        create_or_compare(ROOT / "raw" / path, raw)
assert len(seen) == 14
print("Restored exact original ZIP and all 14 original member files; executed none.")
