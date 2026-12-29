"""Validate the observed relocation inputs, decisions, external cross-links and scalar vectors."""
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
LINK=HERE.parent/"hia_a64_link_delivery"
sys.path[:0]=[str(HERE),str(LINK)]
import check_link as prior
from check_link import check,pin,sha,CLI
from vectors import vectors

PINS={
    "phone/results.json":"38f6f45cf74c98397c498d75df9a497d08b61c3137aa8cd5f9cfe58cf2f2b969",
    "phone/trace.json":"dab2c487c6a08606b9e2d6e26c3b9d6474196e280ef16951e23cd8a77684e699",
    "phone/schedule.json":"72ffc6800c49d1cd844340232501f53bddf5c00dad793b68cb108c790d75f8e9",
    "linux/linux.json":"e22e4ab5b5fcf9d5537f4c86736f1543f254beae111bebbc9510249f76798b52",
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
    local=linux["relocation"]
    index={(r[0],r[1]):r[2:] for r in local["records"]}
    check(len(cases)==len(local["linked"])==11 and len(rows)==len(events)==32 and
          len(index)==len(local["records"])==25,"all direct observations")
    limits=[0,3036,3840,4648,4692]
    symbols=[{"name":"f"+str(i),"global":i==0,"offset":limits[i],"size":limits[i+1]-limits[i]} for i in range(4)]
    rel=[dict(offset=offset,symbol=name,type=283,addend=0) for offset,name in
         ([(1884+108*i,"f1") for i in range(6)]+[(2564,"f3"),(2656,"f2"),(4680,"__hia_scalar")])]
    check(plan["symbols"]==symbols and plan["relocations"]==rel and plan["locations"]==[4760,5264,4692,4704],
          "exact object layout and CALL26 sites")
    check(plan["object"]==[5712,"6ba8531c958a5957c2cdf56b4e6dca86f60d1bd516c6c7151f4ed99c952d0335"]==
          phone["exports"]["rela-emit"]==local["caller"]==events["emit"][6:8] and
          index["r-writer","emit"]==[65536,base["caller"],0,*plan["object"]],"true caller object")
    check(len(phone["exports"])==60 and local["flags"]==["-m","aarch64elf","--oformat=binary","-Ttext=0x402000"],
          "independent LLD link")
    total=0
    for row,old,link,reference in zip(cases,base["cases"],local["linked"],vectors(),strict=True):
        name,key,n,identity,text,image,count,digest=row
        tag,raw,answer=reference
        check(tag==name==old[0] and key==old[1] and [n,identity]==old[4:6] and count==old[8] and
              digest==old[10]==sha(answer) and len(raw)==48*count and image!=old[7] and
              link[:3]==[name,old[3],4704+n] and link[4:]==[image,digest],
              "same original scalar and linked result "+name)
        check(phone["exports"]["rela-link-"+key]==[65536,image] and
              phone["exports"]["rela-run-"+key]==phone["exports"]["vector-"+key]==[count*8,digest],
              "actual phone output "+key)
        instruction=events["link-"+key]
        check(instruction[1]=="r-linker" and instruction[4]==8+65536+5712+old[2] and
              instruction[6:]==[65536,image,0,False] and
              index["r-linker","link-"+key]==[instruction[4],instruction[5],0,65536,image] and
              events["run-"+key][1:]==["r."+key,5124,text,len(raw),sha(raw),len(answer),digest,0,True],
              "same linked image and actual vectors "+key)
        total+=count
    for name in ("r-writer","r-linker"):
        n,src,size,digest,_,_=plan["programs"][name]
        check(index["host",name]==index["x86-m3",name] and
              index["x86-cross",name]==[n,src,0,size,digest] and
              events["build-"+name][4:]==[n,src,size,digest,0,False],"reproduced generator "+name)
    controls=plan["controls"]
    check(set(controls)=={"kind","symbol","overlap","misaligned","opcode","external-addend","external-name"}
          and len({x[2] for x in controls.values()})==7,"independent damaged inputs")
    for name in controls:
        ev=events[name]
        check(ev[6:]==[0,sha(b""),75,False] and index["r-linker",name]==[ev[4],ev[5],2,0,sha(b"")],
              "admitted negative fixture refused by HIA "+name)
    return total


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
    check(phone["schema"]=="hepta.hia.relocation-android.v1" and
          linux["schema"]=="hepta.hia.relocation-linux.v1" and linux["clean"] is True and
          linux["observer"]==sha((HERE/"rela_linux.py").read_bytes()) and linux["previous"]==native["observer"] and
          linux["caller"]==native["caller"] and phone["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("rela_author.py","rela_plan.py","rela_flow.py","run_cli.py","trace_rela.py")} and
          phone["sources"]["links"]=={k:base["sources"]["local"][k] for k in
          ("author_link.py","link_plan.py","link_flow.py")} and all(
              phone["sources"][k]==base["sources"][k] for k in base["sources"] if k!="local"),"stable sources")
    dev=phone["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and "incomplete" not in phone and
          dev["cleanup_confirmed"] is True and dev["pin_rechecked"] is True and dev["sources"]==base["device"]["sources"]
          and phone["commit"]==base["commit"] and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"]
          and trace["counts"]==dict(python=1,git=60,adb=phone["host_process_requests"]["adb"]) and
          trace["trace_driver_sha256"]==sha((HERE/"trace_rela.py").read_bytes())
          and phone["suite"]["controls"]==dict(badseed=91,badchild=92) and
          [g["generation"] for g in phone["generations"]]==[1,2,3] and
          all(g["before"]==g["after"] and g["product"]==CLI for g in phone["generations"]),
          "physical source boot and cleanup")
    check(plan["inventory"]==phone["plan"] and phone["plan"]["tasks"]==base["plan"]["tasks"] and
          all(linux[k]==native[k] for k in ("builds","links","exports","events","operations","queue","images","link")),
          "prior tool pipeline")
    for current,reference,keys in ((phone,base,("queue","pairs","link")),(linux,native,("pairs",))):
        for k in keys:
            check(current[k]["bytes"]==reference[k]["bytes"] and
                  [r[0] for r in current[k]["samples"]]==[r[0] for r in reference[k]["samples"]] and
                  all(0<t<20_000_000_000 for name,t in current[k]["samples"]),"producer observations")
    cases=scalar(plan,phone,linux,previous["phone/schedule.json"])
    size=sum(3+row[4]+2*row[2]+24+row[6]+(row[6] if row[9] else 0) for row in plan["observations"])
    check(cases==868 and [r[0] for r in phone["relocation"]["samples"]]==[r[0] for r in plan["observations"]]
          and all(0<t<20_000_000_000 for name,t in phone["relocation"]["samples"]) and
          size==phone["relocation"]["bytes"] and size+base["suite"]["stream_bytes"]==phone["suite"]["stream_bytes"]
          and [dev["stdout_bytes"],phone["suite"]["stream_bytes"]]==linux["streams"],"all observed bytes")
    return dict(cases=cases,linked_images=11,phone_scalar_calls=cases*2,linux_scalar_calls=cases,
                negative_controls=7,call26=99,streams=linux["streams"])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
