"""Run the authorized original hosted source controls in an owned F23 worktree."""
from pathlib import Path
import ast, hashlib, json, os, re, subprocess, sys, time, traceback

BASE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-hosted-contract-source-a0c846c577cc-v1/tmpdir-continuation-v1')
ORIGINAL = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/frozen-source')
HEAD = '9bc700ad066756e89f02071f6796804fd7fb21d9'
TREE = '3bec677c931562458f2351f4bb98c9ef02bd0c32'
TARGET = 'tools/hia_selfhost_contract.py'
BEFORE = ('8f0af78108cd60446ddc792f0386b074fbae08ed', 352098, 'ea3093fb426971a0c52102b16d8a02fd5998ff3c027eb4142f5f2871b0bc3c36')
AFTER = ('595bdbb13d10bbdcc4dd0637571683575fde389e', 352151, '8c67889f6035449c2ece34a4b1e95ebf178629a4b692fdf0ed64177bfef8e871')
OLD = b"    'tests/test_hia_slot_operations_native.py',\n    'tests/test_hia_slot_word_memory.py',"
NEW = b"    'tests/test_hia_slot_operations_native.py',\n    'tests/test_hia_slot_vm_oracle_independence.py',\n    'tests/test_hia_slot_word_memory.py',"
FAILING = 'tests.test_hia_selfhost_contract.SelfhostContractTests.test_matching_cold_builder_inputs_are_in_actual_source_identity'
CLASSES = ['tests.test_hia_selfhost_contract.SelfhostContractTests',
           'tests.test_hia_hosted_contract_source_fixture.HostedContractSourceFixtureTests']
GIT_ENV = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
PYTHON = '/home/qian-qi/HeptaRuntimeTasks/hia-f23-core-package-a0c846c577cc-v2/package-venv-v1/bin/python'
START = time.monotonic_ns()

def need(value, message):
    if not value:
        raise AssertionError(message)

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def create(path, raw):
    with Path(path).open('xb') as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())
    need(Path(path).read_bytes() == raw, 'created file readback differs: ' + str(path))

def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True) + '\n').encode()

