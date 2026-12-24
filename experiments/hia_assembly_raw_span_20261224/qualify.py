"""Actual independent native raw UTF-8 span projection, not source admission."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
from collections import Counter
from contextlib import ExitStack
import argparse,ctypes,_ctypes,json,os,random,struct,sys,subprocess,importlib.util
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author import EXPORTS,REFERENCE_SHA,AUTHOR_BUILDER_SHA
HEAD="5eeb378bf008d70921eef9cae3702146a9a755a6"
TREE="ac8903994ea8e0fb5646b56dea26416c9cecf88b"
COLD="90b14348693b194cbdb7b4720207742adfd82ccd77058c61b01353795d24cec5"
SOURCE="cc96df2358a1f3d0b5ccaae54f63bfe90ab27fce0ce9bc57c5d3cbb91651c266"
MISSING=(1<<64)-1
def sha(raw):return sha256(raw).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
def save(path,data):path.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
def source_root(root):
    root=root.resolve(strict=True)
    for name,h in (("hepta/hia_assembly_source_positions.py",REFERENCE_SHA),("tools/generate_hia_selfhost.py",AUTHOR_BUILDER_SHA),
                   ("hepta/hia_agent_assembly.py","a999df4459c54b26f1d38a94bb4ff69c8754b3f196f1bd112cd4a462bddfea8a")):
        need(sha((root/name).read_bytes())==h,"reference/author changed: "+name)
    def git(*args):return subprocess.check_output(["git","-C",str(root),*args],timeout=15).decode().strip()
    need(git("rev-parse","HEAD")==HEAD and git("rev-parse","HEAD^{tree}")==TREE,"exact original source tree required")
    sys.path.insert(0,str(root));return root
def inventory(obj_raw,linked_raw):
    from hepta.hia_safe_core_elf import _ELF
    obj=_ELF(obj_raw,1);elf=_ELF(linked_raw,3);text=obj.section(".text")["data"]
    need(text==elf.section(".text")["data"] and bool(text),"link must preserve all object text")
    need(not any(s["type"] in (4,9) and s["size"] for s in obj.sections+elf.sections),"unexpected relocations")
    for syms in (obj.symbols(".symtab"),elf.symbols(".dynsym")):
        need({s["name"] for s in syms if s["shndx"]!=0 and s["info"]&15==2 and s["info"]>>4==1}==set(EXPORTS)
             and not any(s["name"] for s in syms if s["shndx"]==0),"closed symbol/no import inventory differs")
    dynamic=elf.section(".dynamic")["data"]
    need(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,_ in struct.iter_unpack("<qQ",dynamic)),"unexpected dependency/init authority")
    return elf,text
def observe(args):
    root=source_root(args.source_root)
    from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
    from hepta.hia_safe_core_loaded import _executable_ranges
    from hepta.hia_program_selfhost import _sealed_executable
    from hepta.hia_assembly_source_positions import _coordinates,decode_positions
    from hepta.hia_agent_assembly import assemble_program_with_map
    coord=args.coordinate_reference.resolve()
    need(sha((coord/"qualify.py").read_bytes())=="f319ced0669b505cc3af18e023ae9a86b8b51166e54bd433008611e784fb6b13","exact prior corpus required")
    # Import prior corpus with its original sibling author, but preflight
    # reference calculations below remain the original decoder owner.
    old_author=sys.modules.pop("author",None);sys.path.insert(0,str(coord))
    try:
        spec=importlib.util.spec_from_file_location("coordinate_prior_corpus",coord/"qualify.py")
        ref=importlib.util.module_from_spec(spec);spec.loader.exec_module(ref)
    finally:
        sys.path.remove(str(coord));sys.modules["author"]=old_author
    obj=args.object.read_bytes();raw=args.linked.read_bytes()
    need(sha(obj)==args.object_sha256 and sha(raw)==args.linked_sha256,"exact observed object/image differs")
    elf,text=inventory(obj,raw);counts=Counter();stream_rows=[];range_counts=Counter();range_hash=sha256();native_positions=0
    with ExitStack() as stack:
        fd,seals=_sealed_executable(raw);stack.callback(os.close,fd);need(seals&15==15,"full image seals")
        lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
        funcs={n:getattr(lib,n) for n in EXPORTS}
        for n,k in zip(EXPORTS,(0,3,1,2,6,6)):funcs[n].restype=ctypes.c_uint64;funcs[n].argtypes=[ctypes.c_uint64]*k
        sym,=[s for s in elf.symbols(".dynsym") if s["name"]=="raw_step"]
        bias=ctypes.cast(funcs["raw_step"],ctypes.c_void_p).value-sym["value"]
        seg,=[s for s in elf.segments if s["type"]==1 and s["flags"]&1]
        need(seg["flags"]==5 and seg["filesz"]==len(text) and seg["offset"]==elf.section(".text")["offset"],"exact RX extent")
        def identity():
            mapping=verify_loaded_symbols(fd,funcs);need(os.pread(fd,len(raw)+1,0)==raw,"sealed file bytes differ")
            addr=bias+seg["addr"];ranges=_executable_ranges(addr,len(text),seg["offset"],mapping)
            mem=os.open("/proc/self/mem",os.O_RDONLY|os.O_CLOEXEC)
            try:body=os.pread(mem,len(text),addr)
            finally:os.close(mem)
            need(body==text,"actual RX body differs");return mapping,ranges
        before=identity();wrong,_=_sealed_executable(raw)
        try:
            try:verify_loaded_symbols(wrong,funcs)
            except NativeMappingRejected:pass
            else:raise ValueError("wrong sealed inode admitted")
        finally:os.close(wrong)
        def call(n,*a):
            counts[n]+=1;return funcs[n](*a)
        def replay(label,source,full=True,retain=True):
            nonlocal native_positions
            try:expect=_coordinates(source) if len(source)<=1048576 else None
            except ValueError:expect=None
            state=call("raw_start");need(state==1,"exact start")
            pos={};stop=None
            for offset in range(len(source)+1):
                if (full or offset in (0,len(source)//2,len(source))) and state:
                    q=call("raw_query",state)
                    if expect is not None:
                        need(q==expect[offset],f"{label} actual packed position differs at {offset}")
                        pos[offset]=q
                if offset==len(source):break
                state=call("raw_step",state,source[offset],offset)
                if not state:stop=offset;break
            status=call("raw_finish",state,len(source)) if state else 0
            need(bool(status)==(expect is not None),f"{label} raw UTF8/length acceptance differs")
            if expect is None:pos={}
            native_positions+=len(pos)
            row={"case":label,"bytes":len(source),"source_sha256":sha(source),"accepted":bool(status),"first_refused_byte":stop,"native_position_checks":len(pos)}
            if retain:stream_rows.append(row)
            return pos, row
        def record(size,start,end,line):
            # A legal module record with empty ASCII value at [0,0]; all
            # structural index fields missing, leaving just span geometry.
            return struct.pack("<16Q",1,1,MISSING,MISSING,MISSING,0,start,end,0,0,line,0,MISSING,MISSING,MISSING,MISSING)
        def pair(label,source,pos,start,end,declared):
            f,l=pos.get(start,0),pos.get(end,0);size=len(source)
            try:
                result=decode_positions(source,record(size,start,end,declared));need(len(result)==1,"one original row")
                span=result[0];accepted=True
            except ValueError:span=None;accepted=False
            actual=call("declared_line_matches",size,start,end,f,l,declared)
            need(bool(actual)==accepted,f"{label} declared span differs")
            vals=tuple(call("span_field",size,start,end,f,l,i) for i in (1,2,3,4))
            # If only declared-line check failed, geometric projection can
            # remain valid independently; use original exact start line.
            actual_line=f>>32
            try:geometry=decode_positions(source,record(size,start,end,actual_line))[0]
            except ValueError:geometry=None
            expected=tuple(geometry[k] for k in ("line","column","end_line","end_column")) if geometry is not None else (0,0,0,0)
            need(vals==expected,"native half-open geometry differs")
            if accepted:
                need(vals==tuple(span[k] for k in ("line","column","end_line","end_column")),"exact original record projection differs")
            range_counts["original_record_probes"]+=1
            range_counts["accepted" if accepted else "refused"]+=1
            range_counts["geometry_accepted" if geometry is not None else "geometry_refused"]+=1
            row={"case":label,"source_sha256":sha(source),"start":start,"end":end,"declared_line":declared,"record_accepted":accepted,"native_geometry":list(vals)}
            range_hash.update((json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode())
            return vals
        corpus={"empty":b"","LF_CR":b"A\r\nB\rC\n","all_C0":bytes(range(32)),"DEL":b"\x7f","BOM":b"\xef\xbb\xbf",
                "UTF8_widths":"αé水😀𐀀\u2028β".encode(),"UTF8_edges":"\u0080\u07ff\u0800\ud7ff\ue000\uffff\U0010ffff".encode(),
                "BOM_C0_mix":"\ufeff\x00α\r\n😀\ufeff".encode()}
        for label,source in corpus.items():
            pos,row=replay(label,source);need(row["accepted"],"original permissive coordinate group valid")
            for start in range(len(source)+1):
                for end in range(len(source)+1):
                    line=pos.get(start,0)>>32
                    pair(label,source,pos,start,end,line)
                    pair(label+"_wrong_line",source,pos,start,end,line+1)
            for bad in (len(source)+1,1<<32,1<<63,MISSING):
                pair(label+"_high_start",source,pos,bad,len(source),1);pair(label+"_high_end",source,pos,0,bad,1)
        # Every next byte after representative UTF-8 prefixes, original
        # raw decoding decides all acceptances. Unlike #1721, C0/BOM/CR valid.
        matrix=Counter();mh=sha256()
        prefixes=(b"",b"\xc2",b"\xe1",b"\xf1",b"\xe0",b"\xed",b"\xf0",b"\xf4",b"\xef",b"\xef\xbb",b"\r")
        for pi,prefix in enumerate(prefixes):
            for byte in range(256):
                for suffix in range(4):
                    s=prefix+bytes([byte])+b"\x80"*suffix
                    _,r=replay(f"prefix_{pi}_{byte}_{suffix}",s,retain=False)
                    matrix["accepted" if r["accepted"] else "refused"]+=1;matrix["streams"]+=1
                    mh.update((json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode())
        rng=random.Random(20261224)
        for i in range(64):
            sample_text=''.join(rng.choice("x\x00\r\n\ufeffé水😀\u2028") for _ in range(1+i%31));s=sample_text.encode()
            pos,r=replay("seed_"+str(i),s)
            for j in range(16):
                start=rng.randrange(len(s)+1);end=rng.randrange(len(s)+1)
                pair("seed_interval_"+str(i),s,pos,start,end,pos.get(start,0)>>32)
            j=rng.randrange(len(s));replay("bit_mutant_"+str(i),s[:j]+bytes([s[j]^(1<<rng.randrange(8))])+s[j+1:])
        ordinary=0
        for label,source in ref.program_corpus().items():
            pos,row=replay(label,source);need(row["accepted"],"ordinary program raw projection")
            _,mapping=assemble_program_with_map(source)
            for node in mapping["nodes"]:
                got=pair(label+"_ordinary",source,pos,node["byte_start"],node["byte_end"],node["line"])
                need(got==tuple(node[k] for k in ("line","column","end_line","end_column")),"ordinary same-source map geometry differs");ordinary+=1
        # Original raw decoder intentionally lacks strict assembly line caps;
        # observe exact source-byte cap and larger-than-assembly line counts.
        for label,source in (("beyond_assembly_line_bytes",b"x"*16385),("beyond_assembly_line_count",b"\n"*16384),
                             ("exact_source_column",b"x"*1048576),("exact_source_lines",b"\n"*1048576),
                             ("one_past_source_cap",b"x"*1048577)):
            pos,row=replay(label,source,full=False)
            if row["accepted"]:
                # Direct original raw packed positions independently checked by replay.
                vals=tuple(call("span_field",len(source),0,len(source),pos[0],pos[len(source)],k) for k in range(1,5))
                want=_coordinates(source);need(vals==(want[0]>>32,want[0]&0xffffffff,want[-1]>>32,want[-1]&0xffffffff),"large exact span differs")
        for state in (0,1<<63,MISSING):need(call("raw_step",state,65,0)==0 and call("raw_query",state)==0 and call("raw_finish",state,0)==0,"invalid state")
        for b in (256,1<<32,1<<63,MISSING):need(call("raw_step",1,b,0)==0,"full-width byte control")
        for off in (1048576,1<<32,1<<63,MISSING):need(call("raw_step",1,65,off)==0,"full-width offset control")
        fp=(1<<32)+1
        for selector in (0,5,1<<32,1<<63,MISSING):need(call("span_field",0,0,0,fp,fp,selector)==0,"invalid selector")
        for size in (1048577,1<<32,1<<63,MISSING):need(call("span_field",size,0,0,fp,fp,1)==0,"invalid source size")
        for bad in (0,1,1<<32,1<<63,MISSING):need(call("span_field",0,0,0,bad,fp,1)==0,"invalid packed endpoint")
        for declared in (0,2,1<<32,1<<63,MISSING):need(call("declared_line_matches",0,0,0,fp,fp,declared)==0,"invalid declared line")
        need(identity()==before,"live sealed RX changed")
    print(json.dumps({"schema":"hepta.audit.native-raw-span-observation.v1","native_calls":sum(counts.values()),"per_export":dict(counts),
        "native_position_checks":native_positions,"stream_rows":stream_rows,"matrix":{"counts":dict(matrix),"all_rows_sha256":mh.hexdigest()},
        "range_counts":dict(range_counts),"range_rows_sha256":range_hash.hexdigest(),"actual_ordinary_map_spans":ordinary,
        "exact_loaded_RX_sha256":sha(text),"exact_loaded_RX_bytes":len(text),"different_sealed_inode_refused":True,
        "coordinate_state_and_endpoint_words_unauthenticated":True,"original_full_record_structure_grammar_and_admission_mandatory":True,"production_authority":False},sort_keys=True))
def build(args):
    root=source_root(args.source_root)
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost import observe_native_tool,compile_stage,invoke,NO_SPACE
    from tools.build_hia_json_preflight import admit_cold_build,current_sources
    from tools.hia_selfhost_process_owner import run_owned
    src=(HERE/"raw_span.hepta").read_bytes();need(sha(src)==SOURCE,"exact source");checked=assemble_program(src);doc=checked.as_dict()
    need(set(doc["exports"])==set(EXPORTS),"exact export inventory")
    shifts=0
    for f in doc["functions"]:
        need(set(f["effects"])<={"trap"},"pure effect")
        for b in f["blocks"]:
            literals={}
            for op in b["ops"]:
                need(op["op"] in {"const","int.add.wrap","int.sub.wrap","int.mul.wrap","bit.and","bool.and","bool.or","bool.not","compare.eq","compare.ne","compare.lt","compare.le","compare.gt","compare.ge","select","call","int.cast","int.shr.checked"},"pure scalar op")
                if op["op"]=="const":literals[op["out"][0]["name"]]=op["attrs"]["value"]
                if op["op"]=="int.shr.checked":need(type(literals.get(op["args"][1]))is int and 0<=literals[op["args"][1]]<64,"literal shift");shifts+=1
    compiler=args.compiler.read_bytes();compiler_sha=sha(compiler)
    need(compiler_sha=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96","exact B3 identity")
    need(sha((root/"examples/hia_bootstrap/selfhost.hepta").read_bytes())=="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35","exact compiler reference")
    raw_cold=args.cold_report.read_bytes();need(sha(raw_cold)==COLD,"exact original cold report");sources=admit_cold_build(compiler,raw_cold)
    out=args.output.resolve();out.mkdir(exist_ok=False,mode=0o700);path=out/"B3.image.bin";path.write_bytes(compiler)
    obj,receipt=compile_stage(out,"raw_span",path,src,output_extension=".o");again,second=compile_stage(out,"repeat",path,src,output_extension=".o")
    objraw=obj.read_bytes();need(objraw==again.read_bytes() and receipt["produced_sha256"]==second["produced_sha256"]==sha(objraw),"two B3 objects differ")
    need(receipt["artifact_sha256"]==compiler_sha and receipt["input_sha256"]==sha(src),"native B3 invocation custody")
    short,_=invoke(out,"short",path,src,capacity=len(objraw)-1);need(short["status"]=="returned" and short["core_u32"]==NO_SPACE and short["output_unchanged"] and short["source_unchanged"],"transactional short output")
    linked=out/"raw_span.so";link=observe_native_tool(out,"link","ld",["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--build-id=none",obj,"-o",linked])
    shared=linked.read_bytes();inventory(objraw,shared)
    child=out/"observe";child.mkdir()
    command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"observe","--source-root",str(root),"--coordinate-reference",str(args.coordinate_reference.resolve()),"--object",str(obj),"--linked",str(linked),"--object-sha256",sha(objraw),"--linked-sha256",sha(shared)]
    owner=run_owned(command,cwd=child,env={"PATH":"/usr/bin:/bin","HOME":str(child),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},
        stdout_path=child/"stdout.json",stderr_path=child/"stderr.raw",receipt_path=child/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    need(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["cleanup"]["complete"],"actual observer failed")
    result=json.loads((child/"stdout.json").read_bytes())
    need(obj.read_bytes()==objraw and linked.read_bytes()==shared and (HERE/"raw_span.hepta").read_bytes()==src and path.read_bytes()==compiler and current_sources()==sources,"source/artifacts changed")
    save(out/"report.json",{"status":"ACTUAL_NATIVE_RAW_SPAN","source_parent":HEAD,"source_tree":TREE,"source_sha256":sha(src),"core_sha256":checked.sha256,"original_position_reference_sha256":REFERENCE_SHA,
          "source_constant_safe_shifts":shifts,"source_closed_pure_ops":True,"native_object_sha256":sha(objraw),"native_linked_sha256":sha(shared),"linker_sha256":link["tool_sha256"],"two_exact_object_builds":True,"short_output_transactional":True,
          "native_owner_status":owner["status"],"native_owner_cleanup_complete":True,"native_observations":result,"native_B3_actual_invocation":True,"compiler_sha256":compiler_sha,
          "compiler_admission":{"historical_original_exact_source_cold_admitted":True,"cold_report_sha256":COLD,"source_count":len(sources)},"ordinary_source_grammar_admission_replaced":False,"default_route_changed":False,"production_authority":False})
    print(json.dumps({"native_calls":result["native_calls"],"ranges":result["range_counts"],"actual_ordinary_map_spans":result["actual_ordinary_map_spans"]},sort_keys=True))
def main():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="mode",required=True)
    b=sub.add_parser("build")
    for n in ("source-root","output","compiler","cold-report","coordinate-reference"):b.add_argument("--"+n,type=Path,required=True)
    o=sub.add_parser("observe")
    for n in ("source-root","coordinate-reference","object","linked"):o.add_argument("--"+n,type=Path,required=True)
    for n in ("object-sha256","linked-sha256"):o.add_argument("--"+n,required=True)
    n=a.parse_args();(build if n.mode=="build" else observe)(n)
if __name__=="__main__":main()
