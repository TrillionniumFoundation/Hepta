"""Build the fixed native workspace-v6 coordinator from exact development inputs.

Seven unchanged 20-second/1-MiB compilations produce six existing owners and
the new HIA packer. The original complete nominal executable is reused only
after its complete ELF, 25 current sources, compiler and manifest are held.
This build is not a fresh cold qualification or an installation transition.
"""
from __future__ import annotations

import argparse
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_typed_native_coordinator import (
    SCHEMA, PROFILE, WORKSPACE_SCHEMA, IMAGE_LIMIT, EXECUTABLE_LIMIT,
    ROLES, ROLE_SOURCES, SOURCE_FILES, PACKER, ADAPTER,
    validate_nominal, inspect_placement,
)

BUILD_INPUTS = tuple(dict.fromkeys((*SOURCE_FILES,
    'tools/qualify_hia_selfhost.py', 'tools/hia_selfhost_child.py',
    'tools/generate_hia_core_json_cli.py', 'tools/generate_hia_selfhost.py',
    'hepta/hia_agent_assembly.py', 'hepta/hia_json_preflight_native.py',
)))
MAGIC = b'HIATCP06'


def write_new(path, raw, mode=0o400):
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC | os.O_NOFOLLOW
    descriptor = os.open(path, flags, 0o600)
    with os.fdopen(descriptor, 'wb') as stream:
        stream.write(raw)
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def pack_frame(parts, nominal):
    if set(parts) != set(ROLE_SOURCES):
        raise ValueError('all six exact coordinator roles required')
    images = [parts[role] for role, _, _ in ROLES]
    if (any(type(raw) is not bytes or not 0 < len(raw) <= IMAGE_LIMIT for raw in images)
            or type(nominal) is not bytes or not 176 < len(nominal) <= 8 << 20):
        raise ValueError('coordinator image exceeds its original individual limit')
    result = struct.pack('<8s15Q', MAGIC, 6, 7, 4,
        *(len(raw) for raw in images), len(nominal), 0, 0, 0, 0, 0)
    result += b''.join(images) + nominal
    if len(result) > EXECUTABLE_LIMIT:
        raise ValueError('coordinator frame exceeds the separate seven-role profile')
    return result


