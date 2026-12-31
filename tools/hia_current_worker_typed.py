"""Construct the three current Worker typed-workspace products.

The original six HIA roles and complete nominal ELF remain in the HIATCP06
container. A separate, closed native formatter emits the two current Worker
construction manifests. Neither document registers a hosted selection.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from pathlib import Path
import struct

from tools import hia_current_worker_producer_prelude as c
from tools import hia_current_worker_nominal as nominal_producer
from tools import hia_current_worker_native_build as construction
from tools.hia_current_worker_native_build import Session, prelude
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding

DRIVER = 'tools/hia_current_worker_typed.py'
AUTHOR = 'tools/generate_hia_current_worker_typed_manifest.py'
BOOT = 'examples/hia_bootstrap/'
PACKER = BOOT + 'typed_native_coordinator_packer.hepta'
ADAPTER = 'tools/hia_typed_native_coordinator.S'
MANIFEST_SOURCE = BOOT + 'current_worker_typed_manifest.hepta'
AUTHORITY = 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
AUTHORITY_AUTHOR = 'tools/generate_hia_current_native_source_authority.py'
AUTHORITY_READER = 'tools/hia_native_worker_source_authority.py'
CONTRACT = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
PRODUCT = 'hia-typed-workspace'
NOMINAL_MANIFEST = PRODUCT + '-nominal.json'
PRODUCT_MANIFEST = PRODUCT + '.json'
PRODUCTS = (PRODUCT, NOMINAL_MANIFEST, PRODUCT_MANIFEST)
PREPARED_PATH = BOOT + 'release_stage_prepared_current_typed.hiastd'
RECIPE_PATH = BOOT + 'release_stage_current_worker_typed.hiastd'
ROLES = (
    ('facts', 'core_chain_workspace_json', 'hepta.hia.chain-workspace-json-facts-native.v1'),
    ('types', 'core_chain_workspace', 'hepta.hia.chain-workspace-native.v1'),
    ('functions', 'core_module_graph', 'hepta.hia.core-module-graph-native.v1'),
    ('materializer', 'core_chain_workspace_materializer', 'hepta.hia.chain-workspace-json-materializer-native.v1'),
    ('exports', 'core_chain_workspace_projector', 'hepta.hia.chain-workspace-json-projector-native.v1'),
    ('primitive', 'core_admission', 'hepta.hia.core-admission-native.v1'),
)
ROLE_SOURCES = {role: BOOT + name + '.hepta' for role, name, _ in ROLES}
SOURCE_INPUTS = (DRIVER, AUTHOR, *ROLE_SOURCES.values(), PACKER, ADAPTER, MANIFEST_SOURCE,
                AUTHORITY, AUTHORITY_AUTHOR, AUTHORITY_READER, CONTRACT,
                'tools/hia_native_adapter_binding.py')
NOMINAL_SOURCES = tuple(sorted(set((*construction.SOURCES, *nominal_producer.SOURCE_INPUTS))))
PRODUCT_SOURCES = tuple(sorted(set((*construction.SOURCES, *SOURCE_INPUTS, *NOMINAL_SOURCES))))
PROFILE = 'current-worker-typed-workspace-v6-linux-x86_64-v1'
NOMINAL_PROFILE = 'current-worker-nominal-constructor-v1'
NOMINAL_SCHEMA = 'hepta.hia.current-worker-nominal-product.v1'
PRODUCT_SCHEMA = 'hepta.hia.current-worker-typed-product.v1'
WORKSPACE_SCHEMA = 'hepta.hia.core-workspace.v6'
LIMIT = (14 << 20) + 65536
MAGIC = b'HIATCP06'
MANIFEST_MAGIC = b'HIACTM01'
COMPILER_AT, COLD_AT, AUTHORITY_AT, CONTRACT_AT = 48, 80, 112, 144
EXECUTABLE_SIZE_AT, EXECUTABLE_HASH_AT = 176, 184
NOMINAL_SIZE_AT, NOMINAL_HASH_AT = 216, 224
PACKER_HASH_AT, NOMINAL_MANIFEST_HASH_AT = 256, 288
CONSTRUCTION_HASH_AT = 320
ROLES_AT, ROLE_BYTES = 352, 40
SOURCE_DIGESTS_AT = ROLES_AT + len(ROLES) * ROLE_BYTES
FRAME_BYTES = SOURCE_DIGESTS_AT + len(PRODUCT_SOURCES) * 32

def coordinator_wire(images, nominal):
    c.require(type(images) is tuple and len(images) == 6
      and all(type(raw) is bytes and 0 < len(raw) <= 1 << 20 for raw in images)
      and type(nominal) is bytes and 176 < len(nominal) <= 8 << 20,
      'six original HIA images and the complete nominal executable required')
    wire = (struct.pack('<8s3Q', MAGIC, 6, 7, 4)
      + struct.pack('<7Q', *map(len, images), len(nominal)) + bytes(40)
      + b''.join(images) + nominal)
    c.require(len(wire) <= LIMIT, 'original typed coordinator wire capacity exceeded')
    return wire

def inspect_placement(binary, images, nominal, binding):
    coordinator_wire(images, nominal)
    c.require(type(binary) is bytes and 176 < len(binary) <= LIMIT
      and type(binding) is tuple and len(binding) == 3,
      'complete typed executable and source binding required')
    digest, size, holes = binding
    c.require(type(digest) is bytes and len(digest) == 32 and type(size) is int
      and 0 < size < 65536 - 176 and type(holes) is tuple and len(holes) == 8
      and len(set(holes)) == 8 and all(type(x) is int and 0 < x <= size - 4 for x in holes),
      'original typed adapter extent and eight relocation sites required')
    header = bytearray(elf_header())
    struct.pack_into('<2Q', header, 96, len(binary), len(binary))
    c.require(binary[:176] == header, 'typed ELF header or RX/NX permissions differ')
    stub = bytearray(binary[176:176 + size])
    c.require(len(stub) == size and binary[176 + size:] == b''.join(images) + nominal,
              'typed executable changed an opaque image, order, or nominal bytes')
    offsets, position = [], 0
    for raw in (*images, nominal):
        offsets.append(position); position += len(raw)
    signatures = (b'\xe8',) * 6 + (b'\x48\x8d\x35', b'\xba')
    for index, (hole, signature) in enumerate(zip(holes, signatures, strict=True)):
        value = size + offsets[index] - hole - 4 if index < 7 else len(nominal)
        encoded = struct.pack('<i' if index < 7 else '<I', value)
        c.require(hole >= len(signature) and stub[hole-len(signature):hole+4] == signature + encoded,
                  'typed call, nominal address, or nominal length relocation differs')
        stub[hole:hole+4] = bytes(4)
    c.require(c.digest(bytes(stub)) == digest.hex(), 'typed complete adapter bytes differ')
    return {'adapter_bytes': size, 'adapter_sha256': digest.hex(), 'call_holes': list(holes),
      'prefix_bytes': 176 + size, 'roles': 6, 'nominal_bytes': len(nominal),
      'executable_bytes': len(binary), 'entry': 0x4000b0, 'load_flags': 5, 'stack_flags': 6,
      'external_runtime_loader': False, 'workspace_version': 6, 'nominal_profile': 4}

def manifest_wire(mode, prefix_bytes, executable, images, nominal, packer, compiler, cold,
                  sources, nominal_construction, nominal_manifest=None):
    c.require(type(mode) is int and mode in (1, 2) and (mode == 1) == (nominal_manifest is None)
      and type(prefix_bytes) is int and 176 < prefix_bytes < 65536,
      'first nominal manifest, then complete product manifest required')
    coordinator_wire(images, nominal)
    c.require(type(executable) is bytes and len(executable) == prefix_bytes + sum(map(len, images)) + len(nominal)
      and len(executable) <= LIMIT and all(type(x) is bytes and x for x in
        (packer, compiler, cold, nominal_construction))
      and type(sources) is dict and set(sources) == set(PRODUCT_SOURCES)
      and all(type(raw) is bytes and raw for raw in sources.values())
      and (nominal_manifest is None or type(nominal_manifest) is bytes and 0 < len(nominal_manifest) <= 32768),
      'manifest requires complete current source, original construction, and actual products')
    digest = lambda raw: bytes.fromhex(c.digest(raw))
    wire = (struct.pack('<8s5Q', MANIFEST_MAGIC, 1, mode, 6, len(PRODUCT_SOURCES), prefix_bytes)
      + digest(compiler) + digest(cold) + digest(sources[AUTHORITY]) + digest(sources[CONTRACT])
      + struct.pack('<Q', len(executable)) + digest(executable)
      + struct.pack('<Q', len(nominal)) + digest(nominal) + digest(packer)
      + (bytes(32) if nominal_manifest is None else digest(nominal_manifest))
      + digest(nominal_construction)
      + b''.join(struct.pack('<Q', len(raw)) + digest(raw) for raw in images)
      + b''.join(digest(sources[name]) for name in PRODUCT_SOURCES))
    c.require(len(wire) == FRAME_BYTES and 0 < len(wire) <= 131072,
              'closed manifest frame extent differs')
    return wire

def expected_manifest(mode, wire, prefix_bytes):
    from tools import generate_hia_current_worker_typed_manifest as author
    c.require(type(mode) is int and mode in (1, 2) and type(wire) is bytes and len(wire) == FRAME_BYTES,
              'closed manifest reference requires its complete exact frame')
    template = author.manifest_templates()[mode - 1]
    def resolve(value):
        if type(value) is author.Field:
            if value.kind == 'hex': return wire[value.offset:value.offset+32].hex()
            if value.kind == 'number': return struct.unpack_from('<Q', wire, value.offset)[0]
            if value.kind == 'role_offset':
                return prefix_bytes + sum(struct.unpack_from('<Q', wire, ROLES_AT + i * ROLE_BYTES)[0]
                                          for i in range(value.offset))
            raise ValueError('unknown closed manifest field')
        if type(value) is dict: return {key: resolve(item) for key, item in value.items()}
        c.require(type(value) in (str, int, bool), 'unsupported closed manifest literal')
        return value
    import json
    return (json.dumps(resolve(template), sort_keys=True, separators=(',', ':'), ensure_ascii=False) + '\n').encode()

def admit_source_authority(session, sources):
    from tools import generate_hia_current_native_source_authority as author
    from tools import hia_current_worker_manifest as manifest
    c.require(type(sources) is dict and type(sources.get(AUTHORITY)) is bytes,
              'complete captured native authority source required')
    native = c.document(session.capture.pinned(session.context['native_sources']))
    c.require(type(native) is dict and set(native) == {'schema', 'source_inputs'}
      and native['schema'] == manifest.AUTHORITY_SCHEMA and type(native['source_inputs']) is dict,
      'current native source context differs')
    paths = author.admit(sources[AUTHORITY], tuple(sorted(session.sources)),
                         tuple(native['source_inputs']))
    return {'schema': 'hepta.hia.native-source-authority.v1',
      'path': AUTHORITY, 'bytes': len(sources[AUTHORITY]),
      'sha256': c.digest(sources[AUTHORITY]), 'native_source_count': len(paths),
      'current_native_source_map': session.context['native_sources'],
      'complete_cold_and_context_domains_equal': True,
      'qualification_granted': False}

def construct(session, nominal):
    nominal.recheck()
    c.require(c.same(nominal.context, session.context) and c.same(nominal.compiler, session.compiler)
      and c.same(nominal.cold_report, session.cold_report), 'typed and nominal current source tuple differs')
    full_nominal = session.capture.pinned(nominal.report['product'])
    nominal_report = session.capture.pinned(nominal.report['original_report'])
    sources = {}
    for name in PRODUCT_SOURCES:
        raw = session.capture.read(session.root / name)
        c.require(session.sources.get(name) == c.digest(raw), 'typed manifest source is outside current cold')
        sources[name] = raw
    source_authority = admit_source_authority(session, sources)
    binding = read_adapter_binding(sources[PACKER], sources[ADAPTER], calls=8)
    prefix_bytes = 176 + binding[1]
    from tools import generate_hia_current_worker_typed_manifest as author
    generated, generation = author.generated(session.root)
    c.require(generated == sources[MANIFEST_SOURCE], 'typed formatter differs from its complete current author')
    images = tuple(session.compile('role-' + role, ROLE_SOURCES[role])[1] for role, _, _ in ROLES)
    packer = session.compile('coordinator-packer', PACKER)
    formatter = session.compile('manifest-formatter', MANIFEST_SOURCE)
    binary = session.call('coordinator', 'typed-coordinator', *packer, coordinator_wire(images, full_nominal))
    inspection = inspect_placement(binary, images, full_nominal, binding)
    session.publish(PRODUCT, binary)
    previous = None
    for mode, name in enumerate((NOMINAL_MANIFEST, PRODUCT_MANIFEST), 1):
        wire = manifest_wire(mode, prefix_bytes, binary, images, full_nominal, packer[1],
             session.seed, session.cold, sources, nominal_report, previous)
        raw = session.call('manifest-' + str(mode), 'typed-manifest', *formatter, wire)
        c.require(raw == expected_manifest(mode, wire, prefix_bytes),
                  'native typed formatter differs from the complete closed current manifest')
        session.publish(name, raw, 0o400); previous = raw
    nominal.recheck()
    return {'roles': [role for role, _, _ in ROLES], 'complete_elf': inspection,
      'nominal_admission': nominal.report, 'manifest_author': generation,
      'native_source_authority': source_authority,
      'native_compilations': 8, 'native_packer_calls': 1, 'native_manifest_calls': 2,
      'executable_wire': 'HIATCP06', 'manifest_wire': 'HIACTM01',
      'hosted_backend_registered': False, 'typed_workload_qualified': False}

@dataclass(frozen=True)
class TypedProducts:
    folder: Path
    context: dict
    compiler: dict
    cold_report: dict
    capture: object
    sources: dict
    report: dict
    session: object
    nominal: object
    records: dict
    def recheck(self):
        self.nominal.recheck(); self.session.recheck()
    def prelude(self):
        self.recheck(); recipe = prelude(self.records); self.recheck(); return recipe

def _open(output, context, compiler, cold_report, nominal_root, *, execute):
    nominal = nominal_producer.admit(nominal_root, context, compiler, cold_report)
    session = Session(output, context, compiler, cold_report, SOURCE_INPUTS, execute=execute)
    try:
        details = construct(session, nominal)
        report = session.finish('typed', details)
        selected = TypedProducts(session.folder, context, compiler, cold_report, session.capture,
                       session.sources, report, session, nominal, dict(session.products))
        c.require(tuple(selected.records) == PRODUCTS, 'complete typed publication order differs')
        selected.recheck(); return selected
    except BaseException as error:
        session.failure(error); nominal.recheck(); raise

def build(output, context, compiler, cold_report, nominal_root):
    return _open(output, context, compiler, cold_report, nominal_root, execute=True)

def admit(output, context, compiler, cold_report, nominal_root):
    return _open(output, context, compiler, cold_report, nominal_root, execute=False)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--action', choices=('build', 'admit'), required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv); config = c.document(args.input.read_bytes())
    c.require(type(config) is dict and set(config) == {'context', 'compiler', 'cold_report', 'nominal_root'},
              'explicit current tuple and original nominal build root required')
    selected = (build if args.action == 'build' else admit)(args.output, **config)
    print(c.encoded(selected.report).decode(), end='')

if __name__ == '__main__': main()
