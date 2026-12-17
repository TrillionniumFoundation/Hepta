"""Rebuild all four native HIA owners with the actual linked compiler.

This separate experiment consumes the retained v5 pipeline and linked execution
observations. It never rewrites a seed compilation receipt or installs a new
selector. Fresh owner bytes are produced through the owned three-buffer f0 ABI,
loaded from their new files, and used for the complete original module pipeline.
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
from workspace_v5 import HERE, REPO
from native_transport_v5 import (
    IMAGE_ROLES, ExperimentalImageSelection, MEMORY_AUTHORITY, LIMIT,
    role_source, unpack_linked, public_entry_symbol,
)
from owned_compiler_adapter import OwnedCompiler
from run_native_pipeline import (
    pins as pipeline_pins, original_workspace, admit_original_graph,
    module_wire, graph_controls, digest, write_json,
)
from run_linked_compiler import source_pins as linked_pins
from hepta.hia_core_module_graph_native import encode_workspace, CoreModuleRejected
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_native_helpers import _read, _decode, native_helpers_scope_active
from tools.qualify_hia_selfhost import SAMPLE, hash_reference

ROLES = ('graph', 'frontend', 'object', 'linker')
SCHEMA = 'hepta.audit.compiler-v5-owner-reproduction.v1'


def source_pins():
    result = linked_pins()
    for path in (Path(__file__).resolve(), *(role_source(role) for role in ROLES)):
        result[str(path)] = digest(path.read_bytes())
    return result


def require_rebuilt_identity(role, source, image, observation, producer_image, reference):
    """Validate a fresh owned call before the newly written image can be loaded."""
    if (role not in ROLES or type(source) is not bytes or type(image) is not bytes
            or not 0 < len(image) <= LIMIT or type(observation) is not dict
            or type(observation.get('C_status')) is not int or observation['C_status'] != 0
            or type(observation.get('core_u32')) is not int or observation['core_u32'] != len(image)
            or observation.get('ABI') != 'three-logical-16-byte-slots-and-result'
            or observation.get('source_sha256') != digest(source)
            or observation.get('image_sha256') != digest(producer_image)
            or any(observation.get(key) is not True for key in
                   ('source_unchanged', 'slots_unchanged', 'guards_unchanged',
                    'actual_backings_disjoint', 'Core_result_zero_extended_u32'))
            or image != reference):
        raise ValueError('rebuilt HIA owner lacks exact native source/producer/result binding')


def guarded_bytes(folder, observation, role, snapshots):
    path = folder / observation[role + '_storage']
    if path.parent != folder or path.name != observation[role + '_storage']:
        raise ValueError('owned storage path escaped its retained directory')
    captured = _read(path, LIMIT + 32)
    if (captured.raw[:16] != b'\xa7' * 16 or captured.raw[-16:] != b'\x7a' * 16
            or digest(captured.raw[16:-16]) != observation[role + '_sha256']):
        raise ValueError('retained owned comparison bytes differ')
    snapshots.append((captured, LIMIT + 32))
    return captured.raw[16:-16]


def pipeline_from_new_owners(owners, output, reference_folder, prior, snapshots):
    original, workspace, _budgets = original_workspace()
    wire, result, whole, graph = admit_original_graph(owners['graph'], workspace, original)
    (output / 'graph.facts.bin').write_bytes(wire)
    (output / 'graph.result.bin').write_bytes(result)
    write_json(output / 'workspace.json', workspace)
    # Native resolution of all original targets and complete Core verification
    # have returned before the first frontend or object invocation below.
    definitions = {fn['name']: fn for fn in whole.as_dict()['functions']}
    rows, objects = [], []
    for index in graph['module_order']:
        module = workspace['modules'][index]; name = module['core']['module']
        wire = module_wire(module, definitions, name == workspace['entry'])
        (output / (name + '.wire.json')).write_bytes(wire)
        frame = owners['frontend'].pack_module(wire, output_profile='elf' if name == workspace['entry'] else 'flat')
        (output / (name + '.native.packet')).write_bytes(frame)
        old_frame = _read(reference_folder / (name + '.native.packet'), LIMIT)
        if frame != old_frame.raw or digest(frame) != prior['modules'][index]['packet_sha256']:
            raise AssertionError('rebuilt frontend changed the actual original module frame')
        obj = owners['object'].emit_module(frame)
        old_object = _read(reference_folder / (name + '.native.o'), LIMIT)
        if obj != old_object.raw or digest(obj) != prior['modules'][index]['object_sha256']:
            raise AssertionError('rebuilt producer changed an original native module object')
        snapshots += [(old_frame, LIMIT), (old_object, LIMIT)]
        (output / (name + '.native.o')).write_bytes(obj)
        objects.append(obj)
        rows.append({'module': name, 'wire_sha256': digest(wire), 'packet_sha256': digest(frame),
                     'object_sha256': digest(obj), 'object_bytes': len(obj)})
    objects = tuple(objects)
    payload = owners['linker'].link(objects, 'f0')
    image, descriptor, abi = unpack_linked(payload, objects, public_entry_symbol('f0'))
    old_payload = _read(reference_folder / 'f0.native.linked', 8 << 20)
    snapshots.append((old_payload, 8 << 20))
    if payload != old_payload.raw or digest(payload) != prior['linked_payload_sha256'] or abi != prior['entry']:
        raise AssertionError('rebuilt native owner pipeline changed the actual linked compiler')
    (output / 'f0.native.linked').write_bytes(payload)
    (output / 'f0.native.elf').write_bytes(image)
    (output / 'f0.native.abi').write_bytes(descriptor)
    controls = []
    for name, candidate in graph_controls(workspace):
        facts = encode_workspace(candidate)[0]
        (output / ('refuse_' + name + '.facts.bin')).write_bytes(facts)
        try:
            owners['graph'].run(facts)
        except CoreModuleRejected as error:
            controls.append({'case': name, 'rejected_by': 'rebuilt_native_graph',
                             'error': str(error), 'input_sha256': digest(facts)})
        else:
            raise AssertionError('rebuilt graph accepted malformed original workspace')
    document = json.loads(module_wire(workspace['modules'][1], definitions, False))
    document['schema'] = 'hepta.hia.comp-json.v4'
    wire = json.dumps(document, separators=(',', ':')).encode()
    (output / 'refuse_old_frontend_schema.wire.json').write_bytes(wire)
    try:
        owners['frontend'].pack_module(wire)
    except ValueError as error:
        controls.append({'case': 'old_frontend_schema', 'rejected_by': 'rebuilt_native_frontend', 'error': str(error)})
    else:
        raise AssertionError('rebuilt frontend accepted the old schema')
    old_object = bytearray(objects[0]); struct.pack_into('<I', old_object, 48, int.from_bytes(b'HCC4', 'little'))
    (output / 'refuse_old_object.o').write_bytes(old_object)
    try:
        owners['linker'].link((bytes(old_object), *objects[1:]), 'f0')
    except ValueError as error:
        controls.append({'case': 'old_object_flags', 'rejected_by': 'rebuilt_native_linker', 'error': str(error)})
    else:
        raise AssertionError('rebuilt linker accepted the old ELF flags')
    return image, abi, {'graph': graph, 'modules': rows, 'controls': controls,
                        'entry': abi, 'linked_payload_sha256': digest(payload),
                        'linked_payload_bytes': len(payload), 'linked_image_bytes': len(image),
                        'native_calls': 1 + 2 * len(rows) + 1 + len(controls),
                        'whole_Core_gate_precedes_module_codegen': True,
                        'all_original_module_objects_and_payload_equal_prior': True}


def child(request_path, expected_sha):
    if not sys.flags.isolated or not sys.dont_write_bytecode or native_helpers_scope_active():
        raise ValueError('isolated explicit backend reproduction worker required')
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    request = _read(request_path, 65536)
    value = _decode(request.raw)
    if (digest(request.raw) != expected_sha or set(value) != {
            'schema', 'source_pins', 'pipeline', 'pipeline_sha256', 'linked_observation',
            'linked_sha256', 'memory_authority'} or value['schema'] != SCHEMA
            or value['source_pins'] != source_pins() or value['memory_authority'] != MEMORY_AUTHORITY):
        raise ValueError('backend reproduction request identity differs')
    output = request_path.parent
    old_pipeline = Path(value['pipeline']); old_linked = Path(value['linked_observation'])
    build_file = _read(old_pipeline / 'native-result.json', 262144)
    linked_file = _read(old_linked / 'native-result.json', 2 << 20)
    if digest(build_file.raw) != value['pipeline_sha256'] or digest(linked_file.raw) != value['linked_sha256']:
        raise ValueError('prior native observation changed')
    build, previous = _decode(build_file.raw), _decode(linked_file.raw)
    if (build['status'] != 'V5_FULL_ORIGINAL_COMPILER_NATIVE_GRAPH_FRONTEND_OBJECT_LINK_PASS'
            or build['source_pins'] != pipeline_pins() or build['retained_inputs_unchanged'] is not True
            or build['graph']['all_original_bodies_unchanged'] is not True
            or previous['status'] != 'FULL_ORIGINAL_COMPILER_NATIVE_DIFFERENTIAL_SELF_GENERATION_AND_MUTATION_PASS'
            or previous['source_pins'] != linked_pins() or previous['build_sha256'] != value['pipeline_sha256']
            or previous['entry'] != build['entry'] or previous['native_calls'] != 110):
        raise ValueError('retained complete compiler build and execution are required')
    snapshots = [(_read(Path(path), 2 << 20), 2 << 20) for path in value['source_pins']]
    snapshots += [(build_file, 262144), (linked_file, 2 << 20)]
    build_request = _read(old_pipeline / 'request.json', 65536)
    snapshots.append((build_request, 65536))
    selection_records = _decode(build_request.raw)['selections']
    if set(selection_records) != set(ROLES):
        raise ValueError('all four prior native owners are required')
    selected = {role: ExperimentalImageSelection(role, selection_records[role]['path'],
                                               selection_records[role]['sha256']) for role in ROLES}
    if any(selected[role].identity != build['owner_identities'][role] for role in ROLES):
        raise ValueError('prior native owner lineage differs')
    objects = tuple(_read(old_pipeline / (row['module'] + '.native.o'), LIMIT) for row in build['modules'])
    if any(digest(obj.raw) != row['object_sha256'] for obj, row in zip(objects, build['modules'], strict=True)):
        raise ValueError('retained original module object differs')
    payload = _read(old_pipeline / 'f0.native.linked', 8 << 20)
    producer_image, _descriptor, producer_abi = unpack_linked(payload.raw, tuple(x.raw for x in objects), public_entry_symbol('f0'))
    if producer_abi != build['entry'] or digest(payload.raw) != build['linked_payload_sha256']:
        raise ValueError('retained linked producer entry differs')
    snapshots += [(payload, 8 << 20), *((obj, LIMIT) for obj in objects)]
    producer = OwnedCompiler(output, NativeHiaJsonImage(producer_image, digest(producer_image)),
                             producer_image, entry_offset=producer_abi['callable_offset'])
    observations, components, controls, owners = [], [], [], {}
    initial_output, initial_workspace = b'\xa5' * LIMIT, bytes(LIMIT)
    for role in ROLES:
        source = _read(role_source(role), LIMIT)
        reference = _read(Path(selected[role].identity['image_path']), LIMIT)
        snapshots += [(source, LIMIT), (reference, LIMIT)]
        (output / (role + '.source.hepta')).write_bytes(source.raw)
        observed, out, _work = producer.invoke('rebuild-' + role, source.raw, initial_output, initial_workspace)
        observations.append(observed)
        write_json(output / (role + '.rebuild.observation.json'), observed)
        length = observed['core_u32']
        if not 0 < length <= LIMIT or out[length:] != initial_output[length:]:
            raise AssertionError('linked compiler owner rebuild failed or changed its output tail')
        image = out[:length]
        require_rebuilt_identity(role, source.raw, image, observed, producer_image, reference.raw)
        # These controls exercise provenance rejection before any new image load.
        if role == 'graph':
            for key, bad_value in (('source_sha256', '0' * 64), ('image_sha256', '0' * 64),
                                   ('C_status', 1 << 32), ('core_u32', len(image) + 1)):
                bad = {**observed, key: bad_value}
                try:
                    require_rebuilt_identity(role, source.raw, image, bad, producer_image, reference.raw)
                except ValueError:
                    controls.append({'case': 'changed_' + key, 'rejected_before_image_load': True})
                else:
                    raise AssertionError('rebuilt owner admitted corrupted native lineage')
        image_path = output / (role + '.rebuilt.image.bin'); image_path.write_bytes(image)
        image_file = _read(image_path, LIMIT); snapshots.append((image_file, LIMIT))
        if image_file.raw != image:
            raise AssertionError('newly produced owner file changed before load')
        identity = {'role': role, 'source_sha256': digest(source.raw), 'source_bytes': len(source.raw),
                    'producer_image_sha256': digest(producer_image), 'producer_entry': producer_abi,
                    'native_observation_index': len(observations) - 1,
                    'image_path': str(image_path), 'image_sha256': digest(image_file.raw), 'image_bytes': len(image_file.raw),
                    'equal_original_seed_produced_owner_bytes': True, 'original_owner': selected[role].identity,
                    'loaded_from_new_owned_result_file': True, 'release_qualified': False}
        write_json(output / (role + '.rebuilt.identity.json'), identity)
        components.append(identity)
        # Always construct from the fresh file. selected[role].native is never
        # invoked in this experiment, even when its immutable bytes are equal.
        owners[role] = IMAGE_ROLES[role][2](image_file.raw, digest(image_file.raw))
    new_image, new_abi, pipeline = pipeline_from_new_owners(owners, output, old_pipeline, build, snapshots)
    write_json(output / 'rebuilt-pipeline.json', pipeline)
    new_compiler = OwnedCompiler(output, NativeHiaJsonImage(new_image, digest(new_image)), new_image,
                                 entry_offset=new_abi['callable_offset'])
    previous_rows = {row['name']: row for row in previous['observations']}
    executions, self_image, sample_image = [], None, None
    for name, source in [('complete_original_compiler', (REPO / 'examples/hia_bootstrap/selfhost.hepta').read_bytes()),
                         ('bytesum', SAMPLE.read_bytes())]:
        observed, out, work = new_compiler.invoke('new-f0-' + name, source, initial_output, initial_workspace)
        observations.append(observed)
        write_json(output / (name + '.new-f0.observation.json'), observed)
        old = previous_rows['linked-' + name]
        old_out = guarded_bytes(old_linked, old, 'output', snapshots)
        old_work = guarded_bytes(old_linked, old, 'workspace', snapshots)
        if (observed['core_u32'] != old['core_u32'] or out != old_out or work != old_work
                or not 0 < observed['core_u32'] <= LIMIT):
            raise AssertionError('compiler rebuilt by new owners differs on full buffers')
        image = out[:observed['core_u32']]
        (output / (name + '.produced.image.bin')).write_bytes(image)
        executions.append({'case': name, 'core_u32': observed['core_u32'],
                           'produced_sha256': digest(image), 'full_output_and_workspace_equal_prior': True})
        if name == 'complete_original_compiler': self_image = image
        else: sample_image = image
    if self_image is None or sample_image is None:
        raise AssertionError('both actual compiler products are required')
    # The previous linked observation already ran B1/B2/B3. This experiment
    # checks that the rebuilt complete backend emits that same B1, and executes
    # its freshly emitted sample; it does not repeat the self-generation suite.
    if digest(self_image) != previous['self_generations'][0]['sha256']:
        raise AssertionError('new owner pipeline changed the previously executed complete compiler product')
    sample = OwnedCompiler(output, NativeHiaJsonImage(sample_image, digest(sample_image)), sample_image)
    behavior = []
    for index, data in enumerate((b'', b'Hepta HIA native compiler v5', bytes(range(256)))):
        observed, out, work = sample.invoke('new-sample-' + str(index), data, b'\xa5', b'\x00')
        observations.append(observed)
        write_json(output / ('new-sample-' + str(index) + '.observation.json'), observed)
        expected = hash_reference(data)
        if observed['core_u32'] != expected or out != bytes([expected & 255]) or work != bytes([expected & 255]):
            raise AssertionError('new owner pipeline sample behavior differs from independent oracle')
        behavior.append({'source_sha256': digest(data), 'expected': expected, 'observed': observed['core_u32']})
    for owner in selected.values(): owner.check()
    for snapshot, maximum in snapshots:
        if _read(snapshot.path, maximum) != snapshot:
            raise ValueError('backend reproduction retained file changed')
    if _read(request_path, 65536) != request:
        raise ValueError('backend reproduction request changed')
    report = {'schema': SCHEMA, 'status': 'LINKED_COMPILER_REBUILT_ALL_NATIVE_OWNERS_AND_FULL_COMPILER_PASS',
              'source_pins': value['source_pins'], 'prior_pipeline_sha256': value['pipeline_sha256'],
              'prior_linked_observation_sha256': value['linked_sha256'], 'producer_entry': producer_abi,
              'components': components, 'provenance_controls': controls, 'pipeline': pipeline,
              'compiler_executions': executions, 'produced_sample_behavior': behavior,
              'complete_compiler_product_sha256': digest(self_image),
              'equals_previous_executed_B1_bytes': True, 'B1_B2_B3_reexecuted_this_observation': False,
              'observations': observations,
              'native_calls': len(observations) + pipeline['native_calls'],
              'owner_rebuild_calls': len(components), 'rebuilt_pipeline_calls': pipeline['native_calls'],
              'post_link_native_calls': len(observations) - len(components),
              'original_seed_owners_invoked': False, 'original_functions_rewritten': False,
              'retained_inputs_unchanged': True, 'default_selectors_changed': False,
              'memory_authority': MEMORY_AUTHORITY, 'host_whole_Core_admission_retained': True,
              'full_cold_qualification_passed': False, 'all_input_refinement_proved': False,
              'production_activated': False}
    write_json(output / 'native-result.json', report)
    print(json.dumps({'status': report['status'], 'native_calls': report['native_calls']}), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=Path)
    parser.add_argument('--request-sha256')
    parser.add_argument('--pipeline', type=Path)
    parser.add_argument('--linked-observation', type=Path)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.child is not None:
        child(args.child, args.request_sha256); return
    if args.pipeline is None or args.linked_observation is None or args.output is None:
        raise ValueError('explicit prior pipeline, linked observation and fresh output required')
    output = args.output.resolve(); output.mkdir(mode=0o700, parents=True, exist_ok=False)
    request = {'schema': SCHEMA, 'source_pins': source_pins(),
               'pipeline': str(args.pipeline.resolve()),
               'pipeline_sha256': digest((args.pipeline / 'native-result.json').read_bytes()),
               'linked_observation': str(args.linked_observation.resolve()),
               'linked_sha256': digest((args.linked_observation / 'native-result.json').read_bytes()),
               'memory_authority': MEMORY_AUTHORITY}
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
    if passed:
        # This parent consumes shared bytes only after complete owned cleanup.
        observed = _decode((output / 'native-result.json').read_bytes())
        for row in observed['observations']:
            for role in ('output', 'workspace'):
                storage = output / row[role + '_storage']; captured = _read(storage, LIMIT + 32)
                current = os.stat(storage, follow_symlinks=False)
                identity = {'dev': current.st_dev, 'ino': current.st_ino, 'mode': current.st_mode,
                            'uid': current.st_uid, 'gid': current.st_gid, 'nlink': current.st_nlink, 'size': current.st_size}
                if identity != row[role + '_identity'] or _read(storage, LIMIT + 32) != captured:
                    raise AssertionError('parent observed different reproduction owned storage')
                if (captured.raw[:16] != b'\xa7' * 16 or captured.raw[-16:] != b'\x7a' * 16
                        or digest(captured.raw[16:-16]) != row[role + '_sha256']):
                    raise AssertionError('parent observed different reproduction guarded bytes')
    write_json(output / 'experiment.json', {'status': 'PASS' if passed else 'FAIL', 'owner': result,
                                           'full_cold_qualification_passed': False, 'production_activated': False})
    print(json.dumps({'status': 'PASS' if passed else 'FAIL', 'returncode': result.get('returncode'),
                      'timed_out': result['timed_out']}))
    if not passed:
        print((output / 'child.stderr.raw').read_text()[-5000:])
        raise SystemExit(1)


if __name__ == '__main__':
    main()
