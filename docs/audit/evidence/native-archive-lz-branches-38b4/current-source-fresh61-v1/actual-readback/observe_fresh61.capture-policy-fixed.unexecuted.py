"""Observe only the original normal fresh-preseed stage on a new fixed source.

The complete original owner and validator are retained. The prior source53,
preseed, preparation and construct results are not transferred. The root agent
owns all source mutation and the subsequent ordinary normal11 stage.
"""
from pathlib import Path
import gzip, hashlib, json, os, platform, re, signal, stat, subprocess, sys, time, traceback

HERE = Path(__file__).resolve().parent
CONFIG_PIN = {'bytes': 2364, 'sha256': '63d592e16ea11d35646178a50cc9c0b7a6e40956bc9c5aadb001d414a158a3d6', 'git_blob': 'c4e99a8566707dec4651a45932965f04072a2405'}
SOURCE = None
HEAD = None
TREE = None
SOURCE_COUNT = None
SOURCE_BYTES = None
OUT = HERE / 'attempt001'
TMP = HERE / 'attempt001-tmp'
SUPPLIER = OUT / 'inputs'
PRESEED = OUT / 'fresh-preseed'
captured = {}
report = {}
env = {}

PREPARATION_OWNER_PIN = {'bytes': 1347, 'sha256': '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'}
ROOT_ROWS = [{'name': 'hia-seed-assembly', 'bytes': 2253647, 'sha256': '671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'}, {'name': 'hia-seed-projector', 'bytes': 418284, 'sha256': 'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'}, {'name': 'hia-seed-backend', 'bytes': 150975, 'sha256': 'd7d02d3dcd889c18e95645857df2b36871319ed11734df2ab4d9a8f42a1b66fb'}, {'name': 'hia-seed-filter-pack', 'bytes': 14373, 'sha256': 'bd9f7c5d09a044737c549f860a581bb44e9d5e007fd9dd1ce15524cafff918f0'}, {'name': 'hia-cold-qualification-driver', 'bytes': 515477, 'sha256': 'a741e4a0bc27f7f5bd4820080913f80a999957e4fa51b49df1655c26977693de'}, {'name': 'hia-independent-subprocess', 'bytes': 155730, 'sha256': '85d1e1a6b05351a4bc35ec210b69fa86d32ea7f63dfb629c477d93af606ee99b'}, {'name': 'hia-cold-process-owner', 'bytes': 169691, 'sha256': 'c1afe45376530e8a59b40164b85ee54a129d158fccf33fc45d0f7f91818d49c6'}]
EXPECTED_SEED_SOURCES = {'examples/hia_bootstrap/cold_build_entry.hepta': {'bytes': 427812, 'sha256': '8384e2d9a88958b33b4e30be36de58d81562a4843023d26a62ae65a790f3c71d'}, 'examples/hia_bootstrap/cold_build_entry_packer.hepta': {'bytes': 26815, 'sha256': '13fbecda8df44d6baa0524e7cf200ad9d3da9c481f48cbc86c6e26834d428326'}, 'examples/hia_bootstrap/cold_qualification_driver.hepta': {'bytes': 376461, 'sha256': 'cf190d253431fac254f92354d4f3389edd0a93bab93b2bf7d6105c86b7f9b40c'}, 'examples/hia_bootstrap/cold_qualification_driver_packer.hepta': {'bytes': 21675, 'sha256': 'ef03ea3c8ba5d4f2beb9140f5363b8d2f2afe94f0d943ba4eab527c4a33e741a'}, 'examples/hia_bootstrap/cold_replay_owner.hepta': {'bytes': 142391, 'sha256': '20f77455c9890c377da01ab215b11b8bfaf9e11c5f5cbacb42184f70d62ea3c4'}, 'examples/hia_bootstrap/cold_replay_owner_packer.hepta': {'bytes': 18767, 'sha256': '38042b0e5789148bd36155d59e986d6a09c5a0821b80755639b968fcb84ab4fc'}, 'examples/hia_bootstrap/cold_sha256_alias_packer.hepta': {'bytes': 9032, 'sha256': '71e4d062e30c03d436ed1b7651652331b3dc5030929d02c69caeb485623274f7'}, 'examples/hia_bootstrap/cold_sha256_nonalias_rolling.hepta': {'bytes': 57761, 'sha256': '4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0'}, 'examples/hia_bootstrap/cold_sha256_stream.hepta': {'bytes': 73499, 'sha256': 'd2edf6e888abc06ae9dae60ee36f84772d5f9b49b52a40d0dc510265acbf955f'}, 'examples/hia_bootstrap/cold_source_bootstrap_entry.hepta': {'bytes': 433463, 'sha256': '93f60d8015e92b3b7ace51c0d3a7354b236daa77af4c54ccc8d75a0d71e00fb7'}, 'examples/hia_bootstrap/cold_source_bootstrap_entry_packer.hepta': {'bytes': 26826, 'sha256': '9f81a2b07e0aa89c9725e70eb967c7171ab26ea6e9e4d64a7882b321ec77b2a1'}, 'examples/hia_bootstrap/seed_backend_filter_packer.hepta': {'bytes': 14278, 'sha256': 'f41a8c261e8e0fee158b7c932745249f64a9190cba8f00eb2266ace0259c2633'}, 'examples/hia_bootstrap/seed_cold_bulk_word_backend.hepta': {'bytes': 177218, 'sha256': '33732eea6047b6a6289dc9d9f8cd4844036fc18206c9ae85967b50eab6e6b4f5'}, 'examples/hia_bootstrap/seed_cold_endian_shift_backend.hepta': {'bytes': 178161, 'sha256': '3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166'}, 'examples/hia_bootstrap/seed_word_backend.hepta': {'bytes': 122554, 'sha256': 'dd4f080c48475fa10ac069b94991bf43b265a658a335039240db692c51d85329'}, 'examples/hia_bootstrap/source_contract_generate.hepta': {'bytes': 107617, 'sha256': '3e5d2eac075e0ab85ac22fa8cd1bde0c34ca9635d0cc520affe8db81504561ff'}}
EXPECTED_SEED_CALLS = ('source_contract_generate-core', 'source_contract_generate-project', 'seed_cold_bulk_word_backend-core', 'seed_cold_bulk_word_backend-project', 'seed_cold_bulk_word_backend-flat-v1', 'seed_backend_filter_packer-core', 'seed_backend_filter_packer-project', 'seed_backend_filter_packer-flat-v1', 'seed_backend_filter_packer-v1-filter', 'seed-cold-bulk-word-transport', 'source_contract_generate-flat-cold-bulk-word', 'source_contract_generate-cold-bulk-word-filter', 'cold_sha256_stream-core', 'cold_sha256_stream-project', 'seed_word_backend-core', 'seed_word_backend-project', 'seed_word_backend-flat-v1', 'seed-word-transport', 'cold_sha256_stream-flat-word', 'cold_sha256_nonalias_rolling-core', 'cold_sha256_nonalias_rolling-project', 'seed_cold_endian_shift_backend-core', 'seed_cold_endian_shift_backend-project', 'seed_cold_endian_shift_backend-flat-v1', 'seed-cold-endian-shift-transport', 'cold_sha256_nonalias_rolling-flat-cold-endian-shift', 'cold_sha256_alias_packer-core', 'cold_sha256_alias_packer-project', 'cold_sha256_alias_packer-flat-word', 'cold_sha256_alias_packer-word-filter', 'cold-sha-dispatch', 'cold_qualification_driver-core', 'cold_qualification_driver-project', 'cold_qualification_driver-flat-cold-bulk-word', 'cold_qualification_driver_packer-core', 'cold_qualification_driver_packer-project', 'cold_qualification_driver_packer-flat-v1', 'cold_qualification_driver_packer-v1-filter', 'current-qualification-driver', 'cold_replay_owner-core', 'cold_replay_owner-project', 'cold_replay_owner-flat-v1', 'cold_replay_owner_packer-core', 'cold_replay_owner_packer-project', 'cold_replay_owner_packer-flat-v1', 'cold_replay_owner_packer-v1-filter', 'current-process-owner', 'cold_build_entry-core', 'cold_build_entry-project', 'cold_build_entry-flat-cold-bulk-word', 'cold_build_entry_packer-core', 'cold_build_entry_packer-project', 'cold_build_entry_packer-flat-v1', 'cold_build_entry_packer-v1-filter', 'cold_source_bootstrap_entry-core', 'cold_source_bootstrap_entry-project', 'cold_source_bootstrap_entry-flat-cold-bulk-word', 'cold_source_bootstrap_entry_packer-core', 'cold_source_bootstrap_entry_packer-project', 'cold_source_bootstrap_entry_packer-flat-v1', 'cold_source_bootstrap_entry_packer-v1-filter')
EXPECTED_PRODUCTS = ('hia-source-contract', 'tmp-build-entry-packer', 'tmp-build-entry-policy', 'tmp-cold-sha256-flat', 'tmp-source-bootstrap-entry-packer', 'tmp-source-bootstrap-entry-policy')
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
    assert len(rows) == SOURCE_COUNT
    unknown = [raw.decode() for raw in git('ls-files', '--others', '-z').split(b'\0') if raw]
    raw = (json.dumps(rows, sort_keys=True, indent=2) + '\n').encode()
    (OUT / (label + '.json.gz')).write_bytes(gzip.compress(raw, mtime=0))
    record = {'path': label + '.json.gz', 'files': len(rows), 'errors': errors,
              'unknown': unknown, 'source_bytes': sum(row.get('bytes', 0) for row in rows), **pin(raw)}
    if original:
        assert not errors and not unknown and record['source_bytes'] == SOURCE_BYTES
    return rows, record


