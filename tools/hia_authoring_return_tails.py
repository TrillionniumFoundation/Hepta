"""Share alpha-equivalent return tails in checked authoring output.

This pass is used only while generating the HCL1 producer. It does not change
native compiler limits or optimize a caller's submitted program. Incoming
edges keep every argument in its original position. Equal tails therefore
bind equal typed parameters, execute the same ordered operations (including
calls, memory effects and traps), and return the same values. Entry blocks,
non-return control flow and function interfaces are retained.
"""
from __future__ import annotations

from copy import deepcopy
import json

from hepta.hia_program import verify_program


def _return_signature(block):
    aliases = {param["name"]: "p" + str(index)
               for index, param in enumerate(block["params"])}
    result = {"params": [deepcopy(param["type"]) for param in block["params"]],
              "ops": []}
    serial = 0
    for operation in block["ops"]:
        row = deepcopy(operation)
        row["args"] = [aliases[name] for name in operation["args"]]
        for output in row["out"]:
            old = output["name"]
            output["name"] = "v" + str(serial)
            aliases[old] = output["name"]
            serial += 1
        result["ops"].append(row)
    result["term"] = {"op": "ret",
                      "values": [aliases[name] for name in block["term"]["values"]]}
    return json.dumps(result, sort_keys=True, separators=(",", ":"), allow_nan=False)


def share_authoring_return_tails(document):
    """Verify first, share whole equal tails, then verify the detached result."""
    result = verify_program(document).as_dict()
    for function in result["functions"]:
        first = {}
        redirect = {}
        for block in function["blocks"]:
            if block["id"] == function["entry"] or block["term"]["op"] != "ret":
                continue
            signature = _return_signature(block)
            if signature in first:
                redirect[block["id"]] = first[signature]
            else:
                first[signature] = block["id"]
        for block in function["blocks"]:
            term = block["term"]
            edges = ([term] if term["op"] == "jump" else
                     [term["then"], term["else"]] if term["op"] == "branch" else [])
            for edge in edges:
                edge["target"] = redirect.get(edge["target"], edge["target"])
        function["blocks"] = [block for block in function["blocks"]
                              if block["id"] not in redirect]
    verify_program(result)
    return result
