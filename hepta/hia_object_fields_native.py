"""Explicit native fixed-field transport for the existing HIA ELF owner.

Only four ELF record layouts are admitted. Python transports exact scalar
words; the HIA image validates the frame and emits every output field byte.
This does not make sorting, containers, arbitrary CALLs or the 18-operation
object continuation ABI native. No environment/default or Worker selector is
added. A caller must supply both existing object and new field manifests.
"""
from __future__ import annotations

from contextlib import contextmanager
import ctypes
from hashlib import sha256
from pathlib import Path
import struct
from types import BuiltinFunctionType, MappingProxyType

from .hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image, _source_resource_path
from .hia_machine_object_native import NativeMachineObject
from .hia_native_helpers import check_native_scheduling_scope

SOURCE_NAME = 'examples/hia_bootstrap/object_fields.hepta'
SOURCE = _source_resource_path(SOURCE_NAME)
SCHEMA = 'hepta.hia.object-fields-native.v1'
MAGIC = int.from_bytes(b'HIAFLD01', 'little')
FRAME_BYTES = 160
ABI_REFUSAL = 0xffffffff
CAPACITY_REFUSAL = 0xfffffffd
_HOST_PACK = struct.pack
_ADAPTER_PATH = Path(__file__).resolve()

# code, numeric widths, signed numeric indexes, byte prefix length, result size
FORMATS = MappingProxyType({
    '<IBBHQQ': (1, (4, 1, 1, 2, 8, 8), (), 0, 24),
    '<QQq': (2, (8, 8, 8), (2,), 0, 24),
    '<IIQQQQIIQQ': (3, (4, 4, 8, 8, 8, 8, 4, 4, 8, 8), (), 0, 64),
    '<16sHHIQQQIHHHHHH': (4, (2, 2, 4, 8, 8, 8, 4, 2, 2, 2, 2, 2, 2), (), 16, 64),
})


def _word(target, offset, value):
    target[offset:offset + 8] = value.to_bytes(8, 'little')


def frame(format_string, values):
    """Mechanical exact-type boxing; never emits a packed ELF record."""
    if type(format_string) is not str or format_string not in FORMATS or type(values) is not tuple:
        raise ValueError('outside the four fixed native ELF field layouts')
    mode, widths, signed, prefix, _ = FORMATS[format_string]
    if len(values) != len(widths) + bool(prefix):
        raise ValueError('native ELF field argument count differs')
    wire = bytearray(FRAME_BYTES)
    for offset, value in ((0, MAGIC), (8, mode), (16, len(widths)), (24, prefix)):
        _word(wire, offset, value)
    if prefix:
        if type(values[0]) is not bytes or len(values[0]) != prefix:
            raise ValueError('native ELF identity requires exactly sixteen immutable bytes')
        wire[32:48] = values[0]
        values = values[1:]
    for index, (value, width) in enumerate(zip(values, widths)):
        if type(value) is not int:
            raise ValueError('native ELF fields require exact integers')
        if index in signed:
            if not -(1 << 63) <= value < (1 << 63):
                raise ValueError('native ELF signed field is out of range')
            value &= (1 << 64) - 1
        elif not 0 <= value < (1 << (8 * width)):
            raise ValueError('native ELF unsigned field is out of range')
        _word(wire, 48 + index * 8, value)
    return bytes(wire)


class NativeObjectFields(NativeHiaJsonImage):
    def pack(self, format_string, *values):
        check_native_scheduling_scope()
        wire = frame(format_string, values)
        output_size = FORMATS[format_string][4]
        source = ctypes.create_string_buffer(wire, FRAME_BYTES)
        output = ctypes.create_string_buffer(64)
        workspace = ctypes.create_string_buffer(8)
        status = self._entry(source, FRAME_BYTES, output, 64, workspace, 8)
        if status != output_size:
            raise RuntimeError('native ELF field image refused the exact admitted frame')
        if source.raw != wire or workspace.raw != b'\0' * 8 or any(output.raw[output_size:]):
            raise RuntimeError('native ELF field image changed a read-only or unused extent')
        return output.raw[:output_size]


