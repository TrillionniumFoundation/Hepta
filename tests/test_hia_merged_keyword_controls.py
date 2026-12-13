"""Current 106-row keyword controls; prior 98-row data grants no new authority."""
from hashlib import sha256
import struct
import unittest

from tools import hia_merged_keyword_controls as gate


class MergedKeywordSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected = gate.Selection()

    @classmethod
    def tearDownClass(cls):
        cls.selected.verify()

    def test_complete_actual_106_table_has_exact_current_header_and_words(self):
        current = self.selected.current
        self.assertEqual(struct.unpack_from('<8Q', current),
                         (int.from_bytes(b'HIAKWT02', 'little'), 2, 1035032, 1040712, 33, 106, 48, 32))
        self.assertEqual(len(current), 5680)
        self.assertEqual(set(self.selected.words.values()), set(range(300, 406)))
        self.assertEqual(gate.checked_current_table(current, self.selected.words), current)
        self.assertEqual(1048576 - 1040712, 7864)

    def test_complete_prior_inverse_maps_every_token_and_eight_named_additions(self):
        selected = self.selected
        extra = selected.fixture['current_exact_additions']
        self.assertEqual(extra, gate.ADDITIONS)
        self.assertEqual(len(extra), 8)
        self.assertEqual(set(selected.words) - set(selected.prior_words), set(extra))
        self.assertEqual(gate.encode_table(selected.prior_words, version=1, count=98), selected.previous)
        projected = {word: gate.successor_token(token) for word, token in selected.prior_words.items()}
        self.assertEqual(gate.encode_table({**projected, **extra}, version=2, count=106), selected.current)
        self.assertEqual(sum(selected.words[word] != token for word, token in selected.prior_words.items()), 97)

    def test_prior_layout_cannot_be_admitted_as_current(self):
        with self.assertRaises(ValueError):
            gate.checked_current_table(self.selected.previous, self.selected.words)
        for offset in range(0, 64, 8):
            changed = bytearray(self.selected.current)
            changed[offset] ^= 1
            with self.subTest(header=offset), self.assertRaises(ValueError):
                gate.checked_current_table(bytes(changed), self.selected.words)

    def test_every_bucket_record_and_payload_is_part_of_exact_current_data(self):
        current = self.selected.current
        # Mutate every bucket and every record's size, ID and occupied payload.
        offsets = list(range(64, 64 + 33 * 16, 8))
        for at in range(64 + 33 * 16, len(current), 48):
            size, _token = struct.unpack_from('<2Q', current, at)
            offsets.extend((at, at + 8, *(at + 16 + i for i in range(size))))
        for at in offsets:
            changed = bytearray(current)
            changed[at] ^= 1
            with self.subTest(byte=at), self.assertRaises(ValueError):
                gate.checked_current_table(bytes(changed), self.selected.words)

    def test_missing_extra_duplicate_and_unknown_word_ids_refuse(self):
        current = self.selected.words
        variants = []
        missing = dict(current)
        missing.pop(next(iter(missing)))
        variants.append(missing)
        variants.append({**current, 'unlisted': 406})
        duplicate = dict(current)
        duplicate[next(iter(duplicate))] = 405
        variants.append(duplicate)
        bad = dict(current)
        bad[next(iter(bad))] = True
        variants.append(bad)
        for changed in variants:
            with self.subTest(words=len(changed)), self.assertRaises(ValueError):
                gate.encode_table(changed, version=2, count=106)

    def test_original_twelve_ids_are_complete_and_only_two_use_prior_data(self):
        current, retained = self.selected.original_suites()
        self.assertEqual(current.countTestCases(), 10)
        self.assertEqual(retained.countTestCases(), 2)
        actual = [case.id() for case in gate.flat_cases(current)]
        self.assertFalse(set(actual) & set(gate.RETAINED))
        self.assertEqual(set(actual) | set(gate.RETAINED), set(self.selected.fixture['original_ordered_ids']))
        expected = self.selected.fixture['original_ordered_ids']
        for changed in (expected[:-1], expected + ['unlisted'], expected + expected[:1], list(reversed(expected))):
            with self.assertRaises(ValueError):
                gate.checked_ids(changed, expected)

    def test_actual_lookup_and_all_generated_components_use_admitted_v9(self):
        from hepta.hia_agent_assembly import assemble_program
        from tools.hia_selfhost_keyword_cases import lookup_source
        for offset in (0, 3):
            document = assemble_program(lookup_source(offset)).as_dict()
            self.assertEqual(document['schema'], 'hepta.hia.program.v9')
            self.assertEqual(len(document['functions']), 3)
        for name in self.selected.candidate.SOURCE_PATHS.values():
            raw = self.selected.captured[name]
            self.assertEqual(assemble_program(raw).as_dict()['schema'], 'hepta.hia.program.v9')

    def test_observation_does_not_transfer_prior_or_cold_qualification(self):
        report = self.selected.observation()
        self.assertEqual(report['actual_current_tokens'], 106)
        self.assertEqual(report['named_prior_tokens'], 98)
        self.assertIs(report['cold_qualified'], False)
        self.assertIs(report['installed_qualified'], False)
        self.assertIs(report['prior_observation_qualifies_current_compiler'], False)
        self.assertEqual(report['current_table_sha256'], sha256(self.selected.current).hexdigest())
        self.assertEqual(set(report['captured_files']), set(gate.SOURCES) | {gate.SELF, gate.FIXTURE})

    def test_v9_component_profile_has_explicit_entry_and_preserves_legacy_refusal(self):
        from hepta.hia_agent_assembly import assemble_program
        from tools.hia_selfhost_keyword_delivery_cases import component_profile_source, profile_source
        source = self.selected.captured['examples/hia_bootstrap/selfhost_keyword_table.hepta']
        with self.assertRaises(ValueError):
            profile_source(source, 'selfhost_elf')
        changed = component_profile_source(source, 'selfhost_elf')
        self.assertEqual(changed.split(b'\n', 1)[1], source.split(b'\n', 1)[1])
        self.assertEqual(assemble_program(changed).as_dict()['schema'], 'hepta.hia.program.v9')
        for old in (b'hepta.hia.program.v7', b'hepta.hia.program.v10', b'unknown'):
            with self.subTest(header=old), self.assertRaises(ValueError):
                component_profile_source(source.replace(b'hepta.hia.program.v9', old, 1), 'selfhost_elf')
        with self.assertRaises(ValueError):
            component_profile_source(source, 'two words')

    def test_current_adapter_and_unchanged_frame_version_are_explicit(self):
        from tools.build_hia_selfhost_keyword_bundle import frame, inspect_bundle
        candidate = self.selected.candidate
        old, old_holes = candidate.adapter_template()
        current, current_holes = candidate.current_adapter_template()
        prior_compare = b'\x3d' + struct.pack('<I', 5296)
        current_compare = b'\x3d' + struct.pack('<I', 5680)
        self.assertEqual(old.count(prior_compare), 1)
        self.assertEqual(current, old.replace(prior_compare, current_compare, 1))
        self.assertEqual(old_holes, current_holes)
        self.assertEqual(len(current), 395)
        self.assertEqual(struct.unpack_from('<4Q', frame(b'A', b'B')),
                         (candidate.FRAME_MAGIC, 1, 1, 1))
        expected = bytearray(current)
        for key, at in current_holes.items():
            target = len(current) + (1 if key == 'semantic' else 0)
            struct.pack_into('<i', expected, at, target - at - 4)
        self.assertEqual(inspect_bundle(bytes(expected) + b'AB', b'A', b'B')['fixed_component_call_count'], 2)
        with self.assertRaises(ValueError):
            inspect_bundle(old + b'AB', b'A', b'B')


if __name__ == '__main__':
    unittest.main()
