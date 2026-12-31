#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Transport one complete Rust 1.95.0 prefix into independent ordinary files.

Only this transport reader accepts source hard links and recorded in-prefix
symbolic aliases. Every consumed destination is single-link, no-follow and
byte-identical to its recorded source. No compiler, library or permission on
the original prefix is changed. The independent metadata budget is 180 seconds;
it is not a project build or an installation qualification.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import time
import traceback

SCHEMA = "hepta.audit.rust-private-prefix-transport.v1"
FIELDS = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
          "st_size", "st_mtime_ns", "st_ctime_ns")
FILE_LIMIT, TREE_LIMIT, ENTRY_LIMIT = 512 << 20, 16 << 30, 65536

def require(ok, message):
    if not ok:
        raise ValueError(message)

def identity(info):
    return {key: getattr(info, key) for key in FIELDS}

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()

def canonical(value, fresh=False):
    path = Path(value)
    require(path.is_absolute(), "absolute path required")
    if fresh:
        require(not os.path.lexists(path) and path.parent.resolve(strict=True) == path.parent,
                "fresh canonical destination required")
    else:
        require(path.resolve(strict=True) == path, "canonical path required")
    return path

def check(deadline):
    require(time.monotonic_ns() < deadline, "independent transport deadline exceeded")

def source_file(path, expected=None):
    """Dedicated complete transport-source read; hard-link count is retained."""
    path = canonical(path)
    before = identity(path.lstat())
    require(stat.S_ISREG(before["st_mode"]) and before["st_nlink"] >= 1
            and before["st_uid"] in (0, os.geteuid())
            and not stat.S_IMODE(before["st_mode"]) & 0o7022
            and 0 <= before["st_size"] <= FILE_LIMIT, "unsafe transport-source file")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        require(identity(os.fstat(fd)) == before, "source opened identity changed")
        chunks, total = [], 0
        while True:
            part = os.read(fd, min(1 << 20, FILE_LIMIT + 1 - total))
            if not part:
                break
            chunks.append(part)
            total += len(part)
            require(total <= FILE_LIMIT, "transport-source exceeded bound")
        raw = b"".join(chunks)
        require(identity(os.fstat(fd)) == identity(path.lstat()) == before
                and len(raw) == before["st_size"], "complete transport-source changed")
    finally:
        os.close(fd)
    row = {"path": str(path), "bytes": len(raw), "sha256": digest(raw), "native9": before}
    require(expected is None or row == expected, "fixed transport-source differs")
    return raw, row

def inventory(root, deadline):
    """Record every original entry without following symbolic directories."""
    root = canonical(root)
    result, total = {}, 0
    def walk(path, relative):
        nonlocal total
        check(deadline)
        require(len(result) < ENTRY_LIMIT, "source namespace entry bound")
        before = identity(path.lstat())
        mode = before["st_mode"]
        require(before["st_uid"] in (0, os.geteuid()), "source owner differs")
        if stat.S_ISLNK(mode):
            link = os.readlink(path)
            resolved = path.resolve(strict=True)
            require(resolved.is_relative_to(root), "symbolic source alias escapes prefix")
            require(identity(path.lstat()) == before and os.readlink(path) == link,
                    "source symbolic alias changed")
            result[relative] = {"kind": "symlink", "path": str(path), "native9": before,
                                "target": link, "resolved": str(resolved)}
        elif stat.S_ISDIR(mode):
            require(not stat.S_IMODE(mode) & 0o7022, "unsafe source directory")
            names = sorted(os.listdir(path))
            result[relative] = {"kind": "directory", "path": str(path), "native9": before,
                                "children": names}
            for name in names:
                require(name not in ("", ".", "..") and "/" not in name, "invalid source entry")
                walk(path / name, name if relative == "." else relative + "/" + name)
            require(identity(path.lstat()) == before and sorted(os.listdir(path)) == names,
                    "source directory changed")
        else:
            raw, row = source_file(path)
            total += len(raw)
            require(total <= TREE_LIMIT, "complete source byte bound")
            result[relative] = {"kind": "file", **row}
    walk(root, ".")
    return {"root": str(root), "entries": result, "file_bytes": total}

def create(path, raw, mode=0o600):
    path = canonical(path, fresh=True)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, mode)
    try:
        view = memoryview(raw)
        while view:
            count = os.write(fd, view)
            require(count > 0, "short transport write")
            view = view[count:]
        os.fchmod(fd, mode)
        os.fsync(fd)
    finally:
        os.close(fd)
    actual, row = source_file(path)
    require(actual == raw and row["native9"]["st_nlink"] == 1,
            "transport destination is not an exact independent file")
    return row

