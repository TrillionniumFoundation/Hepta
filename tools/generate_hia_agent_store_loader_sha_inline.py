"""Mechanically inline bounded SHA leaf calls in the native Store loader.

Only f23 gains a fast branch. A complete 1184-byte window is checked before
that branch; all original four-byte reads remain in their original order.
Every other extent, including a wrapped u64 base, runs the original f23
instructions. This preserves the old byte-store partial-write/trap behavior
on short windows. The other 28 functions and all word-filter leaf patches
remain unchanged. The fallback reconstructs the exact original source,
so regeneration is reproducible after the checked-in file changes.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
from pathlib import Path
import re
from hepta.hia_agent_assembly import assemble_program

ROOT=Path(__file__).resolve().parents[1]
LOADER=ROOT/"examples/hia_bootstrap/agent_store/loader.hepta"
ORIGINAL_SHA256="948ac24828756c34b02d69e2b2c2f1db4deeecb3945bd6687c845bf8578f126a"
V8="hia-asm.v1 hepta.hia.program.v8 owned_insert_module_loader\n"
V9="hia-asm.v1 hepta.hia.program.v9 owned_insert_module_loader\n"
HEADER="fn f23(v0:mutbuf,v1:u64) -> (u64) effects(read,write,trap) entry(b0)\n"
FALLBACK_BLOCK=100
FAST_BLOCK=200
FALLBACK_VALUE=32
FAST_VALUE=512
GUARD="""block b0(v0:mutbuf,v1:u64)
  v2:usize = buffer.len(v0)
  v3:u64 = int.cast(v2) {"mode":"wrap"}
  v4:bool = compare.le(v1,v3)
  branch v4 b1(v0,v1,v3) b100(v0,v1)
block b1(v8:mutbuf,v9:u64,v10:u64)
  v11:u64 = int.sub.wrap(v10,v9)
  v12:u64 = const() {"value":1184}
  v13:bool = compare.ge(v11,v12)
  branch v13 b200(v8,v9) b100(v8,v9)
"""
CALL=re.compile(r'^  (v\d+):u64 = call\((v\d+),(v\d+)(?:,(v\d+))?\) \{"function":"(f25|f26)"\}$')
def require(ok,message):
    if not ok:raise ValueError(message)
def digest(raw):return sha256(raw).hexdigest()
def span(text):
    start=text.index(HEADER)
    end=text.index("fn f24(",start)
    require(text.count(HEADER)==1 and text[start:end].endswith("end\n"),"loader f23 extent differs")
    return start,end,text[start:end]
def rename(body,values,blocks):
    def value(m):
        n=int(m[1])+values;require(n>=0,"negative SSA mapping");return "v"+str(n)
    def block(m):
        n=int(m[1])+blocks;require(n>=0,"negative block mapping");return "b"+str(n)
    return re.sub(r"\bb(\d+)\b",block,re.sub(r"\bv(\d+)\b",value,body))
def original_source(text):
    raw=text.encode()
    if digest(raw)==ORIGINAL_SHA256:
        require(text.startswith(V8),"original loader schema");return text
    require(text.startswith(V9),"unexpected loader source identity")
    start,end,function=span(text)
    prefix=HEADER+GUARD
    require(function.startswith(prefix),"candidate bounded guard differs")
    boundary=function.index("block b200(")
    fallback=function[len(prefix):boundary]
    require(fallback.startswith("block b100("),"candidate fallback entry")
    restored=rename(fallback,-FALLBACK_VALUE,-FALLBACK_BLOCK)
    result=V8+text[len(V9):start]+HEADER+restored+"end\n"+text[end:]
    require(digest(result.encode())==ORIGINAL_SHA256,"candidate fallback is not the exact original")
    return result
def render(text):
    original=original_source(text)
    start,end,function=span(original);body=function[len(HEADER):-len("end\n")]
    require(len(re.findall(r"^block ",body,re.M))==12,"original compression block count")
    require(max(map(int,re.findall(r"\bv(\d+)\b",body)))==445,"original compression SSA extent")
    fallback=rename(body,FALLBACK_VALUE,FALLBACK_BLOCK)
    fast=rename(body,FAST_VALUE,FAST_BLOCK);lines=[];next_value=1000;counts={"f25":0,"f26":0}
    for line in fast.splitlines():
        m=CALL.fullmatch(line)
        if m is None:lines.append(line);continue
        result,buffer,index,value,helper=m.groups();counts[helper]+=1
        cast="v"+str(next_value);next_value+=1
        lines.append("  "+cast+':usize = int.cast('+index+') {"mode":"wrap"}')
        if helper=="f25":
            require(value is None,"load leaf argument shape")
            lines.append("  "+result+":u64 = buffer.load.u64.le("+buffer+","+cast+")")
        else:
            require(value is not None,"store leaf argument shape")
            lines.append("  _ = buffer.store.u64.le("+buffer+","+cast+","+value+")")
            lines.append("  "+result+':u64 = const() {"value":0}')
    require(counts=={"f25":17,"f26":10} and next_value==1027,"compression leaf inventory")
    candidate=V9+original[len(V8):start]+HEADER+GUARD+fallback+"\n".join(lines)+"\nend\n"+original[end:]
    require(original_source(candidate)==original,"candidate inverse differs")
    before=assemble_program(original).as_dict();after=assemble_program(candidate).as_dict()
    require(len(before["functions"])==len(after["functions"])==29,"loader function count")
    require([f for f in before["functions"]if f["name"]!="f23"]==[f for f in after["functions"]if f["name"]!="f23"],"other loader functions changed")
    expected=dict(before);expected["schema"]=after["schema"];expected["functions"]=after["functions"]
    require(expected==after,"loader non-function metadata changed")
    return candidate
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",type=Path,default=LOADER)
    parser.add_argument("--output",type=Path,default=LOADER)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    source=args.input.read_text();generated=render(source)
    if args.check:
        require(args.output.read_text()==generated,"generated loader differs")
    else:args.output.write_text(generated)
if __name__=="__main__":main()