def retain(path, expected=None, *, identity=True):
    raw, info = ordinary(path)
    if expected is not None:
        assert pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}, path
    value = {'pin': pin(raw), 'stamp': stamp(info), 'physical_identity_required': identity}
    if str(path) in captured:
        assert value == captured[str(path)], path
    captured[str(path)] = value
    return raw


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


def blob(raw, kind='blob'):
    return hashlib.sha1(kind.encode() + b' ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()


def physical_source_snapshot(label, source_rows):
    physical = {}
    for row in source_rows:
        raw, info = ordinary(SOURCE / row['path'])
        require(pin(raw) == {key: row[key] for key in ('bytes', 'sha256')}
                and blob(raw) == row['git_blob'], 'source changed before preseed: ' + row['path'])
        physical[row['path']] = stamp(info)
    data = canonical(physical)
    packed = gzip.compress(data, mtime=0)
    target = OUT / (label + '.json.gz')
    with target.open('xb') as stream:
        stream.write(packed)
    return {'path': str(target), 'files': len(physical), **pin(data),
            'compressed': pin(packed)}


def validate_fresh_preseed():
    raw = ordinary(PRESEED / 'report.json')[0]
    value = json.loads(raw)
    require(value['schema'] == 'hepta.hia.current-independent-entry-tools.v1'
            and value['passed'] is True and value['source'] == str(SOURCE)
            and value['current_source_pins_preserved'] is True,
            'fresh original preseed did not complete')
    require(all(value[name] is False for name in (
        'whole_cold_qualified', 'whole_native_delivery_qualified',
        'target_or_successor_compiler_used', 'historical_qualification_reused')),
        'fresh preseed has an expanded qualification claim')
    require(value['sources'] == EXPECTED_SEED_SOURCES, 'fresh preseed complete 16 input sources differ')
    require(tuple(row['label'] for row in value['invocations']) == EXPECTED_SEED_CALLS,
            'fresh original 61 invocation inventory differs')
    require(tuple(sorted(value['products'])) == EXPECTED_PRODUCTS,
            'fresh original six inventory products differ')
    require(value['driver']['path'] == str(SOURCE / 'tools/hia_native_cold_preseed.py')
            and pin(ordinary(SOURCE / 'tools/hia_native_cold_preseed.py')[0])
            == {key: value['driver'][key] for key in ('bytes', 'sha256')},
            'fresh preseed author does not belong to actual source')
    require(value['initial_root_receipt']['path'] == str(SUPPLIER / 'root-transport-locators.json')
            and pin(ordinary(SUPPLIER / 'root-transport-locators.json')[0])
            == {key: value['initial_root_receipt'][key] for key in ('bytes', 'sha256')},
            'fresh preseed did not consume the original-root locator manifest')
    require([{key: row[key] for key in ('name', 'bytes', 'sha256')}
             for row in value['historical_bootstrap_inputs']] == ROOT_ROWS,
            'fresh preseed replaced an original root')
    require([row['name'] for row in value['initial_roots']] == [row['name'] for row in ROOT_ROWS],
            'fresh current-root inventory or order differs')
    current_roots = {row['name']: row for row in value['initial_roots']}
    for original in ROOT_ROWS:
        if original['name'] not in ('hia-cold-qualification-driver', 'hia-cold-process-owner'):
            require({key: current_roots[original['name']][key] for key in ('name', 'bytes', 'sha256')}
                    == original, 'one of the five unchanged roots differs')
    for name, expected in value['sources'].items():
        retain(SOURCE / name, expected, identity=False)
    for number, call in enumerate(value['invocations']):
        require(call['returncode'] == 0, 'fresh native preseed invocation failed')
        prefix = PRESEED / 'calls' / ('%03d-' % number + call['label'])
        for suffix, field in (('.stdin.bin', 'input'), ('.stdout.bin', 'stdout'), ('.stderr.bin', 'stderr')):
            retain(prefix.with_suffix(suffix), call[field])
        require(call['stderr'] == pin(b''), 'fresh native preseed emitted stderr')
        executable = Path(call['executable'])
        require(executable.is_relative_to(PRESEED), 'fresh preseed invoked an external executable')
        retain(executable, call['executable_pin'])
    for row in value['historical_bootstrap_inputs'] + value['initial_roots']:
        path = Path(row['path'])
        require(path.is_relative_to(PRESEED), 'fresh preseed root escaped its output')
        retain(path, row)
    for name, row in value['products'].items():
        path = Path(row['path'])
        require(path == PRESEED / 'products' / name, 'fresh preseed product locator differs')
        retain(path, row)
    derivation = value['current_root_derivations']['hia-cold-qualification-driver']
    require(derivation['source_path'] == 'examples/hia_bootstrap/cold_qualification_driver.hepta'
            and derivation['source'] == EXPECTED_SEED_SOURCES[derivation['source_path']]
            and derivation['independent_complete_byte_comparison'] is True
            and derivation['whole_cold_qualification_claimed'] is False,
            'fresh qualification driver construction or full comparison differs')
    require(derivation['product'] == {key: current_roots['hia-cold-qualification-driver'][key]
                                    for key in ('bytes', 'sha256')},
            'fresh driver derivation does not bind the actual current root')
    require(pin(ordinary(SOURCE / 'tools/generate_hia_cold_qualification_driver.py')[0])
            == {key: derivation['independent_reference_author'][key] for key in ('bytes', 'sha256')},
            'fresh driver comparison used a different current author')
    owner_derivation = value['current_root_derivations']['hia-cold-process-owner']
    require(owner_derivation['schema'] == 'hepta.hia.current-owner-root-derivation.v1'
            and owner_derivation['helper_source_head'] == HEAD
            and owner_derivation['native_profile'] == 'v1'
            and owner_derivation['whole_cold_qualification_claimed'] is False
            and all(owner_derivation[name] is True for name in (
                'historical_complete_byte_comparison', 'independent_complete_byte_comparison',
                'native_stdout_selected', 'policy_source_generation_equal', 'unchanged_packer_source'))
            and owner_derivation['product'] == {key: current_roots['hia-cold-process-owner'][key]
                                               for key in ('bytes', 'sha256')},
            'fresh owner construction or complete comparison differs')
    for name, expected in owner_derivation['authoring_inputs'].items():
        retain(SOURCE / name, expected, identity=False)
    retain(PRESEED / 'report.json', pin(raw))
    report['fresh_preseed'] = {'path': str(PRESEED / 'report.json'), **pin(raw),
        'invocations': 61, 'sources': 16, 'inventory_products': 6,
        'initial_roots': 7, 'current_root_derivations': value['current_root_derivations'],
        'whole_cold_qualified': False, 'prior_execution_reused': False}
    report['fresh_preseed_passed'] = True
    return value


def run_fresh_preseed(root_receipt):
    OUT = globals()['OUT'] / 'preseed-owner'
    OUT.mkdir(mode=0o700)
    report['fresh_preseed_attempted'] = True
    save()
    argv = [sys.executable, '-B', '-m', 'tools.hia_native_cold_preseed',
            '--source', str(SOURCE), '--output', str(PRESEED),
            '--root-receipt', str(root_receipt)]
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


def main():
    global SOURCE, HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES, env, report
    require(CONFIG_PIN is not None, 'new source bindings are UNBOUND; no native stage may run')
    config_raw = ordinary(HERE / 'INPUTS.json')[0]
    require(pin(config_raw) == {k: CONFIG_PIN[k] for k in ('bytes', 'sha256')}
            and blob(config_raw) == CONFIG_PIN['git_blob'], 'bound configuration bytes differ')
    cfg = json.loads(config_raw)
    for key in ('source', 'head', 'tree', 'source_count', 'source_bytes', 'authority'):
        require(cfg[key] is not None, 'source-ready binding missing: ' + key)
    SOURCE = Path(cfg['source']).absolute()
    HEAD, TREE, SOURCE_COUNT, SOURCE_BYTES = (cfg[k] for k in ('head', 'tree', 'source_count', 'source_bytes'))
    require(sys.platform == 'linux' and sys.version_info[:2] == (3, 12) and platform.machine() == 'x86_64',
            'original Linux CPython 3.12 compiler host required')
    require(not OUT.exists() and not TMP.exists(), 'unique fresh-preseed output already exists')
    require(not HERE.is_relative_to(SOURCE) and not SOURCE.is_relative_to(HERE), 'source and observer overlap')
    require(cfg['normal_scope'] == {'invocations': 61, 'source_roles': 16, 'products': 6,
                                  'historical_roots': 7, 'per_call_seconds': 30,
                                  'owner_seconds': 600, 'term_seconds': 3, 'kill_seconds': 3},
            'original finite scope or limits changed')
    os.umask(0o022)
    OUT.mkdir(mode=0o700)
    TMP.mkdir(mode=0o700)
    SUPPLIER.mkdir(mode=0o700)
    os.environ['TMPDIR'] = str(TMP)
    os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
    os.environ['PYTHONNOUSERSITE'] = '1'
    sys.dont_write_bytecode = True
    env = dict(os.environ)
    env.pop('HIA_ARTIFACT_TOKEN', None)
    for key in ('PYTHONPATH', 'PYTHONHOME', 'GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
                'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES'):
        env.pop(key, None)
    env.update(PYTHONDONTWRITEBYTECODE='1', GIT_OPTIONAL_LOCKS='0', GIT_NO_LAZY_FETCH='1',
               GIT_TERMINAL_PROMPT='0', GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL='/dev/null', TMPDIR=str(TMP))
    started = time.monotonic()
    report = {'schema': 'hepta.audit.current-source-original-fresh61.v1', 'status': 'RUNNING',
        'source': str(SOURCE), 'source_head': HEAD, 'source_tree': TREE,
        'fresh_preseed_attempted': False, 'fresh_preseed_passed': False,
        'native_preparation_attempted': False, 'normal11_owner': 'root',
        'source_control_tests_reexecuted': False, 'source53_qualification_claimed': False,
        'prior_preseed_execution_reused': False, 'prior_qualification_transferred': False,
        'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
        'installed_entry_executed': False, 'calls': [], 'limits': cfg['normal_scope'],
        'local_component_observation': True, 'github_actions_run_claimed': False}
    before = None
    try:
        available = sorted(os.sched_getaffinity(0))
        require(bool(available), 'runner has no allowed CPU')
        selected_cpu = available[0]
        os.sched_setaffinity(0, {selected_cpu})
        require(os.sched_getaffinity(0) == {selected_cpu}, 'original single CPU affinity not applied')
        prior_nice = os.getpriority(os.PRIO_PROCESS, 0)
        if prior_nice < 10:
            os.nice(10 - prior_nice)
        report['environment'] = {'python': sys.version, 'executable': sys.executable,
            'platform': platform.platform(), 'cpu_affinity_before': available,
            'cpu_affinity_actual': sorted(os.sched_getaffinity(0)), 'nice_before': prior_nice,
            'nice_actual': os.getpriority(os.PRIO_PROCESS, 0), 'cpu_quota_changed': False, 'new_memory_limit': None}
        own = retain(Path(__file__).absolute())
        retain(HERE / 'INPUTS.json', CONFIG_PIN)
        retain(HERE / 'observe_normal61.original.py', cfg['original_observer'])
        marker = b'    begin, timed = time.monotonic(), False\n'
        starts = [m.start() for m in re.finditer(re.escape(marker), own)]
        require(len(starts) == 1 and pin(own[starts[0]:starts[0]+1347]) == PREPARATION_OWNER_PIN,
                'complete original 600+3+3 owner block differs')
        report['original_fresh_preseed_owner'] = PREPARATION_OWNER_PIN
        report['state_before'] = state(SOURCE)
        require(report['state_before']['head'] == HEAD and report['state_before']['head_tree'] == TREE
                and report['state_before']['status'] == '', 'source-ready Git state differs')
        before, report['source_before'] = capture('SOURCE_BEFORE', True)
        report['preseed_source_physical_before'] = physical_source_snapshot('PRESEED_PHYSICAL_BEFORE', before)
        authority = retain(SOURCE / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json', cfg['authority'])
        document = json.loads(authority)
        require(set(document) == {'schema', 'paths'} and document['paths'] == sorted(set(document['paths']))
                and len(document['paths']) == cfg['authority']['paths'], 'actual authority inventory differs')
        for name, expected in EXPECTED_SEED_SOURCES.items():
            retain(SOURCE / name, expected, identity=False)
        for name, expected in cfg['source_authors'].items():
            retain(SOURCE / name, expected, identity=False)
        receipt_raw = retain(Path(cfg['root_receipt']['path']), cfg['root_receipt'])
        receipt = json.loads(receipt_raw)
        require([{k: r[k] for k in ('name', 'bytes', 'sha256')} for r in receipt['bootstrap']] == ROOT_ROWS,
                'original seven-root manifest differs')
        for row in receipt['bootstrap']:
            retain(Path(row['path']), row)
        root_receipt = SUPPLIER / 'root-transport-locators.json'
        with root_receipt.open('xb') as stream:
            stream.write(receipt_raw)
        retain(root_receipt, cfg['root_receipt'])
        report['root_manifest'] = {'path': str(root_receipt), **pin(receipt_raw)}
        save()
        first_error = None
        after_error = None
        try:
            run_fresh_preseed(root_receipt)
            validate_fresh_preseed()
        except BaseException:
            first_error = sys.exc_info()
        finally:
            try:
                if (PRESEED / 'report.json').is_file():
                    raw = ordinary(PRESEED / 'report.json')[0]
                    report['original_preseed_terminal_report'] = {'path': str(PRESEED / 'report.json'), **pin(raw)}
            except BaseException:
                after_error = sys.exc_info()
                report['preseed_report_read_error'] = traceback.format_exc()
            try:
                after, report['preseed_source_after'] = capture('PRESEED_SOURCE_AFTER', True)
                require(after == before and state(SOURCE) == report['state_before'], 'preseed changed source bytes or Git state')
                report['preseed_source_physical_after'] = physical_source_snapshot('PRESEED_PHYSICAL_AFTER', after)
                first, last = report['preseed_source_physical_before'], report['preseed_source_physical_after']
                require({k: v for k, v in first.items() if k != 'path'} == {k: v for k, v in last.items() if k != 'path'},
                        'preseed changed source physical identity')
                report['preseed_source_unchanged'] = True
            except BaseException:
                if after_error is None:
                    after_error = sys.exc_info()
                report['preseed_source_after_error'] = traceback.format_exc()
                report['preseed_source_unchanged'] = False
        if first_error is not None:
            raise first_error[1].with_traceback(first_error[2])
        if after_error is not None:
            raise after_error[1].with_traceback(after_error[2])
        require(len(report['calls']) == 1 and report['fresh_preseed_passed'], 'one original preseed stage required')
        report['status'] = 'PASS'
    except BaseException:
        report['status'] = 'FAIL'
        report['error'] = traceback.format_exc()
        traceback.print_exc()
    finally:
        errors = []
        if before is not None:
            try:
                after, report['source_after'] = capture('SOURCE_AFTER', True)
                require(after == before and state(SOURCE) == report['state_before'], 'final source changed')
            except BaseException:
                errors.append({'phase': 'final-source', 'error': traceback.format_exc()})
        after_captured = {}
        for path, expected in captured.items():
            try:
                raw, info = ordinary(Path(path))
                actual = {'pin': pin(raw), 'stamp': stamp(info),
                          'physical_identity_required': expected['physical_identity_required']}
                after_captured[path] = actual
                require(actual['pin'] == expected['pin'] and
                        (not expected['physical_identity_required'] or actual['stamp'] == expected['stamp']), path)
            except BaseException:
                errors.append({'phase': 'captured-input', 'path': path, 'error': traceback.format_exc()})
        report['captured_inputs_before'] = captured
        report['captured_inputs_after'] = after_captured
        report['all_captured_inputs_attempted'] = True
        report['postflight_errors'] = errors
        if errors:
            report['status'] = 'FAIL'
        report['wall_seconds'] = time.monotonic() - started
        save()
        print(json.dumps({k: report.get(k) for k in ('status', 'source_head', 'fresh_preseed_passed',
              'preseed_source_unchanged', 'wall_seconds', 'whole_cold_qualified')}, sort_keys=True), flush=True)
    raise SystemExit(0 if report['status'] == 'PASS' else 1)

if __name__ == '__main__':
    main()
