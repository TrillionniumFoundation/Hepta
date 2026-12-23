#!/usr/bin/env python3
"""Resolve an explicit HIA package graph and export its unadmitted module workspace."""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
import stat
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hepta.hia_module_interface import ModuleInterfaceRejected
from hepta.hia_module_package_resolution import (
    ModulePackageRejected, _FileReader, _open_root, resolve_module_package,
)


def _read_lock(path):
    path = Path(path).absolute()
    reader = _FileReader(path.parent, None)
    try:
        raw = reader.read(path.name)
        reader.recheck()
        return raw
    finally:
        reader.close()


def _directory_binding(output, parent, directory):
    fresh_parent = _open_root(output.parent)
    fresh_output = None
    try:
        fresh_output = os.open(output.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                               dir_fd=fresh_parent)
        same = lambda left, right: (left.st_dev, left.st_ino) == (right.st_dev, right.st_ino)
        if (not same(os.fstat(parent), os.fstat(fresh_parent))
                or not same(os.fstat(directory), os.fstat(fresh_output))):
            raise ModulePackageRejected("requested output path changed during publication")
    finally:
        if fresh_output is not None:
            os.close(fresh_output)
        os.close(fresh_parent)


def _publish(output, resolved, original_lock):
    output = Path(output).absolute()
    if not output.name or output.name in {".", ".."}:
        raise ModulePackageRejected("a new output directory is required")
    parent = _open_root(output.parent)
    directory, final_identity = None, None
    final_linked = False
    pending = ".package-resolution.pending"
    final_name = "package-resolution.json"
    try:
        os.mkdir(output.name, mode=0o700, dir_fd=parent)
        directory = os.open(output.name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
        written = {}

        def write(name, raw):
            descriptor = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
                                 0o600, dir_fd=directory)
            with os.fdopen(descriptor, "wb") as stream:
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
                current = os.fstat(stream.fileno())
                if not stat.S_ISREG(current.st_mode) or current.st_nlink != 1 or current.st_size != len(raw):
                    raise ModulePackageRejected("output changed during write: " + name)
                written[name] = (len(raw), sha256(raw).hexdigest(), current.st_dev, current.st_ino)

        def verify_written():
            for name, (size, digest, device, inode) in written.items():
                descriptor = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | getattr(os, "O_NONBLOCK", 0),
                                     dir_fd=directory)
                try:
                    before = os.fstat(descriptor)
                    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                            or before.st_size != size or (before.st_dev, before.st_ino) != (device, inode)):
                        raise ModulePackageRejected("output file identity changed: " + name)
                    count, observed = 0, sha256()
                    while count <= size:
                        part = os.read(descriptor, min(1 << 20, size + 1 - count))
                        if not part:
                            break
                        count += len(part)
                        observed.update(part)
                    after = os.fstat(descriptor)
                    identity = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_nlink,
                                           s.st_size, s.st_mtime_ns, s.st_ctime_ns)
                    if count != size or observed.hexdigest() != digest or identity(before) != identity(after):
                        raise ModulePackageRejected("output bytes changed: " + name)
                finally:
                    os.close(descriptor)

        originals = {"schema": "hepta.hia.package-graph-inputs.v1",
                     "files": [{"path": p, "bytes_hex": raw.hex(), "sha256": sha256(raw).hexdigest()}
                               for p, raw in resolved.inputs]}
        write("package-inputs.json", (json.dumps(originals, sort_keys=True, separators=(",", ":"))
                                      + "\n").encode())
        write("module-workspace.json", resolved.workspace_bytes)
        write("package-lock.json", resolved.lock_bytes)
        if original_lock is not None:
            write("supplied-lock.json", original_lock)
        # The final name is installed only after the complete temporary record
        # and every data file have passed their own fsync and independent reread.
        write(pending, resolved.report_bytes)
        verify_written()
        os.fsync(directory)
        _directory_binding(output, parent, directory)
        final_identity = written[pending][2:]
        os.link(pending, final_name, src_dir_fd=directory, dst_dir_fd=directory,
                follow_symlinks=False)
        final_linked = True
        os.unlink(pending, dir_fd=directory)
        written[final_name] = written.pop(pending)
        os.fsync(directory)
        verify_written()
        _directory_binding(output, parent, directory)
        os.fsync(parent)
        _directory_binding(output, parent, directory)
    except BaseException:
        # A post-install I/O or path failure stays failed. Remove only the
        # record inode installed by this invocation, preserving partial evidence.
        if directory is not None and final_linked:
            try:
                current = os.stat(final_name, dir_fd=directory, follow_symlinks=False)
                if (current.st_dev, current.st_ino) == final_identity:
                    os.unlink(final_name, dir_fd=directory)
                    os.fsync(directory)
            except OSError:
                pass
        raise
    finally:
        if directory is not None:
            os.close(directory)
        os.close(parent)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("lock", "resolve"))
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--entry", required=True)
    parser.add_argument("--target", required=True)
    parser.add_argument("--lock", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    if (args.command == "resolve") != (args.lock is not None):
        parser.error("resolve requires --lock; lock creates a new lock without that option")
    try:
        original_lock = None if args.lock is None else _read_lock(args.lock)
        resolved = resolve_module_package(args.root, args.manifest, entry=args.entry,
                                          target=args.target, lockfile=original_lock)
        _publish(args.output, resolved, original_lock)
    except (OSError, ValueError, ModulePackageRejected, ModuleInterfaceRejected) as error:
        print(str(error), file=sys.stderr)
        return 2
    print(json.dumps({"output": str(args.output.absolute()), "status": "RESOLVED_UNADMITTED",
                      "locked": original_lock is not None, "input_format": "module-workspace-json.v1",
                      "workspace_sha256": sha256(resolved.workspace_bytes).hexdigest(),
                      "lock_sha256": sha256(resolved.lock_bytes).hexdigest()}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
