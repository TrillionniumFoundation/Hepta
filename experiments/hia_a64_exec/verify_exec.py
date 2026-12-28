"""Validate installed Android toolchains and every observed byte with optional Core reconstruction."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
from struct import pack
import argparse
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import run_exec as driver
import cli_seed as cold
import install
import verify_cli as cli
from cli_seed import need,pin,canonical

PINS = {
    "first": "24d25c4ebb818a7018a5c5f53731eee38840f180ea99709b282a9a7328d99f0b",
    "subjects": "119c921b776c2e987b0360c62c8d94f9f9498a4741a970b5cc0663abaed71da0",
    "stable": "6a1287d78baa1702868fd9dc742c8d274d795ba0306d9e2f46c7a6cdde9221b8",
    "adb": 110,
    "second": "a841ec772511685a71e8888a075d7eec33ed38c9e5f243f3fcd655345530140c",
    "trace": "0df13977a3e0adf673b4747c05bd49c7ff3640dad93f425e1faa5c6a9d3f89fd"
}
TASKS = "03536e22b011140247c3556cf03d3a03d1ae34247e00b018d543c00020dc0237"
ASM = "fd7ab8eee5489adb7004b56f3456f255ebd71fa6754265566fddc8cbeace2f79"
LINK = "6a31b27562555140de3a547c0488f4817785e4c61ee1f37c56fc46cd9199919e"
CUT = 115


def stable(doc):
    d = deepcopy(doc)
    del d["device"]["elapsed_ns"],d["device"]["stdout_sha256"]
    del d["suite"]["elapsed_ns"]
    for k in ("full","active","replay"):
        del d["suite"][k]["sha256"]
    for g in d["generations"]:
        del g["observed"],g["elapsed_ns"]
    for sample in d["samples"]:
        sample[0] = 0
    return pin(canonical(d))


def inventory(rows,subjects,plan):
    need(len(rows)==159 and len(subjects)==9 and plan["staged"]==CUT,"schedule size")
    images = plan["images"]
    known = {"stage3":272888}
    observations = {}
    for i,row in enumerate(rows):
        name,tool,n,src,cap,status,rc,count,out,again = row
        need(name not in observations and tool in known and cli.digest(src) and cli.digest(out)
             and 0<=n<=1048576 and 0<=count<=1048576 and cap in (0,40,2480,4104),"request and producer")
        if status:
            need(status==75 and rc>=0xfffffff0 and count==again==0 and out==pin(b""),"unpublished output")
        else:
            need((rc==0 and count<=cap) if cap else rc==count,"success extent")
        if name in subjects:
            size,a,core,text,b,total,c = subjects[name]
            need(i<9 and tool=="stage3" and (n,src,count,out)==(size,a,total,c)
                 and 0<text<=786432 and text%4==0 and cli.digest(core) and cli.digest(b),"emitted program")
            known[name] = text
        if name in images:
            key,profile,size,body,length,digest = images[name]
            need(key in observations and tool=="link" and i<CUT and not status and
                 (length,digest)==(count,out) and length==(8192+size+65535)&-65536,"on-device executable")
            if profile:
                need(key in subjects and name=="run-"+key and (size,body)==tuple(subjects[key][3:5]),
                     "same original service text")
            else:
                need(key.startswith("arm64_object_container-") and name=="run-"+key[len("arm64_object_container-"):]
                     and n==observations[key][7]+1 and 0<size<=2464 and size%4==0,"complete linked object")
            known[name] = size
        if i>=CUT:
            need(tool in images and again==int(status==0),"selected installation only")
        observations[name] = row
    need(set(images)=={v[1] for v in rows[CUT:]} and
         Counter(v[1] for v in images.values())=={0:11,1:1,2:1,3:1,4:1},"all 15 installed programs")
    checks = [r for r in rows if r[0].startswith("check-")]
    need(len(checks)==11 and all(r[2]==r[7]*6 and not r[5] for r in checks) and
         sum(r[7] for r in checks)==8036*8,"all six-register inputs and scalar results")
    need(observations["link"][3]==ASM and observations["link"][8]==LINK
         and pin((HERE/"exec_link.hepta").read_bytes())==ASM,"linker admitted")
    need(sum(r[0].startswith("reject-") and r[5]==75 for r in rows)==19 and
         sum(r[0].startswith("truncated-") and r[5]==75 for r in rows)==4,"malformed inputs")
    need(rows[CUT:][15][0]=="catalog" and sum(r[0].startswith("sdk-") for r in rows)==16
         and observations["reply-catalog"][7]==155917 and observations["canonical-catalog"][7]==155882
         and observations["reply-bad-tool"][6]==0xfffffff0,"service coverage")
    need(pin(canonical(rows))==TASKS==plan["tasks"] and
         pin(canonical(subjects))==PINS["subjects"]==plan["subjects"],"exact task identities")
    return known


def validate(doc,rows,subjects):
    need(doc["schema"]=="hepta.hia.a64-exec.v1" and "incomplete" not in doc and doc["sources"]==driver.sources()
         and doc["commit"]=="c462f377d6c8da77b61e2f1ede73a70ddd1b59a4","physical qualification")
    device = doc["device"]
    need(device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and "failure" not in device
         and device["sources"]==cli.inputs() and device["stdout_bytes"]==2948143 and cli.digest(device["stdout_sha256"])
         and 0<device["elapsed_ns"]<=240000000000,"cold custody")
    need([g["generation"] for g in doc["generations"]]==[1,2,3] and all(
         g["product"]==cold.IMAGE and g["before"]==g["after"]==cold.TEXT and
         type(g["elapsed_ns"]) is int and 0<g["elapsed_ns"]<20000000000 and cli.digest(g["observed"])
         for g in doc["generations"]),"compiler generations")
    texts = inventory(rows,subjects,doc["plan"])
    suite = doc["suite"]
    need(suite["controls"]=={k:v for k,v in install.TRIALS if v},"both gates and three publication barriers")
    samples = doc["samples"]
    need(len(samples)==203 and all(type(n) is int and type(flag) is int and flag in (0,1)
         and 0<n<20000000000 for n,flag in samples) and
         sum(x[0] for x in samples)<suite["elapsed_ns"]<1200000000000,"complete timer and ABI samples")
    for key,part in (("full",rows[:CUT]),("active",rows[CUT:]),("replay",rows[CUT:])):
        size = sum(31+2*texts[r[1]]+r[7] for r in part)
        need(size==suite[key]["bytes"] and cli.digest(suite[key]["sha256"]),"all returned bytes "+key)
    need(suite["active"]["sha256"]!=suite["replay"]["sha256"] and
         sum(x[0]!=y[0] for x,y in zip(samples[CUT:159],samples[159:],strict=True))>=35,
         "fresh installed processes")
    need(stable(doc)==PINS["stable"],"all source and package pins and unchanged scribble observations")


def fresh(a,b):
    need(a["device"]["stdout_sha256"]!=b["device"]["stdout_sha256"] and
         all(a["suite"][k]["sha256"]!=b["suite"][k]["sha256"] for k in ("full","active","replay")) and
         sum(x[0]!=y[0] for x,y in zip(a["samples"],b["samples"],strict=True))>=175,
         "independent physical observations")


def retained(extra=None):
    rows = cli.load(HERE/"tasks.json",TASKS)
    subjects = cli.load(HERE/"subjects.json",PINS["subjects"])
    docs = [cli.load(HERE/(k+".json"),PINS[k]) for k in ("first","second")]
    if extra is not None:
        docs.append(cli.load(extra.resolve()))
    for i,d in enumerate(docs):
        validate(d,rows,subjects)
        for other in docs[:i]:
            fresh(other,d)
    trace = cli.load(HERE/"trace.json",PINS["trace"])
    need(trace["schema"]=="hepta.hia.a64-exec-trace.v1" and trace["results_sha256"]==PINS["second"]
         and trace["counts"]=={"python":1,"git":60,"adb":PINS["adb"]} and
         trace["manifest_keys"]==["adb","device"] and
         trace["transfer_order"]==["push","seed.sh","push"]+[k for k,v in install.TRIALS] and
         trace["trace_driver_sha256"]==pin((HERE/"trace_exec.py").read_bytes()) and
         all(trace["binaries"][k]==docs[1][k+"_sha256"] for k in ("adb","git")),"traced build, install and replay")
    return rows,subjects,docs


def rebuild(root,rows,subjects,docs):
    sys.path.insert(0,str(root))
    from exec_cases import Schedule
    from plan import r
    r.inputs(root)
    s = Schedule(root)
    need(rows==s.rows and subjects==s.docs and s.subjects["link"]==(HERE/"exec_link.hepta").read_bytes(),
         "admitted bodies and expected workloads")
    from service_cases import ref
    owner = ref.unit(s.subjects["link"])["fn0"]
    for name,key,n,src,cap,status,rc,size,digest,plain in rows:
        if key=="link":
            out = bytearray(b"\xa5"*1048576)
            value = owner(s.raw[name],out,bytearray(1048576))
            need(value==rc and (status!=0 or out[:value]==s.expected[name]),"independent HIA linker "+name)
    inventory = install.inventory(s,install.recipe(s)[0])
    image,text = s.images["stage3"]
    for d in docs:
        need(inventory==d["plan"],"complete package, HIA and case inventory")
        full = cold.HEADER+b"".join(text+pack("<3Q",len(image),g["elapsed_ns"],0)+text+image
                                    for g in d["generations"])+image
        need(cold.parse(full)==(image,d["generations"]) and pin(full)==d["device"]["stdout_sha256"],
             "entire compiler stream")
        install.reconstruct(s,d["samples"],d["suite"])
    print("PASS all regenerated cold, link and installation streams")


if __name__=="__main__":
    import verify_math
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path)
    parser.add_argument("--compare",type=Path)
    parser.add_argument("--compare-math",type=Path)
    args = parser.parse_args()
    records = retained(args.compare)
    supplement = verify_math.retained(TASKS,args.compare_math)
    if args.root:
        rebuild(args.root.resolve(strict=True),*records)
        verify_math.rebuild(args.root.resolve(strict=True),supplement)
    print("PASS verified 11 scalar executables, four original services and both installation banks")