def copy_prefix(source, destination, original, deadline):
    entries, copied, directories, total = original["entries"], {}, {}, 0
    destination = canonical(destination, fresh=True)
    destination.mkdir(mode=0o700)
    def expand(path, target, logical, ancestors):
        nonlocal total
        check(deadline)
        require(len(copied) + len(directories) < ENTRY_LIMIT, "expanded namespace entry bound")
        resolved = path.resolve(strict=True)
        require(resolved.is_relative_to(source), "expanded source escapes prefix")
        rel = "." if resolved == source else resolved.relative_to(source).as_posix()
        selected = entries[rel]
        require(selected["kind"] != "symlink", "resolved source remains an alias")
        if selected["kind"] == "directory":
            require(resolved not in ancestors, "symbolic directory cycle refused")
            if logical != ".":
                target.mkdir(mode=0o700)
            directories[logical] = {"path": str(target), "source": str(resolved)}
            for name in selected["children"]:
                expand(resolved / name, target / name,
                       name if logical == "." else logical + "/" + name, ancestors | {resolved})
        else:
            expected = {key: selected[key] for key in ("path", "bytes", "sha256", "native9")}
            raw, row = source_file(resolved, expected)
            total += len(raw)
            require(total <= TREE_LIMIT, "expanded ordinary prefix byte bound")
            result = create(target, raw, stat.S_IMODE(row["native9"]["st_mode"]))
            copied[logical] = {"source": row, "destination": result}
    expand(source, destination, ".", set())
    for row in directories.values():
        row["native9"] = identity(Path(row["path"]).lstat())
    return {"source": str(source), "destination": str(destination), "files": copied,
            "directories": directories, "file_bytes": total}

def verify_relation(copy, original, deadline):
    """Reconstruct the complete alias expansion from the retained original tree."""
    source, destination = canonical(original["root"]), canonical(copy["destination"])
    require(copy["source"] == str(source), "copy original root differs")
    entries, files, directories = original["entries"], {}, {}
    def walk(path, logical, ancestors):
        check(deadline)
        resolved = path.resolve(strict=True)
        require(resolved.is_relative_to(source), "retained alias escaped original prefix")
        rel = "." if resolved == source else resolved.relative_to(source).as_posix()
        row = entries[rel]
        if row["kind"] == "directory":
            require(resolved not in ancestors, "retained alias expansion is cyclic")
            directories[logical] = {"path": str(destination if logical == "." else destination / logical),
                                    "source": str(resolved)}
            for name in row["children"]:
                walk(resolved / name, name if logical == "." else logical + "/" + name,
                     ancestors | {resolved})
        else:
            require(row["kind"] == "file", "resolved original is not a regular file")
            files[logical] = {key: row[key] for key in ("path", "bytes", "sha256", "native9")}
    walk(source, ".", set())
    require(set(files) == set(copy["files"]) and set(directories) == set(copy["directories"]),
            "complete retained alias expansion domain differs")
    for name, original_file in files.items():
        mapping = copy["files"][name]
        require(mapping["source"] == original_file
                and mapping["destination"]["path"] == str(destination / name)
                and stat.S_IMODE(mapping["destination"]["native9"]["st_mode"]) ==
                    stat.S_IMODE(original_file["native9"]["st_mode"]),
                "copied file lacks its exact original identity and permissions")
    for name, expected in directories.items():
        require(all(copy["directories"][name][key] == value for key, value in expected.items()),
                "copied directory origin differs")
    return True

def verify_copy(copy, deadline):
    root = canonical(copy["destination"])
    found = inventory(root, deadline)
    require(set(found["entries"]) == set(copy["files"]) | set(copy["directories"]),
            "private namespace differs from complete transport mapping")
    for name, mapping in copy["files"].items():
        row = found["entries"][name]
        require(row["kind"] == "file" and row["native9"]["st_nlink"] == 1
                and {k: row[k] for k in ("path", "bytes", "sha256", "native9")} == mapping["destination"]
                and row["bytes"] == mapping["source"]["bytes"]
                and row["sha256"] == mapping["source"]["sha256"], "private file transport differs")
    for name, reference in copy["directories"].items():
        row = found["entries"][name]
        require(row["kind"] == "directory" and row["native9"] == reference["native9"],
                "private directory transport differs")
    return found

