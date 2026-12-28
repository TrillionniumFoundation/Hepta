"""Eliminate forwarding boolean joins in the validated HIA assembly reader."""
import argparse
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys


BASE="1731a76e5aa0126d73058cea2f3e123495340b86fcdd786489d959d699a84c81"


def edges(term):
    if term["op"]=="branch":
        return (term["then"],term["else"])
    if term["op"]=="jump":
        return (term,)
    return ()


def environment(edge,block):
    return {p["name"]:a for p,a in zip(block["params"],edge["args"],strict=True)}


def substitute(term,args):
    result=deepcopy(term)
    if result["op"]=="branch":
        result["cond"]=args.get(term["cond"],term["cond"])
    if result["op"]=="ret":
        result["values"]=[args.get(a,a) for a in result["values"]]
    for edge in edges(result):
        edge["args"]=[args.get(a,a) for a in edge["args"]]
    return result


def shorten(fn):
    blocks={b["id"]:b for b in fn["blocks"]}
    changed=False
    for b in list(blocks.values()):
        term=b["term"]
        for i,e in enumerate(edges(term)):
            dest=blocks[e["target"]]
            if dest["ops"] or dest["term"]["op"]!="branch" or dest is b or dest["id"]==fn["entry"]:
                continue
            replacement=substitute(dest["term"],environment(e,dest))
            if any(edge["target"]==dest["id"] for edge in edges(replacement)):
                continue
            if term["op"]=="jump":
                b["term"]=replacement
                changed=True
            elif term["cond"]==replacement["cond"]:
                # On this edge the predecessor already tested exactly this
                # boolean. Argument substitution is simultaneous.
                term["then" if i==0 else "else"]=replacement["then" if i==0 else "else"]
                changed=True
    if changed:
        reachable=set()
        pending=[fn["entry"]]
        while pending:
            name=pending.pop()
            if name not in reachable:
                reachable.add(name)
                pending.extend(e["target"] for e in edges(blocks[name]["term"]))
        if any(b["ops"] and b["id"] not in reachable for b in blocks.values()):
            raise ValueError("unreachable operation")
        fn["blocks"]=[b for b in blocks.values() if b["id"] in reachable]
    return changed


def optimize(doc):
    result=deepcopy(doc)
    for fn in result["functions"]:
        before=sum(len(b["ops"]) for b in fn["blocks"])
        for _ in range(1+len(fn["blocks"])*3):
            if shorten(fn):
                continue
            break
        else:
            raise ValueError("flow fixed point")
        if before!=sum(len(b["ops"]) for b in fn["blocks"]):
            raise ValueError("operation count")
    return result


def generate(root,source,mode):
    raw=source.read_bytes()
    if sha256(raw).hexdigest()!=BASE:
        raise ValueError("different reader")
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    from tools.generate_hia_selfhost import compact_authoring_cfg,fold_authoring_constants
    doc=assemble_program(raw).as_dict()
    if render_assembly(doc).encode()!=raw:
        raise ValueError("noncanonical source")
    doc=compact_authoring_cfg(optimize(doc))
    if mode=="combined":
        doc=fold_authoring_constants(doc)
    return render_assembly(doc).encode()


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root",type=Path,required=True)
    p.add_argument("--source",type=Path,required=True)
    p.add_argument("mode",choices=("thread","combined"))
    sys.stdout.buffer.write(generate(**vars(p.parse_args())))
