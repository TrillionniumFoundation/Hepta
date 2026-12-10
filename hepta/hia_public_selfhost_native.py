"""Mechanical custody of the complete HIA public compiler product.

The selected ELF owns raw source admission, D/E continuations, diagnostics,
Core equality and code generation. This module admits immutable release bytes,
owns the one native process tree, and decodes its finite result envelope.
"""
from __future__ import annotations

import base64
import csv
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import selectors
import struct
import subprocess
import tempfile
import time

from .hia_nominal_program_native import SOURCE_FILES as NOMINAL_SOURCES

SCHEMA = 'hepta.hia.public-selfhost-native-product.v1'
PROFILE = 'hepta.hia.program.selfhost-complete-elf-linux-x86_64.v1'
PRODUCT = 'hia-public-selfhost-native'
PRODUCT_MANIFEST = PRODUCT + '.json'
TARGET = 'x86_64-unknown-linux-gnu'
OWNER = 'examples/hia_bootstrap/core_public_selfhost_owner.hepta'
PACKER = 'examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta'
ADAPTER = 'tools/hia_public_selfhost_owner.S'
RECIPE = 'examples/hia_bootstrap/release_stage_public_selfhost.hiastd'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PUBLIC_METADATA = 'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json'
PUBLIC_PACKER = 'examples/hia_bootstrap/core_public_release_packer.hepta'
PUBLIC_SOURCES = ('examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/core_admission.hepta',
    'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'examples/hia_bootstrap/core_public_json_cli_packer.hepta', PUBLIC_METADATA)
SOURCE_FILES = tuple(sorted({*NOMINAL_SOURCES, *PUBLIC_SOURCES, OWNER, PACKER,
    ADAPTER, RECIPE, AUTHORITY, PUBLIC_PACKER, 'examples/hia_bootstrap/source_native_filter_pack.hepta',
    'examples/hia_bootstrap/native_controller_filter_packer.hepta'}))
PACKAGE_RESOURCES = (
    'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
    'docs/HIA_PUBLIC_SELFHOST_CONTAINER.json',
    'examples/hia_bootstrap/core_public_json_cli_packer.hepta',
    'examples/hia_bootstrap/core_public_json_frontend.hepta',
    'examples/hia_bootstrap/core_public_release_packer.hepta',
    'examples/hia_bootstrap/core_public_selfhost_owner.hepta',
    'examples/hia_bootstrap/core_public_selfhost_owner_packer.hepta',
    'examples/hia_bootstrap/native_controller_filter_packer.hepta',
    'examples/hia_bootstrap/release_stage_public_selfhost.hiastd',
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/source_native_filter_pack.hepta',
    'tools/hia_public_selfhost_owner.S',
)
MAX_EXECUTABLE_BYTES = 8 << 20
WIRE_LIMIT = 8 << 20
IMAGE_LIMIT = 1 << 20
FRAME_LIMIT = 96 + 2 * WIRE_LIMIT + IMAGE_LIMIT
TRAILER_BYTES = 224
TRAILER_MAGIC = int.from_bytes(b'HIAPOWN1', 'little')


def _reject(message):
    from .hia_program_selfhost import SelfhostBuildRejected
    raise SelfhostBuildRejected('E_HIA_SELFHOST_NATIVE_OWNER', message)


def _elf_header(size):
    return (b'\x7fELF\x02\x01\x01' + bytes(9)
        + struct.pack('<HHIQQQIHHHHHH', 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        + struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
        + struct.pack('<IIQQQQQQ', 0x6474e551, 6, 0, 0, 0, 0, 0, 16))


def _binding(packer, source):
    """Decode one final constant record; no HIA or user program parser runs."""
    marker = b'\nfn adapter_binding() -> () effects() entry(entry)\nblock entry()\n'
    if packer.count(b'fn adapter_binding(') != 1 or packer.count(marker) != 1:
        _reject('one canonical owner transport binding is required')
    declaration = packer.split(marker, 1)[1]
    suffix = b'  ret()\nend\n'
    if not declaration.endswith(suffix):
        _reject('owner transport binding is not the final canonical declaration')
    rows = declaration[:-len(suffix)].splitlines(keepends=True)
    if len(rows) != 15:
        _reject('owner transport binding requires fifteen exact constant words')
    words = []
    for index, row in enumerate(rows):
        prefix = b'  word' + str(index).encode('ascii') + b':u64 = const() {"value":'
        if not row.startswith(prefix) or not row.endswith(b'}\n'):
            _reject('owner transport binding word differs')
        digits = row[len(prefix):-2]
        if (not 1 <= len(digits) <= 20 or not all(48 <= c <= 57 for c in digits)
                or len(digits) > 1 and digits[0] == 48 or int(digits) >= 1 << 64):
            _reject('owner transport binding word exceeds its canonical u64')
        words.append(int(digits))
    source_hash, adapter_hash, size, *holes = struct.unpack('<32s32s7Q', struct.pack('<15Q', *words))
    if (source_hash != sha256(source).digest() or not 0 < size < 65536 - 176
            or len(set(holes)) != 6 or any(not 0 < hole <= size - 4 for hole in holes)):
        _reject('owner fixed transport source binding differs')
    return adapter_hash, size, holes


def inspect_placement(raw, value, sources):
    from .hia_program_selfhost import _decode, _digest
    from .hia_nominal_program_native import _inspect_executable
    from .hia_public_program_selfhost import ROLES

    digest, adapter_size, holes = _binding(sources[PACKER], sources[ADAPTER])
    if raw[:176] != _elf_header(len(raw)):
        _reject('complete owner must use its closed static RX ELF and NX stack')
    components = value['components']
    if type(components) is not dict or set(components) != {'owner', 'public', 'nominal'}:
        _reject('complete owner requires all three embedded products')
    parts, offsets, at = {}, {}, 176 + adapter_size
    for role, limit in (('owner', IMAGE_LIMIT), ('public', 2 << 20), ('nominal', MAX_EXECUTABLE_BYTES)):
        row = components[role]
        if (type(row) is not dict or set(row) != {'bytes', 'sha256'}
                or type(row['bytes']) is not int or not (1 if role == 'owner' else 177) <= row['bytes'] <= limit
                or not _digest(row['sha256'])):
            _reject('invalid complete owner role: ' + role)
        offsets[role] = at
        parts[role] = raw[at:at + row['bytes']]
        if len(parts[role]) != row['bytes'] or sha256(parts[role]).hexdigest() != row['sha256']:
            _reject('complete owner embedded bytes differ: ' + role)
        at += row['bytes']
    expected_binding = bytes.fromhex(value['compiler']['sha256']) + bytes.fromhex(value['source_contract_sha256'])
    if at + 128 != len(raw) or raw[at:] != expected_binding * 2:
        _reject('D/E compiler and contract bindings differ')
    adapter = bytearray(raw[176:176 + adapter_size])
    values = (offsets['owner'], offsets['public'], len(parts['public']),
        offsets['nominal'], len(parts['nominal']), at)
    prefixes = (b'\xe8', b'\x48\x8d\x35', b'\xba', b'\x48\x8d\x35', b'\xba', b'\x48\x8d\x35')
    for index, (hole, prefix, target) in enumerate(zip(holes, prefixes, values, strict=True)):
        expected = target if index in (2, 4) else target - 176 - hole - 4
        if hole < len(prefix) or adapter[hole - len(prefix):hole + 4] != prefix + struct.pack('<I', expected):
            _reject('owner fixed child or policy displacement differs')
        adapter[hole:hole + 4] = bytes(4)
    if sha256(adapter).digest() != digest:
        _reject('actual owner transport differs from its complete source binding')
    _inspect_executable(parts['nominal'])
    metadata = _decode(sources[PUBLIC_METADATA])
    if (type(metadata) is not dict or metadata.get('schema') != 'hepta.hia.public-selfhost-container-author.v1'
            or metadata.get('roles') != list(ROLES) or metadata.get('component_image_limit') != IMAGE_LIMIT
            or metadata.get('container_limit') != 2 << 20
            or metadata.get('packer_source_sha256') != sha256(sources[PUBLIC_SOURCES[3]]).hexdigest()):
        _reject('complete owner low-level D source declaration differs')
    try:
        prefix = bytearray.fromhex(metadata['prefix_hex'])
        calls = metadata['calls']
    except (KeyError, TypeError, ValueError) as error:
        _reject('invalid low-level public transport declaration: ' + str(error))
    subcomponents = value['public_components']
    if (type(subcomponents) is not dict or set(subcomponents) != set(ROLES)
            or subcomponents['compiler'] != value['compiler']
            or prefix[:176] != _elf_header(0) or not 176 < len(prefix) < 4096
            or type(calls) is not list or len(calls) != 4
            or [row.get('role') for row in calls] != ['frontend', 'admission', 'frontend', 'compiler']):
        _reject('complete owner original D layout differs')
    at, suboffsets = len(prefix), {}
    for role in ROLES:
        row = subcomponents[role]
        if (type(row) is not dict or set(row) != {'bytes', 'sha256'}
                or type(row['bytes']) is not int or not 0 < row['bytes'] <= IMAGE_LIMIT
                or not _digest(row['sha256'])):
            _reject('invalid original D image extent or identity')
        suboffsets[role] = at
        if sha256(parts['public'][at:at + row['bytes']]).hexdigest() != row['sha256']:
            _reject('actual original D image differs: ' + role)
        at += row['bytes']
    if at != len(parts['public']):
        _reject('original D image inventory is incomplete')
    struct.pack_into('<2Q', prefix, 96, at, at)
    seen = set()
    for row in calls:
        hole = row.get('offset')
        if (set(row) != {'offset', 'role'} or type(hole) is not int or hole in seen
                or not 176 < hole <= len(prefix) - 4 or prefix[hole - 1:hole + 4] != b'\xe8' + bytes(4)):
            _reject('original D fixed native call differs')
        seen.add(hole)
        struct.pack_into('<I', prefix, hole, suboffsets[row['role']] - hole - 4)
    if parts['public'][:len(prefix)] != prefix:
        _reject('original D complete transport differs')
    return {'adapter_bytes': adapter_size, 'adapter_sha256': digest.hex(),
        'owner_bytes': len(parts['owner']), 'public_bytes': len(parts['public']),
        'nominal_bytes': len(parts['nominal']), 'executable_bytes': len(raw),
        'compiler_contract_equal': True, 'external_runtime_loader': False}


class NativePublicOwner:
    def __init__(self, manifest, expected_sha256):
        from .hia_json_preflight_native import _source_resource_path
        from .hia_program_selfhost import _decode, _digest, _read
        if not _digest(expected_sha256):
            _reject('exact complete public manifest SHA256 required')
        self.snapshots = []
        def capture(path, limit):
            value = _read(path, limit)
            self.snapshots.append((value, limit, _read))
            return value
        selected = capture(manifest, 32768)
        if sha256(selected.raw).hexdigest() != expected_sha256:
            _reject('complete public manifest differs from its pin')
        value = _decode(selected.raw)
        fields = {'schema', 'profile', 'target', 'executable_path', 'executable_bytes', 'executable_sha256',
            'compiler', 'components', 'public_components', 'sources', 'packer_sha256',
            'cold_report_sha256', 'source_authority_sha256', 'source_contract_sha256'}
        if (type(value) is not dict or set(value) != fields or value['schema'] != SCHEMA
                or value['profile'] != PROFILE or value['target'] != TARGET
                or value['executable_path'] != PRODUCT
                or type(value['executable_bytes']) is not int or not 176 < value['executable_bytes'] <= MAX_EXECUTABLE_BYTES
                or any(not _digest(value[name]) for name in ('executable_sha256', 'packer_sha256',
                    'source_authority_sha256', 'source_contract_sha256'))
                or value['cold_report_sha256'] is not None and not _digest(value['cold_report_sha256'])
                or type(value['compiler']) is not dict or set(value['compiler']) != {'bytes', 'sha256'}
                or type(value['compiler']['bytes']) is not int or not 0 < value['compiler']['bytes'] <= IMAGE_LIMIT
                or not _digest(value['compiler']['sha256'])
                or type(value['sources']) is not dict or set(value['sources']) != set(SOURCE_FILES)):
            _reject('unsupported complete native public product contract')
        sources = {}
        for name in SOURCE_FILES:
            item = capture(_source_resource_path(name), 4 << 20)
            if not _digest(value['sources'][name]) or sha256(item.raw).hexdigest() != value['sources'][name]:
                _reject('complete public source differs: ' + name)
            sources[name] = item.raw
        if value['sources'][CONTRACT] != value['source_contract_sha256'] or value['sources'][AUTHORITY] != value['source_authority_sha256']:
            _reject('complete public source authority or contract differs')
        binary = capture(selected.path.parent / PRODUCT, MAX_EXECUTABLE_BYTES)
        if len(binary.raw) != value['executable_bytes'] or sha256(binary.raw).hexdigest() != value['executable_sha256']:
            _reject('complete public executable differs from its selected bytes')
        self.placement = inspect_placement(binary.raw, value, sources)
        self.value, self.executable = value, binary.raw
        self.manifest_sha256 = expected_sha256
        self._metadata = json.dumps(value, sort_keys=True, separators=(',', ':'))
        self.origin = 'operator-pinned-complete-native-public-product'
        self.check()

    @classmethod
    def package(cls):
        from . import hia_native_helpers as helpers
        from .hia_default_native import _capture_package
        from .hia_program_selfhost import _read, _decode, _digest
        helpers._check_scope_owner()
        if helpers._ACTIVE is not None or helpers._SCOPE_OWNER is not None or helpers._selectors():
            _reject('an active native request bundle must explicitly own its public compiler')
        captured = _capture_package()
        if captured is None:
            _reject('matching-source native public compiler package is not installed')
        directory, pin, snapshots = captured
        records = [item for item, _ in snapshots if item.path.name == 'RECORD']
        if len(records) != 1 or len(pin) < 9:
            _reject('installed public compiler lacks its complete wheel inventory')
        record = records[0]
        rows = {}
        for row in csv.reader(io.StringIO(record.raw.decode('utf-8'))):
            if len(row) != 3:
                _reject('invalid installed public compiler inventory')
            if Path(row[0]).name in (PRODUCT, PRODUCT_MANIFEST):
                if Path(row[0]).name in rows:
                    _reject('ambiguous installed public compiler product')
                rows[Path(row[0]).name] = row
        if set(rows) != {PRODUCT, PRODUCT_MANIFEST}:
            _reject('installed release lacks the complete public owner and manifest')
        selected = {}
        for name, (member, expected, extent) in rows.items():
            path = Path(member)
            if (path.is_absolute() or '\0' in member or '\\' in member
                    or any(part not in ('..', 'bin', name) for part in path.parts)):
                _reject('invalid installed public product location')
            candidates = (directory.parent / 'bin' / name,
                Path(os.path.abspath(record.path.parent.parent / path)))
            for candidate in dict.fromkeys(candidates):
                try:
                    found = _read(candidate, MAX_EXECUTABLE_BYTES if name == PRODUCT else 32768)
                except FileNotFoundError:
                    continue
                encoded = 'sha256=' + base64.urlsafe_b64encode(sha256(found.raw).digest()).rstrip(b'=').decode('ascii')
                if expected != encoded or extent != str(len(found.raw)):
                    _reject('installed public product differs from wheel RECORD')
                selected[name] = found
                break
            if name not in selected:
                _reject('installed public product is absent')
        if selected[PRODUCT].path.parent != selected[PRODUCT_MANIFEST].path.parent:
            _reject('installed public products do not share their captured directory')
        selection = cls(selected[PRODUCT_MANIFEST].path, sha256(selected[PRODUCT_MANIFEST].raw).hexdigest())
        from .hia_json_preflight_native import _source_resource_path
        contract = _decode(_read(_source_resource_path(CONTRACT), 4 << 20).raw)
        identities = (contract.get('source_identity', {}).get('files')
                      if type(contract) is dict else None)
        if (type(identities) is not dict or any(identities.get(name) != digest
                for name, digest in selection.value['sources'].items() if name != CONTRACT)):
            _reject('installed complete public source differs from the full source contract')
        cold = _read(directory / '_data/native/default/full_cost/cold-report.json', 4 << 20)
        evidence = _decode(cold.raw)
        generations = evidence.get('generation_sha256') if type(evidence) is dict else None
        if (sha256(cold.raw).hexdigest() != pin[5] or selection.value['cold_report_sha256'] != pin[5]
                or type(generations) is not list or len(generations) != 3
                or any(not _digest(value) for value in generations) or len(set(generations)) != 1
                or generations[-1] != selection.value['compiler']['sha256']
                or evidence.get('profile') != contract.get('profile')
                or evidence.get('status') != 'COLD_SELFHOST_REPLAY_PASS'):
            _reject('installed complete public owner lacks the package fixed-point compiler binding')
        selection.snapshots.extend((item, limit, helpers._read) for item, limit in snapshots)
        selection.snapshots.append((cold, 4 << 20, _read))
        selection.origin = 'matching-source-wheel-record-complete-native-public-owner'
        selection.check()
        return selection

    def check(self):
        if json.dumps(self.value, sort_keys=True, separators=(',', ':')) != self._metadata:
            _reject('complete public product metadata changed')
        for before, limit, reader in self.snapshots:
            if reader(before.path, limit) != before:
                _reject('complete public product or source changed')

    def packet(self, wire, *, timeout_seconds=30, deadline=None):
        from .hia_public_program_selfhost import _budget, _remaining
        limit = _budget(timeout_seconds)
        if deadline is not None:
            if type(deadline) not in (int, float) or not math.isfinite(deadline):
                _reject('finite parent deadline is required')
            limit = min(limit, deadline)
        if type(wire) is not bytes or len(wire) > WIRE_LIMIT:
            _reject('immutable source bytes within 8 MiB required')
        self.check()
        _remaining(limit)
        raw, capture = _run_complete(self, wire, limit)
        _remaining(limit)
        result = decode_complete_packet(raw, capture)
        metadata = result['native_owner']
        if (metadata['raw_bytes'] != len(wire) or metadata['raw_sha256'] != sha256(wire).hexdigest()
                or metadata['compiler_sha256'] != self.value['compiler']['sha256']
                or metadata['contract_sha256'] != self.value['source_contract_sha256']):
            _reject('complete owner returned different source, compiler or contract identity')
        result.update(capture=capture, kernel_executable_seals=capture['executable_seals'])
        return result


def decode_complete_packet(raw, capture):
    from .hia_public_program_selfhost import FRAME_MAGIC, decode_packet
    from .hia_program import HIAProgramRejected
    if type(raw) is not bytes or not 96 <= len(raw) <= FRAME_LIMIT + TRAILER_BYTES:
        _reject('complete public frame exceeds its bounded envelope')
    header = struct.unpack_from('<12Q', raw)
    if header[:2] != (FRAME_MAGIC, 1):
        _reject('complete public frame header differs')
    action, profile, canonical, wire, image, exports, names, kind, code, message = header[2:]
    if action == 2:
        if kind in (6, 7):
            if (capture['returncode'] != 2 or any((canonical, wire, image, exports, names))
                    or not 1 <= profile <= 5 or not 0 < message <= 16384 or len(raw) != 96 + message):
                _reject('complete source diagnostic extent differs')
            try:
                detail = raw[96:].decode('utf-8')
            except UnicodeError:
                _reject('complete source diagnostic is not UTF-8')
            if kind == 6 and code == 2:
                error_code, separator, detail = detail.partition(': ')
                if (not separator or not error_code.startswith('E_HIA_') or not 6 < len(error_code) <= 64
                        or any(c not in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_' for c in error_code)):
                    _reject('complete native semantic diagnostic code differs')
            elif kind == 7 and profile == 5 and code in (2, 3):
                error_code = 'E_HIA_ASSEMBLY' if code == 2 else 'E_HIA_ASSEMBLY_LIMIT'
            else:
                _reject('complete native diagnostic status differs')
            error = HIAProgramRejected(detail, error_code)
            error.capture = {**capture, 'native_phase': profile, 'native_error_kind': kind, 'native_error_code': code}
            raise error
        return decode_packet(raw, capture)
    if action != 0 or canonical > WIRE_LIMIT or wire > WIRE_LIMIT or image > IMAGE_LIMIT:
        _reject('complete public owner left an unresolved continuation')
    end = 96 + canonical + wire + image
    if len(raw) != end + TRAILER_BYTES:
        _reject('complete public owner omitted its exact terminal identity')
    result = decode_packet(raw[:end], capture)
    trailer = raw[end:]
    magic, version, origin, nominal, raw_size, original_size, source_size, reserved = struct.unpack_from('<8Q', trailer)
    if (magic != TRAILER_MAGIC or version != 1 or reserved or origin > 5 or nominal > 4
            or not 0 < raw_size <= WIRE_LIMIT or not 0 < original_size <= WIRE_LIMIT or not 0 < source_size <= WIRE_LIMIT
            or origin == 0 and nominal != 0 or origin in (1, 2, 3, 4) and nominal != origin
            or nominal and profile != (6, 7, 7, 8)[nominal - 1]):
        _reject('complete public owner identity or nominal profile differs')
    metadata = dict(origin_profile=origin, nominal_profile=nominal, raw_bytes=raw_size,
        original_bytes=original_size, source_bytes=source_size,
        raw_sha256=trailer[64:96].hex(), original_sha256=trailer[96:128].hex(),
        source_sha256=trailer[128:160].hex(), compiler_sha256=trailer[160:192].hex(),
        contract_sha256=trailer[192:224].hex(), host_semantic_fallback=False)
    core_hash = sha256(result['canonical']).hexdigest()
    if (nominal == 0 and (source_size != canonical or metadata['source_sha256'] != core_hash)
            or origin == 0 and (original_size != canonical or metadata['original_sha256'] != core_hash)):
        _reject('complete primitive canonical source identity differs')
    result['native_owner'] = metadata
    return result


def _run_complete(selection, raw, deadline):
    """Mechanical byte transport with retained ownership of all descendants."""
    from .hia_program_selfhost import _sealed_executable, SelfhostBuildRejected
    from .hia_typed_program_worker_runner import _Descendants, _sealed_input, _identity
    owner = process = None
    executable_fd = input_fd = None
    captured = {'stdout': bytearray(), 'stderr': bytearray()}
    started, error, terminal_errors = time.monotonic(), None, []
    report = {'schema': 'hepta.hia.public-native-owner-execution.v1',
        'input_sha256': sha256(raw).hexdigest(), 'executable_sha256': sha256(selection.executable).hexdigest(),
        'native_child_deadline_seconds': 30, 'host_semantic_fallback': False}
    try:
        owner = _Descendants()
        owner.check_interrupted()
        executable_fd, seals = _sealed_executable(selection.executable)
        input_fd = _sealed_input(raw)
        report['executable_seals'] = report['input_seals'] = seals
        path = '/proc/self/fd/' + str(executable_fd)
        process = subprocess.Popen([path], executable=path, stdin=input_fd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, cwd='/',
            env={'PATH': '', 'LANG': 'C'}, pass_fds=(executable_fd,),
            close_fds=True, start_new_session=True)
        report['leader'] = _identity(process.pid)
        with selectors.DefaultSelector() as streams:
            for name, stream in (('stdout', process.stdout), ('stderr', process.stderr)):
                os.set_blocking(stream.fileno(), False)
                streams.register(stream, selectors.EVENT_READ, name)
            while True:
                owner.check_interrupted()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise SelfhostBuildRejected('E_HIA_SELFHOST_TIMEOUT', 'native public build exhausted its original deadline')
                terminal = process.poll()
                if terminal is not None and not streams.get_map():
                    report['returncode'] = terminal
                    break
                for key, _event in streams.select(min(0.02, remaining)):
                    stream, name = key.fileobj, key.data
                    bound = FRAME_LIMIT + TRAILER_BYTES if name == 'stdout' else 65536
                    try:
                        chunk = os.read(stream.fileno(), min(65536, bound + 1 - len(captured[name])))
                    except BlockingIOError:
                        continue
                    if not chunk:
                        streams.unregister(stream)
                        stream.close()
                    else:
                        captured[name].extend(chunk)
                        if len(captured[name]) > bound:
                            _reject('native public stream exceeded its exact bound')
        if report['returncode'] not in (0, 2) or captured['stderr']:
            _reject('native public transport did not return a complete semantic packet')
    except BaseException as caught:
        error = caught
    finally:
        report['process_owner'] = owner.finish(process) if owner is not None else {'complete': False}
        if process is not None:
            report['returncode'] = process.returncode
            for stream in (process.stdout, process.stderr):
                if stream is not None:
                    stream.close()
        for fd in (input_fd, executable_fd):
            if fd is not None:
                os.close(fd)
        try:
            selection.check()
        except BaseException as caught:
            terminal_errors.append(type(caught).__name__ + ': ' + str(caught))
        report['wall_seconds'] = time.monotonic() - started
        report['terminal_errors'] = terminal_errors
        for name, data in captured.items():
            report[name] = {'bytes': len(data), 'sha256': sha256(data).hexdigest()}
    closure = report['process_owner']
    clean = (closure.get('complete') is True and closure.get('observed_echild') is True
        and closure.get('settings_restored') is True and not closure.get('errors')
        and not closure.get('live_children_killed') and not closure.get('interrupted_signals'))
    if error is not None or terminal_errors or not clean:
        if error is None:
            error = SelfhostBuildRejected('E_HIA_SELFHOST_NATIVE_OWNER', 'native public process custody did not close')
        error.capture = report
        raise error
    return bytes(captured['stdout']), report


def complete_profile_selected(manifest):
    from .hia_program_selfhost import _read, _decode
    try:
        value = _decode(_read(manifest, 32768).raw)
    except (OSError, ValueError, TypeError, UnicodeError):
        return False
    return type(value) is dict and value.get('schema') == SCHEMA


from .hia_loaded_source import register_loaded_module
register_loaded_module(__name__)
