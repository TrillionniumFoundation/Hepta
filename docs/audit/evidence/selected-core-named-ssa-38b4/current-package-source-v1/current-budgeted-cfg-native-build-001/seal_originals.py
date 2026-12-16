"""Seal already completed observations as data; never run project code."""
from pathlib import Path
import gzip
import hashlib
import io
import json
import os
import stat
import tarfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
ROOTS = ("current-budgeted-cfg-emission-001", "current-budgeted-cfg-build-001", "current-budgeted-cfg-build-002")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def dump(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def main():
    members = []
    archive = HERE / "COMPLETE_ORIGINALS_002.tar.gz"
    with archive.open("xb") as output:
        with gzip.GzipFile(fileobj=output, mode="wb", filename="", mtime=0, compresslevel=9) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.PAX_FORMAT) as tar:
                for directory in ROOTS:
                    root = BASE / directory
                    for path in sorted(root.rglob("*")):
                        before = path.lstat()
                        if stat.S_ISDIR(before.st_mode):
                            continue
                        assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and before.st_uid in (0, os.getuid())
                        assert 0 <= before.st_size <= 64 << 20
                        raw = path.read_bytes()
                        after = path.lstat()
                        assert all(getattr(after, key) == getattr(before, key) for key in ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns"))
                        relative = str(path.relative_to(BASE))
                        record = {"path": relative, "mode": stat.S_IMODE(before.st_mode), **pin(raw)}
                        members.append(record)
                        info = tarfile.TarInfo(relative)
                        info.size = len(raw)
                        info.mode = record["mode"]
                        info.uid = info.gid = 0
                        info.uname = info.gname = ""
                        info.mtime = 0
                        tar.addfile(info, io.BytesIO(raw))
        output.flush()
        os.fsync(output.fileno())
    archive_raw = archive.read_bytes()
    by_path = {row["path"]: row for row in members}
    assert len(by_path) == len(members)
    with tarfile.open(fileobj=io.BytesIO(archive_raw), mode="r:gz") as tar:
        found = []
        for member in tar.getmembers():
            assert member.isfile() and not member.issym() and not member.islnk()
            assert member.name in by_path and member.name not in found
            row = by_path[member.name]
            data = tar.extractfile(member).read()
            assert pin(data) == {k: row[k] for k in ("bytes", "sha256", "git_blob")}
            assert data == (BASE / member.name).read_bytes() and member.mode == row["mode"]
            found.append(member.name)
        assert set(found) == set(by_path)
    manifest = {"schema": "hepta.current-budgeted-cfg-originals-capsule.v1",
                "complete_members": len(members), "complete_raw_bytes": sum(r["bytes"] for r in members),
                "archive": pin(archive_raw), "members": members,
                "member_bytes_and_modes_fully_reread": True,
                "original_emission_nine_calls": "PASS", "original_module_attempt001": "FAIL-before-native-calls",
                "original_module_attempt002": "PASS-nine-phases-seven-calls",
                "product_sources_or_originals_modified": False, "project_imported": False,
                "native_calls_run_by_sealing": 0, "target_executed": False}
    with (HERE / "CAPSULE_MEMBERS.json").open("xb") as stream:
        stream.write(dump(manifest))
    print(json.dumps({k:manifest[k] for k in ("complete_members","complete_raw_bytes","archive","member_bytes_and_modes_fully_reread")},sort_keys=True))


if __name__ == "__main__":
    main()
