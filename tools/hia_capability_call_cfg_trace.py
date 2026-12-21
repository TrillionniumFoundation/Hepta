"""Actual v8 caller CFG, borrowed leaf calls and cyclic resource correspondence.

The source checker, each call context, full expansion and every CFG transfer are
observed. Model path induction concerns this resource graph, not heap execution
or a universal refinement of the Python implementation.
"""
from __future__ import annotations
from collections import deque
import json

from tools.hia_capability_trace import (
    ROOT, MODEL, KINDS, OPERATIONS, TRANSITIONS, canonical, identity, require,
    selected_reference_checker, cap,
)
from tools.hia_capability_call_trace import (
    declarations, same_capabilities, call_model_sources, cap_list, pair_list, parameter, _finite_safe, _forall_mem_proof,
)
from tools.hia_capability_cfg_trace import CFG_OPERATIONS, AUXILIARY, extending_swaps, instruction_lines

PROFILE = "reference-core-v8-call-cfg-borrow-invariant-v1"
VIEWS = frozenset({"readbuf", "mutbuf"})
MAX_BLOCKS, MAX_CALLS, MAX_OPS, MAX_NAMES, MAX_LIVE = 8, 8, 128, 128, 16


def block_declarations(block):
    return [p["name"] for p in block["params"] if p["type"] in KINDS] + [
        out["name"] for ins in block["ops"] for out in ins["out"] if out["type"] in KINDS]


def translated_term(term, names):
    result = json.loads(json.dumps(term))
    if term["op"] == "ret":
        result["values"] = [names[value] for value in term["values"]]
    elif term["op"] == "jump":
        result["args"] = [names[value] for value in term["args"]]
    else:
        require(term["op"] == "branch", "normal caller CFG terminator required")
        result["cond"] = names[term["cond"]]
        for side in ("then", "else"):
            result[side]["args"] = [names[value] for value in term[side]["args"]]
    return result


def cap_snapshot(capabilities, inventory, names=None):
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


def _capture_block(core, document, functions, entry, expanded_entry, original_block, expanded_block,
                   ids, local_ids, interfaces, expanded_interfaces, incoming_original, incoming_expanded):
    from hepta.hia_opcodes import opcode_spec
    block_id, expanded_ops = original_block["id"], expanded_block["ops"]
    original_checker = core._BlockCheck(entry, original_block, incoming_original,
                                         interfaces, schema=document["schema"])
    expanded_checker = core._BlockCheck(expanded_entry, expanded_block,
                                         incoming_expanded,
                                         expanded_interfaces, schema=document["schema"])

    snapshot = cap_snapshot

    def world():
        result = snapshot(expanded_checker.caps, ids)
        require(all(c["external"] is False and c["origin"] is None for c in result),
                "entry world contains external parameter identities")
        return result

    position, rows, states, contexts = 0, [], [world()], []
    source_rows = []
    caller_names = {p["name"]: p["name"] for p in original_block["params"]}
    checkpoints = [{"source_operation_count": 0, "expanded_operation_count": 0,
                    "actual": snapshot(original_checker.caps, ids),
                    "translated": snapshot(original_checker.caps, ids, caller_names), "name_map": []}]

    def consume(source, names, provenance):
        nonlocal position
        require(position < len(expanded_ops), "expansion ended before its source operations")
        actual = expanded_ops[position]
        require(actual["op"] == source["op"] and actual["attrs"] == source["attrs"]
                and actual["args"] == [names[name] for name in source["args"]]
                and [out["type"] for out in actual["out"]] == [out["type"] for out in source["out"]],
                "actual expanded operation differs from its source substitution")
        require(actual["op"] in CFG_OPERATIONS, "expanded operation is outside the selected call-CFG domain")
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
                "caller_block": block_id, "caller_operation": index, "callee": fn["name"], "instruction": ins,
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
        source_row = {"operation_index": index, "instruction": ins,
                      "before": original_before, "after": snapshot(original_checker.caps, ids)}
        if ins["op"] == "call":
            source_row.update(kind="call", context_index=len(contexts) - 1)
        else:
            spec = opcode_spec(ins["op"], document["schema"])
            source_row.update(kind="operation", transition=spec.resource_transition,
                accesses=[{"name": ids[ins["args"][int(g.split(":")[1])]], "write": g.startswith("write:")}
                          for g in spec.guards if g.startswith(("read:", "write:"))])
            if spec.resource_transition in {"borrow", "end_loan", "drop_owner"}:
                source_row["source"] = ids[ins["args"][0]]
            if spec.resource_transition in {"allocate", "borrow"}:
                source_row["output"] = ids[ins["out"][0]["name"]]
            if spec.resource_transition == "borrow":
                source_row["mutable"] = ins["op"] == "borrow.mut"
        source_rows.append(source_row)
    require(position == len(expanded_ops), "expanded operations were not completely consumed")
    expected_term = translated_term(original_block["term"], caller_names)
    require(expected_term == expanded_block["term"], "expanded entry return values differ")
    original_checker.finish()
    expanded_checker.finish()
    require(snapshot(original_checker.caps, ids) == checkpoints[-1]["actual"] and world() == states[-1],
            "caller terminator changed the selected scalar-return capability state")
    if original_block["term"]["op"] == "ret":
        require(not original_checker.caps and not expanded_checker.caps, "normal entry must discharge all local resources")
    original_names = {name: ids[caller_names[name]] for name in block_declarations(original_block)}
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
    for row in source_rows:
        row["before"], row["after"] = original_world(row["before"]), original_world(row["after"])
        if row["kind"] == "operation":
            for access in row["accesses"]:
                access["name"] = original_id_map[access["name"]]
            for field in ("source", "output"):
                if field in row:
                    row[field] = original_id_map[row[field]]
    record = {
        "id": block_id, "term": original_block["term"], "expanded_term": expanded_block["term"],
        "caller_names": original_names,
        "expanded_names": {name: ids[name] for name in block_declarations(expanded_block)},
        "states": states, "observations": rows, "contexts": contexts,
        "caller_checkpoints": checkpoints, "source_observations": source_rows,
    }
    return record, original_checker, expanded_checker, caller_names

