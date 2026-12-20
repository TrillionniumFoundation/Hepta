"""Explicit source boundary for finite unconditional callee CFG paths."""
from tools.hia_capability_trace import require
from tools.hia_capability_call_cfg_trace import MAX_BLOCKS

PROFILE = "reference-core-v8-linear-callee-counted-call-cfg-control-v1"


class UnsupportedCallProfile(ValueError):
    def __init__(self, message, *, function=None, block=None, operation=None, callee=None, actual=None):
        super().__init__(message)
        self.detail = {
            "code": "E_HIA_LINEAR_CALLEE_PROFILE", "profile": PROFILE, "message": message,
            "function": function, "block": block, "operation": operation, "callee": callee,
            "actual": actual, "expected": "finite unconditional callee jumps ending at one normal return",
            "conditional_callee_branches_supported": False, "recursive_calls_supported": False,
            "kernel_checked": False,
        }


def linear_blocks(function):
    """Retain actual blocks in their unique admitted path without rewriting."""
    blocks = {block["id"]: block for block in function["blocks"]}
    require(len(blocks) == len(function["blocks"]), "linear callee repeats a block identity")
    require(1 <= len(blocks) <= MAX_BLOCKS, "linear callee exceeds the original block bound")
    require(function["entry"] in blocks and blocks[function["entry"]]["params"] == function["params"],
            "linear callee must retain the original entry parameter order")
    ordered, visited, current = [], set(), function["entry"]
    while True:
        if current in visited:
            raise UnsupportedCallProfile("callee backedge needs a separate loop contract",
                function=function["name"], block=current, actual="repeated block")
        block = blocks[current]; visited.add(current); ordered.append(block)
        values = block["params"] + [out for op in block["ops"] for out in op["out"]]
        require(len({row["name"] for row in values}) == len(values), "linear callee needs unique original SSA slots")
        kinds = {row["name"]: row["type"] for row in values}
        term = block["term"]
        if term["op"] == "ret":
            require([kinds[name] for name in term["values"]] == function["returns"],
                    "linear callee return slots differ from its original signature")
            break
        if term["op"] != "jump":
            raise UnsupportedCallProfile("conditional callee branch needs another profile",
                function=function["name"], block=current, actual=term["op"])
        require(term["target"] in blocks, "linear callee jump target is missing")
        target = blocks[term["target"]]
        require([kinds[name] for name in term["args"]] == [row["type"] for row in target["params"]],
                "linear callee jump must retain simultaneous typed argument order")
        current = term["target"]
    if visited != set(blocks):
        raise UnsupportedCallProfile("linear callee has an unreachable original block",
            function=function["name"], actual=sorted(set(blocks) - visited))
    return ordered
