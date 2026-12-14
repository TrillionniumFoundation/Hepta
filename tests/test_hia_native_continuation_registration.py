"""Execute the six unchanged v1-to-v2 registration controls in their Git tree.

The six controls describe the original scalar-leaf1890 registration. They run
only in the complete, independently materialized d523 source tree. The current
1935-source stage46 checkout remains physically captured throughout; its actual
registration is checked separately by the mandatory caller-v3 controls. No
original assertion, source, fixture, test ID, or native qualification changes.
"""
from __future__ import annotations

import argparse
import ast
import base64
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_native_continuation_source as source

SELF = 'tests/test_hia_native_continuation_registration.py'
ORIGINAL = 'tests/test_hia_current_caller_registration.py'
PIN = (3843, '2b2217dfd0da3a8f3deb877c8e35190536edeb04e1a6b415d467cd2a9dede602')
HISTORICAL_HEAD = 'd523e6b1a4ff67fdcb41f50c5e191d706cddc885'
HISTORICAL_TREE = '94364332b25850ae1f592bf5712bb1e845d9d8ab'
CURRENT_REGISTRATION_CONTROLS = 'tests.test_hia_current_encoder_caller_v3'
SCHEMA = 'hepta.hia.native-continuation-retained-registration.v1'
QUALIFICATION = dict(source.QUALIFICATION)
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, canonical = source.require, source.canonical


def original_ids(raw):
    require((len(raw), sha256(raw).hexdigest()) == PIN,
            'complete original registration controls differ')
    result = []
    for owner in sorted((node for node in ast.parse(raw).body
                         if isinstance(node, ast.ClassDef)), key=lambda node: node.name):
        for name in sorted(node.name for node in owner.body
                           if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')):
            result.append(ORIGINAL[:-3].replace('/', '.') + '.' + owner.name + '.' + name)
    require(len(result) == len(set(result)) == 6,
            'complete original registration test inventory differs')
    return result


def git_environment():
    # Missing objects require the workflow's explicit fixed-commit fetch.
    # Ignore environment-selected alternates and refuse implicit lazy fetching.
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith('GIT_')}
    environment.update(GIT_NO_LAZY_FETCH='1', GIT_CONFIG_NOSYSTEM='1',
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS='0')
    return environment


def git(*args):
    return subprocess.check_output(
        ['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), *args],
        env=git_environment(), timeout=30)


def checked_historical_index(record):
    require(type(record) is dict and set(record) == {'head', 'tree', 'commit_base64', 'entries'}
            and record['head'] == HISTORICAL_HEAD and record['tree'] == HISTORICAL_TREE,
            'registration controls require their exact complete historical Git domain')
    return source.lineage.checked_git_index(record)


def historical_index():
    commit = git('cat-file', 'commit', HISTORICAL_HEAD)
    entries = {}
    for row in git('ls-tree', '-r', '-z', HISTORICAL_HEAD).split(b'\0'):
        if not row:
            continue
        metadata, encoded_name = row.split(b'\t', 1)
        mode, kind, blob = metadata.decode('ascii').split()
        name = encoded_name.decode('ascii')
        require(name not in entries, 'historical registration Git path is repeated')
        entries[name] = {'mode': mode, 'kind': kind, 'blob': blob}
    record = {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE,
              'commit_base64': base64.b64encode(commit).decode('ascii'), 'entries': entries}
    checked_historical_index(record)
    return record


@contextmanager
def git_blobs():
    """Stream one verified complete blob at a time, without a full raw cache."""
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(
            ['/usr/bin/git', '--no-replace-objects', '-C', str(ROOT), 'cat-file', '--batch'],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errors,
            env=git_environment())
        try:
            def read(blob):
                require(type(blob) is str and re.fullmatch('[0-9a-f]{40}', blob),
                        'registration input is not an exact Git blob')
                process.stdin.write((blob + '\n').encode('ascii'))
                process.stdin.flush()
                header = process.stdout.readline(128)
                fields = header.rstrip(b'\n').split()
                require(header.endswith(b'\n') and len(fields) == 3
                        and fields[0] == blob.encode('ascii') and fields[1] == b'blob'
                        and fields[2].isdigit(),
                        'complete retained Git blob is unavailable; fetch the fixed historical commit')
                size = int(fields[2])
                require(0 <= size <= 64 << 20, 'retained registration blob exceeds source bounds')
                raw = process.stdout.read(size)
                require(len(raw) == size and process.stdout.read(1) == b'\n'
                        and source.lineage.git_hash('blob', raw) == blob,
                        'complete retained registration Git blob differs')
                return raw
            yield read
            process.stdin.close()
            require(process.wait(timeout=30) == 0, 'retained Git object reader failed')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=5)
            process.stdout.close()
            if not process.stdin.closed:
                process.stdin.close()


