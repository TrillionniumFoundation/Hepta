"""Build a fixed plan-to-object controller. Only the test corpus may use the official native child."""
import argparse
import base64
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from corpus import PINS,RESERVED,INPUT,WORK,OUT,arguments,bundle,cases,digest,frozen,read,require,unique
from elf_check import inspect_elf

CHECKOUT = {"head":"9628db1b819d5b7c1d2ea5fdb2836c347795802a",
            "tree":"3ebe6be0cb2ca01acc51ec17948ee789435dc85d","files":4604,
            "file_inventory_sha256":"93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"}
SOURCE = "2a55e85b61b0ca42c2f078807b26822dccb043d306a82ce525d807d9ce93ed85"
CORE = "6da116ee379b9bcdf7c5fed48a0ab87b90eb50ff247c9d0e5d21c91bfef0e1d1"
OBJECT = "cf1de41cf4d9c0795f4d5db92325e92703a2d57720deb592a9ac4f1b2a8ecfd3"
SHARED = "26f44fcb10dbca02542802c12f2de765ade255c21176dd783712a082f6903659"
RUNNER = "52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
EXPORTS = (("object_loop",WORK),)
STEP_LIMIT = 500000
def checkout(root):
    def git(*args):
        return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects","-C",str(root),*args],
                                       text=True,timeout=20).strip()
    require(git("rev-parse","--show-toplevel")==str(root) and git("rev-parse","HEAD")==CHECKOUT["head"]
            and git("rev-parse","HEAD^{tree}")==CHECKOUT["tree"] and not git("status","--porcelain"),
            "clean exact checkout required")
    from tools.qualify_hia_capability_trace import checkout_identity
    require(checkout_identity(CHECKOUT["head"],required_sources=("hepta/hia_agent_assembly.py",
        "hepta/hia_program_native.py","hepta/hia_agent_buffers.py","hepta/hia_native_byte_runner.py",
        "hepta/hia_program_runtime.py"))==CHECKOUT,"checkout inventory")


def identities():
    from hepta.hia_native_byte_runner import _runner_identity
    require(_runner_identity()==RUNNER,"official test runner differs")
    libs = {Path(line.split(maxsplit=5)[5]) for line in Path("/proc/self/maps").read_text().splitlines()
            if "/libunicorn.so" in line}
    lib, = libs
    return {"runner_sha256":RUNNER,"unicorn_library_sha256":digest(lib.read_bytes()),
            "scripts":{f:digest((HERE/f).read_bytes()) for f in ("run.py","corpus.py","simulate.py","elf_check.py")},
            "linker_sha256":digest(Path("/usr/bin/ld").read_bytes())}


def build(source):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import build_program_machine
    from simulate import Image
    require(digest(source)==SOURCE,"unreviewed object loop")
    program = verify_program(assemble_program(source))
    require(program.sha256==CORE,"standalone loop Core changed")
    with TemporaryDirectory(prefix="loop-build-") as tmp:
        path = Path(tmp)/"program.so"
        row = build_program_machine(program,path,linker="ld",foreign_buffer_exports=EXPORTS)
        binary = path.read_bytes()
    require(row["ok"] and row["object_sha256"]==OBJECT and row["core_sha256"]==CORE
            and row["artifact_sha256"]==digest(binary)==SHARED and
            row["foreign_buffer_exports"]==[["object_loop",4800]],"loop artifact identity")
    programs = program.as_dict()["functions"]
    blocks = [block for fn in programs for block in fn["blocks"]]
    receipt = {k:row[k] for k in ("schema","core_sha256","object_sha256","artifact_sha256","artifact_bytes",
        "machine_text_sha256","machine_text_bytes","implementation_sha256","exports","foreign_buffer_exports")}
    receipt.update(source_sha256=SOURCE,functions=len(programs),blocks=len(blocks),operations=sum(len(b["ops"]) for b in blocks))
    return program,Image(binary),receipt


