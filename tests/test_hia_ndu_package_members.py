"""Source and physical-custody controls for the native NDU wheel owner."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_ndu_package_members as author
from tools import hia_ndu_package as package


class NativeNduPackageSourceTests(unittest.TestCase):
    def test_native_controls_require_the_actual_wheel_producers_terminal_field(self):
        from tools.qualify_hia_ndu_native_package import _checked_component_result

        producer = {"schema": "hepta.hia.ndu-native-component-wheel.v1",
                    "status": "PASS", "physical_inputs_unchanged": True}
        self.assertEqual(_checked_component_result(json.dumps(producer)), producer)
        changed = [
            {**producer, "schema": "another.component.v1"},
            {**producer, "status": "FAIL"},
            {"schema": producer["schema"], "status": "PASS", "source_unchanged": True},
            None, [],
        ]
        changed.extend({**producer, "physical_inputs_unchanged": value}
                       for value in (False, 1, "true", None))
        for value in changed:
            with self.subTest(value=value), self.assertRaises(ValueError):
                _checked_component_result(json.dumps(value))

    def test_complete_generated_program_and_original_limits(self):
        document = author.document()
        verify_program(document)
        self.assertEqual((author.ROOT / author.OUTPUT).read_bytes(),
                         render_assembly(document).encode("ascii"))
        self.assertLess(sum(len(fn["blocks"]) for fn in document["functions"]), 1536)
        self.assertLessEqual(sum(len(block["ops"]) for fn in document["functions"]
                                 for block in fn["blocks"]), 8192)
        rows = author.inventory()
        self.assertEqual(len(rows), 99)
        self.assertEqual(len({row["name"] for row in rows}), 99)
        self.assertEqual(len([row for row in rows if row["destination"]]), 8)
        self.assertEqual(author.contracts(author.CURRENT_PROFILE), package.CONTRACTS)
        self.assertEqual(author.MEMBERS, package.MEMBERS)

    def test_policy_is_registered_before_worker_authority_generation(self):
        from hepta.hia_agent_contract import NATIVE_SOURCE_FILES
        from tools.hia_selfhost_contract import SOURCE_FILES
        from tools import generate_hia_native_worker_sources as worker
        from tools.hia_native_worker_source_authority import load_native_source_authority
        import json

        root = author.ROOT
        self.assertIn(author.OUTPUT, NATIVE_SOURCE_FILES)
        self.assertIn(author.OUTPUT, SOURCE_FILES)
        self.assertIn(author.OUTPUT, load_native_source_authority(
            root / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"))
        cold = json.loads((root / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").read_bytes())
        self.assertIn(author.OUTPUT, cold["files"])
        module = "tools.generate_hia_ndu_package_members"
        self.assertEqual(worker.MODULES.count(module), 1)
        for factory in worker.AUTHORITY_MODULES:
            self.assertLess(worker.MODULES.index(module), worker.MODULES.index(factory))
        manifest = (root / "MANIFEST.in").read_text().splitlines()
        for path in (author.OUTPUT, "tools/generate_hia_ndu_package_members.py",
                     "tools/hia_ndu_package.py", "tools/qualify_hia_ndu_native_package.py",
                     "tools/qualify_hia_ndu_native_wheel.py",
                     "tests/test_hia_ndu_package_members.py"):
            self.assertEqual(SOURCE_FILES.count(path), 1)
            self.assertEqual(manifest.count("include " + path), 1)

    def test_original_sha_bodies_are_retained(self):
        prior = ast.parse(author.cold_sha_source()).body
        current = {node.name: node for node in ast.parse(author.source_program()).body}
        retained = [node for node in prior if isinstance(node, ast.FunctionDef)
                    and node.name != "stream"]
        self.assertTrue(retained)
        for node in retained:
            with self.subTest(function=node.name):
                self.assertIn(node.name, current)
                self.assertEqual(ast.dump(node, include_attributes=False),
                                 ast.dump(current[node.name], include_attributes=False))

    def test_modified_whole_contract_is_not_a_new_inventory(self):
        with tempfile.TemporaryDirectory(prefix="ndu-package-contract-") as tmp:
            root = Path(tmp)
            for name, _ in author.CONTRACTS:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((author.ROOT / name).read_bytes())
            path = root / author.CONTRACTS[0][0]
            path.write_bytes(path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "selected exact whole NDU contract"):
                author.inventory(root)

    def test_executed_builder_requires_its_actual_selected_root(self):
        with tempfile.TemporaryDirectory(prefix="ndu-package-root-") as tmp:
            with self.assertRaisesRegex(ValueError, "outside the selected source root"):
                package.CapturedInputs(Path(tmp), {})
        with self.assertRaisesRegex(ValueError, "differs from admission"):
            package.CapturedInputs(package.ROOT, {})

    def test_late_product_bytes_and_mode_are_rejected(self):
        admitted = {"tools/hia_ndu_package.py": sha256(package.EXECUTED_SOURCE).hexdigest()}
        captured = package.CapturedInputs(package.ROOT, admitted)
        with tempfile.TemporaryDirectory(prefix="ndu-package-capture-") as tmp:
            path = Path(tmp) / "owned-product"
            path.write_bytes(b"complete captured product")
            path.chmod(0o600)
            original = captured.capture(path)
            captured.verify_unchanged()
            path.write_bytes(original + b"\n")
            with self.assertRaisesRegex(ValueError, "changed before publication"):
                captured.verify_unchanged()
            path.write_bytes(original)
            captured.verify_unchanged()
            path.chmod(0o640)
            with self.assertRaisesRegex(ValueError, "changed before publication"):
                captured.verify_unchanged()
            path.chmod(0o600)
            captured.verify_unchanged()


if __name__ == "__main__":
    unittest.main()