def installed_object_fields(manifest, manifest_sha256):
    check_native_scheduling_scope()
    if (type(manifest_sha256) is not str or len(manifest_sha256) != 64
            or any(character not in '0123456789abcdef' for character in manifest_sha256)):
        raise ValueError('explicit native ELF field manifest digest required')
    path = Path(manifest).resolve(strict=True)
    with path.open('rb') as stream:
        raw = stream.read(16385)
    if len(raw) > 16384 or sha256(raw).hexdigest() != manifest_sha256:
        raise ValueError('native ELF field manifest identity differs')
    image = _installed_json_image(path, SOURCE, SCHEMA, NativeObjectFields)
    with path.open('rb') as stream:
        after = stream.read(16385)
    if image.admitted_manifest_sha256 != manifest_sha256 or after != raw:
        raise ValueError('native ELF field manifest identity differs')
    return image


class _StructFields:
    __slots__ = ('image',)

    def __init__(self, image):
        self.image = image

    def pack(self, format_string, *values):
        return self.image.pack(format_string, *values)


class _FieldsMachineObject(NativeMachineObject):
    def __init__(self, base, manifest, pin, image):
        loaded = base._admitted_bundle
        super().__init__(loaded.images[1:], loaded.images[0], loaded.abi, base.namespace)
        self._admitted_bundle = loaded
        self._fields_manifest = str(Path(manifest).resolve(strict=True))
        self._fields_pin = pin
        self._fields_image = image
        self._fields_transport = _StructFields(image)
        self._fields_adapter_sha256 = sha256(_ADAPTER_PATH.read_bytes()).hexdigest()

    def _canonical_namespace(self):
        if (self.namespace.get('struct') is not struct or struct.pack is not _HOST_PACK
                or type(_HOST_PACK) is not BuiltinFunctionType
                or _HOST_PACK.__module__ != '_struct' or _HOST_PACK.__name__ != 'pack'):
            raise ValueError('native ELF field scope requires the original struct namespace')

    def global_value(self, name):
        if name == 'struct':
            self._canonical_namespace()
            return self._fields_transport
        return super().global_value(name)

    def _native_object_fields_identity(self):
        check_native_scheduling_scope(self)
        self._canonical_namespace()
        # Retain this admitted immutable mapping even if the shared three-entry
        # loader cache is evicted by another native family. Fresh byte checks
        # still apply; cache eviction never authorizes loading a replacement.
        current = self._fields_image
        with Path(self._fields_manifest).open('rb') as stream:
            manifest_raw = stream.read(16385)
        if len(manifest_raw) > 16384 or sha256(manifest_raw).hexdigest() != self._fields_pin:
            raise ValueError('native ELF field manifest identity differs')
        if sha256(SOURCE.read_bytes()).hexdigest() != current.admitted_source_sha256:
            raise ValueError('native ELF field source identity mismatch')
        if sha256(_ADAPTER_PATH.read_bytes()).hexdigest() != self._fields_adapter_sha256:
            raise ValueError('native ELF field transport source changed')
        return ('\0'.join(('native-object-fields-v1', self._fields_pin,
            current.admitted_source_sha256, current.image_sha256,
            self._fields_adapter_sha256))).encode('ascii')


@contextmanager
def native_object_fields_scope(object_manifest, fields_manifest, fields_manifest_sha256, namespace):
    """An explicit standalone scope; existing Worker registration remains closed.

    The original object policy/source bundle is still admitted in full. Only
    its canonical struct.pack destination uses the new fixed native image.
    The old v1 selector and every other object primitive keep their semantics.
    """
    from .hia_machine_object_selection import installed_machine_object, _OWNER
    check_native_scheduling_scope()
    base = installed_machine_object(object_manifest, namespace)
    if type(base) is not NativeMachineObject:
        raise ValueError('native ELF fields require the original machine-object image family')
    image = installed_object_fields(fields_manifest, fields_manifest_sha256)
    owner = _FieldsMachineObject(base, fields_manifest, fields_manifest_sha256, image)
    owner._native_object_fields_identity()
    token = _OWNER.set(owner)
    try:
        yield owner
    finally:
        _OWNER.reset(token)
        owner._native_object_fields_identity()
