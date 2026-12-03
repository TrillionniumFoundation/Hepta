"""Keep ordinary proof SHA separate from the Core rolling cold source.

The exact D7 alias-path assertions remain executable at historical 8875d2a7.
Current source and metadata refusals bind the same qualified ordinary bytes.
"""
import copy
from hashlib import sha1, sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools import generate_hia_proof_cold_sha256_nonalias as leaf
from tools import generate_hia_proof_native_release as author
from tools.generate_hia_native_controller_release import current_source_compiler
from tools.hia_native_release_dependencies import read_recipe, release_dependencies, check_authorities

ROOT = Path(__file__).resolve().parents[1]


class ProofSourceDomainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((ROOT / author.RECEIPT).read_bytes())

    def test_author_reproduces_complete_git_origin_bytes(self):
        raw = leaf.source_bytes()
        self.assertEqual(raw, (ROOT / author.PROOF_SHA_PATH).read_bytes())
        self.assertEqual({"bytes": len(raw), "sha256": sha256(raw).hexdigest()}, leaf.SOURCE_PIN)
        self.assertEqual(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(), leaf.ORIGIN_BLOB)
        self.assertEqual(leaf.ORIGIN_COMMIT, "fb135abdb511c454f8ce02bda80cf8544c5837b5")

    def test_current_recipe_captures_only_the_explicit_proof_source(self):
        raw = (ROOT / author.RECIPE).read_bytes()
        decoded = read_recipe(raw)
        self.assertIn(author.PROOF_SHA_PATH, decoded["sources"])
        self.assertNotIn(author.COLD_SEED_SHA_PATH, decoded["sources"])
        self.assertEqual(decoded["publications"], list(author.PUBLISHED))
        recipe, paths, resources = author.build_recipe()
        self.assertEqual(recipe.binary(), raw)
        self.assertIn(author.PROOF_SHA_PATH, paths)
        self.assertNotIn(author.COLD_SEED_SHA_PATH, paths + resources)
        compiler = current_source_compiler(self.record["compiler"])
        self.assertIn(bytes.fromhex(compiler["sha256"]), raw)

    def test_release_and_native_authorities_include_the_actual_new_input(self):
        dependency = release_dependencies(ROOT)
        self.assertIn(author.PROOF_SHA_PATH, dependency["required_sources"])
        check_authorities(ROOT, dependency["required_sources"])
        optimized = (ROOT / author.COLD_SEED_SHA_PATH).read_bytes()
        self.assertNotEqual(optimized, leaf.source_bytes())
        # Both current domains must remain present; this is not a replacement
        # of the optimized cold input by its ordinary proof counterpart.
        authority = json.loads((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())
        self.assertIn(author.COLD_SHA_PATH, authority["paths"])
        self.assertIn(author.COLD_SEED_SHA_PATH, authority["paths"])

    def test_catalog_and_component_authority_select_only_the_ordinary_proof_domain(self):
        current = (ROOT / "examples/hia_bootstrap/release_stage_sources.tsv").read_bytes()
        row = b"compile\t18\tproof-0\tcold_sha256_nonalias.hepta\tcold_sha256_nonalias.hepta\n"
        self.assertEqual(current.count(row), 1)
        self.assertNotIn(b"proof_cold_sha256_nonalias.hepta", current)
        self.assertNotIn(b"compile\t18\tproof-0\tcold_sha256_nonalias_rolling.hepta", current)
        changed = copy.deepcopy(self.record)
        selected = next(row for row in changed["modules"] if row["path"] == author.PROOF_SHA_PATH)
        selected["path"] = author.COLD_SEED_SHA_PATH
        changed["source_files"][author.COLD_SEED_SHA_PATH] = changed["source_files"].pop(author.PROOF_SHA_PATH)
        with mock.patch.object(author, "declaration", return_value=(b"{}", changed)):
            with self.assertRaisesRegex(ValueError, "component authority"):
                author.build_recipe()

    def test_original_complete_kit_bounds_and_prefix_pins_remain(self):
        recipe, _, _ = author.build_recipe()
        literals = {payload for op, identity, args, payload in recipe.nodes if op == 12}
        import struct
        slices = [args for op, identity, args, payload in recipe.nodes if op == 15]
        for record in self.record["kits"].values():
            self.assertIn(struct.pack("<Q", record["bytes"] + 64), literals)
            self.assertIn(bytes.fromhex(record["sha256"]), literals)
            self.assertEqual(sum(args[1:] == (0, record["bytes"]) for args in slices), 1)
        self.assertEqual(sum(op == 8 for op, identity, args, payload in recipe.nodes), 344)

    def test_changed_missing_and_optimized_proof_source_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / author.PROOF_SHA_PATH
            target.parent.mkdir(parents=True)
            for raw in (b"", leaf.source_bytes() + b"\n", (ROOT / author.COLD_SEED_SHA_PATH).read_bytes()):
                with self.subTest(bytes=len(raw)):
                    target.write_bytes(raw)
                    with mock.patch.object(author, "ROOT", root):
                        with self.assertRaisesRegex(ValueError, "fixed source domain"):
                            author.capture_proof_sha(self.record)
            target.unlink()
            with mock.patch.object(author, "ROOT", root):
                with self.assertRaises(FileNotFoundError):
                    author.capture_proof_sha(self.record)

    def test_frozen_component_cannot_redefine_the_proof_source(self):
        for field in ("modules", "source_files"):
            record = copy.deepcopy(self.record)
            if field == "modules":
                row = next(row for row in record[field] if row["path"] == author.COLD_SHA_PATH)
                row["source"]["sha256"] = "0" * 64
            else:
                record[field][author.COLD_SHA_PATH]["sha256"] = "0" * 64
            with self.subTest(field=field):
                with self.assertRaisesRegex(ValueError, "component authority"):
                    author.capture_proof_sha(record)

    def test_new_compiler_identity_requires_a_separate_binding(self):
        record = copy.deepcopy(self.record)
        record["compiler"]["sha256"] = "0" * 64
        with mock.patch.object(author, "declaration", return_value=(b"{}", record)):
            with self.assertRaisesRegex(ValueError, "construction identity"):
                author.build_recipe()


if __name__ == "__main__":
    unittest.main()
