"""Read-only payload/RECORD comparison of two ordinary unsigned developer wheels.

The HIA diagnostic streams ZIP members and never extracts, imports, installs,
or executes wheel code. It is not an installer, signature/security validator,
runtime authorization or replacement for the ordinary package gates.
"""
from __future__ import annotations

import argparse
import base64
import csv
from hashlib import sha256
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import zipfile


SCHEMA = "hepta.hia.developer-wheel-archive-parity.v1"
MAX_ARCHIVE = 256 * 1024 * 1024
MAX_PAYLOAD = 512 * 1024 * 1024
MAX_FILE = 128 * 1024 * 1024
MAX_RECORD = 8 * 1024 * 1024
MAX_MEMBERS = 16384
MAX_PATH = 4096
CHUNK = 65536


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _relative(name):
    _require(isinstance(name, str) and 0 < len(name.encode("utf-8")) <= MAX_PATH,
             "bounded member path required")
    _require(not any(ord(c) < 32 or ord(c) == 127 for c in name)
             and "\\" not in name and ":" not in name,
             "noncanonical member path")
    p = PurePosixPath(name)
    _require(not p.is_absolute() and p.as_posix() == name
             and not any(c in ("", ".", "..") for c in name.split("/")),
             "noncanonical relative member path: " + repr(name))
    return name


def _digest(stream, expected, maximum, keep=False):
    _require(0 <= expected <= maximum, "bounded member extent required")
    digest = sha256()
    count = 0
    retained = bytearray() if keep else None
    for data in iter(lambda: stream.read(CHUNK), b""):
        count += len(data)
        _require(count <= expected, "member exceeds declared extent")
        digest.update(data)
        if retained is not None:
            retained.extend(data)
    _require(count == expected, "member extent mismatch")
    return {"sha256": digest.hexdigest(), "size": count}, (
        bytes(retained) if retained is not None else None)


def _snapshot(st):
    return (st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, st.st_ctime_ns)


def _inventory(wheel):
    infos = wheel.infolist()
    _require(0 < len(infos) <= MAX_MEMBERS, "bounded member count required")
    files, directories = {}, set()
    seen = set()
    total = 0
    for info in infos:
        _require(info.orig_filename == info.filename, "truncated ZIP name")
        directory = info.is_dir()
        name = _relative(info.filename[:-1] if directory else info.filename)
        _require(name not in seen, "duplicate member: " + repr(name))
        seen.add(name)
        _require(not (info.flag_bits & 1), "encrypted member outside diagnostic profile")
        mode = stat.S_IFMT(info.external_attr >> 16) if info.create_system == 3 else 0
        _require(mode in (0, stat.S_IFDIR if directory else stat.S_IFREG),
                 "nonregular member: " + repr(name))
        if directory:
            _require(info.file_size == 0, "directory has nonempty payload")
            directories.add(name)
        else:
            _require(0 <= info.file_size <= MAX_FILE, "bounded member extent required")
            files[name] = info
            total += info.file_size
            _require(total <= MAX_PAYLOAD, "bounded total payload required")
    for name in seen:
        segments = name.split("/")
        _require(not any("/".join(segments[:i]) in files for i in range(1, len(segments))),
                 "file also used as directory: " + repr(name))
    dist = {p.split("/")[0] for p in seen if p.split("/")[0].endswith(".dist-info")}
    _require(len(dist) == 1, "one ordinary dist-info directory required")
    dist = dist.pop()
    for basename in ("RECORD", "METADATA", "WHEEL"):
        _require(dist + "/" + basename in files, "RECORD/METADATA/WHEEL required")
    _require(not any(dist + "/" + x in files for x in ("RECORD.jws", "RECORD.p7s")),
             "signed RECORD outside this unsigned diagnostic")
    record = dist + "/RECORD"
    _require(files[record].file_size <= MAX_RECORD, "bounded RECORD extent required")
    return files, sorted(directories), record, total


