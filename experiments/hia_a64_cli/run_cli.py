"""Source boot, three bare generations and standalone ARM64 compiler/encoder qualification."""
import argparse
import json
from pathlib import Path
import sys
import tempfile
from time import monotonic_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import cli_seed as cold
import cli_flow as flow
from cli_seed import pin,need,canonical

FILES = ("boot.sh","cli.py","cli_seed.py","cli_cases.py","cli_flow.py","run_cli.py")


def sources():
    return {**{k:pin((HERE/k).read_bytes()) for k in FILES},
            **{"prior/"+k:pin(v) for k,v in cold.boot.sources().items()}}


def workload(tmp,s,doc,invoke,target,remove,bind,raw):
    seed,doc["generations"] = cold.parse(raw)
    need(seed==s.images["stage3"][0],"interpreted and native CLI byte identity")
    files,outputs = flow.recipe(s)
    folder = tmp/"suite"
    folder.mkdir(mode=0o700)
    for key,data in files.items():
        (folder/key).write_bytes(data)
    work = target+"/suite"
    stats = doc["suite"] = dict(controls={})

    def check():
        names = sorted(files)
        for i in range(0,len(names),24):
            parts = names[i:i+24]
            lines = invoke("shell","sha256sum",*[work+"/"+k for k in parts]).splitlines()
            need([line.split()[0].decode() for line in lines]==[pin(files[k]) for k in parts],"suite input identity")
        digest = invoke("shell","sha256sum",target+"/source/stage3").split()[0].decode()
        need(digest==cold.IMAGE,"local compiler identity")

    try:
        bind()
        begin = monotonic_ns()
        invoke("push",str(folder),target+"/",timeout=90)
        check()
        for label,status in (("badseed",91),("badchild",92),("full",0)):
            bind()
            data = invoke("shell","-T","cd",work,"&&","sh","driver",label,status=status,timeout=600)
            if status:
                need(not data,"refused output")
                stats["controls"][label] = status
            else:
                stats.update(stream_bytes=len(data),stream_sha256=pin(data))
        check()
        stats["elapsed_ns"] = monotonic_ns()-begin
        clocks,exports = flow.verify(s,data)
        doc.update(flow.report(s,files,clocks,exports))
        return exports
    finally:
        bind()
        remove(work,set(files)|outputs)


def execute(root,manifest,output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not output.exists() and not output.is_relative_to(root),"new isolated private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from plan import r,scalar_q
    from cli_cases import Schedule
    m = manifest.read_bytes()
    config = {k:json.loads(m)[k] for k in ("adb","device")}
    profile = r.handoff.basis()
    tools = r.n.device_tools(config,profile)
    counts,git = r.n.process_audit(root,Path(tools["adb"]["resolved_binary"]))

    def no_interpreter(event,args):
        if event=="exec" and args[0].co_filename=="<checked HIA basic blocks>":
            raise ValueError("no hosted seed")

    sys.addaudithook(no_interpreter)
    doc = dict(schema="hepta.hia.a64-cli.v1",commit=profile["commit"],device={},
               git_sha256=git,adb_sha256=tools["adb"]["sha256"],sources=sources())
    try:
        historic = r.inputs(root)
        schedule = Schedule(root)
        print("checked",len(schedule.rows),"requests",pin(canonical(schedule.rows)),flush=True)
        exports = {}
        with tempfile.TemporaryDirectory(dir=output) as work:
            tmp = Path(work)

            def follow(*args):
                exports.update(workload(tmp,schedule,doc,*args))

            raw = cold.session(tools,config["device"],scalar_q.require_shell_v2_feature,tmp,
                               cold.files(),doc["device"],follow)
            need(cold.parse(raw)[1]==doc["generations"],"all compiler responses")
        need(doc["device"]["cleanup_confirmed"] and doc["device"]["pin_rechecked"] and
             r.inputs(root)==historic and manifest.read_bytes()==m and sources()==doc["sources"] and
             tools==r.n.device_tools(config,profile),"final custody")
    except Exception as exc:
        doc["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(doc))
        raise
    doc["host_process_requests"] = dict(counts)
    # Save bytes only after the full private device trial and cleanup succeed.
    # Only the caller's explicit multi-platform check may start a Linux image.
    folder = output/"products"
    folder.mkdir(mode=0o700)
    for k,raw in exports.items():
        target = folder/k
        with target.open("xb") as f:
            f.write(raw)
        target.chmod(0o400)
    (output/"tasks.json").write_bytes(canonical(schedule.rows))
    (output/"subjects.json").write_bytes(canonical(schedule.docs))
    data = canonical(doc)
    (output/"results.json").write_bytes(data)
    print("verified",len(data),pin(data),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","manifest","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    execute(*(p.resolve() for p in vars(parser.parse_args()).values()))
