"""Explicit D profile for the original public native selfhost build API.

Submitted JSON is opaque to this adapter. The three embedded HIA images own
original-version verification, representation and compilation. Python owns
immutable byte custody, process lifetime and optional local publication only.
The public API delegates here only for this exact independent manifest schema.
Default release authority is unchanged until its separate same-source gate.
"""
from __future__ import annotations

from hashlib import sha256
import math
import json
import re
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

SCHEMA = 'hepta.hia.program-selfhost-public-compiler.v1'
PROFILE = 'hepta.hia.program.selfhost-public-elf-linux-x86_64.v1'
TARGET = 'x86_64-unknown-linux-gnu'
CAPACITY = 1 << 20
CONTAINER_CAPACITY = 2 << 20
WIRE_LIMIT = 8 << 20
FRAME_MAGIC = int.from_bytes(b'HIAPUBD1', 'little')
FRAME_BYTES = 96
MESSAGE_LIMIT = WIRE_LIMIT + 262144 + 4096
FRAME_LIMIT = FRAME_BYTES + 2 * WIRE_LIMIT + CAPACITY
IMPORTS = frozenset({'calloc', 'free'})
ERROR_CODES = {
    0xfffffffb: 'E_HIA_FORMAT', 0xfffffffa: 'E_HIA_NAME',
    0xfffffff9: 'E_HIA_TYPE', 0xfffffff8: 'E_HIA_LOAN',
    0xfffffff7: 'E_HIA_EFFECT', 0xfffffff6: 'E_HIA_CFG',
    0xfffffff5: 'E_HIA_SSA', 0xffffffff: 'E_HIA_FORMAT',
    0xfffffffe: 'E_HIA_LIMIT', 0xfffffffc: 'E_HIA_FORMAT',
    0xfffffff4: 'E_HIA_SCHEMA', 0xfffffff3: 'E_HIA_CALL',
    0xfffffff2: 'E_HIA_TYPE', 0xfffffff0: 'E_HIA_OPCODE',
    0xffffffef: 'E_HIA_RESOURCE', 0xffffffee: 'E_HIA_LOAN',
}
COMPILER = {'bytes': 646696,
    'sha256': 'cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03'}
ROLES = ('admission', 'frontend', 'compiler')
METADATA = 'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json'
SOURCE_FILES = (
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/core_admission.hepta',
    'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'examples/hia_bootstrap/core_public_json_cli_packer.hepta',
    'docs/HIA_SELFHOST_CORE_SUPPORT.json', METADATA,
    'hepta/hia_public_program_selfhost.py', 'hepta/hia_program_selfhost.py',
    'hepta/hia_selected_input.py', 'hepta/hia_process_ownership.py',
    'hepta/hia_sealed_execution.py',
    'hepta/hia_loaded_source.py', 'hepta/hia_program.py',
)


def _reject(message):
    raise SelfhostBuildRejected('E_HIA_SELFHOST_PUBLIC', message)


def _budget(value):
    if type(value) not in (int, float) or not math.isfinite(value) or not 0 < value <= 3600:
        _reject('finite compilation budget in (0,3600] required')
    return time.monotonic() + value


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise SelfhostBuildRejected('E_HIA_SELFHOST_TIMEOUT', 'primitive build exhausted its original deadline')
    return remaining


