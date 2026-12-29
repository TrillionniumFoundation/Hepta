"""Generate the current native Worker path authority from the Core registry.

This document names source inputs. Their complete bytes remain bound by the
same Core cold report and ordinary source rows; the document grants no build,
installation, execution, or proof qualification.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import stat

from tools import hia_native_worker_source_authority as authority
from tools import hia_selfhost_contract as contract

ROOT = contract.ROOT
SOURCE_PATH = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
AUTHOR_PATH = 'tools/generate_hia_current_native_source_authority.py'
READER_PATH = 'tools/hia_native_worker_source_authority.py'
CONTRACT_PATH = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
LIMIT = 1 << 20


def native_paths(source_names):
    """Project one complete explicit Core domain, retaining only native kinds."""
    if type(source_names) not in (list, tuple) or not source_names:
        raise ValueError('complete ordered Core source names required')
    names = tuple(source_names)
    for name in names:
        if type(name) is not str:
            raise ValueError('Core source name must be text')
        try:
            encoded = name.encode('ascii')
        except UnicodeEncodeError as error:
            raise ValueError('Core source name must be ASCII') from error
        if (not 1 <= len(encoded) <= 4095 or name.startswith('/')
                or PurePosixPath(name).as_posix() != name
                or any(part in ('', '.', '..', '.git') for part in name.split('/'))
                or any(value < 32 or value > 126 or value in (34, 92) for value in encoded)):
            raise ValueError('noncanonical Core source name: ' + repr(name))
    if names != tuple(sorted(set(names))):
        raise ValueError('complete Core source names must be sorted and unique')
    if SOURCE_PATH not in names or CONTRACT_PATH not in names:
        raise ValueError('Core must register both native authority and SUPPORT')
    suffixes = authority.SOURCE_SUFFIXES | authority.DATA_SUFFIXES
    return authority.checked_paths(tuple(name for name in names
        if name == 'Makefile' or PurePosixPath(name).suffix in suffixes))


def document(source_names):
    paths = native_paths(source_names)
    raw = (json.dumps({'schema': authority.SCHEMA, 'paths': list(paths)},
                      sort_keys=True, indent=2, allow_nan=False) + '\n').encode('ascii')
    if len(raw) > LIMIT or authority.parse_native_source_authority(raw) != paths:
        raise ValueError('current native authority exceeds or differs from its original schema')
    return raw


def admit(raw, cold_source_names, context_source_names):
    """Require the exact document, cold projection, and selected native domain."""
    selected = authority.parse_native_source_authority(raw)
    expected = native_paths(cold_source_names)
    context = authority.checked_paths(context_source_names)
    if selected != expected or context != expected or raw != document(cold_source_names):
        raise ValueError('native authority, complete cold and selected context domains differ')
    return selected


def generated(root=ROOT):
    root = Path(root)
    if not root.is_absolute() or root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError('canonical current Core root required')
    names = contract._source_paths(root)
    if type(names) is not list or names != sorted(set(names)) or CONTRACT_PATH in names:
        raise ValueError('original Core registry source domain differs')
    raw = document(tuple(sorted((*names, CONTRACT_PATH))))
    if contract._source_paths(root) != names:
        raise ValueError('Core source membership changed during authority generation')
    return raw, {'schema': 'hepta.hia.current-native-source-authority-generation.v1',
        'source': SOURCE_PATH, 'core_source_count': len(names) + 1,
        'native_source_count': len(authority.parse_native_source_authority(raw)),
        'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
        'contains_self_path': True, 'contains_self_digest': False,
        'source_bytes_bound_by_current_cold': True,
        'qualification_granted': False}


def captured_document(path):
    path = Path(path)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError('canonical native authority document required')
    before = path.lstat()
    if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
            or before.st_uid != os.geteuid() or before.st_mode & 0o022
            or not 0 < before.st_size <= LIMIT):
        raise ValueError('ordinary owned bounded native authority document required')
    raw = authority._capture_source_bytes(path, before=before, follow_symlinks=False)
    authority.parse_native_source_authority(raw)
    return raw


def publish(path, raw):
    """Create a new explicit output; replacement is owned by source generation."""
    path = Path(path)
    if (not path.is_absolute() or path.parent.resolve(strict=True) != path.parent
            or type(raw) is not bytes or not 0 < len(raw) <= LIMIT):
        raise ValueError('new canonical bounded authority output required')
    authority.parse_native_source_authority(raw)
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o644)
    try:
        os.fchmod(fd, 0o644)
        at = 0
        while at < len(raw):
            count = os.write(fd, raw[at:])
            if count <= 0:
                raise OSError('short authority output')
            at += count
        os.fsync(fd)
    finally:
        os.close(fd)
    if captured_document(path) != raw:
        raise ValueError('complete authority output readback differs')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args(argv)
    raw, report = generated(args.root)
    target = args.root / SOURCE_PATH
    if args.check:
        if captured_document(target) != raw:
            raise ValueError('current native authority source differs')
    else:
        publish(target, raw)
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
