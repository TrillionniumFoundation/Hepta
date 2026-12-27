"""Static data processed by the one approved HIA VM kernel. No binary loading."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from material import PIN,HERE,setup,materials,need,sha,pretty
import challenges,invoke,ranges

CONTROLLER="d819f504e03a4517e0fc1ad66a199731031fce5ffbbb61c4c01cfa15e1f9b557"
AUTHORITY={
    "general":"d83892810bf00298e22d0d4104bef5750251e0cefd03c577da00fb41ff690069",
    "control":"d4d5479c1c35b08ac393125cdc26f2445db633e3aaf4413c6533231d45a10dde"}


def authorize(kind,reference,data):
    keys=[AUTHORITY[kind],*[d["object"] for d in reference["donors"]]]
    need(len(data)==3 and all(type(x) is bytes for x in data)
         and list(map(sha,data))==keys,"immutable authority")
    return list(zip(keys,map(len,data)))


def one(kind,reference,program,data,obj,text,stats,verbose):
    binding=authorize(kind,reference,data)
    fixed=reference["relocatable"]["canonical"]
    final=reference["linked"]["paths"]["linked.so"]
    need(len(obj)==fixed["bytes"] and len(text)==fixed["text_bytes"] and
         fixed["sha256"]==sha(obj) and final["text"]==sha(text),"original comparison")
    # Existing ELF and linked text are only reference data for host readback.
    # Output storage has independent, nonzero sentinels.
    buffers=invoke.sample(data,obj,text)
    status,out,ledger=invoke.run(program,buffers)
    need(status==0 and out==[obj,text],"complete byte equality")
    checked=ranges.audit(*data,*out)
    prior=reference["transfer"]["counts"]
    counts=checked["counts"]
    need(counts["core_calls"]==prior["calls"] and counts["cross_calls"]==prior["cross_calls"]
         and counts["relocation_slots"]==prior["physical_calls"] and
         counts["unchanged_bytes"]==final["exact_non_relocation_bytes"] and
         checked["original_text_sha256"]==fixed["text"],"whole slot coverage")
    refused={}
    for name,i,alt in [
            ("manifest_identity",0,data[0][:-1]+bytes([data[0][-1]^1])),
            ("source_identity",1,data[1][:64]+bytes([data[1][64]^1])+data[1][65:]),
            ("swapped_owner",2,data[1])]:
        trial=list(data)
        trial[i]=alt
        try:
            authorize(kind,reference,trial)
        except ValueError as e:
            need(str(e)=="immutable authority","host identity guard")
            refused[name]=str(e)
        else:
            raise ValueError("missed immutable guard")
    negative=challenges.run(program,buffers,verbose)
    need(len(negative)==31 and negative[-1]["name"]=="last_wrapper_relocation" and
         negative[-1]["steps"]*100>ledger["steps"]*99,"late refusal")
    return dict(source=reference["whole"],source_whole_admitted=reference["verified_whole"],
                bindings=binding,donors=stats,initial_outputs=list(map(sha,buffers[-2:])),
                status=status,vm=ledger,checked=checked,host_refusals=refused,synthetic=negative)


def run():
    args,c,prior,reference=setup()
    program,meta=invoke.build()
    need(program.sha256==CONTROLLER,"only frozen controller")
    results={}
    for kind,data,obj,text,stats in materials(args,c,prior,reference):
        if args.verbose:
            print("checking",kind,file=sys.stderr,flush=True)
        results[kind]=one(kind,reference[kind],program,data,obj,text,stats,args.verbose)
    need(set(results)==set(AUTHORITY),"two fixed experiments")
    return dict(schema="hia.static-call-fixups.v1",program=meta,previous_inventory=PIN,records=results,
                maximum_steps=invoke.LIMIT,maximum_heap=invoke.HEAP,checkout=c.parent.CHECKOUT,
                generated_object_loaded=False,generated_object_invoked=False,vm_controller_only=True,
                general_program_approved=False,production_authority=False)


if __name__=="__main__":
    sys.stdout.buffer.write(pretty(run()))
