"""Current dependency admission and physical terminal refusal controls."""
from copy import deepcopy
import os
from pathlib import Path
import tempfile
import unittest

from tools import hia_ndu_release_dependency_successor as binding

ROOT = Path(__file__).absolute().parents[1]


class NduReleaseDependencySuccessor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.captured = {}
        def read(name, expected=None, **kwargs):
            raw = binding.retained.read_input(ROOT / name, expected, **kwargs)
            cls.captured[name] = raw
            return raw
        cls.profile = binding.load_profile(ROOT, read=read)

    def fixture(self, destination):
        for name, raw in self.captured.items():
            path = destination / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)

    def test_complete_source_graph_relation_retains_both_distinct_identity_layers(self):
        selected, old = self.profile["current"], self.profile["retained"]
        self.assertEqual(len(old["source_inputs"]), 476)
        self.assertEqual(set(selected["source_relations"]), binding.CHANGED_SOURCES)
        self.assertEqual(sum(len(row["edits"]) for row in old["graphs"].values()), 45)
        self.assertEqual(sum(len(row["edits"]) for row in selected["graphs"].values()), 10)
        for stage in binding.retained.STAGES:
            raw = (ROOT / binding.retained.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()
            self.assertEqual(binding.bind_graph(raw, stage, profile=self.profile), raw)
            before = binding.rewrite(raw, stage, profile=self.profile, reverse=True) if stage in binding.STAGES else raw
            self.assertEqual(binding.retained.bind_graph(before, stage, profile=old), before)
            self.assertEqual(binding.bind_graph(before, stage, profile=self.profile), raw)
        for key in binding.FALSE_CLAIMS:
            self.assertIs(selected[key], False)
        previous = binding.source_predecessors(lambda name, **kw: binding.retained.read_input(ROOT / name, **kw), selected)
        for name, raw in previous.items():
            self.assertEqual(binding.pin(raw), old["source_inputs"][name])
            self.assertNotEqual(raw, self.captured[name])

    def test_identity_literal_cannot_escape_typed_uses_or_actual_publication(self):
        stage = "background_rank"
        raw = (ROOT / binding.retained.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()
        before = binding.rewrite(raw, stage, profile=self.profile, reverse=True)
        changed = deepcopy(self.profile)
        published, nodes = binding.retained.graph.parse_graph(before)
        literal = changed["current"]["graphs"][stage]["edits"][0]["handle"]
        nodes.append((16, max(row[1] for row in nodes) + 1, (literal,), b""))
        altered = binding.retained.graph.encode_graph(published, nodes)
        changed["current"]["graphs"][stage]["before"] = binding.pin(altered)
        changed["current"]["graphs"][stage]["nodes"] += 1
        with self.assertRaisesRegex(ValueError, "program data"):
            binding.rewrite(altered, stage, profile=changed)
        changed = deepcopy(self.profile)
        changed["current"]["publication_dependencies"]["generation_root"]["hia-background-rank.so"] = ["unreviewed.hepta"]
        raw = (ROOT / binding.retained.BOOT / "release_stage_generation_root.hiastd").read_bytes()
        with self.assertRaisesRegex(ValueError, "reviewed source"):
            binding.rewrite(raw, "generation_root", profile=changed, reverse=True)
        changed = deepcopy(self.profile)
        changed["current"]["graphs"]["generation_root"]["edits"][0]["after_hex"] = "00" * 32
        with self.assertRaises(ValueError):
            binding.rewrite(raw, "generation_root", profile=changed, reverse=True)

    def test_late_same_length_mutation_after_complete_old_loader_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            armed = False
            def read(name, expected=None, **kwargs):
                nonlocal armed
                raw = binding.retained.read_input(root / name, expected, **kwargs)
                if name == self.profile["current"]["construction_evidence"]["path"] and not armed:
                    path = root / binding.BINDING
                    data = path.read_bytes()
                    path.write_bytes(bytes((data[0] ^ 1,)) + data[1:])
                    armed = True
                return raw
            with self.assertRaises(ValueError):
                binding.load_profile(root, read=read)
            self.assertTrue(armed)

    def test_late_fifo_and_symlink_are_rejected_before_a_blocking_open(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            path = root / binding.BINDING
            for kind in ("fifo", "symlink"):
                path.unlink()
                path.write_bytes(self.captured[binding.BINDING])
                armed = False
                def read(name, expected=None, **kwargs):
                    nonlocal armed
                    raw = binding.retained.read_input(root / name, expected, **kwargs)
                    if name == self.profile["current"]["construction_evidence"]["path"] and not armed:
                        path.unlink()
                        if kind == "fifo":
                            os.mkfifo(path, 0o600)
                        else:
                            path.symlink_to(ROOT / binding.BINDING)
                        armed = True
                    return raw
                with self.subTest(kind=kind), self.assertRaises(ValueError):
                    binding.load_profile(root, read=read)
                self.assertTrue(armed)

    def test_undeclared_seventh_physical_source_change_is_rejected(self):
        name = "examples/hia_bootstrap/selfhost.hepta"
        self.assertIn(name, self.profile["retained"]["source_inputs"])
        self.assertNotIn(name, binding.CHANGED_SOURCES)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            self.fixture(root)
            path = root / name
            raw = path.read_bytes()
            path.write_bytes(bytes((raw[0] ^ 1,)) + raw[1:])
            with self.assertRaises(ValueError):
                binding.load_profile(root)
        changed = deepcopy(self.profile["current"])
        changed["source_relations"][name] = next(iter(changed["source_relations"].values()))
        with self.assertRaisesRegex(ValueError, "six-source relation"):
            binding.source_predecessors(lambda name, **kw: self.captured[name], changed)

    def test_both_preparer_calls_and_complete_selection_inputs_are_bound(self):
        import ast
        from tools import hia_borrowed_u64_prepare as prepare
        from tools import hia_borrowed_u64_preparation_receipt as receipt
        selected = prepare.select_main(Path(prepare.retained.__file__).read_bytes())
        calls = [node for node in ast.walk(selected) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "module"
                 and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant)
                 and node.args[1].value == "tools.hia_ndu_release_dependency_successor"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(sum("--write" in ast.literal_eval(node.args[2].elts[-1])
            for node in calls if isinstance(node.args[2].elts[-1], ast.Constant)), 1)
        required = {binding.SELF, binding.PROFILE_PATH,
            self.profile["current"]["construction_evidence"]["path"],
            "tools/hia_borrowed_u64_prepare.py", "tools/qualify_hia_current_u64_release_bindings.py",
            "tests/test_hia_ndu_release_dependency_successor.py"}
        self.assertLessEqual(required, set(receipt.SOURCES))
        record = receipt.capture_selection(ROOT)
        for name in required:
            omitted = deepcopy(record)
            del omitted["selection_sources"][name]
            with self.subTest(path=name), self.assertRaises(ValueError):
                receipt.validate_record(omitted)


if __name__ == "__main__":
    unittest.main()
