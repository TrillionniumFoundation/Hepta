"""Remove only complete, byte-verified local duplicates of the retained ZIP."""
import hashlib
import json
import os
import stat
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def stamp(path):
    s = path.lstat()
    assert stat.S_ISREG(s.st_mode) and not path.is_symlink()
    return [s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns,
            s.st_mode, s.st_uid, s.st_nlink]


manifest = json.loads((ROOT / "parts-3m/MANIFEST.json").read_bytes())
archive = ROOT / "original.zip"
original_stamp = stamp(archive)
raw = archive.read_bytes()
assert pin(raw) == manifest["original_zip"]
assert len(manifest["parts"]) == 37 and manifest["part_size_limit"] == 3 * 1024 * 1024
checked = []
offset = 0
for row in manifest["parts"]:
    path = ROOT / "parts-3m" / row["name"]
    before = stamp(path)
    content = path.read_bytes()
    assert row["offset"] == offset and row["index"] == len(checked)
    assert pin(content) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
    assert content == raw[offset:offset + len(content)] and stamp(path) == before
    checked.append((path, before, {"name": path.name, "offset": offset, **pin(content)}))
    offset += len(content)
assert offset == len(raw) and stamp(archive) == original_stamp
report = {
    "schema": "hepta.duplicate-local-parts-removal.v1",
    "original_zip": str(archive), "original_pin": pin(raw),
    "original_archive_retained": True,
    "original_zip_physical_before_and_after_equal": True,
    "duplicate_parts_checked_full_bytes_against_original": len(checked),
    "removed_bytes": offset,
    "original_manifest_retained": str(ROOT / "parts-3m/MANIFEST.json"),
    "complete_public_part_set_claimed": False,
    "only_previously_uploaded_part": 0,
    "restore": "Read retained original.zip. For each manifest row, write its exact slice [offset:offset+bytes] to the original name, chmod 0600, then recompute all three pins. No product execution is needed.",
    "parts": [record for _, _, record in checked],
    "native_or_product_executed": False,
    "old_physical_identity_continuity_claimed": False,
    "first_read_only_attempt": {
        "result": "ABORT_BEFORE_ANY_DELETION", "remaining_parts_observed": 37,
        "cause": "Compared complete stat_result, including read-updated access time; current helper compares the original eight custody fields and complete bytes."
    }
}
for path, before, _ in checked:
    assert stamp(path) == before
    path.unlink()
assert stamp(archive) == original_stamp and pin(archive.read_bytes()) == manifest["original_zip"]
report["remaining_part_files"] = len(list((ROOT / "parts-3m").glob("original.zip.part*")))
output = ROOT / "DUPLICATE_PARTS_CLEANUP.json"
output.write_bytes((json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
fs = os.statvfs(ROOT)
print(json.dumps({"removed_bytes": offset, "parts": len(checked),
    "retained_zip": pin(raw), "report": pin(output.read_bytes()),
    "free_bytes": fs.f_bavail * fs.f_frsize}))
