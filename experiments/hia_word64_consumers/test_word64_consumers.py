#!/usr/bin/env python3
"""Complete-source, real HIA-emitter and new selection controls; no native PASS.

Emission controls execute the verified complete HIA owner's real helper through
the reference VM and compare actual bytes to an independent instruction oracle.
Native self-hosting and consumer behavior remain separate acceptance gates.
"""
from __future__ import annotations
import argparse
import copy
import importlib.util
import os
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--compiler-root", type=Path, required=True)
ARGS = parser.parse_args()
ROOT = ARGS.compiler_root.resolve(strict=True)
if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
    raise ValueError("isolated source tests without bytecode writes required")
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("_word64_source_test_driver", HERE / "run_word64_consumer.py")
driver = importlib.util.module_from_spec(spec)
spec.loader.exec_module(driver)
w = driver.admission_module()
a = w.current()
from experiments.hia_compiler_modules_v5_workspace import owner_selection as selection
from experiments.hia_compiler_modules_v5_workspace import compile_workspace as observer
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_program_runtime import _Machine, _Owner, _View


def request():
    return {"schema": w.REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "entry": "f0", "namespace": "full_source", "parts": 4,
        "budgets": dict(a.BUDGETS), **{key: "1" * 64 for key in w.binding_fields()}}


