"""Admit original exact cold B3; direct-compile and independently observe all catalog chunks."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import argparse,ctypes,json,os,struct,sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check_shape import check_all,EXPORTS,PINS_SHA,sha,CATALOGS

HERE=Path(__file__).resolve().parent
PASS_SHA="6d7ecdaa8dbe6bc479d1320fc8d74d4ffaf78e2273bed9b15585ca43762638d7"
REPEAT_SHA="17541af6edcca651ec7bf91017a94aaf48bcdf52fc2a5cd4e943e00ae65b0bba"
B3_SHA="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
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
    objtext=obj.section(".text")["data"];text=elf.section(".text")["data"]
    require(objtext==text and bool(text),"link must preserve all original object text")
    dyn=elf.symbols(".dynsym")
    require({s["name"] for s in dyn if s["shndx"]!=0 and s["info"]&15==2}==set(EXPORTS)
            and not any(s["name"] for s in dyn if s["shndx"]==0),"exact dynamic export/no-import inventory")
    dynamic=elf.section(".dynamic")["data"]
    require(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,val in struct.iter_unpack("<qQ",dynamic)),
            "no DT_NEEDED or initializer/finalizer authority")
    return elf,objtext

def observe(args):
    root=Path(args.source_root).resolve(strict=True);sys.path.insert(0,str(root))
    from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
    from hepta.hia_safe_core_loaded import _executable_ranges
    from hepta.hia_program_selfhost import _sealed_executable
    raw=read(args.image,args.image_sha256);obj=read(args.object,args.object_sha256)
    chunk=read(args.chunk,args.chunk_sha256);require(0<len(chunk)<=8192,"bounded catalog chunk")
    elf,text=inventory(obj,raw)
    fd,seals=_sealed_executable(raw);require(seals&15==15,"full executable seals")
    try:
        lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW)
        funcs={n:getattr(lib,n) for n in EXPORTS}
        for n,f in funcs.items():
            f.restype=ctypes.c_uint64;f.argtypes=[ctypes.c_uint64] if n==EXPORTS[2] else []
        syms=[s for s in elf.symbols(".dynsym") if s["name"]==EXPORTS[2]]
        require(len(syms)==1,"unique word function")
        bias=ctypes.cast(funcs[EXPORTS[2]],ctypes.c_void_p).value-syms[0]["value"]
        segments=[s for s in elf.segments if s["type"]==1 and s["flags"]&1]
        require(len(segments)==1,"one actual executable segment")
        segment=segments[0];require(segment["flags"]==5 and 0<segment["filesz"]<=1<<20,"bounded RX segment")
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
        count=(len(chunk)+7)//8
        require(funcs[EXPORTS[0]]()==len(chunk) and funcs[EXPORTS[1]]()==count,"native length/count mismatch")
        expected=[int.from_bytes(chunk[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(chunk),8)]
        actual=[funcs[EXPORTS[2]](i) for i in range(count)]
        require(actual==expected,"actual complete u64 word sequence mismatch")
        padded=b"".join(v.to_bytes(8,"little") for v in actual)
        require(padded==chunk.ljust(8*count,b"\0"),"actual zero padding or payload differs")
        invalid=[count,count+1,1<<32,1<<63,(1<<64)-1]
        require(all(funcs[EXPORTS[2]](i)==0 for i in invalid),"invalid full width index not zero")
        require(mapped()==before,"loaded RX or sealed identity changed")
        write(args.recovered,padded[:len(chunk)])
        report={"actual_native_calls":count+len(invalid)+2,"actual_words":count,"actual_bytes":len(chunk),
                "actual_resource_sha256":sha(padded[:len(chunk)]),"actual_padded_sha256":sha(padded),
                "actual_zero_padding_bytes":len(padded)-len(chunk),"invalid_indices":[str(i) for i in invalid],
                "actual_invalid_results":[0]*len(invalid),"no_imports_or_relocations":True,
                "exact_object_linked_and_live_RX":True,"rx_bytes":len(text),"rx_sha256":sha(text),
                "actual_loaded_symbol_count":len(before[0]["symbols"]),"different_sealed_inode_refused":True,
                "loaded_ranges":before[1]}
        print(json.dumps(report,sort_keys=True))
    finally:os.close(fd)

def build(args):
    root=Path(args.source_root).resolve(strict=True);sys.path.insert(0,str(root))
    from tools.build_hia_json_preflight import admit_cold_build,current_sources
    from tools.qualify_hia_selfhost import compile_stage,invoke,NO_SPACE,observe_native_tool
    from tools.hia_selfhost_process_owner import run_owned
    compiler=read(args.compiler,B3_SHA);cold=read(args.cold,PASS_SHA)
    # No fabricated or current-source-incompatible qualification, no output
    # before the original current-source gate.
    sources=admit_cold_build(compiler,cold)
    qualification=json.loads(cold)
    require(qualification["qualification_wall_limit_seconds"]==180 and qualification["cleanup_wall_limit_seconds"]==3,
            "original cold budget differs")
    repeat=read(args.repeat_failed_cold,REPEAT_SHA);repeat_doc=json.loads(repeat)
    require(repeat_doc["status"]=="FAIL" and repeat_doc["source_manifest"]==sources,"later same-source failure identity differs")
    require(repeat_doc["qualification_wall_limit_seconds"]==180 and repeat_doc["cleanup_wall_limit_seconds"]==3,
            "later same-source failure budget differs")
    proof,inputs=check_all(root)
    out=args.output.resolve();out.mkdir(exist_ok=False,mode=0o700)
    path=out/"B3.image.bin";write(path,compiler)
    save(out/"source-proof.json",proof)
    rows=[];recovered={v:[] for v in CATALOGS}
    for version,index,chunk,src in inputs:
        name=f"catalog-v{version}-{index}";folder=out/name;folder.mkdir()
        data=folder/"chunk.bin";write(data,chunk)
        obj,receipt=compile_stage(folder,"native",path,src,output_extension=".o")
        obj_raw=obj.read_bytes()
        require(receipt["input_sha256"]==sha(src) and receipt["artifact_sha256"]==B3_SHA
                and receipt["produced_sha256"]==sha(obj_raw),"actual B3 object receipt differs")
        other,repeat_build=compile_stage(folder,"native-repeat",path,src,output_extension=".o")
        require(other.read_bytes()==obj_raw and repeat_build["produced_sha256"]==sha(obj_raw),"exact ordinary reemit differs")
        small,_=invoke(folder,"short-output",path,src,capacity=len(obj_raw)-1)
        require(small.get("status")=="returned" and small.get("core_u32")==NO_SPACE and small.get("output_unchanged") is True
                and small.get("source_unchanged") is True,"short output not transactional")
        linked=folder/"resource.so"
        link=observe_native_tool(folder,"link","ld",["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack",
                    "-z","relro","-z","now","--build-id=none",obj,"-o",linked])
        shared=linked.read_bytes();inventory(obj_raw,shared)
        job=folder/"observe";job.mkdir()
        recovered_path=job/"recovered.bin"
        command=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"observe",
                 "--source-root",str(root),"--object",str(obj),"--object-sha256",sha(obj_raw),
                 "--image",str(linked),"--image-sha256",sha(shared),"--chunk",str(data),
                 "--chunk-sha256",sha(chunk),"--recovered",str(recovered_path)]
        owner=run_owned(command,cwd=job,env={"PATH":"/usr/bin:/bin","HOME":str(job),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC"},
            stdout_path=job/"stdout.json",stderr_path=job/"stderr.raw",receipt_path=job/"owner.json",
            qualification_seconds=20,cleanup_seconds=3)
        require(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["cleanup"]["complete"],"actual observer owner failed")
        result=json.loads((job/"stdout.json").read_bytes());actual=recovered_path.read_bytes()
        require(actual==chunk and result["actual_resource_sha256"]==sha(chunk),"parent exact byte readback differs")
        recovered[version].append(actual)
        rows.append({"catalog_version":version,"chunk_index":index,"source_sha256":sha(src),"chunk_sha256":sha(chunk),
                     "native_elf_object_sha256":sha(obj_raw),"native_elf_object_bytes":len(obj_raw),
                     "native_repeat_exact":True,"short_output_transactional":True,
                     "linked_sha256":sha(shared),"linked_bytes":len(shared),"linker_sha256":link["tool_sha256"],
                     "owner_status":owner["status"],"owner_cleanup_complete":True,"owner_receipt_sha256":sha((job/"owner.json").read_bytes()),"observed":result})
        print(json.dumps({"chunk":name,"native_calls":result["actual_native_calls"],"object_bytes":len(obj_raw),"rx_bytes":result["rx_bytes"]},sort_keys=True),flush=True)
    catalogs=[]
    for v,chunks in recovered.items():
        raw=b"".join(chunks)
        expected=b"".join(chunk for version,_,chunk,_ in inputs if version==v)
        require(raw==expected and (len(raw),sha(raw))==CATALOGS[v],"whole catalog readback differs from actual original CLI")
        write(out/f"recovered-v{v}.json",raw);catalogs.append({"version":v,"bytes":len(raw),"sha256":sha(raw),"exact":True})
    require(current_sources()==sources and path.read_bytes()==compiler,"source or compiler identity changed")
    manifest_sha=sha(json.dumps(sources,sort_keys=True,separators=(",",":")).encode())
    result={"schema":"hepta.audit.opcode-catalog-legacy-native-resource-v1","source_parent_commit":"602a667de5125103ae3155b8437ac2fd89a03887",
            "source_parent_tree":"962612386ae81e0de91d56c3e659bf860b413adc","source_manifest_sha256":manifest_sha,
            "source_count":len(sources),"cold_report_sha256":PASS_SHA,"compiler_sha256":B3_SHA,"admit_cold_build_pass":True,
            "later_same_source_repeat_failed":True,"later_repeat_sha256":REPEAT_SHA,"prior_admitted_cold_pass_only":True,
            "pins_sha256":PINS_SHA,"source_proof":proof,"catalogs":catalogs,"rows":rows,
            "actual_native_calls":sum(r["observed"]["actual_native_calls"] for r in rows),
            "all_valid_u64_words":sum(r["observed"]["actual_words"] for r in rows),
            "whole_catalog_bytes":sum(c["bytes"] for c in catalogs),"native_child_qualification_budget_seconds":20,"cleanup_budget_seconds":3,
            "host_emitter_used":False,"external_linker_no_codegen":True,"whole_machine_isa_proved":False,
            "default_cli_changed":False,"installed_resource":False,"admission_authority_changed":False,
            "production_activated":False,"whole_stack_rewritten_in_hia":False,"new_tree_cold_admission_claimed":False,"existing_v8_v9_result_pr":1580,"existing_v8_v9_result_reexecuted_here":False}
    save(out/"report.json",result)
    print(json.dumps({"status":"PASS_SCOPED_NATIVE_OPCODE_CATALOG_RESOURCE","actual_native_calls":result["actual_native_calls"],"bytes":result["whole_catalog_bytes"]},sort_keys=True),flush=True)

def main():
    a=argparse.ArgumentParser(description=__doc__);sub=a.add_subparsers(dest="mode",required=True)
    b=sub.add_parser("build")
    for n in ("source-root","compiler","cold","repeat-failed-cold","output"):b.add_argument("--"+n,type=Path,required=True)
    o=sub.add_parser("observe")
    for n in ("source-root","object","image","chunk","recovered"):o.add_argument("--"+n,type=Path,required=True)
    for n in ("object-sha256","image-sha256","chunk-sha256"):o.add_argument("--"+n,required=True)
    n=a.parse_args()
    (build if n.mode=="build" else observe)(n)
if __name__=="__main__":main()
