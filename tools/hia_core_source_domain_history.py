"""Select the current physical Bootstrap matrix for the complete original Core tests.

The original 32-method partition, 23 retained methods and nine physical methods
are unchanged. This source-only adapter applies the existing complete three-file
matrix inverse before the unchanged frozen verifier. It does not execute a
historical product or transfer cold qualification.
"""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from types import ModuleType, SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_core_source_domain_history.py'
QUALIFIER = 'tools/qualify_hia_current_source_generation.py'
TEST = 'tests/test_hia_core_source_domains.py'
MATRIX = 'tests/hia_bootstrap_historical_matrix.py'
FIXTURE = 'tests/fixtures/hia_bootstrap_historical_matrix_sources_v1.json'
FIXED = {
    QUALIFIER: {'bytes': 44683, 'sha256': 'bd4621fb2a83d9582b9c0f2e2a9faa8e42b38d7468e1594d30bb4269d178232e'},
    TEST: {'bytes': 6113, 'sha256': '15909e9f0ece0efbf6ab5fdcd53ff7c96f2db46e5d494643326beb46f80a927c'},
    MATRIX: {'bytes': 13988, 'sha256': 'bb5b60ef2512c4f08bca46a06e9ff7a6b76ddde4d2e202cafcb70bf6fb73a086'},
    FIXTURE: {'bytes': 4185, 'sha256': '56a5b08157e3ed0bec5bc737098c2484eed6e4ad91826cc385f149d39fcf41d1'},
}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('Core source relation needs complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def require(value, message):
    if not value:
        raise ValueError(message)


def read(path):
    path = Path(path).absolute()
    directory = os.open(path.anchor, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    leaf = None
    try:
        for name in path.parts[1:-1]:
            following = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                                dir_fd=directory)
            os.close(directory)
            directory = following
        leaf = os.open(path.name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW,
                       dir_fd=directory)
        before = os.fstat(leaf)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= 4 << 20,
                'Core source is not a bounded independent regular file')
        chunks = []
        while True:
            data = os.read(leaf, 65536)
            if not data:
                break
            chunks.append(data)
        raw = b''.join(chunks)
        after = os.fstat(leaf)
        fields = ('st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size',
                  'st_mtime_ns', 'st_ctime_ns')
        require(len(raw) == before.st_size and all(
            getattr(before, key) == getattr(after, key) for key in fields),
            'Core source changed during descriptor capture')
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        if leaf is not None:
            os.close(leaf)
        os.close(directory)


