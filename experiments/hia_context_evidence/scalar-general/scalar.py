"""Offline opt-in plan proposal, explicit assembly and independent proof. Never executes output."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FROZEN = {"head":"3f622aba742181d329ff87e59e1868bad097c658",
          "tree":"23a07778528b1cc5f78b0940c1c3b2f848bc3617","files":4564,
          "file_inventory_sha256":"4b4794a1a47d2d194e06fab7ba9886c75480186ab8f6b02560a53da56af6127b"}
WEIGHTED = "91086f9ade3e59a722b2a5f08ef6140d9689fc18c023fb518303a6a91bf95670"
FLAGS = ["-m","elf_x86_64","-shared","-z","defs","-z","noexecstack","-z","relro",
         "-z","now","--build-id=none","--hash-style=both"]
ENV = {"PATH":"/usr/bin:/bin","LC_ALL":"C","GIT_NO_LAZY_FETCH":"1",
       "GIT_NO_REPLACE_OBJECTS":"1","GIT_OPTIONAL_LOCKS":"0"}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def wire(value):
    return (json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()


def unique(pairs):
    result = dict(pairs)
    require(len(pairs)==len(result),"duplicate JSON key")
    return result


def read(path, limit=1<<20):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,"expected bounded file")
    data = path.read_bytes()
    require(len(data)<=limit,"file exceeds budget")
    return data


def clean(root):
    def git(*args):
        return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects","-C",str(root),*args],
                                       env=ENV,text=True,timeout=20).strip()
    require(git("rev-parse","--show-toplevel")==str(root) and git("rev-parse","HEAD")==FROZEN["head"]
            and git("rev-parse","HEAD^{tree}")==FROZEN["tree"] and not git("status","--porcelain"),
            "clean exact 3f622ab checkout required")


def check_inventory():
    from tools.qualify_hia_capability_trace import checkout_identity
    actual = checkout_identity(FROZEN["head"],required_sources=(
        "hepta/hia_agent_assembly.py","hepta/hia_safe_core.py","hepta/hia_safe_core_x64.py",
        "hepta/hia_safe_core_leaf_elf.py","hepta/hia_machine_elf.py"))
    require(actual==FROZEN,"actual raw source inventory differs")


def tools():
    from hepta.hia_safe_core import _solver_identity
    import z3 as z
    result = {"solver":_solver_identity(z)}
    for name in ("ld","objdump"):
        path = Path("/usr/bin")/name
        version = subprocess.check_output([path,"--version"],env=ENV,timeout=5,text=True).splitlines()[0]
        require(version.startswith("GNU "),"GNU binutils required")
        result[name] = {"version":version,"sha256":digest(path.read_bytes())}
    result["sources"] = {name:digest((HERE/name).read_bytes()) for name in
                         ("scalar.py","allocate.py","prove.py","campaign.py","fixtures.py")}
    return result


def link(obj):
    with TemporaryDirectory(prefix="hia-u64-link-") as folder:
        work = Path(folder)
        (work/"input.o").write_bytes(obj)
        subprocess.run(["/usr/bin/ld",*FLAGS,"input.o","-o","result.so"],cwd=folder,env=ENV,
                       check=True,capture_output=True,timeout=10)
        require((work/"input.o").read_bytes()==obj,"link input changed")
        return read(work/"result.so",8<<20)


def pack(program, data):
    from hepta.hia_machine_elf import write_elf_object
    name = program.as_dict()["functions"][0]["name"]
    symbol = {"name":name,"offset":0,"size":len(data),"global":True}
    return write_elf_object(data,[symbol],[])


def build(program, plan):
    from allocate import emit
    from prove import prove
    body,peak = emit(program,plan)
    obj = pack(program,body)
    shared = link(obj)
    proof,queries = prove(program,obj,shared)
    require(proof["image_binding"]["linked_text_sha256"]==digest(body),"linked body changed")
    row = {"plan_sha256":digest(wire(plan)),"peak_live_registers":peak,"text_hex":body.hex(),
           "object_bytes":len(obj),"image_bytes":len(shared),"proof":proof}
    return row,obj,shared,queries


def recheck(raw):
    """Reverify every retained pair without the allocator, emitter or linker."""
    import base64
    import zlib
    from hepta.hia_agent_assembly import assemble_program
    from prove import prove
    doc = json.loads(raw,object_pairs_hook=unique)
    require(doc["schema"]=="hia.external.u64-register-campaign.v1" and doc["checkout"]==FROZEN,
            "report identity")
    cases = doc["cases"]
    catalog = "".join(f'{r["case"]} {r["source_sha256"]}\n' for r in cases).encode()
    require(digest(catalog)=="e03a12cd82c60d4152b02b05a8ac7b0c8d507954c285b2067c349e5096234324",
            "case manifest changed")
    checks = 0
    for case in cases:
        source = case["source"].encode()
        p = assemble_program(source)
        require(digest(source)==case["source_sha256"] and p.canonical_bytes==case["canonical_core"].encode(),
                "canonical Core differs")
        obj = bytes.fromhex(case["object_hex"])
        inflater = zlib.decompressobj()
        image = inflater.decompress(base64.b64decode(case["image_zlib_base64"],validate=True),65537)
        row = case["assessment"]
        require(inflater.eof and not inflater.unused_data and len(image)<=65536 and
                len(image)==row["image_bytes"] and len(obj)==row["object_bytes"],"bad retained pair")
        proof,_ = prove(p,obj,image)
        require(proof==row["proof"] and digest(bytes.fromhex(row["text_hex"]))==
                proof["image_binding"]["linked_text_sha256"],"artifact proof differs")
        checks += len(proof["checks"])
    return dict(schema="hia.external.u64-recheck.v1",report_sha256=digest(raw),
                pairs=len(cases),obligations=checks,emitted=False,linked=False)


def run(args):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and
            not any(k.startswith(("HEPTA_","HIA_")) for k in os.environ),"use isolated -I -B without selectors")
    root = args.checkout.resolve(strict=True)
    os.environ.update(ENV)
    clean(root)
    if args.solver_dir:
        sys.path.insert(0,str(args.solver_dir.resolve(strict=True)))
    sys.path[:0] = [str(root),str(HERE)]
    check_inventory()
    before = tools()
    from hepta.hia_agent_assembly import assemble_program
    saved = {}
    captures = {}
    def take(path, limit=1<<20):
        data = read(path,limit)
        captures[path] = data
        return data
    if args.command=="recheck":
        result = recheck(take(args.report,2<<20))
    elif args.command=="campaign":
        import campaign
        weighted = take(args.weighted)
        require(digest(weighted)==WEIGHTED,"six-target weighted fixture changed")
        result = campaign.run(weighted,build,pack,link)
    else:
        raw = take(args.source)
        program = assemble_program(raw)
        if args.command=="propose":
            from allocate import propose
            result = propose(program,inline=not args.register_constants,source_order=args.source_order)
        elif args.command=="build":
            plan = json.loads(take(args.plan),object_pairs_hook=unique)
            result,obj,image,queries = build(program,plan)
            result.update(source_sha256=digest(raw))
            saved = {"input.hepta":raw,"plan.json":wire(plan),"program.o":obj,"program.so":image}
            for index,query in enumerate(queries):
                saved[f"obligation-{index}.smt2"] = query
        else:
            from prove import prove
            result,_ = prove(program,take(args.object,8<<20),take(args.image,8<<20))
            result = {"source_sha256":digest(raw),"proof":result}
    if args.command!="propose":
        result.update(checkout=FROZEN,toolchain=before,executed=False,default_enabled=False)
    require(all(path.read_bytes()==raw for path,raw in captures.items()) and tools()==before,
            "an input or tool changed during validation")
    check_inventory()
    clean(root)
    if args.command=="build" and args.out:
        dest = args.out.absolute()
        require(dest.resolve()==dest and root not in dest.parents and dest!=root,"fresh external directory required")
        dest.mkdir(mode=0o700,exist_ok=False)
        for name,data in {**saved,"receipt.json":wire(result)}.items():
            with (dest/name).open("xb") as stream:
                stream.write(data)
            (dest/name).chmod(0o600)
            require((dest/name).read_bytes()==data,"saved file differs")
    return result


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--checkout",required=True,type=Path)
    parser.add_argument("--solver-dir",type=Path,help="optional existing z3-solver installation root")
    subs = parser.add_subparsers(dest="command",required=True)
    for action in ("propose","build","verify","campaign","recheck"):
        cmd = subs.add_parser(action)
        if action=="recheck":
            cmd.add_argument("report",type=Path)
            continue
        if action!="campaign":
            cmd.add_argument("source",type=Path)
        if action=="propose":
            cmd.add_argument("--register-constants",action="store_true")
            cmd.add_argument("--source-order",action="store_true")
        elif action=="build":
            cmd.add_argument("--plan",type=Path,required=True)
            cmd.add_argument("--out",type=Path)
        elif action=="verify":
            cmd.add_argument("--object",type=Path,required=True)
            cmd.add_argument("--image",type=Path,required=True)
        else:
            cmd.add_argument("--weighted",type=Path,default=HERE.parent/"six-targets/weighted.hepta")
    sys.stdout.buffer.write(wire(run(parser.parse_args())))
