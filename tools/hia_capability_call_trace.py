"""Concrete v8 leaf-call contexts and production checker expansion traces.

Borrowed parameter bindings may alias. Fresh callee declarations are separate
from those bindings. No runtime heap or machine-call refinement is claimed.
"""
from __future__ import annotations
import json

from tools.hia_capability_trace import (
    ROOT, MODEL, KINDS, OPERATIONS, TRANSITIONS, canonical, identity, require,
    selected_reference_checker, model_sources, cap,
)
from tools.hia_capability_cfg_trace import instruction_lines

PROFILE = "reference-core-v8-leaf-call-borrow-context-v1"
VIEWS = frozenset({"readbuf", "mutbuf"})
MAX_CALLS, MAX_OPS, MAX_NAMES, MAX_LIVE = 8, 128, 128, 16


def declarations(fn):
    block = fn["blocks"][0]
    return [p["name"] for p in block["params"] if p["type"] in KINDS] + [
        out["name"] for ins in block["ops"] for out in ins["out"] if out["type"] in KINDS]


def same_capabilities(left, right):
    require(len({c["name"] for c in left}) == len(left)
            and len({c["name"] for c in right}) == len(right), "capability records must have unique names")
    return sorted(left, key=lambda c: c["name"]) == sorted(right, key=lambda c: c["name"])


