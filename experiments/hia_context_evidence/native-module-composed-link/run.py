"""Static-only, fixed-input experiment. No loader or execution path."""
from pathlib import Path
import json
import sys
import tempfile
sys.path.insert(0,str(Path(__file__).resolve().parent))
import inputs
from inputs import need,sha,wire,HERE
import abi
import plan
import elfcheck
import negative


def run():
    args,c,prior=inputs.context()
    import compose
    from hepta.hia_program import verify_program,HIAProgramRejected
    records={}
    for case,raw,pages,sizes,entry in inputs.cases(args,c,prior):
        general=case=="general"
        if general:
            need(sha(raw)==compose.REFERENCE and prior[case]["whole_accepted"] is False,"restricted scope")
            try:
                verify_program(raw)
            except HIAProgramRejected as error:
                need(error.code=="E_HIA_LIMIT","production refusal")
            else:
                raise ValueError("unexpected general admission")
        docs,rows,roots=inputs.replay(raw,pages,sizes,entry,prior[case])
        fn=compose.snapshot(raw)["functions"]
        donor=[inputs.emit(p,entry if i==0 else None) for i,p in enumerate(pages)]
        need(len({img.implementation_sha256 for img in donor})==1,"same backend")
        bodies,frames,ownership=plan.gather(c.elf,donor,docs,sizes,entry,rows)
        closed,shards,objects=plan.construct(c.elf,bodies,sizes)
        if args.verbose:
            print(case,"objects",sha(closed),file=sys.stderr,flush=True)
        if not general:
            whole=inputs.emit(raw,entry)
            expected=json.loads((args.unified_dir/"candidate.json").read_bytes())
            need(closed==whole.object_bytes and whole.sha256==expected["object_sha256"] and
                 whole.implementation_sha256==expected["implementation_sha256"]==donor[0].implementation_sha256
                 and [n for _,n in whole.function_frames]==list(frames.values()),"public one-shot control")
        with tempfile.TemporaryDirectory(dir=HERE) as directory:
            data,layout,resolved,disasm,link=elfcheck.link(Path(directory),bodies,closed,shards,
                                                        entry,objects["shared"],c.elf)
            info=link["paths"]["linked.so"]
            if not general:
                ref=json.loads((args.unified_dir/"private.json").read_bytes())
                need(link["paths"]["private.so"]["image"]==ref["image_sha256"]
                     and info["text"]==ref["identical_code"][".text"]["sha256"],"historical compact link")
            (h,text)=c.elf.sections(data,3)[".text"]
            transfer=abi.verify(disasm,text,h[3],layout,resolved,bodies,frames,fn,sizes,roots)
            counts=transfer["counts"]
            check=prior[case]["counts"]
            need(counts["calls"]==check["calls"] and counts["cross_calls"]==check["crossing_calls"]
                 and counts["view_arguments"]==check["view_arguments"] and counts["functions"]==check["functions"]
                 and counts["return_sites"]==check["returns"] and counts["physical_calls"]==info["calls"],
                 "complete composition comparison")
            refused=negative.run(c.elf,data,bodies,closed,entry,objects["shared"],sizes,disasm,
                                  layout,resolved,frames,fn,roots)
        if args.verbose:
            print(case,"confirmed",counts,"controls",len(refused),file=sys.stderr,flush=True)
        provenance=[dict(page=img.core_sha256,object=img.sha256,text=sha(img.text_bytes),exports=img.exports,
                         profile=img.profile,target=img.target,implementation=img.implementation_sha256)
                    for img in donor]
        inventory=[[f["name"],int(i>=sizes[0]),plan.symbol(i),*layout[plan.symbol(i)],frames[plan.symbol(i)],
                    sha(bodies[plan.symbol(i)][0]),sha(wire(bodies[plan.symbol(i)][1]))] for i,f in enumerate(fn)]
        if args.inventory_only:
            need(general,"general ledger")
            reloc=[[[off,int(t[len(plan.PREFIX):]) if t.startswith(plan.PREFIX) else t] for off,t in
                    bodies[plan.symbol(i)][1]] for i in range(len(fn))]
            c.parent.checkout(c.h)
            return dict(whole=sha(raw),functions=inventory,relocations=reloc)
        records[case]=dict(whole=sha(raw),entry=entry,verified_whole=not general,
            whole_verdict="E_HIA_LIMIT" if general else "accepted",whole_one_shot_emitted=not general,
            reference_flow=prior[case]["flow"],donors=provenance,ownership=ownership,relocatable=objects,
            linked=link,transfer=transfer,rejections=refused,inventory_sha256=sha(wire(inventory)))
    c.parent.checkout(c.h)
    return dict(schema="hia.closed-shard-link.v1",checkout=c.parent.CHECKOUT,
        source_inventory=inputs.INV,records=records,artifact_loaded=False,target_execution=False,
        combined_verification_granted=False,backend_refinement_proved=False,execution_authority=False)


if __name__=="__main__":
    result=run()
    if "functions" in result:
        print(wire(result).decode())
    else:
        print(json.dumps(result,indent=2,sort_keys=True))
