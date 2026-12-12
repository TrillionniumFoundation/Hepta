"""Run original package controls in explicitly named current/historical domains.

The single retained 22/1912/1911 manifest control uses a complete public Git
checkout and its real contract validator. Current admission is a separate,
mandatory check; this hosted supervisor never grants native qualification.
"""
from __future__ import annotations

import argparse
import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ''):
    sys.path.insert(0, str(ROOT))
SELF = 'tools/qualify_hia_native_package_test_domains.py'
CONTROL = 'tests/test_hia_native_package_development.py'
HISTORICAL_COMMIT = 'c648a02f8adef36b10885fed5fa58a74378183c2'
HISTORICAL_TREE = '5d6230170dae059bab6ca28c4fd08a8451de4a42'
HISTORICAL_CONTROL = (18967, 'c07bf76544059b08f3af0b4451caec60e7bf2b8fd9f6253496c9c842ebd71d63')
HISTORICAL_CONTRACT = (374601, 'a05c6df99378c44a1d28cd2601f2a4bc0eb4e824cbbcd34ee125a7473ec6e849')
ORIGINAL_CLASS = (14910, '32571db75e8a37bc1f17add1eff132d1191c26a344a3e7aebd530430b305b5cc')
TARGET = ('tests.test_hia_native_package_development.DevelopmentPackageCustodyTests.'
          'test_current_complete_manifest_is_classified_without_expanding_native_authority')
ORIGINAL_SELECTORS = (
    'tests.test_hia_native_package_custody',
    'tests.test_hia_native_package_imports',
    'tests.test_hia_native_package_source_history',
    'tests.test_hia_native_package_development',
    'tests.test_hia_native_package_cli_history',
)
SCHEMA = 'hepta.hia.native-package-explicit-test-domains.v1'
QUALIFICATION = {'native_execution_qualified': False, 'cold_qualified': False,
                 'whole_native_delivery_qualified': False}


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return len(raw), sha256(raw).hexdigest()


def original_class(raw):
    nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.ClassDef)
             and node.name == 'DevelopmentPackageCustodyTests']
    require(len(nodes) == 1, 'one complete original development control class required')
    node = nodes[0]
    return b''.join(raw.splitlines(keepends=True)[node.lineno - 1:node.end_lineno])


def check_current_class():
    from tools import hia_native_package_development_successor as comparison
    selected = comparison.Comparison(ROOT)
    raw = selected.physical[CONTROL]
    require(pin(original_class(raw)) == ORIGINAL_CLASS,
            'current original development assertions differ from the complete public class')
    selected.verify()
    return selected


def git(root, *args):
    return subprocess.check_output(['/usr/bin/git', '--no-replace-objects', '-C', str(root), *args],
        env={**os.environ, 'GIT_NO_LAZY_FETCH': '1', 'GIT_OPTIONAL_LOCKS': '0'}, timeout=60)


