"""Build and read-admit the current seven-image supplied Safe Core executable.

The proof subject uses the current admitted Core kernel and the original
HIACPS01 formatter. Four independent three-image stages retain their original
HIAEBPK1 packers and transport bindings. The outer HIAPKP01 packer retains its
seven bounded inputs, complete eight-MiB output and original role table.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from pathlib import Path
import struct

from tools import hia_current_worker_producer_prelude as c
from tools.hia_current_worker_native_build import Session, prelude, fixed_name
from tools.build_hia_agent_batch_commit import verify_placement
from tools.hia_native_adapter_binding import elf_header, read_adapter_binding, verify_adapter
from tools.qualify_hia_selfhost_cli import inspect_executable

DRIVER = 'tools/hia_current_worker_safe_proof.py'
PRODUCT = 'hia-safe-core-prove'
PREPARED_PATH = 'examples/hia_bootstrap/release_stage_prepared_current_safe.hiastd'
RECIPE_PATH = 'examples/hia_bootstrap/release_stage_current_worker_safe.hiastd'
BOOT = 'examples/hia_bootstrap/'
POLICY = BOOT + 'supplied_safe_core_proof.hepta'
HASH = BOOT + 'sha256.hepta'
PACKER = BOOT + 'supplied_safe_core_proof_packer.hepta'
ADAPTER = 'tools/hia_supplied_safe_core_proof_syscalls.S'
SUBJECT = (BOOT + 'core_admission.hepta', BOOT + 'core_proof_subject.hepta',
           BOOT + 'core_proof_subject_cli_packer.hepta')
STAGE_ADAPTER = 'tools/hia_safe_core_binder_syscalls.S'
STAGE_PACKER = BOOT + 'safe_core_binder_packer.hepta'
OBLIGATION_PACKER = BOOT + 'safe_core_obligation_packer.hepta'
STAGES = {
    'binder': (BOOT + 'safe_core_binder.hepta', BOOT + 'safe_core_elf_inventory.hepta',
               BOOT + 'core_elf_binding_wire.hepta'),
    'machine': (BOOT + 'safe_core_machine_observe.hepta', BOOT + 'safe_core_x64_decode.hepta',
                BOOT + 'core_elf_binding_wire.hepta'),
    'observations': (BOOT + 'safe_core_observations.hepta', BOOT + 'cnf.hepta',
                     BOOT + 'safe_core_artifact_wire.hepta'),
    'obligation': (BOOT + 'safe_core_obligation.hepta', BOOT + 'cnf.hepta',
                   BOOT + 'core_obligation_wire.hepta'),
}
STAGE_PRODUCTS = ('hia-safe-core-bind', 'hia-safe-core-machine-observe',
                  'hia-safe-core-observations', 'hia-safe-core-obligation')
SOURCE_INPUTS = tuple(dict.fromkeys((DRIVER, POLICY, HASH, PACKER, ADAPTER, *SUBJECT,
    STAGE_ADAPTER, STAGE_PACKER, OBLIGATION_PACKER,
    *(name for group in STAGES.values() for name in group),
    'tools/build_hia_agent_batch_commit.py', 'tools/hia_native_adapter_binding.py',
    'tools/qualify_hia_selfhost_cli.py')))
MAGIC = int.from_bytes(b'HIAPKP01', 'little')
PACK_LIMIT = 8 << 20
ROLE_TABLE = 80

def subject_wire(kernel, formatter):
    c.require(all(type(raw) is bytes and 0 < len(raw) <= 1 << 20 for raw in (kernel, formatter)),
              'complete current kernel and proof-subject formatter required')
    wire = struct.pack('<8s2Q', b'HIACPS01', len(kernel), len(formatter)) + kernel + formatter
    c.require(len(wire) <= 1 << 20, 'original proof-subject packing capacity exceeded')
    return wire

def stage_wire(images):
    c.require(type(images) in (list, tuple) and len(images) == 3
      and all(type(raw) is bytes and 0 < len(raw) <= 1 << 20 for raw in images),
      'complete three-image Safe Core stage required')
    wire = struct.pack('<8s3Q', b'HIAEBPK1', *map(len, images)) + b''.join(images)
    c.require(len(wire) <= 1 << 20, 'original stage packing capacity exceeded')
    return wire

def outer_wire(images):
    c.require(type(images) in (list, tuple) and len(images) == 7
      and all(type(raw) is bytes and 0 < len(raw) <= 1 << 20 for raw in images),
      'complete seven individually bounded proof components required')
    wire = struct.pack('<8Q', MAGIC, *map(len, images)) + b''.join(images)
    c.require(len(wire) <= 64 + PACK_LIMIT, 'original supplied-proof packing capacity exceeded')
    return wire

def stage_adapter(raw, *, proof=False):
    c.require(type(raw) is bytes and raw and type(proof) is bool,
              'explicit original Safe Core transport variant required')
    return b'.set proof_transport, 1\n' + raw if proof else raw

def check_placement(binary, binding, images):
    outer_wire(images)
    c.require(type(binary) is bytes and len(elf_header()) < len(binary) <= PACK_LIMIT,
              'complete bounded supplied-proof ELF required')
    adapter_digest, stub_size, holes = binding
    c.require(len(holes) == 3, 'two original call holes and role table required')
    policy, hasher, table = holes
    header = len(elf_header()); table_at = header + table
    c.require(type(stub_size) is int and type(table) is int and table >= 0
      and table % 8 == 0 and table + ROLE_TABLE <= stub_size
      and table_at + ROLE_TABLE <= len(binary), 'proof component table leaves the original adapter')
    body = bytearray(); starts = []
    for image in images:
        body.extend(bytes(-(stub_size + len(body)) % 8))
        starts.append(len(body)); body.extend(image)
    for index, (offset, image) in enumerate(zip(starts[2:], images[2:], strict=True)):
        c.require(struct.unpack_from('<2Q', binary, table_at + 16 * index)
          == (stub_size + offset - table, len(image)),
          'native packer changed a complete proof component boundary')
    masked = bytearray(binary)
    masked[table_at:table_at + ROLE_TABLE] = bytes(ROLE_TABLE)
    verify_adapter(masked, body, (adapter_digest, stub_size, (policy, hasher)), entries=starts[:2])

def pack_stage(session, label, packer, wire):
    fixed_name(label)
    path, raw = packer
    c.require(label not in session.stages and type(wire) is bytes and 0 < len(wire) <= 1 << 20,
              'unique original one-MiB native packing stage required')
    if session.execute:
        c.modules()[0].compiler_api.compile_stage(session.folder, label, path, wire,
                                                 output_extension='.elf')
    product, binary, receipt, files = c.native_stage(session.capture, session.folder, label,
        path, raw, wire, c.digest(session.held['tools/hia_selfhost_child.py']), extension='.elf')
    session.expected.update(Path(row['path']).name for row in files.values())
    session.stages[label] = {'source': None, 'input': {'bytes': len(wire), 'sha256': c.digest(wire)},
        'predecessor': c.pin(path, raw), 'image': c.pin(product, binary),
        'receipt': receipt, 'files': files}
    return binary

def construct(session):
    policy = session.compile('proof-policy', POLICY)
    hasher = session.compile('proof-hasher', HASH)
    packer = session.compile('proof-packer', PACKER)
    core = session.compile('subject-core', SUBJECT[0])
    formatter = session.compile('subject-formatter', SUBJECT[1])
    subject_packer = session.compile('subject-packer', SUBJECT[2])
    subject = pack_stage(session, 'subject-executable', subject_packer,
                         subject_wire(core[1], formatter[1]))
    inspect_executable(subject)
    c.require(subject.count(core[1]) == 1 and subject.count(formatter[1]) == 1,
              'proof-subject executable changed its current kernel or formatter')
    session.publish('hia-core-proof-subject', subject)
    components = [policy[1], hasher[1], subject]
    for (role, names), target in zip(STAGES.items(), STAGE_PRODUCTS, strict=True):
        proof = role == 'obligation'
        selected_packer = OBLIGATION_PACKER if proof else STAGE_PACKER
        binding = read_adapter_binding(session.held[selected_packer],
                        stage_adapter(session.held[STAGE_ADAPTER], proof=proof), calls=3)
        images = {name: session.compile(role + '-' + name, source)
                  for name, source in zip(('binder', 'elf', 'wire'), names, strict=True)}
        compiled_packer = session.compile(role + '-packer', selected_packer)
        payloads = {name: pair[1] for name, pair in images.items()}
        binary = pack_stage(session, role + '-executable', compiled_packer,
                             stage_wire(tuple(payloads.values())))
        verify_placement(binary, binding, payloads)
        inspect_executable(binary)
        session.publish(target, binary); components.append(binary)
    binding = read_adapter_binding(session.held[PACKER], session.held[ADAPTER], calls=3)
    binary = session.call('proof-executable', 'safe-seven-pack', *packer, outer_wire(components))
    check_placement(binary, binding, components)
    inspection = inspect_executable(binary)
    session.publish(PRODUCT, binary)
    return {'ordered_components': ['policy', 'hasher', 'subject', *STAGES],
      'complete_component_sha256': [c.digest(raw) for raw in components],
      'complete_elf': inspection, 'native_source_compilations': 22,
      'original_one_mib_packer_calls': 5, 'original_eight_mib_packer_calls': 1,
      'subject_wire': 'HIACPS01', 'stage_wire': 'HIAEBPK1', 'package_wire': 'HIAPKP01',
      'role_table_bytes': ROLE_TABLE, 'core_cli_options_modified': False,
      'proof_subject_compiled_from_current_kernel': True, 'proof_result_qualified': False}

@dataclass(frozen=True)
class SafeProduct:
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
        report = session.finish('safe', details)
        report['product'] = session.products[PRODUCT]
        return SafeProduct(session.folder, context, compiler, cold_report,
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
