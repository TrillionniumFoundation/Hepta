"""Validate the complete retained two-tool queue and all artifact handoffs without host tools."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from struct import pack

HERE=Path(__file__).resolve().parent
PINS={
    "phone/results.json":"7cf735f48f75b40f5b04b45a4547e325585bf6ad4e18c4d81ecd1ff5b5885958",
    "phone/trace.json":"e5a2eef6c0345ccbb98b5f015e2d14065d594beac05106565523b28e45e5959f",
    "phone/schedule.json":"33b6d292d5b22ca1015e41bf44199ce50c1991c2386cd5f0278f31fb11500178",
    "linux/linux.json":"8d8d1a3dabc22b727e059b802bee1cf5c14f5800be4dcb24a67b191712b3ecaf",
}
M3="763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
CROSS="b661331ed7a02d0f725d6b2b44f3e08c82cbd86112234a862ca0b6299bc8ceb6"
CLI="eee46716f782ce94cf82179086a08351993fd23132c56c1a587801ed6d36ce2f"
PLANNER="9724ebb67c30cbc21bd5b34f647cfd654fdc2d4377fcc04edaea6d462328070f"
SEED="521499bc6932c27a1ccf2e09535972dc34ace5588cfaa87860b2836e124185bd"
PART=[131072,"b634f4455c4d6f8a66c80fbce8c304859eeceaa4e81abcb3745dd834006afd0f"]
SUM=[65536,"92884cc6d08948ff5443b04ac7b48198d50d5f72c88a9bb58939c2ccc9e392ad"]
PROGRAMS=("config","admit","terminal","controller")
EXECUTED=["B delta","B alpha","D beta","D gamma","B stopped","B invalid","D refused"]
DIFFER=["malformed-A","identity-Q","catalog-Q","invalid-D","invalid-read-R","refused-D","refused-read-R"]


def check(flag,reason):
    if not flag:
        raise ValueError(reason)


def sha(raw):
    return sha256(raw).hexdigest()


def pin(d):
    return sha((json.dumps(d,sort_keys=True,separators=(",",":"))+"\n").encode())


def read(root=HERE/"result"):
    data={}
    for k,digest in PINS.items():
        raw=(root/k).read_bytes()
        check(sha(raw)==digest,"changed "+k)
        data[k]=json.loads(raw)
    return data


def timeline(schedule,rows,events,journal,reject):
    byname={r[0]:r for r in rows}
    check(len(rows)==len(byname)==88 and len(events)==101 and len(journal)==48,"complete timeline")
    records=iter(journal)
    commands=iter(events)
    seen=[]
    delivered=[]
    counts=Counter()
    states=Counter()

    def event(name,action,answer=None):
        key,n,digest,decision,size,result=next(commands)
        check(key==name and decision==action and 0<n<=262144 and len(digest)==64,"command "+name)
        if answer is None:
            answer=action.encode()
        check(size==len(answer) and result==sha(answer),"exact command bytes "+name)
        counts[action]+=1

    last=4
    for name,op,key,begin,end,stop in schedule["operations"]:
        check(begin==last and end>begin,"consecutive operation "+name)
        last=end
        steps=rows[begin-4:end-4]
        check(steps[0][0:2]==[name+"-config","config"],"configuration "+name)
        reason="!"+str(stop)
        event(name+"-A",reason if stop==42 else "Q")
        if stop!=42:
            check(steps[1][0:2]==[name+"-admit","admit"],"admission "+name)
            if stop in (45,46):
                event(name+"-Q",reason)
            else:
                launch=byname[key+"-launch"]
                role="B" if launch[1]=="stage3" else "D"
                check(launch[1] in ("stage3","partition") and steps[1][8]==byname[key+"-admit"][8],
                      "same canonical request")
                action=("R" if op=="read" else "C")+role
                event(name+"-Q",action,(action+steps[1][8]+launch[3]).encode())
                if op!="read":
                    event(name+"-C",reason if stop==47 else role)
                    if stop!=47:
                        check(steps[2]==launch and (role!="D" or "alpha" in delivered),
                              "published executable before dispatch")
                        seen.append(role+" "+key)
                if stop!=47:
                    phase=name+("-R" if op=="read" else "-D")
                    if stop:
                        event(phase,reason)
                    else:
                        raw=next(records)
                        rec=json.loads(raw)
                        state=1 if key=="stopped" else 4 if key in ("invalid","refused") else 5
                        states[state]+=1
                        check(rec["request_sha256"]==steps[1][8] and rec["cancelled"] is False and
                              rec["timed_out"] is False,"receipt request")
                        if state==1:
                            check(rec["effect_outcome"]=="unknown" and rec["exit_code"] is None and
                                  rec["output_complete"] is False and "output_sha256" not in rec,"no publication")
                            result="U"
                        else:
                            check(rec["exit_code"]==launch[5]==(reject if state==4 else 0) and
                                  [rec["output_bytes"],rec["output_sha256"]]==launch[7:9] and
                                  rec["output_complete"] is True,"receipt output")
                            result="P" if op!="read" else "L" if state==5 and role=="B" else "T"
                        if result=="L":
                            delivered.append(key)
                        event(phase,result,(result+raw).encode())
                        check(steps[-1][:4]==[name+"-terminal","terminal",len(raw),sha(raw.encode())] and
                              steps[-1][5:9]==[0,16,16,sha(b"HIAJTV01"+pack("<Q",state))],"HIA terminal")
        check(next(records)==name+" "+str(stop),"supervisor exit "+name)

    check(last==92 and next(records,None) is None and next(commands,None) is None and
          seen==EXECUTED==schedule["executions"] and delivered==["delta","alpha"],"dispatch and delivery")
    check(states==Counter({1:2,4:4,5:8}) and [counts[k] for k in ("B","D","P","L","U","T","!47","!57")]==
          [4,3,6,2,2,4,7,2],"two tool routes and statuses")
    check(byname["alpha-launch"][7:9]==PART and byname["delta-launch"][7:9]==SUM and
          byname["stopped-launch"][7:9]==SUM and byname["beta-launch"][7]==3224 and
          byname["gamma-launch"][7]==1649,"exact artifacts and plans")


def validate(d):
    schedule=d["phone/schedule.json"]
    a=d["phone/results.json"]
    b=d["linux/linux.json"]
    t=d["phone/trace.json"]
    check(pin(schedule)==PINS["phone/schedule.json"]==a["schedule"]==b["schedule"] and
          pin(a)==b["android"]==t["results_sha256"] and b["prior"]==SEED,"linked physical and Linux records")
    check(a["schema"]=="hepta.hia.worker-delivery-android.v1" and
          b["schema"]=="hepta.hia.worker-delivery-linux.v1" and b["clean"] is True,"completed trials")
    check(a["sources"]["local"]=={name:sha((HERE/name).read_bytes()) for name in
          ("author_delivery.py","delivery_flow.py","delivery_plan.py","delivery.sh","run_cli.py","trace_delivery.py")} and
          b["observer"]==sha((HERE/"delivery_linux.py").read_bytes()) and
          t["trace_driver_sha256"]==sha((HERE/"trace_delivery.py").read_bytes()),"source identities")
    dev=a["device"]
    check(dev["cleanup_confirmed"] is True and dev["pin_rechecked"] is True and
          dev["api"]==36 and dev["abi"]=="arm64-v8a" and "failure" not in dev and "incomplete" not in a and
          len(dev["sources"])==4 and dev["stdout_bytes"]==2948143 and
          a["commit"]=="c462f377d6c8da77b61e2f1ede73a70ddd1b59a4","physical device")
    check(t["counts"]==dict(adb=a["host_process_requests"]["adb"],python=1,git=60) and
          t["transfer_order"]==["push","seed.sh","push","badseed","badchild","full"] and
          t["binaries"]["adb"]==a["adb_sha256"] and t["binaries"]["git"]==a["git_sha256"] and
          a["suite"]["controls"]==dict(badseed=91,badchild=92) and
          [g["generation"] for g in a["generations"]]==[1,2,3] and
          all(g["before"]==g["after"] and g["product"]==CLI and g["elapsed_ns"]>0 for g in a["generations"]),
          "source boot and audited transfers")
    check(a["plan"]==schedule["inventory"] and a["plan"]["tasks"]==pin(schedule["tasks"]) and
          a["plan"]["subjects"]==pin(schedule["programs"]) and len(schedule["operations"])==34 and
          len(schedule["tasks"])==len(a["samples"])==92 and schedule["effects"]==101,"fixed schedule")
    check(a["exports"]==b["delivered"]=={"partition-arm64":PART,"bytesum-arm64":SUM} and
          schedule["product"]=={"alpha":PART,"delta":SUM},"complete release set")
    images=b["images"]
    check(images["host"]==images["x86-m3"]==M3 and images["x86-cross"]==CROSS and
          images["planner"]==PLANNER and len(b["builds"])==18 and
          all(0<row[6]<31_000_000_000 for row in b["builds"]),"reviewed Linux compilers")
    for i,key in enumerate(PROGRAMS):
        size,source,core,n,body,total,image=schedule["programs"][key]
        first,second,cross=b["builds"][2+i*3:5+i*3]
        check(schedule["tasks"][i]==[key,"stage3",size,source,0,0,total,total,image,1] and
              first[:2]==["x86-m3",key] and first[5]==images["m"+str(i)] and second[:6]==["host",*first[1:6]] and
              cross[:6]==["x86-cross",key,size,source,total,image],"independent builds "+key)
    check(b["builds"][-4][5]==b["builds"][-3][5]==PLANNER and
          b["builds"][-2][4:6]==PART and b["builds"][-1][4:6]==SUM,"cross-produced artifacts")
    phone=schedule["tasks"][4:]
    for x,y in zip(phone,b["tasks"],strict=True):
        check(x[:2]==y[:2] and x[6:]==y[6:] and (not x[5] and not y[5] or x[5]==75 and
              y[5]==(3 if x[1]=="admit" else 2)),"same response "+x[0])
        if x[2:4]!=y[2:4]:
            check(x[0] in ("invalid-terminal","invalid-read-terminal","refused-terminal","refused-read-terminal"),
                  "platform exit in receipt")
        if x[5]:
            check(x[6]>1048576 and x[7:9]==[0,sha(b"")],"empty refusal")
    first=a["control"]
    other=b["control"]
    timeline(schedule,phone,first["events"],schedule["journal"],75)
    timeline(schedule,b["tasks"],other["events"],b["journal"],2)
    diff=[p[0] for p,q in zip(first["events"],other["events"],strict=True) if p!=q]
    check(diff==b["differences"]==DIFFER,"platform status conventions")
    check(len(first["samples"])==101 and other["samples"]==[] and
          all(0<t<20_000_000_000 and f in (0,1) for t,f in a["samples"]+first["samples"]),"all clocks")
    def length(rows,journal,control,android):
        lengths={"stage3":272888,"partition":60016,**{k:v[3] for k,v in schedule["programs"].items()}}
        def audit(name):
            return 24+2*lengths[name] if android else 0
        effects=sum(7+r[1]+audit("controller")+r[4] for r in control["events"])
        check(effects==control["bytes"],"effect stream")
        return (sum(7+audit(r[1])+r[7] for r in rows)+effects+PART[0]+SUM[0]+
                len(("\n".join(journal+EXECUTED)+"\n").encode()))
    check(length(schedule["tasks"],schedule["journal"],first,True)==a["suite"]["stream_bytes"] and
          length(b["tasks"],b["journal"],other,False)==b["linux_stream"][0] and
          b["streams"]==[dev["stdout_bytes"],a["suite"]["stream_bytes"]],"exact stream lengths")
    return dict(processes=34,android_observations=193,linux_builds=18,controller_calls=101,dispatches=7,
                delivered_bytes=196608,terminal_calls=14,android_stream=b["streams"][1])


if __name__=="__main__":
    print(json.dumps(validate(read()),sort_keys=True))
