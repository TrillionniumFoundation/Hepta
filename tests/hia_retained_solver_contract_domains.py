"""Run the complete retained contract controls in explicit physical source views.

The legacy view retains every original test byte and its two-edit contract.
The current view changes one assertion input by replaying the separately proven
A64 compiler source hunk. Both views execute all thirteen original methods.
Neither view qualifies current native product execution.
"""
from contextlib import contextmanager
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys
import tempfile
from types import ModuleType
import unittest

from tests import hia_retained_solver_contract_data as current
from tools import hia_additive_caller_gate_history as gates

ROOT = Path(__file__).resolve().parents[1]
SOURCE = 'tests/hia_retained_solver_contract_domains.py'
RELATION = 'tests/fixtures/hia_current_caller_inventory_program_sources_v1.json'
RELATION_PIN = {'bytes': 46339, 'sha256': 'c9215e6720045778af629a5b4c2f67bd116cf3b21ef24bf9c2c7c6aaf8b1c82e'}
SOLVER = 'tests/test_hia_retained_solver_contract_data.py'
ADDITIVE = 'tests/test_hia_retained_additive_gate_data.py'
ORIGINAL_TEST_PINS = {
    SOLVER: (11645, '80615a6514b4524e922e9862f2c19d4e633565fa3dcb1c7d6ad1c56cfa9a6f70'),
    ADDITIVE: (6897, '58af6a9ff1b0e6a1663d9e7d6c66680472d0b9ef3f57277bb650faa28cec8d84'),
}
_OWN = current._physical(ROOT / SOURCE)
_MISSING = object()


def _required(ok, message):
    if not ok:
        raise ValueError(message)


def _relation():
    _required(current._physical(ROOT / SOURCE) == _OWN,
              'contract domain executing source differs')
    raw, _ = current._physical(ROOT / RELATION)
    _required(gates.pin(raw) == RELATION_PIN, 'contract domain whole authority differs')
    relation = json.loads(raw, object_pairs_hook=gates._pairs)
    _required(relation['source_parent'] == '4cc0a706c1d9663d5bff4163c91cce227fb58920',
              'contract domain public source parent differs')
    for path, expected in ORIGINAL_TEST_PINS.items():
        _required(current.pin(current._physical(ROOT / path)[0]) == expected,
                  'contract domain complete original test differs')
    return relation


def _inverse(raw, row):
    _required(gates.pin(raw) == row['current']
              and gates.blob(raw) == row['current_git_blob'],
              'contract domain complete current program differs')
    old = gates._splice(raw, row['splices'], reverse=True)
    _required(gates.pin(old) == row['original']
              and gates.blob(old) == row['original_git_blob']
              and gates._splice(old, row['splices']) == raw,
              'contract domain complete program inverse differs')
    return old


def current_test_source(original, relation):
    row = relation['contract_source_successor']['test_program']
    _required(gates.pin(original) == row['original']
              and gates.blob(original) == row['original_git_blob'],
              'contract domain complete test predecessor differs')
    new = gates._splice(original, row['splices'])
    _required(_inverse(new, row) == original and len(row['splices']) == 1,
              'contract domain current test whole replay differs')
    return new


@contextmanager
def aliases(modules):
    saved = []
    try:
        for canonical, module in modules:
            _required(type(module) is ModuleType, 'contract domain alias is not a module')
            package, attribute = canonical.rsplit('.', 1)
            parent = importlib.import_module(package)
            saved.append((canonical, sys.modules.get(canonical, _MISSING),
                          parent, attribute, getattr(parent, attribute, _MISSING), module))
            sys.modules[canonical] = module
            setattr(parent, attribute, module)
        yield
        _required(all(sys.modules.get(name) is module and getattr(parent, attr) is module
                      for name, _, parent, attr, _, module in saved),
                  'contract domain module scope changed')
    finally:
        for name, old, parent, attr, old_attr, _ in reversed(saved):
            if old is _MISSING:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = old
            if old_attr is _MISSING:
                if hasattr(parent, attr):
                    delattr(parent, attr)
            else:
                setattr(parent, attr, old_attr)


