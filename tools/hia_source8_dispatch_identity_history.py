"""Exact source history for dispatch membership that does not read foreign metadata.

The changed dispatcher and its added refusal-order regression remain physical
inputs. Whole predecessor buffers are reconstructed and forward-replayed into a
private data projection before the unchanged independent-dispatch reader runs.
This relation qualifies source custody only; it supplies no execution result.
"""
from __future__ import annotations

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import hia_source8_independent_dispatch_history as retained

SELF = 'tools/hia_source8_dispatch_identity_history.py'
FIXTURE = 'tests/fixtures/hia_source8_dispatch_identity_history_v1.json'
FIXTURE_PIN = {'bytes': 9632, 'sha256': '65f5cba50c81e4ea3f7468fea78823ccf4dfd11d7dd8ddc8976c562b23a696a4'}
READER = 'tools/hia_source8_independent_dispatch_history.py'
ENGINE = 'tools/hia_frozen_component_sources.py'
BUILDER = 'tools/build_hia_service_bootstrap.py'
BUILDER_PRIOR = {'bytes': 30952, 'sha256': 'd0e5f770166ed9bfb7834ccc1834404d50b1f2b7ff4e1b6172ca113813ce03f8'}
DISPATCH = 'hepta/hia_program_runtime_dispatch.py'
DISPATCH_TEST = 'tests/test_hia_program_runtime_dispatch.py'
CURRENT = {
    DISPATCH: {'bytes': 25956, 'sha256': '96c0bd2f51469d52cde8710079be6fd9cee338cdfe6c8f2c153e7d51cf111402'},
    DISPATCH_TEST: {'bytes': 27351, 'sha256': '2d0b7fabf13705349b87acbfa2c85a71c6ac5fc0067604789ac83cf37bded2a9'},
}
PRIOR = {
    DISPATCH: {'bytes': 25625, 'sha256': '0031f9f93d212b4aba49f68a2d025d8a20cebaff2bc60ce6b4aadf38830c0df2'},
    DISPATCH_TEST: {'bytes': 24923, 'sha256': 'bbdd0d3fd5e2adda55b60b178e4c1895fbd69ddc701a0b837c36ac48c4477bb2'},
}
AUTHORITIES = {
    READER: {'bytes': 14914, 'sha256': '5bd6922fbaef2fd1554722b47537619c17e044bb9b0f40852db6298e5dae6da8'},
    'tests/fixtures/hia_source8_independent_dispatch_history_v1.json': {'bytes': 18365, 'sha256': 'da275c073aa0533366427ced4c5eb60c18f8b4d00d37c48151a0c33389ec1adf'},
    'tools/hia_source8_dispatch_binding_history.py': {'bytes': 17986, 'sha256': '05ae792931ef8ce76bdc4e6233871e79333e49046ea219f7f21bf2288e5d801f'},
    'tests/fixtures/hia_source8_dispatch_runtime_binding_v1.json': {'bytes': 1239, 'sha256': 'e262e7e4a1da8f35a13bd96e6b393709c87c53222321c5c4dca2ebf71872d1bc'},
    'hepta/hia_program_runtime.py': {'bytes': 52550, 'sha256': '639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca'},
    'tools/hia_source8_builder_history.py': {'bytes': 10320, 'sha256': '917d3cec041891638f71f48ac931bbf3a7476ff297a062070d1dbc5d3afc185f'},
    'tests/fixtures/hia_source8_builder_successor_v1.json': {'bytes': 1892, 'sha256': '9cd63e6395238b5e0c8874649ac3969a2203cfc83d5a6c553cced4ae4f6825b1'},
    ENGINE: {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'},
    BUILDER: {'bytes': 31169, 'sha256': 'f2ebc4b904ad8b34ff4dac8cb9268edfcb7cf71279ce217d536fbd894648dbc6'},
    'tests/hia_runtime_dispatch_source_history.py': {'bytes': 4743, 'sha256': '6dbb1a3eb0f6790193335164a5992a35901d3a256be979644cd57f21fad2fa13'},
    'tests/fixtures/hia_runtime_dispatch_observer_successor_v1.json': {'bytes': 957, 'sha256': '58ec792c5147a85082000a8c5f7337210a3d2fa2926d3d697acf06f74b9f7883'},
}
_SCHEMA = 'hepta.hia.source8-dispatch-identity-history.v1'
_SCOPE = 'EXPLICIT_SOURCE8_DISPATCH_IDENTITY_SOURCE_HISTORY_ONLY'
_RETAINED_COMMIT = 'e7f3559e0ae85f8a68a815d1a11151eab2b49fed'
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
pin = retained.pin


def restore_sources(sources, frozen):
    """Invert both exact current files and replay every splice forward."""
    if (type(sources) is not dict or set(sources) != set(CURRENT)
            or any(pin(sources[name]) != expected for name, expected in CURRENT.items())
            or pin(frozen) != FIXTURE_PIN):
        raise ValueError('dispatch identity history is mixed or unreviewed')
    value = json.loads(frozen, object_pairs_hook=retained._pairs)
    claims = ('retained_test_methods_changed', 'original_fixed_authorities_changed',
              'physical_projection_is_current_source', 'current_product_execution_qualified',
              'current_test_execution_qualified')
    if (type(value) is not dict or set(value) != {
            'schema', 'scope', 'retained_source_commit', 'files', 'retained_authorities', *claims}
            or value['schema'] != _SCHEMA or value['scope'] != _SCOPE
            or value['retained_source_commit'] != _RETAINED_COMMIT
            or value['retained_authorities'] != AUTHORITIES
            or type(value['files']) is not dict or set(value['files']) != set(CURRENT)
            or any(value[name] is not False for name in claims)):
        raise ValueError('dispatch identity complete fixed relation differs')
    from tools import hia_frozen_component_sources as engine
    if pin(Path(engine.__file__).read_bytes()) != AUTHORITIES[ENGINE]:
        raise ValueError('dispatch identity imported another inverse engine')
    return {name: engine.history_inverse(sources[name], value['files'][name], PRIOR[name])
            for name in CURRENT}


class DispatchIdentityHistory(retained.IndependentDispatchHistory):
    """Reuse the fixed retained reader's descriptor and callback capture checks."""

    def prior_take(self, path):
        path, name = retained._name(self.root, path)
        verify_unchanged(self)
        raw = self.capture(path)
        value = self._prior.get(name, raw)
        verify_physical_unchanged(self)
        return value

    def review(self):
        verify_unchanged(self)
        return {
            'schema': 'hepta.hia.source8-dispatch-identity-review.v1',
            'scope': _SCOPE,
            'physical_root': str(self.root),
            'actual_builder': pin(self.captures[BUILDER]),
            'explicit_prior_builder': pin(self._prior[BUILDER]),
            'actual_dispatch_sources': {name: pin(self.captures[name]) for name in CURRENT},
            'retained_dispatch_sources': {name: pin(raw) for name, raw in self._restored.items()},
            'retained_authorities': {name: pin(self.captures[name]) for name in AUTHORITIES},
            'retained_independent_history': self._legacy.review(),
            'complete_physical_sources': {name: {**pin(raw), 'mode': mode}
                for name, (raw, mode) in sorted(self._initial.items())},
            'full_inverse_and_forward_replay': True,
            'retained_reader_and_authorities_unchanged': True,
            'retained_reader_executed_on_separate_data_projection': True,
            'physical_capture_rewritten': False,
            'prior_projection_is_physical_source': False,
            'current_test_execution_qualified': False,
            'current_product_execution_qualified': False,
        }


def _close(history):
    while history is not None:
        projection = getattr(history, '_projection', None)
        inner = getattr(history, '_legacy', None)
        if projection is not None:
            projection.cleanup()
        history = inner


def prepare(root, supplied, *, take=Path.read_bytes):
    if (type(supplied) is not dict or set(supplied) != {BUILDER}
            or pin(supplied[BUILDER]) != AUTHORITIES[BUILDER]):
        raise ValueError('dispatch identity accepts only its complete current builder')
    h = DispatchIdentityHistory(root, take)
    if h.capture(h.root / SELF) != _EXECUTED_SOURCE or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('dispatch identity executing reader differs')
    frozen = h.capture(h.root / FIXTURE)
    for name, expected in AUTHORITIES.items():
        if pin(h.capture(h.root / name)) != expected:
            raise ValueError('dispatch identity retained authority differs: ' + name)
    if (Path(retained.__file__).read_bytes() != h.captures[READER]
            or retained._EXECUTED_SOURCE != h.captures[READER]
            or retained.CURRENT != PRIOR):
        raise ValueError('dispatch identity imported another retained independent reader')
    h._restored = restore_sources({name: h.capture(h.root / name) for name in CURRENT}, frozen)
    if h.captures[BUILDER] != supplied[BUILDER]:
        raise ValueError('dispatch identity argument is not its actual builder capture')
    h._projected = {name: h.captures[name] for name in AUTHORITIES} | h._restored
    h._projection = TemporaryDirectory(prefix='hia-source8-dispatch-identity-prior-')
    h._projection_root = Path(h._projection.name).resolve(strict=True)
    try:
        for name, raw in h._projected.items():
            target = h._projection_root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as stream:
                stream.write(raw)
            target.chmod(h._initial[name][1])
        projected, h._legacy = retained.prepare(h._projection_root, supplied)
        h.prior_sources = dict(projected)
        h._prior = dict(projected)
        h._inventory = tuple(sorted(h._initial))
        verify_unchanged(h)
        return dict(projected), h
    except BaseException:
        _close(h)
        raise


def _structure(h):
    expected = {SELF, FIXTURE, *AUTHORITIES, *CURRENT}
    if (type(h) is not DispatchIdentityHistory or set(h._initial) != expected
            or tuple(sorted(h._initial)) != h._inventory
            or h.captures != {name: row[0] for name, row in h._initial.items()}
            or h.prior_sources != h._prior or set(h._prior) != {BUILDER}
            or pin(h._prior[BUILDER]) != BUILDER_PRIOR
            or h.captures[SELF] != _EXECUTED_SOURCE
            or any(pin(h.captures[name]) != expected for name, expected in AUTHORITIES.items())
            or type(h._legacy) is not retained.IndependentDispatchHistory
            or h._legacy.root != h._projection_root
            or h._projection_root != Path(h._projection.name)
            or h._legacy.prior_sources != h._prior
            or Path(retained.__file__).read_bytes() != h.captures[READER]
            or retained._EXECUTED_SOURCE != h.captures[READER]
            or retained.CURRENT != PRIOR):
        raise ValueError('dispatch identity complete current/prior custody differs')
    restored = restore_sources({name: h.captures[name] for name in CURRENT}, h.captures[FIXTURE])
    if (h._restored != restored
            or h._projected != {name: h.captures[name] for name in AUTHORITIES} | restored
            or h._legacy.captures != h._projected):
        raise ValueError('dispatch identity private predecessor was changed or relabeled')


def verify_unchanged(history):
    _structure(history)
    for name in history._inventory:
        history.capture(history.root / name)
    retained.verify_unchanged(history._legacy)
    verify_physical_unchanged(history)


def verify_physical_unchanged(history):
    """End all caller callbacks before checking every physical projection."""
    _structure(history)
    retained.verify_physical_unchanged(history._legacy)
    for name in history._inventory:
        if retained._physical(history.root, history.root / name) != history._initial[name]:
            raise ValueError('dispatch identity actual input changed after final take: ' + name)
    if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('dispatch identity executed reader changed after final take')
