"""Explicit complete-ELF packet transport to an admitted native HIA image.

Python snapshots built-in objects, interns byte names and allocates buffers.
The native image validates records, sorts its arena and emits the whole ELF.
Generic object operations remain hosted; no Worker/default selector is added.
"""
from __future__ import annotations

from contextlib import contextmanager
import ctypes
from hashlib import sha256
from pathlib import Path

from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path
from .hia_machine_elf import MachineObjectError
from .hia_machine_object_native import NativeMachineObject
from .hia_native_helpers import check_native_scheduling_scope

SOURCE_NAME = 'examples/hia_bootstrap/object_arena.hepta'
SOURCE = _source_resource_path(SOURCE_NAME)
SCHEMA = 'hepta.hia.object-arena-native.v1'
MAGIC = int.from_bytes(b'HIAELF01', 'little')
MAX_OBJECT_BYTES = 67108864
MAX_PACKET_BYTES = 201326592
MAX64 = (1 << 64) - 1
ABI_REFUSAL = 0xffffffff
CAPACITY_REFUSAL = 0xfffffffd
_ADAPTER_PATH = Path(__file__).resolve()
_ERRORS = {
    0xffffff01: 'unreviewed text section alignment',
    0xffffff02: 'nonempty bounded immutable machine bytes required',
    0xffffff03: 'invalid symbol or relocation inventory',
    0xffffff04: 'invalid function symbol record',
    0xffffff05: 'invalid ELF symbol name',
    0xffffff06: 'duplicate or out-of-range function symbol',
    0xffffff07: 'function symbol ranges overlap',
    0xffffff08: 'only explicit PLT32 call relocations are supported',
    0xffffff09: 'ELF object exceeds byte budget',
    0xffffff0a: 'call relocation does not point to an E8 placeholder',
    0xffffff0b: 'duplicate or overlapping call relocations',
    0xffffff0c: 'ELF symbol inventory exceeds limit',
}


def _word(target, offset, value):
    target[offset:offset + 8] = value.to_bytes(8, 'little')


def _unsigned(value):
    return value if type(value) is int and 0 <= value <= MAX64 else MAX64


def _row(value, expected):
    if type(value) is not dict:
        return None
    copy = value.copy()
    if set(copy) != expected:
        return None
    return copy