class HistoricalCheckout:
    """Capture every tracked regular file of the exact public historical tree."""
    def __init__(self, root):
        self.root = Path(root).absolute()
        require(self.root == self.root.resolve(strict=True) and self.root != ROOT,
                'historical package requires its own physical checkout')
        require(git(self.root, 'rev-parse', 'HEAD').decode().strip() == HISTORICAL_COMMIT
                and git(self.root, 'rev-parse', 'HEAD^{tree}').decode().strip() == HISTORICAL_TREE,
                'historical package source commit or complete tree differs')
        self.tree = git(self.root, 'ls-tree', '-r', '-z', 'HEAD')
        self.files, self.parents = {}, {}
        for entry in self.tree.split(b'\0'):
            if not entry:
                continue
            fields, name = entry.split(b'\t', 1)
            mode, kind, oid = fields.split()
            name = name.decode('utf-8')
            require(kind == b'blob' and mode in (b'100644', b'100755')
                    and name and not name.startswith('/')
                    and all(part not in ('', '.', '..') for part in name.split('/')),
                    'historical package contains a nonregular or noncanonical source')
            raw, identity = self.read(name)
            require(stat.S_IMODE(identity[2]) == int(mode[-3:], 8)
                    and sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest().encode() == oid,
                    'historical package file differs from its complete public Git object: ' + name)
            self.files[name] = raw, identity
        require(len(self.files) == 9717 and pin(self.files[CONTROL][0]) == HISTORICAL_CONTROL
                and pin(original_class(self.files[CONTROL][0])) == ORIGINAL_CLASS
                and pin(self.files['docs/HIA_SELFHOST_CORE_SUPPORT.json'][0]) == HISTORICAL_CONTRACT,
                'historical package complete original controls or contract differ')
        self.verify()

    def read(self, name):
        path = self.root / name
        for parent in (path.parent, *path.parent.parents):
            if not parent.is_relative_to(self.root):
                break
            info = parent.lstat()
            value = info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid
            require(stat.S_ISDIR(info.st_mode) and self.parents.setdefault(parent, value) == value,
                    'historical package physical parent differs')
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        with os.fdopen(descriptor, 'rb') as source:
            before = os.fstat(source.fileno())
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1,
                    'historical package source must be a single regular file')
            raw = source.read()
            after = os.fstat(source.fileno())
        signature = lambda value: (value.st_dev, value.st_ino, value.st_mode, value.st_uid,
                                   value.st_gid, value.st_nlink, value.st_size,
                                   value.st_mtime_ns, value.st_ctime_ns)
        require(signature(before) == signature(after) == signature(path.lstat())
                and len(raw) == before.st_size, 'historical package source changed during its read')
        return raw, signature(before)

    def verify(self):
        require(git(self.root, 'rev-parse', 'HEAD').decode().strip() == HISTORICAL_COMMIT
                and git(self.root, 'ls-tree', '-r', '-z', 'HEAD') == self.tree
                and git(self.root, 'status', '--porcelain', '--untracked-files=all') == b'',
                'historical package checkout or physical inventory changed')
        for name, expected in self.files.items():
            require(self.read(name) == expected, 'historical package complete file changed: ' + name)


CHILD = r'''
import json,sys,unittest
from pathlib import Path
root=Path(sys.argv[1]).resolve(strict=True)
sys.path.insert(0,str(root))
from tools.build_hia_json_preflight import current_sources
from tools import build_hia_json_preflight as preflight
from tools import hia_native_package_custody as custody
from tests import test_hia_native_package_development as control
assert preflight.ROOT==root and Path(control.__file__).resolve()==root/sys.argv[3]
sources=current_sources()
native=json.loads((root/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())['paths']
cold=json.loads((root/'docs/HIA_COLD_NATIVE_SOURCE_FILES.json').read_bytes())['files']
assert len(sources)==len(native)==1912 and len(cold)==1911
assert len(custody.DEVELOPMENT_PACKAGE_SOURCES)==22
assert set(sources)==set(native)==set(cold)|{'docs/HIA_SELFHOST_CORE_SUPPORT.json'}
loader=unittest.TestLoader()
suite=loader.loadTestsFromName(sys.argv[2])
assert not loader.errors and suite.countTestCases()==1
result=unittest.TextTestRunner(verbosity=2).run(suite)
passed=result.testsRun==1 and result.wasSuccessful() and not (result.skipped or result.expectedFailures or result.unexpectedSuccesses)
print(json.dumps({'input_domain':'COMPLETE_PUBLIC_C648_PACKAGE_CHECKOUT',
 'current_sources_called_without_replacement':True,'native_source_count':len(sources),
 'cold_source_count':len(cold),'development_count':22,'tests_run':result.testsRun,'passed':passed,
 'native_execution_qualified':False,'cold_qualified':False,'whole_native_delivery_qualified':False}),flush=True)
raise SystemExit(0 if passed else 1)
'''


