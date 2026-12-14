"""Explicit original-f0 compiler code plus an independent R/W/W ownership policy.

The unchanged v2 builder supplies UNEXECUTED code evidence. This wrapper never
executes the produced compiler and never treats the v2 memory-intent token as
permission for three MiB. Only the separate compiler-owned adapter can establish
the new actual regions, under the original external target owner.
"""
from __future__ import annotations

from hashlib import sha256
import os
from pathlib import Path

from .hia_compiler_owned_profile import (
    SOURCE_PATHS, require_authority, make_policy_record,
)
from .hia_native_helpers import _decode, _path, _read
from .hia_program_tools import bounded_json_wire


def _retain(path, raw):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(fd, 'wb') as stream:
        if stream.write(raw) != len(raw):
            raise OSError('compiler policy publication was incomplete')
        stream.flush()
        os.fsync(stream.fileno())
    retained = _read(path, 2 << 20)
    if retained.raw != raw:
        raise ValueError('retained compiler policy bytes differ')
    return retained


def _owner_snapshots(build):
    rows = build.get('native_images')
    roles = ('graph', 'resource-object-v2', 'resource-linker-v2',
             'resource-module-frontend-v2')
    if type(rows) is not list or tuple(row.get('role') for row in rows) != roles:
        raise ValueError('the same four original v2 selected owners are required')
    if len({row['compiler_sha256'] for row in rows}) != 1:
        raise ValueError('selected code owners do not share the same compiler')
    snapshots = []
    for row in rows:
        for field, limit in (('manifest', 16384), ('image', 1 << 20)):
            captured = _read(_path(row[field + '_path']), limit)
            if sha256(captured.raw).hexdigest() != row[field + '_sha256']:
                raise ValueError('selected owner bytes differ after code build')
            snapshots.append((captured, limit))
    return snapshots


def build_compiler_workspace(destination, *, memory_authority,
                             graph_manifest, graph_manifest_sha256,
                             object_manifest, object_manifest_sha256,
                             linker_manifest, linker_manifest_sha256,
                             frontend_manifest, frontend_manifest_sha256):
    """Build only the fixed original f0 closure, plus a new non-owning policy receipt."""
    require_authority(memory_authority)
    from tools.build_hia_json_preflight import current_sources
    from tools.hia_compiler_resource_workspace_v2 import compiler_resource_workspace
    from .hia_resource_modules_v2 import build_resource_workspace
    from .hia_resource_module_native_v2 import MEMORY_AUTHORITY as CODE_AUTHORITY

    source_snapshot = current_sources()
    if not set(SOURCE_PATHS) <= source_snapshot.keys():
        raise ValueError('compiler-owned sources require intentional source-authority registration')
    workspace, provenance = compiler_resource_workspace(entry='f0')
    wire = bounded_json_wire(workspace, 8 << 20)
    if sha256(wire).hexdigest() != provenance['workspace_sha256']:
        raise ValueError('fixed original compiler workspace identity differs')
    provenance_raw = bounded_json_wire(provenance, 2 << 20)
    if current_sources() != source_snapshot:
        raise ValueError('compiler-owned source changed before the original public builder')
    # This request is deliberately still the old code producer's v2 intent.
    # The unchanged nested receipt stays v2 and establishes no live ownership.
    image = build_resource_workspace(
        wire, destination, entry='f0', memory_authority=CODE_AUTHORITY,
        graph_manifest=graph_manifest, graph_manifest_sha256=graph_manifest_sha256,
        object_manifest=object_manifest, object_manifest_sha256=object_manifest_sha256,
        linker_manifest=linker_manifest, linker_manifest_sha256=linker_manifest_sha256,
        frontend_manifest=frontend_manifest, frontend_manifest_sha256=frontend_manifest_sha256)
    folder = Path(destination)
    if image != folder / 'linked.elf':
        raise ValueError('original public builder returned a different retained image')
    build_snapshot = _read(folder / 'build.json', 2 << 20)
    build = _decode(build_snapshot.raw)
    if (build['source_manifest'] != source_snapshot
            or _read(folder / 'workspace.json', 8 << 20).raw != wire
            or current_sources() != source_snapshot):
        raise ValueError('actual original code and compiler-owned source closure differ')
    owners = _owner_snapshots(build)
    record = make_policy_record(build, sha256(build_snapshot.raw).hexdigest(),
                                provenance, sha256(provenance_raw).hexdigest())
    retained = [
        (_retain(folder / 'compiler-provenance.json', provenance_raw), 2 << 20),
        (_retain(folder / 'compiler-owned-policy.json',
                 bounded_json_wire(record, 2 << 20)), 2 << 20),
        (build_snapshot, 2 << 20),
    ]
    for captured, limit in [*owners, *retained]:
        if _read(captured.path, limit) != captured:
            raise ValueError('compiler-owned publication or selected owner changed')
    if current_sources() != source_snapshot:
        raise ValueError('compiler-owned source changed after policy publication')
    return image