def capture(raw):
    core = selected_reference_checker()
    from hepta.hia_opcodes import opcode_spec
    from hepta.hia_call_expansion import propose_leaf_call_expansion, verify_leaf_call_expansion

    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "Core input bound differs")
    checked = core.verify_program(raw)
    require(checked.structured_bytes is None, "primitive Core required")
    document = json.loads(checked.canonical_bytes)
    require(document["schema"] == "hepta.hia.program.v8", "explicit primitive v8 required")
    require(2 <= len(document["functions"]) <= 4, "two to four functions required")
    exports = document.get("exports")
    require(type(exports) is list and len(exports) == 1, "one explicit scalar export required")
    functions = {fn["name"]: fn for fn in document["functions"]}
    entry = functions[exports[0]]
    require(all(p["type"] not in KINDS for p in entry["params"])
            and all(typ not in KINDS for typ in entry["returns"]), "scalar entry interface required")
    for fn in functions.values():
        require(len(fn["blocks"]) == 1 and fn["blocks"][0]["id"] == fn["entry"]
                and fn["blocks"][0]["params"] == fn["params"]
                and fn["blocks"][0]["term"]["op"] == "ret", "single normal-return block required per function")
        require(len(declarations(fn)) == len(set(declarations(fn))), "resource declarations must be unique")
    original_block = entry["blocks"][0]
    call_ops = [(n, ins) for n, ins in enumerate(original_block["ops"]) if ins["op"] == "call"]
    require(1 <= len(call_ops) <= MAX_CALLS, "one to eight calls required")
    targets = {ins["attrs"]["function"] for _, ins in call_ops}
    require(targets == set(functions) - {entry["name"]}, "all other functions must be actually called leaves")
    for name in targets:
        fn = functions[name]
        require(all(ins["op"] in OPERATIONS for ins in fn["blocks"][0]["ops"]), "callee operation is outside the selected leaf domain")
        require(all(p["type"] not in KINDS or p["type"] in VIEWS for p in fn["params"])
                and all(typ not in KINDS or typ in VIEWS for typ in fn["returns"]),
                "borrowed view interfaces only; owners/chains are outside the call domain")
        require(any(typ in VIEWS for typ in fn["returns"]), "each selected callee must declare a returned loan")
    require(all(ins["op"] in OPERATIONS | {"call"} for ins in original_block["ops"]),
            "entry operation is outside the selected call domain")

    proposal = propose_leaf_call_expansion(checked, callees=sorted(targets))
    verification = verify_leaf_call_expansion(checked, proposal)
    require(verification["status"] == "verified", "production leaf-expansion trace check failed")
    verification = {k: v for k, v in verification.items() if k != "verification_wall_ns"}
    expanded = core.verify_program(proposal["candidate_core"])
    expanded_document = expanded.as_dict()
    expanded_functions = {fn["name"]: fn for fn in expanded_document["functions"]}
    for name in targets:
        require(expanded_functions[name] == functions[name], "expansion changed an original callee body")
    expanded_entry = expanded_functions[entry["name"]]
    expanded_block = expanded_entry["blocks"][0]
    expanded_ops = expanded_block["ops"]
    require(1 <= len(expanded_ops) <= MAX_OPS, "expanded instruction bound differs")
    all_names = list(dict.fromkeys(declarations(entry) + declarations(expanded_entry)))
    require(1 <= len(all_names) <= MAX_NAMES, "global resource name inventory bound differs")
    ids = {name: n for n, name in enumerate(all_names)}
    local_ids = {name: {value: n for n, value in enumerate(declarations(functions[name]))} for name in targets}
    interfaces = core._function_interfaces(functions)
    expanded_interfaces = core._function_interfaces(expanded_functions)
    original_checker = core._BlockCheck(entry, original_block, core._initial_function_capabilities(document["schema"], entry),
                                         interfaces, schema=document["schema"])
    expanded_checker = core._BlockCheck(expanded_entry, expanded_block,
                                         core._initial_function_capabilities(document["schema"], expanded_entry),
                                         expanded_interfaces, schema=document["schema"])

    def snapshot(capabilities, inventory, names=None):
        result = []
        require(len(capabilities) <= MAX_LIVE, "live capability bound differs")
        rename = (lambda name: name) if names is None else names.__getitem__
        for name, capability in reversed(tuple(capabilities.items())):
            require(capability.typ in KINDS and type(capability.external) is bool,
                    "capability kind/status differs")
            result.append({
                "name": inventory[rename(name)], "root": inventory[rename(capability.root)],
                "parent": None if capability.parent is None else inventory[rename(capability.parent)],
                "kind": KINDS[capability.typ], "external": capability.external,
                "origin": None if capability.origin is None else inventory[capability.origin],
            })
        return result

    def world():
        result = snapshot(expanded_checker.caps, ids)
        require(all(c["external"] is False and c["origin"] is None for c in result),
                "entry world contains external parameter identities")
        return result

    position, rows, states, contexts = 0, [], [world()], []
    caller_names = {p["name"]: p["name"] for p in entry["params"]}
    checkpoints = [{"source_operation_count": 0, "expanded_operation_count": 0,
                    "actual": snapshot(original_checker.caps, ids), "translated": [], "name_map": []}]

    def consume(source, names, provenance):
        nonlocal position
        require(position < len(expanded_ops), "expansion ended before its source operations")
        actual = expanded_ops[position]
        require(actual["op"] == source["op"] and actual["attrs"] == source["attrs"]
                and actual["args"] == [names[name] for name in source["args"]]
                and [out["type"] for out in actual["out"]] == [out["type"] for out in source["out"]],
                "actual expanded operation differs from its source substitution")
        require(actual["op"] in OPERATIONS, "expanded operation is outside the selected call domain")
        spec = opcode_spec(actual["op"], document["schema"])
        require(spec.resource_transition in TRANSITIONS
                and all(g.split(":")[0] in {"read", "write", "free", "end_local_loan"} for g in spec.guards),
                "expanded resource rule is outside the selected call domain")
        before = world()
        accesses = [{"name": ids[actual["args"][int(g.split(":")[1])]], "write": g.startswith("write:")}
                    for g in spec.guards if g.startswith(("read:", "write:"))]
        expanded_checker.instruction(actual)
        after = world()
        row = {"operation_index": position, "instruction": actual, "source": provenance,
               "transition": spec.resource_transition, "before": before, "after": after, "accesses": accesses}
        if spec.resource_transition in {"borrow", "end_loan", "drop_owner"}:
            row["resource_source"] = ids[actual["args"][0]]
        if spec.resource_transition in {"allocate", "borrow"}:
            row["output"] = ids[actual["out"][0]["name"]]
        if spec.resource_transition == "borrow":
            row["mutable"] = actual["op"] == "borrow.mut"
        if spec.resource_transition == "none":
            require(before == after, "nonresource operation changed capabilities")
        rows.append(row)
        states.append(after)
        position += 1
        for before_out, after_out in zip(source["out"], actual["out"]):
            names[before_out["name"]] = after_out["name"]
        return actual

    for index, ins in enumerate(original_block["ops"]):
        require(same_capabilities(snapshot(original_checker.caps, ids, caller_names), world()),
                "actual caller frame differs before source operation")
        original_before = snapshot(original_checker.caps, ids)
        if ins["op"] != "call":
            original_checker.instruction(ins)
            consume(ins, caller_names, {"caller_operation": index, "kind": "caller"})
        else:
            fn = functions[ins["attrs"]["function"]]
            block, inventory = fn["blocks"][0], local_ids[fn["name"]]
            frame = {p["name"]: caller_names[arg] for p, arg in zip(fn["params"], ins["args"])}
            initial = core._initial_function_capabilities(document["schema"], fn)
            callee = core._BlockCheck(fn, block, initial, interfaces, schema=document["schema"])
            base_world = world()
            base_by_name = {c["name"]: c for c in base_world}
            bindings = [{"formal": inventory[p["name"]], "kind": KINDS[p["type"]],
                         "actual": base_by_name[ids[frame[p["name"]]]]}
                        for p in fn["params"] if p["type"] in VIEWS]
            context = {
                "caller_operation": index, "callee": fn["name"], "instruction": ins,
                "expanded_start": position, "frame": base_world, "bindings": bindings,
                "actual_callee_states": [snapshot(callee.caps, inventory)],
                "expanded_state_indices": [position], "callee_body": block["ops"], "callee_observations": [],
                "return_loans": fn["return_loans"], "callee_term": block["term"],
            }
            original_checker.instruction(ins)
            for inner_index, inner in enumerate(block["ops"]):
                before_local = snapshot(callee.caps, inventory)
                spec = opcode_spec(inner["op"], document["schema"])
                callee.instruction(inner)
                after_local = snapshot(callee.caps, inventory)
                local_row = {"operation_index": inner_index, "instruction": inner,
                             "transition": spec.resource_transition, "before": before_local, "after": after_local,
                             "accesses": [{"name": inventory[inner["args"][int(g.split(":")[1])]],
                                           "write": g.startswith("write:")}
                                          for g in spec.guards if g.startswith(("read:", "write:"))]}
                if spec.resource_transition in {"borrow", "end_loan", "drop_owner"}:
                    local_row["source"] = inventory[inner["args"][0]]
                if spec.resource_transition in {"allocate", "borrow"}:
                    local_row["output"] = inventory[inner["out"][0]["name"]]
                if spec.resource_transition == "borrow":
                    local_row["mutable"] = inner["op"] == "borrow.mut"
                context["callee_observations"].append(local_row)
                consume(inner, frame, {"caller_operation": index, "kind": "callee",
                                       "callee": fn["name"], "callee_operation": inner_index})
                context["actual_callee_states"].append(after_local)
                context["expanded_state_indices"].append(position)
            before_return = snapshot(callee.caps, inventory)
            context["actual_callee_finish_before"] = before_return
            callee.finish()
            context["actual_callee_finish_after"] = snapshot(callee.caps, inventory)
            context["name_map"] = [[inventory[name], ids[frame[name]]] for name in inventory]
            parameter_names = {p["name"] for p in fn["params"] if p["type"] in VIEWS}
            context["fresh_local_map"] = [[inventory[name], ids[frame[name]]]
                                        for name in inventory if name not in parameter_names]
            context["root_map"] = [[inventory[name], base_by_name[ids[frame[name]]]["root"]]
                                  for name in parameter_names]
            context["root_map"] += [pair for pair in context["fresh_local_map"]]
            context["root_map"].sort()
            context["origin_map"] = [[inventory[name], base_by_name[ids[frame[name]]]["origin"]]
                                    for name in sorted(parameter_names)]
            names_map, roots_map, origins_map = map(dict, (
                context["name_map"], context["root_map"], context["origin_map"]))
            for actual_state, world_index in zip(context["actual_callee_states"], context["expanded_state_indices"]):
                locals_projected = [{
                    "name": names_map[c["name"]], "root": roots_map[c["root"]],
                    "parent": None if c["parent"] is None else names_map[c["parent"]],
                    "kind": c["kind"], "external": c["external"],
                    "origin": None if c["origin"] is None else origins_map[c["origin"]],
                } for c in actual_state if not c["external"]]
                require(locals_projected + base_world == states[world_index],
                        "actual callee state does not project to the retained caller-frame world")
                require([c for c in actual_state if c["external"]] == context["actual_callee_states"][0],
                        "actual callee modified an external parameter during its body")
            returned = []
            before_by_name = {c["name"]: c for c in before_return}
            for slot, (out, value, origin) in enumerate(zip(ins["out"], block["term"]["values"], fn["return_loans"])):
                if out["type"] in VIEWS and value == origin:
                    boundary = {"op": "borrow." + ("read" if out["type"] == "readbuf" else "mut"),
                                "args": [value], "out": [{"name": "$boundary", "type": out["type"]}], "attrs": {}}
                    selected = consume(boundary, frame, {"caller_operation": index, "kind": "forwarded_return",
                                                        "callee": fn["name"], "return_slot": slot})
                    result_name = selected["out"][0]["name"]
                else:
                    result_name = frame[value]
                caller_names[out["name"]] = result_name
                if out["type"] in VIEWS:
                    returned.append({
                        "slot": slot, "formal": inventory[origin], "kind": KINDS[out["type"]],
                        "actual_callee_value": before_by_name[inventory[value]],
                        "result": ids[result_name], "forwarded": value == origin,
                    })
            context["expanded_end"] = position
            context["returns"] = returned
            context["actual_caller_before"] = original_before
            context["actual_caller_after"] = snapshot(original_checker.caps, ids)
            context["translated_caller_after"] = snapshot(original_checker.caps, ids, caller_names)
            context["expanded_after"] = world()
            translated_by_name = {c["name"]: c for c in context["translated_caller_after"]}
            actual_after_by_name = {c["name"]: c for c in world()}
            for returned_row in returned:
                returned_row["actual_caller_result"] = translated_by_name[returned_row["result"]]
                returned_row["expanded_result"] = actual_after_by_name[returned_row["result"]]
            require(same_capabilities(context["translated_caller_after"], world()),
                    "actual call post-state differs from its complete expansion")
            contexts.append(context)
        translated = snapshot(original_checker.caps, ids, caller_names)
        require(same_capabilities(translated, world()), "actual caller checkpoint differs from expanded state")
        checkpoints.append({
            "source_operation_count": index + 1, "expanded_operation_count": position,
            "actual": snapshot(original_checker.caps, ids), "translated": translated,
            "name_map": [[ids[name], ids[caller_names[name]]] for name in original_checker.caps],
        })
    require(position == len(expanded_ops), "expanded operations were not completely consumed")
    expected_term = {**original_block["term"],
                     "values": [caller_names[value] for value in original_block["term"]["values"]]}
    require(expected_term == expanded_block["term"], "expanded entry return values differ")
    original_checker.finish()
    expanded_checker.finish()
    require(not original_checker.caps and not expanded_checker.caps, "normal entry must discharge all local resources")
    original_names = {name: ids[caller_names[name]] for name in declarations(entry)}
    require(len(set(original_names.values())) == len(original_names),
            "original resource declarations must retain distinct identities")
    original_id_map = {ids[name]: value for name, value in original_names.items()}
    def original_world(state):
        require(all(c["origin"] is None and c["external"] is False for c in state),
                "scalar entry has no external formal origins")
        return [{**c, "name": original_id_map[c["name"]], "root": original_id_map[c["root"]],
                 "parent": None if c["parent"] is None else original_id_map[c["parent"]]} for c in state]
    for checkpoint in checkpoints:
        checkpoint["actual"] = original_world(checkpoint["actual"])
        require(checkpoint["actual"] == checkpoint["translated"],
                "source declaration identities differ from their observed expansion binding")
        checkpoint.pop("translated")
        checkpoint.pop("name_map")
    for context in contexts:
        context["actual_caller_before"] = original_world(context["actual_caller_before"])
        context["actual_caller_after"] = original_world(context["actual_caller_after"])
    selected_reference_checker()
    return {
        "schema": "hepta.hia.actual-checker-call-borrow-trace.v1", "profile": PROFILE,
        "raw_core": identity(raw), "raw_core_text": raw.decode("utf-8"),
        "canonical_core": identity(checked.canonical_bytes), "canonical_core_text": checked.canonical_bytes.decode(),
        "expanded_core": identity(expanded.canonical_bytes), "expanded_core_text": expanded.canonical_bytes.decode(),
        "expansion_sites": proposal["sites"], "expansion_verification": verification,
        "function": entry["name"], "caller_names": original_names,
        "expanded_names": {name: ids[name] for name in declarations(expanded_entry)}, "callee_names": local_ids,
        "states": states, "observations": rows, "contexts": contexts, "caller_checkpoints": checkpoints,
        "production_core_admission_completed": True, "actual_caller_callee_and_expanded_checkers_replayed": True,
        "kernel_checked": False, "python_checker_or_expander_general_refinement_proved": False,
        "runtime_call_heap_or_machine_execution_proved": False, "receipt_authorizes_execution": False,
    }

