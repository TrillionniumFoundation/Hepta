"""Exact current dispatch/runtime binding before the retained Source8 history.

Current physical files remain current. The unchanged predecessor reader runs
only over a separately owned, complete data projection of its old inputs. This
layer grants no current product execution or performance qualification.
"""
from __future__ import annotations
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

SELF = 'tools/hia_source8_dispatch_binding_history.py'
FIXTURE = 'tests/fixtures/hia_source8_dispatch_runtime_binding_v1.json'
FIXTURE_PIN = {'bytes': 1239, 'sha256': 'e262e7e4a1da8f35a13bd96e6b393709c87c53222321c5c4dca2ebf71872d1bc'}
DISPATCH = 'hepta/hia_program_runtime_dispatch.py'
RUNTIME = 'hepta/hia_program_runtime.py'
DISPATCH_TEST = 'tests/test_hia_program_runtime_dispatch.py'
PRIOR_DISPATCH_TEST = {'bytes': 23751, 'sha256': '870af530d2188d10ed6887a8ccf428b5dd0d3961986caeeeb7bdad5aa2358db3'}
CURRENT_DISPATCH_TEST = {'bytes': 23890, 'sha256': 'be4fed7c5f6f7d956e5509184f7dce9a1143f1d3c04923f8ee39eae371f76367'}
TEST_FIXTURE_EDITS = (
    (b"        from tests import hia_runtime_dispatch_source_history as history\n        root = Path(__file__).resolve().parents[1]\n", b"        from tests import hia_runtime_dispatch_source_history as history\n        from tests import hia_bootstrap_observer_recovery_history as recovery\n        root = Path(__file__).resolve().parents[1]\n", 1),
    (b"with history.observer_source_view(", b"with recovery.observer_source_view(", 3),
    (b"            for name in (history.SELF, history.OBSERVER, history.FIXTURE):\n", b"            for name in (history.SELF, history.OBSERVER, history.FIXTURE,\n                         recovery.SELF, recovery.FIXTURE):\n", 1),
)
CURRENT_DISPATCH = {'bytes': 23556, 'sha256': 'e81ed17349ca0e62e3a6d8d08a4ab0eab178d14d513ce93536e70fcf5db01264'}
PRIOR_DISPATCH = {'bytes': 23556, 'sha256': '73c06c1a92e2028df69fe111b01b52263741ecb0bb2b4e20611292ab41cc39f4'}
RUNTIME_PIN = {'bytes': 52550, 'sha256': '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'}
READER = 'tools/hia_source8_builder_history.py'
READER_PIN = {'bytes': 10320, 'sha256': '917d3cec041891638f71f48ac931bbf3a7476ff297a062070d1dbc5d3afc185f'}
BUILDER = 'tools/build_hia_service_bootstrap.py'
BUILDER_PIN = {'bytes': 31169, 'sha256': 'f2ebc4b904ad8b34ff4dac8cb9268edfcb7cf71279ce217d536fbd894648dbc6'}
_SCHEMA = 'hepta.hia.source8-dispatch-runtime-binding.v1'
_SCOPE = 'EXPLICIT_SOURCE8_DISPATCH_BINDING_SOURCE_HISTORY_ONLY'
_SOURCE_PARENT = '481fd661409a3c2f028315511aa2224c5c0d1af1'

