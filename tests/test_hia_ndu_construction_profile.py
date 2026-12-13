"""Identity guards for the explicitly reconstructed NDU v5 constructor.

Synthetic bytes below exercise refusal predicates only. They are never
published, installed or represented as a cold-qualified native program.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from tools import hia_ndu_rank_release as rank
from tools.hia_ndu_release_members import RANK_CONTRACT_SHA256

ROOT = Path(__file__).resolve().parents[1]


class NduConstructionProfileTests(unittest.TestCase):
    def test_exact_current_record_preserves_original_native_domain(self):
        raw = (ROOT / rank.CONTRACT).read_bytes()
        record = rank.checked_contract(raw)
        self.assertEqual(sha256(raw).hexdigest(), RANK_CONTRACT_SHA256)
        self.assertEqual(record["schema"], "hepta.hia.ndu-rank-native-construction-records.v5")
        self.assertEqual(len(record["source_files"]), 89)
        self.assertEqual(len(record["rank_roles"]), 21)
        self.assertEqual(len(record["products"]), 5)
        self.assertEqual(record["predecessor_contract_sha256"],
                         "d0a4b5d83dd0f6802728adf19cd4b2e2349af72416c894420e612cb1fdd232fd")
        self.assertFalse(record["construction_evidence"]["matching_cold_qualified"])
        self.assertFalse(record["construction_evidence"]["whole_native_delivery_qualified"])

    def test_changed_current_record_is_refused_before_use(self):
        raw = (ROOT / rank.CONTRACT).read_bytes()
        for changed in (raw + b" ", raw[:-1], bytearray(raw)):
            with self.subTest(kind=type(changed).__name__, size=len(changed)):
                with self.assertRaisesRegex(ValueError, "contract bytes differ"):
                    rank.checked_contract(changed)
        changed = json.loads(raw)
        changed["current_construction"]["compiler_image"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "contract bytes differ"):
            rank.checked_contract(json.dumps(changed).encode())

    def fixture(self):
        values = (b"UNQUALIFIED-SEED", b"UNQUALIFIED-FLAT", b"UNQUALIFIED-NORMALIZER")
        source_path = rank.PROGRAMS + "selfhost.hepta"
        source_hash = sha256(b"UNQUALIFIED-SOURCE").hexdigest()
        record = {"current_construction": {
            name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            for name, raw in zip(("compiler", "compiler_image", "normalizer"), values)
        }, "source_files": {source_path: source_hash}}
        record["current_construction"]["compiler_source"] = {
            "path": source_path, "bytes": len(b"UNQUALIFIED-SOURCE"), "sha256": source_hash}
        return record, values

    def test_input_predicate_requires_complete_immutable_bytes(self):
        record, values = self.fixture()
        rank._check_construction_inputs(record, *values)
        for index, value in enumerate(values):
            for replacement in (value + b"x", value[:-1], b"x" + value[1:], bytearray(value)):
                changed = list(values)
                changed[index] = replacement
                with self.subTest(index=index, kind=type(replacement).__name__, size=len(replacement)):
                    with self.assertRaisesRegex(ValueError, "construction input differs"):
                        rank._check_construction_inputs(record, *changed)

    def test_input_predicate_binds_compiler_source_path_and_digest(self):
        original, values = self.fixture()
        for update in ("path", "sha256", "source_files"):
            record = deepcopy(original)
            if update == "source_files":
                record["source_files"].clear()
            else:
                record["current_construction"]["compiler_source"][update] = "foreign"
            with self.subTest(update=update):
                with self.assertRaisesRegex(ValueError, "source binding differs"):
                    rank._check_construction_inputs(record, *values)

    def test_foreign_constructor_is_refused_before_native_compilation(self):
        raw = (ROOT / rank.CONTRACT).read_bytes()
        class CaptureOnly:
            def capture_sources(self, names):
                if names != {"contract": rank.CONTRACT}:
                    raise AssertionError("unexpected capture")
                return {"contract": raw}
            def __call__(self, _names):
                raise AssertionError("native compilation entered")
        with patch("tools.build_hia_native_store_release.release_sources",
                   return_value=CaptureOnly()):
            with self.assertRaisesRegex(ValueError, "construction input differs: compiler"):
                rank.stage_ndu_rank("not-created", b"foreign", None, None, b"", b"", None)

    def test_native_recipe_checks_all_three_same_construction_products(self):
        from tools.generate_hia_release_stage_recipes import Recipe
        recipe = Recipe()
        rank.append_rank_recipe(recipe, root=ROOT)
        record = rank.checked_contract((ROOT / rank.CONTRACT).read_bytes())
        for role, product in (("compiler", "hia-source-build"),
                              ("compiler_image", "selfhost.image.bin"),
                              ("normalizer", rank.NORMALIZER_PRODUCT)):
            handle = recipe.imports[product]
            pin = record["current_construction"][role]
            expected = bytes.fromhex(pin["sha256"])
            self.assertEqual(sum(op == 9 and args == (handle,) and payload == expected
                                 for op, _, args, payload in recipe.nodes),
                             2 if role == "normalizer" else 1)
            lengths = [identity for op, identity, args, _ in recipe.nodes
                       if op == 17 and args == (handle,)]
            literals = [identity for op, identity, _, payload in recipe.nodes
                        if op == 12 and payload == struct.pack("<Q", pin["bytes"])]
            self.assertTrue(any(op == 8 and len(args) == 2
                                and args[0] in lengths and args[1] in literals
                                for op, _, args, _ in recipe.nodes))

    def test_historical_leaf_contract_is_unchanged(self):
        raw = (ROOT / "docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json").read_bytes()
        self.assertEqual(len(raw), 5795)
        self.assertEqual(sha256(raw).hexdigest(),
                         "9d04ec9fab8a0f0ce2d467a951793fc92a890baae8cae985ab9cbfe7476b89a2")


if __name__ == "__main__":
    unittest.main()
