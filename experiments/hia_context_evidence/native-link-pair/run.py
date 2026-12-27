"""One fixed-source HIA call constructs both objects, the linker packet, and the complete image."""
from argparse import ArgumentParser
from collections import Counter
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cases import CAP,PINS,bundle,capture,digest,read,require,tests

CHECKOUT = {"head":"9628db1b819d5b7c1d2ea5fdb2836c347795802a",
            "tree":"3ebe6be0cb2ca01acc51ec17948ee789435dc85d","files":4604,
            "file_inventory_sha256":"93c696233fdc50e50dbf1175f5b469d5bea9e2203e77cc5f1770144a4038b6cc"}
PARTS = {
    "scalar_module_object.hepta":("719f45ae43ffade84f94c86e496e9fa2db2b22394838b726d703d8ed210473a6",
                                   "376ed616cc551ef17eb213452e8e67df1b12462fd3b3310c4d8dde1b9f30dc82",""),
    "elf_static_linker.hepta":("39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f",
                               "3577df494e5b52e9ca5230cd6f42003e1868775c0db7d5d6335b39ece3ef8ced","link_")}
CASES = "927fd7df3dc975cf18fc4be6f96012a953e299de0c801c4a575a87d2b42150ec"
SOURCE = "988e849cf44a21ed3da368f47a8be773c2ff60ef74aec8ae68c675795aa9569f"
CORE = "8328de821042c5a97f3cc56d3c6eb595c17f1f160761af1a2084abd805119b27"
OBJECT = "11065da04c919f8c8f2e94a5ef39e92785e09a3fb1f981f80c2fefccd5aba7f9"
SHARED = "1d667f577b5469d7299b72a4630cc1e34adb22e06f1ca44df11a664898615e97"
RUNNER = "52a975fe783e211b6602aee175d3a7db51aad5e59cb19a4189f69e22fa78a65f"
TEXT = "dbae2208c536768ad3b9f79584eff4b935059be2d038d9a2c7c80165f4b8580a"
EXPORTS = (("pair",CAP),)
STEPS,HEAP = 5_000_000,32<<20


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
        "hepta/hia_program_runtime.py","hepta/hia_scalar_modules.py"))==CHECKOUT,"checkout inventory")


