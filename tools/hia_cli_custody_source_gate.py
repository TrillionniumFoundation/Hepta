"""Execute all 21 unchanged CLI custody controls in their exact Git input tree.

The current physical package remains captured throughout. Complete byte
relations select only the independently named be1a7 comparison inputs; no
historical source, reader, test, native contract or qualification is rewritten.
The current platform and native CLI gates remain separate mandatory controls.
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
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_audit_package_successor as splices
from tools import hia_native_final_consumer_successor as lineage
from tools import hia_native_final_component_package as package
from tools import hia_native_encoder_source_successor as code_identity
from tools import hia_selfhost_process_owner as process_owner

SELF = 'tools/hia_cli_custody_source_gate.py'
AUTHOR = 'tools/generate_hia_cli_custody_source_gate.py'
TEST = 'tests/test_hia_cli_custody_source_gate.py'
PROFILE = 'tests/fixtures/hia_cli_custody_source_gate_v1.json'
HISTORY = 'tests/fixtures/hia_cli_custody_retained_sources_v1.json.gz'
PROFILE_PIN = {'bytes': 5835, 'sha256': 'f5028e6266191c7eddc32df2a054e52a29677e5a97eb4f0852671fe95ceabe0f'}
HISTORICAL_HEAD = 'be1a7affa7ac7e68a08a05d4db2a928e792ac026'
SCHEMA = 'hepta.hia.cli-custody-retained-source-gate.v1'
TEST_FILES = {
    'tests/test_hia_cli_assembly_source_history.py':
        {'bytes': 15377, 'sha256': 'd240e497469b6cef182a6954efbfb0ffd497f7453b2c6b43a743df516867b8d7'},
    'tests/test_hia_cli_custody_package_successor.py':
        {'bytes': 5275, 'sha256': '305df624eeaf735147df9bffc0040e39adabd47b16dde62bf8fba3464513096f'},
}
MODULES = tuple(name[:-3].replace('/', '.') for name in TEST_FILES)
QUALIFICATION = {
    'physical_current_capture_rewritten': False,
    'original_tests_or_readers_rewritten': False,
    'historical_qualification_transferred': False,
    'native_execution_claimed': False,
    'whole_native_delivery_qualified': False,
}
EXECUTED_SOURCE = Path(__file__).read_bytes()
READERS = (splices, lineage, package, code_identity, process_owner)
READER_BYTES = {Path(module.__file__).relative_to(ROOT).as_posix():
                Path(module.__file__).read_bytes() for module in READERS}
require, pin, canonical = lineage.require, lineage.pin, lineage.canonical


def reader_template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete CLI custody comparison profile binding required')
    return result


def test_ids(sources):
    """Inventory whole original test modules, never a supplied method subset."""
    result = []
    require(set(sources) == set(TEST_FILES), 'complete original CLI test modules required')
    for name, expected in TEST_FILES.items():
        raw = sources[name]
        require(pin(raw) == expected, 'complete original CLI test module changed: ' + name)
        classes = sorted((node for node in ast.parse(raw).body
                          if isinstance(node, ast.ClassDef)), key=lambda node: node.name)
        for owner in classes:
            methods = sorted(node.name for node in owner.body
                             if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
            result.extend(name[:-3].replace('/', '.') + '.' + owner.name + '.' + method
                          for method in methods)
    require(len(result) == len(set(result)) == 21, 'complete original CLI custody inventory differs')
    return result


def source_names(index, inventory, manifest):
    names = set(lineage.literal_inventory(inventory, 'SOURCE_FILES'))
    names.update(package.manifest_names(manifest))
    names.update({'docs/HIA_SELFHOST_CORE_SUPPORT.json', 'hepta/__init__.py'})
    names.update(name for name in index if name.endswith('.py')
                 and name.split('/', 1)[0] in ('hepta', 'tests', 'tools'))
    require(names <= set(index), 'complete retained CLI input is absent from its Git tree')
    return sorted(names)


class Capture:
    """Read complete files without retaining a second full repository in RAM."""

    def __init__(self, root, *, take=None):
        self.root, self.take = Path(root).absolute(), take
        require(self.root == self.root.resolve(strict=True), 'CLI custody root is redirected')
        self.files, self.parents = {}, {}

    def identity(self, info):
        return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
                info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns)

    def read(self, name):
        lineage.relative(name)
        path = self.root / name
        parent = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        descriptor = None
        prefix = Path(path.anchor)
        try:
            for part in path.parts[1:-1]:
                child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
                os.close(parent)
                parent = child
                prefix /= part
                info = os.fstat(parent)
                state = (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid)
                require(self.parents.setdefault(str(prefix), state) == state,
                        'CLI custody physical parent changed: ' + str(prefix))
            descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                                 dir_fd=parent)
            before = os.fstat(descriptor)
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                    and before.st_uid == os.geteuid() and 0 <= before.st_size <= 64 << 20
                    and stat.S_IMODE(before.st_mode) in (0o644, 0o755),
                    'CLI custody input is not a complete owned regular source: ' + name)
            with os.fdopen(descriptor, 'rb') as stream:
                descriptor = None
                raw = stream.read(before.st_size + 1)
                after = os.fstat(stream.fileno())
            require(len(raw) == before.st_size and self.identity(before) == self.identity(after),
                    'CLI custody source changed during descriptor capture: ' + name)
            row = (self.identity(after), len(raw), sha256(raw).hexdigest())
            require(self.files.setdefault(name, row) == row,
                    'CLI custody complete physical source changed: ' + name)
            require(self.take is None or self.take(path) == raw,
                    'CLI custody callback substituted physical source: ' + name)
            require(self.identity(path.lstat()) == self.identity(after),
                    'CLI custody path changed after descriptor readback: ' + name)
            return raw
        finally:
            if descriptor is not None:
                os.close(descriptor)
            os.close(parent)

    def verify(self):
        files, parents = dict(self.files), dict(self.parents)
        for name in files:
            self.read(name)
        require(self.files == files and self.parents == parents,
                'CLI custody physical inventory changed at terminal readback')


class RetainedSources:
    def __init__(self, root=ROOT, *, take=None):
        self.root = Path(root).absolute()
        self.capture = Capture(self.root, take=take)
        require(self.capture.read(SELF) == EXECUTED_SOURCE,
                'CLI custody comparison reader differs from executed source')
        code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        raw = self.capture.read(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete CLI custody comparison profile differs')
        value = json.loads(raw, object_pairs_hook=lineage._object)
        require(canonical(value) == raw and set(value) == {
            'schema', 'scope', 'reader_template', 'source_base', 'historical_source',
            'support', 'readers', 'history', 'original_ids', 'original_tests', 'qualification'}
            and value['schema'] == SCHEMA and value['scope'] == 'SOURCE_COMPARISON_ONLY'
            and value['reader_template'] == pin(reader_template(EXECUTED_SOURCE))
            and value['qualification'] == QUALIFICATION and value['original_tests'] == TEST_FILES
            and set(value['support']) == {AUTHOR, TEST} and set(value['readers']) == set(READER_BYTES),
            'CLI custody comparison changed its complete source scope')
        for name, expected in value['support'].items():
            require(pin(self.capture.read(name)) == expected, 'CLI custody support changed: ' + name)
        for name, actual in READER_BYTES.items():
            require(self.capture.read(name) == actual and pin(actual) == value['readers'][name],
                    'complete CLI custody dependency differs from executed source: ' + name)
        for module in READERS:
            code_identity.loaded_functions(module, Path(module.__file__).read_bytes())
        packed = self.capture.read(HISTORY)
        require(pin(packed) == value['history']['compressed'], 'complete CLI custody archive differs')
        payload = package._inflate(packed, value['history']['raw'])
        history = json.loads(payload, object_pairs_hook=lineage._object)
        require(canonical(history) == payload and set(history) == {
            'schema', 'historical_git', 'source_base_git', 'names', 'current',
            'retained', 'relations', 'absent'} and history['schema'] == SCHEMA + '.history',
            'complete CLI custody archive fields differ')
        self.base = lineage.checked_git_index(history['source_base_git'])
        self.historical = lineage.checked_git_index(history['historical_git'])
        require(history['historical_git']['head'] == HISTORICAL_HEAD
                and {key: history['historical_git'][key] for key in ('head', 'tree')}
                    == value['historical_source']
                and {key: history['source_base_git'][key] for key in ('head', 'tree')}
                    == value['source_base'], 'complete CLI custody Git source endpoints differ')
        names = history['names']
        require(names == sorted(set(names)) and set(names) <= set(self.historical)
                and set(history['retained']) == set(names)
                and set(history['current']) | set(history['absent']) == set(names)
                and not set(history['current']).intersection(history['absent'])
                and set(history['relations']) <= set(history['current']),
                'complete CLI custody source membership differs')
        self.profile, self.history = value, history
        self._profile, self._history = canonical(value), canonical(history)
        for name in names:
            self.retained(name)
        declared = source_names(self.historical, self.retained('tools/hia_selfhost_contract.py'),
                                self.retained('MANIFEST.in'))
        require(names == declared, 'retained CLI controls omitted an original source input')
        require(test_ids({name: self.retained(name) for name in TEST_FILES}) == value['original_ids']
                and all(self.capture.read(name) == self.retained(name) for name in TEST_FILES),
                'current and retained complete original CLI tests differ')
        self._files, self._parents = dict(self.capture.files), dict(self.capture.parents)
        self._owners = (self.root, self.capture, self.capture.files, self.capture.parents,
                        self.profile, self.history, self.base, self.historical)
        self.verify()

    def retained(self, name):
        require(name in self.history['names'], 'undeclared retained CLI input: ' + name)
        entry, expected = self.historical[name], self.history['retained'][name]
        require(set(expected) == {'bytes', 'sha256', 'mode'}
                and expected['mode'] == int(entry['mode'], 8) & 0o777,
                'retained CLI source mode differs from its Git entry')
        if name in self.history['absent']:
            require(name not in self.base and not os.path.lexists(self.root / name),
                    'retired CLI comparison source became physical: ' + name)
            row = self.history['absent'][name]
            raw = base64.b64decode(row['base64'], validate=True)
            require(set(row) == {'pin', 'base64'} and pin(raw) == row['pin'],
                    'complete retired CLI source buffer differs')
        else:
            raw = self.capture.read(name)
            current = self.history['current'][name]
            require(pin(raw) == {key: current[key] for key in ('bytes', 'sha256')}
                    and stat.S_IMODE(self.capture.files[name][0][2]) == current['mode']
                    and current['mode'] == int(self.base[name]['mode'], 8) & 0o777
                    and lineage.git_hash('blob', raw) == self.base[name]['blob'],
                    'complete current CLI source differs from its Git endpoint: ' + name)
            relation = self.history['relations'].get(name)
            if relation is not None:
                require(relation['path'] == name, 'CLI source relation changed its path')
                previous = splices.project(raw, relation, reverse=True)
                require(splices.project(previous, relation, reverse=False) == raw,
                        'complete CLI source forward replay differs: ' + name)
                raw = previous
        require(pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}
                and lineage.git_hash('blob', raw) == entry['blob'],
                'complete retained CLI source differs from its Git endpoint: ' + name)
        return raw

    def verify(self):
        owners = (self.root, self.capture, self.capture.files, self.capture.parents,
                  self.profile, self.history, self.base, self.historical)
        require(owners == self._owners and all(a is b for a, b in zip(owners[1:], self._owners[1:]))
                and canonical(self.profile) == self._profile and canonical(self.history) == self._history
                and self.capture.files == self._files and self.capture.parents == self._parents,
                'CLI custody selected history or physical capture changed')
        require(self.capture.read(SELF) == EXECUTED_SOURCE
                and Path(__file__).read_bytes() == EXECUTED_SOURCE,
                'CLI custody executing reader changed at terminal readback')
        code_identity.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        for module in READERS:
            name = Path(module.__file__).relative_to(ROOT).as_posix()
            raw = self.capture.read(name)
            require(raw == READER_BYTES[name], 'CLI custody dependency changed at terminal readback')
            code_identity.loaded_functions(module, raw)
        for name in self.history['absent']:
            require(not os.path.lexists(self.root / name), 'retired CLI input reappeared: ' + name)
        self.capture.verify()

    @contextmanager
    def materialize(self, directory=None):
        self.verify()
        with tempfile.TemporaryDirectory(prefix='hia-cli-retained21-', dir=directory) as folder:
            root = Path(folder) / 'source'
            root.mkdir(mode=0o700)
            observed = Capture(root)
            for name in self.history['names']:
                raw = self.retained(name)
                target = root / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                target.chmod(self.history['retained'][name]['mode'])
                require(observed.read(name) == raw, 'retained CLI materialization differs: ' + name)
            try:
                yield root
            finally:
                found = {path.relative_to(root).as_posix() for path in root.rglob('*')
                         if path.is_file() or path.is_symlink()}
                require(found == set(self.history['names']), 'retained CLI source membership changed')
                observed.verify()
                self.verify()

    def report(self):
        self.verify()
        return {'schema': SCHEMA, 'scope': self.profile['scope'],
                'historical_source': self.profile['historical_source'],
                'current_source_base': self.profile['source_base'],
                'complete_retained_inputs': len(self.history['names']),
                'complete_current_inputs': len(self.history['current']),
                'complete_source_relations': len(self.history['relations']),
                'retired_comparison_inputs': len(self.history['absent']),
                'original_test_input_mode': 'COMPLETE_UNMODIFIED_PHYSICAL_MODULES',
                'original_tests_executed_without_ast_selection': False,
                'original_ids': self.profile['original_ids'], 'qualification': dict(QUALIFICATION)}


CHILD = r'''
import json, pathlib, sys, unittest
root, destination, request = map(pathlib.Path, sys.argv[1:])
sys.path.insert(0, str(root))
from tools.run_hia_unittest_gate import load_declared_suite
value = json.loads(request.read_bytes())
suite, loaded = load_declared_suite(value['modules'])
if list(loaded) != value['original_ids'] or len(loaded) != 21:
    raise ValueError('complete original CLI custody test inventory differs')
started, stopped = [], []
class Result(unittest.TextTestResult):
    def startTest(self, test):
        started.append(test.id())
        super().startTest(test)
    def stopTest(self, test):
        stopped.append(test.id())
        super().stopTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=Result).run(suite)
report = {'loaded_ids': list(loaded), 'started_ids': started, 'stopped_ids': stopped,
          'loaded': len(loaded), 'tests_run': result.testsRun,
          'errors': [(test.id(), message) for test, message in result.errors],
          'failures': [(test.id(), message) for test, message in result.failures],
          'skipped': [(test.id(), reason) for test, reason in result.skipped],
          'expected_failures': [(test.id(), message) for test, message in result.expectedFailures],
          'unexpected_successes': [test.id() for test in result.unexpectedSuccesses]}
with destination.open('x') as stream:
    stream.write(json.dumps(report, sort_keys=True, indent=2) + '\n')
ok = result.wasSuccessful() and not any(report[key] for key in (
    'errors', 'failures', 'skipped', 'expected_failures', 'unexpected_successes'))
raise SystemExit(0 if ok and list(loaded) == started == stopped else 1)
'''


def run(evidence):
    evidence = Path(evidence).absolute()
    evidence.mkdir(mode=0o700, parents=False, exist_ok=False)
    held = RetainedSources()
    request = evidence / 'REQUEST.json'
    request.write_bytes(canonical({'modules': list(MODULES), 'original_ids': held.profile['original_ids']}))
    report = held.report()
    with held.materialize() as root:
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith('HEPTA_') and key not in ('PYTHONPATH', 'PYTHONHOME')}
        environment['PYTHONDONTWRITEBYTECODE'] = '1'
        owner = process_owner.run_owned(
            [sys.executable, '-I', '-B', '-c', CHILD, str(root),
             str(evidence / 'CONTROLS.json'), str(request)], cwd=root, env=environment,
            stdout_path=evidence / 'stdout.raw', stderr_path=evidence / 'stderr.raw',
            receipt_path=evidence / 'OWNER.json', qualification_seconds=180, cleanup_seconds=3)
        require(owner['status'] == 'OWNED_PROCESS_COMPLETED' and owner['returncode'] == 0
                and owner['timed_out'] is False and owner['exit_observed_before_deadline'] is True
                and owner['cleanup']['complete'] is True and owner['cleanup']['observed_echild'] is True,
                'complete retained CLI custody controls did not finish in their owned process')
        controls = json.loads((evidence / 'CONTROLS.json').read_bytes())
        require(controls['loaded_ids'] == controls['started_ids'] == controls['stopped_ids']
                    == held.profile['original_ids']
                and controls['loaded'] == controls['tests_run'] == 21
                and not any(controls[key] for key in ('errors', 'failures', 'skipped',
                                                     'expected_failures', 'unexpected_successes')),
                'original CLI custody controls were omitted, skipped, or failed')
    held.verify()
    report.update(status='PASS', retained_controls=controls, owner=owner,
                  original_tests_executed_without_ast_selection=True)
    with (evidence / 'RESULT.json').open('xb') as stream:
        stream.write(canonical(report))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence', type=Path, required=True)
    arguments = parser.parse_args()
    print(json.dumps(run(arguments.evidence), sort_keys=True))
