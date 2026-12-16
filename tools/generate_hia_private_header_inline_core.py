"""Expand the fixed private-word helper in complete compiler source Core.

All functions and unrelated Core remain. Existing whole-Core validators apply.
Removing calls changes budget debit and frame allocation, requiring separate
native, resource, cold and release qualification.
"""
from __future__ import annotations
import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_admitted_core_projection import _wire
from hepta.hia_private_header_core_contract import _partition as predecessor_partition
ROOT = Path(__file__).resolve().parents[1]
PARENT = "examples/hia_bootstrap/selfhost_private_header_word.hepta"
PARENT_PIN = (477549, "04cdb3aa1baf9cb0da7f14a58b47e30d74207cc637e62c38500d664578e0e2a7")
PARENT_CORE_PIN = (1190239, "a9920787af573ecae4ae11030d4a1c3f4de08c641cf738e1447dfdfda6b79ff6")
PREFIX = "examples/hia_bootstrap/selfhost_private_header_inline"
PROFILE = "hepta.hia.private-header-inline-core.v1"

def require(ok, message):
    if not ok:
        raise ValueError(message)

def pin(raw):
    return len(raw), sha256(raw).hexdigest()

def parent_core(raw):
    require(type(raw) is bytes and pin(raw) == PARENT_PIN, "complete predecessor HIA differs")
    checked = assemble_program(raw)
    require(checked.structured_bytes is None and pin(checked.canonical_bytes) == PARENT_CORE_PIN,
            "complete primitive predecessor Core differs")
    return checked.as_dict()

def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, (list, dict)):
        for child in (value.values() if isinstance(value, dict) else value):
            yield from strings(child)

def rename(operation, mapping):
    op = copy.deepcopy(operation)
    op["args"] = [mapping[name] for name in op["args"]]
    for output in op["out"]:
        output["name"] = mapping[output["name"]]
    return op

def expand(parent):
    require(pin(_wire(parent)) == PARENT_CORE_PIN, "complete predecessor Core differs")
    require([f["name"] for f in parent["functions"]] == ["f"+str(i) for i in range(128)],
            "complete original function order differs")
    helper = parent["functions"][127]
    require(helper["params"] == [{"name":"v0","type":"mutbuf"},{"name":"v1","type":"u64"}]
            and helper["returns"] == ["u64"] and helper["entry"] == "b0"
            and helper["effects"] == ["read","write","trap"] and len(helper["blocks"]) == 1,
            "complete helper interface differs")
    body = helper["blocks"][0]
    require(body["params"] == helper["params"] and body["term"] == {"op":"ret","values":["v5"]}
            and [op["op"] for op in body["ops"]] ==
            ["int.cast","buffer.load.u64.le","const","bit.and"], "helper body differs")
    current, edits = copy.deepcopy(parent), []
    for fi, function in enumerate(current["functions"]):
        used = set(strings(function))
        for bi, block in enumerate(function["blocks"]):
            rewritten = []
            for oi, op in enumerate(block["ops"]):
                if op["op"] != "call" or op["attrs"].get("function") != "f127":
                    rewritten.append(op)
                    continue
                require(set(op) == {"op","args","attrs","out"} and op["attrs"] == {"function":"f127"}
                        and len(op["args"]) == 2 and len(op["out"]) == 1
                        and op["out"][0]["type"] == "u64", "private call interface differs")
                names = ["private_header_inline_"+str(len(edits))+"_v"+str(i) for i in (2,3,4)]
                require(not used.intersection(names), "source expansion temporary collision")
                used.update(names)
                mapping = dict(zip(("v0","v1","v2","v3","v4","v5"),
                    (*op["args"],*names,op["out"][0]["name"]),strict=True))
                replacement = [rename(value, mapping) for value in body["ops"]]
                edits.append({"function_index":fi,"block_index":bi,"original_op_index":oi,
                    "current_op_index":len(rewritten),"original":copy.deepcopy(op),
                    "replacement":copy.deepcopy(replacement)})
                rewritten.extend(replacement)
            block["ops"] = rewritten
    require(len(edits) == 179 and current["functions"][127] == helper, "complete expansion count/helper differs")
    require(sum(len(b["ops"]) for f in current["functions"] for b in f["blocks"]) == 8724,
            "complete operation count differs")
    return current, edits

def restore(current, parent):
    expected, edits = expand(parent)
    require(current == expected, "complete expansion differs")
    inverse = copy.deepcopy(current)
    for edit in reversed(edits):
        operations = inverse["functions"][edit["function_index"]]["blocks"][edit["block_index"]]["ops"]
        at = edit["current_op_index"]
        require(operations[at:at+4] == edit["replacement"], "complete inverse operation span differs")
        operations[at:at+4] = [copy.deepcopy(edit["original"])]
    require(inverse == parent and pin(_wire(inverse)) == PARENT_CORE_PIN,
            "complete predecessor inverse differs")
    return inverse

def outputs(parent_bytes):
    parent = parent_core(parent_bytes)
    current, edits = expand(parent)
    require(restore(current,parent) == parent, "whole source relation differs")
    raw = render_assembly(current).encode()
    checked = assemble_program(raw)
    require(checked.structured_bytes is None and checked.as_dict() == current,
            "expanded HIA failed complete unchanged admission")
    partition = predecessor_partition(parent)
    partition.update(scope="whole-program", root=None)
    products = {PREFIX+".hepta":raw, PREFIX+".core.json":checked.canonical_bytes,
                PREFIX+".partition.json":_wire(partition)}
    relation = {"schema":PROFILE,"predecessor_hia":dict(zip(("bytes","sha256"),pin(parent_bytes))),
        "predecessor_core":dict(zip(("bytes","sha256"),PARENT_CORE_PIN)),
        "functions":128,"ordinary_operations":8724,"expanded_calls":len(edits),
        "complete_inverse_equal":True,"helper_retained":True,"unrelated_core_unchanged":True,
        "finite_call_budget_equivalence_claimed":False,"stack_frame_equivalence_claimed":False,
        "native_executed":False,"cold_qualified":False,"edits":edits}
    return products, relation

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args(argv)
    products, relation = outputs((ROOT/PARENT).read_bytes())
    for name,raw in products.items():
        path = ROOT/name
        if args.check:
            require(path.read_bytes() == raw,"complete generated source differs: "+name)
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            if not path.exists() or path.read_bytes() != raw:
                path.write_bytes(raw)
    print(json.dumps({key:value for key,value in relation.items() if key != "edits"} |
        {"outputs":{name:dict(zip(("bytes","sha256"),pin(raw))) for name,raw in products.items()}},sort_keys=True))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