def physical_members(root):
    files, directories = set(), set()
    for path in root.rglob('*'):
        name = path.relative_to(root).as_posix()
        info = path.lstat()
        if stat.S_ISDIR(info.st_mode):
            directories.add(name)
        else:
            files.add(name)
    return files, directories


def declared_directories(entries):
    result = set()
    for name in entries:
        source.lineage.relative(name)
        parent = Path(name).parent
        while parent != Path('.'):
            result.add(parent.as_posix())
            parent = parent.parent
    return result


def capture_materialized(root, entries):
    require(physical_members(root) == (set(entries), declared_directories(entries)),
            'complete retained registration physical membership differs')
    capture = source.physical.Capture(root)
    for name, entry in entries.items():
        raw = capture.read(name)
        require(source.lineage.git_hash('blob', raw) == entry['blob']
                and stat.S_IMODE(capture.files[name][0][2]) == int(entry['mode'], 8) & 0o777,
                'complete retained registration physical bytes or mode differ: ' + name)
    return capture


def verify_materialized(root, entries, capture):
    require(type(capture) is source.physical.Capture and capture.root == root
            and set(capture.files) == set(entries)
            and physical_members(root) == (set(entries), declared_directories(entries)),
            'retained registration custody or complete physical membership changed')
    capture.verify()


class HistoricalSources:
    def __init__(self):
        self.record = historical_index()
        self.entries = checked_historical_index(self.record)
        self._record = canonical(self.record)
        self._owners = (self.record, self.entries)
        self.verify()

    def verify(self):
        require(self.record is self._owners[0] and self.entries is self._owners[1]
                and canonical(self.record) == self._record
                and checked_historical_index(self.record) is self.entries,
                'retained registration Git source selection changed')

    @contextmanager
    def materialize(self, *, original, directory=None):
        self.verify()
        original_ids(original)
        with tempfile.TemporaryDirectory(prefix='hia-registration-d523-', dir=directory) as temporary:
            root = Path(temporary) / 'source'
            root.mkdir(mode=0o700)
            with git_blobs() as read:
                for name, entry in self.entries.items():
                    target = root / name
                    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                    raw = read(entry['blob'])
                    with target.open('xb') as stream:
                        stream.write(raw)
                    target.chmod(int(entry['mode'], 8) & 0o777)
            observed = capture_materialized(root, self.entries)
            require(observed.read(ORIGINAL) == original,
                    'current and retained complete original registration controls differ')
            try:
                yield root, sum(row[1] for row in observed.files.values())
            finally:
                verify_materialized(root, self.entries, observed)
                self.verify()


def result_passed(record):
    return (record['planned_ids'] == record['executed_ids'] == record['completed_ids']
            and record['tests_run'] == len(record['planned_ids']) == 6
            and not any(record[name] for name in (
                'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes')))