def graph_path(transitions, start, target):
    start, target = tuple(start), tuple(target)
    pending = deque([(start, [])])
    visited = {start}
    while pending:
        current, path = pending.popleft()
        if current == target:
            return path
        for index, transition in enumerate(transitions):
            following = tuple(transition["target"])
            if tuple(transition["source"]) == current and following not in visited:
                visited.add(following)
                pending.append((following, path + [index]))
    return None


def capture(raw):
    core = selected_reference_checker()
    from hepta.hia_call_expansion import propose_leaf_call_expansion, verify_leaf_call_expansion
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "Core input bound differs")
    checked = core.verify_program(raw)
    require(checked.structured_bytes is None, "primitive Core required")
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v8", "explicit primitive v8 required")
    require(2 <= len(document["functions"]) <= 4, "two to four functions required")
    exports = document.get("exports")
    require(type(exports) is list and len(exports) == 1, "one explicit scalar export required")
    functions = {fn["name"]: fn for fn in document["functions"]}
    entry = functions[exports[0]]
    require(all(p["type"] not in KINDS for p in entry["params"])
            and all(typ not in KINDS for typ in entry["returns"]), "scalar caller interface required")
    require(2 <= len(entry["blocks"]) <= MAX_BLOCKS, "two to eight caller CFG blocks required")
    blocks = {block["id"]: block for block in entry["blocks"]}
    require(blocks[entry["entry"]]["params"] == entry["params"], "entry parameter binding differs")
    require(all(block["term"]["op"] in {"jump", "branch", "ret"} for block in blocks.values()),
            "normal caller CFG terminators required")
    call_ops = [(block["id"], n, ins) for block in entry["blocks"]
                for n, ins in enumerate(block["ops"]) if ins["op"] == "call"]
    require(1 <= len(call_ops) <= MAX_CALLS, "one to eight calls required")
    targets = {ins["attrs"]["function"] for _, _, ins in call_ops}
    require(targets == set(functions) - {entry["name"]}, "all other functions must be actually called leaves")
    for name in targets:
        fn = functions[name]
        require(len(fn["blocks"]) == 1 and fn["blocks"][0]["id"] == fn["entry"]
                and fn["blocks"][0]["params"] == fn["params"]
                and fn["blocks"][0]["term"]["op"] == "ret", "single normal-return callee block required")
        require(all(ins["op"] in OPERATIONS for ins in fn["blocks"][0]["ops"]),
                "callee operation is outside the selected leaf domain")
        require(all(p["type"] not in KINDS or p["type"] in VIEWS for p in fn["params"])
                and all(typ not in KINDS or typ in VIEWS for typ in fn["returns"]),
                "borrowed view interfaces only; owners/chains are outside the call domain")
        require(any(typ in VIEWS for typ in fn["returns"]), "each callee must declare a returned loan")
        require(len(declarations(fn)) == len(set(declarations(fn))), "callee declarations must be unique")
    require(all(ins["op"] in CFG_OPERATIONS | {"call"} for block in blocks.values() for ins in block["ops"]),
            "caller operation is outside the selected call-CFG domain")

    proposal = propose_leaf_call_expansion(checked, callees=sorted(targets))
    verification = verify_leaf_call_expansion(checked, proposal)
    require(verification["status"] == "verified", "production leaf-expansion trace check failed")
    verification = {key: value for key, value in verification.items() if key != "verification_wall_ns"}
    expanded = core.verify_program(proposal["candidate_core"])
    expanded_document = expanded.as_dict()
    expanded_functions = {fn["name"]: fn for fn in expanded_document["functions"]}
    require(all(expanded_functions[name] == functions[name] for name in targets),
            "expansion changed an original callee body")
    expanded_entry = expanded_functions[entry["name"]]
    expanded_blocks = {block["id"]: block for block in expanded_entry["blocks"]}
    require(list(expanded_blocks) == list(blocks), "expansion changed caller block identities")
    require(1 <= sum(len(block["ops"]) for block in expanded_blocks.values()) <= MAX_OPS,
            "expanded instruction bound differs")
    names, next_name = {}, 0
    for block in entry["blocks"]:
        block_id = block["id"]
        expanded_block = expanded_blocks[block_id]
        require(block["params"] == expanded_block["params"], "expanded block parameters changed")
        original_declarations, expanded_declarations = block_declarations(block), block_declarations(expanded_block)
        require(len(set(original_declarations)) == len(original_declarations)
                and len(set(expanded_declarations)) == len(expanded_declarations),
                "scoped resource declarations must be unique")
        combined = list(dict.fromkeys(original_declarations + expanded_declarations))
        names[block_id] = {name: next_name + n for n, name in enumerate(combined)}
        next_name += len(combined)
    require(1 <= next_name <= MAX_NAMES, "scoped resource name inventory bound differs")
    local_ids = {name: {value: n for n, value in enumerate(declarations(functions[name]))} for name in targets}
    interfaces, expanded_interfaces = core._function_interfaces(functions), core._function_interfaces(expanded_functions)
    initial_original = core._initial_function_capabilities(document["schema"], entry)
    initial_expanded = core._initial_function_capabilities(document["schema"], expanded_entry)
    require(not initial_original and not initial_expanded, "scalar caller must start without capabilities")
    incoming_original, incoming_expanded = {entry["entry"]: initial_original}, {entry["entry"]: initial_expanded}
    first_edges = {entry["entry"]: None}
    pending, processed = deque([entry["entry"]]), set()
    observed_blocks, observed_edges = [], []
    while pending:
        block_id = pending.popleft()
        if block_id in processed:
            continue
        processed.add(block_id)
        block, expanded_block, ids = blocks[block_id], expanded_blocks[block_id], names[block_id]
        record, original_checker, expanded_checker, caller_names = _capture_block(
            core, document, functions, entry, expanded_entry, block, expanded_block,
            ids, local_ids, interfaces, expanded_interfaces, incoming_original[block_id], incoming_expanded[block_id])
        record["entry_edge"], record["edges"] = first_edges[block_id], []
        original_edges, expanded_edges = core._edges(block["term"]), core._edges(expanded_block["term"])
        require(len(original_edges) == len(expanded_edges), "original/expanded CFG edge count differs")
        for original_edge, expanded_edge in zip(original_edges, expanded_edges):
            target = original_edge["target"]
            require(target == expanded_edge["target"], "expanded CFG target differs")
            transferred_original = original_checker.transfer(original_edge, blocks[target])
            transferred_expanded = expanded_checker.transfer(expanded_edge, expanded_blocks[target])
            before = cap_snapshot(original_checker.caps, ids, caller_names)
            after = cap_snapshot(transferred_original, names[target])
            expanded_before = cap_snapshot(expanded_checker.caps, ids)
            expanded_after = cap_snapshot(transferred_expanded, names[target])
            finite_map = {ids[caller_names[arg]]: names[target][parameter["name"]]
                          for arg, parameter in zip(original_edge["args"], blocks[target]["params"])
                          if parameter["type"] in KINDS}
            expanded_map = {ids[arg]: names[target][parameter["name"]]
                            for arg, parameter in zip(expanded_edge["args"], expanded_blocks[target]["params"])
                            if parameter["type"] in KINDS}
            require(finite_map == expanded_map, "actual original and expanded edge name maps differ")
            require(set(finite_map) == {c["name"] for c in before}
                    and set(finite_map) == {c["name"] for c in expanded_before},
                    "this profile retains every local capability across each edge")
            for observed_before, observed_after in ((before, after), (expanded_before, expanded_after)):
                expected = [{**c, "name": finite_map[c["name"]], "root": finite_map[c["root"]],
                             "parent": None if c["parent"] is None else finite_map[c["parent"]]}
                            for c in observed_before]
                require(expected == observed_after, "actual CFG edge reorders the selected capability list")
            require(after == expanded_after, "actual original and expanded target states differ")
            if target in incoming_original:
                require(incoming_original[target] == transferred_original
                        and incoming_expanded[target] == transferred_expanded,
                        "actual predecessor resource states disagree")
                require(cap_snapshot(incoming_original[target], names[target]) == after
                        and cap_snapshot(incoming_expanded[target], names[target]) == expanded_after,
                        "actual edge reorders the recorded target state")
            else:
                incoming_original[target], incoming_expanded[target] = transferred_original, transferred_expanded
                first_edges[target] = len(observed_edges)
                pending.append(target)
            edge_index = len(observed_edges)
            observed_edges.append({
                "edge_index": edge_index, "source_block": block_id, "target_block": target,
                "edge": original_edge, "expanded_edge": expanded_edge,
                "before": before, "after": after, "expanded_before": expanded_before, "expanded_after": expanded_after,
                "name_map": [[a, b] for a, b in finite_map.items()], "renaming_swaps": extending_swaps(finite_map),
                "revisits_processed_block": target in processed,
            })
            record["edges"].append(edge_index)
        observed_blocks.append(record)
    require(processed == set(blocks), "all accepted caller CFG blocks must be observed")

    transitions, normal_returns = [], []
    for record in observed_blocks:
        block_id = record["id"]
        for row in record["source_observations"]:
            index = row["operation_index"]
            transitions.append({"source": [block_id, index], "target": [block_id, index + 1],
                                "kind": row["kind"], "source_operation": index})
        end = len(record["source_observations"])
        for edge_index in record["edges"]:
            edge = observed_edges[edge_index]
            transitions.append({"source": [block_id, end], "target": [edge["target_block"], 0],
                                "kind": "edge", "edge_index": edge_index})
        if record["term"]["op"] == "ret":
            normal_returns.append([block_id, end])
    require(normal_returns, "one normal scalar return node required")
    cycle, cycle_start = None, None
    for index, transition in enumerate(transitions):
        if transition["kind"] == "call":
            rest = graph_path(transitions, transition["target"], transition["source"])
            if rest is not None:
                cycle, cycle_start = [index] + rest, transition["source"]
                break
    require(cycle is not None, "one recorded CFG cycle must contain a returned-loan call")
    entry_path = graph_path(transitions, [entry["entry"], 0], cycle_start)
    require(entry_path is not None, "recorded call cycle must be reachable in the resource graph")
    selected_reference_checker()
    return {
        "schema": "hepta.hia.actual-checker-call-cfg-borrow-trace.v1", "profile": PROFILE,
        "raw_core": identity(raw), "raw_core_text": raw.decode("utf-8"),
        "canonical_core": identity(checked.canonical_bytes), "canonical_core_text": checked.canonical_bytes.decode(),
        "expanded_core": identity(expanded.canonical_bytes), "expanded_core_text": expanded.canonical_bytes.decode(),
        "expansion_sites": proposal["sites"], "expansion_verification": verification,
        "function": entry["name"], "entry": entry["entry"], "callee_names": local_ids,
        "blocks": observed_blocks, "edges": observed_edges, "transitions": transitions,
        "normal_returns": normal_returns, "cycle_start": cycle_start,
        "cycle_transition_indices": cycle, "entry_path_transition_indices": entry_path,
        "production_core_admission_completed": True,
        "actual_caller_callee_expanded_and_transfer_checkers_replayed": True,
        "kernel_checked": False, "python_checker_or_exporter_general_refinement_proved": False,
        "scalar_loop_execution_or_termination_proved": False,
        "runtime_call_heap_or_machine_execution_proved": False, "receipt_authorizes_execution": False,
    }

