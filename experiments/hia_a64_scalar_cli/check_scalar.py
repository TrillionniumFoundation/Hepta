"""Offline proof of explicit u32le output, matching actual exits and byte-count compatibility."""
import json
from pathlib import Path
from struct import pack
import sys

HERE=Path(__file__).resolve().parent
RECOVERY=HERE.parent/"hia_a64_worker_recovery"
sys.path.insert(0,str(RECOVERY))
import check_recovery as prior
from check_delivery import CLI
from check_recovery import check,pin,sha

PINS={
    "phone/results.json":"1f286a731118e527c137f5ba3f55cbcea373ed7e8199e7abcf38ef5be17375a6",
    "phone/trace.json":"a6398bb303162713c9233d4ed7562d38b8292807c1e408ad5188b845b9e35b30",
    "phone/schedule.json":"260a58868460334626534707651582ce0f16d354196290a6d393e179cf864879",
    "linux/linux.json":"c9d028da69f0db5bc8cbb56fb1cbda90be6d73c9e51b61eda480d039b7e50021",
}
WORDS=(0,1,65535,1048576,1048577,2147483648,4294967294,4294967295)


def read(folder=HERE/"result"):
    records={}
    for name,digest in PINS.items():
        raw=(folder/name).read_bytes()
        check(sha(raw)==digest,"changed "+name)
        records[name]=json.loads(raw)
    return records


def outputs(plan,common,phone,native):
    expected=[row for row in common["rows"] if row[5] is not None]
    tests=plan["tests"]
    check(len(tests)==len(phone)==36 and len(expected)==22 and len(native)==31,"all output records")
    for index,(row,plain) in enumerate(zip(tests,phone,strict=True)):
        name,key,n,source,body,code,flag,status,option=row
        check(plain==[name,status,body],"plain and audited "+name)
        if index<31:
            linux=native[index]
            check(linux[:6]==[name,key,n,source,0,body] and 0<linux[6]<31_000_000_000 and
                  status==0 and option=="","native stdout and exit "+name)
        if index<22:
            label,frame,action,rc,sample,value=expected[index]
            check(name==label and key==action[1] and [n,source]==common["inputs"][sample] and
                  body==pack("<I",value).hex() and code==4 and flag==0,"same request and unsigned output "+name)
        elif index<30:
            raw=pack("<I",WORDS[index-22])
            check(key=="W" and n==4 and source==sha(raw) and body==raw.hex() and code==4 and flag==0,
                  "all unsigned bits")
    echo=(bytes(range(65))+b"\0\xff").hex()
    check([r[4:] for r in tests[30:]]==[
        [echo,67,0,0,""],[echo,0,0,0,"--cursor=67"],["",4294967294,1,75,"--cursor=66"],
        ["",4294967294,1,75,"--cursor=3"],["",None,None,69,"--scalar"],["",None,None,74,""]],
        "original byte lengths and negative controls")


def validate(data):
    old=prior.read()
    prior.validate(old)
    plan=data["phone/schedule.json"]
    a=data["phone/results.json"]
    b=data["linux/linux.json"]
    trace=data["phone/trace.json"]
    check(pin(plan)==a["schedule"]==b["schedule"]==PINS["phone/schedule.json"] and
          pin(a)==trace["results_sha256"]==b["android"] and plan["recovery"]==pin(old["phone/schedule.json"]),
          "linked trials")
    check(a["schema"]=="hepta.hia.scalar-cli-android.v1" and b["schema"]=="hepta.hia.scalar-cli-linux.v1"
          and b["clean"] is True and a["sources"]["local"]=={k:sha((HERE/k).read_bytes()) for k in
          ("scalar_adapter.py","scalar_flow.py","scalar_plan.py","run_cli.py","trace_scalar.py")} and
          a["sources"]["recovery"]=={k:sha((RECOVERY/k).read_bytes()) for k in
          ("recovery_flow.py","recovery_plan.py","slot.sh")} and b["observer"]==sha((HERE/"scalar_linux.py").read_bytes())
          and b["previous"]==sha((RECOVERY/"recovery_linux.py").read_bytes()),"unchanged observing programs")
    dev=a["device"]
    earlier=old["phone/results.json"]
    linux=old["linux/linux.json"]
    check(dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and
          dev["pin_rechecked"] is True and dev["cleanup_confirmed"] is True and "incomplete" not in a and
          dev["sources"]==earlier["device"]["sources"] and dev["stdout_bytes"]==2948143 and
          a["commit"]==earlier["commit"] and a["suite"]["controls"]==dict(badseed=91,badchild=92) and
          trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
          trace["counts"]==dict(python=1,git=60,adb=a["host_process_requests"]["adb"]) and
          trace["trace_driver_sha256"]==sha((HERE/"trace_scalar.py").read_bytes()),"physical source boot and cleanup")
    check([g["generation"] for g in a["generations"]]==[1,2,3] and
          all(g["product"]==CLI and g["before"]==g["after"] for g in a["generations"]) and
          a["plan"]==plan["inventory"] and a["plan"]["tasks"]==earlier["plan"]["tasks"] and
          a["control"]["events"]==earlier["control"]["events"] and a["exports"]==earlier["exports"]==b["delivered"]
          and a["recovery"]["bytes"]==earlier["recovery"]["bytes"] and
          [r[0] for r in a["recovery"]["samples"]]==[r[0] for r in earlier["recovery"]["samples"]] and
          all(b[k]==linux[k] for k in ("tasks","prior","journal","images","differences")) and
          all(b["recovery"][k]==linux["recovery"][k] for k in ("versions","builds","policy","bytes")) and
          [r[0] for r in b["recovery"]["samples"]]==[r[0] for r in linux["recovery"]["samples"]],
          "legacy queue and direct scalar results preserved")
    observed=a["scalar"]
    host=b["scalar"]
    outputs(plan,old["phone/schedule.json"],observed["plain"],host["executions"])
    builds=host["builds"]
    check(len(builds)==12 and all(0<r[6]<31_000_000_000 for r in builds),"independent compilations")
    for i,key in enumerate(("A","B","W","E")):
        original,n,digest,length,body,size,image=plan["programs"][key]
        first,second,cross=builds[3*i:3*i+3]
        check((original==digest)==(key=="E") and first[:4]==["host",key,n,digest] and
              first[5]==host["images"]["typed-"+key] and second[:6]==["x86-m3",*first[1:6]] and
              cross[:6]==["x86-cross",key,n,digest,size,image],"same target products "+key)
    samples=observed["samples"]
    check([r[0] for r in samples]==["build-"+key for key in ("A","B","W","E")]+
          [r[0] for r in plan["tests"] if r[7] not in (69,74)] and
          all(0<t<20_000_000_000 for name,t in samples),"complete native clocks")
    total=sum(2*272888+24+r[5] for r in plan["programs"].values())
    for name,key,n,identity,body,rc,flag,status,option in plan["tests"]:
        code=plan["programs"][key][3]
        total+=6+(0 if status==69 else code if status==74 else 2*code+24+len(body))
    check(total==observed["bytes"] and total+earlier["suite"]["stream_bytes"]==a["suite"]["stream_bytes"] and
          b["streams"]==[dev["stdout_bytes"],a["suite"]["stream_bytes"]],"full observed bytes")
    return dict(legacy_registers=22,plain_zero_exit_scalars=22,boundaries=8,
                linux_stdout_matches=31,phone_test_pairs=36,stream_bytes=b["streams"][1])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
