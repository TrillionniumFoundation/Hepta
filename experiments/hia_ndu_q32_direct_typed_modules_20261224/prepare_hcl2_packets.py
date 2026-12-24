"""Explicit exact HCL2 v9 candidate packet construction, no native qualification."""
from pathlib import Path
import argparse,json,struct,sys
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];sys.path.insert(0,str(ROOT))
from modules import partition,wire,sha,require,PUBLIC
from hepta.hia_agent_assembly import assemble_program,_render_assembly_document,_parse_assembly_document
from hepta.hia_core_loan_module_object_native import module_packet,typed_symbol
CODES={"u64":1,"usize":2,"u32":3,"u8":4,"bool":5,"readbuf":6,"mutbuf":7,"u16":10,"i64":11,"isize":12,"i32":13,"i8":14,"i16":15}
EFFECTS={"alloc":1,"read":2,"write":4,"trap":8}
MAGIC=int.from_bytes(b"HIACOLN2","little")
LIMIT=1<<20
def signature(f):
    require(len(f["params"])<=16 and len(f["returns"])<=1,"one result and <=16 args")
    params=[CODES[x] for x in (p["type"] if type(p) is dict else p for p in f["params"])]
    result=0 if not f["returns"] else CODES[f["returns"][0]]
    require(result not in (6,7),"no borrowed return in HCL2 object boundary")
    effect=sum(EFFECTS[x] for x in f["effects"])
    return params,result,effect
def symbol(module,name,f):
    sig=signature(f)
    raw=typed_symbol(module,name,*sig)
    require(raw.startswith(b".hia_core_loan_v1."),"exact original typed encoding")
    return raw.replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.",1).decode("ascii")
def parse(raw):
    require(type(raw) is bytes and 64<=len(raw)<=LIMIT,"bounded packet")
    magic,version,ml,ni,ne,sl,z0,z1=struct.unpack_from("<8Q",raw)
    require((magic,version,z0,z1)==(MAGIC,2,0,0) and 1<=ne<=128 and ni<=128,"HCL2 header")
    at=64
    def text(n):
        nonlocal at
        require(type(n) is int and n>0 and at+n<=len(raw),"packet text extent")
        b=raw[at:at+n];at+=n;return b.decode("ascii")
    name=text(ml);imports=[];exports=[]
    for i in range(ni):
        require(at+176<=len(raw),"22-word import")
        rec=struct.unpack_from("<22Q",raw,at);at+=176
        al,tl,nl,argc,res=rec[:5];args=rec[5:21];effect=rec[-1]
        require(argc<=16 and all(x==0 for x in args[argc:]),"exact zero padded import slots")
        alias,target,external=text(al),text(tl),text(nl)
        imports.append((alias,target,external,list(args[:argc]),res,effect))
    for i in range(ne):
        require(at+16<=len(raw),"export length record")
        al,nl=struct.unpack_from("<2Q",raw,at);at+=16;exports.append((text(al),text(nl)))
    require(at+sl==len(raw),"exact source suffix");return name,imports,exports,raw[at:]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--output",type=Path,required=True);a.add_argument("--literal-split",action="store_true");args=a.parse_args()
    out=args.output.resolve();out.mkdir(exist_ok=False,parents=True)
    source=(HERE.parent/"hia_ndu_q32_final_response_owner_20261224/q32_final_response_owner.hepta").read_bytes()
    if args.literal_split:
        from split_literal import split
        source,program,proof=split(source);(out/"literal-split-proof.json").write_text(json.dumps(proof,sort_keys=True,indent=2)+"\n")
    else:program=assemble_program(source)
    modules,descriptors=partition(program)
    rows=[];entries={}
    for m in modules:
        name=m["module"];doc={"schema":"hepta.hia.program.v9","module":name,"functions":m["functions"]}
        asm=_render_assembly_document(doc).encode("ascii")
        require(asm.startswith(("hia-asm.v1 hepta.hia.program.v9 "+name+"\n").encode()) and _parse_assembly_document(asm)==doc,"exact complete function body round trip; no hidden source rewrite")
        imports=[(i["name"],i["module"],i["name"],*signature(i)) for i in m["imports"]]
        exports=[(x["name"],x["name"]) for x in m["exports"]]+[(x,x) for x in m["public"]]
        # Existing exact typed payload, only new explicit HCL2 magic/version replaced.
        old=module_packet(name,asm,imports,tuple(exports));raw=struct.pack("<QQ",MAGIC,2)+old[16:]
        require(parse(raw)==(name,imports,exports,asm),"independent complete HCL2 packet decode")
        budgets={**m["budgets"],"max_function_blocks":max(len(f["blocks"]) for f in m["functions"])};require(budgets["max_function_blocks"]<=256,"unchanged native per-function block limit");conservative=budgets["ops"]+2*budgets["blocks"]+2*budgets["functions"]+2
        require(len(raw)<=LIMIT and conservative<=12000,"unchanged packet/module relocation budget")
        defs={f["name"]:f for f in m["functions"]}
        typed_imports=[symbol(i["module"],i["name"],i) for i in m["imports"]]
        typed_exports=[symbol(name,x,defs[x]) for x,_ in exports]
        for x in m["public"]:entries[x]=symbol(name,x,defs[x])
        (out/(name+".hepta")).write_bytes(asm);(out/(name+".hcl2.packet")).write_bytes(raw)
        (out/(name+".source.json")).write_bytes(wire(m))
        rows.append({"module":name,"source_sha256":sha(asm),"source_bytes":len(asm),"canonical_module_sha256":sha(wire(m)),"packet_sha256":sha(raw),"packet_bytes":len(raw),"budgets":{**budgets,"conservative_relocation_bound":conservative},"typed_imports":typed_imports,"typed_exports":typed_exports,"all_function_bodies_exact":True})
    full={f["name"]:wire(f) for m in modules for f in m["functions"]};require(full=={f["name"]:wire(f) for f in program.as_dict()["functions"]},"all exact original Core bodies once")
    defined={s for row in rows for s in row["typed_exports"]};require(all(s in defined for row in rows for s in row["typed_imports"]) and set(entries)==set(PUBLIC),"all exact typed external symbols resolved by candidate modules")
    manifest={"schema":"hepta.hia.experimental.hcl2-final-response-packet-preparation.v1","authority":"DENY_ALL","source_sha256":sha(source),"core_sha256":program.sha256,"expected_packet_version":2,"expected_magic":"HIACOLN2","expected_typed_namespace":".hia_core_loan_v2.","modules":rows,"public_link_entries":entries,"source_object_workspace_limit_bytes":LIMIT,"native_producer_executed":False,"native_linker_executed":False,"target_executed":False}
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n");print(json.dumps(manifest,indent=2,sort_keys=True))
if __name__=="__main__":main()
