"""Current archive source admission with complete retained source relations.

The full release generator changed outside the archive's POLICY literal.
Actual captures remain current. Only the dependency admission statement is
selected, with a whole AST inverse; original controls and pins are retained.
This selector grants no native or installed qualification.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha1, sha256
import json
from pathlib import Path, PurePosixPath
import stat
from types import SimpleNamespace

from tools import hia_audit_package_successor as engine
from tools import hia_cold_archive_payload_readback as payload
from tools import hia_cold_archive_window_readback as window

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_cold_archive_owner_source_successor.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
OWNER = 'tools/generate_hia_release_owner.py'
OWNER_CURRENT = (112301, '6b944b4f053383e859811e4a8e1f36f699bdf3eb79c5934a27b65e709394e3c8')
OWNER_ORIGINAL = (112044, 'f2f4279f5e7e4b5487713ef362e9f693e3f4a33a3be5965a7d5f098cd89a56a2')
OWNER_ORIGINAL_BLOB = '022855709d5ac3e1a2ffe6f7644f346ba0c1d65b'
ENGINE = 'tools/hia_audit_package_successor.py'
ENGINE_PIN = (5844, 'cd19dc5736b603b41093559480c995b0a362b1ead1f5882f37b9e431572cec10')
RELATIONS = (
    ('tests/fixtures/hia_native_final_source_history_v1.json',
     (64835, 'a37be094551dfd6e76857eb5095179f1ff191f797bfbc2fc800e9260dfe9dedf'), 'relations'),
    ('tests/fixtures/hia_public_typed_source_history_v2.json',
     (25862, '8886d438450f457ae310982032262e909236ce7501283120514f5f289ac43158'), 'relations'),
    ('tests/fixtures/hia_typed_borrowed_package_source_successor_v1.json',
     (1059803, 'eb24dce655b6c667d6e6d7ee1bee2f912baa2ff3640420c93e4f2645788a1a2e'), 'source_relations'),
)
READERS = {
    'payload': ('tools/hia_cold_archive_payload_readback.py',
                (12405, '4f196ce9f15731a62d509873c70bea7b2b2613e95a4878dd453b24859fdb9004')),
    'window': ('tools/hia_cold_archive_window_readback.py',
               (45651, 'cb858edadffd4bd4ffa8fb395775c8e5d4772ed51772b18bb8ad88cde8ed090c')),
}
TEST_MODULES = {
    'payload': ('tests/test_hia_cold_archive_payload.py',
                (16406, '569874f660348b3c79afaf1e924a432367e54a1abdb71704e64ddd2ee344dc48'),
                ('ColdArchivePayloadTests',)),
    'lz_word': ('tests/test_hia_cold_archive_lz_word.py',
                (14202, '272ec69e758f8ac21c64d6ac8530d9e04f5bb759c23d4a70c0c4b0b293e6ad63'),
                ('ColdArchiveLZWordTests',)),
    'window': ('tests/test_hia_cold_archive_window.py',
               (18494, 'e12668c9e4adae72a31560fd640999ce80a2e505be5d10defa3bfd789cb98ae2'),
               ('ColdArchiveWindowTests', 'ColdArchiveReadWorkerTests')),
}
WORKFLOW = '.github/workflows/hia-retained-native-default-controls.yml'
WORKFLOW_PRIOR = (2355, '34ddbcbc17bd68e53112094bcaf22a464bc66b8bea7fa2552ecb2a518c2d6598')
OLD_SELECTORS = ('tests.test_hia_cold_archive_payload', 'tests.test_hia_cold_archive_lz_word',
                 'tests.test_hia_cold_archive_window')
NEW_SELECTORS = ('tests.test_hia_cold_archive_owner_source_successor',
                 'tests.test_hia_native_final_cold_archive_controls')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, 'complete immutable source bytes required')
    return len(raw), sha256(raw).hexdigest()


def row(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest(),
            'git_blob': sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()}


class Capture:
    """Record actual descriptor-read bytes and terminal identities."""
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve(strict=True)
        self.rows, self.stamps = {}, {}

    def read(self, name):
        relative = PurePosixPath(name)
        require(type(name) is str and name == relative.as_posix()
                and not relative.is_absolute() and '..' not in relative.parts,
                'archive source requires a canonical relative path')
        path = self.root / name
        parents = []
        for parent in (self.root, *[self.root.joinpath(*relative.parts[:i])
                                   for i in range(1, len(relative.parts))]):
            info = parent.lstat()
            require(stat.S_ISDIR(info.st_mode), 'archive source parent is not physical')
            parents.append((info.st_dev, info.st_ino, info.st_mode))
        before = payload.physical(path.lstat())
        raw = payload.source_bytes(path)
        require(before == payload.physical(path.lstat()), 'archive source changed around capture')
        stamp = (before, tuple(parents))
        require(name not in self.rows or (self.rows[name] == raw and self.stamps[name] == stamp),
                'archive source changed between physical reads: ' + name)
        self.rows[name], self.stamps[name] = raw, stamp
        return raw

    def verify(self):
        rows, stamps = dict(self.rows), dict(self.stamps)
        for name in rows:
            self.read(name)
        require(self.rows == rows and self.stamps == stamps, 'archive terminal source capture differs')


def _policy(raw):
    nodes = [node.value for node in ast.parse(raw).body if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == 'POLICY' for target in node.targets)]
    require(len(nodes) == 1, 'one complete release POLICY literal required')
    value = ast.literal_eval(nodes[0])
    require(type(value) is str, 'release POLICY is not a complete literal')
    return value.encode()


def owner_predecessor(raw, capture):
    require(pin(raw) == OWNER_CURRENT, 'current complete release generator differs')
    for kind, (name, expected) in READERS.items():
        module = payload if kind == 'payload' else window
        require(pin(capture.read(name)) == expected
                and Path(module.__file__).resolve() == ROOT / name,
                'complete source capture or policy reader differs: ' + name)
    require(capture.read(SELF) == EXECUTED_SOURCE
            and Path(engine.__file__).resolve() == ROOT / ENGINE
            and capture.read(ENGINE) == engine.EXECUTED_SOURCE
            and pin(engine.EXECUTED_SOURCE) == ENGINE_PIN, 'complete inverse engine differs')
    versions = [raw]
    for name, expected, key in RELATIONS:
        fixture = capture.read(name)
        require(pin(fixture) == expected, 'complete archive owner fixture differs: ' + name)
        relation = json.loads(fixture)[key][OWNER]
        require(relation['path'] == OWNER, 'archive relation selected another source')
        before = engine.project(versions[-1], relation, reverse=True)
        require(engine.project(before, relation, reverse=False) == versions[-1],
                'complete archive owner forward replay differs')
        versions.append(before)
    require(pin(versions[-1]) == OWNER_ORIGINAL
            and row(versions[-1])['git_blob'] == OWNER_ORIGINAL_BLOB,
            'original complete release generator differs')
    require(all(_policy(value) == _policy(raw) for value in versions),
            'archive helper POLICY changed across a complete source boundary')
    return versions[-1], tuple(row(value) for value in versions)


def _replace(tree, before, after):
    dump = lambda node: ast.dump(node, include_attributes=False)
    matches = []
    for owner in ast.walk(tree):
        for _, values in ast.iter_fields(owner):
            if isinstance(values, list):
                matches.extend((values, i) for i, node in enumerate(values)
                               if isinstance(node, ast.AST) and dump(node) == dump(before))
    require(len(matches) == 1, 'one named archive source selection required')
    values, index = matches[0]
    values[index] = deepcopy(after)


def _selected(tree, before, after):
    selected = deepcopy(tree)
    _replace(selected, before, after)
    restored = deepcopy(selected)
    _replace(restored, after, before)
    require(ast.dump(restored, include_attributes=False) == ast.dump(tree, include_attributes=False),
            'complete original archive AST inverse differs')
    return ast.fix_missing_locations(selected)


def bound_sources(kind, root=ROOT, *, with_observation=False):
    require(kind in READERS, 'explicit archive reader required')
    module = payload if kind == 'payload' else window
    name, expected = READERS[kind]
    capture = Capture(root)
    try:
        raw = capture.read(name)
        require(pin(raw) == expected and Path(module.__file__).resolve() == ROOT / name,
                'complete original archive reader differs')
        actual = capture.read(OWNER)
        historical, versions = owner_predecessor(actual, capture)

        def current_dependency(path, source, original_blob):
            if path == OWNER:
                require(original_blob == OWNER_ORIGINAL_BLOB and source == actual
                        and pin(source) == OWNER_CURRENT and _policy(source) == _policy(historical),
                        'archive owner current and retained source relation differs')
            else:
                require(row(source)['git_blob'] == original_blob,
                        'complete original archive dependency differs: ' + path)

        def physical_source(path):
            return capture.read(Path(path).relative_to(capture.root).as_posix())

        nodes = [node for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)
                 and node.name == 'bound_sources']
        require(len(nodes) == 1, 'complete original archive source function required')
        message = 'complete source pin: ' if kind == 'payload' else 'source identity: '
        before = ast.parse('require(pin(raw)["git_blob"] == expected, ' + repr(message) + ' + path)').body[0]
        after = ast.parse('_current_dependency(path, raw, expected)').body[0]
        program = _selected(ast.Module(body=nodes, type_ignores=[]), before, after)
        namespace = dict(vars(module), source_bytes=physical_source, _current_dependency=current_dependency)
        exec(compile(program, '<complete-current-archive-source-selection>', 'exec'), namespace)
        result = namespace['bound_sources'](capture.root)
        inputs = result[0]
        require(inputs[OWNER] == actual, 'archive physical source was replaced by historical data')
        old_inputs = dict(inputs, **{OWNER: historical})
        authors = (module.ORIGINAL, module.AUTHOR) if kind == 'payload' else (
            module.ORIGINAL_AUTHOR, module.WINDOW_AUTHOR, module.AUTHOR)
        for author in authors:
            require(module.policy_source(inputs[author], inputs)
                    == module.policy_source(inputs[author], old_inputs),
                    'complete archive policy changed with current dependency: ' + author)
        observation = {'schema': 'hepta.hia.current-archive-owner-source.v1', 'reader': name,
            'actual_owner': row(actual), 'historical_owner': row(historical), 'complete_versions': versions,
            'policy': row(_policy(actual)), 'policy_bytes_equal_at_every_boundary': True,
            'physical_sources': {path: row(value) for path, value in sorted(inputs.items())},
            'additional_support': {path: row(value) for path, value in sorted(capture.rows.items())
                                   if path not in inputs},
            'physical_capture_rewritten': False, 'original_control_test_assertions_rewritten': False,
            'source_admission_statement_selected': True,
            'complete_source_admission_ast_inverse_verified': True,
            'native_execution_claimed': False, 'historical_qualification_transferred': False,
            'whole_native_delivery_qualified': False}
        return (result, observation) if with_observation else result
    finally:
        capture.verify()


def test_scope(kind):
    require(kind in TEST_MODULES, 'complete named original archive test module required')
    name, expected, classes = TEST_MODULES[kind]
    reader = 'window' if kind == 'window' else 'payload'
    module = window if reader == 'window' else payload
    capture = Capture()
    try:
        require(capture.read(SELF) == EXECUTED_SOURCE, 'executing archive selector differs')
        raw = capture.read(name)
        require(pin(raw) == expected, 'complete original archive test module differs')
        for reader_kind, (reader_name, reader_pin) in READERS.items():
            reader_module = payload if reader_kind == 'payload' else window
            require(pin(capture.read(reader_name)) == reader_pin
                    and Path(reader_module.__file__).resolve() == ROOT / reader_name,
                    'complete original test or capture reader differs')
        before = ast.parse('from tools import hia_cold_archive_' + reader + '_readback as control').body[0]
        after = ast.parse('control = _selected_control').body[0]
        program = _selected(ast.parse(raw), before, after)
        control = SimpleNamespace(**dict(vars(module), bound_sources=lambda root: bound_sources(reader, root)))
        namespace = {'__name__': 'tests._current_archive_' + kind,
                     '__file__': str(ROOT / name), '__package__': 'tests', '_selected_control': control}
        exec(compile(program, str(ROOT / name), 'exec'), namespace)
        require(all(name in namespace for name in classes), 'complete original archive class inventory differs')
        return {name: namespace[name] for name in classes}
    finally:
        capture.verify()


def selector_block(names):
    return ''.join('            ' + name + ' ' + chr(92) + chr(10) for name in names).encode()


def workflow_predecessor(raw):
    before, after = selector_block(OLD_SELECTORS), selector_block(NEW_SELECTORS)
    require(raw.count(after) == 1, 'complete current archive workflow selection differs')
    prior = raw.replace(after, before, 1)
    require(pin(prior) == WORKFLOW_PRIOR and prior.count(before) == 1
            and prior.replace(before, after, 1) == raw, 'complete original archive workflow inverse differs')
    return prior
