#!/usr/bin/env python3
"""Read only the fixed public transport; never import or execute product code."""
from __future__ import annotations
import concurrent.futures
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import ssl
import sys
import tarfile
import time
import traceback
import urllib.error
import urllib.request

COMMIT = "223fb8fe5d039815b6601c0da88d176735831dd6"
PREFIX = "docs/audit/evidence/core03-installed-native-inputs-v1-38b4/transport/"
ROOT = Path("/tmp/hia-old1889-public-capsule-38b4-v1")
SOURCE = "81635e24f56c18120f7430bece161452324a6718"
INDEX = (21365, "578f1ba1f948a28085b1ea7178252c4fba3dc162cef11c152de9e33358380887", "5fb9802191fcdbbe927f4daebf0b51e3321d2b0a")
INVENTORY = (478942, "d608d7e5763f3bbe03d05e2103568a443cdeafd1f08cdfbda81711a82663bff3", "3dc0c585386af0b9dbb1a22a5442a041a336e18b")
CAPSULE = (63813660, "02b98a03fd5692e8c3bd944ba3eeb016673070add01e43ecfc9f5201125f3f87")
RESERVE = 256 * 1024 * 1024
CTX = ssl.create_default_context(cafile="/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem")
RESULT = {
    "schema": "hepta.audit.old1889-public-transport-complete-readback.v1",
    "status": "STARTED",
    "public_commit": COMMIT,
    "source_head": SOURCE,
    "parts": [],
    "files": [],
    "data_only": True,
    "native_calls": 0,
    "qualification": {
        "installed_rebuild_pass": False,
        "original_materialization_state": "UNKNOWN",
        "original_installed_gate": "namespace preflight FAIL; preserved",
        "current_1913_qualification": False,
    },
}
def require(value, message):
    if not value:
        raise ValueError(message)
def git_sha(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
def pins(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "git_blob": git_sha(raw)}
def check(raw, expected):
    actual = pins(raw)
    require((actual["bytes"], actual["sha256"], actual["git_blob"]) == tuple(expected), "full byte pin mismatch")
    return actual
def write(path, raw, mode=0o400):
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    path.chmod(mode)
def dump(name, value):
    write(ROOT / name, (json.dumps(value, sort_keys=True, indent=2) + "\n").encode("utf-8"))
def fetch(path, expected):
    url = "https://raw.githubusercontent.com/TrillionniumFoundation/Hepta/" + COMMIT + "/" + path
    errors = []
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, context=CTX, timeout=45) as response:
                raw = response.read(expected[0] + 1)
            row = check(raw, expected)
            return raw, row, errors
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as error:
            errors.append({"attempt": attempt + 1, "type": type(error).__name__, "message": str(error)})
            if attempt == 2:
                raise
    raise AssertionError("unreachable")
def file_pins(path):
    size = path.stat().st_size
    sha = hashlib.sha256()
    git = hashlib.sha1(b"blob " + str(size).encode("ascii") + b"\0")
    count = 0
    with path.open("rb") as stream:
        for raw in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(raw); git.update(raw); count += len(raw)
    return {"bytes": count, "sha256": sha.hexdigest(), "git_blob": git.hexdigest()}
def stamp(path):
    value = path.stat(follow_symlinks=False)
    return {"dev": value.st_dev, "inode": value.st_ino, "mode": value.st_mode, "nlink": value.st_nlink, "size": value.st_size, "mtime_ns": value.st_mtime_ns, "ctime_ns": value.st_ctime_ns}
