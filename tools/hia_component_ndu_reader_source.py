"""Bind current NDU component inputs and retain the old comparison data only.

The original Admission still owns every physical read, loaded-source binding,
and terminal reread. Its fixed comparison receives a separate three-input data
view after the complete NDU history-reader inverse and forward replay pass.
"""
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace
import sys

SELF = 'tools/hia_component_ndu_reader_source.py'
ORIGINAL_READER = 'tools/hia_component_reader_source.py'
ORIGINAL_READER_PIN = {'bytes': 62012,
    'sha256': 'd4ae73f0e068366cac458f155b40dfadb7afe7ca4744dbe732a2e916eea7d14a'}
NDU_HISTORY_PIN = {'bytes': 37342,
    'sha256': '41e58a1ec073779bc47b4b1656eb137f71ea9b49a6546a19eb5e3391e98e565b'}
_NDU_COMPILER_HISTORY_PIN = {'bytes': 35287,
    'sha256': '779f30ac16c569f6c782ff194346ddfa2a85c923d9beae92f923a82f8cde4894'}
_EXECUTED_PATH = Path(__file__).absolute()
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('NDU component reader requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def prepare(root, data, *, take=Path.read_bytes):
    root = Path(root).absolute()
    original_raw = (root / ORIGINAL_READER).read_bytes()
    if pin(original_raw) != ORIGINAL_READER_PIN:
        raise ValueError('NDU component original complete reader changed')
    from tools import hia_component_reader_source as original
    original._verify_executed_source()
    if original._physical(root / ORIGINAL_READER)[0] != original_raw:
        raise ValueError('NDU component original reader changed during admission')
    if pin(data) != original.CURRENT:
        raise ValueError('NDU component requires its complete current component source')
    state = original.Admission(root, take)
    if (state.read(root / SELF) != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('NDU component executing adapter differs from its selected source')
    if state.read(root / original.SOURCE) != original_raw:
        raise ValueError('NDU component original reader capture differs')
    if state.read(root / original.COMPONENT) != data:
        raise ValueError('NDU component argument differs from its physical source')
    if pin(state.read(root / original.FIXTURE)) != original.FIXTURE_PIN:
        raise ValueError('NDU component fixed original authority changed')
    physical_history = state.read(root / original.HISTORY)
    from tools import hia_ndu_response_binding_successor as package_successor
    selected_history, package_review = package_successor.consumer_predecessor(
        original.HISTORY, physical_history, lambda name: state.read(root / name))
    if pin(physical_history) != NDU_HISTORY_PIN or pin(selected_history) != _NDU_COMPILER_HISTORY_PIN:
        raise ValueError('NDU component requires its exact current history reader')

    # This current reader supplies the already reviewed complete NDU relation.
    # All its callbacks enter the same unchanged physical Admission.read.
    from tools import hia_current_source_generation as generation
    if state.read(root / generation.SELF) != generation._EXECUTED_SOURCE:
        raise ValueError('NDU component imported another current source reader')
    captured = generation.PhysicalHistory(root, state.read)
    resources, resource_review = generation._current_resource_sources(captured)
    if (resource_review is None
            or resource_review['complete_physical_current'] != pin(physical_history)
            or resource_review['complete_retained_comparison'] != original.HISTORY_PIN):
        raise ValueError('NDU component lost its complete original history endpoint')
    from tests import hia_retained_caller_source_fixture as retained
    from tools import hia_frozen_component_sources as engine
    comparison_history = retained._ndu_inventory_reader_predecessor(
        original.HISTORY, selected_history, engine)
    if (pin(comparison_history) != original.HISTORY_PIN
            or generation._forward_source_relation(
                comparison_history, retained.NDU_INVENTORY_READER_SUCCESSOR,
                engine) != selected_history):
        raise ValueError('NDU component complete history replay differs')

    from tests import hia_component_authoring_history as component
    for name, module in ((SELF, sys.modules[__name__]), (original.SOURCE, original),
                         (original.COMPONENT, component), (original.HISTORY, resources),
                         (generation.SELF, generation), (retained.SOURCE, retained),
                         (generation.ENGINE, engine), (package_successor.SELF, package_successor)):
        state.read(root / name)
        state.bind(name, module)
    prior = resources.component_authoring_predecessor(
        original.COMPONENT, data, root=root, take=state.read)
    if pin(prior) != original.ORIGINAL:
        raise ValueError('NDU component predecessor differs from the complete original')

    # Only this fixed comparison-data copy contains the old history bytes.
    # The Admission's captured and loaded dictionaries keep current bytes.
    actual_inputs = dict(state.captured)
    comparison_inputs = dict(actual_inputs)
    comparison_inputs[original.HISTORY] = (comparison_history,
                                          actual_inputs[original.HISTORY][1])
    original._retained_comparison(
        SimpleNamespace(captured=comparison_inputs), resources, prior)
    if state.captured != actual_inputs:
        raise ValueError('NDU component comparison changed the actual capture')
    generation._terminal_physical(captured)
    state.seal()
    original.verify_unchanged(state)
    review = {
        'scope': 'CURRENT_NDU_COMPONENT_WITH_EXPLICIT_RETAINED_COMPARISON_DATA',
        'adapter': {'path': SELF, **pin(_EXECUTED_SOURCE)},
        'original_reader': {'path': original.SOURCE, **pin(original_raw)},
        'current_resource_reader_relation': resource_review,
        'current_package_reader_relation': package_review,
        'complete_physical_inputs': {name: pin(raw) for name, (raw, _) in state.captured.items()},
        'retained_comparison_inputs': {name: pin(comparison_inputs[name][0])
                                      for name in original._RETAINED_INPUTS},
        'current_history_reader_executed': True,
        'historical_reader_executed_as_current': False,
        'physical_capture_rewritten': False,
        'current_product_execution_qualified': False,
        'whole_native_stack_qualified': False,
    }
    return prior, state, review
