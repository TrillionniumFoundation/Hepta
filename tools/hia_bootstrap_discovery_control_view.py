"""Authenticate current discovery sources before fixed-domain reference runs.

Preparation here is data only. The unchanged carrier reader remains responsible
for the original reference execution view and all of its fixed pins.
"""
from __future__ import annotations
from contextlib import contextmanager
from copy import deepcopy
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import hia_bootstrap_discovery_source_history as discovery
from tools import hia_bootstrap_source_history as fixed

SELF = 'tools/hia_bootstrap_discovery_control_view.py'
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
_EXECUTED_MODE = stat.S_IMODE(_EXECUTED_PATH.lstat().st_mode)


def _loaded(rows=None):
    actual = {}
    carrier._read(_EXECUTED_PATH.parents[1], SELF, Path.read_bytes, actual)
    if actual[SELF] != (_EXECUTED_SOURCE, _EXECUTED_MODE):
        raise ValueError('discovery control preparation changed after import')
    if rows is not None and rows.get(SELF) != actual[SELF]:
        raise ValueError('discovery control preparation differs from selected physical source')


@contextmanager
def predecessor_view(root, *, extra_inputs=(), take=Path.read_bytes):
    root = Path(root).resolve(strict=True)
    _loaded()
    _historical, proof, saved = discovery.capture(root, take=take)
    if type(saved) is not discovery._Capture:
        raise ValueError('current discovery preparation requires its complete current capture')
    physical = dict(saved.rows)
    if type(extra_inputs) is not tuple or len(extra_inputs) != len(set(extra_inputs)):
        raise ValueError('discovery control extra inputs must be an explicit unique tuple')
    for name in (SELF, *extra_inputs):
        carrier._read(root, name, take, physical)
    _loaded(physical)
    discovery.unchanged(root, saved)
    carrier._verify_physical_view(root, physical)
    relation = discovery._relation(saved[discovery.RELATION])
    prepared = dict(physical)
    for name, row in relation['entries'].items():
        raw, mode = physical[name]
        if fixed.identity(raw) != row['current']:
            raise ValueError('discovery control current successor differs')
        prior = fixed._record(raw, row['record'])
        if fixed.identity(prior) != row['prior']:
            raise ValueError('discovery control complete predecessor differs')
        prepared[name] = (prior, mode)
    report = {'schema': 'hepta.hia.discovery-fixed-control-preparation.v2',
              'scope': 'AUTHENTICATED_CURRENT_SOURCE_TO_FIXED_D_REFERENCE_DOMAIN',
              'current_graph_qualified': False, 'whole_native_stack_qualified': False,
              'current_semantics_qualified': False,
              'source_successor': {name: deepcopy(proof['source_successor'][name]) for name in
                  ('schema', 'scope', 'fixture', 'fixed_reader', 'entries',
                   'complete_inverse_verified', 'complete_forward_replay_verified',
                   'complete_fixed_prior_group_admitted')},
              'actual_current_before': carrier._pins(physical),
              'fixed_D_view': carrier._pins(prepared)}
    expected_report = deepcopy(report)
    with TemporaryDirectory(prefix='hia-discovery-fixed-domain-') as directory:
        stage = Path(directory).resolve()
        for name, (raw, mode) in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
        original, prior_proof, prior_saved = fixed.capture(stage)
        if (fixed.identity(original) != fixed.HISTORICAL
                or fixed.identity(prior_saved[fixed.SOURCE]) != fixed.CURRENT_SERVICE
                or prior_proof['current_source_preparation']['current_semantics_qualified'] is not False):
            raise ValueError('discovery control view lost its complete fixed domain')
        fixed.unchanged(stage, prior_saved)
        carrier._verify_original_view(stage, prepared)
        try:
            yield stage, report
        finally:
            fixed.unchanged(stage, prior_saved)
            carrier._verify_original_view(stage, prepared)
            discovery.unchanged(root, saved)
            # This final pass uses no supplied callback and immutable local rows.
            carrier._verify_physical_view(root, physical)
            _loaded(physical)
            if report != expected_report:
                raise ValueError('discovery control source relation or qualification scope changed')
            report['actual_current_after'] = carrier._pins(physical)
            report['actual_and_prepared_unchanged'] = True


@contextmanager
def original_view(root, destination, *, take=Path.read_bytes):
    root = Path(root).resolve(strict=True)
    destination = Path(destination).absolute()
    if (destination.exists() or destination.is_symlink()
            or destination.resolve().is_relative_to(root)):
        raise ValueError('discovery original entry needs a new view outside its source')
    observed = {}
    raw = carrier._read(root, fixed.SOURCE, take, observed)
    if fixed.identity(raw) == fixed.CURRENT_SERVICE:
        with carrier.original_view(root, destination, take=take) as result:
            yield result
        return
    with predecessor_view(root, take=take) as (stage, relation):
        with carrier.original_view(stage, destination) as (source, report, history):
            report['physical_current_scope'] = 'FIXED_D_DATA_VIEW'
            report['actual_discovery_preparation'] = relation
            yield source, report, history
