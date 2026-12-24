"""Independent supplied ARM64 compiler object text/call source relation."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")

import argparse,hashlib,json,os,re,struct,subprocess,sys
from pathlib import Path
from collections import Counter
from source_custody import argument,admit_source,verify_checkout,owner_guard
HERE=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for k in ("checkout","object","tool-root"):a.add_argument("--"+k,type=Path,required=True)
    argument(a);n=a.parse_args();root=n.checkout.resolve();p,identity=admit_source(root,n.source_profile)
    from tests.test_hia_aarch64_word_memory import elf_rows
    raw=n.object.read_bytes();assert sha(raw)=="2a84ca56277bcda484b4cb25cb512ee88d8caf6f00b525f6f063974eb91f5a24"
    assert p.sha256=="9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e"
    d=p.as_dict();text,defs,calls=elf_rows(raw);assert len(defs)==135 and len(calls)==1956
    functions=d["functions"];names={f["name"]:"__hia_aarch64_fn_"+str(i) for i,f in enumerate(functions)}
    spans=sorted((a,a+s) for a,s,_ in defs.values());assert spans[0][0]==0 and spans[-1][1]==len(text) and all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
    public={n for n,(_,_,g) in defs.items() if g};assert public=={"f0","f32","f66","f67","f92","f96","f97","f98","f99"}
    actual_internal=0;actual_external=Counter()
    for f in functions:
        n0=names[f["name"]];at,size,g=defs[n0];assert not g
        rows=[u for k,u in sorted(calls.items()) if at<=k<at+size]
        expected=[names[o["attrs"]["function"]] for b in f["blocks"] for o in b["ops"] if o["op"]=="call"]
        assert [u for u in rows if u in defs]==expected
        actual_internal+=len(expected);out=Counter(u for u in rows if u not in defs)
        assert out==Counter({"abort":1,"memset":sum(o["op"]=="buffer.fill_range" for b in f["blocks"] for o in b["ops"])}) or out==Counter({"abort":1})
        # Explicit precise per-function memset relation.
        assert out["memset"]==sum(o["op"]=="buffer.fill_range" for b in f["blocks"] for o in b["ops"])
        actual_external.update(out)
    for name in public:
        at,size,g=defs[name];r=[u for k,u in sorted(calls.items()) if at<=k<at+size]
        assert r==[names[name]];actual_internal+=1
    assert actual_internal==1824 and actual_external=={"abort":126,"memset":6}
    tool=n.tool_root.resolve()/"usr";objdump=tool/"bin/aarch64-linux-gnu-objdump"
    assert sha(objdump.read_bytes())=="b9ae08c9c02c91ced02b80a140c937ba119fe073872fff701f67477bf597a5eb"
    decoded=subprocess.check_output([str(objdump),"-d",str(n.object)],env=dict(os.environ,LD_LIBRARY_PATH=str(tool/"lib/x86_64-linux-gnu")),timeout=30).decode()
    rows=[]
    for line in decoded.splitlines():
        m=re.match(r"^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(.+)$",line)
        if m:rows.append((int(m.group(1),16),int(m.group(2),16),m.group(3)))
    assert len(rows)==len(text)//4 and all((at,w)==(i*4,struct.unpack_from("<I",text,i*4)[0]) for i,(at,w,ins) in enumerate(rows))
    assert all(not ins.startswith((".inst",".word","undefined")) and not re.search(r"\b[wx]18\b",ins.split("//",1)[0]) for _,_,ins in rows)
    branches=0
    idx=0
    for at,w,ins in rows:
        while at>=spans[idx][1]:idx+=1
        lo,hi=spans[idx]
        if w>>26==5:
            imm=w&0x3ffffff;target=at+4*(imm-(1<<26) if imm&(1<<25) else imm)
        elif w&0xff000010==0x54000000:
            imm=(w>>5)&0x7ffff;target=at+4*(imm-(1<<19) if imm&(1<<18) else imm)
        else:continue
        assert lo<=target<hi and target%4==0
        branches+=1
    owner_guard();assert verify_checkout(root,n.source_profile)==identity
    print(json.dumps({"object_sha256":sha(raw),"whole_text_bytes":len(text),"actual_instruction_words":len(rows),"actual_in_function_branch_targets":branches,"actual_source_private_calls":1815,"actual_wrapper_calls":9,"actual_closed_external_calls":dict(actual_external),"whole_actual_call_source_order_verified":True,"actual_x18_w18_register_absent":True,"whole_text_decode_complete":True,"whole_isa_refinement_proved":False,"independent_objdump_sha256":sha(objdump.read_bytes())},sort_keys=True))
if __name__=="__main__":main()
