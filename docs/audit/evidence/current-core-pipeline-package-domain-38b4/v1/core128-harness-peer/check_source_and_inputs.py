"""Independent stdlib-only source/data peer; never import or execute project code."""
from pathlib import Path
import ast
import hashlib
import io
import json
import os
import stat
import struct
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
NEW = Path('/tmp/hia-private-header-core128-001/native-audit-v1')


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


OBSERVED = {}
BYTES = {}


def read(path, expected=None):
    path = Path(path)
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        assert stamp(os.fstat(fd)) == stamp(before)
        with os.fdopen(fd, 'rb', closefd=False) as stream:
            raw = stream.read()
        assert stamp(os.fstat(fd)) == stamp(before)
    finally:
        os.close(fd)
    assert stamp(path.lstat()) == stamp(before)
    observed = {**pin(raw), 'mode': stat.S_IMODE(before.st_mode), 'physical': stamp(before)}
    if expected is not None:
        assert all(observed[k] == expected[k] for k in ('bytes', 'sha256', 'git_blob'))
        if 'mode' in expected:
            assert observed['mode'] == expected['mode']
    if str(path) in OBSERVED:
        assert OBSERVED[str(path)] == observed
    OBSERVED[str(path)] = observed
    BYTES[str(path)] = raw
    return raw


def functions(raw):
    text = raw.decode()
    return {node.name: ast.get_source_segment(text, node).encode()
            for node in ast.parse(text).body if isinstance(node, ast.FunctionDef)}


def relocate(value):
    old = '/workspace/scratch/38b49c2e4241/platform-38b4/'
    new = str(NEW / 'recovered-producers') + '/'
    if isinstance(value, str) and value.startswith(old):
        return new + value[len(old):]
    if isinstance(value, dict):
        return {k: relocate(v) for k, v in value.items()}
    if isinstance(value, list):
        return [relocate(v) for v in value]
    return value