# Exact general comparison source successor, before the retained fixed relation.
EXACT_COMPARISON_DISPATCH = {'bytes': 24719, 'sha256': '1ff2f5dab56aa5df9cd1dcb150d7d9a536a08969ecaa264a806c1d041e90a32e'}
EXACT_COMPARISON_RUNTIME = {'bytes': 53379, 'sha256': 'b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097'}
_COMPARISON_RUNTIME_OLD = b'            result = [{"compare.eq": a == b, "compare.ne": a != b,\n                       "compare.lt": a < b, "compare.le": a <= b,\n                       "compare.gt": a > b, "compare.ge": a >= b}[op]]\n'
_COMPARISON_RUNTIME_NEW = b'            # Builtin type from a literal never reads a caller\'s __class__ or\n            # mutable type/int/str globals. Foreign values retain every original\n            # comparison, including exceptions from a nonselected operator.\n            result = [\n                (a == b if op == "compare.eq" else a != b if op == "compare.ne"\n                 else a < b if op == "compare.lt" else a <= b if op == "compare.le"\n                 else a > b if op == "compare.gt" else a >= b)\n                if ((0).__class__.__class__(op) is "".__class__\n                    and (0).__class__.__class__(a) is (0).__class__\n                    and (0).__class__.__class__(b) is (0).__class__\n                    and op in {"compare.eq", "compare.ne", "compare.lt",\n                               "compare.le", "compare.gt", "compare.ge"})\n                else {"compare.eq": a == b, "compare.ne": a != b,\n                      "compare.lt": a < b, "compare.le": a <= b,\n                      "compare.gt": a > b, "compare.ge": a >= b}[op]]\n'
_COMPARISON_DISPATCH_EDITS = ((b'639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca', b'b03a46457d90500075b917eb63f809a0dec0c926226b0cd7c6af7f62c0f10097'), (b'    value = branch[1].value\n    if (not isinstance(value, ast.List) or len(value.elts) != 1\n            or not isinstance(value.elts[0], ast.Subscript)\n            or ast.unparse(value.elts[0].slice) != "op"\n            or not isinstance(value.elts[0].value, ast.Dict)):\n        raise ValueError("the fixed comparison lookup changed")\n    table = value.elts[0].value\n', b'    value = branch[1].value\n    if not isinstance(value, ast.List) or len(value.elts) != 1:\n        raise ValueError("the fixed comparison lookup changed")\n    selection = value.elts[0]\n    if isinstance(selection, ast.IfExp):\n        # The current whole-source pin admits this one exact builtin-only\n        # successor. Retain the complete current assignment as the fallback;\n        # a selected prepared instruction may fold only its immutable opcode.\n        expected = ast.parse("(a == b if op == \'compare.eq\' else a != b if op == \'compare.ne\' else a < b if op == \'compare.lt\' else a <= b if op == \'compare.le\' else a > b if op == \'compare.gt\' else a >= b) if 0 .__class__.__class__(op) is \'\'.__class__ and 0 .__class__.__class__(a) is 0 .__class__ and (0 .__class__.__class__(b) is 0 .__class__) and (op in {\'compare.eq\', \'compare.ne\', \'compare.lt\', \'compare.le\', \'compare.gt\', \'compare.ge\'}) else {\'compare.eq\': a == b, \'compare.ne\': a != b, \'compare.lt\': a < b, \'compare.le\': a <= b, \'compare.gt\': a > b, \'compare.ge\': a >= b}[op]", mode="eval").body\n        if ast.dump(selection, include_attributes=False) != ast.dump(expected, include_attributes=False):\n            raise ValueError("the fixed builtin comparison guard changed")\n        selection = selection.orelse\n    if (not isinstance(selection, ast.Subscript)\n            or ast.unparse(selection.slice) != "op"\n            or not isinstance(selection.value, ast.Dict)):\n        raise ValueError("the fixed comparison lookup changed")\n    table = selection.value\n'))

_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('dispatch binding requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _pairs(rows):
    value = {}
    for key, item in rows:
        if key in value:
            raise ValueError('duplicate dispatch binding field')
        value[key] = item
    return value


def _name(root, path):
    path = Path(path)
    if not path.is_absolute():
        path = root / path
    try:
        name = path.relative_to(root).as_posix()
    except ValueError:
        raise ValueError('dispatch binding input leaves its physical root') from None
    if (name in ('', '.') or root / name != path
            or any(part in ('', '.', '..', '.git') for part in name.split('/'))):
        raise ValueError('dispatch binding input is not a canonical source name')
    return path, name


def _stamp(value):
    return tuple(getattr(value, name) for name in (
        'st_dev', 'st_ino', 'st_mode', 'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns'))


def _physical(root, path):
    path, name = _name(root, path)
    cursor = path.parent
    while cursor != root:
        if stat.S_ISLNK(cursor.lstat().st_mode):
            raise ValueError('dispatch binding input has a symlink ancestor: ' + name)
        cursor = cursor.parent
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise ValueError('dispatch binding needs one regular physical file: ' + name)
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK)
    try:
        if _stamp(os.fstat(descriptor)) != _stamp(before):
            raise ValueError('dispatch binding descriptor differs from its named input')
        parts = []
        while True:
            raw = os.read(descriptor, 1 << 20)
            if not raw:
                break
            parts.append(raw)
        result = b''.join(parts)
        if (len(result) != before.st_size or _stamp(os.fstat(descriptor)) != _stamp(before)
                or _stamp(path.lstat()) != _stamp(before)):
            raise ValueError('dispatch binding physical input changed during capture')
        return result, stat.S_IMODE(before.st_mode)
    finally:
        os.close(descriptor)


