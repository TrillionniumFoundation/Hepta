"""Source-only controls: real complete-Core verifier, no object execution."""
from __future__ import annotations
import copy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_admitted_core_projection import (
    CURRENT_SOURCE, CoreProjectionRejected, check_projection,
    project_current_compiler_read_slice, project_linked_core,
)
from hepta.hia_program import HIAProgramRejected, VerifiedProgram, verify_program

ROOT = Path(__file__).resolve().parents[1]


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def partition(modules, *, scope="whole-program", root=None):
    return wire({"schema": "hepta.hia.core-module-partition.v1",
                 "scope": scope, "root": root,
                 "modules": [{"name": name, "functions": names} for name, names in modules]})


class AdmittedCoreProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (ROOT / CURRENT_SOURCE["path"]).read_bytes()
        cls.current = project_current_compiler_read_slice(cls.source)
        cls.document = json.loads(cls.current.canonical_core)
        cls.plan = json.loads(cls.current.projection_bytes)
        selected = [copy.deepcopy(f) for f in cls.document["functions"] if f["name"] in ("f15", "f37")]
        cls.small = {"schema": cls.document["schema"], "module": "current_read_closure", "functions": selected}
        cls.small_raw = wire(cls.small)
        cls.small_partition = partition([("caller", ["f15"]), ("reader", ["f37"])])

    def test_actual_current_source_full_admission_and_exact_slice(self):
        self.assertEqual(len(self.document["functions"]), 127)
        self.assertEqual(self.plan["origin"]["source"]["sha256"], sha256(self.source).hexdigest())
        self.assertEqual([m["function_indices"] for m in self.plan["modules"]], [[15], [37]])
        self.assertEqual(len(self.plan["omitted_function_indices"]), 125)
        self.assertFalse(self.plan["whole_program_coverage"])
        self.assertFalse(self.plan["object_emitted"])
        self.assertFalse(self.plan["native_compiler_abi_established"])
        for module in self.plan["modules"]:
            expected = [self.document["functions"][i] for i in module["function_indices"]]
            self.assertEqual(module["projected_core"]["functions"], expected)
        self.assertEqual(sum(m["operations"] for m in self.plan["modules"]), 18)
        self.assertEqual(self.plan["modules"][1]["projected_core"]["functions"][0]["blocks"][0]["ops"][1]["op"],
                         "buffer.load.u64.le")

    def test_current_projection_rechecks_the_actual_full_source(self):
        actual = check_projection(self.source, self.current.projection_bytes)
        self.assertEqual(actual, self.current)
        with self.assertRaises(CoreProjectionRejected):
            check_projection(self.source + b"\n", self.current.projection_bytes)

    def test_original_finite_profiles_still_reject_the_current_v9_input(self):
        from hepta.hia_borrowed_modules import _finite_borrowed_source
        from hepta.hia_borrowed_cfg_modules import _finite_borrowed_cfg_source
        checked = verify_program(self.small_raw)
        for original in (_finite_borrowed_source, _finite_borrowed_cfg_source):
            with self.subTest(original=original.__name__):
                with self.assertRaisesRegex(ValueError, "v8"):
                    original(checked)

    def test_actual_definition_signature_and_call_location_are_bound(self):
        value = project_linked_core(self.small_raw, self.small_partition)
        plan = json.loads(value.projection_bytes)
        imported = plan["modules"][0]["imports"][0]
        target = self.small["functions"][1]
        self.assertEqual(imported["signature"]["params"], [p["type"] for p in target["params"]])
        self.assertEqual(imported["signature"]["returns"], target["returns"])
        self.assertEqual(imported["signature"]["effects"], target["effects"])
        self.assertEqual(imported["symbol"], "f37")
        call = plan["call_bindings"][0]
        actual = self.small["functions"][call["caller_index"]]["blocks"][call["block_index"]]["ops"][call["operation_index"]]
        self.assertEqual(actual["attrs"]["function"], self.small["functions"][call["target_index"]]["name"])
        altered = copy.deepcopy(plan)
        altered["modules"][0]["imports"][0]["signature"]["params"] = ["readbuf", "u64"]
        with self.assertRaises(CoreProjectionRejected):
            check_projection(self.small_raw, wire(altered))

    def test_whole_core_refusal_precedes_subset_projection(self):
        # A type error in an omitted function must not be hidden by selecting f15.
        value = copy.deepcopy(self.document)
        omitted = value["functions"][0]
        omitted["blocks"][0]["ops"][0]["out"][0]["type"] = "bool"
        source = wire(value)
        requested = partition([("caller", ["f15"]), ("reader", ["f37"])],
                              scope="dependency-closure", root="f15")
        with self.assertRaises(HIAProgramRejected):
            project_linked_core(source, requested)

    def test_missing_extra_unknown_and_duplicate_assignments_refused(self):
        cases = [
            partition([("caller", ["f15"])]),
            partition([("caller", ["f15"]), ("reader", ["f37"]), ("again", ["f37"])]),
            partition([("caller", ["f15"]), ("reader", ["missing"])]),
            partition([("caller", ["f15"]), ("reader", ["f37"]), ("extra", ["f0"])],
                      scope="dependency-closure", root="f15"),
        ]
        for value in cases:
            with self.subTest(partition=value):
                with self.assertRaises(CoreProjectionRejected):
                    project_linked_core(self.current.canonical_core, value)

    def test_changed_actual_body_cannot_reuse_old_projection(self):
        value = project_linked_core(self.small_raw, self.small_partition)
        changed = copy.deepcopy(self.small)
        constant = next(op for op in changed["functions"][0]["blocks"][0]["ops"] if op["op"] == "const")
        constant["attrs"]["value"] += 1
        with self.assertRaises(CoreProjectionRejected):
            check_projection(wire(changed), value.projection_bytes)

    def test_public_verified_container_is_not_a_receipt_input(self):
        invalid = copy.deepcopy(self.small)
        invalid["functions"][0]["blocks"][0]["term"]["values"] = ["absent"]
        forged = VerifiedProgram(wire(invalid))
        with self.assertRaises(CoreProjectionRejected):
            project_linked_core(forged, self.small_partition)
        with self.assertRaises(HIAProgramRejected):
            project_linked_core(forged.canonical_bytes, self.small_partition)

    def test_whole_domain_and_per_object_128_record_bound(self):
        def fn(index):
            return {"name": "f" + str(index), "params": [], "returns": ["u64"], "effects": [],
                    "entry": "b0", "blocks": [{"id": "b0", "params": [],
                    "ops": [{"op": "const", "args": [], "out": [{"name": "v0", "type": "u64"}],
                             "attrs": {"value": 0}}],
                    "term": {"op": "ret", "values": ["v0"]}}]}
        functions = [fn(i) for i in range(129)]
        functions[0]["blocks"][0]["ops"] = [
            {"op": "call", "args": [], "out": [{"name": "v0", "type": "u64"}],
             "attrs": {"function": "f127"}},
            {"op": "call", "args": [], "out": [{"name": "v1", "type": "u64"}],
             "attrs": {"function": "f128"}},
        ]
        raw = wire({"schema": "hepta.hia.program.v9", "module": "partition_capacity", "functions": functions})
        good = partition([("left", ["f" + str(i) for i in range(126)]),
                          ("right", ["f126", "f127", "f128"])])
        p = json.loads(project_linked_core(raw, good).projection_bytes)
        self.assertEqual(p["modules"][0]["function_records_including_imports"], 128)
        self.assertTrue(p["whole_program_coverage"])
        self.assertEqual(p["omitted_function_indices"], [])
        bad = partition([("left", ["f" + str(i) for i in range(127)]),
                         ("right", ["f127", "f128"])])
        with self.assertRaisesRegex(CoreProjectionRejected, "128"):
            project_linked_core(raw, bad)

    def test_real_source_cli_prepare_and_check_only_data(self):
        from tools.prepare_hia_current_compiler_read_projection import main
        with tempfile.TemporaryDirectory() as td:
            output = Path(td) / "projection"
            args = ["--source", str(ROOT / CURRENT_SOURCE["path"]), "--output", str(output)]
            self.assertEqual(main(args), 0)
            self.assertEqual(set(p.name for p in output.iterdir()), {"linked-core.json", "projection.json"})
            self.assertEqual((output / "linked-core.json").read_bytes(), self.current.canonical_core)
            self.assertEqual(main(args + ["--check"]), 0)
            with (output / "projection.json").open("ab") as stream:
                stream.write(b" ")
            with self.assertRaises(CoreProjectionRejected):
                main(args + ["--check"])


