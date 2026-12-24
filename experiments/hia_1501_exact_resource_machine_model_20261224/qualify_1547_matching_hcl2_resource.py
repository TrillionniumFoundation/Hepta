"""Finite replay of the exact source-owned scalar resource after matching cold/HCL2.

No authority changes; the original cold and two-packet HCL2 matching gates
stay DENY_ALL. This is an independent exact artifact diagnostic, not an
installed/public resource provider, native runtime selection or general proof.
"""
from pathlib import Path
from hashlib import sha256
import argparse
import ctypes
import json
import os
import struct
import subprocess
import sys

RESOURCE = "docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json"
SOURCE = "experiments/hia_selected_plan_native_resource_20261224/selected_plan_native_resource_segmented.hepta"
LAB = "experiments/hia_hcl2_explicit_v9_20261224/linker-derivation.json"
PIN_MODEL = "deef199248c8d7d3bcbca570f48c0e8e41082dc228f56f25952181e2ede17125"
PIN_DECODER = "7802dd09d9523c542f3cfcebd2b6ad66331330205ea00899755adabe9a7d5d1e"
SOURCE_SHA = "c66b6bb83bdfe6dea50c5e7499e0f7eb437aa56a84b80367ac0e070f6e721143"
DESCRIPTOR_SHA = "985e18331e9cbf836fdda4872fc88c7f1dca25077be874b1b85d51509b16e4c8"
LOWERED_SHA = "57cf10a50fa472a4b48482bfe0027fc1e3ab3f3b39ca037cf5d3849574f1a4cb"
PACKET_SHA = "7c423e5339e38cda20bd3fd100498ead99d61a0947759ce9f89b647f6d910983"
CANONICAL_V9 = "ab00d849249d699d86d9b0810a7d98f4f3115524d1b6d2e369356d165fc185b8"
PINS = {
    "producer": "55ab7629af9594c68327140bed520d81c7abbd6936ecb51472a22efa346bb0ed",
    "linker": "ba81e0ff6589da13e06014f75e2e3c357a7c5d5dc402ffb6f8f4d0f4b2064d59",
}
MODULE = "selected_plan_native_resource_v1"
EXPORTS = ("source_plan_byte_length", "source_plan_word_count", "source_plan_word")
HERE = Path(__file__).resolve().parent

def sha(raw):
    return sha256(raw).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def model_pins():
    require(sha((HERE/"check_exact_hcl2_resource_slots.py").read_bytes()) == PIN_MODEL
            and sha((HERE/"check_exact_resource_machine.py").read_bytes()) == PIN_DECODER,
            "exact independently supplied model source pins")

def owner_complete(owner):
    return (owner.get("status") == "OWNED_PROCESS_COMPLETED"
            and owner.get("returncode") == 0 and owner.get("qualification_seconds") == 180
            and owner.get("cleanup_seconds") == 3 and owner.get("timed_out") is False
            and owner.get("exit_observed_before_deadline") is True
            and owner.get("cleanup", {}).get("complete") is True
            and owner["cleanup"].get("observed_echild") is True)

def write(p, data):
    with p.open("xb") as out:
        out.write(data)

def jwrite(p, data):
    write(p,(json.dumps(data,indent=2,sort_keys=True)+"\n").encode())

