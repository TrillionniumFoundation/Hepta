"""Byte-exact fixed-profile regeneration and independent drift refusals."""
from __future__ import annotations
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from experiments.hia_compiler_owners_modular import generate_object as generator


class FixedAuthoringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-fixed-v5-")
        root = Path(cls.temporary.name)
        cls.environment = patch.dict(os.environ, {
            "HIA_COMPILER_MODULE_V4_OUTPUT": str(root / "v4"),
            "HIA_COMPILER_MODULE_V5_OUTPUT": str(root / "v5"),
        })
        cls.environment.start()

    @classmethod
    def tearDownClass(cls):
        cls.environment.stop()
        cls.temporary.cleanup()

    def test_original_profile_and_complete_owner_remain_byte_exact(self):
        raw, _core, report = generator.document()
        self.assertEqual(raw, (generator.HERE / "object_complete_ops.hepta").read_bytes())
        self.assertEqual(report, json.loads((generator.HERE / "object_complete_ops.json").read_bytes()))
        self.assertEqual(report["original_source_sha256"],
                         "3664028477f8f99f4f8852d20138038fb869806424de14944074eb442034c0c8")
        self.assertEqual(report["changed_functions"], ["f12", "f22"])

    def test_modified_frozen_fragment_is_refused(self):
        with tempfile.TemporaryDirectory(prefix="hia-fixed-v5-tamper-") as folder:
            root = Path(folder)
            (root / "fixed_v5_authoring.json").write_bytes(
                (generator.HERE / "fixed_v5_authoring.json").read_bytes() + b" ")
            with patch.object(generator, "HERE", root):
                with self.assertRaisesRegex(ValueError, "fragment identity differs"):
                    generator.document()

    def test_unrelated_current_authoring_drift_is_still_refused(self):
        generator.document()
        import generate_compiler_module_v5 as v5
        source = v5.source_program()
        old = "if t >= 1 and t <= 5:"
        self.assertEqual(source.count(old), 1)
        changed = source.replace(old, "if t >= 1 and t <= 4:")
        with patch.object(v5, "source_program", return_value=changed):
            with self.assertRaisesRegex(ValueError, "no longer reproduces the fixed source"):
                generator.document()


    def test_multiple_fragments_keep_exact_later_function_after_line_count_change(self):
        from types import SimpleNamespace
        fragments = json.loads((generator.HERE / "fixed_v5_authoring.json").read_bytes())["functions"]
        identifier = "def identifier(s:readbuf, w:mutbuf) -> u64:\n    return 0\n"
        later = fragments["read_value_name"].replace("quoted = 0", "quoted = 1", 1)
        unrelated = "def untouched(s:readbuf, w:mutbuf) -> u64:\n    return 31\n"
        original = identifier + "\n" + later + "\n" + unrelated
        owner = SimpleNamespace(source_program=lambda: original)
        fixed = generator.fixed_source_program(owner)
        import ast
        definitions = {node.name: ast.get_source_segment(fixed, node)
                       for node in ast.parse(fixed).body}
        self.assertEqual(set(definitions), {"identifier", "read_value_name", "untouched"})
        for name, fragment in fragments.items():
            self.assertEqual(definitions[name], fragment.rstrip("\n"))
        self.assertEqual(definitions["untouched"], unrelated.rstrip("\n"))
        self.assertEqual(owner.source_program(), original)


if __name__ == "__main__":
    unittest.main(verbosity=2)
