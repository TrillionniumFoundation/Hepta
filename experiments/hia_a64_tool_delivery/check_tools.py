"""Offline checks for the queue, four delivered tools and every encoder case on both targets."""
from collections import Counter
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
PROFILE=HERE.parent/"hia_a64_scalar_delivery"
JOB=HERE.parent/"hia_a64_worker_job"
sys.path[:0]=[str(PROFILE),str(JOB)]
import check_profile as prior
from check_profile import check,pin,sha,wire,CLI

PINS={
    "phone/results.json":"ab908eb174d2da0ddb768a037275660d657ecb06f8e544fae8e5e7ca16de7a9a",
    "phone/trace.json":"c6f84df98b2bae9f4e0f828761fd26b20647e2b67cd7911edf9540b434a29e2e",
    "phone/schedule.json":"360155314dd122ebd5aaca359865bb8c3007bf214a7fbd5afe25f141fb7cebe7",
    "linux/linux.json":"fac4a6e294359c5c77837b4d5fe9a47817ad813bc1ead5e631177481112bc732",
}
TOOLS={"a":("arm64_scalar_packet",0),"b":("arm64_scalar_lowering",2480),
       "c":("arm64_encoding",40),"d":("arm64_object_container",4104)}


def read(folder=HERE/"result"):
    records={}
    for name,digest in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==digest,"changed "+name)
        records[name]=json.loads(raw)
    return records


def jobs(plan,linux,seed):
    events=plan["events"]
    table={row[0]:row[1:] for row in events}
    check(len(events)==len(table)==140 and events==linux["events"],"same inputs, decisions and outputs")
    expected={"source":("source-Q",46)}
    for label,(tool,cap) in TOOLS.items():
        n,src,_,_,_,size,image=plan["tools"][tool]
        args=dict(input_bytes=n,input_sha256=src,request_key=label,program=tool,capacity=cap,target="arm64-v8a")
        request=dict(arguments=args,catalog_sha256=plan["catalog"],profile_sha256=plan["config"],
                     schema="hia-agent-worker-request-v1",tool="fixture_compile")
        body=wire(request)
        key=sha(body)
        message=wire(dict(request,request_sha256=key))
        receipt=wire(dict(cancelled=False,exit_code=0,output_bytes=size,output_complete=True,
                          output_sha256=image,request_sha256=key,timed_out=False))
        check(plan["physical"][label]==[tool,cap,key,src,image] and
              seed["exports"][tool]==linux["exports"]["tool-"+tool]==[size,image],
              "original byte-count or cursor product "+label)
        check(table["build-"+label+"-compile"]==["stage3",n,src,size,image] and
              table["build-"+label+"-D"][-2:]==[len(receipt)+1,sha(b"P"+receipt)],"compile and publish "+label)
        for phase in ("build","deliver","restart"):
            name=phase+"-"+label
            check(table[name+"-admit"]==["q-gate",len(message),sha(message),len(body),key] and
                  table[name+"-terminal"]==["terminal",len(receipt),sha(receipt),16,sha(b"HIAJTV01"+pack("<Q",5))],
                  "request and receipt "+name)
            if phase!="build":
                check(table[name+"-R"][-2:]==[len(receipt)+1,sha(b"L"+receipt)],"fresh read "+name)
        for tag,status,suffix in (("duplicate-",47,"-C"),("capacity-",46,"-Q"),("replace-",57,"-R")):
            expected[tag+label]=(tag+label+suffix,status)
    check(len(plan["operations"])==25 and plan["operations"]==linux["operations"] and
          {k:rc for k,op,label,rc in plan["operations"] if rc}=={k:v[1] for k,v in expected.items()},
          "all refusals")
    for event,code in expected.values():
        check(table[event][-2:]==[3,sha(f"!{code}".encode())],"HIA refusal "+event)
    return len(expected)