class Word64Sources(unittest.TestCase):
    def test_word64_pipeline_legacy_entry_keeps_original_pinned_owners(self):
        import ast
        from hepta import hia_word64_workspace_pipeline as shared
        from experiments.hia_compiler_modules_v5_workspace.owned_native import OwnedFlatCompiler
        legacy = w.sibling("word64_pipeline")
        self.assertEqual(Path(shared.__file__).resolve(), ROOT / "hepta/hia_word64_workspace_pipeline.py")
        self.assertEqual(Path(legacy.__file__).resolve(), HERE / "word64_pipeline.py")
        for name in ('json', 'Path', 'struct', 'time', '_render_assembly_document', 'ERRORS', 'arena_sizes', 'MAX_NODES', 'MAX_DEPTH', 'HIAProgramRejected', 'capture_workspace', 'bind_graph_result', 'digest', 'wire', 'WorkspaceRejected', 'LIMIT', 'LINK_LIMIT', 'LINK_WORKSPACE', 'TYPES', 'EFFECTS', 'CompilationRefused', 'save', 'expected_packet', '_compile_with_owner_factory',):
            with self.subTest(name=name):
                self.assertIs(getattr(legacy, name), getattr(shared, name))
        self.assertIs(legacy.OwnedFlatCompiler, OwnedFlatCompiler)
        self.assertNotIn("OwnedFlatCompiler", vars(shared))
        self.assertNotIn("compile_in_owner", vars(shared))
        original = ast.parse((ROOT / "experiments/hia_compiler_owners_modular/bool_pipeline.py").read_text())
        actual = ast.parse((HERE / "word64_pipeline.py").read_text())
        old_entry = next(n for n in original.body if isinstance(n, ast.FunctionDef) and n.name == "compile_in_owner")
        new_entry = next(n for n in actual.body if isinstance(n, ast.FunctionDef) and n.name == "compile_in_owner")
        self.assertEqual(ast.dump(old_entry), ast.dump(new_entry))
        for name in ("CompilationRefused", "save", "expected_packet", "_compile_with_owner_factory"):
            self.assertEqual(getattr(shared, name).__module__, "hepta.hia_word64_workspace_pipeline")

    def test_original_generator_binds_package_pipeline_and_legacy_outputs(self):
        generator = w.sibling("generate_word64_workspace")
        raw = (ROOT / generator.PACKAGE_PIPELINE_PATH).read_bytes()
        self.assertEqual(generator.package_pipeline_source(), raw)
        values = generator.documents()
        self.assertEqual(values["word64_pipeline.py"], (HERE / "word64_pipeline.py").read_bytes())
        metadata = a.document(values["word64_workspace_sources.json"])
        self.assertEqual(metadata["derived_sources"]["word64_pipeline.py"], {
            "bytes": len(values["word64_pipeline.py"]), "sha256": a.digest(values["word64_pipeline.py"])})
        self.assertEqual(metadata["native_calls"], 0)
        self.assertIs(metadata["default_profile_changed"], False)
        self.assertIs(metadata["original_capacities_and_owner_budgets_changed"], False)

    def _assert_shared_pipeline_contract(self, original, shared):
        import ast
        def executable(node):
            node = copy.deepcopy(node)
            if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and type(node.body[0].value.value) is str:
                node.body.pop(0)
            return ast.dump(node)
        for name in ("CompilationRefused", "save", "expected_packet", "_compile_with_owner_factory"):
            old_nodes = [n for n in original.body
                         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name]
            new_nodes = [n for n in shared.body
                         if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == name]
            self.assertEqual(len(old_nodes), 1, name)
            self.assertEqual(len(new_nodes), 1, name)
            old, new = old_nodes[0], new_nodes[0]
            if name == "_compile_with_owner_factory":
                # Extend only the copied original expectation. Never delete or
                # normalize a guard, argument or call from the shared function.
                old = copy.deepcopy(old)
                self.assertIsInstance(old, ast.FunctionDef)
                self.assertEqual(old.args.kwonlyargs, [])
                self.assertEqual(old.args.kw_defaults, [])
                self.assertIsNone(old.args.kwarg)
                old.args.kwonlyargs.append(ast.arg(arg="expected_canonical_core"))
                old.args.kw_defaults.append(ast.Constant(value=None))
                anchor = ast.parse('save(folder / "workspace-binding.json", plan.binding_json)').body[0]
                positions = [index for index, node in enumerate(old.body)
                             if ast.dump(node) == ast.dump(anchor)]
                self.assertEqual(len(positions), 1, "unique original workspace-binding save required")
                binding_guard = ast.parse(
                    "if expected_canonical_core is not None:\n"
                    "    if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n"
                    '        raise CompilationRefused("issued_core_binding", "fresh graph Core differs from the issued exact Core")\n'
                ).body
                old.body[positions[0] + 1:positions[0] + 1] = binding_guard
            self.assertEqual(executable(old), executable(new), name)
        self.assertEqual([ast.dump(n) for n in shared.body if isinstance(n, ast.Assign)],
                         [ast.dump(n) for n in original.body if isinstance(n, ast.Assign)])
        for node in ast.walk(shared):
            if isinstance(node, ast.ImportFrom):
                self.assertFalse((node.module or "").startswith(("experiments", "tools", "tests")))
            elif isinstance(node, ast.Import):
                self.assertTrue(all(not alias.name.startswith(("experiments", "tools", "tests")) for alias in node.names))

    def test_shared_pipeline_retains_original_guards_calls_and_framing_limits(self):
        import ast
        original = ast.parse((ROOT / "experiments/hia_compiler_owners_modular/bool_pipeline.py").read_text())
        shared = ast.parse((ROOT / "hepta/hia_word64_workspace_pipeline.py").read_text())
        self._assert_shared_pipeline_contract(original, shared)

    def test_shared_pipeline_binding_and_legacy_guards_reject_mutation(self):
        import ast
        original = ast.parse((ROOT / "experiments/hia_compiler_owners_modular/bool_pipeline.py").read_text())
        source = (ROOT / "hepta/hia_word64_workspace_pipeline.py").read_text()
        shared = ast.parse(source)
        original_dump, shared_dump = ast.dump(original), ast.dump(shared)
        self._assert_shared_pipeline_contract(original, shared)
        self.assertEqual(ast.dump(original), original_dump)
        self.assertEqual(ast.dump(shared), shared_dump)
        marker = "\ndef _compile_with_owner_factory("
        self.assertEqual(source.count(marker), 1)
        start = source.index(marker)
        prefix, compilation = source[:start], source[start:]

        def replaced(before, after):
            self.assertEqual(compilation.count(before), 1, before)
            self.assertNotEqual(before, after)
            return prefix + compilation.replace(before, after, 1)

        mutations = {
            "missing-issued-binding": replaced(
                "    if expected_canonical_core is not None:\n        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n            raise CompilationRefused(\"issued_core_binding\", \"fresh graph Core differs from the issued exact Core\")\n",
                ""),
            "false-issued-binding": replaced(
                "    if expected_canonical_core is not None:\n",
                "    if False:\n"),
            "truthy-instead-of-explicit-None": replaced(
                "    if expected_canonical_core is not None:\n",
                "    if expected_canonical_core:\n"),
            "accept-bytearray-instead-of-bytes": replaced(
                "type(expected_canonical_core) is not bytes",
                "type(expected_canonical_core) is not bytearray"),
            "accept-bytes-subclasses": replaced(
                "type(expected_canonical_core) is not bytes",
                "not isinstance(expected_canonical_core, bytes)"),
            "compare-only-Core-length": replaced(
                "plan.canonical_core != expected_canonical_core",
                "len(plan.canonical_core) != len(expected_canonical_core)"),
            "reverse-Core-comparison": replaced(
                "plan.canonical_core != expected_canonical_core",
                "plan.canonical_core == expected_canonical_core"),
            "weaken-type-or-Core-to-and": replaced(
                "type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core",
                "type(expected_canonical_core) is not bytes and plan.canonical_core != expected_canonical_core"),
            "change-issued-refusal-phase": replaced(
                "CompilationRefused(\"issued_core_binding\", \"fresh graph Core differs from the issued exact Core\")",
                "CompilationRefused(\"whole_core\", \"fresh graph Core differs from the issued exact Core\")"),
            "change-default-to-bytes": replaced(
                "expected_canonical_core=None",
                "expected_canonical_core=b''"),
            "change-default-to-bool": replaced(
                "expected_canonical_core=None",
                "expected_canonical_core=False"),
            "allow-positional-binding": replaced(
                "owner_factory, *, expected_canonical_core=None",
                "owner_factory, expected_canonical_core=None"),
            "extra-escape-branch": replaced(
                "    if expected_canonical_core is not None:\n        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n            raise CompilationRefused(\"issued_core_binding\", \"fresh graph Core differs from the issued exact Core\")\n",
                "    if expected_canonical_core is not None:\n        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n            raise CompilationRefused(\"issued_core_binding\", \"fresh graph Core differs from the issued exact Core\")\n    else:\n        return {}\n"),
            "extra-escape-argument": replaced(
                "expected_canonical_core=None):",
                "expected_canonical_core=None, escape=False):"),
            "remove-selected-owner-guard": replaced(
                "    if set(native) != {\"graph\", \"frontend\", \"object\", \"linker\"}:\n        raise ValueError(\"four distinct selected owners required\")\n",
                ""),
            "allow-incomplete-owner-set": replaced(
                "if set(native) != {\"graph\", \"frontend\", \"object\", \"linker\"}:",
                "if not set(native) <= {\"graph\", \"frontend\", \"object\", \"linker\"}:"),
            "remove-graph-error-guard": replaced(
                "    if status in ERRORS:\n        raise CompilationRefused(\"native_graph\", ERRORS[status], status)\n",
                ""),
            "remove-graph-extent-guard": replaced(
                "    if status != result_size:\n        raise RuntimeError(\"native graph returned a different full-width extent\")\n",
                ""),
            "reverse-graph-extent-guard": replaced(
                "    if status != result_size:\n",
                "    if status == result_size:\n"),
            "remove-frontend-capacity-guard": replaced(
                "        if not 64 <= status <= LIMIT:\n            raise RuntimeError(\"native frontend returned a different full-width frame extent\")\n",
                ""),
            "remove-object-tail-and-capacity-guard": replaced(
                "        if not 64 <= status <= LIMIT or out[status:] != b\"\\xa5\" * (LIMIT - status):\n            raise RuntimeError(\"object result extent or untouched output tail differs\")\n",
                ""),
            "remove-linker-input-capacity-guard": replaced(
                "    if len(frame) > LINK_LIMIT:\n        raise CompilationRefused(\"linker_input\", \"original 8 MiB link input capacity exceeded\")\n",
                ""),
            "bypass-whole-Core-admission": replaced(
                "        plan = bind_graph_result(captured, graph_result)\n",
                "        plan = captured\n"),
        }
        # Moving the binding after module object production must fail even
        # when its exact condition and refusal body are otherwise unchanged.
        binding_guard = "    if expected_canonical_core is not None:\n        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n            raise CompilationRefused(\"issued_core_binding\", \"fresh graph Core differs from the issued exact Core\")\n"
        late = replaced(binding_guard, "")
        after_objects = "    objects = tuple(objects)\n"
        self.assertEqual(late.count(after_objects), 1)
        mutations["issued-binding-after-native-module-compilation"] = late.replace(
            after_objects, after_objects + binding_guard, 1)
        limit = "LIMIT = 1 << 20\n"
        self.assertEqual(source.count(limit), 1)
        mutations["changed-original-framing-limit"] = source.replace(limit, "LIMIT = 2 << 20\n", 1)
        mutations["forbidden-owner-import"] = source + "\nimport tools\n"
        for label, invalid in mutations.items():
            with self.subTest(case=label):
                # A syntax error is not accepted as the contract rejection.
                invalid_tree = ast.parse(invalid)
                invalid_dump = ast.dump(invalid_tree)
                with self.assertRaises(AssertionError):
                    self._assert_shared_pipeline_contract(original, invalid_tree)
                self.assertEqual(ast.dump(original), original_dump)
                self.assertEqual(ast.dump(invalid_tree), invalid_dump)

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix="hia-word64-authoring-")
        cls.previous = {key: os.environ.get(key) for key in ("HIA_COMPILER_MODULE_V4_OUTPUT", "HIA_COMPILER_MODULE_V5_OUTPUT")}
        for key in cls.previous:
            os.environ[key] = cls.temp.name
        cls.generator = w.sibling("generate_word64_object")
        cls.raw, cls.core, cls.metadata = cls.generator.document()
        cls.checked = verify_program(cls.core)

    @classmethod
    def tearDownClass(cls):
        for key, value in cls.previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        cls.temp.cleanup()

    def test_complete_owner_reproduces_and_retains_original_functions(self):
        self.assertEqual(self.raw, (HERE / w.SOURCE_NAME).read_bytes())
        self.assertEqual(self.metadata, a.document((HERE / w.METADATA_NAME).read_bytes()))
        old = assemble_program((ROOT / "experiments/hia_compiler_owners_modular/object_recursive_bool_ops.hepta").read_bytes()).as_dict()
        old_functions = {fn["name"]: fn for fn in old["functions"]}
        new_functions = {fn["name"]: fn for fn in self.core["functions"]}
        self.assertEqual(set(new_functions) - set(old_functions), {"f88"})
        self.assertEqual({name for name in old_functions if old_functions[name] != new_functions[name]},
                         set(self.metadata["changed_functions"].values()))
        self.assertEqual(self.metadata["counts"]["functions"], 89)
        for key, bound in self.metadata["limits"].items():
            self.assertLessEqual(self.metadata["counts"][key], bound)
        self.assertEqual(assemble_program(self.raw).as_dict(), self.core)

    def test_workspace_derivation_retains_all_original_non_schema_checks(self):
        generated = w.sibling("generate_word64_workspace").documents()
        for name, raw in generated.items():
            self.assertEqual(raw, (HERE / name).read_bytes(), name)
        protocol = w.sibling("word64_workspace_protocol")
        from experiments.hia_compiler_owners_modular import bool_workspace_protocol as original
        for key in ("MAX_WORKSPACE_BYTES", "MAX_MODULES", "MAX_FUNCTION_RECORDS", "MAX_IMPORTS", "MAX_EXPORTS",
                    "MAX_BLOCKS", "MAX_OPERATIONS", "MAX_FUNCTION_BLOCKS", "MAX_PARAMETERS", "MAX_FUNCTION_SSA"):
            self.assertEqual(getattr(protocol, key), getattr(original, key), key)
        self.assertEqual(protocol.TYPES, original.TYPES)
        self.assertEqual(protocol.EFFECTS, original.EFFECTS)

    def test_word64_protocol_legacy_path_exports_the_same_package_objects(self):
        from hepta import hia_word64_workspace_protocol as shared
        legacy = w.sibling("word64_workspace_protocol")
        self.assertEqual(Path(shared.__file__).resolve(), ROOT / "hepta/hia_word64_workspace_protocol.py")
        self.assertEqual(Path(legacy.__file__).resolve(), HERE / "word64_workspace_protocol.py")
        names = (
            'deepcopy', 'dataclass', 'sha256', 'json',
            're', 'struct', 'encode_workspace', 'RESULT',
            'NONE', 'verify_program', 'PROFILE', 'INPUT_SCHEMA',
            'CORE_SCHEMAS', 'MAX_WORKSPACE_BYTES', 'MAX_MODULES', 'MAX_FUNCTION_RECORDS',
            'MAX_IMPORTS', 'MAX_EXPORTS', 'MAX_BLOCKS', 'MAX_OPERATIONS',
            'MAX_FUNCTION_BLOCKS', 'MAX_PARAMETERS', 'MAX_FUNCTION_SSA', 'TYPES',
            'EFFECTS', 'IDENT', 'PUBLIC_IDENT', 'WorkspaceRejected',
            'require', 'wire', 'digest', 'name',
            'parameters', 'function_budget', 'WorkspaceCapture', 'ModuleInput',
            'WorkspacePlan', 'capture_workspace', 'bind_graph_result',
        )
        for name in names:
            with self.subTest(name=name):
                self.assertIs(getattr(legacy, name), getattr(shared, name))
        for name in ("WorkspaceRejected", "WorkspaceCapture", "ModuleInput", "WorkspacePlan",
                     "capture_workspace", "bind_graph_result"):
            self.assertEqual(getattr(shared, name).__module__, "hepta.hia_word64_workspace_protocol")

    def test_original_generator_binds_the_shared_package_protocol(self):
        generator = w.sibling("generate_word64_workspace")
        raw = (ROOT / generator.PACKAGE_PROTOCOL_PATH).read_bytes()
        self.assertEqual(generator.package_protocol_source(), raw)
        metadata = a.document(generator.documents()["word64_workspace_sources.json"])
        self.assertEqual(metadata["package_protocol"], {
            "path": "hepta/hia_word64_workspace_protocol.py",
            "bytes": len(raw), "sha256": a.digest(raw)})
        self.assertEqual(metadata["native_calls"], 0)
        self.assertIs(metadata["default_profile_changed"], False)
        self.assertIs(metadata["original_capacities_and_owner_budgets_changed"], False)

    def test_shared_protocol_has_no_experiment_owner_or_native_dispatch(self):
        import ast
        raw = (ROOT / "hepta/hia_word64_workspace_protocol.py").read_text()
        tree = ast.parse(raw)
        self.assertEqual({node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)}, {
            "__future__", "copy", "dataclasses", "hashlib",
            "hepta.hia_core_module_graph_native", "hepta.hia_program"})
        self.assertEqual({alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                          for alias in node.names}, {"json", "re", "struct"})
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
                self.assertNotIn(node.func.attr, {
                    "Popen", "exec_module", "load_library", "invoke", "emit_module", "link"})
        binding = next(node for node in tree.body
                       if isinstance(node, ast.FunctionDef) and node.name == "bind_graph_result")
        calls = [node for node in ast.walk(binding) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name)]
        core = [node.lineno for node in calls if node.func.id == "verify_program"]
        module = [node.lineno for node in calls if node.func.id == "ModuleInput"]
        self.assertEqual(len(core), 1)
        self.assertTrue(module and max(core) < min(module))

    def emitted(self, operation, version=9, phase=2):
        output = _Owner(1, bytearray(b"\xa5" * 256))
        workspace = _Owner(2, bytearray(1 << 20))
        struct.pack_into("<Q", workspace.data, 48, phase)
        struct.pack_into("<Q", workspace.data, self.generator.SCHEMA_STATE, version)
        machine = _Machine(self.checked, 100000, 2 << 20, None, 64)
        result = machine.invoke(machine.functions["f88"], [_View(output, True), _View(workspace, True), operation, 0, 1, 2])
        self.assertEqual(result, [0])
        return bytes(output.data), struct.unpack_from("<Q", workspace.data, 56)[0], struct.unpack_from("<Q", workspace.data, 40)[0]

    def test_verified_HIA_emits_full_bounds_before_each_single_word_access(self):
        start = bytes.fromhex("48 8b 8d d0 ff ff ff 48 8b 95 e8 ff ff ff")
        bounds = bytes.fromhex("48 39 d1 76 02 0f 0b 48 29 ca 48 83 fa 08 73 02 0f 0b")
        address = bytes.fromhex("48 8b 85 e0 ff ff ff 48 01 c8")
        values = {
            398: bytes.fromhex("48 8b 00"),
            399: bytes.fromhex("48 8b 00 48 0f c8"),
            400: bytes.fromhex("48 8b 95 c0 ff ff ff 48 89 10"),
            401: bytes.fromhex("48 8b 95 c0 ff ff ff 48 0f ca 48 89 10"),
        }
        for operation, memory in values.items():
            with self.subTest(operation=operation):
                expected = start + bounds + address + memory
                actual, length, error = self.emitted(operation)
                self.assertEqual(error, 0)
                self.assertEqual(length, len(expected))
                self.assertEqual(actual, expected + b"\xa5" * (256 - len(expected)))

    def test_v8_refuses_words_before_any_output_or_length_change(self):
        for operation in (398, 399, 400, 401):
            with self.subTest(operation=operation):
                actual, length, error = self.emitted(operation, version=8)
                self.assertEqual((error, length, actual), (68, 0, b"\xa5" * 256))

    def test_sizing_phase_does_not_write_instruction_bytes(self):
        for operation in (398, 399, 400, 401):
            emitted, emitted_length, error = self.emitted(operation)
            sized, sized_length, size_error = self.emitted(operation, phase=1)
            self.assertEqual((sized_length, size_error), (emitted_length, error))
            self.assertEqual(sized, b"\xa5" * 256)
            self.assertNotEqual(emitted, sized)

    def test_current_v8_complete_partition_is_byte_identical(self):
        raw = (ROOT / "examples/hia_bootstrap/agent_response_schema.hepta").read_bytes()
        from experiments.hia_compiler_owners_modular.run_bool_consumer import partition as original
        self.assertEqual(w.sibling("word64_partition_binding").partition(raw, "response", 4), original(raw, "response", 4))

    def test_all_64_current_roles_preserve_each_complete_function_and_word_op(self):
        from tools.hia_mcp_author_closure import ROLE_PATHS
        from collections import Counter
        self.assertEqual((len(ROLE_PATHS), len(set(ROLE_PATHS.values()))), (64, 62))
        binding = w.sibling("word64_partition_binding")
        schemas, words, total_functions = Counter(), Counter(), 0
        for index, relative in enumerate(sorted(set(ROLE_PATHS.values()))):
            with self.subTest(source=relative):
                raw = (ROOT / relative).read_bytes()
                complete = assemble_program(raw).as_dict()
                workspace_raw, facts_raw = binding.partition(raw, "role" + str(index), 4)
                workspace, facts = a.document(workspace_raw), a.document(facts_raw)
                binding.bind_partition(workspace_raw, facts_raw, "role" + str(index), 4)
                before = {fn["name"]: observer.canonical(fn) for fn in complete["functions"]}
                after = {fn["name"]: observer.canonical(fn) for module in workspace["modules"]
                         for fn in module["core"]["functions"]}
                self.assertEqual(after, before)
                self.assertTrue(all(module["core"]["schema"] == complete["schema"] for module in workspace["modules"]))
                self.assertIs(facts["original_function_bodies_changed"], False)
                self.assertIs(facts["unreachable_functions_removed"], False)
                schemas[complete["schema"]] += 1
                total_functions += len(before)
                words.update(op["op"] for fn in complete["functions"] for block in fn["blocks"]
                             for op in block["ops"] if ".u64." in op["op"])
        self.assertEqual(schemas["hepta.hia.program.v9"], 57)
        # The explicit assembly-v2 import enum adds three stored table words
        # in mcp_input_diagnostic/f34. Every complete body is still compared
        # above; keep the exact reviewed aggregate rather than a lower bound.
        self.assertEqual(words, {"buffer.load.u64.le": 48, "buffer.store.u64.le": 1459})
        self.assertGreater(total_functions, 1000)

    def test_v8_profile_still_refuses_real_v9_complete_source(self):
        from experiments.hia_compiler_owners_modular.run_bool_consumer import partition as original
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        with self.assertRaises(ValueError):
            original(raw, "diagnostic", 4)
        workspace, facts = w.sibling("word64_partition_binding").partition(raw, "diagnostic", 4)
        # Regenerated catalog tables f32/f33/f34 contain 898/873/575 ops
        # (previously 899/870/564): the assembly-v2 enum changes the total
        # by thirteen while the original four-module partition stays exact.
        self.assertEqual(a.document(facts)["counts"]["ops"], 8312)
        self.assertEqual(len(a.document(workspace)["modules"]), 4)

    def test_mixed_schema_partition_is_rejected(self):
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        workspace, _facts = w.sibling("word64_partition_binding").partition(raw, "diagnostic", 4)
        value = a.document(workspace)
        value["modules"][0]["core"]["schema"] = "hepta.hia.program.v8"
        protocol = w.sibling("word64_workspace_protocol")
        with self.assertRaises(ValueError):
            protocol.capture_workspace(protocol.wire(value), entry="f0")

    def test_real_v9_borrow_type_effect_and_version_refusals_remain(self):
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        original = assemble_program(raw).as_dict()
        for kind in ("version", "offset", "loan", "effect", "attrs"):
            value = copy.deepcopy(original)
            fn = next(fn for fn in value["functions"] if any(op["op"] == "buffer.store.u64.le"
                for block in fn["blocks"] for op in block["ops"]))
            op = next(op for block in fn["blocks"] for op in block["ops"] if op["op"] == "buffer.store.u64.le")
            if kind == "version":
                value["schema"] = "hepta.hia.program.v8"
            elif kind == "offset":
                op["args"][1] = op["args"][2]
            elif kind == "loan":
                op["args"][0] = op["args"][2]
            elif kind == "effect":
                fn["effects"].remove("write")
            else:
                op["attrs"] = {"unchecked": True}
            with self.subTest(kind=kind), self.assertRaises(HIAProgramRejected):
                verify_program(value)


