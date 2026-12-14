from pathlib import Path
import gzip, hashlib, json, os, signal, stat, subprocess, sys, time, traceback

BASE = Path('/home/qq/hia-audit-38b4-20261213/hepta-full-composition-38b4-v1')
DONOR = BASE / 'current-ndu-profile-3662-source-controls-v1/source'
SOURCE = BASE / 'current-ndu-profile-3662-normal-source-v1'
OUT = BASE / 'current-ndu-profile-3662-normal-observation-v1'
PREPARATION = BASE / 'current-ndu-profile-3662-normal-preparation-v1'
PRESEED = BASE / 'native-keyword-current-616618-preseed-v2'
PRESEED_OBSERVATION = BASE / 'native-keyword-current-616618-preseed-observation-v2/RESULT.json'
PRESEED_SOURCE = BASE / 'native-keyword-current-616618-contract-source-v1'
HEAD = '3662ec768295261dda7d55d970f80a5241248188'
TREE = '7c342c0a3d7b157f2011229ee8e57cd5bf1a8d5e'
PROFILE = 'current-composition-ndu-v1'
assert not SOURCE.exists() and not OUT.exists() and not PREPARATION.exists()
os.umask(0o022)
OUT.mkdir(mode=0o700)
(OUT / 'tmp').mkdir(mode=0o700)
(OUT / 'DRIVER.py').write_bytes(Path(__file__).read_bytes())
started = time.monotonic()
env = dict(os.environ)
for key in ('PYTHONPATH', 'PYTHONHOME'):
    env.pop(key, None)
env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
           GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null',
           TMPDIR=str(OUT / 'tmp'))

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}

def git_at(directory, *args, data=None, timeout=30):
    result = subprocess.run(['/usr/bin/git', '--no-replace-objects', '-C', str(directory), *args],
        input=data, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout)
    assert result.returncode == 0, (args, result.stderr.decode(errors='replace'))
    return result.stdout

def git(*args, **kwargs):
    return git_at(SOURCE, *args, **kwargs)

def save():
    (OUT / 'RESULT.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')

def state(directory):
    return {'head': git_at(directory, 'rev-parse', 'HEAD').decode().strip(),
            'head_tree': git_at(directory, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'index': pin(git_at(directory, 'ls-files', '--stage', '-z')),
            'status': git_at(directory, 'status', '--porcelain=v1').decode()}

def stamp(value):
    return (value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns,
            value.st_ctime_ns, value.st_mode, value.st_nlink)

def ordinary(path):
    path = Path(path)
    assert path.is_absolute() and not any(p.is_symlink() for p in (path, *path.parents)), path
    first = path.lstat()
    assert stat.S_ISREG(first.st_mode) and first.st_nlink == 1, path
    raw = path.read_bytes()
    last = path.lstat()
    assert stamp(first) == stamp(last) and len(raw) == last.st_size, path
    return raw, last

def capture(label, original):
    rows, errors = [], []
    for entry in git('ls-tree', '-r', '-z', '--full-tree', TREE).split(b'\0'):
        if not entry:
            continue
        metadata, name = entry.split(b'\t', 1)
        mode, kind, expected = metadata.decode().split()
        relative = Path(name.decode())
        assert kind == 'blob' and mode in ('100644', '100755')
        assert not relative.is_absolute() and '..' not in relative.parts
        row = {'path': relative.as_posix(), 'mode': mode}
        try:
            raw, info = ordinary(SOURCE / relative)
            assert stat.S_IMODE(info.st_mode) == (0o755 if mode == '100755' else 0o644), relative
            actual = hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
            assert not original or actual == expected, relative
            row.update(git_blob=actual, **pin(raw))
        except BaseException as error:
            row['error'] = type(error).__name__ + ': ' + str(error)
            errors.append({'path': relative.as_posix(), 'error': row['error']})
        rows.append(row)
    rows.sort(key=lambda row: row['path'])
    assert len(rows) == 11227
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw)}
    if original:
        assert not errors and not unknown and record['source_bytes'] == 703593524
    return rows, record