class NativePublicCompiler:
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
            'executable_sha256', 'compiler', 'components', 'sources', 'packer_sha256',
            'cold_report_sha256', 'whole_native_delivery_qualified'}
        if (type(value) is not dict or set(value) != fields or value['schema'] != SCHEMA
                or value['profile'] != PROFILE or value['target'] != TARGET
                or value['compiler'] != COMPILER or value['cold_report_sha256'] is not None
                or not _digest(value['packer_sha256'])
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
            # Runtime Python source is the executing package's own file, not
            # a second data copy that could disagree with the loaded module.
            source = (Path(__file__).parent / relative.removeprefix('hepta/')
                      if relative.startswith('hepta/') else _source_resource_path(relative))
            item = _read(source, CONTAINER_CAPACITY)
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
                or metadata.get('schema') != 'hepta.hia.public-selfhost-container-author.v1'
                or metadata.get('roles') != list(ROLES)
                or metadata.get('component_image_limit') != CAPACITY
                or metadata.get('container_limit') != CONTAINER_CAPACITY
                or metadata.get('native_pack_windows') != 2
                or metadata.get('native_pack_window_limit') != CAPACITY
                or metadata.get('wire_limit') != WIRE_LIMIT
                or metadata.get('compiler_workspace') != CAPACITY
                or metadata.get('compiler_function_limit') != 128
                or metadata.get('compiler_block_limit') != 1536
                or metadata.get('compiler_operation_limit') != 8192
                or metadata.get('frame_magic') != FRAME_MAGIC
                or metadata.get('frame_bytes') != FRAME_BYTES
                or metadata.get('frame_offset') != 2 << 20
                or metadata.get('canonical_offset') != (2 << 20) + FRAME_BYTES
                or metadata.get('compiler_wire_offset') != (2 << 20) + FRAME_BYTES + WIRE_LIMIT
                or metadata.get('message_limit') != MESSAGE_LIMIT
                or metadata.get('native_execution_claimed') is not False
                or metadata.get('whole_cold_qualified') is not False
                or metadata.get('packer_source_sha256')
                    != value['sources']['examples/hia_bootstrap/core_public_json_cli_packer.hepta']):
            _reject('complete source-bound fixed transport required')
        try:
            prefix = bytearray.fromhex(metadata['prefix_hex'])
            calls = metadata['calls']
        except (KeyError, TypeError, ValueError) as error:
            raise SelfhostBuildRejected('E_HIA_SELFHOST_PUBLIC', 'invalid fixed transport declaration') from error
        if (not 176 < len(prefix) < 4096 or len(prefix) + total != len(executable.raw)
                or type(calls) is not list or len(calls) != 4
                or any(type(row) is not dict or set(row) != {'role', 'offset'} for row in calls)
                or [row['role'] for row in calls] != ['frontend', 'admission', 'frontend', 'compiler']):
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
        offsets = {}
        offset = len(prefix)
        for role in ROLES:
            row = components[role]
            offsets[role] = offset
            if sha256(executable.raw[offset:offset + row['bytes']]).hexdigest() != row['sha256']:
                _reject('actual embedded image differs: ' + role)
            offset += row['bytes']
        seen = set()
        for row in calls:
            hole = row['offset']
            if (type(hole) is not int or not 176 < hole <= len(prefix) - 4
                    or hole in seen or prefix[hole - 1:hole + 4] != b'\xe8' + bytes(4)):
                _reject('fixed native call hole differs')
            seen.add(hole)
            struct.pack_into('<I', prefix, hole, offsets[row['role']] - hole - 4)
        if executable.raw[:len(prefix)] != prefix:
            _reject('actual executable transport differs from its complete source declaration')
        self._snapshots = (captured, executable, *sources.values())
        self._executable, self.manifest_sha256, self.value = executable.raw, expected_sha256, value
        self.check()

    def check(self):
        # The public container type and bounded caller-owned snapshot are
        # imported even for raw wire input, before checking executed sources.
        from . import hia_program
        identities = loaded_source_identity(__name__,
            ('hia_public_program_selfhost.py', 'hia_program_selfhost.py', 'hia_selected_input.py',
             'hia_process_ownership.py', 'hia_sealed_execution.py', 'hia_program.py'))
        for name, digest in identities.items():
            if self.value['sources']['hepta/' + name] != digest:
                _reject('executing input adapter differs from its retained source: ' + name)
        for previous in self._snapshots:
            if _read(previous.path, max(32768, len(previous.raw))) != previous:
                _reject('selected source, executable or manifest changed')

    def packet(self, wire, *, timeout_seconds=30, deadline=None):
        limit = _budget(timeout_seconds)
        if deadline is not None:
            if type(deadline) not in (int, float) or not math.isfinite(deadline):
                _reject('finite parent deadline required')
            limit = min(limit, deadline)
        if type(wire) is not bytes or len(wire) > WIRE_LIMIT:
            _reject('immutable JSON bytes within 8 MiB required')
        self.check()
        _remaining(limit)
        fd, seals = _sealed_executable(self._executable)
        try:
            with tempfile.TemporaryDirectory(prefix='hia-public-selfhost-') as temporary:
                raw, receipt = _run(fd, wire, _remaining(limit), temporary,
                    stdout_limit=FRAME_LIMIT, accepted_statuses=(0, 2), deadline=limit)
                _remaining(limit)
                result = decode_packet(raw, receipt)
        finally:
            os.close(fd)
            self.check()
        result.update({'capture': receipt, 'kernel_executable_seals': seals})
        return result