class Word64Bindings(unittest.TestCase):
    def test_closed_request_and_all_new_digest_bindings(self):
        value = request()
        w.validate_request(value, ROOT)
        for key in value:
            invalid = dict(value)
            del invalid[key]
            with self.subTest(missing=key), self.assertRaises(ValueError):
                w.validate_request(invalid, ROOT)
        for key in w.binding_fields():
            for replacement in (None, True, "A" * 64, "0" * 63, "z" * 64):
                with self.subTest(key=key, replacement=replacement), self.assertRaises(ValueError):
                    w.validate_request({**value, key: replacement}, ROOT)
        with self.assertRaises(ValueError):
            w.validate_request({**value, "ambient_owner": "arbitrary.elf"}, ROOT)

    def test_original_budgets_uniform_inputs_and_paths_remain_strict(self):
        value = request()
        for key, replacement in (("parts", True), ("parts", 1), ("parts", 65), ("entry", "f1"),
                ("namespace", "../source"), ("source_root", str(HERE)), ("driver_root", str(ROOT)),
                ("current_driver_root", str(HERE)), ("budgets", {**a.BUDGETS, "CPU_seconds": 11})):
            with self.subTest(key=key), self.assertRaises(ValueError):
                w.validate_request({**value, key: replacement}, ROOT)

    def test_child_binding_cannot_hide_missing_calls_or_execute_target(self):
        wanted = request()
        raw = observer.canonical(wanted)
        observed = {"schema": w.CHILD_SCHEMA, "status": w.STATUS, "error": None,
            "request_sha256": a.digest(raw), **{key: wanted[key] for key in w.binding_fields()},
            "retained_inputs_unchanged": True, "target_image_loaded": False, "target_image_executed": False,
            "completed_native_calls": 10, "observations": [{}] * 10}
        w.validate_child(observed, wanted, raw)
        for key, replacement in (("completed_native_calls", True), ("completed_native_calls", 8),
                ("target_image_loaded", True), ("target_image_executed", True), ("status", "HOLD"),
                ("object_report_sha256", "9" * 64), ("current_g3_selection_sha256", "9" * 64)):
            with self.subTest(key=key), self.assertRaises(ValueError):
                w.validate_child({**observed, key: replacement}, wanted, raw)

    def test_noncontext_cannot_authorize_a_caller_selected_object(self):
        with self.assertRaises(ValueError):
            w.prepare(object(), Path("/unused"), "1" * 64)

    def test_closed_word64_inventory_includes_complete_HIA_and_rejects_shadows(self):
        actual, kept = w.snapshot(selection, observer)
        self.assertEqual(set(a.document(actual)["files"]), set(w.SOURCE_FILES))
        self.assertIn(w.SOURCE_NAME, a.document(actual)["files"])
        for capture in kept:
            capture.recheck()
        for extra in ("ambient.py", "word64_sources/extra.hepta", "__pycache__/cached.pyc"):
            with self.subTest(extra=extra), tempfile.TemporaryDirectory() as tmp:
                folder = Path(tmp)
                for name in w.SOURCE_FILES:
                    path = folder / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes((HERE / name).read_bytes())
                with patch.object(w, "HERE", folder), patch.object(w, "current", lambda: a):
                    _before, captures = w.snapshot(selection, observer)
                    path = folder / extra
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(b"unadmitted")
                    with self.assertRaises(ValueError):
                        w.snapshot(selection, observer)
                    with self.assertRaises(ValueError):
                        captures[-1].recheck()