def main():
    require(not ROOT.exists(), "owned output already exists; do not replay")
    require(shutil.disk_usage(ROOT.parent).free > RESERVE + 2 * CAPSULE[0] + 16 * 1024 * 1024, "transport space reserve")
    ROOT.mkdir(mode=0o700)
    capsule = ROOT / "payload.tar.xz"
    before = None
    primary = None
    after_errors = []
    started = time.monotonic_ns()
    try:
        index_raw, index_pin, index_errors = fetch(PREFIX + "PARTS.json", INDEX)
        inventory_raw, inventory_pin, inventory_errors = fetch(PREFIX + "INVENTORY.json", INVENTORY)
        write(ROOT / "PARTS_ORIGINAL.json", index_raw)
        write(ROOT / "INVENTORY_ORIGINAL.json", inventory_raw)
        index = json.loads(index_raw)
        inventory = json.loads(inventory_raw)
        RESULT["index"] = {**index_pin, "read_errors": index_errors}
        RESULT["inventory"] = {**inventory_pin, "read_errors": inventory_errors}
        require(index["source_head"] == inventory["source_head"] == SOURCE, "source identity")
        require(index["published_parts"] == index["part_count"] == 61 and index["complete"] is False, "frozen pending complete index")
        require(index["archive"] == inventory["archive"] == {"bytes": CAPSULE[0], "sha256": CAPSULE[1]}, "archive identity")
        require(inventory["file_count"] == 1897 and inventory["source_count"] == 1889 and inventory["total_bytes"] == 683934198, "inventory totals")
        require(isinstance(inventory["files"], dict) and len(inventory["files"]) == 1897, "complete file inventory")
        parts = index["parts"]
        require(len(parts) == 61, "part count")
        offset = 0
        for number, row in enumerate(parts):
            require(row["index"] == number and row["offset"] == offset, "part continuity")
            require(row["path"] == PREFIX + "payload/part-" + str(number).zfill(3) + ".bin", "part path")
            offset += row["bytes"]
        require(offset == CAPSULE[0], "complete byte extent")
        part_dir = ROOT / "parts"
        part_dir.mkdir(mode=0o700)
        def read_part(row):
            raw, actual, errors = fetch(row["path"], (row["bytes"], row["sha256"], row["git_blob"]))
            path = part_dir / ("part-" + str(row["index"]).zfill(3) + ".bin")
            write(path, raw)
            return {**row, "actual": actual, "read_errors": errors}
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
            futures = [pool.submit(read_part, row) for row in parts]
            for future in concurrent.futures.as_completed(futures):
                RESULT["parts"].append(future.result())
                if len(RESULT["parts"]) % 10 == 0:
                    print("PUBLIC_PARTS", len(RESULT["parts"]), "/61", flush=True)
        RESULT["parts"].sort(key=lambda row: row["index"])
        with capsule.open("xb") as target:
            for row in parts:
                with (part_dir / ("part-" + str(row["index"]).zfill(3) + ".bin")).open("rb") as source:
                    shutil.copyfileobj(source, target, 1024 * 1024)
            target.flush(); os.fsync(target.fileno())
        capsule.chmod(0o400)
        full = file_pins(capsule)
        require((full["bytes"], full["sha256"]) == CAPSULE, "full original capsule mismatch")
        before = stamp(capsule)
        RESULT["archive"] = full
        RESULT["archive_stamp_before"] = before
        print("COMPLETE_CAPSULE", full, flush=True)
        seen = []
        total = 0
        source_count = 0
        with tarfile.open(capsule, mode="r|xz") as archive:
            for member in archive:
                name = member.name
                require(name.startswith("retained/"), "member prefix")
                rel = name[len("retained/"):]
                path = PurePosixPath(rel)
                require(rel and str(path) == rel and not path.is_absolute() and ".." not in path.parts, "canonical member path")
                require(rel in inventory["files"] and rel not in seen, "unexpected or duplicate member")
                require(member.isfile() and not member.issym() and not member.islnk(), "regular member required")
                expected = inventory["files"][rel]
                require(member.size == expected["bytes"] and member.mode == expected["mode"], "member size or mode")
                require(member.uid == member.gid == member.mtime == 0 and member.uname == member.gname == "", "serializer metadata")
                require(set(member.pax_headers) <= {"path"}, "unexpected PAX header")
                stream = archive.extractfile(member)
                require(stream is not None, "missing file stream")
                sha = hashlib.sha256()
                git = hashlib.sha1(b"blob " + str(member.size).encode("ascii") + b"\0")
                count = 0
                with stream:
                    for raw in iter(lambda: stream.read(1024 * 1024), b""):
                        sha.update(raw); git.update(raw); count += len(raw)
                require(count == member.size and sha.hexdigest() == expected["sha256"], "logical input mismatch: " + rel)
                RESULT["files"].append({"path": rel, "bytes": count, "sha256": sha.hexdigest(), "git_blob": git.hexdigest(), "mode": member.mode})
                seen.append(rel)
                total += count
                source_count += rel.startswith("native-source-export/run/source/")
        require(seen == sorted(inventory["files"]), "complete sorted inventory correspondence")
        require(total == 683934198 and source_count == 1889 and len(seen) - source_count == 8, "complete logical input counts")
        RESULT["verified_file_count"] = len(seen)
        RESULT["verified_source_count"] = source_count
        RESULT["verified_non_source_count"] = len(seen) - source_count
        RESULT["verified_total_bytes"] = total
        RESULT["non_source_inputs"] = [row for row in RESULT["files"] if not row["path"].startswith("native-source-export/run/source/")]
        RESULT["status"] = "COMPLETE_ORIGINAL_TRANSPORT_AND_INPUTS_RECOVERED"
    except BaseException as error:
        primary = error
        RESULT["status"] = "FAIL"
        RESULT["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        if capsule.exists():
            try:
                after = file_pins(capsule)
                after_stamp = stamp(capsule)
                RESULT["archive_after"] = after
                RESULT["archive_stamp_after"] = after_stamp
                if before is not None:
                    require(after_stamp == before and after == RESULT["archive"], "capsule changed during logical read")
            except BaseException as error:
                after_errors.append({"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()})
        RESULT["after_errors"] = after_errors
        RESULT["elapsed_ns"] = time.monotonic_ns() - started
        if after_errors:
            RESULT["status"] = "FAIL"
        dump("RESULT.json", RESULT)
        summary = {key: value for key, value in RESULT.items() if key not in ("parts", "files")}
        dump("SUMMARY.json", summary)
        print(json.dumps(summary, sort_keys=True), flush=True)
    if primary is not None or after_errors:
        raise SystemExit(1)
if __name__ == "__main__":
    main()
