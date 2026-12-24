"""Independent structural proof of finite scalar descriptor query Core semantics."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from hashlib import sha256
from pathlib import Path
import json,sys

ROOT=Path(sys.argv[1]).resolve(strict=True);sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
raw=Path(sys.argv[2]).read_bytes();src=Path(sys.argv[3]).read_bytes()
checked=assemble_program(src);doc=checked.as_dict()
sha=lambda b:sha256(b).hexdigest()
words=[int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(raw),8)]
funcs={f["name"]:f for f in doc["functions"]}
expected_exports={"source_plan_byte_length","source_plan_word_count","source_plan_word"}
assert set(doc["exports"])==expected_exports and len(funcs)==len(doc["functions"])
assert all(f["effects"]==[] and f["returns"]==["u64"] for f in funcs.values())
def literal(op,value):
    assert op["op"]=="const" and op["args"]==[] and op["attrs"]=={"value":value}
    assert len(op["out"])==1 and op["out"][0]["type"]=="u64"
    return op["out"][0]["name"]
def typed(op,name,args,out_type,attrs={}):
    assert op["op"]==name and op["args"]==args and op["attrs"]==attrs
    assert len(op["out"])==1 and op["out"][0]["type"]==out_type
    return op["out"][0]["name"]
def returned(block,name):
    assert block["term"]=={"op":"ret","values":[name]}
def constfn(name,value):
    f=funcs[name];assert f["params"]==[] and len(f["blocks"])==1
    b=f["blocks"][0];assert b["id"]==f["entry"] and b["params"]==[] and len(b["ops"])==1
    returned(b,literal(b["ops"][0],value))
constfn("source_plan_byte_length",len(raw));constfn("source_plan_word_count",len(words))
f=funcs["source_plan_word"];assert len(f["params"])==1 and f["params"][0]["type"]=="u64"
blocks={b["id"]:b for b in f["blocks"]};seen=set();groups=set()
entry=blocks[f["entry"]];seen.add(entry["id"]);ix=entry["params"][0]["name"]
assert entry["params"]==f["params"] and len(entry["ops"])==2
count=literal(entry["ops"][0],len(words));pred=typed(entry["ops"][1],"compare.lt",[ix,count],"bool")
t=entry["term"];assert t["op"]=="branch" and t["cond"]==pred and t["then"]["args"]==[ix] and t["else"]["args"]==[]
invalid=blocks[t["else"]["target"]];seen.add(invalid["id"]);assert invalid["params"]==[] and len(invalid["ops"])==1
returned(invalid,literal(invalid["ops"][0],0))
def visit(name,lo,hi):
    assert name not in seen and 0<=lo<hi<=len(words)
    seen.add(name);b=blocks[name];assert len(b["params"])==1 and b["params"][0]["type"]=="u64"
    index=b["params"][0]["name"];ops=b["ops"];term=b["term"]
    if term["op"]=="branch":
        assert len(ops)==2 and ops[0]["op"]=="const"
        mid=ops[0]["attrs"]["value"];assert type(mid)is int and lo<mid<hi
        pivot=literal(ops[0],mid);cond=typed(ops[1],"compare.lt",[index,pivot],"bool")
        assert term["cond"]==cond and term["then"]["args"]==term["else"]["args"]==[index]
        return visit(term["then"]["target"],lo,mid)+visit(term["else"]["target"],mid,hi)
    assert len(ops)==1 and ops[0]["op"]=="call"
    group=ops[0]["attrs"]["function"];assert group not in groups and group not in expected_exports
    groups.add(group);value=typed(ops[0],"call",[index],"u64",{"function":group});returned(b,value)
    g=funcs[group];assert len(g["params"])==1 and g["params"][0]["type"]=="u64" and len(g["blocks"])==1
    gb=g["blocks"][0];assert gb["id"]==g["entry"] and gb["params"]==g["params"]
    gi=gb["params"][0]["name"];ops=gb["ops"];assert len(ops)==1+4*(hi-lo)
    acc=literal(ops[0],0)
    for j in range(lo,hi):
        a=1+4*(j-lo);k=literal(ops[a],j);w=literal(ops[a+1],words[j])
        eq=typed(ops[a+2],"compare.eq",[gi,k],"bool");acc=typed(ops[a+3],"select",[eq,w,acc],"u64")
    returned(gb,acc)
    return [(lo,hi)]
ranges=visit(t["then"]["target"],0,len(words))
assert seen==set(blocks) and groups|expected_exports==set(funcs)
assert ranges[0][0]==0 and ranges[-1][1]==len(words) and all(a[1]==b[0] for a,b in zip(ranges,ranges[1:]))
report={"schema":"hepta.audit.selected-resource-source-shape.v1",
        "source_sha256":sha(src),"core_sha256":checked.sha256,"descriptor_sha256":sha(raw),
        "source_effects_empty":True,"all_valid_u64_index_intervals":ranges,
        "invalid_u64_interval":[len(words),(1<<64)-1],"invalid_result":0,
        "all_words_bound_by_exact_literals":len(words),"coverage_complete":True,
        "whole_machine_isa_proved":False,"installed_mcp_resource":False}
Path(sys.argv[4]).write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report,sort_keys=True))
