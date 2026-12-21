"""Source-bound counted loops with balanced conditional callee CFGs.

This is a separate preparation profile. It retains the ordinary admission
rules and every original call/entry/return tick. It neither expands calls nor
claims that a prepared observation has been checked by Lean.
"""
from __future__ import annotations

from tools.hia_capability_trace import KINDS, canonical, identity, require, selected_reference_checker
from tools.hia_capability_call_cfg_trace import MAX_BLOCKS, MAX_CALLS, MAX_OPS, VIEWS
from tools.hia_nested_counted_call_cfg import _control
from tools.hia_branch_callee_shape import PROFILE, UnsupportedCallProfile, branch_blocks
from tools.hia_counted_resource_witness import SCALAR_OPS, RESOURCE_OPS
from tools import hia_counted_control_bindings as bindings
from tools import hia_branch_callee_metered_control as metered

SCHEMA = "hepta.hia.branch-callee-counted-call-cfg-observation.v1"


def capture(raw):
    core = selected_reference_checker()
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "branch callee Core input bound differs")
    checked = core.verify_program(raw)
    require(checked.structured_bytes is None, "branch callee profile requires primitive Core")
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v8", "branch callee profile requires explicit primitive v8")
    require(2 <= len(document["functions"]) <= 4, "branch callee profile requires two to four functions")
    exports = document.get("exports")
    require(type(exports) is list and len(exports) == 1, "branch callee profile requires one scalar export")
    functions = {fn["name"]: fn for fn in document["functions"]}
    entry = functions[exports[0]]
    require(all(p["type"] not in KINDS for p in entry["params"])
            and all(typ not in KINDS for typ in entry["returns"]), "branch callee entry must have a scalar interface")
    require(2 <= len(entry["blocks"]) <= MAX_BLOCKS, "branch callee caller block bound differs")
    control = _control(entry)
    calls, orders = [], {}
    for fn in functions.values():
        if fn is not entry:
            orders[fn["name"]] = branch_blocks(fn)
            require(all(p["type"] not in KINDS or p["type"] in VIEWS for p in fn["params"])
                    and all(typ not in KINDS or typ in VIEWS for typ in fn["returns"]),
                    "branch callee calls use borrowed views; owner/chain transfer needs another profile")
            require(any(typ in VIEWS for typ in fn["returns"]), "branch callee callees must return a declared loan")
        for block in fn["blocks"]:
            values = block["params"] + [out for op in block["ops"] for out in op["out"]]
            require(len({value["name"] for value in values}) == len(values),
                    "branch callee projection needs unique original SSA slots")
            for index, op in enumerate(block["ops"]):
                require(op["op"] in SCALAR_OPS | RESOURCE_OPS | {"call"},
                        "operation is outside the selected branch callee byte/loan domain")
                if op["op"] == "call":
                    calls.append({"caller": fn["name"], "block": block["id"], "operation": index,
                                  "callee": op["attrs"]["function"], "instruction": op})
    require(1 <= len(calls) <= MAX_CALLS, "branch callee original call-site bound differs")
    require(sum(len(block["ops"]) for fn in functions.values() for block in fn["blocks"]) <= MAX_OPS,
            "branch callee original instruction bound differs")
    by_caller = {name: [row for row in calls if row["caller"] == name] for name in functions}
    visiting, completed, order = set(), set(), []

    def visit(name, incoming=None):
        if name in visiting:
            row = incoming or {}
            raise UnsupportedCallProfile("recursive call graph needs a separate call-depth contract",
                function=row.get("caller"), block=row.get("block"),
                operation=row.get("operation"), callee=name)
        if name in completed:
            return
        visiting.add(name)
        for row in by_caller[name]:
            visit(row["callee"], row)
        visiting.remove(name); completed.add(name); order.append(name)

    visit(entry["name"])
    require(completed == set(functions), "branch callee source contains a function unreachable from its export")
    costs = {}
    for name in order:
        if name == entry["name"]:
            continue
        fn = functions[name]
        selected = {block["id"]: block for block in orders[name]}
        memo, descriptions, balances = {}, {}, {}

        def cost(block_name):
            if block_name in memo:
                return memo[block_name]
            block = selected[block_name]; term = block["term"]
            body = sum(1 + (costs[op["attrs"]["function"]]["total"] if op["op"] == "call" else 0)
                       for op in block["ops"])
            suffix = 0
            if term["op"] == "jump":
                suffix = cost(term["target"])
            elif term["op"] == "branch":
                positive, negative = cost(term["then"]["target"]), cost(term["else"]["target"])
                if positive != negative:
                    raise UnsupportedCallProfile("callee branch arms need equal original tick costs",
                        function=name, block=block_name,
                        actual={"then_ticks": positive, "else_ticks": negative})
                balances[block_name] = {"block": block_name, "then_ticks": positive,
                                        "else_ticks": negative, "equal": True}
                suffix = positive
            else:
                require(term["op"] == "ret", "branch callee lost its original normal return")
            descriptions[block_name] = {"block": block_name, "terminator": term["op"],
                "body": body, "terminator_ticks": 1, "selected_suffix_ticks": suffix}
            memo[block_name] = body + 1 + suffix
            return memo[block_name]

        frame_ticks = cost(fn["entry"])
        require(set(memo) == set(selected), "branch cost check omitted an original source arm")
        costs[name] = {"entry": 1, "frame_ticks": frame_ticks, "total": 1 + frame_ticks,
            "blocks": [descriptions[block["id"]] for block in orders[name]],
            "branch_balances": [balances[block["id"]] for block in orders[name] if block["id"] in balances]}
    blocks = {block["id"]: block for block in entry["blocks"]}
    block_ticks = {name: 1 + sum(1 + (costs[op["attrs"]["function"]]["total"] if op["op"] == "call" else 0)
                               for op in block["ops"]) for name, block in blocks.items()}
    base = 1 + block_ticks[control["setup"]] + block_ticks[control["header"]] + block_ticks[control["finish"]]
    period = block_ticks[control["header"]] + block_ticks[control["body"]]
    from hepta.hia_program import WIDTHS
    require(WIDTHS["usize"] == 64, "branch callee profile word width differs")
    result = {
        "schema": SCHEMA, "profile": PROFILE, "raw_core_text": raw.decode("utf-8"), "source": identity(raw),
        "resource_trace": {"schema": "hepta.hia.branch-callee-admitted-source.v1", "function": entry["name"],
                           "canonical_core_text": checked.canonical_json, "canonical_core": identity(checked.canonical_bytes)},
        "control": control, "calls": calls, "postorder_functions": order, "callee_costs": costs,
        "callee_blocks": {name: [block["id"] for block in ordered] for name, ordered in orders.items()},
        "ticks": {"root_invocation": 1, "blocks": block_ticks, "base": base, "period": period,
                  "normal_formula": "base + input_counter * period",
                  "original_call_entry_and_return_ticks_retained": True,
                  "original_callee_jump_ticks_retained": True,
                  "original_selected_branch_terminator_ticks_retained": True,
                  "unselected_branch_arms_charged": False,
                  "equal_branch_costs_checked_from_both_source_arms": True},
        "kernel_checked": False, "python_implementation_refinement_proved": False,
        "normal_heap_execution_or_allocation_success_proved": False,
        "native_execution_or_wall_time_proved": False, "receipt_authorizes_execution": False,
        "static_resource_walk_kernel_checked": False,
    }
    result["control_projection"] = bindings.capture(document, control, entry["name"])
    result["metered_projection"] = metered.capture(document, control, entry["name"],
        result["control_projection"], result["ticks"], costs)
    return result


def validate_source(source):
    require(type(source) is dict and source.get("profile") == PROFILE
            and type(source.get("raw_core_text")) is str,
            "branch callee source profile or original Core is missing")
    require(canonical(source) == canonical(capture(source["raw_core_text"].encode())),
            "branch callee source observations differ from the original checker")
