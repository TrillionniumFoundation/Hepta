"""Observe exact original-admitted B3 static schema metadata on isolated native ELF."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
from collections import Counter
import argparse,ctypes,json,os,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_shape import check_all,reference,SCHEMAS,FEATURES,EXPORTS,PINS_SHA,sha,pack,words

PASS_SHA="6d7ecdaa8dbe6bc479d1320fc8d74d4ffaf78e2273bed9b15585ca43762638d7"
REPEAT_SHA="17541af6edcca651ec7bf91017a94aaf48bcdf52fc2a5cd4e943e00ae65b0bba"
B3_SHA="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
ARITIES=[4,4,1,1,2,8,1,1,2]
def require(v,msg):
    if not v:raise ValueError(msg)
def write(path,raw):
    with path.open("xb") as stream:stream.write(raw)
def save(path,data):write(path,(json.dumps(data,sort_keys=True,indent=2)+"\n").encode())
def read(path,digest):
    raw=path.read_bytes();require(sha(raw)==digest,"pinned byte identity differs")
    return raw

def inventory(obj_raw,linked_raw):
    from hepta.hia_safe_core_elf import _ELF
    from hepta.hia_program_native import _inspect_object
    obj=_ELF(obj_raw,1);elf=_ELF(linked_raw,3)
    observed=_inspect_object(obj_raw,tuple(EXPORTS))
    require(observed["defined"]==sorted(EXPORTS) and observed["undefined"]==[],"exact public exports and no object imports")
    require(not any(s["type"] in (4,9) and s["size"] for s in obj.sections+elf.sections),"no object or linked relocations")
    text=obj.section(".text")["data"]
    require(text==elf.section(".text")["data"] and bool(text),"link must preserve all original object text")
    dyn=elf.symbols(".dynsym")
    require({s["name"] for s in dyn if s["shndx"]!=0 and s["info"]&15==2}==set(EXPORTS)
            and not any(s["name"] for s in dyn if s["shndx"]==0),"exact dynamic export/no-import inventory")
    dynamic=elf.section(".dynamic")["data"]
    require(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,val in struct.iter_unpack("<qQ",dynamic)),
            "no DT_NEEDED or initializer/finalizer authority")
    return elf,text

def decode(wire):
    n,*words=wire
    if n>24:return None
    raw=b"".join(v.to_bytes(8,"little") for v in words)
    if any(raw[n:]):return None
    try:return raw[:n].decode("ascii")
    except UnicodeError:return None

def observe(args):
    root=args.source_root.resolve(strict=True);sys.path.insert(0,str(root))
    from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
    from hepta.hia_safe_core_loaded import _executable_ranges
    from hepta.hia_program_selfhost import _sealed_executable
    original,rows,feats=reference(root)
    raw=read(args.image,args.image_sha256);obj=read(args.object,args.object_sha256)
    elf,text=inventory(obj,raw)
    fd,seals=_sealed_executable(raw);require(seals&15==15,"full executable seals")
    try:
        lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
        funcs={n:getattr(lib,n) for n in EXPORTS}
        for n,k in zip(EXPORTS,ARITIES):
            funcs[n].restype=ctypes.c_uint64;funcs[n].argtypes=[ctypes.c_uint64]*k
        sym,=[s for s in elf.symbols(".dynsym") if s["name"]=="schema_code"]
        bias=ctypes.cast(funcs["schema_code"],ctypes.c_void_p).value-sym["value"]
        segment,=[s for s in elf.segments if s["type"]==1 and s["flags"]&1]
        require(segment["flags"]==5 and 0<segment["filesz"]<=1<<20,"bounded RX segment")
        require(segment["filesz"]==len(text) and elf.section(".text")["offset"]==segment["offset"],"RX segment exactly original text")
        def mapped():
            mapping=verify_loaded_symbols(fd,funcs)
            require(os.pread(fd,len(raw)+1,0)==raw,"sealed executable bytes changed")
            start=bias+segment["addr"]
            ranges=_executable_ranges(start,segment["filesz"],segment["offset"],mapping)
            mem=os.open("/proc/self/mem",os.O_RDONLY|os.O_CLOEXEC)
            try:actual=os.pread(mem,segment["filesz"],start)
            finally:os.close(mem)
            require(actual==text,"actual RX bytes differ from original object text")
            return mapping,ranges,sha(actual)
        before=mapped()
        wrong,_=_sealed_executable(raw)
        try:
            try:verify_loaded_symbols(wrong,funcs)
            except NativeMappingRejected:pass
            else:raise ValueError("unrelated sealed inode accepted")
        finally:os.close(wrong)
        counts=Counter();natives=Counter();schema_codes={n:i for i,n in enumerate(SCHEMAS,1)};feature_codes={n:i for i,n in enumerate(FEATURES,1)}
        def check(function,values,want,category):
            got=funcs[function](*values);require(got==want,f"{function} actual result differs for {category}: {values}")
            counts[function]+=1;natives[category]+=1;return got
        def sx(w):return schema_codes.get(decode(w),0)
        def fx(w):return feature_codes.get(decode(w),0)
        swires=[pack(n.encode("ascii")) for n in SCHEMAS];fwires=[pack(n.encode("ascii")) for n in FEATURES]
        for wire in swires:check("schema_code",wire,sx(wire),"legal_schema")
        for wire in fwires:check("feature_code",wire,fx(wire),"legal_feature")
        for w in swires:
            for v in fwires:
                want=int(original.supports_feature(decode(w),decode(v)))
                check("schema_supports_feature",w+v,want,"all_legal_raw_schema_feature_pairs")
        # Exact per-bit mutation matrix: includes length, padding and high bits.
        # Some flips transform a valid name into another valid name; the
        # original semantic oracle, not a blanket refusal expectation, decides.
        mutation_matches={"schema":0,"feature":0}
        for label,ws,fun,lookup in (("schema",swires,"schema_code",sx),("feature",fwires,"feature_code",fx)):
            for wire in ws:
                for i in range(4):
                    for bit in range(64):
                        mutated=wire.copy();mutated[i]^=1<<bit
                        expected=lookup(mutated);mutation_matches[label]+=bool(expected)
                        check(fun,mutated,expected,label+"_all_single_bit_mutations")
                        if label=="schema":
                            f=fwires[0];vals=mutated+f
                            want=int(original.supports_feature(decode(mutated),decode(f)))
                        else:
                            s=swires[8];vals=s+mutated
                            want=int(original.supports_feature(decode(s),decode(mutated)))
                        check("schema_supports_feature",vals,want,label+"_mutated_feature_predicate")
        invalid_s=[b"hepta.hia.program.v0",b"hepta.hia.program.v10",b"v9",b"",
                   b"hepta.hia.program.V9",b" hepta.hia.program.v9",b"hepta.hia.program.v9 ",
                   b"hepta.hia.program.v9\0",b"hepta.hia.composite.v0",b"hepta.hia.composite.v5",
                   b"hepta.hia.composite.v2\xff",b"hepta.hia.program.v9\x00X"]
        invalid_f=[b"unknown",b"",b"Bulk_memory",b"bulk_memory\0",b"bulk_memory ",b"\xff",
                   b"fixed-width-byte-memory",b"byte_swapX"]
        def unsafe(raw):
            return [len(raw)]+words(raw.ljust(24,b"\0"))
        for vv in invalid_s:
            wire=unsafe(vv);check("schema_code",wire,0,"explicit_unknown_raw_schema")
            for f in fwires:check("schema_supports_feature",wire+f,0,"unknown_schema_predicate")
            if vv.isascii():
                try:original.profile_for_schema(vv.decode("ascii"))
                except KeyError:pass
                else:raise ValueError("original unknown schema profile unexpectedly accepted")
        for vv in invalid_f:
            wire=unsafe(vv);check("feature_code",wire,0,"explicit_unknown_raw_feature")
            for s in swires:check("schema_supports_feature",s+wire,0,"unknown_feature_predicate")
        highs=[(1<<32),(1<<63),(1<<64)-1]
        schema_codes_extended=[*range(0,15),*highs];feature_codes_extended=[*range(0,10),*highs]
        rby={r["code"]:r for r in rows}
        for c in schema_codes_extended:
            row=rby.get(c)
            check("schema_kind",[c],row["kind"] if row else 0,"all_codes_and_high_invalid")
            core=row["composite_core_code"] if row else 0
            check("composite_core_code",[c],core,"all_codes_and_high_invalid")
            if row and not core:
                try:original.composite_core_schema(row["name"])
                except KeyError:pass
                else:raise ValueError("primitive composite mapping not KeyError")
            for f in feature_codes_extended:
                want=int(bool(row and 1<=f<=8 and original.supports_feature(row["name"],FEATURES[f-1])))
                check("feature_supported",[c,f],want,"all_numeric_schema_feature_pairs_and_high_invalid")
            p=original.profile_for_schema(row["name"]).encode("ascii") if row else b""
            check("profile_byte_length",[c],len(p),"all_profile_lengths")
            ww=words(p);check("profile_word_count",[c],len(ww),"all_profile_counts")
            actual=[check("profile_word",[c,i],w,"all_profile_words") for i,w in enumerate(ww)]
            padded=b"".join(w.to_bytes(8,"little") for w in actual);require(padded==p.ljust(8*len(ww),b"\0"),"profile bytes or padding differs")
            for i in [len(ww),len(ww)+1,*highs]:check("profile_word",[c,i],0,"invalid_profile_word_indices")
        require(mapped()==before,"loaded RX or sealed identity changed")
        report={"actual_native_calls":sum(counts.values()),"per_export_calls":dict(counts),"per_category_calls":dict(natives),
                "actual_legal_schema_feature_pairs":13*8,"actual_profile_bytes":sum(len(r["profile"].encode("ascii")) for r in rows),
                "actual_profile_padding_bytes":sum(len(r["profile_words"])*8-len(r["profile"].encode("ascii")) for r in rows),
                "single_bit_mutations_matching_another_valid_name":mutation_matches,
                "schema_name_length_padding_high_bits_exact":True,"raw_schema_feature_predicate_exact":True,
                "original_KeyError_for_unknown_profile_and_primitive_composite_mapping_observed":True,
                "unknown_native_code_zero_non_authorizing":True,"no_imports_or_relocations":True,"exact_object_linked_and_live_RX":True,
                "rx_bytes":len(text),"rx_sha256":sha(text),"actual_loaded_symbol_count":len(before[0]["symbols"]),
                "different_sealed_inode_refused":True,"loaded_ranges":before[1]}
        print(json.dumps(report,sort_keys=True))
    finally:os.close(fd)

def build(args):
    root=args.source_root.resolve(strict=True);sys.path.insert(0,str(root))
    from tools.build_hia_json_preflight import admit_cold_build,current_sources
    from tools.qualify_hia_selfhost import compile_stage,invoke,NO_SPACE,observe_native_tool
    from tools.hia_selfhost_process_owner import run_owned
    compiler=read(args.compiler,B3_SHA);cold=read(args.cold,PASS_SHA)
    sources=admit_cold_build(compiler,cold);qualification=json.loads(cold)
    require(qualification["qualification_wall_limit_seconds"]==180 and qualification["cleanup_wall_limit_seconds"]==3,"original cold budget differs")
    repeat=read(args.repeat_failed_cold,REPEAT_SHA);repeat_doc=json.loads(repeat)
    require(repeat_doc["status"]=="FAIL" and repeat_doc["source_manifest"]==sources and repeat_doc["qualification_wall_limit_seconds"]==180
            and repeat_doc["cleanup_wall_limit_seconds"]==3,"later same-source failure identity/budget differs")
    proof,original,rows,feats,src=check_all(root)
    out=args.output.resolve();out.mkdir(exist_ok=False,mode=0o700);path=out/"B3.image.bin";write(path,compiler)
    save(out/"source-proof.json",proof)
    obj,receipt=compile_stage(out,"native",path,src,output_extension=".o")
    obj_raw=obj.read_bytes()
    require(receipt["input_sha256"]==sha(src) and receipt["artifact_sha256"]==B3_SHA and receipt["produced_sha256"]==sha(obj_raw),"actual B3 object receipt differs")
    repeat_obj,repeat_build=compile_stage(out,"native-repeat",path,src,output_extension=".o")
    require(repeat_obj.read_bytes()==obj_raw and repeat_build["produced_sha256"]==sha(obj_raw),"exact ordinary reemit differs")
    small,_=invoke(out,"short-output",path,src,capacity=len(obj_raw)-1)
    require(small.get("status")=="returned" and small.get("core_u32")==NO_SPACE and small.get("output_unchanged") is True
            and small.get("source_unchanged") is True,"short output not transactional")
    linked=out/"resource.so"
    link=observe_native_tool(out,"link","ld",["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack",
                "-z","relro","-z","now","--build-id=none",obj,"-o",linked])
    shared=linked.read_bytes();inventory(obj_raw,shared)
    job=out/"observe";job.mkdir()
    command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"observe",
             "--source-root",str(root),"--object",str(obj),"--object-sha256",sha(obj_raw),
             "--image",str(linked),"--image-sha256",sha(shared)]
    owner=run_owned(command,cwd=job,env={"PATH":"/usr/bin:/bin","HOME":str(job),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},
        stdout_path=job/"stdout.json",stderr_path=job/"stderr.raw",receipt_path=job/"owner.json",qualification_seconds=20,cleanup_seconds=3)
    require(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["cleanup"]["complete"],"actual observer owner failed")
    result=json.loads((job/"stdout.json").read_bytes())
    require(current_sources()==sources and path.read_bytes()==compiler,"source or compiler identity changed")
    report={"schema":"hepta.audit.schema-metadata-native-v1","source_parent_commit":"602a667de5125103ae3155b8437ac2fd89a03887",
            "source_parent_tree":"962612386ae81e0de91d56c3e659bf860b413adc","source_count":len(sources),
            "source_manifest_sha256":sha(json.dumps(sources,sort_keys=True,separators=(",",":")).encode()),
            "original_cold_report_sha256":PASS_SHA,"compiler_sha256":B3_SHA,"admit_cold_build_pass":True,
            "later_same_source_repeat_failed":True,"later_repeat_sha256":REPEAT_SHA,"prior_admitted_cold_pass_only":True,
            "pins_sha256":PINS_SHA,"source_proof":proof,"native_elf_object_sha256":sha(obj_raw),"native_elf_object_bytes":len(obj_raw),
            "native_repeat_exact":True,"short_output_transactional":True,"linked_sha256":sha(shared),"linked_bytes":len(shared),"linker_sha256":link["tool_sha256"],
            "owner_status":owner["status"],"owner_cleanup_complete":True,"owner_receipt_sha256":sha((job/"owner.json").read_bytes()),
            "native_child_qualification_budget_seconds":20,"cleanup_budget_seconds":3,"observed":result,
            "bridge_semantics":{"profile_for_schema":"code 0 means raise KeyError on unknown schema, not an empty admitted profile",
             "composite_core_schema":"result 0 means raise KeyError on primitive or unknown schema, nonzero primitive code maps exact original string",
             "supports_feature":"raw native 0/1 represents original Python False/True; unknown or composite returns False",
             "legacy_nominal":"primitive v2 spelling remains primitive schema code 2; no implicit legacy composite dispatch",
             "actual_bridge_or_default_route_changed":False},
            "host_emitter_used":False,"external_linker_no_codegen":True,"whole_machine_isa_proved":False,
            "default_cli_changed":False,"installed_resource":False,"admission_authority_changed":False,
            "production_activated":False,"whole_stack_rewritten_in_hia":False,"new_tree_cold_admission_claimed":False,
            "schema_registry_or_composite_operation_projection_replaced":False}
    save(out/"report.json",report)
    print(json.dumps({"status":"PASS_SCOPED_NATIVE_SCHEMA_METADATA","actual_calls":result["actual_native_calls"]},sort_keys=True))
def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest="mode",required=True)
    b=sub.add_parser("build")
    for n in ("source-root","compiler","cold","repeat-failed-cold","output"):b.add_argument("--"+n,type=Path,required=True)
    o=sub.add_parser("observe")
    for n in ("source-root","object","image"):o.add_argument("--"+n,type=Path,required=True)
    for n in ("object-sha256","image-sha256"):o.add_argument("--"+n,required=True)
    n=a.parse_args();(build if n.mode=="build" else observe)(n)
if __name__=="__main__":main()