def capture_post(a):
    from tools.qualify_hia_hcl2_experimental import capture
    sel=capture(a.compiler,a.cold)
    compiler_raw,cold_raw,sources,owners,_,nested_raw,_=sel
    require(sources[SOURCE]==SOURCE_SHA and sources[RESOURCE]==DESCRIPTOR_SHA,
            "exact resource and descriptor inside admitted current source domain")
    qpath=a.postgate/"qualification.json";qraw=qpath.read_bytes();q=json.loads(qraw)
    cpath=a.postgate/"candidate"/"report.json";craw=cpath.read_bytes();c=json.loads(craw)
    o_raw=(a.postgate/"process-owner.json").read_bytes();o=json.loads(o_raw)
    require(q["status"]=="NATIVE_FINITE_HCL2_POST_COLD_PASS" and q["authority"]=="DENY_ALL"
            and q["matching_source_manifest"]==sources and q["native_calls"]==24
            and q["candidate_report_sha256"]==sha(craw) and owner_complete(q["process_owner"])
            and owner_complete(o) and q["process_owner"]["receipt_sha256"]==sha(o_raw)
            and c["status"]=="NATIVE_FINITE_HCL2_CHILD_PASS" and c["authority"]=="DENY_ALL"
            and c["source_manifest"]==sources and c["compiler_sha256"]==sha(compiler_raw)
            and c["cold_report_sha256"]==sha(cold_raw) and c["nested_report_sha256"]==sha(nested_raw)
            and c["native_calls"]==24 and c["native_refusals"]==14
            and not any(c[k] for k in ("host_codegen_used","production_activated","compiler_limits_changed")),
            "exact complete current HCL2 postgate and process owner")
    images={}
    for role,pin in PINS.items():
        ep=a.postgate/"candidate"/("hcl2-"+role+".image.bin")
        rr=c["native_compile_receipts"][role]
        raw=ep.read_bytes()
        receipt=json.loads((ep.parent/("hcl2-"+role+".receipt.json")).read_bytes())
        captured=(ep.parent/("hcl2-"+role+".output.bin")).read_bytes()
        require(rr==receipt and Path(rr["produced_image"]).resolve()==ep.resolve()
                and rr["status"]=="returned" and rr["abi_status"]==0
                and rr["forbidden_compiler_modules_loaded"]==[] and rr["source_unchanged"] is True
                and rr["artifact_sha256"]==sha(compiler_raw) and rr["input_sha256"]==sha(owners[role])
                and (ep.parent/("hcl2-"+role+".input.bin")).read_bytes()==owners[role]
                and rr["produced_sha256"]==sha(raw)==pin and rr["produced_bytes"]==len(raw)
                and captured[:len(raw)]==raw and rr["output_sha256"]==sha(captured),
                "postgate exact B3-built "+role+" image and receipt")
        images[role]=raw
    return sel,images,(sha(qraw),sha(craw),sha(o_raw))

