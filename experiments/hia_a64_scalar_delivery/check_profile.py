"""Verify the original state machine and the new job, result and product bindings offline."""
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
SCALAR=HERE.parent/"hia_a64_scalar_cli"
sys.path.insert(0,str(SCALAR))
import check_scalar as prior
from check_scalar import check,pin,sha,CLI

PINS={
    "phone/results.json":"2866c27f3fd63445d23498e3995787ac21fbb0142b1041fa30729cbb23f2cd37",
    "phone/trace.json":"af18c28da80304a36f4875a0f2d0549f458d55dcae5fe6bc9637b2c1d6b9ae16",
    "phone/schedule.json":"635fe5b364d954cac50a2a01c6d3b28ac1f8e1f823a4e5ae3b5424fceb8d6e29",
    "linux/linux.json":"b9c4ad2c4e71630aa94fe207be9a8fbbfe54389d4ee7ac62df5d4187f45064d1",
}
LABELS={"a":("A",None),"b":("A","u32le"),"c":("B",None),"d":("B","u32le")}


def read(folder=HERE/"result"):
    records={}
    for name,digest in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==digest,"changed "+name)
        records[name]=json.loads(raw)
    return records


def wire(doc):
    return json.dumps(doc,separators=(",",":"),sort_keys=True).encode()


def matrix(plan,phone,linux,original,legacy):
    deliveries=plan["deliveries"]
    events=plan["events"]
    table={row[0]:row[1:] for row in events}
    check(len(events)==len(table)==178 and events[2:]==linux["events"],"same controller and child events")
    check(set(deliveries)==set(LABELS)==set(phone)==set(linux["delivered"]),"complete product table")
    pairs=[]
    expected={}
    for label,(version,mode) in LABELS.items():
        source_n,source_hash,_,_,old_n,old_hash=legacy["images"][version]
        src,n,prepared,_,_,new_n,new_hash=original["programs"][version]
        check(source_hash==src and prepared!=src and old_hash!=new_hash,"distinct conventions")
        args=dict(input_bytes=source_n,input_sha256=src,request_key=label,target="arm64-v8a")
        if mode is None:
            n,prepared=source_n,src
            size,digest=old_n,old_hash
        else:
            args["result"]=mode
            size,digest=new_n,new_hash
        request=dict(arguments=args,catalog_sha256=plan["catalog"],profile_sha256=plan["config"],
                     schema="hia-agent-worker-request-v1",tool="fixture_compile")
        body=wire(request)
        identity=sha(body)
        message=wire(dict(request,request_sha256=identity))
        receipt=wire(dict(cancelled=False,exit_code=0,output_bytes=size,output_complete=True,
                          output_sha256=digest,request_sha256=identity,timed_out=False))
        check(deliveries[label]==[version,mode,identity,src,prepared,size,digest] and
              phone[label]==linux["delivered"][label]==[size,digest],"matching convention "+label)
        tag="submit-"+label
        check(table[tag+"-build"]==["stage3",n,prepared,size,digest] and
              table[tag+"-admit"]==["q-gate",len(message),sha(message),len(body),identity] and
              table["deliver-"+label+"-admit"]==table[tag+"-admit"] and
              table[tag+"-D"][-2:]==[len(receipt)+1,sha(b"P"+receipt)] and
              table["deliver-"+label+"-R"][-2:]==[len(receipt)+1,sha(b"L"+receipt)] and
              table[tag+"-terminal"]==table["deliver-"+label+"-terminal"]==
              ["terminal",len(receipt),sha(receipt),16,sha(b"HIAJTV01"+pack("<Q",5))],
              "source, publication and readback "+label)
        pairs.append(digest)
        expected["duplicate-"+label]=("duplicate-"+label+"-C",47)
    for key in ("unknown-order","missing-result","added-result","wrong-target","wrong-source","wrong-job"):
        expected[key]=(key+"-Q",46)
    expected["post-claim-source"]=("post-claim-source",58)
    for case in ("implicit-as-u32le","u32le-as-implicit","wrong-version"):
        expected["publish-"+case]=("publish-"+case,57)
        expected["recover-"+case]=("recover-"+case+"-R",57)
    expected["stale-claim"]=("stale-claim-R",50)
    expected["stale-receipt"]=("stale-receipt-R",52)
    check(len(expected)==19 and [*linux["operations"]]==plan["operations"] and len(plan["operations"])==27
          and {name:code for name,_,code in plan["operations"] if code}=={k:v[1] for k,v in expected.items()},
          "complete refusal matrix")
    for command,status in expected.values():
        check(table[command][-2:]==[3,sha(f"!{status}".encode())],"HIA rejection "+command)
    damaged=sha(b"x")
    for row in legacy["rows"]:
        name,frame=row[:2]
        input_pairs=pairs.copy()
        if frame[-64:]==damaged:
            input_pairs[3]=damaged
        decision=frame[3:].encode()
        check(table["pair-"+name]==["q-control",257,sha(("V"+"".join(input_pairs)).encode()),
                                    128,sha(decision)],"typed and original pair "+name)
    return len(expected)


