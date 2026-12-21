"""Reflect original acyclic call trees with every invocation/return tick.

The tree retains the admitted source call sites and simultaneous scalar
bindings. It does not expand the runtime program or claim a universal
refinement of the Python evaluator or resource checker.
"""
from __future__ import annotations

from hashlib import sha256

from tools.hia_capability_trace import ROOT, canonical, require
from tools import hia_counted_control_bindings as bindings
from tools.hia_branch_callee_shape import branch_blocks

MODEL_PATH = "formal/selected/HiaBranchCalleeMeteredControl.lean"
MODEL_SHA256 = "069578a66bbbfd8da2131cdb1cb8847953962c357f442cc3c5f5d9ba4fdb5871"
MODEL_THEOREMS = frozenset({
    "op_erases", "op_ticks", "run_erases", "run_ticks", "frame_ticks", "loop_erases",
    "loop_refines", "execution_add_prefix", "complete_cycle_count",
    "complete_refines", "complete_ticks", "missing_range_counterexample",
})
ACTUAL_THEOREMS = frozenset({
    "actual_metered_bindings_checked", "actual_metered_costs_checked",
    "actual_bound_metered_execution", "actual_metered_control_counts_and_ticks",
})


def capture(document, control, function_name, projection, source_ticks, callee_costs):
    require(canonical(projection) == canonical(bindings.capture(document, control, function_name)),
            "branch callee metered projection differs from the original scalar bindings")
    functions = {function["name"]: function for function in document["functions"]}
    function = functions[function_name]
    blocks = {block["id"]: block for block in function["blocks"]}
    require(blocks[control["setup"]]["params"] == function["params"],
            "branch callee root must bind the original public parameter order")
    cached, visiting = {}, set()

    def callee(name):
        require(name != function_name and name not in visiting,
                "recursive metered calls need a separate depth contract")
        if name in cached:
            return cached[name]
        visiting.add(name)
        selected = functions[name]
        ordered = branch_blocks(selected)
        segments = {}
        for block in ordered:
            values = block["params"] + [value for op in block["ops"] for value in op["out"]]
            slots = {value["name"]: index for index, value in enumerate(values)}
            kinds = {value["name"]: value["type"] for value in values}
            rows = operations(name, block, slots, kinds)
            term = block["term"]
            segment = {"block": block["id"], "source_block": block, "slots": slots,
                       "types": kinds, "body": rows, "term": term["op"]}
            if term["op"] == "jump":
                segment.update(arguments=[slots[value] for value in term["args"]], target=term["target"])
            elif term["op"] == "branch":
                segment.update(condition=slots[term["cond"]],
                    true_arguments=[slots[value] for value in term["then"]["args"]],
                    false_arguments=[slots[value] for value in term["else"]["args"]],
                    true_target=term["then"]["target"], false_target=term["else"]["target"])
            else:
                require(term["op"] == "ret", "branch callee left its selected source path")
                segment["returns"] = [slots[value] for value in term["values"]]
            segments[block["id"]] = segment
        descriptions, balances = {}, {}

        def project(block_name):
            row = dict(segments[block_name])
            suffix = 0
            if row["term"] == "jump":
                row["rest"] = project(row["target"])
                suffix = frame_ticks(row["rest"])
            elif row["term"] == "branch":
                row["when_true"], row["when_false"] = project(row["true_target"]), project(row["false_target"])
                positive, negative = frame_ticks(row["when_true"]), frame_ticks(row["when_false"])
                require(positive == negative, "reflected branch arms have different original tick costs")
                balances[block_name] = {"block": block_name, "then_ticks": positive,
                                        "else_ticks": negative, "equal": True}
                suffix = positive
            descriptions[block_name] = {"block": block_name, "terminator": row["term"],
                "body": sum(operation_ticks(op) for op in row["body"]),
                "terminator_ticks": 1, "selected_suffix_ticks": suffix}
            return row

        projected = project(selected["entry"])
        total = frame_ticks(projected)
        require(set(descriptions) == set(segments), "reflected metered frame omitted a source arm")
        expected = {"entry": 1, "frame_ticks": total, "total": 1 + total,
                    "blocks": [descriptions[block["id"]] for block in ordered],
                    "branch_balances": [balances[block["id"]] for block in ordered if block["id"] in balances]}
        require(canonical(callee_costs[name]) == canonical(expected),
                "branch callee costs differ from original operations and every terminator")
        cached[name] = selected, projected
        visiting.remove(name)
        return cached[name]

    def operations(owner, block, slots, kinds):
        rows = []
        for row in bindings.operations(block, slots, kinds):
            source = row["source_instruction"]
            if source["op"] != "call":
                rows.append({"kind": "scalar", "scalar": row})
                continue
            require(row["kind"] == "other", "branch callee call scalar footprint differs")
            selected, projected = callee(source["attrs"]["function"])
            require(len(source["args"]) == len(selected["params"])
                    and len(row["outputs"]) == len(selected["returns"]),
                    "branch callee call original argument or return arity differs")
            rows.append({
                "kind": "call", "outputs": row["outputs"],
                "arguments": [slots[name] for name in source["args"]],
                "frame": projected,
                "caller_function": owner, "caller_block": block["id"],
                "caller_operation": row["source_operation"], "callee": selected["name"],
                "source_instruction": source, "source_callee": selected,
            })
        return rows

    program = {}
    for role in ("setup", "header", "body", "finish"):
        block = blocks[control[role]]
        slots, kinds = projection["ssa_slots"][block["id"]], projection["ssa_types"][block["id"]]
        rows = operations(function_name, block, slots, kinds)
        require(role == "body" or all(row["kind"] == "scalar" for row in rows),
                "branch callee counted calls must remain in the cycle body")
        if role != "finish":
            erased = [row["scalar"] if row["kind"] == "scalar" else {
                "kind": "other", "outputs": row["outputs"],
                "source_instruction": row["source_instruction"],
                "source_operation": row["caller_operation"],
            } for row in rows]
            require(canonical(erased) == canonical(projection["program"][role]),
                    "branch callee call erasure differs from the original checked scalar projection")
        program[role] = rows
    require(set(cached) == set(callee_costs), "branch callee metered source omitted a reachable callee")
    header, finish = blocks[control["header"]], blocks[control["finish"]]
    exit_edge = header["term"]["else"]
    require(exit_edge["target"] == finish["id"] and len(exit_edge["args"]) == len(finish["params"]),
            "branch callee finish requires the original simultaneous false edge")
    program["finishArguments"] = [projection["ssa_slots"][header["id"]][name]
                                  for name in exit_edge["args"]]
    costs = {role: sum(operation_ticks(row) for row in program[role])
             for role in ("setup", "header", "body", "finish")}
    base = 1 + costs["setup"] + 1 + costs["header"] + 1 + costs["finish"] + 1
    period = costs["header"] + 1 + costs["body"] + 1
    require((base, period) == (source_ticks["base"], source_ticks["period"]),
            "branch callee metered costs differ from original VM events")
    return {
        "schema": "hepta.hia.branch-callee-metered-control-projection.v1", "program": program,
        "normal_completion_assumed": True,
        "call_binding": "original nested frames, Boolean-selected simultaneous block transfers, and simultaneous returned values",
        "all_original_call_entry_branch_jump_and_return_ticks_retained": True,
        "both_source_arms_reflected_and_balanced": True, "unselected_arms_charged": False,
        "python_projection_or_evaluator_refinement_proved": False,
        "heap_or_allocation_success_proved": False,
        "static_resource_walk_kernel_checked": False,
    }


