"""Bind two positive ordinary requests from existing complete source and producer data."""
from pathlib import Path
import ast
import difflib
import hashlib
import json
import os
import stat

D = Path('/tmp/hia-native-budgeted-projection-001')
S = D / 'source'
H = D / 'ordinary-v1'


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(v):
    return [v.st_dev, v.st_ino, v.st_mode, v.st_nlink, v.st_uid, v.st_gid,
            v.st_size, v.st_mtime_ns, v.st_ctime_ns]


def row(path):
    path = Path(path)
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and not before.st_mode & 0o022
    raw = path.read_bytes()
    assert stamp(before) == stamp(path.lstat())
    return {'path': str(path), **pin(raw), 'mode': stat.S_IMODE(before.st_mode)}


def write(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + '\n').encode()
    with path.open('xb') as stream:
        stream.write(raw)
    path.chmod(0o600)
    assert path.read_bytes() == raw
    return pin(raw)


def main():
    assert not (H / 'attempt001').exists() and not (H / 'INPUTS.json').exists()
    index = json.loads((D / 'ORDINARY_SOURCE_FILES.json').read_bytes())
    assert index['source_commit'] == '00497314c77a1858587cfc55431694d509295824'
    source_files = {}
    inputs = {}
    for item in index['files']:
        observed = row(S / item['path'])
        assert all(observed[k] == item[k] for k in ('bytes', 'sha256', 'git_blob'))
        source_files[item['path']] = {k: observed[k] for k in ('bytes', 'sha256', 'git_blob', 'mode')}
        inputs['source:' + item['path']] = observed
    assert len(source_files) == 188
    old_inputs = json.loads((D / 'normal-build-v1/INPUTS.json').read_bytes())
    for name, item in old_inputs['inputs'].items():
        observed = row(Path(item['path']))
        assert all(observed[k] == item[k] for k in ('bytes', 'sha256', 'git_blob', 'mode'))
        inputs['normal_input:' + name] = observed
    normal_out = D / 'normal-build-v1/attempt001'
    inventory = json.loads((D / 'normal-build-readback-v2/FILES.json').read_bytes())
    for name, item in inventory['actual_original_files'].items():
        observed = row(normal_out / name)
        assert all(observed[k] == item[k] for k in ('bytes', 'sha256', 'git_blob', 'mode'))
        inputs['normal_original:' + name] = observed
    build = {'flat': row(normal_out / 'phase/projector.flat'),
        'core': row(normal_out / 'phase/calls/01-projector-core/stdout.bin'),
        'projected': row(normal_out / 'phase/calls/02-projector-wire/stdout.bin'),
        'phase_result': row(normal_out / 'phase/RESULT.json'),
        'outer_result': row(normal_out / 'RESULT.json'), 'owner': row(normal_out / 'owner.json'),
        'readback': row(D / 'normal-build-readback-v2/READBACK.json'), 'streams': {}}
    for name in ('01-projector-core', '02-projector-wire', '03-projector-flat'):
        build['streams'][name] = {stream: row(normal_out / 'phase/calls' / name / (stream + '.bin'))
                                 for stream in ('stdin', 'stdout', 'stderr')}
    inputs['normal_readback'] = build['readback']
    inputs['model_result'] = row(D / 'policy-model-attempt001/RESULT.json')
    inputs['source_index'] = row(D / 'ORDINARY_SOURCE_FILES.json')
    cases = {}
    locations = {
        'inline8724': ('examples/hia_bootstrap/selfhost_private_header_inline',
            '/tmp/hia-private-header-inline-core-002/source-data-attempt001/core-requests/requests.json'),
        'capacity8262': ('examples/hia_capacity/generic_budgeted_8262',
            '/tmp/hia-generic-budgeted-core-001/source-data-attempt001/core-requests/requests.json')}
    for name, (stem, requests_path) in locations.items():
        case = {'input': row(D / 'policy-model-attempt001' / (name + '.input.json')),
            'core': row(S / (stem + '.core.json')), 'partition': row(S / (stem + '.partition.json')),
            'original_requests': row(Path(requests_path)),
            'expected_packet': row(D / 'policy-model-attempt001' / (name + '.packet')),
            'modules': [row(D / 'policy-model-attempt001' / (name + '.module%02d.json' % i)) for i in range(2)],
            'public_module_index': 0, 'output_profiles': ['elf', 'flat']}
        for key in ('input', 'core', 'partition', 'original_requests', 'expected_packet'):
            inputs[name + ':' + key] = case[key]
        for i, item in enumerate(case['modules']):
            inputs[name + ':module%d' % i] = item
        original = json.loads(Path(requests_path).read_bytes())
        canonical = lambda x: json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()
        assert [canonical(x['json_input']) for x in original['module_requests']] == [Path(x['path']).read_bytes() for x in case['modules']]
        envelope = json.loads(Path(case['input']['path']).read_bytes())
        assert envelope['core'] == json.loads(Path(case['core']['path']).read_bytes())
        assert envelope['partition'] == json.loads(Path(case['partition']['path']).read_bytes())
        cases[name] = case
    producer_index = json.loads((D / 'NORMAL_SOURCE_FILES.json').read_bytes())
    producer_sources = {item['path']: source_files[item['path']] for item in producer_index['files']}
    assert len(producer_sources) == 185
    config = {'schema': 'hepta.native-budgeted-projector.two-positive-inputs.v1',
        'source_commit': index['source_commit'], 'source_tree': index['source_tree'],
        'producer_source_commit': producer_index['source_commit'], 'producer_source_tree': producer_index['source_tree'],
        'source_root': str(S), 'source_files': source_files, 'producer_sources': producer_sources,
        'inputs': inputs, 'build': build, 'case_order': ['inline8724', 'capacity8262'], 'cases': cases,
        'sources': {name: row(H / name) for name in ('observation_io.py', 'process_owner.py', 'phase_entry.py')},
        'hosted_whole_core_admission': True, 'native_projector_replaces_full_core_verifier': False,
        'normal_component_production': False, 'whole_hia_closure_claimed': False,
        'native_calls': 2, 'per_call_seconds': 30, 'term_seconds': 3, 'kill_seconds': 3,
        'qualification_seconds': 180, 'cleanup_seconds': 3, 'output_bytes': 16 << 20,
        'workspace_bytes': 75874440, 'workspace_part_max_bytes': 32 << 20,
        'original_custody_per_file_limit': 64 << 20}
    tool = Path('/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12')
    toolrow = row(tool)
    value = tool.lstat()
    interpreter = {'path': str(tool), 'expected_uid': value.st_uid, 'expected_gid': value.st_gid,
        'expected_nlink': value.st_nlink, 'expected_mode': stat.S_IMODE(value.st_mode),
        'physical': stamp(value), 'pin': {k: toolrow[k] for k in ('bytes', 'sha256', 'git_blob')},
        'project_input_ownership_exception': False, 'executed_python_code_attested': False}
    host_pin = write(H / 'HOST_INTERPRETER.json', interpreter)
    config_pin = write(H / 'INPUTS.json', config)
    for name in ('phase.py', 'component_phase.py'):
        p = H / name
        before = p.read_text()
        assert before.count('INPUTS_PIN = None') == 1
        after = before.replace('INPUTS_PIN = None', 'INPUTS_PIN = ' + repr(config_pin))
        if name == 'phase.py':
            assert after.count('HOST_INTERPRETER_PIN = None') == 1
            after = after.replace('HOST_INTERPRETER_PIN = None', 'HOST_INTERPRETER_PIN = ' + repr(host_pin))
        ast.parse(after)
        (H / (name + '.unbound')).write_text(before)
        p.write_text(after)
        (H / (name + '.binding.diff')).write_text(''.join(difflib.unified_diff(before.splitlines(keepends=True),after.splitlines(keepends=True),fromfile=name+'.unbound',tofile=name)))
    report = {'config': config_pin, 'interpreter_declaration': host_pin,
        'source_files': len(source_files), 'source_bytes': sum(x['bytes'] for x in source_files.values()),
        'input_rows': len(inputs), 'unique_input_files': len({x['path'] for x in inputs.values()}),
        'actual_image': build['flat'], 'native_calls_executed': 0,
        'preparation': 'stdlib byte binding only; no project import or target call',
        'workspace_free_bytes': os.statvfs('/workspace').f_bavail * os.statvfs('/workspace').f_frsize,
        'tmp_free_bytes': os.statvfs('/tmp').f_bavail * os.statvfs('/tmp').f_frsize}
    write(D / 'ORDINARY_BINDINGS.json', report)
    print(json.dumps(report, sort_keys=True))


if __name__ == '__main__':
    main()
