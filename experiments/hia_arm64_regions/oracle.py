# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Recheck guarded Core translation with a separate A64 encoder and Clang."""
from collections import Counter
import inspect
import json
from pathlib import Path
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import extend


def check(ok,reason):
    if not ok:
        raise ValueError(reason)


def words():
    # Resolve all local branches with the integrated assembler. No object
    # code or external tools are required when using the HIA compiler itself.
    with TemporaryDirectory() as folder:
        obj=Path(folder)/"anchor.o"
        subprocess.run(["clang-21","-target","aarch64-linux-gnu","-c",HERE/"anchor.S","-o",obj],check=True)
        raw=obj.read_bytes()
        check(raw[:6]==b"\x7fELF\x02\x01" and raw[18:20]==b"\xb7\0","ELF machine")
        table,=struct.unpack_from("<Q",raw,40)
        size,count,names=struct.unpack_from("<HHH",raw,58)
        check(size==64 and names<count,"ELF sections")
        start,=struct.unpack_from("<Q",raw,table+size*names+24)
        sections=[]
        for i in range(count):
            at=table+i*size
            index,tag=struct.unpack_from("<II",raw,at)
            check(tag not in (4,9),"unexpected relocation")
            if raw[start+index:start+index+6]==b".text\0":
                sections.append(struct.unpack_from("<QQ",raw,at+24))
        (off,n),=sections
        check(n==62*4,"instruction count")
        result=struct.unpack_from("<62I",raw,off)
        check(result[51:]==result[24:35],"forward loop")
        return result


def reference(original,once):
    original=once(original,'                mem(True, 0, n(t["values"][0]))',
                  '                if t["values"]:\n                    mem(True, 0, n(t["values"][0]))')
    original=once(original,'word = op.endswith(".u64.le")',
                  'word = op.endswith((".u64.le",".u64.be"))')
    original=once(original,'            if name == "buffer.fill_range":','''            if name in ("buffer.copy_range","buffer.move_within"):
                moving=name=="buffer.move_within"
                if moving:
                    for word in anchor[37:41]:
                        emit(word)
                mem(True,14,n(args[0])+1)
                for word in anchor[:11]:
                    emit(word)
                mem(True,14,n(args[0 if moving else 1])+1)
                for word in anchor[11:24]:
                    emit(word)
                for word in (anchor[41:] if moving else anchor[24:35]):
                    emit(word)
                return
            if name=="borrow.read":
                dest=n(out[0]["name"])
                mem(True,10,n(args[0])+1)
                mem(False,9,dest)
                mem(False,10,dest+1)
                return
            if name == "buffer.fill_range":''')
    original=once(original,'        if name == "const":','''        if name=="loan.end":
            return
        if name == "const":''')
    return once(original,'                memory(name, args)','''                if name=="buffer.store.u64.be":
                    emit(anchor[36])
                memory(name, args)
                if name=="buffer.load.u64.be":
                    emit(anchor[35])''')


def canonical(program):
    """Build labels and SSA maps from checked Core only."""
    from hepta.hia_agent_assembly import render_assembly
    import re
    doc=program.as_dict()
    functions=doc["functions"]
    order={f["name"]:f"f{i}" for i,f in enumerate(functions)}
    for i,f in enumerate(functions):
        named=not re.fullmatch(r"f[0-9]+",f["name"])
        if named and i:
            check(not f["params"] and not f["returns"] and not f["effects"],"unit signature")
        f["name"]=order[f["name"]]
        labels={b["id"]:f"b{j}" if named else b["id"] for j,b in enumerate(f["blocks"])}
        f["entry"]=labels[f["entry"]]
        ids={}
        def bind(v):
            old=v["name"]
            check(old not in ids,"SSA duplicate")
            if named:
                new=f"v{len(ids)}"
            elif re.fullmatch("v[0-9]+",old):
                new=old
            else:
                new=f"v{3519-sum(not re.fullmatch('v[0-9]+',k) for k in ids)}"
            ids[old]=new
            v["name"]=new
        def edge(data):
            data["target"]=labels[data["target"]]
            data["args"]=[ids[v] for v in data["args"]]
        for value in f["params"]:
            bind(value)
        for j,b in enumerate(f["blocks"]):
            b["id"]=labels[b["id"]]
            for value in b["params"]:
                if j==0:
                    value["name"]=ids[value["name"]]
                else:
                    bind(value)
            for op in b["ops"]:
                if op["op"]=="call":
                    attrs=op["attrs"]
                    attrs["function"]=order[attrs["function"]]
                op["args"]=[ids[v] for v in op["args"]]
                for value in op["out"]:
                    bind(value)
            t=b["term"]
            if t["op"]=="ret":
                t["values"]=[ids[v] for v in t["values"]]
            elif t["op"]=="branch":
                t["cond"]=ids[t["cond"]]
                edge(t["then"])
                edge(t["else"])
            else:
                edge(t)
        check(len(set(ids.values()))==len(ids),"SSA map")
    return render_assembly(doc).encode()


