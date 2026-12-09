"""Exact fixture predecessor across descriptor-bound mode staging.

The original native-default and reference authorities remain immutable. This
reader checks the complete mode inverse, its forward replay and the composed
native-default inverse. It transfers no build or installation qualification.
"""
from hashlib import sha256
import json
from pathlib import Path

SOURCE = 'tests/hia_distribution_fixture_mode_history.py'
EXECUTED_SOURCE = Path(__file__).read_bytes()
TARGET = 'tests/hia_distribution_fixture.py'
FIXTURE = 'tests/fixtures/hia_distribution_fixture_mode_successor.json'
FIXTURE_SHA256 = 'ad7d20c16f629527a78209b48551368f84d701427dc4b055af7615584c826699'
BASE_COMMIT = '4e8ca1a0e692f8c799911519262c67f96d29707a'
PREVIOUS_FIXTURE = 'tests/fixtures/hia_native_default_source_predecessors.json'
PREVIOUS_SHA256 = '26d43e16c1f7efe08a44355315be5dc87dc77e42670e28e5027a6668e86ded82'
PREVIOUS_BASE = '4db6007fd56edd8645c5b6b0de01dedf7b7b5920'
PREVIOUS_TARGET = {'bytes': 16272, 'sha256': '01fae1fbf2d862d46597a9e82e9eef64bec7d32a17eb411b25d4631243841ff9'}
HELPER = 'tests/hia_reference_profile_history.py'
HELPER_PIN = {'bytes': 2472, 'sha256': 'afd75b65a9ebaacc2c2cef918d43445b42829b66cdbce11b2c5a16e8e982d9e3'}


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('fixture mode history requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def _authority(root, take, expected=None):
    from tests import hia_reference_profile_history as history

    root, captured = Path(root), {}
    def capture(name):
        raw = take(root / name)
        pin(raw)
        if name in captured and captured[name] != raw:
            raise ValueError('fixture mode history input changed between captures')
        captured[name] = raw
        return raw
    try:
        if capture(SOURCE) != EXECUTED_SOURCE:
            raise ValueError('fixture mode history reader differs from executed bytes')
        helper, previous_raw, raw = capture(HELPER), capture(PREVIOUS_FIXTURE), capture(FIXTURE)
        if (pin(helper) != HELPER_PIN or Path(history.__file__).read_bytes() != helper
                or sha256(previous_raw).hexdigest() != PREVIOUS_SHA256
                or sha256(raw).hexdigest() != FIXTURE_SHA256):
            raise ValueError('fixture mode history complete source authority changed')
        previous, value = json.loads(previous_raw), json.loads(raw)
        if (set(value) != {'schema', 'base_commit', 'scope', 'qualification_transferred',
                          'native_default_fixture', 'mode_successor', 'files'}
                or value['schema'] != 'hepta.hia.fixture-mode-source-successor.v1'
                or value['base_commit'] != BASE_COMMIT
                or value['scope'] != 'EXACT_FIXTURE_MODE_STAGING_SOURCE_CONTINUITY'
                or value['qualification_transferred'] is not False
                or value['native_default_fixture'] != {'path': PREVIOUS_FIXTURE, **pin(previous_raw)}
                or previous['schema'] != 'hepta.hia.native-default-source-predecessors.v1'
                or previous['base_commit'] != PREVIOUS_BASE
                or set(value['files']) != set(previous['files'])
                or set(value['mode_successor']) != {'path', 'record'}
                or value['mode_successor']['path'] != TARGET):
            raise ValueError('fixture mode history source relation scope differs')
        for name, record in previous['files'].items():
            if name != TARGET and value['files'][name] != record:
                raise ValueError('fixture mode history changed an unrelated predecessor')
        old, composed = previous['files'][TARGET], value['files'][TARGET]
        change = value['mode_successor']['record']
        if (old['current'] != PREVIOUS_TARGET or change['original'] != PREVIOUS_TARGET
                or change['current'] != composed['current']
                or composed['original'] != old['original']):
            raise ValueError('fixture mode history predecessor binding differs')
        current = capture(TARGET)
        if expected is not None and current != expected:
            raise ValueError('fixture mode history data differs from its physical capture')
        prior = history.restore(current, change)
        original = history.restore(prior, old)
        if history.restore(current, composed) != original:
            raise ValueError('fixture mode history composed inverse differs')
        return value['files'], prior
    finally:
        for name, raw in tuple(captured.items()):
            if capture(name) != raw:
                raise ValueError('fixture mode history input changed at terminal readback')


def records(root, *, take=Path.read_bytes):
    return _authority(root, take)[0]


def predecessor(root, name, data, *, take=Path.read_bytes):
    pin(data)
    if name != TARGET:
        return data
    return _authority(root, take, data)[1]
