"""Bind the explicit u64 preparation selection to its actual physical sources.

These records describe development source selection. They grant no native
execution or qualification. Native sources and execution evidence retain the
original preparer's separate complete custody checks.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import os
import re
import stat

SCHEMA = "hepta.hia.borrowed-u64-preparation-selection.v1"
PROFILE = "inline-read-guarded-word-c2-service-borrowed-u64-v1"
SOURCES = (
    "docs/HIA_NATIVE_BORROWED_U64_CONSTRUCTION_V1.json",
    "docs/HIA_NATIVE_BORROWED_U64_RELEASE_BINDING_V1.json",
    "docs/HIA_NATIVE_RELEASE_DEPENDENCY_BINDING_V1.json",
    "docs/HIA_NATIVE_NDU_RELEASE_DEPENDENCY_V2.json",
    "docs/HIA_NATIVE_NDU_RESPONSE_BINDING_V2.json",
    "docs/evidence/hia-audit-20261209/background-dependency/component-construction.json.gz",
    "docs/evidence/hia-audit-20261209/background-dependency/complete-graph-derivation.json.gz",
    "docs/evidence/hia-ndu-response-binding-v2/background-rank-derivation.json.gz",
    "docs/evidence/hia-ndu-response-binding-v2/construction.json",
    "tests/test_hia_borrowed_u64_bindings.py",
    "tests/test_hia_native_release_dependency_binding.py",
    "tests/test_hia_ndu_release_dependency_successor.py",
    "tests/test_hia_ndu_response_binding_identity.py",
    "tests/test_hia_ndu_response_binding_types.py",
    "tests/fixtures/hia_ndu_response_binding_original_v1/binding.hepta",
    "tests/fixtures/hia_ndu_response_binding_original_v1/generator.py.txt",
    "tests/fixtures/hia_ndu_response_binding_original_v1/rank-build.json",
    "tools/hia_borrowed_u64_cold_profile.py",
    "tools/hia_borrowed_u64_operator_profile.py",
    "tools/hia_borrowed_u64_preparation_receipt.py",
    "tools/hia_borrowed_u64_prepare.py",
    "tools/hia_borrowed_u64_release_binding.py",
    "tools/hia_native_cold_prepare.py",
    "tools/hia_native_release_dependency_binding.py",
    "tools/hia_ndu_release_dependency_successor.py",
    "tools/hia_ndu_response_binding_successor.py",
    "tools/qualify_hia_current_u64_release_bindings.py",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete preparation source bytes required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def identity(info):
    return [getattr(info, key) for key in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
        "st_size", "st_mtime_ns", "st_ctime_ns")]


def read_source(root, name):
    require(name in SOURCES, "undeclared u64 preparation selection input")
    root = Path(root)
    path = root / name
    require(root.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)),
            "u64 preparation source path is redirected")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == os.geteuid() and 0 < before.st_size <= 1048576,
            "u64 preparation source is not one bounded owned regular file")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    with os.fdopen(descriptor, "rb") as stream:
        opened = os.fstat(stream.fileno())
        raw = stream.read(1048577)
        after = os.fstat(stream.fileno())
    stamp = identity(before)
    require(stamp == identity(opened) == identity(after) == identity(path.lstat())
            and len(raw) == before.st_size, "u64 preparation source changed during capture")
    return raw, {**pin(raw), "identity": stamp}


def validate_record(record):
    require(type(record) is dict and set(record) == {
        "schema", "profile", "selection_sources", "native_execution_claimed",
        "whole_cold_qualified", "whole_native_delivery_qualified"},
        "u64 preparation selection record shape differs")
    require(record["schema"] == SCHEMA and record["profile"] == PROFILE
            and all(record[key] is False for key in (
                "native_execution_claimed", "whole_cold_qualified", "whole_native_delivery_qualified")),
            "u64 preparation selection scope differs")
    rows = record["selection_sources"]
    require(type(rows) is dict and set(rows) == set(SOURCES),
            "u64 preparation selection source domain differs")
    for name, row in rows.items():
        require(type(row) is dict and set(row) == {"bytes", "sha256", "identity"}
                and type(row["bytes"]) is int and 0 < row["bytes"] <= 1048576
                and type(row["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", row["sha256"]) is not None
                and type(row["identity"]) is list and len(row["identity"]) == 9
                and all(type(value) is int and value >= 0 for value in row["identity"])
                and stat.S_ISREG(row["identity"][2]) and row["identity"][3] == 1
                and row["identity"][6] == row["bytes"],
                "u64 preparation selection source record differs: " + name)
    return rows


def capture_selection(root):
    rows = {name: read_source(root, name)[1] for name in SOURCES}
    result = {"schema": SCHEMA, "profile": PROFILE, "selection_sources": rows,
              "native_execution_claimed": False, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False}
    validate_record(result)
    unchanged(root, result)
    return result


def unchanged(root, record):
    for name, expected in validate_record(record).items():
        _, actual = read_source(root, name)
        require(actual == expected, "u64 preparation selection source changed: " + name)


def verify_committed(record, read_current, read_base):
    """The current checkout and actual preparation commit must both retain it."""
    for name, row in validate_record(record).items():
        expected = {key: row[key] for key in ("bytes", "sha256")}
        require(pin(read_current(name, expected)) == expected
                and pin(read_base(name)) == expected,
                "u64 preparation selection differs from its actual source commit: " + name)
