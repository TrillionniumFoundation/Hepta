"""Reference source binding, actual VM, and real Direct-owned test checker only."""
from __future__ import annotations
from copy import deepcopy
import argparse
import json,os,struct,sys,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from author import document,HEADER,STRIDE,NONE,MAGIC
from packet import capture,verify_binding,wire,digest,ScopeRejected
from fixtures import cases,additional_cases,generated_sequences

def require(ok,m):
    if not ok:raise ValueError(m)
def write(p,raw):
    with p.open("xb") as f:f.write(raw)
def json_write(p,x):write(p,json.dumps(x,sort_keys=True,indent=2,allow_nan=False).encode()+b"\n")
def read_status(program,packet,workspace_size=1<<20,fill=0x55):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    roots=[_Owner(-1,bytearray(packet)),_Owner(-2,bytearray([0xa5])*8),_Owner(-3,bytearray([fill])*workspace_size)]
    machine=_Machine(program,10000000,16<<20,None,256)
    fn=next(f for f in program.as_dict()["functions"] if f["name"]=="f0")
    returned=machine.invoke(fn,[_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)])
    require(len(returned)==1 and type(returned[0]) is int and roots[0].data==packet and roots[1].data==bytes([0xa5])*8,
        "actual VM source/output invariance")
    require(not machine.owners and not machine.chains and machine.loans_started==machine.loans_ended,"checker VM leaked resources")
    return returned[0],digest(bytes(roots[2].data))

