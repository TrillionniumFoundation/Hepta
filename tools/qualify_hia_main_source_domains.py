"""Run complete retained main controls and their explicit current ARM counterpart.

The retained profile executes all 29 original source controls in the complete
dafd Git tree, with every blob, mode and physical member checked before and
after. The current profile executes fourteen identical method objects plus
one explicitly versioned parser-outcome method in the current physical tree.
Neither profile substitutes a cold receipt or runs the nine borrowed native
controls; those remain mandatory in the separate native qualification job.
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

from tools import hia_native_final_consumer_successor as lineage
from tools import hia_cli_custody_source_gate as custody
from tools import hia_selfhost_process_owner as owner

SELF = 'tools/qualify_hia_main_source_domains.py'
CURRENT = 'tests/test_hia_current_arm64_target_dispatch.py'
HISTORICAL_HEAD = 'dafd797f12c3175241d5977166a243db51b2cea7'
HISTORICAL_TREE = '37ab1fd742e3c487c79fc9bca0ef92bc1bb7fcf4'
RETAINED_PROFILE = 'retained-main-dafd-source29.v1'
CURRENT_PROFILE = 'current-main-arm64-source15.v1'
SCHEMA = 'hepta.hia.explicit-main-source-domains.v1'
TEST_FILES = {
    'tests/test_hia_arm64_scalar.py':
        {'bytes': 25012, 'sha256': '86092f3093a2e8ce93b46c17265833f523382a85b0d0859b01612b34cb689793'},
    'tests/test_hia_mutable_borrowed_semantics.py':
        {'bytes': 48734, 'sha256': '0fce83242f03927e182645e319d3182729c37aabac49eace2bd0fc12e3515a49'},
    'tests/test_hia_borrowed_cfg_semantics.py':
        {'bytes': 64460, 'sha256': 'b1e4ce41954884ca99b2dbee19c5a57b93457202d695a9275e220c5ff1b39a9b'},
}
SOURCE_CLASSES = {
    'tests/test_hia_arm64_scalar.py':
        ('CoreObjectTargetDispatchSourceTests', 'MacOSArm64ScalarSourceTests'),
    'tests/test_hia_mutable_borrowed_semantics.py': ('MutableBorrowedSourceTests',),
    'tests/test_hia_borrowed_cfg_semantics.py': ('BorrowedCfgSourceTests',),
}
CURRENT_CLASSES = {
    'CoreObjectTargetDispatchSourceTests': 'CurrentCoreObjectTargetDispatchSourceTests',
    'MacOSArm64ScalarSourceTests': 'CurrentMacOSArm64ScalarSourceTests',
}
QUALIFICATION = {
    'original_source_assertions_rewritten': False,
    'physical_current_capture_rewritten': False,
    'historical_qualification_transferred': False,
    'borrowed_native_controls_executed': False,
    'native_arm_execution_qualified': False,
    'whole_cold_qualified': False,
    'installed_product_qualified': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()
require, pin, canonical = lineage.require, lineage.pin, lineage.canonical


def original_plan(sources):
    require(type(sources) is dict and set(sources) == set(TEST_FILES),
            'all three complete original main source modules are required')
    selected, native = [], []
    for name, expected in TEST_FILES.items():
        raw = sources[name]
        require(type(raw) is bytes and pin(raw) == expected,
                'complete original main source controls differ: ' + name)
        found = set()
        for node in sorted((node for node in ast.parse(raw).body
                            if isinstance(node, ast.ClassDef)), key=lambda node: node.name):
            methods = sorted(item.name for item in node.body
                             if isinstance(item, ast.FunctionDef) and item.name.startswith('test_'))
            if not methods:
                continue
            if node.name in SOURCE_CLASSES[name]:
                target = selected
                found.add(node.name)
            else:
                require(node.name in ('MutableBorrowedNativeTests', 'BorrowedCfgNativeTests'),
                        'undeclared original main control class')
                target = native
            target.extend(name[:-3].replace('/', '.') + '.' + node.name + '.' + method
                          for method in methods)
        require(found == set(SOURCE_CLASSES[name]), 'complete original main source class is missing')
    require(len(selected) == len(set(selected)) == 29 and len(native) == len(set(native)) == 9
            and not set(selected).intersection(native), 'complete retained main source/native plans differ')
    return selected, native


def current_plan(original):
    require(type(original) is list and len(original) == len(set(original)) == 29,
            'complete retained main source inventory required')
    prefix = 'tests.test_hia_arm64_scalar.'
    result = []
    for identity in original:
        if not identity.startswith(prefix):
            continue
        old_class, method = identity[len(prefix):].split('.')
        require(old_class in CURRENT_CLASSES, 'undeclared current ARM source class')
        result.append(CURRENT[:-3].replace('/', '.') + '.' + CURRENT_CLASSES[old_class] + '.' + method)
    require(len(result) == len(set(result)) == 15, 'complete current fifteen ARM controls required')
    return result


def git_environment():
    environment = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    environment.update(GIT_NO_LAZY_FETCH='1', GIT_CONFIG_NOSYSTEM='1',
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_OPTIONAL_LOCKS='0')
    return environment


def historical_index(repo):
    def git(*args):
        return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(repo), *args],
                                       env=git_environment(), timeout=30)
    commit = git('cat-file', 'commit', HISTORICAL_HEAD)
    entries = {}
    for row in git('ls-tree', '-r', '-z', HISTORICAL_HEAD).split(b'\0'):
        if row:
            metadata, encoded = row.split(b'\t', 1)
            mode, kind, blob = metadata.decode('ascii').split()
            name = encoded.decode('ascii')
            require(name not in entries, 'historical main path repeated')
            entries[name] = {'mode': mode, 'kind': kind, 'blob': blob}
    record = {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE,
              'commit_base64': base64.b64encode(commit).decode('ascii'), 'entries': entries}
    require(len(lineage.checked_git_index(record)) == 3335, 'complete original main tree is required')
    return record


@contextmanager
def git_blobs(repo):
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(['/usr/bin/git', '--no-replace-objects', '-C', str(repo),
                                    'cat-file', '--batch'], stdin=subprocess.PIPE,
                                   stdout=subprocess.PIPE, stderr=errors, env=git_environment())
        try:
            def read(blob):
                require(type(blob) is str and re.fullmatch('[0-9a-f]{40}', blob),
                        'exact historical Git blob identity required')
                process.stdin.write((blob + '\n').encode('ascii'))
                process.stdin.flush()
                header = process.stdout.readline(128)
                fields = header.rstrip(b'\n').split()
                require(header.endswith(b'\n') and len(fields) == 3
                        and fields[0] == blob.encode('ascii') and fields[1] == b'blob'
                        and fields[2].isdigit(),
                        'historical main blob absent; explicitly fetch the complete fixed commit')
                size = int(fields[2])
                require(0 <= size <= 64 << 20, 'historical source exceeds its fixed bound')
                raw = process.stdout.read(size)
                require(len(raw) == size and process.stdout.read(1) == b'\n'
                        and lineage.git_hash('blob', raw) == blob, 'historical blob bytes differ')
                return raw
            yield read
            process.stdin.close()
            require(process.wait(timeout=30) == 0, 'historical Git reader failed')
        finally:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=3)
            if not process.stdin.closed:
                process.stdin.close()
            process.stdout.close()


def physical_members(root):
    files, directories = set(), set()
    for path in root.rglob('*'):
        name = path.relative_to(root).as_posix()
        if stat.S_ISDIR(path.lstat().st_mode):
            directories.add(name)
        else:
            files.add(name)
    return files, directories


def declared_directories(entries):
    result = set()
    for name in entries:
        lineage.relative(name)
        result.update(parent.as_posix() for parent in Path(name).parents if parent != Path('.'))
    return result


def capture_historical(root, entries):
    require(physical_members(root) == (set(entries), declared_directories(entries)),
            'complete historical main physical membership differs')
    capture = custody.Capture(root)
    for name, row in entries.items():
        raw = capture.read(name)
        require(lineage.git_hash('blob', raw) == row['blob']
                and stat.S_IMODE(capture.files[name][0][2]) == int(row['mode'], 8) & 0o777,
                'complete historical main blob or mode differs: ' + name)
    return capture


@contextmanager
def materialized(repo, record, directory):
    entries = lineage.checked_git_index(record)
    sealed = canonical(record)
    with tempfile.TemporaryDirectory(prefix='complete-dafd-main-', dir=directory) as temporary:
        root = Path(temporary) / 'source'
        root.mkdir(mode=0o700)
        with git_blobs(repo) as read:
            for name, row in entries.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                with target.open('xb') as stream:
                    stream.write(read(row['blob']))
                target.chmod(int(row['mode'], 8) & 0o777)
        held = capture_historical(root, entries)
        try:
            yield root, held
        finally:
            require(canonical(record) == sealed and lineage.checked_git_index(record) is entries
                    and set(held.files) == set(entries)
                    and physical_members(root) == (set(entries), declared_directories(entries)),
                    'complete historical main tree membership changed')
            held.verify()


CHILD = r'''
import importlib, importlib.machinery, importlib.util, json, sys, unittest
from hashlib import sha256
from pathlib import Path
root, request_path, receipt = (Path(name).resolve() for name in sys.argv[1:4])
request_raw = request_path.read_bytes()
if sha256(request_raw).hexdigest() != sys.argv[4]:
    raise ValueError('complete source domain child request changed')
request = json.loads(request_raw)
sys.path[:] = [str(root)] + [value for value in sys.path if value and value != str(root)]
spec = importlib.machinery.ModuleSpec('tools', None, is_package=True)
spec.submodule_search_locations = [str(root / 'tools')]
sys.modules['tools'] = importlib.util.module_from_spec(spec)
for name, expected in request['test_files'].items():
    raw = (root / name).read_bytes()
    if {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()} != expected:
        raise ValueError('complete original source controls changed before loading')
loader = unittest.TestLoader()
suite = loader.loadTestsFromNames(request['selectors'])
pending, actual = [suite], []
while pending:
    test = pending.pop()
    if isinstance(test, unittest.TestSuite):
        pending.extend(reversed(list(test)))
    else:
        actual.append(test.id())
if loader.errors or actual != request['ids'] or suite.countTestCases() != len(request['ids']):
    raise ValueError('complete source domain loaded another test plan')
observed, completed = [], []
class ObservedResult(unittest.TextTestResult):
    def startTest(self, test):
        observed.append(test.id())
        super().startTest(test)
    def stopTest(self, test):
        completed.append(test.id())
        super().stopTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=ObservedResult).run(suite)
imports = {}
for name, selected in tuple(sys.modules.items()):
    if name.split('.', 1)[0] not in ('tools', 'tests', 'hepta'):
        continue
    origin = getattr(selected, '__file__', None)
    if origin is None:
        if tuple(getattr(selected, '__path__', ())) != (str(root.joinpath(*name.split('.'))),):
            raise ValueError('source domain package escaped its physical tree: ' + name)
    else:
        path = Path(origin).resolve()
        if not path.is_relative_to(root):
            raise ValueError('source domain import escaped its physical tree: ' + name)
        raw = path.read_bytes()
        imports[name] = {'path': path.relative_to(root).as_posix(),
                         'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
relation = None
if request['current_module'] is not None:
    relation = importlib.import_module(request['current_module']).verify_sources()
record = {'schema': request['schema'] + '.controls', 'source_profile': request['source_profile'],
          'planned_ids': actual, 'executed_ids': observed, 'completed_ids': completed,
          'tests_run': result.testsRun, 'method_relation': relation, 'project_imports': imports,
          'python_version': sys.version, 'python_executable': sys.executable,
          'errors': [(case.id(), detail) for case, detail in result.errors],
          'failures': [(case.id(), detail) for case, detail in result.failures],
          'skipped': [(case.id(), detail) for case, detail in result.skipped],
          'expected_failures': [(case.id(), detail) for case, detail in result.expectedFailures],
          'unexpected_successes': [case.id() for case in result.unexpectedSuccesses]}
with receipt.open('x') as stream:
    stream.write(json.dumps(record, sort_keys=True, indent=2) + '\n')
passed = result.wasSuccessful() and observed == completed == request['ids']
passed = passed and result.testsRun == len(request['ids']) and not (
    result.skipped or result.expectedFailures or result.unexpectedSuccesses)
raise SystemExit(0 if passed else 1)
'''


def checked_result(record, profile, expected, returncode):
    require(type(record) is dict and set(record) == {'schema', 'source_profile', 'planned_ids',
            'executed_ids', 'completed_ids', 'tests_run', 'method_relation', 'project_imports',
            'python_version', 'python_executable', 'errors', 'failures', 'skipped',
            'expected_failures', 'unexpected_successes'} and record['schema'] == SCHEMA + '.controls'
            and profile in (RETAINED_PROFILE, CURRENT_PROFILE) and record['source_profile'] == profile
            and record['planned_ids'] == expected and len(expected) == len(set(expected))
            == (29 if profile == RETAINED_PROFILE else 15),
            'complete source domain receipt or original plan differs')
    require(all(type(record[field]) is list for field in ('executed_ids', 'completed_ids', 'errors',
                'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
            and type(record['tests_run']) is int, 'source domain result fields differ')
    imports = record['project_imports']
    required_files = TEST_FILES if profile == RETAINED_PROFILE else {
        'tests/test_hia_arm64_scalar.py': TEST_FILES['tests/test_hia_arm64_scalar.py'],
        CURRENT: pin((ROOT / CURRENT).read_bytes())}
    require(type(imports) is dict and all(
        imports.get(name[:-3].replace('/', '.')) == {'path': name, **expected_pin}
        for name, expected_pin in required_files.items()),
        'complete source domain test imports differ from their physical owners')
    if profile == RETAINED_PROFILE:
        require(record['method_relation'] is None, 'original retained methods cannot be transformed')
    else:
        relation = record['method_relation']
        method = 'test_help_distinguishes_backends_and_unknown_target_is_not_reinterpreted'
        old_method = 'tests.test_hia_arm64_scalar.CoreObjectTargetDispatchSourceTests.' + method
        new_method = CURRENT[:-3].replace('/', '.') + '.CurrentCoreObjectTargetDispatchSourceTests.' + method
        inverse_classes = {value: key for key, value in CURRENT_CLASSES.items()}
        unchanged = ['tests.test_hia_arm64_scalar.' + inverse_classes[name.rsplit('.', 2)[1]]
                     + '.' + name.rsplit('.', 1)[1] for name in expected if name != new_method]
        require(type(relation) is dict and set(relation) == {'profile', 'old_method', 'current_method',
                'complete_ast_forward_and_inverse_verified', 'original_assertions_rewritten',
                'native_execution_qualified', 'whole_native_delivery_qualified',
                'unchanged_original_method_ids'} and relation['profile'] == CURRENT_PROFILE
                and relation['old_method'] == old_method and relation['current_method'] == new_method
                and relation['complete_ast_forward_and_inverse_verified'] is True
                and relation['original_assertions_rewritten'] is False
                and relation['native_execution_qualified'] is False
                and relation['whole_native_delivery_qualified'] is False
                and relation['unchanged_original_method_ids'] == unchanged
                and len(unchanged) == len(set(unchanged)) == 14,
                'current ARM source relation or qualification differs')
    passed = record['executed_ids'] == record['completed_ids'] == expected
    passed = passed and record['tests_run'] == len(expected) and not any(record[field] for field in (
        'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
    require(returncode == (0 if passed else 1), 'source domain process status and receipt disagree')
    return passed


def run_child(root, output, profile, ids, selectors, test_files):
    request = {'schema': SCHEMA, 'source_profile': profile, 'ids': ids,
               'selectors': selectors, 'test_files': test_files,
               'current_module': CURRENT[:-3].replace('/', '.') if profile == CURRENT_PROFILE else None}
    raw = canonical(request)
    request_path, receipt = output / 'request.json', output / 'controls.json'
    request_path.write_bytes(raw)
    environment = {key: value for key, value in os.environ.items()
                   if not key.startswith(('HEPTA_HIA_', 'PYTHON'))}
    environment['PYTHONDONTWRITEBYTECODE'] = '1'
    process = owner.run_owned(
        [sys.executable, '-I', '-B', '-c', CHILD, str(root), str(request_path), str(receipt),
         sha256(raw).hexdigest()], cwd=root, env=environment,
        stdout_path=output / 'tests.stdout', stderr_path=output / 'tests.stderr',
        receipt_path=output / 'process-owner.json')
    require(process.get('status') == 'OWNED_PROCESS_COMPLETED'
            and process.get('cleanup', {}).get('complete') is True
            and request_path.read_bytes() == raw and receipt.is_file(),
            'source domain execution lacks its terminal receipt or complete owned cleanup')
    record = json.loads(receipt.read_bytes())
    return record, checked_result(record, profile, ids, process['returncode']), process


def run(profile, output, *, git_source=ROOT):
    require(profile in (RETAINED_PROFILE, CURRENT_PROFILE), 'an explicit source domain is required')
    output = Path(output).absolute()
    output.mkdir(parents=True, exist_ok=False)
    report = {'schema': SCHEMA, 'source_profile': profile, 'status': 'HOLD',
              'qualification': dict(QUALIFICATION),
              'historical_source': {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE}}
    held = custody.Capture(ROOT)
    passed = False
    try:
        require(held.read(SELF) == EXECUTED_SOURCE, 'executing source domain supervisor changed')
        originals = {name: held.read(name) for name in TEST_FILES}
        original_ids, pending_native = original_plan(originals)
        report['original_source_ids'] = original_ids
        report['separate_pending_native_ids'] = pending_native
        for module in (lineage, custody, owner):
            path = Path(module.__file__).resolve().relative_to(ROOT).as_posix()
            held.read(path)
        if profile == RETAINED_PROFILE:
            git_source = Path(git_source).resolve(strict=True)
            index = historical_index(git_source)
            (output / 'historical-git-index.json').write_bytes(canonical(index))
            selectors = [name[:-3].replace('/', '.') + '.' + owner_name
                         for name, owners in SOURCE_CLASSES.items() for owner_name in owners]
            with materialized(git_source, index, output) as (root, historical):
                require(all(historical.read(name) == raw for name, raw in originals.items()),
                        'current copies of original source controls differ from historical whole files')
                report['controls'], passed, report['process'] = run_child(
                    root, output, profile, original_ids, selectors, TEST_FILES)
                rows = {name: {'bytes': row[1], 'sha256': row[2],
                               'mode': stat.S_IMODE(row[0][2])}
                        for name, row in historical.files.items()}
                (output / 'historical-physical-inputs.json').write_bytes(canonical(rows))
                report['complete_historical_files'] = len(rows)
                report['complete_historical_bytes'] = sum(row['bytes'] for row in rows.values())
            report['complete_tree_blobs_modes_membership_and_terminal_capture_verified'] = True
        else:
            current = held.read(CURRENT)
            ids = current_plan(original_ids)
            files = {**TEST_FILES, CURRENT: pin(current)}
            report['controls'], passed, report['process'] = run_child(
                ROOT, output, profile, ids, [CURRENT[:-3].replace('/', '.')], files)
        report['current_input_pins'] = {name: {'bytes': row[1], 'sha256': row[2],
                                              'mode': stat.S_IMODE(row[0][2])}
                                        for name, row in held.files.items()}
    except (ValueError, OSError, ImportError, subprocess.SubprocessError, owner.OwnerFailure) as error:
        report['refusal'] = str(error)
        passed = False
    finally:
        try:
            held.verify()
            report['current_inputs_terminally_unchanged'] = True
        except (ValueError, OSError) as error:
            report['terminal_refusal'] = str(error)
            passed = False
        report['status'] = 'COMPLETE_SOURCE_DOMAIN_CONTROLS_PASS' if passed else 'HOLD'
        (output / 'report.json').write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', choices=(RETAINED_PROFILE, CURRENT_PROFILE), required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--git-source', type=Path, default=ROOT)
    args = parser.parse_args(argv)
    report = run(args.profile, args.output, git_source=args.git_source)
    print(json.dumps({'status': report['status'], 'source_profile': report['source_profile'],
                      'qualification': report['qualification']}, sort_keys=True))
    return 0 if report['status'] == 'COMPLETE_SOURCE_DOMAIN_CONTROLS_PASS' else 1


if __name__ == '__main__':
    raise SystemExit(main())
