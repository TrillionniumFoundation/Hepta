"""Capture exact current and historical source without replacing current files.

This development author does not admit a complete Worker, produce a release
subject, or inherit an earlier cold qualification from a component receipt.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat

ROOT = Path(__file__).resolve().parent
CORE_COMMIT = "7f157455a5de6775fee9a9decb638f284bc83958"
CORE_TREE = "cafb54fb527cba1f9ede8460cfb034bbce9e6c0f"
HISTORICAL_COMMIT = "ce8a38df1f242d2edd655f60a881c7651f010faf"
HISTORICAL_TREE = "8260f8491b69845f07695124c5d9a9b818b0efc0"


class SourceRefused(ValueError):
    """The source has not established the declared source boundary."""


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise SourceRefused("duplicate source-manifest field: " + key)
        result[key] = value
    return result


def relative_parts(name):
    if type(name) is not str:
        raise SourceRefused("source path must be text")
    parts = name.split("/")
    if (not name or name.startswith("/") or any(p in ("", ".", "..", ".git") for p in parts)
            or PurePosixPath(name).as_posix() != name or "\\" in name
            or any(ord(c) < 32 or ord(c) > 126 for c in name)):
        raise SourceRefused("noncanonical relative source path")
    return parts


def identity(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns)


def read_regular(path, *, max_bytes=2 << 20):
    """Take a bounded regular-file snapshot before a caller checks its pins.

    This is transport only. It does not supply source authority or replace the
    caller's exact digest, schema, mode or captured-source checks.
    """
    if type(max_bytes) is not int or max_bytes < 0:
        raise SourceRefused("invalid preliminary read bound")
    path = Path(path)
    descriptors = []
    try:
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors.append(directory)
        before_path = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        if (not stat.S_ISREG(before_path.st_mode) or before_path.st_nlink != 1
                or not 0 <= before_path.st_size <= max_bytes):
            raise SourceRefused("preliminary input is not a bounded single-link regular file")
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=directory)
        descriptors.append(descriptor)
        before = os.fstat(descriptor)
        if identity(before_path) != identity(before) or not stat.S_ISREG(before.st_mode):
            raise SourceRefused("preliminary input identity changed before reading")
        chunks = []
        remaining = before.st_size + 1
        while remaining:
            chunk = os.read(descriptor, min(remaining, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(chunks)
        after = os.fstat(descriptor)
        after_path = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        if (identity(before) != identity(after) or identity(after) != identity(after_path)
                or len(raw) != before.st_size):
            raise SourceRefused("preliminary input changed during reading")
        return raw
    except OSError as exc:
        raise SourceRefused("preliminary input could not be read: " + str(exc)) from exc
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def capture(root, name, expected):
    """Read the declared single-link regular object through pinned directories."""
    parts = relative_parts(name)
    if (type(expected) is not dict or set(expected) != {"bytes", "git_blob", "mode"}
            or type(expected["bytes"]) is not int or expected["bytes"] < 0
            or expected["mode"] not in ("100644", "100755")
            or type(expected["git_blob"]) is not str or len(expected["git_blob"]) != 40
            or any(c not in "0123456789abcdef" for c in expected["git_blob"])):
        raise SourceRefused("invalid exact source pin")
    descriptors = []
    try:
        directory = os.open(Path(root), os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptors.append(directory)
        for part in parts[:-1]:
            directory = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=directory)
            descriptors.append(directory)
        before_path = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
        mode = 0o644 if expected["mode"] == "100644" else 0o755
        if (not stat.S_ISREG(before_path.st_mode)
                or stat.S_IMODE(before_path.st_mode) != mode or before_path.st_nlink != 1
                or before_path.st_size != expected["bytes"]):
            raise SourceRefused("source type, extent, links or mode differs: " + name)
        # A regular leaf can be replaced after stat; never wait for a FIFO peer.
        descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=directory)
        descriptors.append(descriptor)
        before = os.fstat(descriptor)
        if (identity(before_path) != identity(before) or not stat.S_ISREG(before.st_mode)
                or stat.S_IMODE(before.st_mode) != mode or before.st_nlink != 1
                or before.st_size != expected["bytes"]):
            raise SourceRefused("source identity, extent, links or mode differs: " + name)
        chunks = []
        remaining = expected["bytes"] + 1
        while remaining:
            chunk = os.read(descriptor, min(remaining, 1 << 20))
            if not chunk:
                break
            chunks.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(chunks)
        after = os.fstat(descriptor)
        after_path = os.stat(parts[-1], dir_fd=directory, follow_symlinks=False)
        if (identity(before) != identity(after) or identity(after) != identity(after_path)
                or len(raw) != expected["bytes"]):
            raise SourceRefused("source changed during capture: " + name)
        digest = sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()
        if digest != expected["git_blob"]:
            raise SourceRefused("source bytes differ from exact Git object: " + name)
        return raw
    except OSError as exc:
        raise SourceRefused("source could not be captured: " + name + ": " + str(exc)) from exc
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def load_manifest(path=ROOT / "SOURCE_PINS.json"):
    raw = read_regular(path)
    value = json.loads(raw, object_pairs_hook=unique_object)
    if (value.get("schema") != "hepta.hia.native-worker-source-recovery.v1"
            or value.get("core") != {"commit": CORE_COMMIT, "tree": CORE_TREE}
            or value.get("historical") != {"commit": HISTORICAL_COMMIT, "tree": HISTORICAL_TREE}
            or len(value.get("core_files", {})) != 4298
            or len(value.get("native_authority", {})) != 1888):
        raise SourceRefused("source manifest does not describe the frozen source pair")
    for group in (value["core_files"], value["native_authority"], value["component_files"]):
        if list(group) != sorted(group):
            raise SourceRefused("source inventory must be sorted")
        for name in group:
            relative_parts(name)
    return value, raw


def capture_core(root, manifest):
    return {name: pin(capture(root, name, expected))
            for name, expected in manifest["core_files"].items()}


def capture_component(root, manifest):
    return {name: capture(root, name, expected)
            for name, expected in manifest["component_files"].items()}


def authority_plan(manifest):
    rows = []
    for name, old in manifest["native_authority"].items():
        current = manifest["core_files"].get(name)
        state = ("missing" if current is None else
                 "unchanged" if current == old else "current-conflict")
        rows.append({"path": name, "state": state, "historical": old, "current": current})
    return rows


def full_worker_source_status(core, recovered, manifest):
    """Do not reinterpret historical files or component PASS as current authority."""
    unresolved, missing, mismatched = [], [], []
    for row in authority_plan(manifest):
        name = row["path"]
        if row["state"] == "current-conflict":
            unresolved.append(name)
            continue
        root = core if row["state"] == "unchanged" else recovered
        try:
            capture(root, name, row["historical"])
        except SourceRefused as exc:
            if not (Path(root) / name).exists():
                missing.append(name)
            else:
                mismatched.append({"path": name, "error": str(exc)})
    return {"schema": "hepta.hia.native-worker-source-admission.v1",
            "current_conflicts_requiring_semantic_review": unresolved,
            "missing": missing, "mismatched": mismatched,
            "authority_paths": len(manifest["native_authority"]),
            "source_admitted": not (unresolved or missing or mismatched),
            "native_worker_release_qualified": False,
            "subject_publication_authorized": False}


def require_full_worker_source(core, recovered, manifest):
    result = full_worker_source_status(core, recovered, manifest)
    if not result["source_admitted"]:
        raise SourceRefused("complete native Worker authority is unresolved: "
                            + json.dumps(result, sort_keys=True))
    return result
