"""Use a new Android text boot to exercise the two remaining Core tags and all four widths."""
import argparse
import json
from pathlib import Path
from struct import pack,unpack_from
from types import SimpleNamespace
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_cli")]
import cli_seed as cold
import run_cli
import cli_flow
from cli_seed import need,pin,canonical

SCHEMA = "hepta.hia.a64-exec-arithmetic.v1"


def sources():
    return dict(run=pin(Path(__file__).read_bytes()),tests=pin((HERE/"arithmetic.py").read_bytes()),
                cli=run_cli.sources())


def observation(i,row,text,expected,ns,flag):
    name,key,n,digest,cap,status,rc,size,response,plain = row
    need(size==len(expected) and response==pin(expected),"expected bytes")
    prefix = f"{i:04d}{status:03d}".encode()+text
    if status==86:
        need(ns==flag==size==rc==0 and not plain,"guard before return")
        return prefix
    need(status==0 and plain and 0<ns<20000000000 and flag in (0,1) and size==rc,"complete response")
    return prefix+pack("<3Q",rc,ns,flag)+text+expected


def verify(s,raw):
    pos = 0
    clocks = []
    for i,row in enumerate(s.rows):
        name,key = row[:2]
        text = s.images[key][1]
        ns,flag = (0,0) if row[5]==86 else unpack_from("<2Q",raw,pos+15+len(text))
        part = observation(i,row,text,s.expected[name],ns,flag)
        need(raw[pos:pos+len(part)]==part,"complete guard and response "+name)
        pos += len(part)
        clocks.append([ns,flag])
    need(pos==len(raw),"one complete stream")
    return clocks,{}


def report(s,files,clocks,exports):
    need(not exports,"private execution")
    return dict(rows=s.rows,subjects=s.docs,pairs=s.pairs,samples=clocks,inputs=pin(
                canonical({k:pin(v) for k,v in files.items()})),bytes=sum(map(len,files.values())))


def execute(root,manifest,output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         not output.exists() and not output.is_relative_to(root),"new isolated private output")
    output.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from plan import r,scalar_q
    from arithmetic import Schedule
    from cli import bind
    m = manifest.read_bytes()
    config = {k:json.loads(m)[k] for k in ("adb","device")}
    profile = r.handoff.basis()
    tools = r.n.device_tools(config,profile)
    counts,git = r.n.process_audit(root,Path(tools["adb"]["resolved_binary"]))
    doc = dict(schema=SCHEMA,commit=profile["commit"],device={},git_sha256=git,
               adb_sha256=tools["adb"]["sha256"],sources=sources())
    flow = SimpleNamespace(recipe=cli_flow.recipe,verify=verify,report=report)
    trial = bind(run_cli.workload,flow=flow)
    try:
        historic = r.inputs(root)
        schedule = Schedule()
        print("checked",len(schedule.rows),"requests",pin(canonical(schedule.rows)),flush=True)
        with TemporaryDirectory(dir=output) as work:
            def follow(*args):
                trial(Path(work),schedule,doc,*args)
            raw = cold.session(tools,config["device"],scalar_q.require_shell_v2_feature,Path(work),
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
    data = canonical(doc)
    (output/"results.json").write_bytes(data)
    print("verified",len(data),pin(data),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","manifest","output"):
        parser.add_argument("--"+name,type=Path,required=True)
    execute(*(p.resolve() for p in vars(parser.parse_args()).values()))
