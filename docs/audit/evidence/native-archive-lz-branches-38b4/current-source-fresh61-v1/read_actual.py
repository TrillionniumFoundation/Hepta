"""Pure-data readback of completed fresh61; never re-execute any product.

Preserve the original adapter FAIL caused by a duplicate capture-policy flag.
Run only its byte-exact retained data validator, and independently verify source
Merkle maps, physical identity, all call streams and the actual product report.
"""
from pathlib import Path
import ast
import difflib
import gzip
import hashlib
import json
import os
import stat
import subprocess

HERE = Path(__file__).resolve().parent
ACTUAL = HERE / 'attempt001'
OUTPUT = HERE / 'actual-readback'

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(st):
    return [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns,
            st.st_ctime_ns, st.st_mode, st.st_nlink]

def read(path):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    first = path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, path
    raw = path.read_bytes()
    assert stamp(first) == stamp(path.lstat()) and len(raw) == first.st_size, path
    return raw, stamp(first)

def check(raw, expected):
    actual = pin(raw)
    assert all(actual[k] == expected[k] for k in actual if k in expected), expected

def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()

def functions(raw):
    lines = raw.decode().splitlines(True)
    return {n.name: ''.join(lines[n.lineno-1:n.end_lineno]).encode()
            for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}

def tree_identity(rows):
    root = {}
    for row in rows:
        parts = row['path'].split('/')
        folder = root
        for part in parts[:-1]:
            folder = folder.setdefault(part, {})
        assert parts[-1] not in folder
        folder[parts[-1]] = (row['mode'], row['git_blob'])
    def digest(folder):
        entries = []
        for name, item in folder.items():
            if isinstance(item, dict):
                entries.append((name.encode() + b'/', b'40000 ' + name.encode() + b'\0' + bytes.fromhex(digest(item))))
            else:
                mode, sha = item
                entries.append((name.encode(), mode.encode() + b' ' + name.encode() + b'\0' + bytes.fromhex(sha)))
        raw = b''.join(value for _, value in sorted(entries))
        return hashlib.sha1(b'tree ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
    return digest(root)

def main():
    assert not OUTPUT.exists()
    config_raw, _ = read(HERE / 'INPUTS.json')
    check(config_raw, {'git_blob': 'c4e99a8566707dec4651a45932965f04072a2405'})
    config = json.loads(config_raw)
    source = Path(config['source'])
    assert config['head'] == '1c220c2be4a640d2861fea48610cb55d8998d1d3'
    assert config['tree'] == 'f00b57703e36985f0d7a4cefe8bc519352c4ae44'
    actual_observer, _ = read(HERE / 'observe_fresh61.py')
    check(actual_observer, {'git_blob': '70cef16eae777b06132db26f985163f7c82c4753'})
    original, _ = read(HERE / 'observe_normal61.original.py')
    check(original, {'git_blob': 'f665e5917a66792980fd34953da0cb08631f77ba'})
    funcs = functions(actual_observer)
    chosen = ('pin', 'stamp', 'ordinary', 'retain', 'require', 'canonical', 'blob', 'validate_fresh_preseed')
    assert all(funcs[name] == functions(original)[name] for name in chosen)
    selected = [n for n in ast.parse(actual_observer).body
                if isinstance(n, ast.FunctionDef) and n.name in chosen]
    assert len(selected) == len(chosen)
    constants = {}
    for node in ast.parse(actual_observer).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                constants[node.targets[0].id] = ast.literal_eval(node.value)
            except (ValueError, TypeError):
                pass
    namespace = dict(Path=Path, hashlib=hashlib, json=json, stat=stat,
                     SOURCE=source, HEAD=config['head'], PRESEED=ACTUAL / 'fresh-preseed',
                     SUPPLIER=ACTUAL / 'inputs', captured={}, report={})
    for name in ('ROOT_ROWS', 'EXPECTED_SEED_SOURCES', 'EXPECTED_SEED_CALLS', 'EXPECTED_PRODUCTS'):
        namespace[name] = constants[name]
    # No main, owner, project import, subprocess, or product call is compiled.
    exec(compile(ast.Module(body=selected, type_ignores=[]), '<retained-pure-data-validator>', 'exec'), namespace)
    outer_raw, outer_stamp = read(ACTUAL / 'RESULT.json')
    outer = json.loads(outer_raw)
    assert outer['status'] == 'FAIL' and outer['fresh_preseed_passed'] is False
    assert outer['preseed_source_unchanged'] is True and outer['postflight_errors'] == []
    assert outer['all_captured_inputs_attempted'] is True
    assert outer['captured_inputs_before'] == outer['captured_inputs_after']
    assert outer['source_head'] == config['head'] and outer['source_tree'] == config['tree']
    assert outer['limits'] == config['normal_scope']
    assert outer['original_fresh_preseed_owner'] == constants['PREPARATION_OWNER_PIN']
    assert 'assert value == captured[str(path)]' in outer['error']
    first_source = source / 'examples/hia_bootstrap/cold_build_entry.hepta'
    assert outer['error'].rstrip().endswith('AssertionError: ' + str(first_source))
    recorded = outer['captured_inputs_before'][str(first_source)]
    first_raw, first_stamp = read(first_source)
    assert recorded['physical_identity_required'] is True
    check(first_raw, recorded['pin'])
    assert first_stamp == recorded['stamp']
    assert len(outer['calls']) == 1
    owner = outer['calls'][0]
    assert owner['returncode'] == 0 and owner['timed_out'] is False
    assert owner['leader_reaped'] and owner['process_group_absent'] and owner['echild']
    assert owner['waitpid'] is None and 0 <= owner['wall_seconds'] < 600
    for name in ('stdout', 'stderr'):
        raw, _ = read(ACTUAL / 'preseed-owner' / name)
        check(raw, owner[name])
    assert owner['stderr']['bytes'] == 0
    expected_argv = [outer['environment']['executable'], '-B', '-m', 'tools.hia_native_cold_preseed',
                     '--source', str(source), '--output', str(ACTUAL / 'fresh-preseed'),
                     '--root-receipt', str(ACTUAL / 'inputs/root-transport-locators.json')]
    assert owner['argv'] == expected_argv
    maps = []
    for key in ('source_before', 'preseed_source_after', 'source_after'):
        descriptor = outer[key]
        packed, _ = read(ACTUAL / descriptor['path'])
        raw = gzip.decompress(packed)
        check(raw, descriptor)
        rows = json.loads(raw)
        assert descriptor['errors'] == [] and descriptor['unknown'] == []
        assert len(rows) == descriptor['files'] == config['source_count'] == 11347
        assert sum(row['bytes'] for row in rows) == descriptor['source_bytes'] == config['source_bytes'] == 722368835
        assert tree_identity(rows) == config['tree']
        maps.append(rows)
    assert maps[0] == maps[1] == maps[2]
    physical_maps = []
    for key in ('preseed_source_physical_before', 'preseed_source_physical_after'):
        descriptor = outer[key]
        packed, _ = read(Path(descriptor['path']))
        check(packed, descriptor['compressed'])
        raw = gzip.decompress(packed)
        check(raw, descriptor)
        physical_maps.append(json.loads(raw))
    assert physical_maps[0] == physical_maps[1]
    assert set(physical_maps[0]) == {row['path'] for row in maps[0]}
    for row in maps[0]:
        raw, identity = read(source / row['path'])
        check(raw, row)
        assert identity == physical_maps[0][row['path']], row['path']
        assert stat.S_IMODE(identity[5]) == (0o755 if row['mode'] == '100755' else 0o644)
    env = {'PATH': '/usr/bin:/bin', 'LANG': 'C', 'LC_ALL': 'C', 'GIT_NO_LAZY_FETCH': '1',
           'GIT_OPTIONAL_LOCKS': '0', 'GIT_TERMINAL_PROMPT': '0',
           'GIT_CONFIG_NOSYSTEM': '1', 'GIT_CONFIG_GLOBAL': '/dev/null'}
    def git(*argv):
        run = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(source), *argv],
                             env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        assert run.returncode == 0, run.stderr
        return run.stdout
    assert git('rev-parse', 'HEAD').decode().strip() == config['head']
    assert git('rev-parse', 'HEAD^{tree}').decode().strip() == config['tree']
    assert not git('status', '--porcelain=v1', '--untracked-files=all') and not git('ls-files', '--others', '-z')
    value = namespace['validate_fresh_preseed']()
    assert namespace['report']['fresh_preseed_passed'] is True
    retained = namespace['captured']
    for path, expected in retained.items():
        raw, identity = read(Path(path))
        check(raw, expected['pin'])
        assert identity == list(expected['stamp']), path
    manifest = []
    for path in sorted(ACTUAL.rglob('*')):
        assert not path.is_symlink(), path
        if path.is_dir():
            continue
        raw, identity = read(path)
        manifest.append({'path': path.relative_to(ACTUAL).as_posix(), **pin(raw),
                         'mode': stat.S_IMODE(identity[5]), 'physical': identity})
    original_preseed, _ = read(ACTUAL / 'fresh-preseed/report.json')
    check(original_preseed, outer['original_preseed_terminal_report'])
    assert value == json.loads(original_preseed)
    assert read(ACTUAL / 'RESULT.json') == (outer_raw, outer_stamp)
    repair = actual_observer
    old = b'            retain(SOURCE / name, expected)\n'
    assert repair.count(old) == 2
    repair = repair.replace(old, b'            retain(SOURCE / name, expected, identity=False)\n')
    assert all(functions(repair)[name] == funcs[name] for name in chosen)
    diff = ''.join(difflib.unified_diff(actual_observer.decode().splitlines(True), repair.decode().splitlines(True),
                                      fromfile='actual-observer-preserved.py', tofile='unexecuted-capture-policy-fix.py')).encode()
    OUTPUT.mkdir(mode=0o700)
    for name, raw in [('MANIFEST.json', encoded(manifest)), ('CAPTURE_POLICY_FIX.diff', diff),
                      ('observe_fresh61.capture-policy-fixed.unexecuted.py', repair)]:
        (OUTPUT / name).write_bytes(raw)
        (OUTPUT / name).chmod(0o600)
        assert (OUTPUT / name).read_bytes() == raw
    result = {
        'schema': 'hepta.current-fresh61.complete-original-readback.v1',
        'status': 'ORIGINAL_FRESH61_DATA_PASS_WITH_ADAPTER_POLICY_FAILURE',
        'original_outer_status': 'FAIL', 'original_outer': pin(outer_raw),
        'original_outer_unmodified': True, 'original_observer': pin(actual_observer),
        'original_product_report': pin(original_preseed), 'original_product_passed': True,
        'source_head': config['head'], 'source_tree': config['tree'],
        'source_files': 11347, 'source_bytes': 722368835,
        'three_complete_source_maps_and_merkle_equal': True,
        'complete_physical_source_before_after_and_current_equal': True,
        'original_61_invocations_all_rc0': True, 'original_183_call_streams_full_read': True,
        'original_16_source_roles_and_6_products_and_7_roots_exact': True,
        'original_helper_source_head': value['current_root_derivations']['hia-cold-process-owner']['helper_source_head'],
        'owner_returncode': 0, 'owner_seconds': owner['wall_seconds'],
        'owner_timed_out': False, 'owner_reaped_group_absent_echild': True,
        'exact_original_validator_completed': True,
        'retained_original_pure_functions': {name: pin(funcs[name]) for name in chosen},
        'validator_captured_files': len(retained), 'all_validator_captures_current_bytes_and_physical_equal': True,
        'all_original_files': len(manifest), 'all_original_bytes': sum(row['bytes'] for row in manifest),
        'manifest': pin(encoded(manifest)),
        'failure_cause': 'Adapter preflight retained source roles/authors with identity=True; exact original validator re-retained the same source with identity=False. The bytes and physical stamp were unchanged.',
        'unexecuted_fix': pin(repair), 'fix_diff': pin(diff),
        'fix_changes': 'Only two adapter preflight retain calls select identity=False, matching original validator. Original whole-source physical checks remain.',
        'native_calls_in_this_reader': 0, 'normal11_executed': False,
        'whole_cold_qualified': False, 'installed_entry_executed': False,
        'prior_qualification_transferred': False,
    }
    raw = encoded(result)
    (OUTPUT / 'READBACK.json').write_bytes(raw)
    (OUTPUT / 'READBACK.json').chmod(0o600)
    assert (OUTPUT / 'READBACK.json').read_bytes() == raw
    print(json.dumps({'status': result['status'], 'readback': pin(raw),
                      'original_product': result['original_product_report'],
                      'files': len(manifest), 'bytes': result['all_original_bytes'],
                      'source_unchanged': True, 'native_calls_in_reader': 0}, sort_keys=True))

if __name__ == '__main__':
    main()