def admit_units(text,once):
    text=once(text,'len(f["returns"]) == 1 and f["returns"][0] in WIDTH and',
              '(not f["returns"] or (len(f["returns"]) == 1 and f["returns"][0] in WIDTH)) and')
    return once(text,'WIDTH[f["returns"][0]]','WIDTH[f["returns"][0]] if f["returns"] else 0')


def model(root):
    generate,_=extend.setup(root)
    import host_model
    once=generate.once
    src=inspect.getsource(host_model.model)
    src=once(src,"policy=dict(wide.admit.__globals__,number=number)",
             "policy=dict(wide.admit.__globals__,number=number,TAGS=tuple(wide.TAGS)+more,"
             "WIDTH=dict(wide.WIDTH,readbuf=128))")
    src=once(src,"exec(original,scope)","scope['anchor']=fixed; exec(modify(original,once),scope)")
    src=once(src,"admission=inspect.getsource(wide.admit)",
             "admission=units(inspect.getsource(wide.admit),once)")
    src=once(src,'if names!=[f"f{i}".encode() for i in range(len(names))]:','if names:')
    scope=dict(vars(host_model),more=extend.MORE,fixed=words(),modify=reference,once=once,
               canonical=canonical,units=admit_units)
    exec(src,scope)
    return scope["model"](root)


def verify(root,old,work,dual):
    product=model(root)
    from census import compare,digest
    def pinned(path,expected):
        data=path.read_bytes()
        check(not path.is_symlink() and digest(data)==expected,str(path))
        return data
    pinned(old,"5b8e1d174f3c24238b06e318f2d1cc8b27d71cffc4517753acd80445d25f89ed")
    src=pinned(work/"new.hepta","b81d15e97584ca4e89da7808913b2cb69905265f7af052eee024758240b18256")
    check(extend.source(root)==src,"authoring")
    image,body=product(src)
    for i in range(1,4):
        actual=pinned(work/f"g{i}","faf0dfc09d695c875735c3205fb4ac0043b318c3680c5451b19c640d8e2149aa")
        check(image==actual,"compiler image")
    print("compiler",len(image),len(body),digest(body),file=sys.stderr,flush=True)
    folders={"tree":root,"dual/src":dual/"src","dual/targets":dual/"targets"}
    baseline=root/"experiments/hia_arm64_expanded_host"
    previous=[]
    for ledger in ["corpus.jsonl","dual.jsonl"]:
        previous.extend(map(json.loads,(baseline/ledger).read_text().splitlines()))
    check(len({(r["group"],r["path"]) for r in previous})==len(previous)==604,"manifest")
    counts=Counter()
    for row in sorted(previous,key=lambda r:-r["new"]):
        group,name=row["group"],row["path"]
        raw=pinned(folders[group]/name,row["source"])
        try:
            record=compare(group,name,raw,old,work/"g3",product)
        except Exception:
            print("failed",group,name,file=sys.stderr)
            raise
        check(row["new"]==record["old"],name)
        if not record["old"]:
            check(row["image"]==record["image"] and row["text"]==record["text"],name)
        counts[group,record["old"],record["new"]]+=1
        print(json.dumps(record,sort_keys=True,separators=(",",":")),flush=True)
    print(sorted(counts.items()),file=sys.stderr)


if __name__=="__main__":
    verify(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
