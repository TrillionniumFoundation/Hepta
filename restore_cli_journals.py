"""Restore exact original journal bytes from the two retained gzip carriers."""
import gzip
import hashlib
import json
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


report = json.loads((ROOT / "cli-progress.json").read_bytes())
carriers = report["lossless_original_carriers"]
assert len(carriers) == 2
restored = []
for item in carriers:
    relative = PurePosixPath(item["member"])
    assert not relative.is_absolute() and ".." not in relative.parts
    carrier_name = item["gzip_path"]
    assert carrier_name in {"modified-cli.journal.gz", "original-cli.journal.gz"}
    compressed = (ROOT / carrier_name).read_bytes()
    assert pin(compressed) == item["gzip"]
    raw = gzip.decompress(compressed)
    assert len(raw) <= 8 * 1024 * 1024 and pin(raw) == item["original"]
    destination = ROOT / "phase-read/selected" / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        assert destination.read_bytes() == raw
    else:
        with destination.open("xb") as stream:
            stream.write(raw)
    assert destination.read_bytes() == raw
    restored.append({"path": str(relative), **pin(raw)})
print(json.dumps({"restored_original_journals": restored, "artifact_execution": False}, sort_keys=True))