# Exact reviewed call-context definitions. Updated only after source review.
CALL_MODEL_SHA256 = "868938c36dc829537cb69e1b6f40896cda74007e7591c9f9c0a43d3c56a2bdb1"


def call_model_sources():
    from hashlib import sha256
    raw = (ROOT / "formal/HiaCapabilityCalls.lean").read_bytes()
    require(sha256(raw).hexdigest() == CALL_MODEL_SHA256, "reviewed call-context model changed")
    require(raw.decode().count("import HiaCapabilityBorrow\n") == 1, "call-context model import differs")
    return model_sources() + "\n" + raw.decode().replace("import HiaCapabilityBorrow\n", "")


def cap_list(values):
    return "[" + ", ".join(map(cap, values)) + "]"


def pair_list(values, optional=False):
    def right(value):
        return ("none" if value is None else "some " + str(value)) if optional else str(value)
    return "[" + ", ".join("(" + str(a) + ", " + right(b) + ")" for a, b in values) + "]"


def parameter(value):
    return "⟨" + str(value["formal"]) + ", " + str(value["kind"]) + ", " + cap(value["actual"]) + "⟩"


def _finite_safe(name, states, proofs):
    lines = ["def " + name + "States : List (List Capability) := [" + ", ".join(states) + "]",
             "theorem " + name + "_prefix_safe : ∀ caps ∈ " + name + "States,",
             "    Closed caps ∧ Unique caps ∧ Compatible caps := by",
             "  intro caps member",
             "  simp only [" + name + "States, List.mem_cons, List.mem_nil_iff, or_false] at member",
             "  rcases member with " + " | ".join("rfl" for _ in states)]
    return lines + ["  · exact " + proof for proof in proofs]


