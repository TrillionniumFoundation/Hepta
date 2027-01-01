"""Source/Core/protocol controls for the restored fixed-v95 Store.

Synthetic inputs below only test refusal and harness setup. They never stand
in for the separately required native compiler, Store engine or subprocesses.
"""
from __future__ import annotations

import ast
import json
from pathlib import Path
import subprocess
import sys
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

from tools import build_hia_agent_store as store_builder
from tools import build_hia_agent_batch_commit as batch_builder
from tools import build_hia_agent_store_cost_sequence as cost_builder
from tools import qualify_hia_native_store as qualification
from tools.hia_native_store_contract import (
    DIRECT_TESTS, PLAN, SOURCE_FILES, original_plan, validate_original_sources,
)
from tools.hia_native_adapter_binding import read_adapter_binding

ROOT = Path(__file__).resolve().parents[1]


class NativeStoreSourceTests(unittest.TestCase):
    def test_original_sources_and_reused_helper_bodies_are_complete(self):
        identity = validate_original_sources()
        self.assertEqual(len(identity["originals"]), 46)
        self.assertEqual(sum(len(row["functions"]) for row in identity["reused_helper_bodies"].values()), 17)
        self.assertEqual(len(SOURCE_FILES), len(set(SOURCE_FILES)))
        from tools.hia_selfhost_contract import SOURCE_FILES as closure
        self.assertLessEqual(set(SOURCE_FILES), set(closure))

    def test_current_core_admits_every_original_hia_body(self):
        from hepta.hia_agent_assembly import assemble_program
        identity = validate_original_sources()
        names = [name for name in identity["originals"] if name.endswith(".hepta")]
        self.assertEqual(len(names), 38)
        for name in names:
            with self.subTest(source=name):
                document = assemble_program((ROOT / name).read_bytes()).as_dict()
                self.assertIn(document["schema"], ("hepta.hia.program.v8", "hepta.hia.program.v9"))
                self.assertGreater(len(document["functions"]), 0)

    def test_original_packer_bindings_match_all_required_adapters(self):
        pairs = [
            ("examples/hia_bootstrap/agent_store/packer.hepta", store_builder.ADAPTER, 4),
            *((row[2], row[3], len(row[4])) for row in batch_builder.VARIANTS.values()),
        ]
        self.assertEqual(len(pairs), 4)
        for packer, adapter, calls in pairs:
            with self.subTest(packer=packer):
                identity, size, holes = read_adapter_binding(
                    (ROOT / packer).read_bytes(), (ROOT / adapter).read_bytes(), calls=calls)
                self.assertEqual(len(identity), 32)
                self.assertEqual(len(set(holes)), calls)
                self.assertTrue(all(0 < hole <= size - 4 for hole in holes))

    def test_changed_plan_bytes_are_rejected_without_repinning(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / PLAN
            path.parent.mkdir(parents=True)
            raw = (ROOT / PLAN).read_bytes()
            path.write_bytes(raw)
            self.assertEqual(original_plan(root), original_plan())
            plan = json.loads(raw)
            plan["expected_root_sha256"] = "0" * 64
            path.write_text(json.dumps(plan))
            with self.assertRaisesRegex(ValueError, "plan bytes changed"):
                original_plan(root)

    def test_word_filter_refusals_precede_any_native_entry(self):
        raw, prefix = b"nonexecutable source fixture", b"synthetic frame prefix"
        spec = {"input_prefix_hex": prefix.hex(),
                "raw_sha256": store_builder.digest(raw),
                "frame_sha256": store_builder.digest(prefix + raw),
                "image_sha256": "0" * 64, "image_bytes": 1}
        entry = Mock(side_effect=AssertionError("source refusal reached native execution"))
        image = SimpleNamespace(_entry=entry)
        for key, value in (("raw_sha256", "f" * 64), ("frame_sha256", "f" * 64),
                           ("image_bytes", True), ("image_bytes", 0),
                           ("image_bytes", (1 << 20) + 1)):
            with self.subTest(field=key, value=value):
                changed = {**spec, key: value}
                with self.assertRaises(ValueError):
                    store_builder.apply_filter(image, raw, changed)
        entry.assert_not_called()

    def test_complete_runtime_selection_requires_all_companions_before_suite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            selected = {name: root / name for name in ("engine", "initializer", "batch", "cost")}
            modules = root / "modules"
            modules.mkdir()
            for path in (*selected.values(), *(modules / ("module-" + str(i) + ".bin") for i in range(4))):
                path.write_bytes(b"nonexecutable selection fixture")
            selected["cost"].unlink()
            output = root / "runtime"
            with patch("subprocess.run", side_effect=AssertionError("selection executed a process")):
                with self.assertRaisesRegex(ValueError, "cost_sequence"):
                    qualification.runtime_suite(selected["engine"], modules, selected["initializer"],
                                                selected["batch"], selected["cost"], output)
            self.assertFalse(output.exists())

    def test_suite_keeps_three_original_test_bodies_without_running_them(self):
        from tests.test_hia_agent_store_runtime import NativeStoreArgv
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            files = [root / name for name in ("engine", "initializer", "batch", "cost")]
            for path in files:
                path.write_bytes(b"nonexecutable setup fixture")
            modules = root / "modules"
            modules.mkdir()
            with patch.object(qualification, "artifacts", return_value={"fixture": True}), patch(
                    "subprocess.run", side_effect=AssertionError("suite selection ran native code")):
                suite = qualification.runtime_suite(files[0], modules, *files[1:], root / "runtime")
            cases = list(suite)
            self.assertEqual(len(cases), 3)
            self.assertEqual({case._testMethodName for case in cases}, set(DIRECT_TESTS))
            for case in cases:
                self.assertIs(getattr(type(case), case._testMethodName),
                              getattr(NativeStoreArgv, case._testMethodName))
                self.assertIsNotNone(case.batch)
                self.assertIsNotNone(case.cost_sequence)

    def test_all_build_entrypoints_reject_unqualified_compilers_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold = root / "compiler.fixture", root / "cold.json"
            compiler.write_bytes(b"not executable and never invoked")
            cold.write_text("{}")
            builders = [
                ("engine", store_builder.build, store_builder),
                ("initialize", lambda out, cc, report: batch_builder.build(out, cc, report, kind="initialize"), batch_builder),
                ("batch", batch_builder.build, batch_builder),
                ("cost", cost_builder.build, cost_builder),
                ("qualification", qualification.qualify, qualification),
            ]
            for name, build, module in builders:
                with self.subTest(builder=name):
                    output = root / name
                    with patch("subprocess.run", side_effect=AssertionError("unqualified input executed a child")):
                        with self.assertRaisesRegex(ValueError, "completed matching native cold"):
                            build(output, compiler, cold)
                    self.assertFalse(output.exists())

    def test_reproduction_refuses_optimized_python_before_output(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            compiler, cold, output = root / "compiler.fixture", root / "cold.json", root / "output"
            compiler.write_bytes(b"nonexecutable refusal fixture")
            cold.write_text("{}")
            process = subprocess.run([
                sys.executable, "-I", "-S", "-B", "-O",
                str(ROOT / "tools/rebase_hia_agent_store_plan.py"),
                "--previous-compiler", str(compiler), "--compiler", str(compiler),
                "--cold-report", str(cold), "--output", str(output), "--check",
            ], capture_output=True, timeout=20)
            self.assertNotEqual(process.returncode, 0)
            self.assertIn(b"original assertion checks to remain enabled", process.stderr)
            self.assertFalse(output.exists())


    def test_reused_helper_dump_keeps_recorded_compact_pin_and_original_tree(self):
        from tools import hia_native_store_contract as contract
        path = ROOT / "tools/hia_native_store_build_support.py"
        node = next(item for item in ast.parse(path.read_bytes()).body
                    if isinstance(item, ast.FunctionDef) and item.name == "digest")
        options = {"show_empty": True} if sys.version_info >= (3, 13) else {}
        before = ast.dump(node, include_attributes=True, **options)
        expected = (
            "FunctionDef(name='digest', args=arguments(args=[arg(arg='data')]), "
            "body=[Return(value=Call(func=Attribute(value=Call(func=Name(id='sha256', "
            "ctx=Load()), args=[Name(id='data', ctx=Load())]), attr='hexdigest', "
            "ctx=Load())))])"
        )
        actual = contract._helper_ast_dump(node)
        self.assertEqual(actual, expected)
        self.assertEqual(contract.digest(actual.encode()),
                         "21d8a89596629f71df9d71b206509064d2c15dbd466f68c9f628eeb312d0232b")
        self.assertEqual(ast.dump(node, include_attributes=True, **options), before)
        identity = json.loads((ROOT / contract.IDENTITY).read_bytes())
        self.assertEqual(identity["reused_helper_bodies"][path.relative_to(ROOT).as_posix()]
                         ["functions"]["digest"], contract.digest(actual.encode()))

    def test_changed_reused_helper_ast_refuses_before_plan_without_repinning(self):
        from tools import hia_native_store_contract as contract
        name = "tools/hia_native_store_build_support.py"
        target = ROOT / name
        read_bytes = Path.read_bytes
        original = read_bytes(target)
        body = b"def digest(data):\n    return sha256(data).hexdigest()\n"
        self.assertEqual(original.count(body), 1)
        changes = (
            b"def digest(data):\n    return sha256(data + b'changed').hexdigest()\n",
            b"def digest(data):\n    return sha256(data).digest()\n",
            b"def digest(payload):\n    return sha256(payload).hexdigest()\n",
            b"def digest_changed(data):\n    return sha256(data).hexdigest()\n",
        )
        for replacement in changes:
            with self.subTest(replacement=replacement.decode()):
                altered = original.replace(body, replacement, 1)
                def read_changed(path):
                    return altered if path == target else read_bytes(path)
                with patch.object(Path, "read_bytes", new=read_changed), patch.object(
                        contract, "original_plan",
                        side_effect=AssertionError("changed helper reached plan admission")) as plan:
                    with self.assertRaisesRegex(
                            ValueError,
                            "^original Store build helper body changed: "
                            "tools/hia_native_store_build_support[.]py:digest$"):
                        contract.validate_original_sources(ROOT)
                    plan.assert_not_called()
        self.assertEqual(read_bytes(target), original)


if __name__ == "__main__":
    unittest.main()