def git(root, *args):
    p = subprocess.run(['/usr/bin/git', '-C', str(root), *args], env=GIT_ENV,
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    need(p.returncode == 0, 'git failed: ' + repr(args) + ': ' + p.stderr.decode('utf-8', 'replace'))
    return p.stdout

def identity(root):
    return {'head': git(root, 'rev-parse', 'HEAD').decode().strip(),
            'tree': git(root, 'rev-parse', 'HEAD^{tree}').decode().strip(),
            'status': git(root, 'status', '--porcelain=v1', '--untracked-files=all').decode()}

def expected_tree(root):
    result = {}
    for line in git(root, 'ls-tree', '-r', '-z', '--full-tree', 'HEAD').split(b'\0'):
        if not line:
            continue
        meta, name = line.split(b'\t', 1)
        mode, kind, blob = meta.decode().split()
        need(kind == 'blob' and mode in ('100644', '100755'), 'unexpected source tree entry')
        result[name.decode()] = {'mode': mode, 'git_blob': blob}
    need(len(result) == 8599, 'exact F23 source count differs')
    return result

def inventory(root, expected, candidate=False):
    result = []
    for name, expected_row in sorted(expected.items()):
        path = root / name
        need(not path.is_symlink() and path.is_file(), 'source is not regular: ' + name)
        st = path.stat()
        need(st.st_nlink == 1, 'source is aliased: ' + name)
        raw = path.read_bytes()
        row = {'path': name, 'mode': '100755' if st.st_mode & 0o111 else '100644', **pin(raw)}
        expected_blob = AFTER[0] if candidate and name == TARGET else expected_row['git_blob']
        need(row['git_blob'] == expected_blob and row['mode'] == expected_row['mode'], 'source differs: ' + name)
        result.append(row)
    need(sum(row['bytes'] for row in result) == 563683947 + (53 if candidate else 0), 'full source bytes differ')
    return result

def original_ids(root, class_names):
    result = []
    for qualified in class_names:
        module, class_name = qualified.rsplit('.', 1)
        p = root.joinpath(*module.split('.')).with_suffix('.py')
        tree = ast.parse(p.read_bytes())
        classes = [x for x in tree.body if isinstance(x, ast.ClassDef) and x.name == class_name]
        need(len(classes) == 1, 'source class is not unique')
        result.extend(qualified + '.' + x.name for x in classes[0].body
                      if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name.startswith('test_'))
    return sorted(result)

def run(label, selectors, expected_ids):
    stdout = BASE / (label + '.stdout')
    stderr = BASE / (label + '.stderr')
    argv = [PYTHON, '-B', '-m', 'unittest', '-v', *selectors]
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', TMPDIR=str(PRIVATE_TMP))
    selection = {k: v for k, v in env.items() if k.startswith('HEPTA_HIA_')}
    need(not selection, 'unexpected native helper/profile environment selectors')
    begin = time.monotonic_ns()
    command = {'argv': argv, 'cwd': str(SOURCE), 'selected_test_ids': expected_ids,
               'original_internal_budgets_changed': False, 'added_qualification_timeout_seconds': None,
               'qualification': False, 'native_or_cold_selected': False,
               'python_path': PYTHON, 'native_environment_selectors': selection}
    create(BASE / (label + '.command.json'), wire(command))
    with stdout.open('xb') as out, stderr.open('xb') as err:
        process = subprocess.Popen(argv, cwd=SOURCE, env=env, stdin=subprocess.DEVNULL,
                                   stdout=out, stderr=err, close_fds=True)
        status = process.wait()
    raw_out, raw_err = stdout.read_bytes(), stderr.read_bytes()
    lines = raw_err.decode('utf-8', 'replace').splitlines()
    observed = []
    for line in lines:
        match = re.match(r'^test_[^ ]+ \(([^()]+)\) \.\.\.', line)
        if match and match.group(1) not in observed:
            observed.append(match.group(1))
    summary = {'label': label, 'returncode': status, 'elapsed_ns': time.monotonic_ns()-begin,
               'pid': process.pid, 'leader_reaped': True, 'stdout': pin(raw_out), 'stderr': pin(raw_err),
               'expected_ids': expected_ids, 'observed_ids': sorted(observed),
               'actual_original_test_ids_equal': sorted(observed) == expected_ids,
               'unittest_summary': [x for x in lines if re.match(r'^(Ran [0-9]+ tests? in |OK$|FAILED)', x)]}
    create(BASE / (label + '.result.json'), wire(summary))
    print(json.dumps(summary, sort_keys=True), flush=True)
    return summary, raw_err

BASE.mkdir(mode=0o700)
PRIVATE_TMP = BASE / 'tmp'
PRIVATE_TMP.mkdir(mode=0o700)
SOURCE = Path('/home/qian-qi/HeptaRuntimeTasks/hia-f23-hosted-contract-source-a0c846c577cc-v1/source')
create(BASE / 'source-controls-driver.py', DRIVER_SOURCE)
report = {'schema': 'hia.f23.hosted-contract-source-controls.v1',
          'source_head': HEAD, 'source_tree': TREE, 'candidate_path': TARGET,
          'scope': 'Original failing source method, then complete original 12-method source class plus 8 fixture controls',
          'initial_attempt': {'job_id':'1a2408318d2-e37d-8e30','actual_tests':0,'failure':'setUpClass OSError 122 EDQUOT at default /tmp fixture copy'},
          'explicit_private_tmpdir': str(PRIVATE_TMP),
          'whole_original_ci_qualified': False, 'whole_native_stack_qualified': False,
          'native_or_cold_selected': False, 'product_ref_changed': False,
          'new_qualification_timeout_seconds': None, 'original_internal_budgets_changed': False,
          'steps': [], 'complete': False}
try:
    original_before = identity(ORIGINAL)
    need(original_before == {'head': HEAD, 'tree': TREE, 'status': ''}, 'original F23 checkout not clean')
    report['original_checkout_before'] = original_before
    expected = expected_tree(ORIGINAL)
    report['original_source_before'] = pin(wire(inventory(ORIGINAL, expected)))
    create(BASE / 'original-source-before.json', wire(inventory(ORIGINAL, expected)))
    # Reuse only this task's already created, still-clean detached worktree.
    need(SOURCE.is_dir(), 'original owned detached worktree missing')
    need(identity(SOURCE) == original_before, 'new detached worktree differs')
    rows_before = inventory(SOURCE, expected)
    create(BASE / 'source-before.json', wire(rows_before))
    raw_before = (SOURCE / TARGET).read_bytes()
    need((pin(raw_before)['git_blob'], len(raw_before), pin(raw_before)['sha256']) == BEFORE, 'source before pin differs')
    create(BASE / 'before.py', raw_before)
    original_source_tests = original_ids(SOURCE, CLASSES)
    need(len(original_source_tests) == 20, 'expected 12 plus 8 original source methods')
    need(sum(x.startswith(CLASSES[0]+'.') for x in original_source_tests) == 12, 'original source class count differs')
    report['expected_source_tests'] = original_source_tests
    p = subprocess.run([PYTHON, '-B', '-c', 'import json,sys,platform;print(json.dumps({"python":sys.version,"executable":sys.executable,"platform":platform.platform()}))'],
                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    need(p.returncode == 0, 'declared Python unavailable')
    report['python'] = json.loads(p.stdout)
    before, stderr = run('before-original-failing-method', [FAILING], [FAILING])
    report['steps'].append(before)
    need(before['returncode'] == 1 and before['actual_original_test_ids_equal'], 'baseline did not run the original failing method')
    need(b'FileNotFoundError' in stderr and b'tests/test_hia_slot_vm_oracle_independence.py' in stderr,
         'baseline did not reproduce the original missing input')
    need(inventory(SOURCE, expected) == rows_before and identity(SOURCE)['status'] == '',
         'baseline changed source')
    need(raw_before.count(OLD) == 1, 'insertion location is not unique')
    raw_after = raw_before.replace(OLD, NEW)
    need((pin(raw_after)['git_blob'], len(raw_after), pin(raw_after)['sha256']) == AFTER, 'candidate pin differs')
    need(raw_after.count(NEW) == 1 and raw_after.replace(NEW, OLD) == raw_before, 'full exact inverse failed')
    (SOURCE / TARGET).write_bytes(raw_after)
    need((SOURCE / TARGET).read_bytes() == raw_after, 'candidate readback differs')
    create(BASE / 'after.py', raw_after)
    after, _ = run('after-original-source20', CLASSES, original_source_tests)
    report['steps'].append(after)
    rows_after = inventory(SOURCE, expected, candidate=True)
    create(BASE / 'source-after.json', wire(rows_after))
    need(after['returncode'] == 0 and after['actual_original_test_ids_equal'], 'original source controls failed')
    report['source_before'] = pin(wire(rows_before))
    report['source_after'] = pin(wire(rows_after))
    report['one_changed_path'] = [x['path'] for x,y in zip(rows_before,rows_after) if x != y]
    need(report['one_changed_path'] == [TARGET], 'more than the declared source changed')
    report['candidate_worktree_status'] = identity(SOURCE)['status']
    need(report['candidate_worktree_status'] == ' M '+TARGET+'\n', 'unexpected candidate worktree changes')
    report['original_checkout_after'] = identity(ORIGINAL)
    need(report['original_checkout_after'] == original_before, 'original HEAD/tree/status changed')
    original_after = inventory(ORIGINAL, expected)
    create(BASE / 'original-source-after.json', wire(original_after))
    report['original_source_after'] = pin(wire(original_after))
    need(report['original_source_after'] == report['original_source_before'], 'original source bytes changed')
    report['passed'] = True
except BaseException as exc:
    report['passed'] = False
    report['error'] = {'type': type(exc).__name__, 'message': str(exc), 'traceback': traceback.format_exc()}
    raise
finally:
    report['complete'] = True
    report['elapsed_ns'] = time.monotonic_ns()-START
    create(BASE / 'report.json', wire(report))
    print('HOSTED_SOURCE_TERMINAL '+json.dumps({'passed':report.get('passed'), 'elapsed_ns':report['elapsed_ns'],
          'report':pin((BASE/'report.json').read_bytes()),'base':str(BASE)},sort_keys=True),flush=True)
