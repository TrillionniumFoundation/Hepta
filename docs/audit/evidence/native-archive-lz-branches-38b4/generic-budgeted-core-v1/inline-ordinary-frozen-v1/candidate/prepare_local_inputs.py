"""Freeze two valid full-source compiler observations; no project import or target call."""
from pathlib import Path
import ast
import copy
import difflib
import hashlib
import json
import os
import stat
import sys

G = Path('/tmp/hia-generic-budgeted-core-001')
BASE = G / 'inline-ordinary-v1'
SOURCE = BASE / 'source'
OLD_BASE = Path('/tmp/hia-private-header-core128-001/ordinary-experiment-v2')
BUILD = G / 'inline-native-v1/observation/attempt001'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def write(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o600)


def functions(raw):
    text = raw.decode()
    lines = text.splitlines(keepends=True)
    return {node.name: ''.join(lines[node.lineno - 1:node.end_lineno]).encode()
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}


def replace_all(text, replacements):
    for row in replacements:
        assert text.count(row['before']) == row['count'], row['before'][:100]
        text = text.replace(row['before'], row['after'])
    inverse = text
    for row in reversed(replacements):
        assert inverse.count(row['after']) == row['count'], row['after'][:100]
        inverse = inverse.replace(row['after'], row['before'])
    return text, inverse


