"""Run current source admission and unchanged retained caller controls separately.

The current 132-method inventory is observed from actual current files.  The
117 controls with closed older inputs run in a separately materialized source
tree, while the remaining 66 controls run against the current tree.  No test
assertion, original fixture, runtime deadline, or native qualification changes.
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
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))

from tools import hia_current_encoder_caller_v3 as current
from tools import hia_native_final_component_package as package
from tools import hia_native_final_consumer_successor as lineage
from tools import hia_audit_package_successor as splices

SELF = 'tools/hia_current_caller_source_gate_v2.py'
AUTHOR = 'tools/generate_hia_current_caller_source_gate_v2.py'
TEST = 'tests/test_hia_current_caller_source_gate_v2.py'
DOCUMENT = 'docs/HIA_CURRENT_CALLER_SOURCE_GATE_V2.md'
PROFILE = 'tests/fixtures/hia_current_caller_source_gate_v2.json'
HISTORY = 'tests/fixtures/hia_current_caller_retained_sources_v2.json.gz'
PROFILE_PIN = {'bytes': 62914, 'sha256': '02f373bfa4fdf6157c11d300b6a4f0be0e927a045f2a237c50055be56c804c92'}
HISTORICAL_HEAD = '470e136d4d348bc0a217f44fe81cf6f624f4e904'
HISTORICAL_TREE = '32483d592abf011e15d281f01991d4ef149809c0'
ORIGINAL_PLAN = 'tests/fixtures/hia_current_encoder_caller_v1.json'
ORIGINAL_PLAN_PIN = {'bytes': 60595, 'sha256': 'dcf6972bf1ccd53b3dc72d7ad40565a9cc196603b023743535dacf8dd9a7c8fe'}
SCHEMA = 'hepta.hia.current-and-retained-caller-source-gate.v2'
QUALIFICATION = dict(current.QUALIFICATION)
PENDING = {'schema': SCHEMA, 'status': 'PENDING_CURRENT_SOURCE_FREEZE',
           'qualification': QUALIFICATION}
EXECUTED_SOURCE = Path(__file__).read_bytes()
SUPPORT = (AUTHOR, TEST, DOCUMENT)
READERS = (current, current.encoder, package, package.custody, lineage, splices)
CURRENT_PREFIXES = (
    'tests.test_hia_agent_installed_resources.',
    'tests.test_hia_cold_',
    'tests.test_hia_worker_prepare_component.',
    'tests.test_hia_current_caller_physical_inventory.',
    'tests.test_hia_current_caller_input_profile.',
    'tests.test_hia_native_distribution_trace.',
)
RETAINED_PROFILE_METHODS = (
    'test_all_original_resource_and_solver_method_bodies_remain_exact',
    'test_current_contract_and_store_keep_physical_bytes_and_both_old_endpoints',
    'test_original_solver_data_restores_on_success_and_error_with_actual_capture_preserved',
)
require, pin, canonical = current.require, current.pin, current.canonical


def reader_template(raw):
    result, count = re.subn(rb'(?m)^PROFILE_PIN = [^\n]+$', b'PROFILE_PIN = None', raw)
    require(count == 1, 'one complete dual-domain source profile binding required')
    return result


def partition(original_ids):
    retained_methods = {
        'tests.test_hia_current_caller_input_profile.CurrentCallerInputProfileTests.' + name
        for name in RETAINED_PROFILE_METHODS}
    retained = [name for name in original_ids
                if not name.startswith(CURRENT_PREFIXES) or name in retained_methods]
    actual = [name for name in original_ids if name not in set(retained)]
    require(len(original_ids) == len(set(original_ids)) == 183
            and len(retained) == 117 and len(actual) == 66
            and not set(retained).intersection(actual)
            and set(retained) | set(actual) == set(original_ids),
            'original complete caller plan or source-domain partition differs')
    return {'retained': retained, 'current': actual}


def method_source(raw, identity):
    module, owner, method = identity.rsplit('.', 2)
    classes = [node for node in ast.parse(raw).body
               if isinstance(node, ast.ClassDef) and node.name == owner]
    require(len(classes) == 1, 'one complete original test class required: ' + identity)
    methods = [node for node in classes[0].body
               if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == method]
    require(len(methods) == 1, 'one complete original test method required: ' + identity)
    node = methods[0]
    first = min([node.lineno] + [item.lineno for item in node.decorator_list]) - 1
    return b''.join(raw.splitlines(keepends=True)[first:node.end_lineno])


def project_source(name, raw, row):
    require(type(row) is dict and row.get('path') == name,
            'retained caller relation selected another complete source')
    previous = splices.project(raw, row, reverse=True)
    require(splices.project(previous, row, reverse=False) == raw,
            'retained caller source forward replay differs: ' + name)
    return previous


class RetainedSources:
    """Own actual files and derive a separate, fixed 470e136 comparison tree."""

    def __init__(self, root=ROOT):
        self.root = Path(root).absolute()
        require(self.root == ROOT and self.root == self.root.resolve(strict=True),
                'caller comparison must retain its actual executing source root')
        self.capture = package.Capture(self.root)
        require(self.capture.take(SELF) == EXECUTED_SOURCE,
                'executing complete dual-domain reader differs')
        current.encoder.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        raw = self.capture.take(PROFILE)
        require(PROFILE_PIN is not None and pin(raw) == PROFILE_PIN,
                'complete dual-domain caller source profile differs')
        value = json.loads(raw, object_pairs_hook=current.encoder.unique)
        require(canonical(value) == raw and set(value) == {
            'schema', 'scope', 'reader_template', 'source_base', 'historical_source',
            'original_plan', 'partitions', 'unchanged_methods', 'support', 'readers', 'history',
            'qualification'}, 'dual-domain caller profile fields differ')
        require(value['schema'] == SCHEMA and value['scope'] == 'SOURCE_COMPARISON_ONLY'
                and value['reader_template'] == pin(reader_template(EXECUTED_SOURCE))
                and value['historical_source'] == {'head': HISTORICAL_HEAD, 'tree': HISTORICAL_TREE}
                and value['qualification'] == QUALIFICATION and set(value['support']) == set(SUPPORT),
                'dual-domain caller source scope or qualification differs')
        for name, expected in value['support'].items():
            require(pin(self.capture.take(name)) == expected,
                    'complete dual-domain caller support differs: ' + name)
        reader_names = {Path(module.__file__).resolve().relative_to(self.root).as_posix()
                        for module in READERS}
        require(set(value['readers']) == reader_names,
                'complete dual-domain source reader membership differs')
        for module in READERS:
            name = Path(module.__file__).resolve().relative_to(self.root).as_posix()
            raw_reader = self.capture.take(name)
            require(pin(raw_reader) == value['readers'][name],
                    'complete dual-domain source reader differs: ' + name)
            current.encoder.loaded_functions(module, raw_reader)
        original_raw = self.capture.take(ORIGINAL_PLAN)
        require(pin(original_raw) == ORIGINAL_PLAN_PIN
                and value['original_plan'] == {'path': ORIGINAL_PLAN, **ORIGINAL_PLAN_PIN},
                'original complete caller plan changed')
        original = json.loads(original_raw)
        require(value['partitions'] == partition(original['test_ids']),
                'complete original controls were omitted, duplicated, or relabelled')
        packed = self.capture.take(HISTORY)
        require(pin(packed) == value['history']['compressed'],
                'complete retained caller source archive differs')
        payload = package._inflate(packed, value['history']['raw'])
        history = json.loads(payload, object_pairs_hook=current.encoder.unique)
        require(canonical(history) == payload and set(history) == {
            'schema', 'source_base_git', 'historical_git', 'names', 'current',
            'retained', 'relations', 'absent'} and history['schema'] == SCHEMA + '.history',
            'complete retained caller archive is not its declared canonical domain')
        self.base = lineage.checked_git_index(history['source_base_git'])
        self.historical = lineage.checked_git_index(history['historical_git'])
        require({key: history['source_base_git'][key] for key in ('head', 'tree')}
                == value['source_base']
                and {key: history['historical_git'][key] for key in ('head', 'tree')}
                == value['historical_source'], 'complete caller Git source endpoints differ')
        names = history['names']
        require(type(names) is list and names == sorted(set(names))
                and set(names) <= set(self.historical)
                and set(history['retained']) == set(names)
                and set(history['current']) | set(history['absent']) == set(names)
                and not set(history['current']).intersection(history['absent'])
                and set(history['relations']) <= set(history['current']),
                'complete retained caller input membership differs')
        self.profile, self.history, self.original = value, history, original
        self._profile = canonical(value)
        self._history = canonical(history)
        self._original = canonical(original)
        self.sources = {}
        for name in names:
            lineage.relative(name)
            expected = history['retained'][name]
            entry = self.historical[name]
            require(expected['mode'] == int(entry['mode'], 8) & 0o777,
                    'retained caller Git mode differs: ' + name)
            if name in history['absent']:
                require(name not in self.base and not os.path.lexists(self.root / name),
                        'retired caller comparison input became physical: ' + name)
                raw = base64.b64decode(history['absent'][name]['base64'], validate=True)
                require(pin(raw) == history['absent'][name]['pin'],
                        'complete retired caller comparison buffer differs: ' + name)
            else:
                raw = self.capture.take(name)
                physical = history['current'][name]
                require(pin(raw) == {key: physical[key] for key in ('bytes', 'sha256')}
                        and stat.S_IMODE(self.capture.files[self.root / name][1][2]) == physical['mode']
                        and lineage.git_hash('blob', raw) == self.base[name]['blob'],
                        'complete current caller comparison input differs: ' + name)
                row = history['relations'].get(name)
                if row is not None:
                    raw = project_source(name, raw, row)
            require(pin(raw) == {key: expected[key] for key in ('bytes', 'sha256')}
                    and lineage.git_hash('blob', raw) == entry['blob'],
                    'complete retained caller source differs from its Git endpoint: ' + name)
            self.sources[name] = (raw, expected['mode'])
        declared = lineage.literal_inventory(self.sources['tools/hia_selfhost_contract.py'][0],
                                             'SOURCE_FILES')
        packaged = package.manifest_names(self.sources['MANIFEST.in'][0])
        require(set(declared) | set(packaged) <= set(names)
                and all(identity.rsplit('.', 2)[0].replace('.', '/') + '.py' in self.sources
                        for identity in value['partitions']['retained']),
                'retained caller source tree omitted a complete original inventory')
        require(set(value['unchanged_methods']) == set(value['partitions']['retained']),
                'complete unchanged original method proof differs')
        for identity, expected in value['unchanged_methods'].items():
            name = identity.rsplit('.', 2)[0].replace('.', '/') + '.py'
            actual = method_source(self.capture.take(name), identity)
            retained = method_source(self.sources[name][0], identity)
            require(actual == retained and pin(actual) == expected,
                    'original retained test assertion changed: ' + identity)
        self._sources = dict(self.sources)
        self._files = dict(self.capture.files)
        self._parents = dict(self.capture.parents)
        self._owner = (self.root, self.capture, self.capture.files, self.capture.parents,
                       self.sources, self.base, self.historical)
        self.verify()

    def verify(self):
        require((self.root, self.capture, self.capture.files, self.capture.parents,
                 self.sources, self.base, self.historical) == self._owner
                and all(now is saved for now, saved in zip(
                    (self.capture, self.capture.files, self.capture.parents, self.sources,
                     self.base, self.historical), self._owner[1:], strict=True))
                and self.sources == self._sources
                and self.capture.files == self._files and self.capture.parents == self._parents
                and canonical(self.profile) == self._profile
                and canonical(self.history) == self._history
                and canonical(self.original) == self._original,
                'retained caller physical custody, named inputs, or review changed')
        require(self.capture.take(SELF) == EXECUTED_SOURCE
                and pin(self.capture.take(PROFILE)) == PROFILE_PIN,
                'dual-domain source reader or fixed profile changed at terminal')
        for name in self.history['absent']:
            require(not os.path.lexists(self.root / name),
                    'retired caller source reappeared during comparison: ' + name)
        current.encoder.loaded_functions(sys.modules[__name__], EXECUTED_SOURCE)
        for module in READERS:
            name = Path(module.__file__).resolve().relative_to(self.root).as_posix()
            raw = self.capture.take(name)
            require(pin(raw) == self.profile['readers'][name],
                    'complete dual-domain source reader changed at terminal: ' + name)
            current.encoder.loaded_functions(module, raw)
        self.capture.verify()

    @contextmanager
    def materialize(self, directory=None):
        self.verify()
        with tempfile.TemporaryDirectory(prefix='hia-retained-caller-controls-', dir=directory) as temporary:
            root = Path(temporary) / 'retained-source'
            root.mkdir(mode=0o700)
            for name, (raw, mode) in self.sources.items():
                target = root / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                with target.open('xb') as stream:
                    stream.write(raw)
                target.chmod(mode)
            observed = package.Capture(root)
            for name, (raw, mode) in self.sources.items():
                require(observed.take(name) == raw
                        and stat.S_IMODE(observed.files[root / name][1][2]) == mode,
                        'retained source materialization differs: ' + name)
            try:
                yield root
            finally:
                found = {path.relative_to(root).as_posix() for path in root.rglob('*')
                         if path.is_file() or path.is_symlink()}
                require(found == set(self.sources),
                        'retained source materialization changed its complete file set')
                observed.verify()
                self.verify()

    def report(self):
        self.verify()
        return {'scope': 'EXPLICIT_RETAINED_SOURCE_COMPARISON',
                'historical_source': dict(self.profile['historical_source']),
                'complete_historical_inputs': len(self.sources),
                'complete_current_inputs': len(self.history['current']),
                'complete_source_relations': len(self.history['relations']),
                'absent_historical_inputs': len(self.history['absent']),
                'unchanged_original_methods': len(self.profile['unchanged_methods']),
                'inverse_and_forward_replay_verified': True,
                'original_reader_files_executed_only_in_historical_tree': True,
                'qualification': dict(QUALIFICATION)}


def result_record(result, planned, observed):
    return {'planned_ids': list(planned), 'executed_ids': list(observed),
            'planned': len(planned), 'executed': result.testsRun,
            'errors': [(case.id(), detail) for case, detail in result.errors],
            'failures': [(case.id(), detail) for case, detail in result.failures],
            'skipped': [(case.id(), detail) for case, detail in result.skipped],
            'expected_failures': len(result.expectedFailures),
            'unexpected_successes': len(result.unexpectedSuccesses)}


def result_passed(record):
    return (record['planned_ids'] == record['executed_ids']
            and record['executed'] == record['planned']
            and not any(record[key] for key in ('errors', 'failures', 'skipped',
                                                'expected_failures', 'unexpected_successes')))


def run_current_controls(identities):
    from tools.run_hia_unittest_gate import load_declared_suite
    suite, actual = load_declared_suite(identities)
    require(list(actual) == list(identities), 'complete current control loader differs')
    observed = []
    class ObservedResult(unittest.TextTestResult):
        def startTest(self, test):
            observed.append(test.id())
            super().startTest(test)
    result = unittest.TextTestRunner(verbosity=2, resultclass=ObservedResult).run(suite)
    return result_record(result, identities, observed)


CHILD = r'''
import importlib.machinery, importlib.util, json, sys, unittest
from pathlib import Path
root, receipt = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
ids = json.loads(sys.stdin.read())
sys.path[:] = [str(root)] + [value for value in sys.path if value and value != str(root)]
spec = importlib.machinery.ModuleSpec('tools', None, is_package=True)
spec.submodule_search_locations = [str(root / 'tools')]
sys.modules['tools'] = importlib.util.module_from_spec(spec)
from tools.run_hia_unittest_gate import load_declared_suite
suite, actual = load_declared_suite(ids)
if list(actual) != ids or suite.countTestCases() != len(ids):
    raise ValueError('complete historical control loader differs')
observed = []
class ObservedResult(unittest.TextTestResult):
    def startTest(self, test):
        observed.append(test.id())
        super().startTest(test)
result = unittest.TextTestRunner(verbosity=2, resultclass=ObservedResult).run(suite)
for name, module in tuple(sys.modules.items()):
    if name.split('.', 1)[0] not in ('tools', 'tests', 'hepta'):
        continue
    origin = getattr(module, '__file__', None)
    if origin is None and tuple(getattr(module, '__path__', ())) != (str(root.joinpath(*name.split('.'))),):
        raise ValueError('retained caller namespace escaped its explicit source tree: ' + name)
    if origin is not None and not Path(origin).resolve().is_relative_to(root):
        raise ValueError('retained caller import escaped its explicit source tree: ' + name)
record = {'planned_ids': ids, 'executed_ids': observed, 'planned': len(ids),
    'executed': result.testsRun,
    'errors': [(case.id(), detail) for case, detail in result.errors],
    'failures': [(case.id(), detail) for case, detail in result.failures],
    'skipped': [(case.id(), detail) for case, detail in result.skipped],
    'expected_failures': len(result.expectedFailures),
    'unexpected_successes': len(result.unexpectedSuccesses)}
receipt.write_text(json.dumps(record, sort_keys=True, separators=(',', ':')) + '\n')
raise SystemExit(0 if result.wasSuccessful() and observed == ids and result.testsRun == len(ids)
                 and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses) else 1)
'''


def run_retained_controls(sources, *, temporary_directory=None):
    identities = sources.profile['partitions']['retained']
    with tempfile.TemporaryDirectory(prefix='hia-caller-receipt-', dir=temporary_directory) as temporary:
        receipt = Path(temporary) / 'controls.json'
        with sources.materialize(temporary_directory) as historical:
            environment = {key: value for key, value in os.environ.items()
                           if key not in ('PYTHONPATH', 'PYTHONHOME')}
            environment['PYTHONDONTWRITEBYTECODE'] = '1'
            process = subprocess.run(
                [sys.executable, '-B', '-I', '-c', CHILD, str(historical), str(receipt)],
                input=json.dumps(identities), text=True, cwd=historical,
                env=environment, timeout=480, check=False)
            require(receipt.is_file(), 'retained caller controls produced no complete receipt')
            record = json.loads(receipt.read_bytes(), object_pairs_hook=current.encoder.unique)
            require(record['planned_ids'] == identities,
                    'retained caller result changed the original declared plan')
            require(process.returncode == (0 if result_passed(record) else 1),
                    'retained caller terminal status differs from its complete receipt')
            return record


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-profile', choices=tuple(current.SOURCE_PROFILES), default=None)
    parser.add_argument('--report', type=Path)
    parser.add_argument('--temporary-directory', type=Path)
    parser.add_argument('selectors', nargs='*')
    args = parser.parse_args(argv)
    report = {'schema': SCHEMA + '.report', 'status': 'HOLD',
              'qualification': dict(QUALIFICATION)}
    passed = False
    try:
        sources = RetainedSources()
        with current.current_scope(source_profile=args.source_profile) as domain:
            _suite, identities = current.load_original_suite(domain, args.selectors or None)
            require(list(identities) == sources.original['test_ids'],
                    'current and retained controls selected different original plans')
            report['original_source_test_ids'] = list(identities)
            report['current_132_source_admission'] = current.current_caller_admission(domain)
            report['current_source_contract'] = domain.current_contract()
            if hasattr(domain, 'registration'):
                domain.registration.verify()
                report['current_registration_comparison'] = domain.registration.report
            require(domain.registered, 'original current caller support is not registered')
            report['current_source_controls'] = run_current_controls(
                sources.profile['partitions']['current'])
            domain.verify()
        report['retained_source_relation'] = sources.report()
        report['retained_source_controls'] = run_retained_controls(
            sources, temporary_directory=args.temporary_directory)
        sources.verify()
        report['original_controls_executed'] = sum(report[key]['executed'] for key in
            ('current_source_controls', 'retained_source_controls'))
        passed = (report['original_controls_executed'] == 183
                  and result_passed(report['current_source_controls'])
                  and result_passed(report['retained_source_controls']))
    except (ValueError, OSError, ImportError, subprocess.TimeoutExpired) as error:
        report['refusal'] = str(error)
        print(str(error), file=sys.stderr)
    report['status'] = 'CURRENT_AND_RETAINED_SOURCE_CONTROLS_PASS' if passed else 'HOLD'
    if args.report:
        args.report.write_bytes(canonical(report))
    print(json.dumps({'status': report['status'], 'qualification': QUALIFICATION}, sort_keys=True))
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
