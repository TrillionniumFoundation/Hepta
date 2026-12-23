"""Current catalog replay and refusal controls for all three shipped schema sources."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import check_hia_agent_schema_sources as checker


class AgentSchemaSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        checker._require_source_scope()
        cls.catalog = (checker.ROOT / checker.CATALOG).read_bytes()
        cls.generated = {
            name: checker.render_assembly(checker.document(raw=cls.catalog, profile=profile)).encode("utf-8")
            for profile, name in checker.SOURCES
        }

    @contextmanager
    def tree(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-schema-source-") as directory:
            root = Path(directory)
            for name, raw in {checker.CATALOG: self.catalog, **self.generated}.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
            yield root

    def test_complete_current_sources_reproduce_without_native_execution(self):
        result = checker.check()
        self.assertEqual(result["status"], "PASS")
        self.assertFalse(result["native_execution"])
        self.assertEqual({row["profile"] for row in result["files"].values()},
                         {"input", "response", "verify"})

    def test_stale_input_and_verify_are_both_reported_without_overwrite(self):
        with self.tree() as root:
            names = [name for profile, name in checker.SOURCES if profile != "response"]
            for name in names:
                (root / name).write_bytes(self.generated[name] + b"\n")
            before = {name: (root / name).read_bytes() for _, name in checker.SOURCES}
            with self.assertRaisesRegex(ValueError, "complete current schema replay differs") as error:
                checker.check(root)
            for name in names:
                self.assertIn(name, str(error.exception))
            self.assertEqual(before, {name: (root / name).read_bytes() for _, name in checker.SOURCES})

    def changed_during_replay(self, name, replacement):
        with self.tree() as root:
            path = root / name
            original = checker.document
            changed = False

            def generate(*args, **kwargs):
                nonlocal changed
                value = original(*args, **kwargs)
                if not changed:
                    changed = True
                    if replacement:
                        alternate = path.with_name(path.name + ".replacement")
                        alternate.write_bytes(path.read_bytes())
                        os.replace(alternate, path)
                    else:
                        path.write_bytes(path.read_bytes() + b"\n")
                return value

            with patch.object(checker, "document", side_effect=generate):
                with self.assertRaisesRegex(ValueError, "catalog or schema source changed during replay"):
                    checker.check(root)

    def test_catalog_byte_change_and_same_byte_replacement_are_refused(self):
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.changed_during_replay(checker.CATALOG, replacement)

    def test_schema_byte_change_and_same_byte_replacement_are_refused(self):
        name = checker.SOURCES[-1][1]
        for replacement in (False, True):
            with self.subTest(replacement=replacement):
                self.changed_during_replay(name, replacement)

    def test_missing_shared_and_symlink_sources_refuse_before_author_entry(self):
        for kind in ("missing", "hardlink", "symlink"):
            with self.subTest(kind=kind), self.tree() as root:
                path = root / checker.SOURCES[0][1]
                other = path.with_name("retained.hepta")
                path.rename(other)
                if kind == "hardlink":
                    os.link(other, path)
                elif kind == "symlink":
                    path.symlink_to(other)
                with patch.object(checker, "document", side_effect=AssertionError("author entered")):
                    with self.assertRaises((OSError, ValueError)):
                        checker.check(root)

    def test_unknown_author_failure_cannot_publish_a_pass(self):
        with self.tree() as root:
            with patch.object(checker, "document", side_effect=ValueError("unsupported schema")):
                with self.assertRaisesRegex(ValueError, "unsupported schema"):
                    checker.check(root)
            self.assertEqual(self.generated,
                             {name: (root / name).read_bytes() for _, name in checker.SOURCES})

    def test_native_selections_refuse_before_source_read_or_author_entry(self):
        from hepta.hia_native_helpers import native_helpers_scope

        def refused():
            with patch.object(checker, "_capture", side_effect=AssertionError("source read")), \
                    patch.object(checker, "document", side_effect=AssertionError("author entered")):
                with self.assertRaisesRegex(ValueError, "refuses native owner selection"):
                    checker.check()

        for name in checker.HELPERS:
            for value in ("", "/must-not-open-native-manifest"):
                with self.subTest(selector=name, value=value), patch.dict(os.environ, {name: value}):
                    refused()
        with native_helpers_scope():
            refused()
        token = checker.MODULE_CORE_JSON_INTAKE.set(object())
        try:
            refused()
        finally:
            checker.MODULE_CORE_JSON_INTAKE.reset(token)


if __name__ == "__main__":
    unittest.main()
