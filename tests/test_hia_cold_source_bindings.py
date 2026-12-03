"""Source-data binding controls; no native qualification is synthesized here."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools import generate_hia_cold_source_bindings as binding


class ColdCompilerSourceBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path(__file__).resolve().parents[1]
        cls.outputs, cls.profile, changes = binding.prepare(cls.root, check=True)
        if changes:
            raise AssertionError(changes)
        cls.identity = binding.current_identity(cls.root)

    def raw_plan(self, phase):
        return self.outputs[binding.PLAN_DIR + "/" + phase + ".hiacases"]

    def replace_literal(self, phase, ordinal, data):
        nodes = binding.decode_plan(self.raw_plan(phase))
        op, identifier, args, _ = nodes[ordinal]
        self.assertEqual(op, 2)
        nodes[ordinal] = (op, identifier, args, data)
        return binding.encode_plan(nodes)

    def test_actual_source_and_all_sixty_original_inverses(self):
        raw = (self.root / binding.COMPILER).read_bytes()
        self.assertEqual(binding.pin(raw), {
            key: self.profile["compiler_source"][key] for key in ("bytes", "sha256")})
        names = self.profile["function_names"]
        self.assertEqual(len(names), len(self.profile["canonical_function_symbols"]))
        self.assertEqual(names[0], "compile")
        self.assertEqual(names[13], "wrapper")
        self.assertEqual(names[120], "scan_line")
        self.assertEqual(len(names), 128)
        self.assertEqual(self.profile["schema"], binding.PROFILE_SCHEMA)
        self.assertEqual(len(self.profile["plans"]), 5)
        self.assertEqual(self.profile["compiler_structure"], {
            "functions": 128, "blocks": 1503,
            "backward_direct_calls": 1153, "direct_tail_self_calls": 1})
        self.assertEqual(self.profile["preserved"]["source_statistic_predicates"], 4)
        self.assertEqual(self.profile["preserved"]["unaffected_plans_byte_identical"], 55)
        self.assertFalse(self.profile["compiler_structure_origin"]
                         ["native_execution_used_to_set_expected_values"])
        self.assertEqual(self.profile["preserved"]["phase_count"], 60)
        self.assertEqual(self.profile["preserved"]["node_count"], 479882)
        self.assertEqual(self.profile["preserved"]["native_source_count"], 1882)
        self.assertEqual(sum(len(p["literal_bindings"]) for p in self.profile["plans"]), 10)
        self.assertTrue(all(p["inverse_complete_bytes_verified"] for p in self.profile["plans"]))
        self.assertFalse(self.profile["whole_cold_qualified"])

    def test_wrong_source_length_is_rejected(self):
        prefix = b"HIAQMU01" + struct.pack(
            "<2Q", 3, self.identity["compiler_source"]["bytes"] + 1) + b"f13"
        raw = self.replace_literal("base", 147, prefix)
        with self.assertRaisesRegex(ValueError, "source binding payload mismatch"):
            binding.rebind_plan("base", raw, self.identity)

    def test_missing_function_name_is_rejected(self):
        table = binding.name_table(self.identity["function_names"][:-1])
        raw = self.replace_literal("original-names", 19043, table)
        with self.assertRaisesRegex(ValueError, "source binding payload mismatch"):
            binding.rebind_plan("original-names", raw, self.identity)

    def test_reordered_function_names_are_rejected(self):
        names = list(self.identity["function_names"])
        names[0], names[1] = names[1], names[0]
        raw = self.replace_literal("modified-names", 19043, binding.name_table(names))
        with self.assertRaisesRegex(ValueError, "source binding payload mismatch"):
            binding.rebind_plan("modified-names", raw, self.identity)

    def test_replaced_source_sha_is_rejected_by_complete_check(self):
        original_read = binding.read_regular
        metadata = binding.decode_json(original_read(self.root, binding.METADATA))
        metadata[binding.PROFILE_KEY]["compiler_source"]["sha256"] = "0" * 64
        replacement = binding.json_bytes(metadata, sorted_keys=True)

        def read(root, name):
            return replacement if name == binding.METADATA else original_read(root, name)

        with patch.object(binding, "read_regular", side_effect=read):
            with self.assertRaisesRegex(ValueError, "profile differs"):
                binding.prepare(self.root, check=True)

    def test_current_check_rejects_a_complete_stale_plan(self):
        phase = "reference-names"
        nodes = binding.decode_plan(self.raw_plan(phase))
        for ordinal, (_, old, _) in binding.replacements(phase, self.identity).items():
            op, identifier, args, _ = nodes[ordinal]
            nodes[ordinal] = (op, identifier, args, old)
        original = binding.encode_plan(nodes)
        self.assertEqual(binding.pin(original)["sha256"],
                         binding.SPECS[phase]["original_sha256"])
        original_read = binding.read_regular
        catalog = binding.decode_json(original_read(self.root, binding.CATALOG))
        for row in catalog:
            if row["id"] == phase:
                row["plan_sha256"] = binding.SPECS[phase]["original_sha256"]
        metadata = binding.decode_json(original_read(self.root, binding.METADATA))
        metadata["native_cold_qualification"]["phase_plan_catalog"] = copy.deepcopy(catalog)
        description_name = binding.PLAN_DIR + "/" + phase + ".json"
        description = binding.decode_json(original_read(self.root, description_name))
        for ordinal, (_, old, _) in binding.replacements(phase, self.identity).items():
            description[ordinal]["payload_bytes"] = len(old)
        replacements = {
            binding.CATALOG: binding.json_bytes(catalog),
            binding.METADATA: binding.json_bytes(metadata, sorted_keys=True),
            binding.PLAN_DIR + "/" + phase + ".hiacases": original,
            description_name: binding.json_bytes(description, compact=True),
        }

        def read(root, name):
            return replacements[name] if name in replacements else original_read(root, name)

        with patch.object(binding, "read_regular", side_effect=read):
            with self.assertRaisesRegex(ValueError, "stale compiler source bindings"):
                binding.prepare(self.root, check=True)


    def test_all_four_source_structure_predicates_are_independently_bound(self):
        for index, field in enumerate(binding.STRUCTURE_FIELDS):
            with self.subTest(field=field):
                nodes = binding.decode_plan(self.raw_plan("reference-core"))
                ordinal = 497 + index
                op, identifier, args, data = nodes[ordinal]
                changed = list(args)
                current = self.identity["compiler_structure"][field]
                old = binding.ORIGINAL_STRUCTURE[field]
                changed[3] = old if old != current else current + 1
                nodes[ordinal] = (op, identifier, tuple(changed), data)
                with self.assertRaisesRegex(ValueError, "source structure predicate mismatch"):
                    binding.rebind_plan("reference-core",
                                        binding.encode_plan(nodes), self.identity)

    def test_structure_opcode_handle_offset_width_and_mask_cannot_change(self):
        original = binding.decode_plan(self.raw_plan("reference-core"))
        for name, field, value in (
                ("handle", 0, 21), ("offset", 1, 16), ("width", 2, 4),
                ("mask", 4, binding.WORD_MASK - 1)):
            with self.subTest(field=name):
                nodes = list(original)
                op, identifier, args, data = nodes[497]
                changed = list(args)
                changed[field] = value
                nodes[497] = (op, identifier, tuple(changed), data)
                with self.assertRaisesRegex(ValueError, "source structure predicate mismatch"):
                    binding.rebind_plan("reference-core",
                                        binding.encode_plan(nodes), self.identity)
        nodes = list(original)
        _, identifier, args, data = nodes[497]
        nodes[497] = (6, identifier, args, data)
        with self.assertRaisesRegex(ValueError, "source structure predicate mismatch"):
            binding.rebind_plan("reference-core", binding.encode_plan(nodes), self.identity)

    def test_original_source_counter_is_bound_before_derivation(self):
        original_read = binding.read_regular
        def read(root, name):
            raw = original_read(root, name)
            return raw + b"# foreign counter\\n" if name == binding.STRUCTURE_ORACLE else raw
        with patch.object(binding, "read_regular", side_effect=read):
            with self.assertRaisesRegex(ValueError, "original source-structure counter changed"):
                binding.compiler_structure(
                    self.root, original_read(self.root, binding.COMPILER))

    def test_only_exact_legacy_profile_can_migrate_and_cannot_pass_current_check(self):
        original_read = binding.read_regular
        phase = "reference-core"
        nodes = binding.decode_plan(self.raw_plan(phase))
        for index, field in enumerate(binding.STRUCTURE_FIELDS):
            ordinal = 497 + index
            op, identifier, args, data = nodes[ordinal]
            values = list(args)
            values[3] = binding.ORIGINAL_STRUCTURE[field]
            nodes[ordinal] = (op, identifier, tuple(values), data)
        original = binding.encode_plan(nodes)
        self.assertEqual(binding.pin(original)["sha256"],
                         binding.SPECS[phase]["original_sha256"])
        catalog = binding.decode_json(original_read(self.root, binding.CATALOG))
        for row in catalog:
            if row["id"] == phase:
                row["plan_sha256"] = binding.SPECS[phase]["original_sha256"]
        metadata = binding.decode_json(original_read(self.root, binding.METADATA))
        metadata[binding.PROFILE_KEY] = binding.legacy_v1_profile(self.profile)
        metadata["native_cold_qualification"]["phase_plan_catalog"] = copy.deepcopy(catalog)
        description_name = binding.PLAN_DIR + "/" + phase + ".json"
        description = binding.decode_json(original_read(self.root, description_name))
        for index, field in enumerate(binding.STRUCTURE_FIELDS):
            description[497 + index]["args"][3] = binding.ORIGINAL_STRUCTURE[field]
        replacements = {
            binding.CATALOG: binding.json_bytes(catalog),
            binding.METADATA: binding.json_bytes(metadata, sorted_keys=True),
            binding.PLAN_DIR + "/" + phase + ".hiacases": original,
            description_name: binding.json_bytes(description, compact=True),
        }
        def read(root, name):
            return replacements[name] if name in replacements else original_read(root, name)
        with patch.object(binding, "read_regular", side_effect=read):
            outputs, profile, changed = binding.prepare(self.root, check=False)
            self.assertEqual(profile, self.profile)
            self.assertEqual(outputs, self.outputs)
            self.assertEqual(len(changed), 4)
            with self.assertRaisesRegex(ValueError, "profile differs"):
                binding.prepare(self.root, check=True)
        metadata[binding.PROFILE_KEY]["compiler_source"]["sha256"] = "0" * 64
        replacements[binding.METADATA] = binding.json_bytes(metadata, sorted_keys=True)
        with patch.object(binding, "read_regular", side_effect=read):
            with self.assertRaisesRegex(ValueError, "profile differs"):
                binding.prepare(self.root, check=False)



if __name__ == "__main__":
    unittest.main()