def child(a):
    from tools.qualify_hia_hcl2_experimental import cold_target,preserved
    from tools.qualify_hia_selfhost import compile_stage
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_core_loan_module_object_native import module_packet,typed_symbol
    from experiments.hia_hcl2_finite_self_emission_20261224.self_emit import (
        invoke,link_packet,payload_descriptor,native_target,LIMIT,LINK_LIMIT,LINK_WORK,INVALID)
    sys.path.insert(0,str(HERE))
    import check_exact_hcl2_resource_slots as model
    import check_exact_resource_machine as decoder
    model_pins()
    sel,images,post_pins=capture_post(a)
    _,_,sources,_,_,_,_=sel
    original=(a.root/SOURCE).read_bytes()
    descriptor=(a.root/RESOURCE).read_bytes()
    deriv=(a.root/LAB).read_bytes()
    require(sha(original)==SOURCE_SHA and sha(descriptor)==DESCRIPTOR_SHA and len(descriptor)==8559
            and sha(deriv)==sources[LAB],"exact current resource inputs")
    der=json.loads(deriv)
    out=a.output/"candidate";out.mkdir(mode=0o700)
    write(out/"descriptor.json",descriptor)
    ordinary,compilation=compile_stage(out,"original-v8",a.compiler,original,output_extension=".o")
    require(sha(ordinary.read_bytes())==decoder.PIN and compilation["produced_bytes"]==79200,
            "fresh ordinary B3 exact native ELF bytes required")
    old=("hia-asm.v1 hepta.hia.program.v8 "+MODULE+"\n").encode()
    new=("hia-asm.v1 hepta.hia.program.v9 "+MODULE+"\n").encode()
    declaration=("exports("+",".join(EXPORTS)+")\n").encode()
    require(original.startswith(old+declaration),"exact original source header and export declaration")
    body=original[len(old+declaration):]
    v9=new+declaration+body
    lower=new+body
    require(sha(lower)==LOWERED_SHA and assemble_program(v9).sha256==CANONICAL_V9
            and new+declaration+lower[len(new):]==v9,"version-only canonical v9 input, metadata relocation only")
    write(out/"resource-v9.hepta",lower)
    exports=tuple((n,n) for n in EXPORTS)
    def packet(s):
        oldwire=module_packet(MODULE,s,(),exports)
        return b"HIACOLN2"+struct.pack("<Q",2)+oldwire[16:]
    wire=packet(lower)
    require(len(wire)==171013 and sha(wire)==PACKET_SHA,"exact prior HCL2 typed packet bytes")
    write(out/"resource.packet",wire)
    observations={};links={};payloads={}
    with cold_target(images["producer"],PINS["producer"]) as p0, cold_target(images["linker"],PINS["linker"]) as l0:
        for label,source in (("unmodified-v8",original),("version-only-v9",v9)):
            observation,refused=invoke(p0,packet(source),LIMIT,LIMIT,c_abi=True)
            observations[label]=observation
            require(refused is None and observation["status"]==INVALID
                    and observation["output_unchanged"] is True
                    and observation["scratch_word40"]==45,"exact unsupported source exports line must be refused")
        row,obj=invoke(p0,wire,LIMIT,LIMIT,c_abi=True);observations["resource-emit"]=row
        require(obj is not None and sha(obj)==model.HCL2 and len(obj)==79320,
                "actual current HCL2 resource object exact prior independently modeled pin")
        write(out/"hcl2-resource.o",obj)
        text,symbols=model.hcl2_inventory(obj)
        require(sha(text)==model.HCL2_TEXT,"actual resource typed text pin")
        for name in EXPORTS:
            params=(1,) if name==EXPORTS[-1] else ()
            entry=typed_symbol(MODULE,name,list(params),1,0).replace(b".hia_core_loan_v1.",b".hia_core_loan_v2.",1)
            p=link_packet([obj],entry,der)
            row,payload=invoke(l0,p,LINK_LIMIT,LINK_WORK,c_abi=True)
            observations[name]=row
            require(payload is not None and len(payload)==82176 and sha(payload)==model.LINKS[name],
                    "fresh actual typed resource payload exact prior independently modeled pin")
            desc=payload_descriptor(payload,der,params,1,0)
            require(desc["entry"]==256+symbols[name][0] and payload[256:256+len(text)]==text,
                    "actual complete linked RX text and exact typed selected entry")
            write(out/(name+".payload"),payload)
            links[name]={"payload_sha256":sha(payload),"payload_bytes":len(payload),"descriptor":desc}
            payloads[name]=(payload,desc)
    guard_a=0xdeadbeef2aff0011;guard_b=0x1100ffa25beefdea;initial=0xaaaaaaaa55555555
    require(all(0 <= v < 1<<64 for v in (guard_a,guard_b,initial)), "host qword canary is exactly representable")
    def call(fn,n):
        args=(ctypes.c_uint64*3)(guard_a,n,guard_b)
        result=(ctypes.c_uint64*3)(guard_a,initial,guard_b)
        before=list(args)
        status=fn(ctypes.addressof(args)+8,ctypes.addressof(result)+8)
        require(status==0 and list(args)==before and result[0]==guard_a and result[2]==guard_b,
                "actual full slot status/input/output canaries")
        return int(result[1])
    words=[int.from_bytes(descriptor[i:i+8].ljust(8,b"\0"),"little") for i in range(0,len(descriptor),8)]
    actual=[];invalid=(1070,1071,1<<32,1<<63,(1<<64)-1)
    with native_target(*payloads[EXPORTS[0]]) as f:
        require(call(f,0)==len(descriptor),"actual byte length")
    with native_target(*payloads[EXPORTS[1]]) as f:
        require(call(f,0)==len(words)==1070,"actual word count")
    with native_target(*payloads[EXPORTS[2]]) as f:
        actual=[call(f,i) for i in range(len(words))]
        require(actual==words and all(call(f,i)==0 for i in invalid),"actual all words and five invalid full u64 indices")
    recovered=b"".join(v.to_bytes(8,"little") for v in actual)[:len(descriptor)]
    require(recovered==descriptor,"exact recovered resource bytes")
    write(out/"actual-descriptor.json",recovered)
    # Independent restricted model from #1532, exact source and pin checks unchanged.
    model_pins()
    # The pinned checker imports its adjacent pinned independent decoder.
    # An explicit isolated path is necessary; no ambient import path is used.
    model_entry='import runpy,sys; from pathlib import Path; p=Path(sys.argv.pop(1));sys.path.insert(0,str(p.parent));sys.argv[0]=str(p);runpy.run_path(str(p),run_name="__main__")'
    result=subprocess.run([sys.executable,"-I","-S","-B","-c",model_entry,
        str(HERE/"check_exact_hcl2_resource_slots.py"),str(out),str(out/"descriptor.json"),
        str(out/"model.json")],capture_output=True,timeout=60)
    write(out/"model.stdout",result.stdout);write(out/"model.stderr",result.stderr)
    require(result.returncode==0,"independent exact model execution failed")
    mr=json.loads((out/"model.json").read_bytes())
    require(mr["actual_object_sha256"]==model.HCL2 and mr["all_mutations_rejected"] is True
            and mr["result"]["all_u64_slot_results_exact"] is True,"exact independent restricted model PASS")
    preserved(sel,a.compiler,a.cold)
    s2,images2,post2=capture_post(a)
    require(s2[2]==sources and images2==images and post2==post_pins
            and (a.root/SOURCE).read_bytes()==original and (a.root/RESOURCE).read_bytes()==descriptor,
            "current cold and postgate custody unchanged after replay")
    jwrite(out/"report.json",{
        "schema":"hepta.audit.exact-matching-cold-hcl2-scalar-resource.v1","authority":"DENY_ALL",
        "status":"ACTUAL_SCALAR_RESOURCE_AND_RESTRICTED_MODEL_PASS","cold_report_sha256":sha(sel[1]),
        "postgate_sha256":post_pins[0],"postgate_candidate_sha256":post_pins[1],
        "postgate_owner_sha256":post_pins[2],"source_count":len(sources),"compiler_sha256":sha(sel[0]),
        "resource_source_sha256":sha(original),"descriptor_bytes":len(descriptor),"descriptor_sha256":sha(descriptor),
        "lowered_sha256":sha(lower),"packet_sha256":sha(wire),"ordinary_object_sha256":sha(ordinary.read_bytes()),
        "native_hcl2_object_sha256":sha(obj),"linked_payloads":links,"native_observations":observations,
        "actual_scalar_calls":len(words)+len(invalid)+2,"actual_reconstructed_descriptor_sha256":sha(recovered),
        "actual_invalid_indices":[str(i) for i in invalid],"full_slot_canaries_and_rx_pre_post":True,
        "model_source_sha256":PIN_MODEL,"decoder_source_sha256":PIN_DECODER,"model_report_sha256":sha((out/"model.json").read_bytes()),
        "production_activated":False,"installed_route":False,"default_route_changed":False,"host_codegen":False,
        "scope":"finite exact source-owned scalar resource diagnostic under current matching cold and two-packet postgate; no authority extension or general HCL2 proof"
    })

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","cold","postgate","output"):
        p.add_argument("--"+k,type=Path,required=True)
    p.add_argument("--child",action="store_true")
    a=p.parse_args()
    for k in ("root","compiler","cold","postgate","output"):
        setattr(a,k,getattr(a,k).resolve())
    sys.path.insert(0,str(a.root))
    if a.child:
        child(a);return
    from tools.hia_selfhost_process_owner import run_owned
    capture_post(a);model_pins()
    a.output.mkdir(mode=0o700)
    tmp=a.output/"tmp";tmp.mkdir(mode=0o700)
    cmd=[sys.executable,"-I","-S","-B",str(Path(__file__).resolve()),"--child"]
    for k in ("root","compiler","cold","postgate","output"):
        cmd.extend(["--"+k,str(getattr(a,k))])
    env={"PATH":"/usr/bin:/bin","HOME":str(tmp),"TMPDIR":str(tmp),"LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
    owner=run_owned(cmd,cwd=a.output,env=env,stdout_path=a.output/"stdout.log",
        stderr_path=a.output/"stderr.log",receipt_path=a.output/"process-owner.json",
        qualification_seconds=180,cleanup_seconds=3)
    require(owner_complete(owner),"isolated exact diagnostic owner did not complete")
    s,_,pins=capture_post(a)
    r=(a.output/"candidate"/"report.json").read_bytes();report=json.loads(r)
    require(report["status"]=="ACTUAL_SCALAR_RESOURCE_AND_RESTRICTED_MODEL_PASS"
            and report["authority"]=="DENY_ALL" and report["cold_report_sha256"]==sha(s[1])
            and report["postgate_sha256"]==pins[0],"child result exact matching conditions")
    jwrite(a.output/"qualification.json",{"schema":report["schema"]+".qualification","status":report["status"],
        "authority":"DENY_ALL","report_sha256":sha(r),"owner":owner,"native_resource_route":False})
if __name__=="__main__":
    main()
