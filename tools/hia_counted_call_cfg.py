"""Source-bound positive counter obligations over admitted returned-loan CFGs.

This observer retains the ordinary resource proof and checks scalar control
bindings separately. It changes no Core acceptance rule or execution authority.
"""
from __future__ import annotations

from hashlib import sha256
import json

from tools.hia_capability_trace import ROOT, canonical, identity, require
from tools.hia_capability_call_cfg_trace import capture as capture_resources
from tools.hia_capability_call_cfg_trace import render as render_resources
from tools import hia_counted_control_bindings as bindings
from tools import hia_counted_metered_control as metered

PROFILE = "reference-core-v8-counted-call-cfg-control-v2"
MODEL_PATH = "formal/selected/HiaCountedLoopControl.lean"
MODEL_SHA256 = "0132ea66ec3fad30717f4f1d87b0c82dabf6ec4ccb105ca7b4ce6d1d7d9ffeeb"
THEOREMS = frozenset({
    "actual_positive_counter_decreases", "actual_counter_prefix_bounded",
    "actual_completed_cycle_count", "actual_no_infinite_positive_cycles",
    "actual_normal_tick_count", "actual_normal_control_and_resource_return",
    "actual_control_bindings_checked", "actual_bound_cycle_refines", "actual_bound_exit_zero",
    "actual_bound_complete_cycle_count", "actual_bound_control_and_resource_return",
    *metered.ACTUAL_THEOREMS,
})


def _types(block):
    return {value["name"]: value["type"] for value in block["params"] +
            [value for op in block["ops"] for value in op["out"]]}


def _binding(edge, target):
    require(len(edge["args"]) == len(target["params"]), "counter edge arity differs")
    return {param["name"]: value for param, value in zip(target["params"], edge["args"], strict=True)}


def _transferred(binding, source, target):
    names = [name for name, value in binding.items() if value == source]
    require(len(names) == 1 and _types(target)[names[0]] == "usize",
            "counter/constant needs one explicit unsigned transfer")
    return names[0]


def _constant(block, name, value):
    matching = [op for op in block["ops"] if any(out["name"] == name for out in op["out"])]
    require(len(matching) == 1 and matching[0] == {
        "op": "const", "args": [], "out": [{"name": name, "type": "usize"}],
        "attrs": {"value": value}}, "counter setup needs an exact unsigned constant " + str(value))


def _path(resource, blocks, sequence, *, final_operations):
    transitions, result = resource["transitions"], []

    def transition(source, target):
        matches = [index for index, row in enumerate(transitions)
                   if row["source"] == source and row["target"] == target]
        require(len(matches) == 1, "counter control has no unique observed resource transition")
        result.append(matches[0])

    for index, block_name in enumerate(sequence):
        operations = len(blocks[block_name]["ops"])
        if index < len(sequence) - 1 or final_operations:
            for position in range(operations):
                transition([block_name, position], [block_name, position + 1])
        if index < len(sequence) - 1:
            transition([block_name, operations], [sequence[index + 1], 0])
    return result


