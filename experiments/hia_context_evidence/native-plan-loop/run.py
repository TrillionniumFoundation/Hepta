"""Single borrowed-byte HIA invocation. Only the fixed campaign may use the official child runner."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
CHECKOUT = {"head":"0ef53ce37e3faf910b85c13d7d74c731cc16f481",
            "tree":"08ef1fea0410af5918d8a59e13a2706a6dd456aa","files":4555,
            "file_inventory_sha256":"2c964bbcd49a20bcf60449404814e1987cb05342c729d01ea32c193999c83079"}
SOURCE = "5343536829d444a1f61fde7dbcf0aa7e3d44f4a342ad01eb3c384b555b43bcf6"
CORE = "b4b9fdedf4a7b73cbeb1cc30fb81a619816696857b7a03b2bcbbcfdf480091fd"
OBJECT = "c072e04f07348100ab4c6c345f840d3d9e5fba9469b5220024ac422397a35153"
SHARED = "3d61ac4595174fddcb41a79e13a33193fa1fde4225afe5572dbc8c1c2e7c4d8e"
RUNNER = "52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
TRUSTED = {"../scalar-general/campaign.json":"03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
           "../scalar-general/allocate.py":"c0478d5cd23b5d74a4d2efa3f10e6568fc2432bb4d80929a4166b563d94b15d0",
           "../scalar-fallback/fallback.json":"102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f",
           "../explicit-native-plan/campaign.json":"c4dbff8467937d45c42a15994e37196597bdf750e5f00c4d91fec22cfe1df0ff",
           "../explicit-native-plan/pins.json":"845cc93dd5365a6777be2d31f7e34ad341caeba86646fe48ba3bd440f1cd3d65"}
EXPORTS = (("plan_loop",4800),)
STEP_LIMIT = 500000


def digest(raw):
    return sha256(raw).hexdigest()


def require(ok,msg):
    if not ok:
        raise ValueError(msg)


def unique(pairs):
    result = dict(pairs)
    require(len(result)==len(pairs),"duplicate JSON field")
    return result


def bundle(data):
    return (json.dumps(data,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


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
            "scripts":{f:digest((HERE/f).read_bytes()) for f in ("run.py","fixtures.py","simulate.py","wire.py")},
            "linker_sha256":digest(Path("/usr/bin/ld").read_bytes())}


def build(source):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import build_program_machine
    from simulate import Image
    require(digest(source)==SOURCE,"unreviewed plan loop")
    program = verify_program(assemble_program(source))
    require(program.sha256==CORE,"standalone loop Core changed")
    with TemporaryDirectory(prefix="loop-build-") as tmp:
        path = Path(tmp)/"program.so"
        row = build_program_machine(program,path,linker="ld",foreign_buffer_exports=EXPORTS)
        binary = path.read_bytes()
    require(row["ok"] and row["object_sha256"]==OBJECT and row["core_sha256"]==CORE
            and row["artifact_sha256"]==digest(binary)==SHARED and
            row["foreign_buffer_exports"]==[["plan_loop",4800]],"loop artifact identity")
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
    r = invoke_byte_program(program,"plan_loop",inputs,maximum_bytes=4800,timeout_ms=5000,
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
    from hepta.hia_machine_elf import write_elf_object
    from wire import WORK,OUT
    # Nonzero sentinels make untouched ranges observable on both success and refusal.
    inputs = [case["frame"],bytes([0xcc])*WORK,bytes([0xa5])*OUT]
    if case["trim"] is not None:
        i = case["trim"]
        inputs[i] = inputs[i][:-1]
    invocation = {"function":"plan_loop","arguments":[{"bytes_hex":v.hex()} for v in inputs]}
    vm = reference_observation(program,invocation,EXPORTS,steps=STEP_LIMIT,heap=0)
    require(vm["status"]=="returned" and len(vm["values"])==1 and vm["ledger"]["steps"]<=STEP_LIMIT,
            "Core VM failure")
    packed,scratch,out = image.run(*inputs)
    observed = [inputs[0],scratch,out]
    require(packed>>32==0 and vm["values"][0]==packed and
            [row["sha256"] for row in vm["buffers"]]==list(map(digest,observed)),"emulator vs VM")
    require(scratch==(bytes(WORK) if case["trim"] is None else inputs[1]),"scratch not scrubbed")
    if case.get("status") is not None:
        require(packed==case["status"],"unexpected loop status in "+case["name"])
    row = {"category":case["category"],"name":case["name"],"frame_sha256":digest(inputs[0]),
           "input_lengths":list(map(len,inputs)),"vm_steps":vm["ledger"]["steps"],"core_status":packed,
           "vm_emulation_equal":True,"output_sha256":digest(out),"scratch_sha256":digest(scratch),
           "output_unchanged":out==inputs[2]}
    if packed:
        require(out==inputs[2],"refusal committed output")
        if "reference_reason" in case:
            row["reference_reason"] = case["reference_reason"]
    else:
        n = int.from_bytes(out[:8],"little")
        require(1<=n<=644 and out[8+n:]==inputs[2][8+n:],"result framing")
        body = out[8:8+n]
        if case.get("expected") is not None:
            require(body==case["expected"],"reference bytes differ")
        obj = write_elf_object(body,[{"name":case["symbol"],"offset":0,"size":n,"global":True}],[])
        if "object_sha256" in case:
            require(digest(obj)==case["object_sha256"],"earlier ET_REL differs")
        row.update(symbol=case["symbol"],target_source_sha256=case["source_sha256"],
                   target_core_sha256=case["core_sha256"],text_hex=body.hex(),text_bytes=n,
                   text_sha256=digest(body),object_sha256=digest(obj))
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
    sys.path[:0] = [str(p.resolve(strict=True)) for p in (HERE,root,args.emulator_dir) if p]
    checkout(root)
    captures = {}
    def read(path,pin=None,limit=65536):
        require(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,"bounded input required")
        data = path.read_bytes()
        require(len(data)<=limit and (pin is None or pin==digest(data)),"input identity")
        captures[path] = data
        return data
    source = read(HERE/"plan_loop.hepta",SOURCE)
    import simulate,wire
    tools = identities()
    program,image,receipt = build(source)
    controlled = args.action=="campaign" and args.controlled
    report = {"schema":"hia.external.bounded-plan-loop.v1","checkout":CHECKOUT,"toolchain":tools,
              "controller":receipt,"emulator":image.identity,"vm_step_limit":STEP_LIMIT,
              "controlled_official_child":controlled,"whole_loop_smt_proved":False,
              "generated_target_invoked":False,"runtime_authority":False,"release_qualified":False,
              "default_enabled":False}
    from hepta.hia_agent_assembly import assemble_program
    status = 0
    if args.action=="campaign":
        frozen = {f:read(HERE/f,h,2<<20) for f,h in TRUSTED.items()}
        sys.path.append(str((HERE.parent/"scalar-general").resolve(strict=True)))
        import fixtures,allocate
        require(Path(allocate.__file__).resolve()==(HERE.parent/"scalar-general/allocate.py").resolve(),
                "reference emitter mismatch")
        def data(label):
            return json.loads(frozen["../"+label],object_pairs_hook=unique)
        first = data("scalar-general/campaign.json")
        old = data("explicit-native-plan/campaign.json")
        cores = {fn["name"]:fn for fn in program.as_dict()["functions"]}
        for name,pins in data("explicit-native-plan/pins.json").items():
            item = read(HERE.parent/"explicit-native-plan"/(name+".hepta"),pins["source"])
            pure = assemble_program(item)
            require(pure.as_dict()["functions"]==[cores[name]] and
                    old["helpers"][name]["validation"]["core_sha256"]==pure.sha256,
                    "embedded helper function changed")
        rows = fixtures.standard(first,data("scalar-fallback/fallback.json"),old)+fixtures.exercises(first)
        result = [observe(program,image,row,controlled) for row in rows]
        counts = Counter(r["category"] for r in result)
        require(len(rows)==143 and counts==dict(original=49,selected=47,boundary=2,rejected_plan=27,
                frame=15,length=3) and sum(r["core_status"]!=0 for r in result)==45,"corpus changed")
        report.update(inputs=TRUSTED,retained_helper_bodies=10,records=result,
                      transport_controls=fixtures.transport_controls(first),
                      summary={"cases":len(rows),"categories":dict(counts),"exact_bodies":98,
                        "earlier_object_matches":96,"refused_output_unchanged":45,
                        "controlled_calls":len(rows) if controlled else 0,
                        "vm_peak_steps":max(r["vm_steps"] for r in result),
                        "maximum_body_bytes":max(r.get("text_bytes",0) for r in result)})
    else:
        raw,packet = read(args.source),read(args.plan)
        candidate = assemble_program(raw)
        plan = json.loads(packet,object_pairs_hook=unique)
        case = {"name":plan["function"],"symbol":plan["function"],"category":"inspect",
                "source_sha256":digest(raw),"core_sha256":candidate.sha256,
                "frame":wire.pack(candidate,plan),"trim":None}
        report["inspection"] = observe(program,image,case,False)
        report["plan_file_sha256"] = digest(packet)
        if report["inspection"]["core_status"]!=0:
            status = 2
    require(tools==identities() and all(path.read_bytes()==v for path,v in captures.items()),"inputs changed")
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
