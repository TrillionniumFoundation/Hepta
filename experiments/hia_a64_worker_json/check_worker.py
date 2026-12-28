"""Validate both retained schedules and each worker stage without a connected device."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from author_worker import AUTHOR,ORIGINAL,MODES,sha,check
from worker_cases import MANIFEST,CONTROLLER

PINS={
    "phone/results.json": "9e78ce9a8e71611e27bba582592181291be36f7d87ab4267d872b42f6c17627b",
    "phone/schedule.json": "7fd215bf4deeb1242fcdb17ae4b757d40749275669471cf19f09896acbe5e1ce",
    "phone/trace.json": "2958f4943eb1e25836e7f5fe44f0e217c4cb94dfb0f9a83621cf1368efdb636d",
    "linux/linux.json": "d793198840c1b05b9a1ba1082fe2a5709f37e1d13ce1bf5ac769cacc0fd06884"
}
PLAN="7fd215bf4deeb1242fcdb17ae4b757d40749275669471cf19f09896acbe5e1ce"
DRIVER="a3b92b539f978a420b3a6cbfb93846b2bf98ba1109ed7464aa8fcc10deba8aa1"
MOBILE="402ef5686c86cec6e7f24b6fa857e88b1fc859efad7d0265556f7213a5efc1e0"
M3="763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
CROSS="b661331ed7a02d0f725d6b2b44f3e08c82cbd86112234a862ca0b6299bc8ceb6"
CLI="eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f"
EMPTY=sha(b"")


def pin(doc):
    return sha((json.dumps(doc,sort_keys=True,separators=(",",":"))+"\n").encode())


def read(base=HERE/"result"):
    data={}
    for name,digest in PINS.items():
        raw=(base/name).read_bytes()
        check(sha(raw)==digest,"retained "+name)
        data[name]=json.loads(raw)
    return data


def validate(data):
    s=data["phone/schedule.json"]
    receipt=data["phone/results.json"]
    trace=data["phone/trace.json"]
    linux=data["linux/linux.json"]
    device=receipt["device"]
    suite=receipt["suite"]
    meta=receipt["plan"]
    expected={"schema":"hepta.hia.worker-json-schedule.v1","worker":ORIGINAL,"author":AUTHOR,
              "controller":CONTROLLER,"manifest":MANIFEST,"calls":112,"handoffs":60}
    check(all(s[k]==v for k,v in expected.items()),"original worker and manifest")
    check(pin(s)==PLAN==receipt["schedule"]==linux["schedule"] and
          pin(receipt)==trace["results_sha256"]==linux["android"],"connected observations")
    check(receipt["schema"]=="hepta.hia.worker-json-android.v1" and "incomplete" not in receipt and
          linux["schema"]=="hepta.hia.worker-json-linux.v1" and linux["clean"] is True,"complete routes")
    check(receipt["sources"]["local"]=={name:sha((HERE/name).read_bytes()) for name in
          ("author_worker.py","worker_cases.py","worker_plan.py","run_cli.py","trace_worker.py")} and
          trace["trace_driver_sha256"]==sha((HERE/"trace_worker.py").read_bytes()) and
          linux["driver"]==sha((HERE/"worker_linux.py").read_bytes()),"observing programs")
    check(receipt["commit"]=="c462f377d6c8da77b61e2f1ede73a70ddd1b59a4" and
          receipt["exports"]=={} and meta["driver"]==DRIVER and meta["tasks"]==pin(s["tasks"]) and
          meta["subjects"]==pin(s["programs"]) and meta["files"]==s["files"],"fixed inputs")
    check(device["api"]==36 and device["abi"]=="arm64-v8a" and "failure" not in device and
          device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and
          len(device["sources"])==4 and device["stdout_bytes"]==2948143 and
          trace["binaries"]["adb"]==receipt["adb_sha256"] and trace["binaries"]["git"]==receipt["git_sha256"]
          and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
          trace["manifest_keys"]==["adb","device"] and
          trace["counts"]==dict(python=1,git=60,adb=receipt["host_process_requests"]["adb"]),"device and trace")
    check(suite["controls"]==dict(badseed=91,badchild=92) and
          linux["streams"]==[device["stdout_bytes"],suite["stream_bytes"]] and
          [x["generation"] for x in receipt["generations"]]==[1,2,3] and
          all(x["product"]==CLI and x["before"]==x["after"] and 0<x["elapsed_ns"]<device["elapsed_ns"]
              for x in receipt["generations"]),"CLI boot")
    images=linux["images"]
    check(linux["trial"]==MOBILE and images["host"]==images["x86-m3"]==M3 and images["x86-cross"]==CROSS
          and set(images)=={"host","x86-m3","x86-cross",*MODES},"same independently reproduced M3")
    builds=linux["calls"][:26]
    check(len(linux["calls"])==138 and all(type(row[7]) is int and 0<row[7]<21000000000 for row in linux["calls"]),
          "Linux call times")
    check(all(row[:2]==["host",key] and row[4:7]==[0,size,images[key]] for row,(key,size) in
              zip(builds[:2],[("x86-m3",628650),("x86-cross",285974)],strict=True)),"rebuild both phone products")
    program=s["programs"]
    check(set(program)==set(MODES) and len(s["tasks"])==len(receipt["samples"])==120,"all modes")
    for i,key in enumerate(MODES):
        size,src,core,n,text,b,image=program[key]
        check(b==((n+8192+65535)//65536)*65536 and len(core)==len(text)==64,"body")
        check(s["tasks"][i]==[key,"stage3",size,src,0,0,b,b,image,1],"on-device compile")
        first,second,cross=builds[2+3*i:5+3*i]
        check(first[:5]==["x86-m3",key,size,src,0] and first[6]==images[key]
              and second[:7]==["host",*first[1:7]] and cross[:7]==["x86-cross",key,size,src,0,b,image],
              "independent x86 and ARM64 bytes")
    output={}
    counts=Counter()
    dependencies=0
    for row,call in zip(s["tasks"][8:],linux["calls"][26:],strict=True):
        name,key,n,msg,cap,status,rc,size,expected,plain=row
        check(key in MODES and name not in output and not cap and n<=1048576,"unique command")
        steps,dependency=s["invocations"][name]
        check(type(steps) is int and 0<steps<=4000000,"reference budget")
        if dependency:
            prev,offset=dependency
            prior=output[prev]
            check(prior[5]==0 and offset in (0,512) and n+offset==prior[7],"consumed earlier output")
            if offset:
                check(key=="roots" and prior[1]=="native" and size==n and expected==msg,"root vector")
            else:
                check(prior[1]=="decode" and prior[8]==msg and key in ("measure","controller","runtime","native"),
                      "decoded bytes")
            dependencies+=1
        if status:
            check(name.startswith("reject-") and row[5:]==[75,4294967295,0,EMPTY,0],"no refused output")
        else:
            check(not name.startswith("reject-") and rc==size>0 and plain==1,"successful plain rerun")
        check(call[:7]==[key,name,n,msg,2 if status else 0,size,expected],"complete Linux response "+name)
        counts[(key,status)]+=1
        output[name]=row
    check(dependencies==60 and len(output)==112 and set(output)==set(s["invocations"]),"all handoffs")
    check([counts[k,0] for k in MODES]==[18,12,1,1,12,6,18,12] and
          [counts[k,75] for k in MODES]==[3,8,1,1,3,5,3,8],"complete positive and negative sets")
    tags=("utf8","bom","le16","be16","le32","be32")
    check(all(output["decode-"+t][7:9]==[1777,MANIFEST] and output["read-"+t][7]==624 for t in tags)
          and len({output["read-"+t][8] for t in tags})==1,"six controller encodings")
    expected_bytes=sum(7+2*program[row[1]][3]+24+row[7]
                       for row in s["tasks"] if row[1]!="stage3")
    expected_bytes+=sum(7+2*272888+24+row[7] for row in s["tasks"][:8])
    check(suite["stream_bytes"]==expected_bytes and
          all(0<t<20000000000 and flag in (0,1) for t,flag in receipt["samples"])
          and sum(t for t,_ in receipt["samples"])<suite["elapsed_ns"],"complete Android observations")
    return dict(programs=len(program),worker_calls=len(output),successful_calls=80,
                refused_calls=32,local_handoffs=dependencies,linux_calls=len(linux["calls"]))


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
