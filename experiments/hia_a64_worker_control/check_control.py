"""Offline checks of all controller transitions, inputs, responses and paired tool recordings."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
JOB=HERE.parent/"hia_a64_worker_job"
sys.path.insert(0,str(JOB))
import check_job as frozen
from check_job import check,sha,pin,CLI,M3,CROSS

PINS={
    "phone/results.json":"bd2aa6e2991e83f436ea27bd2d46202bc17ed648148fc87061c5a976fed94306",
    "phone/trace.json":"205853c7cf2533f43a63a4cc0701a0030000d1ba45ef9ea5915da715dc3b01dd",
    "phone/schedule.json":"62e6c1517ba657753dc4bc861b7f6b8f99d27a7a57dda67573e50d5d8d6c452e",
    "linux/linux.json":"5082db3dd5d81c0599300eb1a9c2b0ef208bb64536d6439acb1f5283e43da8c9",
}
DIFFER={"malformed-A","identity-Q","schema-Q","stale-Q","invalid-D","invalid-reopen-R"}


def read(folder=HERE/"result"):
    records={}
    for key,digest in PINS.items():
        data=(folder/key).read_bytes()
        check(sha(data)==digest,"retained "+key)
        records[key]=json.loads(data)
    return records


def check_events(queue,first,other):
    check(len(first)==len(other)==68,"all controller operations")
    commands=[]
    for name,op,label,begin,end,stop in queue["operations"]:
        refusal=f"!{stop}"
        commands.append((name+"-A",refusal if stop==42 else "Q"))
        if stop==42:
            continue
        commands.append((name+"-Q",refusal if stop in (45,46) else "R" if op=="read" else "C"))
        if stop in (45,46):
            continue
        if op=="read":
            commands.append((name+"-R",refusal if stop else "U" if label=="stopped" else "T"))
        else:
            commands.append((name+"-C",refusal if stop==47 else "D"))
            if stop!=47:
                commands.append((name+"-D",refusal if stop==49 else "P"))
    changes=set()
    for (expected,command),a,b in zip(commands,first,other,strict=True):
        check(a[0]==b[0]==expected and a[3]==b[3]==command,"controller command "+expected)
        if a!=b:
            changes.add(expected)
            check(expected in DIFFER and a[2]!=b[2],"only platform status bytes differ")
        for row in (a,b):
            name,size,source,decision,n,digest=row
            check(0<size<=262144 and len(source)==len(digest)==64,"bounded wire")
            if decision in ("P","T","U"):
                check(128<n<512,"HIA JSON receipt")
            elif decision in ("C","R"):
                check(n==65,"request hash")
            else:
                check(n==len(decision) and sha(decision.encode())==digest,"exact instruction")
    check(changes==DIFFER and Counter(r[3] for r in first if not r[3].startswith("!"))==
          dict(Q=23,C=8,D=4,P=3,R=9,T=4,U=2),"finite operations")
    for rows in (first,other):
        refs={row[0]:row for row in rows}
        for key in ("alpha","beta","stopped","invalid"):
            check(refs[key+"-Q"][4:]==refs[key+"-repeat-Q"][4:],"same claim")
        check(refs["stopped-reopen-R"][4:]==refs["read-again-R"][4:] and
              refs["alpha-reopen-R"][4:]==refs["restored-R"][4:],"stable recovery")


def validate(data):
    prior=frozen.read()
    frozen.validate(prior)
    queue=prior["phone/schedule.json"]
    schedule=data["phone/schedule.json"]
    phone=data["phone/results.json"]
    linux=data["linux/linux.json"]
    trace=data["phone/trace.json"]
    check(schedule["job"]==pin(queue) and pin(schedule)==PINS["phone/schedule.json"]==
          phone["schedule"]==linux["schedule"] and trace["results_sha256"]==linux["android"]==pin(phone)
          and linux["prior"]==pin(prior["seed/results.json"]),"complete lineage")
    check(phone["schema"]=="hepta.hia.worker-control-android.v1" and
          linux["schema"]=="hepta.hia.worker-control-linux.v1" and linux["clean"] is True,"independent trials")
    check(phone["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("author_control.py","control_flow.py","effects.sh","run_cli.py","trace_control.py")} and
          phone["sources"]["queue"]=={k:sha((JOB/k).read_bytes()) for k in
          ("job_flow.py","job_plan.py","job_runner.sh")} and linux["observer"]==sha((HERE/"control_linux.py").read_bytes())
          and trace["trace_driver_sha256"]==sha((HERE/"trace_control.py").read_bytes()),"source pins")
    device=phone["device"]
    check(phone["commit"]==prior["phone/results.json"]["commit"] and
          device["api"]==36 and device["abi"]=="arm64-v8a" and "failure" not in device and
          device["cleanup_confirmed"] is True and device["pin_rechecked"] is True and
          device["sources"]==prior["phone/results.json"]["device"]["sources"] and
          phone["suite"]["controls"]==dict(badseed=91,badchild=92) and not phone["exports"],"physical session")
    check([r["generation"] for r in phone["generations"]]==[1,2,3] and
          all(g["product"]==CLI and g["before"]==g["after"] and g["elapsed_ns"]>0 for g in phone["generations"])
          and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
          trace["counts"]==dict(python=1,git=60,adb=phone["host_process_requests"]["adb"]) and
          trace["binaries"]["adb"]==phone["adb_sha256"] and trace["binaries"]["git"]==phone["git_sha256"],
          "observed source boot and transfers")
    check(phone["plan"]==schedule["inventory"] and phone["plan"]["tasks"]==pin(queue["tasks"]) and
          phone["plan"]["subjects"]==pin(queue["programs"]) and len(phone["samples"])==64 and
          linux["images"]["host"]==linux["images"]["x86-m3"]==M3 and linux["images"]["x86-cross"]==CROSS,
          "same jobs and compilers")
    builds=linux["builds"]
    check(len(builds)==17 and all(0<r[6]<31_000_000_000 for r in builds),"all Linux builds")
    for i,key in enumerate(frozen.PROGRAMS+("controller",)):
        control=key=="controller"
        n,source,core,size,body,total,image=schedule["controller"] if control else queue["programs"][key]
        first,second,cross=builds[2+i*3:5+i*3]
        check(first[:2]==["x86-m3",key] and first[5]==linux["images"][key if control else "m"+str(i)] and
              second[:6]==["host",*first[1:6]] and cross[:6]==["x86-cross",key,n,source,total,image],
              "same complete executable "+key)
    a=phone["control"]
    b=linux["control"]
    check_events(queue,a["events"],b["events"])
    samples=phone["samples"]+a["samples"]
    check(len(a["samples"])==69 and b["samples"]==[] and all(0<t<20_000_000_000 and f in (0,1) for t,f in samples),
          "all ARM64 command clocks")
    _,_,_,body,_,image,_=schedule["controller"]
    count=24+2*272888+image+sum(7+r[1]+24+2*body+r[4] for r in a["events"])
    linux_count=sum(7+r[1]+r[4] for r in b["events"])
    check(a["bytes"]==count and b["bytes"]==linux_count and
          phone["suite"]["stream_bytes"]==prior["phone/results.json"]["suite"]["stream_bytes"]+count and
          linux["linux_stream"][0]==prior["linux/linux.json"]["linux_stream"][0]+linux_count and
          linux["streams"]==[device["stdout_bytes"],phone["suite"]["stream_bytes"]],"complete transcripts")
    return dict(android_builds=5,linux_builds=17,operations_per_target=24,
                hia_calls_per_target=128,controller_calls_per_target=68,
                hia_receipts_per_target=9,android_bytes=linux["streams"][1])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
