"""Offline checks of symbol ranges, object bytes, and official child transcripts."""
from argparse import ArgumentParser
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch import MAX_IN,WORK,bundle,build_cases,digest,read,require,snapshot,unique,unpack
from elf_check import inspect_elf
from run import CHECKOUT,CORE,SOURCE,SHARED,OBJECT,RUNNER,STEP_LIMIT


def mutations(obj,items):
    """Make invalid data copies for the static parser only. No linking or loading."""
    table = unpack_from("<Q",obj,40)[0]
    sym = unpack_from("<Q",obj,table+64*3+24)[0]
    # Symbol records are sorted by name. identity precedes weighted in the example.
    first,second = sym+48,sym+72
    results = []
    for name,at,value in (
        ("duplicate_name",first,obj[second:second+4]),
        ("range_overlap",first+8,(13).to_bytes(8,"little")),
        ("range_gap",second+16,(13).to_bytes(8,"little")),
        ("local_visibility",first+5,b"\x02"),
        ("binding",first+4,b"\x02"),
        ("first_global",table+3*64+44,b"\x03"),
        ("writable_text",table+64+8,b"\x07"),
        ("changed_body",64,bytes([obj[64]^1])),
        ("unexpected_relocation",table+2*64+32,b"\x18"),
        ("partial_object",len(obj)-1,b"")):
        changed = obj[:at]+value+obj[at+max(len(value),1):]
        require(changed!=obj,"no mutation")
        try:
            inspect_elf(changed,items)
        except ValueError:
            results.append(name)
        else:
            raise ValueError("accepted changed "+name)
    return results