class CoreSourceHistory:
    def __init__(self, root=ROOT, *, take=Path.read_bytes):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.rows = {}
        self.projections = {}
        self.matrix_relations = {}
        require(self.capture(SELF) == _EXECUTED_SOURCE,
                'Core history differs from its executing source')
        for name, expected in FIXED.items():
            require(pin(self.capture(name)) == expected,
                    'complete Core source authority changed: ' + name)
        from tools import qualify_hia_current_source_generation as gate
        from tests import hia_bootstrap_historical_matrix as matrix
        require(read(Path(gate.__file__).resolve(strict=True))[0] == self.rows[QUALIFIER][0]
                and read(Path(matrix.__file__).resolve(strict=True))[0] == self.rows[MATRIX][0],
                'Core history imported a different whole source owner')
        self.gate, self.matrix = gate, matrix
        self.declarations = json.dumps(gate.CORE_SOURCE_METHODS, sort_keys=True)
        self.verify()

    def capture(self, name):
        require(type(name) is str and name and not name.startswith('/')
                and all(item not in ('', '.', '..', '.git') for item in name.split('/')),
                'Core source capture escaped its root')
        path = self.root / name
        observed = read(path)
        raw = self.take(path)
        require(type(raw) is bytes and raw == observed[0] and read(path) == observed,
                'Core source callback differs from physical bytes')
        require(name not in self.rows or self.rows[name] == observed,
                'Core source byte or mode identity changed: ' + name)
        self.rows[name] = observed
        return raw

    def _take_path(self, path):
        return self.capture(Path(path).relative_to(self.root).as_posix())

    def verify(self):
        require(read(_EXECUTED_PATH)[0] == _EXECUTED_SOURCE,
                'executing Core history changed')
        if hasattr(self, 'declarations'):
            require(json.dumps(self.gate.CORE_SOURCE_METHODS, sort_keys=True) == self.declarations,
                    'complete original Core declarations changed')
        for name, (raw, mode) in tuple(self.rows.items()):
            require(self.capture(name) == raw, 'Core source final callback changed')
        for name, row in self.rows.items():
            require(read(self.root / name) == row,
                    'Core source changed after final callback: ' + name)

    def verify_domain(self, domain, sources, *, retained=False):
        """Keep literal retained inputs separate from current physical sources."""
        self.verify()
        try:
            if retained:
                return self.gate.verify_core_source_domain(domain, sources, retained=True)
            expected = self.gate.CORE_SOURCE_METHODS[domain]
            names = {row['path'] for row in expected.values()}
            require(type(sources) is dict and set(sources) == names,
                    'complete current Core source module set differs')
            physical = {name: self.capture(name) for name in sorted(names)}
            require(all(type(sources[name]) is bytes and sources[name] == physical[name]
                        for name in names), 'Core supplied bytes are not their current physical files')
            prior, proof = self.matrix.matrix_source_predecessors(
                self.root, names, take=self._take_path)
            projected = {name: prior.get(name, raw) for name, raw in physical.items()}
            # This inverse changes test-data preparation imports only. Every
            # original selected test method remains exact even in the physical module.
            for identity, row in expected.items():
                require(pin(self.gate._core_method_source(physical[row['path']], identity)) == row['method'],
                        'current Core original test method changed')
            review = self.gate.verify_core_source_domain(domain, projected)
            if proof is not None:
                require(proof['complete_inverse_and_forward_replay_verified'] is True
                        and proof['physical_capture_rewritten'] is False
                        and proof['current_product_execution_qualified'] is False,
                        'Core source matrix lost its complete declared relation')
                self.matrix_relations[domain] = copy.deepcopy(proof)
            self.projections[domain] = {name: pin(raw) for name, raw in projected.items()}
            result = dict(review)
            result.update(current_physical_module_pins={name: pin(raw) for name, raw in physical.items()},
                          complete_existing_matrix_relation=copy.deepcopy(proof),
                          cold_qualification_transferred=False,
                          whole_native_delivery_qualified=False)
            return result
        finally:
            self.verify()

    def test_scope(self):
        original = ast.parse(self.capture(TEST))
        selected = copy.deepcopy(original)
        before = ast.parse('from tools import qualify_hia_current_source_generation as gate').body[0]
        after = ast.parse('gate = _current_source_gate').body[0]
        old = ast.dump(before, include_attributes=False)
        hits = [index for index, node in enumerate(selected.body)
                if ast.dump(node, include_attributes=False) == old]
        require(len(hits) == 1, 'complete Core test source import inventory differs')
        selected.body[hits[0]] = after
        restored = copy.deepcopy(selected)
        restored.body[hits[0]] = before
        require(ast.dump(restored, include_attributes=False) == ast.dump(original, include_attributes=False),
                'complete original Core test AST inverse differs')
        proxy = SimpleNamespace(**vars(self.gate))
        proxy.verify_core_source_domain = self.verify_domain
        module = ModuleType('tests.test_hia_core_source_domains')
        module.__file__ = str(self.root / TEST)
        module.__package__ = 'tests'
        module._current_source_gate = proxy
        exec(compile(ast.fix_missing_locations(selected), module.__file__, 'exec'), vars(module))
        self.ast_relation = {
            'original_ast_sha256': sha256(ast.dump(original, include_attributes=False).encode()).hexdigest(),
            'current_ast_sha256': sha256(ast.dump(selected, include_attributes=False).encode()).hexdigest(),
            'complete_original_ast_inverse_identical': True,
            'selected_imports': 1,
            'original_methods_changed': 0,
        }
        self.verify()
        return module

    def report(self):
        self.verify()
        return {
            'schema': 'hepta.hia.core-source-matrix-current.v1',
            'scope': 'COMPLETE_ORIGINAL_CORE_SOURCE_TESTS_WITH_EXPLICIT_CURRENT_MATRIX_INPUT',
            'physical_sources': {name: {**pin(raw), 'mode': mode}
                                 for name, (raw, mode) in sorted(self.rows.items())},
            'complete_matrix_relations': copy.deepcopy(self.matrix_relations),
            'projected_source_pins': copy.deepcopy(self.projections),
            'test_ast': copy.deepcopy(getattr(self, 'ast_relation', None)),
            'cold_qualification_transferred': False,
            'whole_native_delivery_qualified': False,
        }
