"""Explicit source boundary for acyclic callees with one conditional branch.

Both branch arms remain in the reflected source. The source cost projection
separately checks equal arm costs; this is not a rule of the ordinary checker.
"""
from tools.hia_capability_trace import require
from tools.hia_capability_call_cfg_trace import MAX_BLOCKS

PROFILE = "reference-core-v8-balanced-branch-callee-counted-call-cfg-control-v1"


class UnsupportedCallProfile(ValueError):
    def __init__(self, message, *, function=None, block=None, operation=None, callee=None, actual=None):
        super().__init__(message)
        self.detail = {
            "code": "E_HIA_BRANCH_CALLEE_PROFILE", "profile": PROFILE, "message": message,
            "function": function, "block": block, "operation": operation, "callee": callee,
            "actual": actual,
            "expected": "finite acyclic callee CFG with at most one Boolean branch and equal arm costs",
            "conditional_callee_branches_supported": True,
            "recursive_calls_supported": False, "callee_loops_supported": False,
            "equal_arm_costs_required": True, "kernel_checked": False,
        }


def branch_blocks(function):
    """Check every original block/edge; return deterministic source preorder."""
    blocks = {block["id"]: block for block in function["blocks"]}
    require(len(blocks) == len(function["blocks"]), "branch callee repeats a block identity")
    require(1 <= len(blocks) <= MAX_BLOCKS, "branch callee exceeds the original block bound")
    require(function["entry"] in blocks and blocks[function["entry"]]["params"] == function["params"],
            "branch callee must retain the original entry parameter order")
    branch_count = sum(block["term"]["op"] == "branch" for block in blocks.values())
    if branch_count > 1:
        raise UnsupportedCallProfile("multiple callee branch sites need another profile",
                                     function=function["name"], actual=branch_count)
    ordered, visited, active = [], set(), set()

    def visit(name):
        if name in active:
            raise UnsupportedCallProfile("callee backedge needs a separate loop contract",
                function=function["name"], block=name, actual="repeated active block")
        if name in visited:
            return
        require(name in blocks, "branch callee target is missing")
        block = blocks[name]; active.add(name); ordered.append(block)
        values = block["params"] + [out for op in block["ops"] for out in op["out"]]
        require(len({row["name"] for row in values}) == len(values),
                "branch callee needs unique original SSA slots")
        kinds = {row["name"]: row["type"] for row in values}
        term = block["term"]
        if term["op"] == "ret":
            require([kinds[value] for value in term["values"]] == function["returns"],
                    "branch callee return slots differ from its original signature")
            edges = []
        elif term["op"] == "jump":
            edges = [term]
        elif term["op"] == "branch":
            require(kinds.get(term["cond"]) == "bool", "branch callee guard must retain its original Boolean type")
            edges = [term["then"], term["else"]]
        else:
            raise UnsupportedCallProfile("callee requires normal return, jump, or Boolean branch",
                function=function["name"], block=name, actual=term["op"])
        for edge in edges:
            require(edge["target"] in blocks, "branch callee edge target is missing")
            require([kinds[value] for value in edge["args"]] ==
                    [row["type"] for row in blocks[edge["target"]]["params"]],
                    "branch callee edge must retain simultaneous typed argument order")
            visit(edge["target"])
        active.remove(name); visited.add(name)

    visit(function["entry"])
    if visited != set(blocks):
        raise UnsupportedCallProfile("branch callee has an unreachable original block",
                                     function=function["name"], actual=sorted(set(blocks) - visited))
    return ordered