# Reviewed call/CFG composition definitions, including induction over Walk.
LOOP_MODEL_SHA256 = "d89861d9de982662eeda622bdbc8b52d32366b086c3585516364560e105a154e"


def loop_model_sources():
    from hashlib import sha256
    raw = (ROOT / "formal/HiaCapabilityCallCfg.lean").read_bytes()
    require(sha256(raw).hexdigest() == LOOP_MODEL_SHA256, "reviewed call-CFG model changed")
    require(raw.decode().count("import HiaCapabilityCalls\n") == 1, "call-CFG model import differs")
    return call_model_sources() + "\n" + raw.decode().replace("import HiaCapabilityCalls\n", "")


def operation_proof(row, before, after, label):
    start, finish = label + "_start", label + "_trace"
    lines = ["theorem " + start + " : " + MODEL + "Trace " + before + " " + before +
             " := " + MODEL + "Trace.refl " + before]
    emitted = instruction_lines(row, before, after, start, finish, label)
    lines += [line.replace(MODEL + "Trace []", MODEL + "Trace " + before) for line in emitted]
    return lines, finish


def chain_expression(initial, proofs):
    result = "(" + MODEL + "Trace.refl " + initial + ")"
    for proof in proofs:
        result = "(trace_append " + result + " " + proof + ")"
    return result


