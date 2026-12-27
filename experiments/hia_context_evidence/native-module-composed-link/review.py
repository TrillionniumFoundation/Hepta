"""Replay source bindings, frame layout and each source call from the address ledger.

No Hepta checkout, linker, disassembler, binary artifact or execution required.
This rechecks the receipt's consistency; only run.py regenerates actual machine bytes.
"""
from hashlib import sha256
import argparse
import json
from pathlib import Path
from collections import Counter
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from inputs import HERE,need,sha,inventory,wire,replay,INV
from plan import symbol
from abi import signature,prologue,pack,VIEWS


def run(path):
    prior=inventory(path)
    import offline,compose
    raw,pages=offline.load()
    report=json.loads((HERE/"observed.json").read_bytes())
    ledger=json.loads((HERE/"inventory.json").read_bytes())
    rec=report["records"]["general"]
    need(report["source_inventory"]==INV and all(report[k] is False for k in ("artifact_loaded",
         "target_execution","combined_verification_granted","backend_refinement_proved","execution_authority"))
         and rec["whole_verdict"]=="E_HIA_LIMIT" and not rec["verified_whole"] and not rec["whole_one_shot_emitted"],
         "authority")
    need(ledger["whole"]==rec["whole"]==sha(raw) and sha(wire(ledger["functions"]))==rec["inventory_sha256"]
         and [p["page"] for p in rec["donors"]]==list(map(sha,pages)),"ledger")
    docs,rows,roots=replay(raw,pages,compose.SIZES,compose.ENTRY,prior["general"])
    fns=compose.snapshot(raw)["functions"]
    index={f["name"]:i for i,f in enumerate(fns)}
    image=rec["linked"]["paths"]["linked.so"]
    compact=rec["linked"]["paths"]["private.so"]
    need(all(image[k]==compact[k] for k in ("calls","edges","abi","text","text_bytes","plt","start","plt_start",
                "definition_count","libc_calls")) and image["abi"]["dynamic_exports"]==["handoff"],"physical agreement")
    need(image["text_bytes"]==image["exact_non_relocation_bytes"]+4*image["calls"],"byte accounting")
    calls=sha256()
    cross=sha256()
    prologues=sha256()
    counts=Counter()
    start=image["start"]
    cursor=start
    owners=set()
    imports=Counter()
    for i,(f,owner,records) in enumerate(zip(fns,ledger["functions"],ledger["relocations"],strict=True)):
        fn,page,label,addr,length,frame,code,edge_digest=owner
        need(fn==f["name"] and label==symbol(i) and page==int(i>=compose.SIZES[0])
             and label not in owners and addr==cursor and length>0 and len(code)==64,"physical owner")
        owners.add(label)
        cursor+=length
        edges=[(off,symbol(k) if type(k) is int else k) for off,k in records]
        need(sha(wire(edges))==edge_digest,"owner relocations")
        limit=0
        local=[]
        for off,target in records:
            need(limit<off<=length-4,"relocation order")
            limit=off+4
            if type(target) is int:
                need(0<=target<len(fns),"destination range")
                local.append((off,target))
            else:
                imports[target]+=1
        sites,returns,slots,call_slot,result_slot,n=signature(f)
        need(n==frame,"ABI frame")
        prologues.update(wire([label,frame,prologue(f,slots,frame)])+b"\n")
        counts["functions"]+=1
        counts["return_sites"]+=len(returns)
        counts["maximum_frame"]=max(frame,counts["maximum_frame"])
        for (block,j,op),(off,dst) in zip(sites,local,strict=True):
            site=(fn,block,j)
            need(index[op["attrs"]["function"]]==dst,"actual call name")
            bindings=roots.calls[site]
            formals=fns[dst]["params"]
            before,after,words=pack(op,slots,call_slot,result_slot)
            views=sum(t in VIEWS for _,t,_ in bindings)
            need(words==len(formals)+views,"argument extent")
            event=wire([site,bindings,symbol(dst),addr+off-1-start,formals,before,after])+b"\n"
            calls.update(event)
            counts["calls"]+=1
            counts["argument_words"]+=words
            counts["view_arguments"]+=views
            if page!=int(dst>=compose.SIZES[0]):
                cross.update(event)
                counts["cross_calls"]+=1
                counts["cross_view_arguments"]+=views
                counts["cross_argument_words"]+=words
    expected=rec["transfer"]
    need(calls.hexdigest()==expected["calls"] and cross.hexdigest()==expected["cross"]
         and prologues.hexdigest()==expected["prologues"],"slot ledger")
    counts["wrappers"]=len(rec["ownership"]["wrappers"])
    counts["physical_calls"]=counts["calls"]+sum(imports.values())+counts["wrappers"]
    need(counts["physical_calls"]==image["calls"] and dict(imports)==image["libc_calls"]
         and counts["functions"]+counts["wrappers"]==image["definition_count"] and
         all(expected["counts"][k]==v for k,v in counts.items()),"all counters")
    need(cursor-start==sum(rec["relocatable"]["shards"][k]["text_bytes"] for k in ("first.o","second.o"))
         and cursor+rec["relocatable"]["shards"]["wrappers.o"]["text_bytes"]==start+image["text_bytes"],
         "no unassigned text")
    return dict(reconstructed=dict(counts),whole=sha(raw),caps=prior["general"]["flow"],
                cross=cross.hexdigest(),observed_sha256=sha((HERE/"observed.json").read_bytes()),
                machine_regenerated=False,execution=False)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--composition-dir",type=Path,default=HERE.parent/"native-module-composition")
    print(json.dumps(run(p.parse_args().composition_dir),indent=2,sort_keys=True))
