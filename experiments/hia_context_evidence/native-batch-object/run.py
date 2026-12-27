"""Build a fixed plan-to-batch controller. Only the test corpus may use the official native child."""
import argparse
import base64
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import zlib

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch import (PINS,PRIOR,RESERVED,MAX_IN,WORK,OUT,bundle,build_cases,compare_core,
                   digest,group,names_and_body,snapshot,read,require,unique)
from elf_check import inspect_elf

CHECKOUT = {"head":"9628db1b819d5b7c1d2ea5fdb2836c347795802a",
            "tree":"3ebe6be0cb2ca01acc51ec17948ee789435dc85d","files":4604,
            "file_inventory_sha256":"93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"}
SOURCE = "db65b43518cc4f01f4c93f212c06443d584b2fe82b92774b9f2fbba9f4a4d2c9"
CORE = "5f460d542a75579611bd30629f833e6d6db6a6d8dd046199086083189e486f16"
OBJECT = "2eaa67d23c0390eee1ef28a75d6c03ac361f974502ffb2433bb9982259cebe94"
SHARED = "b7124b4c21bfa41244e36d150afd1a88273f3f6d545e0302bf575595f5be3579"
RUNNER = "52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
EXPORTS = (("batch_loop",MAX_IN),)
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
            "scripts":{f:digest((HERE/f).read_bytes()) for f in ("run.py","batch.py","simulate.py","elf_check.py")},
            "linker_sha256":digest(Path("/usr/bin/ld").read_bytes())}