class PackageTransportSources(unittest.TestCase):
    def test_package_output_mapping_is_shared_by_metadata_check_and_receipt(self):
        from hashlib import sha256
        import json
        generator = w.sibling("generate_word64_workspace")
        packages = generator.package_outputs()
        self.assertEqual(packages[generator.PACKAGE_TRANSPORT_PATH],
                         generator.package_transport_source())
        self.assertEqual(packages[generator.PACKAGE_PROTOCOL_PATH],
                         generator.package_protocol_source())
        self.assertEqual(packages[generator.PACKAGE_PIPELINE_PATH],
                         generator.package_pipeline_source())
        documents = generator._documents(packages)
        self.assertEqual(documents, generator.documents())
        metadata = a.document(documents["word64_workspace_sources.json"])
        originals = {**{generator.BASE + name: value
                         for name, value in generator.BASELINES.items()},
                     **generator.TRANSPORT_BASELINES}
        self.assertEqual(metadata["original_sources_sha256"], originals)
        for name, expected in originals.items():
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), expected, name)
        self.assertEqual(metadata["package_outputs"], {
            name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            for name, raw in packages.items()})
        self.assertEqual(metadata["package_protocol"], {
            "path": generator.PACKAGE_PROTOCOL_PATH,
            **metadata["package_outputs"][generator.PACKAGE_PROTOCOL_PATH]})
        self.assertEqual(set(metadata["derived_sources"]),
                         set(documents) - {"word64_workspace_sources.json"})
        for name, raw in packages.items():
            self.assertEqual(raw, (ROOT / name).read_bytes(), name)
            self.assertNotIn(name, documents)
        with patch.object(generator, "package_outputs", return_value=packages) as source_map, \
                patch.object(generator, "_documents", wraps=generator._documents) as here_map, \
                patch.object(sys, "argv", [generator.__file__, "--check"]), \
                patch("builtins.print") as printed:
            generator.main()
        source_map.assert_called_once_with()
        here_map.assert_called_once_with(packages)
        self.assertIs(here_map.call_args.args[0], packages)
        printed.assert_called_once()
        receipt = json.loads(printed.call_args.args[0])
        self.assertEqual(receipt["status"], "WORD64_WORKSPACE_SOURCE_CHECKED")
        self.assertEqual(receipt["files"], {
            **{name: sha256(raw).hexdigest() for name, raw in documents.items()},
            **{name: sha256(raw).hexdigest() for name, raw in packages.items()}})

    def test_package_transport_regenerates_exact_original_functions_and_package_output(self):
        import ast
        generator = w.sibling("generate_word64_workspace")
        raw = generator.package_transport_source()
        self.assertEqual(raw, (ROOT / generator.PACKAGE_TRANSPORT_PATH).read_bytes())
        source = raw.decode("utf-8")
        tree = ast.parse(source)
        original_source = (ROOT / "experiments/hia_compiler_modules_v5/native_transport_v5.py").read_text()
        original = ast.parse(original_source)
        names = ("digest", "packet_assembly", "public_entry_symbol", "_object_entry", "unpack_linked")
        functions = [node for node in tree.body if isinstance(node, ast.FunctionDef)]
        self.assertEqual(tuple(node.name for node in functions), names)
        for node in functions:
            before = [item for item in original.body
                      if isinstance(item, ast.FunctionDef) and item.name == node.name]
            self.assertEqual(len(before), 1)
            self.assertEqual(ast.get_source_segment(source, node),
                             ast.get_source_segment(original_source, before[0]), node.name)
            self.assertEqual(ast.dump(node, include_attributes=False),
                             ast.dump(before[0], include_attributes=False), node.name)
        constants = {node.targets[0].id: ast.literal_eval(node.value) for node in tree.body
                     if isinstance(node, ast.Assign)}
        self.assertEqual(constants, {
            "MAGIC": 3837999600220850504, "ELF_FLAGS": 893600584,
            "PUBLIC_PREFIX": b".hia_compiler_v5_r6m7m7_r3_e0e_p",
            "LINK_MAGIC": 3832647177616836936, "ABI_MAGIC": 3839673005378718024,
            "LIMIT": 1048576, "LINK_LIMIT": 8388608, "LINK_WORKSPACE": 16777216,
            "ABI_BYTES": 256, "BASE_ADDRESS": 4194304,
            "PROFILE": "hia.classic-compiler-slots.v5-linux-x86_64",
            "MEMORY_AUTHORITY": "owned-disjoint-readbuf-two-exclusive-mutbuf.v1"})
        self.assertEqual({node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)},
                         {"__future__", "hashlib"})
        self.assertEqual({alias.name for node in ast.walk(tree) if isinstance(node, ast.Import)
                          for alias in node.names}, {"re", "struct"})
        self.assertTrue(all(isinstance(node, (ast.Expr, ast.ImportFrom, ast.Import,
                                             ast.Assign, ast.FunctionDef)) for node in tree.body))
        documents = generator.documents()
        self.assertEqual(set(documents), {
            "word64_workspace_protocol.py", "word64_pipeline.py", "word64_consumer_partition.py",
            "word64_products.py", "word64_partition_binding.py", "word64_workspace_sources.json"})
        for name, original_raw in documents.items():
            self.assertEqual(original_raw, (HERE / name).read_bytes(), name)
        self.assertEqual(generator.package_protocol_source(),
                         (ROOT / generator.PACKAGE_PROTOCOL_PATH).read_bytes())
        self.assertNotIn(generator.PACKAGE_TRANSPORT_PATH, documents)

    def test_transport_source_pins_and_closed_bindings_refuse_drift_without_execution(self):
        from hashlib import sha256
        generator = w.sibling("generate_word64_workspace")
        originals = {name: (ROOT / name).read_bytes() for name in generator.TRANSPORT_BASELINES}
        native = "experiments/hia_compiler_modules_v5/native_transport_v5.py"
        objects = "experiments/hia_compiler_modules_v5/generate_compiler_module_v5.py"

        def replaced(name, before, after):
            self.assertEqual(originals[name].count(before), 1)
            return {**originals, name: originals[name].replace(before, after, 1)}

        def generate(values, repin=False):
            expected = ({name: sha256(raw).hexdigest() for name, raw in values.items()}
                        if repin else generator.TRANSPORT_BASELINES)
            paths = {ROOT / name: raw for name, raw in values.items()}

            def read_bytes(path):
                self.assertIn(path, paths, "only the three pinned source files may be read")
                return paths[path]

            with patch.object(Path, "read_bytes", read_bytes), \
                    patch.object(generator, "TRANSPORT_BASELINES", expected), \
                    patch("builtins.exec", side_effect=AssertionError("source execution forbidden")), \
                    patch("builtins.eval", side_effect=AssertionError("source evaluation forbidden")):
                return generator.package_transport_source()

        self.assertEqual(generate(originals), (ROOT / generator.PACKAGE_TRANSPORT_PATH).read_bytes())
        with self.assertRaisesRegex(ValueError, "original compiler byte transport source changed"):
            generate({**originals, native: originals[native] + b"\n"})
        mutations = {
            "missing function": replaced(native, b"def digest(raw):", b"def renamed_digest(raw):"),
            "decorated function": replaced(native, b"def digest(raw):", b"@staticmethod\ndef digest(raw):"),
            "duplicate function": {**originals, native: originals[native] + b"\ndef digest(raw):\n    return raw\n"},
            "alias binding": {**originals, native: originals[native] + b"\nfrom hashlib import sha256 as digest\n"},
            "mapping binding": {**originals, native: originals[native] + b"\nmatch {}:\n    case {**digest}:\n        pass\n"},
            "duplicate constant": {**originals, native: originals[native] + b"\nLIMIT = 1048576\n"},
            "dynamic constant": replaced(native, b"LIMIT = 1 << 20", b"LIMIT = int('1048576')"),
            "bool constant": replaced(native, b"LIMIT = 1 << 20", b"LIMIT = True"),
            "wrong byte order": replaced(objects, b"int.from_bytes(b'HIACMPC5', 'little')",
                                           b"int.from_bytes(b'HIACMPC5', 'big')"),
            "profile mismatch": replaced(objects,
                b"PROFILE = 'hia.classic-compiler-slots.v5-linux-x86_64'",
                b"PROFILE = 'different-profile'"),
        }
        for label, values in mutations.items():
            with self.subTest(case=label), self.assertRaises(ValueError):
                generate(values, repin=True)

    def test_package_transport_finite_bytes_import_without_an_owner(self):
        before = set(sys.modules)
        from hepta import hia_word64_workspace_transport as transport
        added = set(sys.modules) - before
        self.assertFalse(any(name == "ctypes" or name == "subprocess"
                             or name.startswith(("ctypes.", "subprocess.", "experiments.", "tools."))
                             for name in added))
        self.assertEqual(Path(transport.__file__).resolve(),
                         ROOT / "hepta/hia_word64_workspace_transport.py")
        self.assertEqual(transport.digest(b"abc"),
                         "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad")
        packet = struct.pack("<8Q", transport.MAGIC, 5, 1, 0, 0, 1, 0, 0) + b"MA"
        self.assertEqual(transport.packet_assembly(packet), b"A")
        for value in (bytearray(packet), memoryview(packet), packet[:63], packet + b"X",
                      bytes(8) + packet[8:]):
            with self.subTest(packet_type=type(value).__name__, size=len(value)), self.assertRaises(ValueError):
                transport.packet_assembly(value)
        symbol = b".hia_compiler_v5_r6m7m7_r3_e0e_p03.f0"
        self.assertEqual(transport.public_entry_symbol("f0"), symbol)
        for entry in (True, None, "", "x" * 65, "é", "a.b"):
            with self.subTest(entry=entry), self.assertRaisesRegex(ValueError, "bounded compiler entry name required"):
                transport.public_entry_symbol(entry)
        with self.assertRaisesRegex(ValueError, "compiler descriptor lacks retained object inputs"):
            transport._object_entry((), 0, 0, symbol)
        with self.assertRaisesRegex(ValueError, "invalid compiler link result"):
            transport.unpack_linked(b"", (), symbol)


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