def check(report):
    files = snapshot()
    rows = build_cases(files)
    c,t = report["controller"],report["toolchain"]
    require(report["schema"]=="hia.external.batch-loop.v1" and report["checkout"]==CHECKOUT
            and report["inputs"]=={k:digest(v) for k,v in files.items()}
            and report["controlled_official_child"] is True and report["vm_step_limit"]==STEP_LIMIT
            and all(report[k] is False for k in ("default_enabled","runtime_authority","generated_target_invoked",
                   "release_qualified","whole_loop_smt_proved")),"scope")
    require(digest(read(HERE/"batch_loop.hepta"))==c["source_sha256"]==SOURCE
            and (c["core_sha256"],c["object_sha256"],c["artifact_sha256"])==(CORE,OBJECT,SHARED)
            and c["foreign_buffer_exports"]==[["batch_loop",MAX_IN]] and t["runner_sha256"]==RUNNER
            and c["machine_text_sha256"]=="ab7358f20e95e41142ea1d6d79f0a9f725e74da5935b41f4425bc7688e4fd30f"
            and report["emulator"]["text_sha256"]=="704fbe625c3d888f95100e1955330a6a1c120271c57182eb6acc51a1585f14dc",
            "controller")
    require(t["scripts"]=={f:digest(read(HERE/f)) for f in
                       ("run.py","simulate.py","elf_check.py","batch.py")},"scripts")
    formal = read(HERE/"proof.json")
    proof = json.loads(formal,object_pairs_hook=unique)
    require(proof["source_sha256"]==SOURCE and proof["core_sha256"]==CORE
            and proof["checkout"]==CHECKOUT and proof["checker_sha256"]==digest(read(HERE/"proof.py"))
            and proof["whole_loop_proved"] is False and proof["ordered_binding_cases"]==409
            and [x["result"] for x in proof["checks"]]==["sat","unsat"]*5+["sat","sat"],"proof record")
    accepted,rejected,used,count,public,maximum,peak = 0,0,0,0,0,0,0
    chain,objects = sha256(),sha256()
    controls = []
    for r,case in zip(report["records"],rows,strict=True):
        source,work,out = case["inputs"]
        status,items = case["code"],case["items"]
        steps = r["vm_steps"]
        require(type(steps) is int and 0<steps<=STEP_LIMIT,"VM step bound")
        peak = max(peak,steps)
        if status!=1:
            work = bytes(WORK)
        child = r.pop("controlled_child")
        row = dict(category=case["category"],name=case["name"],frame_sha256=digest(source),
                   input_lengths=list(map(len,case["inputs"])),vm_steps=steps,core_status=status,
                   vm_emulation_equal=True,scratch_sha256=digest(work),output_unchanged=bool(status))
        if status:
            rejected += 1
            if status==16:
                row["reference_refusal"] = "duplicate or out-of-range function symbol"
            elif case["name"] in ("overlap","late_overlap"):
                row["reference_refusal"] = "function symbol ranges overlap"
        else:
            accepted += 1
            obj = unpack(r["object_zlib_base64"],3816)
            code,functions = inspect_elf(obj,items)
            count += len(functions)
            public += sum(f["global"] for f in functions)
            if case["category"] in ("original","selected"):
                used += len(items)
            if case["name"]=="single_weighted":
                require(digest(obj)==items[0]["earlier"],"regressed single result")
            if case["name"]=="public_pair":
                controls = mutations(obj,items)
                demonstration = json.loads(read(HERE/"example/public_pair.json"),object_pairs_hook=unique)
                demo = demonstration["inspection"]
                require(demo["object_hex"]==obj.hex() and demo["functions"]==functions and
                        demonstration["controller"]==c and not demonstration["controlled_official_child"],
                        "standalone example")
                for item in items:
                    name = item["symbol"].decode("ascii")
                    require(read(HERE/f"example/{name}.hepta")==item["pair"]["source"].encode()
                            and read(HERE/f"example/{name}.plan.json")==bundle(item["pair"]["plan"]),
                            "demonstration inputs")
            maximum = max(maximum,len(obj))
            out = len(obj).to_bytes(8,"little")+obj+out[8+len(obj):]
            objects.update(bytes.fromhex(digest(obj)))
            row.update(functions=functions,text_bytes=len(code),text_sha256=digest(code),
                       object_bytes=len(obj),object_sha256=digest(obj),
                       object_zlib_base64=r["object_zlib_base64"])
        row["output_sha256"] = digest(out)
        require(row==r,"retained result")
        message = {"schema":"hepta.hia.byte-observation.v1","complete":True,"artifact_sha256":SHARED,
                   "core_sha256":CORE,"runner_sha256":RUNNER,"function":"batch_loop","abi_status":0,
                   "core_status":status,"arguments":[base64.b64encode(b).decode() for b in (source,work,out)]}
        raw = (json.dumps(message,sort_keys=True,separators=(",",":"))+"\n").encode()
        require(child==dict(status="returned",stdout_sha256=digest(raw),stderr_sha256=digest(b""),
             termination_confirmed=True,returncode=0,execution_started=True,leader_termination_confirmed=True,
             runner_sha256=RUNNER,runner_source_unchanged=True,artifact_sha256=SHARED,core_sha256=CORE,
             abi_status=0,core_status=status),"child transcript")
        chain.update(bytes.fromhex(digest(raw)))
    require((len(rows),accepted,rejected,used,count,public,maximum,len(controls))==(72,30,42,96,111,85,3816,10),
            "expected corpus")
    require(report["summary"]==dict(cases=len(rows),categories=dict(Counter(r["category"] for r in rows)),
          controlled_calls=len(rows),reference_writer_matches=accepted,prior_bound_plans=used,
          maximum_object_bytes=maximum,refused_output_unchanged=rejected,accepted_functions=count,
          accepted_global_functions=public,reference_refusals=6,vm_peak_steps=peak),"summary")
    report["summary"]["controlled_calls"] = 0
    report["controlled_official_child"] = False
    audit = {"schema":"hia.external.batch-loop.reconciled.v1","accepted":accepted,"refused":rejected,
             "functions":count,"globals":public,"locals":count-public,"frozen_plans":used,
             "object_digest_chain_sha256":objects.hexdigest(),"stdout_digest_chain_sha256":chain.hexdigest(),
             "child_digests_reconstructed":len(rows),"parser_mutations_refused":controls,
             "simulation_projection_sha256":digest(bundle(report)),"proof_sha256":digest(formal),
             "checker_sha256":digest(read(Path(__file__))),"authenticated_receipt":False,"reexecuted":False}
    return audit,report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--simulation-projection",action="store_true")
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    source = read(HERE/"controlled.json")
    audit,simulation = check(json.loads(source,object_pairs_hook=unique))
    audit["controlled_sha256"] = digest(source)
    sys.stdout.buffer.write(bundle(simulation if args.simulation_projection else audit))
