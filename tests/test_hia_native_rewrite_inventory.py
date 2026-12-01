"""Source inventory must distinguish sparse omissions from lost source files."""
from __future__ import annotations

from hashlib import sha256
import importlib.util
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch


_SOURCE = Path(__file__).resolve().parents[1] / "tools/audit_hia_native_rewrite.py"
_SPEC = importlib.util.spec_from_file_location("hia_inventory_under_test", _SOURCE)
audit = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(audit)


class NativeRewriteInventoryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-inventory-test-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.environment = dict(os.environ, GIT_CONFIG_NOSYSTEM="1",
                                GIT_CONFIG_GLOBAL=os.devnull)
        self.git("init", "-q", "-b", "main")
        self.git("config", "user.name", "Inventory test")
        self.git("config", "user.email", "inventory-test@example.invalid")
        self.write("hepta/__init__.py", b"")
        self.write("hepta/kept.py", b'"""Kept source."""\nfrom . import sibling\n\ndef run():\n    return 1\n')
        self.write("hepta/sibling.py", b"value = 3\n")
        self.write("examples/assembly.hepta", b"hia-asm.v1\n")
        self.write("examples/document.hepta", b'{"schema":"test-only"}\n')
        self.git("add", ".")
        self.git("commit", "-qm", "Retain source fixture")
        self.root_patch = patch.object(audit, "ROOT", self.root)
        self.root_patch.start()
        self.addCleanup(self.root_patch.stop)

    def git(self, *arguments, check=True):
        result = subprocess.run(["git", "-C", str(self.root), *arguments],
                                env=self.environment, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, check=False)
        if check and result.returncode:
            self.fail(result.stderr.decode(errors="replace"))
        return result

    def write(self, relative, raw):
        target = self.root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(raw)
        return target

    def inventory(self, excluded=()):
        with patch.dict(os.environ, self.environment, clear=True):
            return audit.inventory(set(excluded))

    @staticmethod
    def rows(result):
        return {row["path"]: row for row in result["files"]}

    def test_current_hepta_formats_and_python_callers_are_preserved(self):
        result = self.inventory()
        self.assertIs(result["scope"]["all_retained_python_parsed"], True)
        self.assertEqual(result["counts"]["production_python_modules"], 3)
        self.assertEqual(result["counts"]["hepta_source_files"], 2)
        self.assertEqual(result["counts"]["hia_assembly_files"], 1)
        self.assertEqual(result["counts"]["hia_json_source_files"], 1)
        self.assertEqual(result["counts"]["missing_or_nonregular_members"], 0)
        modules = {row["path"]: row for row in result["package_modules"]}
        self.assertIn("hepta/kept.py", modules["hepta/sibling.py"]["repository_static_callers"])
        self.assertEqual(self.rows(result)["hepta/kept.py"]["content_origin"], "worktree")
        self.assertIs(result["claims"]["old_stack_can_be_removed"], False)

    def test_missing_ordinary_python_is_not_reported_as_parsed(self):
        (self.root / "hepta/sibling.py").unlink()
        result = self.inventory()
        self.assertIs(result["scope"]["all_retained_python_parsed"], False)
        self.assertEqual(result["counts"]["python_files"], 2)
        self.assertEqual(result["counts"]["missing_or_nonregular_members"], 1)
        row = self.rows(result)["hepta/sibling.py"]
        self.assertEqual(row["kind"], "missing_or_nonregular")
        self.assertIsNone(row["sha256"])
        self.assertIsNone(row["content_origin"])

    def test_absent_skip_worktree_source_uses_exact_index_blob(self):
        name = "hepta/sibling.py"
        indexed = self.git("show", ":" + name).stdout
        self.git("update-index", "--skip-worktree", name)
        (self.root / name).unlink()
        result = self.inventory()
        self.assertIs(result["scope"]["all_retained_python_parsed"], True)
        self.assertEqual(result["counts"]["python_files"], 3)
        self.assertEqual(result["counts"]["sparse_members_read_from_index"], 1)
        row = self.rows(result)[name]
        self.assertEqual(row["content_origin"], "git_index_skip_worktree")
        self.assertEqual(row["bytes"], len(indexed))
        self.assertEqual(row["sha256"], sha256(indexed).hexdigest())

    def test_present_sparse_source_still_reports_actual_worktree_bytes(self):
        name = "hepta/sibling.py"
        self.git("update-index", "--skip-worktree", name)
        actual = b"def local_change():\n    return 12\n"
        self.write(name, actual)
        result = self.inventory()
        row = self.rows(result)[name]
        self.assertEqual(row["content_origin"], "worktree")
        self.assertEqual(row["sha256"], sha256(actual).hexdigest())
        self.assertEqual(result["counts"]["sparse_members_read_from_index"], 0)

    def test_unmerged_index_is_refused_before_inventory_claims(self):
        name = "hepta/sibling.py"
        self.git("checkout", "-qb", "other")
        self.write(name, b"value = 4\n")
        self.git("commit", "-qam", "Other version")
        self.git("checkout", "-q", "main")
        self.write(name, b"value = 5\n")
        self.git("commit", "-qam", "Main version")
        self.assertNotEqual(self.git("merge", "--no-edit", "other", check=False).returncode, 0)
        self.assertTrue(self.git("ls-files", "-u").stdout)
        with self.assertRaisesRegex(ValueError, "unmerged index"):
            self.inventory()

    def test_index_change_during_parsing_is_refused(self):
        original = audit.python_record
        changed = False

        def parse(name, raw):
            nonlocal changed
            if not changed:
                changed = True
                self.write("extra.py", b"added = True\n")
                self.git("add", "extra.py")
            return original(name, raw)

        with patch.object(audit, "python_record", parse):
            with self.assertRaisesRegex(ValueError, "index changed"):
                self.inventory()
        self.assertTrue(changed)

    def test_skip_worktree_flag_change_is_also_refused(self):
        name = "hepta/sibling.py"
        self.git("update-index", "--skip-worktree", name)
        (self.root / name).unlink()
        before = self.git("ls-files", "--stage", "-z").stdout
        original = audit.python_record
        changed = False

        def parse(path, raw):
            nonlocal changed
            if not changed:
                changed = True
                self.git("update-index", "--no-skip-worktree", name)
            return original(path, raw)

        with patch.object(audit, "python_record", parse):
            with self.assertRaisesRegex(ValueError, "index changed"):
                self.inventory()
        self.assertTrue(changed)
        self.assertEqual(before, self.git("ls-files", "--stage", "-z").stdout)

    def test_sparse_symlink_does_not_authorize_blob_source_fallback(self):
        name = "hepta/alias.py"
        (self.root / name).symlink_to("sibling.py")
        self.git("add", name)
        self.git("update-index", "--skip-worktree", name)
        (self.root / name).unlink()
        result = self.inventory()
        row = self.rows(result)[name]
        self.assertEqual(row["kind"], "missing_or_nonregular")
        self.assertIsNone(row["content_origin"])
        self.assertIs(result["scope"]["all_retained_python_parsed"], False)

    def test_invalid_sparse_python_is_not_silently_counted_as_parsed(self):
        name = "hepta/sibling.py"
        self.write(name, b"def broken(:\n")
        self.git("add", name)
        self.git("update-index", "--skip-worktree", name)
        (self.root / name).unlink()
        with self.assertRaises(SyntaxError):
            self.inventory()


if __name__ == "__main__":
    unittest.main()
