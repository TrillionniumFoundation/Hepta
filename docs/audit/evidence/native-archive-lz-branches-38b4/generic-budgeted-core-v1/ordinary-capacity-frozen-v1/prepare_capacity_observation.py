"""Freeze one ordinary positive capacity-witness observation; no native call."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os
import stat
import struct
import sys

G = Path('/tmp/hia-generic-budgeted-core-001')
OLD = Path('/tmp/hia-private-header-core128-001/ordinary-experiment-v2/original')
BASE = G / 'ordinary-semantic-v1'
NEW = BASE / 'observation'
SOURCE = BASE / 'source'
BUILD = G / 'native-witness-v2/attempt001'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def write(path, raw, mode=0o600):
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)


REFERENCE_FUNCTIONS = r'''def evaluate_capacity_reference(core, seed_raw):
    """Finite data-only arithmetic model of every actual witness operation.

    This is an independent Python reference, not an imported HIA interpreter,
    native execution, budget proof, or machine-code refinement proof.
    """
    if type(seed_raw) is not bytes or len(seed_raw) != 8:
        raise ValueError('reference needs the complete frozen eight-byte seed')
    functions = core['functions']
    names = ['f' + str(i) for i in range(65)]
    if [f['name'] for f in functions] != names:
        raise ValueError('complete witness function set or ordering differs')
    by_name = {f['name']: f for f in functions}
    source = bytes(seed_raw)
    output = bytearray(b'\xa5' * (1 << 20))
    workspace = bytearray(1 << 20)
    calls, visits, operation_count, memory = [], [], [0], []
    mask = (1 << 64) - 1

    def invoke(name, arguments):
        function = by_name[name]
        visits.append(name)
        if (len(function['blocks']) != 1 or function['entry'] != 'b0'
                or function['blocks'][0]['id'] != 'b0'
                or function['blocks'][0]['params'] != function['params']
                or len(arguments) != len(function['params'])):
            raise ValueError('finite witness block or argument interface differs')
        env = {row['name']: value for row, value in zip(function['params'], arguments)}
        block = function['blocks'][0]
        for operation in block['ops']:
            operation_count[0] += 1
            if operation_count[0] > 8262:
                raise ValueError('reference exceeded the complete witness operation count')
            tag, attrs = operation['op'], operation['attrs']
            args = [env[value] for value in operation['args']]
            if tag == 'const':
                value = attrs['value']
                if type(value) is not int or not 0 <= value <= mask or args:
                    raise ValueError('reference constant differs')
                values = [value]
            elif tag == 'int.cast':
                target = operation['out'][0]['type']
                if attrs != {'mode': 'wrap'} or len(args) != 1 or target not in ('usize', 'u32'):
                    raise ValueError('reference cast differs')
                values = [args[0] & (mask if target == 'usize' else (1 << 32) - 1)]
            elif tag == 'int.add.wrap':
                if attrs or len(args) != 2 or any(type(value) is not int for value in args):
                    raise ValueError('reference addition differs')
                values = [(args[0] + args[1]) & mask]
            elif tag == 'call':
                target = attrs['function']
                if name != 'f0' or target not in names[1:] or len(args) != 1:
                    raise ValueError('reference call lies outside the finite acyclic witness')
                calls.append(target)
                values = invoke(target, args)
            elif tag == 'buffer.load.u64.le':
                if attrs or len(args) != 2 or args[0][0] != 'input':
                    raise ValueError('reference read must use its readonly input')
                _, data = args[0]
                offset = args[1]
                if type(offset) is not int or not 0 <= offset <= len(data) - 8:
                    raise ValueError('reference load exceeds its complete source')
                values = [int.from_bytes(data[offset:offset + 8], 'little')]
                memory.append(['load', 'input', offset, 8])
            elif tag == 'buffer.store.u64.le':
                if attrs or len(args) != 3 or args[0][0] != 'output':
                    raise ValueError('reference write must use its output origin')
                _, data = args[0]
                offset, value = args[1:]
                if type(offset) is not int or not 0 <= offset <= len(data) - 8:
                    raise ValueError('reference store exceeds its complete output')
                data[offset:offset + 8] = (value & mask).to_bytes(8, 'little')
                values = []
                memory.append(['store', 'output', offset, 8])
            else:
                raise ValueError('operation outside this independent finite arithmetic model')
            if len(values) != len(operation['out']):
                raise ValueError('reference result arity differs')
            for row, value in zip(operation['out'], values):
                if row['name'] in env:
                    raise ValueError('reference source has a repeated SSA definition')
                env[row['name']] = value
        term = block['term']
        if term['op'] != 'ret':
            raise ValueError('reference terminator is outside this finite witness')
        return [env[name] for name in term['values']]

    returned = invoke('f0', [('input', source), ('output', output), ('workspace', workspace)])
    if (returned != [8] or visits != names or calls != names[1:]
            or operation_count != [8262]
            or memory != [['load', 'input', 0, 8], ['store', 'output', 0, 8]]):
        raise ValueError('finite reference did not exercise all actual functions and operations')
    seed = int.from_bytes(source, 'little')
    closed_form = ((seed + 127 * sum(range(1, 65))) & mask).to_bytes(8, 'little')
    if (bytes(output) != closed_form + b'\xa5' * ((1 << 20) - 8)
            or bytes(workspace) != bytes(1 << 20) or source != seed_raw):
        raise ValueError('all-operation reference and independent closed-form result differ')
    return {'schema': 'hepta.audit.generic-capacity-numeric-reference.v1',
            'input': pin(source), 'output': pin(closed_form),
            'full_output': pin(bytes(output)), 'workspace': pin(bytes(workspace)),
            'seed_u64_decimal': str(seed), 'result_u64_decimal': str(int.from_bytes(closed_form, 'little')),
            'formula': '(seed + 127 * sum(1..64)) mod 2^64',
            'added_constant': 264160, 'operations_evaluated': operation_count[0],
            'visited_functions': visits, 'actual_call_order': calls,
            'memory_operations': memory, 'core_return_u32': returned[0],
            'all_actual_source_functions_exercised': True,
            'native_calls': 0, 'project_interpreter_imported': False,
            'machine_code_refinement_or_budget_equivalence_proved': False}


def verify_originals(config):
    """Bind the actual build and independently derive this valid numeric result."""
    originals = {}
    build = Path(config['build_root'])
    for relative, expected in config['build']['selected_files'].items():
        raw, observed = capture(build / relative)
        require_pin(raw, expected)
        if observed['mode'] != expected['mode']:
            raise ValueError('original build member mode differs: ' + relative)
        originals[relative] = pin(raw)
    build_review_raw, _ = capture(Path(config['build_readback_path']))
    require_pin(build_review_raw, config['build']['independent_readback']['pin'])
    review = parse_json(build_review_raw)
    relation = review['source_relation']
    if (review['status'] != 'COMPLETE_ORIGINAL_DATA_READBACK_PASS'
            or review['component_result'] != originals['RESULT.json']
            or review['original_phases'] != 7 or review['original_component_calls'] != 5
            or review['complete_source_files'] != 165
            or review['image'] != config['expected_build_image']
            or review['native_calls_run'] != 0 or review['project_imported'] is not False
            or review['target_executed'] is not False
            or review['complete_object_text_with_only_real_relocations_matches_final_image'] is not True
            or review['normal_component_production_or_cold_qualification_claimed'] is not False
            or relation['actual_projected_json_functions_all_equal_to_full_original_core'] is not True
            or relation['original_hia_function_bodies_all_byte_equal_to_actual_frontend_outputs'] is not True
            or relation['all_32_external_relocations_in_exact_source_call_order'] is not True
            or (relation['functions'], relation['blocks'], relation['operations']) != (65, 65, 8262)):
        raise ValueError('actual capacity construction data relation differs')
    source = Path(config['source_root'])
    core_raw, _ = capture(source / config['witness_core']['path'])
    require_pin(core_raw, config['witness_core'])
    actual_core, _ = capture(build / '00-prepare/projection/complete.core.json')
    if actual_core != core_raw:
        raise ValueError('numeric reference did not consume the actual complete compiled Core')
    seed_raw, _ = capture(Path(config['actual_input']['path']))
    require_pin(seed_raw, config['actual_input'])
    reference, _ = capture(Path(config['reference_path']))
    require_pin(reference, config['reference']['expected'])
    workspace, _ = capture(Path(config['reference_workspace_path']))
    require_pin(workspace, config['reference']['expected_workspace'])
    if (seed_raw != (((1 << 64) - 1) - 100).to_bytes(8, 'little')
            or len(reference) != 8 or workspace != bytes(1 << 20)):
        raise ValueError('the one complete positive input or reference buffer differs')
    numeric = evaluate_capacity_reference(parse_json(core_raw), seed_raw)
    if (numeric['input'] != pin(seed_raw) or numeric['output'] != pin(reference)
            or numeric['workspace'] != pin(workspace) or numeric['result_u64_decimal'] != '264059'):
        raise ValueError('independent whole-witness arithmetic differs from the frozen reference')
    return {'actual_complete_compiled_core': pin(actual_core),
            'source': pin(seed_raw), 'reference': pin(reference), 'workspace': pin(workspace),
            'original_build_files': originals, 'complete_build_data_readback': pin(build_review_raw),
            'numeric_reference': numeric, 'reference_wire_selected_as_input': False,
            'old_monolithic_or_cold_qualification_inherited': False,
            'new_native_calls_by_this_verification': 0,
            'manifest_or_previous_readback_is_general_compiler_proof': False}
'''


def functions(raw):
    text = raw.decode()
    rows = text.splitlines(keepends=True)
    return {node.name: ''.join(rows[node.lineno - 1:node.end_lineno]).encode()
            for node in ast.parse(text).body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def replace_all(text, replacements):
    for row in replacements:
        if text.count(row['before']) != row['count']:
            raise ValueError('unexpected forward replacement count: ' + row['before'][:120])
        text = text.replace(row['before'], row['after'])
    inverse = text
    for row in reversed(replacements):
        if inverse.count(row['after']) != row['count']:
            raise ValueError('unexpected inverse replacement count: ' + row['after'][:120])
        inverse = inverse.replace(row['after'], row['before'])
    return text, inverse


def main():
    os.umask(0o077)
    NEW.mkdir(mode=0o700)
    fixed = BASE / 'fixed-input'
    fixed.mkdir(mode=0o700)
    seed = (((1 << 64) - 1) - 100).to_bytes(8, 'little')
    expected = ((int.from_bytes(seed, 'little') + 127 * sum(range(1, 65))) & ((1 << 64) - 1)).to_bytes(8, 'little')
    write(fixed / 'seed.u64le', seed, 0o400)
    write(fixed / 'expected.u64le', expected, 0o400)
    write(fixed / 'workspace.zero.bin', bytes(1 << 20), 0o400)
    old_config = json.loads((OLD / 'INPUTS.json').read_bytes())
    old_input_pin = pin((OLD / 'INPUTS.json').read_bytes())
    source_commit = json.loads((BASE / 'SOURCE_COMMIT.json').read_bytes())
    source_files = json.loads((BASE / 'SOURCE_FILES.json').read_bytes())
    assert len(source_files) == 167
    for relative, row in source_files.items():
        path = SOURCE / relative
        assert pin(path.read_bytes()) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE(path.stat().st_mode) == row['mode']
    selected = {}
    for relative in old_config['build']['selected_files']:
        relative = relative.replace('complete-private-header.core.json', 'complete.core.json')
        path = BUILD / relative
        selected[relative] = {**pin(path.read_bytes()), 'mode': stat.S_IMODE(path.stat().st_mode)}
    readback = G / 'native-readback-v1/READBACK.json'
    readback_value = json.loads(readback.read_bytes())
    host_raw = (OLD / 'HOST_INTERPRETER.json').read_bytes()
    host = json.loads(host_raw)
    runtime = Path(sys.executable).resolve(strict=True)
    st = runtime.stat()
    actual_stamp = [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
                    st.st_size, st.st_mtime_ns, st.st_ctime_ns]
    assert str(runtime) == host['path'] and actual_stamp == host['physical']
    assert pin(runtime.read_bytes()) == host['pin']
    config = {
        'schema': 'hepta.audit.generic-capacity.semantic-inputs.v1',
        'repository': 'TrillionniumFoundation/Hepta',
        'source_commit': source_commit['commit'], 'source_tree': source_commit['tree'],
        'source_root': str(SOURCE), 'source_files': source_files,
        'source_scope': 'complete 167-file dependency closure; not complete-repository qualification',
        'observation_domain': 'one-valid-u64-seed-through-all-8262-operations',
        'new_native_component_calls': 1, 'installed_entry_requested': False,
        'normal_component_production_created': False, 'normal_compiler_selection_consumed': False,
        'manifest_is_compiler_correctness_proof': False,
        'expected_local_new_evidence_budget_bytes': 32 << 20,
        'limits': old_config['limits'],
        'host_interpreter_path': str(runtime), 'host_declaration_pin': pin(host_raw),
        'build_root': str(BUILD), 'build_readback_path': str(readback),
        'build': {'public_commit': 'af321542f7b88d9b9c865d1e07e4e0dc019a5ed9',
                  'selected_files': selected,
                  'capsule_path': str(G / 'native-custody/ORIGINALS.zip'),
                  'capsule_pin': pin((G / 'native-custody/ORIGINALS.zip').read_bytes()),
                  'complete_capsule_members': 439,
                  'independent_readback': {'path': str(readback), 'pin': pin(readback.read_bytes())}},
        'expected_build_image': readback_value['image'],
        'witness_core': {'path': 'examples/hia_capacity/generic_budgeted_8262.core.json',
                         **pin((SOURCE / 'examples/hia_capacity/generic_budgeted_8262.core.json').read_bytes())},
        'actual_input': {'path': str(fixed / 'seed.u64le'), **pin(seed)},
        'reference_path': str(fixed / 'expected.u64le'),
        'reference_workspace_path': str(fixed / 'workspace.zero.bin'),
        'reference': {'expected': pin(expected), 'expected_workspace': pin(bytes(1 << 20)),
                      'seed_u64_decimal': str(int.from_bytes(seed, 'little')),
                      'result_u64_decimal': '264059',
                      'formula': '(seed + 127 * sum(1..64)) mod 2^64',
                      'data_reference_is_not_a_general_correctness_proof': True},
        'recovery': {'actual_generic_module_calls_repeated': False,
                     'existing_thirteen_controls_rerun': False,
                     'fresh_complete_input_observation': True,
                     'normal_compiler_selection_changed': False,
                     'original_producer_physical_stamps_remain_historical': True,
                     'original_127_or_128_qualification_inherited': False,
                     'reference_workspace_fill': 0, 'current_output_fill': 165},
    }
    config_raw = wire(config)
    input_pin = pin(config_raw)
    write(NEW / 'INPUTS.json', config_raw)
    write(NEW / 'HOST_INTERPRETER.json', host_raw)
    write(NEW / 'observation_io.py', (OLD / 'observation_io.py').read_bytes())
    write(NEW / 'prepare_local_inputs.py', Path(__file__).read_bytes())
    write(NEW / 'DECLARED_INPUTS.json', wire({'schema': 'hepta.audit.generic-capacity.declared-inputs.v1',
          'inputs': input_pin, 'source_files': len(source_files), 'original_build_files': len(selected),
          'new_product_calls_by_preparation': 0, 'source_commit': source_commit}))
    old_outer = (OLD / 'observe_compiler.py').read_text()
    old_phase = (OLD / 'component_phase.py').read_text()
    old_verify = functions(old_outer.encode())['verify_originals'].decode()
    shared = [{'before': 'INPUTS_PIN = ' + json.dumps(old_input_pin, sort_keys=True, separators=(',', ':')),
               'after': 'INPUTS_PIN = ' + json.dumps(input_pin, sort_keys=True, separators=(',', ':')), 'count': 1}]
    outer_changes = shared + [
        {'before': '"""Observe one fixed experimental compiler call; emitted machine code remains data."""',
         'after': '"""Observe one valid seed through the complete 8262-operation capacity witness."""', 'count': 1},
        {'before': old_verify, 'after': REFERENCE_FUNCTIONS.rstrip('\n'), 'count': 1},
        {'before': 'out = Path(' + json.dumps(str(OLD / 'attempt001')) + ')',
         'after': 'out = Path(' + json.dumps(str(NEW / 'attempt001')) + ')', 'count': 1},
        {'before': 'hepta.audit.private-header.compiler-semantic-observation.v1',
         'after': 'hepta.audit.generic-capacity.semantic-observation.v1', 'count': 1},
        {'before': 'hepta.audit.private-header.compiler-observer-files.v1',
         'after': 'hepta.audit.generic-capacity.observer-files.v1', 'count': 1},
        {'before': 'hepta.audit.private-header.compiler-observation-inputs.v1',
         'after': 'hepta.audit.generic-capacity.semantic-inputs.v1', 'count': 1},
        {'before': '"previous_eight_data_controls_rerun": False,',
         'after': '"previous_thirteen_data_controls_rerun": False,\n              "component_kind": "numeric-capacity-witness", "whole_program_operations": 8262,\n              "performance_claimed": False,', 'count': 1},
        {'before': '("build_readback_path", "reference_readback_path", "reference_path",\n                             "predecessor_compiler_path", "reference_workspace_path"))\n        frozen_paths.extend(Path(row["path"]) for row in config["monolithic_originals"].values())',
         'after': '("build_readback_path", "reference_path", "reference_workspace_path"))\n        frozen_paths.append(Path(config["actual_input"]["path"]))', 'count': 1},
        {'before': 'spec["input"] = bound(source / config["actual_input"]["path"])[0]',
         'after': 'spec["input"] = bound(Path(config["actual_input"]["path"]))[0]', 'count': 1},
        {'before': '"complete_bound_HIA_source_to_current_compiler": True,',
         'after': '"complete_valid_u64_input_to_capacity_witness": True,', 'count': 1},
        {'before': '"FINITE_EXPERIMENTAL_COMPILATION_OBSERVED"',
         'after': '"FINITE_GENERIC_CAPACITY_SEMANTICS_OBSERVED"', 'count': 1},
    ]
    phase_changes = shared + [
        {'before': '"""One experimental compiler semantic phase; emitted machine code remains data."""',
         'after': '"""One ordinary positive numeric capacity phase using the retained slot carrier."""', 'count': 1},
        {'before': 'hepta.audit.private-header.compiler-semantic-phase.v1',
         'after': 'hepta.audit.generic-capacity.semantic-phase.v1', 'count': 1},
        {'before': 'prepare_hia_private_header_core_experiment',
         'after': 'prepare_hia_generic_budgeted_capacity_experiment', 'count': 2},
        {'before': 'from hepta.hia_private_header_core_experiment import',
         'after': 'from hepta.hia_generic_budgeted_capacity_experiment import', 'count': 1},
        {'before': 'the frozen complete HIA source must be the compiler input',
         'after': 'the frozen complete eight-byte seed must be the capacity input', 'count': 1},
        {'before': '# A normal return is distinct from the later comparison to the old B chain.',
         'after': '# A normal return is distinct from the later full numeric reference comparison.', 'count': 1},
        {'before': 'actual compiler changed the original HIA input',
         'after': 'actual capacity component changed its complete numeric input', 'count': 1},
        {'before': 'complete experimental compilation output differs from the retained finite reference',
         'after': 'complete capacity output differs from the independent numeric reference', 'count': 1},
    ]
    reviews = {}
    for label, name, old, changes in [('OBSERVER', 'observe_compiler.py', old_outer, outer_changes),
                                      ('PHASE', 'component_phase.py', old_phase, phase_changes)]:
        new, inverse = replace_all(old, changes)
        assert inverse == old
        ast.parse(new)
        write(NEW / name, new.encode())
        write(NEW / (label + '_REPLACEMENTS.json'), wire(changes))
        write(NEW / (label + '.diff'), ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
              fromfile='retained128/' + name, tofile='capacity/' + name)).encode())
        old_functions, new_functions = functions(old.encode()), functions(new.encode())
        unchanged = sorted(k for k in old_functions if old_functions[k] == new_functions.get(k))
        tail = old[old.index('    except BaseException as error:\n', old.index('def main():')):]
        assert new.endswith(tail)
        reviews[label] = {'before': pin(old.encode()), 'after': pin(new.encode()),
                         'full_forward_inverse_equal': True, 'unchanged_functions': unchanged,
                         'complete_original_except_and_finally_tail': pin(tail.encode())}
    assert functions((NEW / 'observe_compiler.py').read_bytes())['run_stage'] == functions(old_outer.encode())['run_stage']
    assert functions((NEW / 'component_phase.py').read_bytes())['save_observation'] == functions(old_phase.encode())['save_observation']
    namespace = {'pin': pin}
    eval_code = REFERENCE_FUNCTIONS[:REFERENCE_FUNCTIONS.index('\ndef verify_originals(')]
    exec(compile(eval_code, '<finite-data-reference>', 'exec'), namespace)
    numeric = namespace['evaluate_capacity_reference'](json.loads((SOURCE / config['witness_core']['path']).read_bytes()), seed)
    assert numeric['output'] == pin(expected)
    write(NEW / 'FROZEN_NUMERIC_REFERENCE.json', wire(numeric))
    names = {'INPUTS.json', 'DECLARED_INPUTS.json', 'prepare_local_inputs.py', 'observation_io.py',
             'component_phase.py', 'observe_compiler.py', 'HOST_INTERPRETER.json'}
    write(NEW / 'OBSERVER_FILES.json', wire({'schema': 'hepta.audit.generic-capacity.observer-files.v1',
          'files': {name: pin((NEW / name).read_bytes()) for name in sorted(names)}}))
    review = {'schema': 'hepta.audit.generic-capacity.semantic-static-review.v1',
              'status': 'FROZEN_FOR_SOURCE_REVIEW', 'observer': reviews['OBSERVER'], 'phase': reviews['PHASE'],
              'inputs': input_pin, 'source_commit': source_commit,
              'source_files': len(source_files), 'actual_build_selected_files': len(selected),
              'native_calls_requested': 1, 'native_calls_run': 0,
              'same_original_budgets': old_config['limits'] == config['limits'],
              'owner_run_stage_complete_bytes_equal': True, 'actual_numeric_reference': numeric,
              'old_127_128_observations_repeated': False, 'old_qualification_inherited': False,
              'ordinary_generic_7_stage_build_repeated': False, 'installed_entry_requested': False,
              'new_source_candidate_only_two_additions': True,
              'attempt_exists': (NEW / 'attempt001').exists()}
    assert not review['attempt_exists']
    write(NEW / 'STATIC_REVIEW.json', wire(review))
    print(json.dumps({key: review[key] for key in ('status', 'inputs', 'source_files', 'native_calls_run', 'attempt_exists')}, sort_keys=True))


if __name__ == '__main__':
    main()
