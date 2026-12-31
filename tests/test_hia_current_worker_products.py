"""Finite refusal controls for current Worker source material and publication."""
import hashlib
import json
import os
from pathlib import Path
import tempfile
import unittest

def suite(products):
    class CurrentWorkerProductsTests(unittest.TestCase):
        def document(self, roles=("owned-reference",)):
            names = {n for role in roles for n in products.ROLE_INPUTS[role]}
            return {"schema": products.MATERIAL_SCHEMA, "sources": {
                n: {"path": "/captured/" + n, "bytes": 1, "sha256": "0" * 64,
                    "blob": "1" * 40, "origin_commit": "2" * 40} for n in names}}
        def select(self, document, roles=("owned-reference",)):
            return products.select_materials(json.dumps(document).encode(), roles)
        def test_complete_owned_set(self):
            self.assertEqual(set(self.select(self.document())), set(products.OWNED))
        def test_complete_read_set(self):
            self.assertEqual(set(self.select(self.document(("read-carrier",)), ("read-carrier",))), set(products.READ))
        def test_complete_combined_set(self):
            roles = ("owned-reference", "read-carrier")
            self.assertEqual(len(self.select(self.document(roles), roles)), 17)
        def test_empty_or_duplicate_selection_rejected(self):
            for roles in ((), ("owned-reference", "owned-reference")):
                with self.subTest(roles=roles), self.assertRaises(ValueError):
                    self.select(self.document(), roles)
        def test_unknown_role_rejected(self):
            with self.assertRaises(ValueError):
                self.select(self.document(), ("native-worker-release",))
        def test_missing_source_rejected(self):
            document = self.document(); document["sources"].pop(products.OWNED[0])
            with self.assertRaises(ValueError):
                self.select(document)
        def test_extra_source_rejected(self):
            document = self.document(); document["sources"]["extra"] = next(iter(document["sources"].values()))
            with self.assertRaises(ValueError):
                self.select(document)
        def test_unknown_schema_and_field_rejected(self):
            for field in ("schema", "extra"):
                document = self.document(); document[field] = "unknown"
                with self.subTest(field=field), self.assertRaises(ValueError):
                    self.select(document)
        def test_incomplete_git_origin_rejected(self):
            for field in ("blob", "origin_commit"):
                document = self.document(); document["sources"][products.OWNED[0]][field] = "0" * 39
                with self.subTest(field=field), self.assertRaises(ValueError):
                    self.select(document)
        def test_wrong_digest_type_rejected(self):
            document = self.document(); document["sources"][products.OWNED[0]]["sha256"] = True
            with self.assertRaises(ValueError):
                self.select(document)
        def test_oversized_or_boolean_extent_rejected(self):
            for size in (True, products.MAX_SOURCE + 1):
                document = self.document(); document["sources"][products.OWNED[0]]["bytes"] = size
                with self.subTest(size=size), self.assertRaises(ValueError):
                    self.select(document)
        def test_exact_captured_input(self):
            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "source"; path.write_bytes(b"current")
                inputs = products.Inputs()
                self.assertEqual(inputs.read(path, expected={"bytes": 7, "sha256": hashlib.sha256(b"current").hexdigest()}), b"current")
                inputs.close()
        def test_changed_input_rejected_at_close(self):
            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "source"; path.write_bytes(b"current")
                inputs = products.Inputs(); inputs.read(path); path.write_bytes(b"changed")
                with self.assertRaises(ValueError):
                    inputs.close()
        def test_alias_and_hardlink_rejected(self):
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary); path = root / "source"; path.write_bytes(b"current")
                alias = root / "alias"; alias.symlink_to(path)
                with self.assertRaises(ValueError):
                    products.Inputs().read(alias)
                hard = root / "hard"; os.link(path, hard)
                with self.assertRaises(ValueError):
                    products.Inputs().read(path)
        def test_wrong_captured_pin_rejected(self):
            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "source"; path.write_bytes(b"current")
                with self.assertRaises(ValueError):
                    products.Inputs().read(path, expected={"bytes": 7, "sha256": "0" * 64})
        def test_create_only_publication(self):
            with tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / "product"
                pin = products.write_new(path, b"actual", 0o500)
                self.assertEqual(pin["sha256"], hashlib.sha256(b"actual").hexdigest())
                with self.assertRaises(FileExistsError):
                    products.write_new(path, b"replacement", 0o500)
                self.assertEqual(path.read_bytes(), b"actual")

    class ClosedProductsTests(unittest.TestCase):
        def document(self):
            names = set(products.OWNED)
            return {"schema": products.MATERIAL_SCHEMA, "sources": {
                name: {"path": "/captured/" + name, "bytes": 1, "sha256": "0" * 64,
                    "blob": "1" * 40, "origin_commit": "2" * 40} for name in names}}

        def test_duplicate_manifest_field_rejected(self):
            document = self.document()
            raw = ('{"schema":' + json.dumps(products.MATERIAL_SCHEMA)
                   + ',' + json.dumps(document)[1:]).encode()
            with self.assertRaisesRegex(ValueError, "duplicate"):
                products.select_materials(raw, ["owned-reference"])

        def test_duplicate_source_name_rejected(self):
            document = self.document()
            name = products.OWNED[0]
            members = json.dumps(document["sources"])
            duplicate = json.dumps(name) + ":" + json.dumps(document["sources"][name])
            raw = ('{"schema":' + json.dumps(products.MATERIAL_SCHEMA)
                   + ',"sources":{' + duplicate + ',' + members[1:] + '}').encode()
            with self.assertRaisesRegex(ValueError, "duplicate"):
                products.select_materials(raw, ["owned-reference"])

        def test_duplicate_material_field_rejected(self):
            document = self.document()
            raw = json.dumps(document).replace('"bytes": 1', '"bytes": 1, "bytes": 1', 1).encode()
            with self.assertRaisesRegex(ValueError, "duplicate"):
                products.select_materials(raw, ["owned-reference"])

        def test_nonfinite_material_values_rejected(self):
            for value in (float("nan"), float("inf"), -float("inf")):
                document = self.document()
                document["sources"][products.OWNED[0]]["bytes"] = value
                with self.subTest(value=str(value)), self.assertRaisesRegex(ValueError, "non-finite"):
                    products.select_materials(json.dumps(document).encode(), ["owned-reference"])

        def exercise_build(self, mutation=None):
            # This is only an I/O closure control. Native compilation is replaced
            # inside this unit scope; the separate original 17-build/28-call
            # integration remains the evidence for executable products.
            from unittest import mock
            calls = []
            with tempfile.TemporaryDirectory() as temporary:
                root = Path(temporary)
                core = root / "core"; core.mkdir()
                material_root = root / "materials"; material_root.mkdir()
                output = root / "products"
                compiler = root / "compiler"; compiler.write_bytes(b"fixture compiler")
                cold = root / "cold"; cold.write_bytes(b"fixture cold")
                rows = {}
                for index, name in enumerate(sorted(set(products.OWNED) | set(products.READ))):
                    value = ("fixture source " + str(index)).encode()
                    path = material_root / str(index); path.write_bytes(value)
                    rows[name] = {"path": str(path), "bytes": len(value),
                        "sha256": hashlib.sha256(value).hexdigest(),
                        "blob": hashlib.sha1(b"blob " + str(len(value)).encode()
                                             + b"\0" + value).hexdigest(),
                        "origin_commit": "2" * 40}
                materials = root / "materials.json"
                raw = json.dumps({"schema": products.MATERIAL_SCHEMA, "sources": rows}).encode()
                materials.write_bytes(raw)
                first = b"actual-first-product"
                class MechanicalBuildFixture:
                    def __init__(self, directory, *_):
                        self.directory = directory
                    def owned_reference(self):
                        calls.append("owned-reference")
                        return first, {"unit_fixture": True}
                    def read_carrier(self):
                        calls.append("read-carrier")
                        path = self.directory / "hia-owned-reference-wire-current-flat-v1"
                        if mutation is not None:
                            mutation(path, first)
                        return b"actual-second-product", {"unit_fixture": True}
                arguments = (output, compiler, hashlib.sha256(compiler.read_bytes()).hexdigest(),
                    cold, hashlib.sha256(cold.read_bytes()).hexdigest(),
                    materials, hashlib.sha256(raw).hexdigest(), ["owned-reference", "read-carrier"])
                with mock.patch.object(products, "admit_cold_build", return_value={}), \
                     mock.patch.object(products.compiler_api, "ROOT", core), \
                     mock.patch.object(products.compiler_api, "source_manifest", return_value={}), \
                     mock.patch.object(products, "NativeBuild", MechanicalBuildFixture):
                    if mutation is None:
                        result, _ = products.build(*arguments)
                    else:
                        with self.assertRaises(ValueError):
                            products.build(*arguments)
                        result = json.loads((output / "BUILD.json").read_bytes())
                self.assertEqual(calls, ["owned-reference", "read-carrier"])
                self.assertEqual(result["native_invocations_started"], 0)
                self.assertEqual(result["native_invocations_completed"], 0)
                if mutation is not None:
                    self.assertEqual(result["status"], "FAIL")
                    self.assertFalse(result["complete"])
                    self.assertTrue(any(row["scope"] == "published-products"
                                        for row in result["closure_errors"]))
                return result

        def test_complete_published_output_set_closed(self):
            result = self.exercise_build()
            self.assertTrue(result.get("outputs_closed") is True)
            self.assertEqual(result["outputs_before"], result["outputs_after"])
            self.assertEqual(len(result["outputs_after"]), 2)
            for row in result["outputs_after"].values():
                self.assertEqual(row["mode"], 0o500)
                self.assertEqual(row["physical"]["st_nlink"], 1)
                self.assertEqual(row["bytes"], row["physical"]["st_size"])

        def test_first_product_replacement_during_second_build_rejected(self):
            def replace(path, value):
                replacement = path.parent / "replacement"
                replacement.write_bytes(value); replacement.chmod(0o500)
                os.replace(replacement, path)
            self.exercise_build(replace)

        def test_first_product_changed_during_second_build_rejected(self):
            def change(path, _):
                path.chmod(0o700)
                path.write_bytes(b"tamper-first-product")
                path.chmod(0o500)
            self.exercise_build(change)

        def test_first_product_mode_during_second_build_rejected(self):
            self.exercise_build(lambda path, _: path.chmod(0o400))

    complete = unittest.defaultTestLoader.loadTestsFromTestCase(CurrentWorkerProductsTests)
    complete.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(ClosedProductsTests))
    return complete

def load_tests(loader, tests, pattern):
    from tools import hia_current_worker_products
    return suite(hia_current_worker_products)

if __name__ == "__main__":
    from tools import hia_current_worker_products
    result = unittest.TextTestRunner(verbosity=2).run(suite(hia_current_worker_products))
    raise SystemExit(0 if result.wasSuccessful() else 1)
