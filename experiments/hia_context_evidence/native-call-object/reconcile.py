"""Reconstruct every controlled child stdout and prelink resolution with the standard library."""
from argparse import ArgumentParser
import base64
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack_from
import sys
import zlib
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import WIRE,WORK,OUT,MOD,bundle,digest,read,require,unique
from fixtures import PINS,capture,fixed
from run import CORE,CHECKOUT,SOURCE,SHARED,OBJECT,RUNNER,STEP_LIMIT,checkout,setup
from elf_check import inspect_elf
from verify_link import OBJECTS


def rebuild(root):
    rows = fixed(capture())
    result = [dict(name=r["name"],status=r["expected"],
                   input=base64.b64encode(zlib.compress(r["inputs"][0],9)).decode()) for r in rows]
    checkout(root)
    return result


def parse(source):
    magic,n = unpack_from("<8sQ",source)
    require(magic==b"HBATCH01" and 1<=n<=4 and len(source)==16+4320*n,"batch shape")
    items = []
    for i in range(n):
        frame = 40+4320*i
        off,size,visibility = unpack_from("<QQQ",source,frame-24)
        width,name = unpack_from("<Q128s",source,frame+4160)
        require(off==size==MOD and visibility in (0,1) and 1<=width<=128 and not any(name[width:]),"name")
        tag,arity = unpack_from("<8sQ",source,frame)
        require(1<=arity<=6,"signature")
        item = dict(name=name[:width].decode("ascii"),arity=arity,public=bool(visibility))
        if tag==b"HCALL001":
            post,imm,x,y,z,k,callee = unpack_from("<6Q128s",source,frame+16)
            require(1<=k<=128 and not any(callee[k:]) and x==y==z==0 and post in (0,1) and
                    not any(source[frame+192:frame+4160]),"call frame")
            item.update(kind="call.add.wrap.imm32" if post else "call",delta=imm,
                        target=callee[:k].decode("ascii"))
        else:
            require(tag==b"HPLAN001","leaf frame")
            item.update(kind="leaf")
        items.append(item)
    return items


