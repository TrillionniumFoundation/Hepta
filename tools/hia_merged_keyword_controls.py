"""Observe the complete current keyword table and two named prior-data cases.

The original twelve test methods remain unmodified. Ten execute with the
physical current compiler. The two methods containing fixed 98-row constants
receive only a fully declared prior table; their result never qualifies the
106-row compiler. Current source tests and native observations stay separate.
"""
from __future__ import annotations

import argparse
import base64
from hashlib import sha256
import importlib
import json
from pathlib import Path
import struct
import sys
from types import ModuleType, SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
SELF = 'tools/hia_merged_keyword_controls.py'
FIXTURE = 'tests/fixtures/hia_merged_keyword_table_v3.json'
TEST = 'tests/test_hia_merged_keyword_controls.py'
ORIGINAL = 'tests/test_hia_selfhost_keyword_modules.py'
ORIGINAL_MODULE = 'tests.test_hia_selfhost_keyword_modules'
CURRENT_MODULE = 'tests.test_hia_merged_keyword_controls'
PROFILE = 'native-merged-keyword-table-106-v3'
FIXTURE_SHA256 = '567f25a96050873a609385074276eb8776a04a69ed833947e91475d1f788bf0d'
EXECUTED_SOURCE = Path(__file__).read_bytes()
SOURCES = (
    ORIGINAL, TEST, 'tools/generate_hia_selfhost_keyword_modules.py',
    'tools/generate_hia_selfhost.py', 'tools/hia_selfhost_keyword_cases.py',
    'tools/hia_selfhost_keyword_delivery.py', 'tools/hia_selfhost_keywords.py',
    'tools/hia_selfhost_limits.py', 'hepta/hia_agent_assembly.py',
    'tools/hia_selfhost_owned_elf.py', 'tools/hia_selfhost_chain_elf.py',
    'tools/hia_selfhost_effects.py', 'tools/hia_selfhost_multi_results.py',
    'tools/hia_selfhost_signed.py', 'tools/hia_selfhost_traps.py',
    'tools/hia_selfhost_returned_loans.py', 'tools/hia_selfhost_cli.py',
    'tools/hia_selfhost_names.py', 'tools/hia_selfhost_exports.py',
    'tools/hia_selfhost_word_memory.py',
    'tools/hia_selfhost_keyword_names.py', 'tools/hia_selfhost_references.py',
    'tools/build_hia_selfhost_keyword_bundle.py',
    'tools/qualify_hia_selfhost_keyword_bundle.py',
    'tools/hia_selfhost_keyword_delivery_cases.py', 'tools/qualify_hia_selfhost.py',
    'tools/qualify_hia_selfhost_cli.py',
    'tools/hia_selfhost_keyword_current_cases.py',
    'tools/hia_selfhost_keyword_child_v2.py',
    'tools/build_hia_keyword_current.py',
    'hepta/hia_opcodes.py', 'hepta/hia_program.py', 'hepta/hia_program_runtime.py',
    'examples/hia_bootstrap/selfhost.hepta',
    'examples/hia_bootstrap/selfhost_keyword_table.hepta',
    'examples/hia_bootstrap/selfhost_keyword_core.hepta',
    'examples/hia_bootstrap/selfhost_keyword_bundle_packer.hepta',
)
RETAINED = (
    ORIGINAL_MODULE + '.KeywordModuleSourceTests.test_complete_keyword_inventory_exact_lengths_ids_and_bytes',
    ORIGINAL_MODULE + '.KeywordModuleSourceTests.test_existing_maximal_regions_do_not_overlap_table',
)
ADDITIONS = {'hepta.hia.program.v6': 301, 'hepta.hia.program.v7': 302,
             'hepta.hia.program.v9': 304, 'buffer.load.u64.le': 401,
             'buffer.load.u64.be': 402, 'buffer.store.u64.le': 403,
             'buffer.store.u64.be': 404, 'selfhost_flat_u64': 405}


def successor_token(token):
    require(type(token) is int and 300 <= token <= 397, 'prior token extent')
    return token if token == 300 else token + (2 if token == 301 else 3)


def require(value, message):
    if not value:
        raise ValueError('merged keyword source domain: ' + message)


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value, 'duplicate fixture field')
        value[key] = item
    return value


