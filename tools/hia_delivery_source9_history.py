"""Complete current-to-original source custody for nine retained Delivery controls.

This separately named domain keeps the original diagnostic, cost/context and
Journal tests and their authorities intact. It does not run or qualify an old
product, and it never changes the current physical source tree.
"""
from contextlib import contextmanager
from hashlib import sha1, sha256
import json
from pathlib import Path
import re
import stat

SELF = 'tools/hia_delivery_source9_history.py'
FIXTURE = 'tests/fixtures/hia_delivery_source9_current_to_original_v1.json'
FIXTURE_PIN = {'bytes': 662549, 'sha256': 'bce1c4f69771e0531bed5d4edb92dd324ffa0ced8b6f45785f6fe44e8ab43550'}
ENGINE = 'tools/hia_frozen_component_sources.py'
ENGINE_PIN = {'bytes': 15561, 'sha256': '60a30ab07d6c58ef0523531636a3250cc9e75402bffe75a07115012efa5d0774'}
SCOPE = 'EXPLICIT_ORIGINAL_DELIVERY_SOURCE9_ONLY'
ORIGINAL = 'a2c7718abfd922e704b41814f3f86b7d3a5b34cc'
CURRENT = '0ac23706f06763b388d599e28fbbecada12fd129'
CURRENT_TREE = '023883147e52cdba9da9c54facb5bd46d8a931f6'
SELECTORS = (
    'tests.test_hia_delivery_diagnostic_sources.DeliveryDiagnosticSourceTests',
    'tests.test_hia_cost_context_caller_delivery_source.CostContextCallerDeliverySourceTests',
    'tests.test_hia_delivery_journal_preparation.DeliveryJournalPreparationSourceTests',
)
CONTROL_PATHS = tuple('/'.join(name.split('.')[:2]) + '.py' for name in SELECTORS)

# The original 153-file relation stops at the reviewed caller predecessor.
# This separately pinned bridge retains the later two tests in physical bytes.
PROOF_CALLER = 'tests/test_hia_agent_native_proof_contract.py'
PROOF_HISTORY = 'tools/hia_agent_proof_source_history.py'
PROOF_HISTORY_PIN = {
    'bytes': 4000,
    'sha256': '96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7',
}

