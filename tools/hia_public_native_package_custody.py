"""Run the complete original package custody suite with explicit input history.

The unchanged CLI guard receives a new, fully bound comparison only inside its
original TestCase. All nine materialized CLI owners retain their actual current
bytes. The original wheel AST test uses real original Git objects in a private
repository and a complete captured current source file. No native execution or
delivery qualification is produced by either test-input view.
"""
from contextlib import contextmanager
import base64
import gzip
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import FunctionType
import unittest

from tools import hia_native_package_source_history as history
from tools import hia_native_package_cli_history as cli_history
from tools import hia_native_package_cli_input_successor as legacy
from tools import hia_public_native_package_cli_comparison as comparison

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_public_native_package_custody.py'
CONTROL = history.CONTROL
LEGACY_PIN = (9880, 'd136a7ec4137b88c62e44e9c3ecbdf348602cebb4c2e6b707a531e9ae5853994')
COMPARISON_PIN = (10068, '6b398650ce0e8f57766e65f98cfcafd2d63920ad1409c716ae6e4132b22e4b00')
COMPARISON_RELATION = 'tests/fixtures/hia_public_custody_comparison_source_relation_v1.json'
COMPARISON_RELATION_PIN = (3468, 'e45a5f63399cbb2fa99e40740fd9ec18d692ea85efdd5c60ba8a4ff0a5f59a26')
WHEEL_FIXTURE = 'tests/fixtures/hia_public_custody_original_wheel_v1.json.gz'
WHEEL_FIXTURE_PIN = (97621, 'a49337af8404fb9571b6fbc9557fb68b7b8bce0732ea27bcf8c1fb5efd63a855')
WHEEL_SOURCE = 'tools/build_hia_default_release.py'
WHEEL_COMMIT = '036a05d9ac86884b0a2402999b27e927998ac8c7'
WHEEL_BLOB = '73172d50d1f1317e7ab54d5c37d8b05cb163e978'
WHEEL_ATTRIBUTES = 'b1764138d2f74adea52ee5387fc8ef30a8178a41'
WHEEL_TEST = ('tests.test_hia_native_package_custody.NativePackageCustodyTests.'
              'test_original_hosted_inputs_and_wheel_member_checks_remain_exact')
_EXECUTED_SOURCE = Path(__file__).read_bytes()
_MISSING = object()
require = history.require


def pin(raw):
    require(type(raw) is bytes, 'complete immutable custody input required')
    return len(raw), sha256(raw).hexdigest()


def checked_source(root):
    root = Path(root).absolute()
    require(root == ROOT and root.resolve(strict=True) == root,
            'the complete actual custody checkout is required')
    capture = cli_history._Capture(root)
    require(capture.take(SELF) == _EXECUTED_SOURCE,
            'executing public custody selector changed')
    from tools import hia_native_package_cli_additional_successor as additional
    actual = capture.take(legacy.SELF)
    require(actual == legacy._EXECUTED_SOURCE
            and legacy._EXECUTED_PATH == root / legacy.SELF,
            'executing original CLI comparison source changed')
    selected, _, engine = additional._load(capture)
    # The retained public comparison tests use the complete original source
    # domain. A current reader must replay its registered additional successor.
    old = (actual if pin(actual) == LEGACY_PIN else
           additional.original_source(legacy.SELF, actual, selected, engine))
    require(pin(old) == LEGACY_PIN,
            'complete original CLI comparison source changed')
    new = capture.take(comparison.SELF)
    require(COMPARISON_PIN is not None and pin(new) == COMPARISON_PIN
            and new == comparison._EXECUTED_SOURCE,
            'complete public CLI comparison source changed')
    relation_raw = capture.take(COMPARISON_RELATION)
    require(COMPARISON_RELATION_PIN is not None
            and pin(relation_raw) == COMPARISON_RELATION_PIN,
            'complete comparison source relation changed')
    relation = json.loads(relation_raw)
    require(set(relation) == {'original_source', 'current_source', 'hunks'}
            and (json.dumps(relation, indent=2, sort_keys=True) + '\n').encode() == relation_raw
            and history.original_source(new, relation) == old,
            'the entire original comparison source did not replay')
    return capture