class ReturnedLoanSignatureTests(unittest.TestCase):
    def test_same_type_second_parameter_loan_is_unambiguous(self):
        # The real Core checker uses original formal names, not only types,
        # when binding a returned loan to one of two identical parameter types.
        caller_params = [{"name": "first", "type": "readbuf"},
                         {"name": "second", "type": "readbuf"}]
        callee_params = [{"name": "unused", "type": "readbuf"},
                         {"name": "kept", "type": "readbuf"}]
        caller = {
            "name": "caller", "params": caller_params, "returns": ["readbuf"],
            "return_loans": ["second"], "effects": [], "entry": "b0",
            "blocks": [{"id": "b0", "params": copy.deepcopy(caller_params),
                "ops": [{"op": "call", "args": ["first", "second"],
                    "out": [{"name": "returned", "type": "readbuf"}],
                    "attrs": {"function": "choose_second"}}],
                "term": {"op": "ret", "values": ["returned"]}}],
        }
        callee = {
            "name": "choose_second", "params": callee_params, "returns": ["readbuf"],
            "return_loans": ["kept"], "effects": [], "entry": "b0",
            "blocks": [{"id": "b0", "params": copy.deepcopy(callee_params),
                       "ops": [], "term": {"op": "ret", "values": ["kept"]}}],
        }
        source = {"schema": "hepta.hia.program.v8", "module": "two_origins",
                  "functions": [caller, callee]}
        raw = wire(source)
        assignment = partition([("caller_module", ["caller"]),
                                ("callee_module", ["choose_second"])])
        projection = project_linked_core(raw, assignment)
        self.assertEqual(check_projection(raw, projection.projection_bytes), projection)
        plan = json.loads(projection.projection_bytes)
        interface = plan["modules"][0]["imports"][0]["signature"]
        self.assertEqual(interface["params"], ["readbuf", "readbuf"])
        self.assertEqual(interface["param_names"], ["unused", "kept"])
        self.assertEqual(interface["return_loans"], ["kept"])
        origin_index = interface["param_names"].index(interface["return_loans"][0])
        self.assertEqual(origin_index, 1)
        self.assertEqual(caller["blocks"][0]["ops"][0]["args"][origin_index], "second")
        altered = copy.deepcopy(plan)
        altered["modules"][0]["imports"][0]["signature"]["param_names"].reverse()
        with self.assertRaises(CoreProjectionRejected):
            check_projection(raw, wire(altered))
        altered = copy.deepcopy(source)
        altered["functions"][1]["return_loans"] = ["unused"]
        with self.assertRaises(HIAProgramRejected):
            project_linked_core(wire(altered), assignment)


if __name__ == "__main__":
    unittest.main()
