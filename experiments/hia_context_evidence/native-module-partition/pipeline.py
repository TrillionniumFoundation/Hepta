"""Only static reassembly after two VerifyProgram results plus composition replay."""
import sys
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bridge as b
from bridge import need,q,sha

# Fixed evidence only. No arbitrary source, cuts, mutable plans or object paths.
# Per case: input facts, split scratch, pages A/B, receipt, fixups manifest, donors A/B.
PINS={
    "general": [
        "f33f46a1994611b710d8373cade8caea399f84ab8400a34a239c87c4085a492d",
        "50859cd6699eaef83b9005376dbd2578464158b4766e40aa12e6e63ca9b6a725",
        "4481f531c17e6ca25fc023b087d6b496db50dcee509ff510620b3bff638bdd32",
        "3e122822dfe571d60eef0b8b56ea4fd721db6507ea677168dbadbf1cabe3556e",
        "960df18c40a2198daaac275d33927c730b4f07a27e88e0e42cacc3be284c3770",
        "05a2f614b28bdb2ff88fcaaf7aa5b41a3573c2122912e244225a4d83c3f0050e",
        "71de94273479bffb11ab9ec77b312fb977effe0957ab2309e187b2615db4e4e7",
        "267e05d3aa484ec663e695533cfad945794cab7ba46cf9ab50d0604e21d03307"
    ],
    "control": [
        "3eea34d37a3ebd67b587675628c187af984bf05d7633c07af0b0d472d0198f42",
        "8e3911820819e61a5c2c15aca526adf9b43b79708508b60e481d22859cb33e33",
        "99649ddfbe79f03354b818d2e46b34387bcbe40493ef50c56cc3557b95a96499",
        "de28081568f6d37e5ea3260e8958254ba1c0c1b2e86c29d0ee3eebed908171f0",
        "cbd1a598aec5e8ad9954efb4655076a9bb5ba13f3a0423be27f90fce11f46b74",
        "95ab4d709fa4a060e6fdf4cd7a9b2ee57709864d974babbca3515f091e5c31c9",
        "20798f3c2f664659fc3e557293157c4bdc0aa51e4dbe1fac6243054b0b877c14",
        "50183aaf707a152641ef142320876d3f22940c9695a7916ff3ef4ce62c91f4b7"
    ]
}


def inputs(args,c,prior):
    import partition,build,model
    doc=partition.flatten(args,c)
    need(sha(model.wire(doc))==prior["general"]["whole"],"general source")
    yield "general",doc
    owner,text=build.parts(c)
    ctrl,_=build.build(c,owner,text)
    need(ctrl.sha256==prior["control"]["whole"],"compact source")
    yield "control",ctrl.as_dict()

def check_whole(kind,doc,src):
    from hepta.hia_program import verify_program,HIAProgramRejected
    outcomes={}
    for k,value in [("dict",doc),("wire",src)]:
        try:
            accepted=verify_program(value)
        except HIAProgramRejected as err:
            need(kind=="general" and err.code=="E_HIA_LIMIT","normal refusal")
            outcomes[k]=err.code
        else:
            need(kind=="control" and accepted.canonical_bytes==src,"compact whole only")
            outcomes[k]="accepted"
    return outcomes

def compare(src,pages,sizes,entry,prior,w):
    from reference import CheckedPage
    import compose,model,aliases
    observers=[CheckedPage(p) for p in pages]
    info,inventory,rows=compose.analyze(src,pages,sizes,entry,observers)
    for key in ("whole","bytes","nodes","depth","flow","effects","opcode_counts","call_sites"):
        need(info[key]==prior[key],"original semantics "+key)
    want=prior["differential"]
    totals=sum((o.counts for o in observers),Counter())
    need(dict(totals)==want,"all admitted block checks")
    # Alias replay over this exact source, including read-only shared parameters.
    fs=compose.snapshot(src)["functions"]
    signatures={f["name"]:model.interface(f) for f in fs}
    allowed={n:aliases.contexts([t for t in item[0] if t in model.VIEWS]) for n,item in signatures.items()}
    counts,covered,trace=Counter(),set(),b.sha256()
    for i,f in enumerate(fs):
        aliases.check(f,signatures,allowed,counts,covered,trace)
        root=q(w,1080+128*i)-1
        need(q(w,1096+128*root)==b.mask(inventory[i][-1]) and q(w,1088+128*i)==b.mask(rows[i]["direct"]),
             "HIA effect closure")
    need({(r["name"],*call) for r in rows for call in r["calls"]}==covered,"all root checks")
    info.update(aliases=dict(counts=counts,sites=len(covered),trace=trace.hexdigest()),differential=totals)
    return info,rows