report = {'schema': 'hepta.audit.normal-native-contract-preparation-current-source.v2',
    'status': 'RUNNING', 'source': str(SOURCE), 'source_head': HEAD, 'before_source_tree': TREE,
    'ndu_construction_profile': PROFILE, 'whole_cold_qualified': False,
    'whole_native_delivery_qualified': False, 'prior_qualification_transferred': False,
    'calls': [], 'limits': {'original_module_seconds': 120, 'original_contract_producer_seconds': 30,
    'outer_preparation_seconds': 600, 'term_wait_seconds': 3, 'kill_wait_seconds': 3}}
before = None
donor_before = None
captured = {}
allowed = set()
authority_raw = None

def retain(path, expected=None, *, identity=True):
    raw, info = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    value = {'pin': pin(raw), 'stamp': stamp(info), 'physical_identity_required': identity}
    if str(path) in captured:
        assert value == captured[str(path)], path
    captured[str(path)] = value
    return raw

try:
    assert 24 in os.sched_getaffinity(0)
    os.sched_setaffinity(0, {24})
    report['affinity'] = [24]
    donor_before = state(DONOR)
    assert donor_before['head'] == HEAD and donor_before['head_tree'] == TREE
    assert donor_before['status'] == ''
    control_raw = retain(DONOR.parent / 'evidence/RESULT.json', {
        'bytes': 5084, 'sha256': 'a29ab5b50000aef7497e51127a10378e34c345d30343b237034dda7d36027f24'})
    control = json.loads(control_raw)
    assert control['passed'] and control['source_unchanged'] and control['donor_unchanged']
    assert control['source_head'] == HEAD and control['source_tree'] == TREE
    assert control['test']['tests'] == 10 and control['test']['skipped'] == 0
    assert control['test']['returncode'] == 0 and not control['test']['timeout']
    assert control['test']['group_terminal'] and control['test']['echild']
    assert not control['native_executed']
    SOURCE.mkdir(mode=0o700)
    git('init', '-q')
    common = Path(git_at(DONOR, 'rev-parse', '--git-common-dir').decode().strip())
    if not common.is_absolute():
        common = DONOR / common
    objects = (common.resolve(strict=True) / 'objects').resolve(strict=True)
    (SOURCE / '.git/objects/info/alternates').write_text(str(objects) + '\n')
    assert git('cat-file', '-t', HEAD).strip() == b'commit'
    git('checkout', '-q', '--force', '--detach', HEAD, timeout=120)
    report['state_before'] = state(SOURCE)
    assert report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
    assert report['state_before']['status'] == ''
    before, report['source_before'] = capture('SOURCE_BEFORE', True)
    authority_raw = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0]
    assert pin(authority_raw) == {'bytes': 114992, 'sha256':
        '0e59205db3c29c552a864f2bc171876eb2fe572facb01a803c74d2f594732924'}
    authority = json.loads(authority_raw)
    assert set(authority) == {'paths', 'schema'} and len(authority['paths']) == 1913
    assert authority['paths'] == sorted(set(authority['paths']))
    allowed = set(authority['paths']) | {
        'examples/hia_bootstrap/cold_build_plans/build-plan.json',
        'examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
    report['authority_before'] = {'path': 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json',
                                  'paths': 1913, **pin(authority_raw)}
    obs_raw = retain(PRESEED_OBSERVATION, {'bytes': 14196, 'sha256':
        '261247e0a63dcfda0b4e2544beeb3b3138f1330178f96cae2085ab0d862a5104'})
    obs = json.loads(obs_raw)
    assert obs['status'] == 'PASS' and obs['actual_source_tree'] == '547eaafc43bc24a1d99281d97731f046a213bfee'
    assert obs['source'] == str(PRESEED_SOURCE) and obs['source_head'] == '61661862e03f15134015ff290151863175bccc62'
    assert obs['source_bytes_unchanged'] and obs['source_state_unchanged'] and obs['invocations'] == 61
    assert not obs['whole_cold_qualified'] and not obs['whole_native_delivery_qualified']
    seed_raw = retain(PRESEED / 'report.json', {'bytes': 67621, 'sha256':
        '5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13'})
    seed = json.loads(seed_raw)
    assert pin(seed_raw) == {key: obs['preseed_report'][key] for key in ('bytes', 'sha256')}
    assert seed['passed'] and seed['source'] == str(PRESEED_SOURCE)
    assert not seed['historical_qualification_reused'] and not seed['target_or_successor_compiler_used']
    assert not seed['whole_cold_qualified'] and not seed['whole_native_delivery_qualified']
    assert len(seed['products']) == 6 and len(seed['sources']) == 16
    for row in seed['products'].values():
        retain(Path(row['path']), row)
    for name, expected in seed['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    assert pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0]) == {
        key: seed['driver'][key] for key in ('bytes', 'sha256')}
    owner_inputs = seed['current_root_derivations']['hia-cold-process-owner']['authoring_inputs']
    for name, expected in owner_inputs.items():
        assert pin(ordinary(SOURCE / name)[0]) == {key: expected[key] for key in ('bytes', 'sha256')}
    qualification_author = seed['current_root_derivations']['hia-cold-qualification-driver']['independent_reference_author']
    relative_author = Path(qualification_author['path']).relative_to(PRESEED_SOURCE)
    assert pin(ordinary(SOURCE / relative_author)[0]) == {
        key: qualification_author[key] for key in ('bytes', 'sha256')}
    report['original_preseed_observation'] = {'path': str(PRESEED_OBSERVATION), **pin(obs_raw)}
    report['preseed'] = {'path': str(PRESEED / 'report.json'), **pin(seed_raw)}
    report['retained_preseed_source'] = str(PRESEED_SOURCE)
    report['preseed_reuse'] = {'actual_product_count': 6, 'matching_consumed_sources': 16,
        'matching_preseed_driver': True, 'matching_direct_root_authors': len(owner_inputs) + 1,
        'preseed_reexecuted': False, 'new_source_qualification_claimed': False}
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_prepare',
        '--source', str(SOURCE), '--base', HEAD, '--preseed', str(PRESEED),
        '--output', str(PREPARATION), '--ndu-profile', PROFILE]
    begin, timed = time.monotonic(), False
    with (OUT / 'stdout').open('xb') as stdout, (OUT / 'stderr').open('xb') as stderr:
        child = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
            stdout=stdout, stderr=stderr, start_new_session=True)
        try:
            code = child.wait(timeout=600)
        except subprocess.TimeoutExpired:
            timed = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                code = child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                code = child.wait(timeout=3)
    try:
        os.killpg(child.pid, 0)
        absent = False
    except ProcessLookupError:
        absent = True
    try:
        waitpid = os.waitpid(-1, os.WNOHANG)
        echild = False
    except ChildProcessError:
        waitpid, echild = None, True
    report['calls'].append({'argv': argv, 'returncode': code, 'timed_out': timed,
        'wall_seconds': time.monotonic() - begin, 'leader_reaped': child.returncode is not None,
        'process_group_absent': absent, 'echild': echild, 'waitpid': waitpid,
        'stdout': pin((OUT / 'stdout').read_bytes()), 'stderr': pin((OUT / 'stderr').read_bytes())})
    save()
    assert code == 0 and not timed and absent and echild
    raw = (PREPARATION / 'report.json').read_bytes()
    body = json.loads(raw)
    assert body['passed'] and body['source'] == str(SOURCE) and body['base_commit'] == HEAD
    assert body['ndu_construction_profile'] == PROFILE
    assert body['source_count'] == 1913 and body['phase_count'] == 60 and body['plan_regeneration_twice_exact']
    assert not body['whole_cold_qualified'] and not body['whole_native_delivery_qualified']
    assert not body['target_or_successor_compiler_used']
    assert all(row['returncode'] == 0 and row['process_ownership']['preparation_completed']
        and not row['process_ownership'].get('timed_out', False) for row in body['calls'])
    assert pin((SOURCE / 'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()) == body['native_contract']
    report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
    report['native_contract'] = body['native_contract']
    report['native_source_count'] = body['source_count']
    report['normal_preparation_calls'] = len(body['calls'])
    report['native_contract_generated'] = True
    report['status'] = 'PASS'
except BaseException:
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
    traceback.print_exc()
finally:
    post_errors = []
    report['source_modified'] = None
    changes = []
    if before is not None:
        try:
            after, report['source_after'] = capture('SOURCE_AFTER', False)
            assert [row['path'] for row in before] == [row['path'] for row in after]
            changes = [{'path': a['path'], 'before': b, 'after': a}
                       for b, a in zip(before, after) if 'error' not in a and a != b]
            report['changed_sources'] = changes
            after_errors = report['source_after']['errors']
            unknown = report['source_after']['unknown']
            if changes or unknown:
                report['source_modified'] = True
            report['state_after'] = state(SOURCE)
            report['head_index_unchanged'] = all(report['state_before'][key] == report['state_after'][key]
                                                for key in ('head', 'head_tree', 'index'))
            report['source_modified'] = (True if changes or unknown or not report['head_index_unchanged']
                                          else None if after_errors else False)
            report['all_changes_within_original_native_prepare_outputs'] = all(
                row['path'] in allowed for row in changes)
            report['authority_unchanged'] = ordinary(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')[0] == authority_raw
            assert not after_errors and not unknown
            assert report['all_changes_within_original_native_prepare_outputs']
            assert report['head_index_unchanged'] and report['authority_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'complete-source-after', 'error': repr(error)})
    captured_after = {}
    for path, expected in captured.items():
        try:
            raw, info = ordinary(Path(path))
            actual = {'pin': pin(raw), 'stamp': stamp(info),
                      'physical_identity_required': expected['physical_identity_required']}
            captured_after[path] = actual
            assert actual['pin'] == expected['pin'], path
            assert not expected['physical_identity_required'] or actual['stamp'] == expected['stamp'], path
        except BaseException as error:
            post_errors.append({'phase': 'captured-input-after', 'path': path, 'error': repr(error)})
    report['captured_inputs_before'] = captured
    report['captured_inputs_after'] = captured_after
    report['all_captured_inputs_attempted'] = True
    report['preseed_unchanged'] = (None if str(PRESEED / 'report.json') not in captured else
        not any(row['phase'] == 'captured-input-after' for row in post_errors))
    if donor_before is not None:
        try:
            report['donor_after'] = state(DONOR)
            report['donor_unchanged'] = report['donor_after'] == donor_before
            assert report['donor_unchanged']
        except BaseException as error:
            post_errors.append({'phase': 'donor-after', 'error': repr(error)})
    if (PREPARATION / 'report.json').is_file():
        try:
            raw = ordinary(PREPARATION / 'report.json')[0]
            report['preparation_report'] = {'path': str(PREPARATION / 'report.json'), **pin(raw)}
            report['inner_preparation_passed'] = json.loads(raw)['passed']
        except BaseException as error:
            post_errors.append({'phase': 'original-inner-report', 'error': repr(error)})
    if report['status'] == 'PASS' and not post_errors:
        try:
            env['GIT_INDEX_FILE'] = str(OUT / 'prepared.index')
            git('read-tree', TREE)
            for row in changes:
                value = row['after']
                actual_blob = git('hash-object', '-w', '--', value['path']).decode().strip()
                assert actual_blob == value['git_blob']
                git('update-index', '--add', '--cacheinfo', value['mode'], actual_blob, value['path'])
            report['prepared_tree'] = git('write-tree').decode().strip()
        except BaseException as error:
            post_errors.append({'phase': 'prepared-tree', 'error': repr(error)})
        finally:
            env.pop('GIT_INDEX_FILE', None)
    if post_errors:
        report['status'] = 'FAIL'
    report['postflight_errors'] = post_errors
    report['wall_seconds'] = time.monotonic() - started
    save()
    print(json.dumps({key: report.get(key) for key in (
        'status', 'source_head', 'before_source_tree', 'prepared_tree', 'native_source_count',
        'normal_preparation_calls', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
raise SystemExit(0 if report['status'] == 'PASS' else 1)