def validate(data):
    old=prior.read()
    prior.validate(old)
    earlier=old["phone/results.json"]
    reference=old["linux/linux.json"]
    original=old["phone/schedule.json"]
    legacy=prior.prior.read()["phone/schedule.json"]
    a=data["phone/results.json"]
    b=data["linux/linux.json"]
    plan=data["phone/schedule.json"]
    trace=data["phone/trace.json"]
    check(pin(plan)==a["schedule"]==b["schedule"]==PINS["phone/schedule.json"] and
          pin(a)==b["android"]==trace["results_sha256"] and plan["prior"]==pin(original),
          "linked trials")
    dev=a["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and
          dev["pin_rechecked"] is True and dev["cleanup_confirmed"] is True and "incomplete" not in a and
          dev["sources"]==earlier["device"]["sources"] and dev["stdout_bytes"]==2948143 and
          a["commit"]==earlier["commit"] and a["suite"]["controls"]==dict(badseed=91,badchild=92) and
          trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
          trace["counts"]==dict(python=1,git=60,adb=69) and a["host_process_requests"]["adb"]==69 and
          trace["trace_driver_sha256"]==sha((HERE/"trace_profile.py").read_bytes()),"physical source boot and cleanup")
    check(a["schema"]=="hepta.hia.scalar-delivery-android.v1" and b["schema"]=="hepta.hia.scalar-delivery-linux.v1"
          and b["clean"] is True and b["observer"]==sha((HERE/"profile_linux.py").read_bytes()) and
          b["native"]==sha((HERE/"native_queue.py").read_bytes()) and b["scalar_observer"]==reference["observer"]
          and a["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("author_profile.py","profile_flow.py","profile_plan.py","queue.sh","run_cli.py","trace_profile.py")} and
          a["sources"]["parent"]=={k:earlier["sources"]["local"][k] for k in
          ("scalar_adapter.py","scalar_flow.py","scalar_plan.py")} and
          all(a["sources"][k]==earlier["sources"][k] for k in earlier["sources"] if k!="local"),
          "unchanged observers and inherited programs")
    check([g["generation"] for g in a["generations"]]==[1,2,3] and
          all(g["product"]==CLI and g["before"]==g["after"] for g in a["generations"]) and
          a["plan"]==plan["inventory"] and a["plan"]["tasks"]==earlier["plan"]["tasks"] and
          a["control"]["events"]==earlier["control"]["events"] and a["exports"]==earlier["exports"]==b["delivered"]
          and all(a[k]["bytes"]==earlier[k]["bytes"] and
          [x[0] for x in a[k]["samples"]]==[x[0] for x in earlier[k]["samples"]] and
          all(0<x[1]<20_000_000_000 for x in a[k]["samples"]) for k in ("recovery","scalar"))
          and all(b[k]==reference[k] for k in ("tasks","prior","journal","images","differences")) and
          all(b["recovery"][k]==reference["recovery"][k] for k in ("versions","builds","policy","bytes")) and
          [r[0] for r in b["recovery"]["samples"]]==[r[0] for r in reference["recovery"]["samples"]],
          "identical recovery and direct scalar cases")
    prior.outputs(original,legacy,a["scalar"]["plain"],b["scalar"]["executions"])
    check(a["scalar"]["plain"]==earlier["scalar"]["plain"] and
          all([r[:-1] for r in b["scalar"][k]]==[r[:-1] for r in reference["scalar"][k]]
              for k in ("builds","executions")),"original plain stdout and status")
    refusals=matrix(plan,a["published"],b["profile"],original,legacy)
    profile=a["profile"]
    check([row[0] for row in profile["samples"]]==[row[0] for row in plan["events"]] and
          all(0<t<20_000_000_000 for name,t in profile["samples"]),"ordered resident observations")
    lengths={"stage3":272888,"config":234172,"terminal":132592}
    for k,record in plan["programs"].items():
        lengths[k]=record[2]
    total=3*len(plan["operations"])+sum(row[5] for row in plan["deliveries"].values())+128
    nonnative=total
    for name,tool,size,digest,n,out in plan["events"]:
        total+=3+size+2*lengths[tool]+24+n
        if not name.startswith("compile-"):
            nonnative+=3+size+n
    check(total==profile["bytes"] and nonnative==b["profile"]["stream"][0] and
          total+earlier["suite"]["stream_bytes"]==a["suite"]["stream_bytes"] and
          b["streams"]==[dev["stdout_bytes"],a["suite"]["stream_bytes"]],"all stream sizes")
    return dict(physical_events=178,linux_matching_events=176,products=4,refusals=refusals,
                plain_zero_exit_scalars=22,linux_cli_matches=31,slot_steps=46,stream_bytes=b["streams"][1])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
