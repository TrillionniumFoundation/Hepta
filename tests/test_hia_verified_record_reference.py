"""Independent oracle routing and refusal controls for native record gates."""
from pathlib import Path
import tempfile
import unittest

from tools import hia_verified_record_reference as reference
from tools.qualify_hia_verified_record_public import stage_package

ROOT = Path(__file__).resolve().parents[1]


class VerifiedRecordReferenceTests(unittest.TestCase):
    def test_complete_reference_identity_and_current_record_are_distinct_bindings(self):
        path = reference.resolve_reference(ROOT)
        original = path.read_bytes()
        current = (ROOT / "hepta/hia_program.py").read_bytes()
        self.assertEqual(len(original), 46928)
        self.assertNotEqual(current, original)
        reference.require_current_record(current, original)

    def test_changed_original_and_symlink_are_refused_before_staging(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            original = reference.resolve_reference(ROOT).read_bytes()
            path = directory / "reference.py"
            path.write_bytes(original[:-1] + (b"!" if original[-1:] != b"!" else b"?"))
            with self.assertRaises(ValueError):
                reference.resolve_reference(ROOT, path)
            path.write_bytes(original)
            link = directory / "link.py"
            link.symlink_to(path)
            with self.assertRaises(ValueError):
                reference.resolve_reference(ROOT, link)

    def test_same_name_record_change_and_duplicate_record_are_refused(self):
        original = reference.resolve_reference(ROOT).read_bytes()
        current = (ROOT / "hepta/hia_program.py").read_bytes()
        old_class = reference.record_source(current)
        changed = old_class.replace(b"canonical_bytes", b"canonical_input", 1)
        self.assertNotEqual(changed, old_class)
        for raw in (current.replace(old_class, changed, 1),
                    current + b"\nclass VerifiedProgram:\n    pass\n"):
            with self.subTest(duplicate=raw.endswith(b"    pass\n")), self.assertRaises(ValueError):
                reference.require_current_record(raw, original)

    def test_reference_stage_uses_exact_original_and_current_other_providers(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            root = directory / "source"
            (root / "hepta").mkdir(parents=True)
            (root / "hepta/hia_program.py").write_bytes((ROOT / "hepta/hia_program.py").read_bytes())
            provider = b"current_provider = 42\n"
            (root / "hepta/provider.py").write_bytes(provider)
            original = reference.resolve_reference(ROOT)
            stage = directory / "reference"
            observed = stage_package(root, stage, reference_source=original)
            self.assertEqual((stage / "hepta/hia_program.py").read_bytes(), original.read_bytes())
            self.assertEqual((stage / "hepta/provider.py").read_bytes(), provider)
            self.assertEqual(set(observed), {"hepta/hia_program.py", "hepta/provider.py"})
            self.assertEqual((root / "hepta/hia_program.py").read_bytes(),
                             (ROOT / "hepta/hia_program.py").read_bytes())

    def test_native_stage_preserves_current_provider_and_removes_original_record(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            root = directory / "source"
            (root / "hepta").mkdir(parents=True)
            current = (ROOT / "hepta/hia_program.py").read_bytes()
            (root / "hepta/hia_program.py").write_bytes(current)
            extension = directory / "synthetic-record.so"
            extension.write_bytes(b"explicit synthetic bytes; never loaded")
            stage = directory / "native"
            stage_package(root, stage, extension,
                          reference_source=reference.resolve_reference(ROOT))
            changed = (stage / "hepta/hia_program.py").read_bytes()
            declaration = reference.record_source(current)
            before, after = current.split(declaration)
            self.assertTrue(changed.startswith(before))
            self.assertTrue(changed.endswith(after))
            self.assertNotIn(declaration, changed)
            self.assertEqual((stage / "hepta" / extension.name).read_bytes(), extension.read_bytes())

    def test_mismatched_current_class_is_rejected_before_any_stage_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary)
            root = directory / "source"
            (root / "hepta").mkdir(parents=True)
            (root / "hepta/hia_program.py").write_bytes(b"class VerifiedProgram:\n    pass\n")
            stage = directory / "must-not-exist"
            with self.assertRaises(ValueError):
                stage_package(root, stage, reference_source=reference.resolve_reference(ROOT))
            self.assertFalse(stage.exists())


if __name__ == "__main__":
    unittest.main()
