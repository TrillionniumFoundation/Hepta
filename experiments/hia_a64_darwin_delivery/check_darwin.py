"""Check the dual-target emission, custody and two real Apple Silicon observer runs."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LINK=HERE.parent/"hia_a64_link_delivery"
sys.path[:0]=[str(HERE),str(LINK)]
import check_link as prior
from check_link import vectors,check,sha,pin,CLI
from mac_observe import SUPPORT,PLAN

PINS={
    "phone/results.json":"3891e1afe664abcf37499ae65d05f2dca8ddf446614a96dc8add63ee6dbcf4a6",
    "phone/trace.json":"9654ffe9441d38ca782fd0ae1f739bf516a0e83981f132e778d30bdd2164ee60",
    "phone/schedule.json":"c73732c6c02ee6e95d5b1b39ad09e45cdd1cd7e666dd6489632b8d5809ae5933",
    "linux/linux.json":"9090caeb8ac84f4f66dabbdfdd2e0ebc31df5ba1eca1e6f8cfc1add759bef484",
    "mac/mac.json":"f4d5fe6a94172a5d62f0a87a262f3c237d1dca58eccfebd9d034cce72699d79b",
}


def read(folder=HERE/"result"):
    records={}
    for name,digest in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==digest,"changed "+name)
        records[name]=json.loads(raw)
    return records


def targets(plan,android,linux,mac,base):
    check(plan["container"]==android["exports"]["tool-arm64_object_container"][1] and
          len(plan["entries"])==len(linux["machos"])==11 and len(android["exports"])==48,"container and exports")
    values={}
    for row,case,reference in zip(plan["entries"],base["cases"],vectors(),strict=True):
        name,key,n,digest,size,image,input_n,request,response=row
        tag,raw,answer=reference
        check(name==case[0]==tag and key==case[1] and [n,digest]==case[4:6] and input_n==64+len(name)+n
              and [size,image]==android["exports"]["macho-"+name]==linux["machos"]["macho-"+name]
              and image!=case[3] and size>n and
              [len(answer),sha(answer)]==android["exports"]["vector-"+key]==[case[8]*8,case[10]],
              "same text and integer vector "+name)
        values[name]=[len(answer),sha(answer)]
    check(mac["system"]=="Darwin" and mac["arch"]=="arm64" and mac["clean"] is True and
          mac["schema"]=="hepta.hia.darwin-delivery-mac.v1" and mac["support"]==SUPPORT and
          mac["script"]==sha((HERE/"mac_observe.py").read_bytes()) and
          mac["transfer"]==linux["transfer"] and mac["schedule"]==linux["schedule"]==PLAN and
          mac["android"]==linux["android"],"verified cross-device transfer and official comparator")
    observed=mac["observer"]
    for key,count in (("c",217),("S",4)):
        obj=observed[key]
        rel=obj["relocations"]
        check(rel["total"]==sum(rel["types"].values())==count and obj["bytes"]>count*8,"observed relocations "+key)
        check(rel["references"]==({k:2 for k in values} if key=="c" else {}),"external HIA references")
    check(len(mac["trials"])==2 and mac["trials"][0]["raw"][1]!=mac["trials"][1]["raw"][1],
          "two separately observed executions")
    registers=["x0"]+["x"+str(i) for i in range(18,30)]+["sp"]
    for run in mac["trials"]:
        check(run["exit"]==0 and run["cases"]==868 and run["programs"]==11 and
              run["checked"]==registers and run["stable"] is True and run["rx"] is True and
              run["mapping_phases"]==[11,11] and run["results"]==values,"whole Apple Silicon comparison")


def validate(data):
    original=prior.read()
    prior.validate(original)
    baseline=original["phone/results.json"]
    old=original["linux/linux.json"]
    plan=data["phone/schedule.json"]
    phone=data["phone/results.json"]
    trace=data["phone/trace.json"]
    linux=data["linux/linux.json"]
    mac=data["mac/mac.json"]
    check(pin(plan)==PINS["phone/schedule.json"]==phone["schedule"]==linux["schedule"] and
          pin(phone)==trace["results_sha256"]==linux["android"] and plan["prior"]==baseline["schedule"],
          "linked evidence")
    check(phone["schema"]=="hepta.hia.darwin-delivery-android.v1" and
          linux["schema"]=="hepta.hia.darwin-delivery-linux.v1" and linux["clean"] is True and
          linux["observer"]==sha((HERE/"darwin_linux.py").read_bytes()) and linux["previous"]==old["observer"] and
          linux["caller"]==old["caller"] and phone["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("darwin_flow.py","run_cli.py","trace_darwin.py")} and
          phone["sources"]["links"]=={k:baseline["sources"]["local"][k] for k in
          ("author_link.py","link_plan.py","link_flow.py")} and all(
              phone["sources"][k]==baseline["sources"][k] for k in baseline["sources"] if k!="local"),
          "stable sources")
    dev=phone["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and "incomplete" not in phone and
          dev["cleanup_confirmed"] is True and dev["pin_rechecked"] is True and dev["sources"]==baseline["device"]["sources"]
          and phone["commit"]==baseline["commit"] and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"]
          and trace["counts"]==dict(python=1,git=60,adb=74) and phone["host_process_requests"]["adb"]==74
          and trace["trace_driver_sha256"]==sha((HERE/"trace_darwin.py").read_bytes())
          and phone["suite"]["controls"]==dict(badseed=91,badchild=92) and
          [g["generation"] for g in phone["generations"]]==[1,2,3] and
          all(g["before"]==g["after"] and g["product"]==CLI for g in phone["generations"]),
          "physical source boot and cleanup")
    check(plan["inventory"]==phone["plan"] and phone["plan"]["tasks"]==baseline["plan"]["tasks"] and
          all(linux[k]==old[k] for k in ("builds","links","exports","events","operations","queue","link","images"))
          and all(phone["exports"][k]==v for k,v in baseline["exports"].items()),"same complete producer pipeline")
    for current,reference,keys in ((phone,baseline,("queue","pairs","link")),(linux,old,("pairs",))):
        for k in keys:
            check(current[k]["bytes"]==reference[k]["bytes"] and
                  [r[0] for r in current[k]["samples"]]==[r[0] for r in reference[k]["samples"]] and
                  all(0<t<20_000_000_000 for name,t in current[k]["samples"]),"producer observations")
    targets(plan,phone,linux,mac,original["phone/schedule.json"])
    for record,length in ((phone,28360),(linux,linux["builds"][-4][4])):
        size=sum(row[6]+2*length+24+2*(8+row[4])+row[4] for row in plan["entries"])
        check(size==record["darwin"]["bytes"] and
              [r[0] for r in record["darwin"]["samples"]]==[row[0] for row in plan["entries"]] and
              all(0<t<20_000_000_000 for _,t in record["darwin"]["samples"]),"container observations")
    check(phone["darwin"]["bytes"]+baseline["suite"]["stream_bytes"]==phone["suite"]["stream_bytes"]
          and [dev["stdout_bytes"],phone["suite"]["stream_bytes"]]==linux["streams"],"complete byte counts")
    return dict(phone_macho=11,mac_runs=2,mac_cases=1736,observer_relocations=221,
                observer_hia_references=22,phone_cases=1736,linux_cases=868,streams=linux["streams"])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