def decode_packet(raw, capture):
    """Decode only the closed native receipt; program bytes remain opaque."""
    if type(raw) is not bytes or not FRAME_BYTES <= len(raw) <= FRAME_LIMIT:
        _reject('native public receipt extent differs')
    (magic, version, action, profile, canonical_size, wire_size, object_size,
     exports_start, exports_size, error_kind, error_code, message_size) = struct.unpack_from('<12Q', raw)
    if magic != FRAME_MAGIC or version != 1 or action not in {0, 1, 2}:
        _reject('native public receipt header differs')
    if (canonical_size > WIRE_LIMIT or wire_size > WIRE_LIMIT or object_size > CAPACITY
            or message_size > MESSAGE_LIMIT or exports_start > wire_size
            or exports_size > wire_size - exports_start):
        _reject('native public receipt exceeds its independent slice bounds')
    if action == 2:
        if (capture['returncode'] != 2 or any((canonical_size, wire_size, object_size,
                exports_start, exports_size)) or len(raw) != FRAME_BYTES + message_size):
            _reject('native refusal contains success data or differs from terminal status')
        try:
            message = raw[FRAME_BYTES:].decode('utf-8')
        except UnicodeError as error:
            raise SelfhostBuildRejected('E_HIA_SELFHOST_PUBLIC', 'native diagnostic is not UTF-8') from error
        from .hia_program import HIAProgramRejected
        if error_kind == 1 and profile == 1 and error_code in ERROR_CODES and message:
            error = HIAProgramRejected(message, ERROR_CODES[error_code])
        elif error_kind == 2 and profile == 0 and error_code == 0 and message:
            error = SelfhostBuildRejected('E_HIA_SELFHOST_PROFILE', message)
        elif error_kind == 3 and profile in (2, 3) and error_code <= 0xffffffff and not message:
            error = SelfhostBuildRejected('E_HIA_SELFHOST_COMPILE',
                'native compiler refused input or failed (exit 2)')
        elif error_kind == 4 and profile == 0 and error_code == 0 and message:
            error = HIAProgramRejected(message, 'E_HIA_VERSION_COLLISION')
        elif error_kind == 5 and profile == 0 and error_code in (0xffffffff, 0xfffffffc, 0xfffffffe) and message:
            error = HIAProgramRejected(message, ERROR_CODES[error_code])
        else:
            _reject('native refusal does not match the original public diagnostic ABI')
        error.capture = {**capture, 'native_phase': profile,
                         'native_error_kind': error_kind, 'native_error_code': error_code}
        raise error
    if (capture['returncode'] != 0 or any((error_kind, error_code, message_size))
            or not canonical_size or len(raw) != FRAME_BYTES + canonical_size + wire_size + object_size):
        _reject('native success extent or terminal status differs')
    canonical_end = FRAME_BYTES + canonical_size
    wire_end = canonical_end + wire_size
    result = {'action': action, 'profile': profile, 'canonical': raw[FRAME_BYTES:canonical_end],
        'wire': raw[canonical_end:wire_end], 'object': raw[wire_end:]}
    if action == 1:
        if profile not in (1, 2, 3, 4, 5) or any((wire_size, object_size, exports_start, exports_size)):
            _reject('native source continuation is not one exact admitted namespace')
        return result
    if (not 1 <= profile <= 9 or not wire_size or not 64 <= object_size <= CAPACITY
            or not 2 <= exports_size <= 128 * 132 + 2):
        _reject('native primitive compilation receipt differs')
    # This is a bounded native result list, never the submitted program or
    # its functions. The HIA frontend owns inference, ABI checks and sorting.
    metadata = result['wire'][exports_start:exports_start + exports_size]
    exports = _decode(metadata)
    if (type(exports) is not list or not 1 <= len(exports) <= 128
            or any(type(name) is not str or re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]{0,127}', name) is None
                   for name in exports) or exports != sorted(set(exports))):
        _reject('native export receipt is not the closed ordered scalar-name inventory')
    result['exports'] = exports
    return result


def public_profile_selected(manifest):
    """Recognize the new schema without changing legacy failure precedence.

    This probe grants no authority and invokes no executable. Invalid or old
    records continue to their original selector and original input checks.
    Once D is selected, any pin/source/native refusal fails without fallback.
    """
    try:
        value = _decode(_read(manifest, 32768).raw)
    except (OSError, ValueError, TypeError, UnicodeError):
        return False
    return type(value) is dict and value.get('schema') == SCHEMA


