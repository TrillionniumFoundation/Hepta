"""Freeze the explicit 8724-operation compiler's original seven-stage build."""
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
OLD = G / 'native-witness-v2'
ROOT = Path('/tmp/hia-private-header-inline-core-002')
BASE = G / 'inline-native-v1'
H = BASE / 'observation'
S = BASE / 'source'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def write(path, raw, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(mode)
    assert path.read_bytes() == raw


def functions(raw):
    text = raw.decode()
    lines = text.splitlines(keepends=True)
    return {n.name: ''.join(lines[n.lineno - 1:n.end_lineno]).encode()
            for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}


def main():
    BASE.mkdir(mode=0o700)
    H.mkdir(mode=0o700)
    S.mkdir(mode=0o700)
    old = json.loads((OLD / 'INPUTS.json').read_bytes())
    config = copy.deepcopy(old)
    for relative, row in old['source_files'].items():
        raw = (G / 'source' / relative).read_bytes()
        assert pin(raw) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
        write(S / relative, raw, row['mode'])
    public = json.loads((ROOT / 'PUBLIC_SOURCE.json').read_bytes())
    assert public['commit'] == '943c2b5ff362d50d2bf13260279776fe5ef10884'
    for row in public['new_files']:
        raw = (ROOT / 'source' / row['path']).read_bytes()
        assert pin(raw)['git_blob'] == row['git_blob'] and len(raw) == row['bytes']
        write(S / row['path'], raw)
    config['source_files'] = {p.relative_to(S).as_posix(): {**pin(p.read_bytes()), 'mode': stat.S_IMODE(p.stat().st_mode)}
                              for p in sorted(S.rglob('*')) if p.is_file()}
    assert len(config['source_files']) == 170
    for name, row in old['source_files'].items():
        assert config['source_files'][name] == row
    config['producer_files'] = [row for row in old['producer_files'] if row['group'] != 'generic_source_data']
    assert len(config['producer_files']) == 99
    for row in config['producer_files']:
        path = Path(row['path'])
        assert pin(path.read_bytes()) == {k: row[k] for k in ('bytes', 'sha256', 'git_blob')}
        assert stat.S_IMODE(path.stat().st_mode) == row['mode']
    config.update(schema='hepta.audit.generic-inline-compiler-inputs.v1', source_root=str(S),
                  source_candidate=public['commit'], source_tree=public['tree'],
                  source_data_original_source_root=str(ROOT / 'source'),
                  actual_program_source='examples/hia_bootstrap/selfhost_private_header_inline.hepta',
                  actual_partition='examples/hia_bootstrap/selfhost_private_header_inline.partition.json',
                  scope='explicit complete 8724-operation compiler module build; not normal production or cold qualification')
    config['actual_program_source_pin'] = pin((S / config['actual_program_source']).read_bytes())
    config['actual_partition_pin'] = pin((S / config['actual_partition']).read_bytes())
    config['expected_capacity'] = {'functions': 128, 'ordinary_operations': 8724, 'module_operations': [4917, 3807],
                                  'module_definitions': [64, 64], 'module_imports': [52, 0],
                                  'module_function_records': [116, 64], 'cross_module_calls': 1017,
                                  'retained_monolithic_input_instruction_limit': 8192}
    config['recovery'] = {'kind': 'new fixed capture for the actual 8724 compiler source',
                          'old_physical_stamps_inherited': False, 'previous_module_calls_inherited': 0,
                          'original_source_files': 165, 'added_source_files': 5, 'source_files': 170,
                          'retained_component_calls_repeated': False,
                          'component_source_commit': config['component_producer_source_candidate'],
                          'component_source_tree': config['component_producer_source_tree'],
                          'candidate_source_is_complete_repository': False,
                          'six_original_source_data_operations_repeated': False,
                          'whole_8724_input_accepted_by_resulting_monolithic_entry_claimed': False}
    files = {
        'result': ROOT / 'source-data-attempt001/RESULT.json',
        'readback': ROOT / 'source-custody-v1/READBACK.json',
        'capsule': ROOT / 'source-custody-v1/ORIGINALS.zip',
        'manifest': ROOT / 'source-custody-v1/MANIFEST.json',
        'observer': ROOT / 'observe_source_data.py',
        'inputs': ROOT / 'SOURCE_DATA_INPUTS.json',
        'parent_core': ROOT / 'inputs/PARENT.core.json',
        'relation_reader': ROOT / 'read_inline_relation.py',
        'relation': ROOT / 'source-data-attempt001/INLINE_RELATION.json',
        'peer': G / 'inline-source-peer-v1/READBACK.json',
        'peer_files': G / 'inline-source-peer-v1/FILES.json',
        'peer_reader': G / 'read_root_inline_source.py',
        'hia': ROOT / 'source-data-attempt001/generated/selfhost_private_header_inline.hepta',
        'core': ROOT / 'source-data-attempt001/generated/selfhost_private_header_inline.core.json',
        'partition': ROOT / 'source-data-attempt001/generated/selfhost_private_header_inline.partition.json',
        'projection': ROOT / 'source-data-attempt001/hia-requests/projection.json',
        'requests': ROOT / 'source-data-attempt001/hia-requests/requests.json',
    }
    for call in ('generate', 'check', 'hia-requests', 'hia-requests-check', 'core-requests', 'core-requests-check'):
        for suffix in ('stdout', 'stderr'):
            files[call + '.' + suffix] = ROOT / 'source-data-attempt001' / (call + '.' + suffix)
    source_data = {}
    for label, path in files.items():
        row = {'path': str(path), **pin(path.read_bytes()), 'mode': stat.S_IMODE(path.stat().st_mode), 'group': 'inline_source_data'}
        source_data[label] = row
        config['producer_files'].append(row)
    config['source_data'] = source_data
    assert len(config['producer_files']) == 128 and len(source_data) == 29
    host_raw = (OLD / 'HOST_INTERPRETER.json').read_bytes()
    host = json.loads(host_raw)
    path = Path(sys.executable).resolve(strict=True)
    st = path.stat()
    actual_stamp = [st.st_dev, st.st_ino, st.st_mode, st.st_nlink, st.st_uid, st.st_gid,
                    st.st_size, st.st_mtime_ns, st.st_ctime_ns]
    assert str(path) == host['path'] and actual_stamp == host['physical'] and pin(path.read_bytes()) == host['pin']
    write(H / 'INPUTS.json', wire(config))
    config_pin = pin((H / 'INPUTS.json').read_bytes())
    write(H / 'HOST_INTERPRETER.json', host_raw)
    write(H / 'observation_io.py', (OLD / 'observation_io.py').read_bytes())
    write(H / 'prepare_observer_inputs.py', Path(__file__).read_bytes())
    changes, review = {}, {}
    for label, filename in [('outer', 'observe_module_build.py'), ('phase', 'component_phase.py')]:
        before = (OLD / filename).read_text()
        after = before
        replacements = []

        def replace(old_text, new_text, count=1):
            nonlocal after
            assert after.count(old_text) == count, (filename, old_text[:100])
            after = after.replace(old_text, new_text)
            replacements.append({'old': old_text, 'new': new_text, 'occurrences': count})

        replace(next(line for line in before.splitlines() if line.startswith('INPUTS_PIN = ')), 'INPUTS_PIN = ' + repr(config_pin))
        if label == 'outer':
            old_verifier = functions(before.encode())['verify_generic_source_data'].decode()
            new_verifier = (G / 'inline_native_source_verifier.py').read_text().rstrip('\n')
            replace(old_verifier, new_verifier)
            replace('"""Observe one explicit whole-program capacity build; never call the produced entry."""',
                    '"""Observe the complete 8724-operation compiler build; never call the produced entry."""')
            replace('"hepta.audit.generic-budgeted-capacity-build.v1"', '"hepta.audit.generic-inline-compiler-build.v1"')
            replace('"explicit-whole-program-8262-operation-witness"', '"explicit-whole-program-8724-operation-inline-compiler"')
        else:
            replace('"""Explicit whole-program capacity phase; never execute the produced ELF."""',
                    '"""Explicit whole-program inline-compiler phase; never execute the produced ELF."""')
            replace('the complete 8262-operation witness requires exactly two produced objects',
                    'the complete 8724-operation compiler requires exactly two produced objects')
        inverse = after
        for row in reversed(replacements):
            assert inverse.count(row['new']) == row['occurrences']
            inverse = inverse.replace(row['new'], row['old'])
        assert inverse == before
        ast.parse(after)
        write(H / filename, after.encode())
        write(H / 'retained' / filename, before.encode())
        write(H / (label.upper() + '.diff'), ''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
              fromfile='retained8262/' + filename, tofile='actual8724/' + filename)).encode())
        old_functions, new_functions = functions(before.encode()), functions(after.encode())
        unchanged = sorted(name for name in old_functions if old_functions[name] == new_functions.get(name))
        tail_start = before.rindex('    except BaseException as error:\n        result["first_exception"]') if label == 'outer' else before.index('    except BaseException as error:\n        record["first_exception"]')
        tail = before[tail_start:]
        assert after.endswith(tail)
        if label == 'outer':
            assert new_functions['run_stage'] == old_functions['run_stage']
            assert new_functions['verify_producers'] == old_functions['verify_producers']
            assert new_functions['verify_current_producers'] == old_functions['verify_current_producers']
        changes[label] = replacements
        review[label] = {'before': pin(before.encode()), 'after': pin(after.encode()),
                         'full_forward_inverse_equal': True, 'unchanged_functions': unchanged,
                         'complete_exception_and_finally_tail': pin(tail.encode())}
    write(H / 'REPLACEMENTS.json', wire(changes))
    files = ('INPUTS.json', 'prepare_observer_inputs.py', 'observation_io.py', 'component_phase.py',
             'observe_module_build.py', 'HOST_INTERPRETER.json')
    write(H / 'OBSERVER_FILES.json', wire({'schema': 'hepta.current-budgeted-observer-files.v1',
          'files': {name: pin((H / name).read_bytes()) for name in files}}))
    review.update(schema='hepta.audit.inline-native-frozen-review.v1', status='FROZEN_FOR_SOURCE_REVIEW',
                  source_commit=public['commit'], source_tree=public['tree'], source_files=170,
                  original_source_files_exact=165, original_producer_files_exact=99,
                  complete_source_data_files=29, producer_files=128, inputs=config_pin,
                  original_limits_unchanged=config['limits'] == old['limits'], limits=config['limits'],
                  native_calls_run=0, attempt_exists=(H / 'attempt001').exists(),
                  expected_capacity=config['expected_capacity'])
    assert not review['attempt_exists']
    write(H / 'STATIC_REVIEW.json', wire(review))
    write(BASE / 'SOURCE_FILES.json', wire(config['source_files']))
    print(json.dumps(review, sort_keys=True))


if __name__ == '__main__':
    main()