def finite_predicate(name, values, typ, predicate, theorem, proofs):
    require(len(values) == len(proofs), "finite predicate proof inventory differs")
    return ["def " + name + " : List " + typ + " := [" + ", ".join(values) + "]",
            "theorem " + theorem + " : ∀ value ∈ " + name + ", " + predicate + " value := by",
            "  exact " + _forall_mem_proof(proofs)]


def _closed_list_proof(caps):
    """Keep every concrete root and parent witness in the kernel proof term."""
    positions = {value["name"]: index for index, value in enumerate(caps)}
    require(len(positions) == len(caps), "closed capability names must be unique")
    members = []
    for index in range(len(caps)):
        proof = "List.mem_cons.mpr (Or.inl rfl)"
        for _ in range(index):
            proof = "List.mem_cons.mpr (Or.inr (" + proof + "))"
        members.append("(" + proof + ")")
    proofs = []
    for value in caps:
        require(value["root"] in positions, "closed capability root is absent")
        index = positions[value["root"]]
        root = "⟨" + cap(caps[index]) + ", " + members[index] + ", rfl⟩"
        if value["parent"] is None:
            parent = "(by intro p same; cases same)"
        else:
            require(value["parent"] in positions, "closed capability parent is absent")
            index = positions[value["parent"]]
            parent = ("(by intro p same; cases same; exact ⟨" + cap(caps[index]) +
                      ", " + members[index] + ", rfl⟩)")
        proofs.append("⟨" + root + ", " + parent + "⟩")
    return _forall_mem_proof(proofs)


