"""Prepare/check the explicit current compiler read projection; no code execution."""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from hepta.hia_admitted_core_projection import (
    CURRENT_PROFILE, CURRENT_SOURCE, check_projection,
    project_current_compiler_read_slice,
)

ROOT = Path(__file__).resolve().parents[1]


def _read(path, maximum):
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    fd = os.open(path, flags)
    try:
        first = os.fstat(fd)
        if not stat.S_ISREG(first.st_mode) or first.st_nlink != 1 or first.st_size > maximum:
            raise ValueError("a bounded ordinary single-link input is required")
        with os.fdopen(fd, "rb", closefd=False) as stream:
            raw = stream.read(maximum + 1)
        last = os.fstat(fd)
        def identity(s):
            return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
                    s.st_size, s.st_mtime_ns, s.st_ctime_ns)
        if identity(first) != identity(last) or len(raw) != first.st_size:
            raise ValueError("input changed during complete read")
        return raw, identity(last)
    finally:
        os.close(fd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=ROOT / CURRENT_SOURCE["path"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    source_path = args.source.absolute()
    source, identity = _read(source_path, CURRENT_SOURCE["bytes"])
    destination = args.output.absolute()
    if args.check:
        core, _ = _read(destination / "linked-core.json", 8 << 20)
        plan, _ = _read(destination / "projection.json", 8 << 20)
        expected = check_projection(source, plan)
        if expected.canonical_core != core:
            raise ValueError("retained Core differs from full original source admission")
    else:
        if destination.exists() or destination.is_symlink():
            raise ValueError("output must be a new directory")
        if destination.parent.resolve(strict=True) != destination.parent:
            raise ValueError("output parent must be a real existing directory")
        expected = project_current_compiler_read_slice(source)
        # Publish only data; old ELF/borrowed schemas and owner selectors are not used.
        destination.mkdir(mode=0o700)
        for name, raw in (("linked-core.json", expected.canonical_core),
                          ("projection.json", expected.projection_bytes)):
            with (destination / name).open("xb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
    if _read(source_path, CURRENT_SOURCE["bytes"]) != (source, identity):
        raise ValueError("complete source or physical input changed")
    result = {
        "schema": "hepta.hia.current-compiler-read-projection-result.v1",
        "profile": CURRENT_PROFILE,
        "status": "SOURCE_PROJECTION_CHECKED" if args.check else "SOURCE_PROJECTION_PREPARED",
        "source": dict(CURRENT_SOURCE),
        "canonical_core_sha256": sha256(expected.canonical_core).hexdigest(),
        "projection_sha256": sha256(expected.projection_bytes).hexdigest(),
        "native_object_emitted": False, "target_executed": False,
        "whole_compiler_qualified": False, "current_recursive_abi_established": False,
    }
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