def capture(raw):
    resource = capture_resources(raw)
    document = json.loads(resource["canonical_core_text"])
    functions = {fn["name"]: fn for fn in document["functions"]}
    function = functions[resource["function"]]
    blocks = {block["id"]: block for block in function["blocks"]}
    require(len(blocks) == 4, "counted profile requires setup, header, body and finish")
    setup = blocks[function["entry"]]
    require(setup["term"]["op"] == "jump", "counter setup must jump to its header")
    header = blocks[setup["term"]["target"]]
    require(len(header["ops"]) == 1 and header["ops"][0]["op"] == "compare.lt"
            and header["term"]["op"] == "branch", "counter header needs its sole positive comparison")
    comparison = header["ops"][0]
    require(len(comparison["args"]) == 2 and len(comparison["out"]) == 1
            and comparison["out"][0]["type"] == "bool"
            and comparison["out"][0]["name"] == header["term"]["cond"],
            "counter branch must use the observed comparison result")
    zero, counter = comparison["args"]
    header_types = {p["name"]: p["type"] for p in header["params"]}
    require(header_types.get(zero) == header_types.get(counter) == "usize" and zero != counter,
            "counter comparison needs distinct unsigned zero and counter parameters")
    body, finish = (blocks[header["term"][side]["target"]] for side in ("then", "else"))
    require({setup["id"], header["id"], body["id"], finish["id"]} == set(blocks),
            "counter control roles must be distinct and cover the complete CFG")
    require(body["term"]["op"] == "jump" and body["term"]["target"] == header["id"]
            and finish["term"]["op"] == "ret", "counter body/finish control differs")
    require(all(op["op"] != "call" for block in (setup, header, finish) for op in block["ops"]),
            "counted profile calls must occur in its single cycle body")
    initial, forward, backward = (_binding(setup["term"], header),
                                 _binding(header["term"]["then"], body),
                                 _binding(body["term"], header))
    arguments = [p["name"] for p in function["params"]]
    require(initial[counter] in arguments and
            function["params"][arguments.index(initial[counter])]["type"] == "usize",
            "initial counter must be an explicit public unsigned input")
    _constant(setup, initial[zero], 0)
    body_counter = _transferred(forward, counter, body)
    body_zero = _transferred(forward, zero, body)
    counter_output = backward[counter]
    decrements = [(i, op) for i, op in enumerate(body["ops"])
                  if any(out["name"] == counter_output for out in op["out"])]
    require(len(decrements) == 1, "counter backedge must use one actual subtraction output")
    decrement_position, decrement = decrements[0]
    require(decrement["op"] == "int.sub.wrap" and decrement["attrs"] == {}
            and len(decrement["args"]) == 2 and decrement["args"][0] == body_counter
            and decrement["out"] == [{"name": counter_output, "type": "usize"}],
            "counter backedge must subtract from its unchanged incoming counter")
    body_one = decrement["args"][1]
    require(body_one in forward and _types(body)[body_one] == "usize",
            "counter decrement unit must be an explicit incoming scalar")
    one = forward[body_one]
    require(header_types.get(one) == "usize" and len({zero, one, counter}) == 3,
            "counter zero, unit and remaining value must be distinct header parameters")
    _constant(setup, initial[one], 1)
    require(backward[zero] == body_zero and backward[one] == body_one,
            "counter zero/unit must be preserved by the actual simultaneous backedge map")
    calls = [(i, op) for i, op in enumerate(body["ops"]) if op["op"] == "call"]
    require(calls, "counter cycle must contain an actual returned-loan call")
    callees = []
    for position, call in calls:
        leaf = functions[call["attrs"]["function"]]
        require(len(leaf["blocks"]) == 1 and leaf["blocks"][0]["term"]["op"] == "ret"
                and all(op["op"] != "call" for op in leaf["blocks"][0]["ops"]),
                "counter tick accounting needs a finite noncalling normal-return leaf")
        callees.append({"caller_operation": position, "callee": leaf["name"],
                        "invocation_ticks": 1, "body_ticks": len(leaf["blocks"][0]["ops"]),
                        "return_ticks": 1})
    from hepta.hia_program import WIDTHS
    require(WIDTHS["usize"] == 64, "counter source word width differs from this reviewed profile")
    block_ticks = {name: len(block["ops"]) + 1 for name, block in blocks.items()}
    nested_ticks = sum(c["invocation_ticks"] + c["body_ticks"] + c["return_ticks"] for c in callees)
    base = 1 + block_ticks[setup["id"]] + block_ticks[header["id"]] + block_ticks[finish["id"]]
    period = block_ticks[header["id"]] + block_ticks[body["id"]] + nested_ticks
    prefix = _path(resource, blocks, [setup["id"], header["id"]], final_operations=False)
    cycle = _path(resource, blocks, [header["id"], body["id"], header["id"]], final_operations=False)
    suffix = _path(resource, blocks, [header["id"], finish["id"]], final_operations=True)
    require([finish["id"], len(finish["ops"])] in resource["normal_returns"],
            "counter exit must end at an observed discharged normal return")
    observation = {
        "schema": "hepta.hia.counted-call-cfg-observation.v1", "profile": PROFILE,
        "raw_core_text": raw.decode("utf-8"), "source": identity(raw), "resource_trace": resource,
        "control": {"setup": setup["id"], "header": header["id"], "body": body["id"],
                    "finish": finish["id"], "counter_parameter": initial[counter],
                    "counter_argument_index": arguments.index(initial[counter]), "word_bits": 64,
                    "header_counter": counter, "header_zero": zero, "header_one": one,
                    "body_counter": body_counter, "body_zero": body_zero, "body_one": body_one,
                    "backedge_counter": counter_output, "decrement_operation": decrement_position,
                    "initial_binding": initial, "positive_binding": forward, "backedge_binding": backward},
        "ticks": {"root_invocation": 1, "blocks": block_ticks, "called_leaves": callees,
                  "base": base, "period": period, "normal_formula": "base + input_counter * period"},
        "resource_paths": {"prefix": prefix, "cycle": cycle, "suffix": suffix},
        "kernel_checked": False, "python_implementation_refinement_proved": False,
        "normal_heap_execution_or_allocation_success_proved": False,
        "native_execution_or_wall_time_proved": False, "receipt_authorizes_execution": False,
    }
    observation["control_projection"] = bindings.capture(document, observation["control"], function["name"])
    observation["metered_projection"] = metered.capture(
        document, observation["control"], function["name"], observation["control_projection"], source_ticks=observation["ticks"])
    return observation