def restore_exact_comparison(raw, runtime):
    """Recover both complete preceding sources; execute neither VM."""
    if pin(raw) != EXACT_COMPARISON_DISPATCH or pin(runtime) != EXACT_COMPARISON_RUNTIME:
        raise ValueError('exact comparison dispatch/runtime sources are mixed or unreviewed')
    if runtime.count(_COMPARISON_RUNTIME_NEW) != 1:
        raise ValueError('exact comparison runtime inverse is not unique')
    prior_runtime = runtime.replace(_COMPARISON_RUNTIME_NEW, _COMPARISON_RUNTIME_OLD, 1)
    prior_dispatch = raw
    for before, after in reversed(_COMPARISON_DISPATCH_EDITS):
        if prior_dispatch.count(after) != 1:
            raise ValueError('exact comparison dispatcher inverse is not unique')
        prior_dispatch = prior_dispatch.replace(after, before, 1)
    if pin(prior_runtime) != RUNTIME_PIN or pin(prior_dispatch) != CURRENT_DISPATCH:
        raise ValueError('exact comparison complete predecessors differ')
    if (prior_runtime.count(_COMPARISON_RUNTIME_OLD) != 1
            or prior_runtime.replace(_COMPARISON_RUNTIME_OLD, _COMPARISON_RUNTIME_NEW, 1) != runtime):
        raise ValueError('exact comparison complete runtime forward replay differs')
    replay = prior_dispatch
    for before, after in _COMPARISON_DISPATCH_EDITS:
        if replay.count(before) != 1:
            raise ValueError('exact comparison dispatcher forward replay is not unique')
        replay = replay.replace(before, after, 1)
    if replay != raw:
        raise ValueError('exact comparison complete dispatcher forward replay differs')
    return prior_dispatch, prior_runtime


def restore_dispatch(raw, runtime, frozen):
    """Invert the sole reviewed hash literal and replay all original bytes."""
    if pin(raw) == EXACT_COMPARISON_DISPATCH or pin(runtime) == EXACT_COMPARISON_RUNTIME:
        raw, runtime = restore_exact_comparison(raw, runtime)
    if (pin(raw) != CURRENT_DISPATCH or pin(runtime) != RUNTIME_PIN
            or pin(frozen) != FIXTURE_PIN):
        raise ValueError('dispatch/runtime binding is mixed or unreviewed')
    value = json.loads(frozen, object_pairs_hook=_pairs)
    if (type(value) is not dict or set(value) != {
            'schema', 'scope', 'source_parent', 'dispatch_path', 'prior_dispatch',
            'current_dispatch', 'runtime_path', 'runtime', 'splice', 'retained_reader',
            'original_authorities_changed', 'original_test_methods_changed',
            'physical_projection_is_current_source', 'current_product_execution_qualified'}
            or value['schema'] != _SCHEMA or value['scope'] != _SCOPE
            or value['source_parent'] != _SOURCE_PARENT or value['dispatch_path'] != DISPATCH
            or value['prior_dispatch'] != PRIOR_DISPATCH
            or value['current_dispatch'] != CURRENT_DISPATCH
            or value['runtime_path'] != RUNTIME or value['runtime'] != RUNTIME_PIN
            or value['retained_reader'] != {'path': READER, **READER_PIN}
            or any(value[name] is not False for name in (
                'original_authorities_changed', 'original_test_methods_changed',
                'physical_projection_is_current_source', 'current_product_execution_qualified'))):
        raise ValueError('dispatch binding complete fixed relation differs')
    splice = value['splice']
    if (type(splice) is not dict or set(splice) != {'offset', 'prior_hex', 'current_hex'}
            or type(splice['offset']) is not int or splice['offset'] < 0
            or type(splice['prior_hex']) is not str or type(splice['current_hex']) is not str):
        raise ValueError('dispatch binding splice domain differs')
    before = bytes.fromhex(splice['prior_hex'])
    after = bytes.fromhex(splice['current_hex'])
    offset = splice['offset']
    if (before.hex() != splice['prior_hex'] or after.hex() != splice['current_hex']
            or before != b'76f184195ffc37dab2e327a2170e0999aa51349b9e1f62475084719d675686f4'
            or after != RUNTIME_PIN['sha256'].encode() or len(before) != 64 or len(after) != 64
            or raw[offset:offset + 64] != after
            or raw[offset - len(b'_RUNTIME_SHA256 = "'):offset] != b'_RUNTIME_SHA256 = "'
            or raw[offset + 64:offset + 66] != b'"\n'):
        raise ValueError('dispatch binding is not the exact source identity literal')
    prior = raw[:offset] + before + raw[offset + 64:]
    if (pin(prior) != PRIOR_DISPATCH
            or prior[:offset] + after + prior[offset + 64:] != raw):
        raise ValueError('dispatch binding whole-file inverse or forward replay differs')
    return prior


