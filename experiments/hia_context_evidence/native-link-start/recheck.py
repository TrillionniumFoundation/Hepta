"""Standard library replay of stored child transcripts, layouts, paths and solver inventories."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from struct import pack,unpack_from
import base64
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from inputs import CAP,PINS,INPUTS,PAIR,bundle,corpus,decode,digest,manual,read,require
from build_start import (CHECKOUT,CORE,HEAP,INPUT_SCRIPT,OBJECT,PAIR_CORE,PARTS,RUNNER,SHARED,SOURCE,
                         STEPS,TEXT as MACHINE_TEXT,unpack)
from audit_start import NATIVE,slot_order
from binding import ENTRY,FAIL,FIXED,PAGE,SYSCALL,TEXT,controls,layout
from review import QUERIES
from start_model import closed_path
from start_structure import inspect

CURRENT = (("typed_slot_inputs","unsat"),("declared_result","unsat"),("negative_wrong_first_slot","sat"))
TEMPLATE = (("free_immediates_and_distinct_initial_registers","sat"),("all_immediates_typed_delivery","unsat"),
            ("all_immediates_stack_control","unsat"),("all_immediates_core_to_exit","unsat"),
            ("negative_first_slot_from_process_register","sat"))


def child(args,status):
    receipt = dict(schema="hepta.hia.byte-observation.v1",complete=True,artifact_sha256=SHARED,
                   core_sha256=CORE,runner_sha256=RUNNER,function="start",abi_status=0,core_status=status,
                   arguments=[base64.b64encode(x).decode() for x in args])
    raw = (json.dumps(receipt,sort_keys=True,separators=(",",":"))+"\n").encode()
    return dict(status="returned",stdout_sha256=digest(raw),stderr_sha256=digest(b""),termination_confirmed=True,
                returncode=0,execution_started=True,leader_termination_confirmed=True,runner_sha256=RUNNER,
                runner_source_unchanged=True,artifact_sha256=SHARED,core_sha256=CORE,abi_status=0,core_status=status)


def publication(c,row):
    initial = c["arguments"][3]
    if c["status"]:
        return initial,{}
    extra = {k:row[k] for k in ("bound_hex","packet_hex","image_hex")}
    bound,packet,image = map(bytes.fromhex,extra.values())
    pair = (pack("<QQ",len(packet),len(image))+packet+image).ljust(16384,b"\xa5")
    content = pack("<Q",len(bound))+bound+pair
    out = content+initial[len(content):]
    require(unpack(c,out)==(bound,packet,image) and len(image)==PAGE and out!=initial,"complete publication")
    return out,extra


def check_entry(c,extra,owner,r,old,stats):
    bound,pkt,img = map(bytes.fromhex,extra.values())
    m,body = inspect(c,pkt,img)
    lo,hi = m["gap_begin"],m["gap_end"]
    require(m==r["meta"] and m["arity"]==0 and r["bound_sha256"]==digest(bound)
            and old["proof"]["joined_core_sha256"]==r["original_core_sha256"]!=r["bound_core_sha256"]
            and r["layout"]==layout(m,body,img) and r["refusals"]==controls(m,body,img)
            and len(r["refusals"])==15,"source, image or layout")
    require(owner["name"]==c["name"] and owner["bound_sha256"]==digest(bound)
            and owner["packet_sha256"]==digest(pkt) and owner["image_sha256"]==digest(img) and
            [owner["app_sha256"],owner["lib_sha256"]]==[k["sha256"] for k in m["objects"]]
            and all(0<x<=STEPS for x in [*owner["producer_steps"],owner["link_steps"]]),"owner outputs")
    g = r["gnu_link"]
    padding = bytes.fromhex(g["gnu_default_fill_hex"])
    require(len(padding)==hi-lo and g["zero_text_sha256"]==digest(body)
            and g["default_text_sha256"]==digest(body[:lo]+padding+body[hi:])
            and g["default_differing_offsets"]==[lo+i for i,x in enumerate(padding) if x],"GNU alignment")
    code,path,calls = closed_path(m,img,r["listing"])
    p = r["proof"]
    reached = {i for pc in path for i in range(pc,pc+code[pc][0])}
    expected = set(range(ENTRY,FAIL))|set(range(TEXT,TEXT+lo))|set(range(TEXT+hi,TEXT+len(body)))
    require(path==p["instruction_path_through_syscall"] and p["successor_on_syscall_return"]==FAIL
            and path[-1]==SYSCALL and len(path)==p["secondary_machine_steps"]+6 and reached==expected
            and code[FAIL]==(2,"ud2") and p["secondary_gap_nop_text_sha256"]==
            digest(body[:lo]+b"\x90"*(hi-lo)+body[hi:]),"primary control coverage, secondary unreachable NOPs")
    for key,wanted in (("checks",QUERIES+CURRENT),("template_checks",TEMPLATE)):
        checks = p[key]
        require(tuple((x["name"],x["result"]) for x in checks)==wanted
                and all(len(bytes.fromhex(x["query_sha256"]))==32 for x in checks),"solver inventory")
        stats.update(x["result"] for x in checks)
    values = c["values"]
    n = len(values)
    actual = [[pc+2,unpack_from("<Q",img,pc+2)[0]] for pc,(size,asm) in code.items()
              if TEXT<=pc<TEXT+m["cross_calls"][0]["offset"]-1 and size==10 and img[pc:pc+2]==b"\x48\xb8"]
    require(p["declared"]==[x[1] for x in actual]==values and actual==p["literal_fields"]
            and p["provider_reads"]==slot_order(c["module"],values),"declared immediates or provider inputs")
    depth = p["aligned_stack_bytes"]
    require(depth+15==p["worst_stack_bytes_including_rounding"]<=16384 and depth%16==0
            and len(p["initial_stack_reads_at_offsets"])==2 and len(p["slot_offsets"])==len(calls)-2
            and all(len(offsets)==n and offsets==[offsets[0]+16*j for j in range(n)]
                    and all(-depth<=x<=-8 and x%8==0 for x in offsets) for offsets in p["slot_offsets"]),
            "stack lanes")
    full = manual(c["module"],values)%(1<<64)
    projection = dict(raw_rdi=full,low32=full%(1<<32),exit_code=full%256,wait_word=(full%256)<<8)
    require(p["projection"]==projection,"arithmetic handoff")
    stats.update(images=1,total_bytes=PAGE,reachable_bytes=len(reached),zero_alignment_bytes=hi-lo,
                 gnu_default_differing_bytes=len(g["default_differing_offsets"]),layout_controls=15,
                 cross_calls=len(calls)-2,typed_u64_deliveries=n*(len(calls)-2),literal_fields=n,
                 core_vm_results=2,static_instructions=len(code))
    return dict(name=c["name"],module=c["module"],declared=values,projection=projection,
                provider_reads=p["provider_reads"],aligned_stack_bytes=depth,image_sha256=digest(img),
                entry_arity=0)


def review():
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    read(HERE/"inputs.py",INPUT_SCRIPT)
    read(HERE/"start.hepta",SOURCE)
    keys = ("controlled.json","vm.json","proof.json","owners.json","guard.json")
    raw = {k:read(HERE/k) for k in keys}
    native,vm,proof,owners,guard = map(decode,raw.values())
    require(guard["schema"]=="hia.external.link-start.guard.v1" and guard["core_sha256"]==CORE
            and guard["stop_before"]=="match_header.check" and guard["whole_controller_proved"] is False
            and guard["checker_sha256"]==digest(read(HERE/"guard.py"))
            and guard["solver"]==proof["solver"] and len(guard["accesses"])==26
            and guard["visits"].count(["signature","loop"])==6
            and [q["result"] for q in guard["queries"]]==["unsat"]*6+["sat"]*9,"guard evidence")
    require(digest(raw["controlled.json"])==NATIVE==proof["controlled_sha256"]==owners["controlled_sha256"]
            and all(r["generated_target_invoked"] is False and r["checkout"]==CHECKOUT for r in (native,vm,proof,owners,guard)),
            "scope and identity")
    profile = {k:v for k,v in native.items() if k not in ("records","controlled_child","native")}
    require(profile=={k:v for k,v in vm.items() if k not in ("records","controlled_child","native")}
            and profile["schema"]=="hia.external.link-start.v1" and profile["core_sha256"]==CORE
            and profile["source_sha256"]==SOURCE and profile["pair_core_sha256"]==PAIR_CORE
            and profile["source_functions"]==15 and profile["unchanged_functions"]==98
            and profile["foreign_export"]=="start" and profile["vm_steps"]==STEPS and profile["vm_heap"]==HEAP
            and profile["previous_entry_files"]==PINS and profile["scripts"]=={
                k:digest(read(HERE/k)) for k in ("inputs.py","build_start.py")}
            and all(profile[k] is False for k in ("default_enabled","argv_supported","controller_proved"))
            and native["controlled_child"] is True and vm["controlled_child"] is False and vm["native"] is None
            and native["native"]==dict(artifact_sha256=SHARED,object_sha256=OBJECT,text_sha256=MACHINE_TEXT,
                runner_sha256=RUNNER,memory_bytes=256<<20,timeout_ms=5000),"controller identity")
    require(proof["schema"]=="hia.external.link-start.proof.v1" and proof["solver"]["version"]=="4.15.4"
            and proof["scripts"]=={k:digest(read(HERE/k)) for k in ("start_model.py","start_structure.py","audit_start.py")}
            and all(proof[k] is False for k in ("loaded_target","hardware_exit_observed","loader_or_kernel_proved",
                     "production_authority","controller_universally_proved","argv_supported"))
            and owners["schema"]=="hia.external.link-start.owners.v1" and owners["start_core_sha256"]==CORE
            and [owners["producer_sha256"],owners["linker_sha256"]]==[v[1] for v in PARTS.values()]
            and owners["checker_sha256"]==digest(read(HERE/"owners.py")),"proof or owner evidence")
    source = {r["name"]:r for r in decode(read(PAIR/"audit.json",FIXED["audit.json"]))["records"]}
    models,producers = iter(proof["records"]),iter(owners["records"])
    results,images = [],{}
    status,stats,chain = Counter(),Counter(),sha256()
    steps,peak = 0,0
    for c,a,b in zip(corpus(),native["records"],vm["records"],strict=True):
        code = c["status"]
        status[str(code)] += 1
        output,extra = publication(c,a)
        s,r = b["vm_steps"],b["resources"]
        row = dict(name=c["name"],module=c["module"],declaration=c["values"],core_status=code,
                   input_sha256=list(map(digest,c["arguments"])),output_sha256=digest(output),vm_steps=s,resources=r)
        receipt = child([*c["arguments"][:3],output],code)
        require(bundle(b)==bundle(row) and bundle(a)==bundle(dict(**row,**extra,controlled_child=receipt)),
                "VM and child transcript")
        chain.update(bytes.fromhex(receipt["stdout_sha256"]))
        require(type(s) is int and 0<s<=STEPS and 0<=r["peak_bytes"]<=HEAP and
                not any(r[k] for k in ("live_bytes","live_owners","live_chains","live_local_loans","live_chain_nodes"))
                and r["allocations"]==r["frees"]==r["owners_created"]==r["owners_dropped"]
                and r["loans_started"]==r["loans_ended"],"VM ownership")
        steps,peak = max(steps,s),max(peak,r["peak_bytes"])
        if not code:
            images[c["name"]] = bytes.fromhex(extra["image_hex"])
            results.append(check_entry(c,extra,next(producers),next(models),source[c["module"]],stats))
    require(all(next(it,None) is None for it in (models,producers)) and list(images)==list(INPUTS)
            and dict(status)=={"0":6,"10":4,"11":7,"12":4,"3":1,"7":2,"8":1},"outcome counts")
    changed = [i for i,(x,y) in enumerate(zip(images["weighted"],images["weighted_alt"],strict=True)) if x!=y]
    require(changed==[314] and [images[k][314] for k in ("weighted","weighted_alt")]==[13,14]
            and [r["projection"]["exit_code"] for r in results if r["module"]=="weighted"]==[76,77],
            "single literal differential")
    # Recompute the extra VM-only example's page digest without constructing an executable.
    example = read(HERE/"example.json")
    data = decode(example)
    raw["example.json"] = example
    witness = sha256()
    cursor = 0
    fields = [[280,11],[297,12],[314,13]]
    for pos,value in fields:
        witness.update(images["weighted"][cursor:pos])
        witness.update(pack("<Q",value))
        cursor = pos+8
    witness.update(images["weighted"][cursor:])
    require(data["schema"]=="hia.external.link-start.inspect.v1" and data["module"]=="weighted"
            and data["declared"]==[11,12,13] and data["provider_reads"]==[[11,12,13]]
            and data["image_sha256"]==witness.hexdigest() and data["literal_fields"]==fields
            and data["decision"]=="MATCHES_PROJECTED_EXIT" and data["expected"]==145
            and data["projection"]==dict(raw_rdi=145,low32=145,exit_code=145,wait_word=145<<8)
            and data["controller_sha256"]==CORE and data["entry_arity"]==0
            and all(data[k] is False for k in ("generated_target_invoked","native_invoked",
                    "argv_supported","execution_authorized")),"extra inspection example")
    require(stats["sat"]==54 and stats["unsat"]==84 and stats["cross_calls"]==7,"expected model counts")
    return dict(schema="hia.external.link-start.review.v1",records=results,summary=dict(stats),
                guard_results=dict(Counter(q["result"] for q in guard["queries"])),
                core_status_counts=dict(status),unchanged_on_refusal=sum(status.values())-len(results),
                child_digests_reconstructed=sum(status.values()),stdout_digest_chain_sha256=chain.hexdigest(),
                example_sha256=witness.hexdigest(),example_driver_sha256=digest(read(HERE/"bind.py")),
                weighted_differing_image_offsets=changed,peak_vm_bytes=peak,max_vm_steps=steps,
                reports={k:digest(v) for k,v in raw.items()},checker_sha256=digest(read(Path(__file__))),
                reran_smt=False,authenticated_receipt=False,execution_authorized=False,argv_supported=False)


if __name__=="__main__":
    sys.stdout.buffer.write(bundle(review()))
