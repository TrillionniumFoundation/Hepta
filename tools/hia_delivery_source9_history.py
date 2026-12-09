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



_LOADED_SOURCE = 'hepta/hia_loaded_source.py'
_LOADED_PRIOR = {'bytes': 9828, 'sha256': 'f50c160e9d181b40b48902cbd5d15f078f20ea91096d3dd07599524f135e2f5a'}
_LOADED_CURRENT = {'bytes': 10098, 'sha256': '5a87d223045d7d1f0042b0ccccbd1e38bb5f5619c5fa15115246a01406cc6781'}
_LOADED_OLD_BLOCK = b"try:\n    from .hia_native_admission_io import resolve_path as _admission_resolve\nexcept ModuleNotFoundError as error:\n    if error.name != __package__ + '.hia_native_admission_io':\n        raise\n\n    def _admission_resolve(path, *, strict):\n        return Path(path).resolve(strict=strict)\n\n"
_LOADED_NEW_BLOCK = b"def _admission_resolve(path, *, strict):\n    # Resolve lazily so the I/O capsule can register its own actual top-level\n    # execution regardless of which of these two modules was imported first.\n    # The selected resolver and the isolated-package fallback are unchanged.\n    try:\n        from .hia_native_admission_io import resolve_path\n    except ModuleNotFoundError as error:\n        if error.name != __package__ + '.hia_native_admission_io':\n            raise\n        return Path(path).resolve(strict=strict)\n    return resolve_path(path, strict=strict)\n\n"


def loaded_source_predecessor(raw):
    """Recover the complete fixed resolver source before the original 153 reader."""
    observed = pin(raw)
    if observed == _LOADED_PRIOR:
        return raw, {'scope': 'EXACT_RETAINED_LOADED_SOURCE_DATA',
                     'current_product_execution_qualified': False}
    if observed != _LOADED_CURRENT or raw.count(_LOADED_NEW_BLOCK) != 1:
        raise ValueError('Delivery Source9 complete loaded-source successor differs')
    previous = raw.replace(_LOADED_NEW_BLOCK, _LOADED_OLD_BLOCK, 1)
    if (pin(previous) != _LOADED_PRIOR
            or blob(previous) != 'ddd5cd9e080cf27143bdc90a14e36008ff133039'
            or previous.count(_LOADED_OLD_BLOCK) != 1
            or previous.replace(_LOADED_OLD_BLOCK, _LOADED_NEW_BLOCK, 1) != raw):
        raise ValueError('Delivery Source9 complete loaded-source inverse differs')
    return previous, {
        'scope': 'EXPLICIT_COMPLETE_LAZY_RESOLVER_SOURCE_PREDECESSOR',
        'physical_current': observed, 'complete_predecessor': pin(previous),
        'prior_commit': CURRENT,
        'complete_inverse_and_forward_replay_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
    }


def _admit_current_endpoints(history, names):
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
    selected = dict(actual)
    proof_caller_review = None
    from tools import hia_current_source_generation as current
    discovery_review = {}
    # The current generation already admitted the complete discovery group.
    # Feed only its exact full predecessors to this unchanged 153-file reader;
    # every unrelated endpoint still has to satisfy the original fixture.
    for name in set(selected).intersection(history.discovery_predecessors):
        prior = history.discovery_predecessors[name]
        expected = {key: value['files'][name]['new'][key]
                    for key in ('bytes', 'sha256')}
        if pin(prior) != expected:
            raise ValueError('Delivery Source9 discovery predecessor has another complete endpoint')
        selected[name] = prior
        discovery_review[name] = {
            'physical_source': pin(actual[name]), 'complete_predecessor': pin(prior),
            'complete_inverse_and_forward_replay_verified': True,
            'qualification_granted': False,
        }
    proof_caller = current.PROOF_CALLER_SOURCE
    expected_proof = {key: value['files'][proof_caller]['new'][key]
                      for key in ('bytes', 'sha256')}
    if pin(actual[proof_caller]) != expected_proof:
        selected[proof_caller], proof_caller_review = current.proof_caller_source_predecessor(
            history, actual[proof_caller])
        if pin(selected[proof_caller]) != expected_proof:
            raise ValueError('Delivery Source9 proof caller recovered another fixed input')
    # These complete predecessors already serve the retained source domains.
    # Compose those same admissions here; the fixed 153-file reader below is
    # unchanged and still checks every endpoint, mode, inverse and replay.
    journal = current.JOURNAL_TOOLCHAIN_SOURCE
    selected[journal], journal_review = current.journal_toolchain_source_predecessor(
        actual[journal])
    deadline_sources, deadline_review = current._retained_deadline_caller_source(
        history, value['files'])
    selected.update(deadline_sources)
    gate_sources, gate_history = current.additive_caller_gate_predecessors(history, value['files'])
    selected.update(gate_sources)
    selected[_LOADED_SOURCE], loaded_review = loaded_source_predecessor(actual[_LOADED_SOURCE])
    restored, value = restore_group(selected, modes, frozen)
    current.verify_additive_caller_gate_sources(history, gate_history)
    current.verify_unchanged(history)
    proof = {
        'schema': 'hepta.hia.delivery-source9-current-history.v1', 'scope': SCOPE,
        'relation': {'path': FIXTURE, **FIXTURE_PIN},
        'original_commit': ORIGINAL, 'reviewed_current_commit': CURRENT,
        'complete_source_count': 153, 'changed_source_count': 49,
        'original_control_selectors': list(SELECTORS), 'original_method_count': 9,
        'complete_current_sources': {name: row['new'] for name, row in value['files'].items()},
        'complete_physical_sources': {name: {**pin(raw), 'blob': blob(raw), 'mode': modes[name]}
                                      for name, raw in actual.items()},
        'additive_proof_caller_source_history': proof_caller_review,
        'complete_retained_sources': {name: row['old'] for name, row in value['files'].items()},
        'original_complete_control_modules_unchanged': True,
        'complete_inverse_and_independent_forward_verified': True,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False, 'whole_native_stack_qualified': False,
    }
    if discovery_review:
        proof['discovery_source_predecessors'] = discovery_review
    proof['baseline_endpoint_preparations'] = {
        'loaded_python_source': loaded_review,
        'journal_toolchain_source': journal_review,
        'deadline_caller_source': deadline_review,
        'complete_additive_caller_gate_group': (
            None if gate_history is None else gate_history['review']),
    }
    return restored, value, proof, selected, modes


def prepare(history, names):
    restored, value, proof, _selected, _modes = _admit_current_endpoints(history, names)
    return restored, value, proof


def current_endpoints(history, names):
    """Return the separately admitted fixed 153-file endpoint, never captures.

    Original relation controls use this explicit data domain. Actual physical
    sources stay in the supplied history and remain subject to terminal reads.
    """
    _restored, _value, _proof, selected, modes = _admit_current_endpoints(history, names)
    return selected, modes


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