def run_historical_control(root):
    captured = HistoricalCheckout(root)
    result = subprocess.run([sys.executable, '-I', '-B', '-c', CHILD,
                             str(captured.root), TARGET, CONTROL],
                            cwd=captured.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env={**os.environ, 'PYTHONDONTWRITEBYTECODE': '1'}, timeout=180)
    captured.verify()
    require(result.returncode == 0, 'original historical manifest control failed:\n'
            + result.stderr.decode() + result.stdout.decode())
    value = json.loads(result.stdout)
    require(value == {'input_domain': 'COMPLETE_PUBLIC_C648_PACKAGE_CHECKOUT',
            'current_sources_called_without_replacement': True, 'native_source_count': 1912,
            'cold_source_count': 1911, 'development_count': 22, 'tests_run': 1, 'passed': True,
            **QUALIFICATION}, 'historical package control terminal differs')
    return {**value, 'historical_commit': HISTORICAL_COMMIT, 'historical_tree': HISTORICAL_TREE,
            'complete_tracked_file_count': len(captured.files),
            'complete_tracked_file_bytes': sum(len(raw) for raw, _ in captured.files.values()),
            'original_control_log': result.stderr.decode(), 'terminal_reread_identical': True}


class HistoricalManifestCase(unittest.TestCase):
    def __init__(self, root):
        super().__init__('runTest')
        self.root, self.observation = root, None

    def id(self):
        return TARGET

    def __str__(self):
        return TARGET + ' [complete public c648 historical package domain]'

    def runTest(self):
        self.observation = run_historical_control(self.root)


def select_original_controls(historical_root):
    from tools.run_hia_unittest_gate import load_declared_suite
    selected = check_current_class()
    suite, before = load_declared_suite(ORIGINAL_SELECTORS)
    require(len(before) == len(set(before)) == suite.countTestCases() == 77
            and before.count(TARGET) == 1, 'original complete seventy-seven package controls differ')
    replacement = HistoricalManifestCase(historical_root)
    replaced, after = [], []

    def visit(group):
        for index, item in enumerate(group):
            if isinstance(item, unittest.TestSuite):
                visit(item)
            else:
                if item.id() == TARGET:
                    group._tests[index] = replacement
                    replaced.append(item.id())
                after.append(group._tests[index].id())

    visit(suite)
    from tools.hia_native_package_cli_test_domains import wrap_original_cli_history
    suite.cli_source_domains = wrap_original_cli_history(suite)
    require(replaced == [TARGET] and tuple(after) == before and suite.countTestCases() == 77,
            'package domain selection changed original methods, IDs, ordering or count')
    selected.verify()
    return suite, replacement, selected


def current_contract_gate():
    from tools import build_hia_json_preflight as preflight
    from tools import hia_native_package_development_successor as comparison
    selected = check_current_class()
    require(preflight.ROOT == ROOT, 'current package contract reader selected another source root')
    # Keep this real invocation strict. A stale/missing native contract is a
    # failing current gate, including when all historical controls succeeded.
    sources = preflight.current_sources()
    observed = comparison.current_inventory_observation()
    require(observed['contract_status'] == 'SOURCE_CONTRACT_MATCHED_COLD_NOT_OBSERVED'
            and observed['development_count'] == 28
            and observed['native_source_count'] == len(sources) == 1878
            and observed['cold_source_count'] == 1877,
            'current package source/contract domain differs')
    selected.verify()
    return {'input_domain': 'ACTUAL_CURRENT_PACKAGE_CHECKOUT', 'current_contract_admitted': True,
            'current_sources_called_without_replacement': True, 'native_source_count': 1878,
            'cold_source_count': 1877, 'development_count': 28, **QUALIFICATION}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historical-root', type=Path)
    parser.add_argument('--mode', choices=('combined', 'original-controls', 'current-contract',
                                         'historical-control'), default='combined')
    args = parser.parse_args()
    if args.mode != 'current-contract' and args.historical_root is None:
        parser.error('--historical-root is required for the declared historical control')
    record = {'schema': SCHEMA, 'mode': args.mode, **QUALIFICATION}
    if args.mode == 'historical-control':
        record['historical_control'] = run_historical_control(args.historical_root)
    elif args.mode in ('combined', 'original-controls'):
        from tools.run_hia_unittest_gate import run_suite
        suite, retained, captured = select_original_controls(args.historical_root)
        require(run_suite(suite), 'complete original package controls failed')
        captured.verify()
        record.update(original_test_count=77, original_tests_complete=True,
                      historical_control=retained.observation,
                      cli_source_domains=[item.observation for item in suite.cli_source_domains])
    if args.mode in ('combined', 'current-contract'):
        record['current_contract'] = current_contract_gate()
    print(json.dumps(record, sort_keys=True))


if __name__ == '__main__':
    main()
