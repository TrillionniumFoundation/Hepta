"""Explicit native primitive v1-v9 admission, scalar exports and ELF emission.

Submitted JSON is opaque to this adapter. The three embedded HIA images own
original-version verification, representation and compilation. Python owns
immutable byte custody, process lifetime and optional local publication only.
This independent component profile does not replace a default release owner.
"""
from __future__ import annotations

from hashlib import sha256
import math
import os
from pathlib import Path
import platform
import struct
import sys
import tempfile
import time

from .artifact_publication import publish_verified, verify_published, withdraw_own_link
from .hia_json_preflight_native import _source_resource_path
from .hia_loaded_source import loaded_source_identity, register_loaded_module
from .hia_program_selfhost import (
    SelfhostBuildRejected, _decode, _digest, _read, _OutputDirectory,
    _path, _run, _sealed_executable,
)

SCHEMA = 'hepta.hia.primitive-selfhost-compiler.v1'
PROFILE = 'hepta.hia.program.primitive-selfhost-elf-linux-x86_64.v1'
TARGET = 'x86_64-unknown-linux-gnu'
CAPACITY = 1 << 20
CONTAINER_CAPACITY = 2 << 20
WIRE_LIMIT = 8 << 20
COMPILER = {'bytes': 646696,
    'sha256': 'cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03'}
ROLES = ('admission', 'frontend', 'compiler')
METADATA = 'docs/HIA_PRIMITIVE_SELFHOST_CONTAINER.json'
SOURCE_FILES = (
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/core_admission.hepta',
    'examples/hia_bootstrap/core_primitive_json_frontend.hepta',
    'examples/hia_bootstrap/core_primitive_json_cli_packer.hepta',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json', METADATA,
    'hepta/hia_primitive_program_selfhost.py', 'hepta/hia_program_selfhost.py',
    'hepta/hia_selected_input.py', 'hepta/hia_process_ownership.py',
    'hepta/hia_sealed_execution.py',
    'hepta/hia_loaded_source.py',
)


def _reject(message):
    raise SelfhostBuildRejected('E_HIA_PRIMITIVE_SELFHOST', message)


def _budget(value):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 3600:
        _reject('finite compilation budget in (0,3600] required')
    return time.monotonic() + value


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise SelfhostBuildRejected('E_HIA_SELFHOST_TIMEOUT', 'primitive build exhausted its original deadline')
    return remaining


