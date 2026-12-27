"""End-to-end fixed inputs: raw bytes -> HIA facts -> HIA pages -> real official verification."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import driver as d
from driver import q,sha,need,pretty


def commit(kernel,src,table):
    """The host hashes slices. All positions and witness bytes come from HIA."""
    import bridge
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    need(kernel.sha256==bridge.KERNEL,"fixed partition controller")
    n,stop=q(table,0),q(table,16)
    need(2<=n<=320 and src[stop:stop+1]==b"]" and q(table,24)==len(src),"envelope")
    prefix=src[:14]
    suffix=src[stop:]
    vm=_Machine(kernel,10_000_000,16<<20,None,256)
    roots=tuple(_Owner(-1-i,bytearray(buf)) for i,buf in enumerate((table,src,bytes(1<<20))))
    views=tuple(_View(r,i==2) for i,r in enumerate(roots))
    out=bytearray(table)
    pos=0
    for i in range(n):
        row=128+192*i
        off=q(table,row)
        size=q(table,row+8)
        need(14<=off and 0<size<=stop-off and table[row+112:row+176]==bytes(64),"definition scope")
        values=vm.invoke(vm.functions["witness"],[*views,pos,row])
        end,=values
        need(pos<end<=len(roots[2].data) and roots[2].data[pos]==44,"HIA witness span")
        body=src[off:off+size]
        placeholder=bytes(roots[2].data[pos+1:end])
        out[row+112:row+144]=d.sha256(prefix+body+suffix).digest()
        out[row+144:row+176]=d.sha256(prefix+placeholder+suffix).digest()
        pos=end
    report=vm.report("witness","returned",values,external_roots=roots)
    need(roots[0].data==table and roots[1].data==src and not vm.owners and not vm.chains and
         vm.loans_started==vm.loans_ended==0 and all(v.active and v.parent is roots[i] and v.mutable==(i==2)
         for i,v in enumerate(views)),"all witness invocations finished")
    return bytes(out),dict(witnesses=n,steps=report["steps"],bytes=pos,sha256=sha(roots[2].data[:pos]))


def material(kind,args,c):
    import model
    if kind=="general":
        import partition
        return model.wire(partition.flatten(args,c))
    import build
    owner,text=build.parts(c)
    return build.build(c,owner,text)[0].canonical_bytes


def one(kind,source,baseline,reader,kernel,verbose):
    import bridge,compose,model,oracle,pipeline
    from hepta.hia_program import verify_program
    pins=pipeline.PINS[kind]
    need(sha(source)==baseline["source"],"fixed input")
    status,index,trace=d.extract(reader,source,verbose)
    need(status==0,"extraction refused "+str(status))
    h,witness=commit(kernel,source,index)
    if verbose:
        print(kind,"HIA facts",sha(h),file=sys.stderr,flush=True)
    need(sha(h)==pins[0]==baseline["facts"],"exact previous authorization")
    status,state,pages,ticks=bridge.split(kernel,h,source)
    need(status==0 and [sha(state),*map(sha,pages)]==pins[1:4],"new page construction")
    approvals=[verify_program(p) for p in pages]
    need([v.canonical_bytes for v in approvals]==pages and all(v.structured_bytes is None for v in approvals),
         "formal approval of actual pages")
    # Receipt from the actual verified functions, never a host-generated candidate plan.
    doc=compose.snapshot(source)
    receipt=bridge.receipt(doc,approvals)
    verdict,cost=bridge.accept(kernel,h,state,receipt)
    need(verdict==0 and sha(receipt)==pins[4],"formal readback")
    # Independent host computations only after the HIA pipeline finishes.
    control=bridge.facts(doc)
    n,m=q(h,0),q(h,8)
    need(h==control and len(h)==65536+16*m and len(doc["functions"])==n,"complete metadata equality")
    actual_nodes=4+sum(q(h,144+192*i) for i in range(n))
    need(actual_nodes==compose.size(doc)[0]==baseline["comparison"]["nodes"],"node total")
    need([compose.size(v.as_dict())[0] for v in approvals]==baseline["nodes"],"accepted node counts")
    sizes=[q(state,0),n-q(state,0)]
    need(sizes==baseline["split"] and pages==[model.wire(x) for x in compose.project(doc,sizes)],"full pages")
    choice=oracle.audit(doc,state)
    need(pretty(choice)==pretty(baseline["selection"]),"all candidate metrics")
    info,inventory,rows=compose.analyze(source,pages,sizes,doc["functions"][0]["name"])
    need(all(baseline["comparison"][k]==v for k,v in info.items()),"complete independent flow")
    need([bridge.mask(r["direct"]) for r in rows]==[q(h,184+192*i) for i in range(n)],"direct effects")
    need([q(state,1096+128*(q(state,1080+128*i)-1)) for i in range(n)]==
         [bridge.mask(row[-1]) for row in inventory],
         "transitive effects")
    whole=pipeline.check_whole(kind,doc,source)
    need(whole==baseline["whole_verdict"],"no admission change")
    old=baseline["assembly"]
    need(old["pages"]==list(map(sha,pages)) and old["inputs"]==pins[5:],"static provenance")
    return dict(source=sha(source),source_bytes=len(source),facts_without_hashes=sha(index),metadata_bytes=len(h),
         complete_metadata=sha(h),definitions=n,calls=m,nodes=actual_nodes,api=whole,identity=witness,
         segments=trace,segment_count=len(trace),vm_steps=sum(row[1] for row in trace),peak_call=max(row[1] for row in trace),
         page_steps=ticks,receipt_steps=cost,receipt=sha(receipt),pages=list(map(sha,pages)),scratch=sha(state),
         split=sizes,page_nodes=baseline["nodes"],candidates=choice["candidates"],flow=info["flow"],
         call_sites=info["call_sites"],blocks=info["counts"]["blocks"],instructions=info["counts"]["instructions"],
         comparison="complete metadata and both page wires",prior_static_object=old["layout"]["relocatable_sha256"],
         prior_static_text=old["layout"]["linked_text_sha256"])


def main():
    args,c,prior,reference,previous,original=d.setup()
    import bridge
    reader,identity=d.compile_reader()
    kernel,partition=bridge.kernel()
    need(partition==original["program"],"same partition kernel")
    records={}
    for kind in ("general","control"):
        if args.kind in ("both",kind):
            raw=material(kind,args,c)
            records[kind]=one(kind,raw,original["records"][kind],reader,kernel,args.verbose)
    c.parent.checkout(c.h)
    return dict(schema="hia.raw-facts.v1",checkout=c.parent.CHECKOUT,reader=identity,partition=partition,
                partition_inventory=d.PARTITION,fixups_inventory=d.FIX,records=records,
                object_emitted=False,object_loaded=False,object_executed=False,whole_authority_issued=False,
                previous_static_receipts_only=True)

if __name__=="__main__":
    sys.stdout.buffer.write(pretty(main()))
