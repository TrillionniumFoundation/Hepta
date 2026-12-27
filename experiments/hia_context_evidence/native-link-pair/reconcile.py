"""Standard-library-only reconstruction of the typed pair test receipts."""
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import CAP,PINS,bundle,capture,digest,read,require,tests,unique
from run import CASES,CHECKOUT,CORE,HEAP,OBJECT,PARTS,RUNNER,SHARED,SOURCE,STEPS,TEXT
from structure import resolve


def decode(raw):
    data = json.loads(raw,object_pairs_hook=unique)
    require(bundle(data)==raw,"canonical report")
    return data


def check(native,vm,audit,standalone):
    cases = tests(capture())
    status = {str(k):n for k,n in Counter(c["status"] for c in cases).items()}
    require(status=={"0":6,"1":3,"2":1,"3":2,"4":1,"5":2,"6":1,"7":4,"8":1},"status inventory")
    read(HERE/"pair.hepta",SOURCE)
    read(HERE/"cases.py",CASES)
    for r in (native,vm):
        require(r["checkout"]==CHECKOUT and r["schema"]=="hia.external.typed-pair.v1" and r["inputs"]==PINS
                and r["status_counts"]==status and r["scripts"]=={"cases.py":CASES,"run.py":digest(read(HERE/"run.py"))}
                and all(r[k] is False for k in ("whole_loop_smt_proved","generated_target_invoked","release_qualified",
                    "runtime_authority","default_enabled")),"scope")
    ctrl = native["controller"]
    require(ctrl==vm["controller"] and ctrl["core_sha256"]==CORE and ctrl["source_sha256"]==SOURCE
            and (ctrl["functions"],ctrl["inherited_bodies"],ctrl["controller_functions"])==(98,85,13),
            "controller identities")
    for filename,(src,core,prefix) in PARTS.items():
        item = ctrl["owners"][filename]
        require((item["source_sha256"],item["original_core_sha256"],item["prefix"])==(src,core,prefix)
                and item["unchanged_bodies"]==(18 if prefix else 67),"original owner")
    require(vm["controlled_official_child"] is False and vm["vm"]==dict(max_steps=STEPS,max_heap_bytes=HEAP)
            and native["controlled_official_child"] is True and native["native"]==dict(runner_sha256=RUNNER,
            artifact_sha256=SHARED,machine_text_sha256=TEXT,object_sha256=OBJECT,timeout_ms=5000,
            memory_bytes=256<<20,linker_sha256=audit["toolchain"]["ld"]),"VM and official child")
    require(audit["scripts"]=={k:digest(read(HERE/k)) for k in ("structure.py","audit.py")}
            and audit["production_artifact_profile"] is False and audit["models_start_at_sysv_wrapper"] is True
            and standalone["checker_sha256"]==digest(read(HERE/"replay.py"))
            and audit["checkout"]==standalone["checkout"]==CHECKOUT
            and audit["generated_target_invoked"] is standalone["generated_target_invoked"] is False,"static readers")
    verified,stages = iter(audit["records"]),iter(standalone["records"])
    negatives = iter(standalone["rejected_pairs_with_two_valid_objects"])
    chain = sha256()
    results = []
    max_steps,peak = 0,0
    for c,a,b in zip(cases,native["records"],vm["records"],strict=True):
        left,right,initial = c["arguments"]
        code,name = c["status"],c["name"]
        output = initial
        extra = {}
        if code==0:
            packet,image = bytes.fromhex(a["packet_hex"]),bytes.fromhex(a["image_hex"])
            frame = pack("<QQ",len(packet),len(image))+packet+image
            require(len(frame)<=CAP,"publication extent")
            output = frame+initial[len(frame):]
            extra = dict(packet_hex=packet.hex(),image_hex=image.hex())
            parsed,_ = resolve(name,packet,image)
            proof,owners = next(verified),next(stages)
            require({k:proof[k] for k in parsed}==parsed and proof["gnu"]["text_sha256"]==parsed["text_sha256"]
                    and owners["name"]==name and owners["packet_sha256"]==digest(packet)
                    and owners["image_sha256"]==digest(image) and owners["app_imports"]==owners["lib_definitions"]
                    and not owners["lib_imports"] and
                    [owners["app_sha256"],owners["lib_sha256"]]==[x["sha256"] for x in parsed["objects"]],
                    "actual objects and images")
            model = proof["proof"]
            require([x["result"] for x in model["checks"]]==["sat"]+["unsat"]*5+["sat"]
                    and model["vm_cases"]==(1 if name=="launch" else 64),"entry model")
            results.append(proof)
        elif code>=5:
            reason = next(negatives)
            require(reason["name"]==name and reason["app_definitions"] and reason["lib_definitions"],
                    "two individually valid modules")
            if name=="duplicate_exact_definition":
                require(reason["app_sha256"]==reason["lib_sha256"],"duplicate")
            if name=="cycle":
                require(reason["app_definitions"]==reason["lib_imports"]
                        and reason["lib_definitions"]==reason["app_imports"],"cycle")
        row = dict(name=name,core_status=code,input_lengths=list(map(len,c["arguments"])),
                   inputs_sha256=list(map(digest,c["arguments"])),output_unchanged=bool(code),output_sha256=digest(output))
        require((output==initial)==bool(code),"publication")
        message = dict(schema="hepta.hia.byte-observation.v1",complete=True,artifact_sha256=SHARED,
                       core_sha256=CORE,runner_sha256=RUNNER,function="pair",abi_status=0,core_status=code,
                       arguments=[base64.b64encode(x).decode() for x in (left,right,output)])
        raw = (json.dumps(message,sort_keys=True,separators=(",",":"))+"\n").encode()
        child = dict(status="returned",stdout_sha256=digest(raw),stderr_sha256=digest(b""),termination_confirmed=True,
            returncode=0,execution_started=True,leader_termination_confirmed=True,runner_sha256=RUNNER,
            runner_source_unchanged=True,artifact_sha256=SHARED,core_sha256=CORE,abi_status=0,core_status=code)
        require(bundle(a)==bundle(dict(**row,**extra,controlled_child=child)),"native child transcript")
        chain.update(bytes.fromhex(digest(raw)))
        s,r = b["vm_steps"],b["vm_resources"]
        require(bundle(b)==bundle(dict(**row,vm_steps=s,vm_resources=r)) and type(s) is int and 0<s<=STEPS
                and not any(r[k] for k in ("live_bytes","live_owners","live_chains","live_local_loans"))
                and r["allocations"]==r["frees"]==r["owners_created"]==r["owners_dropped"]
                and r["loans_started"]==r["loans_ended"] and 0<=r["peak_bytes"]<=HEAP,"VM and ownership")
        max_steps,peak = max(max_steps,s),max(peak,r["peak_bytes"])
    require(all(next(i,None) is None for i in (verified,stages,negatives)),"extra outcomes")
    require(audit["controlled_sha256"]==standalone["controlled_sha256"]==digest(bundle(native)),"report binding")
    pad = standalone["padding_control"]
    require(pad["differing_offsets"]==[303] and pad["hia_fill"]==0 and pad["default_gnu_fill"]==144
            and pad["text_sha256"]==pad["gnu_zero_text_sha256"]!=pad["gnu_default_text_sha256"]
            and not pad["entry_model"] and not pad["controlled_native"],"unaligned padding observation")
    return dict(schema="hia.external.typed-pair.reconciled.v1",cases=len(cases),status_counts=status,
            controller_sha256=CORE,successes=len(results),unchanged_on_rejection=len(cases)-len(results),
            standalone_complete_images=len(results),individually_valid_rejected_pairs=8,entry_models=len(results),
            body_bytes=sum(r["text_bytes"] for r in results),instructions=sum(r["proof"]["instructions"] for r in results),
            cross_module_calls=sum(len(r["cross_calls"]) for r in results),
            max_stack_depth_bytes=max(-r["proof"]["minimum_stack_offset"] for r in results),
            entry_vm_cases=sum(r["proof"]["vm_cases"] for r in results),vm_peak_steps=max_steps,vm_peak_bytes=peak,
            child_digests_reconstructed=len(cases),stdout_digest_chain_sha256=chain.hexdigest(),
            checker_sha256=digest(read(Path(__file__))),reexecuted=False,authenticated_receipt=False)


if __name__=="__main__":
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    files = {key:read(HERE/key) for key in ("controlled.json","vm.json","audit.json","owners.json")}
    result = check(*(decode(raw) for raw in files.values()))
    result["reports"] = {k:digest(v) for k,v in files.items()}
    sys.stdout.buffer.write(bundle(result))