def probe(argv, output, name, env, deadline):
    check(deadline)
    remaining = (deadline - time.monotonic_ns()) / 1e9
    require(remaining >= 20, "insufficient metadata time for original version probe")
    started = time.monotonic_ns()
    out, err = output / (name + ".stdout"), output / (name + ".stderr")
    record = {"argv": argv, "env": env, "cwd": str(output), "timeout_seconds": 20,
              "started_ns": started, "returncode": None, "timed_out": False}
    try:
        with out.open("xb") as stdout, err.open("xb") as stderr:
            value = subprocess.run(argv, cwd=output, env=env, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, timeout=20, check=False)
            record["returncode"] = value.returncode
    except subprocess.TimeoutExpired:
        record["timed_out"] = True
        raise
    finally:
        record["finished_ns"] = time.monotonic_ns()
        record["streams"] = {}
        for key, path in (("stdout", out), ("stderr", err)):
            if path.is_file():
                raw, row = source_file(path)
                record["streams"][key] = row
        create(output / (name + ".json"), wire(record))
    require(record["returncode"] == 0 and not record["timed_out"], "private Rust probe failed")
    check(deadline)
    return source_file(out)[0]

def run(args):
    os.umask(0o077)
    started = time.monotonic_ns()
    deadline = started + 180_000_000_000
    source, destination, output = canonical(args.source), canonical(args.destination, True), canonical(args.output, True)
    require(not any(a.is_relative_to(b) or b.is_relative_to(a)
                    for a, b in ((source, destination), (source, output), (destination, output))),
            "transport roots overlap")
    output.mkdir(mode=0o700)
    report = {"schema": SCHEMA, "status": "FAIL", "error": None, "closure": [],
              "source": str(source), "destination": str(destination), "started_ns": started,
              "deadline_ns": deadline, "metadata_seconds": 180, "project_executions": 0}
    original = copied = None
    try:
        original = inventory(source, deadline)
        report["source_before"] = create(output / "SOURCE_BEFORE.json", wire(original))
        copied = copy_prefix(source, destination, original, deadline)
        verify_relation(copied, original, deadline)
        report["copied"] = create(output / "COPIED.json", wire(copied))
        report["private_before"] = create(output / "PRIVATE_BEFORE.json", wire(verify_copy(copied, deadline)))
        env = {"PATH": "/usr/bin:/bin", "HOME": os.environ["HOME"], "TMPDIR": os.environ["TMPDIR"],
               "LC_ALL": "C.UTF-8", "LANG": "C.UTF-8", "TZ": "UTC"}
        tools = {name: destination / "bin" / name for name in ("cargo", "rustc", "rustdoc")}
        for path in tools.values():
            raw, row = source_file(path)
            require(raw.startswith(b"\x7fELF") and row["native9"]["st_nlink"] == 1
                    and row["native9"]["st_mode"] & 0o111, "private Rust executable differs")
        cargo = probe([str(tools["cargo"]), "--version"], output, "cargo-version", env, deadline).decode()
        rustc = probe([str(tools["rustc"]), "--version", "--verbose"], output, "rustc-version", env, deadline).decode()
        sysroot = probe([str(tools["rustc"]), "--print", "sysroot"], output, "sysroot", env, deadline).decode().strip()
        libdir = probe([str(tools["rustc"]), "--print", "target-libdir"], output, "target-libdir", env, deadline).decode().strip()
        require(cargo.startswith("cargo 1.95.0 ") and "\nrelease: 1.95.0\n" in "\n" + rustc
                and sysroot == str(destination) and canonical(libdir).is_relative_to(destination),
                "private Rust version or relocated sysroot differs")
        report.update(status="PASS_PRIVATE_RUST_PREFIX_TRANSPORT", cargo_version=cargo, rustc_version=rustc,
                      sysroot=sysroot, target_libdir=libdir)
    except BaseException as error:
        report.update(status="FAIL", error=repr(error), traceback=traceback.format_exc())
    finally:
        if original is not None:
            try:
                after = inventory(source, deadline)
                report["source_after"] = create(output / "SOURCE_AFTER.json", wire(after))
                require(after == original, "complete original Rust prefix changed")
            except BaseException as error:
                report["closure"].append({"original_prefix": repr(error)})
        if copied is not None:
            try:
                report["private_after"] = create(output / "PRIVATE_AFTER.json", wire(verify_copy(copied, deadline)))
            except BaseException as error:
                report["closure"].append({"private_prefix": repr(error)})
        report["finished_ns"] = time.monotonic_ns()
        if report["finished_ns"] >= deadline:
            report["closure"].append({"deadline": "independent metadata deadline exceeded"})
        if report["closure"]:
            report["status"] = "FAIL"
        create(output / "REPORT.json", wire(report))
    return 0 if report["status"] == "PASS_PRIVATE_RUST_PREFIX_TRANSPORT" and time.monotonic_ns() < deadline else 1

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "destination", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    return run(parser.parse_args())

if __name__ == "__main__":
    raise SystemExit(main())
