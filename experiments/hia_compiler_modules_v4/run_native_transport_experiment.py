"""Run the actual v4 frontend/object/linker under the existing process owner.

This is an explicit development experiment. A timed-out cold report stays
timed out; the output is never an installation or release selection.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import resource
import struct
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace import HERE, REPO, SOURCE_ROOT
sys.path.insert(0, str(REPO))
from native_transport import (
    ExperimentalImageSelection, SELECTION_SCHEMA, ROLES, GRAPH_ROLE, ELF_FLAGS,
    unpack_linked, public_entry_symbol, role_source,
)
from generate_compiler_module_v4_transport import INPUT_SCHEMA
from closure_fixture import closure, graph_admit, packet
from hepta.hia_native_helpers import _decode, _read
from native_graph import graph_admit_native, malformed_graphs
from hepta.hia_core_module_graph_native import encode_workspace, CoreModuleRejected

MODULES = ('compiler_state', 'compiler_types', 'compiler_names', 'compiler_exports')
SOURCE_FILES = (
    'experiments/hia_compiler_modules_v4/native_transport.py',
    'experiments/hia_compiler_modules_v4/run_native_transport_experiment.py',
    'experiments/hia_compiler_modules_v4/workspace.py',
    'experiments/hia_compiler_modules_v4/closure_fixture.py',
    'experiments/hia_compiler_modules_v4/native_graph.py',
    'experiments/hia_compiler_modules_v4/generate_compiler_module_v4.py',
    'experiments/hia_compiler_modules_v4/generate_compiler_module_v4_transport.py',
    'hepta/hia_json_preflight_native.py', 'hepta/hia_json_decode_native.py',
    'hepta/hia_native_helpers.py', 'tools/hia_selfhost_process_owner.py',
    'tools/hia_selfhost_child.py', 'examples/hia_bootstrap/selfhost.hepta',
    'hepta/hia_core_module_graph_native.py', 'hepta/hia_core_module_graph_image.py',
    'examples/hia_bootstrap/core_module_graph.hepta',
)


def digest(raw):
    return sha256(raw).hexdigest()


def write_json(path, value):
    raw = (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()
    with path.open('xb') as stream:
        stream.write(raw)
    return digest(raw)


def bind_inputs():
    paths = [HERE / name for name in (
        'closure_workspace.json', 'closure.core.json', 'closure_fixture.json', 'f121.reference.linked',
        *(module + '.packet' for module in MODULES),
        *(module + '.reference.o' for module in MODULES))]
    paths.extend(REPO / name for name in SOURCE_FILES)
    return {str(path): digest(path.read_bytes()) for path in paths}


def prepare(output, *, native_graph=False):
    old = _decode((HERE / 'native-compiler-experiment/experiment.json').read_bytes())
    transport = _decode((HERE / 'native-transport-compile/experiment.json').read_bytes())
    if (old.get('status') != 'SCRATCH_NATIVE_OBJECT_BYTE_AGREEMENT_PASS'
            or transport.get('status') != 'SCRATCH_NATIVE_TRANSPORT_COMPILE_PASS'
            or old.get('compiler', {}).get('B3', {}).get('image_sha256') != transport.get('compiler_sha256')
            or old.get('compiler_source_sha256') != transport.get('compiler_source_sha256')
            or old.get('production_activated') is not False
            or old.get('experiment_source_admitted_by_cold_contract') is not False
            or transport.get('output_images_invoked') is not False):
        raise ValueError('the original frozen native compilation experiment is required')
    compiler_sha = transport['compiler_sha256']
    roles = dict(ROLES)
    if native_graph:
        from tools.qualify_hia_selfhost import compile_stage, CAPACITY, NATIVE_OBSERVER
        compiler = Path(old['compiler_path'])
        if digest(compiler.read_bytes()) != compiler_sha or CAPACITY != 1 << 20 or NATIVE_OBSERVER is not None:
            raise ValueError('unchanged graph compiler image and capacity required')
        graph_output = output / 'graph-compile'
        graph_output.mkdir()
        graph_source = role_source('graph').read_bytes()
        _image, receipt = compile_stage(graph_output, GRAPH_ROLE[1], compiler, graph_source)
        if role_source('graph').read_bytes() != graph_source:
            raise ValueError('native graph source changed during compilation')
        write_json(graph_output / 'experiment.json', {
            'schema': 'hepta.audit.compiler-native-graph-compile.v1',
            'source_sha256': digest(graph_source), 'receipt': receipt,
            'compiler_sha256': compiler_sha, 'ordinary_compiler_capacity': CAPACITY,
            'full_cold_qualification_passed': False, 'production_activated': False})
        roles['graph'] = GRAPH_ROLE
    selections = {}
    for role, (stem, case, _factory) in roles.items():
        source = role_source(role).read_bytes()
        if role != 'graph' and source != (HERE / (stem + '.hepta')).read_bytes():
            raise ValueError('generated and shipped v4 source differ')
        owner = 'native-compiler-experiment' if role == 'object' else 'native-transport-compile'
        owner_path = output / 'graph-compile' if role == 'graph' else HERE / owner
        receipt_path = owner_path / (case + '.receipt.json')
        image_path = owner_path / (case + '.image.bin')
        value = {'schema': SELECTION_SCHEMA, 'role': role,
                 'source_sha256': digest(source), 'compiler_sha256': compiler_sha,
                 'image_path': str(image_path), 'image_sha256': digest(image_path.read_bytes()),
                 'receipt_path': str(receipt_path), 'receipt_sha256': digest(receipt_path.read_bytes()),
                 'release_qualified': False}
        path = output / (role + '.selection.json')
        selections[role] = {'path': str(path), 'sha256': write_json(path, value)}
    return selections, {'cold_overall_status': old['cold_overall_status'],
                        'cold_report_sha256': old['cold_report_sha256'],
                        'full_cold_qualification_passed': old['full_cold_qualification_passed'],
                        'compiler_sha256': compiler_sha,
                        'compiler_source_sha256': old['compiler_source_sha256']}


def module_wire(item, definitions, public):
    expected, _source, declarations = packet(item, definitions, public=public)
    core = deepcopy(item['core'])
    if public:
        core['exports'] = item['exports']
    document = {'schema': INPUT_SCHEMA, 'imports': declarations,
                'exports': [{'local': name, 'symbol': name} for name in item['exports']], 'core': core}
    return json.dumps(document, separators=(',', ':')).encode(), expected


def child(request_path, request_sha):
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError('isolated explicit native transport child required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request = _read(request_path, 65536)
    if digest(request.raw) != request_sha:
        raise ValueError('transport request identity differs')
    value = _decode(request.raw)
    if (type(value) is not dict or set(value) != {'schema', 'selections', 'inputs', 'output', 'provenance', 'native_graph'}
            or value['schema'] != 'hepta.audit.compiler-native-transport-request.v4'
            or type(value['native_graph']) is not bool
            or set(value['selections']) != set(ROLES) | ({'graph'} if value['native_graph'] else set())
            or value['inputs'] != bind_inputs()):
        raise ValueError('transport request/input contract differs')
    output = Path(value['output'])
    if output != request_path.parent:
        raise ValueError('transport output must belong to the exact request')
    snapshots = [(snapshot, 2 << 20) for snapshot in (_read(Path(path), 2 << 20)
                                                   for path in value['inputs'])]
    owners = {role: ExperimentalImageSelection(role, selected['path'], selected['sha256'])
              for role, selected in value['selections'].items()}
    frontend, producer, linker = (owners[role].native for role in ('frontend', 'object', 'linker'))
    checked, workspace, provenance = closure()
    if (json.loads((HERE / 'closure_workspace.json').read_bytes()) != workspace
            or json.loads((HERE / 'closure.core.json').read_bytes()) != checked.as_dict()):
        raise ValueError('whole real closure differs from retained graph and source')
    graph_controls = []
    if value['native_graph']:
        resolved, graph, facts, result = graph_admit_native(workspace, native=owners['graph'].native)
        if resolved.as_dict()['functions'] != checked.as_dict()['functions']:
            raise ValueError('native graph changed the retained original closure bodies')
        reference = _decode((HERE / 'closure_fixture.json').read_bytes())['graph']
        for key in ('graph_source_sha256', 'fact_packet_sha256', 'result_sha256',
                    'module_order', 'whole_resolved_core_sha256', 'imports', 'calls', 'exports'):
            if graph[key] != reference[key]:
                raise AssertionError('native graph differs from independent Core reference: ' + key)
        (output / 'graph.facts.bin').write_bytes(facts)
        (output / 'graph.result.bin').write_bytes(result)
        for name, candidate, expected_status, reason in malformed_graphs(workspace):
            rejected_facts = encode_workspace(candidate)[0]
            try:
                owners['graph'].native.run(rejected_facts)
            except CoreModuleRejected as error:
                if str(error) != 'E_HIA_CORE_MODULE: ' + reason:
                    raise AssertionError('native graph rejection differs: ' + name) from error
                graph_controls.append({'case': name, 'status': 'REJECTED',
                                       'status_u32': expected_status, 'reason': str(error),
                                       'fact_packet_sha256': digest(rejected_facts)})
                (output / ('graph.' + name + '.facts.bin')).write_bytes(rejected_facts)
            else:
                raise AssertionError('native graph accepted malformed workspace: ' + name)
    else:
        graph = graph_admit(workspace)
        resolved = checked
    # In native mode these definitions come from admission of the whole Core
    # resolved by the actual HIA graph, before any frontend/producer invocation.
    definitions = {fn['name']: fn for fn in resolved.as_dict()['functions']}
    rows, objects = [], []
    for item in workspace['modules']:
        name = item['core']['module']
        public = name == workspace['entry']
        wire, expected = module_wire(item, definitions, public)
        if expected != (HERE / (name + '.packet')).read_bytes():
            raise ValueError('independent packet fixture differs')
        actual = frontend.pack_module(wire, output_profile='elf' if public else 'flat')
        if actual != expected:
            raise AssertionError('native HIA frontend differs from independent frame: ' + name)
        obj = producer.emit_module(actual)
        if obj != (HERE / (name + '.reference.o')).read_bytes():
            raise AssertionError('native HIA object differs from complete Core reference: ' + name)
        objects.append(obj)
        (output / (name + '.wire.json')).write_bytes(wire)
        (output / (name + '.native.packet')).write_bytes(actual)
        (output / (name + '.native.o')).write_bytes(obj)
        rows.append({'module': name, 'wire_sha256': digest(wire), 'packet_bytes': len(actual),
                     'packet_sha256': digest(actual), 'object_bytes': len(obj), 'object_sha256': digest(obj),
                     'frontend_equals_independent_frame': True, 'object_equals_complete_Core_reference': True})
    objects = tuple(objects)
    payload = linker.link(objects, provenance['entry'])
    if payload != (HERE / 'f121.reference.linked').read_bytes():
        raise AssertionError('native HIA linker differs from complete Core reference')
    image, descriptor, entry = unpack_linked(payload, objects, public_entry_symbol(provenance['entry']))
    (output / 'f121.native.linked').write_bytes(payload)
    (output / 'f121.native.elf').write_bytes(image)
    (output / 'f121.native.abi').write_bytes(descriptor)

    controls = []
    def refusal(label, exception, operation):
        try:
            operation()
        except exception as error:
            controls.append({'case': label, 'status': 'REJECTED', 'error': type(error).__name__, 'reason': str(error)})
        else:
            raise AssertionError('native negative control unexpectedly accepted: ' + label)

    valid_wire, _ = module_wire(workspace['modules'][1], definitions, False)
    refusal('old_frontend_schema', ValueError,
            lambda: frontend.pack_module(valid_wire.replace(INPUT_SCHEMA.encode(), b'hepta.hia.borrow-json.v3')))
    refusal('duplicate_json_key', ValueError,
            lambda: frontend.pack_module(b'{"schema":"wrong",' + valid_wire[1:]))
    refusal('node_budget', OverflowError, lambda: frontend.pack_module(valid_wire, max_nodes=1))
    refusal('depth_budget', OverflowError, lambda: frontend.pack_module(valid_wire, max_depth=0))
    old_object = bytearray(objects[0])
    struct.pack_into('<I', old_object, 48, int.from_bytes(b'HBC3', 'little'))
    refusal('old_linker_object_flags', ValueError, lambda: linker.link((bytes(old_object),) + objects[1:], 'f121'))
    refusal('missing_typed_import', ValueError, lambda: linker.link(objects[1:], 'f121'))
    refusal('duplicate_global_module', ValueError, lambda: linker.link((objects[0],) + objects, 'f121'))
    refusal('missing_entry', ValueError, lambda: linker.link(objects, 'absent'))
    for owner in owners.values():
        owner.check()
    for original, maximum in snapshots:
        if _read(original.path, maximum) != original:
            raise ValueError('transport source/reference input changed')
    if _read(request_path, 65536) != request:
        raise ValueError('transport request changed')
    report = {'schema': 'hepta.audit.compiler-native-transport.v4',
              'status': 'SCRATCH_NATIVE_FRONTEND_OBJECT_LINKER_AGREEMENT_PASS',
              'provenance': value['provenance'], 'closure': provenance, 'whole_graph': graph,
              'owners': {role: owner.identity for role, owner in owners.items()},
              'modules': rows, 'linked_payload_bytes': len(payload),
              'linked_payload_sha256': digest(payload), 'entry': entry, 'negative_controls': controls,
              'native_graph': value['native_graph'], 'graph_negative_controls': graph_controls,
              'native_graph_calls': 1 + len(graph_controls) if value['native_graph'] else 0,
              'native_calls': len(MODULES) * 2 + 1 + len(controls)
                              + (1 + len(graph_controls) if value['native_graph'] else 0),
              'linked_entry_executed': False, 'production_activated': False,
              'original_compiler_one_MiB_unchanged': True,
              'frontend_workspace_header_initialized': True,
              'linker_output_capacity': 8 << 20, 'linker_workspace_bytes': 16 << 20,
              'new_executable_loader': False, 'whole_compiler_modular_selfhosting': False,
              'full_cold_qualification_passed': False, 'all_input_refinement_proved': False,
              'retained_inputs_unchanged': True}
    write_json(output / 'native-result.json', report)
    print(json.dumps({'status': report['status'], 'native_calls': report['native_calls'],
                      'modules': len(rows), 'negative_controls': len(controls),
                      'linked_bytes': len(payload)}, sort_keys=True), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path)
    parser.add_argument('--request-sha256')
    parser.add_argument('--native-graph', action='store_true',
                        help='Compile and execute the real HIA graph before whole-Core/module admission')
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256)
        return
    output = HERE / 'native-transport-experiment'
    output.mkdir(mode=0o700)
    selections, provenance = prepare(output, native_graph=args.native_graph)
    request = {'schema': 'hepta.audit.compiler-native-transport-request.v4',
               'selections': selections, 'inputs': bind_inputs(), 'output': str(output),
               'provenance': provenance, 'native_graph': args.native_graph}
    request_path = output / 'request.json'
    request_sha = write_json(request_path, request)
    from tools.hia_selfhost_process_owner import run_owned
    started = time.monotonic()
    owned = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()),
                       '--child', str(request_path), '--request-sha256', request_sha],
                      cwd=output, env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1',
                                       'HIA_COMPILER_MODULE_V4_OUTPUT': str(HERE)},
                      stdout_path=output / 'child.stdout.raw', stderr_path=output / 'child.stderr.raw',
                      receipt_path=output / 'owner.json', qualification_seconds=20)
    passed = (owned['exit_observed_before_deadline'] and not owned['timed_out']
              and owned['cleanup']['complete'] and owned['cleanup']['observed_echild']
              and owned.get('returncode') == 0)
    result = {'schema': 'hepta.audit.compiler-native-transport-owner.v4',
              'status': 'PASS' if passed else 'FAILED', 'owner': owned,
              'seconds': time.monotonic() - started, 'request_sha256': request_sha,
              'production_activated': False, 'full_cold_qualification_passed': False}
    write_json(output / 'experiment.json', result)
    print((output / 'child.stdout.raw').read_text(), end='')
    if not passed:
        print((output / 'child.stderr.raw').read_text(), file=sys.stderr, end='')
        raise SystemExit('native transport owned execution did not complete cleanly')


if __name__ == '__main__':
    main()
