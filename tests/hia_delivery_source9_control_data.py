"""Explicit comparison data for the unchanged five Source9 history controls.

The current repository remains in physical custody.  The complete reviewed D
data group is restored separately to Source9's fixed 153-file current endpoint;
the public Source9 reader then checks its original 49 whole-file relations.
No reconstructed product or test module is imported or executed.
"""
from contextlib import contextmanager
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory

from tools import hia_current_source_generation as current
from tools import hia_delivery_source9_history as delivery

SELF = 'tests/hia_delivery_source9_control_data.py'
CALLER = 'tests/test_hia_delivery_source9_history.py'
SOURCE_COMMIT = 'd5e29598a4834e65e283099c20b3cfb6cb69c0e2'
# These six complete Git objects are D's successors of the unchanged Source9
# authority.  Admission below requires this entire 153-file tuple, not any
# combination of individually recognized historical endpoints.
D_SUCCESSORS = {
    'examples/hia_bootstrap/agent_journal.hepta': {
        'bytes': 420034, 'sha256': '96c00613f3c4af8801ff0aa33a722dcba97c6392585524346d9047778a2ef6c2',
        'blob': 'd9b4728edcc10a862c2d8bd8cf45cad1439794da', 'mode': '100644'},
    'tests/test_hia_agent_native_proof_contract.py': {
        'bytes': 25975, 'sha256': 'b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb',
        'blob': '8de4d8a0f3d10dfaea8acb4f35e4aa557dec4339', 'mode': '100644'},
    'tests/test_hia_agent_native_tools.py': {
        'bytes': 57234, 'sha256': 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769',
        'blob': 'f8f20e8d80e2a9c7ab8e6ceeaefe29e791506175', 'mode': '100644'},
    'tools/qualify_hia_emission_callers.py': {
        'bytes': 11407, 'sha256': '6e8461ca76f9103c270af36872af41388abb02f8201f85b2013a4382cbe7315b',
        'blob': '102a85a6d92d6ffe94618fd3673a89aa2b51edc1', 'mode': '100644'},
    'tools/qualify_hia_native_build_admission_callers.py': {
        'bytes': 11612, 'sha256': 'f11e9c0fcd682651e382aa142474511750e56ff9a968b8d058e88296e0172df5',
        'blob': 'f71a7b81e92cc7d5010931e10ff9929d151d2ec9', 'mode': '100644'},
    'tools/qualify_hia_store_artifact_profile_callers.py': {
        'bytes': 15443, 'sha256': '41c0742f1ac1edfb663871303dba264e6c10fb97a868c57242bc1c268743236e',
        'blob': '3ff6b92c0cfdba09b553862abfed2fc631cb5d00', 'mode': '100644'},
}
_EXECUTED_PATH = Path(__file__).resolve(strict=True)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()
_D_SUCCESSORS_SEAL = json.dumps(D_SUCCESSORS, sort_keys=True)


def _executed(raw):
    if raw != _EXECUTED_SOURCE or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE:
        raise ValueError('Source9 comparison fixture differs from its executing reader')


def admit_complete_d_group(sources, modes, frozen):
    """Admit all 153 exact D data endpoints before reconstructing any byte."""
    if json.dumps(D_SUCCESSORS, sort_keys=True) != _D_SUCCESSORS_SEAL:
        raise ValueError('Source9 fixed D endpoint group was rewritten')
    value = delivery.relation(frozen)
    expected = {name: row['new'] for name, row in value['files'].items()}
    expected.update(D_SUCCESSORS)
    if (type(sources) is not dict or type(modes) is not dict
            or set(sources) != set(expected) or set(modes) != set(expected)):
        raise ValueError('Source9 comparison omitted or extended the complete D data group')
    for name, endpoint in expected.items():
        raw = sources[name]
        if (delivery.pin(raw) != {key: endpoint[key] for key in ('bytes', 'sha256')}
                or delivery.blob(raw) != endpoint['blob']
                or type(modes[name]) is not int
                or modes[name] != (0o755 if endpoint['mode'] == '100755' else 0o644)):
            raise ValueError('Source9 comparison D data group is mixed or unknown: ' + name)
    return value