def restore_dispatch_test_fixture(raw):
    """Recover only the complete retained fixture; never weaken its assertions."""
    actual = pin(raw)
    if actual == PRIOR_DISPATCH_TEST:
        return raw
    if actual != CURRENT_DISPATCH_TEST:
        raise ValueError('dispatch test fixture is mixed or unreviewed')
    prior = raw
    for before, after, count in reversed(TEST_FIXTURE_EDITS):
        if prior.count(after) != count:
            raise ValueError('dispatch test fixture exact inverse multiplicity differs')
        prior = prior.replace(after, before)
    if pin(prior) != PRIOR_DISPATCH_TEST:
        raise ValueError('dispatch test fixture complete predecessor differs')
    replay = prior
    for before, after, count in TEST_FIXTURE_EDITS:
        if replay.count(before) != count:
            raise ValueError('dispatch test fixture exact forward multiplicity differs')
        replay = replay.replace(before, after)
    if replay != raw:
        raise ValueError('dispatch test fixture complete forward replay differs')
    return prior


class BindingHistory:
    def __init__(self, root, take):
        self.root = Path(root).resolve(strict=True)
        self.take = take
        self.captures = {}
        self._initial = {}
        self._inventory = ()
        self.prior_sources = {}
        self._prior = {}
        self._legacy = None
        self._projection = None
        self._projection_root = None
        self._projected = {}
        self._retained_dispatch = None
        self._retained_test_fixture = None

    def capture(self, path):
        path, name = _name(self.root, path)
        actual, mode = _physical(self.root, path)
        supplied = self.take(path)
        if type(supplied) is not bytes or supplied != actual or _physical(self.root, path) != (actual, mode):
            raise ValueError('dispatch binding callback differs from actual physical input')
        if name in self._initial and self._initial[name] != (actual, mode):
            raise ValueError('dispatch binding physical source changed: ' + name)
        if name in self.captures and self.captures[name] != actual:
            raise ValueError('dispatch binding captured source was relabeled: ' + name)
        if self._inventory and name not in self._inventory:
            raise ValueError('dispatch binding acquired an undeclared late input')
        self._initial[name] = actual, mode
        self.captures[name] = actual
        return actual

    def prior_take(self, path):
        path, name = _name(self.root, path)
        verify_unchanged(self)
        raw = self.capture(path)
        result = self._prior.get(name, raw)
        verify_physical_unchanged(self)
        return result

    def review(self):
        verify_unchanged(self)
        from tools import hia_source8_builder_history as retained
        return {
            'schema': 'hepta.hia.source8-dispatch-binding-review.v1',
            'scope': _SCOPE,
            'physical_root': str(self.root),
            'actual_builder': pin(self.captures[BUILDER]),
            'explicit_prior_builder': pin(self._prior[BUILDER]),
            'introduced_inputs': {name: pin(self.captures[name]) for name in retained.INTRODUCED_INPUTS},
            'retained_introduced_inputs': dict(retained.INTRODUCED_INPUTS),
            'dispatch_binding': {'current': pin(self.captures[DISPATCH]), 'prior': PRIOR_DISPATCH,
                                 'runtime': pin(self.captures[RUNTIME]),
                                 'retained_current': CURRENT_DISPATCH, 'retained_runtime': RUNTIME_PIN,
                                 'fixture': {'path': FIXTURE, **FIXTURE_PIN}},
            'dispatch_test_fixture': {'physical': pin(self.captures[DISPATCH_TEST]),
                                      'retained': PRIOR_DISPATCH_TEST,
                                      'exact_inverse_and_forward': True,
                                      'current_test_execution_qualified': False},
            'complete_physical_sources': {name: {**pin(raw), 'mode': mode}
                for name, (raw, mode) in sorted(self._initial.items())},
            'full_inverse_and_forward_replay': True,
            'retained_reader_and_authorities_unchanged': True,
            'retained_reader_executed_on_separate_data_projection': True,
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_product_execution_qualified': False,
        }


