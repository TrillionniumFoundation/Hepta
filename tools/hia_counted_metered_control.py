"""Reflect normally completed instructions, noncalling leaves and exact tick costs.

This is a source-bound normal scalar/call projection. Heap operations retain
only declared scalar output footprints. The Python exporter and evaluator do
not gain a universal refinement theorem from the emitted Lean declarations.
"""
from __future__ import annotations

from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, require
from tools import hia_counted_control_bindings as bindings

MODEL_PATH = "formal/selected/HiaCountedMeteredControl.lean"
MODEL_SHA256 = "61741d8749828a881bb86a9c0ee3e2200a501b514936e87b459fdb46559094a6"
MODEL_THEOREMS = frozenset({
    "op_erases", "op_ticks", "run_erases", "run_ticks", "loop_erases",
    "loop_refines", "execution_add_prefix", "complete_cycle_count",
    "complete_refines", "complete_ticks", "missing_range_counterexample",
})
ACTUAL_THEOREMS = frozenset({
    "actual_metered_bindings_checked", "actual_metered_costs_checked",
    "actual_bound_metered_execution", "actual_metered_control_ticks_and_resource_return",
})


def capture(document, control, function_name, projection, source_ticks):
    require(canonical(projection) == canonical(bindings.capture(document, control, function_name)),
            "metered control projection differs from original scalar bindings")
    functions = {function["name"]: function for function in document["functions"]}
    function = functions[function_name]
    blocks = {block["id"]: block for block in function["blocks"]}
    require(blocks[control["setup"]]["params"] == function["params"],
            "metered root entry must bind the actual public parameter order")
    calls = []

    def operations(role):
        block = blocks[control[role]]
        slots, kinds = projection["ssa_slots"][block["id"]], projection["ssa_types"][block["id"]]
        scalar_rows = bindings.operations(block, slots, kinds)
        if role in {"setup", "header", "body"}:
            require(canonical(scalar_rows) == canonical(projection["program"][role]),
                    "metered instruction erasure differs from the checked scalar projection")
        result = []
        for row in scalar_rows:
            source = row["source_instruction"]
            if source["op"] != "call":
                result.append({"kind": "scalar", "scalar": row})
                continue
            require(role == "body" and row["kind"] == "other",
                    "metered normal calls must be body instructions with declared output slots")
            leaf = functions[source["attrs"]["function"]]
            require(len(leaf["blocks"]) == 1, "metered call requires one actual leaf block")
            body = leaf["blocks"][0]
            require(body["id"] == leaf["entry"] and body["params"] == leaf["params"]
                    and body["term"]["op"] == "ret"
                    and all(operation["op"] != "call" for operation in body["ops"]),
                    "metered leaf must bind its actual parameters and return without nested calls")
            values = body["params"] + [value for operation in body["ops"] for value in operation["out"]]
            require(len({value["name"] for value in values}) == len(values),
                    "metered leaf needs unique actual SSA slots")
            leaf_slots = {value["name"]: index for index, value in enumerate(values)}
            leaf_types = {value["name"]: value["type"] for value in values}
            require(len(source["args"]) == len(leaf["params"])
                    and len(row["outputs"]) == len(body["term"]["values"]),
                    "metered call argument or return arity differs")
            call = {
                "kind": "call", "outputs": row["outputs"],
                "arguments": [slots[name] for name in source["args"]],
                "body": bindings.operations(body, leaf_slots, leaf_types),
                "returns": [leaf_slots[name] for name in body["term"]["values"]],
                "caller_operation": row["source_operation"], "callee": leaf["name"],
                "source_instruction": source, "source_leaf": leaf,
                "callee_slots": leaf_slots, "callee_types": leaf_types,
            }
            result.append(call)
            calls.append({
                "caller_operation": call["caller_operation"], "callee": call["callee"],
                "invocation_ticks": 1, "body_ticks": len(call["body"]), "return_ticks": 1,
            })
        return result

    program = {role: operations(role) for role in ("setup", "header", "body", "finish")}
    header, finish = blocks[control["header"]], blocks[control["finish"]]
    exit_arguments = header["term"]["else"]["args"]
    require(header["term"]["else"]["target"] == finish["id"]
            and len(exit_arguments) == len(finish["params"]),
            "metered finish needs the actual simultaneous false edge")
    program["finishArguments"] = [projection["ssa_slots"][header["id"]][name] for name in exit_arguments]
    require(canonical(calls) == canonical(source_ticks["called_leaves"]),
            "metered call occurrences differ from the original source tick inventory")
    costs = {role: sum(operation_ticks(row) for row in program[role])
             for role in ("setup", "header", "body", "finish")}
    base = 1 + costs["setup"] + 1 + costs["header"] + 1 + costs["finish"] + 1
    period = costs["header"] + 1 + costs["body"] + 1
    require((base, period) == (source_ticks["base"], source_ticks["period"]),
            "metered source costs differ from original VM event accounting")
    return {
        "schema": "hepta.hia.counted-metered-control-projection.v1", "program": program,
        "normal_completion_assumed": True,
        "call_binding": "simultaneous argument and returned scalar projections; resources use the original call certificates",
        "python_projection_or_evaluator_refinement_proved": False,
        "heap_or_allocation_success_proved": False,
    }


