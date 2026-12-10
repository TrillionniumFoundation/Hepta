"""Author a separate compiler candidate without changing the qualified source.

Only private scalar results that cannot reach a public result, operation operand
or branch condition are removed. Every call and potentially trapping/effectful
operation remains. Parameters on control edges are pruned simultaneously; empty
returns with identical parameter types may share one terminal block. These are
compiler-source transformations, not optimizations of user programs, and do not
claim equivalence of interpreter step counts or an existing cold qualification.
"""
from __future__ import annotations

import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as original
from tools import hia_selfhost_limits as limits

SOURCE = "examples/hia_bootstrap/selfhost.hepta"
SOURCE_PIN = {"bytes": 475486,
              "sha256": "d128e3db025798e802847184a95f798b6d9923c5ca5deb601bb35e009e374a6b"}
SCALARS = frozenset(original.TYPES) - {"readbuf", "mutbuf", "buffer", "chain"}
TOTAL = frozenset({"const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap",
                   "bit.and", "bit.or", "bit.xor", "bit.not", "bool.and",
                   "bool.or", "bool.not", "compare.eq", "compare.ne",
                   "compare.lt", "compare.le", "compare.gt", "compare.ge", "select"})


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def edges(block):
    term = block["term"]
    if term["op"] == "jump":
        return [term]
    if term["op"] == "branch":
        return [term["then"], term["else"]]
    return []


def uses(function, *, retain_result):
    """Least scalar edge liveness; retain every entry/resource parameter."""
    blocks = {block["id"]: block for block in function["blocks"]}
    roots = {}
    live = set()
    for block in function["blocks"]:
        name = block["id"]
        roots[name] = {arg for op in block["ops"] for arg in op["args"]}
        term = block["term"]
        if term["op"] == "branch":
            roots[name].add(term["cond"])
        elif term["op"] == "ret" and retain_result:
            roots[name].update(term["values"])
        for param in block["params"]:
            if (name == function["entry"] or param["type"] not in SCALARS
                    or param["name"] in roots[name]):
                live.add((name, param["name"]))
    while True:
        before = set(live)
        for block in function["blocks"]:
            params = {param["name"] for param in block["params"]}
            for edge in edges(block):
                for actual, formal in zip(edge["args"], blocks[edge["target"]]["params"], strict=True):
                    if (edge["target"], formal["name"]) in live and actual in params:
                        live.add((block["id"], actual))
        if live == before:
            break
    result = {name: set(values) for name, values in roots.items()}
    for block in function["blocks"]:
        for edge in edges(block):
            result[block["id"]].update(actual for actual, formal in
                zip(edge["args"], blocks[edge["target"]]["params"], strict=True)
                if (edge["target"], formal["name"]) in live)
    return result, live


def prune_edges(function, live):
    kept = {block["id"]: [i for i, param in enumerate(block["params"])
                          if (block["id"], param["name"]) in live]
            for block in function["blocks"]}
    for block in function["blocks"]:
        for edge in edges(block):
            edge["args"] = [edge["args"][i] for i in kept[edge["target"]]]
        block["params"] = [block["params"][i] for i in kept[block["id"]]]


def private_result_liveness(document, public):
    live = set(public)
    # Resource results and their return-origin contracts are never shortened.
    for function in document["functions"]:
        if (function.get("return_loans") or any(typ not in SCALARS
                                               for typ in function["returns"])):
            live.add(function["name"])
    while True:
        before = set(live)
        for function in document["functions"]:
            required, _ = uses(function, retain_result=function["name"] in live)
            for block in function["blocks"]:
                for op in block["ops"]:
                    if op["op"] == "call" and any(out["name"] in required[block["id"]]
                                                   for out in op["out"]):
                        live.add(op["attrs"]["function"])
        if live == before:
            return live


