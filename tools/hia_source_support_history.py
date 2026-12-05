"""Exact support-registration successor; every earlier source authority is retained.

The seven explicit additions register six already shipped support files and
this reader. This module exposes comparison bytes only. It neither changes
the current resource inventory nor grants qualification to current products.
"""
from difflib import SequenceMatcher
from hashlib import sha256
from pathlib import Path

SELF = 'tools/hia_source_support_history.py'
CALLER = 'tests/test_hia_agent_installed_resources.py'
ADDITIONAL_SUPPORT = ('tests/fixtures/hia_verified_record_original_02230712.py.txt',
 'tests/hia_slot_terminal_source_fixture.py',
 'tests/test_hia_slot_terminal_source_fixture.py',
 'tools/hia_verified_record_reference.py',
 'tests/fixtures/hia_slot_terminal_source_fixture_v1.json',
 'tests/test_hia_verified_record_reference.py',
 'tools/hia_source_support_history.py')
RELATION = {'current': {'bytes': 104937,
             'sha256': '604c4c7928143e0e1b4931794d49ba3bb55f5d01ee1d02a071c21c5ac2e253b7'},
 'original': {'bytes': 104564,
              'sha256': '4e200feddf33e250d3d53d30e71a491c53ef081044f10905f85e375cfab622df'},
 'splices': [{'after': "    'tests/fixtures/hia_verified_record_original_02230712.py.txt',\n"
                       "    'tests/hia_slot_terminal_source_fixture.py',\n"
                       "    'tests/test_hia_slot_terminal_source_fixture.py',\n"
                       "    'tools/hia_verified_record_reference.py',\n"
                       "    'tests/fixtures/hia_slot_terminal_source_fixture_v1.json',\n"
                       "    'tests/test_hia_verified_record_reference.py',\n"
                       "    'tools/hia_source_support_history.py',\n",
              'before': '',
              'offset': 51375}]}
_EXECUTED_PATH = Path(__file__)
_EXECUTED_SOURCE = _EXECUTED_PATH.read_bytes()


def pin(raw):
    if type(raw) is not bytes:
        raise ValueError('support source relation requires complete immutable bytes')
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def verify_executed_source(raw):
    if (type(raw) is not bytes or raw != _EXECUTED_SOURCE
            or _EXECUTED_PATH.read_bytes() != _EXECUTED_SOURCE):
        raise ValueError('support source imported another complete reader')


def predecessor(raw):
    if pin(raw) != RELATION['current']:
        raise ValueError('support registration complete current source differs')
    if len(RELATION['splices']) != 1:
        raise ValueError('support registration requires one explicit addition')
    change = RELATION['splices'][0]
    offset = change['offset']
    before, after = change['before'].encode(), change['after'].encode()
    if (type(offset) is not int or offset < 0 or before or not after
            or raw[offset:offset + len(after)] != after
            or after != ''.join('    ' + repr(name) + ',\n'
                                for name in ADDITIONAL_SUPPORT).encode()):
        raise ValueError('support registration exact seven-path addition differs')
    prior = raw[:offset] + raw[offset + len(after):]
    if pin(prior) != RELATION['original'] or prior[:offset] + after + prior[offset:] != raw:
        raise ValueError('support registration complete inverse or forward replay differs')
    return prior


def extend_record(raw, prior, original, record):
    """Compose exact bytes with the old fixed relation, retaining its endpoint."""
    if (predecessor(raw) != prior or pin(prior) != record['current']
            or pin(original) != record['original']):
        raise ValueError('support registration composition changed an original endpoint')
    before, after = original.decode().splitlines(keepends=True), raw.decode().splitlines(keepends=True)
    splices = []
    for tag, i, j, x, y in SequenceMatcher(None, before, after, autojunk=False).get_opcodes():
        if tag != 'equal':
            splices.append({'offset': len(''.join(before[:i]).encode()),
                            'before': ''.join(before[i:j]), 'after': ''.join(after[x:y])})
    replay = original
    for change in reversed(splices):
        at, old, new = change['offset'], change['before'].encode(), change['after'].encode()
        if replay[at:at + len(old)] != old:
            raise ValueError('support registration composed forward splice differs')
        replay = replay[:at] + new + replay[at + len(old):]
    if replay != raw:
        raise ValueError('support registration composed complete forward replay differs')
    return {'original': dict(record['original']), 'current': dict(RELATION['current']),
            'splices': splices}
