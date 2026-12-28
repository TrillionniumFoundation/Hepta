#!/usr/bin/env python3
"""Source/protocol checks; no HIA compilation, classic target or native image."""
from __future__ import annotations
import argparse
import ast
import copy
import importlib.util
import os
from pathlib import Path
import signal
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--compiler-root", type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.compiler_root.resolve(strict=True)
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise ValueError("isolated source checks without bytecode writes required")
sys.path.insert(0, str(ROOT))
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from tools.hia_selfhost_process_owner import run_owned

spec = importlib.util.spec_from_file_location("_hia_word64_behavior_test_driver", HERE / "run_word64_behavior.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
p = driver.admission_module()
a, cases = p.current(), p.sibling("behavior_cases")


def request(kind="word64", group="returns-000"):
    rows, raw = cases.group_document(kind, group)
    return {"schema": p.REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "word64_driver_root": str(p.bridge().word64().HERE),
        "bridge_driver_root": str(p.bridge().HERE), "kind": kind, "group": group,
        "expected_signal": rows[0].expected_signal, "budgets": dict(a.BUDGETS),
        **{key: "1" * 64 for key in p.HASH_FIELDS}, "group_sha256": a.digest(raw)}


class Word64BehaviorSources(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scratch = tempfile.TemporaryDirectory(prefix="hia-word64-behavior-source-")
        observer.bootstrap(Path(cls.scratch.name))
        cls.documents = {kind: cases.document(kind) for kind in cases.KINDS}
        cls.rows = {kind: cases.cases(kind) for kind in cases.KINDS}

    @classmethod
    def tearDownClass(cls):
        cls.scratch.cleanup()

    def test_every_complete_source_is_legal_and_every_function_body_is_partitioned(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import verify_program
        binding = p.bridge().word64().sibling("word64_partition_binding")
        for kind, (raw, core, facts) in self.documents.items():
            with self.subTest(kind=kind):
                checked = verify_program(core).as_dict()
                self.assertEqual(assemble_program(raw).as_dict(), checked)
                workspace_raw, partition_raw = binding.partition(raw, p.namespace(kind), facts["parts"])
                workspace, partition = a.document(workspace_raw), a.document(partition_raw)
                joined = {function["name"]: function for module in workspace["modules"] for function in module["core"]["functions"]}
                self.assertEqual(joined, {function["name"]: function for function in checked["functions"]})
                self.assertEqual(len(workspace["modules"]), 3 if kind == "word64" else 4)
                self.assertFalse(partition["original_function_bodies_changed"])
                self.assertFalse(partition["unreachable_functions_removed"])
                self.assertEqual(facts["source_sha256"], a.digest(raw))
                self.assertEqual(checked["functions"][0]["returns"], ["u32"])
                self.assertEqual([parameter["type"] for parameter in checked["functions"][0]["params"]],
                                 ["readbuf", "mutbuf", "mutbuf"])

    def test_word_source_retains_all_four_direct_operations_and_declares_framing_profile(self):
        from tools.hia_word_memory_cases import foreign_program
        original = foreign_program()
        _raw, core, facts = self.documents["word64"]
        before = [(f["name"], block["id"], op) for f in original["functions"] for block in f["blocks"] for op in block["ops"]
                  if op["op"].startswith(("buffer.load.u64.", "buffer.store.u64."))]
        after = [(f["name"], block["id"], op) for f in core["functions"] for block in f["blocks"] for op in block["ops"]
                 if op["op"].startswith(("buffer.load.u64.", "buffer.store.u64."))]
        self.assertEqual(after, before)
        self.assertEqual(len(after), 4)
        self.assertEqual([f["name"] for f in core["functions"]], ["f0", "get", "put"])
        self.assertEqual(facts["framing_index_additions"], 8)
        self.assertEqual(facts["forwarded_readonly_edges"], 9)
        original_blocks = original["functions"][0]["blocks"]
        blocks = core["functions"][0]["blocks"]
        self.assertEqual([b["id"] for b in blocks], [b["id"] for b in original_blocks])
        for b in blocks:
            self.assertEqual([p["type"] for p in b["params"][:3]], ["readbuf", "mutbuf", "mutbuf"])
            term = b["term"]
            edges = ([term] if term["op"] == "jump" else
                     [term["then"], term["else"]] if term["op"] == "branch" else [])
            for edge in edges:
                self.assertEqual(edge["args"][:3], [p["name"] for p in b["params"][:3]])
        for fn, prior in zip(core["functions"], original["functions"], strict=True):
            self.assertEqual(fn["effects"], prior["effects"])
            self.assertEqual(fn["params"], prior["params"])
            def comparisons(f):
                return [op for b in f["blocks"] for op in b["ops"] if op["op"].startswith("compare.")]
            self.assertEqual(comparisons(fn), comparisons(prior))
        self.assertFalse(facts["checked_add_support_claimed"])
        self.assertFalse(facts["void_callee_support_claimed"])
        self.assertFalse(facts["word_operations_lowered_through_helpers"])
        get = next(f for f in core["functions"] if f["name"] == "get")
        self.assertEqual(sum(op["op"] == "int.add.wrap" for block in get["blocks"] for op in block["ops"]), 8)
        self.assertEqual(next(f for f in core["functions"] if f["name"] == "put")["returns"], ["u64"])

    def test_all_six_original_recursive_bool_sources_and_inputs_remain_exact(self):
        from experiments.hia_compiler_owners_modular import recursive_bool_cases as original
        self.assertEqual(cases.KINDS[1:], original.PROBES)
        for kind in original.PROBES:
            with self.subTest(kind=kind):
                raw, core, facts = self.documents[kind]
                expected_source, expected_core, expected_facts = original.document(kind)
                self.assertEqual((raw, core), (expected_source, expected_core))
                self.assertEqual(facts, {**expected_facts, "parts": 4})
                rows = self.rows[kind]
                self.assertEqual(tuple(row.source for row in rows[:25]), original.normal_inputs(kind))
                self.assertEqual(tuple(row.source for row in rows[25:]), original.trap_inputs(kind))
                self.assertTrue(all(row.expected_signal is None for row in rows[:25]))
                self.assertEqual(rows[-1].expected_signal, signal.SIGSEGV)
                self.assertTrue(all((row.output, row.workspace) == original.initial_regions(kind) for row in rows))
                for row in rows[:25]:
                    self.assertEqual(row.expected, original.oracle(kind, row.source))
                    if kind.endswith("bool"):
                        self.assertIn(row.expected[0], (0, 1))
                        self.assertEqual(int.from_bytes(row.expected[1][:8], "little"), row.expected[0])

    def test_full_fixed_input_inventory_and_grouping_cannot_skip_a_case(self):
        entries = returns = signals = groups = 0
        for kind, rows in self.rows.items():
            self.assertEqual(len(rows), 1027 if kind == "word64" else 26)
            self.assertEqual(len({row.name for row in rows}), len(rows))
            grouped = cases.groups(kind)
            flattened = [row for _name, group in grouped for row in group]
            self.assertEqual(flattened, list(rows))
            self.assertTrue(all(1 <= len(group) <= 128 for _name, group in grouped))
            self.assertTrue(all(len(group) == 1 for _name, group in grouped if group[0].expected_signal is not None))
            for name, group in grouped:
                selected, raw = cases.group_document(kind, name)
                self.assertEqual(selected, group)
                self.assertEqual(a.document(raw)["cases"], [row.wire() for row in group])
            entries += len(rows)
            returns += sum(row.expected is not None for row in rows)
            signals += sum(row.expected_signal is not None for row in rows)
            groups += len(grouped)
        self.assertEqual((entries, returns, signals, groups), (1183, 1109, 74, 88))
        with self.assertRaises(ValueError):
            cases.group_document("word64", "caller-selected")

    def test_every_scalar_bit_is_observed_in_full_output_bytes_in_both_orders(self):
        self.assertTrue({1 << bit for bit in range(64)} <= set(cases.WORD_VALUES))
        self.assertEqual(len(cases.WORD_VALUES), 70)
        rows = {row.name: row for row in self.rows["word64"]}
        for value in cases.WORD_VALUES:
            for tag in range(4):
                row = rows["bits-" + str(value) + "-" + str(tag)]
                status, output, workspace = row.expected
                self.assertEqual(status, 8)
                if tag < 2:
                    expected = value if tag == 0 else int.from_bytes(value.to_bytes(8, "little"), "big")
                    self.assertEqual(int.from_bytes(workspace[:8], "little"), expected)
                    self.assertEqual(output, row.output)
                    self.assertEqual(workspace[8:], row.workspace[8:])
                else:
                    self.assertEqual(output[1:9], value.to_bytes(8, "little" if tag == 2 else "big"))
                    self.assertEqual(output[:1] + output[9:], row.output[:1] + row.output[9:])
                    self.assertEqual(workspace, row.workspace)

    def test_word_boundaries_full_width_offsets_and_returning_refusals(self):
        rows = self.rows["word64"]
        normal = [row for row in rows if row.name.startswith("extent-")]
        self.assertEqual(len(normal), 576)
        for size in cases.WORD_SIZES:
            for tag in range(4):
                self.assertTrue(any(row.name == "extent-" + str(size) + "-" + str(size - 8) + "-" + str(tag) for row in normal))
        bounds = [row for row in rows if row.expected_signal == signal.SIGILL]
        self.assertEqual(len(bounds), 68)
        self.assertTrue({1 << 32, (1 << 32) + 1, 1 << 63, (1 << 64) - 1}
                        <= {struct.unpack_from("<Q", row.source, 1)[0] for row in bounds})
        refusals = [row for row in rows if row.expected is not None and row.expected[0] >= 0xfffffffe]
        self.assertEqual(len(refusals), 103)
        self.assertTrue(all(row.expected[1:] == (row.output, row.workspace) for row in refusals))
        self.assertEqual(sum(row.name.startswith("short-source-") for row in refusals), 68)
        self.assertEqual(sum(row.name.startswith("short-result-") for row in refusals), 32)
        self.assertEqual(sum(row.name.startswith("bad-command-") for row in refusals), 3)
        self.assertIsNone(cases.word_oracle(bytes([2]) + struct.pack("<QQ", (1 << 64) - 1, 7), b"\xa5" * 31, bytes(16)))

    def test_closed_request_refuses_missing_origins_signal_changes_and_resource_expansion(self):
        for kind, group in (("word64", "returns-000"), ("word64", "signal-000"), ("self-bool", "signal-000")):
            value = request(kind, group)
            p.validate_request(value, ROOT)
            for key in value:
                bad = dict(value)
                del bad[key]
                with self.subTest(kind=kind, key=key), self.assertRaises(ValueError):
                    p.validate_request(bad, ROOT)
            for key in p.HASH_FIELDS:
                with self.subTest(hash=key), self.assertRaises(ValueError):
                    p.validate_request({**value, key: "G" * 64}, ROOT)
            for expected_signal in (True, 0, 9, "4"):
                with self.subTest(signal=expected_signal), self.assertRaises(ValueError):
                    p.validate_request({**value, "expected_signal": expected_signal}, ROOT)
            for key, amount in a.BUDGETS.items():
                for replacement in (amount + 1, float(amount)):
                    with self.subTest(budget=key, replacement=replacement), self.assertRaises(ValueError):
                        p.validate_request({**value, "budgets": {**value["budgets"], key: replacement}}, ROOT)
            for key in ("caller_image", "skip_cases", "source_path"):
                with self.subTest(extra=key), self.assertRaises(ValueError):
                    p.validate_request({**value, key: "not-admitted"}, ROOT)

    def test_noncontext_cannot_admit_a_caller_product_or_behavior_report(self):
        for context in (None, object(), SimpleNamespace(root=ROOT, recheck=lambda: None)):
            with self.subTest(context=type(context).__name__), self.assertRaises(ValueError):
                p.prepare_fixture(context, "word64", Path("/missing/source"), Path("/missing/consumer"), "1" * 64,
                    Path("/missing/bridge"), "2" * 64, Path("/missing/object"), "3" * 64, Path("/missing/packer"), "4" * 64)
            with self.subTest(context=type(context).__name__), self.assertRaises(ValueError):
                p.admit_behavior(context, Path("/missing/behavior"), "1" * 64,
                    Path("/missing/object"), "3" * 64, Path("/missing/packer"), "4" * 64)

    def test_closed_driver_inventory_rejects_extra_changed_and_nonordinary_sources(self):
        for change in ("extra.py", "__pycache__/cache.pyc", "empty-directory", "changed", "hardlink"):
            with self.subTest(change=change), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in p.SOURCE_FILES:
                    (folder / name).write_bytes((HERE / name).read_bytes())
                with patch.object(p, "HERE", folder), patch.object(p, "current", return_value=a):
                    _raw, captures = p.snapshot(selection, observer)
                    if change == "changed":
                        (folder / "README.md").write_bytes(b"changed")
                    elif change == "hardlink":
                        (folder / "README.md").unlink()
                        os.link(folder / "behavior_cases.py", folder / "README.md")
                    elif change == "empty-directory":
                        (folder / change).mkdir()
                    else:
                        target = folder / change
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(b"extra")
                    if change != "empty-directory":
                        with self.assertRaises(ValueError):
                            captures[-1].recheck()
                    if change != "changed":
                        with self.assertRaises(ValueError):
                            p.snapshot(selection, observer)

    def test_existing_compiler_allocator_and_original_target_resources_are_reused(self):
        tree = ast.parse((HERE / "run_word64_behavior.py").read_bytes())
        child = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "child")
        limits = {node.args[0].attr: ast.dump(node.args[1], include_attributes=False)
            for node in ast.walk(child) if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name) and node.func.value.id == "resource" and node.func.attr == "setrlimit"}
        expected = {"RLIMIT_CORE": "(0, 0)", "RLIMIT_CPU": "(10, 10)",
                    "RLIMIT_AS": "(256 << 20, 256 << 20)", "RLIMIT_STACK": "(8 << 20, 8 << 20)"}
        self.assertEqual(limits, {key: ast.dump(ast.parse(value, mode="eval").body, include_attributes=False)
                                  for key, value in expected.items()})
        helper = ast.parse((HERE / "owned_behavior.py").read_bytes())
        imports = {node.module: {alias.name for alias in node.names} for node in ast.walk(helper) if isinstance(node, ast.ImportFrom)}
        self.assertTrue({"OwnedRegion", "disjoint", "write_json"}
                        <= imports["experiments.hia_compiler_modules_v5_workspace.owned_native"])
        self.assertIn("NativeHiaJsonImage", imports["hepta.hia_json_preflight_native"])
        self.assertFalse(any(isinstance(node, ast.Name) and node.id == "mmap" for node in ast.walk(helper)))
        self.assertEqual(a.BUDGETS, {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3})
        self.assertLessEqual(cases.MAX_GROUP_CALLS, 192)
        self.assertIn("run_word64_consumer.py", (HERE / "run_word64_behavior.py").read_text())
        self.assertNotIn("_compile_with_owner_factory", (HERE / "run_word64_behavior.py").read_text())

    def test_actual_short_python_receipt_cannot_be_relabelled_as_classic_behavior(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            actual = run_owned([sys.executable, "-I", "-B", "-c", "pass"], cwd=folder,
                env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"},
                stdout_path=folder / "child.stdout.raw", stderr_path=folder / "child.stderr.raw",
                receipt_path=folder / "owner.json", qualification_seconds=20, cleanup_seconds=3)
            self.assertTrue(observer.owner_completed(actual))
            context = SimpleNamespace(root=ROOT, selection=selection, observer=observer)
            with self.assertRaises(ValueError):
                p.bind_group_owner(folder, actual, request(), context)
            with self.assertRaises(ValueError):
                p.bind_group_owner(folder, actual, request("word64", "signal-000"), context)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