@contextmanager
def _retained_root(root, names, take):
    from tools import hia_merge_source_history as merged
    if current._merged_source(root):
        with merged.retained_source_root(root, names=names, take=take) as result:
            yield result
        return
    _, history = current.prepare(root, take=take, project_reader=True)
    for name in names:
        history.capture(history.root / name)
    record = history.review()
    sealed = json.dumps(record, sort_keys=True)
    try:
        yield history.root, record, history
    finally:
        current.verify_unchanged(history)
        current._terminal_physical(history)
        if json.dumps(record, sort_keys=True) != sealed:
            raise ValueError('Source9 D physical-source review changed')


def _check_tree(root, sources, modes, identities, root_identity):
    info = root.lstat()
    if (not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode)
            or (info.st_dev, info.st_ino) != root_identity):
        raise ValueError('Source9 separate comparison root changed')
    found = set()
    for path in root.rglob('*'):
        info = path.lstat()
        if stat.S_ISLNK(info.st_mode):
            raise ValueError('Source9 comparison fixture contains a symlink')
        if stat.S_ISDIR(info.st_mode):
            continue
        name = path.relative_to(root).as_posix()
        found.add(name)
        if (name not in sources or not stat.S_ISREG(info.st_mode)
                or info.st_nlink != 1 or (info.st_dev, info.st_ino) != identities[name]
                or stat.S_IMODE(info.st_mode) != modes[name]
                or path.read_bytes() != sources[name]):
            raise ValueError('Source9 separate comparison bytes or identity changed: ' + name)
    if found != set(sources):
        raise ValueError('Source9 separate comparison inventory changed')


