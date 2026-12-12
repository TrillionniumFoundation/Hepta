"""Execute original CLI/source-map controls in explicit physical source domains.

All fourteen actual inputs stay captured. Existing whole-source inverses supply
historical support for unchanged original methods; every original ID must run.
These source tests grant no current product or native qualification.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import gzip
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from tests import hia_current_caller_input_profile as physical_custody
from tools import build_hia_safe_core_binder as binder
from tools import hia_audit_package_successor as splices
from tools import hia_cli_assembly_source_history as assembly
from tools import hia_native_package_cli_additional_successor as additional
from tools import hia_native_package_cli_history as reader
from tools import hia_native_package_source_history as history
from tools import hia_public_native_package_cli_comparison as comparison
from tools import hia_public_native_package_custody as public

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_native_package_cli_test_domains.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
SUPPORT_DOMAIN = 'EXPLICIT_ORIGINAL_CLI_SUPPORT_TEST_INPUTS'
PUBLIC_DOMAIN = 'EXPLICIT_ORIGINAL_PUBLIC_COMPARISON_TEST_INPUTS'
CALLER = 'tests/hia_current_caller_input_profile.py'
HISTORY = 'tests/fixtures/hia_native_final_component_package_history_v1.json.gz'
HISTORY_PIN = {'bytes': 3207486, 'sha256': 'e2f7ec41f8f72e5c33e3da5e52ff8d3572ca9b2b73fd34deff35d682a013a57c'}
ENGINE_PIN = {'bytes': 5844, 'sha256': 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10'}
ORIGINALS = {
    'tests.test_hia_native_package_cli_input_successor': (
        'PackageCliInputSuccessorTests', 11, SUPPORT_DOMAIN, 10798,
        '864dbdd5404b05b663f4644864032831ca3dfcab6fee4d9783a696a4f2722b7a'),
    'tests.test_hia_native_package_cli_additional_successor': (
        'AdditionalCliSourceTests', 4, SUPPORT_DOMAIN, 9374,
        '293ed63af9fda7e0d3bd76a6f84a299feac992bf18077c6c93571050fff6a05e'),
    'tests.test_hia_public_native_package_custody': (
        'PublicNativePackageCustodyTests', 6, PUBLIC_DOMAIN, 6426,
        '89a2042d5561f967dc573c6f3924aed519b796f33d5b1f9083d43d5e804aca50'),
    'tests.test_hia_native_package_cli_history': (
        'PackageCliSourceHistoryTests', 10, SUPPORT_DOMAIN, 14115,
        '4371024091d8cf09cb13c8083563a643bcdba17731cde93f83f9fab05246ce20'),
    'tests.test_hia_native_package_source_history': (
        'PackageSourceHistoryTests', 8, SUPPORT_DOMAIN, 11149,
        '5c94c5952f402353eb785265a3ea1164545cd21c21b512186a49ec90c9beacde'),
}
SELECTORS = tuple(ORIGINALS)
QUALIFICATION = {'physical_capture_rewritten': False,
                 'original_test_methods_rewritten': False,
                 'native_execution_qualified': False,
                 'current_product_execution_qualified': False,
                 'whole_native_delivery_qualified': False}
require = history.require


def pin(raw):
    require(type(raw) is bytes, 'CLI test domain requires complete immutable source bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from cases(item)
        else:
            yield item


def original_plan(module, raw):
    require(module in ORIGINALS, 'unregistered original CLI test module')
    class_name, count, _, size, digest = ORIGINALS[module]
    require(pin(raw) == {'bytes': size, 'sha256': digest},
            'complete original CLI test source changed: ' + module)
    classes = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)]
    require(len(classes) == 1 and classes[0].name == class_name,
            'complete original CLI class inventory changed')
    names = sorted(node.name for node in classes[0].body
                   if isinstance(node, ast.FunctionDef) and node.name.startswith('test_'))
    require(len(names) == len(set(names)) == count, 'original CLI method inventory changed')
    return tuple(module + '.' + class_name + '.' + name for name in names)


def python_sources(root):
    return tuple(sorted(path.relative_to(root).as_posix()
                        for package in ('hepta', 'tools', 'tests')
                        for path in (root / package).rglob('*.py')
                        if '__pycache__' not in path.parts))


class SourceFixture:
    """Own actual custody and an independent, named physical test tree."""
    def __init__(self, domain):
        require(domain in (SUPPORT_DOMAIN, PUBLIC_DOMAIN), 'unregistered CLI test input domain')
        self.domain = domain
        self.physical = physical_custody.Capture(ROOT)
        self.read = self.physical.read
        require(self.read(SELF) == EXECUTED_SOURCE, 'executing CLI test domain owner changed')
        require(pin(self.read(splices.SELF)) == ENGINE_PIN
                and self.read(splices.SELF) == splices.EXECUTED_SOURCE,
                'complete CLI test domain inverse engine changed')
        raw = self.read(reader.PROFILE)
        require(history.pin(raw) == reader.PROFILE_PIN, 'complete original CLI input profile changed')
        self.profile = json.loads(raw)
        self.inputs = {name: self.read(name) for name in self.profile['current_input_sources']}
        require(len(self.inputs) == 14 and len(self.profile['owner_files']) == 9,
                'complete original fourteen-input/nine-owner domain changed')
        source_map = self.read(history.PROFILE)
        require(history.pin(source_map) == history.PROFILE_PIN, 'complete original source map changed')
        self.python_names = python_sources(ROOT)
        names = set(self.python_names) | set(self.inputs) | {
            reader.PROFILE, history.PROFILE, additional.PROFILE, additional.PUBLIC_TYPED,
            additional.ORIGINAL_PROFILE, assembly.FIXTURE, assembly.DISCOVERY,
            public.COMPARISON_RELATION, public.WHEEL_FIXTURE, comparison.PROFILE,
        } | set(json.loads(source_map)['original_source_names']) | set(binder.PARTS.values()) | {
            binder.ADAPTER, binder.PACKER}
        self.names = tuple(sorted(names))
        actual = {name: self.read(name) for name in self.names}
        prepared = dict(actual)
        if domain == SUPPORT_DOMAIN:
            comparison_raw = self.read(comparison.PROFILE)
            require(history.pin(comparison_raw) == comparison.PROFILE_PIN,
                    'complete public CLI support relation changed')
            relation = json.loads(comparison_raw)['source_relations'][history.CONTROL]
            prepared[history.CONTROL] = history.original_source(actual[history.CONTROL], relation)
            require(history.pin(prepared[history.CONTROL]) == self.profile['current_input_sources'][history.CONTROL],
                    'original complete CLI control support differs')
            frozen = self.read(HISTORY)
            require(pin(frozen) == HISTORY_PIN, 'complete original public support history changed')
            relations = json.loads(gzip.decompress(frozen))['domains']['public']['relations']
            for name in (CALLER, assembly.SOURCE):
                component = actual[name]
                row = relations[name]
                require(row['path'] == name, 'public support relation path differs')
                if pin(component) != row['after']:
                    from tools import hia_current_generation_component_package as current_component
                    component = current_component.retained_component_source(ROOT, name, component, self.read)
                prepared[name] = splices.project(component, row, reverse=True)
                require(splices.project(prepared[name], row, reverse=False) == component,
                        'complete public support forward replay differs: ' + name)
            require(pin(prepared[CALLER]) == assembly.NATIVE_CAPTURE_PIN,
                    'original assembly custody reader differs')
            changed = (CALLER, assembly.SOURCE, history.CONTROL)
        else:
            source_capture = reader._Capture(ROOT)
            selected, _, engine = additional._load(source_capture)
            prepared[additional.ORIGINAL] = additional.original_source(
                additional.ORIGINAL, actual[additional.ORIGINAL], selected, engine)
            source_capture.verify()
            for path, (data, _) in source_capture.files.items():
                require(self.read(path.relative_to(ROOT).as_posix()) == data,
                        'public legacy inverse dependency differs from physical capture')
            require(public.pin(prepared[additional.ORIGINAL]) == public.LEGACY_PIN,
                    'complete original public comparison source differs')
            changed = (additional.ORIGINAL,)
        require({name for name in prepared if prepared[name] != actual[name]} == set(changed),
                'CLI fixture changed an undeclared complete source')
        for name in self.profile['owner_files'] + [reader.PREFLIGHT]:
            require(prepared[name] == self.inputs[name], 'CLI fixture changed a current owner or preflight')
        self.changes = {name: {'actual': pin(actual[name]), 'historical': pin(prepared[name])}
                        for name in changed}
        self.actual, self.prepared = actual, prepared
        self._prepared = dict(prepared)
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-declared-cli-source-domain-')
        self.root = Path(self.temporary.name) / 'source'
        self.root.mkdir(mode=0o700)
        self.closed = False
        try:
            for name, data in prepared.items():
                destination = self.root / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(data)
                destination.chmod(self.physical.rows[name][1][2] & 0o777)
            self.materialized = physical_custody.Capture(self.root)
            for name, data in prepared.items():
                require(self.materialized.read(name) == data, 'complete CLI fixture publication differs')
                require(self.materialized.rows[name][1][:2] != self.physical.rows[name][1][:2],
                        'CLI fixture must own independent physical source inodes')
            self.verify()
        except BaseException:
            self.temporary.cleanup()
            self.closed = True
            raise

    def verify(self):
        require(not self.closed and python_sources(ROOT) == self.python_names
                and python_sources(self.root) == self.python_names and self.prepared == self._prepared,
                'CLI test domain inventory or prepared source map changed')
        self.physical.verify()
        self.materialized.verify()
        require(all(self.materialized.rows[name][0] == raw for name, raw in self.prepared.items()),
                'complete historical CLI fixture source changed')

    def observation(self):
        self.verify()
        return {'schema': 'hepta.hia.explicit-cli-source-test-domain.v1',
                'input_domain': self.domain, 'actual_input_count': len(self.inputs),
                'actual_input_sources': {name: history.pin(raw) for name, raw in self.inputs.items()},
                'current_owner_count': len(self.profile['owner_files']),
                'complete_source_relations': self.changes,
                'physical_source_count': len(self.physical.rows),
                'fixture_source_count': len(self.prepared),
                'terminal_physical_readback_identical': True, **QUALIFICATION}

    def close(self):
        if not self.closed:
            self.closed = True
            self.temporary.cleanup()


CHILD = r'''
import importlib,json,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]).resolve(strict=True)
plan_path=Path(sys.argv[2])
result_path=Path(sys.argv[3])
specification=json.loads(plan_path.read_bytes())
sys.path.insert(0,str(root))
unittest.TestCase.maxDiff=None
loader=unittest.TestLoader()
suite=unittest.TestSuite()
def cases(group):
    for item in group:
        if isinstance(item,unittest.TestSuite):yield from cases(item)
        else:yield item
for name in specification['modules']:
    module=importlib.import_module(name)
    path=root/(name.replace('.','/')+'.py')
    assert Path(module.__file__).resolve()==path
    selected=loader.loadTestsFromModule(module)
    assert not loader.errors
    for case in cases(selected):
        method=getattr(case,case._testMethodName)
        assert method.__code__.co_filename==str(path)
    suite.addTests(selected)
planned=[case.id() for case in cases(suite)]
assert planned==specification['test_ids'] and len(planned)==len(set(planned))
class Recorded(unittest.TextTestResult):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.started=[]
    def startTest(self,test):
        self.started.append(test.id());super().startTest(test)
result=unittest.TextTestRunner(verbosity=2,resultclass=Recorded).run(suite)
failed={case.id():text for case,text in result.failures}
errors={case.id():text for case,text in result.errors}
skipped={case.id():reason for case,reason in result.skipped}
expected={case.id():text for case,text in result.expectedFailures}
unexpected=[case.id() for case in result.unexpectedSuccesses]
for collection,target in ((result.failures,failed),(result.errors,errors)):
    for case,text in collection:
        if case.id() not in planned:
            parent=getattr(case,'test_case',None)
            assert parent is not None and parent.id() in planned
            target[parent.id()]=target.get(parent.id(),'')+'\n'+case.id()+'\n'+text
outcomes=[]
for identity in planned:
    status,detail=('failure',failed[identity]) if identity in failed else \
        ('error',errors[identity]) if identity in errors else \
        ('skipped',skipped[identity]) if identity in skipped else \
        ('expected_failure',expected[identity]) if identity in expected else \
        ('unexpected_success','') if identity in unexpected else ('success','')
    outcomes.append({'id':identity,'status':status,'detail':detail})
complete=result.testsRun==len(planned) and result.started==planned
passed=complete and result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
result_path.write_text(json.dumps({'test_ids':planned,'started':result.started,'tests_run':result.testsRun,
 'outcomes':outcomes,'passed':passed,'complete':complete},sort_keys=True)+'\n')
raise SystemExit(0 if passed else 1)
'''


def execute_original_modules(modules, expected):
    require(type(modules) is tuple and modules and all(name in ORIGINALS for name in modules),
            'complete registered original CLI selectors required')
    domains = {ORIGINALS[name][2] for name in modules}
    require(len(domains) == 1, 'one explicit complete CLI source domain is required')
    fixture = SourceFixture(domains.pop())
    try:
        plan = tuple(identity for name in modules for identity in original_plan(
            name, fixture.actual[name.replace('.', '/') + '.py']))
        require(plan == tuple(expected), 'CLI source domain changed original methods, IDs or ordering')
        plan_path = fixture.root.parent / 'plan.json'
        result_path = fixture.root.parent / 'result.json'
        plan_path.write_text(json.dumps({'modules': modules, 'test_ids': plan}, sort_keys=True) + '\n')
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith(('HEPTA_HIA_', 'HIA_', 'PYTHON'))}
        run = subprocess.run([sys.executable, '-I', '-B', '-c', CHILD,
                              str(fixture.root), str(plan_path), str(result_path)],
                             cwd=fixture.root, env=environment, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, timeout=180)
        fixture.verify()
        require(result_path.is_file(), 'original CLI source test child has no terminal result:\n'
                + run.stderr.decode(errors='replace'))
        result = json.loads(result_path.read_bytes())
        require(result['test_ids'] == result['started'] == list(plan)
                and result['tests_run'] == len(plan) and result['complete'] is True
                and [row['id'] for row in result['outcomes']] == list(plan)
                and all(set(row) == {'id', 'status', 'detail'} for row in result['outcomes'])
                and result['passed'] == all(row['status'] == 'success' for row in result['outcomes'])
                and run.returncode == (0 if result['passed'] else 1),
                'original CLI source child did not preserve its complete control plan')
        return {**fixture.observation(), 'modules': list(modules), **result,
                'original_stdout': run.stdout.decode(errors='replace'),
                'original_stderr': run.stderr.decode(errors='replace')}
    finally:
        try:
            fixture.verify()
        finally:
            fixture.close()


class OriginalCliSourceDomainSuite(unittest.TestSuite):
    def __init__(self, suite, modules):
        super().__init__(suite)
        self.modules, self.observation = tuple(modules), None
        actual = tuple(case.id() for case in cases(self))
        expected = tuple(identity for name in self.modules for identity in original_plan(
            name, (ROOT / (name.replace('.', '/') + '.py')).read_bytes()))
        require(actual == expected, 'CLI source domain wrapper changed original test identities')

    def run(self, result, debug=False):
        require(not debug, 'CLI source-domain debug execution must retain its explicit child result')
        original = tuple(cases(self))
        if result.shouldStop:
            return result
        try:
            self.observation = execute_original_modules(self.modules, tuple(test.id() for test in original))
            outcomes = self.observation['outcomes']
        except BaseException:
            failure = sys.exc_info()
            for test in original:
                result.startTest(test)
                result.addError(test, failure)
                result.stopTest(test)
            return result
        for test, row in zip(original, outcomes, strict=True):
            result.startTest(test)
            status = row['status']
            if status == 'success':
                result.addSuccess(test)
            elif status == 'skipped':
                result.addSkip(test, row['detail'])
            elif status == 'unexpected_success':
                result.addUnexpectedSuccess(test)
            else:
                error = AssertionError(row['detail'])
                captured = (AssertionError, error, None)
                action = (result.addFailure if status == 'failure' else
                          result.addExpectedFailure if status == 'expected_failure' else result.addError)
                action(test, captured)
            result.stopTest(test)
        return result


def select_original_cli_controls():
    """Keep all 39 original IDs in order across two explicit source domains."""
    from tools.run_hia_unittest_gate import load_declared_suite
    result = unittest.TestSuite()
    for modules in (SELECTORS[:2], SELECTORS[2:3], SELECTORS[3:]):
        suite, _ = load_declared_suite(modules)
        result.addTest(OriginalCliSourceDomainSuite(suite, modules))
    require(result.countTestCases() == 39, 'complete original CLI/source-map domain count changed')
    return result


def wrap_original_cli_history(suite):
    """Keep all 77 IDs and name both complete CLI/source-map input domains.

    The source-map control intentionally invokes its inner historical suite
    directly, so it needs the same historical support as the CLI controls.
    Every method in both original classes runs from its unchanged physical file.
    """
    modules = ('tests.test_hia_native_package_source_history',
               'tests.test_hia_native_package_cli_history')
    expected = {original_plan(module, (ROOT / (module.replace('.', '/') + '.py')).read_bytes()): module
                for module in modules}
    before = tuple(test.id() for test in cases(suite))
    selected = []

    def visit(group):
        for index, item in enumerate(group):
            if isinstance(item, unittest.TestSuite):
                ids = tuple(test.id() for test in cases(item))
                if ids in expected:
                    wrapped = OriginalCliSourceDomainSuite(item, (expected[ids],))
                    group._tests[index] = wrapped
                    selected.append(wrapped)
                else:
                    visit(item)

    visit(suite)
    require(tuple(item.modules[0] for item in selected) == modules
            and tuple(test.id() for test in cases(suite)) == before,
            'CLI test domain changed the complete original package plan')
    return tuple(selected)
