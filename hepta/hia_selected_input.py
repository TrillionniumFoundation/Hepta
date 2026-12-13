"""Owned, bounded input custody shared by compiler and proof consumers.

Only file and strict metadata admission lives here; no producer is imported.
The compiler adapter re-exports these exact objects and their public identity.
"""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json,os,re,stat

class SelfhostBuildRejected(ValueError):
    def __init__(self, code, message):
        self.code = code
        self.capture = None
        super().__init__(code + ": " + message)

def _reject(code, message):
    raise SelfhostBuildRejected(code, message)

def _digest(value):
    return type(value) is str and re.fullmatch("[0-9a-f]{64}", value) is not None

def _path(value):
    value = Path(value)
    if ".." in value.parts or "\0" in str(value):
        _reject("E_HIA_SELFHOST_PATH", "parent traversal is not a compiler path")
    return value.absolute()

def _identity(info):
    return tuple(getattr(info, name) for name in (
        "st_dev", "st_ino", "st_mode", "st_uid", "st_nlink", "st_size",
        "st_mtime_ns", "st_ctime_ns"))

@dataclass(frozen=True)
class _Snapshot:
    path: Path
    raw: bytes
    identity: tuple

def _read(path, limit):
    """Open every directory and the file without following any symlink."""
    path = _path(path)
    directory = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
    try:
        for part in path.parts[1:-1]:
            following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC
                                | os.O_NOFOLLOW, dir_fd=directory)
            os.close(directory)
            directory = following
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                     | os.O_CLOEXEC, dir_fd=directory)
        with os.fdopen(fd, "rb") as stream:
            before = os.fstat(stream.fileno())
            if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                    or before.st_uid not in (0, os.getuid()) or before.st_mode & 0o022
                    or not 0 < before.st_size <= limit):
                _reject("E_HIA_SELFHOST_FILE", "compiler input must be an owned bounded regular file")
            raw = stream.read(limit + 1)
            after = os.fstat(stream.fileno())
            if len(raw) != before.st_size or _identity(before) != _identity(after):
                _reject("E_HIA_SELFHOST_STALE", "compiler input changed during read")
        observed = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        if _identity(observed) != _identity(before):
            _reject("E_HIA_SELFHOST_STALE", "compiler pathname changed during read")
        return _Snapshot(path, raw, _identity(before))
    finally:
        os.close(directory)

def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            _reject("E_HIA_SELFHOST_MANIFEST", "duplicate compiler manifest field")
        result[key] = value
    return result

def _decode(raw):
    def constant(_value):
        _reject("E_HIA_SELFHOST_MANIFEST", "nonfinite compiler manifest value")
    return json.loads(raw, object_pairs_hook=_pairs, parse_constant=constant)

# Preserve the original public exception, snapshot and helper names.
for _public in (SelfhostBuildRejected, SelfhostBuildRejected.__init__, _reject, _digest, _path, _identity, _Snapshot, _read, _pairs, _decode):
    _public.__module__ = __package__ + ".hia_program_selfhost"
for _public in vars(_Snapshot).values():
    if callable(_public) and hasattr(_public, "__module__"):
        _public.__module__ = __package__ + ".hia_program_selfhost"
del _public

from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
