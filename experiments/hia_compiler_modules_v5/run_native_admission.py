"""Execute the explicit v5 producer, never its emitted compiler objects.

This records original-function and complete-module object admission, typed
public-wrapper construction, and malformed-source refusals under unchanged
native child limits. It does not link objects or qualify full selfhosting.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

from workspace_v5 import HERE, REPO, SOURCE_ROOT
from generate_compiler_module_v5 import MAGIC, ELF_FLAGS, PROFILE, base, counts
sys.path.insert(0, str(REPO))
from hepta.hia_agent_assembly import assemble_program, _render_assembly_document
from tools.qualify_hia_selfhost import compile_stage, invoke
sys.path.insert(0, str(REPO / 'experiments/hia_compiler_modules_v4'))
from audit_full_compiler_gap import components, partition

LIMIT = 1 << 20
PINNED_CLASSIC = '322c895f35383a953b1bddf9f4bb233c72c63502a23143c88ef90a6efb4dc918'
ORIGINAL_SOURCE = 'aa97df7c4e635a6723ed4074f1b794ec8a2beab920754d055b8181ed94ac5b8c'


def digest(value):
    return sha256(value).hexdigest()


def packet(document, functions, *, module, exports, public=(), import_owners=None):
    original = {fn['name']: fn for fn in document['functions']}
    local = {fn['name'] for fn in functions}
    imported = sorted({op['attrs']['function'] for fn in functions for block in fn['blocks']
                       for op in block['ops'] if op['op'] == 'call' and op['attrs']['function'] not in local},
                      key=lambda name: int(name[1:]))
    core = {'schema': document['schema'], 'module': module, 'functions': deepcopy(functions)}
    if public:
        core['exports'] = list(public)
    source = _render_assembly_document(core).encode()
    result = bytearray(struct.pack('<8Q', MAGIC, 5, len(module), len(imported), len(exports),
                                   len(source), 0, 0) + module.encode())
    for name in imported:
        fn = original[name]; types = [base.TYPES[p['type']] for p in fn['params']]
        owner = (import_owners[name] if import_owners is not None else 'original_compiler_peers').encode()
        symbol = name.encode()
        result.extend(struct.pack('<22Q', len(symbol), len(owner), len(symbol), len(types),
                                  base.TYPES[fn['returns'][0]], *types, *([0] * (16 - len(types))), 14))
        result.extend(symbol + owner + symbol)
    for name in exports:
        encoded = name.encode()
        result.extend(struct.pack('<2Q', len(encoded), len(encoded)) + encoded + encoded)
    result.extend(source)
    return bytes(result)


def controls(document):
    by_name = {fn['name']: fn for fn in document['functions']}
    tail = deepcopy(by_name['f45'])
    tail_block = next(b for b in tail['blocks'] if any(op['op'] == 'call' and op['attrs']['function'] == 'f45' for op in b['ops']))
    call = next(op for op in tail_block['ops'] if op['op'] == 'call' and op['attrs']['function'] == 'f45')

    def altered_tail(label, transform):
        fn = deepcopy(tail); block = next(b for b in fn['blocks'] if b['id'] == tail_block['id'])
        item = next(op for op in block['ops'] if op['op'] == 'call' and op['attrs']['function'] == 'f45')
        transform(fn, block, item)
        return label, fn, False

    yield altered_tail('refuse_tail_duplicate_mut_origin', lambda fn, b, op: op['args'].__setitem__(1, op['args'][0]))
    yield altered_tail('refuse_tail_swapped_mut_origins', lambda fn, b, op: op['args'].__setitem__(slice(0, 2), list(reversed(op['args'][:2]))))
    yield altered_tail('refuse_tail_followed_by_operation', lambda fn, b, op: b['ops'].append(
        {'op': 'const', 'args': [], 'out': [{'name': 'v2047', 'type': 'u64'}], 'attrs': {'value': 0}}))
    yield altered_tail('refuse_tail_return_other_SSA', lambda fn, b, op: b['term'].__setitem__('values', [op['args'][-1]]))
    fn = deepcopy(tail)
    branch = next(b['term'] for b in fn['blocks'] if b['term']['op'] == 'jump')
    branch['args'][:2] = list(reversed(branch['args'][:2]))
    yield 'refuse_CFG_swapped_mut_origins', fn, False
    fn = deepcopy(tail)
    normal = next(op for b in fn['blocks'] for op in b['ops'] if op['op'] == 'call' and op['attrs']['function'] == 'f25')
    normal['args'][1] = normal['args'][0]
    yield 'refuse_normal_call_duplicate_mut_origin', fn, False
    fn = deepcopy(tail)
    normal = next(op for b in fn['blocks'] for op in b['ops'] if op['op'] == 'call' and op['attrs']['function'] == 'f25')
    normal['args'][:2] = list(reversed(normal['args'][:2]))
    yield 'accept_normal_call_independent_mut_swap', fn, True
    fn = deepcopy(by_name['f103'])
    block = next(b for b in fn['blocks'] if b['id'] == 'b18')
    if block['ops'][7]['op'] != 'compare.ne':
        raise ValueError('pinned bool comparison site changed')
    block['ops'][7]['op'] = 'compare.lt'
    yield 'refuse_ordered_bool_comparison', fn, False
    fn = deepcopy(by_name['f0']); fn['params'][0]['type'] = 'mutbuf'
    yield 'refuse_three_mutable_formals', fn, False
    fn = deepcopy(by_name['f30']); fn['params'][1]['type'] = 'readbuf'
    yield 'refuse_two_readonly_formals', fn, False
    fn = deepcopy(by_name['f30'])
    block = next(b for b in fn['blocks'] if any(op['op'] == 'buffer.len' for op in b['ops']))
    item = next(op for op in block['ops'] if op['op'] == 'buffer.len')
    at = block['ops'].index(item)
    block['ops'].insert(at, {'op': 'const', 'args': [], 'out': [{'name': 'v2047', 'type': 'u64'}], 'attrs': {'value': 0}})
    item['args'] = ['v2047']
    yield 'refuse_scalar_as_buffer_authority', fn, False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--classic-image', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--parts', type=int, choices=(2, 4), default=4)
    parser.add_argument('--reuse-native-compilation', type=Path)
    args = parser.parse_args()
    output = args.output.resolve(); output.mkdir(parents=True, exist_ok=False)
    classic = args.classic_image.resolve()
    if digest(classic.read_bytes()) != PINNED_CLASSIC:
        raise ValueError('explicit retained classic native compiler identity differs')
    source = (HERE / 'compiler_module_v5.hepta').read_bytes()
    authored = json.loads((HERE / 'source_report.json').read_bytes())
    if digest(source) != authored['source_sha256'] or counts(assemble_program(source).as_dict()) != authored['after']:
        raise ValueError('generated v5 source report differs')
    raw_original = (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    if digest(raw_original) != ORIGINAL_SOURCE:
        raise ValueError('classic compiler body source changed')
    original = assemble_program(raw_original).as_dict()
    if args.reuse_native_compilation is None:
        image, receipt = compile_stage(output, 'compiler_module_v5', classic, source)
        compilation_directory = output
    else:
        compilation_directory = args.reuse_native_compilation.resolve()
        image = compilation_directory / 'compiler_module_v5.image.bin'
        receipt = json.loads((compilation_directory / 'compiler_module_v5.receipt.json').read_bytes())
    compiled = image.read_bytes()
    if (receipt.get('status') != 'returned' or receipt.get('abi_status') != 0
            or receipt.get('source_unchanged') is not True or receipt.get('forbidden_compiler_modules_loaded') != []
            or receipt.get('artifact_sha256') != PINNED_CLASSIC
            or receipt.get('runner_sha256') != digest((REPO / 'tools/hia_selfhost_child.py').read_bytes())
            or receipt.get('input_sha256') != digest(source)
            or receipt.get('core_u32') != len(compiled) or receipt.get('produced_sha256') != digest(compiled)
            or (compilation_directory / 'compiler_module_v5.input.bin').read_bytes() != source
            or (compilation_directory / 'compiler_module_v5.output.bin').read_bytes()[:len(compiled)] != compiled):
        raise ValueError('v5 native source/image/compile-receipt custody differs')
    identity = digest(compiled)
    summary = {'schema': 'hepta.audit.classic-compiler-v5-native-admission.v1', 'profile': PROFILE,
               'source_sha256': digest(source), 'source_counts': authored['after'],
               'classic_compiler_source_sha256': ORIGINAL_SOURCE,
               'seed_image_sha256': PINNED_CLASSIC, 'seed_complete_cold_qualified': False,
               'native_image_sha256': identity, 'native_image_bytes': len(compiled),
               'native_compile_receipt_sha256': digest((compilation_directory / 'compiler_module_v5.receipt.json').read_bytes()),
               'native_compilation_directory': str(compilation_directory),
               'native_compilation_reused': args.reuse_native_compilation is not None,
               'function_objects': [], 'module_objects': [], 'controls': [],
               'emitted_objects_executed_or_linked': False, 'full_compiler_selfhosting_qualified': False}

    def case(label, frame, expected):
        if image.read_bytes() != compiled or (HERE / 'compiler_module_v5.hepta').read_bytes() != source:
            raise ValueError('selected v5 input identity changed')
        record, emitted = invoke(output, label, image, frame)
        if (record.get('status') != 'returned' or record.get('abi_status') != 0
                or record.get('source_unchanged') is not True or record.get('forbidden_compiler_modules_loaded') != []):
            raise AssertionError({'case': label, 'receipt': record})
        size = record['core_u32']; accepted = 64 <= size <= LIMIT
        if accepted:
            obj = emitted[:size]
            if (obj[:7] != b'\x7fELF\x02\x01\x01' or struct.unpack_from('<HHI', obj, 16) != (1, 62, 1)
                    or struct.unpack_from('<I', obj, 48)[0] != ELF_FLAGS
                    or emitted[size:] != b'\xa5' * (LIMIT - size)):
                raise AssertionError('v5 object shape or untouched output tail differs')
            (output / (label + '.o')).write_bytes(obj)
        elif size not in (0xffffffff, 0xfffffffe) or emitted != b'\xa5' * LIMIT:
            raise AssertionError('v5 refusal encoding or untouched output differs')
        result = {'case': label, 'accepted': accepted, 'expected_accepted': expected,
                  'core_u32': size, 'workspace_error': record['workspace_header']['40'],
                  'packet_sha256': digest(frame), 'receipt_sha256': digest((output / (label + '.receipt.json')).read_bytes())}
        if accepted: result.update(object_bytes=size, object_sha256=digest(obj))
        if accepted != expected:
            (output / 'failed_case.json').write_text(json.dumps(result, indent=2) + '\n')
            raise AssertionError(result)
        return result

    for fn in original['functions']:
        frame = packet(original, [fn], module='audit_' + fn['name'], exports=[fn['name']])
        summary['function_objects'].append(case(fn['name'], frame, True))
        (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    by_name = {fn['name']: fn for fn in original['functions']}
    graph = {name: sorted({op['attrs']['function'] for b in fn['blocks'] for op in b['ops'] if op['op'] == 'call'},
                          key=lambda n: int(n[1:])) for name, fn in by_name.items()}
    workspace, budgets = partition(original, graph, components(graph), args.parts)
    for module in workspace['modules']:
        core = module['core']; public = ['f0'] if any(fn['name'] == 'f0' for fn in core['functions']) else []
        import_owners = {item['alias']: item['module'] for item in module['imports']}
        frame = packet(original, core['functions'], module=core['module'], exports=module['exports'], public=public,
                       import_owners=import_owners)
        summary['module_objects'].append(case(core['module'], frame, True))
        (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    summary['module_budgets'] = budgets
    for label, fn, expected in controls(original):
        summary['controls'].append(case(label, packet(original, [fn], module='control', exports=[fn['name']]), expected))
        (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    wrong_public = packet(original, [by_name['f30']], module='control', exports=['f30'], public=['f30'])
    summary['controls'].append(case('refuse_v4_public_signature', wrong_public, False))
    old_version = bytearray(packet(original, [by_name['f39']], module='control', exports=['f39']))
    struct.pack_into('<Q', old_version, 8, 4)
    summary['controls'].append(case('refuse_v4_packet_version', bytes(old_version), False))
    if image.read_bytes() != compiled or digest(classic.read_bytes()) != PINNED_CLASSIC:
        raise ValueError('native owner or seed changed')
    summary['status'] = 'V5_ORIGINAL_BODIES_AND_MODULE_OBJECT_ADMISSION_PASS'
    summary['native_calls'] = 1 + len(summary['function_objects']) + len(summary['module_objects']) + len(summary['controls'])
    summary['native_calls_this_invocation'] = summary['native_calls'] - int(args.reuse_native_compilation is not None)
    (output / 'summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps({key: summary[key] for key in ('status', 'native_calls', 'native_image_bytes', 'native_image_sha256')}))
    print(json.dumps({'original_functions': len(summary['function_objects']),
                      'module_objects': [(row['case'], row['object_bytes']) for row in summary['module_objects']],
                      'control_cases': len(summary['controls'])}))


if __name__ == '__main__':
    main()