def complete_namespace(module):
    result = {'module': cli_history._namespace(module), 'classes': {}}
    for name, value in module.__dict__.items():
        if isinstance(value, type) and value.__module__ == module.__name__:
            bindings = dict(value.__dict__)
            functions = {}
            for key, member in bindings.items():
                if isinstance(member, (classmethod, staticmethod)):
                    member = member.__func__
                if isinstance(member, FunctionType):
                    functions[key] = (member, member.__code__, member.__defaults__,
                                      dict(member.__kwdefaults__ or {}))
            result['classes'][name] = (value, bindings, functions)
    return result


def verify_namespace(module, state):
    cli_history._verify_namespace(module, state['module'])
    current = complete_namespace(module)
    require(current['classes'] == state['classes'],
            'a complete custody comparison class or method changed')


@contextmanager
def comparison_view(root=ROOT):
    """Select one complete comparison module for the unchanged original guard."""
    capture = checked_source(root)
    import tools
    name = 'tools.hia_native_package_cli_input_successor'
    old_module = sys.modules.get(name, _MISSING)
    old_attribute = getattr(tools, 'hia_native_package_cli_input_successor', _MISSING)
    require(old_module is legacy and old_attribute is legacy,
            'the original CLI comparison namespace was already replaced')
    legacy_state = complete_namespace(legacy)
    selected_state = complete_namespace(comparison)
    reader_state = complete_namespace(cli_history)
    capture.take(comparison.PROFILE)
    capture.take(comparison.TEST)
    sys.modules[name] = comparison
    tools.hia_native_package_cli_input_successor = comparison
    try:
        yield
    finally:
        aliases_ok = (sys.modules.get(name) is comparison
                      and tools.hia_native_package_cli_input_successor is comparison)
        sys.modules[name] = old_module
        tools.hia_native_package_cli_input_successor = old_attribute
        require(aliases_ok, 'the scoped CLI comparison selection changed')
        verify_namespace(legacy, legacy_state)
        verify_namespace(comparison, selected_state)
        verify_namespace(cli_history, reader_state)
        capture.verify()


def original_wheel_objects(capture):
    raw = capture.take(WHEEL_FIXTURE)
    require(WHEEL_FIXTURE_PIN is not None and pin(raw) == WHEEL_FIXTURE_PIN,
            'complete original wheel Git fixture changed')
    decoded = gzip.decompress(raw)
    value = json.loads(decoded)
    require((json.dumps(value, indent=2, sort_keys=True) + '\n').encode() == decoded
            and set(value) == {'schema', 'commit', 'path', 'blob', 'objects'}
            and value['schema'] == 'hepta.hia.public-custody-original-wheel-objects.v1'
            and value['commit'] == WHEEL_COMMIT and value['path'] == WHEEL_SOURCE
            and value['blob'] == WHEEL_BLOB and len(value['objects']) == 5,
            'complete original wheel object inventory differs')
    result = {}
    for row in value['objects']:
        require(set(row) == {'oid', 'type', 'bytes', 'sha256', 'base64'}
                and row['type'] in ('commit', 'tree', 'blob'),
                'original wheel object row differs')
        body = base64.b64decode(row['base64'], validate=True)
        oid = sha1(row['type'].encode() + b' ' + str(len(body)).encode()
                   + b'\0' + body).hexdigest()
        require(oid == row['oid'] and oid not in result
                and pin(body) == (row['bytes'], row['sha256']),
                'complete original wheel Git object changed')
        result[oid] = (row['type'], body)
    require(result[WHEEL_COMMIT][0] == 'commit' and result[WHEEL_BLOB][0] == 'blob'
            and result[WHEEL_ATTRIBUTES][0] == 'blob'
            and sum(kind == 'tree' for kind, _ in result.values()) == 2
            and sum(kind == 'blob' for kind, _ in result.values()) == 2,
            'original wheel commit, path trees, attributes or source blob is missing')
    return result


