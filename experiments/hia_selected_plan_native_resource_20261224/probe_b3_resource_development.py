"""Actual external resource using retained unqualified B3 and native HIA pipeline.

Prior failed cold artifacts remain unqualified. Compile exact current HIA
frontend/admission/packer by the actual source-derived fixed compiler. No
host emitter or fallback; external GNU ld is solely a diagnostic.
"""
from hashlib import sha256
from pathlib import Path
import argparse
import ctypes
import json
import os
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[2]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_program_selfhost import _run,_sealed_executable
from hepta import hia_complete_pipeline_source as source
from tests.test_hia_core_workspace_pipeline import frame,expected_image,BUNDLE_LIMIT,CoreWorkspacePipelineNativeTests
from tools.build_hia_core_workspace_pipeline import current_sources
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_process_owner import run_owned

def sha(raw):return sha256(raw).hexdigest()
def need(value,message):
    if not value:raise ValueError(message)

def checked_compiler(cold_path,generations,current):
    cold_raw=cold_path.read_bytes();cold=json.loads(cold_raw)
    need(cold["status"]=="FAIL" and not cold["generation_sha256"] and
         cold["qualification_wall_limit_seconds"]==180 and cold["cleanup_wall_limit_seconds"]==3,
         "retained failed cold, no admitted generation")
    rel="examples/hia_bootstrap/selfhost.hepta";src=(ROOT/rel).read_bytes()
    need(sha(src)==current[rel]==cold["source_manifest"][rel],"exact prior/current compiler source")
    seed=(generations/"B0.so").read_bytes()
    seed_receipt=json.loads((generations/"B0.receipt.json").read_bytes())
    need(seed_receipt["artifact_sha256"]==sha(seed) and seed_receipt["source_sha256"]==sha(src) and
         seed_receipt["support_contract_sha256"]==cold["source_manifest"]["docs/HIA_SELFHOST_CORE_SUPPORT.json"],
         "exact prior seed receipt")
    previous=sha(seed);images=[]
    for i in range(1,4):
        prefix=f"B{i}";image=(generations/(prefix+".image.bin")).read_bytes()
        captured=(generations/(prefix+".output.bin")).read_bytes()
        r=json.loads((generations/(prefix+".receipt.json")).read_bytes())
        need((generations/(prefix+".input.bin")).read_bytes()==src and r["artifact_sha256"]==previous
             and r["status"]=="returned" and type(r["abi_status"]) is int and r["abi_status"]==0
             and r["source_unchanged"] is True and r["forbidden_compiler_modules_loaded"]==[]
             and r["input_sha256"]==sha(src)==r["source_sha256"] and r["produced_sha256"]==sha(image)
             and r["produced_bytes"]==r["core_u32"]==len(image) and captured[:len(image)]==image,
             "exact actual generation custody")
        previous=sha(image);images.append(image)
    need(images[0]==images[1]==images[2],"actual prior fixed compiler bytes")
    return images[-1],{"prior_failed_cold_sha256":sha(cold_raw),"prior_failed_cold_status":cold["status"],
        "actual_compiler_source_sha256":sha(src),"actual_compiler_sha256":sha(images[-1]),
        "prior_fixed_generations_equal":True,"prior_matching_release_qualified":False}