class NativePrimitiveCompiler:
    def __init__(self, manifest, expected_sha256):
        if (sys.platform != 'linux' or platform.machine().lower() not in {'x86_64', 'amd64'}
                or sys.byteorder != 'little' or not hasattr(os, 'memfd_create')):
            _reject('Linux x86-64 sealed execution required')
        if not _digest(expected_sha256):
            _reject('exact lowercase manifest SHA256 required')
        captured = _read(manifest, 32768)
        if sha256(captured.raw).hexdigest() != expected_sha256:
            _reject('manifest differs from the explicit operator pin')
        value = _decode(captured.raw)
        fields = {'schema', 'profile', 'target', 'executable_path', 'executable_bytes',
            'executable_sha256', 'compiler', 'components', 'sources',
            'cold_report_sha256', 'whole_native_delivery_qualified'}
        if (type(value) is not dict or set(value) != fields or value['schema'] != SCHEMA
                or value['profile'] != PROFILE or value['target'] != TARGET
                or value['compiler'] != COMPILER or value['cold_report_sha256'] is not None
                or value['whole_native_delivery_qualified'] is not False):
            _reject('unrecognized independent native component profile')
        name = value['executable_path']
        if (type(name) is not str or name in {'', '.', '..'} or '\0' in name
                or Path(name).name != name):
            _reject('compiler must be one sibling filename')
        if (type(value['executable_bytes']) is not int
                or not 176 < value['executable_bytes'] <= CONTAINER_CAPACITY
                or not _digest(value['executable_sha256'])):
            _reject('invalid executable extent or identity')
        executable = _read(captured.path.parent / name, CONTAINER_CAPACITY)
        if (len(executable.raw) != value['executable_bytes']
                or sha256(executable.raw).hexdigest() != value['executable_sha256']):
            _reject('compiler bytes differ from the selected identity')
        if type(value['sources']) is not dict or set(value['sources']) != set(SOURCE_FILES):
            _reject('complete source inventory required')
        sources = {}
        for relative in SOURCE_FILES:
            item = _read(_source_resource_path(relative), CONTAINER_CAPACITY)
            if not _digest(value['sources'][relative]) or sha256(item.raw).hexdigest() != value['sources'][relative]:
                _reject('selected source differs: ' + relative)
            sources[relative] = item
        components = value['components']
        if type(components) is not dict or set(components) != set(ROLES):
            _reject('all three actual embedded HIA roles required')
        total = 0
        for role in ROLES:
            row = components[role]
            if (type(row) is not dict or set(row) != {'bytes', 'sha256'}
                    or type(row['bytes']) is not int or not 0 < row['bytes'] <= CAPACITY
                    or not _digest(row['sha256'])):
                _reject('invalid embedded role identity')
            total += row['bytes']
        if components['compiler'] != COMPILER:
            _reject('original compiler identity differs')
        metadata = _decode(sources[METADATA].raw)
        if (type(metadata) is not dict
                or metadata.get('schema') != 'hepta.hia.primitive-selfhost-container-author.v1'
                or metadata.get('roles') != list(ROLES)
                or metadata.get('component_image_limit') != CAPACITY
                or metadata.get('container_limit') != CONTAINER_CAPACITY
                or metadata.get('native_pack_windows') != 2
                or metadata.get('native_pack_window_limit') != CAPACITY
                or metadata.get('wire_limit') != WIRE_LIMIT
                or metadata.get('compiler_workspace') != CAPACITY
                or metadata.get('native_execution_claimed') is not False
                or metadata.get('whole_cold_qualified') is not False
                or metadata.get('packer_source_sha256')
                    != value['sources']['examples/hia_bootstrap/core_primitive_json_cli_packer.hepta']):
            _reject('complete source-bound fixed transport required')
        try:
            prefix = bytearray.fromhex(metadata['prefix_hex'])
            holes = metadata['holes']
        except (KeyError, TypeError, ValueError) as error:
            raise SelfhostBuildRejected('E_HIA_PRIMITIVE_SELFHOST', 'invalid fixed transport declaration') from error
        if (not 176 < len(prefix) < 4096 or len(prefix) + total != len(executable.raw)
                or type(holes) is not dict or set(holes) != set(ROLES)):
            _reject('fixed transport extent differs')
        if (prefix[:16] != b'\x7fELF\x02\x01\x01' + bytes(9)
                or struct.unpack_from('<HHIQQQIHHHHHH', prefix, 16)
                    != (2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
                or struct.unpack_from('<IIQQQQQQ', prefix, 64)
                    != (1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
                or struct.unpack_from('<IIQQQQQQ', prefix, 120)
                    != (0x6474e551, 6, 0, 0, 0, 0, 0, 16)):
            _reject('fixed transport requires the closed syscall-only ELF layout')
        struct.pack_into('<2Q', prefix, 96, len(executable.raw), len(executable.raw))
        offset = len(prefix)
        for role in ROLES:
            hole, row = holes[role], components[role]
            if (type(hole) is not int or not 176 < hole <= len(prefix) - 4
                    or prefix[hole - 1:hole + 4] != b'\xe8' + bytes(4)):
                _reject('fixed native call hole differs')
            struct.pack_into('<I', prefix, hole, offset - hole - 4)
            if sha256(executable.raw[offset:offset + row['bytes']]).hexdigest() != row['sha256']:
                _reject('actual embedded image differs: ' + role)
            offset += row['bytes']
        if executable.raw[:len(prefix)] != prefix:
            _reject('actual executable transport differs from its complete source declaration')
        self._snapshots = (captured, executable, *sources.values())
        self._executable, self.manifest_sha256, self.value = executable.raw, expected_sha256, value
        self.check()

    def check(self):
        identities = loaded_source_identity(__name__,
            ('hia_primitive_program_selfhost.py', 'hia_program_selfhost.py', 'hia_selected_input.py',
             'hia_process_ownership.py', 'hia_sealed_execution.py'))
        for name, digest in identities.items():
            if self.value['sources']['hepta/' + name] != digest:
                _reject('executing input adapter differs from its retained source: ' + name)
        for previous in self._snapshots:
            if _read(previous.path, max(32768, len(previous.raw))) != previous:
                _reject('selected source, executable or manifest changed')

    def compile(self, wire, *, timeout_seconds=30, deadline=None):
        limit = _budget(timeout_seconds)
        if deadline is not None:
            if type(deadline) not in (int, float) or not math.isfinite(deadline):
                _reject('finite parent deadline required')
            limit = min(limit, deadline)
        if type(wire) is not bytes or not 0 < len(wire) <= WIRE_LIMIT:
            _reject('immutable nonempty JSON bytes within 8 MiB required')
        self.check()
        _remaining(limit)
        fd, seals = _sealed_executable(self._executable)
        try:
            with tempfile.TemporaryDirectory(prefix='hia-primitive-selfhost-') as temporary:
                result, capture = _run(fd, wire, _remaining(limit), temporary,
                    deadline=limit, argv0='hia-primitive-selfhost', stdout_limit=CAPACITY)
            if (not 64 <= len(result) <= CAPACITY or result[:7] != b'\x7fELF\x02\x01\x01'
                    or struct.unpack_from('<HH', result, 16) != (1, 62)):
                _reject('native compiler did not return a bounded ELF64 object')
            _remaining(limit)
            return result, {**capture, 'kernel_executable_seals': seals}
        finally:
            try:
                self.check()
                _remaining(limit)
            finally:
                os.close(fd)


def build_primitive_program_selfhost(wire, output, *, manifest, manifest_sha256, timeout_seconds=30):
    """Compile opaque primitive JSON and publish one new scalar ELF object."""
    deadline = _budget(timeout_seconds)
    destination = _path(output)
    if (destination.exists() or destination.is_symlink() or not destination.parent.is_dir()
            or destination.parent.resolve() != destination.parent):
        _reject('output must be a new path under an existing nonsymlink directory')
    selected = NativePrimitiveCompiler(manifest, manifest_sha256)
    directory = _OutputDirectory(destination.parent)
    try:
        data, capture = selected.compile(wire, timeout_seconds=_remaining(deadline), deadline=deadline)
        directory.check()
        with tempfile.TemporaryDirectory(prefix='.hia-primitive-selfhost-', dir=directory.anchor) as temporary:
            stage = Path(temporary) / 'program.o'
            with stage.open('xb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            captured_destination = directory.anchor / destination.name
            selected.check()
            directory.check()
            _remaining(deadline)
            publication = publish_verified(stage, captured_destination, data)
            try:
                selected.check()
                directory.check()
                verify_published(stage, destination, data)
                directory.check()
                _remaining(deadline)
            except BaseException:
                withdraw_own_link(stage, captured_destination)
                raise
    finally:
        directory.close()
    return {'schema': 'hepta.hia.primitive-selfhost-build.v1', 'ok': True, 'profile': PROFILE,
        'target': TARGET, 'kind': 'object', 'output': str(destination),
        'input_sha256': sha256(wire).hexdigest(), 'artifact_sha256': publication['sha256'],
        'artifact_bytes': publication['bytes'], 'compiler_manifest_sha256': manifest_sha256,
        'compiler_executable_sha256': selected.value['executable_sha256'], 'capture': capture,
        'claims': {'original_version_native_admission': True, 'native_scalar_export_selection': True,
            'native_representation_and_codegen': True, 'host_payload_parser_used': False,
            'host_semantic_fallback': False, 'hosted_custody_and_publication': True,
            'default_profile_changed': False, 'matching_cold_qualified': False,
            'whole_native_delivery_qualified': False, 'production_activated': False}}


register_loaded_module(__name__)
