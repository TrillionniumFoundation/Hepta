"""The explicit hosted reference fixture's 1830 second process-owner profile.

The complete frozen cold supervisor is selected with two declared constants:
this profile's schema and its already declared 1830 second build budget. Its
source, lifecycle functions, three second cleanup and terminal evidence remain
bound in full. The ordinary cold owner retains its original 180 second limit.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path
import stat
from types import FunctionType, MappingProxyType

SCHEMA = "hepta.hia.reference-fixture-process-owner.v1"
QUALIFICATION_SECONDS = 1830
CLEANUP_SECONDS = 3
ORIGINAL_OWNER_BYTES = 17601
ORIGINAL_OWNER_SHA256 = "36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"
_PATH = Path(__file__).absolute()
_ORIGINAL_PATH = _PATH.with_name("hia_selfhost_process_owner.py")
_FILE_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
                "st_size", "st_mtime_ns", "st_ctime_ns")
_DIRECTORY_FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid")
_EDITS = (
    (b'SCHEMA = "hepta.hia.selfhost-process-owner.v1"\n',
     b'SCHEMA = "hepta.hia.reference-fixture-process-owner.v1"\n'),
    (b"QUALIFICATION_SECONDS = 180\n", b"QUALIFICATION_SECONDS = 1830\n"),
)


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _capture(path):
    """Read complete bytes and bind every physical directory and leaf identity."""
    path = Path(path)
    _require(path.is_absolute() and all(part not in ("", ".", "..")
                                      for part in path.parts[1:]),
             "reference owner requires an absolute canonical source path")
    directory = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        observed = os.fstat(directory)
        parents = [tuple(getattr(observed, key) for key in _DIRECTORY_FIELDS)]
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                            dir_fd=directory)
            os.close(directory)
            directory = child
            observed = os.fstat(directory)
            parents.append(tuple(getattr(observed, key) for key in _DIRECTORY_FIELDS))
        leaf = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=directory)
        before = os.fstat(leaf)
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and stat.S_IMODE(before.st_mode) == 0o644 and before.st_size <= 65536,
                 "reference owner source must be one canonical regular file")
        chunks = []
        count = 0
        while True:
            value = os.read(leaf, 65536)
            if not value:
                break
            count += len(value)
            _require(count <= before.st_size, "reference owner source grew during capture")
            chunks.append(value)
        raw = b"".join(chunks)
        after = os.fstat(leaf)
        before_row = tuple(getattr(before, key) for key in _FILE_FIELDS)
        _require(len(raw) == before.st_size
                 and before_row == tuple(getattr(after, key) for key in _FILE_FIELDS),
                 "reference owner source changed during capture")
        return raw, (tuple(parents), before_row)
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


_SELF_ROW = _capture(_PATH)
_ORIGINAL_ROW = _capture(_ORIGINAL_PATH)
_require(_pin(_ORIGINAL_ROW[0]) == {
    "bytes": ORIGINAL_OWNER_BYTES, "sha256": ORIGINAL_OWNER_SHA256},
    "complete frozen cold owner differs")
_SELECTED_SOURCE = _ORIGINAL_ROW[0]
for _before, _after in _EDITS:
    _require(_SELECTED_SOURCE.count(_before) == 1, "reference owner declaration differs")
    _SELECTED_SOURCE = _SELECTED_SOURCE.replace(_before, _after, 1)
_inverse = _SELECTED_SOURCE
for _before, _after in reversed(_EDITS):
    _require(_inverse.count(_after) == 1, "reference owner inverse is not unique")
    _inverse = _inverse.replace(_after, _before, 1)
_require(_inverse == _ORIGINAL_ROW[0], "complete cold owner inverse differs")
_PROFILE = {"__name__": __name__ + "._selected_owner", "__file__": str(_PATH),
            "__package__": None}
exec(compile(_SELECTED_SOURCE, str(_PATH), "exec"), _PROFILE)
_BINDINGS = MappingProxyType(dict(_PROFILE))
_FUNCTIONS = MappingProxyType({
    name: (value, value.__code__, value.__defaults__, dict(value.__kwdefaults__ or {}))
    for name, value in _PROFILE.items() if isinstance(value, FunctionType)
})
OwnerFailure = _PROFILE["OwnerFailure"]


def _verify():
    _require(type(SCHEMA) is str and SCHEMA == "hepta.hia.reference-fixture-process-owner.v1"
             and type(QUALIFICATION_SECONDS) is int and QUALIFICATION_SECONDS == 1830
             and type(CLEANUP_SECONDS) is int and CLEANUP_SECONDS == 3,
             "reference owner profile declarations changed")
    _require(_capture(_PATH) == _SELF_ROW and _capture(_ORIGINAL_PATH) == _ORIGINAL_ROW,
             "reference owner complete physical source changed")
    _require(set(_PROFILE) == set(_BINDINGS)
             and all(_PROFILE[name] is value for name, value in _BINDINGS.items()),
             "reference owner selected namespace changed")
    for name, (value, code, defaults, keywords) in _FUNCTIONS.items():
        _require(_PROFILE[name] is value and value.__globals__ is _PROFILE
                 and value.__code__ is code and value.__defaults__ == defaults
                 and dict(value.__kwdefaults__ or {}) == keywords,
                 "reference owner selected function changed")
    _require(_capture(_PATH) == _SELF_ROW and _capture(_ORIGINAL_PATH) == _ORIGINAL_ROW,
             "reference owner source changed after namespace verification")


def source_relation():
    _verify()
    return {
        "schema": "hepta.hia.reference-fixture-owner-source.v1",
        "profile": SCHEMA,
        "qualification_seconds": QUALIFICATION_SECONDS,
        "cleanup_seconds": CLEANUP_SECONDS,
        "profile_source": {"path": str(_PATH), **_pin(_SELF_ROW[0])},
        "complete_original_owner": {"path": str(_ORIGINAL_PATH), **_pin(_ORIGINAL_ROW[0])},
        "selected_complete_source": _pin(_SELECTED_SOURCE),
        "changed_declarations": ["SCHEMA", "QUALIFICATION_SECONDS"],
        "complete_byte_inverse_verified": True,
        "original_function_count": len(_FUNCTIONS),
        "ordinary_cold_budget_seconds": 180,
        "whole_native_delivery_qualified": False,
    }


def run_owned(command, *, cwd, env, stdout_path, stderr_path, receipt_path,
              qualification_seconds=QUALIFICATION_SECONDS, cleanup_seconds=CLEANUP_SECONDS):
    _verify()
    try:
        result = _PROFILE["run_owned"](
            command, cwd=cwd, env=env, stdout_path=stdout_path, stderr_path=stderr_path,
            receipt_path=receipt_path, qualification_seconds=qualification_seconds,
            cleanup_seconds=cleanup_seconds)
    finally:
        _verify()
    result = dict(result)
    result["reference_fixture_owner_profile"] = source_relation()
    return result


def main():
    _verify()
    try:
        return _PROFILE["main"]()
    finally:
        _verify()


if __name__ == "__main__":
    raise SystemExit(main())
