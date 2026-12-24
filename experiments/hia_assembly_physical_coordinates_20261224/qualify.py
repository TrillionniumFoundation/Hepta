"""Independently compare general physical coordinates in actual sealed native HIA."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
from collections import Counter
from contextlib import ExitStack
import argparse,ctypes,_ctypes,json,os,random,struct,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author import EXPORTS,SOURCE_OWNER_SHA,LOCATION_OWNER_SHA,AUTHOR_BUILDER_SHA
def sha(raw):return sha256(raw).hexdigest()
def need(v,msg):
    if not v:raise ValueError(msg)
def save(path,data):path.write_text(json.dumps(data,sort_keys=True,indent=2)+"\n")
def source_root(root):
    root=root.resolve(strict=True)
    for name,h in (("hepta/hia_agent_assembly.py",SOURCE_OWNER_SHA),("tools/hia_source_locations.py",LOCATION_OWNER_SHA),("tools/generate_hia_selfhost.py",AUTHOR_BUILDER_SHA)):
        need(sha((root/name).read_bytes())==h,"original reference/author changed: "+name)
    sys.path.insert(0,str(root));return root
def inventory(obj_raw,linked_raw):
    from hepta.hia_safe_core_elf import _ELF
    obj=_ELF(obj_raw,1);elf=_ELF(linked_raw,3);text=obj.section(".text")["data"]
    need(text==elf.section(".text")["data"] and bool(text),"link must preserve all original object text")
    need(not any(s["type"] in (4,9) and s["size"] for s in obj.sections+elf.sections),"unexpected dynamic or object relocations")
    for syms in (obj.symbols(".symtab"),elf.symbols(".dynsym")):
        need({s["name"] for s in syms if s["shndx"]!=0 and s["info"]&15==2 and s["info"]>>4==1}==set(EXPORTS)
             and not any(s["name"] for s in syms if s["shndx"]==0),"closed symbol/no import inventory differs")
    dynamic=elf.section(".dynamic")["data"]
    need(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,_ in struct.iter_unpack("<qQ",dynamic)),
         "unexpected dependency/init authority")
    return elf,text

def expected_positions(raw):
    # Original Python strict preflight, independent codepoint boundaries.
    # Raw physical CR counts until LF; original assembly token spans never
    # address CR/LF interior, but this query exposes physical boundaries.
    from hepta.hia_agent_assembly import _source
    rec,lines=_source(raw);need(rec==raw,"original source bytes changed")
    positions={0:(1,1,1)};offset=0;line=bytecol=scalarcol=1
    for char in raw.decode("utf-8"):
        n=len(char.encode("utf-8"));offset+=n
        if char=="\n":line+=1;bytecol=scalarcol=1
        else:bytecol+=n;scalarcol+=1
        positions[offset]=(line,bytecol,scalarcol)
    need(offset==len(raw),"reference offset mismatch")
    return positions

def program_corpus():
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    base='''# UTF-8 物理位置 😀
hia-asm.v2 hepta.hia.program.v9 add_three
exports(transform)
fn helper(x:u8) -> (u8) effects() entry(start)
block start(*)
  three:u8 = const 3
  result:u8 = int.add.wrap(x,three)
  ret(result)
end
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
  result:u8 = call helper(x) # emoji 😀, CJK 输出
  ret(result)
end
'''
    legal={"v2":base,"v2_CRLF":base.replace("\n","\r\n"),"v2_no_final_LF":base.rstrip("\n"),
           "v2_unicode_whitespace":base.replace("fn ","fn\u2003").replace("call helper","call\u00a0helper"),
           "v2_tabs":base.replace("  ","\t"),"v2_mixed":''.join(line+("\r\n" if i%2 else "\n") for i,line in enumerate(base.splitlines()))}
    v1=render_assembly(assemble_program(base));legal.update({"v1":v1,"v1_CRLF":v1.replace("\n","\r\n"),
           "v1_unicode_whitespace":v1.replace("fn ","fn\u2003"),"v1_no_final_LF":v1.rstrip("\n")})
    rng=random.Random(20261224)
    for i in range(48):
        prefix="# "+"".join(rng.choice("甲乙é😀𐀀α\u2003") for _ in range(i%15))+"\n"
        text=base.replace("# UTF-8 物理位置 😀\n",prefix)
        if i%2:text=text.replace("\n","\r\n")
        if i%3==0:text=text.rstrip("\r\n")
        legal["v2_seeded_comment_"+str(i)]=text
    return {k:v.encode("utf-8") for k,v in legal.items()}

def observe(args):
    root=source_root(args.source_root)
    from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
    from hepta.hia_safe_core_loaded import _executable_ranges
    from hepta.hia_program_selfhost import _sealed_executable
    from hepta.hia_agent_assembly import _source,assemble_program_with_map,HIAAssemblyRejected
    from tools.hia_source_locations import _lines
    obj=args.object.read_bytes();raw=args.linked.read_bytes()
    need(sha(obj)==args.object_sha256 and sha(raw)==args.linked_sha256,"exact observed object/image differs")
    elf,text=inventory(obj,raw)
    counts=Counter();results=[];source_map_rows=0;native_coord_rows=0
    with ExitStack() as stack:
        fd,seals=_sealed_executable(raw);stack.callback(os.close,fd);need(seals&15==15,"full image seals")
        lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
        funcs={n:getattr(lib,n) for n in EXPORTS}
        for n,k in zip(EXPORTS,(0,3,2,2)):funcs[n].restype=ctypes.c_uint64;funcs[n].argtypes=[ctypes.c_uint64]*k
        sym,=[s for s in elf.symbols(".dynsym") if s["name"]=="coordinate_step"]
        bias=ctypes.cast(funcs["coordinate_step"],ctypes.c_void_p).value-sym["value"]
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
        def replay(label,source,full=True,program=False,retain=True):
            nonlocal source_map_rows,native_coord_rows
            try:reference=expected_positions(source) if full or program else (_source(source) and {})
            except HIAAssemblyRejected:reference=None
            state=call("coordinate_start");need(state==1,"exact start state")
            positions={};refused=None
            # The host forwards original bytes in order, never computes the native
            # coordinates; reference is used only for independent comparison.
            for offset in range(len(source)+1):
                if full or program or offset in (0,len(source),len(source)//2):
                    got=tuple(call("coordinate_query",state,selector) for selector in (1,2,3))
                    if any(got):need(all(got),"partial coordinate output");positions[offset]=got
                    if reference is not None and (full or program):
                        need(got==reference.get(offset,(0,0,0)),f"{label} coordinate discrepancy at {offset}")
                if offset==len(source):break
                state=call("coordinate_step",state,source[offset],offset)
                if not state:refused=offset;break
            status=call("coordinate_finish",state,len(source)) if state else 0
            expected=reference is not None
            need(bool(status)==expected,f"{label} ordinary physical validation differs")
            if not expected:positions={};native_coord_rows+=0
            else:
                if not (full or program):
                    # Independent sampled positions from strict decoded source.
                    for off,got in positions.items():
                        prefix=source[:off].decode("utf-8");line=prefix.count("\n")+1;last=prefix.rsplit("\n",1)[-1]
                        need(got==(line,len(last.encode("utf-8"))+1,len(last)+1),"large source sampled coordinate differs")
                native_coord_rows+=len(positions)
            spans=0
            if program:
                _,mapping=assemble_program_with_map(source)
                line_rows=list(_lines(source))
                for node in mapping["nodes"]:
                    for prefix in ("byte_start","byte_end"):
                        off=node[prefix];p=positions[off]
                        end=prefix=="byte_end"
                        need(p[0]==node["end_line" if end else "line"] and p[2]==node["end_column" if end else "column"],"actual ordinary source map coordinate differs")
                        line_obj=line_rows[p[0]-1]
                        span=line_obj.span(p[2]-1,p[2]-1)
                        need(p[1]==span["column"] and span["start_byte"]==off and span["end_byte"]==off,
                             "actual original diagnostic byte/scalar column differs")
                        spans+=1
                source_map_rows+=spans
            row={"case":label,"source_sha256":sha(source),"bytes":len(source),"original_physical_accepted":expected,
                 "native_complete":bool(status),"first_refused_byte":refused,"coordinate_rows":len(positions),
                 "ordinary_source_map_boundaries":spans}
            if retain:results.append(row)
            return row
        for name,src in program_corpus().items():replay(name,src,program=True)
        corpus={"empty":b"","ASCII_DEL":b"\x7f","ASCII_line_boundaries":b"a\t\r\nb\n\n",
                "all_unicode_lengths":"é水😀𐀀\r\nα\u2028β".encode(),"Unicode_edges":"\u0080\u07ff\u0800\ud7ff\ue000\uffff\U0010ffff".encode()}
        for n in range(32):
            if n not in (9,10,13):corpus["C0_"+str(n)]=bytes([n])
        for name,src in {"BOM":b"x\xef\xbb\xbf","bare_CR":b"x\r","CRCRLF":b"x\r\r\n","CR_space":b"x\r \n",
                          "overlong2":b"\xc0\x80","overlong3":b"\xe0\x80\x80","overlong4":b"\xf0\x80\x80\x80",
                          "surrogate":b"\xed\xa0\x80","beyond_scalar":b"\xf4\x90\x80\x80",
                          "isolated_cont":b"\x80","truncated2":b"\xc2","truncated3":b"\xe0\xa0",
                          "truncated4":b"\xf0\x90\x80","continuation_after_ASCII":b"a\xbf","utf8_CR":b"\xe2\r"}.items():corpus[name]=src
        for name,src in corpus.items():replay(name,src)
        # Exhaust all next byte values from representative prefixes of each
        # UTF-8/CR state. Independent strict original source preflight decides
        # full stream outcome, never a host interpretation of native state.
        matrix_hash=sha256();matrix_counts=Counter()
        prefixes=(b"",b"\xc2",b"\xe1",b"\xf1",b"\xe0",b"\xed",b"\xf0",b"\xf4",b"\xef",b"\xef\xbb",b"\r")
        for pi,prefix in enumerate(prefixes):
            for byte in range(256):
                for suffix_count in range(4):
                    data=prefix+bytes([byte])+b"\x80"*suffix_count
                    row=replay(f"transition_{pi}_{byte}_{suffix_count}",data,retain=False)
                    matrix_hash.update((json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode())
                    matrix_counts["streams"]+=1
                    matrix_counts["accepted" if row["native_complete"] else "refused"]+=1
        matrix={"counts":dict(matrix_counts),"all_rows_sha256":matrix_hash.hexdigest(),
                "representative_prefix_modes":len(prefixes),"next_byte_values":256,"suffix_lengths":[0,1,2,3]}
        rng=random.Random(20261224)
        for i in range(96):
            txt=''.join(rng.choice("a\tαé水😀𐀀\u2028\u0080") for _ in range(1+i%31))
            if i%3==0:txt+="\r\n"+txt
            data=txt.encode("utf-8");replay("seeded_utf8_"+str(i),data)
            j=rng.randrange(len(data));bad=data[:j]+bytes([data[j]^ (1<<rng.randrange(8))])+data[j+1:]
            replay("seeded_bit_mutant_"+str(i),bad)
        for name,data in (("exact_line_bytes",b"x"*16384),("too_long_line",b"x"*16385),
                          ("CR_counts_line_bytes",b"x"*16383+b"\r\n"),("CR_exceeds_line_bytes",b"x"*16384+b"\r\n"),
                          ("exact_lines",b"\n"*16383),("too_many_lines",b"\n"*16384)):
            replay(name,data,full=False)
        # Exact source-byte cap with short physical lines. Only step raw bytes
        # plus sampled coordinate queries; no huge host map or semantic claim.
        unit=b"x"*1023+b"\n"
        replay("exact_source_bytes",unit*1024,full=False)
        replay("too_many_source_bytes",unit*1024+b"x",full=False)
        for st in (0,1<<63,(1<<64)-1):
            need(call("coordinate_step",st,65,0)==0 and call("coordinate_query",st,1)==0 and call("coordinate_finish",st,0)==0,"invalid state refused")
        for selector in (0,4,1<<32,1<<63,(1<<64)-1):need(call("coordinate_query",1,selector)==0,"invalid selector refused")
        for byte in (256,1<<32,1<<63,(1<<64)-1):need(call("coordinate_step",1,byte,0)==0,"invalid byte refused")
        for offset in (1048576,1<<32,1<<63,(1<<64)-1):need(call("coordinate_step",1,65,offset)==0,"invalid raw offset refused")
        need(identity()==before,"live sealed RX changed")
    report={"schema":"hepta.audit.native-assembly-physical-coordinate-observation.v1","native_calls":sum(counts.values()),"per_export":dict(counts),
            "actual_coordinate_rows":native_coord_rows,"ordinary_source_map_boundaries":source_map_rows,"streams":results,
            "complete_byte_transition_matrix":matrix,
            "exact_loaded_RX_sha256":sha(text),"exact_loaded_RX_bytes":len(text),"different_sealed_inode_refused":True,
            "no_imports_or_relocations":True,"source_validation_reference_mandatory":True,"complete_invalid_stream_maps_discarded":True,
            "state_unauthenticated":True,"absolute_byte_index_host_relay":True,"production_authority":False}
    print(json.dumps(report,sort_keys=True))
def build(args):
    root=source_root(args.source_root)
    from hepta.hia_agent_assembly import assemble_program
    from tools.qualify_hia_selfhost import observe_native_tool,compile_stage,invoke,NO_SPACE
    from tools.build_hia_json_preflight import admit_cold_build,current_sources
    from tools.hia_selfhost_process_owner import run_owned
    src=(HERE/"coordinates.hepta").read_bytes();checked=assemble_program(src);doc=checked.as_dict()
    need(set(doc["exports"])==set(EXPORTS),"exact export inventory")
    # Independent source check: no memory/capability effects or ops; every
    # checked shift amount is a same-block literal <64, so no shift trap on
    # any u64 input. All branches and calls verified by ordinary Core.
    shift_count=0
    for f in doc["functions"]:
        need(set(f["effects"])<= {"trap"},"nonpure effect")
        for b in f["blocks"]:
            literals={}
            for op in b["ops"]:
                need(op["op"] in {"const","int.add.wrap","int.sub.wrap","int.mul.wrap","bit.and","bool.and","bool.or","bool.not","compare.eq","compare.ne","compare.lt","compare.le","compare.gt","compare.ge","select","call","int.cast","int.shr.checked"},"unexpected operation")
                if op["op"]=="const":literals[op["out"][0]["name"]]=op["attrs"]["value"]
                if op["op"]=="int.shr.checked":need(type(literals.get(op["args"][1]))is int and 0<=literals[op["args"][1]]<64,"nonliteral or invalid shift");shift_count+=1
    compiler=args.compiler.read_bytes()
    compiler_sha=sha(compiler);need(compiler_sha=="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96","exact retained B3 identity required")
    source_compiler_sha=sha((root/"examples/hia_bootstrap/selfhost.hepta").read_bytes())
    need(source_compiler_sha=="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35","matching original compiler source required")
    if args.cold_report is not None:
        raw_cold=args.cold_report.read_bytes();sources=admit_cold_build(compiler,raw_cold)
        admission={"current_exact_cold_admitted":True,"cold_report_sha256":sha(raw_cold),"source_count":len(sources)}
    else:
        need(args.prior_evidence is not None,"explicit previous observed compiler evidence required")
        raw_prior=args.prior_evidence.read_bytes()
        need(sha(raw_prior)=="bd1430de8715511a9a73d35e63b3f68fee45adca15a7c4cbd3e22efbda1f2086","exact prior #1592 image evidence required")
        old=json.loads(raw_prior)
        need(old["compiler_sha256"]==compiler_sha and old["admit_cold_build_pass"] and old["later_same_source_repeat_failed"],"prior developmental compiler evidence differs")
        sources=current_sources()
        admission={"current_exact_cold_admitted":False,"prior_developmental_compiler_evidence_sha256":sha(raw_prior),
                   "previous_source_cold_pass_only":True,"previous_same_source_repeat_failed":True}
    out=args.output.resolve();out.mkdir(exist_ok=False,mode=0o700)
    path=out/"B3.image.bin";path.write_bytes(compiler)
    obj,receipt=compile_stage(out,"coordinates",path,src,output_extension=".o")
    again,second=compile_stage(out,"repeat",path,src,output_extension=".o")
    objraw=obj.read_bytes();need(objraw==again.read_bytes() and receipt["produced_sha256"]==second["produced_sha256"]==sha(objraw),"two exact B3-emitted objects differ")
    need(receipt["artifact_sha256"]==compiler_sha and receipt["input_sha256"]==sha(src),"native B3 invocation custody differs")
    short,_=invoke(out,"short",path,src,capacity=len(objraw)-1)
    need(short["status"]=="returned" and short["core_u32"]==NO_SPACE and short["output_unchanged"] and short["source_unchanged"],"short-output not transactional")
    linked=out/"coordinates.so";link=observe_native_tool(out,"link","ld",["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro","-z","now","--build-id=none",obj,"-o",linked])
    shared=linked.read_bytes();inventory(objraw,shared)
    child=out/"observe";child.mkdir()
    command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"observe","--source-root",str(root),
             "--object",str(obj),"--linked",str(linked),"--object-sha256",sha(objraw),"--linked-sha256",sha(shared)]
    owner=run_owned(command,cwd=child,env={"PATH":"/usr/bin:/bin","HOME":str(child),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},
        stdout_path=child/"stdout.json",stderr_path=child/"stderr.raw",receipt_path=child/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    need(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["cleanup"]["complete"],"actual observer failed")
    result=json.loads((child/"stdout.json").read_bytes())
    need(obj.read_bytes()==objraw and linked.read_bytes()==shared and (HERE/"coordinates.hepta").read_bytes()==src
         and path.read_bytes()==compiler and current_sources()==sources,"source/artifacts changed")
    report={"status":"ACTUAL_NATIVE_PHYSICAL_COORDINATES","source_sha256":sha(src),"core_sha256":checked.sha256,
            "original_assembly_source_sha256":SOURCE_OWNER_SHA,"original_diagnostic_source_sha256":LOCATION_OWNER_SHA,
            "source_constant_safe_shifts":shift_count,"source_closed_pure_ops":True,
            "native_object_sha256":sha(objraw),"native_linked_sha256":sha(shared),"linker_sha256":link["tool_sha256"],
            "two_exact_object_builds":True,"short_output_transactional":True,"native_owner_status":owner["status"],"native_owner_cleanup_complete":True,
            "native_observations":result,"hosted_reference_compiler_used":False,"native_B3_actual_invocation":True,
            "compiler_sha256":compiler_sha,"compiler_source_sha256":source_compiler_sha,"compiler_admission":admission,
            "ordinary_source_grammar_admission_replaced":False,"default_route_changed":False,"whole_ISA_proved":False,
            "production_authority":False}
    save(out/"report.json",report);print(json.dumps({"status":report["status"],"native_calls":result["native_calls"],"streams":len(result["streams"])},sort_keys=True))
def main():
    a=argparse.ArgumentParser();sub=a.add_subparsers(dest="mode",required=True)
    b=sub.add_parser("build");b.add_argument("--source-root",type=Path,required=True);b.add_argument("--output",type=Path,required=True)
    b.add_argument("--compiler",type=Path,required=True)
    admission=b.add_mutually_exclusive_group(required=True)
    admission.add_argument("--cold-report",type=Path);admission.add_argument("--prior-evidence",type=Path)
    o=sub.add_parser("observe")
    for n in ("source-root","object","linked"):o.add_argument("--"+n,type=Path,required=True)
    for n in ("object-sha256","linked-sha256"):o.add_argument("--"+n,required=True)
    n=a.parse_args();(build if n.mode=="build" else observe)(n)
if __name__=="__main__":main()