def operation_ticks(row):
    require(row["kind"] in {"scalar", "call"}, "branch callee metered opcode differs")
    return 1 if row["kind"] == "scalar" else 1 + 1 + frame_ticks(row["frame"])


def operations(rows):
    result = ".nil"
    for row in reversed(rows):
        result = ".cons (" + operation(row) + ") (" + result + ")"
    return result


def operation(row):
    if row["kind"] == "scalar":
        return ".scalar (" + bindings.operation(row["scalar"]) + ")"
    require(row["kind"] == "call", "branch callee metered opcode differs")
    return ".call " + " ".join((bindings.naturals(row["outputs"]),
        bindings.naturals(row["arguments"]), "(" + frame(row["frame"]) + ")"))


def frame_ticks(node):
    base = 1 + sum(operation_ticks(op) for op in node["body"])
    if node["term"] == "ret":
        return base
    if node["term"] == "jump":
        return base + frame_ticks(node["rest"])
    require(node["term"] == "branch", "reflected frame has an unsupported terminator")
    positive, negative = frame_ticks(node["when_true"]), frame_ticks(node["when_false"])
    require(positive == negative, "reflected branch arms have different original tick costs")
    return base + positive


def frame(node):
    frame_ticks(node)
    body = "(" + operations(node["body"]) + ")"
    if node["term"] == "ret":
        return ".finish " + body + " " + bindings.naturals(node["returns"])
    if node["term"] == "jump":
        return ".jump " + body + " " + bindings.naturals(node["arguments"]) + " (" + frame(node["rest"]) + ")"
    return ".branch " + body + " " + bindings.natural(node["condition"]) + " " + \
        bindings.naturals(node["true_arguments"]) + " (" + frame(node["when_true"]) + ") " + \
        bindings.naturals(node["false_arguments"]) + " (" + frame(node["when_false"]) + ")"



def program_lines(projection, base, period):
    program = projection["program"]
    lines = ["def observedMeteredProgram : HiaBranchCalleeMeteredControl.Program := {",
             "  control := observedControlProgram"]
    for name in ("setup", "header", "body", "finish"):
        lines.append("  " + name + " := " + operations(program[name]))
    lines += [
        "  finishArguments := " + bindings.naturals(program["finishArguments"]), "}",
        "theorem actual_metered_bindings_checked :",
        "    HiaBranchCalleeMeteredControl.Aligned observedMeteredProgram := by",
        "  unfold HiaBranchCalleeMeteredControl.Aligned", "  decide",
        "theorem actual_metered_costs_checked :",
        "    observedMeteredProgram.base = " + bindings.natural(base) + " ∧",
        "    observedMeteredProgram.period = " + bindings.natural(period) + " := by decide",
    ]
    return lines


def model_source():
    raw = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw).hexdigest() == MODEL_SHA256, "reviewed branch callee metered model changed")
    source = raw.decode("utf-8")
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCountedControlBindings\n"):
        require(source.count(imported) == 1, "branch callee metered model import differs")
        source = source.replace(imported, "")
    return source


def final_theorems(modulus, base, period):
    prefix = "HiaBranchCalleeMeteredControl."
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
