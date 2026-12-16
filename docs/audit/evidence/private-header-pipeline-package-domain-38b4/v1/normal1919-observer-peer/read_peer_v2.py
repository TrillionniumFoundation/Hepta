"""Independent source/data peer only; does not import or run project code."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import stat
import time

OUT = Path(__file__).resolve().parent
ROOT = Path('/tmp/runtime-private-header-normal1919-001')
SOURCES = (Path('/tmp/hia-private-header-pipeline-package-domain-001/source'),
           Path('/tmp/hia-current-core-pipeline-package-normal-001/source'))

def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}

def stamp(s):
    return {'device': s.st_dev, 'inode': s.st_ino, 'bytes': s.st_size,
            'mtime_ns': s.st_mtime_ns, 'ctime_ns': s.st_ctime_ns,
            'mode': stat.S_IMODE(s.st_mode), 'nlink': s.st_nlink,
            'uid': s.st_uid, 'gid': s.st_gid}

captured = {}
def read(path):
    a = path.lstat()
    assert stat.S_ISREG(a.st_mode) and a.st_nlink == 1, str(path)
    raw = path.read_bytes()
    b = path.lstat()
    assert stamp(a) == stamp(b) and len(raw) == b.st_size
    captured[str(path)] = {'pin': pin(raw), 'physical': stamp(a)}
    return raw

started = time.monotonic_ns()
report = {'schema': 'hepta.platform.normal1919-observer-peer.v1', 'status': 'RUNNING',
          'scope': 'Complete source/diff and exact candidate data review only',
          'project_imports': False, 'observer_or_project_executed': False,
          'old_1918_outer_failure_reclassified': False, 'qualification_transferred': False}
try:
    old_raw = read(ROOT / 'before/observe_native_prepare.py')
    raw = read(ROOT / 'draft/observe_native_prepare.py')
    assert pin(old_raw)['git_blob'] == 'ba758bc64d0de8e0d0423a830050ddee9f013548'
    assert pin(raw)['git_blob'] == 'e786397dee99d937c853a196fa39fb0d866ef3ee'
    old, new = old_raw.decode(), raw.decode()
    edits = json.loads(read(ROOT / 'EDITS.json'))
    workflow_old = read(ROOT / 'before/workflow.yml').decode()
    workflow = read(ROOT / 'draft/workflow.yml').decode()
    for label, before, after in (('observer', old, new), ('workflow', workflow_old, workflow)):
        forward = before
        for row in edits[label]:
            assert forward.count(row['before']) == row['count'], row['label']
            forward = forward.replace(row['before'], row['after'])
        assert forward == after, label
        reverse = after
        for row in reversed(edits[label]):
            assert reverse.count(row['after']) == row['count'], row['label']
            reverse = reverse.replace(row['after'], row['before'])
        assert reverse == before, label
    assert ''.join(difflib.unified_diff(old.splitlines(True), new.splitlines(True),
        fromfile='original1918/observe_native_prepare.py', tofile='unbound1919/observe_native_prepare.py')).encode() == read(ROOT / 'SOURCE.diff')
    assert ''.join(difflib.unified_diff(workflow_old.splitlines(True), workflow.splitlines(True),
        fromfile='original1918/workflow.yml', tofile='unbound1919/workflow.yml')).encode() == read(ROOT / 'WORKFLOW.diff')
    old_ast, new_ast = ast.parse(old), ast.parse(new)
    def functions(text, tree):
        return {node.name: ast.get_source_segment(text, node) for node in tree.body if isinstance(node, ast.FunctionDef)}
    old_f, new_f = functions(old, old_ast), functions(new, new_ast)
    assert old_f.keys() == new_f.keys() and len(new_f) == 18
    changed = [name for name in new_f if old_f[name] != new_f[name]]
    assert changed == ['capture']
    marker = '    begin, timed = time.monotonic(), False\n'
    assert old.count(marker) == new.count(marker) == 1
    owner = old[old.index(marker):old.index(marker) + 1347]
    assert new[new.index(marker):new.index(marker) + 1347] == owner
    assert pin(owner.encode())['sha256'] == '70e628ef528db97d34ef7b41c9d2a94870e9ac14a1b4fc31f129e6481e01a259'
    marker = '\nfinally:\n    post_errors = []\n'
    assert old.count(marker) == new.count(marker) == 1
    tail = old[old.index(marker):]
    assert tail == new[new.index(marker):] and len(tail.encode()) == 5276
    def assignments(tree):
        return {node.targets[0].id: node.value for node in tree.body
                if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)}
    a, b = assignments(old_ast), assignments(new_ast)
    keep = ('EXPECTED_CALL_LABELS', 'RETAINED_ARTIFACT', 'ROOT_ROWS', 'EXPECTED_SEED_SOURCES',
            'EXPECTED_SEED_CALLS', 'EXPECTED_PRODUCTS', 'PREPARATION_OWNER_PIN')
    for name in keep:
        assert ast.get_source_segment(old, a[name]) == ast.get_source_segment(new, b[name]), name
    for name in ('HEAD', 'TREE', 'SOURCE_COUNT', 'SOURCE_BYTES'):
        assert ast.literal_eval(b[name]) is None
    assert new.index("raise ValueError('final exact joint 1919 source is unbound; no product may run')") < new.index('OUT.mkdir(')
    special = set(ast.literal_eval(b['NORMAL_SAME_BYTES_WRITES'].args[0]))
    assert special == {'docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json',
        'examples/hia_bootstrap/cold_plans/base.json',
        'examples/hia_bootstrap/cold_plans/reference-names.json'}
    assert "assert actual == expected, ('normal same-bytes writer changed content', relative)" in new_f['capture']
    assert 'all(actual[i] == previous[i] for i in (0, 1, 2, 5, 6))' in new_f['capture']
    assert 'if name not in allowed and not same_bytes_rewrite:' in new_f['capture']
    assert 'require(not NORMAL_SAME_BYTES_WRITES.intersection(allowed)' in new
    declared = ast.literal_eval(b['SAME_BYTES_WRITE_AUTHOR_PINS'])
    inputs = json.loads(read(OUT / 'SOURCE_INDEX.json'))
    actual = {}
    for row in inputs:
        path = next((root / row['path'] for root in SOURCES if (root / row['path']).is_file()), None)
        assert path is not None, row['path']
        data = read(path)
        actual[row['path']] = pin(data)
        assert actual[row['path']]['bytes'] == row['bytes'] and actual[row['path']]['git_blob'] == row['git_blob'], row['path']
        assert stat.S_IMODE(path.stat().st_mode) == int(row['git_mode'][-3:], 8), row['path']
    for name, expected in declared.items():
        assert {k: actual[name][k] for k in ('bytes', 'sha256')} == expected
    for name, expected in ast.literal_eval(b['EXPECTED_SEED_SOURCES']).items():
        assert {k: actual[name][k] for k in ('bytes', 'sha256')} == expected
    authority = actual['docs/HIA_NATIVE_SOURCE_AUTHORITY.json']
    assert {k: authority[k] for k in ('bytes', 'sha256')} == ast.literal_eval(b['NATIVE_AUTHORITY_PIN'])
    native_prepare = read(SOURCES[0] / 'tools/hia_private_header_core_pipeline_native_prepare.py').decode()
    native_tree = ast.parse(native_prepare)
    options = [ast.get_source_segment(native_prepare, node) for node in ast.walk(native_tree)
               if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
               and node.func.attr == 'add_argument']
    assert any('--private-header-profile' in option and 'private-header-core-native-pipeline-v1' in option and 'required=True' in option for option in options)
    assert '--private-header-profile' in new and 'tools.hia_private_header_core_pipeline_native_prepare' in new
    data_raw = read(ROOT / 'PHYSICAL_DATA_CONTROLS.json')
    data = json.loads(data_raw)
    assert data['status'] == 'PASS' and data['tests'] == 9 and data['skips'] == 0
    assert data['observer'] == pin(raw)
    assert all(case['passed'] for case in data['cases'])
    assert all(data[name] is False for name in ('installed_operations', 'native_executed',
        'normal_preparation_executed', 'observer_module_body_executed', 'project_imports', 'qualification_transferred'))
    report.update(status='SOURCE_REVIEW_GO_UNBOUND', observer=pin(raw), retained_observer=pin(old_raw),
        workflow=pin(workflow.encode()), complete_forward_inverse=True,
        unchanged_functions=sorted(set(new_f)-set(changed)), changed_function='capture',
        original_owner=pin(owner.encode()), original_finally=pin(tail.encode()),
        source_candidate='188b63b545d58d63db9e32061e982fd922ded3ed',
        source_tree='74bf6f836d1ea6b94f4cef349d5264c8f8bd14ac',
        verified_candidate_inputs=actual, same_bytes_only_paths=sorted(special),
        observed_original_data_controls=pin(data_raw), data_controls_rerun=False,
        remaining_binding=['HEAD', 'TREE', 'SOURCE_COUNT', 'SOURCE_BYTES', 'workflow source ref'],
        preservation_notes=[
            'The 1918 outer FAIL remains a recorded failure; only the new observer changes.',
            'Three same-byte writes require the exact original Git content plus unchanged dev/inode/extent/mode/nlink.',
            'The same-byte paths remain outside the content-output domain; other physical changes remain rejected.',
            'The existing ordinary stat tuple does not include uid/gid; this peer adds no such claim.',
            'Original 600+3+3 owner, 120-second modules, 30-second contract producer and complete finally remain exact.',
            'The original 343-member preseed is restored as data and newly physically observed; the 61 historical calls are not rerun.',
            'The final source and two-file runner still require literal binding and full public readback before the single normal run.',
        ])
except BaseException:
    import traceback
    report['status'] = 'FAIL'
    report['error'] = traceback.format_exc()
finally:
    errors = []
    for path, before in captured.items():
        p = Path(path)
        try:
            assert {'pin': pin(p.read_bytes()), 'physical': stamp(p.lstat())} == before, path
        except BaseException as error:
            errors.append({'path': path, 'error': repr(error)})
    report['captured_inputs'] = captured
    report['inputs_unchanged'] = not errors
    report['after_errors'] = errors
    report['wall_ns'] = time.monotonic_ns() - started
    if errors:
        report['status'] = 'FAIL'
    (OUT / 'READBACK_v2.json').write_text(json.dumps(report, sort_keys=True, indent=2) + '\n')
    print(json.dumps({k: report[k] for k in ('status', 'inputs_unchanged', 'wall_ns')}, sort_keys=True))
    if 'error' in report:
        print(report['error'])
raise SystemExit(0 if report['status'] == 'SOURCE_REVIEW_GO_UNBOUND' else 1)