def render(trace):
    require(type(trace) is dict and type(trace.get("raw_core_text")) is str, "captured original Core is required")
    require(canonical(trace) == canonical(capture(trace["raw_core_text"].encode("utf-8"))),
            "retained call context differs from actual source/checker observations")
    lines = [call_model_sources(), "namespace HiaActualCallBorrowTrace",
             "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow HiaCapabilityCalls"]
    world_names = ["W" + str(n) for n in range(len(trace["states"]))]
    source_names = ["O" + str(n) for n in range(len(trace["caller_checkpoints"]))]
    local_names, local_proofs = [], []
    for name, state in zip(world_names, trace["states"]):
        lines.append("def " + name + " : List Capability := " + cap_list(state))
    for name, point in zip(source_names, trace["caller_checkpoints"]):
        lines.append("def " + name + " : List Capability := " + cap_list(point["actual"]))
    for number, context in enumerate(trace["contexts"]):
        for position, state in enumerate(context["actual_callee_states"]):
            name = "L" + str(number) + "_" + str(position)
            local_names.append(name)
            local_proofs.append(name + "_safe")
            lines.append("def " + name + " : List Capability := " + cap_list(state))
        last = len(context["actual_callee_states"]) - 1
        prefix = "C" + str(number)
        lines += ["def " + prefix + " : CallContext := {",
                  "  frame := W" + str(context["expanded_start"]) + ",",
                  "  bindings := [" + ", ".join(parameter(b) for b in context["bindings"]) + "],",
                  "  names := " + pair_list(context["name_map"]) + ",",
                  "  roots := " + pair_list(context["root_map"]) + ",",
                  "  origins := " + pair_list(context["origin_map"], optional=True) + ",",
                  "  locals := " + pair_list(context["fresh_local_map"]) + ",",
                  "  prefixes := [" + ", ".join("(L" + str(number) + "_" + str(n) + ", W" + str(index) + ")"
                      for n, index in enumerate(context["expanded_state_indices"])) + "],",
                  "  beforeReturn := L" + str(number) + "_" + str(last) + ",",
                  "  afterBody := W" + str(context["expanded_state_indices"][-1]), "}"]
        returned_names = []
        binding_by_formal = {b["formal"]: b for b in context["bindings"]}
        for return_index, returned in enumerate(context["returns"]):
            name = "R" + str(number) + "_" + str(return_index)
            returned_names.append(name)
            lines += ["def " + name + " : ReturnWitness := {",
                      "  context := " + prefix + ",",
                      "  binding := " + parameter(binding_by_formal[returned["formal"]]) + ",",
                      "  origin := " + str(returned["formal"]) + ",",
                      "  kind := " + str(returned["kind"]) + ",",
                      "  value := " + cap(returned["actual_callee_value"]) + ",",
                      "  callerResult := " + cap(returned["actual_caller_result"]) + ",",
                      "  expandedResult := " + cap(returned["expanded_result"]) + ",",
                      "  forwarded := " + str(returned["forwarded"]).lower(), "}"]
        lines += ["def E" + str(number) + " : CallReturns := {",
                  "  context := " + prefix + ",",
                  "  returns := [" + ", ".join(returned_names) + "],",
                  "  finished := " + cap_list(context["actual_callee_finish_after"]) + ",",
                  "  callerAfter := O" + str(context["caller_operation"] + 1) + ",",
                  "  expandedAfter := W" + str(context["expanded_end"]), "}"]

    lines.append("theorem WT0 : " + MODEL + "Trace [] W0 := " + MODEL + "Trace.refl []")
    for n, row in enumerate(trace["observations"]):
        selected = {**row, "source": row.get("resource_source")}
        lines += instruction_lines(selected, "W" + str(n), "W" + str(n + 1), "WT" + str(n),
                                   "WT" + str(n + 1), "WI" + str(n))
    for n in range(len(world_names)):
        lines += ["theorem W" + str(n) + "_safe : Closed W" + str(n) + " ∧ Unique W" + str(n) +
                  " ∧ Compatible W" + str(n) + " :=",
                  "  ⟨" + MODEL + "trace_closed WT" + str(n) + " (by simp [Closed]),",
                  "   " + MODEL + "trace_unique WT" + str(n) + " (by simp [Unique]),",
                  "   " + MODEL + "trace_compatible WT" + str(n) +
                  " (by simp [Closed]) (by simp [Unique]) (by simp [Compatible])⟩"]
    for n, point in enumerate(trace["caller_checkpoints"]):
        world = "W" + str(point["expanded_operation_count"])
        source = "O" + str(n)
        lines += ["theorem " + source + "_permutation : " + world + ".Perm " + source + " := by decide",
                  "theorem " + source + "_safe : Closed " + source + " ∧ Unique " + source +
                  " ∧ Compatible " + source + " :=",
                  "  safe_permutation " + source + "_permutation " + world + "_safe"]
    for number, context in enumerate(trace["contexts"]):
        initial = "L" + str(number) + "_0"
        lines += ["theorem " + initial + "_trace : " + MODEL + "Trace " + initial + " " + initial +
                  " := " + MODEL + "Trace.refl " + initial,
                  "theorem " + initial + "_safe : Closed " + initial + " ∧ Unique " + initial +
                  " ∧ Compatible " + initial + " := by",
                  "  simp [Closed, Unique, Compatible, Comparable, " + initial + "]"]
        for position, row in enumerate(context["callee_observations"]):
            before, after = "L" + str(number) + "_" + str(position), "L" + str(number) + "_" + str(position + 1)
            emitted = instruction_lines(row, before, after, before + "_trace", after + "_trace",
                                        "LI" + str(number) + "_" + str(position))
            lines += [line.replace(MODEL + "Trace []", MODEL + "Trace " + initial) for line in emitted]
            lines += ["theorem " + after + "_safe : Closed " + after + " ∧ Unique " + after +
                      " ∧ Compatible " + after + " :=",
                      "  ⟨" + MODEL + "trace_closed " + after + "_trace " + initial + "_safe.1,",
                      "   " + MODEL + "trace_unique " + after + "_trace " + initial + "_safe.2.1,",
                      "   " + MODEL + "trace_compatible " + after + "_trace " + initial +
                      "_safe.1 " + initial + "_safe.2.1 " + initial + "_safe.2.2⟩"]
        lines += ["theorem C" + str(number) + "_valid : ContextValid C" + str(number) + " := by",
                  "  unfold ContextValid Ready LocalNamesFresh Access Childless Fresh ParametersPreserved FramePreserved",
                  "  decide",
                  "theorem E" + str(number) + "_valid : ReturnsValid E" + str(number) + " := by",
                  "  unfold ReturnsValid ReturnValid Childless Fresh FramePreserved",
                  "  decide"]
    lines += _finite_safe("actual_call_world", world_names, [name + "_safe" for name in world_names])
    lines += _finite_safe("actual_original_caller", source_names, [name + "_safe" for name in source_names])
    lines += _finite_safe("actual_callee", local_names, local_proofs)
    count = len(trace["contexts"])
    for inventory, typ, predicate, theorem, prefix in (
        ("contexts", "CallContext", "ContextValid", "actual_call_contexts_valid", "C"),
        ("returns", "CallReturns", "ReturnsValid", "actual_call_returns_and_finishes_valid", "E"),
    ):
        lines += ["def " + inventory + " : List " + typ + " := [" + ", ".join(prefix + str(n) for n in range(count)) + "]",
                  "theorem " + theorem + " : ∀ value ∈ " + inventory + ", " + predicate + " value := by",
                  "  intro value member",
                  "  simp only [" + inventory + ", List.mem_cons, List.mem_nil_iff, or_false] at member",
                  "  rcases member with " + " | ".join("rfl" for _ in range(count))]
        lines += ["  · exact " + prefix + str(n) + "_valid" for n in range(count)]
    lines += ["def callerDeclarationIds : List Nat := [" + ", ".join(map(str, trace["caller_names"].values())) + "]",
              "def expandedDeclarationIds : List Nat := [" + ", ".join(map(str, trace["expanded_names"].values())) + "]",
              "theorem actual_call_declaration_ids_unique : callerDeclarationIds.Nodup ∧ expandedDeclarationIds.Nodup := by decide",
              "theorem actual_call_access_exclusive (caps : List Capability)",
              "    (member : caps ∈ actual_call_worldStates ++ actual_original_callerStates)",
              "    (a b : Capability) (writeA writeB : Bool)",
              "    (accessA : Access caps a writeA) (accessB : Access caps b writeB)",
              "    (sameRoot : a.root = b.root) (different : a.name ≠ b.name) :",
              "    a.kind ≠ 3 ∧ b.kind ≠ 3 := by",
              "  have compatible : Compatible caps := by",
              "    rcases List.mem_append.mp member with world | caller",
              "    · exact (actual_call_world_prefix_safe caps world).2.2",
              "    · exact (actual_original_caller_prefix_safe caps caller).2.2",
              "  exact accessible_exclusive compatible accessA accessB sameRoot different",
              "theorem actual_entry_resources_discharged : " + world_names[-1] + " = [] ∧ " + source_names[-1] +
              " = [] := ⟨rfl, rfl⟩",
              "end HiaActualCallBorrowTrace"]
    for name in ("actual_call_world_prefix_safe", "actual_original_caller_prefix_safe", "actual_callee_prefix_safe",
                 "actual_call_contexts_valid", "actual_call_returns_and_finishes_valid", "actual_call_declaration_ids_unique",
                 "actual_call_access_exclusive", "actual_entry_resources_discharged"):
        lines.append("#print axioms HiaActualCallBorrowTrace." + name)
    text = "\n".join(lines) + "\n"
    require(len(text.encode()) <= 2 << 20, "call-context proof input exceeds two MiB")
    return text