def review():
    def load(file):
        return json.loads(read(HERE/file),object_pairs_hook=unique)
    report = load("controlled.json")
    links = load("linked.json")
    local = load("local.json")
    frames = load("frames.json")
    c,t = report["controller"],report["toolchain"]
    require(report["checkout"]==links["checkout"]==local["checkout"]==CHECKOUT
            and report["inputs"]==PINS and report["wire_sha256"]==WIRE and report["retained_functions"]==50
            and report["controlled_official_child"] and report["vm_step_limit"]==STEP_LIMIT
            and all(report[k] is False for k in ("default_enabled","runtime_authority","generated_target_invoked",
                   "release_qualified","whole_loop_smt_proved")) and not links["production_artifact_profile"]
            and not links["generated_target_invoked"] and not links["whole_loop_smt_proved"]
            and not local["whole_loop_smt_proved"],"scope")
    require(digest(read(HERE/"call_loop.hepta"))==c["source_sha256"]==local["source_sha256"]==SOURCE
            and (c["core_sha256"],c["object_sha256"],c["artifact_sha256"])==(CORE,OBJECT,SHARED)
            and c["foreign_buffer_exports"]==[["call_loop",17296]] and t["runner_sha256"]==RUNNER
            and local["core_sha256"]==CORE and digest(read(HERE/"controlled.json"))==links["controlled_sha256"]
            and t["scripts"]=={k:digest(read(HERE/k)) for k in
                 ("run.py","binding.py","fixtures.py","elf_check.py","simulate.py")}
            and local["checker_sha256"]==digest(read(HERE/"local.py"))
            and links["checker_sha256"]==digest(read(HERE/"verify_link.py")),"identities")
    require([r["result"] for r in local["checks"]]==["sat","unsat"]*7+["sat","sat"] and
            len(links["controls"]["prelink"])==6 and len(report["host_refusals"])==7,"local checks")
    require(links["controls"]["postlink_bad_alignment"]["result"]=="sat" and
            links["controls"]["postlink_different_target"]["result"]=="sat","model controls")
    captured = capture()
    positive = {e["name"]:e for e in links["cases"]}
    require(len(positive)==len(links["cases"])==5 and set(positive)==set(OBJECTS),"retained objects")
    count,relocations,exports,vectors,functions = 0,0,0,0,0
    chain = sha256()
    names = set()
    for f,r in zip(frames,report["records"],strict=True):
        d = zlib.decompressobj()
        source = d.decompress(base64.b64decode(f["input"],validate=True),17297)
        name = f["name"]
        status = f["status"]
        work,out = bytes(WORK),b"\xa5"*OUT
        require(name not in names and d.eof and not d.unused_data and len(source)<=17296 and name==r["name"] and
                status==r["core_status"] and digest(source)==r["frame_sha256"] and
                r["input_lengths"]==[len(source),WORK,OUT] and digest(work)==r["scratch_sha256"] and
                r["vm_emulation_equal"] and 0<r["vm_steps"]<=STEP_LIMIT,"input or scratch")
        names.add(name)
        if status==0:
            entry = positive.pop(name)
            obj = bytes.fromhex(r["object_hex"])
            require(digest(obj)==r["object_sha256"]==entry["object_sha256"]==OBJECTS[name] and
                    len(obj)==r["object_bytes"] and not r["output_unchanged"] and
                    r["source_sha256"]==digest(captured[name+".hepta"]) and
                    r["plan_sha256"]==digest(captured[name+".plan.json"]) and
                    json.loads(captured[name+".plan.json"])["core_sha256"]==r["core_sha256"],"object identity")
            code,funcs,rows,resolved = inspect_elf(obj,parse(source))
            linked = entry["linked"]
            require(digest(code)==r["text_sha256"] and len(code)==r["text_bytes"] and funcs==r["functions"]
                    and rows==entry["relocations"]==r["relocations"] and
                    resolved.hex()==linked["linked_text_hex"] and
                    digest(resolved)==linked["text_sha256"]==r["resolved_text_sha256"],"static resolution")
            require([p["entry"] for p in entry["proofs"]]==[x["name"] for x in funcs if x["global"]],
                    "export coverage")
            for p in entry["proofs"]:
                require(p["original_module_sha256"]==r["core_sha256"] and p["vm_cases"]==64
                        and [x["result"] for x in p["checks"]]==["sat"]+["unsat"]*4,"entry proof")
                vectors += p["vm_cases"]
                exports += 1
            functions += len(funcs)
            relocations += len(rows)
            out = len(obj).to_bytes(8,"little")+obj+out[8+len(obj):]
            count += 1
        else:
            require("object_hex" not in r and r["output_unchanged"],"refusal")
        require(digest(out)==r["output_sha256"],"output")
        message = {"schema":"hepta.hia.byte-observation.v1","complete":True,"artifact_sha256":SHARED,
                   "core_sha256":CORE,"runner_sha256":RUNNER,"function":"call_loop","abi_status":0,
                   "core_status":status,"arguments":[base64.b64encode(b).decode() for b in (source,work,out)]}
        raw = (json.dumps(message,sort_keys=True,separators=(",",":"))+"\n").encode()
        require(r.pop("controlled_child")==dict(status="returned",stdout_sha256=digest(raw),stderr_sha256=digest(b""),
             termination_confirmed=True,returncode=0,execution_started=True,leader_termination_confirmed=True,
             runner_sha256=RUNNER,runner_source_unchanged=True,artifact_sha256=SHARED,core_sha256=CORE,
             abi_status=0,core_status=status),"child transcript")
        chain.update(bytes.fromhex(digest(raw)))
    require((len(frames),count,functions,exports,relocations,vectors)==(25,5,14,7,8,448) and not positive,
            "corpus extent")
    require(report["summary"]==dict(accepted_functions=functions,cases=25,controlled_calls=25,
          reference_writer_matches=count,refused_output_unchanged=20,relocations=relocations,
          vm_peak_steps=max(r["vm_steps"] for r in report["records"])),"summary")
    report["summary"]["controlled_calls"] = 0
    report["controlled_official_child"] = False
    return dict(schema="hia.external.call-loop.reconciled.v1",objects=count,refused=20,functions=functions,
                exports=exports,vm_vectors=vectors,relocations=relocations,
                reports={f:digest(read(HERE/f)) for f in ("controlled.json","local.json","linked.json","frames.json")},
                simulation_projection_sha256=digest(bundle(report)),reconstructed_child_digests=len(frames),
                stdout_digest_chain_sha256=chain.hexdigest(),reexecuted=False,authenticated_receipt=False,
                checker_sha256=digest(read(Path(__file__)))),report


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    opt = parser.add_mutually_exclusive_group()
    opt.add_argument("--simulation-projection",action="store_true")
    opt.add_argument("--rebuild-frames",type=Path,dest="checkout")
    parser.set_defaults(emulator_dir=None)
    args = parser.parse_args()
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__,"use -I -B")
    if args.checkout:
        result = rebuild(setup(args))
    else:
        summary,simulation = review()
        result = simulation if args.simulation_projection else summary
    sys.stdout.buffer.write(bundle(result))