def _validate_record(record_bytes, record_name, members):
    rows = set()
    data = io.StringIO(record_bytes.decode("utf-8"), newline="")
    for row in csv.reader(data, strict=True):
        _require(len(row) == 3, "malformed RECORD row")
        name, digest, size = row
        _relative(name)
        _require(name not in rows, "duplicate RECORD row: " + repr(name))
        _require(name in members, "RECORD names absent member: " + repr(name))
        rows.add(name)
        if name == record_name:
            _require(digest == "" and size == "", "RECORD self row must be unhashed")
            continue
        member = members[name]
        want = "sha256=" + base64.urlsafe_b64encode(
            bytes.fromhex(member["sha256"])).rstrip(b"=").decode("ascii")
        _require(digest == want, "RECORD hash mismatch: " + repr(name))
        _require(size == str(member["size"]), "RECORD size mismatch: " + repr(name))
    _require(rows == members.keys(), "RECORD missing members: " + repr(sorted(members.keys() - rows)))
    return len(rows)


def inspect_wheel(path: Path):
    """Read only the bounded unsigned ZIP and verify its complete ordinary RECORD."""
    with path.open("rb") as raw:
        before = os.fstat(raw.fileno())
        _require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_ARCHIVE,
                 "bounded regular wheel archive required")
        archive, _ = _digest(raw, before.st_size, MAX_ARCHIVE)
        raw.seek(0)
        with zipfile.ZipFile(raw, "r") as wheel:
            entries, directories, record, total = _inventory(wheel)
            members = {}
            record_bytes = None
            for name, info in entries.items():
                is_record = name == record
                with wheel.open(info, "r") as stream:
                    observed, content = _digest(stream, info.file_size,
                                                MAX_RECORD if is_record else MAX_FILE,
                                                keep=is_record)
                members[name] = observed
                if is_record:
                    record_bytes = content
            row_count = _validate_record(record_bytes, record, members)
        raw.seek(0)
        final, _ = _digest(raw, before.st_size, MAX_ARCHIVE)
        _require(final == archive and _snapshot(os.fstat(raw.fileno())) == _snapshot(before),
                 "wheel archive changed during observation")
    canonical = json.dumps([members, directories], sort_keys=True,
                           separators=(",", ":"), ensure_ascii=True).encode("ascii")
    return {"archive_sha256": archive["sha256"], "archive_bytes": archive["size"],
            "payload_identity_sha256": sha256(canonical).hexdigest(),
            "record_path": record, "record_sha256": members[record]["sha256"],
            "record_rows": row_count, "record_hashed_rows": row_count - 1,
            "record_verified": True, "file_count": len(members), "directory_count": len(directories),
            "payload_bytes": total, "members": members, "directories": directories}


def verify_wheel_parity(direct: Path, from_sdist: Path):
    """Require equal file payload bytes (including raw RECORD) and directory roster."""
    a = inspect_wheel(direct)
    b = inspect_wheel(from_sdist)
    x, y = a.pop("members"), b.pop("members")
    xd, yd = set(a.pop("directories")), set(b.pop("directories"))
    missing = sorted(x.keys() - y.keys())
    extra = sorted(y.keys() - x.keys())
    changed = sorted(name for name in x.keys() & y.keys() if x[name] != y[name])
    missing_dirs, extra_dirs = sorted(xd - yd), sorted(yd - xd)
    ok = not (missing or extra or changed or missing_dirs or extra_dirs)
    return {"schema": SCHEMA, "ok": ok, "status": "parity" if ok else "different",
            "direct": a, "from_sdist": b, "exact_file_count": len(x.keys() & y.keys()) - len(changed),
            "only_direct_files": missing, "only_sdist_files": extra,
            "different_file_bytes": changed, "only_direct_directories": missing_dirs,
            "only_sdist_directories": extra_dirs,
            "whole_archive_bytes_equal": a["archive_sha256"] == b["archive_sha256"],
            "wheel_execution_qualified": False, "install_qualified": False}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direct", type=Path)
    parser.add_argument("from_sdist", type=Path)
    args = parser.parse_args(argv)
    try:
        report = verify_wheel_parity(args.direct, args.from_sdist)
    except (OSError, ValueError, zipfile.BadZipFile, csv.Error, UnicodeError,
            NotImplementedError, RuntimeError) as exc:
        report = {"schema": SCHEMA, "ok": False, "status": "invalid",
                  "error": str(exc), "wheel_execution_qualified": False, "install_qualified": False}
    print(json.dumps(report, sort_keys=True))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
