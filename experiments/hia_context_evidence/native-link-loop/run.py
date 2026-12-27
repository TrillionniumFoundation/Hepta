"""Build a fixed ET_REL-to-text controller. Only the test corpus may use the official native child."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import WORK,OUT,PINS,bundle,capture,digest,inputs,read,require,tests
MAX_IN = WORK

CHECKOUT = {"head":"9628db1b819d5b7c1d2ea5fdb2836c347795802a",
            "tree":"3ebe6be0cb2ca01acc51ec17948ee789435dc85d","files":4604,
            "file_inventory_sha256":"93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"}
SOURCE = "cc2739a248319045c8eca7224f23002100669b494123b794aca3ec8e2d2b7075"
CORE = "5314419e3123b37a136d5bc687062b5a937070f0aa7a3318fc543907cd9f92b1"
OBJECT = "2bf88e2565bf5b2fbe84e6c2cc1a6a8693356b949958650e0a68d4e69c83ec98"
SHARED = "0ddb2ca80eaeb6ae6526b83aa4392e00aeabe72264d2a0a81262fdeb2617278c"
RUNNER = "52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
EXPORTS = (("link_loop",MAX_IN),)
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
            "scripts":{f:digest((HERE/f).read_bytes()) for f in ("run.py","cases.py","simulate.py")},
            "linker_sha256":digest(Path("/usr/bin/ld").read_bytes())}


def build(source):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import build_program_machine
    from simulate import Image
    require(digest(source)==SOURCE,"unreviewed link loop")
    program = verify_program(assemble_program(source))
    require(program.sha256==CORE,"standalone loop Core changed")
    with TemporaryDirectory(prefix="loop-build-") as tmp:
        path = Path(tmp)/"program.so"
        row = build_program_machine(program,path,linker="ld",foreign_buffer_exports=EXPORTS)
        binary = path.read_bytes()
    require(row["ok"] and row["object_sha256"]==OBJECT and row["core_sha256"]==CORE
            and row["artifact_sha256"]==digest(binary)==SHARED and
            row["foreign_buffer_exports"]==[["link_loop",MAX_IN]],"loop artifact identity")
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
    r = invoke_byte_program(program,"link_loop",inputs,maximum_bytes=MAX_IN,timeout_ms=5000,
                            memory_bytes=256*1024*1024)
    require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"] and
            r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
            and r["runner_sha256"]==RUNNER and r["core_sha256"]==CORE and r["artifact_sha256"]==SHARED
            and r["build_receipt"]["object_sha256"]==OBJECT and r["abi_status"]==0 and r["core_status"]==code
            and r["arguments"]==outputs and r["stderr_sha256"]==digest(b""),"native child mismatch")
    return {k:r[k] for k in ("status","stdout_sha256","stderr_sha256","termination_confirmed",
        "returncode","execution_started","leader_termination_confirmed","runner_sha256","runner_source_unchanged",
        "artifact_sha256","core_sha256","abi_status","core_status")}


def setup(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
            key.startswith(("HIA_","HEPTA_")) for key in os.environ),"use isolated Python without selectors")
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    root = args.checkout.resolve(strict=True)
    sys.path.extend(str(p.resolve(strict=True)) for p in (root,args.emulator_dir,getattr(args,"solver_dir",None)) if p)
    checkout(root)
    return root


def observe(program,image,case,controlled):
    from hepta.hia_agent_buffers import reference_observation
    args = case["inputs"]
    invocation = {"function":"link_loop","arguments":[{"bytes_hex":v.hex()} for v in args]}
    vm = reference_observation(program,invocation,EXPORTS,steps=STEP_LIMIT,heap=0)
    require(vm["status"]=="returned" and len(vm["values"])==1 and vm["ledger"]["steps"]<=STEP_LIMIT,
            "Core VM failure: "+case["name"])
    code,scratch,out = image.run(*args)
    observed = [args[0],scratch,out]
    require(code>>32==0 and vm["values"][0]==code and
            [r["sha256"] for r in vm["buffers"]]==list(map(digest,observed)),"emulator vs VM")
    require(scratch==(args[1] if code==1 else bytes(WORK)),"scratch cleanup")
    if case["status"] is not None:
        require(code==case["status"],"unexpected status "+case["name"]+" got "+str(code))
    row = {"name":case["name"],"category":case["category"],"object_sha256":digest(args[0]),
           "input_lengths":list(map(len,args)),"vm_steps":vm["ledger"]["steps"],"core_status":code,
           "vm_emulation_equal":True,"output_sha256":digest(out),"scratch_sha256":digest(scratch),
           "output_unchanged":out==args[2]}
    if code:
        require(out==args[2],"refusal changed output")
    else:
        size = int.from_bytes(out[:8],"little")
        require(1<=size<=2576 and out[8+size:]==args[2][8+size:],"result frame")
        text = out[8:8+size]
        if "expected" in case:
            require(text==case["expected"],"linked text differs from prior model or GNU result")
        row.update(text_bytes=size,text_sha256=digest(text),text_hex=text.hex())
    if controlled:
        row["controlled_child"] = controlled_case(program,args,observed,code)
    return row


def run(args):
    root = setup(args)
    source = read(HERE/"link_loop.hepta",SOURCE)
    import simulate
    tools = identities()
    program,image,receipt = build(source)
    controlled = args.action=="campaign" and args.controlled
    report = {"schema":"hia.external.link-loop.v1","checkout":CHECKOUT,"toolchain":tools,
              "controller":receipt,"emulator":image.identity,"vm_step_limit":STEP_LIMIT,
              "controlled_official_child":controlled,"whole_loop_smt_proved":False,
              "generated_target_invoked":False,"runtime_authority":False,"release_qualified":False,
              "default_enabled":False,"output_kind":"resolved .text bytes"}
    status = 0
    if args.action=="campaign":
        from hepta.hia_agent_assembly import assemble_program
        sources = capture()
        old = assemble_program(sources["../native-call-object/call_loop.hepta"])
        require(old.sha256=="71d9a63aaa7d7551cd6c04e89d724ada376b07aeeec3c7983baa2e563108f307","old Core")
        current = {f["name"]:f for f in program.as_dict()["functions"]}
        same = sorted(f["name"] for f in old.as_dict()["functions"] if f==current.get(f["name"]))
        require(same==["align_word","elf_header","elf_sections","fetch","peek","poke","section","section_names"],
                "shared canonical helpers")
        cases = tests(sources)
        rows = [observe(program,image,row,controlled) for row in cases]
        require(len(rows)==89 and sum(r["core_status"]==0 for r in rows)==37,"fixed corpus extent")
        report.update(inputs=PINS,shared_functions=same,records=rows,
                      summary={"cases":len(rows),"exact_bodies":37,"unchanged_on_rejection":52,
                               "controlled_calls":len(rows) if controlled else 0,
                               "vm_peak_steps":max(r["vm_steps"] for r in rows)})
        require(capture()==sources,"fixture changed")
    else:
        raw = read(args.object)
        require(1<=len(raw)<=4096,"object exceeds byte ABI")
        row = dict(name="object",category="inspect",inputs=inputs(raw),status=None)
        report["inspection"] = observe(program,image,row,False)
        if report["inspection"]["core_status"]!=0:
            status = 2
    require(tools==identities() and read(HERE/"link_loop.hepta",SOURCE)==source,"driver changed")
    checkout(root)
    sys.stdout.buffer.write(bundle(report))
    return status


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--emulator-dir",type=Path)
    sub = cli.add_subparsers(dest="action",required=True)
    sub.add_parser("campaign").add_argument("--controlled",action="store_true")
    sub.add_parser("inspect").add_argument("object",type=Path)
    raise SystemExit(run(cli.parse_args()))