def render(trace):
    require(type(trace) is dict and type(trace.get("raw_core_text")) is str, "captured original Core is required")
    require(canonical(trace) == canonical(capture(trace["raw_core_text"].encode("utf-8"))),
            "retained call-CFG trace differs from actual source/checker observations")
    lines = [loop_model_sources(), "namespace HiaActualCallCfgBorrowTrace",
             "open HiaCapabilityRenaming HiaCapabilityLifecycle HiaCapabilityBorrow HiaCapabilityCalls HiaCapabilityCallCfg",
             AUXILIARY]
    ordinals = {block["id"]: number for number, block in enumerate(trace["blocks"])}
    blocks = {block["id"]: block for block in trace["blocks"]}
    world = lambda block, position: "W" + str(ordinals[block]) + "_" + str(position)
    source = lambda block, position: "O" + str(ordinals[block]) + "_" + str(position)
    node = lambda point: "N" + str(ordinals[point[0]]) + "_" + str(point[1])
    original_states, world_states, local_states, local_safe = [], [], [], []
    expanded_runs, source_runs = {}, {}
    for block in trace["blocks"]:
        block_id, ordinal = block["id"], ordinals[block["id"]]
        for position, state in enumerate(block["states"]):
            name = world(block_id, position)
            world_states.append(name)
            lines.append("def " + name + " : List Capability := " + cap_list(state))
        for position, checkpoint in enumerate(block["caller_checkpoints"]):
            name = source(block_id, position)
            original_states.append(name)
            lines.append("def " + name + " : List Capability := " + cap_list(checkpoint["actual"]))
            lines.append("def " + node([block_id, position]) + " : Node := ⟨" + str(ordinal) +
                         ", " + str(position) + ", " + name + "⟩")
    for block in trace["blocks"]:
        block_id, ordinal = block["id"], ordinals[block["id"]]
        for position, row in enumerate(block["observations"]):
            selected = {**row, "source": row.get("resource_source")}
            emitted, theorem = operation_proof(selected, world(block_id, position),
                                                world(block_id, position + 1), "WI" + str(ordinal) + "_" + str(position))
            lines += emitted
            expanded_runs[(block_id, position)] = theorem
        for row in block["source_observations"]:
            if row["kind"] == "operation":
                position = row["operation_index"]
                emitted, theorem = operation_proof(row, source(block_id, position), source(block_id, position + 1),
                                                    "OI" + str(ordinal) + "_" + str(position))
                lines += emitted
                source_runs[(block_id, position)] = theorem

    edge_proofs, edge_values, edge_theorems = {}, [], []
    for edge in trace["edges"]:
        index, block_id, target_id = edge["edge_index"], edge["source_block"], edge["target_block"]
        label = "edge_" + str(index)
        expression, injection = "name", "same"
        for left, right in edge["renaming_swaps"]:
            expression = "swapName " + str(left) + " " + str(right) + " (" + expression + ")"
        for left, right in reversed(edge["renaming_swaps"]):
            injection = "(swapName_injective " + str(left) + " " + str(right) + " _ _ " + injection + ")"
        lines += ["def " + label + "_rename (name : Nat) : Nat := " + expression,
                  "theorem " + label + "_injective : Injective " + label + "_rename := by",
                  "  intro a b same", "  dsimp [" + label + "_rename] at same", "  exact " + injection]
        for kind, before, after in (
            ("original", source(block_id, len(blocks[block_id]["source_observations"])), source(target_id, 0)),
            ("expanded", world(block_id, len(blocks[block_id]["observations"])), world(target_id, 0)),
        ):
            name = label + "_" + kind
            lines += ["theorem " + name + " : Transfer " + before + " " + after + " := by",
                      "  refine ⟨(fun _ => true), " + label + "_rename, ?_, " + label + "_injective, ?_⟩",
                      "  · constructor", "    · intro c member localCap", "      rfl",
                      "    · exact " + _closed_list_proof(edge["before" if kind == "original" else "expanded_before"]),
                      "  · rfl"]
            edge_values.append("(" + before + ", " + after + ")")
            edge_theorems.append(name)
            if kind == "original":
                edge_proofs[index] = name

    context_names, return_names, call_proofs = [], [], {}
    for block in trace["blocks"]:
        block_id, ordinal = block["id"], ordinals[block["id"]]
        for call_index, context in enumerate(block["contexts"]):
            label = str(ordinal) + "_" + str(call_index)
            context_name, returned_name = "C" + label, "E" + label
            context_names.append(context_name)
            return_names.append(returned_name)
            local = lambda position: "L" + label + "_" + str(position)
            for position, state in enumerate(context["actual_callee_states"]):
                name = local(position)
                local_states.append(name)
                local_safe.append(name + "_safe")
                lines.append("def " + name + " : List Capability := " + cap_list(state))
            lines += ["theorem " + local(0) + "_safe : Safe " + local(0) + " := by",
                      "  simp [Safe, Closed, Unique, Compatible, Comparable, " + local(0) + "]"]
            for position, row in enumerate(context["callee_observations"]):
                emitted, theorem = operation_proof(row, local(position), local(position + 1),
                                                    "LI" + label + "_" + str(position))
                lines += emitted
                lines += ["theorem " + local(position + 1) + "_safe : Safe " + local(position + 1) + " :=",
                          "  trace_safe " + theorem + " " + local(position) + "_safe"]
            lines += ["def " + context_name + " : CallContext := {",
                      "  frame := " + world(block_id, context["expanded_start"]) + ",",
                      "  bindings := [" + ", ".join(parameter(b) for b in context["bindings"]) + "],",
                      "  names := " + pair_list(context["name_map"]) + ",",
                      "  roots := " + pair_list(context["root_map"]) + ",",
                      "  origins := " + pair_list(context["origin_map"], optional=True) + ",",
                      "  locals := " + pair_list(context["fresh_local_map"]) + ",",
                      "  prefixes := [" + ", ".join("(" + local(position) + ", " + world(block_id, index) + ")"
                          for position, index in enumerate(context["expanded_state_indices"])) + "],",
                      "  beforeReturn := " + local(len(context["actual_callee_states"]) - 1) + ",",
                      "  afterBody := " + world(block_id, context["expanded_state_indices"][-1]), "}"]
            values = []
            bindings = {binding["formal"]: binding for binding in context["bindings"]}
            for position, returned in enumerate(context["returns"]):
                name = "R" + label + "_" + str(position)
                values.append(name)
                lines += ["def " + name + " : ReturnWitness := {",
                          "  context := " + context_name + ",",
                          "  binding := " + parameter(bindings[returned["formal"]]) + ",",
                          "  origin := " + str(returned["formal"]) + ",",
                          "  kind := " + str(returned["kind"]) + ",",
                          "  value := " + cap(returned["actual_callee_value"]) + ",",
                          "  callerResult := " + cap(returned["actual_caller_result"]) + ",",
                          "  expandedResult := " + cap(returned["expanded_result"]) + ",",
                          "  forwarded := " + str(returned["forwarded"]).lower(), "}"]
            before = source(block_id, context["caller_operation"])
            after = source(block_id, context["caller_operation"] + 1)
            lines += ["def " + returned_name + " : CallReturns := {",
                      "  context := " + context_name + ",",
                      "  returns := [" + ", ".join(values) + "],",
                      "  finished := " + cap_list(context["actual_callee_finish_after"]) + ",",
                      "  callerAfter := " + after + ",",
                      "  expandedAfter := " + world(block_id, context["expanded_end"]), "}",
                      "theorem " + context_name + "_valid : ContextValid " + context_name + " := by",
                      "  unfold ContextValid Ready LocalNamesFresh Access Childless Fresh ParametersPreserved FramePreserved",
                      "  decide",
                      "theorem " + returned_name + "_valid : ReturnsValid " + returned_name + " := by",
                      "  unfold ReturnsValid ReturnValid Childless Fresh FramePreserved",
                      "  decide"]
            body = chain_expression(world(block_id, context["expanded_start"]),
                                    [expanded_runs[(block_id, index)]
                                     for index in range(context["expanded_start"], context["expanded_end"])])
            call_proof = "call_" + label
            lines += ["theorem " + call_proof + "_body : " + MODEL + "Trace " + context_name + ".frame " +
                      returned_name + ".expandedAfter := by",
                      "  change " + MODEL + "Trace " + world(block_id, context["expanded_start"]) + " " +
                      world(block_id, context["expanded_end"]),
                      "  exact " + body,
                      "theorem " + call_proof + " : CertifiedCall " + before + " " + after + " := by",
                      "  refine ⟨" + returned_name + ", " + context_name + "_valid, " + returned_name +
                      "_valid, ?_, rfl, " + call_proof + "_body⟩",
                      "  decide"]
            call_proofs[(block_id, context["caller_operation"])] = call_proof

    lines.append("def observedGraph : List (Node × Node) := [" + ", ".join(
        "(" + node(transition["source"]) + ", " + node(transition["target"]) + ")"
        for transition in trace["transitions"]) + "]")
    operation_edges, cfg_graph_edges = {}, {}
    for index, transition in enumerate(trace["transitions"]):
        before, after = node(transition["source"]), node(transition["target"])
        source_point = tuple(transition["source"])
        if transition["kind"] == "operation":
            proof = "Flow.operation " + source_runs[source_point]
            operation_edges[source_point] = index
        elif transition["kind"] == "call":
            proof = "Flow.call " + call_proofs[source_point]
            operation_edges[source_point] = index
        else:
            proof = "Flow.edge " + edge_proofs[transition["edge_index"]]
            cfg_graph_edges[transition["edge_index"]] = index
        membership = "List.mem_cons.mpr (Or.inl rfl)"
        for _ in range(index):
            membership = "List.mem_cons.mpr (Or.inr (" + membership + "))"
        lines += ["theorem flow_" + str(index) + " : Flow " + before + ".caps " + after + ".caps := " + proof,
                  "theorem graph_member_" + str(index) + " : (" + before + ", " + after + ") ∈ observedGraph :=",
                  "  " + membership]
    lines += ["theorem actual_call_cfg_transitions_refine : GraphValid observedGraph := by",
              "  exact " + _forall_mem_proof(["flow_" + str(index)
                  for index in range(len(trace["transitions"]))])]
    initial = node([trace["entry"], 0])
    lines += ["theorem initial_safe : Safe " + initial + ".caps := by",
              "  simp [Safe, " + initial + ", " + source(trace["entry"], 0) + ", Closed, Unique, Compatible]"]

    reached = {}
    for block in trace["blocks"]:
        block_id = block["id"]
        first_node = node([block_id, 0])
        if block["entry_edge"] is None:
            count, proof = 0, "Walk.refl " + first_node
        else:
            edge = trace["edges"][block["entry_edge"]]
            predecessor = (edge["source_block"], len(blocks[edge["source_block"]]["source_observations"]))
            previous_count, previous_proof = reached[predecessor]
            count = previous_count + 1
            proof = "Walk.next " + previous_proof + " graph_member_" + str(cfg_graph_edges[block["entry_edge"]])
        name = first_node + "_reachable"
        lines.append("theorem " + name + " : Walk observedGraph " + str(count) + " " + initial + " " + first_node + " := " + proof)
        reached[(block_id, 0)] = (count, name)
        for position in range(len(block["source_observations"])):
            previous_count, previous = reached[(block_id, position)]
            count = previous_count + 1
            following = node([block_id, position + 1])
            name = following + "_reachable"
            lines.append("theorem " + name + " : Walk observedGraph " + str(count) + " " + initial + " " + following +
                         " := Walk.next " + previous + " graph_member_" + str(operation_edges[(block_id, position)]))
            reached[(block_id, position + 1)] = (count, name)
    original_safe = []
    for block in trace["blocks"]:
        block_id = block["id"]
        for position in range(len(block["caller_checkpoints"])):
            point = node([block_id, position])
            proof = source(block_id, position) + "_safe"
            lines += ["theorem " + proof + " : Safe " + source(block_id, position) + " :=",
                      "  walk_safe actual_call_cfg_transitions_refine " + reached[(block_id, position)][1] + " initial_safe"]
            original_safe.append(proof)
        first = world(block_id, 0)
        lines += ["theorem " + first + "_safe : Safe " + first + " :=",
                  "  safe_permutation (by decide : " + source(block_id, 0) + ".Perm " + first + ") " +
                  source(block_id, 0) + "_safe"]
        for position in range(len(block["observations"])):
            following = world(block_id, position + 1)
            lines += ["theorem " + following + "_safe : Safe " + following + " :=",
                      "  trace_safe " + expanded_runs[(block_id, position)] + " " + world(block_id, position) + "_safe"]

    lines += _finite_safe("allObserved", original_states + world_states + local_states,
                          original_safe + [name + "_safe" for name in world_states] + local_safe)
    lines += ["theorem actual_call_cfg_all_observed_prefixes_safe : ∀ caps ∈ allObservedStates, Safe caps :=",
              "  allObserved_prefix_safe"]
    lines += finite_predicate("contexts", context_names, "CallContext", "ContextValid", "contexts_valid",
                              [name + "_valid" for name in context_names])
    lines += finite_predicate("returnedCalls", return_names, "CallReturns", "ReturnsValid", "returns_valid",
                              [name + "_valid" for name in return_names])
    lines += ["theorem actual_call_cfg_contexts_and_returns_valid :",
              "    (∀ context ∈ contexts, ContextValid context) ∧ (∀ returned ∈ returnedCalls, ReturnsValid returned) :=",
              "  ⟨contexts_valid, returns_valid⟩"]
    lines += finite_predicate("actualCfgEdges", edge_values, "(List Capability × List Capability)",
                              "(fun edge => Transfer edge.1 edge.2)", "actual_call_cfg_all_edges_transfer",
                              edge_theorems)
    lines += ["theorem actual_call_cfg_any_finite_walk_safe {count : Nat} {last : Node}",
              "    (walk : Walk observedGraph count " + initial + " last) : Safe last.caps :=",
              "  walk_safe actual_call_cfg_transitions_refine walk initial_safe"]

    def emit_path(label, path, start_point):
        current, current_proof = list(start_point), label + "_0"
        lines.append("theorem " + current_proof + " : Walk observedGraph 0 " + node(start_point) + " " +
                     node(start_point) + " := Walk.refl " + node(start_point))
        for position, index in enumerate(path):
            transition = trace["transitions"][index]
            require(transition["source"] == current, "retained graph witness is not a consecutive path")
            current = transition["target"]
            following = label + "_" + str(position + 1)
            lines.append("theorem " + following + " : Walk observedGraph " + str(position + 1) + " " +
                         node(start_point) + " " + node(current) + " := Walk.next " + current_proof +
                         " graph_member_" + str(index))
            current_proof = following
        return current, current_proof

    end, entry_proof = emit_path("entryToCycle", trace["entry_path_transition_indices"], [trace["entry"], 0])
    require(end == trace["cycle_start"], "retained entry witness does not reach cycle start")
    end, cycle_proof = emit_path("actualCycle", trace["cycle_transition_indices"], trace["cycle_start"])
    require(end == trace["cycle_start"], "retained cycle witness is not closed")
    call_indices = [index for index, transition in enumerate(trace["transitions"]) if transition["kind"] == "call"]
    cycle_indices = trace["cycle_transition_indices"]
    period, prefix_length = len(cycle_indices), len(trace["entry_path_transition_indices"])
    lines += ["def cycleTransitionIndices : List Nat := [" + ", ".join(map(str, cycle_indices)) + "]",
              "def callTransitionIndices : List Nat := [" + ", ".join(map(str, call_indices)) + "]",
              "theorem actual_call_cfg_arbitrary_cycle_iterations (iterations : Nat) :",
              "    0 < " + str(period) + " ∧",
              "    (∃ index ∈ cycleTransitionIndices, index ∈ callTransitionIndices) ∧",
              "    Walk observedGraph (" + str(prefix_length) + " + iterations * " + str(period) + ") " +
              initial + " " + node(trace["cycle_start"]) + " := by",
              "  refine ⟨by decide, ?_, ?_⟩",
              "  · refine ⟨" + str(cycle_indices[0]) + ", ?_, ?_⟩",
              "    · decide",
              "    · decide",
              "  · exact walk_append " + entry_proof + " (repeat_cycle " + cycle_proof + " iterations)",
              "theorem actual_call_cfg_access_exclusive {count : Nat} {last : Node}",
              "    (walk : Walk observedGraph count " + initial + " last)",
              "    (a b : Capability) (writeA writeB : Bool)",
              "    (accessA : Access last.caps a writeA) (accessB : Access last.caps b writeB)",
              "    (sameRoot : a.root = b.root) (different : a.name ≠ b.name) :",
              "    a.kind ≠ 3 ∧ b.kind ≠ 3 :=",
              "  accessible_exclusive (actual_call_cfg_any_finite_walk_safe walk).2.2 accessA accessB sameRoot different"]
    return_states = [source(block, position) for block, position in trace["normal_returns"]]
    caller_ids = [value for block in trace["blocks"] for value in block["caller_names"].values()]
    expanded_ids = [value for block in trace["blocks"] for value in block["expanded_names"].values()]
    lines += ["def normalReturns : List (List Capability) := [" + ", ".join(return_states) + "]",
              "theorem actual_call_cfg_normal_returns_discharged : ∀ caps ∈ normalReturns, caps = [] := by",
              "  simp [normalReturns, " + ", ".join(return_states) + "]",
              "def callerDeclarationIds : List Nat := [" + ", ".join(map(str, caller_ids)) + "]",
              "def expandedDeclarationIds : List Nat := [" + ", ".join(map(str, expanded_ids)) + "]",
              "theorem actual_call_cfg_declaration_ids_unique : callerDeclarationIds.Nodup ∧ expandedDeclarationIds.Nodup := by decide",
              "end HiaActualCallCfgBorrowTrace"]
    for name in ("actual_call_cfg_transitions_refine", "actual_call_cfg_all_observed_prefixes_safe",
                 "actual_call_cfg_contexts_and_returns_valid", "actual_call_cfg_all_edges_transfer",
                 "actual_call_cfg_any_finite_walk_safe", "actual_call_cfg_arbitrary_cycle_iterations",
                 "actual_call_cfg_access_exclusive", "actual_call_cfg_normal_returns_discharged",
                 "actual_call_cfg_declaration_ids_unique"):
        lines.append("#print axioms HiaActualCallCfgBorrowTrace." + name)
    result = "\n".join(lines) + "\n"
    require(len(result.encode()) <= 2 << 20, "call-CFG proof input exceeds two MiB")
    return result
