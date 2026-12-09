"""Whole-source and physical-input controls for the explicit bootstrap composition."""
from __future__ import annotations
import ast
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests/fixtures/hia_bootstrap_discovery_composition_source_v1.json"


def identity(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def function_sources(raw, prefix=None):
    lines = raw.decode().splitlines(keepends=True)
    result = {}
    for node in ast.parse(raw).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if prefix is not None and not node.name.startswith(prefix):
                continue
            start = min([node.lineno] + [d.lineno for d in node.decorator_list])
            result[node.name] = "".join(lines[start - 1:node.end_lineno])
    return result


class CompleteBootstrapCompositionSourceTests(unittest.TestCase):
    def setUp(self):
        self.fixture = json.loads(FIXTURE.read_bytes())

    def test_five_adapter_imports_restore_every_original_service_byte(self):
        row = self.fixture["service"]
        current = (ROOT / row["source"]).read_bytes()
        self.assertEqual(identity(current), row["current"])
        before = row["original_token"].encode()
        after = row["current_token"].encode()
        self.assertEqual(current.count(after), 5)
        restored = current.replace(after, before)
        self.assertEqual(identity(restored), row["original"])
        self.assertEqual(restored.replace(before, after), current)
        source = ast.parse(current)
        entries = {node.name for node in source.body if isinstance(node, ast.FunctionDef)
                   and any(isinstance(x, ast.Constant) and x.value ==
                           "hepta.hia_service_bootstrap_discovery_native" for x in ast.walk(node))}
        self.assertEqual(entries, {"_service_bootstrap_dispatch___init__",
                                  "_service_bootstrap_dispatch_close",
                                  "_service_bootstrap_dispatch__profiles",
                                  "_service_bootstrap_dispatch__profile",
                                  "_service_bootstrap_dispatch__program"})

    def test_original_graph_protocol_adapter_and_literal_ports_are_unchanged(self):
        for name, expected in self.fixture["unchanged"].items():
            with self.subTest(source=name):
                self.assertEqual(identity((ROOT / name).read_bytes()), expected)
        literal = function_sources((ROOT / "hepta/hia_agent_service.py").read_bytes(),
                                   "_service_bootstrap_literal_")
        raw = json.dumps(literal, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(raw).hexdigest(), self.fixture["literal_ports_source_sha256"])

    def test_all_original_history_algorithms_and_prior_domains_are_unchanged(self):
        from tools import hia_current_source_generation as generation
        for name, expected in self.fixture["history_algorithm_source_sha256"].items():
            with self.subTest(source=name):
                algorithms = function_sources((ROOT / name).read_bytes())
                raw = json.dumps(algorithms, sort_keys=True, separators=(",", ":")).encode()
                self.assertEqual(sha256(raw).hexdigest(), expected)
        self.assertEqual(generation.CURRENT[generation.SERVICE],
                         self.fixture["fixed_source_generation_current"])
        self.assertEqual(generation.PRIOR[generation.SERVICE],
                         self.fixture["fixed_source_generation_prior"])

    def test_complete_current_history_captures_current_and_restores_fixed_original(self):
        from tools import hia_current_source_generation as generation
        _, history = generation.prepare(ROOT)
        self.assertEqual(identity(history.captures[generation.SERVICE]), self.fixture["service"]["current"])
        self.assertEqual(generation.pin(history.prior_sources[generation.SERVICE]),
                         self.fixture["fixed_source_generation_prior"])
        generation.verify_unchanged(history)

    def test_original_s4_nine_method_module_restores_in_full(self):
        row = self.fixture["s4_controls"]
        raw = (ROOT / row["source"]).read_bytes()
        self.assertEqual(identity(raw), row["current"])
        restored = raw.decode()
        for edit in reversed(row["edits"]):
            self.assertEqual(restored.count(edit["new"]), edit["count"])
            restored = restored.replace(edit["new"], edit["old"])
        self.assertEqual(identity(restored.encode()), row["original"])
        original_names = {n.name for n in ast.walk(ast.parse(restored))
                          if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
        current_names = {n.name for n in ast.walk(ast.parse(raw))
                         if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")}
        self.assertEqual(original_names, current_names)
        self.assertEqual(len(current_names), 5)  # Plus four unchanged inherited methods.


class BootstrapCompositionPhysicalInputTests(unittest.TestCase):
    def setUp(self):
        from hepta.hia_service_bootstrap_discovery_native import _capture
        self.capture = _capture
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-bootstrap-composition-source-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.path = self.root / "input"
        self.path.write_bytes(b"complete native input")
        self.path.chmod(0o600)

    def test_symbolic_or_hard_link_inputs_are_rejected(self):
        link = self.root / "alias"
        link.symlink_to(self.path)
        with self.assertRaises((OSError, ValueError)):
            self.capture(link, 1024)
        link.unlink()
        os.link(self.path, link)
        with self.assertRaises(ValueError):
            self.capture(self.path, 1024)

    def test_same_size_mutation_is_rejected(self):
        captured = self.capture(self.path, 1024)
        self.path.write_bytes(b"COMPLETE NATIVE INPUT")
        with self.assertRaises(ValueError):
            captured.check()

    def test_mode_mutation_is_rejected(self):
        captured = self.capture(self.path, 1024)
        self.path.chmod(0o640)
        with self.assertRaises(ValueError):
            captured.check()

    def test_same_bytes_path_replacement_is_rejected(self):
        captured = self.capture(self.path, 1024)
        other = self.root / "replacement"
        other.write_bytes(self.path.read_bytes())
        other.chmod(0o600)
        other.replace(self.path)
        with self.assertRaises(ValueError):
            captured.check()

    def test_replaced_parent_cannot_hide_behind_a_held_file_identity(self):
        folder = self.root / "folder"
        folder.mkdir(mode=0o700)
        target = folder / "input"
        target.write_bytes(self.path.read_bytes())
        captured = self.capture(target, 1024)
        moved = self.root / "former"
        folder.rename(moved)
        folder.mkdir(mode=0o700)
        (folder / "input").write_bytes(target.with_name("input").read_bytes()
                                      if target.exists() else (moved / "input").read_bytes())
        with self.assertRaises(ValueError):
            captured.check()


if __name__ == "__main__":
    unittest.main()