@contextmanager
def fixture_data(root, *, take=Path.read_bytes):
    """Supply sealed historical control data while retaining actual source custody."""
    from tools import hia_additive_caller_gate_history as gates
    from tools import hia_agent_deadline_source_history as deadline
    root = Path(root).resolve(strict=True)
    # The fixed relation is checked again through the physical capture below.
    frozen = (root / delivery.FIXTURE).read_bytes()
    value = delivery.relation(frozen)
    names = sorted(set(value['files']) | {
        SELF, CALLER, delivery.SELF, delivery.FIXTURE, delivery.ENGINE,
        current.PROOF_CALLER_HISTORY, current.DEADLINE_CALLER_HISTORY,
        gates.SELF, gates.FIXTURE, *gates.SOURCES,
    })
    with _retained_root(root, names, take) as (stage, actual_review, outer):
        _executed(outer.captures[SELF])
        if outer.captures[delivery.FIXTURE] != frozen:
            raise ValueError('Source9 fixed relation changed during physical admission')
        # The returned stage is an immutable comparison root.  Never modify it.
        _, held = current.prepare(stage, project_reader=True)
        for name in sorted(outer.captures):
            held.capture(stage / name)
        source_names = tuple(sorted(held.captures))
        d_sources = {name: held.captures[name] for name in value['files']}
        d_modes = {name: held._initial[name][1] for name in value['files']}
        admit_complete_d_group(d_sources, d_modes, frozen)
        selected = dict(d_sources)
        selected[current.JOURNAL_TOOLCHAIN_SOURCE], journal_review = (
            current.journal_toolchain_source_predecessor(
                d_sources[current.JOURNAL_TOOLCHAIN_SOURCE]))
        selected[current.PROOF_CALLER_SOURCE], proof_review = (
            current.proof_caller_source_predecessor(
                held, d_sources[current.PROOF_CALLER_SOURCE]))
        deadline_raw = held.capture(stage / current.DEADLINE_CALLER_HISTORY)
        if current.pin(deadline_raw) != current.DEADLINE_CALLER_HISTORY_PIN:
            raise ValueError('Source9 deadline whole-source relation reader changed')
        deadline.verify_executed_source(deadline_raw)
        selected[current.DEADLINE_CALLER_SOURCE], deadline_review = (
            deadline.predecessor(d_sources[current.DEADLINE_CALLER_SOURCE]))
        gate_sources, gate_state = current.additive_caller_gate_predecessors(
            held, tuple(value['files']))
        if gate_state is None or len(gate_sources) != 3:
            raise ValueError('Source9 comparison lost its complete thirteen-gate relation')
        selected.update(gate_sources)
        if {name for name in selected if selected[name] != d_sources[name]} != set(D_SUCCESSORS):
            raise ValueError('Source9 comparison changed another D source')
        prior, restored_relation = delivery.restore_group(selected, d_modes, frozen)
        if restored_relation != value:
            raise ValueError('Source9 fixed relation changed during reconstruction')
        current.verify_additive_caller_gate_sources(held, gate_state)
        current.verify_unchanged(held)
        current._terminal_physical(held)
        sources = dict(held.captures)
        sources.update(selected)
        modes = {name: row[1] for name, row in held._initial.items()}
        if tuple(sorted(sources)) != source_names:
            raise ValueError('Source9 comparison acquired undeclared helper inputs')
        with TemporaryDirectory(prefix='hia-source9-comparison-') as temporary:
            canonical = Path(temporary) / 'canonical-data'
            canonical.mkdir(mode=0o700)
            info = canonical.lstat()
            root_identity = (info.st_dev, info.st_ino)
            identities = {}
            for name, raw in sources.items():
                path = canonical / name
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
                path.chmod(modes[name])
                info = path.lstat()
                identities[name] = (info.st_dev, info.st_ino)
            # Keep the original public domain as the final data reader.  This
            # imports no reconstructed product and executes none of its tests.
            with current.original_source_view(canonical, Path(temporary) / 'original-data',
                    sorted(sources), project_delivery_source9=True) as (view, original_review, _):
                if (len(original_review['materialized_projection_paths']) != 49
                        or original_review['delivery_source9_history']
                            ['current_product_execution_qualified'] is not False):
                    raise ValueError('Source9 comparison escaped the original fixed domain')
                for name, raw in prior.items():
                    if (view / name).read_bytes() != raw:
                        raise ValueError('Source9 public original data reader disagreed: ' + name)
            actual_sources = dict(outer.captures)
            actual_modes = {name: row[1] for name, row in outer._initial.items()}
            review = {
                'schema': 'hepta.hia.delivery-source9-control-comparison.v1',
                'scope': 'EXPLICIT_ORIGINAL_SOURCE9_HISTORY_CONTROL_DATA_ONLY',
                'retained_source_commit': SOURCE_COMMIT,
                'actual_source_custody': actual_review,
                'complete_d_source_count': 153,
                'complete_d_data_sources': {name: delivery.pin(raw)
                    for name, raw in d_sources.items()},
                'changed_d_data_sources': sorted(D_SUCCESSORS),
                'journal_source_history': journal_review,
                'proof_caller_source_history': proof_review,
                'deadline_caller_source_history': deadline_review,
                'complete_thirteen_gate_history': gate_state['review'],
                'original_source9_reader': original_review,
                'original_complete_test_methods_modified': False,
                'original_fixed_authorities_modified': False,
                'physical_capture_rewritten': False,
                'historical_data_is_current_source': False,
                'current_product_execution_qualified': False,
                'whole_native_stack_qualified': False,
                'terminal_reread_identical': False,
            }
            result = {'frozen': frozen, 'relation': value, 'prior': prior,
                      'sources': sources, 'modes': modes,
                      'retained_d_sources': d_sources, 'retained_d_modes': d_modes,
                      'actual_sources': actual_sources, 'actual_modes': actual_modes,
                      'canonical_root': canonical, 'review': review}
            bindings = dict(result)
            byte_seals = {name: tuple(sorted(result[name].items()))
                for name in ('prior', 'sources', 'modes', 'retained_d_sources',
                             'retained_d_modes', 'actual_sources', 'actual_modes')}
            relation_seal = json.dumps(value, sort_keys=True)
            review_seal = json.dumps(review, sort_keys=True)
            _check_tree(canonical, sources, modes, identities, root_identity)
            try:
                yield result
            finally:
                current.verify_additive_caller_gate_sources(held, gate_state)
                current.verify_unchanged(held)
                current._terminal_physical(held)
                _executed(outer.captures[SELF])
                if (set(result) != set(bindings)
                        or any(result[name] is not item for name, item in bindings.items())
                        or any(tuple(sorted(result[name].items())) != sealed
                               for name, sealed in byte_seals.items())
                        or json.dumps(value, sort_keys=True) != relation_seal
                        or json.dumps(review, sort_keys=True) != review_seal):
                    raise ValueError('Source9 physical/comparison result or review changed')
                _check_tree(canonical, sources, modes, identities, root_identity)
    # The outer reader may call its caller-provided observers during cleanup.
    # Finish with physical reads independent of all of those callbacks, and do
    # not publish a successful terminal flag before the outer context closes.
    current._terminal_physical(outer)
    _executed(outer.captures[SELF])
    review['terminal_reread_identical'] = True
