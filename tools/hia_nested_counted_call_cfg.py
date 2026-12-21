"""Source-bound counted loops with finite, acyclic original call frames.

This is a separate preparation profile. It retains the ordinary admission
rules and every original call/entry/return tick. It neither expands calls nor
claims that a prepared observation has been checked by Lean.
"""
from __future__ import annotations

from tools.hia_capability_trace import KINDS, canonical, identity, require, selected_reference_checker
from tools.hia_capability_call_cfg_trace import MAX_BLOCKS, MAX_CALLS, MAX_OPS, VIEWS
from tools.hia_counted_call_cfg import _binding, _constant, _transferred, _types
from tools.hia_counted_resource_witness import SCALAR_OPS, RESOURCE_OPS
from tools import hia_counted_control_bindings as bindings
from tools import hia_nested_counted_metered_control as metered

PROFILE = "reference-core-v8-nested-counted-call-cfg-control-v1"
SCHEMA = "hepta.hia.nested-counted-call-cfg-observation.v1"


class UnsupportedCallProfile(ValueError):
    def __init__(self, message, *, function=None, block=None, operation=None, callee=None):
        super().__init__(message)
        self.detail = {
            "code": "E_HIA_NESTED_PROFILE", "profile": PROFILE, "message": message,
            "function": function, "block": block, "operation": operation, "callee": callee,
            "expected": "acyclic single-block borrowed-view callees",
            "kernel_checked": False,
        }


def _control(function):
    """The same exact four-role scalar binding requirements as the leaf profile."""
    blocks = {block["id"]: block for block in function["blocks"]}
    require(len(blocks) == 4, "nested counted profile requires setup, header, body and finish")
    setup = blocks[function["entry"]]
    require(setup["params"] == function["params"] and setup["term"]["op"] == "jump",
            "nested counter setup/parameter binding differs")
    header = blocks[setup["term"]["target"]]
    require(len(header["ops"]) == 1 and header["ops"][0]["op"] == "compare.lt"
            and header["term"]["op"] == "branch", "nested counter header needs its sole positive comparison")
    comparison = header["ops"][0]
    require(len(comparison["args"]) == 2 and len(comparison["out"]) == 1
            and comparison["out"][0]["type"] == "bool"
            and comparison["out"][0]["name"] == header["term"]["cond"],
            "nested counter branch must use the actual comparison")
    zero, counter = comparison["args"]
    header_types = {p["name"]: p["type"] for p in header["params"]}
    require(header_types.get(zero) == header_types.get(counter) == "usize" and zero != counter,
            "nested counter comparison needs distinct unsigned zero/counter parameters")
    body, finish = (blocks[header["term"][side]["target"]] for side in ("then", "else"))
    require({setup["id"], header["id"], body["id"], finish["id"]} == set(blocks),
            "nested counter roles must cover the complete CFG")
    require(body["term"]["op"] == "jump" and body["term"]["target"] == header["id"]
            and finish["term"]["op"] == "ret", "nested counter body/finish control differs")
    require(all(op["op"] != "call" for block in (setup, header, finish) for op in block["ops"]),
            "nested counted calls must occur in the cycle body")
    initial, forward, backward = (_binding(setup["term"], header),
                                 _binding(header["term"]["then"], body),
                                 _binding(body["term"], header))
    arguments = [p["name"] for p in function["params"]]
    require(initial[counter] in arguments
            and function["params"][arguments.index(initial[counter])]["type"] == "usize",
            "nested counter needs an explicit public unsigned input")
    _constant(setup, initial[zero], 0)
    body_counter = _transferred(forward, counter, body)
    body_zero = _transferred(forward, zero, body)
    counter_output = backward[counter]
    decrements = [(index, op) for index, op in enumerate(body["ops"])
                  if any(out["name"] == counter_output for out in op["out"])]
    require(len(decrements) == 1, "nested counter backedge needs one actual subtraction output")
    decrement_position, decrement = decrements[0]
    require(decrement["op"] == "int.sub.wrap" and decrement["attrs"] == {}
            and len(decrement["args"]) == 2 and decrement["args"][0] == body_counter
            and decrement["out"] == [{"name": counter_output, "type": "usize"}],
            "nested counter backedge must subtract from the incoming counter")
    body_one = decrement["args"][1]
    require(body_one in forward and _types(body)[body_one] == "usize",
            "nested counter decrement unit must be an incoming scalar")
    one = forward[body_one]
    require(header_types.get(one) == "usize" and len({zero, one, counter}) == 3,
            "nested counter zero/unit/remaining parameters must be distinct")
    _constant(setup, initial[one], 1)
    require(backward[zero] == body_zero and backward[one] == body_one,
            "nested counter zero/unit must survive the simultaneous backedge")
    require(any(op["op"] == "call" for op in body["ops"]), "nested cycle needs an actual call")
    return {
        "setup": setup["id"], "header": header["id"], "body": body["id"], "finish": finish["id"],
        "counter_parameter": initial[counter], "counter_argument_index": arguments.index(initial[counter]),
        "word_bits": 64, "header_counter": counter, "header_zero": zero, "header_one": one,
        "body_counter": body_counter, "body_zero": body_zero, "body_one": body_one,
        "backedge_counter": counter_output, "decrement_operation": decrement_position,
        "initial_binding": initial, "positive_binding": forward, "backedge_binding": backward,
    }