def checked_result(record, expected, returncode):
    require(type(record) is dict and set(record) == {
                'schema', 'historical_source', 'original_file', 'original_pin',
                'original_expected_native_count', 'original_assertions_rewritten',
                'planned_ids', 'executed_ids', 'completed_ids', 'tests_run',
                'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'}
            and record['schema'] == SCHEMA + '.controls'
            and record['historical_source'] == {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE}
            and record['original_file'] == ORIGINAL
            and record['original_pin'] == {'bytes': PIN[0], 'sha256': PIN[1]}
            and record['original_expected_native_count'] == 1890
            and record['original_assertions_rewritten'] is False
            and record['planned_ids'] == expected
            and record['executed_ids'] == record['completed_ids'] == expected
            and type(record['tests_run']) is int and record['tests_run'] == 6,
            'complete unchanged registration controls were omitted, repeated, or relabelled')
    for field in ('errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'):
        require(type(record[field]) is list, 'retained registration result field differs: ' + field)
    passed = result_passed(record)
    require(returncode == (0 if passed else 1),
            'retained registration process status differs from its complete control receipt')
    return passed


CHILD = r'''
import importlib, importlib.machinery, importlib.util, json, sys, unittest
from hashlib import sha256
from pathlib import Path
root, receipt = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
request = json.loads(sys.stdin.read())
ids, original = request['ids'], request['original']
raw = (root / original).read_bytes()
if {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} != request['pin']:
    raise ValueError('complete original registration source differs before import')
sys.path[:] = [str(root)] + [value for value in sys.path if value and value != str(root)]
spec = importlib.machinery.ModuleSpec('tools', None, is_package=True)
spec.submodule_search_locations = [str(root / 'tools')]
sys.modules['tools'] = importlib.util.module_from_spec(spec)
module = importlib.import_module(original[:-3].replace('/', '.'))
if Path(module.__file__).resolve() != root / original:
    raise ValueError('original registration controls escaped their physical source tree')
loader = unittest.TestLoader()
suite = loader.loadTestsFromModule(module)
pending, actual = [suite], []
while pending:
    test = pending.pop()
    if isinstance(test, unittest.TestSuite):
        pending.extend(reversed(list(test)))
    else:
        actual.append(test.id())
if loader.errors or actual != ids or suite.countTestCases() != 6:
    raise ValueError('complete original registration plan differs')
observed, completed = [], []
class ObservedResult(unittest.TextTestResult):
    def startTest(self, test):
        observed.append(test.id())
        super().startTest(test)
    def stopTest(self, test):
        completed.append(test.id())
        super().stopTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=ObservedResult).run(suite)
for name, selected in tuple(sys.modules.items()):
    if name.split('.', 1)[0] not in ('tools', 'tests', 'hepta'):
        continue
    origin = getattr(selected, '__file__', None)
    if origin is None and tuple(getattr(selected, '__path__', ())) != (str(root.joinpath(*name.split('.'))),):
        raise ValueError('retained registration namespace escaped its source tree: ' + name)
    if origin is not None and not Path(origin).resolve().is_relative_to(root):
        raise ValueError('retained registration import escaped its source tree: ' + name)
if (root / original).read_bytes() != raw:
    raise ValueError('complete original registration source changed during execution')
record = {'schema': request['schema'] + '.controls',
    'historical_source': request['historical_source'],
    'original_file': original, 'original_pin': request['pin'],
    'original_expected_native_count': 1890, 'original_assertions_rewritten': False,
    'planned_ids': ids, 'executed_ids': observed, 'completed_ids': completed,
    'tests_run': result.testsRun,
    'errors': [(case.id(), detail) for case, detail in result.errors],
    'failures': [(case.id(), detail) for case, detail in result.failures],
    'skipped': [(case.id(), detail) for case, detail in result.skipped],
    'expected_failures': [(case.id(), detail) for case, detail in result.expectedFailures],
    'unexpected_successes': [case.id() for case in result.unexpectedSuccesses]}
with receipt.open('x') as stream:
    stream.write(json.dumps(record, sort_keys=True, indent=2) + '\n')
raise SystemExit(0 if result.wasSuccessful() and observed == completed == ids
                 and result.testsRun == 6 and not (result.skipped or result.expectedFailures
                                                   or result.unexpectedSuccesses) else 1)
'''


