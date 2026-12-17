"""Native graph -> frontend -> object -> linker for all original 126 bodies.

The original whole Core is verified after native graph resolution and before
module emission. Host JSON, custody and the verifier remain explicit bridges.
This builds a callable compiler; it does not execute it or qualify a cold run.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace_v5 import HERE, REPO, SOURCE_ROOT
from native_transport_v5 import ExperimentalImageSelection, unpack_linked, public_entry_symbol
from generate_compiler_module_v5_transport import INPUT_SCHEMA
from run_native_admission import ORIGINAL_SOURCE
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_core_module_graph_native import encode_workspace, RESULT, NONE, CoreModuleRejected
from hepta.hia_native_helpers import _read, _decode, native_helpers_scope_active
from audit_full_compiler_gap import components, partition

SOURCE_FILES = (
    'experiments/hia_compiler_modules_v5/workspace_v5.py',
    'experiments/hia_compiler_modules_v5/native_transport_v5.py',
    'experiments/hia_compiler_modules_v5/run_native_pipeline.py',
    'experiments/hia_compiler_modules_v5/run_native_admission.py',
    'experiments/hia_compiler_modules_v5/generate_compiler_module_v5.py',
    'experiments/hia_compiler_modules_v5/generate_compiler_module_v5_transport.py',
    'experiments/hia_compiler_modules_v4/audit_full_compiler_gap.py',
    'experiments/hia_compiler_modules_v4/generate_compiler_module_v4.py',
    'experiments/hia_compiler_modules_v4/workspace.py',
    'hepta/hia_agent_assembly.py', 'hepta/hia_program.py', 'hepta/hia_schema.py',
    'tools/generate_hia_selfhost.py', 'tools/hia_selfhost_limits.py',
    'hepta/hia_core_module_graph_native.py', 'hepta/hia_core_module_graph_image.py',
    'hepta/hia_native_helpers.py', 'hepta/hia_json_preflight_native.py',
    'hepta/hia_json_decode_native.py', 'tools/hia_selfhost_process_owner.py',
    'tools/hia_selfhost_child.py', 'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/core_module_graph.hepta',
)


def digest(raw):
    return sha256(raw).hexdigest()


def write_json(path, document):
    raw = (json.dumps(document, indent=2, sort_keys=True) + '\n').encode()
    with path.open('xb') as stream:
        stream.write(raw)
    return digest(raw)


def pins():
    paths = {REPO / name for name in SOURCE_FILES}
    # Include the verifier's implementation modules, not just its public gate.
    paths.update((REPO / 'hepta').glob('hia_program*.py'))
    return {str(path): digest(path.read_bytes()) for path in sorted(paths)}


def original_workspace():
    raw = (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()
    if digest(raw) != ORIGINAL_SOURCE:
        raise ValueError('original classic compiler source identity differs')
    checked = assemble_program(raw)
    original = checked.as_dict()
    by_name = {fn['name']: fn for fn in original['functions']}
    calls = {name: sorted({op['attrs']['function'] for b in fn['blocks'] for op in b['ops'] if op['op'] == 'call'},
                         key=lambda n: int(n[1:])) for name, fn in by_name.items()}
    workspace, budgets = partition(original, calls, components(calls), 4)
    return checked, workspace, budgets


def admit_original_graph(native, workspace, original):
    wire, frozen, definitions, callsites, _raw = encode_workspace(workspace)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from('<10Q', wire)
    result = native.run(wire)
    if len(result) != 64 + 8 * (nm + ni + nc + nx):
        raise ValueError('native complete graph result extent differs')
    if struct.unpack_from('<8Q', result) != (RESULT, nm, nf, ni, nc, nx, 3, 0):
        raise ValueError('native complete graph header differs')
    order = struct.unpack_from('<' + str(nm) + 'Q', result, 64)
    targets = struct.unpack_from('<' + str(ni + nc) + 'Q', result, 64 + 8 * nm)
    public = struct.unpack_from('<' + str(nx) + 'Q', result, 64 + 8 * (nm + ni + nc))
    if tuple(order) != (0, 1, 2, 3) or any(t >= nf for t in targets) or any(t != NONE and t >= nf for t in public):
        raise ValueError('native complete graph indices/order differ')
    if [definitions[t]['name'] for t in public if t != NONE] != ['f0']:
        raise ValueError('native graph public compiler entry differs')
    owners = {fn['name']: module['core']['module'] for module in frozen['modules'] for fn in module['core']['functions']}
    imports = [item for module in frozen['modules'] for item in module['imports']]
    for item, target in zip(imports, targets[:ni], strict=True):
        name = definitions[target]['name']
        if name != item['symbol'] or owners[name] != item['module']:
            raise ValueError('native graph selected a different imported definition')
    for (fi, bi, oi), target in zip(callsites, targets[ni:], strict=True):
        if definitions[fi]['blocks'][bi]['ops'][oi]['attrs']['function'] != definitions[target]['name']:
            raise ValueError('native graph selected a different original call target')
    resolved = sorted(deepcopy(definitions), key=lambda fn: int(fn['name'][1:]))
    if resolved != original.as_dict()['functions']:
        raise ValueError('native graph function body or identity changed')
    whole = verify_program({'schema': original.as_dict()['schema'], 'module': 'selfhost', 'functions': resolved})
    if whole.sha256 != original.sha256:
        raise ValueError('complete resolved Core differs from original admission')
    return wire, result, whole, {'modules': nm, 'functions': nf, 'imports': ni, 'calls': nc,
                                'exports': nx, 'module_order': list(order),
                                'whole_original_Core_sha256': whole.sha256,
                                'facts_sha256': digest(wire), 'result_sha256': digest(result),
                                'all_original_bodies_unchanged': True}


def module_wire(module, definitions, public):
    core = deepcopy(module['core'])
    if public: core['exports'] = ['f0']
    imports = []
    for item in module['imports']:
        fn = definitions[item['symbol']]
        imports.append(item | {'params': [p['type'] for p in fn['params']],
                               'returns': fn['returns'], 'effects': fn['effects']})
    doc = {'schema': INPUT_SCHEMA, 'imports': imports,
           'exports': [{'local': name, 'symbol': name} for name in module['exports']], 'core': core}
    return json.dumps(doc, separators=(',', ':')).encode()


def graph_controls(workspace):
    missing = deepcopy(workspace)
    next(module for module in missing['modules'] if module['imports'])['imports'][0]['module'] = 'missing_owner'
    yield 'missing_import_owner', missing
    private = deepcopy(workspace)
    item = next(module for module in private['modules'] if module['imports'])['imports'][0]
    next(m for m in private['modules'] if m['core']['module'] == item['module'])['exports'].remove(item['symbol'])
    yield 'private_import', private
    cycle = deepcopy(workspace)
    for name, other, own, target in (('unused_a', 'unused_b', 'fa', 'fb'), ('unused_b', 'unused_a', 'fb', 'fa')):
        fn = {'name': own, 'params': [], 'returns': ['u64'], 'effects': [], 'entry': 'b0',
              'blocks': [{'id': 'b0', 'params': [], 'ops': [{'op': 'const', 'args': [],
                         'out': [{'name': 'v0', 'type': 'u64'}], 'attrs': {'value': 0}}],
                          'term': {'op': 'ret', 'values': ['v0']}}]}
        cycle['modules'].append({'core': {'schema': workspace['modules'][0]['core']['schema'],
                                         'module': name, 'functions': [fn]},
                                 'imports': [{'alias': 'peer', 'module': other, 'symbol': target}], 'exports': [own]})
    yield 'unused_module_cycle', cycle


def child(request_path, expected_sha):
    if not sys.flags.isolated or not sys.dont_write_bytecode or native_helpers_scope_active():
        raise ValueError('isolated explicit native v5 worker required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request = _read(request_path, 65536)
    if digest(request.raw) != expected_sha:
        raise ValueError('native pipeline request identity differs')
    value = _decode(request.raw)
    if (set(value) != {'schema', 'source_pins', 'selections', 'admission_directory', 'admission_sha256'}
            or value['schema'] != 'hepta.audit.compiler-v5-native-pipeline-request.v1'
            or value['source_pins'] != pins() or set(value['selections']) != {'object', 'frontend', 'linker', 'graph'}):
        raise ValueError('native pipeline request contract differs')
    snapshots = [(_read(Path(path), 2 << 20), 2 << 20) for path in value['source_pins']]
    output = request_path.parent
    admission_dir = Path(value['admission_directory'])
    admission = _read(admission_dir / 'summary.json', 262144)
    if digest(admission.raw) != value['admission_sha256']:
        raise ValueError('native object observation differs')
    prior = _decode(admission.raw)
    if (prior.get('status') != 'V5_ORIGINAL_BODIES_AND_MODULE_OBJECT_ADMISSION_PASS'
            or len(prior['function_objects']) != 126 or len(prior['module_objects']) != 4
            or prior['emitted_objects_executed_or_linked'] is not False):
        raise ValueError('retained complete-module native admission required')
    snapshots.append((admission, 262144))
    owners = {role: ExperimentalImageSelection(role, selected['path'], selected['sha256'])
              for role, selected in value['selections'].items()}
    original, workspace, budgets = original_workspace()
    wire, result, whole, graph_record = admit_original_graph(owners['graph'].native, workspace, original)
    (output / 'graph.facts.bin').write_bytes(wire)
    (output / 'graph.result.bin').write_bytes(result)
    write_json(output / 'workspace.json', workspace)
    # This gate precedes every frontend and producer call. Native HIA chose all
    # original targets; the whole Core was then independently verified.
    definitions = {fn['name']: fn for fn in whole.as_dict()['functions']}
    rows, objects = [], []
    for index in graph_record['module_order']:
        module = workspace['modules'][index]; name = module['core']['module']
        wire = module_wire(module, definitions, name == workspace['entry'])
        (output / (name + '.wire.json')).write_bytes(wire)
        frame = owners['frontend'].native.pack_module(wire, output_profile='elf' if name == workspace['entry'] else 'flat')
        (output / (name + '.native.packet')).write_bytes(frame)
        reference_frame = _read(admission_dir / (name + '.input.bin'), 1 << 20)
        if frame != reference_frame.raw:
            raise AssertionError('native frontend differs from actual independently framed original module: ' + name)
        obj = owners['object'].native.emit_module(frame)
        reference_obj = _read(admission_dir / (name + '.o'), 1 << 20)
        if obj != reference_obj.raw or digest(obj) != prior['module_objects'][index]['object_sha256']:
            raise AssertionError('native complete module object changed: ' + name)
        snapshots += [(reference_frame, 1 << 20), (reference_obj, 1 << 20)]
        (output / (name + '.native.o')).write_bytes(obj)
        objects.append(obj)
        rows.append({'module': name, 'wire_sha256': digest(wire), 'packet_sha256': digest(frame),
                     'object_sha256': digest(obj), 'object_bytes': len(obj),
                     'native_frontend_equals_independent_frame': True, 'native_object_equals_prior_native_observation': True})
    objects = tuple(objects)
    payload = owners['linker'].native.link(objects, 'f0')
    image, descriptor, abi = unpack_linked(payload, objects, public_entry_symbol('f0'))
    (output / 'f0.native.linked').write_bytes(payload)
    (output / 'f0.native.elf').write_bytes(image)
    (output / 'f0.native.abi').write_bytes(descriptor)
    controls = []
    for name, candidate in graph_controls(workspace):
        facts = encode_workspace(candidate)[0]
        (output / ('refuse_' + name + '.facts.bin')).write_bytes(facts)
        try:
            owners['graph'].native.run(facts)
        except CoreModuleRejected as error:
            controls.append({'case': name, 'rejected_by': 'native_graph', 'error': str(error), 'input_sha256': digest(facts)})
        else:
            raise AssertionError('native graph accepted malformed workspace: ' + name)
    good_wire = module_wire(workspace['modules'][1], definitions, False)
    malformed = json.loads(good_wire); malformed['schema'] = 'hepta.hia.comp-json.v4'
    for name, document in [('old_frontend_schema', malformed)]:
        wire = json.dumps(document, separators=(',', ':')).encode()
        (output / ('refuse_' + name + '.wire.json')).write_bytes(wire)
        try: owners['frontend'].native.pack_module(wire)
        except ValueError as error: controls.append({'case': name, 'rejected_by': 'native_frontend', 'error': str(error)})
        else: raise AssertionError('native frontend accepted the old profile')
    old_object = bytearray(objects[0]); struct.pack_into('<I', old_object, 48, int.from_bytes(b'HCC4', 'little'))
    (output / 'refuse_old_object.o').write_bytes(old_object)
    try: owners['linker'].native.link((bytes(old_object), *objects[1:]), 'f0')
    except ValueError as error: controls.append({'case': 'old_object_flags', 'rejected_by': 'native_linker', 'error': str(error)})
    else: raise AssertionError('native linker accepted the old object profile')
    for selected in owners.values(): selected.check()
    for original_file, maximum in snapshots:
        if _read(original_file.path, maximum) != original_file:
            raise ValueError('native pipeline retained file changed')
    if _read(request_path, 65536) != request:
        raise ValueError('native pipeline request changed')
    report = {'schema': 'hepta.audit.compiler-v5-native-pipeline.v1',
              'status': 'V5_FULL_ORIGINAL_COMPILER_NATIVE_GRAPH_FRONTEND_OBJECT_LINK_PASS',
              'graph': graph_record, 'modules': rows, 'entry': abi, 'controls': controls,
              'linked_payload_sha256': digest(payload), 'linked_payload_bytes': len(payload),
              'linked_image_bytes': len(image), 'source_pins': value['source_pins'],
              'owner_identities': {role: owner.identity for role, owner in owners.items()},
              'native_calls': 1 + 2 * len(rows) + 1 + len(controls),
              'host_whole_Core_admission_retained': True, 'retained_inputs_unchanged': True,
              'linked_entry_executed': False, 'full_cold_qualification_passed': False,
              'production_activated': False, 'full_compiler_selfhosting_qualified': False}
    write_json(output / 'native-result.json', report)
    print(json.dumps({'status': report['status'], 'native_calls': report['native_calls'], 'image_bytes': len(image)}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path)
    parser.add_argument('--request-sha256')
    parser.add_argument('--selections', type=Path)
    parser.add_argument('--admission', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256); return
    if args.selections is None or args.admission is None or args.output is None:
        raise ValueError('explicit selections, original native admission and fresh output are required')
    output = args.output.resolve(); output.mkdir(mode=0o700, parents=True, exist_ok=False)
    selections = _decode(args.selections.read_bytes())
    request = {'schema': 'hepta.audit.compiler-v5-native-pipeline-request.v1', 'source_pins': pins(),
               'selections': selections['selections'], 'admission_directory': str(args.admission.resolve()),
               'admission_sha256': digest((args.admission / 'summary.json').read_bytes())}
    path = output / 'request.json'; request_sha = write_json(path, request)
    from tools.hia_selfhost_process_owner import run_owned
    result = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child', str(path),
                        '--request-sha256', request_sha], cwd=output,
                       env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1',
                            'HIA_COMPILER_MODULE_V4_OUTPUT': os.environ['HIA_COMPILER_MODULE_V4_OUTPUT'],
                            'HIA_COMPILER_MODULE_V5_OUTPUT': str(HERE)},
                       stdout_path=output / 'child.stdout.raw', stderr_path=output / 'child.stderr.raw',
                       receipt_path=output / 'owner.json', qualification_seconds=20)
    passed = (result['exit_observed_before_deadline'] and not result['timed_out']
              and result['cleanup']['complete'] and result['cleanup']['observed_echild'] and result.get('returncode') == 0)
    write_json(output / 'experiment.json', {'status': 'PASS' if passed else 'FAIL', 'owner': result,
                                           'full_cold_qualification_passed': False, 'production_activated': False})
    print(json.dumps({'status': 'PASS' if passed else 'FAIL', 'returncode': result.get('returncode'),
                      'timed_out': result['timed_out']}))
    if not passed:
        print((output / 'child.stderr.raw').read_text()[-5000:])
        raise SystemExit(1)


if __name__ == '__main__':
    main()
