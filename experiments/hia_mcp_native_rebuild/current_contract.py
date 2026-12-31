"""Explicit current-source bindings for the independent MCP readmission tools.

Only the standard library is imported before raw Git and working-tree capture.
This module does not execute an HIA image or admit a native owner.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess

FAMILIES = ("bridge", "audit", "service")
PRODUCT_FILES = {
    "bridge": "hia-mcp-job-bridge",
    "audit": "hia-mcp-request-audit",
    "service": "hia-mcp-service",
}
COUNTS = {"bridge": 4, "audit": 27, "service": 4}
SOURCE_SCHEMA = "hepta.audit.current-mcp-source-custody.v1"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def hex_digest(value, length=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{" + str(length) + "}", value) is not None


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def document(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, "duplicate JSON member")
            result[key] = value
        return result

    def constant(_value):
        raise ValueError("nonfinite JSON number")

    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=constant)


def directory_identity(info):
    return {key: getattr(info, "st_" + key) for key in ("dev", "ino", "mode", "uid", "gid")}


def identity(info):
    keys = ("dev", "ino", "mode", "uid", "gid", "nlink", "size", "mtime_ns", "ctime_ns")
    return {key: getattr(info, "st_" + key) for key in keys}


def original_path(value, *, directory=False, final_symlink=False):
    path = Path(value)
    require(path.is_absolute() and str(path) == str(value) and ".." not in path.parts,
            "canonical absolute original path required")
    current = Path(path.anchor)
    for part in path.parts[1:-1]:
        current = current / part
        require(stat.S_ISDIR(current.lstat().st_mode), "symlinked or non-directory path component")
    info = path.lstat()
    if final_symlink and stat.S_ISLNK(info.st_mode):
        return path
    require(path.resolve(strict=True) == path, "original path changed or contains a symlink")
    require(stat.S_ISDIR(info.st_mode) if directory else stat.S_ISREG(info.st_mode),
            "ordinary original directory/file required")
    return path


@dataclass(frozen=True)
class FileCapture:
    path: Path
    physical: dict
    parent: dict
    sha256: str
    blob_id: str
    raw: bytes | None
    symlink: bool

    def public(self):
        return {"path": str(self.path), "physical": self.physical, "parent": self.parent,
                "sha256": self.sha256, "git_blob_id": self.blob_id, "symlink": self.symlink}

    def recheck(self):
        again = capture_file(self.path, maximum=self.physical["size"], keep=False,
                             allow_symlink=self.symlink)
        require(again.public() == self.public(), "original file bytes or physical custody changed")


def capture_file(value, *, maximum=None, keep=True, allow_symlink=False):
    path = original_path(value, final_symlink=allow_symlink)
    before = path.lstat()
    is_link = stat.S_ISLNK(before.st_mode)
    require(is_link or stat.S_ISREG(before.st_mode), "ordinary captured file required")
    require(before.st_uid == os.geteuid() and before.st_nlink == 1,
            "captured file must have the current owner and one link")
    if not is_link:
        require(not before.st_mode & 0o022, "group/world-writable captured file")
    require(maximum is None or (type(maximum) is int and 0 <= before.st_size <= maximum),
            "captured file exceeds its original bound")
    parent = directory_identity(path.parent.lstat())
    content = sha256()
    blob = sha1(b"blob " + str(before.st_size).encode("ascii") + b"\0")
    chunks = [] if keep else None
    if is_link:
        raw = os.fsencode(os.readlink(path))
        require(len(raw) == before.st_size, "symlink byte extent changed")
        content.update(raw)
        blob.update(raw)
        if keep:
            chunks.append(raw)
    else:
        # A regular file can become a FIFO after lstat; reject its fd before reading.
        fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
        try:
            require(identity(os.fstat(fd)) == identity(before), "file changed before opening")
            total = 0
            while True:
                part = os.read(fd, 65536)
                if not part:
                    break
                total += len(part)
                require(total <= before.st_size, "file grew during capture")
                content.update(part)
                blob.update(part)
                if keep:
                    chunks.append(part)
            require(total == before.st_size and identity(os.fstat(fd)) == identity(before),
                    "file changed while reading")
        finally:
            os.close(fd)
    require(identity(path.lstat()) == identity(before)
            and directory_identity(path.parent.lstat()) == parent,
            "original file or parent changed during capture")
    return FileCapture(path, identity(before), parent, content.hexdigest(), blob.hexdigest(),
                       b"".join(chunks) if keep else None, is_link)


def pinned_file(path, expected, maximum):
    require(hex_digest(expected), "explicit full file SHA256 required")
    captured = capture_file(path, maximum=maximum)
    require(captured.sha256 == expected, "explicit original file SHA256 mismatch")
    return captured


def create_file(path, raw):
    require(type(raw) is bytes, "complete output bytes required")
    parent = original_path(path.parent, directory=True)
    require(parent.stat().st_uid == os.geteuid() and stat.S_IMODE(parent.stat().st_mode) == 0o700,
            "private current-owner output directory required")
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    item = capture_file(path, maximum=len(raw))
    require(item.raw == raw, "new record readback differs")
    return item


def fresh_directory(value, forbidden):
    path = Path(value)
    require(path.is_absolute() and str(path) == str(value) and ".." not in path.parts,
            "canonical absolute fresh output required")
    original_path(path.parent, directory=True)
    require(not path.exists() and not path.is_symlink(), "output must be absent")
    for original in forbidden:
        original = Path(original)
        require(path != original and path not in original.parents and original not in path.parents,
                "new output overlaps original evidence or sources")
    path.mkdir(mode=0o700)
    require(stat.S_IMODE(path.stat().st_mode) == 0o700, "private output mode required")
    return path


def git(root, *args, optional=False):
    env = {"PATH": os.defpath, "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_NO_LAZY_FETCH": "1",
           "GIT_OPTIONAL_LOCKS": "0", "GIT_TERMINAL_PROMPT": "0"}
    result = subprocess.run(
        ["git", "--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false",
         "-c", "core.hooksPath=" + os.devnull, "-C", str(root), *args],
        env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    require(result.returncode == 0 or (optional and result.returncode == 1),
            "raw Git command refused: " + args[0])
    return result.stdout


def object_id(kind, raw):
    return sha1(kind.encode("ascii") + b" " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()


class SourceCapture:
    """Complete tracked source, raw commit/tree, and original file custody."""
    def __init__(self, root, expected_head, expected_tree):
        require(hex_digest(expected_head, 40) and hex_digest(expected_tree, 40),
                "full expected commit and tree IDs required")
        self.root = original_path(root, directory=True)
        self.head, self.tree = expected_head, expected_tree
        self.root_identity = directory_identity(self.root.stat())
        gitdir = original_path(self.root / ".git", directory=True)
        require(git(self.root, "rev-parse", "--absolute-git-dir").strip()
                == os.fsencode(gitdir), "self-contained original Git object database required")
        require(git(self.root, "rev-parse", "--show-object-format").strip() == b"sha1",
                "explicit SHA1 Git object identity required")
        require(not git(self.root, "config", "--no-includes", "--local", "--get-regexp",
                        r"^(extensions\.partialclone|remote\..*\.(promisor|partialclonefilter)|include\.path|includeif\..*\.path|filter\..*)$",
                        optional=True), "partial-clone/promisor/filter/include source configuration refused")
        for name in ("objects/info/alternates", "objects/info/http-alternates", "info/grafts"):
            require(not (gitdir / name).exists() and not (gitdir / name).is_symlink(),
                    "alternate/grafted Git source refused")
        require(not any((gitdir / "objects/pack").glob("*.promisor")), "promisor pack source refused")
        require(not git(self.root, "for-each-ref", "--format=%(refname)", "refs/replace"),
                "Git replacement objects refused")
        require(git(self.root, "rev-parse", "HEAD").strip() == expected_head.encode(),
                "expected full source HEAD mismatch")
        require(git(self.root, "rev-parse", "HEAD^{tree}").strip() == expected_tree.encode(),
                "expected full source tree mismatch")
        require(not git(self.root, "status", "--porcelain=v1", "--untracked-files=all",
                        "--ignore-submodules=none"), "clean complete source required")
        self.commit_raw = git(self.root, "cat-file", "commit", expected_head)
        self.tree_raw = git(self.root, "cat-file", "tree", expected_tree)
        require(object_id("commit", self.commit_raw) == expected_head
                and object_id("tree", self.tree_raw) == expected_tree,
                "raw Git object identity mismatch")
        headers = self.commit_raw.split(b"\n\n", 1)[0].splitlines()
        require([line for line in headers if line.startswith(b"tree ")]
                == [b"tree " + expected_tree.encode()], "raw commit does not bind expected tree")
        git(self.root, "fsck", "--full", "--strict", "--no-reflogs")
        self.metadata = tuple(capture_file(gitdir / name, maximum=8 << 20)
                              for name in ("HEAD", "config", "shallow") if (gitdir / name).exists())
        self.entries = {}
        self.directories = {"": self.root_identity}
        raw_entries = git(self.root, "ls-tree", "-rz", "--full-tree", expected_tree)
        for entry in raw_entries.split(b"\0"):
            if not entry:
                continue
            header, raw_path = entry.split(b"\t", 1)
            mode, kind, oid = header.decode("ascii").split()
            relative = raw_path.decode("utf-8")
            path = PurePosixPath(relative)
            require(not path.is_absolute() and path.as_posix() == relative
                    and all(part not in ("", ".", "..", ".git") for part in path.parts),
                    "noncanonical tracked source path")
            require(kind == "blob" and mode in ("100644", "100755", "120000")
                    and relative not in self.entries, "ordinary unique tracked source required")
            item = capture_file(self.root / relative, keep=False, allow_symlink=(mode == "120000"))
            actual_mode = ("120000" if item.symlink else
                           "100755" if item.physical["mode"] & stat.S_IXUSR else "100644")
            require(actual_mode == mode and item.blob_id == oid,
                    "working source bytes/executable mode differ from raw Git tree")
            self.entries[relative] = {"git_mode": mode, **item.public()}
            for parent in path.parents:
                if parent == PurePosixPath("."):
                    continue
                name = parent.as_posix()
                self.directories[name] = directory_identity((self.root / name).lstat())
        require(self.entries, "nonempty complete source tree required")
        require(not git(self.root, "status", "--porcelain=v1", "--untracked-files=all",
                        "--ignore-submodules=none"), "source changed during full capture")
        for item in self.metadata:
            item.recheck()

    def record(self):
        return {"schema": SOURCE_SCHEMA, "root": str(self.root), "head": self.head, "tree": self.tree,
                "root_identity": self.root_identity, "commit_raw_sha256": digest(self.commit_raw),
                "tree_raw_sha256": digest(self.tree_raw), "tracked_files": len(self.entries),
                "tracked_bytes": sum(v["physical"]["size"] for v in self.entries.values()),
                "directories": self.directories, "files": self.entries,
                "git_metadata": [item.public() for item in self.metadata]}

    def recheck(self):
        again = SourceCapture(self.root, self.head, self.tree)
        require(again.record() == self.record(), "complete source bytes or original custody changed")


@dataclass(frozen=True)
class Expected:
    head: str
    tree: str
    build: str
    manifest: str
    package: str
    call_reports: tuple
    products: tuple

    def __post_init__(self):
        require(hex_digest(self.head, 40) and hex_digest(self.tree, 40), "full expected source IDs required")
        require(all(hex_digest(v) for v in (self.build, self.manifest, self.package)), "full original report hashes required")
        for values in (self.call_reports, self.products):
            require(type(values) is tuple and len(values) == 3
                    and all(type(row) is tuple and len(row) == 2 for row in values)
                    and tuple(name for name, _ in values) == FAMILIES
                    and all(hex_digest(value) for _, value in values), "all three ordered family hashes required")

    def record(self):
        return {"head": self.head, "tree": self.tree, "build_sha256": self.build,
                "manifest_sha256": self.manifest, "package_sha256": self.package,
                "complete_case_report_sha256": dict(self.call_reports), "product_sha256": dict(self.products)}


def add_expected_arguments(parser):
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-tree", required=True)
    for name in ("build", "manifest", "package"):
        parser.add_argument("--" + name + "-sha256", required=True)
    for name in FAMILIES:
        parser.add_argument("--" + name + "-call-report-sha256", required=True)
        parser.add_argument("--" + name + "-sha256", required=True)


def expected_arguments(args):
    return Expected(args.expected_head, args.expected_tree, args.build_sha256, args.manifest_sha256,
                    args.package_sha256,
                    tuple((name, getattr(args, name + "_call_report_sha256")) for name in FAMILIES),
                    tuple((name, getattr(args, name + "_sha256")) for name in FAMILIES))
