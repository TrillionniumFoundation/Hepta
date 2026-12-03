#!/usr/bin/env python3
"""Read the committed evidence only; never extract, import observers or run native code."""
import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import stat
import tarfile

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def regular_bytes(root, relative):
    p = PurePosixPath(relative)
    require(not p.is_absolute() and p.parts and all(x not in ("", ".", "..") for x in p.parts),
            "non-relative path")
    parent = root
    for part in p.parts[:-1]:
        parent = parent / part
        require(stat.S_ISDIR(parent.lstat().st_mode), "linked or non-directory parent")
    path = parent / p.parts[-1]
    first = path.lstat()
    require(stat.S_ISREG(first.st_mode), "not an ordinary file: " + relative)
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        opened = os.fstat(fd)
        identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        require(identity(first) == identity(opened), "file changed before read")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            value = stream.read()
        require(identity(opened) == identity(os.fstat(fd)) == identity(path.lstat()),
                "file changed during read")
    finally:
        os.close(fd)
    return value

def sha(value):
    return hashlib.sha256(value).hexdigest()

def git_blob(value):
    return hashlib.sha1(b"blob " + str(len(value)).encode("ascii") + b"\0" + value).hexdigest()

def archive_readback(value, index):
    require(isinstance(index, list), "index not a list")
    expected = {}
    for row in index:
        name = row["archive_path"]
        require(isinstance(name, str) and not name.startswith("/") and
                all(x not in ("", ".", "..") for x in name.split("/")), "invalid index path")
        require(name not in expected, "duplicate index path")
        require(row["kind"] in ("file", "directory", "symlink"), "unsupported index kind")
        expected[name] = row
    seen, count, logical, links = set(), 0, 0, 0
    with gzip.GzipFile(fileobj=io.BytesIO(value), mode="rb") as compressed:
        with tarfile.open(fileobj=compressed, mode="r|") as archive:
            for member in archive:
                name = member.name[:-1] if member.isdir() and member.name.endswith("/") else member.name
                require(name in expected and name not in seen, "unknown or duplicate archive member")
                row = expected[name]
                require(set(member.pax_headers) <= {"path", "linkpath"}, "unexpected PAX metadata")
                if "path" in member.pax_headers:
                    allowed = {name, name + "/"} if row["kind"] == "directory" else {name}
                    require(member.pax_headers["path"] in allowed, "PAX path alias")
                if "linkpath" in member.pax_headers:
                    require(row["kind"] == "symlink" and member.pax_headers["linkpath"] == row["target"],
                            "PAX link target mismatch")
                require(member.mode == row["mode"], "mode mismatch")
                if row["kind"] == "file":
                    require(member.isfile() and member.size == row["bytes"], "file type/extent mismatch")
                    content = archive.extractfile(member)
                    require(content is not None, "missing file data")
                    digest = hashlib.sha256()
                    size = 0
                    while True:
                        block = content.read(1024 * 1024)
                        if not block:
                            break
                        size += len(block)
                        digest.update(block)
                    require(size == row["bytes"] and digest.hexdigest() == row["sha256"], "member bytes mismatch")
                    count += 1
                    logical += size
                elif row["kind"] == "directory":
                    require(member.isdir() and member.size == 0, "directory type/extent mismatch")
                else:
                    require(member.issym() and member.size == 0 and member.linkname == row["target"],
                            "symlink metadata mismatch")
                    links += 1
                seen.add(name)
        # Drain the compressed stream so its trailer and CRC are checked.
        while compressed.read(1024 * 1024):
            pass
    require(seen == set(expected), "missing archive members")
    return {"members": len(seen), "regular_files": count, "logical_file_bytes": logical, "symlinks": links,
            "all_member_bytes_and_modes_verified": True, "gzip_eof_and_crc_verified": True,
            "symlinks_followed": False, "archive_extracted": False}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence_directory", type=Path)
    args = parser.parse_args()
    root = args.evidence_directory
    require(stat.S_ISDIR(root.lstat().st_mode), "evidence root is not a physical directory")
    manifest = json.loads(regular_bytes(root, "MANIFEST.json"))
    require(manifest["schema"] == "hepta.worker-bootstrap-component-evidence.v1", "manifest schema")
    files = {}
    for row in manifest["files"]:
        require(row["path"] not in files, "duplicate manifest path")
        value = regular_bytes(root, row["path"])
        require(len(value) == row["bytes"] and sha(value) == row["sha256"] and
                git_blob(value) == row["git_blob"], "published file mismatch: " + row["path"])
        files[row["path"]] = value
    results = []
    for spec in manifest["archives"]:
        value = b"".join(files[name] for name in spec["parts"])
        require(len(value) == spec["bytes"] and sha(value) == spec["sha256"], "archive whole identity mismatch")
        result = archive_readback(value, json.loads(files[spec["index"]]))
        for key in ("members", "regular_files", "logical_file_bytes", "symlinks"):
            require(result[key] == spec[key], "archive inventory mismatch: " + key)
        results.append({"id": spec["id"], "sha256": sha(value), **result})
    print(json.dumps({"schema": "hepta.worker-bootstrap-published-evidence-readback.v1",
                      "passed": True, "published_files": len(files), "archives": results,
                      "native_calls": 0, "original_remote_stat_independently_rechecked": False,
                      "whole_cold_qualified": False, "whole_installed_campaign_qualified": False},
                     sort_keys=True, indent=2))

if __name__ == "__main__":
    main()
