"""Bind current discovery source to the unchanged historical Bootstrap reader.

The original reader and fixtures remain physical, byte-exact inputs. Complete
successor files are inverted only in a private data view. No predecessor
service or adapter module is imported or executed by this preparation.
Historical observations do not qualify the new discovery behavior.
"""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from tools import hia_bootstrap_source_history as fixed
from tools import hia_bootstrap_carrier_predecessor as carrier

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_bootstrap_discovery_source_history.py'
RELATION = 'tests/fixtures/hia_bootstrap_discovery_successor_v2.json'
RELATION_PIN = {'bytes': 23372, 'sha256': 'fc0d2e7ef7b4615354ccc8504f47222960ce487675841f9dce133d16edadaa63',
                'git_blob': 'f41ecdf27d150140143898aea81b1cdb295c4241'}
GENERATOR = 'tools/generate_hia_bootstrap_discovery_history_v2.py'
FIXED_READER_SHA256 = '705ef96364a4a6f2f6a93c2983719f59b1c92764c591cb571a66e755367c9775'
SCHEMA = 'hepta.hia.bootstrap-discovery-source-successor.v2'
SCOPE = 'HISTORICAL_FIVE_BODY_COMPATIBILITY_WITH_EXPLICIT_CURRENT_DISCOVERY'
PREDECESSOR_COMMIT = 'd5e29598a4834e65e283099c20b3cfb6cb69c0e2'
ADAPTER = 'hepta/hia_service_bootstrap_native.py'
PREPARATION = 'tests/hia_behavior_original_preparation.py'
APPROVED_INPUTS = (
    'hepta/hia_agent_discovery_native.py',
    'hepta/hia_agent_describe_answer_native.py',
    'tools/generate_hia_agent_discovery.py',
    'examples/hia_bootstrap/agent_discovery.hepta',
    'examples/hia_bootstrap/agent_describe_answer.hepta',
    'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
    'tests/test_hia_service_bootstrap_discovery.py',
    'tests/test_hia_agent_tool_discovery.py',
    'tools/generate_hia_bootstrap_discovery_history.py',
    'tests/fixtures/hia_bootstrap_discovery_successor_v1.json',
    'tools/hia_bootstrap_discovery_control_view.py',
)

# The old four-file controls still load the actual old HELPER in their explicit
# legacy stage. Only current physical inputs use this additional reader.
SOURCE, HELPER, FIXTURE = fixed.SOURCE, fixed.HELPER, fixed.FIXTURE
SUCCESSOR_FIXTURE, FIXTURE_PIN, SUCCESSOR_PIN = fixed.SUCCESSOR_FIXTURE, fixed.FIXTURE_PIN, fixed.SUCCESSOR_PIN
BEHAVIOR_READER, BEHAVIOR_FIXTURE = fixed.BEHAVIOR_READER, fixed.BEHAVIOR_FIXTURE
CURRENT, LIVE_CURRENT, HISTORICAL, METHODS = fixed.CURRENT, fixed.LIVE_CURRENT, fixed.HISTORICAL, fixed.METHODS
CURRENT_SERVICE = {'bytes': 280037, 'sha256': 'dab69c23852ed03c337fe44ff9eeb77086a97bc9931d0f9856f850229464c5cf',
                   'git_blob': 'c24350923565199d523bf1bb7771edcb571367ba'}
CURRENT_ADAPTER = {'bytes': 48141, 'sha256': '92e57506c8a7c763f736629d864ec39c9582006ac07c4d51a3634eedb3374ebf',
                   'git_blob': 'f2f16945532fc9555f778db5bfd3b9647f433d53'}
PRIOR_ADAPTER = {'bytes': 47459, 'sha256': '728f0dd36e2c0fee43bf0e1912444f7aec4c0fda80aacdfff90084eb0f9b74fa',
                 'git_blob': '28385d4174054baecef997be484d32791229527f'}
CURRENT_PREPARATION = {'bytes': 4536, 'sha256': '4d8b4a0d13f49960b92b762c353b95403fe0684d89df8ce58bf8b7e56c6abc81',
                       'git_blob': '62afa27748650faf8a1b226d2101c3e9856358ee'}
