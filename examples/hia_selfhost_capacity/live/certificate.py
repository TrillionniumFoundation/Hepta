"""A structural certificate for the admitted scalar fragment.

Use the unmodified original graph to expand calls into expression IDs.
Construct the candidate graph separately in evaluation order, ignoring
local names. Compare exact ordered nodes, types, leaves and return IDs.
"""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from fields import need, digest, encode


def trace(obj):
    nodes = []
    functions = {f["name"]:f for f in obj["functions"]}
    entry = functions[obj["exports"][0]]
    header = (obj["module"],entry["name"],entry["params"],entry["returns"],entry["effects"])

    def run(fn, bindings, depth):
        need(depth<=1 and len(fn["blocks"])==1 and not fn["effects"],"finite pure trace")
        scope = {param["name"]:node for param,node in zip(fn["params"],bindings,strict=True)}
        block = fn["blocks"][0]
        for op in block["ops"]:
            inputs = [scope[k] for k in op["args"]]
            output, = op["out"]
            if op["op"]=="call":
                value = run(functions[op["attrs"]["function"]], inputs, depth+1)
            else:
                need(op["op"] in ("bit.or","bit.xor","bit.and","int.add.wrap",
                                   "int.mul.wrap","int.sub.wrap")
                     and not op["attrs"] and len(inputs)==2, "trace opcode")
                value = len(nodes)
                nodes.append((op["op"],output["type"],*inputs))
            need(output["name"] not in scope,"distinct SSA")
            scope[output["name"]] = value
        result, = block["term"]["values"]
        return scope[result]

    # Formal argument i is leaf -1-i. Nonnegative nodes are operations.
    end = run(entry,[-1-i for i in range(len(entry["params"]))],0)
    return header,nodes,end


def certificate(original, target):
    need(len(target["functions"])==1 and original["exports"]==target["exports"], "public ABI")
    left = trace(original)
    right = trace(target)
    need(left==right,"different evaluation traces")
    return dict(operations=len(left[1]), trace=digest(encode(left)))