def packet(code, symbols, relocations, *, text_alignment=16):
    """Snapshot types without sorting, an ELF layout, or packed output.

    Invalid record shapes/scalars are tagged for native rejection in order.
    Only bounded transport allocation or excess-name refusal may precede
    another error in a multiply-invalid description. Valid inputs retain the
    original public profile and output exactly.
    """
    if type(text_alignment) is not int or text_alignment not in (16, 32, 64):
        raise MachineObjectError(_ERRORS[0xffffff01])
    if type(code) is not bytes or not code or len(code) > MAX_OBJECT_BYTES:
        raise MachineObjectError(_ERRORS[0xffffff02])
    if (type(symbols) is not list or not 1 <= len(symbols) < 65536
            or type(relocations) is not list or len(relocations) > len(code) // 5):
        raise MachineObjectError(_ERRORS[0xffffff03])
    if 96 + len(code) + 40 * (len(symbols) + len(relocations)) > MAX_PACKET_BYTES:
        raise MachineObjectError(_ERRORS[0xffffff09])
    definitions, relocs = tuple(symbols), tuple(relocations)
    names, name_index = [], {}

    def intern(value):
        if type(value) is not str or len(value) > 192:
            return MAX64
        try:
            raw = value.encode('utf-8')
        except UnicodeEncodeError:
            return MAX64
        if len(raw) > 192:
            return MAX64
        index = name_index.get(raw)
        if index is None:
            if len(names) >= 65535:
                raise MachineObjectError(_ERRORS[0xffffff0c])
            index = len(names)
            name_index[raw] = index
            names.append(raw)
        return index

    packed_definitions, packed_relocations = [], []
    for row in definitions:
        row = _row(row, {'name', 'offset', 'size', 'global'})
        if row is None:
            packed_definitions.append((MAX64, 0, 0, 0, 1))
        else:
            packed_definitions.append((intern(row['name']), _unsigned(row['offset']),
                _unsigned(row['size']), int(row['global']) if type(row['global']) is bool else 2, 0))
    for row in relocs:
        row = _row(row, {'offset', 'symbol', 'type', 'addend'})
        if row is None:
            packed_relocations.append((0, MAX64, 0, 0, 1))
        else:
            addend = row['addend']
            signed = addend & MAX64 if type(addend) is int and -(1 << 63) <= addend < (1 << 63) else 0
            packed_relocations.append((_unsigned(row['offset']), intern(row['symbol']),
                _unsigned(row['type']), signed, 0))
    if not names:
        names.append(b'')
    pool_bytes = sum(map(len, names))
    name_bytes = len(names) * 16
    definition_bytes, relocation_bytes = len(definitions) * 40, len(relocs) * 40
    total = 80 + name_bytes + definition_bytes + relocation_bytes + pool_bytes + len(code)
    if total > MAX_PACKET_BYTES:
        raise MachineObjectError(_ERRORS[0xffffff09])
    wire = bytearray(total)
    for at, value in enumerate((MAGIC, total, len(code), len(names), len(definitions),
                                len(relocs), pool_bytes, text_alignment, 0, 0)):
        _word(wire, at * 8, value)
    cursor = 0
    pool_at = 80 + name_bytes + definition_bytes + relocation_bytes
    for index, raw in enumerate(names):
        _word(wire, 80 + index * 16, cursor)
        _word(wire, 88 + index * 16, len(raw))
        wire[pool_at + cursor:pool_at + cursor + len(raw)] = raw
        cursor += len(raw)
    at = 80 + name_bytes
    for records in (packed_definitions, packed_relocations):
        for row in records:
            for value in row:
                _word(wire, at, value)
                at += 8
    wire[pool_at + pool_bytes:] = code
    # Allocation bound only; the native image independently derives offsets.
    output_capacity = min(MAX_OBJECT_BYTES, len(code) + pool_bytes + len(names)
                          + 24 * (len(names) + len(relocs) + 2) + 1024)
    workspace_capacity = 256 + len(names) * 32 + (len(definitions) + len(relocs)) * 8
    return bytes(wire), output_capacity, workspace_capacity


class NativeObjectArena(NativeHiaJsonImage):
    def emit(self, code, symbols, relocations, *, text_alignment=16):
        check_native_scheduling_scope()
        wire, output_size, workspace_size = packet(code, symbols, relocations,
                                                   text_alignment=text_alignment)
        source = ctypes.create_string_buffer(wire, len(wire))
        output = ctypes.create_string_buffer(b'\xa5' * (output_size + 32), output_size + 32)
        workspace = ctypes.create_string_buffer(b'\x5a' * (workspace_size + 32), workspace_size + 32)
        out = ctypes.addressof(output) + 16
        work = ctypes.addressof(workspace) + 16
        status = self._entry(source, len(wire), out, output_size, work, workspace_size)
        if (source.raw != wire
                or ctypes.string_at(out - 16, 16) != b'\xa5' * 16
                or ctypes.string_at(out + output_size, 16) != b'\xa5' * 16
                or ctypes.string_at(work - 16, 16) != b'\x5a' * 16
                or ctypes.string_at(work + workspace_size, 16) != b'\x5a' * 16):
            raise RuntimeError('native ELF arena changed an input or crossed a private extent')
        if status in _ERRORS or status in (ABI_REFUSAL, CAPACITY_REFUSAL):
            if ctypes.string_at(out, output_size) != b'\xa5' * output_size:
                raise RuntimeError('native ELF arena wrote output before refusing its input')
            if status in _ERRORS:
                raise MachineObjectError(_ERRORS[status])
            raise RuntimeError('native ELF arena refused its canonical packet or capacity')
        if not 64 <= status <= output_size:
            raise RuntimeError('native ELF arena returned an invalid output extent')
        if ctypes.string_at(out + status, output_size - status) != b'\xa5' * (output_size - status):
            raise RuntimeError('native ELF arena changed the unused output tail')
        return ctypes.string_at(out, status)


def installed_object_arena(manifest, manifest_sha256):
    check_native_scheduling_scope()
    if (type(manifest_sha256) is not str or len(manifest_sha256) != 64
            or any(character not in '0123456789abcdef' for character in manifest_sha256)):
        raise ValueError('explicit native ELF arena manifest digest required')
    path = Path(manifest).resolve(strict=True)
    with path.open('rb') as stream:
        raw = stream.read(16385)
    if len(raw) > 16384 or sha256(raw).hexdigest() != manifest_sha256:
        raise ValueError('native ELF arena manifest identity differs')
    image = _installed_json_image(path, SOURCE, SCHEMA, NativeObjectArena)
    with path.open('rb') as stream:
        after = stream.read(16385)
    if image.admitted_manifest_sha256 != manifest_sha256 or after != raw:
        raise ValueError('native ELF arena manifest identity differs')
    return image


class _ArenaMachineObject(NativeMachineObject):
    def __init__(self, base, manifest, pin, image):
        loaded = base._admitted_bundle
        super().__init__(loaded.images[1:], loaded.images[0], loaded.abi, base.namespace)
        self._admitted_bundle = loaded
        self._arena_manifest = str(Path(manifest).resolve(strict=True))
        self._arena_pin = pin
        self._arena_image = image
        self._arena_adapter_sha256 = sha256(_ADAPTER_PATH.read_bytes()).hexdigest()

    def _canonical_namespace(self):
        if (self.namespace.get('MachineObjectError') is not MachineObjectError
                or type(self.namespace.get('MAX_OBJECT_BYTES')) is not int
                or self.namespace['MAX_OBJECT_BYTES'] != MAX_OBJECT_BYTES
                or type(self.namespace.get('MAX_SYMBOLS')) is not int
                or self.namespace['MAX_SYMBOLS'] != 65536):
            raise ValueError('native ELF arena requires the original error and limit namespace')

    def invoke(self, name, arguments):
        if name != 'write_elf_object':
            return super().invoke(name, arguments)
        check_native_scheduling_scope(self, host_scheduler=True)
        if type(arguments) is not tuple or len(arguments) != 4:
            raise RuntimeError('native ELF arena requires the original four-argument writer entry')
        self._native_object_arena_identity()
        try:
            return self._arena_image.emit(*arguments[:3], text_alignment=arguments[3])
        finally:
            self._native_object_arena_identity()

    def _native_object_arena_identity(self):
        check_native_scheduling_scope(self)
        self._canonical_namespace()
        image = self._arena_image
        with Path(self._arena_manifest).open('rb') as stream:
            manifest_raw = stream.read(16385)
        if len(manifest_raw) > 16384 or sha256(manifest_raw).hexdigest() != self._arena_pin:
            raise ValueError('native ELF arena manifest identity differs')
        if sha256(SOURCE.read_bytes()).hexdigest() != image.admitted_source_sha256:
            raise ValueError('native ELF arena source identity mismatch')
        if sha256(_ADAPTER_PATH.read_bytes()).hexdigest() != self._arena_adapter_sha256:
            raise ValueError('native ELF arena transport source changed')
        return ('\0'.join(('native-object-arena-v1', self._arena_pin,
            image.admitted_source_sha256, image.image_sha256,
            self._arena_adapter_sha256))).encode('ascii')


@contextmanager
def native_object_arena_scope(object_manifest, arena_manifest, arena_manifest_sha256, namespace):
    """Explicit standalone complete-writer choice, with no default registration."""
    from .hia_machine_object_selection import installed_machine_object, _OWNER
    check_native_scheduling_scope()
    base = installed_machine_object(object_manifest, namespace)
    if type(base) is not NativeMachineObject:
        raise ValueError('native ELF arena requires the original admitted object family')
    image = installed_object_arena(arena_manifest, arena_manifest_sha256)
    owner = _ArenaMachineObject(base, arena_manifest, arena_manifest_sha256, image)
    owner._native_object_arena_identity()
    token = _OWNER.set(owner)
    try:
        yield owner
    finally:
        _OWNER.reset(token)
        owner._native_object_arena_identity()