def operation_ticks(row):
    require(row["kind"] in {"scalar", "call"}, "metered opcode differs")
    return 1 if row["kind"] == "scalar" else 1 + 1 + len(row["body"]) + 1


def operation(row):
    if row["kind"] == "scalar":
        return ".scalar (" + bindings.operation(row["scalar"]) + ")"
    require(row["kind"] == "call", "metered opcode differs")
    body = "[" + ", ".join(bindings.operation(item) for item in row["body"]) + "]"
    return ".call " + " ".join((
        bindings.naturals(row["outputs"]), bindings.naturals(row["arguments"]),
        body, bindings.naturals(row["returns"]),
    ))


def program_lines(projection, base, period):
    program = projection["program"]
    lines = ["def observedMeteredProgram : HiaCountedMeteredControl.Program := {",
             "  control := observedControlProgram"]
    for name in ("setup", "header", "body", "finish"):
        lines.append("  " + name + " := [" + ", ".join(operation(row) for row in program[name]) + "]")
    lines += [
        "  finishArguments := " + bindings.naturals(program["finishArguments"]), "}",
        "theorem actual_metered_bindings_checked :",
        "    HiaCountedMeteredControl.Aligned observedMeteredProgram := by",
        "  unfold HiaCountedMeteredControl.Aligned",
        "  decide",
        "theorem actual_metered_costs_checked :",
        "    observedMeteredProgram.base = " + bindings.natural(base) + " ∧",
        "    observedMeteredProgram.period = " + bindings.natural(period) + " := by decide",
    ]
    return lines


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed normal metered model changed")
    source = raw.decode("utf-8")
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCountedControlBindings\n"):
        require(source.count(imported) == 1, "normal metered model import differs")
        source = source.replace(imported, "")
    return source


def final_theorems(modulus, base, period, graph_cost, entry_node, final_node, prefix, cycle, suffix):
    qualified = "HiaCountedMeteredControl."
    env = "HiaCountedControlBindings.Env"
    return [
        "theorem actual_bound_metered_execution {count ticks : Nat} {inputs after : " + env + "}",
        f"    (bounded : inputs observedControlProgram.inputCounter < {modulus})",
        f"    (run : {qualified}Complete observedMeteredProgram {modulus} inputs after count ticks) :",
        f"    Execution {modulus} {base} {period} (inputs observedControlProgram.inputCounter) ticks := by",
        "  have execution := " + qualified + "complete_refines actual_metered_bindings_checked",
        "    actual_control_bindings_checked bounded run",
        "  simpa only [actual_metered_costs_checked.1, actual_metered_costs_checked.2] using execution",
        "theorem actual_metered_control_ticks_and_resource_return {count ticks : Nat}",
        "    {inputs after : " + env + "}",
        f"    (bounded : inputs observedControlProgram.inputCounter < {modulus})",
        f"    (run : {qualified}Complete observedMeteredProgram {modulus} inputs after count ticks) :",
        "    count = inputs observedControlProgram.inputCounter ∧",
        f"    Execution {modulus} {base} {period} (inputs observedControlProgram.inputCounter) ticks ∧",
        f"    ticks = {base} + inputs observedControlProgram.inputCounter * {period} ∧",
        f"    Walk observedGraph {graph_cost} {entry_node} {final_node} ∧",
        f"    Safe {final_node}.caps ∧ {final_node}.caps = [] := by",
        "  have execution := actual_bound_metered_execution bounded run",
        f"  have walk := walk_append (walk_append {prefix} (repeat_cycle {cycle} count)) {suffix}",
        "  refine ⟨" + qualified + "complete_cycle_count actual_metered_bindings_checked",
        "    actual_control_bindings_checked bounded run, execution, execution_ticks execution, walk, ?_, ?_⟩",
        "  · exact walk_safe actual_call_cfg_transitions_refine walk initial_safe",
        "  · rfl",
    ]
