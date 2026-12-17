"""Structurally checked source-authoring CFG simplification for HIA generators.

These transformations operate on the compiler author's Core document.  They do
not alter the language accepted by the native compiler or select an optimizer
for user programs.  Every input and result passes the ordinary Core verifier;
that admission is not a whole-program semantic-equivalence proof.
"""
from __future__ import annotations

from copy import deepcopy


def _edges(block):
    term = block["term"]
    if term["op"] == "jump":
        return [(None, term)]
    if term["op"] == "branch":
        return [("then", term["then"]), ("else", term["else"])]
    return []


def _reachable(function):
    blocks = {block["id"]: block for block in function["blocks"]}
    pending, seen = [function["entry"]], set()
    while pending:
        name = pending.pop()
        if name in seen:
            continue
        seen.add(name)
        pending.extend(edge["target"] for _, edge in _edges(blocks[name]))
    return seen


def thread_authoring_branches(document):
    """Compose empty boolean decision blocks into their incoming edges.

    The target contains no operations, branches on one of its parameters, and
    passes only parameters on its outgoing edges.  An incoming unconditional
    jump becomes that exact branch with simultaneous parameter substitution.
    An incoming conditional edge is threaded only when it passes the source
    branch's immutable condition as the target condition: the traversed edge
    already determines its truth value.  Other incoming shapes refuse this
    rewrite.  Entry blocks, self-targeting decisions and graph reachability are
    preserved.  In particular no call, read, trap, resource operation, allocation
    or arithmetic operation is removed, duplicated, reordered or speculated.

    This removes redundant short-circuit joins generated before an if/while
    condition is consumed.  Parallel edge arguments are substituted once, never
    as sequential assignments.  Execution-step budgets are not an equivalence
    claim: the number of control-flow transitions intentionally decreases.
    """
    from hepta.hia_program import verify_program

    # Transform the exact immutable representation that was admitted, rather
    # than re-reading a caller-owned mutable document after verification.
    result = verify_program(document).as_dict()
    for function in result["functions"]:
        while True:
            changed = False
            for target in function["blocks"]:
                term = target["term"]
                if (target["id"] == function["entry"] or target["ops"]
                        or term["op"] != "branch"):
                    continue
                names = [param["name"] for param in target["params"]]
                if term["cond"] not in names:
                    continue
                if any(edge["target"] == target["id"]
                       or not set(edge["args"]) <= set(names)
                       for _, edge in _edges(target)):
                    continue
                replacements = []
                refused = False
                for source in function["blocks"]:
                    for side, edge in _edges(source):
                        if edge["target"] != target["id"]:
                            continue
                        binding = dict(zip(names, edge["args"], strict=True))

                        def mapped(outgoing):
                            return {"target": outgoing["target"],
                                    "args": [binding[value]
                                             for value in outgoing["args"]]}

                        condition = binding[term["cond"]]
                        if side is None:
                            replacement = {"op": "branch", "cond": condition,
                                           "then": mapped(term["then"]),
                                           "else": mapped(term["else"])}
                        elif condition == source["term"]["cond"]:
                            replacement = mapped(term[side])
                        else:
                            refused = True
                            break
                        replacements.append((source, side, replacement))
                    if refused:
                        break
                if refused or not replacements:
                    continue
                # Preserve every operation-bearing block.  A structurally
                # reachable but dynamically impossible arm is not discarded.
                original_terms = [(source, deepcopy(source["term"]))
                                  for source, _, _ in replacements]
                for source, side, replacement in replacements:
                    if side is None:
                        source["term"] = replacement
                    else:
                        source["term"][side] = replacement
                original_blocks = function["blocks"]
                function["blocks"] = [block for block in original_blocks
                                      if block is not target]
                if len(_reachable(function)) != len(function["blocks"]):
                    function["blocks"] = original_blocks
                    for source, original in original_terms:
                        source["term"] = original
                    continue
                changed = True
                break
            if not changed:
                break
    return verify_program(result).as_dict()