def build_development(output, compiler, expected_compiler_sha256,
                      nominal_manifest, expected_nominal_sha256):
    from hepta.hia_nominal_program_native import _Selection
    from hepta.hia_program_selfhost import _read, _digest
    from hepta.hia_json_preflight_native import NativeHiaJsonImage
    from tools.qualify_hia_selfhost import CAPACITY, compile_stage
    from tools.generate_hia_native_filter import read_adapter_binding

    if not _digest(expected_compiler_sha256) or not _digest(expected_nominal_sha256):
        raise ValueError('exact compiler and complete nominal manifest SHA256 required')
    output, compiler = Path(output), Path(compiler)
    captured = {name: _read(ROOT / name, 4 << 20) for name in BUILD_INPUTS}
    compiler_before = _read(compiler, CAPACITY)
    if sha256(compiler_before.raw).hexdigest() != expected_compiler_sha256:
        raise ValueError('development compiler differs from its exact pin')
    selection = _Selection(nominal_manifest, expected_nominal_sha256)
    source_hashes = {name: sha256(captured[name].raw).hexdigest() for name in SOURCE_FILES}
    validate_nominal(selection.value, expected_compiler_sha256, source_hashes)
    binding = read_adapter_binding(captured[PACKER].raw, captured[ADAPTER].raw, calls=8)
    if CAPACITY != IMAGE_LIMIT:
        raise ValueError('original compiler capacity changed')
    output.mkdir(mode=0o700)
    if output.stat().st_mode & 0o7777 != 0o700:
        raise ValueError('coordinator output must be private')
    produced, receipts, role_rows = {}, {}, {}
    primary_error = None
    terminal_errors = []
    try:
        pinned_compiler = output / 'captured-compiler.image.bin'
        write_new(pinned_compiler, compiler_before.raw)
        produced[pinned_compiler] = _read(pinned_compiler, CAPACITY)
        for role, source_name in [*((role, ROLE_SOURCES[role]) for role, _, _ in ROLES), ('packer', PACKER)]:
            selection.check()
            image, receipt = compile_stage(output, role, pinned_compiler, captured[source_name].raw)
            current = _read(image, CAPACITY)
            if (len(current.raw) != receipt.get('produced_bytes')
                    or sha256(current.raw).hexdigest() != receipt.get('produced_sha256')
                    or receipt.get('image_sha256') != expected_compiler_sha256
                    or receipt.get('input_sha256') != sha256(captured[source_name].raw).hexdigest()
                    or receipt.get('input_bytes') != len(captured[source_name].raw)
                    or receipt.get('status') != 'returned'
                    or receipt.get('source_unchanged') is not True
                    or receipt.get('forbidden_compiler_modules_loaded') != []
                    or type(receipt.get('wall_elapsed_ns')) is not int
                    or not 0 <= receipt['wall_elapsed_ns'] < 20_000_000_000
                    or receipt.get('limits') != {
                        'address_bytes': 268435456, 'core_dumpable': False,
                        'cpu_seconds': 10, 'output_capacity': CAPACITY,
                        'stack_bytes': 8388608, 'workspace_bytes': CAPACITY}):
                raise ValueError('actual compile receipt differs: ' + role)
            produced[image], receipts[role] = current, receipt
        parts = {role: produced[output / (role + '.image.bin')].raw for role, _, _ in ROLES}
        payload = pack_frame(parts, selection.executable)
        write_new(output / 'packer-input.bin', payload)
        produced[output / 'packer-input.bin'] = _read(output / 'packer-input.bin', EXECUTABLE_LIMIT)
        image = produced[output / 'packer.image.bin'].raw
        native = NativeHiaJsonImage(image, sha256(image).hexdigest())
        source = ctypes.create_string_buffer(payload, len(payload))
        result = ctypes.create_string_buffer(EXECUTABLE_LIMIT)
        scratch = ctypes.create_string_buffer(1)
        status = native._entry(source, len(payload), result, EXECUTABLE_LIMIT, scratch, 0)
        raw = ctypes.string_at(result, status) if 0 < status <= EXECUTABLE_LIMIT else b''
        # Capture the complete bounded buffer even if the packer refuses.
        write_new(output / 'packer-output-buffer.bin', result.raw)
        write_new(output / 'packer-status.json', json_bytes({'return_u32': status,
            'input_bytes': len(payload), 'input_sha256': sha256(payload).hexdigest(),
            'output_capacity': EXECUTABLE_LIMIT, 'compiler_caps_unchanged': True}))
        for name in ('packer-output-buffer.bin', 'packer-status.json'):
            produced[output / name] = _read(output / name, EXECUTABLE_LIMIT)
        if not raw:
            raise ValueError('new native packer refused its admitted exact roles')
        offset = 176 + binding[1]
        for role, _, schema in ROLES:
            data = parts[role]
            role_rows[role] = {'schema': schema, 'source_path': ROLE_SOURCES[role],
                'source_sha256': source_hashes[ROLE_SOURCES[role]],
                'image_sha256': sha256(data).hexdigest(), 'image_bytes': len(data), 'offset': offset}
            offset += len(data)
        inspection = inspect_placement(raw, roles=role_rows, nominal=selection.value,
            sources={name: captured[name].raw for name in SOURCE_FILES})
        write_new(output / 'nominal-selection.original.json', selection.snapshots[0][0].raw)
        executable = output / 'hia-typed-workspace-v6'
        write_new(executable, raw, 0o500)
        produced[executable] = _read(executable, EXECUTABLE_LIMIT)
        produced[output / 'nominal-selection.original.json'] = _read(output / 'nominal-selection.original.json', 32768)
    except BaseException as error:
        primary_error = error
        raise
    finally:
        # Every source/product and nominal selection is attempted independently;
        # terminal evidence cannot replace or erase the original build failure.
        held = [(str(ROOT / n), c, 4 << 20) for n, c in captured.items()]
        held += [(str(compiler), compiler_before, CAPACITY)]
        held += [(str(path), c, max(EXECUTABLE_LIMIT, len(c.raw))) for path, c in produced.items()]
        for path, before, limit in held:
            try:
                if _read(before.path, limit) != before:
                    raise ValueError('bytes or physical identity changed')
            except Exception as error:
                terminal_errors.append({'path': path, 'error': type(error).__name__ + ': ' + str(error)})
        try:
            selection.check()
        except Exception as error:
            terminal_errors.append({'domain': 'complete-nominal', 'error': repr(error)})
        try:
            write_new(output / 'BUILD-TERMINAL.json', json_bytes({
                'primary_error': None if primary_error is None else repr(primary_error),
                'terminal_errors': terminal_errors, 'source_count': len(captured),
                'produced_count': len(produced), 'complete_nominal_snapshots': len(selection.snapshots)}))
        except Exception as error:
            if primary_error is None:
                raise
            primary_error.add_note('independent BUILD-TERMINAL write also failed: ' + repr(error))
        if terminal_errors and primary_error is None:
            raise ValueError('coordinator build inputs changed: ' + repr(terminal_errors))
    manifest = {'schema': SCHEMA, 'profile': PROFILE, 'workspace_schema': WORKSPACE_SCHEMA,
        'nominal_profile': 4, 'compiler_sha256': expected_compiler_sha256,
        'source_sha256': source_hashes, 'roles': role_rows,
        'nominal_manifest_path': 'nominal-selection.original.json',
        'nominal_manifest_sha256': expected_nominal_sha256,
        'executable_path': executable.name, 'executable_bytes': len(raw),
        'executable_sha256': sha256(raw).hexdigest(),
        'packer_image_sha256': sha256(image).hexdigest(),
        'new_source_cold_qualified': False, 'production_activated': False}
    manifest_path = output / 'coordinator-manifest.json'
    write_new(manifest_path, json_bytes(manifest))
    report = {'schema': 'hepta.hia.typed-native-coordinator-development-build.v1',
        'profile': PROFILE, 'manifest': manifest, 'manifest_sha256': sha256(json_bytes(manifest)).hexdigest(),
        'compile_receipts': receipts, 'inspection': inspection,
        'source_files': {n: {'bytes': len(c.raw), 'sha256': sha256(c.raw).hexdigest(),
                            'physical': list(c.identity)} for n, c in captured.items()},
        'nominal_origin': selection.origin, 'nominal_manifest_sha256': selection.sha256,
        'source_bound_complete_nominal': selection.value,
        'old_compiler_development_reuse': expected_compiler_sha256,
        'compiler_count': 7, 'original_compile_seconds': 20, 'original_compile_capacity': CAPACITY,
        'native_packer_separate_container_capacity': EXECUTABLE_LIMIT,
        'host_semantic_fallback': False, 'host_assembler_during_build': False,
        'adapter_is_explicit_TCB': True, 'matching_source_cold_qualified': False,
        'functional_workspace_tests_executed_by_this_builder': False}
    write_new(output / 'build.json', json_bytes(report))
    return manifest_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--compiler', type=Path, required=True)
    parser.add_argument('--compiler-sha256', required=True)
    parser.add_argument('--nominal-manifest', type=Path, required=True)
    parser.add_argument('--nominal-manifest-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    print(build_development(args.output, args.compiler, args.compiler_sha256,
                            args.nominal_manifest, args.nominal_manifest_sha256))