def setup(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and not any(
            key.startswith(("HIA_","HEPTA_")) for key in os.environ),"use isolated Python without selectors")
    os.environ.update({"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    root = args.checkout.resolve(strict=True)
    sys.path.extend(str(p.resolve(strict=True)) for p in (root,getattr(args,"solver_dir",None),
                    getattr(args,"elf_dir",None)) if p)
    checkout(root)
    read(HERE/"cases.py",CASES)
    return root


def parts(root):
    from hepta.hia_agent_assembly import assemble_program
    for filename,(pin,core,prefix) in PARTS.items():
        src = read(root/"examples"/"hia_bootstrap"/filename,pin)
        program = assemble_program(src)
        require(program.sha256==core,"original module or linker Core")
        yield filename,program,src,prefix


def assemble(root):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    src = read(HERE/"pair.hepta",SOURCE)
    funcs,owners = {},{}
    for filename,original,raw,prefix in parts(root):
        # The only rewrite inside the two trusted owners is alpha-renaming linker function labels.
        src += re.sub(rb"\bf[0-9]+\b",lambda m:prefix.encode()+m[0],raw.split(b"\n",1)[1])
        old = original.as_dict()["functions"]
        for f in old:
            f["name"] = prefix+f["name"]
            for block in f["blocks"]:
                for op in block["ops"]:
                    if op["op"]=="call":
                        op["attrs"]["function"] = prefix+op["attrs"]["function"]
            require(f["name"] not in funcs,"component function collision")
            funcs[f["name"]] = f
        owners[filename] = dict(source_sha256=digest(raw),original_core_sha256=original.sha256,
                                prefix=prefix,unchanged_bodies=len(old))
    checked = verify_program(assemble_program(src))
    functions = checked.as_dict()["functions"]
    require(checked.sha256==CORE and len(functions)==98 and len(funcs)==85 and
            {f["name"]:f for f in functions if f["name"] in funcs}==funcs,"component identity")
    return checked,dict(core_sha256=CORE,source_sha256=SOURCE,composed_source_sha256=digest(src),functions=98,
                        inherited_bodies=85,owners=owners,controller_functions=13)


def vm_case(p,c):
    from hepta.hia_agent_buffers import reference_observation
    args = c["arguments"]
    invocation = {"function":"pair","arguments":[{"bytes_hex":arg.hex()} for arg in args]}
    vm = reference_observation(p,invocation,EXPORTS,steps=STEPS,heap=HEAP)
    require(vm["status"]=="returned" and vm["values"]==[c["status"]]
            and [x["sha256"] for x in vm["buffers"][:2]]==list(map(digest,args[:2])),"reference result")
    ledger = vm["ledger"]
    resources = ledger["resources"]
    require(not any(resources[k] for k in ("live_bytes","live_owners","live_local_loans","live_chains"))
        and resources["allocations"]==resources["frees"] and resources["loans_started"]==resources["loans_ended"],
        "VM ownership ledger")
    out = vm["buffers"][2]["sha256"]
    require((out==digest(args[2]))==bool(c["status"]),"VM publication")
    return dict(output_sha256=out,vm_steps=ledger["steps"],vm_resources=resources)


def native_case(p,c):
    from hepta.hia_native_byte_runner import invoke_byte_program
    args = c["arguments"]
    r = invoke_byte_program(p,"pair",args,maximum_bytes=CAP,timeout_ms=5000,memory_bytes=256<<20)
    receipt = r["build_receipt"]
    require(r["status"]=="returned" and r["execution_started"] and r["termination_confirmed"]
            and r["leader_termination_confirmed"] and r["returncode"]==0 and r["runner_source_unchanged"]
            and r["runner_sha256"]==RUNNER and r["core_sha256"]==CORE and r["artifact_sha256"]==SHARED
            and receipt["object_sha256"]==OBJECT and receipt["machine_text_sha256"]==TEXT
            and receipt["foreign_buffer_exports"]==[["pair",CAP]] and r["abi_status"]==0
            and r["core_status"]==c["status"] and r["arguments"][:2]==args[:2]
            and r["stderr_sha256"]==digest(b""),"bounded native controller mismatch: "+c["name"])
    out = r["arguments"][2]
    child = {k:r[k] for k in ("status","stdout_sha256","stderr_sha256","termination_confirmed",
        "returncode","execution_started","leader_termination_confirmed","runner_sha256","runner_source_unchanged",
        "artifact_sha256","core_sha256","abi_status","core_status")}
    result = dict(output_sha256=digest(out),controlled_child=child)
    if c["status"]:
        require(out==args[2],"refusal published data")
    else:
        size = int.from_bytes(out[:8],"little")
        extent = int.from_bytes(out[8:16],"little")
        end = 16+size+extent
        require(extent==4096 and 1077<=size<=8245 and end<=CAP and out[end:]==args[2][end:],"result envelope")
        result.update(packet_hex=out[16:16+size].hex(),image_hex=out[16+size:end].hex())
    return result


def run(args):
    root = setup(args)
    from hepta.hia_scalar_modules import module_packet
    from hepta.hia_native_byte_runner import _runner_identity
    p,receipt = assemble(root)
    require(_runner_identity()==RUNNER,"official child identity")
    inputs = capture()
    corpus = tests(inputs,module_packet)
    tools = {"run.py":digest(read(HERE/"run.py")),"cases.py":CASES}
    rows = []
    for c in corpus:
        name = c["name"]
        row = dict(name=name,core_status=c["status"],input_lengths=list(map(len,c["arguments"])),
                   inputs_sha256=list(map(digest,c["arguments"])),output_unchanged=bool(c["status"]))
        if args.controlled:
            row.update(native_case(p,c))
        else:
            row.update(vm_case(p,c))
        rows.append(row)
        if args.verbose:
            print(name,row["core_status"],file=sys.stderr,flush=True)
    report = dict(schema="hia.external.typed-pair.v1",checkout=CHECKOUT,inputs=PINS,controller=receipt,
                  scripts=tools,controlled_official_child=args.controlled,records=rows,
                  status_counts=dict(Counter(r["core_status"] for r in rows)),
                  generated_target_invoked=False,whole_loop_smt_proved=False,release_qualified=False,
                  runtime_authority=False,default_enabled=False)
    if args.controlled:
        report.update(native=dict(runner_sha256=RUNNER,artifact_sha256=SHARED,machine_text_sha256=TEXT,
            object_sha256=OBJECT,timeout_ms=5000,memory_bytes=256<<20,linker_sha256=digest(Path("/usr/bin/ld").read_bytes())))
    else:
        report.update(vm=dict(max_steps=STEPS,max_heap_bytes=HEAP))
    require(capture()==inputs and _runner_identity()==RUNNER and digest(read(HERE/"run.py"))==tools["run.py"],
            "scripts changed")
    read(HERE/"pair.hepta",SOURCE)
    read(HERE/"cases.py",CASES)
    checkout(root)
    return report


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",required=True,type=Path)
    cli.add_argument("--controlled",action="store_true")
    cli.add_argument("--verbose",action="store_true")
    sys.stdout.buffer.write(bundle(run(cli.parse_args())))
