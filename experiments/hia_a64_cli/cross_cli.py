"""Run only the independently pinned, phone-produced Linux executables in an isolated directory."""
import argparse
from pathlib import Path
from struct import pack
import json
import os
import platform
import subprocess
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from cli_seed import need,pin,canonical,parse,HEADER,IMAGE
from cli_flow import recipe,report,rebuild,verify

EDIT = "45de4670f4a8f8a6301a6c5e5b3f1c92a318eace9695780a035042adf2988a11"
M3 = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
PART = "9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"
CROSS = "b661331ed7a02d0f725d6b2b44f3e08c82cbd86112234a862ca0b6299bc8ceb6"


def replay(s,doc,external):
    image,text = s.images["stage3"]
    data = HEADER+b"".join(text+pack("<3Q",len(image),row["elapsed_ns"],0)+text+image
                           for row in doc["generations"])+image
    need(parse(data)==(image,doc["generations"]) and pin(data)==doc["device"]["stdout_sha256"]
         and len(data)==doc["device"]["stdout_bytes"],"whole boot")
    raw = rebuild(s,doc["samples"],external)
    need(len(raw)==doc["suite"]["stream_bytes"] and pin(raw)==doc["suite"]["stream_sha256"],"phone stream")
    samples,exports = verify(s,raw)
    need(all(doc[k]==v for k,v in report(s,recipe(s)[0],samples,exports).items()),"full observations")
    return exports


def combined(s,work,compiler,products):
    from cli_cases import profile
    from tools.qualify_hia_selfhost_cli import inspect_executable
    artifacts = {}
    records = []
    timings = []

    def admit(key,data,expected):
        need(pin(data)==expected and key not in artifacts,"explicit image pin "+key)
        meta = inspect_executable(data)
        need(meta["machine"]=="EM_X86_64" and meta["interpreter"] is None and
             not meta["dynamic_loader"] and meta["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],
             "isolated static executable")
        file = work/key
        with file.open("xb") as f:
            f.write(data)
        file.chmod(0o500)
        artifacts[key] = meta

    def call(key,src,n,digest,reject=False):
        p = work/key
        identity = artifacts[key]["sha256"]
        need(pin(p.read_bytes())==identity,"producer before")
        begin = monotonic_ns()
        task = subprocess.run([p],cwd=work,input=src,capture_output=True,env={"PATH":"","LC_ALL":"C"},
                              timeout=30,close_fds=True)
        timings.append(monotonic_ns()-begin)
        data = task.stdout
        need(task.returncode==(2 if reject else 0) and not task.stderr and len(data)==n and pin(data)==digest
             and pin(p.read_bytes())==identity,"cross differential "+key+" "+pin(src))
        records.append([key,pin(src),task.returncode,n,pin(data)])
        return data

    # The host M3 anchor independently rebuilds every x86-64 product
    # before any phone-generated file is executed on Linux.
    admit("host",compiler,M3)
    external = {}
    x86 = (("x86-m3",628650,M3),("x86-cross",285974,CROSS),("x86-partition",64014,PART))
    for key,size,digest in x86:
        data = call("host",s.raw[key],size,digest)
        if products is not None:
            from_phone = products[key]
            need(from_phone==data,"same complete phone image")
            data = from_phone
        external[key] = data
        admit(key,data,digest)
    for key,size,digest in x86:
        need(call("x86-m3",s.raw[key],size,digest)==external[key],"native rebuild "+key)
    external["flat-m3"] = call("x86-m3",s.raw["flat-m3"],628108,
                              "b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96")
    variant = profile(s.subjects["edit1"])
    alt = call("host",variant,285974,EDIT)
    need(call("x86-m3",variant,285974,EDIT)==alt,"edited cross-compiler")
    admit("edited",alt,EDIT)
    for name,key,n,identity,cap,status,rc,size,digest,plain in s.rows:
        if name in s.subjects:
            tool = "edited" if key in ("edit1","edit2","edit3") else "x86-cross"
            got = call(tool,s.raw[name],size,digest)
            need(got==s.images[name][0],"all AArch64 bytes "+name)
        elif name.startswith("reader-"):
            call("x86-cross",s.raw[name],0,pin(b""),True)
        elif name.startswith("plan-"):
            external[name] = call("x86-partition",s.raw[name],size,digest)
    summary = dict(executables=artifacts,ordered=pin(canonical(records)),samples=timings,
                   calls={k:sum(row[0]==k for row in records) for k in artifacts})
    return summary,external


def load(root):
    sys.path.insert(0,str(root))
    from cli_cases import Schedule
    from plan import r
    r.inputs(root)
    return Schedule(root)


def main(args):
    root,compiler,source,output = (p.resolve() for p in vars(args).values())
    need(platform.system()=="Linux" and platform.machine()=="x86_64" and
         sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not output.exists() and not output.is_relative_to(root),"fresh isolated output")
    import run_cli
    doc = json.loads((source/"results.json").read_bytes())
    need(doc["schema"]=="hepta.hia.a64-cli.v1" and doc["sources"]==run_cli.sources() and
         doc["device"]["cleanup_confirmed"] is True and doc["device"]["pin_rechecked"] is True,
         "phone session completed")
    s = load(root)
    need((source/"tasks.json").read_bytes()==canonical(s.rows) and
         (source/"subjects.json").read_bytes()==canonical(s.docs),"same plan")
    output.mkdir(mode=0o700)
    from cli_flow import EXPORT
    products = {k:(source/"products"/k).read_bytes() for k in EXPORT}
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        observed,external = combined(s,Path(tmp),compiler.read_bytes(),products)
    need(not Path(tmp).exists() and pin(compiler.read_bytes())==M3 and replay(s,doc,external)==products,
         "hardware outputs and cleanup")
    observed.update(schema="hepta.hia.a64-cli-cross.v1",trial=pin(canonical(doc)),clean=True,
                    driver=pin(Path(__file__).read_bytes()))
    raw = canonical(observed)
    (output/"cross.json").write_bytes(raw)
    print("verified x86",observed["calls"],observed["ordered"],pin(raw),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","trial","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    main(parser.parse_args())
