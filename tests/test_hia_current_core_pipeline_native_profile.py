"""Finite source/catalog controls; no NDU constructor, native image or install."""
from __future__ import annotations

import ast
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_core_pipeline_native_profile as current
from tools import hia_native_release_dependencies as dependencies

ROOT = Path(__file__).resolve().parents[1]


class CurrentCorePipelineAuthorityDataTests(unittest.TestCase):
    def catalogs(self):
        return {current.AUTHORITY: current.predecessor_catalog((ROOT / current.AUTHORITY).read_bytes()),
                current.COLD_FILES: current.predecessor_catalog(
                    (ROOT / current.COLD_FILES).read_bytes(), cold=True)}

    def fixture(self, directory, *, selected=False):
        # Complete real source bytes copied as labelled data, never substituted
        # by a read callback. Both selectors subsequently read ordinary files.
        captured = current.ndu.Capture(ROOT)
        current.captured_sources(captured)
        captured.read(current.parent.reference.CURRENT_BUNDLE)
        captured.read(current.parent.original.BUNDLE_RECIPE)
        captured.verify()
        root = Path(directory)
        for name, raw in captured.files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        for name, raw in self.catalogs().items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        if selected:
            dependencies.synchronize_authorities(root, (current.PACKER,))
        return root

    def test_complete_catalog_inverse_and_self_hash_exclusion(self):
        for name, old in self.catalogs().items():
            cold = name == current.COLD_FILES
            raw = current.compose_catalog(old, cold=cold)
            field = "files" if cold else "paths"
            value = current.json.loads(raw)
            self.assertEqual(len(value[field]), 1917 if cold else 1918)
            self.assertEqual(set(value[field]) - set(current.json.loads(old)[field]),
                             {current.PACKER})
            self.assertEqual(current.predecessor_catalog(raw, cold=cold), old)
            self.assertEqual(current.compose_catalog(raw, cold=cold), raw)
            self.assertEqual(current.pin(old), current.PARENT_COLD_FILES if cold
                             else current.PARENT_AUTHORITY)
            with self.assertRaises(ValueError):
                current.parent.predecessor_catalog(raw, cold=cold)
        authority = current.json.loads(current.compose_catalog(self.catalogs()[current.AUTHORITY]))["paths"]
        cold = current.json.loads(current.compose_catalog(
            self.catalogs()[current.COLD_FILES], cold=True))["files"]
        self.assertEqual(set(authority) - set(cold), {current.SUPPORT})

    def test_only_one_exact_new_path_and_canonical_whole_bytes_are_accepted(self):
        original = current.json.loads(current.compose_catalog(self.catalogs()[current.AUTHORITY]))
        changed = []
        extra = deepcopy(original); extra["paths"].append("docs/unreviewed.txt")
        extra["paths"].sort(); changed.append(extra)
        absent = deepcopy(original); absent["paths"].remove(current.PACKER); absent["paths"].pop()
        changed.append(absent)
        renamed = deepcopy(original)
        renamed["paths"][renamed["paths"].index(current.PACKER)] = current.PACKER + ".txt"
        renamed["paths"].sort(); changed.append(renamed)
        reordered = deepcopy(original); reordered["paths"][:2] = reversed(reordered["paths"][:2])
        changed.append(reordered)
        duplicate = deepcopy(original); duplicate["paths"][-1] = duplicate["paths"][-2]
        changed.append(duplicate)
        for value in changed:
            with self.subTest(paths=len(value["paths"])), self.assertRaises(ValueError):
                current.predecessor_catalog(current.document(value))
        raw = current.document(original)
        for value in (raw + b"\n", raw.replace(b'{\n', b'{ "schema": "duplicate",\n', 1)):
            with self.assertRaises(ValueError):
                current.predecessor_catalog(value)

    def test_existing_normal_writer_produces_exactly_the_two_complete_catalogs(self):
        old = self.catalogs()
        expected = {p: current.compose_catalog(raw, cold=p == current.COLD_FILES)
                    for p, raw in old.items()}
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "docs").mkdir()
            for name, raw in old.items():
                (root / name).write_bytes(raw)
            dependencies.synchronize_authorities(root, (current.PACKER,))
            self.assertEqual({p: (root / p).read_bytes() for p in old}, expected)
            before = {p: (root / p).stat().st_mtime_ns for p in old}
            dependencies.synchronize_authorities(root, (current.PACKER,))
            self.assertEqual({p: (root / p).read_bytes() for p in old}, expected)
            self.assertEqual({p: (root / p).stat().st_mtime_ns for p in old}, before)
            self.assertEqual(sorted(p.relative_to(root).as_posix() for p in root.rglob("*")
                                    if p.is_file()), sorted(old))

    def test_complete_actual_parent_component_and_packer_sources_are_captured(self):
        captured = current.ndu.Capture(ROOT)
        values = current.captured_sources(captured)
        self.assertEqual(values["pipeline_packer"]["path"], current.PACKER)
        self.assertEqual(set(values["components"]), {"frontend", "object", "linker"})
        self.assertEqual(current.pin(captured.files[current.PACKER]), current.INPUT_PINS[current.PACKER])
        for path, expected in current.INPUT_PINS.items():
            self.assertEqual(current.pin(captured.files[path]), expected)
        self.assertEqual(captured.files[current.parent.SELF], current.parent.EXECUTED_SOURCE)
        captured.verify()

    def test_selection_uses_actual_new_catalogs_and_preserves_complete_physical_postflight(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory, selected=True)
            captured = current.ndu.Capture(root)
            raw = current.selected_authority(captured)
            self.assertEqual(raw, (root / current.AUTHORITY).read_bytes())
            self.assertEqual(captured.files[current.AUTHORITY], raw)
            self.assertEqual(len(current.json.loads(raw)["paths"]), 1918)
            captured.verify()
            path = root / current.PACKER
            original = path.read_bytes()
            path.write_bytes(original + b"\n")
            with self.assertRaises(ValueError):
                captured.verify()
            path.write_bytes(original)
            # Restoring bytes is not restoring the recorded physical identity.
            with self.assertRaises(ValueError):
                captured.verify()

    def test_complete_wrappers_inverse_and_original_process_budget_helpers_remain(self):
        for kind, old_path, new_path in (
                ("prepare", current.parent.PREPARE_PATH, current.PREPARE_PATH),
                ("worker", current.parent.WORKER_PATH, current.WORKER_PATH)):
            old, new = (ROOT / old_path).read_bytes(), (ROOT / new_path).read_bytes()
            self.assertEqual(current.wrapper_source(kind, old), new)
            self.assertEqual(current.inverse_wrapper(kind, new), old)
            current.check_wrapper(ROOT / new_path, kind)
            with self.assertRaises(ValueError):
                current.wrapper_source(kind, old + b"\n")
            with self.assertRaises(ValueError):
                current.inverse_wrapper(kind, new + b"\n")
            if kind == "prepare":
                main = lambda raw: next(n for n in ast.parse(raw).body
                                        if isinstance(n, ast.FunctionDef) and n.name == "main")
                methods = lambda raw: {n.name: ast.get_source_segment(raw.decode(), n)
                                       for n in main(raw).body if isinstance(n, ast.FunctionDef)}
                a, b = methods(old), methods(new)
                self.assertEqual(a, b)
                self.assertEqual(set(a), {"save", "invoke", "module", "write_json"})

    def test_ndu_observation_and_author_body_remain_complete_fixed_inputs(self):
        raw = (ROOT / current.ndu.SELF).read_bytes()
        previous = current.parent.selected_ndu_source(raw)
        selected = current.selected_ndu_source(raw)
        self.assertEqual(selected.replace(b"    expected_paths = 1918\n",
                                          b"    expected_paths = 1917\n", 1), previous)
        functions = lambda value: {node.name: ast.get_source_segment(value.decode(), node)
                                   for node in ast.parse(value).body
                                   if isinstance(node, (ast.FunctionDef, ast.ClassDef))}
        a, b = functions(previous), functions(selected)
        self.assertEqual(set(a), set(b))
        self.assertEqual({name for name in a if a[name] != b[name]}, {"checked_observation"})
        self.assertEqual(b["checked_observation"].replace("expected_paths = 1918",
                                                        "expected_paths = 1917"),
                         a["checked_observation"])
        for name in ("Capture", "package_policy", "_require_bound", "_actual_authority"):
            self.assertEqual(a[name], b[name])
        with self.assertRaises(ValueError):
            current.selected_ndu_source(raw + b"\n")
        with self.assertRaises(ValueError):
            current.package_policy(profile=current.parent.NDU_PROFILE)

    def test_old_and_new_authorities_are_separate_explicit_domains(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.fixture(directory)
            old = current.ndu.Capture(root)
            self.assertEqual(current.parent.selected_authority(old), (root / current.AUTHORITY).read_bytes())
            old.verify()
            missing = current.ndu.Capture(root)
            with self.assertRaises(ValueError):
                current.selected_authority(missing)
            missing.verify()
            dependencies.synchronize_authorities(root, (current.PACKER,))
            new = current.ndu.Capture(root)
            self.assertEqual(current.selected_authority(new), (root / current.AUTHORITY).read_bytes())
            new.verify()
            old_scope = current.ndu.Capture(root)
            with self.assertRaises(ValueError):
                current.parent.selected_authority(old_scope)
            old_scope.verify()
            original_ndu = current.ndu.Capture(root)
            with self.assertRaises(ValueError):
                current.ndu._actual_authority(original_ndu)
            original_ndu.verify()


if __name__ == "__main__":
    unittest.main()
