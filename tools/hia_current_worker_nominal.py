"""Build and admit the complete nominal constructor for the current Worker.

The original 22 HIA components, three static-object templates, three adapters,
21 embedded images and HIALNK01 link are retained. This explicit Worker
product does not register a hosted nominal backend or rewrite its authority.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
import struct

from tools import hia_current_worker_producer_prelude as c
from tools.hia_current_worker_native_build import Session, prelude
from tools.hia_native_store_build_support import verify_executable

DRIVER = 'tools/hia_current_worker_nominal.py'
PRODUCT = 'hia-nominal-constructor'
RECIPE_PATH = 'examples/hia_bootstrap/release_stage_current_worker_nominal.hiastd'
PREPARED_PATH = 'examples/hia_bootstrap/release_stage_prepared_current_nominal.hiastd'
BOOT = 'examples/hia_bootstrap/'
COMPONENTS = {
    'nominal-json': BOOT + 'nominal_json.hepta',
    'owner': BOOT + 'composite_constructor_owner.hepta',
    'render': BOOT + 'composite_constructor_render.hepta',
    'types': BOOT + 'composite_types.hepta',
    'admit': BOOT + 'composite_function_admit.hepta',
    'records': BOOT + 'composite_function_records.hepta',
    'terms': BOOT + 'composite_function_terms.hepta',
    'advanced': BOOT + 'composite_function_advanced.hepta',
    'function-render': BOOT + 'composite_function_render.hepta',
    'helpers': BOOT + 'task_helpers.hepta',
    'outer-owner': BOOT + 'composite_outer_owner.hepta',
    'outer-render': BOOT + 'composite_outer_render.hepta',
    'public-core': BOOT + 'core_admission.hepta',
    'public-canonical': BOOT + 'json_canonical.hepta',
    'public-presentation': BOOT + 'core_nominal_report_json.hepta',
    'publish-frontend': BOOT + 'core_edit/publication_frontend.hepta',
    'publish-program': BOOT + 'core_edit/publication_program.hepta',
    'publish-policy': BOOT + 'core_edit/publication_policy.hepta',
    'assembly-roundtrip': BOOT + 'core_edit/publication_render.hepta',
    'assembly-publication': BOOT + 'core_edit/publication_assembly.hepta',
    'source-input': BOOT + 'core_cli/source_input.hepta',
    'linker': BOOT + 'elf_static_linker.hepta',
}
TEMPLATES = {
    'constructor': BOOT + 'nominal_constructor_transport_adapters.hepta',
    'constructor-tail': BOOT + 'nominal_constructor_transport_tail.hepta',
    'publication': BOOT + 'nominal_constructor_publication_adapters.hepta',
}
ADAPTERS = ('tools/hia_nominal_constructor.S', 'tools/hia_core_edit_publish_program.S',
            'tools/hia_core_edit_publish_assembly.S')
IMAGE_LABELS = {
    'owner': 'core_nominal_owner', 'render': 'core_nominal_render', 'nominal-json': 'core_nominal_codec',
    'types': 'types_image', 'admit': 'function_admit', 'records': 'function_records',
    'terms': 'function_terms', 'advanced': 'function_advanced', 'function-render': 'function_render',
    'helpers': 'function_helper', 'outer-owner': 'outer_owner', 'outer-render': 'outer_render',
    'public-core': 'public_core', 'public-canonical': 'public_canonical',
    'public-presentation': 'public_presentation', 'publish-frontend': 'publish_frontend',
    'publish-program': 'publish_program', 'publish-policy': 'publish_policy',
    'assembly-roundtrip': 'assembly_roundtrip', 'assembly-publication': 'assembly_publication',
    'source-input': 'explicit_source_input',
}
EMBED_SOURCE = BOOT + 'elf_embed_image.hepta'
SOURCE_INPUTS = (DRIVER, 'tools/hia_native_store_build_support.py',
                 *COMPONENTS.values(), *TEMPLATES.values(), *ADAPTERS, EMBED_SOURCE)
STATIC_RECORD = struct.Struct('<32s32sQ')

def static_object(record, source):
    c.require(type(record) is bytes and type(source) is bytes
      and STATIC_RECORD.size < len(record) <= STATIC_RECORD.size + 65536,
      'complete original static object record required')
    source_hash, object_hash, size = STATIC_RECORD.unpack_from(record)
    obj = record[STATIC_RECORD.size:]
    c.require(source_hash == sha256(source).digest() and size == len(obj)
      and obj.startswith(b'\x7fELF\x02\x01\x01') and sha256(obj).digest() == object_hash,
      'static nominal object differs from complete adapter source or object')
    return obj

def embed_wire(label, raw):
    c.require(label in IMAGE_LABELS.values() and type(raw) is bytes and 0 < len(raw) <= 1 << 20,
              'closed nominal image and label required')
    label = label.encode('ascii')
    wire = struct.pack('<8s3Q', b'HIAEMB01', len(label), len(raw), 0) + label + raw
    c.require(len(wire) <= 1 << 20, 'nominal embed input exceeds original one-MiB object view')
    return wire

def link_wire(objects):
    c.require(type(objects) in (list, tuple) and len(objects) == 24
      and all(type(raw) is bytes and 0 < len(raw) <= 1 << 20 for raw in objects),
      'three adapters and twenty-one full embedded objects required')
    wire = struct.pack('<8s3Q', b'HIALNK01', len(objects), 6, 0) + b'_start'
    wire += b''.join(struct.pack('<Q', len(raw)) + raw for raw in objects)
    c.require(len(wire) <= 64 << 20, 'closed nominal link wire exceeded its view')
    return wire

def construct(session):
    images = {label: session.compile('image-' + label, name) for label, name in COMPONENTS.items()}
    templates = {label: session.compile('template-' + label, name) for label, name in TEMPLATES.items()}
    embedder = session.compile('embedder', EMBED_SOURCE)
    objects, object_records = [], []
    for role, source in enumerate(ADAPTERS):
        parts = ('constructor', 'constructor-tail') if role == 0 else ('publication',)
        record = b''.join(session.call(f'object-{role}-{index}', 'nominal-object',
                          *templates[name], struct.pack('<Q', role)) for index, name in enumerate(parts))
        obj = static_object(record, session.held[source])
        objects.append(obj)
        object_records.append({'source': source, 'role': role, 'bytes': len(obj), 'sha256': c.digest(obj)})
    for index, (role, label) in enumerate(IMAGE_LABELS.items()):
        raw = images[role][1]
        obj = session.call(f'embed-{index:02d}', 'nominal-embed', *embedder, embed_wire(label, raw))
        c.require(64 <= len(obj) <= 1 << 20 and obj[64:64 + len(raw)] == raw,
                  'original HIA embedder changed its opaque nominal image')
        objects.append(obj)
    binary = session.call('link', 'nominal-link', *images['linker'], link_wire(objects))
    for role in IMAGE_LABELS:
        verify_executable(binary, images[role][1])
    c.require(176 < len(binary) <= 8 << 20, 'original nominal executable capacity exceeded')
    session.publish(PRODUCT, binary)
    return {'component_order': list(COMPONENTS), 'embedded_image_order': list(IMAGE_LABELS),
      'static_objects': object_records, 'native_compilations': 26,
      'complete_native_calls': 26, 'wire_magic': 'HIALNK01',
      'complete_elf_verified_for_all_images': True, 'hosted_backend_registered': False,
      'whole_nominal_elaboration_qualified': False}

@dataclass(frozen=True)
class NominalProduct:
    folder: Path
    context: dict
    compiler: dict
    cold_report: dict
    capture: object
    sources: dict
    report: dict
    session: object
    def recheck(self):
        self.session.recheck()
    def prelude(self):
        self.recheck()
        recipe = prelude({PRODUCT: self.report['product']})
        self.recheck()
        return recipe

def _open(output, context, compiler, cold_report, *, execute):
    session = Session(output, context, compiler, cold_report, SOURCE_INPUTS, execute=execute)
    try:
        details = construct(session)
        report = session.finish('nominal', details)
        report['product'] = session.products[PRODUCT]
        return NominalProduct(session.folder, context, compiler, cold_report,
                              session.capture, session.sources, report, session)
    except BaseException as error:
        session.failure(error)
        raise

def build(output, context, compiler, cold_report):
    return _open(output, context, compiler, cold_report, execute=True)

def admit(output, context, compiler, cold_report):
    return _open(output, context, compiler, cold_report, execute=False)

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--action', choices=('build', 'admit'), required=True)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(argv)
    config = c.document(args.input.read_bytes())
    c.require(type(config) is dict and set(config) == {'context', 'compiler', 'cold_report'},
              'explicit current source, compiler and cold report required')
    selected = (build if args.action == 'build' else admit)(args.output, **config)
    print(c.encoded(selected.report).decode(), end='')

if __name__ == '__main__':
    main()
