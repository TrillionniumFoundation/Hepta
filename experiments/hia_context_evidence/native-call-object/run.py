"""Build a fixed plan-to-call-object controller. Only the test corpus may use the official native child."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from binding import WIRE,MAX_IN,WORK,OUT,bind,bundle,digest,read,require
from fixtures import PINS,capture,fixed,host_controls
from elf_check import inspect_elf

CHECKOUT = {"head":"9628db1b819d5b7c1d2ea5fdb2836c347795802a",
            "tree":"3ebe6be0cb2ca01acc51ec17948ee789435dc85d","files":4604,
            "file_inventory_sha256":"93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"}
SOURCE = "d7c617f080706dc64728c9eda114790256b41d295780337af33a9ab2b5b4bfe1"
CORE = "71d9a63aaa7d7551cd6c04e89d724ada376b07aeeec3c7983baa2e563108f307"
OBJECT = "44ec4cfb89e13549bf48dde5096a056feae8a6c147525dcaee4bf32cc6782f1a"
SHARED = "ae72c21d34cb7f67c9c391d22b3295a16f5c12028b3b9926089e7d3e1eabb882"
RUNNER = "52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
EXPORTS = (("call_loop",MAX_IN),)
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
            "scripts":{f:digest((HERE/f).read_bytes()) for f in ("run.py","binding.py","fixtures.py","simulate.py","elf_check.py")},
            "linker_sha256":digest(Path("/usr/bin/ld").read_bytes())}


def build(source):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import build_program_machine
    from simulate import Image
    require(digest(source)==SOURCE,"unreviewed call loop")
    program = verify_program(assemble_program(source))
    require(program.sha256==CORE,"standalone loop Core changed")
    with TemporaryDirectory(prefix="loop-build-") as tmp:
        path = Path(tmp)/"program.so"
        row = build_program_machine(program,path,linker="ld",foreign_buffer_exports=EXPORTS)
        binary = path.read_bytes()
    require(row["ok"] and row["object_sha256"]==OBJECT and row["core_sha256"]==CORE
            and row["artifact_sha256"]==digest(binary)==SHARED and
            row["foreign_buffer_exports"]==[["call_loop",MAX_IN]],"loop artifact identity")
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
    r = invoke_byte_program(program,"call_loop",inputs,maximum_bytes=MAX_IN,timeout_ms=5000,
                            memory_bytes=256*1024*1024)
    require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"] and
            r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
            and r["runner_sha256"]==RUNNER and r["core_sha256"]==CORE and r["artifact_sha256"]==SHARED
            and r["build_receipt"]["object_sha256"]==OBJECT and r["abi_status"]==0 and r["core_status"]==code
            and r["arguments"]==outputs and r["stderr_sha256"]==digest(b""),"native child mismatch")
    return {k:r[k] for k in ("status","stdout_sha256","stderr_sha256","termination_confirmed",
        "returncode","execution_started","leader_termination_confirmed","runner_sha256","runner_source_unchanged",
        "artifact_sha256","core_sha256","abi_status","core_status")}


def observe(program,image,case,controlled):
    from hepta.hia_agent_buffers import reference_observation
    from hepta.hia_machine_elf import _reference_write_elf_object
    from hepta.hia_machine_object_selection import active_machine_object
    require(active_machine_object() is None,"unexpected object selector")
    inputs = case["inputs"]
    invocation = {"function":"call_loop","arguments":[{"bytes_hex":v.hex()} for v in inputs]}
    vm = reference_observation(program,invocation,EXPORTS,steps=STEP_LIMIT,heap=0)
    require(vm["status"]=="returned" and len(vm["values"])==1 and vm["ledger"]["steps"]<=STEP_LIMIT,
            "Core VM failure: "+case["name"])
    packed,scratch,out = image.run(*inputs)
    observed = [inputs[0],scratch,out]
    require(packed>>32==0 and vm["values"][0]==packed and
            [r["sha256"] for r in vm["buffers"]]==list(map(digest,observed)),"emulator vs VM")
    require(scratch==bytes(WORK),"scratch mismatch")
    if case["expected"] is not None:
        require(packed==case["expected"],"unexpected status in "+case["name"]+" got "+str(packed))
    row = {"name":case["name"],"frame_sha256":digest(inputs[0]),
           "input_lengths":list(map(len,inputs)),"vm_steps":vm["ledger"]["steps"],"core_status":packed,
           "vm_emulation_equal":True,"output_sha256":digest(out),"scratch_sha256":digest(scratch),
           "output_unchanged":out==inputs[2]}
    if "module" in case:
        row.update(source_sha256=digest(case["source"]),core_sha256=case["module"].sha256,
                   plan_sha256=digest(case["plan"]))
    else:
        row.update(edited_frame_of=case["base"])
    if packed:
        require(out==inputs[2],"partial commit")
    else:
        n = int.from_bytes(out[:8],"little")
        require(64<=n<=3816 and out[8+n:]==inputs[2][8+n:],"output frame")
        obj = out[8:8+n]
        code,functions,links,linked = inspect_elf(obj,case["items"])
        symbols = [{k:v for k,v in r.items() if k!="text_sha256"} for r in functions]
        relocations = [dict(offset=r["offset"],symbol=r["target"],type=4,addend=-4) for r in links]
        require(_reference_write_elf_object(code,symbols,relocations)==obj,"reference ET_REL differs")
        if case["name"]=="plain":
            require(digest(obj)=="641fc809232f913b28a1f595a98bf79f03e7ec813ecc1d291be8dd55649042a4",
                    "leaf object compatibility")
        row.update(functions=functions,text_bytes=len(code),text_sha256=digest(code),
                   object_sha256=digest(obj),object_bytes=n,relocations=links,
                   resolved_text_sha256=digest(linked),object_hex=obj.hex())
    if controlled:
        row["controlled_child"] = controlled_case(program,inputs,observed,packed)
    return row


def setup(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
            key.startswith(("HIA_","HEPTA_")) for key in os.environ),"use isolated Python without selectors")
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    root = args.checkout.resolve(strict=True)
    sys.path.extend(str(p.resolve(strict=True)) for p in (root,args.emulator_dir,getattr(args,"solver_dir",None)) if p)
    checkout(root)
    return root


def run(args):
    root = setup(args)
    source = read(HERE/"call_loop.hepta",SOURCE)
    import simulate
    tools = identities()
    program,image,receipt = build(source)
    controlled = args.action=="campaign" and args.controlled
    report = {"schema":"hia.external.call-loop.v1","checkout":CHECKOUT,"toolchain":tools,
              "controller":receipt,"emulator":image.identity,"vm_step_limit":STEP_LIMIT,
              "controlled_official_child":controlled,"whole_loop_smt_proved":False,
              "generated_target_invoked":False,"runtime_authority":False,"release_qualified":False,
              "default_enabled":False,"wire_sha256":WIRE}
    status = 0
    if args.action=="campaign":
        from hepta.hia_agent_assembly import assemble_program
        old = assemble_program(read(HERE.parent/"native-batch-object/batch_loop.hepta",
            "db65b43518cc4f01f4c93f212c06443d584b2fe82b92774b9f2fbba9f4a4d2c9"))
        require(old.sha256=="5f460d542a75579611bd30629f833e6d6db6a6d8dd046199086083189e486f16","old Core")
        current = {f["name"]:f for f in program.as_dict()["functions"]}
        changed = sorted(f["name"] for f in old.as_dict()["functions"] if f!=current.get(f["name"]))
        require(changed==["assemble_batch","batch_loop","elf_sections","stage_one"],"prior functions changed")
        files = capture()
        rows = fixed(files)
        result = [observe(program,image,row,controlled) for row in rows]
        require(len(rows)==25 and sum(r["core_status"]!=0 for r in result)==20,"case count")
        report.update(inputs=PINS,retained_functions=len(old.as_dict()["functions"])-len(changed),
                      host_refusals=host_controls(rows[0]),records=result,
                      summary={"cases":len(rows),"reference_writer_matches":5,"refused_output_unchanged":20,
                        "accepted_functions":sum(len(r.get("functions",[])) for r in result),
                        "relocations":sum(len(r.get("relocations",[])) for r in result),
                        "controlled_calls":len(rows) if controlled else 0,
                        "vm_peak_steps":max(r["vm_steps"] for r in result)})
        require(files==capture(),"fixtures changed")
    else:
        case = bind("inspect",read(args.source),read(args.plan))
        report.update(inspection=observe(program,image,case,False))
        if report["inspection"]["core_status"]!=0:
            status = 2
    require(tools==identities() and read(HERE/"call_loop.hepta",SOURCE)==source,"driver changed")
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