identity, restore = fixed.identity, fixed.restore
complete_code_digest, code_bindings = fixed.complete_code_digest, fixed.code_bindings
_EXECUTED_PATH = Path(__file__).resolve()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def _loaded(captures=None):
    if (not stat.S_ISREG(_EXECUTED_PATH.lstat().st_mode)
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('Bootstrap discovery source reader changed after import')
    old_path = Path(fixed.__file__)
    if (not stat.S_ISREG(old_path.lstat().st_mode)
            or old_path.read_bytes() != fixed._EXECUTED_SOURCE
            or sha256(fixed._EXECUTED_SOURCE).hexdigest() != FIXED_READER_SHA256):
        raise ValueError('Bootstrap original source reader changed after import')
    if captures is not None and (captures[SELF][0] != _EXECUTED_SOURCE
                                or captures[HELPER][0] != fixed._EXECUTED_SOURCE):
        raise ValueError('Bootstrap discovery captured reader differs from its executing source')


def _relation(raw):
    if identity(raw) != RELATION_PIN:
        raise ValueError('Bootstrap discovery complete successor relation differs')
    value = json.loads(raw, object_pairs_hook=carrier._pairs)
    if (type(value) is not dict
            or set(value) != {'schema', 'scope', 'predecessor_commit', 'entries',
                              'approved_inputs', 'generator', 'qualification_granted'}
            or value['schema'] != SCHEMA or value['scope'] != SCOPE
            or value['predecessor_commit'] != PREDECESSOR_COMMIT
            or value['qualification_granted'] is not False
            or set(value['entries']) != {SOURCE, ADAPTER, PREPARATION}
            or set(value['approved_inputs']) != set(APPROVED_INPUTS)
            or value['generator']['path'] != GENERATOR):
        raise ValueError('Bootstrap discovery successor scope differs')
    for name, previous, current in ((SOURCE, fixed.CURRENT_SERVICE, CURRENT_SERVICE),
                                     (ADAPTER, PRIOR_ADAPTER, CURRENT_ADAPTER),
                                     (PREPARATION, carrier.PREPARATION_CURRENT, CURRENT_PREPARATION)):
        row = value['entries'][name]
        if set(row) != {'prior', 'current', 'record'} or row['prior'] != previous or row['current'] != current:
            raise ValueError('Bootstrap discovery successor endpoints differ')
    return value


def _ports(raw):
    return {node.name: ast.dump(node, include_attributes=False)
            for node in ast.parse(raw).body if isinstance(node, ast.FunctionDef)
            and node.name.startswith('_service_bootstrap_literal_')}


class _Capture(dict):
    def __init__(self, root, rows, prior_service):
        super().__init__((name, raw) for name, (raw, mode) in rows.items())
        self.root = root
        self.rows = dict(rows)
        self.initial = dict(self)
        self.prior_service = prior_service


def unchanged(root, saved, *, take=Path.read_bytes):
    if type(saved) is not _Capture:
        if type(saved) is dict and SOURCE in saved and identity(saved[SOURCE]) == CURRENT_SERVICE:
            raise ValueError('Bootstrap discovery terminal capture lost its concrete identity')
        return fixed.unchanged(root, saved, take=take)
    root = Path(root).resolve()
    _loaded()
    if type(saved.rows) is not dict or type(saved.initial) is not dict:
        raise ValueError('Bootstrap discovery capture metadata is not its original concrete mapping')
    expected_rows, expected_capture = dict(saved.rows), dict(saved)
    expected_initial = dict(saved.initial)
    expected_root, expected_prior = saved.root, saved.prior_service
    if (root != expected_root or expected_capture != expected_initial
            or set(expected_capture) != set(expected_rows)
            or identity(expected_prior) != LIVE_CURRENT
            or identity(expected_capture[SOURCE]) != CURRENT_SERVICE
            or identity(expected_capture[ADAPTER]) != CURRENT_ADAPTER
            or identity(expected_capture[PREPARATION]) != CURRENT_PREPARATION
            or identity(expected_capture[RELATION]) != RELATION_PIN):
        raise ValueError('Bootstrap discovery physical capture inventory or predecessor changed')
    observed = {}
    for name, raw in expected_capture.items():
        carrier._read(root, name, take, observed)
        if observed[name] != expected_rows[name] or observed[name][0] != raw:
            raise ValueError('Bootstrap discovery physical source or mode changed: ' + name)
    # No supplied callback may modify an earlier member after its comparison.
    final = {}
    for name, row in expected_rows.items():
        carrier._read(root, name, Path.read_bytes, final)
        if final[name] != row:
            raise ValueError('Bootstrap discovery source changed after capture callbacks: ' + name)
    if (dict(saved) != expected_capture or saved.rows != expected_rows
            or saved.initial != expected_initial or saved.root != expected_root
            or saved.prior_service != expected_prior):
        raise ValueError('Bootstrap discovery capture metadata changed during terminal verification')
    _loaded(final)


def current_service_predecessor(saved):
    if type(saved) is not _Capture:
        return fixed.current_service_predecessor(saved)
    unchanged(saved.root, saved)
    return saved.prior_service


def capture(root, *, take=Path.read_bytes):
    root = Path(root).resolve()
    _loaded()
    rows = {}
    physical = carrier._read(root, SOURCE, take, rows)
    if identity(physical) != CURRENT_SERVICE:
        return fixed.capture(root, take=take)
    for name in (SELF, RELATION, GENERATOR, HELPER, FIXTURE, SUCCESSOR_FIXTURE,
                 BEHAVIOR_READER, BEHAVIOR_FIXTURE, carrier.SELF, carrier.FIXTURE):
        carrier._read(root, name, take, rows)
    _loaded(rows)
    value = _relation(rows[RELATION][0])
    if value['generator'] != {'path': GENERATOR, **identity(rows[GENERATOR][0])}:
        raise ValueError('Bootstrap discovery relation generator differs')
    if identity(rows[BEHAVIOR_FIXTURE][0]) != fixed.BEHAVIOR_FIXTURE_PIN:
        raise ValueError('Bootstrap fixed complete behavior fixture differs')
    behavior = json.loads(rows[BEHAVIOR_FIXTURE][0], object_pairs_hook=carrier._pairs)
    for name in (*behavior['stage_files'], *carrier.RELATED_INPUTS, *APPROVED_INPUTS):
        carrier._read(root, name, take, rows)
    for name, expected in value['approved_inputs'].items():
        if identity(rows[name][0]) != expected:
            raise ValueError('Bootstrap discovery approved input changed: ' + name)
    prepared = dict(rows)
    for name, row in value['entries'].items():
        if identity(rows[name][0]) != row['current']:
            raise ValueError('Bootstrap discovery complete successor changed: ' + name)
        old = fixed._record(rows[name][0], row['record'])
        if identity(old) != row['prior']:
            raise ValueError('Bootstrap discovery inverse lost its complete predecessor')
        prepared[name] = (old, rows[name][1])
    current_ports, prior_ports = _ports(physical), _ports(prepared[SOURCE][0])
    if len(current_ports) != 40 or current_ports != prior_ports:
        raise ValueError('Bootstrap discovery changed a historical literal import port')
    with TemporaryDirectory(prefix='hia-bootstrap-discovery-prior-') as directory:
        stage = Path(directory).resolve()
        for name, (raw, mode) in prepared.items():
            path = stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as stream:
                stream.write(raw)
            path.chmod(mode)
        historical, old_proof, old_saved = fixed.capture(stage)
        fixed.graph_bindings(old_saved[SOURCE], historical)
        prior_service = fixed.current_service_predecessor(old_saved)
        fixed.unchanged(stage, old_saved)
        checked = {}
        for name, row in prepared.items():
            carrier._read(stage, name, Path.read_bytes, checked)
            if checked[name] != row:
                raise ValueError('Bootstrap discovery private data view changed')
    saved = _Capture(root, rows, prior_service)
    unchanged(root, saved, take=take)
    proof = deepcopy(old_proof)
    proof['schema'] = 'hepta.hia.bootstrap-historical-source-admission.v5'
    proof['physical_source'] = {'path': SOURCE, **CURRENT_SERVICE}
    proof['reader'] = {'path': SELF, **identity(rows[SELF][0])}
    proof['captured_files'] = {name: identity(raw) for name, raw in sorted(saved.items())}
    proof['current_source_preparation']['physical_service'] = dict(CURRENT_SERVICE)
    proof['current_source_preparation']['physical_group'] = carrier._pins(rows)
    proof['source_successor'] = {
        'schema': SCHEMA, 'scope': SCOPE, 'fixture': {'path': RELATION, **RELATION_PIN},
        'fixed_reader': {'path': HELPER, **identity(rows[HELPER][0])},
        'entries': {name: {'current': row['current'], 'prior': row['prior']}
                    for name, row in value['entries'].items()},
        'complete_inverse_verified': True, 'complete_forward_replay_verified': True,
        'complete_fixed_prior_group_admitted': True, 'private_view_terminal_verified': True,
        'current_semantics_qualified': False, 'whole_native_stack_qualified': False,
        'prior_source_proof': old_proof,
    }
    return historical, proof, saved


def graph_bindings(physical, historical):
    if identity(physical) != CURRENT_SERVICE:
        return fixed.graph_bindings(physical, historical)
    _loaded()
    value = _relation((ROOT / RELATION).read_bytes())
    old = fixed._record(physical, value['entries'][SOURCE]['record'])
    result = fixed.graph_bindings(old, historical)
    if len(_ports(physical)) != 40 or _ports(physical) != _ports(old):
        raise ValueError('Bootstrap discovery historical import ports changed')
    result['current_code'] = code_bindings(physical)
    return result