def capture(raw):
    core = selected_reference_checker()
    require(type(raw) is bytes and 0 < len(raw) <= 1 << 20, "nested Core input bound differs")
    checked = core.verify_program(raw)
    require(checked.structured_bytes is None, "nested profile requires primitive Core")
    document = checked.as_dict()
    require(document["schema"] == "hepta.hia.program.v8", "nested profile requires explicit primitive v8")
    require(2 <= len(document["functions"]) <= 4, "nested profile requires two to four functions")
    exports = document.get("exports")
    require(type(exports) is list and len(exports) == 1, "nested profile requires one scalar export")
    functions = {fn["name"]: fn for fn in document["functions"]}
    entry = functions[exports[0]]
    require(all(p["type"] not in KINDS for p in entry["params"])
            and all(typ not in KINDS for typ in entry["returns"]), "nested entry must have a scalar interface")
    require(2 <= len(entry["blocks"]) <= MAX_BLOCKS, "nested caller block bound differs")
    control = _control(entry)
    calls = []
    for fn in functions.values():
        if fn is not entry:
            if not (len(fn["blocks"]) == 1 and fn["blocks"][0]["id"] == fn["entry"]
                    and fn["blocks"][0]["params"] == fn["params"]
                    and fn["blocks"][0]["term"]["op"] == "ret"):
                raise UnsupportedCallProfile("nested callee needs one normal-return block", function=fn["name"])
            require(all(p["type"] not in KINDS or p["type"] in VIEWS for p in fn["params"])
                    and all(typ not in KINDS or typ in VIEWS for typ in fn["returns"]),
                    "nested calls use borrowed views; owner/chain transfer needs another profile")
            require(any(typ in VIEWS for typ in fn["returns"]), "nested callees must return a declared loan")
        for block in fn["blocks"]:
            values = block["params"] + [out for op in block["ops"] for out in op["out"]]
            require(len({value["name"] for value in values}) == len(values),
                    "nested projection needs unique original SSA slots")
            for index, op in enumerate(block["ops"]):
                require(op["op"] in SCALAR_OPS | RESOURCE_OPS | {"call"},
                        "operation is outside the selected nested byte/loan domain")
                if op["op"] == "call":
                    calls.append({"caller": fn["name"], "block": block["id"], "operation": index,
                                  "callee": op["attrs"]["function"], "instruction": op})
    require(1 <= len(calls) <= MAX_CALLS, "nested original call-site bound differs")
    require(sum(len(block["ops"]) for fn in functions.values() for block in fn["blocks"]) <= MAX_OPS,
            "nested original instruction bound differs")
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
    require(completed == set(functions), "nested source contains a function unreachable from its export")
    costs = {}
    for name in order:
        if name == entry["name"]:
            continue
        fn = functions[name]
        body = sum(1 + (costs[op["attrs"]["function"]]["total"] if op["op"] == "call" else 0)
                   for op in fn["blocks"][0]["ops"])
        costs[name] = {"entry": 1, "body": body, "return": 1, "total": 1 + body + 1}
    blocks = {block["id"]: block for block in entry["blocks"]}
    block_ticks = {name: 1 + sum(1 + (costs[op["attrs"]["function"]]["total"] if op["op"] == "call" else 0)
                               for op in block["ops"]) for name, block in blocks.items()}
    base = 1 + block_ticks[control["setup"]] + block_ticks[control["header"]] + block_ticks[control["finish"]]
    period = block_ticks[control["header"]] + block_ticks[control["body"]]
    from hepta.hia_program import WIDTHS
    require(WIDTHS["usize"] == 64, "nested profile word width differs")
    result = {
        "schema": SCHEMA, "profile": PROFILE, "raw_core_text": raw.decode("utf-8"), "source": identity(raw),
        "resource_trace": {"schema": "hepta.hia.nested-admitted-source.v1", "function": entry["name"],
                           "canonical_core_text": checked.canonical_json, "canonical_core": identity(checked.canonical_bytes)},
        "control": control, "calls": calls, "postorder_functions": order, "callee_costs": costs,
        "ticks": {"root_invocation": 1, "blocks": block_ticks, "base": base, "period": period,
                  "normal_formula": "base + input_counter * period",
                  "original_call_entry_and_return_ticks_retained": True},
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
            "nested source profile or original Core is missing")
    require(canonical(source) == canonical(capture(source["raw_core_text"].encode())),
            "nested source observations differ from the original checker")
