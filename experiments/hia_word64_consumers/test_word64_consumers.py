#!/usr/bin/env python3
"""Complete-source, real HIA-emitter and new selection controls; no native PASS.

Emission controls execute the verified complete HIA owner's real helper through
the reference VM and compare actual bytes to an independent instruction oracle.
Native self-hosting and consumer behavior remain separate acceptance gates.
"""
from __future__ import annotations
import argparse
import ast
import copy
from hashlib import sha256
import json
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


BASELINE_NATIVE_CATALOG_SHA256 = "2e235de565e4384e36618590b9c022fd7ee3f8fff697fac04b772e458ba55a80"


def _resource_migration_variant():
    """The one reviewed schema extension, independent of the live declaration."""
    return {
        "type": "object",
        "properties": {
            "kind": {"const": "migrate"},
            "adapter": {"const": "upgrade_core_v8_to_v9"},
            "source": {
                "type": "object",
                "properties": {
                    "id": {"type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$"},
                    "sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"},
                    "uri": {"type": "string", "pattern": "^hia://artifacts/[A-Za-z0-9][A-Za-z0-9._~-]{0,191}$"},
                },
                "required": ["id", "sha256", "uri"],
                "additionalProperties": False,
            },
            "target_core_schema": {"const": "hepta.hia.program.v9"},
            "legacy_profile": {"type": "null"},
            "source_map": {"type": "boolean"},
        },
        "required": ["kind", "adapter", "source", "target_core_schema"],
        "additionalProperties": False,
    }


def _catalog_before_resource_migration(raw):
    """Reconstruct only the pinned parent catalog; never discard an arbitrary rule."""
    projected = json.loads(raw)
    candidates = [tool for tool in projected["tools"] if tool["name"] == "hia_candidate"]
    if len(candidates) != 1:
        raise AssertionError("one original hia_candidate schema is required")
    variants = candidates[0]["inputSchema"]["properties"]["change"]["oneOf"]
    canonical = lambda value: json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(variants) != 6 or canonical(variants[-1]) != canonical(_resource_migration_variant()):
        raise AssertionError("the exact appended v8-to-v9 migration schema is required")
    variants.pop()
    historical = (json.dumps(projected, indent=2) + "\n").encode("utf-8")
    if sha256(historical).hexdigest() != BASELINE_NATIVE_CATALOG_SHA256:
        raise AssertionError("an unrelated catalog field or ordered rule changed")
    return historical


def request():
    return {"schema": w.REQUEST_SCHEMA, "source_root": str(ROOT), "driver_root": str(HERE),
        "current_driver_root": str(a.HERE), "entry": "f0", "namespace": "full_source", "parts": 4,
        "budgets": dict(a.BUDGETS), **{key: "1" * 64 for key in w.binding_fields()}}


