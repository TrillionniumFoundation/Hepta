"""Explicit hosted Direct typed slot modules; preserves exact complete verified Core.

No native selfhost/compiler installation is selected by this research profile.
The existing hosted Direct machine primitive lowering emits each module
separately. A whole-source verifier and independent ELF body+relocation audit
bind every actual ET_REL to the exact prior complete native image.
"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from contextlib import contextmanager
import json,re,shutil,struct,subprocess,importlib.util
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta import hia_program_native as native
from hepta import hia_machine_elf as elf
from hepta import hia_native_byte_abi as byte_abi
from hepta.hia_machine_x64 import native_encoding_scope
from hepta.hia_core_lowering_selection import native_core_lowering_scope
from hepta.hia_core_emitter_selection import native_core_emitter_scope
from hepta.hia_byte_wrapper_selection import native_byte_wrapper_scope
from hepta.hia_machine_object_selection import native_machine_object_scope
from hepta.hia_native_helpers import native_helpers_scope_active
from hepta.elf_shared_abi import inspect_owned_shared_elf
from hepta.native_tool_identity import digest_executable
from experiments.hia_compiler_owners_modular.owner_partition import strongly_connected_components,counts
# The experimental partition profile has narrower external boundaries than the
# Direct internal slot ABI, to preserve owner/multi-result rules. Cross-module
# entries are borrowed/scalar only, one scalar or void; no ownership crosses.
PROFILE="hepta.hia.experimental.direct-typed-slot-modules.v1"
SCHEMA="hepta.hia.experimental.direct-typed-module-selection.v1"
MAX_FUNCTIONS=128;MAX_BLOCKS=1536;MAX_OPS=8192;MAX_SSA=2048;MAX_BLOCK_PARAMS=16
PUBLIC=("final_response_owner_128k","final_response_owner_1m")
MANIFEST=tuple((n,1<<20) for n in PUBLIC)
TYPES=frozenset(native.WIDTHS)|{"bool","readbuf","mutbuf"}
RESULTS=frozenset(native.WIDTHS)|{"bool","unit"}
EFFECTS={"alloc","read","write","trap"}
MAX_OBJECT=1<<20
def require(x,msg):
    if not x:raise ValueError(msg)
def sha(b):return sha256(b).hexdigest()
def wire(x):return json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
def boundary(f):
    return len(f["params"])<=16 and all(p["type"] in TYPES for p in f["params"]) and len(f["returns"])<=1 and all(r in RESULTS for r in f["returns"]) and set(f["effects"])<=EFFECTS and not f.get("result_loans")
def max_ssa(f):return sum(len(b["params"])+sum(len(o["out"]) for o in b["ops"]) for b in f["blocks"])
def graph_of(fs):return {f["name"]:{o["attrs"]["function"] for b in f["blocks"] for o in b["ops"] if o["op"]=="call"} for f in fs}
def partition(program):
    checked=verify_program(program);require(checked.canonical_bytes==program.canonical_bytes,"complete immutable Core")
    doc=checked.as_dict();fs=doc["functions"];rank={f["name"]:i for i,f in enumerate(fs)};by={f["name"]:f for f in fs};graph=graph_of(fs)
    require(doc["schema"]=="hepta.hia.program.v9" and set(PUBLIC)<=set(by) and len(rank)==len(fs),"explicit exact v9 owner")
    require(all(x in by for c in graph.values() for x in c),"closed complete graph")
    parents={x:x for x in graph}
    def find(x):
        while x!=parents[x]:x=parents[x]
        return x
    def union(a,b):
        a,b=find(a),find(b)
        if a!=b:parents[b]=a
    for name,targets in graph.items():
        for target in sorted(targets,key=rank.get):
            if not boundary(by[target]):union(name,target)
    for c in strongly_connected_components(graph,rank):
        for x in c[1:]:union(c[0],x)
    # Join quotient cycles induced by indivisible non-exportable call edges.
    while True:
        groups={}
        for x in graph:groups.setdefault(find(x),[]).append(x)
        q={r:{find(t) for x in names for t in graph[x] if find(t)!=r} for r,names in groups.items()}
        qr={x:min(rank[v] for v in groups[x]) for x in q}
        scc=strongly_connected_components(q,qr);bad=[c for c in scc if len(c)>1]
        if not bad:break
        for c in bad:
            for x in c[1:]:union(c[0],x)
    comps=[sorted(groups[x],key=rank.get) for c in scc for x in c]
    bins=[];current=[]
    for c in comps:
        cand=current+c;imp={t for x in cand for t in graph[x] if t not in cand};co=counts([by[x] for x in cand])
        if current and (co["ops"]>3200 or co["blocks"]>1000 or co["functions"]+len(imp)>MAX_FUNCTIONS):bins.append(current);current=c
        else:current=cand
    if current:bins.append(current)
    return bind_partition(checked,bins)
def bind_partition(program,bins):
    checked=verify_program(program);doc=checked.as_dict();fs=doc["functions"];by={f["name"]:f for f in fs};rank={f["name"]:i for i,f in enumerate(fs)};g=graph_of(fs)
    require(type(bins) is list and 2<=len(bins)<=64 and all(type(c) is list and c for c in bins),"explicit nonempty module partition")
    flat=[x for c in bins for x in c]
    require(len(flat)==len(fs) and len(set(flat))==len(flat) and set(flat)==set(by),"all source functions exact once")
    owner={x:i for i,c in enumerate(bins) for x in c}
    # Stable names bind exact complete function bytes and typed boundary, not just spelling.
    descriptors={}
    for f in fs:
        d={"schema":doc["schema"],"module":"part_"+str(owner[f["name"]]),"name":f["name"],
           "params":[p["type"] for p in f["params"]],"returns":f["returns"],"effects":f["effects"],"body_sha256":sha(wire(f))}
        descriptors[f["name"]]={**d,"symbol":"__hia_expmod_"+sha(wire(d))}
    require(len(set(d["symbol"] for d in descriptors.values()))==len(fs),"unique typed symbol identities")
    modules=[]
    for i,c in enumerate(bins):
        imp={t for x in c for t in g[x] if owner[t]!=i};exp={x for x in c if any(x in g[y] for y in g if owner[y]!=i)}
        require(all(owner[t]<i and boundary(by[t]) for t in imp),"cyclic, owned or multi-result import refused")
        require(all(boundary(by[t]) for t in exp),"owned/multi-result exported route refused")
        functions=[by[x] for x in sorted(c,key=rank.get)]
        co=counts(functions);budget={**co,"import_records":len(imp),"function_records_including_imports":co["functions"]+len(imp),"max_ssa":max(max_ssa(f) for f in functions),"max_block_params":max(len(b["params"]) for f in functions for b in f["blocks"])}
        require(budget["function_records_including_imports"]<=MAX_FUNCTIONS and co["blocks"]<=MAX_BLOCKS and co["ops"]<=MAX_OPS and budget["max_ssa"]<=MAX_SSA and budget["max_block_params"]<=MAX_BLOCK_PARAMS,"original module budgets exceeded")
        module={"schema":"hepta.hia.experimental.typed-slot-module-source.v1","module":"part_"+str(i),"core_schema":doc["schema"],
                "functions":functions,"imports":[descriptors[t] for t in sorted(imp,key=rank.get)],
                "exports":[descriptors[t] for t in sorted(exp,key=rank.get)],
                "public":[x for x in PUBLIC if owner[x]==i],"budgets":budget}
        modules.append(module)
    require({f["name"]:wire(f) for m in modules for f in m["functions"]}=={f["name"]:wire(f) for f in fs},"same full function body inventory")
    return modules,descriptors
@dataclass(frozen=True)
class Obj:
    text:bytes
    definitions:dict
    undefined:tuple
    relocs:tuple

def parse_object(raw):
    """Independently parse the fixed Direct ET_REL layout, not emitter metadata."""
    require(type(raw) is bytes and 64<=len(raw)<=64<<20 and raw[:16]==b"\x7fELF\x02\x01\x01"+bytes(9),"ELF ident")
    _,typ,mach,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    require((typ,mach,version,entry,phoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr)==(1,62,1,0,0,0,64,0,0,64,7,5) and shoff+64*7==len(raw),"ELF exact section inventory")
    sec=[struct.unpack_from("<IIQQQQIIQQ",raw,shoff+64*i) for i in range(7)]
    def data(i):
        off,size=sec[i][4:6];require(0<=off<=shoff and size<=shoff-off,"section bounds");return raw[off:off+size]
    def name(buf,offset):
        require(0<=offset<len(buf),"string offset");end=buf.find(b"\0",offset);require(end>=offset,"terminated symbol");return buf[offset:end].decode("ascii")
    ns=data(5);require([name(ns,x[0]) for x in sec]==["",".text",".rela.text",".symtab",".strtab",".shstrtab",".note.GNU-stack"],"section names")
    require(sec[1][1:3]==(1,6) and sec[2][1]==4 and sec[2][6:8]==(3,1) and sec[2][9]==24 and sec[3][1]==2 and sec[3][6]==4 and sec[3][9]==24 and sec[6][2]==0 and len(data(6))==0,"section types/flags")
    text=data(1);symbols=data(3);strings=data(4);require(len(symbols)%24==0 and len(data(2))%24==0,"record extents")
    definitions={};undefined=[];names=[]
    for i in range(len(symbols)//24):
        no,info,vis,sh,value,size=struct.unpack_from("<IBBHQQ",symbols,24*i);n=name(strings,no);names.append(n)
        if i<2:continue
        require(n and n not in definitions and n not in undefined,"unique symbol")
        if sh==0:require((info,vis,value,size)==(16,0,0,0),"undefined function reference");undefined.append(n)
        else:
            require(sh==1 and info in (2,18) and vis==(2 if info==2 else 0) and size>0 and value+size<=len(text),"defined function symbol")
            definitions[n]={"offset":value,"size":size,"global":info==18}
    ordered=sorted(definitions.values(),key=lambda x:x["offset"])
    require(all(a["offset"]+a["size"]<=b["offset"] for a,b in zip(ordered,ordered[1:])),"overlapping machine functions")
    relocs=[];previous=-5
    rawrel=data(2)
    for i in range(len(rawrel)//24):
        offset,info,add=struct.unpack_from("<QQq",rawrel,24*i);sym=info>>32
        require(2<=sym<len(names) and info&0xffffffff==4 and add==-4 and previous+5<=offset and 1<=offset and offset+4<=len(text) and text[offset-1:offset+4]==b"\xe8"+bytes(4),"exact PLT32 call slot")
        relocs.append((offset,names[sym]));previous=offset
    return Obj(text,definitions,tuple(sorted(undefined)),tuple(relocs))

def body(obj,name):
    f=obj.definitions[name];start=f["offset"];end=start+f["size"]
    rel=[(off-start,target) for off,target in obj.relocs if start<=off<end]
    return obj.text[start:end],rel

class ModuleEmitter(native._Emitter):
    def __init__(self,doc,symbols,public):
        super().__init__(doc,frozenset(),foreign_buffer_exports=tuple((n,1<<20) for n in public))
        self.typed_symbols=symbols
    def function_symbol(self,name):return self.typed_symbols[name]["symbol"]

def emit(source):
    require(type(source) is bytes and not native_helpers_scope_active(),"explicit hosted Direct source-only module profile")
    program=assemble_program(source);doc=program.as_dict();modules,descriptors=partition(program)
    old=native.emit_program_machine(program,foreign_buffer_exports=MANIFEST)
    before=native._implementation_hash();mono=parse_object(old.object_bytes)
    original_names={native_symbol:descriptors[name]["symbol"] for native_symbol,name in (("__hia_native_fn_"+str(i),f["name"]) for i,f in enumerate(doc["functions"]))}
    objects=[];rows=[]
    for m in modules:
        # Entire complete Core has already passed the ordinary Direct backend's
        # exact opcode/type/terminator admission via old. Emit only this module.
        with native_encoding_scope(),native_core_lowering_scope(vars(native)),native_core_emitter_scope(vars(native)),native_byte_wrapper_scope(vars(byte_abi)),native_machine_object_scope(vars(elf)):
            emitter=ModuleEmitter(doc,descriptors,m["public"])
            for f in m["functions"]:
                native._Function(emitter,f,emitter.indices[f["name"]]).render()
            for f in m["functions"]:
                if f["name"] in m["public"]:emitter.wrapper(f)
            exp={v["symbol"] for v in m["exports"]}
            for s in emitter.symbols:
                if s["name"] in exp:s["global"]=True
            text,rel=emitter.c.finalize();raw=elf.write_elf_object(text,emitter.symbols,rel,text_alignment=16)
        require(len(raw)<=MAX_OBJECT,"one-MiB per exact object")
        observed=parse_object(raw);defs={descriptors[f["name"]]["symbol"] for f in m["functions"]}|set(m["public"])
        require(set(observed.definitions)==defs,"exact module machine definitions")
        require({k for k,v in observed.definitions.items() if v["global"]}==exp|set(m["public"]),"exact module public/typed exports")
        expected_imports={d["symbol"] for d in m["imports"]}
        require(set(observed.undefined)-set(native.IMPORTS)==expected_imports,"exact typed unresolved import identities")
        checked_functions=[]
        for f in m["functions"]:
            idx=emitter.indices[f["name"]];oldname="__hia_native_fn_"+str(idx);newname=descriptors[f["name"]]["symbol"]
            text1,rel1=body(mono,oldname);text2,rel2=body(observed,newname)
            require(text1==text2 and [(a,original_names.get(b,b)) for a,b in rel1]==rel2,("exact machine function/relocations",f["name"]))
            checked_functions.append({"name":f["name"],"body_sha256":sha(text2),"relocations":len(rel2)})
        for name in m["public"]:
            text1,rel1=body(mono,name);text2,rel2=body(observed,name)
            require(text1==text2 and [(a,original_names.get(b,b)) for a,b in rel1]==rel2,"exact intentionally selected foreign wrapper")
        objects.append(raw)
        rows.append({"module":m["module"],"source_sha256":sha(wire(m)),"object_sha256":sha(raw),"object_bytes":len(raw),"machine_text_sha256":sha(text),"budgets":m["budgets"],"typed_imports":m["imports"],"typed_exports":m["exports"],"actual_relocations":len(observed.relocs),"actual_machine_bodies":checked_functions,"public":m["public"],"unresolved_runtime":sorted(set(observed.undefined)&set(native.IMPORTS))})
    require(native._implementation_hash()==before and len([f for r in rows for f in r["actual_machine_bodies"]])==len(doc["functions"]),"exact full module machine comparison and stable implementation")
    receipt={"profile":PROFILE,"source_sha256":sha(source),"core_sha256":program.sha256,"monolith_object_sha256":old.sha256,"implementation_sha256":before,"modules":rows,"object_set_sha256":sha(wire([{"module":r["module"],"source_sha256":r["source_sha256"],"object_sha256":r["object_sha256"]} for r in rows]))}
    return program,tuple(objects),receipt,modules

def audit_linked(objects,raw):
    """Independent final ET_DYN call resolution and machine byte custody."""
    require(type(raw) is bytes and 64<=len(raw)<=64<<20 and raw[:16]==b"\x7fELF\x02\x01\x01"+bytes(9),"linked ELF ident")
    _,typ,mach,version,entry,phoff,shoff,flags,ehsize,phsize,phnum,shsize,shnum,shstr=struct.unpack_from("<16sHHIQQQIHHHHHH",raw)
    require((typ,mach,version,ehsize,shsize)==(3,62,1,64,64) and 0<shnum<=4096 and shstr<shnum and shoff+shnum*64<=len(raw),"linked section inventory")
    sections=[struct.unpack_from("<IIQQQQIIQQ",raw,shoff+64*i) for i in range(shnum)]
    def data(i):
        off,size=sections[i][4:6];require(0<=off<=len(raw) and size<=len(raw)-off,"linked section bytes");return raw[off:off+size]
    def name(buf,offset):
        require(0<=offset<len(buf),"linked string offset");end=buf.find(b"\0",offset);require(end>=offset,"terminated linked symbol");return buf[offset:end].decode("ascii")
    ns=data(shstr);indices={name(ns,r[0]):i for i,r in enumerate(sections)}
    require(all(k in indices for k in (".text",".plt",".rela.plt",".dynsym",".symtab")),"exact native linked text/PLT symbols")
    textidx=indices[".text"];text=sections[textidx];textbytes=data(textidx)
    def symbols(idx):
        table=sections[idx];require(table[1] in (2,11) and table[9]==24 and table[6]<shnum,"linked symbol table")
        strs=data(table[6]);raws=data(idx);require(len(raws)%24==0,"linked symbol extent")
        out=[]
        for i in range(len(raws)//24):
            no,info,vis,sh,value,size=struct.unpack_from("<IBBHQQ",raws,i*24)
            out.append({"name":name(strs,no),"info":info,"visibility":vis,"section":sh,"value":value,"size":size})
        return out
    selected={}
    for s in symbols(indices[".symtab"]):
        if s["section"]==textidx and (s["info"]&15)==2:
            require(s["name"] not in selected and s["size"]>0 and text[3]<=s["value"] and s["size"]<=text[5]-(s["value"]-text[3]),"unique full linked function extent")
            selected[s["name"]]=s
    parsed=[parse_object(obj) for obj in objects];allnames={name for p in parsed for name in p.definitions}
    require(len(allnames)==sum(len(p.definitions) for p in parsed) and set(selected)==allnames,"exact complete linked definitions")
    owners={name:i for i,p in enumerate(parsed) for name in p.definitions}
    for fname,s in selected.items():
        require((s["info"]>>4)==(1 if fname in PUBLIC else 0),"only explicit public wrappers remain global")
    # GNU ld x86-64 standard 16-byte PLT entries, each exact GOT relocation
    # binds a closed allowed libc symbol. No unresolved typed module targets.
    plti=indices[".plt"];plt=sections[plti];pltbytes=data(plti);dynsyms=symbols(indices[".dynsym"])
    rpidx=indices[".rela.plt"];rps=sections[rpidx];rr=data(rpidx)
    require(rps[1]==4 and rps[6]==indices[".dynsym"] and rps[9]==24 and len(rr)%24==0 and len(pltbytes)==16*(1+len(rr)//24),"exact PLT relocation/entry layout")
    runtime={}
    for i in range(len(rr)//24):
        target,info,add=struct.unpack_from("<QQq",rr,24*i);symidx=info>>32
        require(info&0xffffffff==7 and add==0 and symidx<len(dynsyms),"exact JUMP_SLOT")
        sym=dynsyms[symidx];name_=sym["name"];require(name_ in native.IMPORTS and sym["section"]==0 and name_ not in runtime,"closed libc import only")
        at=16*(i+1);stub=pltbytes[at:at+16];addr=plt[3]+at
        require(stub[:2]==b"\xff\x25" and addr+6+struct.unpack_from("<i",stub,2)[0]==target,"actual PLT RIP target binds exact dynamic GOT relocation")
        runtime[name_]=addr
    totals={"body_bytes":0,"definitions":0,"actual_internal_calls":0,"actual_cross_module_calls":0,"actual_runtime_calls":0}
    for i,obj in enumerate(parsed):
        for name_,definition in obj.definitions.items():
            linked=selected[name_];require(linked["size"]==definition["size"],"linked body size exact")
            before,rels=body(obj,name_);pos=linked["value"]-text[3];after=textbytes[pos:pos+linked["size"]]
            clean=bytearray(after)
            for relative,target in rels:
                require(relative>=1 and relative+4<=len(after) and after[relative-1]==0xe8,"linked actual call operand")
                actual=linked["value"]+relative+4+struct.unpack_from("<i",after,relative)[0]
                if target in selected:
                    require(actual==selected[target]["value"],("linked internal target mismatch",name_,target))
                    totals["actual_internal_calls"]+=1
                    if owners[target]!=i:totals["actual_cross_module_calls"]+=1
                else:
                    require(target in runtime and actual==runtime[target],("linked runtime PLT target mismatch",name_,target))
                    totals["actual_runtime_calls"]+=1
                clean[relative:relative+4]=bytes(4)
            require(bytes(clean)==before,("linked non-relocation bytes changed",name_))
            totals["definitions"]+=1;totals["body_bytes"]+=len(before)
    return {**totals,"linked_sha256":sha(raw),"runtime_plt_names":sorted(runtime),"exact_all_linked_text_body_and_call_targets":True}

def link(objects,folder,*,name="module-set.so",observer=None):
    require(type(objects) is tuple and 2<=len(objects)<=64 and all(type(x) is bytes and len(x)<=MAX_OBJECT for x in objects),"typed module objects")
    folder=Path(folder);require(folder.is_dir(),"fresh output parent")
    paths=[]
    for i,data in enumerate(objects):
        p=folder/(name+".part-"+str(i)+".o");require(not p.exists(),"new object path");p.write_bytes(data);paths.append(p)
    script=folder/(name+".exports");require(not script.exists(),"new export script")
    observer_exports=("observer_configure","observer_attempts","observer_successes","observer_frees","observer_live","observer_peak") if observer is not None else ()
    script.write_text("{ global: "+ "; ".join(PUBLIC+observer_exports)+"; local: *; };\n")
    target=folder/name;require(not target.exists(),"new link path")
    ld=Path(shutil.which("ld")).resolve();digest=digest_executable(ld);version=subprocess.check_output([str(ld),"--version"],text=True,timeout=10).splitlines()[0]
    require(version.startswith("GNU ld "),"explicit GNU ld")
    cmd=[str(ld),"-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--build-id=none","--hash-style=both","--version-script="+str(script),*[str(x) for x in paths]]
    if observer is not None:cmd += ["--wrap=calloc","--wrap=free",str(observer)]
    cmd += ["-lc","-o",str(target)]
    r=subprocess.run(cmd,timeout=60,capture_output=True,text=True)
    require(r.returncode==0,"actual module linker refusal: "+r.stderr[:1000])
    data=target.read_bytes()
    inventory=inspect_owned_shared_elf(data,tuple(sorted(PUBLIC+observer_exports)))
    linked_audit=audit_linked(objects,data) if observer is None else None
    require(digest_executable(ld)==digest,"actual linker identity stable")
    return data,{"linker_sha256":digest,"linker_version":version,"linked_sha256":sha(data),"binary_inventory":inventory,"linked_body_call_audit":linked_audit,"linker_role":"actual independently emitted object linkage only"}

def manifest(source,receipt,linked):
    return wire({"schema":SCHEMA,"authority":"DENY_ALL","profile":PROFILE,"target":native.TARGET,"source_sha256":sha(source),
                 "core_sha256":receipt["core_sha256"],"object_set_sha256":receipt["object_set_sha256"],"linked_sha256":sha(linked),
                 "objects":[{"module":r["module"],"source_sha256":r["source_sha256"],"object_sha256":r["object_sha256"]} for r in receipt["modules"]],
                 "public":[[n,cap] for n,cap in MANIFEST]})

@dataclass(frozen=True)
class SelectedModules:
    manifest_sha256:str
    source:bytes
    objects:tuple
    linked:bytes
    binding:bytes
    def __init__(self,raw,expected,source,objects,linked):
        require(type(raw) is bytes and type(expected) is str and sha(raw)==expected and type(source) is bytes and type(objects) is tuple and all(type(x) is bytes for x in objects) and type(linked) is bytes,"explicit immutable selected module artifact")
        require(wire(json.loads(raw))==raw,"canonical unique manifest")
        program,actual,receipt,modules=emit(source)
        require(actual==objects and manifest(source,receipt,linked)==raw,"complete module source/object-set/link identity mismatch")
        inspect_owned_shared_elf(linked,tuple(sorted(PUBLIC)))
        audit_linked(objects,linked)
        binding=bytes.fromhex(program.sha256)+bytes.fromhex(receipt["object_set_sha256"])+bytes.fromhex(sha(linked))
        for k,v in (("manifest_sha256",expected),("source",source),("objects",objects),("linked",linked),("binding",binding)):object.__setattr__(self,k,v)
    @contextmanager
    def native(self):
        # Use exact final owner foreign ABI; module set digest occupies the
        # artifact-object identity field under this distinct selection profile.
        path=Path(__file__).resolve().parent.parent/"hia_ndu_q32_final_response_owner_20261224/selection.py"
        spec=importlib.util.spec_from_file_location("_hia_final_response_selection_module",path)
        # Dataclass module metadata needs a registered module on supported Python.
        import sys
        module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
        from hepta.hia_agent_runner import _sealed_native_functions
        with _sealed_native_functions(self.linked,module.signatures()) as functions:
            def invoke(name,wire,initial,decode,budget):
                require(name in PUBLIC and type(wire) is bytes and type(initial) is bytes,"selected exact public response ABI only")
                return module.invoke_raw(functions[name],wire,initial,self.binding,decode,budget)
            yield invoke
