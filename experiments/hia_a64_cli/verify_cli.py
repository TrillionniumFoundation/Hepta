"""Offline receipts and optional complete reconstruction from checked HIA inputs and the M3 anchor."""
import argparse
from collections import Counter
from copy import deepcopy
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_cli as driver
from cli_seed import pin,need,canonical,ASM,IMAGE,TEXT,boot,machine
import cross_cli as cross

FIRST = "f7f1e4e42afe3be0d712605e4ef5a79c9201c89771286b62e5e7205cbf09ae7e"
SECOND = "b67830aa3fad41a98594779ea21689d93471f48d32ef476addfb1dfd04f3a289"
X1 = "e3bdd4da32933f5837cee6557b30c0369090350382ead3564cbd71a109bbba28"
X2 = "dab82e7845652e1d54a76603401806147b53bcb536ba3407d245108aabca4cfd"
TRACE = "731382e01e3a87c8ee038551407c470e055a8278a72be7b940d01ff2ff00aaa0"
TASKS = "74f310789b10214d8f244aa4ec0b505ffe8bb38f820a26b5da01cbd41706e536"
SUBJECTS = "c2232286905ebf91795d99512c2557f3ccd3565f2f1c19b036bc7c822940c60c"
FIXED = "bc767a3032914d9f47599ceef939aa79dd140069a20821aba0733cbd7b3fc17e"
ORDER = "8da98e15556657e674b8554c7ee59ff12acce70e64e032e643399e8ea5788c2e"


def digest(x):
    return type(x) is str and len(x)==64 and all(v in "0123456789abcdef" for v in x)


def load(name,expected=None):
    data = (HERE/name).read_bytes()
    doc = json.loads(data)
    need(data==canonical(doc) and (expected is None or pin(data)==expected),"canonical "+str(name))
    return doc


def inputs():
    raw = (HERE/"cli.hepta").read_bytes()
    need(pin(raw)==ASM and (HERE/"machine.awk").read_bytes()==machine(),"bare compiler assembly and interpreter")
    return {"cli.hepta":ASM,"seed.sh":pin((HERE/"boot.sh").read_bytes()),"machine.awk":pin(machine()),
            "lower.awk":pin(boot.sources()["lower.awk"])}


