"""Derive ordered units only from the pinned public composition fixtures."""
import hashlib
import json
import lzma
from pathlib import Path
import sys

if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
    raise SystemExit("use python3 -I -S -B")
here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve(strict=True)
for name, digest in (
    ("bundle.py", "0fd1aab03e88e60642a2f00f8a60d29f7b8aee8ceb670b2a60be396b5a98bd59"),
    ("segments.py", "bb9bd0c332e20a82b4ec085d87b59c2faeb273e6a646db9d9647eaafb6f038d4"),
):
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
sys.path.insert(0, str(root))
import segments as s

pins = [
    ("native-module-composition/page-1.json.xz", "c2e181f6a98593b01e04fedf134ed90e160ed230628143f701f7b5cc8ea53f66"),
    ("native-module-composition/page-2.json.xz", "f932ddb14bae674a45a16c0453d12285e91d8ec689636616cd247e694f8889a5"),
    ("native-resume-image/control.json.xz", "726ac71fa9c05c235b44dbb8e02ec43c19e481c80d612821c37a1cc2f4e7c02b"),
]


def read(idx):
    rel, pin = pins[idx]
    raw = (here.parent / rel).read_bytes()
    assert s.digest(raw) == pin
    payload = lzma.decompress(raw)
    obj = json.loads(payload)
    assert s.wire(obj)[:-1] == payload
    assert s.core.verify_program(payload).canonical_bytes == payload
    return obj


def cases():
    a, b = read(0), read(1)
    first, second = a.pop("functions"), b.pop("functions")
    assert a == b and (len(first), len(second)) == (151, 178)
    return {
        "general": (dict(a, functions=first[:150] + second[:160]),
                    "181ebd24e25b8e59063e00f2077b8424c2cc218963bdc5b8cee4f03e71a4f02d", "E_HIA_LIMIT"),
        "control": (read(2), "9976d4461ac8bdac24f807a9dbef20498d8de08f8b9f635fdf0bbec8b5388996", "PASS")
    }


def split(doc, width):
    fns = doc["functions"]
    for start in range(0, len(fns), width):
        yield s.asm._render_assembly_document(dict(doc, functions=fns[start:start+width])).encode()


def run(doc, pin, status):
    assert s.digest(s.wire(doc)[:-1]) == pin
    rows = []
    for width in (64, 40):
        parts = list(split(doc, width))
        raw, info = s.review(parts)
        assert info["ordinary_verifier"] == status and info["core_sha256"] == pin
        assert info["checked_bodies"] == len(doc["functions"])
        assert s.check(raw, pin) == info
        assert not info["issued_verified_program"]
        obj = json.loads(raw)
        assert [p["source"].encode() for p in obj["segments"]] == parts
        info["source_bytes"] = sum(map(len, parts))
        info["package_bytes"] = len(raw)
        info["segments_by_function"] = [p["functions"] for p in obj["segments"]]
        info["nodes_by_segment"] = [p["nodes"] for p in obj["segments"]]
        assert max(info["nodes_by_segment"]) <= s.core.MAX_NODES
        rows.append(info)
    assert rows[0]["package_sha256"] != rows[1]["package_sha256"]
    return rows


if __name__ == "__main__":
    print(json.dumps({key: run(*v) for key, v in cases().items()}, sort_keys=True, indent=2))