def controlled_case(program,inputs,outputs,code):
    """Only the project's fixed-source verified-Core byte API owns the child and artifact."""
    from hepta.hia_native_byte_runner import invoke_byte_program
    require(program.sha256==CORE,"wrong controller")
    r = invoke_byte_program(program,"object_loop",inputs,maximum_bytes=4800,timeout_ms=5000,
                            memory_bytes=256*1024*1024)
    require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"] and
            r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
            and r["runner_sha256"]==RUNNER and r["core_sha256"]==CORE and r["artifact_sha256"]==SHARED
            and r["build_receipt"]["object_sha256"]==OBJECT and r["abi_status"]==0 and r["core_status"]==code
            and r["arguments"]==outputs and r["stderr_sha256"]==digest(b""),"native child mismatch")
    return {k:r[k] for k in ("status","stdout_sha256","stderr_sha256","termination_confirmed",
        "returncode","execution_started","leader_termination_confirmed","runner_sha256","runner_source_unchanged",
        "artifact_sha256","core_sha256","abi_status","core_status")}


def bind(program,rows,previous):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import IMPORTS,_LOADER_HOOKS
    from hepta.hia_program import verify_program
    import wire
    require(IMPORTS|_LOADER_HOOKS==RESERVED,"native reserved names changed")
    old = verify_program(assemble_program(previous))
    current = {f["name"]:f for f in program.as_dict()["functions"]}
    retained = [f for f in old.as_dict()["functions"] if f["name"] not in ("plan_loop","commit")]
    require(len(retained)==27 and all(f==current[f["name"]] for f in retained),"plan producer changed")
    count = 0
    for case in rows:
        if "pair" not in case:
            continue
        row = case["pair"]
        checked = verify_program(assemble_program(row["source"].encode()))
        require(arguments(wire.pack(checked,row["plan"]),case["symbol"])==case["inputs"],
                "reconstructed input differs")
        count += 1
    require(count==96,"pair count")


