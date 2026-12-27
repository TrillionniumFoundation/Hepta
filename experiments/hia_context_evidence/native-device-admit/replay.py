"""Prove one concrete direct-native device review decision. No load/FFI."""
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
    "device_admit.hepta":"98865747f0cc4e48e09da39c7d52dd5645652b6c30dbcde7cbf1d790f238d79c",
    "profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
    "elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd"}
CVC5={'files': {'cvc5_python_base.cpython-312-x86_64-linux-gnu.so': 'a23313d86a6fbfd2929f436e14217d8cd26aaf4f4203313cfaeb63f573074fc6',
           'libcvc5-c9d02a02.so.1': '9271c51688fc8894fa245b0724aa5813103f0719e786010065b8ba7d18869ad5',
           'libcvc5parser-2ded0359.so.1': '96ba5bef3e813cff58d71b33ee46a122f0af9afca849d42c19d1d488baef6dad',
           'libgmp-afec2dd4.so.10.2.0': '30d4e23a7bbd0ca1f8f433792a677d39e248a52f39a99189298fff1f2dca590d',
           'libpoly-3e3c501f.so.0.2.0': 'b2b635379395049a9a090ed4d83097f0b2e4a322abe255eca40185644087d1ec',
           'libpolyxx-c2a1a955.so.0.2.0': '4de52cd4976e6224ebad335f79cd5040f32133e0bd4d860dc35805875a6c5bde'},
 'version': '1.3.1'}
Z3={'binding_sha256': '47a3218e5e032a0d5b3ea0fdd581a721d1cb64f2ab7b7320549a8e2f41c86f61',
 'library_sha256': '56d9977b9276bcb8cda9973a14058fcaa9f3bfee14ed57408b9faacd76d4d8f3',
 'name': 'Z3',
 'version': '4.15.4'}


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
    bound=bind_scalar_calls_artifact(obj,final,"device_admit",4)
    source,linked=_ELF(obj,1),_ELF(final,3)
    original=source.section(".text")
    active=linked.section(".text")
    body=active["data"]
    rows=sorted((sym["value"],sym["size"],sym["name"]) for sym in source.symbols(".symtab")
                if sym["shndx"]==original["index"] and sym["info"]&15==2)
    require([name for _,_,name in rows]==["__hia_native_fn_"+str(i) for i in range(4)]+["device_admit"],
            "exact five symbols")
    spans={role:(start,start+size) for role,(start,size,_) in zip((*NAMES,"entry"),rows,strict=True)}
    calls=sorted([pc,-16 if target=="abort" else target] for pc,target in bound["calls"].items())
    relocated=bytearray(original["data"])
    for pc,target in calls:
        require(relocated[pc:pc+5]==bytes.fromhex("e800000000"),"call placeholder")
        relocated[pc+1:pc+5]=pack("<i",target-pc-5)
    require(body==bytes(relocated)==bound["text"] and len(calls)==8,"exact relocated bytes")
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
    for file in ("profile_v5.py","elf_bytes.py"):
        (folder/file).write_bytes(pinned(args.borrow/file))
    sys.path[:0]=[str(folder),str(HERE)]
    from profile_v5 import setup,digest,require,HEAD
    tool,guard=setup(args)
    sys.path.append(str(args.cvc5_dir.resolve(strict=True)))
    cvcfiles={f.name:digest(f.read_bytes()) for base,pattern in (("cvc5","*.so"),("cvc5.libs","*.so*"))
              for f in (args.cvc5_dir/base).glob(pattern)}
    require(cvcfiles==CVC5["files"],"cvc5 bindings")
    import machines,policy,cvc5
    from hepta.hia_safe_core_elf import _ELF
    require(CVC5["version"]==cvc5.__version__,"cvc5 version")
    src=pinned(HERE/"device_admit.hepta")
    p,obj,final,info=build(tool,folder,src,"admit")
    meta,ops,body,stored=bind(obj,final)
    spans=meta["function_spans"]
    fns={f["name"]:f for f in p.as_dict()["functions"]}
    singles={}
    programs={}
    for name in ("route","ticket","transition"):
        head=b"fn "+name.encode()+b"("
        chunk=head+src.split(head,1)[1].split(b"\nend\n",1)[0]+b"\nend\n"
        text=b"hia-asm.v2 hepta.hia.program.v9 "+name.encode()+b"_module\n"+chunk
        sp,so,sf,sinfo=build(tool,folder,text,name)
        programs[name]=sp
        require(sp.as_dict()["functions"]==[fns[name]],"exact private Core")
        print("checking",name,file=sys.stderr,flush=True)
        proof=validate(sp,so,sf)
        require(proof["solver"]==Z3,"same solver")
        x,y=spans[name]
        fntext=_ELF(so,1).section(".text")["data"][:proof["binding"]["entry_offset"]]
        require(body[x:y]==fntext,"same private code before relocations")
        singles[name]=dict(**sinfo,private_sha256=digest(fntext),official=proof)
    print("image bound, three unmodified Safe Core proofs",file=sys.stderr,flush=True)
    queries,traces=machines.prove(p,spans,ops)
    queries.extend(policy.flow(fns))
    print("dual",len(queries),file=sys.stderr,flush=True)
    samples=policy.concrete(p,programs)
    print("complete HIA examples",samples["cases"],file=sys.stderr,flush=True)
    guard()
    return dict(schema="hia.external.offline-device-admit.v1",checkout=HEAD,sources=PINS,individual=singles,
                admit=dict(**info,**stored,meta=meta,traces=traces,whole_official_smt=False),
                queries=queries,dual_counts=dict(Counter(q["z3"] for q in queries)),
                vm=samples,loaded=False,invoked=False,production_authority=False,
                cvc5=CVC5,scripts={k:digest((HERE/k).read_bytes()) for k in ("replay.py","machines.py","policy.py","fixtures.py")})


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",required=True,type=Path)
    cli.add_argument("--cvc5-dir",required=True,type=Path)
    cli.add_argument("--borrow",default=HERE.parent/"v5-borrow-proof",type=Path)
    with TemporaryDirectory(dir=HERE) as td:
        result=run(cli.parse_args(),Path(td))
    print(json.dumps(result,sort_keys=True,indent=2,allow_nan=False))
