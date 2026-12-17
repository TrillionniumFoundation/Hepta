"""Execute 140 reachable HIA functions / 10,296 operations using v5 modules.

This is a distinct fixed experiment. It retains all per-module limits and the
native owner provenance from the complete-backend reproduction. It changes no
existing compiler fixture, production selector, language cap or proof scope.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import resource
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace_v5 import REPO, HERE
from scale_fixture import FUNCTIONS, ROUNDS, program, oracle, alias_control
from native_transport_v5 import IMAGE_ROLES, MEMORY_AUTHORITY, LIMIT, role_source, unpack_linked, public_entry_symbol
from owned_compiler_adapter import OwnedCompiler
from run_native_admission import packet
from run_native_pipeline import digest, write_json, module_wire, graph_controls
from run_owner_reproduction import source_pins as reproduction_pins, require_rebuilt_identity
from audit_full_compiler_gap import components, partition, counts
from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_agent_assembly import _render_assembly_document
from hepta.hia_core_module_graph_native import encode_workspace, RESULT, NONE, CoreModuleRejected
from hepta.hia_native_helpers import _read, _decode, native_helpers_scope_active
from hepta.hia_json_preflight_native import NativeHiaJsonImage

SCHEMA = 'hepta.audit.compiler-v5-reachable-scale.v1'


def pins():
    result = reproduction_pins()
    for name in ('scale_fixture.py', 'run_scale_experiment.py'):
        path = Path(__file__).resolve().parent / name
        result[str(path)] = digest(path.read_bytes())
    return result


def admit_graph(native, workspace, expected):
    wire, frozen, definitions, callsites, _raw = encode_workspace(workspace)
    _magic, nm, nf, ni, nc, nx, *_ = struct.unpack_from('<10Q', wire)
    result = native.run(wire)
    if len(result) != 64 + 8 * (nm + ni + nc + nx) or struct.unpack_from('<8Q', result) != (RESULT, nm, nf, ni, nc, nx, 3, 0):
        raise ValueError('native scale graph result header differs')
    order = struct.unpack_from('<' + str(nm) + 'Q', result, 64)
    targets = struct.unpack_from('<' + str(ni + nc) + 'Q', result, 64 + 8 * nm)
    public = struct.unpack_from('<' + str(nx) + 'Q', result, 64 + 8 * (nm + ni + nc))
    if order != (0, 1, 2, 3) or any(t >= nf for t in targets) or any(t != NONE and t >= nf for t in public):
        raise ValueError('native scale graph order or target is invalid')
    if [definitions[t]['name'] for t in public if t != NONE] != ['f0']:
        raise ValueError('native scale graph changed the public entry')
    owner = {fn['name']: m['core']['module'] for m in frozen['modules'] for fn in m['core']['functions']}
    imports = [i for m in frozen['modules'] for i in m['imports']]
    for item, target in zip(imports, targets[:ni], strict=True):
        name = definitions[target]['name']
        if name != item['symbol'] or owner[name] != item['module']:
            raise ValueError('native scale import selected another body')
    for (fi, bi, oi), target in zip(callsites, targets[ni:], strict=True):
        if definitions[fi]['blocks'][bi]['ops'][oi]['attrs']['function'] != definitions[target]['name']:
            raise ValueError('native scale call selected another body')
    resolved = sorted(deepcopy(definitions), key=lambda fn: int(fn['name'][1:]))
    original = expected.as_dict()
    if resolved != original['functions']:
        raise ValueError('native scale graph rewrote or omitted an original body')
    whole = verify_program({**original, 'functions': resolved})
    if whole.sha256 != expected.sha256:
        raise ValueError('resolved complete scale Core differs from original')
    return wire, result, whole, {'modules': nm, 'functions': nf, 'imports': ni, 'calls': nc,
                                'exports': nx, 'module_order': list(order),
                                'facts_sha256': digest(wire), 'result_sha256': digest(result),
                                'complete_Core_sha256': whole.sha256,
                                'all_original_bodies_unchanged': True}


def child(request_path, expected_sha):
    if not sys.flags.isolated or not sys.dont_write_bytecode or native_helpers_scope_active():
        raise ValueError('isolated explicit scale worker required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request = _read(request_path, 65536); value = _decode(request.raw)
    if (digest(request.raw) != expected_sha or set(value) != {'schema', 'source_pins', 'owners', 'owners_sha256', 'memory_authority'}
            or value['schema'] != SCHEMA or value['source_pins'] != pins() or value['memory_authority'] != MEMORY_AUTHORITY):
        raise ValueError('scale experiment request differs')
    output = request_path.parent; prior_folder = Path(value['owners'])
    prior_file = _read(prior_folder / 'native-result.json', 2 << 20)
    prior = _decode(prior_file.raw)
    prior_owner = _read(prior_folder / 'experiment.json', 65536); owner_record = _decode(prior_owner.raw)
    if (digest(prior_file.raw) != value['owners_sha256']
            or prior['status'] != 'LINKED_COMPILER_REBUILT_ALL_NATIVE_OWNERS_AND_FULL_COMPILER_PASS'
            or prior['source_pins'] != reproduction_pins() or prior['native_calls'] != 24
            or owner_record['status'] != 'PASS' or owner_record['owner']['returncode'] != 0
            or owner_record['owner']['timed_out'] or not owner_record['owner']['cleanup']['observed_echild']):
        raise ValueError('completed exact native owner reproduction is required')
    snapshots = [(_read(Path(path), 2 << 20), 2 << 20) for path in value['source_pins']]
    snapshots += [(prior_file, 2 << 20), (prior_owner, 65536)]
    old_producer = _read(prior_folder / 'f0.native.elf', LIMIT)
    if digest(old_producer.raw) != prior['producer_entry']['image_sha256']:
        raise ValueError('retained owner producer identity differs')
    snapshots.append((old_producer, LIMIT))
    owners, owner_bytes, identities = {}, {}, {}
    if {row['role'] for row in prior['components']} != {'graph', 'frontend', 'object', 'linker'}:
        raise ValueError('four unique rebuilt owners required')
    for row in prior['components']:
        role = row['role']; source = _read(role_source(role), LIMIT)
        produced = _read(prior_folder / (role + '.rebuilt.image.bin'), LIMIT)
        reference = _read(Path(row['original_owner']['image_path']), LIMIT)
        observation = prior['observations'][row['native_observation_index']]
        require_rebuilt_identity(role, source.raw, produced.raw, observation, old_producer.raw, reference.raw)
        if (digest(source.raw) != row['source_sha256'] or digest(produced.raw) != row['image_sha256']
                or len(produced.raw) != row['image_bytes'] or row['release_qualified'] is not False):
            raise ValueError('rebuilt owner metadata differs')
        snapshots += [(source, LIMIT), (produced, LIMIT), (reference, LIMIT)]
        owners[role] = IMAGE_ROLES[role][2](produced.raw, digest(produced.raw))
        owner_bytes[role] = produced.raw
        identities[role] = {'source_sha256': digest(source.raw), 'image_sha256': digest(produced.raw),
                            'image_bytes': len(produced.raw), 'from_completed_owner_reproduction': True}
    document = program(); whole = verify_program(document); document = whole.as_dict()
    inventory = counts(document)
    if inventory['functions'] != FUNCTIONS or inventory['ops'] != 10296 or not (FUNCTIONS > 128 and inventory['ops'] > 8192):
        raise AssertionError('scale fixture does not exceed both original monolithic caps')
    calls = {fn['name']: [op['attrs']['function'] for b in fn['blocks'] for op in b['ops'] if op['op'] == 'call']
             for fn in document['functions']}
    reachable, pending = set(), ['f0']
    while pending:
        name = pending.pop()
        if name not in reachable: reachable.add(name); pending.extend(calls[name])
    if reachable != set(calls) or sum(map(len, calls.values())) != FUNCTIONS - 1:
        raise AssertionError('every scale function must be reachable through its actual call')
    source = _render_assembly_document(document).encode()
    (output / 'scale_140.hepta').write_bytes(source)
    write_json(output / 'complete-core.json', document)
    workspace, budgets = partition(document, calls, components(calls), 4)
    if not all(b['fits_existing_count_and_frame_capacities'] and b['relocation_bound_within_12000'] for b in budgets['budgets']):
        raise AssertionError('a scale module exceeds the unchanged original capacity')
    facts, graph_result, checked, graph = admit_graph(owners['graph'], workspace, whole)
    (output / 'graph.facts.bin').write_bytes(facts); (output / 'graph.result.bin').write_bytes(graph_result)
    write_json(output / 'workspace.json', workspace)
    definitions = {fn['name']: fn for fn in checked.as_dict()['functions']}
    rows, objects = [], []
    # Complete graph resolution and whole-Core verification have both finished
    # before any frontend or object invocation for this program.
    for index in graph['module_order']:
        module = workspace['modules'][index]; name = module['core']['module']; public = name == workspace['entry']
        wire = module_wire(module, definitions, public)
        (output / (name + '.wire.json')).write_bytes(wire)
        frame = owners['frontend'].pack_module(wire, output_profile='elf' if public else 'flat')
        independent = packet(document, module['core']['functions'], module=name, exports=module['exports'],
                             public=['f0'] if public else [],
                             import_owners={i['alias']: i['module'] for i in module['imports']})
        if frame != independent or len(frame) > LIMIT:
            raise AssertionError('native scale frontend differs from the independent exact frame')
        (output / (name + '.native.packet')).write_bytes(frame)
        obj = owners['object'].emit_module(frame); (output / (name + '.native.o')).write_bytes(obj)
        objects.append(obj)
        b = budgets['budgets'][index]
        rows.append({key: b[key] for key in ('module', 'functions', 'blocks', 'ops', 'function_records_including_imports',
                                            'max_block_params', 'max_function_ssa')} |
                    {'imports': len(b['imports']), 'wire_bytes': len(wire), 'packet_bytes': len(frame),
                     'packet_sha256': digest(frame), 'object_bytes': len(obj), 'object_sha256': digest(obj),
                     'native_frontend_equals_independent_frame': True})
    objects = tuple(objects)
    payload = owners['linker'].link(objects, 'f0')
    image, descriptor, abi = unpack_linked(payload, objects, public_entry_symbol('f0'))
    (output / 'f0.native.linked').write_bytes(payload); (output / 'f0.native.elf').write_bytes(image)
    (output / 'f0.native.abi').write_bytes(descriptor)
    controls = []
    for name, candidate in graph_controls(workspace):
        wire = encode_workspace(candidate)[0]; (output / ('refuse_' + name + '.facts.bin')).write_bytes(wire)
        try: owners['graph'].run(wire)
        except CoreModuleRejected as exc: controls.append({'case': name, 'rejected_by': 'native_graph', 'error': str(exc)})
        else: raise AssertionError('native scale graph accepted an invalid import/cycle')
    alias = alias_control()
    try: verify_program(alias)
    except HIAProgramRejected as exc: alias_error = str(exc)
    else: raise AssertionError('whole-Core gate accepted duplicated mutable authority')
    emitted = OwnedCompiler(output, owners['object'], owner_bytes['object'])
    observations = []
    negatives = [('aliased_mutable_argument', alias, None),
                 ('unchanged_function_cap', program(140, 2), None),
                 ('unchanged_operation_cap', program(112, 19), 54)]
    for name, bad, expected_error in negatives:
        frame = packet(bad, bad['functions'], module=name, exports=['f0'], public=['f0'])
        if len(frame) > LIMIT: raise AssertionError('negative control exceeded byte capacity before its intended gate')
        (output / (name + '.packet')).write_bytes(frame)
        observed, out, work = emitted.invoke('reject-' + name, frame, b'\xa5' * LIMIT, bytes(LIMIT))
        observations.append(observed); write_json(output / (name + '.observation.json'), observed)
        error = struct.unpack_from('<Q', work, 40)[0]
        if observed['core_u32'] != 0xffffffff or out != b'\xa5' * LIMIT or expected_error is not None and error != expected_error:
            raise AssertionError('native original module cap/alias refusal changed')
        controls.append({'case': name, 'rejected_by': 'native_object', 'workspace_error': error,
                         'counts': counts(bad), 'packet_bytes': len(frame),
                         'whole_Core_alias_refusal': alias_error if name == 'aliased_mutable_argument' else None})
    entry = OwnedCompiler(output, NativeHiaJsonImage(image, digest(image)), image, entry_offset=abi['callable_offset'])
    cases = []
    for seed in (0, 1, 127, 255):
        expected, expected_out, expected_trace = oracle(seed)
        observed, out, trace = entry.invoke('input-' + str(seed), bytes([seed]), b'\xa5', bytes(FUNCTIONS))
        observations.append(observed); write_json(output / ('input-' + str(seed) + '.observation.json'), observed)
        if observed['core_u32'] != expected or out != expected_out or trace != expected_trace:
            raise AssertionError('large native program differs from the independent mathematical recurrence')
        if len(trace) != FUNCTIONS or any(byte < 128 for byte in trace):
            raise AssertionError('a reachable scale function failed to leave its nonzero actual marker')
        cases.append({'input_byte': seed, 'core_u32': observed['core_u32'], 'output_hex': out.hex(),
                      'trace_sha256': digest(trace), 'all_140_nonzero_function_markers_observed': True,
                      'complete_trace_matches_independent_math': True})
    if len({row['core_u32'] for row in cases}) != len(cases):
        raise AssertionError('the measured input changes must affect the observable result')
    for snapshot, maximum in snapshots:
        if _read(snapshot.path, maximum) != snapshot: raise ValueError('scale retained input changed')
    if _read(request_path, 65536) != request: raise ValueError('scale request changed')
    report = {'schema': SCHEMA, 'status': 'REACHABLE_140_FUNCTION_10296_OPERATION_NATIVE_MODULE_PROGRAM_PASS',
              'source_pins': value['source_pins'], 'owner_reproduction_sha256': value['owners_sha256'],
              'owners': identities, 'program_counts': inventory, 'program_source_sha256': digest(source),
              'program_source_bytes': len(source), 'whole_Core_sha256': checked.sha256,
              'reachable_functions': len(reachable), 'call_sites': sum(map(len, calls.values())),
              'graph': graph, 'modules': rows, 'entry': abi, 'linked_image_bytes': len(image),
              'linked_payload_bytes': len(payload), 'controls': controls, 'cases': cases,
              'observations': observations, 'native_calls': 10 + 3 + len(observations),
              'whole_Core_gate_precedes_module_codegen': True, 'functions_rewritten_or_padded': False,
              'complete_original_per_module_caps_retained': True, 'source_and_owner_files_unchanged': True,
              'mathematical_oracle_independent_of_emitted_bytes': True, 'Core_VM_execution_claimed': False,
              'monolithic_default_caps_widened': False, 'production_activated': False,
              'full_cold_qualification_passed': False, 'all_input_refinement_proved': False}
    write_json(output / 'native-result.json', report)
    print(json.dumps({'status': report['status'], 'native_calls': report['native_calls'], 'functions': FUNCTIONS}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path); parser.add_argument('--request-sha256')
    parser.add_argument('--owners', type=Path); parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.child is not None: child(args.child, args.request_sha256); return
    if args.owners is None or args.output is None: raise ValueError('completed owner run and fresh output required')
    output = args.output.resolve(); output.mkdir(parents=True, mode=0o700, exist_ok=False)
    request = {'schema': SCHEMA, 'source_pins': pins(), 'owners': str(args.owners.resolve()),
               'owners_sha256': digest((args.owners / 'native-result.json').read_bytes()), 'memory_authority': MEMORY_AUTHORITY}
    path = output / 'request.json'; request_sha = write_json(path, request)
    from tools.hia_selfhost_process_owner import run_owned
    result = run_owned([sys.executable, '-I', '-B', str(Path(__file__).resolve()), '--child', str(path),
                        '--request-sha256', request_sha], cwd=output,
                       env={'PATH': os.defpath, 'PYTHONDONTWRITEBYTECODE': '1',
                            'HIA_COMPILER_MODULE_V4_OUTPUT': os.environ['HIA_COMPILER_MODULE_V4_OUTPUT'],
                            'HIA_COMPILER_MODULE_V5_OUTPUT': str(HERE)},
                       stdout_path=output / 'child.stdout.raw', stderr_path=output / 'child.stderr.raw',
                       receipt_path=output / 'owner.json', qualification_seconds=20)
    passed = (result['exit_observed_before_deadline'] and not result['timed_out'] and result.get('returncode') == 0
              and result['cleanup']['complete'] and result['cleanup']['observed_echild'])
    if passed:
        for row in _decode((output / 'native-result.json').read_bytes())['observations']:
            for role in ('output', 'workspace'):
                storage = output / row[role + '_storage']; captured = _read(storage, LIMIT + 32)
                current = os.stat(storage, follow_symlinks=False)
                identity = {'dev': current.st_dev, 'ino': current.st_ino, 'mode': current.st_mode, 'uid': current.st_uid,
                            'gid': current.st_gid, 'nlink': current.st_nlink, 'size': current.st_size}
                if identity != row[role + '_identity'] or _read(storage, LIMIT + 32) != captured:
                    raise AssertionError('parent scale storage identity differs after ECHILD')
                if (captured.raw[:16] != b'\xa7' * 16 or captured.raw[-16:] != b'\x7a' * 16
                        or digest(captured.raw[16:-16]) != row[role + '_sha256']):
                    raise AssertionError('parent scale guarded bytes differ after ECHILD')
    write_json(output / 'experiment.json', {'status': 'PASS' if passed else 'FAIL', 'owner': result,
                                           'full_cold_qualification_passed': False, 'production_activated': False})
    print(json.dumps({'status': 'PASS' if passed else 'FAIL', 'returncode': result.get('returncode'), 'timed_out': result['timed_out']}))
    if not passed:
        print((output / 'child.stderr.raw').read_text()[-5000:]); raise SystemExit(1)


if __name__ == '__main__': main()