def encode_table(words, *, version, count):
    """Canonical complete data image, independently encoded from the author."""
    require(type(words) is dict and len(words) == count, 'complete word inventory')
    require(set(words.values()) == set(range(300, 300 + count))
            and all(type(value) is int for value in words.values()), 'closed token IDs')
    require((version, count) in ((1, 98), (2, 106)), 'unknown table data domain')
    start = 1016592 if version == 1 else 1035032
    record_start = start + 64 + 33 * 16
    size, end = 64 + 33 * 16 + count * 48, record_start + count * 48
    magic = int.from_bytes(b'HIAKWT01' if version == 1 else b'HIAKWT02', 'little')
    raw = bytearray(size)
    struct.pack_into('<8Q', raw, 0, magic, version, start, end, 33, count, 48, 32)
    ordered = sorted(words.items(), key=lambda item: item[1])
    cursor = record_start
    for length in range(33):
        members = []
        for word, token in ordered:
            require(type(word) is str and word.isascii(), 'ASCII keyword required')
            encoded = word.encode('ascii')
            require(0 < len(encoded) <= 32 and b'\0' not in encoded, 'keyword extent')
            if len(encoded) == length:
                members.append((encoded, token))
        struct.pack_into('<2Q', raw, 64 + length * 16, cursor, len(members))
        for encoded, token in members:
            offset = cursor - start
            struct.pack_into('<2Q', raw, offset, length, token)
            raw[offset + 16:offset + 48] = encoded.ljust(32, b'\0')
            cursor += 48
    require(cursor == end, 'complete table terminal extent')
    return bytes(raw)


def checked_current_table(raw, words):
    require(type(raw) is bytes and raw == encode_table(words, version=2, count=106),
            'actual complete current table differs')
    return raw


def flat_cases(suite):
    result = []
    for item in suite:
        result.extend(flat_cases(item) if isinstance(item, unittest.TestSuite) else [item])
    return result


def checked_ids(actual, expected):
    require(type(actual) is list and actual == expected and len(set(actual)) == len(actual),
            'complete ordered test inventory differs')