def observe(program,image,case,controlled):
    from hepta.hia_agent_buffers import reference_observation
    from hepta.hia_machine_elf import _reference_write_elf_object
    from hepta.hia_machine_object_selection import active_machine_object
    inputs = case["inputs"]
    invocation = {"function":"object_loop","arguments":[{"bytes_hex":v.hex()} for v in inputs]}
    vm = reference_observation(program,invocation,EXPORTS,steps=STEP_LIMIT,heap=0)
    require(vm["status"]=="returned" and len(vm["values"])==1 and vm["ledger"]["steps"]<=STEP_LIMIT,
            "Core VM failure")
    packed,scratch,out = image.run(*inputs)
    observed = [inputs[0],scratch,out]
    require(packed>>32==0 and vm["values"][0]==packed and
            [r["sha256"] for r in vm["buffers"]]==list(map(digest,observed)),"emulator vs VM")
    lengths = list(map(len,inputs))
    require(scratch==(bytes(WORK) if lengths==[INPUT,WORK,OUT] else inputs[1]),"scratch mismatch")
    if "code" in case:
        require(packed==case["code"],"unexpected status in "+case["name"])
    row = {"category":case["category"],"name":case["name"],"frame_sha256":digest(inputs[0]),
           "input_lengths":lengths,"vm_steps":vm["ledger"]["steps"],"core_status":packed,
           "vm_emulation_equal":True,"output_sha256":digest(out),"scratch_sha256":digest(scratch),
           "output_unchanged":out==inputs[2]}
    if packed:
        require(out==inputs[2],"rejection wrote public bytes")
    else:
        symbol = case["symbol"]
        n = int.from_bytes(out[:8],"little")
        require(64<=n<=1424 and out[8+n:]==inputs[2][8+n:],"output frame or trailing sentinel")
        obj = out[8:8+n]
        body = inspect_elf(obj,symbol,case.get("body"))
        if "reference" in case:
            require(case["reference"]==obj,"frozen raw object mismatch")
        if "object_sha256" in case:
            require(digest(obj)==case["object_sha256"],"earlier ET_REL digest mismatch")
        # The official Python writer is used solely as a differential oracle AFTER HIA produced the bytes.
        require(active_machine_object() is None,"reference profile selector")
        reference = _reference_write_elf_object(body,[{"name":symbol.decode("ascii"),
                                  "offset":0,"size":len(body),"global":True}],[])
        require(reference==obj,"Python reference differs")
        row.update(symbol=symbol.decode("ascii"),text_bytes=len(body),text_sha256=digest(body),
                   object_sha256=digest(obj),object_bytes=n,
                   object_zlib_base64=base64.b64encode(zlib.compress(obj,9)).decode())
        if case["category"]=="inspect":
            row["object_hex"] = obj.hex()
    if controlled:
        row["controlled_child"] = controlled_case(program,inputs,observed,packed)
    return row


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
            key.startswith(("HIA_","HEPTA_")) for key in os.environ),"use isolated Python without selectors")
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    root = args.checkout.resolve(strict=True)
    sys.path.extend(str(p.resolve(strict=True)) for p in (root,args.emulator_dir,HERE.parent/"native-plan-loop") if p)
    checkout(root)
    source = read(HERE/"object_loop.hepta",SOURCE)
    require(digest(read(HERE.parent/"native-plan-loop/wire.py"))==PINS["native-plan-loop/wire.py"],"binding")
    import simulate,wire
    require(Path(wire.__file__).resolve()==HERE.parent/"native-plan-loop/wire.py","foreign serializer")
    tools = identities()
    program,image,receipt = build(source)
    controlled = args.action=="campaign" and args.controlled
    report = {"schema":"hia.external.object-loop.v1","checkout":CHECKOUT,"toolchain":tools,
              "controller":receipt,"emulator":image.identity,"vm_step_limit":STEP_LIMIT,
              "controlled_official_child":controlled,"whole_loop_smt_proved":False,
              "generated_target_invoked":False,"runtime_authority":False,"release_qualified":False,
              "default_enabled":False}
    status = 0
    if args.action=="campaign":
        files = frozen()
        rows = cases(files)
        bind(program,rows,files["native-plan-loop/plan_loop.hepta"])
        result = [observe(program,image,row,controlled) for row in rows]
        require(len(result)==180 and sum(r["core_status"]!=0 for r in result)==70,"corpus extent")
        report.update(inputs=PINS,retained_plan_functions=27,records=result,
                      summary={"cases":len(rows),"categories":dict(Counter(r["category"] for r in result)),
                        "reference_writer_matches":110,"prior_object_digests":98,"exact_original_objects":96,
                        "refused_output_unchanged":70,"controlled_calls":len(rows) if controlled else 0,
                        "vm_peak_steps":max(r["vm_steps"] for r in result),
                        "maximum_object_bytes":max(r.get("object_bytes",0) for r in result)})
        require(files==frozen(),"inputs changed")
    else:
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import verify_program
        raw,packet = read(args.source),read(args.plan)
        candidate = verify_program(assemble_program(raw))
        plan = json.loads(packet,object_pairs_hook=unique)
        frame = wire.pack(candidate,plan)
        symbol = plan["function"].encode("ascii")
        case = dict(name=plan["function"],symbol=symbol,category="inspect",inputs=arguments(frame,symbol))
        report.update(source_sha256=digest(raw),core_sha256=candidate.sha256,plan_sha256=digest(packet),
                      inspection=observe(program,image,case,False))
        if report["inspection"]["core_status"]!=0:
            status = 2
    require(tools==identities() and read(HERE/"object_loop.hepta",SOURCE)==source,"driver changed")
    checkout(root)
    sys.stdout.buffer.write(bundle(report))
    return status
if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--emulator-dir",type=Path)
    sub = cli.add_subparsers(dest="action",required=True)
    sub.add_parser("campaign").add_argument("--controlled",action="store_true")
    target = sub.add_parser("inspect")
    target.add_argument("source",type=Path)
    target.add_argument("plan",type=Path)
    raise SystemExit(run(cli.parse_args()))
