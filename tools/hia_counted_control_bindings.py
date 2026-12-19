"""Reflect original scalar operations and simultaneous edges into Lean.

The projection retains every caller instruction's output footprint. Only
unsigned word constants/subtraction and the unsigned comparison get concrete
scalar semantics; other normal operations may choose their outputs freely.
"""
from __future__ import annotations

from hashlib import sha256

from tools.hia_capability_trace import ROOT, require

MODEL_PATH = "formal/selected/HiaCountedControlBindings.lean"
MODEL_SHA256 = "a48da5a34b71bbb1657adc79a28463a2a442c093daf93444a89206b9b37242a7"
MODEL_THEOREMS = frozenset({
    "input_sound", "symbolic_step_sound", "symbolic_run_sound", "transfer_sound",
    "setup_invariant", "cycle_refines", "exit_zero", "cycles_refine",
    "completed_cycles", "complete_from_input",
})


def capture(document, control, function_name):
    function = next(fn for fn in document["functions"] if fn["name"] == function_name)
    blocks = {block["id"]: block for block in function["blocks"]}
    ordinals = {name: index for index, name in enumerate(blocks)}
    names, types = {}, {}
    for name, block in blocks.items():
        values = block["params"] + [value for op in block["ops"] for value in op["out"]]
        require(len({v["name"] for v in values}) == len(values), "scalar projection needs unique SSA slots")
        names[name] = {value["name"]: index for index, value in enumerate(values)}
        types[name] = {value["name"]: value["type"] for value in values}

    def operations(block):
        slots, kinds = names[block["id"]], types[block["id"]]
        result = []
        for index, op in enumerate(block["ops"]):
            outputs = [slots[value["name"]] for value in op["out"]]
            row = {"source_operation": index, "source_instruction": op, "kind": "other", "outputs": outputs}
            if (op["op"] == "const" and len(op["out"]) == 1 and op["out"][0]["type"] == "usize"
                    and op["args"] == [] and set(op["attrs"]) == {"value"}
                    and type(op["attrs"]["value"]) is int and 0 <= op["attrs"]["value"] < 1 << 64):
                row.update(kind="literal", destination=outputs[0], value=op["attrs"]["value"])
            elif (op["op"] in {"int.sub.wrap", "compare.lt"} and op["attrs"] == {}
                    and len(op["args"]) == 2 and all(kinds[arg] == "usize" for arg in op["args"])
                    and len(op["out"]) == 1
                    and op["out"][0]["type"] == ("usize" if op["op"] == "int.sub.wrap" else "bool")):
                row.update(kind="subtract" if op["op"] == "int.sub.wrap" else "less",
                           destination=outputs[0], left=slots[op["args"][0]], right=slots[op["args"][1]])
            result.append(row)
        return result

    setup, header, body, finish = (blocks[control[name]] for name in ("setup", "header", "body", "finish"))
    setup_slots, header_slots, body_slots = (names[block["id"]] for block in (setup, header, body))
    program = {
        "inputArity": len(function["params"]), "inputCounter": setup_slots[control["counter_parameter"]],
        "setupBlock": ordinals[setup["id"]], "headerBlock": ordinals[header["id"]],
        "bodyBlock": ordinals[body["id"]], "finishBlock": ordinals[finish["id"]],
        "setupTarget": ordinals[setup["term"]["target"]],
        "positiveTarget": ordinals[header["term"]["then"]["target"]],
        "negativeTarget": ordinals[header["term"]["else"]["target"]],
        "backTarget": ordinals[body["term"]["target"]],
        "headerArity": len(header["params"]), "bodyArity": len(body["params"]),
        "counter": header_slots[control["header_counter"]], "zero": header_slots[control["header_zero"]],
        "one": header_slots[control["header_one"]], "condition": header_slots[header["term"]["cond"]],
        "setup": operations(setup), "header": operations(header), "body": operations(body),
        "setupArguments": [setup_slots[arg] for arg in setup["term"]["args"]],
        "forwardArguments": [header_slots[arg] for arg in header["term"]["then"]["args"]],
        "backArguments": [body_slots[arg] for arg in body["term"]["args"]],
    }
    return {"schema": "hepta.hia.counted-control-binding-projection.v1", "program": program,
            "block_ordinals": ordinals, "ssa_slots": names, "ssa_types": types,
            "other_operations": "normal scalar projection can change only declared output slots",
            "python_projection_or_evaluator_refinement_proved": False}