def _input_bytes(document):
    """Bound and detach foreign caller objects; do not parse JSON wire."""
    from .hia_program import (VerifiedProgram, HIAProgramRejected,
        _bounded_detached_snapshot, _bounded_input_utf8_bytes, _structure)
    expected_core, expected_original = None, None
    if isinstance(document, VerifiedProgram):
        if document.structured_bytes is not None:
            if type(document.structured_bytes) is not bytes:
                raise HIAProgramRejected('structured input must be immutable canonical bytes', 'E_HIA_FORMAT')
            if type(document.canonical_bytes) is not bytes:
                raise HIAProgramRejected('structured input and executable core differ', 'E_HIA_CORE')
            expected_original, expected_core = document.structured_bytes, document.canonical_bytes
            document = expected_original
        else:
            document = document.canonical_bytes
    try:
        if type(document) is bytes:
            raw = document
        elif type(document) is str:
            _bounded_input_utf8_bytes(document)
            raw = document.encode('utf-8')
        else:
            value = _bounded_detached_snapshot(document)
            _structure(value)
            raw = json.dumps(value, ensure_ascii=False, allow_nan=False,
                             separators=(',', ':')).encode('utf-8')
        if len(raw) > WIRE_LIMIT:
            raise HIAProgramRejected('program exceeds byte budget', 'E_HIA_LIMIT')
    except HIAProgramRejected:
        raise
    except (ValueError, TypeError, UnicodeError, RecursionError, OverflowError) as error:
        raise HIAProgramRejected('invalid/deep UTF-8 JSON', 'E_HIA_FORMAT') from error
    return raw, expected_core, expected_original


