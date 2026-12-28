"""Pass a matching local constant from a sole forward predecessor, within the block arity limit."""


def pool(doc):
    from copy import deepcopy
    from hepta.hia_program import verify_program
    verify_program(doc)
    result=deepcopy(doc)
    for fn in result["functions"]:
        blocks=fn["blocks"]
        incoming={b["id"]:[] for b in blocks}
        for i,b in enumerate(blocks):
            for edge in edges(b["term"]):
                incoming[edge["target"]].append((i,edge))
        for i,b in enumerate(blocks):
            pred=incoming[b["id"]]
            if b["id"]==fn["entry"] or len(pred)!=1 or pred[0][0]>=i:
                continue
            origin,edge=pred[0]
            literals={(op["out"][0]["type"],op["attrs"]["value"]):op["out"][0]["name"]
                      for op in blocks[origin]["ops"] if op["op"]=="const"}
            ops=[]
            for op in b["ops"]:
                if op["op"]=="const" and len(b["params"])<16:
                    name=op["out"][0]
                    key=name["type"],op["attrs"]["value"]
                    if key in literals:
                        b["params"].append(name)
                        edge["args"].append(literals[key])
                        continue
                ops.append(op)
            b["ops"]=ops
    verify_program(result)
    return result