def prepare(root, supplied, *, take=Path.read_bytes):
    if type(supplied) is not dict or set(supplied) != {BUILDER} or pin(supplied[BUILDER]) != BUILDER_PIN:
        raise ValueError('dispatch binding accepts only the complete current builder')
    history = BindingHistory(root, take)
    if (history.capture(history.root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('dispatch binding executing reader differs')
    raw = history.capture(history.root / READER)
    if pin(raw) != READER_PIN:
        raise ValueError('dispatch binding retained reader changed')
    from tools import hia_source8_builder_history as retained
    if (Path(retained.__file__).read_bytes() != raw or retained._EXECUTED_SOURCE != raw
            or retained.SELF != READER or retained.BUILDER != BUILDER
            or retained.CURRENT != BUILDER_PIN or retained.INTRODUCED_INPUTS.get(DISPATCH) != PRIOR_DISPATCH
            or retained.INTRODUCED_INPUTS.get(DISPATCH_TEST) != PRIOR_DISPATCH_TEST):
        raise ValueError('dispatch binding imported another retained reader')
    frozen = history.capture(history.root / FIXTURE)
    runtime = history.capture(history.root / RUNTIME)
    dispatch = history.capture(history.root / DISPATCH)
    previous = restore_dispatch(dispatch, runtime, frozen)
    names = (retained.SELF, retained.FIXTURE, retained.ENGINE, BUILDER, *retained.INTRODUCED_INPUTS)
    for name in names:
        history.capture(history.root / name)
    if history.captures[BUILDER] != supplied[BUILDER]:
        raise ValueError('dispatch binding argument is not its complete physical capture')
    history._retained_dispatch = previous
    history._retained_test_fixture = restore_dispatch_test_fixture(history.captures[DISPATCH_TEST])
    history._projected = {name: (previous if name == DISPATCH else
        history._retained_test_fixture if name == DISPATCH_TEST else history.captures[name])
        for name in names}
    history._projection = TemporaryDirectory(prefix='hia-source8-dispatch-prior-')
    stage = Path(history._projection.name).resolve(strict=True)
    history._projection_root = stage
    try:
        for name, value in history._projected.items():
            target = stage / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(value)
            target.chmod(history._initial[name][1])
        projected, history._legacy = retained.prepare(stage, {BUILDER: supplied[BUILDER]})
        history.prior_sources = dict(projected)
        history._prior = dict(projected)
        history._inventory = tuple(sorted(history._initial))
        verify_unchanged(history)
        return dict(projected), history
    except BaseException:
        history._projection.cleanup()
        raise


def _structure(history):
    from tools import hia_source8_builder_history as retained
    expected = {SELF, FIXTURE, RUNTIME, READER, retained.FIXTURE, retained.ENGINE,
                BUILDER, *retained.INTRODUCED_INPUTS}
    if (type(history) is not BindingHistory or tuple(sorted(history._initial)) != history._inventory
            or set(history._initial) != expected
            or history.captures != {name: row[0] for name, row in history._initial.items()}
            or history.prior_sources != history._prior or set(history._prior) != {BUILDER}
            or pin(history._prior[BUILDER]) != retained.PRIOR
            or type(history._legacy) is not retained.BuilderHistory
            or history._legacy.root != history._projection_root
            or history._projection_root != Path(history._projection.name)
            or history._legacy.prior_sources != history._prior
            or history.captures[SELF] != _EXECUTED_SOURCE
            or pin(history.captures[READER]) != READER_PIN
            or pin(history.captures[BUILDER]) != BUILDER_PIN
            or Path(retained.__file__).read_bytes() != history.captures[READER]
            or retained._EXECUTED_SOURCE != history.captures[READER]):
        raise ValueError('dispatch binding complete current/prior custody differs')
    previous = restore_dispatch(history.captures[DISPATCH], history.captures[RUNTIME], history.captures[FIXTURE])
    retained_test = restore_dispatch_test_fixture(history.captures[DISPATCH_TEST])
    if (previous != history._retained_dispatch or retained_test != history._retained_test_fixture
            or history._projected != {
            name: (previous if name == DISPATCH else retained_test if name == DISPATCH_TEST
                   else history.captures[name])
            for name in (retained.SELF, retained.FIXTURE, retained.ENGINE, BUILDER, *retained.INTRODUCED_INPUTS)}
            or history._legacy.captures != history._projected):
        raise ValueError('dispatch binding predecessor projection was changed or relabeled')


def verify_unchanged(history):
    _structure(history)
    for name in history._inventory:
        history.capture(history.root / name)
    from tools import hia_source8_builder_history as retained
    retained.verify_unchanged(history._legacy)
    verify_physical_unchanged(history)


def verify_physical_unchanged(history):
    """No supplied callback runs after the complete final physical reread."""
    _structure(history)
    from tools import hia_source8_builder_history as retained
    retained.verify_physical_unchanged(history._legacy)
    for name in history._inventory:
        if _physical(history.root, history.root / name) != history._initial[name]:
            raise ValueError('dispatch binding actual input changed after the final callback: ' + name)
    if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('dispatch binding executed source changed after its final callback')
