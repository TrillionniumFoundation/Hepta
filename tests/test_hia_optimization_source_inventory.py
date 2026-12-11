"""Optimization provenance follows the shared Core admission inventory.

Only comment bytes in private source copies change. The live checker and
admission implementations remain unchanged; these are metadata regressions,
not proof-kernel, solver or native-execution qualifications.
"""
from contextlib import contextmanager
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_admission_sources import CORE_ADMISSION_SOURCE_FILES
from hepta import hia_guarded_optimization as guarded
from hepta import hia_optimization as optimization


class OptimizationSourceInventoryTests(unittest.TestCase):
    def test_shared_admission_inventory_is_bound_by_optimization(self):
        self.assertTrue(set(CORE_ADMISSION_SOURCE_FILES)
                        <= set(optimization.CHECKER_SOURCE_FILES))
        self.assertIn("hia_core_admission_sources.py", optimization.CHECKER_SOURCE_FILES)
        self.assertIn("hia_program_llvm.py", optimization.CHECKER_SOURCE_FILES)
        self.assertTrue({"hia_solver_environment.py", "hia_solver_identity.py",
                         "hia_loaded_source.py", "hia_scalar_symbolic_native.py",
                         "hia_cnf_native.py"} <= set(optimization.CHECKER_SOURCE_FILES))
        self.assertEqual(len(optimization.CHECKER_SOURCE_FILES),
                         len(set(optimization.CHECKER_SOURCE_FILES)))

    @contextmanager
    def source_copy(self):
        original = Path(optimization.__file__).parent
        names = set(optimization.CHECKER_SOURCE_FILES) | {
            "hia_guarded_optimization.py", "hia_inductive.py"}
        with tempfile.TemporaryDirectory(prefix="hia-optimization-source-") as temporary:
            root = Path(temporary)
            for name in names:
                shutil.copyfile(original / name, root / name)
            with (patch.object(optimization, "__file__", str(root / "hia_optimization.py")),
                  patch.object(guarded, "__file__", str(root / "hia_guarded_optimization.py"))):
                yield root

    def test_unchanged_private_sources_preserve_both_checker_identities(self):
        before = (optimization.checker_identity(), guarded.guarded_checker_identity())
        with self.source_copy():
            self.assertEqual(before, (optimization.checker_identity(),
                                      guarded.guarded_checker_identity()))

    def test_admission_and_solver_reader_comments_change_both_identities(self):
        for name in ("hia_json_decode.py", "hia_core_admission_native.py",
                     "hia_core_admission_sources.py", "hia_program_llvm.py",
                     "hia_solver_identity.py", "hia_scalar_symbolic_native.py",
                     "hia_cnf_native.py"):
            with self.subTest(source=name), self.source_copy() as root:
                before = (optimization.checker_identity(), guarded.guarded_checker_identity())
                path = root / name
                path.write_bytes(path.read_bytes() + b"\n# private provenance metadata control\n")
                after = (optimization.checker_identity(), guarded.guarded_checker_identity())
                self.assertNotEqual(before[0], after[0])
                self.assertNotEqual(before[1], after[1])

    def test_unavailable_admission_source_does_not_produce_an_identity(self):
        with self.source_copy() as root:
            (root / "hia_json_decode.py").unlink()
            for checker in (optimization.checker_identity, guarded.guarded_checker_identity):
                with self.subTest(checker=checker.__name__), self.assertRaises(OSError):
                    checker()


if __name__ == "__main__":
    unittest.main()