class Selection:
    def __init__(self, root=ROOT):
        self.root = Path(root).resolve(strict=True)
        require(self.root / SELF == Path(__file__).resolve(), 'physical selected root differs')
        self.captured = {name: (self.root / name).read_bytes() for name in (*SOURCES, SELF, FIXTURE)}
        require(self.captured[SELF] == EXECUTED_SOURCE, 'executed control source differs')
        raw = self.captured[FIXTURE]
        require(sha256(raw).hexdigest() == FIXTURE_SHA256, 'complete explicit fixture pin differs')
        value = json.loads(raw, object_pairs_hook=unique)
        require(type(value) is dict and set(value) == {
            'schema', 'profile', 'current_pins', 'original_ordered_ids',
            'new_ordered_ids', 'retained', 'current_exact_additions',
        } and value['schema'] == 'hepta.hia.merged-keyword-source.v3'
            and value['profile'] == PROFILE, 'complete fixture domain differs')
        require(type(value['current_pins']) is dict and set(value['current_pins']) == set(SOURCES),
                'complete physical source inventory differs')
        for name in SOURCES:
            require(pin(self.captured[name]) == value['current_pins'][name], 'physical source differs: ' + name)
        self.fixture = value
        self.candidate = importlib.import_module('tools.generate_hia_selfhost_keyword_modules')
        self.legacy = importlib.import_module('tools.generate_hia_selfhost')
        require(Path(self.candidate.__file__).resolve() == self.root / 'tools/generate_hia_selfhost_keyword_modules.py'
                and Path(self.legacy.__file__).resolve() == self.root / 'tools/generate_hia_selfhost.py',
                'executing author belongs to another physical root')
        self.fixed_functions = (self.candidate.table_bytes, self.candidate.lower, self.candidate.semantic_nodes)
        self.words = dict(self.legacy.W)
        self.current = checked_current_table(self.candidate.table_bytes(), self.words)
        require(self.candidate.RECORD_COUNT == 106 and self.candidate.TABLE_BYTES == 5680
                and self.candidate.TABLE_START == 1035032 and self.candidate.TABLE_END == 1040712
                and self.candidate.LIMIT == 1048576
                and self.candidate.LAYOUT_VERSION == 2, 'current table extent or unchanged workspace differs')
        require((self.legacy.SCHEMA_STATE, self.legacy.CONST_VALUES, self.legacy.CONST_FLAGS)
                == (1016592, 1016600, 1032984)
                and self.candidate.WORKSPACE_REGIONS[-3:] == (
                    ('schema_state', 1016592, 8), ('scalar_constant_values', 1016600, 2048 * 8),
                    ('scalar_constant_flags', 1032984, 2048)),
                'complete current private constant storage differs')
        previous_end = 0
        for _name, start, size in self.candidate.WORKSPACE_REGIONS:
            require(previous_end <= start and 0 < size and start + size <= 1035032,
                    'current maximal workspace regions overlap the keyword table')
            previous_end = start + size
        require(previous_end == 1035032, 'actual last private storage extent differs')
        additions = value['current_exact_additions']
        require(type(additions) is dict and additions == ADDITIONS
                and all(self.words.get(word) == token for word, token in additions.items()),
                'eight explicit schema, word-memory and ABI tokens differ')
        old = value['retained']
        require(type(old) is dict and old['native_qualification_transferred'] is False,
                'prior data cannot qualify the actual compiler')
        self.prior_words = {word: (300 if token == 300 else 301 if token == 303 else token - 3)
                            for word, token in self.words.items() if word not in additions}
        require(self.prior_words == old['words'] and len(self.prior_words) == 98, 'complete prior dictionary differs')
        self.previous = base64.b64decode(old['table_base64'], validate=True)
        require(self.previous == encode_table(self.prior_words, version=1, count=98)
                and sha256(self.previous).hexdigest() == old['table_sha256'], 'complete prior table relation differs')
        projected = {word: successor_token(token) for word, token in self.prior_words.items()}
        require({**projected, **additions} == self.words
                and encode_table({**projected, **additions}, version=2, count=106) == self.current,
                'current/prior/current byte inverse differs')
        require(pin(self.captured[ORIGINAL]) == old['original_test_source'], 'unchanged complete original test differs')
        self.verify()

    def verify(self):
        require(all((self.root / name).read_bytes() == raw for name, raw in self.captured.items()),
                'physical source changed before terminal')
        require(self.fixed_functions == (self.candidate.table_bytes, self.candidate.lower, self.candidate.semantic_nodes)
                and dict(self.legacy.W) == self.words
                and self.candidate.table_bytes() == self.current, 'executing author or complete table changed')

    def original_suites(self):
        module = importlib.import_module(ORIGINAL_MODULE)
        actual = flat_cases(unittest.defaultTestLoader.loadTestsFromModule(module))
        checked_ids([case.id() for case in actual], self.fixture['original_ordered_ids'])
        require(len(actual) == 12 and set(RETAINED) <= {case.id() for case in actual}, 'original twelve tests differ')
        current = unittest.TestSuite(case for case in actual if case.id() not in RETAINED)
        require(current.countTestCases() == 10, 'current original test selection differs')
        # Execute the complete original test source in its own named namespace.
        # Only two declared methods receive finite prior table data. No canonical
        # source reader or public compiler module is modified.
        prior = ModuleType('tests._merged_keyword_prior_98_data')
        prior.__file__ = str(self.root / ORIGINAL)
        prior.__package__ = 'tests'
        exec(compile(self.captured[ORIGINAL], prior.__file__, 'exec'), vars(prior))
        old = self.fixture['retained']
        values = dict(vars(self.candidate))
        values.update(table_bytes=lambda: self.previous, TABLE_BYTES=5296, TABLE_START=1016592,
                      RECORD_START=1017184, TABLE_END=1021888,
                      RECORD_COUNT=98, LAYOUT_VERSION=1, TABLE_MAGIC=old['header_words'][0],
                      HEADER_WORDS=tuple(old['header_words']),
                      WORKSPACE_REGIONS=tuple(tuple(row) for row in old['workspace_regions']))
        prior.candidate = SimpleNamespace(**values)
        prior.legacy = SimpleNamespace(**{**vars(self.legacy), 'W': dict(self.prior_words)})
        retained = unittest.TestSuite(prior.KeywordModuleSourceTests(name.rsplit('.', 1)[1]) for name in RETAINED)
        self.verify()
        return current, retained

    def observation(self):
        self.verify()
        return {'profile': PROFILE, 'actual_current_tokens': 106, 'actual_current_table_bytes': 5680,
                'named_prior_tokens': 98, 'named_prior_table_bytes': 5296,
                'current_table_sha256': sha256(self.current).hexdigest(),
                'prior_table_sha256': sha256(self.previous).hexdigest(),
                'current_exact_additions': dict(self.fixture['current_exact_additions']),
                'captured_files': {name: pin(raw) for name, raw in self.captured.items()},
                'cold_qualified': False, 'installed_qualified': False,
                'prior_observation_qualifies_current_compiler': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    selected = Selection()
    current, retained = selected.original_suites()
    new = unittest.defaultTestLoader.loadTestsFromName(CURRENT_MODULE)
    checked_ids([case.id() for case in flat_cases(new)], selected.fixture['new_ordered_ids'])
    outcomes = {}
    for label, suite in (('current_original_10', current), ('retained_table_data_2', retained), ('current_controls', new)):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
        outcomes[label] = {'run': result.testsRun, 'failures': len(result.failures),
                           'errors': len(result.errors), 'skipped': len(result.skipped)}
        selected.verify()
    report = {**selected.observation(), 'test_domains': outcomes}
    if args.report:
        with args.report.open('x', encoding='utf-8') as stream:
            stream.write(json.dumps(report, indent=2, sort_keys=True) + '\n')
    print(json.dumps(report, sort_keys=True))
    require(all(not (row['failures'] or row['errors'] or row['skipped']) for row in outcomes.values()),
            'one complete declared test domain failed')


if __name__ == '__main__':
    main()
