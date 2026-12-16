"""Source and data controls; no native image, target, VM or installed entry."""
from __future__ import annotations
import copy
import json
from pathlib import Path
import unittest
from hepta import hia_current_budgeted_core_contract as contract
from tools import generate_hia_current_budgeted_core_object as author
from tools import generate_hia_current_budgeted_loop_object as retained
from tools.hia_current_budgeted_word_author import definition

ROOT = Path(__file__).resolve().parents[1]


class CurrentCompleteCoreDataControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / contract.CURRENT_SOURCE["path"]).read_bytes()
        cls.projection = contract.project_current_compiler_core(cls.source)
        cls.core = json.loads(cls.projection.canonical_core)
        cls.plan = json.loads(cls.projection.projection_bytes)
        cls.requests_raw = contract.prepare_current_core_object_requests(cls.source, cls.projection.projection_bytes)
        cls.requests = json.loads(cls.requests_raw)
        cls.functions = {f["name"]: f for f in cls.core["functions"]}

    def test_complete_real_inventory_and_dependency_closed_partition(self):
        self.assertEqual(len(self.functions), 127)
        self.assertEqual(sum(len(f["blocks"]) for f in self.functions.values()), 1526)
        self.assertEqual(sum(len(b["ops"]) for f in self.functions.values() for b in f["blocks"]), 8183)
        self.assertEqual([len(m["projected_core"]["functions"]) for m in self.plan["modules"]], [63, 64])
        self.assertEqual([len(m["imports"]) for m in self.plan["modules"]], [54, 0])
        self.assertEqual([m["function_records_including_imports"] for m in self.plan["modules"]], [117, 64])
        self.assertEqual(self.plan["omitted_function_indices"], [])
        self.assertFalse(self.plan["whole_program_coverage"])
        self.assertTrue(self.requests["all_127_current_functions_projected_once"])

    def test_actual_operation_set_has_no_unhandled_kind(self):
        actual = {op["op"] for f in self.functions.values() for b in f["blocks"] for op in b["ops"]}
        self.assertEqual(len(actual), 26)
        self.assertEqual(actual, contract.OPERATIONS)
        self.assertEqual(len(self.requests["core_relations"]), 127)

    def test_import_interfaces_keep_names_types_results_and_effects(self):
        for module in self.requests["module_requests"]:
            for row in module["actual_import_interfaces"]:
                actual = contract._signature(self.functions[row["target"]])
                self.assertEqual(row["signature"], actual)
                self.assertEqual(len(actual["param_names"]), len(actual["params"]))
                self.assertEqual(actual["effects"], ["read", "write", "trap"])
        root = self.requests["actual_signatures"]["f0"]
        self.assertEqual(root["params"], ["readbuf", "mutbuf", "mutbuf"])
        self.assertEqual(root["returns"], ["u32"])

    def test_actual_bool_before_resource_position_is_preserved(self):
        actual = self.requests["core_relations"]["f110"]
        self.assertEqual(actual["signature"]["params"], ["bool", "mutbuf", "u64"])
        self.assertEqual(actual["resource_parameter_positions"], [1])
        self.assertTrue(all(e["resource_origins"] == [0] for e in actual["edges"]))

    def test_equal_typed_resource_edge_swap_is_rejected(self):
        fn = copy.deepcopy(self.functions["f25"])
        term = fn["blocks"][0]["term"]
        edge = term if term["op"] == "jump" else term["then"]
        edge["args"][0], edge["args"][1] = edge["args"][1], edge["args"][0]
        with self.assertRaisesRegex(contract.CurrentBudgetedCoreRejected, "ordered resource origins"):
            contract._core_function(fn, self.requests["actual_signatures"])

    def test_writes_cannot_use_readonly_resource(self):
        fn = copy.deepcopy(self.functions["f0"])
        changed = False
        for block in fn["blocks"]:
            read = next(p["name"] for p in block["params"] if p["type"] == "readbuf")
            for op in block["ops"]:
                if op["op"] in ("buffer.fill_range", "buffer.store", "buffer.store.u64.le"):
                    op["args"][0] = read
                    changed = True
                    break
            if changed:
                break
        self.assertTrue(changed)
        with self.assertRaisesRegex(contract.CurrentBudgetedCoreRejected, "mutable descriptor"):
            contract._core_function(fn, self.requests["actual_signatures"])

    def test_exact_current_self_site_keeps_a_debiting_call(self):
        self_sites = {n: r["self_calls"] for n, r in self.requests["core_relations"].items() if r["self_calls"]}
        self.assertEqual(self_sites, {"f45": [{"block": "b10", "operation": 5,
                                             "lowering": "call; callee debits saved remainder"}]})
        self.assertFalse(self.requests["call_contract"]["self_tail_jump_optimization_used"])
        source = author.owner_template()
        instruction = definition(source, "module_instruction")
        self.assertIn("core_self_call_allowed(s, w, FBASE + x * FSTRIDE)", instruction)
        self.assertIn("mem(o, w, 139, 2, 5, 18446744073709551600)\n                emit(o, w, 232)", instruction)
        self.assertNotIn("tail_self_call", instruction)
        for name in ("function_start", "frame", "copy_argument"):
            self.assertEqual(author.support_definitions()[name], retained.support_definitions()[name])

    def test_mutual_cycle_is_not_misclassified_as_self_scc(self):
        document = copy.deepcopy(self.core)
        fn = next(f for f in document["functions"] if f["name"] == "f25")
        op = next(o for b in fn["blocks"] for o in b["ops"] if o["op"] == "call")
        op["attrs"]["function"] = "f45"
        with self.assertRaisesRegex(contract.CurrentBudgetedCoreRejected, "mutual recursive SCC"):
            contract._partition(document)

    def test_other_named_self_site_is_rejected(self):
        fn = copy.deepcopy(self.functions["f45"])
        fn["name"] = "other_self"
        for block in fn["blocks"]:
            for op in block["ops"]:
                if op["op"] == "call" and op["attrs"]["function"] == "f45":
                    op["attrs"]["function"] = "other_self"
        signatures = dict(self.requests["actual_signatures"], other_self=contract._signature(fn))
        with self.assertRaisesRegex(contract.CurrentBudgetedCoreRejected, "actual budgeted f45"):
            contract._core_function(fn, signatures)

    def test_graph_guard_only_changes_verified_diagonal(self):
        actual = author.support_definitions()["check_calls"]
        restored = actual.replace("target != f and get(w, 874752 + target * 8) == 0",
                                  "get(w, 874752 + target * 8) == 0")
        self.assertNotEqual(actual, restored)
        self.assertEqual(restored, retained.support_definitions()["check_calls"])
        self.assertIn("if target >= n:", actual)
        self.assertIn("return fail(w, 56)", actual)

    def test_changed_source_and_request_do_not_inherit_admission(self):
        with self.assertRaises(contract.CurrentBudgetedCoreRejected):
            contract.project_current_compiler_core(self.source + b"\n")
        request = copy.deepcopy(self.requests)
        request["module_requests"][0]["actual_import_interfaces"][0]["signature"]["param_names"][0] = "different"
        with self.assertRaises(contract.CurrentBudgetedCoreRejected):
            contract.check_current_core_object_requests(self.source, self.projection.projection_bytes,
                                                        contract._wire(request))

    def test_old_profiles_remain_distinct_and_no_target_qualification_claimed(self):
        from hepta import hia_current_budgeted_loop_contract as old
        from hepta import hia_current_budgeted_core_native as native
        from hepta import hia_current_budgeted_cfg_contract as old_cfg
        from hepta import hia_current_budgeted_word_contract as old_word
        for retained_profile in (old, old_cfg, old_word):
            for field in ("PROFILE", "INPUT_SCHEMA", "MAGIC", "LINK_MAGIC", "ABI_MAGIC", "ELF_FLAGS",
                          "NAMESPACE_PREFIX", "PUBLIC_PREFIX"):
                self.assertNotEqual(getattr(contract, field), getattr(retained_profile, field), field)
        self.assertEqual((native.LIMIT, native.LINK_LIMIT, native.LINK_WORKSPACE), (1 << 20, 8 << 20, 16 << 20))
        with self.assertRaises(ValueError):
            native.public_entry_symbol("f0", 2)
        self.assertEqual(native.public_entry_symbol("f0", 3), contract.PUBLIC_PREFIX + b"03.f0")
        for key in ("object_emitted", "linked", "target_executed", "native_abi_qualified", "old_profile_qualification_inherited"):
            self.assertFalse(self.requests[key])
        self.assertFalse(self.requests["call_contract"]["storage_ownership_established"])
        self.assertFalse(self.requests["call_contract"]["loop_iteration_fuel_provided"])


if __name__ == "__main__":
    unittest.main()
