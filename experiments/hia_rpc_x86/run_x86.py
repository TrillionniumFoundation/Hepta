"""Cross-check the Android HIA service against direct x86-64 code from the same 25 sources."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
from struct import unpack_from

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"hia_a64_rpc"))
import verify_rpc as phone
from verify_rpc import pin, canonical, need, cases, stream

WIDE = HERE.parent/"hia_wide_direct"
INDEX = "601afce38298935703ccd106b15d373ad567174cf9310ed5385c779b7117ed3e"
AGENT = "66f84136964760e1669cd102650e2776aa532d62d8d4e7063dcb138cd5b8c7f2"
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
HBR = (2,32)


def index():
    raw = (WIDE/"direct.json").read_bytes()
    need(pin(raw) == INDEX, "x86 producer inventory")
    doc = json.loads(raw)
    need(doc["seed"] == SEED, "original M3")
    for k,v in doc["chain"].items():
        need(pin((WIDE/(k+".hepta")).read_bytes()) == v["source"], "pinned compiler "+k)
    return doc


def sources():
    return {k:pin((HERE/k).read_bytes()) for k in ("run_x86.py","observe.c")}


def cli(exe,work,data,reject=False,agent=False):
    p = subprocess.run([exe]+(["assemble"] if agent else []),input=data,cwd=work,capture_output=True,
                       env={"PATH":"","LANG":"C"},timeout=20)
    need(p.returncode == (2 if reject else 0) and not p.stderr and bool(p.stdout) != reject,
         "native compiler response "+pin(data))
    return p.stdout


def bootstrap(work,compiler,agent,doc):
    need(pin(compiler.read_bytes()) == SEED and pin(agent.read_bytes()) == AGENT, "reviewed M3 and Agent")
    prev = compiler
    seen = {}
    for k in ("shim","wide","bounded"):
        source = (WIDE/(k+".hepta")).read_bytes()
        hist = seen[k] = []
        for i,expected in enumerate(doc["chain"][k]["generations"]):
            raw = cli(prev,work,source)
            if k == "shim":
                need(raw == cli(agent,work,source,agent=True), "independent Agent shim")
            need(pin(raw) == expected, "compiler "+k)
            prev = work/(k+str(i))
            prev.write_bytes(raw)
            prev.chmod(0o500)
            hist.append(pin(raw))
    return prev,seen


def build(root,work,compiler,agent,phone_plan,report):
    from plan import r
    from tools import qualify_hia_selfhost as q
    import join

    doc = index()
    tool,report["generations"] = bootstrap(work,compiler,agent,doc)
    raw = join.programs(root,r)
    need(list(raw) == phone.ORDER, "same program roster")
    data = {}
    objects = []
    rows = report["products"] = []
    for k,row in zip(raw,phone_plan["programs"],strict=True):
        src = raw[k]
        core = r.n.cycle.model(r.wide.admit(src))
        need(row["number"]==k and all(core[t]==row[t] for t in
             ("functions","operations","source_sha256","source_bytes","core_sha256")), "same admitted Core")
        products = []
        tagged = k in HBR
        for body in (src,q.profile_source(src,"selfhost_elf")):
            stock = cli(compiler,work,body,reject=tagged)
            first = cli(tool,work,body,reject=tagged)
            need(first == stock, "stock output or shared refusal")
            if tagged:
                cli(compiler,work,b"HBR1"+body,reject=True)
                first = cli(tool,work,b"HBR1"+body)
            products.append(first)
        flat,obj = products
        need(q.inspect_selfhost_object(obj)["text_sha256"] == pin(flat) and obj[64:64+len(flat)] == flat,
             "relocatable HIA text")
        meta = dict(number=k,source=row["source_sha256"],core=row["core_sha256"],
                    profile="HBR1" if tagged else "ordinary",flat_bytes=len(flat),flat_sha256=pin(flat),
                    object_bytes=len(obj),object_sha256=pin(obj))
        if k not in (0,32):
            ref = doc["products"][row["role"]]
            need(all(meta[t]==ref[t] for t in ("source","profile","flat_bytes","flat_sha256",
                                               "object_bytes","object_sha256")), "original direct product")
        data[k] = flat
        rows.append(meta)
        name = "p"+str(k)
        (work/"product.o").write_bytes(obj)
        subprocess.run(["objcopy","--redefine-sym","f0="+name,"product.o",name+".o"],cwd=work,check=True,timeout=10)
        objects.append(name+".o")
    table = "".join(f"extern owner p{k};\n" for k in data)
    table += "static const struct product products[] = {\n"
    table += "".join(f"    [{k}]={{p{k},{len(v)}}},\n" for k,v in data.items())+"};\n"
    (work/"products.h").write_text(table)
    (work/"observe.c").write_bytes((HERE/"observe.c").read_bytes())
    subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIE","-pie",
                    "-Wl,-z,defs,-z,now,-z,relro,-z,noexecstack,--build-id=none",
                    "observe.c",*objects,"-o","service"],cwd=work,timeout=30,check=True)
    text = b"".join(data[k] for k in sorted(data))
    exe = work/"service"
    report.update(service_sha256=pin(exe.read_bytes()),text_bytes=len(text),text_sha256=pin(text),
                  table_sha256=pin(table.encode()))
    need(pin(compiler.read_bytes())==SEED and pin(agent.read_bytes())==AGENT, "final M3 identity")
    return exe,text


def snapshots(store,changed):
    result = []
    for name in ("request-archive-v11","request-audit"):
        folder = store/name
        need(not folder.is_symlink() and folder.is_dir(),"held namespace")
        for i in range(1,5):
            path = folder/(str(i)*64+".json")
            need(not path.is_symlink() and path.is_file() and path.stat().st_nlink==1 and
                 path.read_bytes() == cases.f.file_bytes(i,changed), "independent file contents")
            result.append(pin(path.read_bytes()))
    need(result==stream.snapshots(changed),"same checkpoint as phone")
    return result


def sessions(root,work,exe,code,report,previous):
    store = work/"store"
    store.mkdir(mode=0o700)
    events = cases.Packets(root).cases()
    report.update(sessions=[],snapshots=[])
    for (label,request,_,status),case,ref in zip(events,cases.records(),previous["sessions"],strict=True):
        need(pin(request)==ref["input_sha256"] and pin(exe.read_bytes())==report["service_sha256"],
             "same request, checked service")
        # The pilot timed out in the write sequence. Retain the 20 s
        # threshold as a recorded miss and allow the five direct writes
        # to finish on this busy filesystem. No owner deadline changes.
        publishing = label.startswith("publish") or label=="complete"
        proc = subprocess.run([exe],input=request,cwd=store,env={"PATH":"","LANG":"C"},
                              timeout=120 if publishing else 20,capture_output=True)
        if proc.returncode or proc.stderr:
            print("child refusal",label,proc.returncode,proc.stderr[:96],flush=True)
            raise ValueError("service launch")
        raw = proc.stdout
        need(raw.startswith(code) and raw.endswith(code) and len(raw)>2*len(code)+8, "loaded HIA bodies")
        ns,syncs,sync_ns = unpack_from("<3Q",raw,len(code))
        need(0<ns<(120 if publishing else 20)*10**9 and 0<=sync_ns<ns,"monotonic sample")
        out = raw[len(code)+24:-len(code)]
        cut = stream.check(out,case,diagnostics=True)
        at = stream.LOG if case[1] is None else 0
        need(syncs==unpack_from("<Q",out,at+8*(64+82))[0] and
             (syncs>0 and sync_ns>0 if publishing else syncs==sync_ns==0), "HIA sync counts")
        need(pin(out[cut:])==ref["payload_sha256"],"identical payload "+label)
        row = dict(name=label,input_sha256=pin(request),loaded_sha256=pin(code),elapsed_ns=ns,
                   result_sha256=pin(out),payload_sha256=pin(out[cut:]),bytes=len(out),status=status,
                   stream_sha256=pin(raw),header=stream.header(out[:cut]),syncs=syncs,sync_ns=sync_ns,
                   exceeds_20s=ns>=20000000000)
        report["sessions"].append(row)
        print(label,ns,"equal control state",row["result_sha256"]==ref["result_sha256"],flush=True)
        if label in ("publish4","after"):
            report["snapshots"].append(snapshots(store,label=="after"))
    need(report["snapshots"]==previous["snapshots"] and pin(exe.read_bytes())==report["service_sha256"],
         "final custody and snapshots")


def execute(root,compiler,agent,output):
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize, "python3 -IB")
    need(os.uname().sysname=="Linux" and os.uname().machine=="x86_64" and not output.exists()
         and not output.is_relative_to(root),"fresh x86-64 experiment")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    _,_,prior = phone.retained()
    sys.path.insert(0,str(root))
    tools = {name:Path(shutil.which(name)).resolve(strict=True) for name in ("gcc","objcopy","ld","as")}
    report = dict(schema="hepta.hia.x86-rpc-durable.v1",commit=prior["commit"],compiler=SEED,agent=AGENT,
                  prior=phone.SECOND,index=INDEX,sources=sources(),tools={k:pin(p.read_bytes()) for k,p in tools.items()})
    try:
        with tempfile.TemporaryDirectory(dir=output) as tmp:
            work = Path(tmp)
            exe,code = build(root,work,compiler,agent,prior["plan"],report)
            print("service",report["service_sha256"],flush=True)
            sessions(root,work,exe,code,report,prior["measured"])
        need(not work.exists() and report["sources"]==sources() and report["tools"]==
             {k:pin(p.read_bytes()) for k,p in tools.items()}, "cleanup and pinned inputs")
        report["clean"] = True
    except Exception as exc:
        report["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(report))
        raise
    raw = canonical(report)
    (output/"results.json").write_bytes(raw)
    print("compared",len(raw),pin(raw))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root","compiler","agent","output"):
        parser.add_argument("--"+key,type=Path,required=True)
    execute(*(p.resolve() for p in vars(parser.parse_args()).values()))