def render(observation):
    require(type(observation) is dict and type(observation.get("raw_core_text")) is str,
            "original counted Core is required")
    require(canonical(observation) == canonical(capture(observation["raw_core_text"].encode())),
            "retained counter evidence differs from the actual source observations")
    raw_model = (ROOT / MODEL_PATH).read_bytes()
    require(sha256(raw_model).hexdigest() == MODEL_SHA256, "reviewed counted control model changed")
    model = raw_model.decode()
    for imported in ("import Lean.Elab.Tactic.Omega\n", "import HiaCapabilityCallCfg\n"):
        require(model.count(imported) == 1, "counted control model import differs")
        model = model.replace(imported, "")
    resource, control, ticks = (observation[key] for key in ("resource_trace", "control", "ticks"))
    lines = ["import Lean.Elab.Tactic.Omega", render_resources(resource), model, bindings.model_source(),
             metered.model_source(),
             "namespace HiaActualCountedLoopControl",
             "open HiaCapabilityCallCfg HiaActualCallCfgBorrowTrace HiaCountedLoopControl"]
    ordinals = {block["id"]: index for index, block in enumerate(resource["blocks"])}
    node = lambda point: "N" + str(ordinals[point[0]]) + "_" + str(point[1])

    def emit_path(label, indices, start):
        current, proof = list(start), label + "_0"
        lines.append("theorem " + proof + " : Walk observedGraph 0 " + node(start) + " " + node(start) +
                     " := Walk.refl " + node(start))
        for position, index in enumerate(indices):
            edge = resource["transitions"][index]
            require(edge["source"] == current, "counter path is not consecutive")
            current = edge["target"]
            following = label + "_" + str(position + 1)
            lines.append("theorem " + following + " : Walk observedGraph " + str(position + 1) + " " +
                         node(start) + " " + node(current) + " := Walk.next " + proof + " graph_member_" + str(index))
            proof = following
        return current, proof

    paths = observation["resource_paths"]
    entry, header = [control["setup"], 0], [control["header"], 0]
    end, prefix = emit_path("countedPrefix", paths["prefix"], entry)
    require(end == header, "counter prefix does not reach header")
    end, cycle = emit_path("countedCycle", paths["cycle"], header)
    require(end == header, "counter cycle is not closed")
    end, suffix = emit_path("countedSuffix", paths["suffix"], header)
    final = node(end)
    base, period = str(ticks["base"]), str(ticks["period"])
    modulus = str(1 << control["word_bits"])
    graph_cost = f"({len(paths['prefix'])} + count * {len(paths['cycle'])} + {len(paths['suffix'])})"
    lines += [
        f"theorem actual_positive_counter_decreases {{before after : Nat}} (step : Step {modulus} before after) :",
        "    after + 1 = before := step_rank step",
        f"theorem actual_counter_prefix_bounded {{count before after : Nat}} (trace : HiaCountedLoopControl.Trace {modulus} count before after) :",
        "    count ≤ before := trace_length_bounded trace",
        f"theorem actual_completed_cycle_count {{count before : Nat}} (trace : HiaCountedLoopControl.Trace {modulus} count before 0) :",
        "    count = before := completed_iterations trace",
        "theorem actual_no_infinite_positive_cycles (values : Nat → Nat)",
        f"    (steps : ∀ index, Step {modulus} (values index) (values (index + 1))) : False :=",
        "  no_infinite_positive_cycles values steps",
        f"theorem actual_normal_tick_count {{count ticks : Nat}} (execution : Execution {modulus} {base} {period} count ticks) :",
        f"    ticks = {base} + count * {period} := execution_ticks execution",
        f"theorem actual_normal_control_and_resource_return (count : Nat) (bounded : count < {modulus}) :",
        f"    Execution {modulus} {base} {period} count ({base} + count * {period}) ∧",
        "    Walk observedGraph " + graph_cost + " " + node(entry) + " " + final + " ∧",
        "    Safe " + final + ".caps ∧ " + final + ".caps = [] := by",
        "  have walk := walk_append (walk_append " + prefix + " (repeat_cycle " + cycle + " count)) " + suffix,
        "  refine ⟨normal_execution_exists bounded, walk, ?_, ?_⟩",
        "  · exact walk_safe actual_call_cfg_transitions_refine walk initial_safe",
        "  · rfl",
    ]
    lines += bindings.program_lines(observation["control_projection"])
    lines += bindings.final_theorems(modulus, graph_cost, node(entry), final, prefix, cycle, suffix)
    lines += metered.program_lines(observation["metered_projection"], ticks["base"], ticks["period"])
    lines += metered.final_theorems(modulus, base, period, graph_cost, node(entry), final, prefix, cycle, suffix)
    lines += ["end HiaActualCountedLoopControl"]
    lines += ["#print axioms HiaActualCountedLoopControl." + name for name in sorted(THEOREMS)]
    lines += ["#print axioms HiaCountedControlBindings." + name for name in sorted(bindings.MODEL_THEOREMS)]
    lines += ["#print axioms HiaCountedMeteredControl." + name for name in sorted(metered.MODEL_THEOREMS)]
    result = "\n".join(lines) + "\n"
    require(len(result.encode()) <= 2 << 20, "counted proof exceeds the original two MiB bound")
    return result