def build(source):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import build_program_machine
    from simulate import Image
    require(digest(source)==SOURCE,"unreviewed batch loop")
    program = verify_program(assemble_program(source))
    require(program.sha256==CORE,"standalone loop Core changed")
    with TemporaryDirectory(prefix="loop-build-") as tmp:
        path = Path(tmp)/"program.so"
        row = build_program_machine(program,path,linker="ld",foreign_buffer_exports=EXPORTS)
        binary = path.read_bytes()
    require(row["ok"] and row["object_sha256"]==OBJECT and row["core_sha256"]==CORE
            and row["artifact_sha256"]==digest(binary)==SHARED and
            row["foreign_buffer_exports"]==[["batch_loop",MAX_IN]],"loop artifact identity")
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
    r = invoke_byte_program(program,"batch_loop",inputs,maximum_bytes=MAX_IN,timeout_ms=5000,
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
    from corpus import arguments
    import wire
    require(IMPORTS|_LOADER_HOOKS==RESERVED,"reserved names")
    count = 0
    for case in rows:
        if case["category"] not in ("original","selected"):
            continue
        for item in case["items"]:
            row = item["pair"]
            candidate = verify_program(assemble_program(row["source"].encode()))
            require(arguments(wire.pack(candidate,row["plan"]),item["symbol"])[0]==item["frame"],"source frame")
            count += 1
    require(count==96,"missing source")
    return compare_core(program,verify_program(assemble_program(previous)))


def observe(program,image,case,controlled):
    from hepta.hia_agent_buffers import reference_observation
    from hepta.hia_machine_elf import _reference_write_elf_object,MachineObjectError
    from hepta.hia_machine_object_selection import active_machine_object
    require(active_machine_object() is None,"unexpected object selector")
    inputs = case["inputs"]
    invocation = {"function":"batch_loop","arguments":[{"bytes_hex":v.hex()} for v in inputs]}
    vm = reference_observation(program,invocation,EXPORTS,steps=STEP_LIMIT,heap=0)
    require(vm["status"]=="returned" and len(vm["values"])==1 and vm["ledger"]["steps"]<=STEP_LIMIT,
            "Core VM failure: "+case["name"])
    packed,scratch,out = image.run(*inputs)
    observed = [inputs[0],scratch,out]
    require(packed>>32==0 and vm["values"][0]==packed and
            [r["sha256"] for r in vm["buffers"]]==list(map(digest,observed)),"emulator vs VM")
    require(scratch==(inputs[1] if packed==1 else bytes(WORK)),"scratch mismatch")
    if case["code"] is not None:
        require(packed==case["code"],"unexpected status in "+case["name"])
    row = {"category":case["category"],"name":case["name"],"frame_sha256":digest(inputs[0]),
           "input_lengths":list(map(len,inputs)),"vm_steps":vm["ledger"]["steps"],"core_status":packed,
           "vm_emulation_equal":True,"output_sha256":digest(out),"scratch_sha256":digest(scratch),
           "output_unchanged":out==inputs[2]}
    items = case["items"]
    if packed:
        require(out==inputs[2],"partial commit")
        if case["category"]=="negative" and (packed==16 or case["name"] in ("overlap","late_overlap")):
            code,symbols = names_and_body(items)
            if packed==17:
                symbols[-1]["offset"] = items[-1]["offset"]
            try:
                _reference_write_elf_object(code,symbols,[])
            except MachineObjectError as exc:
                require(("duplicate" if packed==16 else "overlap") in str(exc),"unexpected reference refusal")
                row["reference_refusal"] = str(exc)
            else:
                raise ValueError("malformed symbol set admitted")
    else:
        n = int.from_bytes(out[:8],"little")
        require(64<=n<=3816 and out[8+n:]==inputs[2][8+n:],"output frame")
        obj = out[8:8+n]
        code,functions = inspect_elf(obj,items)
        if case["category"]=="inspect":
            symbols = [{k:v for k,v in r.items() if k!="text_sha256"} for r in functions]
            row["object_hex"] = obj.hex()
        else:
            expected,symbols = names_and_body(items)
            require(code==expected,"frozen bodies")
            if len(items)==1:
                require(digest(obj)==items[0]["earlier"],"single object compatibility")
        # Independent differential oracle only after HIA and the static parser have produced their data.
        require(_reference_write_elf_object(code,symbols,[])==obj,"reference ET_REL differs")
        row.update(functions=functions,text_bytes=len(code),text_sha256=digest(code),
                   object_sha256=digest(obj),object_bytes=n,
                   object_zlib_base64=base64.b64encode(zlib.compress(obj,9)).decode())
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
    source = read(HERE/"batch_loop.hepta",SOURCE)
    read(HERE.parent/"native-plan-loop/wire.py",PINS["native-plan-loop/wire.py"])
    import simulate,wire
    require(Path(wire.__file__).resolve()==HERE.parent/"native-plan-loop/wire.py","foreign serializer")
    tools = identities()
    program,image,receipt = build(source)
    controlled = args.action=="campaign" and args.controlled
    report = {"schema":"hia.external.batch-loop.v1","checkout":CHECKOUT,"toolchain":tools,
              "controller":receipt,"emulator":image.identity,"vm_step_limit":STEP_LIMIT,
              "controlled_official_child":controlled,"whole_loop_smt_proved":False,
              "generated_target_invoked":False,"runtime_authority":False,"release_qualified":False,
              "default_enabled":False}
    status = 0
    if args.action=="campaign":
        files = snapshot()
        rows = build_cases(files)
        retention = bind(program,rows,files["native-object-loop/object_loop.hepta"])
        result = [observe(program,image,row,controlled) for row in rows]
        require(len(rows)==72 and sum(r["core_status"]!=0 for r in result)==42,"case count")
        report.update(inputs={k:digest(v) for k,v in files.items()},retention=retention,records=result,
                      summary={"cases":len(rows),"categories":dict(Counter(r["category"] for r in result)),
                        "reference_writer_matches":30,"prior_bound_plans":96,"refused_output_unchanged":42,
                        "accepted_functions":sum(len(r.get("functions",[])) for r in result),
                        "accepted_global_functions":sum(f["global"] for r in result for f in r.get("functions",[])),
                        "reference_refusals":sum("reference_refusal" in r for r in result),
                        "controlled_calls":len(rows) if controlled else 0,
                        "vm_peak_steps":max(r["vm_steps"] for r in result),
                        "maximum_object_bytes":max(r.get("object_bytes",0) for r in result)})
        require(files==snapshot(),"fixtures changed")
    else:
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program import verify_program
        from corpus import arguments
        items,bindings = [],[]
        require(1<=len(args.function)<=4,"one to four functions")
        for visibility,src,planpath in args.function:
            require(visibility in ("global","local"),"visibility")
            raw,packet = read(Path(src)),read(Path(planpath))
            checked = verify_program(assemble_program(raw))
            plan = json.loads(packet,object_pairs_hook=unique)
            bound = wire.pack(checked,plan)
            symbol = plan["function"].encode("ascii")
            items.append(dict(binding=int(visibility=="global"),symbol=symbol,frame=arguments(bound,symbol)[0]))
            bindings.append(dict(name=plan["function"],visibility=visibility,source_sha256=digest(raw),
                                 core_sha256=checked.sha256,plan_sha256=digest(packet)))
        report.update(bindings=bindings,inspection=observe(program,image,group("inspect","batch",items),False))
        if report["inspection"]["core_status"]!=0:
            status = 2
    require(tools==identities() and read(HERE/"batch_loop.hepta",SOURCE)==source,"driver changed")
    checkout(root)
    sys.stdout.buffer.write(bundle(report))
    return status


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--emulator-dir",type=Path)
    sub = cli.add_subparsers(dest="action",required=True)
    sub.add_parser("campaign").add_argument("--controlled",action="store_true")
    sub.add_parser("inspect").add_argument("--function",nargs=3,action="append",required=True,
                                         metavar=("VISIBILITY","SOURCE","PLAN"))
    raise SystemExit(run(cli.parse_args()))
