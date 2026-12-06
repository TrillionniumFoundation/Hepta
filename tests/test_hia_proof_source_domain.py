"""Bind the ordinary proof SHA source to its independent native build domain."""
import ast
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

# The ordinary historical cold pathname is intentionally retained. The active
# cold dispatch now uses the rolling leaf; select that actual negative fixture
# from the preseed author instead of assuming the historical pathname is tuned.
ACTIVE_COLD_ROLE = "cold_sha256_nonalias_rolling"
ACTIVE_COLD_PROFILE = "cold-endian-shift"
ACTIVE_COLD_PIN = {
    "bytes": 57761,
    "sha256": "4f357a9d36c14aad381b9b35440fae48f7f656251954d576ad4487660f0fa6a0",
}


def active_cold_sha_path():
    source = (ROOT / "tools/hia_native_cold_preseed.py").read_text()
    module = ast.parse(source)
    builders = [node for node in module.body
                if isinstance(node, ast.ClassDef) and node.name == "Builder"]
    if len(builders) != 1:
        raise AssertionError("one explicit native preseed builder is required")
    constructors = [node for node in builders[0].body
                    if isinstance(node, ast.FunctionDef) and node.name == "construct"]
    if len(constructors) != 1:
        raise AssertionError("one complete preseed construction is required")
    selected = []
    for node in ast.walk(constructors[0]):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name) and node.func.value.id == "self"
                and node.func.attr == "flat" and len(node.args) == 2
                and all(isinstance(arg, ast.Constant) and isinstance(arg.value, str)
                        for arg in node.args)
                and node.args[0].value.startswith("cold_sha256_nonalias")):
            selected.append(tuple(arg.value for arg in node.args))
    if selected != [(ACTIVE_COLD_ROLE, ACTIVE_COLD_PROFILE)]:
        raise AssertionError("active cold SHA fixture differs from the native preseed selection")
    return ROOT / author.BOOT / (ACTIVE_COLD_ROLE + ".hepta")


class ProofSourceDomainTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = json.loads((ROOT / author.RECEIPT).read_bytes())

    def test_author_reproduces_complete_git_origin_bytes(self):
        raw = leaf.source_bytes()
        self.assertEqual(raw, (ROOT / leaf.SOURCE_PATH).read_bytes())
        self.assertEqual({"bytes": len(raw), "sha256": sha256(raw).hexdigest()}, leaf.SOURCE_PIN)
        self.assertEqual(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest(), leaf.ORIGIN_BLOB)
        self.assertEqual(leaf.ORIGIN_COMMIT, "fb135abdb511c454f8ce02bda80cf8544c5837b5")

    def test_current_recipe_captures_only_the_explicit_proof_source(self):
        raw = (ROOT / author.RECIPE).read_bytes()
        decoded = read_recipe(raw)
        self.assertIn(leaf.SOURCE_PATH, decoded["sources"])
        self.assertNotIn(author.COLD_SHA_PATH, decoded["sources"])
        self.assertEqual(decoded["publications"], list(author.PUBLISHED))
        recipe, paths, resources = author.build_recipe()
        self.assertEqual(recipe.binary(), raw)
        self.assertIn(leaf.SOURCE_PATH, paths)
        self.assertNotIn(author.COLD_SHA_PATH, paths + resources)
        compiler = current_source_compiler(self.record["compiler"])
        self.assertIn(bytes.fromhex(compiler["sha256"]), raw)

    def test_release_and_native_authorities_include_the_actual_new_input(self):
        dependency = release_dependencies(ROOT)
        self.assertIn(leaf.SOURCE_PATH, dependency["required_sources"])
        check_authorities(ROOT, dependency["required_sources"])
        optimized = active_cold_sha_path().read_bytes()
        self.assertNotEqual(optimized, leaf.source_bytes())
        # Both current domains must remain present; this is not a replacement
        # of the optimized cold input by its ordinary proof counterpart.
        authority = json.loads((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())
        self.assertIn(author.COLD_SHA_PATH, authority["paths"])
        self.assertIn(leaf.SOURCE_PATH, authority["paths"])

    def test_catalog_row_changes_only_the_named_proof_domain(self):
        current = (ROOT / "examples/hia_bootstrap/release_stage_sources.tsv").read_bytes()
        old = b"compile\t18\tproof-0\tcold_sha256_nonalias.hepta\tcold_sha256_nonalias.hepta\n"
        new = b"compile\t18\tproof-0\tproof_cold_sha256_nonalias.hepta\tproof_cold_sha256_nonalias.hepta\n"
        self.assertEqual(current.count(new), 1)
        self.assertEqual(current.count(old), 0)
        self.assertEqual(author.bind_proof_source_table(current), current)
        original = current.replace(new, old)
        self.assertEqual(author.bind_proof_source_table(original), current)
        changed = current.replace(new, new.replace(b"proof-0", b"foreign-domain"))
        with self.assertRaisesRegex(ValueError, "admitted domain row"):
            author.bind_proof_source_table(changed)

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
            target = root / leaf.SOURCE_PATH
            target.parent.mkdir(parents=True)
            for raw in (b"", leaf.source_bytes() + b"\n", active_cold_sha_path().read_bytes()):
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


    def test_active_cold_negative_fixture_is_the_actual_preseed_selection(self):
        raw = active_cold_sha_path().read_bytes()
        self.assertEqual({"bytes": len(raw), "sha256": sha256(raw).hexdigest()},
                         ACTIVE_COLD_PIN)
        self.assertNotEqual(raw, leaf.source_bytes())
        authority = json.loads((ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())
        self.assertIn(active_cold_sha_path().relative_to(ROOT).as_posix(), authority["paths"])
        self.assertNotEqual(active_cold_sha_path(), ROOT / author.COLD_SHA_PATH)
        recipe = read_recipe((ROOT / author.RECIPE).read_bytes())
        self.assertNotIn(active_cold_sha_path().relative_to(ROOT).as_posix(), recipe["sources"])

    def test_fixed_proof_path_never_falls_back_to_either_cold_domain(self):
        raw = leaf.source_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proof = root / leaf.SOURCE_PATH
            legacy = root / author.COLD_SHA_PATH
            active = root / author.BOOT / (ACTIVE_COLD_ROLE + ".hepta")
            proof.parent.mkdir(parents=True)
            proof.write_bytes(raw)
            legacy.write_bytes(b"poison legacy cold domain")
            active.write_bytes(b"poison active cold domain")
            with mock.patch.object(author, "ROOT", root):
                self.assertEqual(author.capture_proof_sha(self.record), raw)
            # Valid ordinary bytes in both foreign paths do not make a missing
            # fixed proof source admissible.
            legacy.write_bytes(raw)
            active.write_bytes(raw)
            proof.unlink()
            with mock.patch.object(author, "ROOT", root):
                with self.assertRaises(FileNotFoundError):
                    author.capture_proof_sha(self.record)

    def test_equal_legacy_bytes_do_not_merge_source_path_authorities(self):
        raw = leaf.source_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            proof = root / leaf.SOURCE_PATH
            legacy = root / author.COLD_SHA_PATH
            proof.parent.mkdir(parents=True)
            proof.write_bytes(raw)
            legacy.write_bytes(raw)
            with mock.patch.object(author, "ROOT", root):
                self.assertEqual(author.capture_proof_sha(self.record), raw)
                proof.write_bytes(raw + b"\\n")
                with self.assertRaisesRegex(ValueError, "fixed source domain"):
                    author.capture_proof_sha(self.record)
                proof.write_bytes(raw)
                legacy.write_bytes(raw + b"\\n")
                self.assertEqual(author.capture_proof_sha(self.record), raw)


if __name__ == "__main__":
    unittest.main()
