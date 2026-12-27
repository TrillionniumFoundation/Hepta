"""Explicit HIA helper experiment. Candidate bytes are never loaded or executed."""
from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FROZEN = {"head":"0ef53ce37e3faf910b85c13d7d74c731cc16f481",
          "tree":"08ef1fea0410af5918d8a59e13a2706a6dd456aa","files":4555,
          "file_inventory_sha256":"2c964bbcd49a20bcf60449404814e1987cb05342c729d01ea32c193999c83079"}
PINS = {
    "pins.json":"845cc93dd5365a6777be2d31f7e34ad341caeba86646fe48ba3bd440f1cd3d65",
    "../scalar-general/campaign.json":"03e60ac1a8361910850557dbbcacb89f98438e2769e1b5fb7e9d2dac91b901be",
    "../scalar-general/allocate.py":"c0478d5cd23b5d74a4d2efa3f10e6568fc2432bb4d80929a4166b563d94b15d0",
    "../scalar-compare/machine.py":"985d120aca6f5101c0978220fd3fc6b3439cbbd1ffa62a4c3932a93d2341e754",
    "../scalar-compare/arithmetic.py":"6cb2a4532f6a02a25cbeddfdae56bfe9c6f47718bb86d5ce31200c599c3559be",
    "../scalar-fallback/fallback.json":"102ac8db48045565d0b8512f4b9600ae3a743f296c4cbe9c72762dfcd27b699f",
}


def check(ok,msg):
    if not ok:
        raise ValueError(msg)


def digest(raw):
    return sha256(raw).hexdigest()


def wire(value):
    return (json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+"\n").encode()


def unique(fields):
    result = dict(fields)
    check(len(result)==len(fields),"duplicate JSON key")
    return result


def checkout(root):
    def git(*args):
        return subprocess.check_output(["git","--no-optional-locks","--no-replace-objects","-C",str(root),*args],
                                       timeout=20,text=True).strip()
    check(git("rev-parse","--show-toplevel")==str(root) and git("rev-parse","HEAD")==FROZEN["head"]
          and git("rev-parse","HEAD^{tree}")==FROZEN["tree"] and not git("status","--porcelain"),"checkout drift")
    from tools.qualify_hia_capability_trace import checkout_identity
    check(checkout_identity(FROZEN["head"],required_sources=("hepta/hia_agent_assembly.py",
          "hepta/hia_program_native.py","hepta/hia_safe_core.py","hepta/hia_safe_core_loaded.py",
          "hepta/hia_native_differential.py","hepta/hia_machine_elf.py"))==FROZEN,"raw inventory")


def identities():
    from hepta.hia_safe_core import _solver_identity
    import z3
    files = ("run.py","native.py","spec.py","driver.py","exercise.py")
    return {"scripts":{f:digest((HERE/f).read_bytes()) for f in files},"solver":_solver_identity(z3),
            "objdump_sha256":digest(Path("/usr/bin/objdump").read_bytes()),
            "ld_sha256":digest(Path("/usr/bin/ld").read_bytes())}


def inspect(raw,plan,invoke):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_elf import write_elf_object
    import driver
    program = assemble_program(raw)
    text,values = driver.emit(program,plan,invoke)
    name = program.as_dict()["functions"][0]["name"]
    obj = write_elf_object(text,[{"name":name,"offset":0,"size":len(text),"global":True}],[])
    peak = max(sum(r["location"]!=16 and r["first"]<=t<r["last_use"] for r in values)
               for t in range(len(plan["steps"])+1))
    return {"function":name,"source_sha256":digest(raw),"core_sha256":program.sha256,
            "plan_sha256":digest(wire(plan)),"text_hex":text.hex(),"text_sha256":digest(text),
            "object_hex":obj.hex(),"object_sha256":digest(obj),"lifetime_sha256":digest(wire(values)),
            "values":values,"peak_registers":peak,"accepted_in_experiment":True}