def run_retained(sources, original, *, temporary_directory=None):
    identities = original_ids(original)
    with tempfile.TemporaryDirectory(prefix='hia-registration-receipt-', dir=temporary_directory) as temporary:
        receipt = Path(temporary) / 'controls.json'
        with sources.materialize(original=original, directory=temporary_directory) as (historical, size):
            environment = {key: value for key, value in os.environ.items()
                           if key not in ('PYTHONPATH', 'PYTHONHOME')}
            environment['PYTHONDONTWRITEBYTECODE'] = '1'
            request = {'ids': identities, 'original': ORIGINAL,
                       'pin': {'bytes': PIN[0], 'sha256': PIN[1]}, 'schema': SCHEMA,
                       'historical_source': {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE}}
            process = subprocess.run(
                [sys.executable, '-I', '-B', '-c', CHILD, str(historical), str(receipt)],
                input=json.dumps(request), text=True, cwd=historical, env=environment,
                timeout=480, check=False)
            require(receipt.is_file(), 'retained registration controls produced no complete receipt')
            record = json.loads(receipt.read_bytes(), object_pairs_hook=source.identity.unique)
            passed = checked_result(record, identities, process.returncode)
        sources.verify()
        return {'controls': record, 'passed': passed,
                'complete_historical_files': len(sources.entries),
                'complete_historical_bytes': size,
                'git_tree_and_every_blob_verified': True,
                'physical_bytes_modes_descriptors_and_membership_verified': True}


def run_gate(*, temporary_directory=None):
    held = source.SourceInputs(ROOT)
    require(held.current(SELF) == EXECUTED_SOURCE
            and Path(__file__).resolve(strict=True) == ROOT / SELF
            and held.spec['release']['stages'] == 46
            and len(held.spec['native']['authority_paths']) == 1935
            and len(held.spec['native']['cold_paths']) == 1934,
            'current registration supervisor belongs to another physical source domain')
    source.identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
    original = held.current(ORIGINAL)
    original_ids(original)
    held.verify()
    try:
        retained = run_retained(HistoricalSources(), original,
                                temporary_directory=temporary_directory)
    finally:
        require(held.current(SELF) == EXECUTED_SOURCE and held.current(ORIGINAL) == original,
                'complete current or original registration source changed during execution')
        source.identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        held.verify()
    return {'current_source': {'source_base': held.spec['source_base'],
                              'native_sources': 1935, 'cold_sources': 1934, 'release_stages': 46,
                              'physical_capture_verified': True},
            'current_registration': {'required_controls': CURRENT_REGISTRATION_CONTROLS,
                                     'executed_by_this_retained_gate': False},
            'retained_registration': retained}


def load_tests(loader, tests, pattern):
    raise ValueError('retained registration uses its explicit physical-domain CLI: '
                     'python -I -B ' + SELF + ' --report REPORT --temporary-directory DIRECTORY')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path, required=True)
    parser.add_argument('--temporary-directory', type=Path)
    args = parser.parse_args(argv)
    report = {'schema': SCHEMA + '.report', 'status': 'HOLD',
              'scope': 'EXPLICIT_HISTORICAL_V2_REGISTRATION_CONTROLS',
              'historical_source': {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE},
              'qualification': dict(QUALIFICATION)}
    passed = False
    try:
        report.update(run_gate(temporary_directory=args.temporary_directory))
        passed = report['retained_registration']['passed']
    except (ValueError, OSError, ImportError, subprocess.SubprocessError) as error:
        report['refusal'] = str(error)
        print(str(error), file=sys.stderr)
    report['status'] = 'COMPLETE_RETAINED_REGISTRATION_CONTROLS_PASS' if passed else 'HOLD'
    args.report.write_bytes(canonical(report))
    print(json.dumps({'status': report['status'], 'qualification': QUALIFICATION}, sort_keys=True))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