def build_public_program_selfhost(document, destination, *, manifest=None, manifest_sha256=None,
                                 deadline, selection=None):
    """Implement the existing API after its original argument/output guards."""
    from .hia_program import HIAProgramRejected
    from .object_symbols import inspect_object_symbols
    destination = _path(destination)
    complete = selection is not None
    if complete:
        from .hia_public_selfhost_native import NativePublicOwner
        if type(selection) is not NativePublicOwner:
            _reject('one captured complete native public owner is required')
    else:
        selection = NativePublicCompiler(manifest, manifest_sha256)
    _remaining(deadline)
    submitted, expected_core, expected_original = _input_bytes(document)
    packet = selection.packet(submitted, timeout_seconds=_remaining(deadline), deadline=deadline)
    input_capture = packet['capture']
    original, nominal_capture, nominal_profile = packet['canonical'], None, None
    original_sha256 = sha256(original).hexdigest()
    source_admission = None
    if complete:
        native = packet['native_owner']
        if (packet['action'] != 0 or expected_core is not None and packet['canonical'] != expected_core
                or expected_original is not None and (native['origin_profile'] == 0
                    or native['original_bytes'] != len(expected_original)
                    or native['original_sha256'] != sha256(expected_original).hexdigest())):
            raise HIAProgramRejected('structured input and executable core differ', 'E_HIA_CORE')
        original_sha256 = native['original_sha256']
        nominal_profile = native['nominal_profile'] or None
        nominal_capture = {'selection_origin': selection.origin,
            'selection_sha256': selection.manifest_sha256,
            'executable_sha256': selection.value['components']['nominal']['sha256'],
            'compiler_sha256': selection.value['compiler']['sha256'],
            'source_sha256': selection.value['sources'], 'capture': packet['capture'],
            'native_orchestration': True, 'host_semantic_fallback': False}
        if native['origin_profile'] == 5:
            source_admission = {'format': 'explicit-hia-asm', 'input_sha256': original_sha256,
                'canonical_source_sha256': native['source_sha256'],
                'native_profile': native['nominal_profile'], 'capture': nominal_capture,
                'host_semantic_fallback': False}
    elif packet['action'] == 1:
        continuation_profile = packet['profile']
        if expected_original is not None and original != expected_original:
            raise HIAProgramRejected('structured input and executable core differ', 'E_HIA_CORE')
        from .hia_nominal_program_native import lower_nominal, admit_source
        admission = admit_source if continuation_profile == 5 else lower_nominal
        lowered_original, lowered_core, profile, nominal_capture = admission(
            original, timeout_seconds=_remaining(deadline), deadline=deadline)
        if (expected_core is not None and lowered_core != expected_core
                or continuation_profile != 5 and (lowered_original != original or profile != continuation_profile)
                or profile == 0 and lowered_original != lowered_core):
            raise HIAProgramRejected('structured input and executable core differ', 'E_HIA_CORE')
        nominal_profile = profile or None
        if continuation_profile == 5:
            source_admission = {'format': 'explicit-hia-asm', 'input_sha256': sha256(original).hexdigest(),
                'canonical_source_sha256': sha256(lowered_original).hexdigest(),
                'native_profile': profile, 'capture': nominal_capture, 'host_semantic_fallback': False}
        if nominal_capture['compiler_sha256'] != selection.value['compiler']['sha256']:
            raise SelfhostBuildRejected('E_HIA_SELFHOST_NOMINAL',
                'nominal and compiler selections differ: compiler_sha256')
        contract = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
        if nominal_capture['source_sha256'][contract] != selection.value['sources'][contract]:
            raise SelfhostBuildRejected('E_HIA_SELFHOST_NOMINAL', 'nominal and compiler source contracts differ')
        packet = selection.packet(lowered_core, timeout_seconds=_remaining(deadline), deadline=deadline)
        if (packet['action'] != 0 or packet['canonical'] != lowered_core
                or nominal_profile is not None and packet['profile'] != (6, 7, 7, 8)[nominal_profile - 1]):
            raise HIAProgramRejected('complete native nominal Core is not canonical', 'E_HIA_CORE')
    elif expected_original is not None:
        raise HIAProgramRejected('structured input and executable core differ', 'E_HIA_CORE')
    data, exports = packet['object'], packet['exports']
    symbols = inspect_object_symbols(data, 'ELF64', 62)
    if symbols['defined'] != frozenset(exports) or not symbols['undefined'] <= IMPORTS:
        raise SelfhostBuildRejected('E_HIA_SELFHOST_OBJECT', 'native object import/export inventory differs')
    selection.check()
    _remaining(deadline)
    directory = _OutputDirectory(destination.parent)
    try:
        directory.check()
        with tempfile.TemporaryDirectory(prefix='.hia-selfhost-', dir=directory.anchor) as temporary:
            stage = Path(temporary) / 'program.o'
            with stage.open('xb') as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            selection.check()
            directory.check()
            _remaining(deadline)
            captured_destination = directory.anchor / destination.name
            publication = publish_verified(stage, captured_destination, data)
            try:
                selection.check()
                directory.check()
                verify_published(stage, destination, data)
                directory.check()
                _remaining(deadline)
            except BaseException:
                withdraw_own_link(stage, captured_destination)
                raise
    finally:
        directory.close()
    report = {'schema': 'hepta.hia.program.selfhost-native.v1', 'ok': True,
        'status': 'native_emitted_not_executed', 'profile': selection.value['profile'],
        'target': TARGET, 'kind': 'object', 'output': str(destination),
        'input_sha256': original_sha256,
        'core_sha256': sha256(packet['canonical']).hexdigest(),
        'compiler_wire_sha256': sha256(packet['wire']).hexdigest(),
        'compiler_manifest_sha256': selection.manifest_sha256,
        'compiler_executable_sha256': selection.value['executable_sha256'],
        'compiler_source_sha256': selection.value['sources'],
        'compiler_cold_report_sha256': selection.value['cold_report_sha256'],
        'compiler_provenance': {'compiler_sha256': selection.value['compiler']['sha256'],
            'frontend_sha256': selection.value['public_components' if complete else 'components']['frontend']['sha256'],
            'packer_sha256': selection.value['packer_sha256']},
        'artifact_sha256': publication['sha256'], 'artifact_bytes': publication['bytes'],
        'object_sha256': sha256(data).hexdigest(), 'exports': exports,
        'binary_inventory': {name: sorted(values) for name, values in symbols.items()},
        'capture': packet['capture'], 'kernel_executable_seals': packet['kernel_executable_seals'],
        'claims': {'native_representation_and_codegen': True,
            'python_emitter_used': False, 'external_linker_used': False, 'fallback_used': False,
            'compiler_executed': True, 'generated_program_executed': False,
            'hosted_cli_and_publication': True, 'operator_pin_is_correctness_proof': False,
            'whole_native_delivery_qualified': False, 'production_activated': False}}
    if complete:
        report['native_owner'] = packet['native_owner']
        report['claims']['complete_native_continuation_owner'] = True
    if source_admission is not None:
        report['native_input_capture'] = input_capture
        report['source_admission'] = source_admission
    if nominal_profile is not None:
        report['native_input_capture'] = input_capture
        report['nominal_capture'] = nominal_capture
        report['nominal_lowering'] = {
            'input_schema': 'hepta.hia.composite.v' + str(nominal_profile),
            'core_schema': 'hepta.hia.program.v' + str(packet['profile']),
            'semantic_owners': 'selected-complete-HIA', 'host_semantic_fallback': False,
            'primitive_core_reverified': True, 'nominal_public_abi_promoted': False}
    return report


register_loaded_module(__name__)

