"""Read-only report and byte-offset review. No Hepta import, elf execution, solver or subprocess."""
from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from profile_v5 import CASES,HEAD,HERE,INVENTORY,SOURCES,TREE,bundle,decode,digest,edited,read,require,scripts,source
from elf_bytes import compare,code
from examples import summarize
from model import paths

PINS = {"artifacts.json":"9d6f7265249a2bc5c86366f4c9b014b7963b9112aaa9424d00139e0eb82fd0ff",
        "proof.json":"fe7f9032465742ec280031da2a6b40a032217952e8ad2adef1a1a3aa67151148",
        "vm.json":"6bb860ae81819d31f50e796c4ead89c2477b605b48cd43bd71b7acdb45416820"}
CHECKS = ["caller_contract_nonvacuous","machine_memory_access_bounds","sysv_stack_alignment_and_preservation",
          "all_inputs_reach_a_terminal_model_outcome","core_to_final_image_return_abort_and_caller_bytes"]
OPERANDS = {"movzx rax,BYTE PTR [rax+0x0]":("read",1),"mov rax,QWORD PTR [rax+0x0]":("read",8),
            "mov BYTE PTR [rax+0x0],cl":("write",1)}


def inspect(item,ops,pc):
    m = item["meta"]
    require(0<=pc<m["text_bytes"],"offset outside .text")
    at,raw,asm = next(row for row in item["listing"] if row[0]<=pc<ops[row[0]][0])
    f,o = m["linked_text_offset"]+pc,m["object_text_offset"]+pc
    return dict(name=item["name"],variant=item["variant"],text_offset=pc,
                function="private" if pc<m["entry"] else "wrapper",
                linked_byte=item["final_hex"][f*2:f*2+2],linked_file_offset=f,
                object_byte=item["obj_hex"][o*2:o*2+2],object_file_offset=o,
                instruction_start=at,instruction_hex=raw,instruction=asm,
                linked_text_sha256=m["linked_text_sha256"])


def review(args):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode and __debug__,"use -I -B -S")
    a,p,v = [decode(read(HERE/k,h)) for k,h in PINS.items()]
    for record in (a,p,v):
        require(scripts(*record["scripts"])==record["scripts"] and
                record["loaded"] is record["invoked"] is False,"report binding")
    require(a["checkout"]==dict(head=HEAD,tree=TREE,inventory=INVENTORY) and a["sources"]==SOURCES and
            v["checkout"]==HEAD and p["artifact_sha256"]==PINS["artifacts.json"] and
            a["production_authority"] is p["production_authority"] is False,"provenance")
    entries,stats,cores,totals,queries = [],Counter(),{},Counter(),Counter()
    for name,row in zip(CASES,v["records"],strict=True):
        source(name)
        cores[name] = row["core_sha256"]
        require(row==dict(**summarize(name),core_sha256=cores[name],oversize_snapshot="E_HIA_BUFFER_EXTENT"),
                "VM transcript")
        stats.update(row["counts"])
        stats.update(lengths=row["lengths"])
    stats.update(cases=stats["trapped"]+stats["returned"])
    tasks = [(n,v) for n in CASES for v in ("base","explicit")]
    hit = None
    for (name,variant),r,q in zip(tasks,a["records"],p["records"],strict=True):
        require((r["name"],r["variant"])==(name,variant)==(q["name"],q["variant"]),"experiment coverage")
        extent,version,var = CASES[name]
        c,i,plan = r["official"],r["identity"],r["plan"].encode()
        if variant=="base":
            base = plan
        else:
            require(edited(base,var,16 if name=="update_byte" else 1)==plan,"explicit plan")
        require(digest(plan)==i["sidecar_sha256"] and i["wrapper_extent"]==extent and i["canonical_replay"]
                and i["caller_owns_allocation_validity"] and i["core_sha256"]==cores[name]
                and f'entry borrowed {name} {extent}' in r["plan"].splitlines(),"Core and ABI")
        body,m = compare(name,bytes.fromhex(r["obj_hex"]),bytes.fromhex(r["final_hex"]))
        ops = code(m,body,r["listing"])
        routes,unused = paths(ops,m["entry"])
        events = [[pc,*OPERANDS[asm]] for pc,_,asm in r["listing"] if asm in OPERANDS]
        b = c["binding"]
        require(m==r["meta"] and b["entry_offset"]==m["entry"] and b["entry_symbol"]==name and
                b["object_sha256"]==m["object_sha256"] and b["final_image_sha256"]==m["linked_sha256"] and
                b["linked_text_sha256"]==m["linked_text_sha256"]==q["text_sha256"] and
                len(ops)==c["counts"]["decoded_instructions"] and len(routes)==q["path_count"] and
                unused==q["unused_instruction_offsets"] and events==q["caller_operations"],"ELF audit")
        require(c["solver"]==p["solver"] and c["status"]=="smt_validated" and c["no_producer_reemission"]
                and c["profile"].endswith(f".supplied-elf.x86_64.v{version}") and
                [(x["name"],x["result"]) for x in c["checks"]]==list(zip(CHECKS,["sat"]+4*["unsat"])),
                "official check status")
        for x in q["queries"]:
            want = "sat" if x["name"].startswith(("witness_","negative_")) else "unsat"
            require(x["result"]==want,"independent check status")
            queries[want] += 1
        observed = c["counts"]["maximum_observed_stack_bytes"]
        require(observed<=q["maximum_structural_stack_bytes"],"stack bound")
        entries.append(dict(name=name,variant=variant,extent=extent,text_bytes=len(body),wrapper_bytes=m["public_size"],
                            instructions=len(ops),observed_stack=observed,structural_stack=q["maximum_structural_stack_bytes"],
                            caller_operations=events))
        totals.update({variant+"_bytes":len(body),"instructions":len(ops),"wrapper_bytes":m["public_size"],
                       "structural_paths":len(routes),"text_bytes":len(body),"relocations":len(m["calls"])})
        if (args.name,args.variant)==(name,variant):
            hit = inspect(r,ops,args.pc)
    control = a["controls"]["official_alignment_refusal"]
    require(not control["semantics_credited"] and control["meta"]["alignment_gap"]==6,"padding control")
    if args.name:
        require(hit,"missing offset")
        return hit
    return dict(schema="hia.external.v5.borrow.review.v1",reports=PINS,script=scripts("review.py"),
                checkout=HEAD,records=entries,totals=dict(totals),vm=dict(stats),additional_queries=dict(queries),
                official_queries=dict(sat=len(entries),unsat=4*len(entries)),production_authority=False,
                alignment_refusal=control["reason"],invoked=False,loaded=False)


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--name",choices=list(CASES))
    cli.add_argument("--variant",choices=["base","explicit"])
    cli.add_argument("--pc",type=int,help="byte offset from .text start")
    args = cli.parse_args()
    if sum(arg is not None for arg in vars(args).values()) not in (0,3):
        cli.error("pass all three options or none")
    sys.stdout.buffer.write(bundle(review(args)))
