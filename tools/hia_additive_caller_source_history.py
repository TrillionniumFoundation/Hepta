"""Data-only exact additive caller relations and complete current inventories.

This module imports no caller producer, terminal admission class or test module.
It never executes a historical source view. Independent readers may reuse the
fixed inverses while reconstructing their own report and method admission.
"""
from hashlib import sha256
from pathlib import Path

SELF = 'tools/hia_additive_caller_source_history.py'
_OWN_PATH = Path(__file__)
_OWN_SOURCE = _OWN_PATH.read_bytes()
SOURCES = {
    'tests/test_hia_agent_native_tools.py': {
        'physical': {'bytes': 57234, 'sha256': 'fb115d1cd664cbecf0825591b487895b51ae7022e00d409fd5f5752a1c477769'},
        'helper': 'tools/hia_agent_deadline_source_history.py',
        'helper_pin': {'bytes': 13604, 'sha256': 'f2ba8868d80e0902842965eb0b1cf376f0253e460e223df80a22ae8f99637cf8'},
        'class': 'AgentRunnerDeadlineTests',
        'methods': ('test_child_gets_only_the_allowance_remaining_after_preparation_and_startup', 'test_expired_argument_validation_does_not_start_a_child', 'test_expired_direct_transport_without_planner_does_not_start_a_child', 'test_expired_serialization_does_not_start_a_child', 'test_isolated_reference_receives_original_deadline_after_admission', 'test_report_validation_expiry_cannot_return_success', 'test_startup_expiry_terminates_original_child_without_sending_work'),
    },
    'tests/test_hia_agent_native_proof_contract.py': {
        'physical': {'bytes': 25975, 'sha256': 'b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb'},
        'helper': 'tools/hia_agent_proof_source_history.py',
        'helper_pin': {'bytes': 4000, 'sha256': '96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7'},
        'class': 'ProofContractTests',
        'methods': ('test_cached_checker_selection_cannot_be_substituted', 'test_cached_checker_requires_its_original_native_selection'),
    },
}

FIXTURE_CALLER = 'tests/test_hia_agent_native_tools.py'
FIXTURE_CURRENT = {'bytes': 57719, 'sha256': 'dc45d1f6f0ab0106b1fbcf01bd8d5165cac4be07cfaf157099f0a261105f19eb'}
FIXTURE_HISTORY = 'tools/hia_agent_deadline_fixture_source_history.py'
FIXTURE_HISTORY_PIN = {'bytes': 4697, 'sha256': 'dca374a29554acfa0fd3768c43771fc1acfd4716a212bca39e8c699015efb9f5'}


def physical_domains(name):
    declaration = SOURCES.get(name)
    if declaration is None:
        return ()
    return ((declaration['physical'], FIXTURE_CURRENT) if name == FIXTURE_CALLER
            else (declaration['physical'],))


def matches_physical_source(name, identity):
    return identity in physical_domains(name)


def _verify_fixture_inventory(name, relation, captured):
    fixture = relation.get('fixture_successor')
    if name == FIXTURE_CALLER and captured.get(name) == FIXTURE_CURRENT:
        if (type(fixture) is not dict
                or fixture.get('physical_current') != FIXTURE_CURRENT
                or fixture.get('complete_predecessor') != SOURCES[name]['physical']
                or fixture.get('reader') != {'path': FIXTURE_HISTORY, **FIXTURE_HISTORY_PIN}
                or captured.get(FIXTURE_HISTORY) != FIXTURE_HISTORY_PIN
                or fixture.get('complete_inverse_and_forward_replay_verified') is not True
                or fixture.get('current_product_execution_qualified') is not False):
            raise ValueError('additive inventory lost its exact deadline fixture successor')
    elif fixture is not None:
        raise ValueError('retained additive input has an unrelated fixture successor')


RETAINED_ADDITIONS = {
    'tests/test_hia_execution_budget_native.py': {
        'physical': {'bytes': 59209, 'sha256': '0643d25bd07bcf3a48b9b40e20c9c11f373e5e9c46f090eb812aa1fa80daff78'},
        'ids': ('tests.test_hia_execution_budget_native.ExecutionBudgetSourceTests.test_fixture_cold_refusals_keep_cause_and_precede_all_effects',),
    },
    'tests/test_hia_worker_native_helpers.py': {
        'physical': {'bytes': 68571, 'sha256': '476d6b99573b27ba9c8ff23a60013f0633dc1fb8246438ed773f3c0444a00fec'},
        'ids': ('tests.test_hia_worker_native_helpers.WorkerHelperSourceTests.test_small_helper_reads_inside_the_minimum_agent_address_space',),
    },
}