def outputs(plan,phone,linux,seed):
    rows=plan["requests"]
    lookup={r[0]:r for r in rows}
    check(len(rows)==len(lookup)==72 and len(plan["links"])==52 and plan["links"]==linux["links"],
          "fixed pipeline")
    shape=Counter((r[1],r[4],r[5]) for r in rows)
    check(shape==Counter({(tool,cap,rc):counts[int(bool(rc))]
                          for (tool,cap),counts in zip(TOOLS.values(),((11,2),(11,1),(31,4),(11,1)),strict=True)
                          for rc in (0,75)}),"unaltered ABI and outcomes")
    links=Counter()
    for src,dst,offset,count in plan["links"]:
        a=lookup[src]
        b=lookup[dst]
        check(a[5]==b[5]==0 and count>0 and 0<=offset and offset+count<=a[7] and count<=b[2],
              "valid intermediate range")
        links[(a[1],b[1])]+=1
        if a[1]=="arm64_scalar_packet":
            check(offset==0 and count==a[7] and a[8]==b[3],"complete packet handoff")
        elif a[1]=="arm64_scalar_lowering":
            check(offset==16 and offset+count==a[7],"lowering body")
        else:
            check(a[1]=="arm64_encoding" and offset==8 and offset+count==a[7] and
                  dst=="arm64_object_container-hia_portable_u8_subtracted","encoded fragment")
    check(links==Counter({("arm64_scalar_packet","arm64_scalar_lowering"):11,
                          ("arm64_scalar_lowering","arm64_object_container"):10,
                          ("arm64_encoding","arm64_object_container"):31}),"all handoffs")
    check(len(plan["objects"])==11 and phone["exports"]==linux["exports"] and len(linux["exports"])==15,
          "all phone and Linux exports")
    for name,value in plan["objects"].items():
        row=lookup["arm64_object_container-"+name]
        check(value==linux["exports"]["object-"+name] and value[1]==seed["plan"]["objects"][name]
              and row[7]==value[0]+8 and not row[5],"same original object "+name)
    builds=linux["builds"]
    check(len(builds)==34,"full build count")
    native={}
    for i,(tool,cap) in enumerate(TOOLS.values()):
        group=builds[14+i*5:19+i*5]
        cross,text,other,obj,again=group
        doc=plan["tools"][tool]
        check(cross==["x86-cross",tool,*doc[:2],*doc[-2:]] and text[1]==tool+"-text"
              and obj[1]==tool+"-object" and other==["x86-m3",*text[1:]]
              and again==["x86-m3",*obj[1:]],"independent encoders "+tool)
        native[tool]=text[4]
    for record,platform in ((phone,"arm64"),(linux,"x86")):
        calls=record["pairs"]
        check([x[0] for x in calls["samples"]]==[r[0] for r in rows] and
              all(0<t<20_000_000_000 for name,t in calls["samples"]),"all execution clocks")
        size=0
        for name,tool,n,source,cap,status,rc,out,digest,plain in rows:
            length=plan["tools"][tool][3] if platform=="arm64" else native[tool]
            check((status==0 and rc==(0 if cap else out) and out>0 and (not cap or out<=cap)) or
                  (status==75 and rc>1048576 and out==0 and digest==sha(b"")),"ABI result "+name)
            size+=6+2*length+24+2*out
        check(size==calls["bytes"],"complete paired stream "+platform)


def validate(data):
    previous=prior.read()
    prior.validate(previous)
    base=previous["phone/results.json"]
    seed=json.loads((JOB/"result/seed/results.json").read_bytes())
    plan=data["phone/schedule.json"]
    phone=data["phone/results.json"]
    trace=data["phone/trace.json"]
    linux=data["linux/linux.json"]
    check(pin(plan)==PINS["phone/schedule.json"]==phone["schedule"]==linux["schedule"] and
          pin(phone)==trace["results_sha256"]==linux["android"],"linked evidence")
    check(phone["schema"]=="hepta.hia.tool-delivery-android.v1" and
          linux["schema"]=="hepta.hia.tool-delivery-linux.v1" and linux["clean"] is True and
          linux["observer"]==sha((HERE/"tool_linux.py").read_bytes()) and
          linux["caller"]==sha((HERE/"cursor.c").read_bytes()) and
          phone["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("author_tools.py","tool_plan.py","tool_flow.py","run_cli.py","trace_tools.py")} and
          phone["sources"]["parent"]=={k:base["sources"]["local"][k] for k in ("author_profile.py","queue.sh")}
          and phone["sources"]["worker"]==base["sources"]["queue"] and
          phone["sources"]["controller"]==base["sources"]["policy"],"unchanged controllers and comparators")
    dev=phone["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and "incomplete" not in phone and
          dev["cleanup_confirmed"] is True and dev["pin_rechecked"] is True and dev["sources"]==base["device"]["sources"]
          and phone["commit"]==base["commit"] and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"]
          and trace["counts"]==dict(python=1,git=60,adb=69) and phone["host_process_requests"]["adb"]==69
          and trace["trace_driver_sha256"]==sha((HERE/"trace_tools.py").read_bytes())
          and phone["suite"]["controls"]==dict(badseed=91,badchild=92) and
          [g["generation"] for g in phone["generations"]]==[1,2,3] and
          all(g["before"]==g["after"] and g["product"]==CLI for g in phone["generations"]),
          "physical source boot and cleanup")
    refusals=jobs(plan,linux,seed)
    outputs(plan,phone,linux,seed)
    check([r[0] for r in phone["queue"]["samples"]]==[r[0] for r in plan["events"]] and
          all(0<t<20_000_000_000 for name,t in phone["queue"]["samples"]),"all queue clocks")
    sections={k:v[3] for k,v in plan["programs"].items()}
    sections["stage3"]=272888
    setup=sum(7+2*272888+24+v[5] for v in plan["programs"].values())
    n=sum(3+r[2]+r[4] for r in plan["events"])+3*len(plan["operations"])+sum(v[5] for v in plan["tools"].values())
    m=n+sum(2*sections[r[1]]+24 for r in plan["events"])
    check(n==linux["queue"]["bytes"] and m==phone["queue"]["bytes"] and
          setup+m+phone["pairs"]["bytes"]==phone["suite"]["stream_bytes"] and
          linux["streams"]==[dev["stdout_bytes"],phone["suite"]["stream_bytes"]],"reconstructed sizes")
    return dict(unknown_abi_or_identity_refusals=refusals,delivered_encoders=4,queue_events=140,
                matched_pairs=72,valid=64,invalid=8,objects=11,links=52,streams=linux["streams"])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