@contextmanager
def original_wheel_view(root=ROOT):
    """Read the old source through real Git; retain the whole current AST input."""
    from tools import build_hia_default_release as wheel
    capture = checked_source(root)
    current = capture.take(WHEEL_SOURCE)
    require(Path(wheel.__file__).absolute() == ROOT / WHEEL_SOURCE
            and wheel.ROOT == ROOT,
            'the original AST guard selected a foreign current wheel module')
    objects = original_wheel_objects(capture)
    require(not any(name in os.environ for name in
                    ('GIT_DIR', 'GIT_WORK_TREE', 'GIT_INDEX_FILE',
                     'GIT_OBJECT_DIRECTORY', 'GIT_ALTERNATE_OBJECT_DIRECTORIES')),
            'the original Git source view cannot inherit a foreign repository')
    state = cli_history._namespace(wheel)
    old_root = wheel.ROOT
    with tempfile.TemporaryDirectory(prefix='hia-public-custody-original-wheel-') as directory:
        view = Path(directory).resolve()
        target = view / WHEEL_SOURCE
        target.parent.mkdir(parents=True)
        with target.open('xb') as stream:
            stream.write(current)
        target.chmod(0o644)
        git = ['git', '-C', str(view)]
        subprocess.run(git + ['init', '-q'], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        materialized = cli_history._Capture(view)
        require(materialized.take(WHEEL_SOURCE) == current,
                'complete current wheel source was not materialized')
        ordered = sorted(objects.items(),
                         key=lambda item: ('blob', 'tree', 'commit').index(item[1][0]))
        for oid, (kind, body) in ordered:
            child = subprocess.run(git + ['hash-object', '-t', kind, '-w', '--stdin'],
                                   input=body, stdout=subprocess.PIPE,
                                   stderr=subprocess.PIPE, check=True)
            require(child.stdout.decode().strip() == oid and child.stderr == b'',
                    'real Git changed or rejected an original wheel object')
        actual = subprocess.check_output(git + ['show', WHEEL_COMMIT + ':' + WHEEL_SOURCE])
        require(actual == objects[WHEEL_BLOB][1],
                'real Git did not return the complete original wheel source')
        wheel.ROOT = view
        try:
            yield view
        finally:
            root_ok = wheel.ROOT == view
            wheel.ROOT = old_root
            require(root_ok, 'original wheel guard source root changed')
            cli_history._verify_namespace(wheel, state)
            materialized.verify()
            capture.verify()


class CompleteOriginalInputSuite(unittest.TestSuite):
    def __init__(self, selected, root, kind):
        super().__init__([selected])
        self.root, self.kind = Path(root), kind

    def run(self, result, debug=False):
        from tools.hia_native_package_cli_test_domains import original_control_comparison_view
        context = original_control_comparison_view if self.kind == 'cli' else original_wheel_view
        with context(self.root):
            return super().run(result, debug=debug)


def retain_original_guard_suite(suite, root=ROOT):
    """Retain every original class, method, assertion and TestCase identity."""
    capture = checked_source(root)
    raw = capture.take(CONTROL)
    profile = history.load_profile(root)
    history.original_control_class(raw, profile)
    before = tuple(test.id() for test in history._cases(suite))
    require(before.count(WHEEL_TEST) == 1,
            'one complete original wheel AST guard is required')
    selected = history.retain_original_guard_suite(suite, root)
    cli_id = profile['retained_control_id']
    wrapped = {'cli': 0, 'wheel': 0}

    def wrap(group):
        result = unittest.TestSuite()
        for item in group:
            if type(item) is history.OriginalSourceMapSuite:
                require(tuple(test.id() for test in history._cases(item)) == (cli_id,),
                        'original CLI wrapper selected another test')
                result.addTest(CompleteOriginalInputSuite(item, root, 'cli'))
                wrapped['cli'] += 1
            elif isinstance(item, unittest.TestSuite):
                result.addTest(wrap(item))
            elif item.id() == WHEEL_TEST:
                result.addTest(CompleteOriginalInputSuite(item, root, 'wheel'))
                wrapped['wheel'] += 1
            else:
                result.addTest(item)
        return result

    result = wrap(selected)
    require(wrapped == {'cli': 1, 'wheel': 1}
            and tuple(test.id() for test in history._cases(result)) == before
            and result.countTestCases() == suite.countTestCases(),
            'public custody input selection changed the complete original suite')
    capture.verify()
    return result
