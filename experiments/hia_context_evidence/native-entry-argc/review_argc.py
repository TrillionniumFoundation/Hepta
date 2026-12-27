"""Offline reconciliation and optional argc projection. Never invoke a target."""
from argparse import ArgumentParser,ArgumentTypeError
from collections import Counter
from pathlib import Path
import re
from struct import pack
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import (CAP,CHECKOUT,COMPOSED,CORE,END,ENTRY,HEAP,HERE,PAGE,PREVIOUS,PREV_CORE,
                      REJECT,SOURCE,STEPS,SYSCALL,TARGETS,TEXT,TRAP,bundle,corpus,decode,digest,
                      layout,manual,negatives,read,require,subjects)
from model import closed_path

PINS = {"vm.json":"23f747f2da31d2f75213897b01f2a105e673ea46c6a8ecdf0ad983852fc45ba3",
        "proof.json":"e50e1baf2b2673def24e6b5e635d9062f72c176be63e7f4e25320a6b152d96de",
        "writes.json":"cb1a6222aebe7452bc13ae85f702192d3f6e01bd80f2ffafed032341f5107641"}
SAT = ("ordinary_entry","exact_inclusive_max","max_plus_one_refused","unsigned_max_refused",
       "deepest_word","kernel_may_return","negative_initial_register","negative_signed_check",
       "negative_wrong_exit","negative_stack_one_byte_short")
UNSAT = ("stack_word_range","total_unsigned_partition","six_defined_sysv_registers","wrapper_setup",
         "stack_below_argc","nested_abi","wrapper_application_and_provider_slots","machine_fault",
         "core_machine_formula","normal_exit","oversized_bypasses_code","combined_exit","no_normal_return_terminal")


def project(c,count):
    require(type(count) is int and 0<=count<1<<64,"argc must be a u64")
    accepted = count<=c["limit"]
    full = manual(c["module"],[count,*c["constants"]])%(1<<64) if accepted else 125
    return dict(argc=count,application_call=accepted,raw_rdi=full,exit_code=full%256)


def verify_model(c,subject,img,r,stats):
    meta,body,_,previous,_ = subject
    p = r["proof"]
    require(r["metadata"]==layout(c,subject,img) and previous["joined_core_sha256"]==p["joined_core_sha256"]
            and previous["machine_steps"]==p["body_steps"],"identity")
    code,path,calls = closed_path(meta,img,r["listing"],True)
    _,deny,refused_calls = closed_path(meta,img,r["listing"],False)
    require(not refused_calls and path==p["accepted_path"] and deny==p["rejected_path"]
            and len(path)==p["body_steps"]+14 and p["input_word_reads"]==[[234,0,8]]
            and deny[-1]==path[-1]==SYSCALL and REJECT in deny and REJECT not in path,"paths")
    covered = {i for pc in path+deny for i in range(pc,pc+code[pc][0])}
    require(covered==((set(range(ENTRY,END))|set(range(TEXT,TEXT+len(body))))-{TRAP,TRAP+1}),
            "full instruction coverage")
    require(code[TRAP]==(2,"ud2") and r["refusals"]==negatives(c,subject,img) and len(r["refusals"])==19,
            "unexpected return and layouts")
    n,depth = meta["arity"],8-previous["minimum_stack_offset"]
    require(depth==p["aligned_stack_bytes"] and depth+15==p["stack_bytes_with_alignment"]<=16384
            and len(p["lane_offsets"])==len(calls)-1 and all(len(row)==n and
            row==[row[0]+16*i for i in range(n)] and all(-depth<=x<=-8 and x%8==0 for x in row)
            for row in p["lane_offsets"]),"stack and argument slots")
    obligations = {name:"sat" for name in SAT}|{name:"unsat" for name in UNSAT}
    require(len(p["checks"])==len(obligations) and {q["name"]:q["result"] for q in p["checks"]}==obligations
            and all(len(bytes.fromhex(q["query_sha256"]))==32 for q in p["checks"]),"proof checks")
    limit = c["limit"]
    rows,examples = [],[]
    for count in [*range(limit+2),1<<63,(1<<64)-1]:
        result = project(c,count)
        rows.append([count,result["raw_rdi"],result["exit_code"],result["exit_code"]<<8])
        if count in (0,1,2,limit,limit+1,(1<<64)-1):
            examples.append(result)
    require(examples==p["examples"] and rows[1][2]!=rows[2][2] and
            digest(bundle(rows))==p["transcript_sha256"] and p["all_accepted_vm_points"]==limit+1,
            "all accepted argc projections")
    stats.update(images=1,bytes=PAGE,layout_refusals=19,static_instructions=len(code),
                 cross_calls=len(meta["cross_calls"]),accepted_vm_points=limit+1,stack_word_events=p["ordinary_stack_events"],
                 unsat=len(UNSAT),sat=len(SAT))
    return dict(name=c["name"],module=c["module"],limit=limit,constants=c["constants"],
                image_sha256=digest(img),body_sha256=digest(body),wrapper_at=TEXT+meta["entry"],
                depth=depth,argc_1_exit=rows[1][2],argc_2_exit=rows[2][2],over_limit_exit=rows[limit+1][2])