def run(args):
    check(sys.flags.isolated and sys.dont_write_bytecode and __debug__ and
          not any(key.startswith(("HEPTA_","HIA_")) for key in os.environ),"require -I -B without selectors")
    os.environ.update({"LC_ALL":"C","PATH":"/usr/bin:/bin","GIT_NO_LAZY_FETCH":"1",
                       "GIT_OPTIONAL_LOCKS":"0","GIT_NO_REPLACE_OBJECTS":"1"})
    root = args.checkout.resolve(strict=True)
    sys.path[:0] = [str(p.resolve(strict=True)) for p in (HERE,root,args.solver_dir) if p]
    checkout(root)
    before = identities()
    captured = {}
    def read(path,pin=None,limit=65536):
        check(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,"bounded file required")
        raw = path.read_bytes()
        check(len(raw)<=limit and (pin is None or digest(raw)==pin),"bad input binding")
        captured[path] = raw
        return raw
    frozen = {name:read(HERE/name,pin,2<<20) for name,pin in PINS.items()
              if args.action=="campaign" or name=="pins.json"}
    pins = json.loads(frozen["pins.json"],object_pairs_hook=unique)
    sources = {name:read(HERE/(name+".hepta"),bindings["source"]) for name,bindings in pins.items()}
    images = {name:item["image"] for name,item in pins.items()}
    check(len(images)==10 and len(set(images.values()))==10,"helper inventory")
    if args.action=="inspect":
        raw = read(args.source)
        plan = json.loads(read(args.plan),object_pairs_hook=unique)
    elif args.action=="campaign":
        first = json.loads(frozen["../scalar-general/campaign.json"],object_pairs_hook=unique)
        second = json.loads(frozen["../scalar-fallback/fallback.json"],object_pairs_hook=unique)
        sys.path[:0] = [str((HERE.parent/sub).resolve(strict=True)) for sub in ("scalar-general","scalar-compare")]
    import native,driver
    static = args.action=="prove"
    report = {"schema":"hia.external.native-u64-plan-components.v1","checkout":FROZEN,"toolchain":before,
              "inputs":{k:digest(v) for k,v in frozen.items()},"action":args.action,
              "helpers_invoked":not static,"generated_target_invoked":False,"release_qualified":False,
              "runtime_authority":False,"default_enabled":False}
    status = 0
    with native.session(sources,images,static=static) as (invoke,helpers,controls):
        report.update(helpers=helpers,static_rule_controls=controls)
        if args.action=="inspect":
            try:
                report["artifact"] = inspect(raw,plan,invoke)
            except driver.Refusal as error:
                report["artifact"] = {"accepted_in_experiment":False,"reason":str(error),
                                      "source_sha256":digest(raw),"plan_sha256":digest(wire(plan))}
                status = 2
        elif args.action=="campaign":
            import exercise,allocate,arithmetic,machine
            for module,base in ((allocate,"scalar-general"),(arithmetic,"scalar-compare"),(machine,"scalar-compare")):
                check(Path(module.__file__).resolve()==(HERE.parent/base/(module.__name__+".py")).resolve(),
                      "unexpected comparison module")
            report.update(exercise.trials(first["cases"],second["cases"],invoke,inspect))
    if not static:
        check(all(h["resources_closed"] and h["loaded"]["same_before_and_after"] for h in helpers.values()),
              "incomplete binding")
        report["total_calls"] = sum(h["invocations"] for h in helpers.values())
    check(before==identities() and all(p.read_bytes()==original for p,original in captured.items()),
          "a tool or input changed")
    checkout(root)
    sys.stdout.buffer.write(wire(report))
    return status


if __name__=="__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--checkout",type=Path,required=True)
    cli.add_argument("--solver-dir",type=Path)
    sub = cli.add_subparsers(dest="action",required=True)
    sub.add_parser("prove")
    sub.add_parser("campaign")
    single = sub.add_parser("inspect")
    single.add_argument("source",type=Path)
    single.add_argument("plan",type=Path)
    raise SystemExit(run(cli.parse_args()))