def natural(value):
    require(type(value) is int and 0 <= value < 1 << 64, "reflected natural is outside the reviewed bound")
    return str(value)


def naturals(values):
    require(type(values) is list, "reflected argument list differs")
    return "[" + ", ".join(natural(value) for value in values) + "]"


def operation(row):
    kind = row["kind"]
    require(kind in {"literal", "subtract", "less", "other"}, "reflected opcode differs")
    if kind == "other":
        return ".other " + naturals(row["outputs"])
    arguments = [row["destination"], row["value"]] if kind == "literal" else [
        row["destination"], row["left"], row["right"]]
    return "." + kind + " " + " ".join(natural(value) for value in arguments)


def program_lines(projection):
    program = projection["program"]
    lines = ["def observedControlProgram : HiaCountedControlBindings.Program := {"]
    for name, value in program.items():
        if name in {"setup", "header", "body"}:
            rendered = "[" + ", ".join(operation(row) for row in value) + "]"
        elif name in {"setupArguments", "forwardArguments", "backArguments"}:
            rendered = naturals(value)
        else:
            rendered = natural(value)
        lines.append("  " + name + " := " + rendered)
    return lines + ["}", "theorem actual_control_bindings_checked :",
                    "    HiaCountedControlBindings.Accepted observedControlProgram := by",
                    "  unfold HiaCountedControlBindings.Accepted HiaCountedControlBindings.Shape",
                    "  decide"]


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed scalar binding model changed")
    source = raw.decode("utf-8")
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCountedLoopControl\n"):
        require(source.count(imported) == 1, "scalar binding model import differs")
        source = source.replace(imported, "")
    return source


def final_theorems(modulus, graph_cost, entry_node, final_node, prefix, cycle, suffix):
    qualified = "HiaCountedControlBindings."
    return [
        "theorem actual_bound_cycle_refines {before after : " + qualified + "Env}",
        f"    (invariant : {qualified}Invariant observedControlProgram {modulus} before)",
        f"    (cycle : {qualified}Cycle observedControlProgram {modulus} before after) :",
        f"    {qualified}Invariant observedControlProgram {modulus} after ∧",
        f"    HiaCountedLoopControl.Step {modulus} (before observedControlProgram.counter)",
        "      (after observedControlProgram.counter) :=",
        "  " + qualified + "cycle_refines actual_control_bindings_checked invariant cycle",
        "theorem actual_bound_exit_zero {before : " + qualified + "Env}",
        f"    (invariant : {qualified}Invariant observedControlProgram {modulus} before)",
        f"    (finished : {qualified}Exit observedControlProgram {modulus} before) :",
        "    before observedControlProgram.counter = 0 :=",
        "  " + qualified + "exit_zero actual_control_bindings_checked invariant finished",
        "theorem actual_bound_complete_cycle_count {count : Nat} {inputs header after : " + qualified + "Env}",
        f"    (bounded : inputs observedControlProgram.inputCounter < {modulus})",
        f"    (setup : {qualified}Setup observedControlProgram {modulus} inputs header)",
        f"    (cycles : {qualified}Cycles observedControlProgram {modulus} count header after)",
        f"    (finished : {qualified}Exit observedControlProgram {modulus} after) :",
        "    count = inputs observedControlProgram.inputCounter :=",
        "  " + qualified + "complete_from_input actual_control_bindings_checked bounded setup cycles finished",
        "theorem actual_bound_control_and_resource_return {count : Nat} {inputs header after : " + qualified + "Env}",
        f"    (bounded : inputs observedControlProgram.inputCounter < {modulus})",
        f"    (setup : {qualified}Setup observedControlProgram {modulus} inputs header)",
        f"    (cycles : {qualified}Cycles observedControlProgram {modulus} count header after)",
        f"    (finished : {qualified}Exit observedControlProgram {modulus} after) :",
        "    count = inputs observedControlProgram.inputCounter ∧",
        f"    Walk observedGraph {graph_cost} {entry_node} {final_node} ∧",
        f"    Safe {final_node}.caps ∧ {final_node}.caps = [] := by",
        f"  have walk := walk_append (walk_append {prefix} (repeat_cycle {cycle} count)) {suffix}",
        "  refine ⟨actual_bound_complete_cycle_count bounded setup cycles finished, walk, ?_, ?_⟩",
        "  · exact walk_safe actual_call_cfg_transitions_refine walk initial_safe",
        "  · rfl",
    ]