def main():
    result = {'schema': 'hepta.audit.independent-core128-harness-peer.v1',
              'status': 'FAIL', 'project_imports': 0, 'project_calls': 0,
              'native_calls': 0, 'target_executed': False,
              'normal_component_production_qualification': False}
    try:
        source_pairs = {
            'outer': (HERE / 'retained_outer.py', NEW / 'observe_module_build.py'),
            'phase': (HERE / 'retained_phase.py', NEW / 'component_phase.py'),
        }
        expected_old = {'outer': '28b3c1b65010c0c1e164c1a79eae9c22ab6debf1',
                        'phase': '46fe122cfdcd09f591a1fab851502b58d6557e5a'}
        expected_new = {'outer': '12c84f7a6dca3b4c41b7a0bbdce79c0772ee6a5b',
                        'phase': '41671d0c9e80c454604ac9b393cd0fabc6f978cc'}
        replacements = json.loads(read(NEW / 'REPLACEMENTS.json'))
        result['source_relations'] = {}
        for role, (before_path, after_path) in source_pairs.items():
            before, after = read(before_path), read(after_path)
            assert pin(before)['git_blob'] == expected_old[role]
            assert pin(after)['git_blob'] == expected_new[role]
            transformed = before
            for change in replacements[role]:
                a, b = change['old'].encode(), change['new'].encode()
                assert transformed.count(a) == change['occurrences']
                transformed = transformed.replace(a, b)
            assert transformed == after
            inverse = after
            for change in reversed(replacements[role]):
                a, b = change['old'].encode(), change['new'].encode()
                assert inverse.count(b) == change['occurrences']
                inverse = inverse.replace(b, a)
            assert inverse == before
            old_functions, new_functions = functions(before), functions(after)
            shared = sorted(set(old_functions) & set(new_functions))
            unchanged = [name for name in shared if old_functions[name] == new_functions[name]]
            changed = [name for name in shared if name not in unchanged]
            assert changed == (['main', 'verify_current_producers'] if role == 'outer' else ['main'])
            assert set(new_functions) - set(old_functions) == ({'verify_private_header_author'} if role == 'outer' else set())
            if role == 'outer':
                owner_with_trailing_newline = new_functions['run_stage'] + b'\n'
                assert len(owner_with_trailing_newline) == 7017
                assert pin(owner_with_trailing_newline)['git_blob'] == 'f363ab2e81736c3d06b03888a98ca51be376e756'
            main_old, main_new = old_functions['main'], new_functions['main']
            tail_key = b'\n    except BaseException as error:\n'
            assert main_old.count(tail_key) == main_new.count(tail_key) == 1
            old_tail = main_old[main_old.index(tail_key) + 1:]
            new_tail = main_new[main_new.index(tail_key) + 1:]
            assert old_tail == new_tail
            result['source_relations'][role] = {
                'before': pin(before), 'after': pin(after), 'full_forward_and_inverse': True,
                'unchanged_functions': unchanged, 'changed_functions': changed,
                'added_functions': sorted(set(new_functions) - set(old_functions)),
                'exception_tail': pin(new_tail)}
        old_raw = read(HERE / 'retained_INPUTS.json')
        new_raw = read(NEW / 'INPUTS.json')
        assert pin(old_raw)['git_blob'] == '55b5a7cf64ba61f046b01d42e3a8f7a82d51a8cf'
        assert pin(new_raw)['git_blob'] == 'ea559d0d6fe5887825a00250a7b54fceb8eaedcf'
        old, new = json.loads(old_raw), json.loads(new_raw)
        assert new['limits'] == old['limits'] == {
            'prepare_seconds': 60, 'native_call_seconds': 30, 'inspect_seconds': 60,
            'term_seconds': 3, 'kill_seconds': 3, 'native_calls': 5, 'module_count': 2,
            'json_bytes': 8 << 20, 'json_nodes': 1 << 20, 'json_depth': 128,
            'object_bytes': 1 << 20, 'link_bytes': 8 << 20, 'link_workspace_bytes': 16 << 20}
        assert new['schema'] == 'hepta.audit.private-header-core128-module-inputs.v1'
        assert new['source_profile'] == 'hepta.hia.private-header-compiler-complete-modules.v1'
        assert new['component_producer_source_candidate'] == old['source_candidate']
        assert new['component_producer_source_tree'] == old['source_tree']
        assert len(old['source_files']) == 147 and len(new['source_files']) == 155
        assert all(new['source_files'][p] == row for p, row in old['source_files'].items())
        root = Path(new['source_root'])
        actual_paths = sorted(str(p.relative_to(root)) for p in root.rglob('*') if p.is_file())
        assert actual_paths == sorted(new['source_files'])
        for path, row in new['source_files'].items():
            read(root / path, row)
        originals = [row for row in new['producer_files'] if row['group'] != 'private_header_author']
        added = [row for row in new['producer_files'] if row['group'] == 'private_header_author']
        assert len(old['producer_files']) == len(originals) == 99 and len(added) == 7
        assert [relocate(row) for row in old['producer_files']] == originals
        assert len({row['path'] for row in new['producer_files']}) == 106
        for row in new['producer_files']:
            read(row['path'], row)
        for field in ['roles', 'retained_roles', 'canonical_core']:
            assert relocate(old[field]) == new[field]
        assert old['original_report_status'] == new['original_report_status']
        assert new['recovery']['old_physical_stamps_inherited'] is False
        assert new['recovery']['retained_component_calls_repeated'] is False
        assert new['recovery']['previous_module_calls_inherited'] == 0
        assert new['recovery']['candidate_source_is_complete_repository'] is False
        result['inputs'] = {'old': pin(old_raw), 'new': pin(new_raw),
                            'source_files': 155, 'original_source_files_unchanged': 147,
                            'added_sources': sorted(set(new['source_files']) - set(old['source_files'])),
                            'producer_files': 106, 'original_producer_files_unchanged': 99,
                            'source_bytes': sum(row['bytes'] for row in new['source_files'].values()),
                            'producer_bytes': sum(row['bytes'] for row in new['producer_files']),
                            'role_and_canonical_bindings_only_relocated': True,
                            'limits': new['limits'], 'new_recovery_observation': True}
        groups = {}
        for row in originals:
            if Path(row['path']).name == 'RESULT.json':
                report = json.loads(BYTES[row['path']])
                group = row['group']; groups[group] = report
                base = Path(row['path']).parent
                for call in report['calls']:
                    for suffix, field in [('stdin', 'input'), ('stdout', 'stdout'), ('stderr', 'stderr')]:
                        stream = BYTES[str(base / 'calls' / (call['label'] + '.' + suffix + '.bin'))]
                        assert pin(stream) == call[field]
        for group, status in new['original_report_status'].items():
            assert groups[group]['status'] == status
        current_root = Path(new['roles']['frontend']['producer_report']).parent
        current = json.loads(BYTES[str(current_root / 'RESULT.json')])
        assert current['status'] == 'NATIVE_CORE_OWNER_EMISSION_PASS'
        assert current['source_candidate'] == new['component_producer_source_candidate']
        assert current['source_tree'] == new['component_producer_source_tree']
        assert current['generated_target_executed'] is False
        calls = {call['label']: call for call in current['calls']}
        assert list(calls) == [r + suffix for r in ('frontend','object','linker') for suffix in ('-core','-project','-flat')]
        for call in current['calls']:
            assert call['returncode'] == 0 and call['timed_out'] is False
            assert call['root_reaped'] is True and call['group_present_after_cleanup'] is False
        def stream(label, suffix):
            return BYTES[str(current_root / 'calls' / (label + '.' + suffix + '.bin'))]
        role_data = {}
        for role, row in new['roles'].items():
            profile = 'div' if role == 'linker' else 'v1'
            core = stream(role + '-core', 'stdout')
            assert stream(role + '-core', 'stdin') == BYTES[str(root / row['source_path'])]
            assert core == BYTES[new['canonical_core'][role]['path']]
            assert stream(role + '-project', 'stdin') == b'[' + core + b',"f0",1]'
            assert stream(role + '-flat', 'stdin') == stream(role + '-project', 'stdout')
            assert calls[role + '-flat']['image'] == profile
            assert current['images'][profile]['pin'] == row['compiler_pin']
            assert row['image_pin'] == pin(stream(role + '-flat', 'stdout'))
            assert row['compiler_pin'] == pin(BYTES[row['compiler_original']])
            assert current['programs'][role]['actual_compiler_image'] == row['compiler_pin']
            assert current['programs'][role]['flat_machine_code'] == row['image_pin']
            assert current['programs'][role]['selected_normal_profile'] == profile
            assert row['manifest']['compiler_sha256'] == row['compiler_pin']['sha256']
            role_data[role] = {'image': row['image_pin'], 'compiler': row['compiler_pin'],
                               'producer_report': row['producer_report_pin'], 'label': row['producer_label'],
                               'profile': profile, 'full_source_core_wire_flat_chain': True}
        result['retained_production'] = {'original_status': new['original_report_status'], 'roles': role_data,
                                         'original_calls_not_repeated': True}
        author = new['private_header_author']
        assert sorted(row['path'] for row in added) == sorted(row['path'] for row in author.values())
        result_raw = BYTES[author['result']['path']]
        report = json.loads(result_raw)
        assert report['passed'] is True and report['before'] == report['after']
        assert len(report['before']) == 88 and not report['forbidden_events'] and not report['unexpected_project_files']
        assert report['native_product_calls'] == report['vm_calls'] == report['external_assembler_calls'] == 0
        assert [row['name'] for row in report['calls']] == ['generate', 'check']
        assert all(row['returncode'] == 0 for row in report['calls'])
        raw_source = BYTES[str(root / new['actual_compiler_source'])]
        assert raw_source == BYTES[author['hia']['path']]
        assert pin(raw_source) == report['products']['generated.hepta'] == report['output']['pin']
        assert pin(BYTES[author['core']['path']]) == report['products']['generated.canonical.core.json']
        assert new['predecessor_compiler_source_pin'] == old['actual_compiler_source_pin']
        assert pin(BYTES[str(root / new['predecessor_compiler_source'])]) == old['actual_compiler_source_pin']
        capsule = BYTES[author['capsule']['path']]
        manifest = json.loads(BYTES[author['capsule_manifest']['path']])
        members = manifest['members']
        with zipfile.ZipFile(io.BytesIO(capsule)) as archive:
            assert archive.testzip() is None
            assert len(archive.infolist()) == len(members) == manifest['member_count'] == 139
            assert {info.filename for info in archive.infolist()} == {row['path'] for row in members}
            for row in members:
                info = archive.getinfo(row['path'])
                assert pin(archive.read(info)) == row['pin']
                assert oct(info.external_attr >> 16) == row['mode']
            assert sum(info.file_size for info in archive.infolist()) == manifest['expanded_bytes']
        result['source_author'] = {'result': pin(result_raw), 'normal_calls': ['generate','check'],
                                  'source': pin(raw_source), 'predecessor': new['predecessor_compiler_source_pin'],
                                  'capsule': pin(capsule), 'all_members_verified': 139,
                                  'source_calls_repeated': False}
        io_raw = read(NEW / 'observation_io.py')
        assert len(io_raw) == 5992 and pin(io_raw)['git_blob'] == 'e05f32426fd720e2141bb1f918d1bfe2aa29ed3e'
        observer_manifest = json.loads(read(NEW / 'OBSERVER_FILES.json'))
        for path, row in observer_manifest['files'].items():
            read(NEW / path, row)
        declaration = json.loads(read(NEW / 'HOST_INTERPRETER.json'))
        host_path = Path(declaration['path'])
        assert str(host_path) == '/opt/codex/runtimes/codex-primary-runtime/dependencies/python/bin/python3.12'
        host_raw = read(host_path, declaration['pin'])
        assert OBSERVED[str(host_path)]['physical'] == declaration['physical']
        assert host_path.stat().st_uid == declaration['expected_uid']
        assert host_path.stat().st_gid == declaration['expected_gid']
        assert host_path.stat().st_nlink == declaration['expected_nlink']
        assert OBSERVED[str(host_path)]['mode'] == declaration['expected_mode']
        result['host_interpreter'] = pin(host_raw)
        result['attempt001_present_at_review'] = (NEW / 'attempt001').exists()
        result['status'] = 'SOURCE_AND_FIXED_INPUTS_REVIEW_GO'
    except BaseException as error:
        result['first_error'] = {'type': type(error).__name__, 'message': str(error), 'traceback': traceback.format_exc()}
    finally:
        physical_after = {path: stamp(Path(path).lstat()) for path in OBSERVED}
        unchanged = all(physical_after[path] == row['physical'] for path, row in OBSERVED.items())
        result['complete_bytes_observed_files'] = len(OBSERVED)
        result['all_observed_physical_unchanged'] = unchanged
        if not unchanged:
            result['status'] = 'FAIL'
        (HERE / 'FULL_INPUT_READBACK.json').write_text(json.dumps(OBSERVED, sort_keys=True, indent=2) + '\n')
        result['full_input_readback'] = pin((HERE / 'FULL_INPUT_READBACK.json').read_bytes())
        (HERE / 'STATIC.json').write_text(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps(result, sort_keys=True))
    return 0 if result['status'] == 'SOURCE_AND_FIXED_INPUTS_REVIEW_GO' else 1


if __name__ == '__main__':
    raise SystemExit(main())
