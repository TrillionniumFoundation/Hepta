"""Compose additive callers with the unchanged complete terminal admission.

Physical captures retain current bytes. The inherited historical checks receive
only explicit exact predecessor data; every original authority remains pinned.
"""
from pathlib import Path
from tests import hia_caller_terminal_admission as retained
from tools.hia_additive_caller_source_history import (
    SOURCES, _pin, additive_predecessor, verify_unchanged, complete_current_inventory,
    bind_source_capture, matches_physical_source,
)

SELF = 'tools/hia_additive_caller_source_admission.py'
BASE = 'tests/hia_caller_terminal_admission.py'
BASE_PIN = {'bytes': 31387, 'sha256': '31cfa911b1cca0b57abdbedb931923d93f7f01358cb3062a8c6723b272da13db'}
_BASE_SELF = retained._SELF
_BASE_EXECUTED_SOURCE = retained._EXECUTED_SOURCE
_OWN_PATH = Path(__file__)
_OWN_SOURCE = _OWN_PATH.read_bytes()


def verify_executed_source(raw):
    if type(raw) is not bytes or raw != _OWN_SOURCE or _OWN_PATH.read_bytes() != _OWN_SOURCE:
        raise ValueError('additive caller imported another complete source reader')


class _CurrentAdmission(retained._CapturedAdmission):
    def __init__(self, root, records, authority):
        root = Path(root)
        fixed = (root / BASE).read_bytes()
        if (_pin(fixed) != BASE_PIN or fixed != _BASE_EXECUTED_SOURCE
                or Path(retained.__file__).read_bytes() != fixed):
            raise ValueError('retained complete terminal source reader differs')
        own = (root / SELF).read_bytes()
        verify_executed_source(own)
        self._additive_histories = {}
        super().__init__(root, records, authority)
        if self._capture_path(root / BASE) != fixed or self._capture_path(root / SELF) != own:
            raise ValueError('complete source readers changed during caller admission')

    def _capture(self, name):
        from tests.hia_installed_distribution_history import predecessor
        from tools import hia_current_caller_source_history as current_history
        if name not in self._captured:
            physical = self._capture_path(self._root / name)
            selected, selected_take, additive = additive_predecessor(
                self._root, name, physical, take=self._capture_path)
            if additive is not None:
                self._additive_histories[name] = additive
            if (name == current_history.RESULT_PATH
                    and _pin(selected) == current_history.RESULT_CURRENT):
                helper = self._capture_path(self._root / 'tools/hia_current_caller_source_history.py')
                if (_pin(helper) != {'bytes': 3838, 'sha256':
                        '9f773647bacc0a59f8ddff7b45e27f9d5474bb96a7f2368fa7e18a2a98141558'}
                        or Path(current_history.__file__).read_bytes() != helper):
                    raise ValueError('caller terminal current source history helper differs')
            from tools import hia_caller_view_source_history as caller_history
            projected, caller_view = caller_history.prepare(
                self._root, {name: selected}, take=selected_take)
            if caller_view is not None:
                selected, selected_take = projected[name], caller_view['prior_take']
                self._caller_source_histories[name] = caller_view
            from tools import hia_native_cold_caller_history as native_history
            from tools import hia_frozen_component_sources as frozen
            if name not in frozen.CURRENT and _pin(selected) == native_history.KNOWN_CURRENT.get(name):
                if self._capture_path(self._root / _BASE_SELF) != _BASE_EXECUTED_SOURCE:
                    raise ValueError('caller terminal executing reader differs from its current source')
                projected, history = native_history.prepare(
                    self._root, {name: selected}, take=selected_take)
                selected, selected_take = projected[name], history['prior_take']
                self._native_source_histories[name] = history
            if (name == 'tests/test_hia_slot_ledger_native_integration.py'
                    and _pin(physical) == {'bytes': 87678, 'sha256':
                        'f270650c8b70ef1384d0941a85c15c68b788f8198ef88de7f3fa8c96805e853f'}):
                if self._capture_path(self._root / _BASE_SELF) != _BASE_EXECUTED_SOURCE:
                    raise ValueError('caller terminal executing reader differs from its current source')
                helper = self._capture_path(
                    self._root / 'tests/hia_slot_integration_component_history.py')
                if _pin(helper) != {'bytes': 9108, 'sha256':
                        '64b4b1f1ef9de781e4ef8119156ed873b89689d7aa7d6103b7ea6c1247bf5aa4'}:
                    raise ValueError('caller terminal Slot component history differs')
                from tests import hia_slot_integration_component_history as slot_history
                if Path(slot_history.__file__).read_bytes() != helper:
                    raise ValueError('caller terminal imported another Slot component history')
                selected, slot_review = slot_history.reviewed(
                    name, physical, root=self._root, take=self._capture_path)
                self._slot_source_history[name] = slot_review
            selected, result_history = current_history.result_predecessor(
                self._root, name, selected, take=selected_take)
            if result_history is not None:
                self._result_source_history[name] = result_history
            self._captured[name] = predecessor(
                name, selected, root=self._root, take=selected_take)
            if name in self._native_source_histories:
                native_history.verify_unchanged(self._native_source_histories[name])
        return self._captured[name]

    def finish(self):
        for state in self._additive_histories.values():
            verify_unchanged(state)
        proof = super().finish()
        if self._additive_histories:
            proof['additive_caller_source_admission'] = {
                name: state['review'] for name, state in self._additive_histories.items()}
        return proof


def capture_caller_terminal_admission(root, records, *, authority):
    if (type(authority) is not str or authority not in retained.CALLER_AUTHORITIES
            or type(records) is not dict):
        return retained.capture_caller_terminal_admission(root, records, authority=authority)
    # Original fixed data roots remain under their original complete reader.
    # Unknown current bytes are not projected: the retained reader must reject
    # them through its unchanged original-source and whole-authority checks.
    if not any(
            name in records and matches_physical_source(name, _pin((Path(root) / name).read_bytes()))
            for name, declaration in SOURCES.items()):
        return retained.capture_caller_terminal_admission(root, records, authority=authority)
    return _CurrentAdmission(root, records, authority)
