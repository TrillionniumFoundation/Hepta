"""Execute all 17 unchanged Source8 methods in an explicit retained input view.

Private source-only observation. No native program or product image executes.
Neither the F28 reference nor the F29 physical candidate is modified.
"""
import ast
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
import unittest
import zipfile

BASE = Path(__file__).resolve().parent
INPUT = BASE / 'inputs.json.gz'
SOURCE_PARENT = Path('/home/alex/HeptaRuntimeTasks/hia-f29-source-history-controls-a0c846c577cc-v1')
CURRENT = SOURCE_PARENT / 'f29-candidate'
REFERENCE = SOURCE_PARENT / 'f28-source'
VIEW = BASE / 'retained-inputs'
OUT = BASE / 'evidence'
TEST = 'tests/test_hia_source8_builder_history.py'
OWNER = 'tools/hia_selfhost_process_owner.py'
MODULE = 'tests.test_hia_source8_builder_history'
CLASS = 'Source8BuilderHistoryTests'
FIELDS = ('st_dev', 'st_ino', 'st_mode', 'st_uid', 'st_gid', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')
PRODUCTS = {
    'tools/hia_bootstrap_carrier_predecessor.py': '63545e9f4e7dbfc3c6cc41ddf77250edc7f39341',
    'tools/hia_source8_dispatch_binding_history.py': 'd54ca5adc52ca25b5ae1306ea2d9703e0b0ac35b',
    'tools/hia_current_source_generation.py': 'ba6b640bd2059694acf05c4be400b773706de9ac',
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest(),
            'git_blob': hashlib.sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


def stamp(info):
    return {name: str(getattr(info, name)) for name in FIELDS}


def physical(root, name):
    require(type(name) is str and not name.startswith('/') and all(p not in ('', '.', '..', '.git') for p in name.split('/')), 'noncanonical input path')
    path = root / name
    require(path.resolve(strict=True) == path, 'symlink source: ' + name)
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, 'non-regular or aliased source: ' + name)
    raw = path.read_bytes()
    after = path.lstat()
    require(stamp(before) == stamp(after), 'source changed during physical read: ' + name)
    return raw, stamp(after), stat.S_IMODE(after.st_mode)


def capture(root, inventory, copy_to=None):
    require(len(inventory) == 8603 and len({x['path'] for x in inventory}) == 8603, 'whole source inventory differs')
    result = []
    for row in inventory:
        raw, state, mode = physical(root, row['path'])
        actual = pin(raw)
        require(actual['git_blob'] == row['git_blob'] and len(raw) == row['bytes'], 'whole source bytes differ: ' + row['path'])
        require(mode == int(row['mode'], 8) & 0o777, 'source POSIX mode differs: ' + row['path'])
        result.append({'path': row['path'], 'pin': actual, 'stamp': state})
        if copy_to is not None:
            target = copy_to / row['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                require(stream.write(raw) == len(raw), 'short projection write')
            target.chmod(mode)
    return result


def save(name, value, compress=False):
    raw = value if type(value) is bytes else (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()
    data = gzip.compress(raw, mtime=0) if compress else raw
    target = OUT / (name + ('.gz' if compress else ''))
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('xb') as stream:
        require(stream.write(data) == len(data), 'short evidence write')
    require(target.read_bytes() == data, 'evidence readback differs')
    return {'path': target.relative_to(OUT).as_posix(), 'decoded': pin(raw), 'stored': pin(data)}


def declared_ids(raw):
    tree = ast.parse(raw)
    classes = [n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == CLASS]
    require(len(classes) == 1, 'original class differs')
    names = sorted(n.name for n in classes[0].body if isinstance(n, ast.FunctionDef) and n.name.startswith('test_'))
    require(len(names) == len(set(names)) == 17, 'original method inventory differs')
    return [MODULE + '.' + CLASS + '.' + n for n in names]


def flatten(suite):
    if isinstance(suite, unittest.TestCase):
        return [suite.id()]
    return [name for part in suite for name in flatten(part)]


def child():
    plan = json.loads((OUT / 'projection.json').read_bytes())
    raw, _, _ = physical(VIEW, TEST)
    require(pin(raw) == plan['unchanged_test'], 'original test bytes changed before import')
    planned = declared_ids(raw)
    sys.path.insert(0, str(VIEW))
    module = __import__(MODULE, fromlist=[CLASS])
    require(Path(module.__file__).resolve(strict=True) == VIEW / TEST, 'test imported outside explicit view')
    require((VIEW / TEST).read_bytes() == raw, 'test changed during import')
    suite = unittest.defaultTestLoader.loadTestsFromName(MODULE + '.' + CLASS)
    require(flatten(suite) == planned and suite.countTestCases() == 17, 'original discovery differs')
    events = []
    class Observed(unittest.TextTestResult):
        def startTest(self, test):
            events.append({'event': 'start', 'id': test.id()})
            super().startTest(test)
        def stopTest(self, test):
            super().stopTest(test)
            events.append({'event': 'stop', 'id': test.id()})
    begin = time.monotonic_ns()
    result = unittest.TextTestRunner(verbosity=2, resultclass=Observed).run(suite)
    report = {'schema': 'hepta.source8.retained-original-methods.actual.v1',
        'scope': 'EXPLICIT_RETAINED_INPUT_PROJECTION_NOT_RAW_CURRENT',
        'original_test': pin(raw), 'planned_test_ids': planned, 'events': events,
        'tests_run': result.testsRun, 'errors': [(str(a), b) for a, b in result.errors],
        'failures': [(str(a), b) for a, b in result.failures], 'skipped': [(str(a), b) for a, b in result.skipped],
        'expected_failures': [(str(a), b) for a, b in result.expectedFailures],
        'unexpected_successes': [str(a) for a in result.unexpectedSuccesses],
        'was_successful': result.wasSuccessful(), 'elapsed_ns': str(time.monotonic_ns() - begin),
        'raw_current_source_qualified': False, 'native_executed': False}
    save('tests.summary.json', report)
    starts = [r['id'] for r in events if r['event'] == 'start']
    stops = [r['id'] for r in events if r['event'] == 'stop']
    passed = (result.testsRun == 17 and starts == stops == planned and result.wasSuccessful()
              and not (result.errors or result.failures or result.skipped or result.expectedFailures or result.unexpectedSuccesses))
    raise SystemExit(0 if passed else 1)


def controller():
    begin = time.monotonic_ns()
    require(not VIEW.exists() and not OUT.exists(), 'owned output already exists')
    OUT.mkdir(mode=0o700)
    VIEW.mkdir(mode=0o700)
    control_before = {p.name: {'pin': pin(p.read_bytes()), 'stamp': stamp(p.lstat())}
                      for p in (Path(__file__).resolve(), INPUT)}
    compressed = INPUT.read_bytes()
    require(hashlib.sha256(compressed).hexdigest() == '418c1ce758025737187e9048c9d1a97d6e0bea8c0380389e956b32f2ad67eda4', 'input carrier differs')
    inputs_raw = gzip.decompress(compressed)
    require(len(inputs_raw) == 2504630, 'input whole length differs')
    inputs = json.loads(inputs_raw)
    require(inputs['candidate_commit'] == 'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9' and inputs['candidate_tree'] == '2333c1f60b154adc8512c117bd6ca19e76b72ccf', 'candidate identity differs')
    current_rows = inputs['candidate']
    reference_rows = inputs['reference']
    current_before = capture(CURRENT, current_rows, VIEW)
    reference_before = capture(REFERENCE, reference_rows)
    report = {'schema': 'hepta.source8.retained-original-projection.execution.v1', 'status': 'INCOMPLETE',
        'scope': 'EXPLICIT_RETAINED_INPUT_PROJECTION_NOT_RAW_CURRENT',
        'candidate_commit': inputs['candidate_commit'], 'candidate_tree': inputs['candidate_tree'],
        'reference_commit': inputs['reference_commit'], 'reference_tree': inputs['reference_tree'],
        'host': 'pocket4', 'python': {'executable': sys.executable, 'version': sys.version},
        'qualification_seconds': 60, 'cleanup_seconds': 3,
        'original_methods_modified': False, 'raw_current_setup_failure_preserved': True,
        'raw_current_source_qualified': False, 'native_executed': False,
        'current_before': save('current-before.json', current_before, True),
        'reference_before': save('reference-before.json', reference_before, True)}
    projected_rows = None
    projected_before = None
    try:
        for path, expected in PRODUCTS.items():
            require(pin((CURRENT / path).read_bytes())['git_blob'] == expected, 'reviewed source-history reader differs')
        require(pin((CURRENT / OWNER).read_bytes())['git_blob'] == '6f600ab75894859b9840c0311cc8891a67b6c53a', 'original process owner differs')
        sys.path.insert(0, str(CURRENT))
        from tools import hia_source8_dispatch_binding_history as binding
        from tools.hia_selfhost_process_owner import run_owned
        require(Path(binding.__file__).resolve(strict=True) == CURRENT / binding.SELF, 'imported another binding reader')
        dispatch = (CURRENT / binding.DISPATCH).read_bytes()
        runtime = (CURRENT / binding.RUNTIME).read_bytes()
        frozen = (CURRENT / binding.FIXTURE).read_bytes()
        previous = binding.restore_dispatch(dispatch, runtime, frozen)
        previous_test = binding.restore_dispatch_test_fixture((CURRENT / binding.DISPATCH_TEST).read_bytes())
        require(binding.pin(previous) == binding.PRIOR_DISPATCH and binding.pin(previous_test) == binding.PRIOR_DISPATCH_TEST, 'complete retained pair differs')
        historical_test = inputs['old_generation_test']
        original_test = base64.b64decode(historical_test['base64'], validate=True)
        require(pin(original_test) == {k: historical_test[k] for k in ('bytes', 'sha256', 'git_blob')}, 'original generation test whole identity differs')
        replacements = {binding.DISPATCH: previous, binding.DISPATCH_TEST: previous_test,
                        historical_test['path']: original_test}
        changes = []
        projected_rows = [dict(row) for row in current_rows]
        for path, raw in replacements.items():
            old = (VIEW / path).read_bytes()
            require(old == (CURRENT / path).read_bytes() and old != raw, 'projection input source differs')
            mode = stat.S_IMODE((VIEW / path).stat().st_mode)
            (VIEW / path).write_bytes(raw)
            (VIEW / path).chmod(mode)
            row = next(r for r in projected_rows if r['path'] == path)
            row.update(bytes=len(raw), git_blob=pin(raw)['git_blob'])
            changes.append({'path': path, 'physical_current': pin(old), 'explicit_retained': pin(raw),
                            'current_raw_base64': base64.b64encode(old).decode(),
                            'retained_raw_base64': base64.b64encode(raw).decode()})
        for path in (binding.SELF, binding.READER, binding.FIXTURE, binding.RUNTIME, TEST,
                     'tools/hia_current_source_generation.py', 'tools/hia_bootstrap_carrier_predecessor.py', OWNER):
            save('inputs/' + path, (CURRENT / path).read_bytes())
        original_test_raw = (CURRENT / TEST).read_bytes()
        require((VIEW / TEST).read_bytes() == original_test_raw and len(declared_ids(original_test_raw)) == 17, 'original seventeen methods changed')
        plan = {'schema': 'hepta.source8.explicit-complete-retained-input-view.v1',
            'current_commit': inputs['candidate_commit'], 'current_tree': inputs['candidate_tree'],
            'source_files': 8603, 'complete_unchanged_file_count': 8600,
            'changes': changes, 'unchanged_test': pin(original_test_raw),
            'declared_original_method_ids': declared_ids(original_test_raw),
            'current_runtime_preserved': pin(runtime), 'no_current_semantics_qualification': True,
            'fixture_and_reader_whole_bytes_unchanged': True}
        save('projection.json', plan)
        projected_before = capture(VIEW, projected_rows)
        report['projected_before'] = save('projected-before.json', projected_before, True)
        save('projected-source-index.json', projected_rows, True)
        env = {'PATH': '/usr/bin:/bin', 'LANG': 'C.UTF-8', 'LC_ALL': 'C.UTF-8', 'PYTHONDONTWRITEBYTECODE': '1'}
        report['command'] = [sys.executable, '-I', '-B', str(Path(__file__).resolve()), 'test']
        report['environment'] = env
        owner = run_owned(report['command'], cwd=str(VIEW), env=env,
            stdout_path=OUT / 'tests.stdout', stderr_path=OUT / 'tests.stderr',
            receipt_path=OUT / 'owner.json', qualification_seconds=60, cleanup_seconds=3)
        report['owner'] = owner
        report['stdout'] = pin((OUT / 'tests.stdout').read_bytes())
        report['stderr'] = pin((OUT / 'tests.stderr').read_bytes())
        if (OUT / 'tests.summary.json').exists():
            report['summary'] = json.loads((OUT / 'tests.summary.json').read_bytes())
        cleanup = owner['cleanup']
        report['cleanup_confirmed'] = bool(cleanup.get('complete') and cleanup.get('observed_echild')
            and cleanup.get('leader_reaped') and not cleanup.get('remaining_direct_children')
            and not cleanup.get('deadline_exceeded') and cleanup.get('errors') == []
            and cleanup.get('elapsed_ns', 3000000001) <= 3000000000)
    except BaseException as error:
        report['controller_error'] = {'type': type(error).__name__, 'message': str(error)}
        raise
    finally:
        try:
            current_after = capture(CURRENT, current_rows)
            reference_after = capture(REFERENCE, reference_rows)
            report['current_after'] = save('current-after.json', current_after, True)
            report['reference_after'] = save('reference-after.json', reference_after, True)
            report['current_full_bytes_nine_stamps_equal'] = current_before == current_after
            report['reference_full_bytes_nine_stamps_equal'] = reference_before == reference_after
            if projected_rows is not None and projected_before is not None:
                projected_after = capture(VIEW, projected_rows)
                report['projected_after'] = save('projected-after.json', projected_after, True)
                report['projection_full_bytes_nine_stamps_equal'] = projected_before == projected_after
            control_after = {p.name: {'pin': pin(p.read_bytes()), 'stamp': stamp(p.lstat())}
                             for p in (Path(__file__).resolve(), INPUT)}
            report['control_files'] = {'before': control_before, 'after': control_after, 'equal': control_before == control_after}
            summary = report.get('summary', {})
            stable = (report.get('current_full_bytes_nine_stamps_equal') and report.get('reference_full_bytes_nine_stamps_equal')
                      and report.get('projection_full_bytes_nine_stamps_equal') and control_before == control_after)
            clean = not any(summary.get(k, [1]) for k in ('errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
            if (stable and report.get('cleanup_confirmed') and report.get('owner', {}).get('status') == 'OWNED_PROCESS_COMPLETED'
                    and summary.get('tests_run') == 17 and summary.get('was_successful') and clean):
                report['status'] = 'PASS_17_ORIGINAL_METHODS_IN_EXPLICIT_RETAINED_INPUT_VIEW'
            else:
                report['status'] = 'RETAINED_SOURCE8_VIEW_FAILED'
        except BaseException as error:
            report['terminal_capture_error'] = {'type': type(error).__name__, 'message': str(error)}
            report['status'] = 'TERMINAL_SOURCE_CAPTURE_FAILED'
        report['elapsed_ns'] = str(time.monotonic_ns() - begin)
        save('report.json', report)
        files = []
        for path in sorted(OUT.rglob('*')):
            if path.is_file():
                files.append({'path': path.relative_to(BASE).as_posix(), **pin(path.read_bytes())})
        for path in (Path(__file__).resolve(), INPUT):
            files.append({'path': path.relative_to(BASE).as_posix(), **pin(path.read_bytes())})
        save('archive-index.json', files)
        with zipfile.ZipFile(BASE / 'evidence.zip', 'x', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
            for row in files:
                archive.write(BASE / row['path'], row['path'])
            archive.write(OUT / 'archive-index.json', 'evidence/archive-index.json')
        print(json.dumps({'status': report['status'], 'report': pin((OUT / 'report.json').read_bytes()),
                          'packet': {'path': str(BASE / 'evidence.zip'), **pin((BASE / 'evidence.zip').read_bytes())},
                          'elapsed_ns': report['elapsed_ns'], 'native_executed': False}, sort_keys=True), flush=True)
    require(report['status'] == 'PASS_17_ORIGINAL_METHODS_IN_EXPLICIT_RETAINED_INPUT_VIEW', 'original retained-view source controls did not pass')


if __name__ == '__main__':
    child() if sys.argv[1:] == ['test'] else controller()
