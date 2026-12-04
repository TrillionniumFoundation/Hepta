"""Record every retained packet byte, excluding generated inverse scratch."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def row(path):
    raw = path.read_bytes()
    return {"path": path.relative_to(ROOT).as_posix(), "mode": "100644",
            "type": "blob", "bytes": len(raw),
            "sha": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(),
            "sha256": hashlib.sha256(raw).hexdigest()}


rows = []
for path in sorted(ROOT.rglob("*")):
    if not path.is_file():
        continue
    relative = path.relative_to(ROOT)
    if (relative.name in {"FILE_MANIFEST.json", "UPLOAD_MANIFEST.json"}
            or "__pycache__" in relative.parts
            or any(part.startswith("inverse-check") for part in relative.parts)):
        continue
    rows.append(row(path))
assert not any(r["path"].startswith(".github/") for r in rows)
manifest = ROOT / "FILE_MANIFEST.json"
manifest.write_text(json.dumps({"schema": "hepta.archive-forward.source-packet-file-manifest.v2",
                               "files": rows}, indent=2, sort_keys=True) + "\n")
upload = rows + [row(manifest)]
(ROOT / "UPLOAD_MANIFEST.json").write_text(json.dumps(upload, indent=2, sort_keys=True) + "\n")
print(json.dumps({"files": len(upload), "bytes": sum(r["bytes"] for r in upload),
                  "unique_blobs": len({r["sha"] for r in upload}),
                  "manifest": row(manifest)}, sort_keys=True))
