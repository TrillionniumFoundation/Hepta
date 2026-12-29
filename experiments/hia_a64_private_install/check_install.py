"""Replay observed slot inventories and match every installed invocation to its source."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
RELA=HERE.parent/"hia_a64_relocation_delivery"
sys.path[:0]=[str(HERE),str(RELA)]
import challenge
import check_rela as prior
from check_rela import check,pin,sha,CLI,vectors

PINS={
    "phone/results.json":"88eb63090f63d86ed44cd5dc37c316cab089fdc007be5fc9880c814fc4f9eccc",
    "phone/trace.json":"ee919c806230c8dcd62ce9c2fbbddfaac0da31657ea5eaac2f1a0d3a5fbf6056",
    "phone/schedule.json":"2ce0c299908cc071e50f9d3f1b1f99be5b78fa88aa8915a981ab54827fbf0a7f",
    "linux/linux.json":"e510909627457bbc276f5dafb2aee03ac7ded9d45d7d2829f11c12b37a9dc3d4",
}


def read(folder=HERE/"result"):
    records={}
    for name,digest in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==digest,"changed "+name)
        records[name]=json.loads(raw)
    return records


def catalog(plan):
    rela=prior.read()["phone/schedule.json"]
    link=prior.prior.read()["phone/schedule.json"]
    tools=prior.prior.prior.read()["phone/schedule.json"]
    compiler=link["observations"][0][2:4]
    common=[["compiler","../source/stage3",327680,CLI,*compiler]]
    for key in "abcd":
        tool=tools["tools"][tools["physical"][key][0]]
        common.append(["tool-"+key,key+".artifact",*tool[5:],*tool[3:5]])
    common.append(["writer","r-writer",*rela["programs"]["r-writer"][2:]])
    a=common+[["linker","linker",*link["observations"][1][6:8],*link["linker"][2:4]]]
    b=common+[["linker","r-linker",*rela["programs"]["r-linker"][2:]]]
    probes={}
    for v,slot,base in (("A",a,link),("B",b,rela)):
        for row in base["cases"]:
            key=row[1]
            text,image=row[6:8] if v=="A" else row[4:6]
            slot.append(["scalar-"+key,key+".linked" if v=="A" else "r."+key,65536,image,5124,text])
        runs=[["self","compiler",222267,"83052f5315fb1c6b15fb8394a67bce5f743b729db273d7f1139ec948b7611e6d",327680,CLI]]
        if v=="B":
            for key in "abcd":
                tool=tools["tools"][tools["physical"][key][0]]
                runs.append(["rebuild-"+key,"compiler",*tool[:2],*tool[5:]])
            runs.append(["emit","writer",65536,link["caller"],*rela["object"]])
        k=next(row for row in base["observations"] if row[0]=="link-k")
        runs.append(["link","linker",*k[4:8]])
        for row in link["cases"]:
            runs.append(["run-"+row[1],"scalar-"+row[1],row[8]*48,row[9],row[8]*8,row[10]])
        probes[v+"full"]=runs
        probes[v+"smoke"]=runs[-1:]
    slots=dict(A=a,B=b)
    check(slots==plan["slots"] and probes==plan["probes"],"all deployed paths, images, inputs and results")
    known={v:"".join(row[3] for row in rows).encode() for v,rows in slots.items()}
    check(plan["slot_hashes"]=={k:sha(i) for k,i in known.items()},"whole inventory hashes")
    return known,probes,tools


def observe(plan,phone,linux):
    known,probes,tools=catalog(plan)
    local=linux["installation"]
    check(local["scenario"]==plan["files"]["i-scenario"] and
          local["matrix"]==challenge.evidence(*known.values()) and
          local["challenge"]==sha((HERE/"challenge.py").read_bytes()),"native challenge evidence")
    allowed={src:out.decode() for name,src,rc,out in challenge.matrix(*known.values()) if name=="markers"}
    missing="-"*64
    absent=(missing*18).encode()
    slots=plan["slots"]
    current={v:{row[0]:missing for row in slot} for v,slot in slots.items()}
    files={row[1]:row[3] for slot in slots.values() for row in slot}
    files["tiny.cases"]=sha(list(vectors())[0][1][:47])
    files.update(missing=missing,mode=missing)
    changes=list(plan["writes"])
    stream=bytearray()
    state="--"
    samples=["build-i-policy"]
    size=2*272888+24+plan["policy"][2]
    observations=[]
    installed={}
    command_counts=Counter()
    for i,row in enumerate(plan["actions"]):
        while changes and changes[0][0]==i:
            _,path,origin,digest=changes.pop(0)
            v,key=path.split(".")
            check(v in current and key in current[v] and origin in files and files[origin]==digest,"observed write")
            files[path]=current[v][key]=digest
        tag,head,identity,x,y,action,mode,rc,after=row
        if tag=="too-long-marker":
            state="?-"
        check(len(head)==3 and state==head[1:],"fresh marker read")
        a,b=(("".join(slot.values())).encode() for slot in current.values())
        raw=head.encode()+a+b
        normalized=head.encode()+(a if a==known["A"] else absent)+(b if b==known["B"] else absent)
        check((identity,x,y)==(sha(raw),sha(a),sha(b)) and
              action==allowed[normalized],"inventory and HIA transition "+tag)
        expected=48 if action=="!" else {"before":49,"after":50}.get(mode,0)
        check(rc==expected,"supervisor result")
        samples.append(tag)
        size+=len(raw)+2*plan["policy"][4]+24+len(action)+3
        stream.extend(raw+action.encode())
        command_counts[action]+=1
        if action=="PB":
            state="AB"
        if action.startswith("W"):
            if mode=="after":
                state="BB"
            elif mode!="before":
                state=action[1]+"-"
        if action=="UU":
            state="--"
            for inv in current.values():
                inv.update(dict.fromkeys(inv,missing))
        if action.startswith("X"):
            v=action[1]
            key=v+mode
            check(key in probes,"valid launch")
            stream.extend(key.encode())
            size+=len(key)
            for label,app,n,source,m,output in probes[key]:
                if label=="emit":
                    size+=phone["pairs"]["bytes"]
                    samples.extend(tag+"-"+r[0] for r in tools["requests"])
                samples.append(tag+"-"+label)
                size+=n+2*next(r[4] for r in slots[v] if r[0]==app)+24+2*m
                if mode=="full" and (label=="self" or label.startswith("run-")):
                    installed["slot-"+tag+"-"+label]=[m,output]
                    observations.append([tag,"self" if label=="self" else label[-1],output])
        stream.extend(f"{rc:03d}".encode())
        check(after==state,"state after process exit")
    check(not changes and all(set(v.values())=={missing} for v in current.values()) and
          command_counts["!"]==18 and state=="--" and
          local["scenarios"]==len(plan["actions"])==45 and
          local["observed"]==dict(samples=[],bytes=len(stream),digest=sha(stream)),"complete native stream")
    metrics=phone["installation"]
    check([tag for tag,t in metrics["samples"]]==samples and
          all(0<t<20_000_000_000 for tag,t in metrics["samples"]) and
          metrics["bytes"]==size,"installed byte counts and invocation order")
    check(local["probes"]==observations and len(observations)==36 and
          {k:v for k,v in phone["exports"].items() if k.startswith("slot-")}==installed,
          "all physical installed results versus Linux")
    return dict(commands=len(plan["actions"]),refusals=command_counts["!"],audits=len(samples),installed_bytes=size,
                Linux_decisions=sum(local["matrix"]["counts"].values()),installed_cases=868*3,versions=2,files_per_slot=18)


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
    check(phone["schema"]=="hepta.hia.private-install-android.v1" and
          linux["schema"]=="hepta.hia.private-install-linux.v1" and linux["clean"] is True and
          linux["observer"]==sha((HERE/"install_linux.py").read_bytes()) and linux["previous"]==native["observer"] and
          linux["caller"]==native["caller"] and phone["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("install_author.py","install_actions.py","install_plan.py","install_flow.py","activate.sh",
           "run_cli.py","trace_install.py")} and
          phone["sources"]["relocation"]=={k:base["sources"]["local"][k] for k in
          ("rela_author.py","rela_plan.py","rela_flow.py")} and all(
              phone["sources"][k]==base["sources"][k] for k in base["sources"] if k!="local"),"stable sources")
    dev=phone["device"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and "incomplete" not in phone and
          dev["cleanup_confirmed"] is True and dev["pin_rechecked"] is True and dev["sources"]==base["device"]["sources"]
          and phone["commit"]==base["commit"] and trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"]
          and trace["counts"]==dict(python=1,git=60,adb=phone["host_process_requests"]["adb"]) and
          trace["trace_driver_sha256"]==sha((HERE/"trace_install.py").read_bytes())
          and phone["suite"]["controls"]==dict(badseed=91,badchild=92) and
          [g["generation"] for g in phone["generations"]]==[1,2,3] and
          all(g["before"]==g["after"] and g["product"]==CLI for g in phone["generations"]),
          "physical source boot and cleanup")
    check(plan["inventory"]==phone["plan"] and phone["plan"]["tasks"]==base["plan"]["tasks"] and
          all(linux[k]==native[k] for k in ("builds","links","exports","events","operations","queue","images","link","relocation")),
          "prior tool pipeline")
    for current,reference,keys in ((phone,base,("queue","pairs","link","relocation")),(linux,native,("pairs",))):
        for k in keys:
            check(current[k]["bytes"]==reference[k]["bytes"] and
                  [r[0] for r in current[k]["samples"]]==[r[0] for r in reference[k]["samples"]] and
                  all(0<t<20_000_000_000 for name,t in current[k]["samples"]),"producer observations")
    info=observe(plan,phone,linux)
    check([dev["stdout_bytes"],phone["suite"]["stream_bytes"]]==linux["streams"] and
          info["installed_bytes"]+base["suite"]["stream_bytes"]==phone["suite"]["stream_bytes"] and
          len(phone["exports"])==96 and all(phone["exports"][k]==v for k,v in base["exports"].items()),
          "all precursor products and observations")
    return dict(info,streams=linux["streams"])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
