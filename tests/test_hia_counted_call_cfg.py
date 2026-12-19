"""Counter binding refusals and independent actual VM event observations."""
import copy
import json
from pathlib import Path
import tempfile
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_runtime import execute_program, HIAProgramBudgetExceeded
from tools.hia_counted_call_cfg import capture, render
from tools import hia_counted_control_bindings as bindings
from tools import hia_counted_metered_control as metered
from tools.qualify_hia_capability_call_cfg_trace import CASES
from tools.qualify_hia_counted_call_cfg import (
    SOURCE_FILES, THEOREMS, dependencies, retain_bytes, retain_json, retained_inventory,
)


def block(doc, name):
    return next(b for fn in doc["functions"] if fn["name"] == doc["exports"][0]
                for b in fn["blocks"] if b["id"] == name)


def raw(doc):
    return json.dumps(doc, separators=(",", ":")).encode()


class CountedCallCfgTests(unittest.TestCase):
    def test_normal_vm_exact_tick_formula_and_one_tick_short(self):
        for index, (base, period) in enumerate(((15, 19), (25, 15))):
            source = CASES[index].read_bytes()
            observed = capture(source)
            self.assertEqual((observed["ticks"]["base"], observed["ticks"]["period"]), (base, period))
            for count in (0, 1, 3, 17, 257):
                with self.subTest(case=index, count=count):
                    args = [count, 255] if index == 0 else [count]
                    ticks = base + period * count
                    result = execute_program(source, observed["resource_trace"]["function"], args, max_steps=ticks)
                    self.assertEqual((result["status"], result["steps"]), ("returned", ticks))
                    for key in ("live_owners", "live_bytes", "live_local_loans"):
                        self.assertEqual(result["resources"][key], 0)
                    with self.assertRaises(HIAProgramBudgetExceeded) as caught:
                        execute_program(source, observed["resource_trace"]["function"], args, max_steps=ticks - 1)
                    self.assertEqual(caught.exception.report["error"]["code"], "steps")
                    self.assertEqual(caught.exception.report["steps"], ticks)

    def test_paths_are_consecutive_and_cycle_contains_a_real_call(self):
        for path in CASES:
            obs = capture(path.read_bytes())
            control, resource = obs["control"], obs["resource_trace"]
            endpoints = {"prefix": ([control["setup"], 0], [control["header"], 0]),
                         "cycle": ([control["header"], 0], [control["header"], 0]),
                         "suffix": ([control["header"], 0], resource["normal_returns"][0])}
            for name, indices in obs["resource_paths"].items():
                current, end = endpoints[name]
                for i in indices:
                    transition = resource["transitions"][i]
                    self.assertEqual(transition["source"], current)
                    current = transition["target"]
                self.assertEqual(current, end)
            self.assertTrue(any(resource["transitions"][i]["kind"] == "call"
                                for i in obs["resource_paths"]["cycle"]))

    def test_additional_returned_loan_call_counts_leaf_entry_and_return(self):
        doc = json.loads(CASES[0].read_bytes())
        body = block(doc, "body")
        call = copy.deepcopy(body["ops"][0])
        for out in call["out"]: out["name"] = "extra_" + out["name"]
        ends = [{"op": "loan.end", "args": [out["name"]], "out": [], "attrs": {}}
                for out in reversed(call["out"])]
        body["ops"][-1:-1] = [call, *ends]
        obs = capture(raw(doc))
        self.assertEqual((obs["ticks"]["base"], obs["ticks"]["period"]), (15, 30))
        self.assertEqual(len(obs["ticks"]["called_leaves"]), 2)
        modeled_calls = [row for row in obs["metered_projection"]["program"]["body"] if row["kind"] == "call"]
        self.assertEqual(len(modeled_calls), 2)
        self.assertEqual([len(row["body"]) for row in modeled_calls], [6, 6])
        result = execute_program(raw(doc), doc["exports"][0], [3, 19], max_steps=105)
        self.assertEqual(result["steps"], 105)

    def test_ordinary_core_accepts_but_control_observer_refuses_wrong_rank(self):
        def constant(d, name, value):
            next(op for op in block(d, "entry")["ops"] if op["out"] and op["out"][0]["name"] == name)["attrs"]["value"] = value
        def back(d, index, value): block(d, "body")["term"]["args"][index] = value
        mutations = [lambda d: constant(d, "e_zero", 1), lambda d: constant(d, "e_one", 0),
            lambda d: constant(d, "e_one", 2),
            lambda d: block(d, "body")["ops"][-1].__setitem__("op", "int.add.wrap"),
            lambda d: block(d, "body")["ops"][-1]["args"].reverse(),
            lambda d: block(d, "header")["ops"][0]["args"].reverse(),
            lambda d: back(d, 2, "b_remaining"), lambda d: back(d, 6, "b_one"),
            lambda d: back(d, 5, "b_zero"), lambda d: back(d, 5, "b_remaining_next"),
            lambda d: block(d, "entry")["term"]["args"].__setitem__(2, "e_zero"),
            lambda d: block(d, "header")["term"]["then"]["args"].__setitem__(2, "h_zero")]
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index):
                doc = json.loads(CASES[0].read_bytes())
                mutate(doc)
                verify_program(raw(doc))
                with self.assertRaises(ValueError): capture(raw(doc))

    def test_evidence_changes_are_reobserved_before_render(self):
        source = capture(CASES[0].read_bytes())
        mutations = [lambda d: d["ticks"].__setitem__("period", 1),
            lambda d: d["control"].__setitem__("word_bits", 32),
            lambda d: d["resource_paths"]["cycle"].pop(), lambda d: d.__setitem__("kernel_checked", True),
            lambda d: d["control_projection"]["program"]["backArguments"].__setitem__(2, 2),
            lambda d: d["control_projection"]["program"]["body"][-1].__setitem__("kind", "other"),
            lambda d: d["metered_projection"]["program"]["body"][0]["arguments"].__setitem__(0, 3),
            lambda d: d["metered_projection"]["program"]["body"][0]["returns"].reverse(),
            lambda d: d["metered_projection"]["program"]["finishArguments"].reverse(),
            lambda d: d["metered_projection"]["program"]["body"][0]["body"].pop()]
        for mutate in mutations:
            changed = copy.deepcopy(source)
            mutate(changed)
            with self.assertRaisesRegex(ValueError, "retained counter evidence"):
                render(changed)

    def test_qualified_diagnostic_inventory_rejects_omissions_duplicates_and_extra_axioms(self):
        rows = ["'HiaActualCountedLoopControl." + name + "' depends on axioms: [propext, Quot.sound]"
                for name in sorted(THEOREMS)]
        log = "\n".join(rows)
        self.assertEqual(set(dependencies(log)), THEOREMS)
        for changed in ("\n".join(rows[:-1]), log + "\n" + rows[0],
                        log.replace("Quot.sound", "unreviewedAuthority", 1), log + "\nsorryAx",
                        log + "\nproof.lean:1:0: error: rejected"):
            with self.assertRaises(ValueError): dependencies(changed)

    def test_source_closure_includes_actual_vm_original_resource_observer_and_new_model(self):
        self.assertTrue({"hepta/hia_program_runtime.py", "hepta/hia_program.py", "hepta/hia_opcodes.py",
            "tools/hia_capability_call_cfg_trace.py", "formal/HiaCapabilityCallCfg.lean",
            "formal/selected/HiaCountedLoopControl.lean", "tools/hia_counted_call_cfg.py",
            "formal/selected/HiaCountedControlBindings.lean", "tools/hia_counted_control_bindings.py",
            "tools/qualify_hia_counted_call_cfg.py", "tests/test_hia_counted_call_cfg.py",
            "formal/selected/HiaCountedMeteredControl.lean", "tools/hia_counted_metered_control.py",
            "tools/hia_counted_vm_observation.py", "tests/test_hia_counted_vm_observation.py"} <= set(SOURCE_FILES))

    def test_control_projection_keeps_actual_word_operands_and_simultaneous_edges(self):
        for path in CASES:
            observation = capture(path.read_bytes())
            projection, control = observation["control_projection"], observation["control"]
            program, slots = projection["program"], projection["ssa_slots"]
            self.assertEqual(program["counter"], slots[control["header"]][control["header_counter"]])
            self.assertEqual(program["backArguments"][program["counter"]],
                             slots[control["body"]][control["backedge_counter"]])
            decrement = program["body"][control["decrement_operation"]]
            self.assertEqual((decrement["kind"], decrement["left"], decrement["right"]),
                             ("subtract", slots[control["body"]][control["body_counter"]],
                              slots[control["body"]][control["body_one"]]))
            self.assertEqual(program["header"][0]["kind"], "less")
            for role in ("setup", "header", "body"):
                for row in program[role]:
                    source = row["source_instruction"]
                    self.assertEqual(row["outputs"], [slots[control[role]][v["name"]] for v in source["out"]])
                    if source["op"] == "call":
                        self.assertEqual(row["kind"], "other")
                        self.assertTrue(row["outputs"])

    def test_metered_projection_retains_original_leaf_arguments_returns_and_finish(self):
        for path in CASES:
            source = path.read_bytes()
            observed = capture(source)
            document = json.loads(observed["resource_trace"]["canonical_core_text"])
            functions = {function["name"]: function for function in document["functions"]}
            caller = functions[observed["resource_trace"]["function"]]
            blocks = {item["id"]: item for item in caller["blocks"]}
            projection, control = observed["control_projection"], observed["control"]
            program = observed["metered_projection"]["program"]
            for role in ("setup", "header", "body", "finish"):
                original = blocks[control[role]]
                self.assertEqual(len(program[role]), len(original["ops"]))
                slots = projection["ssa_slots"][original["id"]]
                for row, instruction in zip(program[role], original["ops"], strict=True):
                    if instruction["op"] != "call":
                        self.assertEqual(row["kind"], "scalar")
                        self.assertEqual(row["scalar"]["source_instruction"], instruction)
                        self.assertEqual(metered.operation_ticks(row), 1)
                        continue
                    self.assertEqual(row["kind"], "call")
                    leaf = functions[instruction["attrs"]["function"]]
                    self.assertEqual(row["source_leaf"], leaf)
                    self.assertEqual(row["arguments"], [slots[name] for name in instruction["args"]])
                    self.assertEqual(row["outputs"], [slots[value["name"]] for value in instruction["out"]])
                    self.assertEqual([item["source_instruction"] for item in row["body"]],
                                     leaf["blocks"][0]["ops"])
                    self.assertEqual(row["returns"], [row["callee_slots"][name]
                                     for name in leaf["blocks"][0]["term"]["values"]])
                    self.assertEqual(metered.operation_ticks(row), 3 + len(leaf["blocks"][0]["ops"]))
            header = blocks[control["header"]]
            self.assertEqual(program["finishArguments"],
                             [projection["ssa_slots"][header["id"]][name]
                              for name in header["term"]["else"]["args"]])
            self.assertFalse(observed["metered_projection"]["python_projection_or_evaluator_refinement_proved"])

    def test_binding_diagnostic_inventory_and_safe_natural_rendering(self):
        rows = ["'HiaCountedControlBindings." + name + "' depends on axioms: [propext, Quot.sound]"
                for name in sorted(bindings.MODEL_THEOREMS)]
        self.assertEqual(set(dependencies("\n".join(rows), prefix="HiaCountedControlBindings",
                                          expected=bindings.MODEL_THEOREMS)), bindings.MODEL_THEOREMS)
        for wrong in (True, -1, 1 << 64, "0\nrun_tac", 0.0):
            with self.assertRaises(ValueError): bindings.natural(wrong)
        for changed in (rows[:-1], rows + [rows[0]],
                        [row.replace("Quot.sound", "unreviewedAuthority") for row in rows]):
            with self.assertRaises(ValueError):
                dependencies("\n".join(changed), prefix="HiaCountedControlBindings",
                             expected=bindings.MODEL_THEOREMS)

    def test_retained_observations_and_negative_originals_reject_later_mutation(self):
        with tempfile.TemporaryDirectory() as temporary:
            output, retained = Path(temporary), {}
            retain_json(output / "observation.json", {"control": "observed"}, retained)
            retain_json(output / "actual-vm-observations.json", {"ticks": 72}, retained)
            retain_bytes(output / "broken-decrement.lean", b"after = before\n", retained)
            retain_json(output / "broken-decrement-process.json", {"returncode": 1}, retained)
            inventory = retained_inventory(output, retained)
            self.assertEqual(len(inventory), 4)
            for path, original in retained.items():
                with self.subTest(file=path.name):
                    path.write_bytes(original + b"changed")
                    with self.assertRaisesRegex(ValueError, "retained qualification evidence changed"):
                        retained_inventory(output, retained)
                    path.write_bytes(original)
            self.assertEqual(retained_inventory(output, retained), inventory)


if __name__ == "__main__":
    unittest.main()
