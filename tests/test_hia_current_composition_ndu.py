"""Source/custody controls for explicit current NDU development construction.

These controls execute no native image. Product identities in declaration
controls are deliberately synthetic; the actual constructions are separate.
"""
from __future__ import annotations

import ast
from contextlib import redirect_stderr
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import stat
import struct
import subprocess
import tempfile
from types import FunctionType
import unittest

from tools import build_hia_current_composition_ndu as candidate

ROOT = Path(__file__).resolve().parents[1]


class CurrentCompositionNduSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The development constructor consumes the complete retained v99 input.
        # The live RANK path now contains its separately observed successor.
        cls.previous_raw = (ROOT / "docs/hia_current_composition_ndu_evidence/predecessor-contract.json").read_bytes()
        if candidate.pin(cls.previous_raw) != candidate.PREVIOUS:
            raise AssertionError("complete retained v99 fixture differs")
        cls.previous = json.loads(cls.previous_raw)
        cls.sources = {name: (ROOT / name).read_bytes() for name in cls.previous["source_files"]}

    def test_retained_v99_reader_rejects_actual_current_declaration(self):
        actual = (ROOT / candidate.RANK).read_bytes()
        self.assertNotEqual(actual, self.previous_raw)
        with self.assertRaisesRegex(ValueError, "complete retained v99 contract differs"):
            candidate.source_declaration(actual, self.sources)

    def test_complete_physical_three_source_declaration_and_full_inverse(self):
        before = candidate.canonical(self.previous)
        selected = candidate.source_declaration(self.previous_raw, self.sources)
        self.assertEqual(before, self.previous_raw)
        self.assertEqual(len(selected["source_files"]), 89)
        self.assertEqual(set(name for name in self.sources
                             if sha256(self.sources[name]).hexdigest() != self.previous["source_files"][name]),
                         set(candidate.SOURCE_CHANGES))
        selected["source_files"] = deepcopy(self.previous["source_files"])
        self.assertEqual(candidate.canonical(selected), self.previous_raw)
        self.assertEqual(candidate.canonical(self.previous), before)
        authority = (ROOT / "docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
        self.assertEqual(candidate.pin(authority), candidate.AUTHORITY)
        paths = json.loads(authority)["paths"]
        self.assertEqual(len(paths), 1913)
        self.assertFalse(any(name.endswith(".py") for name in paths))

    def test_actual_complete_source_and_inventory_tampering_refuse(self):
        unchanged = next(name for name in self.sources if name not in candidate.SOURCE_CHANGES)
        for name in (*candidate.SOURCE_CHANGES, unchanged):
            with self.subTest(changed=name):
                inputs = dict(self.sources)
                inputs[name] = inputs[name] + b" "
                with self.assertRaisesRegex(ValueError, "physical source|complete current source"):
                    candidate.source_declaration(self.previous_raw, inputs)
        missing = dict(self.sources)
        missing.pop(unchanged)
        substituted = dict(missing, **{"examples/hia_bootstrap/unrequested.hepta": b""})
        for inputs in (missing, substituted, dict(self.sources, unexpected=b"")):
            with self.subTest(keys=len(inputs)):
                with self.assertRaisesRegex(ValueError, "89-source domain"):
                    candidate.source_declaration(self.previous_raw, inputs)
        with self.assertRaisesRegex(ValueError, "retained v99"):
            candidate.source_declaration(self.previous_raw + b" ", self.sources)

    def proposed(self):
        products = {name: {key: value[key] for key in ("bytes", "sha256")}
                    for name, value in self.previous["products"].items()}
        for name in candidate.CHANGED_PRODUCTS:
            products[name] = candidate.pin(("synthetic current product:" + name).encode())
        records = b"".join(struct.pack("<8sQQ32sQ", b"HIANKI01", kind,
                          products[name]["bytes"], bytes.fromhex(products[name]["sha256"]), 0)
                           for kind, name in ((0, "normalizer"), (1, "proof"), (3, "threshold")))
        return {"previous_raw": self.previous_raw, "sources": self.sources,
                "compiler": self.previous["current_construction"]["compiler"],
                "builder": self.previous["current_construction"]["source_builder"],
                "products": products, "records": records, "roles": deepcopy(self.previous["rank_roles"])}

    def test_synthetic_product_declaration_preserves_full_retained_constraints(self):
        arguments = self.proposed()
        selected = candidate.successor_contract(**arguments)
        self.assertEqual(len(arguments["records"]), 192)
        self.assertEqual(len(selected["rank_roles"]), 21)
        self.assertIn("No historical, cold", selected["qualification_scope"])
        for key in ("source_files", "predecessor_contract_sha256", "current_construction",
                    "context_construction", "products", "qualification_scope"):
            selected[key] = deepcopy(self.previous[key])
        self.assertEqual(candidate.canonical(selected), self.previous_raw)
        self.assertEqual(candidate.canonical(self.previous), self.previous_raw)

    def test_synthetic_product_inventory_role_record_and_budget_refusals(self):
        variants = []
        values = self.proposed()
        values["products"]["engine"] = candidate.pin(b"wrong engine")
        variants.append(values)
        values = self.proposed()
        values["products"]["threshold"] = candidate.pin(b"wrong threshold")
        variants.append(values)
        values = self.proposed()
        values["products"].pop("context")
        variants.append(values)
        values = self.proposed()
        values["products"]["normalizer"]["bytes"] = True
        variants.append(values)
        values = self.proposed()
        values["roles"][0]["sha256"] = "0" * 64
        variants.append(values)
        values = self.proposed()
        values["records"] = values["records"][:-1] + b"\x01"
        variants.append(values)
        values = self.proposed()
        values["compiler"] = {"bytes": (1 << 20) + 1, "sha256": "0" * 64}
        variants.append(values)
        for number, arguments in enumerate(variants):
            with self.subTest(number=number):
                with self.assertRaises(ValueError):
                    candidate.successor_contract(**arguments)

    def test_original_source_builder_abi_and_private_dispatch_use_all_four_calls(self):
        raw = (ROOT / "tools/build_hia_source_build.py").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "ddb71669d0d0f53e2282ad1368225b95363f632d776239333323dfc76d99318b")
        module = ast.parse(raw)
        body = next(node for node in module.body if isinstance(node, ast.FunctionDef)
                    and node.name == "_rebuild_source_seed")
        calls = [node for node in ast.walk(body) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "_run_captured"]
        self.assertEqual(len(calls), 2)
        self.assertEqual([len(node.args) for node in calls], [4, 4])
        self.assertEqual([node.keywords for node in calls], [[], []])
        loop = next(node for node in body.body if isinstance(node, ast.For))
        self.assertEqual(ast.literal_eval(loop.iter), (1, 2))
        sentinel = object()
        original_globals = {"sha256": sha256, "_run_captured": sentinel,
                            "_compiled_sources": lambda raw, sources: {"role": b"image"}}
        exec(compile(ast.Module(body=[body], type_ignores=[]), "<original-rebuild>", "exec"),
             original_globals)
        original = original_globals["_rebuild_source_seed"]
        observed = []
        directory = Path("/development-source-only")
        def dispatcher(program, operation, wire, owned):
            observed.append((program, operation, wire, owned))
            return subprocess.CompletedProcess([], 0, b"kit" if operation == "build" else b"seed", b"")
        private = FunctionType(original.__code__, dict(original.__globals__, _run_captured=dispatcher),
                               original.__name__, original.__defaults__)
        private.__kwdefaults__ = deepcopy(original.__kwdefaults__)
        result = private(b"seed", b"wire", {"role": b"source"}, {"role": b"image"}, directory)
        self.assertEqual([(row[1], row[2]) for row in observed],
                         [("build", b"wire"), ("pack", b"kit"), ("build", b"wire"), ("pack", b"kit")])
        self.assertTrue(all(row[0] == b"seed" and row[3] == directory for row in observed))
        self.assertEqual(result[:2], (b"seed", b"kit"))
        self.assertEqual([row["generation"] for row in result[2]], [1, 2])
        self.assertIs(original.__globals__["_run_captured"], sentinel)
        self.assertIs(private.__code__, original.__code__)

    def test_original_flat_child_timeout_and_current_admission_are_explicit(self):
        raw = (ROOT / "tools/qualify_hia_selfhost.py").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),
                         "8c9e40d2e7b4471a6e5aa621a3fdc00ff8d4d3a6936b5e300f23d8d12b3d6efb")
        module = ast.parse(raw)
        invoke = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == "invoke")
        children = [node for node in ast.walk(invoke) if isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                    and node.func.value.id == "subprocess" and node.func.attr == "run"]
        self.assertEqual(len(children), 1)
        self.assertEqual(ast.literal_eval(next(k.value for k in children[0].keywords if k.arg == "timeout")), 20)
        owned = ast.parse(Path(candidate.__file__).read_bytes())
        build = next(node for node in owned.body if isinstance(node, ast.FunctionDef) and node.name == "build")
        guards = [ast.dump(node.args[0], include_attributes=False) for node in ast.walk(build) if isinstance(node, ast.Call)
                  and isinstance(node.func, ast.Name) and node.func.id == "require" and len(node.args) == 2]
        expected_guard = ast.parse(
            "qualification.NATIVE_OBSERVER is None and qualification.NATIVE_LINKED_OBSERVER is None "
            "and qualification._RELEASE_FLAT_OBSERVER.get() is None", mode="eval").body
        self.assertIn(ast.dump(expected_guard, include_attributes=False), guards)
        terminal = next(node for node in build.body if isinstance(node, ast.Try))
        self.assertEqual(len(terminal.finalbody), 1)
        self.assertEqual(terminal.finalbody[0].value.func.id, "finalize_capture")


class CurrentCompositionNduCustodyTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix="hia-current-ndu-custody-")
        self.addCleanup(self.directory.cleanup)
        self.base = Path(self.directory.name).resolve()
        self.root = self.base / "source"
        self.root.mkdir()
        self.output = self.base / "evidence"
        self.output.mkdir()
        self.git("init", "-q")
        self.git("config", "user.name", "NDU source-only control")
        self.git("config", "user.email", "ndu-control@example.invalid")
        self.git("config", "commit.gpgsign", "false")
        for name in ("a.txt", "b.txt", "c.txt"):
            (self.root / name).write_bytes(name.encode())
            (self.root / name).chmod(0o644)
        self.git("add", "a.txt", "b.txt", "c.txt")
        self.git("commit", "-q", "-m", "source-only fixture")
        self.head = self.git("rev-parse", "HEAD").decode().strip()
        self.before = candidate.source_snapshot(self.root, self.head)

    def git(self, *args):
        return candidate.git_read(self.root, *args)

    def test_complete_failure_snapshot_reads_later_members_and_index(self):
        (self.root / "a.txt").write_bytes(b"changed")
        (self.root / "b.txt").unlink()
        (self.root / "unknown.txt").write_bytes(b"unrequested")
        self.git("add", "a.txt")
        after = candidate.source_snapshot(self.root, self.head,
                                          reference_files=self.before["files"], strict=False)
        self.assertTrue(after["all_original_members_attempted"])
        self.assertEqual([row["path"] for row in after["files"]], ["a.txt", "b.txt", "c.txt"])
        self.assertEqual([row["path"] for row in after["files"] if "error" in row], ["a.txt", "b.txt"])
        self.assertEqual(after["files"][2]["sha256"], sha256(b"c.txt").hexdigest())
        self.assertNotEqual(after["state"]["index"], self.before["state"]["index"])
        self.assertIn("unknown.txt", after["state"]["unknown"])

    def test_missing_git_metadata_does_not_skip_original_source_reads(self):
        (self.root / ".git").rename(self.base / "saved-git")
        after = candidate.source_snapshot(self.root, self.head,
                                          reference_files=self.before["files"], strict=False)
        self.assertTrue(after["all_original_members_attempted"])
        self.assertEqual(len(after["files"]), 3)
        self.assertTrue(all("sha256" in row for row in after["files"]))
        self.assertGreaterEqual(len(after["errors"]), 5)
        report = {"error": "original discovery refusal"}
        candidate.finalize_capture(self.root, self.head, self.before, {}, self.output, report,
                                   RuntimeError("original discovery refusal"), lambda: None, lambda: None)
        self.assertFalse(report["passed"])
        self.assertFalse(report["source_unchanged"])
        self.assertIsNone(report["source_modified"])

    def test_original_failure_survives_source_loaded_and_capture_failures(self):
        captured = {self.root / name: (self.root / name).read_bytes() for name in ("a.txt", "c.txt")}
        (self.root / "a.txt").unlink()
        (self.root / "c.txt").write_bytes(b"changed too")
        original = RuntimeError("original native construction failure")
        report = {"passed": False, "error": str(original)}
        saves = []
        def loaded():
            raise ValueError("independent loaded source refusal")
        try:
            try:
                raise original
            finally:
                candidate.finalize_capture(self.root, self.head, self.before, captured, self.output,
                                           report, original, loaded, lambda: saves.append(deepcopy(report)))
        except RuntimeError as observed:
            self.assertIs(observed, original)
        else:
            self.fail("original failure was suppressed")
        self.assertEqual(report["error"], str(original))
        self.assertFalse(report["passed"])
        self.assertTrue(report["postflight"]["original_error_preserved"])
        self.assertEqual(len(report["postflight"]["captured_inputs"]), 2)
        self.assertTrue(all("error" in row for row in report["postflight"]["captured_inputs"]))
        self.assertTrue(any(row["stage"] == "loaded-source" for row in report["postflight"]["after_errors"]))
        self.assertEqual(len(json.loads((self.output / "SOURCE_AFTER.json").read_bytes())["files"]), 3)
        self.assertEqual(len(saves), 1)

    def test_postflight_difference_prevents_completed_construction_pass(self):
        report = {"construction_completed": True}
        (self.root / "b.txt").write_bytes(b"changed")
        saves = []
        with self.assertRaisesRegex(ValueError, "terminal source/capture"):
            candidate.finalize_capture(self.root, self.head, self.before, {}, self.output, report,
                                       None, lambda: None, lambda: saves.append(deepcopy(report)))
        self.assertFalse(report["passed"])
        self.assertFalse(report["source_unchanged"])
        self.assertTrue(report["source_modified"])
        self.assertEqual(len(saves), 1)
        self.assertFalse(saves[0]["passed"])

    def test_final_save_failure_preserves_original_exception(self):
        report = {"construction_completed": False}
        original = LookupError("original discovery refusal")
        def failed_save():
            raise OSError("evidence volume unavailable")
        with redirect_stderr(io.StringIO()) as stream:
            try:
                try:
                    raise original
                finally:
                    candidate.finalize_capture(self.root, self.head, self.before, {}, self.output, report,
                                               original, lambda: None, failed_save)
            except LookupError as observed:
                self.assertIs(observed, original)
            else:
                self.fail("original failure was suppressed")
        self.assertFalse(report["passed"])
        self.assertTrue(any(row["stage"] == "final-evidence-save" for row in report["postflight"]["after_errors"]))
        self.assertIn("NDU_POSTFLIGHT_SAVE_ERROR", stream.getvalue())

    def test_admission_failure_without_before_is_not_called_unchanged(self):
        report = {"error": "initial admission refused"}
        saves = []
        candidate.finalize_capture(self.root, self.head, None, {}, self.output, report,
                                   ValueError("initial admission refused"), lambda: None,
                                   lambda: saves.append(deepcopy(report)))
        self.assertFalse(report["passed"])
        self.assertFalse(report["source_unchanged"])
        self.assertIsNone(report["source_modified"])
        self.assertFalse(report["postflight"]["source_before_established"])
        self.assertTrue(report["postflight"]["all_original_source_members_attempted"])
        self.assertEqual(len(saves), 1)

    def test_unchanged_complete_postflight_passes_and_rejects_linked_capture(self):
        captured = {self.root / "a.txt": b"a.txt"}
        report = {"construction_completed": True}
        candidate.finalize_capture(self.root, self.head, self.before, captured, self.output, report,
                                   None, lambda: None, lambda: None)
        self.assertTrue(report["passed"])
        self.assertTrue(report["source_unchanged"])
        self.assertTrue(report["postflight"]["captured_inputs_unchanged"])
        self.assertFalse(report["source_modified"])
        original = self.root / "a.txt"
        alias = self.base / "hard-link"
        os.link(original, alias)
        with self.assertRaisesRegex(ValueError, "unaliased"):
            candidate.ordinary_read(original)
        alias.unlink()
        symbolic = self.base / "symbolic-link"
        symbolic.symlink_to(original)
        with self.assertRaisesRegex(ValueError, "symlink"):
            candidate.ordinary_read(symbolic)


if __name__ == "__main__":
    unittest.main()