def observe(shared,resource,shared_sha,resource_sha):
    from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
    from hepta.hia_safe_core_elf import _ELF
    from hepta.hia_safe_core_loaded import _executable_ranges
    raw=Path(shared).read_bytes();descriptor=Path(resource).read_bytes()
    assert sha(raw)==shared_sha and sha(descriptor)==resource_sha
    fd,seals=_sealed_executable(raw);assert seals&15==15
    try:
        lib=ctypes.CDLL('/proc/self/fd/'+str(fd))
        names=('source_plan_byte_length','source_plan_word_count','source_plan_word')
        funcs={n:getattr(lib,n) for n in names}
        for n,x in funcs.items():x.restype=ctypes.c_uint64;x.argtypes=[ctypes.c_uint64] if n==names[-1] else []
        elf=_ELF(raw,3);symbol,=[s for s in elf.symbols('.dynsym') if s['name']==names[-1]]
        bias=ctypes.cast(funcs[names[-1]],ctypes.c_void_p).value-symbol['value']
        segments=[s for s in elf.segments if s['type']==1 and s['flags']&1];assert segments
        def mapped():
            mapping=verify_loaded_symbols(fd,funcs)
            assert os.pread(fd,len(raw)+1,0)==raw
            ranges=[];mem=os.open('/proc/self/mem',os.O_RDONLY|os.O_CLOEXEC)
            try:
                for s in segments:
                    assert s['flags']==5 and 0<s['filesz']<=1<<20
                    start=bias+s['addr']
                    regions=_executable_ranges(start,s['filesz'],s['offset'],mapping)
                    actual=os.pread(mem,s['filesz'],start)
                    assert actual==raw[s['offset']:s['offset']+s['filesz']]
                    ranges.append({'bytes':len(actual),'sha256':sha(actual),'ranges':regions})
            finally:os.close(mem)
            return mapping,ranges
        before=mapped();wrong,_=_sealed_executable(raw)
        try:
            try:verify_loaded_symbols(wrong,funcs)
            except NativeMappingRejected:pass
            else:raise AssertionError('unrelated sealed inode accepted')
        finally:os.close(wrong)
        count=(len(descriptor)+7)//8
        assert funcs[names[0]]()==len(descriptor) and funcs[names[1]]()==count
        words=[int.from_bytes(descriptor[i:i+8].ljust(8,b'\0'),'little') for i in range(0,len(descriptor),8)]
        actual=[funcs[names[-1]](i) for i in range(count)];assert actual==words
        invalid=[count,count+1,1<<32,1<<63,(1<<64)-1]
        assert all(funcs[names[-1]](i)==0 for i in invalid)
        result=b''.join(w.to_bytes(8,'little') for w in actual)[:len(descriptor)]
        assert result==descriptor and mapped()==before
        print(json.dumps({'actual_calls':count+len(invalid)+2,'resource_sha256':sha(result),
             'resource_bytes':len(result),'invalid_indices':invalid,'different_sealed_inode_refused':True,
             'actual_loaded_symbol_count':len(before[0]['symbols']),'rx':before[1]},sort_keys=True))
    finally:os.close(fd)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for n in ("failed-cold-report","generation-dir","output"):ap.add_argument("--"+n,type=Path,required=True)
    a=ap.parse_args();out=a.output.resolve();out.mkdir(exist_ok=False)
    current=current_sources();compiler,generation=checked_compiler(a.failed_cold_report,a.generation_dir,current)
    path=out/"B3.image.bin";path.write_bytes(compiler)
    images={};source_pins={}
    for name,stem in (("workspace","core_workspace_json"),("admission","core_admission"),
                      ("frontend","core_json_frontend"),("packer","core_workspace_pipeline_packer")):
        rel=f"examples/hia_bootstrap/{stem}.hepta";raw=(ROOT/rel).read_bytes()
        need(sha(raw)==current[rel],"exact current component source")
        image,r=compile_stage(out,name,path,raw)
        need(r["input_sha256"]==current[rel] and r["artifact_sha256"]==sha(compiler),"actual B3 component custody")
        images[name]=image.read_bytes();source_pins[rel]=sha(raw)
    packer=NativeHiaJsonImage(images["packer"],sha(images["packer"]))
    parts=(images["workspace"],images["admission"],images["frontend"],compiler)
    size,actual=CoreWorkspacePipelineNativeTests.call(packer,frame(*parts),BUNDLE_LIMIT,0)
    need(actual==expected_image(*parts) and size==len(actual),"exact native HIA pipeline packer output")
    (out/"hia-workspace-compile").write_bytes(actual)
    resource=ROOT/"docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json"
    resource_source=HERE/"selected_plan_native_resource_segmented.hepta"
    verified=assemble_program(resource_source.read_bytes())
    deadline=time.monotonic()+20
    wire,context_raw=source._frame_core(verified,ROOT,deadline);ctx=json.loads(context_raw)
    (out/"workspace.json").write_bytes(wire);(out/"source-context.json").write_bytes(context_raw)
    fd,seals=_sealed_executable(actual)
    try:
        need(seals&15==15,"exact pipeline code seals")
        obj,capture=_run(fd,wire,source._remaining(deadline),out,deadline=deadline)
        symbols=source._inspect_capture_and_object(wire,obj,capture,ctx,deadline)
    finally:os.close(fd)
    need(symbols["defined"]==sorted(verified.as_dict()["exports"]),"three exact actual resource exports")
    object_path=out/"resource.o";object_path.write_bytes(obj);shared=out/"resource.so"
    subprocess.run(["ld","-m","elf_x86_64","-shared","-z","defs","-z","noexecstack",
                    str(object_path),"-o",str(shared),"-lc"],check=True,capture_output=True,timeout=20)
    owner=run_owned([sys.executable,'-I','-B',str(Path(__file__).resolve()),'--observe',
        str(shared),str(resource),sha(shared.read_bytes()),sha(resource.read_bytes())],
        cwd=out,env={'PATH':'','LC_ALL':'C.UTF-8'},stdout_path=out/'execution.stdout',
        stderr_path=out/'execution.stderr',receipt_path=out/'execution-owner.json',
        qualification_seconds=20,cleanup_seconds=3)
    need(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0
         and owner["cleanup"]["complete"],"actual resource diagnostic owner failed")
    loaded=json.loads((out/"execution.stdout").read_bytes())
    need(current_sources()==current and sha(path.read_bytes())==sha(compiler),"unchanged current source identities")
    report={"schema":"hepta.audit.selected-plan-b3-resource-development.v1",**generation,
        "source_count":len(current),"source_manifest_sha256":sha(json.dumps(current,sort_keys=True,separators=(",",":")).encode()),
        "support_contract_sha256":current["docs/HIA_SELFHOST_CORE_SUPPORT.json"],
        "current_component_source_sha256":source_pins,"native_image_sha256":{k:sha(v) for k,v in images.items()},
        "native_pipeline_sha256":sha(actual),"native_resource_object_sha256":sha(obj),"native_resource_object_bytes":len(obj),
        "diagnostic_linked_sha256":sha(shared.read_bytes()),"resource_core_sha256":verified.sha256,
        "workspace_sha256":sha(wire),"resource_source_sha256":sha(resource_source.read_bytes()),
        "object_symbols":symbols,"native_capture_sha256":sha(json.dumps(capture,sort_keys=True,separators=(",",":")).encode()),
        "loaded":loaded,"execution_owner_status":owner["status"],"execution_owner_cleanup_complete":True,
        "external_linker_diagnostic_only":True,"full_cold_qualified":False,
        "native_resource_default":False,"installed_mcp_resource":False,"production_activated":False}
    (out/"report.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")

if __name__=="__main__":
    if not __debug__:raise SystemExit("active assertions required")
    if sys.argv[1]=="--observe":observe(*sys.argv[2:])
    else:main()
