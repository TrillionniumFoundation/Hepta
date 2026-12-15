"""Source/data controls only: no HIA VM, native image, or pointer adapter."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

from hepta.hia_admitted_core_projection import (
    CURRENT_SOURCE, CoreProjectionRejected, project_current_compiler_read_slice,
)
from hepta.hia_agent_assembly import assemble_program
from hepta import hia_current_budgeted_word_contract as contract
from tools import generate_hia_selfhost as current
from tools import hia_current_budgeted_word_author as author
from tools import generate_hia_current_budgeted_word_object as object_author
from tools import generate_hia_current_budgeted_word_frontend as frontend_author
from tools import generate_hia_current_budgeted_word_linker as linker_author
from tools import generate_hia_borrowed_module_object as old_object
from tools import generate_hia_borrowed_module_frontend as old_frontend
from tools import generate_hia_borrowed_module_linker as old_linker
from tools.hia_scalar_module_support import EXTENDED_SUPPORT
from tools.hia_selfhost_word_memory import SOURCE as WORD_SOURCE


ROOT = Path(__file__).resolve().parents[1]


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def functions(source):
    nodes = ast.parse(source).body
    assert all(isinstance(n, ast.FunctionDef) for n in nodes)
    assert len({n.name for n in nodes}) == len(nodes)
    return {n.name: ast.dump(n, include_attributes=False) for n in nodes}


class CurrentBudgetedWordTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.actual_source = (ROOT / CURRENT_SOURCE["path"]).read_bytes()
        cls.projected = project_current_compiler_read_slice(cls.actual_source)
        cls.raw = contract.prepare_current_read_object_requests(
            cls.actual_source, cls.projected.projection_bytes)
        cls.request = json.loads(cls.raw)

    def test_actual_current_graph_interfaces_and_public_root(self):
        value = self.request
        self.assertEqual(value["schema"], contract.REQUEST_SCHEMA)
        self.assertEqual(value["status"], "SOURCE_OBJECT_REQUESTS_UNEXECUTED")
        self.assertTrue(value["whole_core_admitted"])
        for flag in ("native_frontend_run", "object_emitted", "linked", "target_executed", "native_abi_qualified"):
            self.assertFalse(value[flag])
        left, right = value["module_requests"]
        self.assertEqual(left["source_function_indices"], [15])
        self.assertEqual(right["source_function_indices"], [37])
        self.assertEqual(left["public_roots"], ["f15"])
        self.assertEqual(right["public_roots"], [])
        self.assertEqual((left["output_profile"], right["output_profile"]), ("elf", "flat"))
        imported, = left["json_input"]["imports"]
        self.assertEqual(imported, {"alias": "f37", "module": "compiler_word_read", "symbol": "f37",
            "params": ["mutbuf", "u64"], "returns": ["u64"], "effects": ["read", "write", "trap"]})
        actual = left["actual_import_interfaces"][0]["signature"]
        self.assertEqual(actual["param_names"], ["v0", "v1"])
        self.assertEqual(actual, value["actual_signatures"]["f37"])
        self.assertEqual(right["json_input"]["imports"], [])
        self.assertNotIn("exports", right["json_input"]["core"])
        self.assertEqual(left["json_input"]["core"]["exports"], ["f15"])
        complete = json.loads(self.projected.canonical_core)
        for row, index in ((left, 15), (right, 37)):
            self.assertEqual(row["json_input"]["core"]["functions"], [complete["functions"][index]])
            self.assertEqual(row["json_input_pin"], {"bytes": len(wire(row["json_input"])),
                "sha256": sha256(wire(row["json_input"])).hexdigest()})
        calls = [op for b in left["json_input"]["core"]["functions"][0]["blocks"]
                 for op in b["ops"] if op["op"] == "call"]
        self.assertEqual([(o["attrs"]["function"], o["args"]) for o in calls], [("f37", ["v0", "v10"])])

    def test_request_replacement_cannot_refill_internal_budget(self):
        changed = copy.deepcopy(self.request)
        changed["call_contract"]["internal_call_budget_source"] = "fresh root constant at every call"
        with self.assertRaises(contract.CurrentBudgetedWordRejected):
            contract.check_current_read_object_requests(
                self.actual_source, self.projected.projection_bytes, wire(changed))

    def test_complete_actual_source_is_required_again(self):
        with self.assertRaises(CoreProjectionRejected):
            contract.prepare_current_read_object_requests(
                self.actual_source + b" ", self.projected.projection_bytes)

    def test_actual_frame_slots_and_active_path_budget(self):
        selected = [m["json_input"]["core"]["functions"][0] for m in self.request["module_requests"]]
        slots = [len({p["name"] for b in f["blocks"]
                      for p in [*b["params"], *(out for op in b["ops"] for out in op["out"])]})
                 for f in selected]
        self.assertEqual(slots, [17, 4])
        self.assertEqual([contract.frame_bytes(n) for n in slots], [944, 736])
        parent = contract.enter_budget(contract.CALL_BUDGET, 944)
        child = contract.enter_budget(parent, 736)
        self.assertEqual((parent & 511, parent >> 9), (255, 6290496))
        self.assertEqual((child & 511, child >> 9), (254, 6289744))
        self.assertEqual(contract.enter_budget(parent, 736), child)
        self.assertNotEqual(contract.enter_budget(child, 736), child)
        self.assertLess(child, parent)

    def test_budget_boundaries_fail_closed_as_data(self):
        frame = contract.frame_bytes(4)
        cost = ((frame + 16) << 9) | 1
        self.assertEqual(contract.enter_budget(cost, frame), 0)
        for budget in (cost - 1, 0, 256, (6 << 20) << 9,
                       (1 << 64), (((6 << 20) + 16) << 9) | 1, True):
            with self.subTest(budget=budget), self.assertRaises(contract.CurrentBudgetedWordRejected):
                contract.enter_budget(budget, frame)
        for value in (0, 2049, True):
            with self.assertRaises(contract.CurrentBudgetedWordRejected):
                contract.frame_bytes(value)

    def test_current_prologue_and_staging_are_exact_original_sources(self):
        retained = object_author.support_definitions()
        for name in ("function_start", "frame", "copy_argument"):
            self.assertEqual(retained[name], author.definition(current.SOURCE, name))
        prologue = retained["function_start"]
        debit = prologue.index("emit4(o, w, (frame(w) + 16) * 512 + 1)")
        push = prologue.index("emit(o, w, 85)")
        save = prologue.index("mem(o, w, 137, 2, 5, 18446744073709551600)")
        arguments = prologue.index("while i < get(w, fb + 24):")
        self.assertLess(debit, push)
        self.assertLess(push, save)
        self.assertLess(save, arguments)
        self.assertIn("if amount > 4096:\n            amount = 4096", prologue)
        for name in ("load_var", "store_var", "check_calls"):
            self.assertEqual(retained[name], author.definition(EXTENDED_SUPPORT, name))

    def test_internal_call_reloads_remainder_only_root_initializes(self):
        template = object_author.owner_template()
        symbolic = re.sub(r"@([^@]+)@", lambda m: "TOK_" + m.group(1).encode().hex(), template)
        nodes = ast.parse(symbolic).body
        budget_uses = [node.name for node in nodes for n in ast.walk(node)
                       if isinstance(n, ast.Name) and n.id == "CALL_BUDGET"]
        self.assertEqual(budget_uses, ["export_wrapper"])
        call = author.definition(template, "module_instruction")
        staging = call.index("copy_argument(o, w, av, i, at)")
        reload = call.index("mem(o, w, 139, 2, 5, 18446744073709551600)")
        target = call.index("emit(o, w, 232)", reload)
        self.assertLess(staging, reload)
        self.assertLess(reload, target)
        self.assertIn("mem(o, w, 139, 2, 5, 18446744073709551600)\n                emit(o, w, 232)", call)
        old, new = functions(old_object.source_program()), functions(object_author.source_program())
        self.assertEqual(set(old), set(new))
        allowed = {"compile", "module_frame", "module_instruction", "module_value_operation",
                   "export_wrapper", "module_namespace", "module_namespace_size", "module_finish",
                   "borrowed_public_name", "function_start", "frame", "copy_argument", "keyword"}
        self.assertTrue({name for name in old if old[name] != new[name]} <= allowed)

    def test_word_guard_source_precedes_pointer_addition(self):
        branch = object_author.WORD_BRANCH
        markers = ["emit_bytes(o, w, 0x0b0f0276d13948, 7)",
                   "emit8(o, w, 0x7308fa8348ca2948)", "emit_bytes(o, w, 0x0b0f02, 3)",
                   "load_var(o, w, 0, 0, 0)", "emit_bytes(o, w, 0xc80148, 3)",
                   "emit_bytes(o, w, 0x008b48, 3)"]
        positions = [branch.index(token) for token in markers]
        self.assertEqual(positions, sorted(positions))
        for token in markers[:3] + markers[4:]:
            self.assertIn(token, WORD_SOURCE)
        self.assertIn("a != 0 or at != 7 or bt != 2 or t != 1", branch)
        self.assertIn("require_effects(w, 10)", branch)
        target = self.request["module_requests"][1]["json_input"]["core"]["functions"][0]
        self.assertEqual([o["op"] for o in target["blocks"][0]["ops"]], ["int.cast", "buffer.load.u64.le"])

    def test_frontend_and_linker_preserve_other_complete_functions(self):
        old, new = functions(old_frontend.source_program()), functions(frontend_author.source_program())
        self.assertEqual(set(old), set(new))
        self.assertEqual({name for name in old if old[name] != new[name]}, {"pack_module", "mp_prefix"})
        old_prefix = author.definition(old_frontend.source_program(), "mp_prefix")
        new_prefix = author.definition(frontend_author.source_program(), "mp_prefix")
        old_magic = "put(o, 0, " + str(old_frontend.MAGIC) + ")"
        new_magic = "put(o, 0, " + str(contract.MAGIC) + ")"
        self.assertEqual(old_prefix.count(old_magic), 1)
        self.assertEqual(new_prefix, old_prefix.replace(old_magic, new_magic, 1))
        self.assertEqual(frontend_author.PACKET, old_frontend.PACKET)
        self.assertEqual(frontend_author.KEYS, old_frontend.KEYS)
        old, new = functions(old_linker.source_program()), functions(linker_author.source_program())
        self.assertEqual(set(old), set(new))
        self.assertEqual({name for name in old if old[name] != new[name]},
                         {"link", "objects", "read_symbol", "headers", "borrowed_entry_name", "borrowed_descriptor"})
        source = linker_author.source_program()
        self.assertIn("get(w, 104) != 18", source)
        self.assertIn("extent != 18", source)
        self.assertIn("uint(s, start + 5, 4) != " + str(contract.CALL_BUDGET), source)
        self.assertIn("byte(s, start + 9) != 232", source)
        self.assertIn("uint(s, start + 14, 4) != 3284779057", source)
        self.assertIn("uint(s, pos + 48, 4) != " + str(contract.ELF_FLAGS), source)
        self.assertNotEqual(contract.ELF_FLAGS, old_linker.ELF_FLAGS)
        self.assertNotEqual(contract.ABI_MAGIC, old_linker.ABI_MAGIC)
        self.assertNotEqual(contract.MAGIC, old_object.MAGIC)

    def test_normal_authored_hia_is_admitted_with_original_limits(self):
        summaries = []
        for stem in ("frontend", "object", "linker"):
            path = ROOT / "examples/hia_bootstrap" / ("current_budgeted_word_" + stem + ".hepta")
            checked = assemble_program(path.read_bytes())
            doc = checked.as_dict()
            self.assertEqual(doc["schema"], "hepta.hia.program.v8")
            blocks = [b for f in doc["functions"] for b in f["blocks"]]
            operations = sum(len(b["ops"]) for b in blocks)
            self.assertLessEqual(len(doc["functions"]), 128)
            self.assertLessEqual(len(blocks), 1536)
            self.assertLessEqual(operations, 8192)
            summaries.append({"source": str(path.relative_to(ROOT)), "functions": len(doc["functions"]),
                              "blocks": len(blocks), "operations": operations})
        print(json.dumps({"normal_authored_source_admission": summaries, "target_executed": False}))


if __name__ == "__main__":
    unittest.main()
