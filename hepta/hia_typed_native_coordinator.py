"""Source-bound selection of the explicit native workspace-v6 coordinator.

Selection checks immutable sources and executable layout only. This module
does not parse a workspace, resolve a type, lower a program or run a compiler.
The selected executable owns those operations through the seven native stages.
The new Linux adapter and its build-time custody remain an explicit TCB.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import struct

from .hia_nominal_selection import (
    PROFILE as NOMINAL_PROFILE, SCHEMA as NOMINAL_SCHEMA,
    SOURCE_FILES as NOMINAL_SOURCES, SEMANTIC_SOURCES,
)

SCHEMA = 'hepta.hia.typed-native-coordinator-selection.v1'
PROFILE = 'hepta.hia.typed-native-coordinator.workspace-v6.linux-x86_64.v1'
WORKSPACE_SCHEMA = 'hepta.hia.core-workspace.v6'
IMAGE_LIMIT = 1 << 20
NOMINAL_LIMIT = 8 << 20
EXECUTABLE_LIMIT = (14 << 20) + (64 << 10)
MANIFEST_LIMIT = 1 << 17
PACKER = 'examples/hia_bootstrap/typed_native_coordinator_packer.hepta'
ADAPTER = 'tools/hia_typed_native_coordinator.S'
ROLES = (
    ('facts', 'core_chain_workspace_json', 'hepta.hia.chain-workspace-json-facts-native.v1'),
    ('types', 'core_chain_workspace', 'hepta.hia.chain-workspace-native.v1'),
    ('functions', 'core_module_graph', 'hepta.hia.core-module-graph-native.v1'),
    ('materializer', 'core_chain_workspace_materializer', 'hepta.hia.chain-workspace-json-materializer-native.v1'),
    ('exports', 'core_chain_workspace_projector', 'hepta.hia.chain-workspace-json-projector-native.v1'),
    ('primitive', 'core_admission', 'hepta.hia.core-admission-native.v1'),
)
ROLE_SOURCES = {role: 'examples/hia_bootstrap/' + basename + '.hepta'
                for role, basename, _ in ROLES}
SOURCE_FILES = tuple(dict.fromkeys((
    *ROLE_SOURCES.values(), *NOMINAL_SOURCES, PACKER, ADAPTER,
    'hepta/hia_typed_native_coordinator.py',
    'tools/build_hia_typed_native_coordinator.py',
    'tools/generate_hia_typed_native_coordinator.py',
    'tools/generate_hia_native_filter.py',
    'hepta/hia_nominal_program_native.py', 'hepta/hia_program_selfhost.py',
    'hepta/hia_native_admission_io.py',
    'hepta/hia_selected_input.py', 'hepta/hia_nominal_selection.py',
)))


def _digest(value):
    return (type(value) is str and len(value) == 64
            and all(c in '0123456789abcdef' for c in value))


def _member(value):
    if (type(value) is not str or Path(value).name != value
            or value in ('', '.', '..') or '\x00' in value or '\\' in value):
        raise ValueError('coordinator member must be one selected-directory basename')
    return value


def _source_path(name):
    from .hia_native_admission_io import source_resource_path
    return source_resource_path(__file__, name)


def validate_nominal(value, compiler_sha256, source_sha256):
    """Preserve the existing complete-program contract and optional image pins.

    The actual prior v6 development manifest binds the complete ELF and all
    25 sources. It omits the optional eleven-image inventory; do not invent it.
    """
    fields = {'schema', 'profile', 'executable_path', 'executable_sha256',
              'executable_bytes', 'compiler_sha256', 'source_sha256',
              'cold_report_sha256'}
    if (type(value) is not dict or set(value) not in (fields, fields | {'semantic_image_sha256'})
            or value['schema'] != NOMINAL_SCHEMA or value['profile'] != NOMINAL_PROFILE
            or value['compiler_sha256'] != compiler_sha256
            or not _digest(value['executable_sha256'])
            or type(value['executable_bytes']) is not int
            or not 176 < value['executable_bytes'] <= NOMINAL_LIMIT
            or type(value['source_sha256']) is not dict
            or set(value['source_sha256']) != set(NOMINAL_SOURCES)
            or any(value['source_sha256'][name] != source_sha256[name] for name in NOMINAL_SOURCES)
            or value['cold_report_sha256'] is not None and not _digest(value['cold_report_sha256'])):
        raise ValueError('coordinator complete nominal source/compiler contract differs')
    if 'semantic_image_sha256' in value:
        images = value['semantic_image_sha256']
        if (type(images) is not dict or set(images) != set(SEMANTIC_SOURCES)
                or any(not _digest(v) for v in images.values())):
            raise ValueError('incomplete optional nominal semantic-image inventory')
    _member(value['executable_path'])


def _elf_header():
    # The retained fixed ELF envelope; no author module or assembler is needed.
    return (b'\x7fELF\x02\x01\x01'+bytes(9)+struct.pack('<HHIQQQIHHHHHH',2,62,1,0x4000b0,64,0,0,64,56,2,0,0,0)
        +struct.pack('<IIQQQQQQ',1,5,0,0x400000,0x400000,0,0,4096)
        +struct.pack('<IIQQQQQQ',0x6474e551,6,0,0,0,0,0,16))


def _read_adapter_binding(packer, adapter_source, *, calls):
    """Read only the fixed canonical constant record from an admitted source.

    The caller separately binds the complete packer and adapter source bytes.
    This reader does not parse or verify the surrounding HIA program. It admits
    only the current generated declaration: seventeen ordered u64 constants,
    one empty return and one end marker. Noncanonical declarations fail closed.
    Native owners remain responsible for language and program admission.
    """
    if (type(packer) is not bytes or type(adapter_source) is not bytes
            or type(calls) is not int or calls != 8):
        raise ValueError('coordinator binding requires its fixed byte inputs and eight sites')
    marker = b'\nfn adapter_binding() -> () effects() entry(entry)\nblock entry()\n'
    if packer.count(b'fn adapter_binding(') != 1 or packer.count(marker) != 1:
        raise ValueError('coordinator packer requires one canonical adapter binding')
    declaration = packer.split(marker, 1)[1]
    suffix = b'  ret()\nend\n'
    if not declaration.endswith(suffix):
        raise ValueError('coordinator binding is not the final canonical declaration')
    rows = declaration[:-len(suffix)].splitlines(keepends=True)
    if len(rows) != 17:
        raise ValueError('coordinator binding requires all seventeen ordered words')
    words = []
    for index, row in enumerate(rows):
        prefix = b'  word' + str(index).encode('ascii') + b':u64 = const() {"value":'
        if not row.startswith(prefix) or not row.endswith(b'}\n'):
            raise ValueError('coordinator binding word is not its canonical constant')
        digits = row[len(prefix):-2]
        if (not 1 <= len(digits) <= 20 or not all(48 <= value <= 57 for value in digits)
                or len(digits) > 1 and digits[0] == 48):
            raise ValueError('coordinator binding word is not a canonical unsigned integer')
        value = int(digits)
        if value >= 1 << 64:
            raise ValueError('coordinator binding word exceeds u64')
        words.append(value)
    payload = struct.pack('<17Q', *words)
    source, adapter, size, *holes = struct.unpack('<32s32s9Q', payload)
    if (source != sha256(adapter_source).digest() or not 0 < size < 1 << 20
            or len(set(holes)) != calls or any(not 0 < hole <= size - 4 for hole in holes)):
        raise ValueError('HIA packer adapter binding differs from its admitted source')
    return adapter, size, tuple(holes)


def inspect_placement(binary, *, roles, nominal, sources):
    """Verify exact source-bound adapter, seven payloads and closed ELF layout.

    This is an independent byte-placement check, not a payload semantic pass.
    Adapter constants are read from the retained, canonical HIA binding
    record. No tools package, HIA parser or host assembler runs in selection.
    """
    from .hia_nominal_selection import _inspect_executable

    if type(binary) is not bytes or not 176 < len(binary) <= EXECUTABLE_LIMIT:
        raise ValueError('coordinator executable exceeds its explicit container')
    binding = _read_adapter_binding(sources[PACKER], sources[ADAPTER], calls=8)
    adapter_digest, size, holes = binding
    if not 0 < size < 65536 - 176:
        raise ValueError('coordinator adapter exceeds its separate fixed envelope')
    header = bytearray(_elf_header())
    struct.pack_into('<2Q', header, 96, len(binary), len(binary))
    if binary[:176] != header:
        raise ValueError('coordinator requires the exact static RX ELF and NX stack')
    adapter = bytearray(binary[176:176 + size])
    if len(adapter) != size or type(roles) is not dict or set(roles) != set(ROLE_SOURCES):
        raise ValueError('coordinator role inventory differs')
    offset = 176 + size
    entries = []
    for role, _, schema in ROLES:
        row = roles[role]
        if (type(row) is not dict or set(row) != {
                'schema', 'source_path', 'source_sha256', 'image_sha256', 'image_bytes', 'offset'}
                or row['schema'] != schema or row['source_path'] != ROLE_SOURCES[role]
                or row['source_sha256'] != sha256(sources[ROLE_SOURCES[role]]).hexdigest()
                or type(row['image_bytes']) is not int or not 0 < row['image_bytes'] <= IMAGE_LIMIT
                or type(row['offset']) is not int or row['offset'] != offset
                or not _digest(row['image_sha256'])):
            raise ValueError('coordinator role source/schema/extent differs: ' + role)
        end = offset + row['image_bytes']
        if end > len(binary) or sha256(binary[offset:end]).hexdigest() != row['image_sha256']:
            raise ValueError('coordinator embedded role bytes differ: ' + role)
        entries.append(offset - 176 - size)
        offset = end
    nominal_bytes = binary[offset:]
    if (len(nominal_bytes) != nominal['executable_bytes']
            or sha256(nominal_bytes).hexdigest() != nominal['executable_sha256']):
        raise ValueError('coordinator embedded complete nominal bytes differ')
    _inspect_executable(nominal_bytes)
    entries.append(offset - 176 - size)
    prefixes = (b'\xe8',) * 6 + (b'\x48\x8d\x35', b'\xba')
    for i, (hole, prefix) in enumerate(zip(holes, prefixes, strict=True)):
        displacement = size + entries[i] - hole - 4 if i < 7 else len(nominal_bytes)
        encoded = struct.pack('<i' if i < 7 else '<I', displacement)
        if (hole < len(prefix) or adapter[hole-len(prefix):hole+4] != prefix + encoded):
            raise ValueError('coordinator call/address/length relocation differs')
        adapter[hole:hole+4] = bytes(4)
    if sha256(adapter).digest() != adapter_digest:
        raise ValueError('coordinator adapter bytes differ from retained source binding')
    return {'adapter_bytes': size, 'adapter_sha256': adapter_digest.hex(),
            'roles': 6, 'nominal_bytes': len(nominal_bytes), 'executable_bytes': len(binary),
            'entry': 0x4000b0, 'load_flags': 5, 'stack_flags': 6,
            'external_runtime_loader': False, 'workspace_version': 6, 'nominal_profile': 4}


class NativeTypedCoordinatorSelection:
    """Explicit pinned bytes; no ambient selector or installed-package fallback.

    A caller holds this object, calls check immediately before and after its
    independently owned process, and executes only executable captured here.
    The runner must support descendants; old no-fork compiler _run is not used.
    """
    def __init__(self, path, expected_sha256):
        from .hia_selected_input import _read, _decode

        if not _digest(expected_sha256):
            raise ValueError('exact coordinator manifest SHA256 required')
        self.snapshots = []

        def capture(path, limit):
            result = _read(path, limit)
            self.snapshots.append((result, limit))
            return result

        manifest = capture(path, MANIFEST_LIMIT)
        if sha256(manifest.raw).hexdigest() != expected_sha256:
            raise ValueError('coordinator manifest differs from its exact pin')
        value = _decode(manifest.raw)
        fields = {'schema', 'profile', 'workspace_schema', 'nominal_profile',
                  'compiler_sha256', 'source_sha256', 'roles',
                  'nominal_manifest_path', 'nominal_manifest_sha256',
                  'executable_path', 'executable_bytes', 'executable_sha256',
                  'packer_image_sha256', 'new_source_cold_qualified', 'production_activated'}
        if (type(value) is not dict or set(value) != fields
                or value['schema'] != SCHEMA or value['profile'] != PROFILE
                or value['workspace_schema'] != WORKSPACE_SCHEMA
                or type(value['nominal_profile']) is not int or value['nominal_profile'] != 4
                or any(not _digest(value[k]) for k in ('compiler_sha256', 'executable_sha256',
                    'nominal_manifest_sha256', 'packer_image_sha256'))
                or type(value['source_sha256']) is not dict
                or set(value['source_sha256']) != set(SOURCE_FILES)
                or any(not _digest(v) for v in value['source_sha256'].values())
                or type(value['executable_bytes']) is not int
                or not 176 < value['executable_bytes'] <= EXECUTABLE_LIMIT
                or value['new_source_cold_qualified'] is not False
                or value['production_activated'] is not False):
            raise ValueError('unsupported explicit development coordinator contract')
        sources = {}
        for name in SOURCE_FILES:
            source = capture(_source_path(name), 4 << 20)
            if sha256(source.raw).hexdigest() != value['source_sha256'][name]:
                raise ValueError('coordinator current source differs: ' + name)
            sources[name] = source.raw
        nominal_raw = capture(manifest.path.parent / _member(value['nominal_manifest_path']), 32768)
        if sha256(nominal_raw.raw).hexdigest() != value['nominal_manifest_sha256']:
            raise ValueError('retained original nominal manifest differs')
        nominal = _decode(nominal_raw.raw)
        validate_nominal(nominal, value['compiler_sha256'], value['source_sha256'])
        executable = capture(manifest.path.parent / _member(value['executable_path']), EXECUTABLE_LIMIT)
        if (len(executable.raw) != value['executable_bytes']
                or sha256(executable.raw).hexdigest() != value['executable_sha256']):
            raise ValueError('coordinator executable differs from selected bytes')
        self.inspection = inspect_placement(executable.raw, roles=value['roles'], nominal=nominal, sources=sources)
        self.executable, self.value, self.manifest_sha256 = executable.raw, value, expected_sha256
        self.check()

    def check(self):
        from .hia_selected_input import _read
        errors = []
        for before, limit in self.snapshots:
            try:
                if _read(before.path, limit) != before:
                    raise ValueError('bytes or complete physical identity changed')
            except Exception as error:
                errors.append((str(before.path), type(error).__name__, str(error)))
        if errors:
            raise ValueError('coordinator selection changed: ' + repr(errors))


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
