"""Actual native semantic projection versus exact original package and fixture."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from collections import Counter
import argparse,ctypes,hashlib,json,sys,os,struct,subprocess,itertools,importlib.util,unittest,io,random
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
from projection import Projection,ARG_COUNTS
sha=lambda b:hashlib.sha256(b).hexdigest()
wire=lambda x:json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
MASK=(1<<64)-1
def req(x,msg):
    if not x:raise ValueError(msg)
def observe(args):
    root=args.source_root.resolve();out=args.output.resolve();sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import build_program_machine
    from hepta.hia_program_selfhost import _sealed_executable
    from hepta.native_mapping_identity import verify_loaded_symbols
    from hepta.hia_safe_core_elf import _ELF
    from hepta.hia_assembly_source_positions import decode_positions as original,_coordinates,_PATHS,_FLAGS
    def git(*a):return subprocess.check_output(["git","-C",str(root),*a],timeout=15).decode().strip()
    req(git("rev-parse","HEAD")=="5eeb378bf008d70921eef9cae3702146a9a755a6" and git("rev-parse","HEAD^{tree}")=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact historical source")
    req(sha((root/"hepta/hia_assembly_source_positions.py").read_bytes())=="2478ec226eab60db26ca5b1d0544b3fa2fa2e06220d3bac3be4c465895339b10","exact original package")
    req(sha((H/"position_record.hepta").read_bytes())=="9a87b0043e4f016fe0dadcfa4674c5f27e319b8808e08a4edf7633fdc7b57068","exact native source")
    fixture=root/"tests/test_hia_assembly_source_positions.py";req(sha(fixture.read_bytes())=="750bf4e3493c7de6fcb8a58a2d2c99a752d2bc216e8fabe01cf3cbb1c63cb484","exact original fixture")
    counts=Counter();compiled=[];cases=[];case_hash=hashlib.sha256()
    live=[]
    # Standalone bounded inspector for this larger pure experiment; the
    # original Safe Core's smaller 32-symbol authority is never changed.
    def symbols(e,name):
        sec=e.section(name);req(sec["type"] in (2,11) and sec["entsize"]==24 and sec["size"]%24==0 and sec["size"]<=24*128,"experiment symbol extent")
        names=e.sections[sec["link"]];req(names["type"]==3,"symbol strings")
        return [{"name":e.string(names["offset"],names["size"],n),"info":i,"other":o,"shndx":sh,"value":v,"size":z} for n,i,o,sh,v,z in struct.iter_unpack("<IBBHQQ",sec["data"])]
    def load(raw,names,expect_text=None):
        fd,seals=_sealed_executable(raw);req(seals&15==15 and os.pread(fd,len(raw)+1,0)==raw,"exact sealed image")
        dll=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);fs={n:getattr(dll,n) for n in names};identity=verify_loaded_symbols(fd,fs)
        for n in names:
            addr=ctypes.cast(fs[n],ctypes.c_void_p).value;off=identity["symbols"][n]["file_offset"]
            # Every symbol's actual extent is checked below for emitted target;
            # compiler images use complete ELF text readback.
        if expect_text is not None:
            elf=_ELF(raw,3);text=elf.section(".text");ds={s["name"]:s for s in symbols(elf,".dynsym") if s["name"] in names}
            anchor=names[0];bias=ctypes.cast(fs[anchor],ctypes.c_void_p).value-ds[anchor]["value"];addr=bias+text["addr"]
            req(text["data"]==expect_text and ctypes.string_at(addr,len(expect_text))==expect_text and os.pread(fd,len(expect_text),text["offset"])==expect_text,"complete exact live text")
        else:addr=0
        live.append((fd,dll,fs,identity,raw,expect_text,addr))
        return fs
    def compile_subject(p,name,names,foreign=()):
        c=assemble_program((H/p).read_bytes());obj=out/(name+".o");so=out/(name+".so")
        a=build_program_machine(c,obj,kind="object",foreign_buffer_exports=foreign);b=build_program_machine(c,so,kind="shared",linker="/usr/bin/ld",foreign_buffer_exports=foreign)
        raw=obj.read_bytes();linked=so.read_bytes();req(a["object_sha256"]==b["object_sha256"]==sha(raw) and b["artifact_sha256"]==sha(linked),"actual native object identity")
        elf=_ELF(raw,1);final=_ELF(linked,3);original=elf.section(".text")["data"];sec=final.section(".text");text=sec["data"]
        # Exact stock direct machine .text has internal call and checked
        # trap/abort PLT32 relocations. Only these displacements may differ.
        req(len(original)==len(text),"exact text extent")
        osyms=symbols(elf,".symtab");lsyms={x["name"]:x for x in symbols(final,".symtab") if x["name"] and x["shndx"]!=0}
        req({x["name"] for x in osyms if x["name"] and x["shndx"]==0}=={"abort"},"closed stock trap import")
        dyn=symbols(final,".dynsym");rel=list(struct.iter_unpack("<QQq",final.section(".rela.plt")["data"]));req(len(rel)==1,"one checked trap PLT slot")
        got,info,ad=rel[0];req(info&0xffffffff==7 and ad==0 and dyn[info>>32]["name"]=="abort","stock abort JUMP_SLOT")
        plt=final.section(".plt");pd=plt["data"];req(len(pd)==32 and pd[16:18]==b"\xff\x25" and plt["addr"]+22+struct.unpack_from("<i",pd,18)[0]==got,"exact abort PLT target")
        patched=bytearray(text);rs=list(struct.iter_unpack("<QQq",elf.section(".rela.text")["data"]));seen=set()
        for off,info,ad in rs:
            req(off not in seen and info&0xffffffff==4 and ad==-4 and 0<off<=len(original)-4 and original[off-1]==0xe8 and original[off:off+4]==b"\0"*4,"exact CALL PLT32 patch");seen.add(off)
            n=osyms[info>>32]["name"];target=plt["addr"]+16 if n=="abort" else lsyms[n]["value"]
            req(sec["addr"]+off+4+struct.unpack_from("<i",text,off)[0]==target,"stock call links exact target")
            patched[off:off+4]=original[off:off+4]
        req(bytes(patched)==original,"all nonrelocation object text exact")
        fs=load(linked,names,text);compiled.append({"source":p,"core_sha256":c.sha256,"object_sha256":sha(raw),"linked_sha256":sha(linked),"exact_text_bytes":len(text),"verified_call_relocations":len(rs),"exact_stock_emitter":True})
        return fs

    names=list(ARG_COUNTS);front=compile_subject("position_record.hepta","projection",names)
    for n,k in ARG_COUNTS.items():front[n].argtypes=[ctypes.c_uint64]*k;front[n].restype=ctypes.c_uint64
    def native(n,*a):
        counts[n]+=1;return front[n](*a)
    subject=Projection(native)
    def outcome(fn,a,b):
        try:return ["ok",fn(a,b)]
        except ValueError as e:return ["error",str(e)]
    def differential(a,b):
        actual=outcome(subject.decode_positions,a,b)
        expected=outcome(original,a,b)
        req(actual==expected,("exact result/error",actual,expected))
        counts["differential_records"]+=len(b)//128 if type(b) is bytes else 0
        counts["differential_calls"]+=1;counts["accepted" if actual[0]=="ok" else "refused"]+=1
        if type(a) is bytes and type(b) is bytes:
            row={"raw_sha256":sha(a),"records_sha256":sha(b),"result_sha256":sha(wire(actual)),"outcome":actual[0]}
            case_hash.update(wire(row)+b"\n")
            # Retain compact exact identity of all non-large fixtures, not
            # duplicate large source payloads.
            if len(a)<=4096 and len(b)<=32768:cases.append(row)
        if actual[0]=="error":raise ValueError(actual[1])
        return actual[1]
    spec=importlib.util.spec_from_file_location("original_position_protocol_fixture",fixture);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.decode_positions=differential
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(m.AssemblySourcePositionsTests)
    sink=io.StringIO();res=unittest.TextTestRunner(stream=sink,verbosity=2).run(suite)
    (out/"fixture.log").write_text(sink.getvalue());req(res.wasSuccessful() and not res.skipped,"all exact original fixture controls")
    def probe(a,b):
        try:differential(a,b)
        except ValueError:pass
    # Full path/kind/flag roster and high/unrecognized words. Record builder
    # belongs to the independent test side only, never the provider.
    raw=b'f b "x"'
    paths=list(range(0,29))+[1<<32,1<<63,MASK]
    kinds=list(range(0,16))+[1<<32,1<<63,MASK]
    flags=list(range(0,6))+[1<<32,1<<63,MASK]
    for path,kind,flag in itertools.product(paths,kinds,flags):
        _,_,required=_PATHS.get(path,(0,None,()))
        val=None if flag in (1,3) else (5,6)
        rec=m.record(kind,path,span=(5,6),value=val,fn=(MASK-1,0,1) if "fn" in required else None,block=(MASK-2,2,3) if "block" in required else None,op=MASK-3 if "op" in required else MASK,item=MASK-4,flags=flag)
        probe(raw,rec)
    # Exact multi-fault ordering, individual fields over full-word extremes.
    baseline=m.record(8,14,span=(5,6),value=(5,6),fn=(1,0,1),block=(2,2,3),op=3,item=4,flags=0)
    rng=random.Random(20261224)
    for i in range(16):
        for v in (0,1,2,4,7,8,1<<32,1<<63,MASK):
            probe(raw,m.changed(baseline,i,v))
    for i in range(256):
        a,b=rng.sample(range(16),2);r=m.changed(m.changed(baseline,a,MASK),b,1<<63);probe(raw,r)
    # Every possible ASCII byte after the start and after backslash;
    # permissive raw UTF8, controls, escapes, strict quote boundaries.
    for prefix in (b"",b"\\",b"\\u",b"\\u0",b"\\u00",b"\\u000"):
        for b in range(128):
            for suffix in (b"",b"0",b"0000"):
                content=prefix+bytes([b])+suffix;raw=b'f "'+content+b'"'
                rec=m.record(11,24,span=(3,len(raw)-1),value=(3,len(raw)-1),fn=(7,0,1),item=99,flags=2);probe(raw,rec)
    for text in ('é😀水','\ufeff','\x00','\r','\n','\u2028'):
        raw=b'f "'+text.encode()+b'"';rec=m.record(9,20,span=(3,len(raw)-1),value=(3,len(raw)-1),fn=(0,0,1),block=(0,0,1),op=0,flags=2);probe(raw,rec)
    for content in (b"\\ud800",b"\\udfff",b"\\ud800\\udc00",b"\\ud800x",b"\\udc00\\ud800",b'\\uD83D\\uDE00',b"\\u0x00",b"\\u",b"\\\\",b'\\"'):
        raw=b'f "'+content+b'"';probe(raw,m.record(11,24,span=(3,len(raw)-1),value=(3,len(raw)-1),fn=(0,0,1),flags=2))
    # Exact raw permissive coordinate set including grammar-invalid controls.
    for raw in (b"",bytes(range(32)),b"\r\n\r",b"\xef\xbb\xbf","αé水😀𐀀\u2028β".encode(),b"\xff",b"\xc0\xaf",b"\xe2\x82",b"\xed\xa0\x80"):
        probe(raw,b"")
        try:expected=_coordinates(raw)
        except ValueError:
            try:subject.coordinates(raw)
            except ValueError:pass
            else:raise ValueError("native invalid UTF8 accepted")
        else:req(subject.coordinates(raw)==expected,"complete native raw coordinates")
    for raw in (b"\xff",b"\xff"*2):
        probe(raw,b"\0"*127);probe(raw,b"\0"*128*(len(raw)+2));probe(raw,b"")
    # Exact native state gates over all u64 selector partitions.
    for x in (1<<32,1<<63,MASK):
        req(native("record_preflight",x,127)==1,"source cap before framing")
        req(native("record_span",1,x,1,0,0)==1,"span range before boundary")
        req(native("name_mode",x,1,0,0)==4,"high mask refusal")
        req(native("json_step",x,34)==0 and native("json_step",1,x)==0,"high JSON state/byte refusal")
    actual_producer=[]
    if args.producer is not None:
        from hepta.hia_assembly_core_native import NativeAssemblyCoreFrontend
        from hepta.hia_agent_assembly import _parse_assembly_document
        import ast
        def fixture_source(name,expected_sha):
            path=root/"tests"/name;raw=path.read_bytes();req(sha(raw)==expected_sha,"exact original fixture literal")
            node,=[x for x in ast.parse(raw).body if isinstance(x,ast.Assign) and any(isinstance(y,ast.Name) and y.id=="SOURCE" for y in x.targets)]
            return ast.literal_eval(node.value)
        V1=fixture_source("test_hia_agent_assembly.py","c1b25873d311ee4367ccc2462817571b4c25a542c39c85184f665a099693a226")
        V2=fixture_source("test_hia_assembly_v2.py","208d7538cc6d5673dd8bd637e280b640190584a6a01e09c884610876335bd509")
        from tests.test_hia_source_map import (SOURCE as MAPPED,structural_refusal_sources,loan_refusal_sources,duplicate_function_source,returned_loan_span_sources,returned_loan_refusal_sources)
        prod=args.producer.resolve();report=prod.with_name("report.json");meta=json.loads(report.read_bytes());image=prod.read_bytes()
        req(sha(report.read_bytes())==args.producer_report_sha256 and meta["image_sha256"]==sha(image) and meta["actual_B3_compile"] is True and meta["source_tree"]=="ac8903994ea8e0fb5646b56dea26416c9cecf88b","exact actual historical producer receipt")
        frontend=NativeAssemblyCoreFrontend(image,sha(image))
        corpus=[V1.encode(),V2.encode(),MAPPED.replace("\n","\r\n").encode()]+[x["source"] for x in returned_loan_span_sources()]
        for version in (1,2):
            corpus += [x["source"] for x in structural_refusal_sources(version)]
            corpus += [x["source"] for x in loan_refusal_sources(version)]
            corpus += [duplicate_function_source(version,invalid_type=invalid)[0] for invalid in (False,True)]
        corpus += [x["source"] for x in returned_loan_refusal_sources() if x["phase"]=="core_verification"]
        for raw in corpus:
            core,records=frontend.render_with_positions(raw)
            # Native actual records first, and only after that independent
            # reference parser/source-map validation.
            result=differential(raw,records);expected=[];_parse_assembly_document(raw,locations=expected)
            req(result==expected,"exact original native source-map locations")
            actual_producer.append({"source_sha256":sha(raw),"actual_record_sha256":sha(records),"records":len(records)//128,"original_positions_sha256":sha(wire(result)),"native_core_sha256":sha(core)})
        req(prod.read_bytes()==image,"same actual original producer image")
    for fd,dll,fs,identity,raw,text,addr in live:
        req(verify_loaded_symbols(fd,fs)==identity and os.pread(fd,len(raw)+1,0)==raw,"same exact sealed source image")
        req(ctypes.string_at(addr,len(text))==text,"same exact live RX")
    report={"schema":"hepta.audit.native-position-record-projection.v2","compiled":compiled,"counts":dict(counts),"fixture_tests":res.testsRun,"fixture_log_sha256":sha((out/"fixture.log").read_bytes()),"case_trace_sha256":case_hash.hexdigest(),"case_identities":cases,"actual_original_native_producer_records":sum(x["records"] for x in actual_producer),"actual_original_native_producer_sources":actual_producer,"actual_host_stock_native":True,"complete_protocol_validation_via_scalar_native_stages":True,"host_transport_and_final_materialization":True,"default_changed":False,"installed":False,"production":False}
    (out/"report.json").write_bytes(wire(report));print(json.dumps({k:v for k,v in report.items() if k!="case_identities"},sort_keys=True))
def main():
    p=argparse.ArgumentParser();p.add_argument("--source-root",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--producer",type=Path);p.add_argument("--producer-report-sha256");p.add_argument("--child",action="store_true");a=p.parse_args()
    if a.child:return observe(a)
    root=a.source_root.resolve();out=a.output.resolve();out.mkdir(exist_ok=False,mode=0o700);sys.path.insert(0,str(root))
    from tools.hia_selfhost_process_owner import run_owned
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--source-root",str(root),"--output",str(out),"--child"]
    if a.producer is not None:cmd.extend(["--producer",str(a.producer.resolve()),"--producer-report-sha256",a.producer_report_sha256])
    r=run_owned(cmd,cwd=out,env={"PATH":"/usr/bin:/bin","HOME":str(out),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},stdout_path=out/"stdout.json",stderr_path=out/"stderr.raw",receipt_path=out/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    req(r["status"]=="OWNED_PROCESS_COMPLETED" and r["returncode"]==0 and r["cleanup"]["complete"],"actual owned experiment failed")
    print((out/"stdout.json").read_text())
if __name__=="__main__":main()
