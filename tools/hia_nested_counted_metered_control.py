"""Reflect original acyclic call trees with every invocation/return tick.

The tree retains the admitted source call sites and simultaneous scalar
bindings. It does not expand the runtime program or claim a universal
refinement of the Python evaluator or resource checker.
"""
from __future__ import annotations

from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, require
from tools import hia_counted_control_bindings as bindings

MODEL_PATH = "formal/selected/HiaNestedCountedMeteredControl.lean"
MODEL_SHA256 = "a769181e59afbe5b0a6e845857f8118af63ce669e4693b0701ae0beb900a6788"
MODEL_THEOREMS = frozenset({
    "op_erases", "op_ticks", "run_erases", "run_ticks", "loop_erases",
    "loop_refines", "execution_add_prefix", "complete_cycle_count",
    "complete_refines", "complete_ticks", "missing_range_counterexample",
})
ACTUAL_THEOREMS = frozenset({
    "actual_metered_bindings_checked", "actual_metered_costs_checked",
    "actual_bound_metered_execution", "actual_metered_control_counts_and_ticks",
})


def capture(document, control, function_name, projection, source_ticks, callee_costs):
    require(canonical(projection) == canonical(bindings.capture(document, control, function_name)),
            "nested metered projection differs from the original scalar bindings")
    functions = {function["name"]: function for function in document["functions"]}
    function = functions[function_name]
    blocks = {block["id"]: block for block in function["blocks"]}
    require(blocks[control["setup"]]["params"] == function["params"],
            "nested root must bind the original public parameter order")
    cached, visiting = {}, set()

    def callee(name):
        require(name != function_name and name not in visiting,
                "recursive metered calls need a separate depth contract")
        if name in cached:
            return cached[name]
        visiting.add(name)
        selected = functions[name]
        require(len(selected["blocks"]) == 1, "nested callee needs one original block")
        block = selected["blocks"][0]
        require(block["id"] == selected["entry"] and block["params"] == selected["params"]
                and block["term"]["op"] == "ret", "nested callee entry or return differs")
        values = block["params"] + [value for op in block["ops"] for value in op["out"]]
        require(len({value["name"] for value in values}) == len(values),
                "nested callee needs unique original SSA slots")
        slots = {value["name"]: index for index, value in enumerate(values)}
        kinds = {value["name"]: value["type"] for value in values}
        rows = operations(name, block, slots, kinds)
        body_ticks = sum(operation_ticks(row) for row in rows)
        require(callee_costs[name] == {"entry": 1, "body": body_ticks,
                                     "return": 1, "total": 1 + body_ticks + 1},
                "nested callee costs differ from original frame accounting")
        cached[name] = selected, slots, kinds, rows
        visiting.remove(name)
        return cached[name]

    def operations(owner, block, slots, kinds):
        rows = []
        for row in bindings.operations(block, slots, kinds):
            source = row["source_instruction"]
            if source["op"] != "call":
                rows.append({"kind": "scalar", "scalar": row})
                continue
            require(row["kind"] == "other", "nested call scalar footprint differs")
            selected, child_slots, child_kinds, child_rows = callee(source["attrs"]["function"])
            returned = selected["blocks"][0]["term"]["values"]
            require(len(source["args"]) == len(selected["params"])
                    and len(row["outputs"]) == len(returned),
                    "nested call original argument or return arity differs")
            rows.append({
                "kind": "call", "outputs": row["outputs"],
                "arguments": [slots[name] for name in source["args"]],
                "body": child_rows, "returns": [child_slots[name] for name in returned],
                "caller_function": owner, "caller_block": block["id"],
                "caller_operation": row["source_operation"], "callee": selected["name"],
                "source_instruction": source, "source_callee": selected,
                "callee_slots": child_slots, "callee_types": child_kinds,
            })
        return rows

    program = {}
    for role in ("setup", "header", "body", "finish"):
        block = blocks[control[role]]
        slots, kinds = projection["ssa_slots"][block["id"]], projection["ssa_types"][block["id"]]
        rows = operations(function_name, block, slots, kinds)
        require(role == "body" or all(row["kind"] == "scalar" for row in rows),
                "nested counted calls must remain in the cycle body")
        if role != "finish":
            erased = [row["scalar"] if row["kind"] == "scalar" else {
                "kind": "other", "outputs": row["outputs"],
                "source_instruction": row["source_instruction"],
                "source_operation": row["caller_operation"],
            } for row in rows]
            require(canonical(erased) == canonical(projection["program"][role]),
                    "nested call erasure differs from the original checked scalar projection")
        program[role] = rows
    require(set(cached) == set(callee_costs), "nested metered source omitted a reachable callee")
    header, finish = blocks[control["header"]], blocks[control["finish"]]
    exit_edge = header["term"]["else"]
    require(exit_edge["target"] == finish["id"] and len(exit_edge["args"]) == len(finish["params"]),
            "nested finish requires the original simultaneous false edge")
    program["finishArguments"] = [projection["ssa_slots"][header["id"]][name]
                                  for name in exit_edge["args"]]
    costs = {role: sum(operation_ticks(row) for row in program[role])
             for role in ("setup", "header", "body", "finish")}
    base = 1 + costs["setup"] + 1 + costs["header"] + 1 + costs["finish"] + 1
    period = costs["header"] + 1 + costs["body"] + 1
    require((base, period) == (source_ticks["base"], source_ticks["period"]),
            "nested metered costs differ from original VM events")
    return {
        "schema": "hepta.hia.nested-counted-metered-control-projection.v1", "program": program,
        "normal_completion_assumed": True,
        "call_binding": "original recursive frame bodies and simultaneous argument/return scalar projections",
        "all_original_call_entry_and_return_ticks_retained": True,
        "python_projection_or_evaluator_refinement_proved": False,
        "heap_or_allocation_success_proved": False,
        "static_resource_walk_kernel_checked": False,
    }


