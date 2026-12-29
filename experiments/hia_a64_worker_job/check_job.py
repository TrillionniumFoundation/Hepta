"""Offline consistency and state-transition checks. No host tools or devices are needed."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

HERE=Path(__file__).resolve().parent
PINS={
    "seed/results.json":"521499bc6932c27a1ccf2e09535972dc34ace5588cfaa87860b2836e124185bd",
    "seed/trace.json":"000450302d322855e6a7c80c9ed6c3040a5d6ada920faf00f69ad3a09b2056e4",
    "seed/cross.json":"81495974514e6f5b59b279a4b1683b701a3cabe898cdd1d98459652db2817fbb",
    "phone/results.json":"e97a8c5eea20c882be83eefa0c0b04105d2eadf6ff2d52e548f1ee655487fc8a",
    "phone/trace.json":"f1f8253ee605877034819ef83f41a58601cf6779da4aa1b027ff126968dda49d",
    "phone/schedule.json":"46ed19357dea3309e70b61caa2663768da9bb0a2a635e0c238e6a98a74f30c4e",
    "linux/linux.json":"a6566b765e19956f8d9e3b383cd5eaadb81f1ead46a8bc362b39e7e158cd0ead",
    "apple.json":"2e491cf8c3568a098a75fa7acf10c452779ac287076256e40c62006a70a112c1",
}
M3="763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
CROSS="b661331ed7a02d0f725d6b2b44f3e08c82cbd86112234a862ca0b6299bc8ceb6"
CLI="eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f"
PROGRAMS=("config","admit","partition","terminal")
LABELS=["alpha","beta","stopped","invalid"]


def sha(raw):
    return sha256(raw).hexdigest()


def pin(d):
    return sha((json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode())


def check(condition,reason):
    if not condition:
        raise ValueError(reason)


def read(root=HERE/"result"):
    files={}
    for name,digest in PINS.items():
        raw=(root/name).read_bytes()
        check(sha(raw)==digest,"stale evidence "+name)
        files[name]=json.loads(raw)
    return files


def timeline(schedule,rows,journal,reject):
    lines=iter(journal)
    calls={r[0]:r for r in rows}
    check(len(calls)==len(rows)==60,"unique calls")
    seen=[]
    next_row=4
    states=Counter()
    for name,op,key,begin,end,code in schedule["operations"]:
        check(begin==next_row and end>begin and key in LABELS,"process order")
        next_row=end
        stages=rows[begin-4:end-4]
        check(stages[0][1]=="config" and stages[0][0]==name+"-profile","configuration first")
        if code!=42:
            check(stages[1][1]=="admit" and stages[1][0]==name+"-request","HIA request second")
        if len(stages)>=3 and stages[2][1]=="partition":
            check(op in ("submit","interrupt") and key not in seen and stages[2][0]==key+"-dispatch",
                  "one dispatch per claim")
            seen.append(key)
        if not code:
            row=stages[-1]
            receipt=next(lines)
            data=json.loads(receipt)
            state={"alpha":5,"beta":5,"stopped":1,"invalid":4}[key]
            states[state]+=1
            check(row[0:4]==[name+"-status","terminal",len(receipt),sha(receipt.encode())] and
                  row[5:9]==[0,16,16,sha(b"HIAJTV01"+pack("<Q",state))],"receipt input and terminal state")
            check(data["request_sha256"]==stages[1][8]==calls[key+"-request"][8],"bound canonical request")
            if state==1:
                check(data["exit_code"] is None and data["effect_outcome"]=="unknown" and
                      data["output_complete"] is False and data["output_durable"] is False and
                      op=="read" and "output_sha256" not in data,"unpublished result")
            else:
                payload=calls[key+"-dispatch"]
                check(data["exit_code"]==payload[5]==(reject if state==4 else 0) and
                      [data["output_bytes"],data["output_sha256"]]==payload[7:9] and
                      data["output_complete"] is True and "output_durable" not in data,"actual output and status")
        check(next(lines)==f"{name} {code}","observed process status "+name)
    check(next_row==64 and next(lines,None) is None and seen==LABELS and
          states==Counter({5:5,4:2,1:2}),"all nine terminal readings and four dispatches")
    check([calls[key+"-dispatch"][7] for key in LABELS]==[3224,1649,849,0],"real source partitions")


def validate(d):
    apple=d["apple.json"]
    check(apple["clean"] is True and apple["paired"]>=1 and apple["connected"]==apple["ddi_available"]==
          apple["connected_and_paired_with_ddi"]==0 and apple["first_launch_status"]==69,"physical Apple gate")
    a=d["phone/results.json"]
    b=d["linux/linux.json"]
    s=d["phone/schedule.json"]
    seed=d["seed/results.json"]
    cross=d["seed/cross.json"]
    check(pin(s)==PINS["phone/schedule.json"]==a["schedule"]==b["schedule"] and
          b["android"]==pin(a) and pin(seed)==b["prior"]==cross["trial"],"interlinked trials")
    check(a["schema"]=="hepta.hia.worker-job-android.v1" and b["schema"]=="hepta.hia.worker-job-linux.v1" and
          b["clean"] is True and cross["clean"] is True and not a["exports"],"completed comparison")
    check(a["sources"]["local"]=={name:sha((HERE/name).read_bytes()) for name in
          ("job_flow.py","job_plan.py","job_runner.sh","run_cli.py","trace_job.py")} and
          b["observer"]==sha((HERE/"job_linux.py").read_bytes()),"observer identities")
    for group,doc in (("seed",seed),("phone",a)):
        device=doc["device"]
        trace=d[group+"/trace.json"]
        check(device["pin_rechecked"] is True and device["cleanup_confirmed"] is True and
              "failure" not in device and "incomplete" not in doc and device["abi"]=="arm64-v8a" and
              device["api"]==36 and device["stdout_bytes"]==2948143 and len(device["sources"])==4,
              "bound physical device and cleanup")
        check(doc["commit"]=="c462f377d6c8da77b61e2f1ede73a70ddd1b59a4" and
              trace["results_sha256"]==pin(doc) and trace["binaries"]["adb"]==doc["adb_sha256"] and
              trace["binaries"]["git"]==doc["git_sha256"] and trace["counts"]==
              dict(adb=doc["host_process_requests"]["adb"],git=60,python=1) and
              trace["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
              doc["suite"]["controls"]==dict(badseed=91,badchild=92),"traced cold session")
        check([r["generation"] for r in doc["generations"]]==[1,2,3] and
              all(r["product"]==CLI and r["before"]==r["after"] and 0<r["elapsed_ns"]<device["elapsed_ns"]
                  for r in doc["generations"]),"native product chain")
    check(cross["calls"]=={"host":4,"x86-m3":5,"x86-cross":79,"x86-partition":62,"edited":3} and
          len(cross["samples"])==153 and len(seed["samples"])==234 and
          b["images"]["host"]==b["images"]["x86-m3"]==M3 and b["images"]["x86-cross"]==CROSS and
          seed["exports"]["x86-m3"]==[628650,M3] and seed["exports"]["x86-cross"]==[285974,CROSS],
          "independently reproduced compilers")
    check(a["plan"]==s["inventory"] and a["plan"]["subjects"]==pin(s["programs"]) and
          a["plan"]["tasks"]==pin(s["tasks"]) and len(s["tasks"])==len(a["samples"])==64 and
          len(b["builds"])==14,"full schedules")
    for i,key in enumerate(PROGRAMS):
        size,source,core,n,text,total,image=s["programs"][key]
        check(s["tasks"][i]==[key,"stage3",size,source,0,0,total,total,image,1],"physical build")
        first,second,arm=b["builds"][2+3*i:5+3*i]
        check(first[:2]==["x86-m3",key] and first[5]==b["images"]["m"+str(i)] and
              second[:6]==["host",*first[1:6]] and arm[:6]==["x86-cross",key,size,source,total,image],
              "independent target bytes")
    check(len(s["operations"])==24 and s["executed"]==LABELS and
          [r[-1] for r in s["operations"]]==[42,45,45,45,46,46,46,0,47,0,0,47,0,49,47,0,0,47,0,0,50,52,52,0],
          "negative controls and restart order")
    for x,y in zip(s["tasks"][4:],b["tasks"],strict=True):
        check(x[:2]==y[:2] and x[4]==y[4]==0 and x[6:]==y[6:] and
              (not x[5] and not y[5] or x[5]==75 and y[5]==(3 if x[1]=="admit" else 2)) and
              (x[2:4]==y[2:4] or x[0] in ("invalid-status","invalid-reopen-status")),"cross-platform call")
        if x[5]:
            check(x[6]>1048576 and x[7:9]==[0,sha(b"")],"refusal publishes nothing")
    for rows,journal,ret in ((s["tasks"][4:],s["journal"],75),(b["tasks"],b["journal"],2)):
        timeline(s,rows,journal,ret)
    def suffix(lines):
        return ("\n".join(lines+LABELS)+"\n").encode()
    arm_bytes=sum(31+2*(272888 if r[1]=="stage3" else s["programs"][r[1]][3])+r[7] for r in s["tasks"])
    arm_bytes+=len(suffix(s["journal"]))
    check(sha(suffix(s["journal"]))==s["suffix"] and sha(suffix(b["journal"]))==b["suffix"] and
          a["suite"]["stream_bytes"]==arm_bytes and b["streams"]==[2948143,arm_bytes] and
          b["linux_stream"][0]==sum(7+r[7] for r in b["tasks"])+len(suffix(b["journal"])) and
          all(0<t<20_000_000_000 and flag in (0,1) for t,flag in a["samples"]),"whole streams")
    return dict(supervisor_processes=24,android_builds=4,linux_builds=14,calls_per_target=60,
                dispatches_per_target=4,terminal_reads_per_target=9,android_bytes=arm_bytes)


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
