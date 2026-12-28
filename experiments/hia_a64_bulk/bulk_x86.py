"""x86 companion using the integrated direct HIA compiler."""
import argparse
from pathlib import Path
import subprocess
import sys
from struct import unpack_from
HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/"hia_a64_store"),str(HERE.parent/"hia_a64_read"),str(HERE.parent/"hia_a64_live"),str(HERE.parent/"hia_rpc_x86"),str(HERE.parent/"hia_a64_rpc")]
import run_x86 as x
from run_x86 import pin, need, canonical, bootstrap, cli, AGENT, SEED, index
HBR = (2,10,32)


def observer():
    code = (x.HERE/"observe.c").read_text()
    name = "        MAP(174,getuid,0);"
    need(code.count(name)==1, "reviewed syscall map")
    return code.replace(name, "        MAP(172,getpid,0);\n"+name).encode()


def build(root,work,compiler,agent,phone_plan,report):
    from plan import r
    from tools import qualify_hia_selfhost as q
    import bulk_route as route

    doc = index()
    tool,report["generations"] = bootstrap(work,compiler,agent,doc)
    raw = route.programs(root,r)
    need(list(raw) == [0,*route.ROLES], "same program roster")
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
            stock = cli(compiler,work,body,reject=tagged or k==13)
            first = cli(tool,work,body,reject=tagged)
            need(k==13 or first==stock, "stock output or shared refusal")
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
        if k not in (0,14,32):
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
    source = observer()
    (work/"observe.c").write_bytes(source)
    report["observer"] = pin(source)
    subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-fPIE","-pie",
                    "-Wl,-z,defs,-z,now,-z,relro,-z,noexecstack,--build-id=none",
                    "observe.c",*objects,"-o","service"],cwd=work,timeout=30,check=True)
    text = b"".join(data[k] for k in sorted(data))
    exe = work/"service"
    report.update(service_sha256=pin(exe.read_bytes()),text_bytes=len(text),text_sha256=pin(text),
                  table_sha256=pin(table.encode()))
    need(pin(compiler.read_bytes())==SEED and pin(agent.read_bytes())==AGENT, "final M3 identity")
    return exe,text


def observe(root,work,exe,code,report):
    from concurrent.futures import ThreadPoolExecutor
    import bulk_cases as cases
    import bulk_stream as stream
    records = []
    store = work/"store"
    store.mkdir(mode=0o700)
    cases.files(root)
    for actor in ("a","b"):
        (store/actor).mkdir(mode=0o700)
    (store/"publication.lock").touch(mode=0o400)
    for key in cases.SIZES:
        path = store/cases.filename(key)
        with path.open("xb") as dst:
            for block in cases.blocks(key,True):
                dst.write(block)
        path.chmod(0o400)

    def launch(event):
        label,src,_,_ = event
        need(pin(exe.read_bytes())==report["service_sha256"],"loaded service")
        p = subprocess.run([exe],input=src,cwd=store/src[32:33].decode(),capture_output=True,
                           env={"PATH":"","LANG":"C"},timeout=600)
        raw = p.stdout
        need(p.returncode==0 and not p.stderr and raw.startswith(code) and raw.endswith(code)
             and len(raw)>=len(code)*2+24+32768,"complete x86 service "+label)
        ns,syncs,sync_ns = unpack_from("<3Q",raw,len(code))
        return stream.measure(label,pin(src),raw[len(code)+24:-len(code)],raw,ns,pin(code),syncs=syncs,sync_ns=sync_ns)

    def collect(row):
        label = row["name"]
        report["sessions"].append(row)
        stream.validate(row,records)
        observed = b""
        seen = {}
        if label!="left":
            for actor in ("a","b"):
                for sub in ("request-archive-v11","request-audit"):
                    folder = store/actor/sub
                    if not folder.exists() and not folder.is_symlink():
                        continue
                    need(not folder.is_symlink() and folder.is_dir(),"local namespace")
                    for path in sorted(folder.iterdir()):
                        need(path.is_file() and not path.is_symlink() and path.stat().st_nlink==1 and
                             path.suffix==".json","regular published receipt")
                        observed += path.stem.encode()+pin(path.read_bytes()).encode()
            need(observed==stream.files(records),"hot and archive receipts "+label)
            for path in store.iterdir():
                if path.name not in ("a","b"):
                    need(not path.is_symlink() and path.is_file() and path.stat().st_nlink==1 and
                         path.stat().st_mode==0o100400,"regular private file")
                    seen[path.name] = pin(path.read_bytes())
            need(seen==cases.snapshots(label),"exact private namespace "+label)
        row["files_sha256"] = pin(observed)
        row["assets_sha256"] = pin(stream.listing(seen))
        print(label,row["elapsed_ns"],row["syncs"],flush=True)

    report["sessions"] = []
    events = cases.cases_for(root)
    for i,event in enumerate(events):
        if event[0]=="left":
            need(events[i+1][0]=="right","scheduled peer")
            with ThreadPoolExecutor(2) as pool:
                pair = list(pool.map(launch,events[i:i+2]))
            for row in pair:
                collect(row)
        elif event[0]!="right":
            collect(launch(event))
    need(pin(exe.read_bytes())==report["service_sha256"],"service stable")
    stream.restore(report["sessions"],code,False)


def inputs():
    return {k:pin((HERE/k).read_bytes()) for k in ("bulk_cases.py","bulk_stream.py","bulk_route.py","bulk_owner.py","bulk_x86.py")}


def execute(root,compiler,agent,output):
    import os,tempfile
    need(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
         os.uname().sysname=="Linux" and os.uname().machine=="x86_64" and
         not output.exists() and not output.is_relative_to(root),"isolated fresh output")
    os.umask(0o077)
    output.mkdir(mode=0o700)
    sys.path.insert(0,str(root))
    from plan import r
    import bulk_route as route
    import verify_x86 as earlier
    prior,_ = earlier.retained()
    raw = route.programs(root,r)
    plan = dict(programs=[])
    for k,src in raw.items():
        summary = r.n.cycle.model(r.wide.admit(src))
        fields = {field:summary[field] for field in ("functions","operations","source_sha256","source_bytes","core_sha256")}
        plan["programs"].append(dict(number=k,role=route.ROLES.get(k,"router"),**fields))
    report = dict(schema="hepta.hia.x86-bulk-store.v1",commit=prior["commit"],agent=AGENT,compiler=SEED,
                  prior=earlier.ALIGNED,sources=inputs(),plan=plan)
    try:
        with tempfile.TemporaryDirectory(dir=output) as temp:
            work = Path(temp)
            exe,code = build(root,work,compiler,agent,plan,report)
            observe(root,work,exe,code,report)
        need(not work.exists() and report["sources"]==inputs(),"x86 cleanup and custody")
        report["clean"] = True
    except Exception as exc:
        report["incomplete"] = type(exc).__name__
        (output/"incomplete.json").write_bytes(canonical(report))
        raise
    raw = canonical(report)
    (output/"results.json").write_bytes(raw)
    print("x86 session replay",len(raw),pin(raw),flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("root","compiler","agent","output"):
        parser.add_argument("--"+k,type=Path,required=True)
    execute(*(v.resolve() for v in vars(parser.parse_args()).values()))