class Domain:
    def __init__(self, kind):
        _required(kind in ('legacy', 'current'), 'contract domain selection differs')
        self.kind = kind
        self.relation = _relation()
        names = set(current.INPUTS) | {
            SOURCE, RELATION, SOLVER, ADDITIVE, gates.SELF, gates.FIXTURE,
            gates.LEGACY_FIXTURE, *gates.SOURCES}
        self.actual = {name: current._physical(ROOT / name) for name in sorted(names)}
        self.data = dict(self.actual)
        current_sources = {name: self.actual[name][0] for name in gates.SOURCES}
        authority = json.loads(self.actual[gates.FIXTURE][0], object_pairs_hook=gates._pairs)
        previous, previous_raw = gates.previous_relation(authority)
        _required(previous_raw == self.actual[gates.LEGACY_FIXTURE][0],
                  'contract domain original caller authority differs')
        intermediate = gates.inventory_predecessors(current_sources, authority, previous)
        contract = self.actual[current.CONTRACT][0]
        previous_contract = current.compiler_predecessor(contract)
        row = self.relation['contract_source_successor']
        _required(gates.pin(contract) == row['current']
                  and gates.blob(contract) == row['current_git_blob']
                  and gates.pin(previous_contract) == row['intermediate']
                  and gates.blob(previous_contract) == row['intermediate_git_blob']
                  and gates._splice(contract, row['compiler_splices'], reverse=True) == previous_contract
                  and gates._splice(previous_contract, row['compiler_splices']) == contract,
                  'contract domain optional compiler source relation differs')
        prior = current.predecessor(contract, {'bytes': current.PRIOR[0],
                                               'sha256': current.PRIOR[1]})
        _required(gates.pin(prior) == row['original']
                  and gates.blob(prior) == row['original_git_blob'],
                  'contract domain original contract endpoint differs')
        if kind == 'legacy':
            for name in (current.SOURCE, gates.SELF):
                self.data[name] = (_inverse(self.actual[name][0],
                                           self.relation['files'][name]), self.actual[name][1])
            for name, raw in intermediate.items():
                self.data[name] = (raw, self.actual[name][1])
            self.data[current.CONTRACT] = (previous_contract, self.actual[current.CONTRACT][1])
        else:
            self.data[SOLVER] = (current_test_source(self.actual[SOLVER][0], self.relation),
                                 self.actual[SOLVER][1])
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-contract-' + kind + '-')
        self.root = Path(self.temporary.name)
        try:
            for name, (raw, mode) in self.data.items():
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            self.modules = []
            for index, path in enumerate((gates.SELF, current.SOURCE, ADDITIVE, SOLVER)):
                canonical = path[:-3].replace('/', '.')
                module = ModuleType('tests.hia_retained_solver_contract_domains.' + kind
                                    + '.' + canonical.replace('.', '_'))
                module.__file__ = str(self.root / path)
                module.__package__ = canonical.rsplit('.', 1)[0]
                with aliases(self.modules):
                    exec(compile(self.data[path][0], module.__file__, 'exec'), module.__dict__)
                self.modules.append((canonical, module))
            self.suite = unittest.defaultTestLoader.loadTestsFromModule(self.modules[-1][1])
            _required(self.suite.countTestCases() == 13, 'contract domain lost an original method')
            self.verify()
        except BaseException:
            self.temporary.cleanup()
            raise

    def verify(self):
        _required(current._physical(ROOT / SOURCE) == _OWN,
                  'contract domain executing source changed')
        for name, value in self.actual.items():
            _required(current._physical(ROOT / name) == value,
                      'contract domain actual complete source changed: ' + name)
        for name, value in self.data.items():
            _required(current._physical(self.root / name) == value,
                      'contract domain materialized complete source changed: ' + name)

    def close(self):
        self.temporary.cleanup()


class DomainSuite(unittest.TestSuite):
    def __init__(self, domain):
        self.domain = domain
        super().__init__(domain.suite)

    def run(self, result, debug=False):
        domain = self.domain
        try:
            domain.verify()
            with aliases(domain.modules):
                super().run(result, debug)
            domain.verify()
        finally:
            domain.close()
        return result


def complete_suites():
    domains = []
    try:
        domains.append(Domain('legacy'))
        domains.append(Domain('current'))
        return unittest.TestSuite(DomainSuite(domain) for domain in domains)
    except BaseException:
        for domain in domains:
            domain.close()
        raise
