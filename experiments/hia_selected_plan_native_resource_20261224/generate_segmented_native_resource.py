"""Generate closed scalar HIA source for deterministic exact descriptor reads.

This source generator runs at authoring time. The HIA program has only
unsigned scalar comparisons, selects, calls and literal values; no memory,
foreign input, externally supplied code, write effect or authority.
"""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

from hashlib import sha256
import json
from pathlib import Path
import sys

GROUP=128

def source(raw):
    if type(raw) is not bytes or not 0<len(raw)<=12288:
        raise ValueError("bounded immutable descriptor bytes required")
    w=[int.from_bytes(raw[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(raw),8)]
    groups=[w[i:i+GROUP] for i in range(0,len(w),GROUP)]
    out=["hia-asm.v1 hepta.hia.program.v8 selected_plan_native_resource_v1",
         "exports(source_plan_byte_length,source_plan_word_count,source_plan_word)"]
    for name,value in (("source_plan_byte_length",len(raw)),("source_plan_word_count",len(w))):
        out += [f"fn {name}() -> (u64) effects() entry(entry)", "block entry()",
                f'  value:u64 = const() {{"value":{value}}}',"  ret(value)","end"]
    out += ["fn source_plan_word(index:u64) -> (u64) effects() entry(entry)",
            "block entry(index:u64)",f'  count:u64 = const() {{"value":{len(w)}}}',
            "  valid:bool = compare.lt(index,count)","  branch valid tree_0(index) invalid()",
            "block invalid()",'  zero:u64 = const() {"value":0}',"  ret(zero)"]
    next_id=1
    def dispatch(lo,hi,node):
        nonlocal next_id
        ix=f"index_{node}";out.append(f"block tree_{node}({ix}:u64)")
        if hi-lo==1:
            v=f"value_{node}";out.extend([f'  {v}:u64 = call({ix}) {{"function":"group_{lo}"}}',f"  ret({v})"])
            return
        mid=(lo+hi)//2;left,right=next_id,next_id+1;next_id+=2
        out.extend([f'  pivot_{node}:u64 = const() {{"value":{mid*GROUP}}}',
                    f"  less_{node}:bool = compare.lt({ix},pivot_{node})",
                    f"  branch less_{node} tree_{left}({ix}) tree_{right}({ix})"])
        dispatch(lo,mid,left);dispatch(mid,hi,right)
    dispatch(0,len(groups),0);out.append("end")
    for group,words in enumerate(groups):
        out += [f"fn group_{group}(index:u64) -> (u64) effects() entry(entry)",
                "block entry(index:u64)", '  acc0:u64 = const() {"value":0}']
        for j,word in enumerate(words):
            out.extend([f'  k{j}:u64 = const() {{"value":{group*GROUP+j}}}',
                        f'  w{j}:u64 = const() {{"value":{word}}}',
                        f"  e{j}:bool = compare.eq(index,k{j})",
                        f"  acc{j+1}:u64 = select(e{j},w{j},acc{j})"])
        out.extend([f"  ret(acc{len(words)})","end"])
    return ("\n".join(out)+"\n").encode(),len(w),len(groups)

if __name__=="__main__":
    raw=Path(sys.argv[1]).read_bytes();data,count,groups=source(raw)
    dst=Path(sys.argv[2])
    if len(sys.argv)==4 and sys.argv[3]=="--check":
        if dst.read_bytes()!=data:
            raise SystemExit("native selected resource source drift")
    elif len(sys.argv)==3:
        if dst.exists():
            raise SystemExit("new output required")
        dst.write_bytes(data)
    else:
        raise SystemExit("expected descriptor source [--check]")
    print(json.dumps({"descriptor_sha256":sha256(raw).hexdigest(),"source_sha256":sha256(data).hexdigest(),
                      "descriptor_bytes":len(raw),"words":count,"groups":groups,"source_bytes":len(data)},sort_keys=True))
