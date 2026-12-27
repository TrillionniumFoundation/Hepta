"""Offline byte and trace checks. Optionally assess a declared argument-free process exit."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import (CHECKOUT,ENTRY,FAIL,FIXED,PAGE,PAIRS,SYSCALL,TEXT,artifacts,bundle,controls,
                     decode,digest,layout,read,require)
from handoff import closed_path
from audit import manual,vectors

QUERIES = (
    ("ordinary_aligned_entry","sat"),("most_alignment_slack","sat"),("initial_setup","unsat"),
    ("wrapper_assumptions","unsat"),("deepest_access_domain","sat"),("active_stack_only","unsat"),
    ("all_nested_calls_returns","unsat"),("wrapper_fault_or_abi_violation","unsat"),
    ("source_machine_and_startup","unsat"),("exit_number_and_argument","unsat"),
    ("normal_wait_projection","unsat"),("syscall_return_possible_under_alternate_contract","sat"),
    ("unexpected_return_reaches_ud2","unsat"),("negative_stack_one_byte_short","sat"),
    ("negative_status_plus_one","sat"))


def concrete(name,arity):
    rows = []
    for values in vectors(arity):
        raw = manual(name,values)%(1<<64)
        rows.append([values,raw,raw%(1<<32),raw%256,(raw%256)<<8])
    def example(row):
        return dict(initial_arguments=row[0],raw_rdi=row[1],low32=row[2],exit_code=row[3],wait_word=row[4])
    samples = [example(rows[0])]
    if arity:
        samples.append(example(next(r for r in rows if r[3]!=rows[0][3])))
        samples.append(example(next(r for r in rows if r[1]>=(1<<32))))
    return rows,samples


def review(raw):
    report = decode(raw)
    require(report["schema"]=="hia.external.link-entry.static.v1" and report["checkout"]==CHECKOUT
            and report["predecessor"]==FIXED and all(report[k] is False for k in
            ("generated_target_invoked","loaded_target","hardware_exit_observed","loader_or_kernel_proved",
             "production_authority")),"reported scope")
    require(report["scripts"]=={k:digest(read(HERE/k)) for k in ("binding.py","prove.py","handoff.py")},
            "current proof scripts")
    rows = []
    stats = Counter()
    for (meta,body,image,prior),r in zip(artifacts(),report["records"],strict=True):
        name,arity = meta["name"],meta["arity"]
        require(r["name"]==name and r["arity"]==arity and r["image_sha256"]==digest(image)
                and r["source_sha256"]==prior["joined_core_sha256"],"image binding")
        sections = layout(meta,body,image)
        require(r["layout"]==sections and sum(k["end"]-k["begin"] for k in sections)==PAGE,"page partition")
        require(r["refusals"]==controls(meta,body,image) and len(r["refusals"])==15,"negative checks")
        code,path,calls = closed_path(meta,image,r["listing"])
        c = r["checks"]
        require(path==c["instruction_path_through_syscall"] and c["successor_on_syscall_return"]==FAIL
                and path[-1]==SYSCALL and len(path)==prior["machine_steps"]+6,"decoded path")
        reached = {pos for pc in path for pos in range(pc,pc+code[pc][0])}
        expected = set(range(ENTRY,FAIL))|set(range(TEXT,TEXT+len(body)))
        require(reached==expected and code[FAIL]==(2,"ud2") and reached.isdisjoint([FAIL,FAIL+1]),
                "normal path or unexpected-return region")
        wanted = list(QUERIES)+([("launch_is_42","unsat")] if not arity else [])
        require([(q["name"],q["result"]) for q in c["checks"]]==wanted and
                all(len(bytes.fromhex(q["query_sha256"]))==32 for q in c["checks"]),"query inventory")
        depth = 8-prior["minimum_stack_offset"]
        require(depth==c["aligned_stack_bytes"] and depth+15==c["worst_stack_bytes_including_rounding"]
                and depth%16==0 and depth+15<=16384 and len(c["initial_stack_reads_at_offsets"])==2
                and all(-depth<=slot<=-8 and slot%8==0 for slot in c["initial_stack_reads_at_offsets"]),
                "active stack coverage")
        points,samples = concrete(name,arity)
        require(len(points)==prior["vm_cases"]==c["vm_cases"] and c["examples"]==samples and
                c["vm_sha256"]==digest(bundle(points)),"exit status projections")
        if arity:
            require(len({s["exit_code"] for s in samples})>=2,"argument dependence")
        else:
            require(samples==[dict(initial_arguments=[],raw_rdi=42,low32=42,exit_code=42,wait_word=10752)],
                    "constant entry")
        stats.update(a for _,a in wanted)
        stats.update(images=1,total_bytes=len(image),static_instructions=len(code),normal_path_steps=len(path),
                     calls=len(calls),vm_points=len(points),stack_word_events=c["stack_events"],
                     negative_layout_controls=len(r["refusals"]),argument_dependent=int(arity>0))
        rows.append(dict(name=name,arity=arity,image_sha256=digest(image),
                         aligned_stack_bytes=depth,normal_reachable_instruction_bytes=len(reached),
                         returned_syscall_only_bytes=2,no_instruction_fetch_bytes=PAGE-len(reached)-2,
                         sysv_input_dependent=bool(arity),constant_exit=None if arity else 42))
    require((stats["images"],stats["total_bytes"],stats["vm_points"],stats["unsat"],stats["sat"],
            stats["negative_layout_controls"],stats["argument_dependent"])==(6,24576,321,55,36,90,5),
            "summary counts")
    return dict(schema="hia.external.link-entry.review.v1",proof_sha256=digest(raw),records=rows,
                summary=dict(stats),checker_sha256=digest(read(Path(__file__))),
                reran_smt=False,authenticated_receipt=False,execution_authorized=False)


def expected_exit(report,name,expected):
    require(type(expected) is int and 0<=expected<=255,"an exit code is in 0..255")
    item, = (r for r in report["records"] if r["name"]==name)
    if item["sysv_input_dependent"]:
        decision = "REQUIRES_EXPLICIT_ARGUMENT_HANDOFF"
    elif item["constant_exit"]!=expected:
        decision = "DIFFERENT_CONSTANT_EXIT"
    else:
        decision = "MATCHES_CONDITIONAL_EXIT_MODEL"
    return dict(schema="hia.external.link-entry.expectation.v1",name=name,expected=expected,
                decision=decision,execution_authorized=False,image_sha256=item["image_sha256"])


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--case",choices=tuple(PAIRS))
    parser.add_argument("--expect-exit",type=int)
    options = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    report = review(read(HERE/"entry.json","ca384a1957d9e796c75e86939d217484e5834b16a8916ab239ef1f5fac547441"))
    if options.case is None and options.expect_exit is None:
        sys.stdout.buffer.write(bundle(report))
    else:
        require(options.case is not None and options.expect_exit is not None,"provide case and exit code together")
        predicate = expected_exit(report,options.case,options.expect_exit)
        sys.stdout.buffer.write(bundle(predicate))
        raise SystemExit(0 if predicate["decision"]=="MATCHES_CONDITIONAL_EXIT_MODEL" else 2)
