"""Current fixed Core rows must satisfy the unchanged native digest predicate."""
from hashlib import sha256
from pathlib import Path
import re
import struct
import unittest

from tools.hia_core_static_policy import (
    ROLE_ORDER, STATIC_ROLES, bind_static_adapter_pins, current_static_records,
    verify_static_adapter_pins,
)

ROOT = Path(__file__).resolve().parents[1]
POLICY = ROOT / 'examples/hia_bootstrap/source_core_application.hepta'
HISTORICAL_POLICY_SHA = '7d728eb4d3668347a4ff5a4bba7e3b396d8bf560e441d8c2d2a02a5e48dda84b'
HISTORICAL_ROW_SHA = 'b9e339d989e7c844e5db574c72aa1a49dbf19713131818901a5335503d8c4393'
CURRENT_ROW_SHA = '3cade7df9b192145442c40e931604b0eebb76a3968a5c4d6d9e0b172aefdf36e'


class StaticCorePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.policy = POLICY.read_bytes()
        cls.templates = {g: (ROOT / ('examples/hia_bootstrap/core_edit/adapter_templates_' + g + '.hepta')).read_bytes()
                         for g in 'ab'}
        relay = (ROOT / 'tools/hia_core_edit_register_relay.inc').read_bytes()
        cls.sources = {name: (ROOT / ('tools/hia_core_edit_' + name + '.S')).read_bytes().replace(
            b'.include "hia_core_edit_register_relay.inc"\n', relay) for name in ROLE_ORDER}

    def historical_policy(self):
        text = self.policy.decode('ascii')
        for name, word in zip(('v268', 'v278', 'v288', 'v298'),
                              struct.unpack('<4Q', bytes.fromhex(HISTORICAL_ROW_SHA)), strict=True):
            start = text.index('fn f27(')
            stop = text.index('\nend\n', start) + len('\nend\n')
            block, count = re.subn(r'(' + name + r':u64 = const\(\) \{"value":)\d+(\})',
                                  lambda m: m[1] + str(word) + m[2], text[start:stop])
            self.assertEqual(count, 1)
            text = text[:start] + block + text[stop:]
        self.assertEqual(sha256(text.encode()).hexdigest(), HISTORICAL_POLICY_SHA)
        return text.encode()

    def test_current_complete_rows_match_native_policy(self):
        rows = verify_static_adapter_pins(self.policy, self.templates, self.sources)
        self.assertEqual(set(rows), set(range(1, 14)))
        self.assertEqual(sha256(rows[7]).hexdigest(), CURRENT_ROW_SHA)

    def test_historical_exact_policy_rejects_current_publication_record(self):
        with self.assertRaisesRegex(ValueError, 'row digest differs: publish_program'):
            verify_static_adapter_pins(self.historical_policy(), self.templates, self.sources)

    def test_every_record_retains_complete_source_stub_and_layout(self):
        rows = current_static_records(self.templates, self.sources)
        for ordinal, row in rows.items():
            with self.subTest(ordinal=ordinal, role=ROLE_ORDER[ordinal - 1]):
                size, count = struct.unpack_from('<2Q', row, 96)
                self.assertEqual(len(row), 112 + 8 * count + size)
                self.assertEqual(row[:32], sha256(self.sources[ROLE_ORDER[ordinal - 1]]).digest())
                self.assertEqual(row[32:64], sha256(row[112 + 8 * count:]).digest())
        self.assertEqual(STATIC_ROLES['publish_program'], 11)
        self.assertEqual(len(rows[7]), 2510)

    def test_only_four_words_change_and_twelve_rows_stay_identical(self):
        old = self.historical_policy()
        new = bind_static_adapter_pins(old, self.templates, self.sources)
        changed = [(a, b) for a, b in zip(old.splitlines(), new.splitlines(), strict=True) if a != b]
        self.assertEqual(len(changed), 4)
        self.assertEqual([a.split(b':')[0].strip() for a, _ in changed],
                         [b'v268', b'v278', b'v288', b'v298'])
        self.assertEqual(new, self.policy)
        self.assertEqual(old[:old.index(b'fn f27(')], new[:new.index(b'fn f27(')])
        self.assertEqual(old[old.index(b'\nfn f28('):], new[new.index(b'\nfn f28('):])

    def test_binding_is_idempotent(self):
        once = bind_static_adapter_pins(self.historical_policy(), self.templates, self.sources)
        self.assertEqual(bind_static_adapter_pins(once, self.templates, self.sources), once)

    def test_template_selector_role_mutation_is_rejected(self):
        changed = dict(self.templates)
        old = b'v51:u64 = const() {"value":7}'
        self.assertEqual(changed['b'].count(old), 1)
        changed['b'] = changed['b'].replace(old, b'v51:u64 = const() {"value":8}', 1)
        with self.assertRaisesRegex(ValueError, 'selector or helpers differ'):
            bind_static_adapter_pins(self.policy, changed, self.sources)

    def test_template_writer_semantics_mutation_is_rejected(self):
        changed = dict(self.templates)
        old = b'v24:u64 = int.shr.checked(v13,v23)'
        self.assertEqual(changed['b'].count(old), 1)
        changed['b'] = changed['b'].replace(old, b'v24:u64 = int.shl.checked(v13,v23)', 1)
        with self.assertRaisesRegex(ValueError, 'selector or helpers differ'):
            current_static_records(changed, self.sources)

    def test_literal_overlap_missing_write_and_nonliteral_call_are_rejected(self):
        raw = self.templates['b']
        start, stop = raw.index(b'fn f6('), raw.index(b'\nfn f7(')
        block = raw[start:stop]
        changes = (
            block.replace(b'v9:u64 = const() {"value":0}', b'v9:u64 = const() {"value":1}', 1),
            block.replace(b'  v12:u64 = call(v6,v9,v10,v11) {"function":"f9"}\n', b'', 1),
            block.replace(b'call(v6,v9,v10,v11) {"function":"f9"}', b'call(v6,v9,v10,v11) {"function":"f8"}', 1),
        )
        for changed_block in changes:
            self.assertNotEqual(changed_block, block)
            changed = dict(self.templates, b=raw[:start] + changed_block + raw[stop:])
            with self.subTest(block_sha=sha256(changed_block).hexdigest()), self.assertRaises(ValueError):
                current_static_records(changed, self.sources)

    def test_truncated_or_oversized_record_return_is_rejected(self):
        raw = self.templates['b']
        start, stop = raw.index(b'fn f6('), raw.index(b'\nfn f7(')
        block = raw[start:stop]
        for old, new in ((b'v3:u64 = const() {"value":2510}', b'v3:u64 = const() {"value":2509}'),
                         (b'v949:u64 = const() {"value":2510}', b'v949:u64 = const() {"value":2511}')):
            self.assertEqual(block.count(old), 1)
            changed = dict(self.templates, b=raw[:start] + block.replace(old, new, 1) + raw[stop:])
            with self.subTest(old=old), self.assertRaises(ValueError):
                current_static_records(changed, self.sources)

    def test_physical_source_mismatch_cannot_be_rebound(self):
        changed = dict(self.sources, publish_program=self.sources['publish_program'] + b'\n')
        with self.assertRaisesRegex(ValueError, 'template source differs: publish_program'):
            bind_static_adapter_pins(self.policy, self.templates, changed)

    def test_complete_inventory_and_bytes_types_are_required(self):
        for sources in ({k: v for k, v in self.sources.items() if k != 'catalog'},
                        dict(self.sources, extra=b'x'), dict(self.sources, catalog=bytearray(self.sources['catalog']))):
            with self.subTest(keys=list(sources)), self.assertRaises(ValueError):
                current_static_records(self.templates, sources)
        for templates in ({'a': self.templates['a']}, dict(self.templates, c=b'x')):
            with self.subTest(keys=list(templates)), self.assertRaises(ValueError):
                current_static_records(templates, self.sources)

    def test_policy_ordinal_and_predicate_changes_are_rejected(self):
        raw = self.policy
        start, stop = raw.index(b'fn f27('), raw.index(b'\nfn f28(')
        block = raw[start:stop]
        for old, new in ((b'v260:u64 = const() {"value":7}', b'v260:u64 = const() {"value":8}'),
                         (b'v269:bool = compare.eq(v267,v268)', b'v269:bool = compare.ne(v267,v268)')):
            self.assertEqual(block.count(old), 1)
            changed = raw[:start] + block.replace(old, new, 1) + raw[stop:]
            with self.subTest(old=old), self.assertRaisesRegex(ValueError, 'predicates or ordinals differ'):
                bind_static_adapter_pins(changed, self.templates, self.sources)


if __name__ == '__main__':
    unittest.main()