def main():
    os.umask(0o077)
    source_commit = json.loads((BASE / 'SOURCE_COMMIT.json').read_bytes())
    publication = json.loads((G / 'INLINE_NATIVE_SMALL_PUBLISHED.json').read_bytes())
    source_files = json.loads((BASE / 'SOURCE_FILES.json').read_bytes())
    assert len(source_files) == 172
    for relative, row in source_files.items():
        path = SOURCE / relative
        assert pin(path.read_bytes()) == {key: row[key] for key in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE(path.stat().st_mode) == row['mode']
    readback = G / 'inline-native-readback-v1/READBACK.json'
    review = json.loads(readback.read_bytes())
    custody = json.loads((G / 'inline-native-custody/MANIFEST.json').read_bytes())
    assert review['status'] == 'COMPLETE_ORIGINAL_DATA_READBACK_PASS'
    assert review['complete_source_files'] == 170 and review['original_component_calls'] == 5
    completed = []
    for case in ('original', 'candidate'):
        old = OLD_BASE / case
        out = BASE / case
        out.mkdir(mode=0o700)
        old_config = json.loads((old / 'INPUTS.json').read_bytes())
        old_input_pin = pin((old / 'INPUTS.json').read_bytes())
        config = copy.deepcopy(old_config)
        selected = {}
        for relative in old_config['build']['selected_files']:
            relative = relative.replace('complete-private-header.core.json', 'complete.core.json')
            path = BUILD / relative
            selected[relative] = {**pin(path.read_bytes()), 'mode': stat.S_IMODE(path.stat().st_mode)}
        host_raw = (old / 'HOST_INTERPRETER.json').read_bytes()
        host = json.loads(host_raw)
        runtime = Path(sys.executable).resolve(strict=True)
        state = runtime.stat()
        actual = [state.st_dev, state.st_ino, state.st_mode, state.st_nlink, state.st_uid,
                  state.st_gid, state.st_size, state.st_mtime_ns, state.st_ctime_ns]
        assert str(runtime) == host['path'] and actual == host['physical']
        assert pin(runtime.read_bytes()) == host['pin']
        config.update(
            schema='hepta.audit.generic-inline.compiler-observation-inputs.v1',
            source_commit=source_commit['commit'], source_tree=source_commit['tree'],
            source_root=str(SOURCE), source_files=source_files,
            source_scope='complete 172-file dependency closure; not complete-repository qualification',
            observation_domain='isolated-8724-compiler-on-valid-' + ('8183' if case == 'original' else '8187') + '-operation-source',
            build_root=str(BUILD), build_readback_path=str(readback),
            expected_build_image=review['image'], host_interpreter_path=str(runtime),
            host_declaration_pin=pin(host_raw))
        config['build'] = {
            'public_commit': publication['commit'], 'member_prefix': 'attempt001/',
            'selected_files': selected, 'members': custody['members'],
            'capsule_path': str(G / 'inline-native-custody/ORIGINALS.zip'),
            'capsule_pin': pin((G / 'inline-native-custody/ORIGINALS.zip').read_bytes()),
            'full_capsule_parts_publication_is_separate_from_original_data_readback': True,
            'independent_readback': {'path': str(readback), 'pin': pin(readback.read_bytes()),
                                     'public_commit': publication['commit']},
        }
        config['recovery']['actual8724_module_calls_repeated'] = False
        config['recovery']['prior128_semantic_calls_repeated'] = False
        config['recovery']['whole_8724_monolithic_self_input_requested'] = False
        config['retained_monolithic_input_instruction_limit'] = 8192
        for field in ('actual_input', 'predecessor_input'):
            path = SOURCE / config[field]['path']
            assert pin(path.read_bytes()) == {key: config[field][key] for key in ('bytes', 'sha256', 'git_blob')}
        assert config['limits'] == old_config['limits']
        raw = wire(config)
        input_pin = pin(raw)
        write(out / 'INPUTS.json', raw)
        write(out / 'HOST_INTERPRETER.json', host_raw)
        write(out / 'observation_io.py', (old / 'observation_io.py').read_bytes())
        write(out / 'prepare_local_inputs.py', Path(__file__).read_bytes())
        write(out / 'DECLARED_INPUTS.json', wire({
            'schema': 'hepta.audit.generic-inline.compiler-declared-inputs.v1',
            'inputs': input_pin, 'source_files': len(source_files), 'original_build_files': len(selected),
            'new_product_calls_by_preparation': 0, 'source_commit': source_commit,
            'case': case, 'actual_source_operations': 8183 if case == 'original' else 8187,
            'constructed_compiler_operations': 8724, 'whole_8724_self_input_requested': False}))
        old_outer = (old / 'observe_compiler.py').read_text()
        old_phase = (old / 'component_phase.py').read_text()
        shared = [{'before': 'INPUTS_PIN = ' + json.dumps(old_input_pin, sort_keys=True, separators=(',', ':')),
                   'after': 'INPUTS_PIN = ' + json.dumps(input_pin, sort_keys=True, separators=(',', ':')), 'count': 1}]
        outer_changes = shared + [
            {'before': '"""Observe one fixed experimental compiler call; emitted machine code remains data."""',
             'after': '"""Observe the complete 8724-operation compiler on one valid full HIA input."""', 'count': 1},
            {'before': "build_review['complete_source_files'] != 155", 'after': "build_review['complete_source_files'] != 170", 'count': 1},
            {'before': "or build_review['normal_component_production_or_cold_qualification_claimed'] is not False):",
             'after': "or build_review['normal_component_production_or_cold_qualification_claimed'] is not False\n"
                      "            or build_review['source_relation']['functions'] != 128\n"
                      "            or build_review['source_relation']['blocks'] != 1527\n"
                      "            or build_review['source_relation']['operations'] != 8724\n"
                      "            or build_review['source_relation']['all_1017_external_relocations_in_exact_source_call_order'] is not True):", 'count': 1},
            {'before': 'out = Path(' + json.dumps(str(old / 'attempt001')) + ')',
             'after': 'out = Path(' + json.dumps(str(out / 'attempt001')) + ')', 'count': 1},
            {'before': 'hepta.audit.private-header.compiler-semantic-observation.v1',
             'after': 'hepta.audit.generic-inline.compiler-semantic-observation.v1', 'count': 1},
            {'before': 'hepta.audit.private-header.compiler-observer-files.v1',
             'after': 'hepta.audit.generic-inline.compiler-observer-files.v1', 'count': 1},
            {'before': 'hepta.audit.private-header.compiler-observation-inputs.v1',
             'after': 'hepta.audit.generic-inline.compiler-observation-inputs.v1', 'count': 1},
        ]
        phase_changes = shared + [
            {'before': '"""One experimental compiler semantic phase; emitted machine code remains data."""',
             'after': '"""One explicit generic-inline compiler phase; emitted machine code remains data."""', 'count': 1},
            {'before': 'hepta.audit.private-header.compiler-semantic-phase.v1',
             'after': 'hepta.audit.generic-inline.compiler-semantic-phase.v1', 'count': 1},
            {'before': 'prepare_hia_private_header_core_experiment',
             'after': 'prepare_hia_generic_inline_compiler_experiment', 'count': 2},
            {'before': 'from hepta.hia_private_header_core_experiment import',
             'after': 'from hepta.hia_generic_inline_compiler_experiment import', 'count': 1},
        ]
        reviews = {}
        for label, name, retained, changes in (
                ('OBSERVER', 'observe_compiler.py', old_outer, outer_changes),
                ('PHASE', 'component_phase.py', old_phase, phase_changes)):
            successor, inverse = replace_all(retained, changes)
            assert inverse == retained
            ast.parse(successor)
            write(out / name, successor.encode())
            write(out / (label + '_REPLACEMENTS.json'), wire(changes))
            write(out / (label + '.diff'), ''.join(difflib.unified_diff(retained.splitlines(True), successor.splitlines(True),
                  fromfile='retained128/' + case + '/' + name, tofile='inline8724/' + case + '/' + name)).encode())
            before, after = functions(retained.encode()), functions(successor.encode())
            unchanged = sorted(name for name in before if before[name] == after.get(name))
            tail = retained[retained.index('    except BaseException as error:\n', retained.index('def main():')):]
            assert successor.endswith(tail)
            reviews[label] = {'before': pin(retained.encode()), 'after': pin(successor.encode()),
                              'full_forward_inverse_equal': True, 'unchanged_functions': unchanged,
                              'complete_original_except_and_finally_tail': pin(tail.encode())}
        assert functions((out / 'observe_compiler.py').read_bytes())['run_stage'] == functions(old_outer.encode())['run_stage']
        assert functions((out / 'component_phase.py').read_bytes())['save_observation'] == functions(old_phase.encode())['save_observation']
        names = {'INPUTS.json', 'DECLARED_INPUTS.json', 'prepare_local_inputs.py', 'observation_io.py',
                 'component_phase.py', 'observe_compiler.py', 'HOST_INTERPRETER.json'}
        write(out / 'OBSERVER_FILES.json', wire({'schema': 'hepta.audit.generic-inline.compiler-observer-files.v1',
              'files': {name: pin((out / name).read_bytes()) for name in sorted(names)}}))
        item = {'schema': 'hepta.audit.generic-inline.compiler-static-review.v1',
                'status': 'FROZEN_FOR_SOURCE_REVIEW', 'case': case, 'observer': reviews['OBSERVER'],
                'phase': reviews['PHASE'], 'inputs': input_pin, 'source_commit': source_commit,
                'source_files': len(source_files), 'actual_build_selected_files': len(selected),
                'native_calls_requested': 1, 'native_calls_run': 0, 'same_original_budgets': True,
                'owner_run_stage_complete_bytes_equal': True, 'actual_input': config['actual_input'],
                'actual_reference': config['reference']['expected'], 'entire_reference_and_workspace_checks_preserved': True,
                'old_127_128_observations_repeated': False, 'old_qualification_inherited': False,
                'ordinary_8724_module_build_repeated': False, 'installed_entry_requested': False,
                'whole_8724_monolithic_self_input_requested': False, 'attempt_exists': (out / 'attempt001').exists()}
        assert not item['attempt_exists']
        write(out / 'STATIC_REVIEW.json', wire(item))
        completed.append({key: item[key] for key in ('case', 'status', 'inputs', 'source_files', 'native_calls_run', 'attempt_exists')})
    write(BASE / 'OBSERVATIONS_FROZEN.json', wire(completed))
    print(json.dumps(completed, sort_keys=True))


if __name__ == '__main__':
    main()
