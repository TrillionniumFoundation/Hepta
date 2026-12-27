"""Reconstruct all fixed child transcript digests and the relocation results offline."""
from argparse import ArgumentParser
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack_into,unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import WORK,PINS,bundle,capture,digest,read,require,tests,unique
from run import CHECKOUT,CORE,SOURCE,SHARED,OBJECT,RUNNER,STEP_LIMIT


def independently_resolve(case):
    """Recompute destinations solely from the fixed raw ELF records, then consult the receipts."""
    raw = case["inputs"][0]
    table, = unpack_from("<Q",raw,40)
    require(table+448==len(raw),"section table")
    def section(i):
        address,size = unpack_from("<QQ",raw,table+64*i+24)
        return raw[address:address+size]
    text,rela,syms,names = map(section,range(1,5))
    first, = unpack_from("<I",raw,table+3*64+44)
    require(len(syms) in (72,96,120,144) and 2<=first<len(syms)//24,"symbol table")
    indexed = {}
    for i in range(2,len(syms)//24):
        name,info,vis,ndx,pos,length = unpack_from("<IBBHQQ",syms,i*24)
        label = names[name:names.index(0,name)].decode("ascii")
        require(ndx==1 and (info,vis)==((2,2) if i<first else (18,0)),"function binding")
        indexed[i] = {"name":label,"global":i>=first,"offset":pos,"size":length,
                      "text_sha256":digest(text[pos:pos+length])}
    functions = sorted(indexed.values(),key=lambda f:f["offset"])
    require(functions==case["prior"]["functions"],"original symbol map")
    links = []
    patched = bytearray(text)
    for at in range(0,len(rela),24):
        slot,info,addend = unpack_from("<QQq",rela,at)
        idx = info>>32
        caller, = (f for f in functions if f["offset"]+5==slot)
        target = indexed[idx]
        dest = target["offset"]
        require((info&0xffffffff)==4 and addend==-4 and idx<first
                and dest>=caller["offset"]+caller["size"] and
                text[slot-1:slot+4]==bytes.fromhex("e800000000"),"canonical PLT32")
        delta = dest+addend-slot
        require(5<=delta<=1300 and slot+4+delta==dest,"resolved destination")
        pack_into("<i",patched,slot,delta)
        links.append(dict(caller=caller["name"],target=target["name"],type=4,addend=addend,
                          offset=slot,symbol_index=idx,target_offset=dest,displacement=delta))
    require(links==case["prior"].get("relocations",[]) and patched==case["expected"],"prior bytes")
    return functions,links,bytes(patched)


def check(report):
    rawhash = digest(bundle(report))
    cases = tests(capture())
    c,t = report["controller"],report["toolchain"]
    require(report["schema"]=="hia.external.link-loop.v1" and report["checkout"]==CHECKOUT
            and report["inputs"]==PINS and report["output_kind"]=="resolved .text bytes"
            and report["controlled_official_child"] is True and report["vm_step_limit"]==STEP_LIMIT
            and all(report[k] is False for k in ("default_enabled","runtime_authority","generated_target_invoked",
                   "release_qualified","whole_loop_smt_proved")),"scope")
    require(digest(read(HERE/"link_loop.hepta"))==c["source_sha256"]==SOURCE
            and (c["core_sha256"],c["object_sha256"],c["artifact_sha256"])==(CORE,OBJECT,SHARED)
            and c["foreign_buffer_exports"]==[["link_loop",WORK]] and t["runner_sha256"]==RUNNER
            and c["machine_text_sha256"]=="5738e331b5eb92932c7f9f7a103376840dc68f582defd78c5199fc6a62a82757"
            and report["emulator"]["text_sha256"]=="136303a1c6b9b440498b74d64ed0a7ce199b6e2fe45211c26ef47106fb25e443",
            "controller")
    require(t["scripts"]=={f:digest(read(HERE/f)) for f in ("run.py","simulate.py","cases.py")},"scripts")
    local,gnu = (read(HERE/name) for name in ("local.json","audit.json"))
    proof,audit = (json.loads(data,object_pairs_hook=unique) for data in (local,gnu))
    require(proof["source_sha256"]==SOURCE and proof["core_sha256"]==CORE
            and proof["checkout"]==CHECKOUT and proof["checker_sha256"]==digest(read(HERE/"local.py"))
            and proof["whole_loop_smt_proved"] is False and len(proof["local_functions"])==17
            and [x["result"] for x in proof["checks"]]==["sat","unsat"]*8+["sat"]*5,"local proof record")
    require(audit["checkout"]==CHECKOUT and audit["checker_sha256"]==digest(read(HERE/"audit.py"))
            and audit["production_artifact_profile"] is False and audit["generated_target_invoked"] is False
            and audit["toolchain"]["ld"]==t["linker_sha256"] and audit["solver"]==proof["solver"],"audit record")
    for k,v in audit["helpers"].items():
        read(HERE.parent/"native-call-object"/k,v)
    status_counts = Counter()
    chain = sha256()
    peak,total,count = 0,0,0
    objects,bodies = set(),set()
    deltas = []
    models = []
    verified = iter(audit["records"])
    for case,r in zip(cases,report["records"],strict=True):
        source,work,out = case["inputs"]
        status,steps = case["status"],r["vm_steps"]
        status_counts[status]+=1
        require(type(steps) is int and 0<steps<=STEP_LIMIT,"VM step bound")
        peak = max(peak,steps)
        if status!=1:
            work = bytes(WORK)
        child = r.pop("controlled_child")
        row = dict(category=case["category"],name=case["name"],object_sha256=digest(source),
                   input_lengths=list(map(len,case["inputs"])),vm_steps=steps,core_status=status,
                   vm_emulation_equal=True,scratch_sha256=digest(work),output_unchanged=bool(status))
        if not status:
            functions,links,body = independently_resolve(case)
            count += len(functions)
            total += len(body)
            deltas.extend(p["displacement"] for p in links)
            objects.add(digest(source))
            bodies.add(digest(body))
            out = len(body).to_bytes(8,"little")+body+out[8+len(body):]
            row.update(text_bytes=len(body),text_sha256=digest(body),text_hex=body.hex())
            check = next(verified)
            require(check["name"]==case["name"] and check["object_sha256"]==digest(source)
                    and check["text_sha256"]==digest(body) and check["text_bytes"]==len(body)
                    and check["gnu_symbols"]==len(functions) and check["relocations"]==links,"GNU result")
            entries = [] if case["category"]=="batch" else [f["name"] for f in functions if f["global"]]
            for name,model in zip(entries,check.get("entry_models",[]),strict=True):
                require(model["entry"]==name and model["original_module_sha256"]==case["prior"]["core_sha256"]
                        and model["vm_cases"]==64 and [x["result"] for x in model["checks"]]==["sat"]+["unsat"]*4,
                        "entry model")
                models.append(model)
        row["output_sha256"] = digest(out)
        require(bundle(row)==bundle(r),"retained result")
        message = {"schema":"hepta.hia.byte-observation.v1","complete":True,"artifact_sha256":SHARED,
                   "core_sha256":CORE,"runner_sha256":RUNNER,"function":"link_loop","abi_status":0,
                   "core_status":status,"arguments":[base64.b64encode(b).decode() for b in (source,work,out)]}
        raw = (json.dumps(message,sort_keys=True,separators=(",",":"))+"\n").encode()
        expected = dict(status="returned",stdout_sha256=digest(raw),stderr_sha256=digest(b""),
             termination_confirmed=True,returncode=0,execution_started=True,leader_termination_confirmed=True,
             runner_sha256=RUNNER,runner_source_unchanged=True,artifact_sha256=SHARED,core_sha256=CORE,
             abi_status=0,core_status=status)
        require(bundle(child)==bundle(expected),"child transcript")
        chain.update(bytes.fromhex(digest(raw)))
    require(next(verified,None) is None and (len(cases),status_counts[0],len(objects),len(bodies),total,count,
            len(deltas),min(deltas),max(deltas),len(models))==(89,37,35,35,9110,130,9,5,1300,11),"expected corpus")
    require(report["summary"]==dict(cases=89,controlled_calls=89,exact_bodies=37,unchanged_on_rejection=52,
                                    vm_peak_steps=peak),"summary")
    require(audit["summary"]==dict(gnu_matches=status_counts[0],modeled_entries=len(models),functions=count,
            relocation_sites=len(deltas),maximum_rel32=max(deltas),entry_vm_cases=sum(m["vm_cases"] for m in models))
            and audit["controlled_sha256"]==rawhash,"audit scope and binding")
    report["summary"]["controlled_calls"] = 0
    report["controlled_official_child"] = False
    record = dict(schema="hia.external.link-loop.reconciled.v1",accepted=status_counts[0],refused=52,
        status_counts=dict(status_counts),distinct_objects=len(objects),distinct_bodies=len(bodies),
        total_body_bytes=total,displacements=deltas,functions=count,entry_models=len(models),
        stdout_digest_chain_sha256=chain.hexdigest(),child_digests_reconstructed=len(cases),
        simulation_projection_sha256=digest(bundle(report)),local_sha256=digest(local),audit_sha256=digest(gnu),
        controlled_sha256=rawhash,checker_sha256=digest(read(Path(__file__))),authenticated_receipt=False,
        reexecuted=False)
    return record,report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--simulation-projection",action="store_true")
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    source = read(HERE/"controlled.json")
    record,simulation = check(json.loads(source,object_pairs_hook=unique))
    require(record["controlled_sha256"]==digest(source),"canonical report")
    sys.stdout.buffer.write(bundle(simulation if args.simulation_projection else record))
