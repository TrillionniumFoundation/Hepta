"""Run the unchanged v1 methods only on explicitly reconstructed F5 data.

These are compatibility observations.  Current v2 custody is exercised by
test_hia_merge_source_history_v2; neither scope grants product qualification.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tools import hia_current_source_generation as generation
from tools import hia_merge_source_history as legacy
from tools import hia_merge_source_history_v2 as current
from tests import test_hia_merge_source_history as original

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tests/test_hia_merge_source_history_v1_compat.py'
ORIGINAL = 'tests/test_hia_merge_source_history.py'
ORIGINAL_PIN = {'bytes': 28296,
    'sha256': 'b6aa2def4d15655a4734b0502e1cc4af767167662b08735826603c86ae7fc3d3'}
OLD_READER_PIN = {'bytes': 27892,
    'sha256': '08deefec4b07770107aa55bdf585a51976f8913bced96c42576d2797fe693330'}
OLD_FIXTURE_PIN = {'bytes': 1085174,
    'sha256': '652b8b08105ba151e1dc603519462a499125e34944f6fca0a33aad089ee032bf'}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def _names():
    from tools import hia_additive_caller_gate_history as gates
    from tests.test_hia_retained393_store_sources import NAMES
    return tuple(sorted({SELF, ORIGINAL, legacy.SELF, legacy.FIXTURE,
        *generation.QUALIFIER_DOMAIN_INPUTS, *generation.RETAINED_STORE_CURRENT,
        *generation.UNIFIED393_CURRENT, *gates.SOURCES, *NAMES,
        generation.COMPONENT_ENTRY, generation.SCOPED_READER,
        generation.STORE_TEST_ENTRY}))


def _forward_old(prior, row):
    reverse = {
        'current': row['prior'], 'prior': row['current'],
        'prefix_bytes': row['prefix_bytes'], 'suffix_bytes': row['suffix_bytes'],
        'current_middle': row['prior_middle'], 'prior_middle': row['current_middle'],
    }
    restored = legacy.predecessor(prior, reverse)
    if legacy.predecessor(restored, row) != prior:
        raise ValueError('v1 compatibility lost its complete forward and inverse relation')
    return restored


@contextmanager
def compatibility_root(root):
    """Hold current bytes separately while exposing complete old data endpoints."""
    with current.retained_source_root(root, names=_names()) as (_, outer_review, held):
        if (held.capture(held.root / SELF) != _EXECUTED_SOURCE
                or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
                or current.pin(held.captures[ORIGINAL]) != ORIGINAL_PIN
                or Path(original.__file__).resolve().read_bytes() != held.captures[ORIGINAL]
                or current.pin(held.captures[legacy.SELF]) != OLD_READER_PIN
                or current.pin(held.captures[legacy.FIXTURE]) != OLD_FIXTURE_PIN
                or legacy.MAXIMUM_ENTRIES != 96):
            raise ValueError('v1 compatibility changed its original methods or reader')
        legacy._loaded(held)
        old = legacy.relation(held.captures[legacy.FIXTURE])
        new = current.relation(held.captures[current.FIXTURE])
        if (len(old['entries']) != 75
                or not set(old['entries']) <= set(new['entries'])
                or old['unchanged_readers'] != new['unchanged_readers']
                or any(row['prior'] != new['entries'][name]['prior']
                       for name, row in old['entries'].items())):
            raise ValueError('v1 compatibility changed an old complete D endpoint')
        projected = {}
        for name, raw in held.captures.items():
            if name in new['entries']:
                raw = current.predecessor(raw, new['entries'][name])
            if name in old['entries']:
                raw = _forward_old(raw, old['entries'][name])
            projected[name] = (raw, held._initial[name][1])
        if current.pin(projected[generation.SERVICE][0]) != generation.MERGED_SERVICE:
            raise ValueError('v1 compatibility did not reconstruct its exact service')
        with TemporaryDirectory(prefix='hia-merged-v1-compatible-data-') as directory:
            stage = Path(directory).resolve(strict=True)
            stage.chmod(0o700)
            staged = generation.PhysicalHistory(stage, Path.read_bytes)
            for name, (raw, mode) in sorted(projected.items()):
                path = stage / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
                path.chmod(mode)
                if staged.capture(path) != raw:
                    raise ValueError('v1 compatibility publication changed its data')
            sealed_rows = tuple(sorted(staged._initial.items()))
            sealed_identities = tuple(sorted(staged._identities.items()))
            bindings = (staged, staged.root, staged.take, staged.captures,
                        staged._initial, staged._identities)
            review = {
                'schema': 'hepta.hia.merged-source-v1-compatibility.v1',
                'scope': 'OLD_V1_METHODS_ON_RECONSTRUCTED_F5_DATA_ENDPOINTS',
                'physical_current_root': str(held.root),
                'comparison_root': str(stage),
                'original_methods': {'path': ORIGINAL, **ORIGINAL_PIN},
                'old_relation': {'path': legacy.FIXTURE, **OLD_FIXTURE_PIN},
                'current_relation': {'path': current.FIXTURE,
                                     **current.pin(held.captures[current.FIXTURE])},
                'old_entries': len(old['entries']),
                'complete_D_inverse_and_old_forward_verified': True,
                'current_executing_source_reader': generation.pin(
                    projected[generation.SELF][0]),
                'comparison_files': {name: {**current.pin(raw), 'mode': mode}
                                     for name, (raw, mode) in sorted(projected.items())},
                'old_method_bodies_modified': False,
                'comparison_is_current_source': False,
                'current_product_execution_qualified': False,
                'whole_native_stack_qualified': False,
            }
            frozen_review = json.dumps(review, sort_keys=True)
            try:
                yield stage, review, held
            finally:
                if (json.dumps(review, sort_keys=True) != frozen_review
                        or tuple(sorted(staged._initial.items())) != sealed_rows
                        or tuple(sorted(staged._identities.items())) != sealed_identities
                        or staged.captures != {name: row[0] for name, row in sealed_rows}
                        or any(actual is not before for actual, before in zip(
                            (staged, staged.root, staged.take, staged.captures,
                             staged._initial, staged._identities), bindings, strict=True))
                        or {p.relative_to(stage).as_posix() for p in stage.rglob('*')
                            if not stat.S_ISDIR(p.lstat().st_mode)} != set(projected)):
                    raise ValueError('v1 compatibility data or metadata was relabelled')
                for name, (raw, mode) in sealed_rows:
                    if staged.capture(stage / name) != raw:
                        raise ValueError('v1 compatibility data changed')
                generation._terminal_physical(staged)
                current.verify_unchanged(held)
                if (_EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE
                        or Path(original.__file__).resolve().read_bytes() != held.captures[ORIGINAL]
                        or json.dumps(review, sort_keys=True) != frozen_review
                        or tuple(sorted(staged._initial.items())) != sealed_rows
                        or tuple(sorted(staged._identities.items())) != sealed_identities
                        or staged.captures != {name: row[0] for name, row in sealed_rows}
                        or any(actual is not before for actual, before in zip(
                            (staged, staged.root, staged.take, staged.captures,
                             staged._initial, staged._identities), bindings, strict=True))):
                    raise ValueError('v1 compatibility changed after its terminal reads')


class _CompatibilitySuite(unittest.TestSuite):
    def run(self, result, debug=False):
        with compatibility_root(ROOT) as (stage, review, held):
            original_root = original.ROOT
            try:
                with patch.object(original, 'ROOT', stage):
                    try:
                        return super().run(result, debug)
                    finally:
                        if original.ROOT != stage:
                            raise ValueError('v1 compatibility methods replaced their data root')
            finally:
                if original.ROOT != original_root:
                    raise ValueError('v1 compatibility did not restore the caller root')


def load_tests(loader, tests, pattern):
    selected = loader.loadTestsFromModule(original)
    if loader.errors or selected.countTestCases() != 25:
        raise ValueError('v1 compatibility did not select all 25 unchanged methods')
    return _CompatibilitySuite(selected)