def review():
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    vm,proof,writes = (decode(read(HERE/k,v)) for k,v in PINS.items())
    read(HERE/"argc.hepta",SOURCE)
    require(vm["core_sha256"]==writes["core_sha256"]==CORE and vm["source_sha256"]==SOURCE
            and vm["composition_sha256"]==COMPOSED and vm["predecessor"]==PREVIOUS
            and vm["predecessor_core_sha256"]==PREV_CORE and vm["vm_limits"]==dict(steps=STEPS,heap=HEAP)
            and all(r["target_invoked"] is False and r["checkout"]==CHECKOUT for r in (vm,proof,writes))
            and all(vm[k] is False for k in ("native_controller_invoked","argv_decoded","default_enabled"))
            and all(proof[k] is False for k in ("loaded_target","hardware_exit_observed",
                "loader_or_kernel_proved","whole_controller_proved")),"scope")
    require(vm["scripts"]=={k:digest(read(HERE/k)) for k in ("contract.py","emit.py")} and
            proof["scripts"]=={k:digest(read(HERE/k)) for k in ("prove_argc.py","model.py","contract.py")}
            and proof["vm_sha256"]==PINS["vm.json"] and proof["solver"]==writes["solver"]
            and proof["solver"]["version"]=="4.15.4" and writes["whole_controller_proved"] is False
            and writes["checker_sha256"]==digest(read(HERE/"prove_writes.py")),"evidence linkage")
    require(writes["plan_loads"]==[40,56,72,88,104] and writes["patched_bytes"]==120
            and {a for off in writes["store_offsets"] for a in range(off,off+8)}==
            set(range(96,112))|set(range(232,336)) and writes["copied_regions"]==2
            and [x["result"] for x in writes["queries"]]==["sat"]*2+["unsat"]*5+["sat"]*2,"patch inventory")
    records,images = [],{}
    old = subjects()
    models = iter(proof["records"])
    counts,stats = Counter(),Counter()
    for c,r in zip(corpus(),vm["records"],strict=True):
        code = c["status"]
        counts[str(code)] += 1
        initial = c["args"][-1]
        out,extra = initial,{}
        if not code:
            subject = old[c["module"]]
            packet = subject[4]
            img = bytes.fromhex(r["image_hex"])
            prefix = pack("<QQ",len(packet),PAGE)+packet+img
            out = prefix+initial[len(prefix):]
            require(out!=initial and len(out)==CAP,"exact published frame")
            extra = dict(metadata=layout(c,subject,img),image_hex=img.hex())
            records.append(verify_model(c,subject,img,next(models),stats))
            images[c["name"]] = img
        expected = dict(name=c["name"],core_status=code,steps=r["steps"],inputs_sha256=list(map(digest,c["args"])),
                        output_sha256=digest(out),output_unchanged=bool(code),**extra)
        require(bundle(expected)==bundle(r) and type(r["steps"]) is int and 0<r["steps"]<=STEPS,
                "VM report or publication")
    require(list(images)==list(TARGETS) and next(models,None) is None and
            counts=={"0":6,"10":3,"11":10,"12":2,"7":1,"8":1},"outcomes")
    diffs = [i for i,(v,w) in enumerate(zip(images["weighted"],images["weighted_limit"],strict=True)) if v!=w]
    require(diffs==[241] and images["weighted"][241]==255 and images["weighted_limit"][241]==2,
            "single-byte bound change")
    collision = [project(r,240) for r in records if r["module"]=="weighted"]
    require([r["application_call"] for r in collision]==[True,False] and
            [r["exit_code"] for r in collision]==[125,125],"normal and refusal status alias")
    return dict(schema="hia.external.argc.review.v1",summary=dict(stats),records=records,core_status_counts=dict(counts),
                bound_change_offsets=diffs,exit_code_collision=collision,unchanged_on_refusal=sum(counts.values())-6,
                write_queries=dict(Counter(q["result"] for q in writes["queries"])),reports=PINS,
                checker_sha256=digest(read(Path(__file__))),reran_solver=False,execution_authorized=False,
                authenticated_receipt=False,argv_decoded=False)


def count64(value):
    if not re.fullmatch(r"(?:0|[1-9][0-9]{0,19})",value) or int(value)>=1<<64:
        raise ArgumentTypeError("canonical decimal u64 required")
    return int(value)


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=tuple(TARGETS))
    parser.add_argument("--argc",type=count64)
    parser.add_argument("--expect-exit",type=count64)
    parser.add_argument("--expect-path",choices=("application","refusal"))
    args = parser.parse_args()
    record = review()
    if args.case is None and args.argc is None and args.expect_exit is None and args.expect_path is None:
        sys.stdout.buffer.write(bundle(record))
    else:
        if args.case is None or args.argc is None or (args.expect_exit is not None and args.expect_exit>255):
            parser.error("provide case and argc with an optional exit expectation in 0..255")
        case, = [r for r in record["records"] if r["name"]==args.case]
        projection = project(case,args.argc)
        branch = "application" if projection["application_call"] else "refusal"
        matches = args.expect_exit in (None,projection["exit_code"]) and args.expect_path in (None,branch)
        result = dict(schema="hia.external.argc.projection.v1",case=args.case,image_sha256=case["image_sha256"],
                      projection=projection,path=branch,expectations_met=matches,execution_authorized=False)
        sys.stdout.buffer.write(bundle(result))
        raise SystemExit(0 if matches else 2)