def packet_controls(bound):
    original=bound.packet
    def mutate(name,at,v):
        x=bytearray(original);struct.pack_into("<Q",x,at,v);return name,bytes(x),1,1<<20,0xA5
    yield mutate("wrong-magic",0,0)
    yield mutate("wrong-version",8,2)
    yield mutate("oversized-ssa",24,129)
    yield mutate("omitted-alloc-effect",32,7)
    yield mutate("reserved-header",40,1)
    yield mutate("trailing-nonzero-padding",HEADER+STRIDE-8,1)
    yield mutate("unknown-opcode",HEADER+320,111)
    yield mutate("unused-operand-noncanonical",HEADER+320+2*8,0)
    yield mutate("undefined-first-result",HEADER+320+8,127)
    yield mutate("invalid-byte-type",HEADER+64+8,9)
    yield "truncated",original[:-1],1,1<<20,0xA5
    yield "trailing",original+b"\0",1,1<<20,0xA5
    yield "undersized-workspace",original,1,(1<<20)-1,0xA5

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--compiler-root",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True);a=parser.parse_args();root=a.compiler_root.resolve(strict=True);out=a.output.resolve()
    require(out!=root and root not in out.parents and not out.exists(),"fresh separate evidence")
    # Verify the exact frozen Git source before importing any compiler code.
    source,prog,metadata=document(root)
    from hepta.hia_program import verify_program,HIAProgramRejected
    from hepta.hia_program_native import emit_program_machine,compile_program_machine
    from experiments.hia_word64_consumers.word64_consumer_partition import partition_document
    from tools.hia_selfhost_process_owner import run_owned
    out.mkdir(mode=0o700);write(out/"checker.hepta",source);json_write(out/"checker.json",metadata)
    workspace,partition=partition_document(prog.as_dict(),namespace="owned_local_loan_checker",parts=4)
    json_write(out/"partition.json",partition)
    require(not partition["original_function_bodies_changed"] and len(partition["budgets"])==4,"exact original body-preserving partition")
    source_rows=[];native_cases=[];vm_rows=[];generated_rows=[]
    def add(name,packet,expected_status=0,workspace_size=1<<20,fill=0x55,vm=True):
        idx=len(native_cases);packet_file=out/("case-"+str(idx).zfill(3)+".packet");write(packet_file,packet)
        if vm:
            got,work_sha=read_status(prog,packet,workspace_size,fill)
            require(got==expected_status,"VM actual checker result differs: "+name+" got "+str(got))
        native_cases.append({"id":name,"packet_file":str(packet_file),"packet_sha256":digest(packet),"expected_status":expected_status,
            "workspace_bytes":workspace_size,"initial_fill":fill})
        if vm:vm_rows.append({"id":name,"status":got,"scratch_sha256":work_sha})
    original_positive=None
    for name,d,expected,scope in [*cases(),*additional_cases()]:
        bound=capture(wire(d));verify_binding(bound.core,bound)
        try:verify_program(bound.core);original="PASS"
        except HIAProgramRejected as exc:original=exc.code
        require((original=="PASS")== (scope!="original Core rejection"),"unexpected original complete verifier classification")
        require(not expected or original=="PASS","new acceptance cannot overrule original Core")
        write(out/(name+".core.json"),bound.core)
        add(name,bound.packet,0 if expected else 1)
        source_rows.append({"id":name,"core_sha256":bound.core_sha256,"packet_sha256":bound.packet_sha256,
            "original_Core_status":original,"scope":scope,"expected_checker_status":0 if expected else 1})
        if original_positive is None and expected:original_positive=bound
    require(original_positive is not None,"positive fixture required")
    for case in packet_controls(original_positive):add(*case)
    # Explicitly reject a source/packet substitution even if both target cores
    # are otherwise admitted and have the same semantic ownership shape.
    alternate=deepcopy(cases()[0][1]);alternate["module"]="other_identical_body"
    other=capture(wire(alternate));require(other.packet==original_positive.packet and other.core!=original_positive.core,"same ownership packet distinct Core control")
    try:verify_binding(other.core,original_positive)
    except ScopeRejected:binding_refusal=True
    else:raise ValueError("source substitution accepted")
    # Core-changing noncanonical packet cannot satisfy the exact binding.
    from dataclasses import replace
    try:verify_binding(original_positive.core,replace(original_positive,packet=next(packet_controls(original_positive))[1]))
    except ScopeRejected:tampered_refusal=True
    else:raise ValueError("packet mutation accepted")
    # Repeat a real accepted checker with all-zero and dirty FF workspace to
    # ensure its private scratch initialization, not ambient state, controls it.
    add("positive-zero-workspace",original_positive.packet,0,1<<20,0)
    add("positive-dirty-workspace",original_positive.packet,0,1<<20,255)
    # 512 fixed length-three sequences, independent expected classification
    # from original complete Core. No unsupported nested or extra formal.
    for name,d in generated_sequences():
        raw=wire(d);bound=capture(raw);verify_binding(raw,bound)
        try:verify_program(raw);original="PASS"
        except HIAProgramRejected as exc:original=exc.code
        expected=0 if original=="PASS" else 1
        add(name,bound.packet,expected,vm=False)
        generated_rows.append({"id":name,"core_sha256":bound.core_sha256,"packet_sha256":bound.packet_sha256,
            "original_Core_status":original,"expected_checker_status":expected})
    require(len(generated_rows)==512,"complete finite sequence roster")
    image=emit_program_machine(prog,foreign_buffer_exports=(("f0",1<<20),))
    obj=out/"checker.o";write(obj,image.object_bytes)
    lib=out/"checker.so"
    build=compile_program_machine(image,program=prog,output=lib,kind="shared",linker="ld",timeout_seconds=60)
    artifact_sha=digest(lib.read_bytes())
    request=out/"native-request.json";json_write(request,{"schema":"hepta.audit.private-owned-checker-native-request.v1","artifact":str(lib),"sha256":artifact_sha,
        "backend":"Direct","cases":native_cases})
    owner=run_owned([sys.executable,"-I","-B",str(Path(__file__).with_name("native_child.py").resolve()),str(request)],cwd=out,
        env={"PATH":os.defpath,"PYTHONDONTWRITEBYTECODE":"1"},stdout_path=out/"native.stdout",stderr_path=out/"native.stderr",
        receipt_path=out/"native-owner.json",qualification_seconds=20,cleanup_seconds=3)
    require(owner["status"]=="OWNED_PROCESS_COMPLETED" and owner["returncode"]==0 and owner["cleanup"]["complete"] and owner["exit_observed_before_deadline"],"actual bounded Direct checker did not complete")
    native=json.loads((out/"native.stdout").read_bytes())
    require(native["status"]=="ALL_NATIVE_CHECKER_CASES_OBSERVED" and native["backend"]=="Direct" and native["artifact_sha256"]==artifact_sha
        and native["compiler_modules_loaded"]==[] and len(native["rows"])==len(native_cases),"actual native full case roster")
    require([{"id":r["id"],"status":r["native_full_rax"],"scratch_sha256":r["scratch_sha256"]} for r in native["rows"][:len(vm_rows)]]==vm_rows,
        "actual native full scratch/results diverged from original VM")
    returned_source,returned_core,returned_metadata=document(root)
    require(returned_source==source and returned_core.canonical_bytes==prog.canonical_bytes and returned_metadata==metadata,
        "original exact compiler source or retained checker changed")
    report={"status":"PRIVATE_DIRECT_OWNED_LOCAL_LOAN_CHECKER_FINITE_PASS","source":metadata,"partition_budgets":partition["budgets"],
        "original_core_cases":source_rows,"generated_sequence_oracle":generated_rows,"VM_cases":vm_rows,"actual_native_cases":native["rows"],"native_calls":len(native_cases),
        "native_object_sha256":digest(image.object_bytes),"native_artifact_sha256":artifact_sha,"native_owner_receipt_sha256":digest((out/"native-owner.json").read_bytes()),
        "block_source_binding_substitution_refused":binding_refusal,"packet_tamper_binding_refused":tampered_refusal,
        "actual_G3_compiler_calls":0,"actual_target_owned_emission":False,"target_owned_execution":False,"ordinary_profile_changed":False}
    json_write(out/"report.json",report);print(json.dumps({"status":report["status"],"source_sha256":metadata["source_sha256"],"native_calls":len(native_cases),"generated_sequence_count":len(generated_rows),"original_VM_count":len(vm_rows),
        "report_sha256":digest((out/"report.json").read_bytes()),"source_case_count":len(source_rows),"partition_modules":4,
        "native_object_sha256":report["native_object_sha256"],"native_artifact_sha256":artifact_sha},sort_keys=True))
if __name__=="__main__":main()