def _pin(raw):
    if type(raw) is not bytes:
        raise ValueError('additive caller source relation requires exact bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify_executed_source(raw):
    if type(raw) is not bytes or raw != _OWN_SOURCE or _OWN_PATH.read_bytes() != _OWN_SOURCE:
        raise ValueError('additive caller imported another complete source reader')


def additive_predecessor(root, name, raw, *, take=Path.read_bytes):
    """Produce a labelled historical input while retaining every physical read."""
    declaration = SOURCES.get(name)
    if not matches_physical_source(name, _pin(raw)):
        return raw, take, None
    root, captured = Path(root), {}
    def capture(path):
        relative = Path(path).relative_to(root).as_posix()
        if any(part in ('', '.', '..', '.git') for part in relative.split('/')):
            raise ValueError('additive caller history input escaped its root')
        observed = take(root / relative)
        if type(observed) is not bytes or relative in captured and captured[relative] != observed:
            raise ValueError('additive caller physical input changed')
        captured[relative] = observed
        return observed
    if capture(root / name) != raw:
        raise ValueError('additive caller input is not the selected physical source')
    own = capture(root / SELF)
    verify_executed_source(own)
    helper = capture(root / declaration['helper'])
    if _pin(helper) != declaration['helper_pin']:
        raise ValueError('additive caller complete inverse source differs')
    if name == 'tests/test_hia_agent_native_tools.py':
        from tools import hia_agent_deadline_source_history as history
    else:
        from tools import hia_agent_proof_source_history as history
    history.verify_executed_source(helper)
    if tuple(history.ADDED_METHODS) != declaration['methods']:
        raise ValueError('additive caller method declaration differs from the fixed inverse')
    selected, fixture_relation = raw, None
    if name == FIXTURE_CALLER and _pin(raw) == FIXTURE_CURRENT:
        fixture_raw = capture(root / FIXTURE_HISTORY)
        if _pin(fixture_raw) != FIXTURE_HISTORY_PIN:
            raise ValueError('additive caller deadline fixture source reader differs')
        from tools import hia_agent_deadline_fixture_source_history as fixture_history
        fixture_history.verify_executed_source(fixture_raw)
        selected, fixture_relation = fixture_history.predecessor(raw)
        fixture_relation = {
            'reader': {'path': FIXTURE_HISTORY, **_pin(fixture_raw)}, **fixture_relation}
    prior, relation = history.predecessor(selected)
    review = {
        'schema': 'hepta.hia.additive-current-caller-source-admission.v1',
        'path': name, 'physical_current': _pin(raw), 'complete_predecessor': _pin(prior),
        'reader': {'path': SELF, **_pin(own)},
        'inverse_reader': {'path': declaration['helper'], **_pin(helper)},
        'source_relation': relation,
        'additional_method_ids': [name[:-3].replace('/', '.') + '.' + declaration['class'] + '.' + item
                                  for item in history.ADDED_METHODS],
        'physical_capture_rewritten': False,
        'prior_projection_is_physical_source': False,
        'whole_native_qualified': False,
    }
    if fixture_relation is not None:
        review['fixture_successor'] = fixture_relation
    def previous_take(path):
        observed = capture(path)
        return prior if Path(path).relative_to(root).as_posix() == name else observed
    state = {'root': root, 'captured': captured, 'take': take, 'review': review}
    verify_unchanged(state)
    return prior, previous_take, state


def verify_unchanged(state):
    for name, raw in state['captured'].items():
        if state['take'](state['root'] / name) != raw:
            raise ValueError('additive caller physical input changed at terminal reread')


def complete_current_inventory(modules, original_ids, admission):
    """Retain the complete frozen inventory and all admitted additive methods."""
    expected_paths = {name for name, declaration in SOURCES.items()
                      if matches_physical_source(name, admission['captured_files'].get(name))}
    relations = admission.get('additive_caller_source_admission', {})
    if set(relations) != expected_paths:
        raise ValueError('current caller inventory omits its physical additive source relation')
    added = []
    for name, relation in relations.items():
        declaration = SOURCES.get(name)
        if (declaration is None
                or not matches_physical_source(name, relation.get('physical_current'))
                or admission['captured_files'].get(name) != relation.get('physical_current')):
            raise ValueError('current caller inventory is not bound to its complete physical source')
        _verify_fixture_inventory(name, relation, admission['captured_files'])
        expected = [name[:-3].replace('/', '.') + '.' + declaration['class'] + '.' + method
                    for method in declaration['methods']]
        if relation.get('additional_method_ids') != expected:
            raise ValueError('current caller additional methods differ from their fixed source')
        if name[:-3].replace('/', '.') in modules:
            added.extend(expected)
    for name, declaration in RETAINED_ADDITIONS.items():
        if (admission['captured_files'].get(name) == declaration['physical']
                and name[:-3].replace('/', '.') in modules):
            added.extend(declaration['ids'])
    original_ids = list(original_ids)
    if len(set(original_ids + added)) != len(original_ids) + len(added):
        raise ValueError('current caller inventory contains a duplicate or retained addition')
    complete = []
    for module in modules:
        complete.extend(sorted(name for name in original_ids + added
                               if name.rsplit('.', 2)[0] == module))
    if (len(complete) != len(original_ids) + len(added)
            or [name for name in complete if name not in added] != original_ids):
        raise ValueError('current caller inventory omits or reorders an original method')
    return {'schema': 'hepta.hia.complete-current-caller-inventory.v1',
            'original_ordered_ids': original_ids,
            'additional_ordered_ids': [name for name in complete if name in added],
            'complete_ordered_ids': complete, 'original_modules': list(modules),
            'all_current_methods_unfiltered': True, 'original_inventory_bytes_unchanged': True}


def bind_source_capture(admission, source_digests):
    for name, expected in admission['captured_files'].items():
        if source_digests.get(name) != expected['sha256']:
            raise ValueError('current caller admission differs from physical source capture: ' + name)