def operation_ticks(row):
    require(row["kind"] in {"scalar", "call"}, "nested metered opcode differs")
    return 1 if row["kind"] == "scalar" else 1 + 1 + sum(operation_ticks(item) for item in row["body"]) + 1


def operations(rows):
    result = ".nil"
    for row in reversed(rows):
        result = ".cons (" + operation(row) + ") (" + result + ")"
    return result


def operation(row):
    if row["kind"] == "scalar":
        return ".scalar (" + bindings.operation(row["scalar"]) + ")"
    require(row["kind"] == "call", "nested metered opcode differs")
    return ".call " + " ".join((
        bindings.naturals(row["outputs"]), bindings.naturals(row["arguments"]),
        "(" + operations(row["body"]) + ")", bindings.naturals(row["returns"]),
    ))


def program_lines(projection, base, period):
    program = projection["program"]
    lines = ["def observedMeteredProgram : HiaNestedCountedMeteredControl.Program := {",
             "  control := observedControlProgram"]
    for name in ("setup", "header", "body", "finish"):
        lines.append("  " + name + " := " + operations(program[name]))
    lines += [
        "  finishArguments := " + bindings.naturals(program["finishArguments"]), "}",
        "theorem actual_metered_bindings_checked :",
        "    HiaNestedCountedMeteredControl.Aligned observedMeteredProgram := by",
        "  unfold HiaNestedCountedMeteredControl.Aligned", "  decide",
        "theorem actual_metered_costs_checked :",
        "    observedMeteredProgram.base = " + bindings.natural(base) + " ∧",
        "    observedMeteredProgram.period = " + bindings.natural(period) + " := by decide",
    ]
    return lines


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed nested metered model changed")
    source = raw.decode("utf-8")
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCountedControlBindings\n"):
        require(source.count(imported) == 1, "nested metered model import differs")
        source = source.replace(imported, "")
    return source


def final_theorems(modulus, base, period):
    prefix = "HiaNestedCountedMeteredControl."
    env = "HiaCountedControlBindings.Env"
    return [
        "theorem actual_bound_metered_execution {count ticks : Nat} {inputs after : " + env + "}",
        f"    (bounded : inputs observedControlProgram.inputCounter < {modulus})",
        f"    (run : {prefix}Complete observedMeteredProgram {modulus} inputs after count ticks) :",
        f"    HiaCountedLoopControl.Execution {modulus} {base} {period}",
        "      (inputs observedControlProgram.inputCounter) ticks := by",
        "  have execution := " + prefix + "complete_refines actual_metered_bindings_checked",
        "    actual_control_bindings_checked bounded run",
        "  simpa only [actual_metered_costs_checked.1, actual_metered_costs_checked.2] using execution",
        "theorem actual_metered_control_counts_and_ticks {count ticks : Nat}",
        "    {inputs after : " + env + "}",
        f"    (bounded : inputs observedControlProgram.inputCounter < {modulus})",
        f"    (run : {prefix}Complete observedMeteredProgram {modulus} inputs after count ticks) :",
        "    count = inputs observedControlProgram.inputCounter ∧",
        f"    ticks = {base} + inputs observedControlProgram.inputCounter * {period} := by",
        "  exact ⟨" + prefix + "complete_cycle_count actual_metered_bindings_checked",
        "    actual_control_bindings_checked bounded run,",
        "    HiaCountedLoopControl.execution_ticks (actual_bound_metered_execution bounded run)⟩",
    ]
