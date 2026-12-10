"""Bounded package controls; actual isolated execution has its own qualifier."""
import ast
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
import zipfile

from hepta.hia_selfhost_borrowed_native import SOURCE_FILES
from tools.package_hia_selfhost_borrowed import record_bytes, read_wheel
from tools.qualify_hia_selfhost_borrowed_installed import setup_inputs

ROOT = Path(__file__).resolve().parents[1]


class BorrowedInstalledPackageTests(unittest.TestCase):
    def test_exact_eight_source_resources_preserve_original_agent_function(self):
        tree = ast.parse((ROOT / "setup.py").read_bytes())
        declaration, = [node for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(target, ast.Name) and target.id == "SELFHOST_BORROWED_RESOURCES"
                    for target in node.targets)]
        self.assertEqual(ast.literal_eval(declaration.value), SOURCE_FILES)
        self.assertEqual(len(set(SOURCE_FILES)), 8)
        original, = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "agent_resources"]
        self.assertEqual(sha256(ast.dump(original, include_attributes=False).encode()).hexdigest(),
                         "b348cffbb827129912e56b54c11746c059b8798ad2a5c46776c470a49a4653b3")
        names = setup_inputs(ROOT)
        self.assertTrue(set(SOURCE_FILES) <= set(names))
        self.assertTrue(all((ROOT / name).is_file() for name in names))

    def test_complete_wheel_record_refuses_bytes_and_inventory_tampering(self):
        files = {"hepta/_data/native/example/manifest.json": b"{}\n",
                 "hepta/_data/native/example/coordinator.elf": b"ELF data",
                 "example-0.1.dist-info/WHEEL": b"Wheel-Version: 1.0\n"}
        files["example-0.1.dist-info/RECORD"] = record_bytes(files, "example-0.1.dist-info")
        with tempfile.TemporaryDirectory(prefix="hia-borrowed-wheel-record-") as temporary:
            directory = Path(temporary)

            def archive(label, values):
                path = directory / (label + ".whl")
                with zipfile.ZipFile(path, "w") as output:
                    for name, raw in values.items():
                        output.writestr(name, raw)
                return path

            self.assertEqual(read_wheel(archive("good", files))[1], files)
            changed = {**files, "hepta/_data/native/example/coordinator.elf": b"ELF datb"}
            with self.assertRaisesRegex(ValueError, "RECORD differs"):
                read_wheel(archive("changed-byte", changed))
            added = {**files, "hepta/extra.py": b"pass\n"}
            with self.assertRaisesRegex(ValueError, "RECORD differs"):
                read_wheel(archive("extra-member", added))
            removed = {name: raw for name, raw in files.items() if not name.endswith(".elf")}
            with self.assertRaisesRegex(ValueError, "RECORD differs"):
                read_wheel(archive("missing-member", removed))

    def test_recomputed_record_does_not_admit_parent_traversal(self):
        files = {"../outside": b"outside"}
        files["example-0.1.dist-info/RECORD"] = record_bytes(files, "example-0.1.dist-info")
        with tempfile.TemporaryDirectory(prefix="hia-borrowed-wheel-path-") as temporary:
            path = Path(temporary) / "bad.whl"
            with zipfile.ZipFile(path, "w") as archive:
                for name, raw in files.items():
                    archive.writestr(name, raw)
            with self.assertRaisesRegex(ValueError, "noncanonical"):
                read_wheel(path)


if __name__ == "__main__":
    unittest.main()
