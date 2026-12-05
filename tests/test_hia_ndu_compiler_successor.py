"""A compiler successor retains the complete NDU source and product boundary."""
from copy import deepcopy
from hashlib import sha256
import json
import unittest

from tools.build_hia_ndu_compiler_successor import (
    CONTRACT, ROOT, SELFHOST, THRESHOLD_SOURCES, encoded, successor_contract,
)


class NduCompilerSuccessorTests(unittest.TestCase):
    def setUp(self):
        self.previous = json.loads((ROOT / CONTRACT).read_bytes())
        self.sources = {name: name.encode("ascii") for name in self.previous["source_files"]}
        self.previous["source_files"] = {
            name: sha256(raw).hexdigest() for name, raw in self.sources.items()
        }
        self.previous["context_construction"]["two_exact_constructions"] = True
        self.previous["current_construction"]["native_pack_calls"] = 2
        self.sources[SELFHOST] += b"\ncurrent compiler source\n"

    def make(self):
        return successor_contract(encoded(self.previous), self.sources,
                                  b"actual compiler image", b"actual source builder")

    def test_exact_boundaries_and_predecessor_are_retained(self):
        before = deepcopy(self.previous)
        value = self.make()
        self.assertEqual(self.previous, before)
        for key in ("products", "rank_roles", "native_protocols", "source_kit_transport"):
            self.assertEqual(value[key], before[key], key)
        self.assertEqual(len(value["source_files"]), 89)
        self.assertEqual({name for name in value["source_files"]
                          if value["source_files"][name] != before["source_files"][name]}, {SELFHOST})
        self.assertEqual(value["predecessor_contract_sha256"], sha256(encoded(before)).hexdigest())
        self.assertEqual(value["current_construction"]["compiler"], {
            "bytes": 21, "sha256": sha256(b"actual compiler image").hexdigest()})
        self.assertEqual(value["current_construction"]["source_builder"], {
            "bytes": 21, "sha256": sha256(b"actual source builder").hexdigest()})

    def test_old_observations_are_not_new_qualification(self):
        value = self.make()
        self.assertNotIn("two_exact_constructions", value["context_construction"])
        self.assertNotIn("native_pack_calls", value["current_construction"])
        self.assertEqual(value["context_construction"]["required_exact_constructions"], 2)
        self.assertEqual(value["current_construction"]["required_independent_constructions"], 2)
        self.assertIn("grants no historical", value["qualification_scope"])

    def test_another_source_change_is_not_a_compiler_successor(self):
        name = next(name for name in self.sources if name != SELFHOST)
        self.sources[name] += b"different business source"
        with self.assertRaisesRegex(ValueError, "only selfhost"):
            self.make()

    def test_no_source_change_is_not_a_new_compiler(self):
        self.sources[SELFHOST] = SELFHOST.encode("ascii")
        with self.assertRaisesRegex(ValueError, "only selfhost"):
            self.make()

    def test_missing_or_extra_source_is_rejected(self):
        for mutation in ("missing", "extra"):
            with self.subTest(mutation=mutation):
                raw = dict(self.sources)
                if mutation == "missing":
                    raw.pop(next(iter(raw)))
                else:
                    raw["examples/hia_bootstrap/unreviewed.hepta"] = b"new"
                with self.assertRaisesRegex(ValueError, "89-source"):
                    successor_contract(encoded(self.previous), raw, b"compiler", b"builder")

    def test_threshold_domain_cannot_be_replaced_with_equal_count(self):
        name = THRESHOLD_SOURCES[0]
        self.previous["source_files"].pop(name)
        self.sources.pop(name)
        replacement = "examples/hia_bootstrap/unreviewed.hiadat"
        self.previous["source_files"][replacement] = sha256(b"data").hexdigest()
        self.sources[replacement] = b"data"
        with self.assertRaisesRegex(ValueError, "eleven threshold"):
            self.make()

    def test_complete_role_order_cannot_be_shortened_or_reordered(self):
        original = deepcopy(self.previous["rank_roles"])
        for roles in (original[:-1], list(reversed(original))):
            with self.subTest(count=len(roles)):
                self.previous["rank_roles"] = roles
                with self.assertRaisesRegex(ValueError, "role inventory"):
                    self.make()

    def test_complete_product_set_cannot_be_shortened(self):
        self.previous["products"].pop("proof")
        with self.assertRaisesRegex(ValueError, "product inventory"):
            self.make()

    def test_original_complete_threshold_cannot_be_replaced(self):
        self.previous["products"]["threshold"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "original exact NDU threshold"):
            self.make()


if __name__ == "__main__":
    unittest.main()
