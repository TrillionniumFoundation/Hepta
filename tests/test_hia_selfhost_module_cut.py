"""Data-only controls for the actual 127-function Core module boundary."""
from __future__ import annotations

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys
import unittest

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT))
from tools import hia_selfhost_module_cut as cut

SOURCE = PROJECT / 'examples/hia_bootstrap/selfhost.hepta'
SOURCE_SHA256 = '18382c05e9ec42e0fdad06f03be6c4aacfd164dbd190b0a6b8a35a11df93dd23'


class ActualCoreCut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = SOURCE.read_bytes()
        cls.original, cls.library, cls.entry, cls.imports, cls.packets = cut.closed_cut(
            cls.raw, SOURCE_SHA256)

    def test_all_actual_bodies_and_limits_survive_the_closed_cut(self):
        self.assertEqual((len(self.original), len(self.library), len(self.entry)), (127, 90, 37))
        self.assertEqual((sum(len(f.blocks) for f in self.library),
                          sum(len(f.blocks) for f in self.entry)), (956, 572))
        self.assertEqual((sum(f.operations for f in self.library),
                          sum(f.operations for f in self.entry)), (4806, 3381))
        self.assertEqual(len(self.imports), 46)
        self.assertLessEqual(len(self.entry) + len(self.imports), cut.MAX_FUNCTIONS)
        old = {f.name: f.body for f in self.original}
        new = {f.name: f.body for f in (*self.library, *self.entry)}
        self.assertEqual(old, new)
        selected = {f.name for f in self.library}
        self.assertTrue(all(call[2] in selected for f in self.library for call in f.calls))

    def test_actual_bool_function_is_preserved_and_typed(self):
        fn = next(f for f in self.original if f.name == 'f110')
        self.assertEqual(fn.parameter_types, ('bool', 'mutbuf', 'u64'))
        self.assertEqual(sum('bool' in f.parameter_types for f in self.original), 1)
        interface = cut.Interface('f110', 'core_library', 'f110', fn.parameter_types, fn.result)
        self.assertIn('p03050701', interface.private_symbol())
        for value in (0, 1):
            interface.check_external_slot_encoding(((value, 0), (0x1000, 4096), (7, 0)))
        for value in (2, -1, 1 << 64, True):
            with self.subTest(value=repr(value)), self.assertRaises(ValueError):
                interface.check_external_slot_encoding(((value, 0), (0x1000, 4096), (7, 0)))

    def test_scalar_reserved_words_and_descriptor_wrap_are_rejected(self):
        interface = cut.Interface('f110', 'core_library', 'f110', ('bool', 'mutbuf', 'u64'), 'u64')
        invalid = (
            ((1, 1), (0x1000, 4096), (7, 0)),
            ((1, 0), ((1 << 64) - 1, 1), (7, 0)),
            ((1, 0), (0x1000, 4096), (7, 1)),
            ((1, 0), (0x1000, 4096)),
        )
        for slots in invalid:
            with self.subTest(slots=slots), self.assertRaises(ValueError):
                interface.check_external_slot_encoding(slots)

    def test_complete_packets_roundtrip_with_actual_function_records(self):
        for name, raw in self.packets.items():
            with self.subTest(module=name):
                value = cut.unpack_module(raw)
                self.assertEqual(value.module, name)
                self.assertEqual(cut.pack_module(value.module, value.functions,
                                                value.imports, value.exports), raw)
                self.assertEqual(value.functions, self.library if name == 'core_library' else self.entry)
                self.assertLessEqual(len(raw), cut.LIMIT)

    def test_private_signature_does_not_confuse_bool_with_u64(self):
        boolean = cut.Interface('a', 'library', 'f', ('bool', 'mutbuf', 'u64'), 'u64')
        scalar = replace(boolean, params=('u64', 'mutbuf', 'u64'))
        self.assertNotEqual(boolean.private_symbol(), scalar.private_symbol())
        first = self.imports[0]
        bad = replace(first, result='u32' if first.result == 'u64' else 'u64')
        with self.assertRaisesRegex(ValueError, 'signature differ'):
            cut.pack_module('core_entry', self.entry, (bad, *self.imports[1:]), ('f0',))

    def test_imports_cannot_replace_bodies_or_omit_a_required_target(self):
        with self.assertRaises(ValueError):
            cut.pack_module('core_entry', self.entry, self.imports[:-1], ('f0',))
        bad = replace(self.imports[0], alias='f0')
        with self.assertRaises(ValueError):
            cut.pack_module('core_entry', self.entry, (bad, *self.imports[1:]), ('f0',))
        with self.assertRaises(ValueError):
            cut.pack_module('core_entry', self.entry, self.imports + (self.imports[0],), ('f0',))

    def test_untrusted_function_metadata_cannot_hide_a_different_body(self):
        first = self.entry[0]
        forged = replace(first, operations=first.operations - 1)
        with self.assertRaisesRegex(ValueError, 'actual full source bodies'):
            cut.pack_module('core_entry', (forged, *self.entry[1:]), self.imports, ('f0',))

    def test_packet_boundaries_reject_old_profiles_truncation_and_reserved_words(self):
        original = self.packets['core_entry']
        for count in (0, 7, 8, 16, 32, 63, 64, 76, 250, len(original) - 1):
            with self.subTest(truncated=count), self.assertRaises((ValueError, UnicodeError)):
                cut.unpack_module(original[:count])
        for offset, value in ((8, 3), (24, 128), (40, 0), (48, 1), (56, 1)):
            raw = bytearray(original)
            struct.pack_into('<Q', raw, offset, value)
            with self.subTest(offset=offset), self.assertRaises((ValueError, UnicodeError)):
                cut.unpack_module(bytes(raw))
        with self.assertRaises(ValueError):
            cut.unpack_module(b'HIABORC3' + original[8:])
        with self.assertRaises(ValueError):
            cut.unpack_module(original + b'\0')

    def test_full_source_identity_is_required_and_original_inputs_stay_equal(self):
        with self.assertRaisesRegex(ValueError, 'identity changed'):
            cut.closed_cut(self.raw + b'\n', SOURCE_SHA256)
        self.assertEqual(SOURCE.read_bytes(), self.raw)
        self.assertEqual(sha256(self.raw).hexdigest(), SOURCE_SHA256)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=SOURCE)
    args, remaining = parser.parse_known_args()
    SOURCE = args.source.resolve(strict=True)
    unittest.main(argv=[sys.argv[0], *remaining])
