"""Rebuild uniquely named HIA images for offline grant validation, never load them."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys
from tempfile import TemporaryDirectory

HERE=Path(__file__).resolve().parent
SELECT="hia_memory_select_v2"
GRANT="hia_memory_grant_v1"
PINS={
    "native-memory-compose/claims.py":"c88b484fedca16eeaadce91ce4a0ad09bb75d2edb05973dd434cb575ea313892",
    "native-memory-compose/evidence.json":"6efa82edbf0a5e78ee6afecb7ab80de1f8df1190648a1d16e370f33b08223682",
    "native-memory-compose/memory_batch.hepta":"7c27feafea64ab6d38e8460cfd63892ae3d951762df39ebcc51b8b641548b3de",
    "native-borrow-batch/machines.py":"8c8c44e55b2c604d36f46445cc8a73f17dd79e5b739d9b07c4834533742e40ac",
    "native-borrow-batch/replay.py":"47fa0dd15c9098121ee0edd40144229d877024655f28ef786e29be04c29a17d6",
    "native-borrow-batch/evidence.json":"80ed01ba45f85c138bf955f0dcf878fb7731daf8d245abd2a2210e61ec7e1ee7",
    "native-borrow-schedule/project.py":"3df4494ac7eaed81f2bf8bf64bf43c9110617a0bfc9de18d1e791faebe8a78ab",
    "native-borrow-schedule/spec.py":"78d47daebbe7b0b08d80e875f1101becf099d47b845090c8bd3dc8df252aa9b7",
    "v5-borrow-proof/profile_v5.py":"71abf21b1007881481c3c0cf7fc55f6b2f3cacb99f942ab6fa6b3a110f1ff488",
    "v5-borrow-proof/elf_bytes.py":"0f84f0c1d479388587637fcf680244f2bdaf4df0fefe5d8567be9dfc49b8c0fd",
}
LOCAL={
    "grant.hepta":"e67e3c5fee9af02f673fcc8e62cd3f870a673bf0cf7aa6e39e3e19dea43bfeef",
    "selector.hepta":"8a0c5c39a6e818a972bc44a804eaf8da4f8ad0110107c4d787bf317ab5dc16f8",
}

def pinned(path,pin):
    if path.is_symlink() or not path.is_file() or path.stat().st_size>2**20:
        raise ValueError("expected a small regular file")
    data=path.read_bytes()
    if sha256(data).hexdigest()!=pin:
        raise ValueError("identity "+path.name)
    return data


def bind(obj,final,export):
    from hepta.hia_safe_core_elf import _ELF,bind_scalar_calls_artifact
    from hepta.hia_safe_core_x64 import decode
    from profile_v5 import digest,require
    from elf_bytes import disassembly,code
    names=("borrow_pair","waves","dispatch",export)
    # Use only this existing checker's ELF binding. Its whole-program SMT
    # profile has a different ABI, language version and source-size limit.
    bound=bind_scalar_calls_artifact(obj,final,export,4)
    source,linked=_ELF(obj,1),_ELF(final,3)
    original=source.section(".text")
    active=linked.section(".text")
    body=active["data"]
    rows=sorted((sym["value"],sym["size"],sym["name"]) for sym in source.symbols(".symtab")
                if sym["shndx"]==original["index"] and sym["info"]&15==2)
    require([name for _,_,name in rows]==["__hia_native_fn_"+str(i) for i in range(4)]+[export],
            "exact five symbols")
    spans={role:(start,start+size) for role,(start,size,_) in zip((*names,"entry"),rows,strict=True)}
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


def check_exports(earlier,before,selector,grant):
    from hepta.hia_safe_core_elf import bind_scalar_calls_artifact
    from hepta.elf_shared_abi import ELFSharedABIRejected
    from profile_v5 import require
    wrong=[]
    images=[(11,"borrow_batch",bytes.fromhex(earlier["object_hex"]),bytes.fromhex(earlier["linked_hex"])),
            (14,"borrow_batch",bytes.fromhex(before["object_hex"]),bytes.fromhex(before["linked_hex"])),
            (14,SELECT,*selector),(22,GRANT,*grant)]
    for arity,expected,obj,final in images:
        bind_scalar_calls_artifact(obj,final,expected,4)
        for name in ("borrow_batch",SELECT,GRANT):
            if name==expected:
                continue
            try:
                bind_scalar_calls_artifact(obj,final,name,4)
            except ELFSharedABIRejected as exc:
                require("public ABI symbols differ from source" in str(exc),"wrong refusal")
                wrong.append(dict(arity=arity,actual=expected,refused=name))
            else:
                raise ValueError("accepted obsolete or mismatched symbol")
    require(len(wrong)==8,"negative ABI matrix")
    return wrong


def run(args,temp):
    data={}
    for key,pin in PINS.items():
        b=pinned(args.evidence/key,pin)
        if key.endswith(".py"):
            name=Path(key).name
            (temp/("stage.py" if name=="replay.py" else name)).write_bytes(b)
        else:
            data[key]=json.loads(b) if key.endswith(".json") else b
    old=data["native-memory-compose/evidence.json"]
    earlier=data["native-borrow-batch/evidence.json"]
    sys.path[:0]=[str(temp),str(HERE)]
    from profile_v5 import setup,digest,require,HEAD
    tool,guard=setup(args)
    sys.path.append(str(args.cvc5_dir.resolve(strict=True)))
    files={f.name:digest(f.read_bytes()) for root,pattern in (("cvc5","*.so"),("cvc5.libs","*.so*"))
           for f in (args.cvc5_dir/root).glob(pattern)}
    require(files==old["solver"]["cvc5"]["files"],"pinned cvc5")
    from claims import Proof
    import driver,stage,cvc5,z3
    require(old["checkout"]==earlier["checkout"]==HEAD and
            cvc5.__version__==old["solver"]["cvc5"]["version"] and
            z3.get_version_string()==old["solver"]["z3"]["version"],"solver and source owner")
    proof=Proof(args.query)
    sources={k:pinned(HERE/k,v) for k,v in LOCAL.items()}
    expected=data["native-memory-compose/memory_batch.hepta"].replace(b"borrow_batch",SELECT.encode())
    require(sources["selector.hepta"]==expected.replace(b"memory_batch_module",SELECT.encode()+b"_module"),
            "selector name-only change")
    p0,o0,l0,r0=stage.build(tool,temp,sources["selector.hepta"],"selector")
    m0,_,body0,x0=bind(o0,l0,SELECT)
    p,o,l,r=stage.build(tool,temp,sources["grant.hepta"],"grant")
    m,ops,body,stored=bind(o,l,GRANT)
    before=old["controller"]
    original=tool.assemble_program(data["native-memory-compose/memory_batch.hepta"])
    require(original.sha256==before["core_sha256"] and before["source_sha256"]==PINS["native-memory-compose/memory_batch.hepta"]
            and original.as_dict()["functions"][:3]==p0.as_dict()["functions"][:3],"prior Core identity")
    controls=check_exports(earlier["batch"],before,(o0,l0),(o,l))
    results={entry["name"]:entry for entry in old["queries"]}
    transfer=("controller_to_four_actual_workers","controller_to_all_180_final_arrays_and_results")
    require(old["schedules"]["count"]==180 and old["totals"]=={"sat":9,"unsat":168} and
            all(results[k]["z3"]==results[k]["cvc5"]=="unsat" for k in transfer),"prior theorem")
    source_bridge=dict(receipt=PINS["native-memory-compose/evidence.json"],source=before["source_sha256"],
                       core=original.sha256,text=before["text_sha256"],schedules=180,
                       reused=[results[k] for k in transfer],reproved_here=False)
    a=before["linked_text_offset"]
    require(bytes.fromhex(before["linked_hex"])[a:a+before["text_size"]]==l0[m0["linked_text_offset"]:
            m0["linked_text_offset"]+m0["text_size"]] and m0["calls"]==before["calls"]
            and before["text_sha256"]==m0["text_sha256"],"byte-for-byte old executable text")
    cut=m["function_spans"][GRANT][0]
    require(cut==m0["function_spans"][SELECT][0] and body[:cut]==body0[:cut],"same helper code")
    print("bound",m0["text_size"],m["text_size"],len(ops),file=sys.stderr,flush=True)
    traces=driver.prove(proof,p,m["function_spans"],ops)
    print("machine",len(proof.queries),file=sys.stderr,flush=True)
    import state
    state.prove(proof,p0,p)
    print("state",len(proof.queries),file=sys.stderr,flush=True)
    import samples,contract
    vm=samples.run(p0,p)
    competition=contract.races()
    guard()
    if args.query:
        require(proof.script is not None,"query")
        return proof.script
    scripts=("replay.py","driver.py","state.py","samples.py","contract.py")
    return dict(schema="hia.external.memory-grant.v1",checkout=HEAD,queries=proof.queries,
                sources=LOCAL,inputs=PINS,prior=source_bridge,vm=vm,races=competition,
                scripts={k:digest((HERE/k).read_bytes()) for k in scripts},
                selector=dict(**r0,**m0,**{k:v for k,v in x0.items() if k!="listing"},arity=14,symbol=SELECT),
                grant=dict(**r,**m,**{k:v for k,v in stored.items() if k!="listing"},
                           traces=traces,arity=22,symbol=GRANT),
                totals=dict(Counter(x["z3"] for x in proof.queries)),abi_refusals=controls,
                solver=old["solver"],loaded=False,invoked=False,hardware_atomicity=False,
                whole_official_smt=False,production_authority=False)


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--solver-dir",required=True,type=Path)
    cli.add_argument("--cvc5-dir",required=True,type=Path)
    cli.add_argument("--evidence",default=HERE.parent,type=Path)
    cli.add_argument("--query")
    args=cli.parse_args()
    with TemporaryDirectory(dir=HERE) as folder:
        report=run(args,Path(folder))
    print(report if args.query else json.dumps(report,sort_keys=True,indent=2,allow_nan=False),
          end="" if args.query else "\n")
