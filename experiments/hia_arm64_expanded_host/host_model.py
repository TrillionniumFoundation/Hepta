# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent checked Core to AArch64 model used only to test exact output."""
import inspect
from pathlib import Path
import re

from census import digest


def canonical(program):
    # Start from checked Core, never from an emitter packet. Only this
    # reference model renames the checked input for the old host oracle.
    from hepta.hia_agent_assembly import render_assembly
    doc=program.as_dict()
    fs=doc["functions"]
    order={f["name"]:f"f{i}" for i,f in enumerate(fs)}
    if fs[0]["name"]=="f0":
        if any(not re.fullmatch(r"f(?:0|[1-9][0-9]{0,2})",s) or int(s[1:])>=192 for s in order):
            raise ValueError("function name")
        for f in fs:
            f["name"]=order[f["name"]]
            for b in f["blocks"]:
                for op in b["ops"]:
                    if op["op"]=="call":
                        attrs=op["attrs"]
                        attrs["function"]=order[attrs["function"]]
        return render_assembly(doc).encode()
    fn,=fs
    if re.match(r"f[0-9]",fn["name"]):
        raise ValueError("reserved function prefix")
    fn["name"]="f0"
    ids={}
    def define(v):
        original=v["name"]
        if original in ids:
            raise ValueError("expected global SSA uniqueness")
        ids[original]=f"v{len(ids)}"
        v["name"]=ids[original]
    for v in fn["params"]:
        define(v)
    blocks=fn["blocks"]
    labels={b["id"]:f"b{i}" for i,b in enumerate(blocks)}
    fn["entry"]=labels[fn["entry"]]
    def edge(t):
        t["target"]=labels[t["target"]]
        t["args"]=[ids[v] for v in t["args"]]
    for i,b in enumerate(blocks):
        b["id"]=labels[b["id"]]
        for p in b["params"]:
            if i==0:
                p["name"]=ids[p["name"]]
            else:
                define(p)
        for op in b["ops"]:
            op["args"]=[ids[v] for v in op["args"]]
            for v in op["out"]:
                define(v)
        t=b["term"]
        if t["op"]=="jump":
            edge(t)
        elif t["op"]=="branch":
            t["cond"]=ids[t["cond"]]
            edge(t["then"])
            edge(t["else"])
        else:
            t["values"]=[ids[v] for v in t["values"]]
    return render_assembly(doc).encode()


def model(root):
    from generate import bind
    cli=bind(root)
    from hepta.hia_agent_assembly import assemble_program
    wide,code=cli.r.wide,cli.r.n.encoding
    for module,key in (
        (wide,"933be7a20974005964e739eed2fbcdda6ffbbf6e9d2d0821ca7cc5a107d7058a"),
        (code,"95be9d22ab60c1c274bf743d9e58289291265799a19e20430c0be0d579023588"),
    ):
        if digest(Path(module.__file__).read_bytes())!=key:
            raise ValueError("oracle changed")

    def number(token):
        if not re.fullmatch(r"v(?:0|[1-9][0-9]{0,3})",token) or int(token[1:])>=3520:
            raise ValueError("SSA identifier")
        return int(token[1:])

    # The predecessor emits high loads relative to SP+32768, with 12-bit
    # scaled offsets. Use a ceiling on the maximum byte offset of all Core
    # definitions, independent of the native reader's row and operand scan.
    admission=inspect.getsource(wide.admit)
    if admission.count("256")!=3 or admission.count(" 256")!=2:
        raise ValueError("expected two label constraints and one digest")
    policy=dict(wide.admit.__globals__,number=number)
    exec(admission.replace(" 256"," 512"),policy)
    admit=policy["admit"]
    original=inspect.getsource(code.reference)
    for old,new in (
        ("nth < 4608","nth < 7168"),
        ('pages = 9 if any(n(v["name"]) >= 4096 for v in variables) else 8',
         'pages = max([8]+[(16*(65+number(v["name"]))+4095)//4096 for v in variables])')
    ):
        if original.count(old)!=1:
            raise ValueError("unexpected reference")
        original=original.replace(old,new)
    scope=dict(code.reference.__globals__,number=number)
    exec(original,scope)
    emit=scope["reference"]

    def product(raw):
        names=re.findall(rb"^fn ([^(]+)\(",raw,re.MULTILINE)
        if names!=[f"f{i}".encode() for i in range(len(names))]:
            raw=canonical(assemble_program(raw))
        typed=admit(raw)
        text=emit(typed)
        return cli.standalone(text),text
    return product
