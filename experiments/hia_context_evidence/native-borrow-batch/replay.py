"""Prove one concrete direct-native batch and exhaust its finite policy. No load/FFI."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
PINS={
    "borrow_batch.hepta":"57cdc967d890b8445264e120c355d60e0ee3283806737e83174d5a22613d3f07",
    "profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
    "elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd",
    "borrow_pair.hepta":"fb9878f003e13f9cb9971917331c875315fbeefd0283e201cb0a92c9952f5f9f",
    "evidence.json":"5b730f2ba53f2a0ab2bd87577762777259ebcf74998ffa653667c06329da55ca",
    "spec.py":"78d47daebbe7b0b08d80e875f1101becf099d47b845090c8bd3dc8df252aa9b7",
    "project.py":"3df4494ac7eaed81f2bf8bf64bf43c9110617a0bfc9de18d1e791faebe8a78ab"}


def pinned(path):
    if not path.is_file() or path.is_symlink() or path.stat().st_size>2**20:
        raise ValueError("regular file")
    data=path.read_bytes()
    if sha256(data).hexdigest()!=PINS[path.name]:
        raise ValueError("file changed: "+path.name)
    return data


def build(tool,folder,source,name):
    from profile_v5 import digest,edited,require
    from hepta.hia_program_native import compile_program_machine
    p=tool.assemble_program(source)
    plan=edited(tool.template(source),None)
    obj,receipt=tool.build(source,plan)
    choice=receipt["machine_plan"]
    image=tool.emit_program_machine(p,machine_plan=choice)
    require(receipt["canonical_object_bytes_equal"] and not receipt["executed"] and
            not receipt["deployment_authorized"] and choice["schema"]==tool.MACHINE_V5 and
            image.object_bytes==obj,"v5 machine replay")
    output=folder/(name+".so")
    link=compile_program_machine(image,program=p,output=output,machine_plan=choice,linker="/usr/bin/ld")
    output.chmod(0o400)
    final=output.read_bytes()
    require(link["status"]=="native_emitted_not_executed" and not link["implicit_profitability_optimizer_used"]
            and link["object_sha256"]==digest(obj) and link["artifact_sha256"]==digest(final),"GNU link")
    return p,obj,final,dict(source_sha256=digest(source),core_sha256=p.sha256,plan_sha256=image.machine_plan_sha256,
                            source_plan=plan.decode(),object_sha256=digest(obj),linked_sha256=digest(final))


def validate(p,obj,final):
    from hepta.hia_safe_core import ARTIFACT_OBLIGATIONS,validate_safe_core_artifact
    from profile_v5 import bundle,digest,require
    r=validate_safe_core_artifact(p,obj,final,profile_version=3)
    require(r["complete"] and r["status"]=="smt_validated" and r["validation_mode"]=="independent_supplied_bytes"
            and not r["checker"]["producer_reemission_used"] and
            not r["claims"]["serialized_receipt_authorizes_execution"] and
            r["subject"]["core_sha256"]==p.sha256 and r["subject"]["object_sha256"]==digest(obj) and
            r["subject"]["final_image_sha256"]==digest(final) and
            tuple((q["name"],q["result"]) for q in r["obligations"])==ARTIFACT_OBLIGATIONS,"Safe Core")
    return dict(profile=r["profile"],status=r["status"],binding=r["image_binding"],counts=r["model_counts"],
                checker_sha256=digest(bundle(r["checker"]["source_identity"])),solver=r["solver"],
                checks=[{k:q[k] for k in ("name","result","query_sha256")} for q in r["obligations"]])


def bind(obj,final):
    from hepta.hia_safe_core_elf import _ELF,bind_scalar_calls_artifact
    from hepta.hia_safe_core_x64 import decode
    from profile_v5 import digest,require
    from elf_bytes import disassembly,code
    from machines import NAMES
    # Use only this existing checker's ELF binding. Its whole-program SMT
    # profile has a different ABI, language version and source-size limit.
    bound=bind_scalar_calls_artifact(obj,final,"borrow_batch",4)
    source,linked=_ELF(obj,1),_ELF(final,3)
    original=source.section(".text")
    active=linked.section(".text")
    body=active["data"]
    rows=sorted((sym["value"],sym["size"],sym["name"]) for sym in source.symbols(".symtab")
                if sym["shndx"]==original["index"] and sym["info"]&15==2)
    require([name for _,_,name in rows]==["__hia_native_fn_"+str(i) for i in range(4)]+["borrow_batch"],
            "exact five symbols")
    spans={role:(start,start+size) for role,(start,size,_) in zip((*NAMES,"entry"),rows,strict=True)}
    calls=sorted([pc,-16 if target=="abort" else target] for pc,target in bound["calls"].items())
    relocated=bytearray(original["data"])
    for pc,target in calls:
        require(relocated[pc:pc+5]==bytes.fromhex("e800000000"),"call placeholder")
        relocated[pc+1:pc+5]=pack("<i",target-pc-5)
    require(body==bytes(relocated)==bound["text"] and len(calls)==17,"exact relocated bytes")
    meta=dict(calls=calls,text_base=active["addr"],text_sha256=digest(body),object_text_offset=original["offset"],
              linked_text_offset=active["offset"],text_size=len(body),function_spans=spans)
    listing=disassembly(final,meta,body)
    ops=code(meta,body,listing)
    decoded=decode(body,word_memory_forms=True)
    require([(pc,ins.size) for pc,ins in decoded.items()]==[(pc,nxt-pc) for pc,(nxt,_,_) in ops.items()],
            "complete official and GNU instruction boundary agreement")
    return meta,ops,original["data"],dict(elf_binding=bound["binding"],object_hex=obj.hex(),
                  linked_hex=final.hex(),listing=listing,decoded=len(ops))


def run(args,folder):
    for root,files in ((args.borrow,("profile_v5.py","elf_bytes.py")),(args.schedule,("spec.py","project.py"))):
        for file in files:
            (folder/file).write_bytes(pinned(root/file))
    sys.path[:0]=[str(folder),str(HERE)]
    from profile_v5 import setup,digest,require,HEAD
    tool,guard=setup(args)
    sys.path.append(str(args.cvc5_dir.resolve(strict=True)))
    import machines,policy,cvc5
    from hepta.hia_safe_core_elf import _ELF
    old=json.loads(pinned(args.schedule/"evidence.json"))
    require(old["checkout"]==HEAD and old["cvc5"]["version"]==cvc5.__version__=="1.3.1" and
            old["direct"]["official"]=="smt_validated","prior approval identity")
    cvcfiles={f.name:digest(f.read_bytes()) for base,pattern in (("cvc5","*.so"),("cvc5.libs","*.so*"))
              for f in (args.cvc5_dir/base).glob(pattern)}
    require(cvcfiles==old["cvc5"]["files"],"cvc5 bindings")
    src=pinned(HERE/"borrow_batch.hepta")
    p,obj,final,info=build(tool,folder,src,"batch")
    meta,ops,body,stored=bind(obj,final)
    spans=meta["function_spans"]
    fns={f["name"]:f for f in p.as_dict()["functions"]}
    singles={}
    programs={}
    for name in ("borrow_pair","waves","dispatch"):
        head=b"fn "+name.encode()+b"("
        chunk=head+src.split(head,1)[1].split(b"\nend\n",1)[0]+b"\nend\n"
        if name=="borrow_pair":
            text=pinned(args.schedule/"borrow_pair.hepta")
            require(text.split(b"\n",1)[1]==chunk,"exact prior source")
        else:
            text=b"hia-asm.v2 hepta.hia.program.v9 "+name.encode()+b"_module\n"+chunk
        sp,so,sf,sinfo=build(tool,folder,text,name)
        programs[name]=sp
        require(sp.as_dict()["functions"]==[fns[name]],"exact private Core")
        if name=="borrow_pair":
            require(so==bytes.fromhex(old["direct"]["object_hex"]) and sf==bytes.fromhex(old["direct"]["linked_hex"]),
                    "exact prior machine image")
        proof=validate(sp,so,sf)
        require(proof["solver"]==old["direct"]["solver"],"same solver")
        x,y=spans[name]
        fntext=_ELF(so,1).section(".text")["data"][:proof["binding"]["entry_offset"]]
        require(body[x:y]==fntext,"same private code before relocations")
        singles[name]=dict(**sinfo,private_sha256=digest(fntext),official=proof)
    print("image bound, three unmodified Safe Core proofs",file=sys.stderr,flush=True)
    queries,traces=machines.prove(p,spans,ops)
    queries.extend(policy.flow(fns))
    print("dual",len(queries),file=sys.stderr,flush=True)
    finite=policy.finite(programs["waves"],programs["dispatch"])
    print("all graphs",finite["graphs"],file=sys.stderr,flush=True)
    samples=policy.concrete(p)
    print("complete HIA examples",samples["cases"],file=sys.stderr,flush=True)
    guard()
    return dict(schema="hia.external.fcfs-four.v1",checkout=HEAD,sources=PINS,individual=singles,
                batch=dict(**info,**stored,meta=meta,traces=traces,whole_official_smt=False),
                queries=queries,dual_counts=dict(Counter(q["z3"] for q in queries)),
                finite=finite,vm=samples,loaded=False,invoked=False,production_authority=False,
                cvc5=old["cvc5"],scripts={k:digest((HERE/k).read_bytes()) for k in ("replay.py","machines.py","policy.py")})


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",required=True,type=Path)
    cli.add_argument("--cvc5-dir",required=True,type=Path)
    cli.add_argument("--borrow",default=HERE.parent/"v5-borrow-proof",type=Path)
    cli.add_argument("--schedule",default=HERE.parent/"native-borrow-schedule",type=Path)
    with TemporaryDirectory(dir=HERE) as td:
        result=run(cli.parse_args(),Path(td))
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