def link(kind,reference,previous,ctx,docs,raws,rows,sizes,prior_record):
    import invoke,material,plan,ranges,inputs
    from model import wire
    entry=reference["entry"]
    fix,identity=invoke.build()
    need(identity==previous["program"] and reference["whole"]==sha(wire(dict(docs[0],functions=[
              f for n,p in zip(sizes,docs,strict=True) for f in p["functions"][:n]]))),"immutable owner")
    expected=previous["records"][kind]
    prior=expected["checked"]
    addresses={"free":4112,"abort":4128,"memset":4144,"calloc":4160,"memcpy":4176}
    def assemble(raw,docs,sizes,old):
        donors=[inputs.emit(p,entry if not i else None) for i,p in enumerate(raw)]
        for d,previous_image in zip(donors,reference["donors"],strict=True):
            need((d.target,d.implementation_sha256,d.profile)==tuple(previous_image[k]
                 for k in ("target","implementation","profile")),"direct ABI")
        pieces,frames,record=plan.gather(ctx.elf,donors,docs,sizes,entry,rows)
        h,stats=material.manifest(donors,docs,sizes,ctx.elf,entry,addresses)
        data=[h,*[d.object_bytes for d in donors]]
        if old:
            need([[sha(buf),len(buf)] for buf in data]==expected["bindings"],"previous authority")
        else:
            need(list(map(sha,data))==PINS[kind][5:],"new fixups authority")
        detail=dict(inputs=list(map(sha,data)),frames=sha(wire(frames)),pages=list(map(sha,raw)),
                    ownership=record,donors=stats)
        size=prior["relocatable_bytes"]
        extent=prior["text_bytes"]
        code,out,vm=invoke.run(fix,[*data,b"\xA5"*size,b"\x5A"*extent])
        need(code==0,"static fixups")
        report=ranges.audit(*data,*out)
        need(all(report[k]==prior[k] for k in prior if k not in ("counts","dropped"))
             and all(report["counts"][k]==v for k,v in prior["counts"].items() if k!="cross_calls"),
             "same static layout")
        if old:
            need(report==prior,"historic bytes")
        return out,dict(detail,layout=report,steps=vm["steps"])
    import compose
    original=[n["count"] for n in prior_record["sections"]]
    old_docs=compose.project(dict(docs[0],functions=[f for p,n in zip(docs,sizes,strict=True)
                                                   for f in p["functions"][:n]]),original)
    old,old_meta=assemble([wire(x) for x in old_docs],old_docs,original,True)
    new,new_meta=assemble(raws,docs,sizes,False)
    need(old==new and new_meta["frames"]==old_meta["frames"],"complete bytes and frame equality")
    need(new_meta["pages"]!=old_meta["pages"],"genuinely different split")
    if kind=="control":
        whole=inputs.emit(wire(dict(old_docs[0],functions=[f for p,n in zip(old_docs,original,strict=True)
                                             for f in p["functions"][:n]])),entry)
        need(new[0]==whole.object_bytes,"one-shot control bytes")
    return dict(original_sizes=original,previous_inputs=old_meta["inputs"],unchanged_bytes=sum(map(len,new)),
                matched_whole_backend=kind=="control",controller=identity["sha256"],**new_meta)

def main():
    args,c,prior,reference,previous=b.setup()
    import oracle
    import compose,model
    from hepta.hia_program import verify_program
    kernel,identity=b.kernel()
    records={}
    for k,doc in inputs(args,c,prior):
        n=len(doc["functions"])
        raw=model.wire(doc)
        whole=check_whole(k,doc,raw)
        h=b.facts(doc)
        need(sha(h)==PINS[k][0] and sha(raw)==reference[k]["whole"],"source and facts")
        status,w,pages,steps=b.split(kernel,h,raw)
        need(status==0 and [sha(w),*map(sha,pages)]==PINS[k][1:4],"split")
        selection=oracle.audit(doc,w)
        cut=q(w,0)
        sizes=(cut,n-cut)
        if args.verbose:
            print(k,sha(h),steps,[q(w,p*8) for p in range(9)],list(map(sha,pages)),file=sys.stderr,flush=True)
        admitted=[verify_program(p) for p in pages]
        need(all(v.canonical_bytes==r and v.structured_bytes is None for v,r in zip(admitted,pages,strict=True)),
             "whole canonical page admission")
        docs=[v.as_dict() for v in admitted]
        for i,d in enumerate(docs):
            need(compose.size(d)[0]==q(w,8+8*i),"actual nodes")
        binding=b.receipt(doc,admitted)
        code,accept_steps=b.accept(kernel,h,w,binding)
        need(code==0 and sha(binding)==PINS[k][4],"formal receipt")
        need(pages==list(map(model.wire,compose.project(doc,sizes))),"independent exact projection")
        info,rows=compare(raw,pages,sizes,reference[k]["entry"],prior[k],w)
        if args.verbose:
            print(k,"recipients",sha(binding),"crossing",info["counts"]["crossing_calls"],file=sys.stderr,flush=True)
        assembly=link(k,reference[k],previous,c,docs,pages,rows,sizes,prior[k])
        need(assembly["layout"]["counts"]["cross_calls"]==info["counts"]["crossing_calls"],"crossings")
        if args.verbose:
            print(k,"link",assembly["inputs"],file=sys.stderr,flush=True)
        records[k]=dict(whole_verdict=whole,source=sha(raw),facts=sha(h),receipt=sha(binding),
                        split_steps=steps,accept_steps=accept_steps,scratch=sha(w),selection=selection,
                        nodes=[q(w,8),q(w,16)],
                        split=sizes,comparison=info,assembly=assembly)
    c.parent.checkout(c.h)
    return dict(schema="hia.static-partition.v1",program=identity,records=records,previous_inventory=b.PREVIOUS,
                checkout=c.parent.CHECKOUT,whole_authority_issued=False,execution_authorized=False,
                object_loaded=False,generated_object_invoked=False,thresholds_changed=False)

if __name__=="__main__":
    sys.stdout.buffer.write(b.pretty(main()))
