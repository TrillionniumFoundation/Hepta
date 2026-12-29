"""Verify the complete portable corpus, delivered artifacts and both independent observers."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
TOOLS=HERE.parent/"hia_a64_tool_delivery"
sys.path[:0]=[str(HERE),str(TOOLS)]
import check_tools as prior
from check_tools import check,pin,sha,CLI
from vectors import vectors

PINS={
    "phone/results.json":"e2accdcb0d4818c1863ba7c6a5937365e72f4272783f3b0e98eb62c38bc74f31",
    "phone/trace.json":"123d254832978618f0b3dad2c800bd88a65dc966a9fbd4cb5882692885c8a2bc",
    "phone/schedule.json":"4555704df5b23117a7d2d182c9a08656134e60410576f5c0cd3026a434b25df1",
    "linux/linux.json":"0aba24a7ff4f640875faf2d3f4812c455bb6f087135b3616a088df8f0a370e52",
}


def read(folder=HERE/"result"):
    records={}
    for name,digest in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==digest,"changed "+name)
        records[name]=json.loads(raw)
    return records


def scalar(plan,phone,linux,base):
    cases=plan["cases"]
    rows=plan["observations"]
    events={r[0]:r for r in rows}
    local=linux["link"]["records"]
    calls={(r[0],r[1]):r[2:] for r in local}
    check(len(cases)==11 and len(rows)==len(events)==30 and len(calls)==len(local)==54,
          "all expected links and calls")
    check(plan["slot"]==[8192,4648,476] and
          plan["sites"]==[[1884+i*108,3036] for i in range(6)]+[[2564,4648],[2656,3840]] and
          plan["caller"]=="04b0ba18e265e90d79f1d5f72c930b802e1e10b1a90638828ee4f9759e99596c",
          "reviewed six-cell caller")
    check(len(phone["exports"])==37 and all(phone["exports"][k]==v for k,v in linux["exports"].items()),
          "all original objects and tools")
    count=0
    for i,(case,oracle) in enumerate(zip(cases,vectors(),strict=True)):
        name,key,size,obj,n,code,text,image,tests,arguments,results,comparator=case
        label,raw,answer=oracle
        check(key==chr(97+i) and name==label and 0<n<=452 and n%4==0 and tests*8==len(answer)
              and arguments==sha(raw) and results==sha(answer) and [size,obj]==base["objects"][name],
              "approved object and reference integer values "+key)
        check(phone["exports"]["object-"+name]==[size,obj] and phone["exports"]["image-"+key]==[65536,image] and
              phone["exports"]["vector-"+key]==[tests*8,results],"actual file and vector "+key)
        build=events["link-"+key]
        run=events["run-"+key]
        check(build[1:5]==["linker",plan["linker"][2],plan["linker"][3],65537+size] and
              build[6:]==[65536,image,0,0,False] and
              run[1:]==[key+".linked",5124,text,tests*48,arguments,tests*8,results,0,0,True],
              "same executable and paired output "+key)
        host="linux-"+key
        check(calls["linux-linker","link-"+key]==[build[4],build[5],0,65536,image] and
              calls["host",host]==calls["x86-m3",host] and calls["host",host][1]==comparator and
              calls["host",host][-1]==linux["link"]["images"][host] and
              calls[host,"run-"+key]==[tests*48,arguments,0,tests*8,results],
              "reproduced target image and independent native output "+key)
        count+=tests
    for tag in ("short","unknown","wrong-object","wrong-caller","truncated","short-cases"):
        event=events[tag]
        caller="linux-a" if tag=="short-cases" else "linux-linker"
        check(event[6:9]==[0,sha(b""),75] and calls[caller,tag]==[event[4],event[5],2,0,sha(b"")],
              "refused control "+tag)
    for name,identity in (("caller",plan["caller"]),("linker",plan["linker"][-1])):
        event=events["build-"+name]
        check(event[7]==identity and calls["x86-cross",name]==[event[4],event[5],0,event[6],identity],
              "same ARM64 product "+name)
    return count


def validate(data):
    previous=prior.read()
    prior.validate(previous)
    base=previous["phone/results.json"]
    native=previous["linux/linux.json"]
    plan=data["phone/schedule.json"]
    phone=data["phone/results.json"]
    trace=data["phone/trace.json"]
    linux=data["linux/linux.json"]
    check(pin(plan)==PINS["phone/schedule.json"]==phone["schedule"]==linux["schedule"] and
          pin(phone)==trace["results_sha256"]==linux["android"] and plan["prior"]==base["schedule"],
          "linked evidence")
    check(phone["schema"]=="hepta.hia.link-delivery-android.v1" and
          linux["schema"]=="hepta.hia.link-delivery-linux.v1" and linux["clean"] is True and
          linux["observer"]==sha((HERE/"link_linux.py").read_bytes()) and linux["previous"]==native["observer"] and
          linux["caller"]==native["caller"] and phone["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("author_link.py","link_plan.py","link_flow.py","run_cli.py","trace_link.py")} and
          phone["sources"]["inherited"]=={k:base["sources"]["local"][k] for k in
          ("author_tools.py","tool_plan.py","tool_flow.py")} and all(
              phone["sources"][k]==base["sources"][k] for k in base["sources"] if k!="local"),"stable sources")
    dev=phone["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and "incomplete" not in phone and
          dev["cleanup_confirmed"] is True and dev["pin_rechecked"] is True and dev["sources"]==base["device"]["sources"]
          and phone["commit"]==base["commit"] and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"]
          and trace["counts"]==dict(python=1,git=60,adb=phone["host_process_requests"]["adb"]) and
          trace["trace_driver_sha256"]==sha((HERE/"trace_link.py").read_bytes())
          and phone["suite"]["controls"]==dict(badseed=91,badchild=92) and
          [g["generation"] for g in phone["generations"]]==[1,2,3] and
          all(g["before"]==g["after"] and g["product"]==CLI for g in phone["generations"]),
          "physical source boot and cleanup")
    check(plan["inventory"]==phone["plan"] and phone["plan"]["tasks"]==base["plan"]["tasks"] and
          all(linux[k]==native[k] for k in ("builds","links","exports","events","operations","queue","images")),
          "prior tool pipeline")
    for current,reference,keys in ((phone,base,("queue","pairs")),(linux,native,("pairs",))):
        for k in keys:
            check(current[k]["bytes"]==reference[k]["bytes"] and
                  [r[0] for r in current[k]["samples"]]==[r[0] for r in reference[k]["samples"]] and
                  all(0<t<20_000_000_000 for name,t in current[k]["samples"]),"producer observations")
    cases=scalar(plan,phone,linux,previous["phone/schedule.json"])
    size=sum(3+row[4]+2*row[2]+24+row[6]+(3+row[6] if row[10] else 0) for row in plan["observations"])
    check(cases==868 and [r[0] for r in phone["link"]["samples"]]==[r[0] for r in plan["observations"]]
          and all(0<t<20_000_000_000 for name,t in phone["link"]["samples"]) and
          size==phone["link"]["bytes"] and size+base["suite"]["stream_bytes"]==phone["suite"]["stream_bytes"]
          and [dev["stdout_bytes"],phone["suite"]["stream_bytes"]]==linux["streams"],"all observed bytes")
    return dict(cases=cases,linked_images=11,phone_scalar_calls=cases*2,linux_scalar_calls=cases,
                negative_controls=6,streams=linux["streams"])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