_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('Delivery Source9 requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def blob(raw):
    pin(raw)
    return sha1(b'blob ' + str(len(raw)).encode('ascii') + b'\0' + raw).hexdigest()


def _pairs(items):
    value = {}
    for key, item in items:
        if key in value:
            raise ValueError('Delivery Source9 duplicate relation field')
        value[key] = item
    return value


def relation(raw):
    if pin(raw) != FIXTURE_PIN:
        raise ValueError('Delivery Source9 fixed whole relation differs')
    value = json.loads(raw, object_pairs_hook=_pairs)
    expected = {
        'schema': 'hepta.hia.delivery-source9-complete-domain.v1',
        'scope': SCOPE, 'original_commit': ORIGINAL,
        'reviewed_current_commit': CURRENT, 'reviewed_current_tree': CURRENT_TREE,
        'original_control_selectors': list(SELECTORS), 'original_method_count': 9,
        'original_complete_controls_unmodified': True,
        'original_fixed_authorities_unmodified': True,
        'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
    }
    if (type(value) is not dict or set(value) != set(expected) | {'files'}
            or any(value[key] != item or type(value[key]) is not type(item)
                   for key, item in expected.items())
            or type(value['files']) is not dict or len(value['files']) != 153):
        raise ValueError('Delivery Source9 complete fixed domain differs')
    changed = 0
    for name, row in value['files'].items():
        if (type(name) is not str or name.startswith('/')
                or any(part in ('', '.', '..', '.git') for part in name.split('/'))
                or type(row) is not dict or set(row) not in ({'old', 'new'}, {'old', 'new', 'relation'})):
            raise ValueError('Delivery Source9 source relation shape differs')
        for endpoint in ('old', 'new'):
            item = row[endpoint]
            if (type(item) is not dict or set(item) != {'blob', 'mode', 'bytes', 'sha256'}
                    or type(item['bytes']) is not int or item['bytes'] < 0
                    or type(item['blob']) is not str or re.fullmatch('[0-9a-f]{40}', item['blob']) is None
                    or type(item['sha256']) is not str or re.fullmatch('[0-9a-f]{64}', item['sha256']) is None
                    or item['mode'] not in ('100644', '100755')):
                raise ValueError('Delivery Source9 complete endpoint differs: ' + name)
        if row['old']['blob'] != row['new']['blob']:
            changed += 1
            if 'relation' not in row:
                raise ValueError('Delivery Source9 omitted a changed complete input: ' + name)
        elif 'relation' in row or row['old'] != row['new']:
            raise ValueError('Delivery Source9 unchanged source metadata differs: ' + name)
    if changed != 49 or any(value['files'][name]['old'] != value['files'][name]['new']
                            for name in CONTROL_PATHS):
        raise ValueError('Delivery Source9 original complete control modules changed')
    return value


def _independent_forward(original, record):
    replay = original
    for item in reversed(record['hunks']):
        at = item['old_offset']
        before, after = bytes.fromhex(item['old_hex']), bytes.fromhex(item['new_hex'])
        if replay[at:at + len(before)] != before:
            raise ValueError('Delivery Source9 independent forward splice differs')
        replay = replay[:at] + after + replay[at + len(before):]
    return replay


def restore_group(sources, modes, frozen):
    """Require every whole current endpoint before returning any predecessor."""
    from tools import hia_frozen_component_sources as engine
    value = relation(frozen)
    if (type(sources) is not dict or type(modes) is not dict
            or set(sources) != set(value['files']) or set(modes) != set(sources)):
        raise ValueError('Delivery Source9 complete source group is missing or extended')
    for name, row in value['files'].items():
        raw = sources[name]
        if (pin(raw) != {k: row['new'][k] for k in ('bytes', 'sha256')}
                or blob(raw) != row['new']['blob'] or type(modes[name]) is not int
                or modes[name] != (0o755 if row['new']['mode'] == '100755' else 0o644)):
            raise ValueError('Delivery Source9 physical source is mixed or unknown: ' + name)
    restored = {}
    for name, row in value['files'].items():
        raw = sources[name]
        original = (engine.history_inverse(raw, row['relation'],
                    {k: row['old'][k] for k in ('bytes', 'sha256')})
                    if 'relation' in row else raw)
        if (pin(original) != {k: row['old'][k] for k in ('bytes', 'sha256')}
                or blob(original) != row['old']['blob']
                or ('relation' in row and _independent_forward(original, row['relation']) != raw)):
            raise ValueError('Delivery Source9 complete inverse or forward differs: ' + name)
        restored[name] = original
    return restored, value


def _reviewed_sources(history, physical, value):
    """Bind the one additive caller bridge before the fixed original relation."""
    if type(physical) is not dict or set(physical) != set(value['files']):
        raise ValueError('Delivery Source9 physical bridge group differs')
    reviewed = dict(physical)
    bridges = {}
    expected = value['files'][PROOF_CALLER]['new']
    raw = physical[PROOF_CALLER]
    if pin(raw) != {key: expected[key] for key in ('bytes', 'sha256')}:
        from tools import hia_agent_proof_source_history as caller
        helper = history.capture(history.root / PROOF_HISTORY)
        if (pin(helper) != PROOF_HISTORY_PIN
                or history._initial[PROOF_HISTORY][1] != 0o644):
            raise ValueError('Delivery Source9 complete proof-caller bridge differs')
        caller.verify_executed_source(helper)
        prior, relation = caller.predecessor(raw)
        if (caller.CALLER != PROOF_CALLER
                or pin(prior) != {key: expected[key] for key in ('bytes', 'sha256')}
                or blob(prior) != expected['blob']):
            raise ValueError('Delivery Source9 proof bridge did not reach its reviewed endpoint')
        reviewed[PROOF_CALLER] = prior
        bridges[PROOF_CALLER] = {
            'reader': {'path': PROOF_HISTORY, **PROOF_HISTORY_PIN},
            'complete_physical_source': {
                **pin(raw), 'blob': blob(raw), 'mode': expected['mode']},
            'complete_reviewed_current_source': dict(expected),
            'additive_source_relation': relation,
            'physical_capture_rewritten': False,
            'current_product_execution_qualified': False,
        }
    return reviewed, bridges


def prepare(history, names):
    from tools import hia_frozen_component_sources as engine
    root = history.root
    if not {SELF, FIXTURE, ENGINE} <= set(names):
        raise ValueError('Delivery Source9 omitted a complete reader or relation')
    if (history.capture(root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('Delivery Source9 executing reader differs')
    engine_raw = history.capture(root / ENGINE)
    if pin(engine_raw) != ENGINE_PIN or Path(engine.__file__).read_bytes() != engine_raw:
        raise ValueError('Delivery Source9 immutable complete inverse engine differs')
    frozen = history.capture(root / FIXTURE)
    value = relation(frozen)
    if not set(value['files']) <= set(names):
        raise ValueError('Delivery Source9 omitted one of its 153 complete inputs')
    actual = {name: history.capture(root / name) for name in value['files']}
    modes = {name: history._initial[name][1] for name in value['files']}
    reviewed, bridges = _reviewed_sources(history, actual, value)
    restored, value = restore_group(reviewed, modes, frozen)
    proof = {
        'schema': 'hepta.hia.delivery-source9-current-history.v1', 'scope': SCOPE,
        'relation': {'path': FIXTURE, **FIXTURE_PIN},
        'original_commit': ORIGINAL, 'reviewed_current_commit': CURRENT,
        'complete_source_count': 153, 'changed_source_count': 49,
        'original_control_selectors': list(SELECTORS), 'original_method_count': 9,
        'complete_current_sources': {name: row['new'] for name, row in value['files'].items()},
        'complete_physical_sources': {
            name: {**pin(raw), 'blob': blob(raw),
                   'mode': '100755' if modes[name] == 0o755 else '100644'}
            for name, raw in actual.items()},
        'complete_reviewed_current_sources': {
            name: row['new'] for name, row in value['files'].items()},
        'physical_to_reviewed_source_count': len(bridges),
        'physical_to_reviewed_relations': bridges,
        'complete_retained_sources': {name: row['old'] for name, row in value['files'].items()},
        'original_complete_control_modules_unchanged': True,
        'complete_inverse_and_independent_forward_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
    }
    return restored, value, proof


@contextmanager
def original_source_view(root, destination, names, *, take=Path.read_bytes):
    from tools import hia_current_source_generation as current
    if (not isinstance(names, (list, tuple)) or any(type(name) is not str for name in names)
            or len(names) != len(set(names))):
        raise ValueError('Delivery Source9 source names must be complete unique strings')
    _, history = current.prepare(root, take=take, project_reader=True)
    projected, value, proof = prepare(history, names)
    destination = Path(destination).absolute()
    destination.mkdir(mode=0o700, exist_ok=False)
    expected = {}
    for name in names:
        actual = history.capture(history.root / name)
        raw = projected.get(name, actual)
        mode = history._initial[name][1]
        if name in projected:
            mode = 0o755 if value['files'][name]['old']['mode'] == '100755' else 0o644
        path = destination / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
        path.chmod(mode)
        expected[name] = (raw, mode)
    current.verify_unchanged(history)
    current._terminal_physical(history)
    captured = tuple(sorted(history._initial.items()))
    record = history.review()
    record.update(scope=SCOPE, historical_view=str(destination),
                  delivery_source9_history=proof,
                  historical_sources={name: {**pin(raw), 'mode': mode}
                                      for name, (raw, mode) in expected.items()},
                  materialized_projection_paths=[name for name in projected
                                                if projected[name] != history.captures[name]],
                  terminal_reread_identical=False)
    before = json.dumps(record, sort_keys=True)
    try:
        yield destination, record, history
    finally:
        current.verify_unchanged(history)
        current._terminal_physical(history)
        if tuple(sorted(history._initial.items())) != captured:
            raise ValueError('Delivery Source9 complete current capture changed')
        if json.dumps(record, sort_keys=True) != before:
            raise ValueError('Delivery Source9 source review changed')
        if _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
            raise ValueError('Delivery Source9 executing reader changed')
        for name, (raw, mode) in expected.items():
            path = destination / name
            info = path.lstat()
            if (not stat.S_ISREG(info.st_mode) or path.is_symlink() or info.st_nlink != 1
                    or path.read_bytes() != raw or stat.S_IMODE(info.st_mode) != mode):
                raise ValueError('Delivery Source9 retained bytes or mode changed: ' + name)
        record['actual_after'] = history.review()['complete_physical_sources']
        record['terminal_reread_identical'] = True
