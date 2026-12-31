#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Bounded capture of one completed Cargo executable, separate from tool inputs.

This external capture profile permits at most 2 GiB for the declared derived
executable. It does not change Rust-prefix, source, dependency or general Held
limits. All original bytes and physical identities are retained; originals are
never chmodded, relinked or deleted. Reads, copies, comparisons and archive
writes share the caller's existing absolute deadline.
"""
from __future__ import annotations
import hashlib
import json
import os
from pathlib import Path
import stat
import time
import traceback

SCHEMA = "hepta.audit.cargo-executable-transport.v2"
FILE_LIMIT = 2 << 30
CHUNK = 1 << 20
FIELDS = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
          "st_size", "st_mtime_ns", "st_ctime_ns")
ROW_FIELDS = {"path", "bytes", "sha256", "native9"}

def require(value, message):
    if not value:
        raise ValueError(message)

def check_time(deadline):
    require(type(deadline) is int and time.monotonic_ns() < deadline,
            "Cargo executable capture reached its original absolute deadline")

def native9(info):
    return {key: getattr(info, key) for key in FIELDS}

def canonical(path, *, fresh=False):
    path = Path(path)
    require(path.is_absolute(), "absolute Cargo executable path required")
    if fresh:
        require(path.parent.resolve(strict=True) == path.parent
                and not path.exists() and not path.is_symlink(),
                "independent new Cargo capture path required")
    else:
        require(path.resolve(strict=True) == path, "canonical Cargo executable path required")
    return path

def save(path, value):
    raw = (json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    path = canonical(path, fresh=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "incomplete Cargo diagnostic write")
            view = view[count:]
        os.fsync(fd)
        require(native9(os.fstat(fd)) == native9(path.lstat())
                and os.fstat(fd).st_nlink == 1, "Cargo diagnostic physical identity differs")
    finally:
        os.close(fd)
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def expected_row(row):
    require(type(row) is dict and set(row) == ROW_FIELDS
            and type(row["path"]) is str and type(row["bytes"]) is int
            and 4 <= row["bytes"] <= FILE_LIMIT and type(row["sha256"]) is str
            and len(row["sha256"]) == 64 and all(c in "0123456789abcdef" for c in row["sha256"])
            and type(row["native9"]) is dict and set(row["native9"]) == set(FIELDS)
            and all(type(row["native9"][key]) is int for key in FIELDS)
            and row["native9"]["st_size"] == row["bytes"],
            "complete Cargo executable row required")
    return row

def inspect(path, deadline, *, single_link=False, copy_mode=False, diagnostic=None):
    path = Path(path)
    before, error = None, None
    try:
        before = native9(path.lstat())
        resolved = path.resolve(strict=True)
    except BaseException as problem:
        error = repr(problem)
        resolved = None
    predicates = {
        "absolute": path.is_absolute(),
        "canonical": resolved == path,
        "lstat_succeeded": before is not None,
        "regular": before is not None and stat.S_ISREG(before["st_mode"]),
        "retained_link_count": before is not None and before["st_nlink"] >= 1,
        "allowed_uid": before is not None and before["st_uid"] in (0, os.geteuid()),
        "no_special_or_group_world_write": before is not None and not stat.S_IMODE(before["st_mode"]) & 0o7022,
        "declared_2gib_bound": before is not None and 4 <= before["st_size"] <= FILE_LIMIT,
        "executable": before is not None and bool(before["st_mode"] & 0o111),
        "independent_single_link_copy": not single_link or before is not None and before["st_nlink"] == 1,
        "exact_copy_mode_0500": not copy_mode or before is not None and stat.S_IMODE(before["st_mode"]) == 0o500,
        "within_original_deadline": type(deadline) is int and time.monotonic_ns() < deadline,
    }
    observation = {"schema": SCHEMA, "path": str(path), "native9": before,
        "maximum_bytes": FILE_LIMIT, "deadline_ns": deadline, "observed_ns": time.monotonic_ns(),
        "predicates": predicates, "error": error,
        "elf_header": "not yet read", "source_permission_or_link_changes": 0}
    if diagnostic is not None:
        save(diagnostic, observation)
    require(all(predicates.values()), {"cargo_executable_predicates": observation})
    return path, before

def unchanged(path, fd, before):
    require(native9(os.fstat(fd)) == native9(path.lstat()) == before,
            {"cargo_executable_changed": str(path), "expected_native9": before,
             "fd_native9": native9(os.fstat(fd)), "path_native9": native9(path.lstat())})

def read_file(path, deadline, *, expected=None, single_link=False, copy_mode=False,
              diagnostic=None, header_diagnostic=None, sink=None):
    path, before = inspect(path, deadline, single_link=single_link,
                           copy_mode=copy_mode, diagnostic=diagnostic)
    if expected is not None:
        expected_row(expected)
        require(expected["path"] == str(path) and expected["native9"] == before,
                "fixed Cargo executable native9 differs before reading")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        unchanged(path, fd, before)
        check_time(deadline)
        header = os.read(fd, 4)
        is_elf = header == b"\x7fELF"
        if header_diagnostic is not None:
            save(header_diagnostic, {"schema": SCHEMA, "path": str(path), "native9": before,
                "header_hex": header.hex(), "elf_magic": is_elf, "deadline_ns": deadline})
        require(is_elf, "completed Cargo executable has no complete ELF magic")
        digest, total = hashlib.sha256(header), len(header)
        if sink is not None:
            sink(header)
        while True:
            check_time(deadline)
            part = os.read(fd, min(CHUNK, FILE_LIMIT + 1 - total))
            if not part:
                break
            total += len(part)
            require(total <= FILE_LIMIT, "Cargo executable exceeded its explicit 2 GiB profile")
            digest.update(part)
            if sink is not None:
                sink(part)
        unchanged(path, fd, before)
        require(total == before["st_size"], "complete Cargo executable length changed")
        row = {"path": str(path), "bytes": total, "sha256": digest.hexdigest(), "native9": before}
        require(expected is None or row == expected, "complete fixed Cargo executable changed")
        check_time(deadline)
        return row
    finally:
        os.close(fd)

def relation_rows(relation):
    require(type(relation) is dict and relation.get("schema") == SCHEMA
            and relation.get("maximum_bytes") == FILE_LIMIT
            and relation.get("bytes_equal") is True
            and relation.get("source_mode_unchanged") is True
            and relation.get("original_permission_or_link_changes") == 0,
            "explicit Cargo executable v2 relation required")
    original, after, copied = (expected_row(relation[key]) for key in
                              ("original_before", "original_after", "ordinary_copy"))
    require(original == after and original["path"] != copied["path"]
            and original["bytes"] == copied["bytes"]
            and original["sha256"] == copied["sha256"]
            and copied["native9"]["st_nlink"] == 1
            and stat.S_IMODE(copied["native9"]["st_mode"]) == 0o500
            and (original["native9"]["st_dev"], original["native9"]["st_ino"]) !=
                (copied["native9"]["st_dev"], copied["native9"]["st_ino"]),
            "independent byte-identical Cargo executable copy required")
    return original, copied

def compare_files(original, copied, deadline):
    expected_row(original); expected_row(copied)
    left, lb = inspect(original["path"], deadline)
    right, rb = inspect(copied["path"], deadline, single_link=True, copy_mode=True)
    require(lb == original["native9"] and rb == copied["native9"]
            and original["bytes"] == copied["bytes"], "Cargo comparison physical identity differs")
    lfd = rfd = None
    try:
        lfd = os.open(left, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        rfd = os.open(right, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
        unchanged(left, lfd, lb); unchanged(right, rfd, rb)
        digest, size = hashlib.sha256(), 0
        while size < original["bytes"]:
            count = min(CHUNK, original["bytes"] - size)
            parts = []
            for fd in (lfd, rfd):
                buffer = bytearray()
                while len(buffer) < count:
                    check_time(deadline)
                    part = os.read(fd, count - len(buffer))
                    require(part, "truncated Cargo executable comparison")
                    buffer.extend(part)
                parts.append(bytes(buffer))
            require(parts[0] == parts[1], "Cargo source/copy complete bytes differ")
            if size == 0:
                require(parts[0].startswith(b"\x7fELF"), "Cargo comparison ELF magic differs")
            digest.update(parts[0]); size += count
        require(not os.read(lfd, 1) and not os.read(rfd, 1), "Cargo executable grew during comparison")
        unchanged(left, lfd, lb); unchanged(right, rfd, rb)
        require(size == original["bytes"] == copied["bytes"]
                and digest.hexdigest() == original["sha256"] == copied["sha256"],
                "Cargo source/copy complete readback differs")
        check_time(deadline)
        return copied
    finally:
        if rfd is not None: os.close(rfd)
        if lfd is not None: os.close(lfd)

def recheck(relation, deadline):
    original, copied = relation_rows(relation)
    return compare_files(original, copied, deadline)

def copy_completed_build(original, destination, deadline):
    destination = canonical(destination, fresh=True)
    require(destination.name == "hepta-runtime", "declared Cargo executable basename required")
    initial = destination.parent / "CARGO_EXECUTABLE_INITIAL.json"
    header = destination.parent / "CARGO_EXECUTABLE_HEADER.json"
    fd, before = None, None
    try:
        fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o500)
        def write(raw):
            view = memoryview(raw)
            while view:
                check_time(deadline)
                count = os.write(fd, view)
                require(count > 0, "short Cargo executable copy")
                view = view[count:]
        before = read_file(original, deadline, diagnostic=initial,
                           header_diagnostic=header, sink=write)
        os.fchmod(fd, 0o500)
        os.fsync(fd)
        require(native9(os.fstat(fd)) == native9(destination.lstat()),
                "new Cargo executable copy identity differs")
        os.close(fd); fd = None
        copied = read_file(destination, deadline, single_link=True, copy_mode=True)
        compare_files(before, copied, deadline)
        after = read_file(original, deadline, expected=before)
        relation = {"schema": SCHEMA, "maximum_bytes": FILE_LIMIT,
            "original_before": before, "original_after": after, "ordinary_copy": copied,
            "bytes_equal": True, "source_mode_unchanged": True,
            "original_permission_or_link_changes": 0, "streaming_full_byte_comparison": True,
            "deadline_ns": deadline, "finished_ns": time.monotonic_ns()}
        require(relation["finished_ns"] < deadline, "Cargo copy completed outside original deadline")
        save(destination.parent / "CARGO_EXECUTABLE_CAPTURE.json", relation)
        return relation
    except BaseException as error:
        save(destination.parent / "CARGO_EXECUTABLE_FAILURE.json", {
            "schema": SCHEMA, "error": repr(error), "traceback": traceback.format_exc(),
            "original_path": str(original), "destination": str(destination),
            "original_before": before, "maximum_bytes": FILE_LIMIT,
            "deadline_ns": deadline, "failed_ns": time.monotonic_ns(),
            "source_permission_or_link_changes": 0})
        raise
    finally:
        if fd is not None: os.close(fd)

def archive_member(writer, zip_info, relation, deadline):
    """Write only the exact declared copy; other archive members retain their own limits."""
    original, copied = relation_rows(relation)
    recheck(relation, deadline)
    with writer.open(zip_info, "w", force_zip64=True) as stream:
        def write(raw):
            check_time(deadline)
            require(stream.write(raw) == len(raw), "incomplete Cargo archive member write")
        actual = read_file(copied["path"], deadline, expected=copied,
                           single_link=True, copy_mode=True, sink=write)
    recheck(relation, deadline)
    return {**actual, "kind": "regular"}