def table(rows,subjects):
    need(len(rows)==234 and len(subjects)==74,"native inventory")
    known = {"stage3":IMAGE}
    task = {}
    for name,tool,n,src,cap,status,rc,size,expected,plain in rows:
        need(name not in task and tool in known and digest(src) and digest(expected) and
             type(n) is int and 0<=n<=1048577 and type(plain) is int and plain in (0,1),"unique producer and input")
        task[name] = [n,src,size,expected]
        if name in subjects:
            count,identity,core,code_bytes,text,length,elf = subjects[name]
            need((count,identity,length,elf)==(n,src,size,expected) and 0<code_bytes<=786432 and code_bytes%4==0
                 and all(digest(k) for k in (core,text)) and length==((8192+code_bytes+65535)//65536)*65536
                 and not status and not cap,"emitted ELF and complete code")
            known[name] = elf
        if status:
            need(not size and expected==pin(b"") and not plain and
                 ((status==74 and n==1048577) or (status==69 and name.startswith("badarg-")) or
                  (status==75 and 0xfffffffb<=rc<=0xffffffff)),"refused request cannot publish")
        else:
            need(size<=(cap or 1048576) and (rc==0 if cap else rc==size),"public result contract")
    need(len(known)==75 and len({known[k] for k in ("stage3","edit1","edit2","rollback")})==4 and
         known["edit2"]==known["edit3"] and known["restored"]==IMAGE and
         subjects["restored"][1]==ASM and subjects["restored"][4]==TEXT,"source sensitivity and return")
    need(Counter(r[5] for r in rows)=={0:208,69:8,74:1,75:17} and sum(r[9] for r in rows)==145,
         "controls and unobserved plain reruns")
    roles = {k[5:]:v for k,v in subjects.items() if k.startswith("role-")}
    refs = json.loads((HERE.parent/"hia_native_partition"/"records.json").read_bytes())
    need(roles.keys()==refs.keys() and sum(v[0] for v in roles.values())==8209909,"historical corpus")
    for key,v in roles.items():
        old = refs[key]
        n = old["functions"]
        need(v[:2]==[old["bytes"],old["source"]] and task["plan-"+key][2:]==[24+40*n+n*n,old["native"]],
             "same partition "+key)
    need(sum(v[2] for k,v in task.items() if k.startswith("plan-"))==200888 and
         sum(k.startswith("arm64_encoding-fragment-") for k in task)==31,"scalar commands and partition coverage")
    need(pin(canonical(rows))==TASKS and pin(canonical(subjects))==SUBJECTS,"exact approved schedule")
    return task


def fixed(doc):
    d = deepcopy(doc)
    del d["device"]["elapsed_ns"],d["device"]["stdout_sha256"]
    del d["suite"]["elapsed_ns"],d["suite"]["stream_sha256"]
    for row in d["generations"]:
        del row["elapsed_ns"],row["observed"]
    for sample in d["samples"]:
        sample[0] = 0
    return pin(canonical(d))


def verify(doc,rows,data,subjects):
    need(doc["schema"]=="hepta.hia.a64-cli.v1" and "incomplete" not in doc and
         doc["commit"]=="c462f377d6c8da77b61e2f1ede73a70ddd1b59a4" and doc["sources"]==driver.sources(),
         "source and driver identity")
    device = doc["device"]
    need(device["api"]==36 and device["abi"]=="arm64-v8a" and device["cleanup_confirmed"] is True
         and device["pin_rechecked"] is True and device["sources"]==inputs() and "failure" not in device
         and device["stdout_bytes"]==2948143 and digest(device["stdout_sha256"]),"physical device receipt")
    generations = doc["generations"]
    need([g["generation"] for g in generations]==[1,2,3] and all(
         g["product"]==IMAGE and g["before"]==g["after"]==TEXT and digest(g["observed"]) and
         type(g["elapsed_ns"]) is int and 0<g["elapsed_ns"]<20000000000 for g in generations)
         and sum(g["elapsed_ns"] for g in generations)<device["elapsed_ns"]<=240000000000,"native fixed point")
    plan = doc["plan"]
    need(plan["tasks"]==TASKS and plan["subjects"]==SUBJECTS and type(plan["objects"]) is dict
         and len(plan["objects"])==11 and
         plan["files"]==143 and plan["upload_bytes"]==12456141,"all original sources and results")
    samples = doc["samples"]
    need(len(samples)==len(rows),"response count")
    total = 0
    for row,(elapsed,same) in zip(rows,samples,strict=True):
        name,tool,n,src,cap,status,rc,size,expected,plain = row
        text = subjects[tool if tool!="stage3" else "restored"][3]
        timed = status in (0,75)
        need(type(same) is int and same in (0,1) and type(elapsed) is int and
             (0<elapsed<20000000000 if timed else elapsed==same==0),"bounded native observation "+name)
        total += 7+size+(0 if status==69 else text if status==74 else 24+text*2)
    suite = doc["suite"]
    need(suite["stream_bytes"]==total==83105185 and digest(suite["stream_sha256"]) and
         suite["controls"]=={"badseed":91,"badchild":92} and
         sum(a[0] for a in samples)<suite["elapsed_ns"]<=900000000000,"all responses and publication guards")
    need(doc["exports"]=={k:data[k][2:] for k in driver.flow.EXPORT} and fixed(doc)==FIXED,
         "stable side effects, pins and exported products")


def same_cross(x):
    return {k:x[k] for k in ("executables","calls","ordered")}


def verify_cross(x,doc):
    need(x["schema"]=="hepta.hia.a64-cli-cross.v1" and x["trial"]==pin(canonical(doc)) and x["clean"] is True
         and x["driver"]==pin((HERE/"cross_cli.py").read_bytes()),"cross provenance")
    need(x["calls"]=={"edited":3,"host":4,"x86-cross":79,"x86-m3":5,"x86-partition":62} and
         x["ordered"]==ORDER and len(x["samples"])==153 and
         all(type(n) is int and 0<n<31000000000 for n in x["samples"]),"independent Linux calls")
    names = {"host":cross.M3,"x86-m3":cross.M3,"x86-partition":cross.PART,
             "x86-cross":cross.CROSS,"edited":cross.EDIT}
    for key,d in names.items():
        artifact = x["executables"][key]
        need(artifact["sha256"]==d and artifact["machine"]=="EM_X86_64" and not artifact["dynamic_loader"]
             and artifact["interpreter"] is None and artifact["program_headers"]==["PT_LOAD_RX","PT_GNU_STACK_RW"],
             "Linux image admitted "+key)


def fresh(a,b):
    need(a["device"]["stdout_sha256"]!=b["device"]["stdout_sha256"] and
         a["suite"]["stream_sha256"]!=b["suite"]["stream_sha256"] and
         all(x["elapsed_ns"]!=y["elapsed_ns"] and x["observed"]!=y["observed"]
             for x,y in zip(a["generations"],b["generations"],strict=True)) and
         sum(x[0]!=y[0] for x,y in zip(a["samples"],b["samples"],strict=True))>=200,"independent clock streams")


def initial_profile(compiler,work):
    import cli
    from cli_cases import profile
    import subprocess
    old = cli.bind(cli.source,compiler=cli.compose.compiler_input)()
    need(pin(old)=="6a88a1dd1d0edbb3a33113efa5e4649c7ffed6242f41cbacf070651c3bc6f5fe",
         "first CLI source")
    old_binary,_ = cli.product(old)
    need(pin(old_binary)=="d95476ffb2ff2a041fb3f038c1191cdce984eb5199fc26c3784efdfc6517ca9e",
         "pilot executable")
    def widths(src):
        return [line.count(b",")+1 for line in src.splitlines() if line.startswith(b"block ")]
    need(max(widths(old))==18 and sum(k>16 for k in widths(old))==5 and max(widths(cli.source()))==16,
         "unchanged selfhost limit")
    for src in (old,profile(old)):
        need(pin(compiler.read_bytes())==cross.M3,"host before")
        result = subprocess.run([compiler],input=src,cwd=work,env={"PATH":"","LC_ALL":"C"},
                                capture_output=True,timeout=30)
        need(result.returncode==2 and not result.stdout and not result.stderr and
             pin(compiler.read_bytes())==cross.M3,"original M3 refusal")


def retained(extra=None,extra_cross=None):
    rows,subjects = load("tasks.json",TASKS),load("subjects.json",SUBJECTS)
    data = table(rows,subjects)
    pairs = [(load("first.json",FIRST),load("cross1.json",X1)),(load("second.json",SECOND),load("cross2.json",X2))]
    if extra:
        pairs.append((load(extra.resolve()),load(extra_cross.resolve())))
    for i,(phone,x) in enumerate(pairs):
        verify(phone,rows,data,subjects)
        verify_cross(x,phone)
        for older,linux in pairs[:i]:
            fresh(older,phone)
            need(same_cross(linux)==same_cross(x) and linux["samples"]!=x["samples"],"independent Linux replays")
    trace = load("trace.json",TRACE)
    need(trace["schema"]=="hepta.hia.a64-cli-trace.v1" and trace["results_sha256"]==SECOND and
         trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
         trace["manifest_keys"]==["adb","device"] and trace["counts"]=={"python":1,"git":60,"adb":77}
         and trace["trace_driver_sha256"]==pin((HERE/"trace_cli.py").read_bytes()) and
         all(trace["binaries"][k]==pairs[1][0][k+"_sha256"] for k in ("adb","git")),"cold launch trace")
    apple = load("apple.json","2e491cf8c3568a098a75fa7acf10c452779ac287076256e40c62006a70a112c1")
    need(apple["clean"] is True and apple["connected_and_paired_with_ddi"]==0 and
         pin((HERE/"apple_status.py").read_bytes())=="c6729440a02f4130207221c96368504db9efe633c153efb45f8d1d7ea617f587",
         "separate Apple readiness observation")
    return rows,subjects,data,pairs


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root","compiler","compare","compare-cross"):
        parser.add_argument("--"+key,type=Path)
    args = parser.parse_args()
    need(bool(args.root)==bool(args.compiler) and bool(args.compare)==bool(args.compare_cross),"paired arguments")
    rows,subjects,data,pairs = retained(args.compare,args.compare_cross)
    if args.root:
        s = cross.load(args.root.resolve(strict=True))
        need(s.rows==rows and s.docs==subjects and s.subjects["restored"]==(HERE/"cli.hepta").read_bytes(),
             "complete regenerated HIA")
        with tempfile.TemporaryDirectory() as work:
            initial_profile(args.compiler.resolve(strict=True),work)
            stats,external = cross.combined(s,Path(work),args.compiler.read_bytes(),None)
        for phone,linux in pairs:
            need(same_cross(stats)==same_cross(linux),"independently regenerated Linux products")
            cross.replay(s,phone,external)
        print("PASS compared entire cold and workload streams with regenerated Linux and Android products")
    print("PASS bare CLI self-compilation, original scalar encoder, all service builds and cross-architecture checks")