def compact_private_results(document, *, public=("f0",)):
    """Return a new verified document; the input and public signatures stay put."""
    verify_program(document)
    names = {function["name"] for function in document["functions"]}
    if (type(public) is not tuple or not public or len(public) != len(set(public))
            or not set(public) <= names):
        raise ValueError("explicit existing public function roots are required")
    public = set(public) | set(document.get("exports", ()))
    live = private_result_liveness(document, public)
    removed = {function["name"] for function in document["functions"]
               if function["name"] not in live and function["returns"]}
    result = deepcopy(document)
    for function in result["functions"]:
        _, parameters = uses(function, retain_result=function["name"] in live)
        prune_edges(function, parameters)
        if function["name"] in removed:
            function["returns"] = []
            for block in function["blocks"]:
                if block["term"]["op"] == "ret":
                    block["term"]["values"] = []
        for block in function["blocks"]:
            for op in block["ops"]:
                if op["op"] == "call" and op["attrs"]["function"] in removed:
                    op["out"] = []
    verify_program(result)
    # Remove only now-unobserved total scalar calculations. Read, write, call,
    # allocation, ownership, checked arithmetic/shifts and traps stay ordered.
    eliminated = 0
    for function in result["functions"]:
        while True:
            required, parameters = uses(function, retain_result=True)
            prune_edges(function, parameters)
            count = 0
            for block in function["blocks"]:
                retained = []
                for op in block["ops"]:
                    total = op["op"] in TOTAL or (op["op"] == "int.cast"
                                                   and op["attrs"] == {"mode": "wrap"})
                    if (total and op["out"] and all(out["type"] in SCALARS for out in op["out"])
                            and all(out["name"] not in required[block["id"]] for out in op["out"])):
                        count += 1
                    else:
                        retained.append(op)
                block["ops"] = retained
            eliminated += count
            if not count:
                break
    verify_program(result)
    result = original.compact_authoring_cfg(result)
    merged = 0
    for function in result["functions"]:
        canonical = {}
        aliases = {}
        for block in function["blocks"]:
            if (block["id"] != function["entry"] and not block["ops"]
                    and block["term"] == {"op": "ret", "values": []}):
                shape = json.dumps([{key: value for key, value in param.items() if key != "name"}
                                    for param in block["params"]], sort_keys=True)
                if shape in canonical:
                    aliases[block["id"]] = canonical[shape]
                else:
                    canonical[shape] = block["id"]
        for block in function["blocks"]:
            for edge in edges(block):
                edge["target"] = aliases.get(edge["target"], edge["target"])
        function["blocks"] = [block for block in function["blocks"] if block["id"] not in aliases]
        merged += len(aliases)
    verify_program(result)
    return result, {"private_scalar_results_removed": sorted(removed),
                    "total_scalar_operations_removed": eliminated,
                    "equivalent_empty_return_blocks_merged": merged}


def structure(document):
    return {"functions": len(document["functions"]),
            "blocks": sum(len(fn["blocks"]) for fn in document["functions"]),
            "instructions": sum(len(block["ops"]) for fn in document["functions"] for block in fn["blocks"])}


def source():
    raw = (ROOT / SOURCE).read_bytes()
    if pin(raw) != SOURCE_PIN:
        raise ValueError("unreviewed complete original compiler source")
    document = assemble_program(raw).as_dict()
    candidate, report = compact_private_results(document)
    current = structure(candidate)
    if (current["functions"] > limits.MAX_FUNCTIONS or current["blocks"] > limits.MAX_BLOCKS
            or current["instructions"] > limits.MAX_INSTRUCTIONS):
        raise ValueError("separate compiler candidate exceeds an unchanged source limit")
    generated = render_assembly(candidate).encode()
    assemble_program(generated)
    return generated, {"schema": "hepta.hia.compact-selfhost-source.v1", **report,
        "original_source": {"path": SOURCE, **SOURCE_PIN}, "source": pin(generated),
        "before": structure(document), "after": current,
        "public_functions": ["f0"], "capacity_increased": False,
        "original_source_modified": False, "native_execution_claimed": False,
        "whole_cold_qualified": False, "whole_native_delivery_qualified": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.absolute()
    if output.exists() or output.is_relative_to(ROOT):
        raise ValueError("use a new explicit candidate output outside the qualified source tree")
    raw, report = source()
    with output.open("xb") as stream:
        stream.write(raw)
    print(json.dumps(report, sort_keys=True))


if __name__ == "__main__":
    main()
