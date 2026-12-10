"""Strict source/receipt controls for the explicit u64 bootstrap export reader."""
from copy import deepcopy
import ast
import json
from pathlib import Path
import tempfile
import unittest

from tools import export_hia_borrowed_u64_bootstrap as export
from tools import hia_borrowed_u64_preparation_receipt as selection
from tools import hia_borrowed_u64_prepare as prepare

ROOT = Path(__file__).resolve().parents[1]


class BorrowedU64ExportTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-u64-export-control-")
        self.addCleanup(self.temporary.cleanup)
        self.source = Path(self.temporary.name) / "source"
        self.source.mkdir(mode=0o700)
        self.originals = {}
        for name in selection.SOURCES:
            raw = self.originals[name] = (ROOT / name).read_bytes()
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def test_current_metadata_enters_all_original_checks_only_via_complete_inverse(self):
        raw = (ROOT / export.cold.METADATA).read_bytes()
        with self.assertRaisesRegex(ValueError, "complete reviewed native preparation metadata"):
            export.retained.reviewed_preparation_metadata(raw)
        with self.assertRaisesRegex(ValueError, "unreviewed complete u64 metadata"):
            export.cold.metadata_predecessor(raw)
        old = export.operator.metadata_predecessor(raw)
        self.assertEqual(export.retained.reviewed_preparation_metadata(old), 479890)
        self.assertEqual(export.reviewed_metadata(raw), 479890)
        for changed in (old, raw + b"\n", raw[:-1]):
            with self.assertRaises(ValueError):
                export.reviewed_metadata(changed)
        for field, value in (("qualification_wall_limit_seconds", 181),
                             ("cleanup_wall_limit_seconds", 4)):
            document = json.loads(raw)
            document["native_cold_qualification"][field] = value
            with self.assertRaises(ValueError):
                export.reviewed_metadata((json.dumps(document, sort_keys=True, indent=2) + "\n").encode())

    def test_executed_current_and_retained_metadata_readers_are_both_bound(self):
        names = ("tools/hia_borrowed_u64_cold_profile.py",
                 "tools/hia_borrowed_u64_operator_profile.py")
        rows = dict(export.EXECUTED_SOURCES)
        rows["tools/export_hia_native_cold_bootstrap.py"] = Path(export.retained.__file__).read_bytes()

        class Source:
            root = ROOT

            def read(self, name):
                return rows[name]

        export.check_executed_sources(Source())
        for name in names:
            self.assertEqual(rows[name], (ROOT / name).read_bytes())
            original = rows[name]
            try:
                rows[name] += b"\n"
                with self.assertRaisesRegex(ValueError, "export reader differs from its executing source"):
                    export.check_executed_sources(Source())
            finally:
                rows[name] = original

    def test_complete_old_export_body_and_preparation_inverse_remain_required(self):
        raw = Path(export.retained.__file__).read_bytes()
        selected = export.select_program(raw)
        self.assertEqual([node.name for node in selected.body], ["check_preparation", "main"])
        compile(ast.fix_missing_locations(selected), "<export-control>", "exec")
        for changed in (raw + b"\n", raw.replace(b"== 180", b"== 181"),
                        raw.replace(b"== 3", b"== 4")):
            self.assertNotEqual(changed, raw)
            with self.assertRaises(ValueError):
                export.select_program(changed)
        current = prepare.select_main(Path(prepare.retained.__file__).read_bytes())
        calls = [node for node in ast.walk(current) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name)]
        self.assertEqual(sum(node.func.id == "_capture_u64_selection" for node in calls), 1)
        self.assertEqual(sum(node.func.id == "_unchanged_u64_selection" for node in calls), 2)

    def test_complete_actual_selection_and_both_committed_views_are_checked(self):
        record = selection.capture_selection(self.source)
        self.assertEqual(set(record["selection_sources"]), set(selection.SOURCES))
        current_reads, base_reads = [], []

        def current(name, expected):
            raw, row = selection.read_source(self.source, name)
            self.assertEqual(selection.pin(raw), expected)
            self.assertEqual(row, record["selection_sources"][name])
            current_reads.append(name)
            return raw

        def base(name):
            base_reads.append(name)
            return self.originals[name]

        selection.verify_committed(record, current, base)
        selection.unchanged(self.source, record)
        self.assertEqual(current_reads, list(selection.SOURCES))
        self.assertEqual(base_reads, list(selection.SOURCES))
        for field in ("native_execution_claimed", "whole_cold_qualified", "whole_native_delivery_qualified"):
            self.assertIs(record[field], False)

    def test_record_cannot_drop_add_relabel_or_grant_qualification(self):
        record = selection.capture_selection(self.source)
        variants = []
        value = deepcopy(record)
        value["selection_sources"].pop(selection.SOURCES[0])
        variants.append(value)
        value = deepcopy(record)
        value["selection_sources"]["tools/undeclared.py"] = value["selection_sources"][selection.SOURCES[0]]
        variants.append(value)
        value = deepcopy(record)
        value["profile"] = "inline-read-guarded-word-c2-service-v1"
        variants.append(value)
        for field in ("native_execution_claimed", "whole_cold_qualified", "whole_native_delivery_qualified"):
            value = deepcopy(record)
            value[field] = True
            variants.append(value)
        value = deepcopy(record)
        value["selection_sources"][selection.SOURCES[0]]["identity"][3] = 2
        variants.append(value)
        for value in variants:
            with self.assertRaises(ValueError):
                selection.validate_record(value)

    def test_changed_actual_or_base_source_is_refused(self):
        record = selection.capture_selection(self.source)
        name = "tools/hia_borrowed_u64_prepare.py"
        for changed_current in (False, True):
            with self.subTest(current=changed_current):
                def current(path, expected):
                    return self.originals[path] + (b"\n" if path == name and changed_current else b"")

                def base(path):
                    return self.originals[path] + (b"\n" if path == name and not changed_current else b"")

                with self.assertRaises(ValueError):
                    selection.verify_committed(record, current, base)

    def test_terminal_source_bytes_modes_and_inodes_are_preserved(self):
        name = "tools/hia_borrowed_u64_prepare.py"
        path = self.source / name
        for kind in ("bytes", "mode", "inode"):
            record = selection.capture_selection(self.source)
            with self.subTest(kind=kind):
                try:
                    if kind == "bytes":
                        path.write_bytes(self.originals[name] + b"\n")
                    elif kind == "mode":
                        path.chmod(0o600)
                    else:
                        replacement = path.with_name("replacement.py")
                        replacement.write_bytes(self.originals[name])
                        replacement.chmod(0o644)
                        replacement.replace(path)
                    with self.assertRaises(ValueError):
                        selection.unchanged(self.source, record)
                finally:
                    path.write_bytes(self.originals[name])
                    path.chmod(0o644)

    def test_symlinks_hardlinks_and_nonmembers_are_refused(self):
        name = "tools/hia_borrowed_u64_prepare.py"
        path = self.source / name
        other = path.with_name("linked.py")
        other.hardlink_to(path)
        with self.assertRaises(ValueError):
            selection.capture_selection(self.source)
        other.unlink()
        path.rename(other)
        path.symlink_to(other.name)
        with self.assertRaises(ValueError):
            selection.capture_selection(self.source)
        with self.assertRaises(ValueError):
            selection.read_source(self.source, "tools/undeclared.py")

    def test_missing_current_preparation_record_cannot_use_old_report(self):
        class Source:
            root = self.source
        with self.assertRaisesRegex(ValueError, "actual u64 preparation selection receipt"):
            export.check_preparation_selection(Source(), {"base_commit": "0" * 40})


if __name__ == "__main__":
    unittest.main()
