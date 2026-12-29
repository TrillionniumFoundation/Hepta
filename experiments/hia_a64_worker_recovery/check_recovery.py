"""Check the retained queue, policy transitions and 22 paired native scalar runs."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
DELIVERY=HERE.parent/"hia_a64_worker_delivery"
sys.path.insert(0,str(DELIVERY))
import check_delivery as prior
from check_delivery import check,sha,pin

PINS={
    "phone/results.json":"699a55eee13140255af71226937f0a95ec0ce810560dcb399ac763485e71b2f9",
    "phone/trace.json":"bb61c8d440b428ada7f45c73cd3e63fc5d1dde26ec7439ed3f68ce19ada82bc6",
    "phone/schedule.json":"26b88cce87b91ae8349b10e883d4b5583a43ee84fe339b691717a9dcedf596af",
    "linux/linux.json":"972fdfa6e18fe740e98b846193be5a4997ba126f4a7774b095f83eb6995ae7a3",
}
A=prior.SUM[1]
B="f849991ac6f849440ab14af637b135b5adcd5c034d5caa8c30f240af5eadeb7f"


def read(folder=HERE/"result"):
    records={}
    for name,expected in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==expected,"retained "+name)
        records[name]=json.loads(raw)
    return records


def timeline(rows,sizes):
    active="-"
    pending="-"
    healthy=True
    times=["build-B","build-policy"]
    calls=[]
    observed={}
    lengths=[]
    statuses=Counter()
    for name,frame,answer,status,payload,value in rows:
        if name=="corrupt-active":
            healthy=False
        if name=="invalid-pointer":
            healthy=True
            active="x"
        op=frame[0]
        check(frame[1:]==active+pending+A+(B if healthy else sha(b"x")),"actual state "+name)
        response="!"
        if op=="I" and active==pending=="-":
            response="WA"
        elif op=="P" and active=="A" and pending=="-" and healthy:
            response="PB"
        elif op=="C" and active=="A" and pending=="B" and healthy:
            response="WB"
        elif op=="K" and active=="B" and pending=="-":
            response="WA"
        elif op in ("R","S"):
            valid=pending=="-" and (active=="A" or active=="B" and healthy)
            if valid:
                response=("K" if op=="R" else "X")+active
            elif op=="R":
                response="WA"
        check(response==answer and status==(48 if response=="!" else 49 if name=="after-rename-cut" else 0),
              "HIA action and observed exit "+name)
        statuses[status]+=1
        if answer[0]=="W":
            active=answer[1]
            if status!=49:
                pending="-"
        elif answer=="PB":
            pending="B"
        times.append(name+"-decision")
        if answer.startswith("X"):
            check(type(value) is int and 0<=value<2**32 and payload in sizes and
                  observed.get((active,payload),value)==value,"native scalar "+name)
            observed[active,payload]=value
            calls.append(name+"-scalar")
            times.append(name+"-scalar")
            lengths.append(value if value<=1048576 else 0)
        else:
            check(value is None,"no unauthorized process "+name)
    check(len(rows)==46 and len(calls)==22 and len(observed)==12 and
          all(observed["A",key]!=observed["B",key] for key in sizes) and
          observed["A","empty"]==5381 and observed["B","empty"]==5382 and
          active=="A" and pending=="-" and statuses[49]==1,"restored original")
    return times,calls,lengths,statuses


def validate(data):
    old=prior.read()
    prior.validate(old)
    s=data["phone/schedule.json"]
    a=data["phone/results.json"]
    t=data["phone/trace.json"]
    b=data["linux/linux.json"]
    check(pin(s)==PINS["phone/schedule.json"]==a["schedule"]==b["schedule"] and
          pin(a)==t["results_sha256"]==b["android"] and s["queue"]==pin(old["phone/schedule.json"]),"lineage")
    check(a["schema"]=="hepta.hia.worker-recovery-android.v1" and
          b["schema"]=="hepta.hia.worker-recovery-linux.v1" and b["clean"] is True and
          a["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("recovery_flow.py","recovery_plan.py","slot.sh","run_cli.py","trace_recovery.py")} and
          a["sources"]["prior"]=={k:sha((DELIVERY/k).read_bytes()) for k in
          ("author_delivery.py","delivery_flow.py","delivery_plan.py","delivery.sh")} and
          b["observer"]==sha((HERE/"recovery_linux.py").read_bytes()) and
          b["queue_observer"]==sha((DELIVERY/"delivery_linux.py").read_bytes()),"complete sources")
    dev=a["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and dev["pin_rechecked"] is True and
          dev["cleanup_confirmed"] is True and "failure" not in dev and "incomplete" not in a and
          dev["sources"]==old["phone/results.json"]["device"]["sources"] and dev["stdout_bytes"]==2948143 and
          [g["generation"] for g in a["generations"]]==[1,2,3] and
          all(g["product"]==prior.CLI and g["before"]==g["after"] and g["elapsed_ns"]>0 for g in a["generations"]),
          "same physical source bootstrap")
    check(t["counts"]==dict(python=1,git=60,adb=a["host_process_requests"]["adb"]) and
          t["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
          t["binaries"]["adb"]==a["adb_sha256"] and t["binaries"]["git"]==a["git_sha256"] and
          t["trace_driver_sha256"]==sha((HERE/"trace_recovery.py").read_bytes()) and
          a["suite"]["controls"]==dict(badseed=91,badchild=92),"observed transfers")
    oldphone=old["phone/results.json"]
    oldlinux=old["linux/linux.json"]
    check(s["inventory"]==a["plan"] and a["plan"]["tasks"]==oldphone["plan"]["tasks"] and
          a["control"]["events"]==oldphone["control"]["events"] and
          a["exports"]==b["delivered"]==oldphone["exports"] and a["exports"]["bytesum-arm64"]==[65536,A] and
          len(a["samples"])==92 and len(a["control"]["samples"])==101 and
          all(0<t<20_000_000_000 and f in (0,1) for t,f in a["samples"]+a["control"]["samples"]),"delivery observations")
    check(all(b[k]==oldlinux[k] for k in ("prior","tasks","journal","images","differences","runner","driver")) and
          [row[:6] for row in b["builds"]]==[row[:6] for row in oldlinux["builds"]] and
          b["control"]["events"]==oldlinux["control"]["events"],"independent queue")
    check(s["images"]["A"][4:]==[65536,A] and s["images"]["B"][4:]==[65536,B] and
          s["images"]["A"][1]!=s["images"]["B"][1] and s["inputs"]["capacity"][0]==1048576,
          "two images and maximal input")
    android=a["recovery"]
    linux=b["recovery"]
    times,calls,lengths,statuses=timeline(s["rows"],s["inputs"])
    check([r[0] for r in android["samples"]]==times and [r[0] for r in linux["samples"]]==calls and
          all(0<t<20_000_000_000 for _,t in android["samples"]+linux["samples"]),"complete clocks")
    builds=linux["builds"]
    check(len(builds)==13 and builds[0][4]==builds[1][4]==linux["policy"] and
          all(builds[2+i][3:]==s["images"][key][4:] for i,key in enumerate(("A","B","policy"))) and
          linux["observer"]=="183b169ea48d081d8f1d446b7205ad9dbc1aeb3307c4b332ca951e5d8ed8f150",
          "native policy, guarded caller and cross builds")
    for i,key in enumerate(("A","B")):
        group=builds[5+4*i:9+4*i]
        check(group[0][1:]==group[1][1:] and group[2][1:]==group[3][1:] and group[0][3]==1549 and
              group[2][3]==2128 and [group[0][4],group[2][4]]==linux["versions"][key],"two known ELF objects")
    common=sum(131+len(row[2])+3 for row in s["rows"])+sum(lengths)+1
    expected=common+sum(2*272888+24+s["images"][key][4] for key in ("B","policy"))
    expected+=len(s["rows"])*(2*s["images"]["policy"][2]+24)+len(calls)*(3+2*1240+24)
    check(android["bytes"]==expected and linux["bytes"]==common+len(calls)*(2*1549+24) and
          a["suite"]["stream_bytes"]==oldphone["suite"]["stream_bytes"]+expected and
          b["streams"]==[2948143,a["suite"]["stream_bytes"]],"all resident image and response bytes")
    return dict(recovery_processes=46,paired_scalar_runs=22,above_cli_capacity=lengths.count(0),
                refusals=statuses[48],linux_extra_builds=13,android_observations=263,final="A")


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