class Word64Sources(unittest.TestCase):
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
        # The exact v8-to-v9 schema extension adds 33 nonzero table cells.
        # The other 61 roles retain 252 stores; this diagnostic has 1365
        # table stores plus the same 13 policy stores. The VM table control
        # binds every current byte; the historical catalog control below
        # independently preserves the complete parent table and other policy.
        self.assertEqual(words, {"buffer.load.u64.le": 48, "buffer.store.u64.le": 1630})
        self.assertGreater(total_functions, 1000)

    def test_v8_profile_still_refuses_real_v9_complete_source(self):
        from experiments.hia_compiler_owners_modular.run_bool_consumer import partition as original
        raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        with self.assertRaises(ValueError):
            original(raw, "diagnostic", 4)
        workspace, facts = w.sibling("word64_partition_binding").partition(raw, "diagnostic", 4)
        # The six current banks contain 4846 operations and all non-bank
        # functions still contain 4082. The VM and historical-catalog controls
        # below bind both sets to their actual complete source.
        self.assertEqual(a.document(facts)["counts"]["ops"], 8928)
        self.assertEqual(len(a.document(workspace)["modules"]), 4)

    def test_diagnostic_tables_rebuild_exact_catalog_layout_in_reference_vm(self):
        from tools import generate_hia_mcp_input_diagnostic as diagnostic
        from hepta.hia_agent_assembly import render_assembly

        catalog_raw = diagnostic.CATALOG.read_bytes()
        layout = diagnostic.Tables(catalog_raw)
        data = bytes(layout.data)
        # Independently enumerate the nonzero little-endian cells, before
        # looking at generated instructions or the partition's counts.
        cells = [(at, int.from_bytes(data[at:at + 8], "little"))
                 for at in range(0, len(data), 8) if any(data[at:at + 8])]
        self.assertEqual((len(layout.rules), len(data), len(cells)), (104, 22112, 1365))
        source = diagnostic.source_program(catalog_raw)
        nodes = ast.parse(source).body
        names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
        banks = [node.name for node in nodes if node.name.startswith("table_")]
        self.assertEqual(banks, ["table_" + str(i) for i in range(6)])
        current_raw = (ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()
        generated = diagnostic.document(source, "mcp_input_diagnostic")
        self.assertEqual(render_assembly(generated).encode("utf-8"), current_raw)
        self.assertEqual(assemble_program(current_raw).as_dict(), generated)
        checked = verify_program(generated)
        functions = {fn["name"]: fn for fn in generated["functions"]}

        # Real VM invocation of every complete table bank. A nonzero base and
        # guard regions detect unintended writes outside the fixed table area.
        base = 32
        memory = _Owner(1, bytearray(b"\xa5" * base + bytes(65536) + b"\x5a" * base))
        machine = _Machine(checked, 100000, 2 << 20, None, 64)
        counts = []
        for index, bank in enumerate(banks):
            rows = cells[index * 256:(index + 1) * 256]
            fn = functions[names[bank]]
            self.assertEqual(len(fn["blocks"]), 1)
            ops = fn["blocks"][0]["ops"]
            # Original authoring shares immutable constants inside this block:
            # each cell needs add + usize cast + store; its literal pool is
            # exactly the values, positive strides, first offset and return 0.
            constants = {0, rows[0][0]}
            constants.update(value for _, value in rows)
            constants.update(rows[i][0] - rows[i - 1][0] for i in range(1, len(rows)))
            actual_constants = [op["attrs"]["value"] for op in ops if op["op"] == "const"]
            self.assertEqual(set(actual_constants), constants)
            self.assertEqual(len(actual_constants), len(constants))
            self.assertEqual(len(ops), 3 * len(rows) + len(constants))
            self.assertEqual(sum(op["op"] == "buffer.store.u64.le" for op in ops), len(rows))
            self.assertEqual({op["op"] for op in ops},
                             {"const", "int.add.wrap", "int.cast", "buffer.store.u64.le"})
            self.assertEqual(machine.invoke(machine.functions[names[bank]],
                                            [_View(memory, True), base]), [0])
            counts.append((len(rows), len(ops)))
        self.assertEqual(counts, [(256, 927), (256, 970), (256, 887),
                                  (256, 905), (256, 867), (85, 290)])
        self.assertEqual(bytes(memory.data), b"\xa5" * base + data
                         + bytes(65536 - len(data)) + b"\x5a" * base)

    def test_resource_migration_extension_preserves_the_exact_historical_catalog_and_policy(self):
        from tools import generate_hia_mcp_input_diagnostic as diagnostic
        from hepta.hia_agent_assembly import render_assembly

        raw = diagnostic.CATALOG.read_bytes()
        historical = _catalog_before_resource_migration(raw)
        self.assertEqual(sha256(historical).hexdigest(), BASELINE_NATIVE_CATALOG_SHA256)
        layout = diagnostic.Tables(historical)
        cells = [(at, int.from_bytes(layout.data[at:at + 8], "little"))
                 for at in range(0, len(layout.data), 8) if any(layout.data[at:at + 8])]
        self.assertEqual((len(layout.rules), len(layout.data), len(cells)), (101, 21528, 1332))
        old_source = diagnostic.source_program(historical)
        old = diagnostic.document(old_source, "mcp_input_diagnostic")
        verify_program(old)
        old_raw = render_assembly(old).encode("utf-8")
        self.assertEqual((len(old_raw), sha256(old_raw).hexdigest()),
                         (450019, "606e91a08439fbbb1117c4930b671d7320283339bad586fd174a67fffb6ba3db"))
        current = assemble_program((ROOT / "examples/hia_bootstrap/mcp_input_diagnostic.hepta").read_bytes()).as_dict()
        names = [node.name for node in ast.parse(old_source).body]
        self.assertEqual(names, [node.name for node in ast.parse(diagnostic.source_program(raw)).body])
        old_by_id = {fn["name"]: fn for fn in old["functions"]}
        current_by_id = {fn["name"]: fn for fn in current["functions"]}
        old_functions = {name: old_by_id["f" + str(index)] for index, name in enumerate(names)}
        current_functions = {name: current_by_id["f" + str(index)] for index, name in enumerate(names)}
        self.assertEqual({name for name in names if old_functions[name] != current_functions[name]},
                         {"pinned_catalog"} | {"table_" + str(index) for index in range(6)})
        for functions in (old_functions, current_functions):
            self.assertEqual(sum(len(block["ops"]) for name, fn in functions.items()
                                 if not name.startswith("table_") for block in fn["blocks"]), 4082)
        for mutation in ("missing", "duplicate", "target", "extra_permission",
                         "outer_false_is_zero", "source_false_is_zero", "unrelated"):
            changed = json.loads(raw)
            choices = next(tool for tool in changed["tools"] if tool["name"] == "hia_candidate")[
                "inputSchema"]["properties"]["change"]["oneOf"]
            if mutation == "missing":
                choices.pop()
            elif mutation == "duplicate":
                choices.append(copy.deepcopy(choices[-1]))
            elif mutation == "target":
                choices[-1]["properties"]["target_core_schema"] = {"const": "hepta.hia.program.v8"}
            elif mutation == "extra_permission":
                choices[-1]["additionalProperties"] = True
            elif mutation == "outer_false_is_zero":
                choices[-1]["additionalProperties"] = 0
            elif mutation == "source_false_is_zero":
                choices[-1]["properties"]["source"]["additionalProperties"] = 0
            else:
                changed["tools"][0]["inputSchema"]["unreviewed"] = True
            with self.subTest(mutation=mutation), self.assertRaises(AssertionError):
                _catalog_before_resource_migration(json.dumps(changed).encode("utf-8"))
        self.assertEqual(diagnostic.CATALOG.read_bytes(), raw)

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


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)
