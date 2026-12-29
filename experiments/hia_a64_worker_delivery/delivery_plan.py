"""Schedule two tools and independently model each command, response and journal record."""
from pathlib import Path
from struct import pack
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author_delivery as author
from author_delivery import (job,CONTROL,JOB,PART_IMAGE,SUM_IMAGE,CATALOG,COMPILE,PARTITION,
                             canonical,need,pin,cold)
from job_plan import CLI,flow,json_wire

MODES=("config","admit","terminal","controller")
OP={"delta":"B","alpha":"B","beta":"D","gamma":"D","stopped":"B","invalid":"B","refused":"D"}


def receipt(identity,exit_code,answer):
    if exit_code is None:
        doc=dict(cancelled=False,effect_outcome="unknown",exit_code=None,output_complete=False,
                 output_durable=False,timed_out=False)
    else:
        doc=dict(cancelled=False,exit_code=exit_code,output_complete=True,
                 output_bytes=answer[1],output_sha256=answer[2],timed_out=False)
    return json_wire(dict(doc,request_sha256=identity))


def message(key,tool,payload,profile,catalog=None,target="arm64-v8a",selector=None):
    params=dict(request_key=key,input_bytes=len(payload),input_sha256=pin(payload))
    if tool=="B":
        params["target"]=target
    else:
        params["parts"]=4
    d=dict(schema="hia-agent-worker-request-v1",arguments=params,catalog_sha256=catalog or pin(CATALOG),
           profile_sha256=profile,tool=selector or (COMPILE if tool=="B" else PARTITION))
    body=json_wire(d)
    return json_wire(dict(d,request_sha256=pin(body))),body


def adapter(local):
    pins={k:local[k] for k in MODES}
    pins.update(control=pins.pop("controller"),product=PART_IMAGE,partition=local["partition"],
                compiler="./x86-cross" if local["linux"] else "../source/stage3",
                builder=local["builder"],planner="./planner" if local["linux"] else "./alpha.artifact",
                audit="" if local["linux"] else "--audit")
    source=(HERE/"delivery.sh").read_text()
    for key,value in pins.items():
        source=source.replace("@"+key.upper()+"@",value)
    need("@" not in source,"template bindings")
    return source.encode()


def make(root,host=None):
    sys.path.insert(0,str(root))
    from plan import r
    import cli
    from cli_cases import Schedule
    linux=host is not None
    rejected=2 if linux else 75
    s=Schedule.__new__(Schedule)
    s.images={"stage3":cli.product(cli.source())}
    need(pin(s.images["stage3"][0])==cold.IMAGE,"phone compiler")
    s.rows=[]
    s.saved=set()
    s.role_pin=job.REQUEST
    for field in ("subjects","raw","expected","products","sources","docs","trials","objects"):
        setattr(s,field,{})
    corpus,_=r.resume.roster(root)
    partition=(CLI.parent/"hia_native_partition/partition.hepta").read_bytes()
    bytesum=(root/"examples/hia_bootstrap/bytesum.hepta").read_bytes()
    need(pin(partition)==job.PART and pin(bytesum)==author.SUM_SOURCE and
         pin(corpus["job_terminal_receipt"])==job.TERMINAL,"unchanged sources")
    s.build("config",job.programs(root)["native"])
    s.build("admit",author.gate(root))
    s.build("terminal",corpus["job_terminal_receipt"])
    config=canonical(dict(hia_worker=dict(host="local",artifact_roots=["/fixture"],worker_sha256=s.docs["admit"][-1],
              backend_sha256=PART_IMAGE,catalog_sha256=pin(CATALOG),native_helpers_sha256=s.docs["terminal"][-1]),
              hosts=dict(local=dict(native_jobs=dict(scope="private")))))
    models={k:r.wide.admit(s.subjects[k]) for k in ("config","admit","terminal")}

    def evaluate(mode,data):
        rc,output,ticks=r.resume.evaluate.evaluate(models[mode],data)
        need(rc is not None,"bounded call "+mode)
        return rc,output

    code,metadata=evaluate("config",config)
    need(code==len(metadata)==536 and metadata[:8]==b"HIAWCM01","runtime")
    s.build("controller",author.program(pin(metadata),pin(config)))
    files,outputs=flow.recipe(s)
    # There is no prebuilt partition executable in the four initial commands.
    s.images["partition"]=cli.product(partition)
    s.artifacts={"alpha":s.images["partition"][0],"delta":cli.product(bytesum)[0]}
    need([pin(v) for v in s.artifacts.values()]==[PART_IMAGE,SUM_IMAGE],"independent products")
    s.planner=partition
    pins=host or dict({k:s.docs[k][-1] for k in MODES},partition=PART_IMAGE,builder=cold.IMAGE,linux=False)
    if linux:
        files={}
        lines=["set -eu","umask 077","export LC_ALL=C"]
    else:
        lines=[files["driver"].decode()]
    files.update(profile=config,catalog=CATALOG,runner=adapter(pins))
    outputs.update(("reply","frame","audit","effects","operand","instruction","request","journal",
                    "executed","backup","backup2","alpha.artifact","delta.artifact"))
    lines.extend([": > journal",": > executed",": > effects",
                  "[ ! -e alpha.artifact ] && [ ! -e delta.artifact ] || exit 80"])
    tasks={row[0]:row for row in json.loads((CLI/"tasks.json").read_bytes())}
    inputs=dict(alpha=partition,beta=b"\x04"+corpus["worker_config_json"],gamma=b"\x04"+corpus["job_terminal_receipt"],
                delta=bytesum,stopped=bytesum,invalid=b"x",refused=b"\x04x")
    answers={}
    for key,image in s.artifacts.items():
        answers[key]=[len(image),len(image),pin(image)]
    answers["stopped"]=answers["delta"]
    for key,name in (("beta","worker_config_json"),("gamma","job_terminal_receipt")):
        row=tasks["plan-"+name]
        need(row[2:4]==[len(inputs[key]),pin(inputs[key])] and not row[5],"historical partition "+name)
        answers[key]=row[6:9]
    for key,src in (("invalid",cli.source()),("refused",partition)):
        rc,output,_=r.resume.evaluate.evaluate(r.wide.admit(src),inputs[key])
        need(rc==4294967295 and not output,"checked refusal "+key)
        answers[key]=[rc,0,pin(b"")]
    admitted={}
    for key,raw in inputs.items():
        wire,body=message(key,OP[key],raw,pin(config))
        need(evaluate("admit",wire)==(len(body),body),"canonical request "+key)
        admitted[key]=body
        files[key+".wire"]=wire
        files[key+".input"]=raw
        outputs.update(key+"."+tail for tail in ("claim","receipt","exit","out","unknown"))

    frames=[]
    journal=bytearray()
    executions=[]
    operations=[]
    def operation(name,op,key,stop=0,badwire=None,baddata=None,badconfig=None):
        tag=name+"-"
        def file(data,default):
            if data is None:
                return default
            path="test-"+name
            files[path]=data
            return path
        profile=file(badconfig,"profile")
        wire=file(badwire,key+".wire")
        payload=file(baddata,key+".input")
        start=len(s.rows)
        lines.extend(["result=0",f"sh runner {op} {key} {start} {profile} {wire} {payload} || result=$?",
                      f'if [ "$result" != {stop} ]; then [ "$result" = 0 ] || exit "$result"; exit {100+len(operations)}; fi',
                      f"printf '{name} %d\\n' \"$result\" >> journal"])
        reason=f"!{stop}".encode()
        def frame(kind,raw,out):
            frames.append((tag+kind,[kind.encode(),*raw],out))
        def record(mode,tool,raw,code,out):
            status=(3 if linux and tool=="admit" else rejected) if code>1048576 else 0
            s.add(tag+mode,tool,raw,out,rc=code,status=status)
            return status
        def steps():
            config_data=files[profile]
            rc,answer=evaluate("config",config_data) if badconfig else (len(metadata),metadata)
            status=record("config","config",config_data,rc,answer)
            frame("A",[f"{status:03d}{pin(config_data)}{pin(CATALOG)}".encode(),answer],reason if stop==42 else b"Q")
            if stop==42:
                return
            request=files[wire]
            rc,body=evaluate("admit",request) if badwire else (len(admitted[key]),admitted[key])
            status=record("admit","admit",request,rc,body)
            need(bool(status)==(stop==45),"request mode")
            raw=files[payload]
            role=OP[key].encode()
            identity=pin(body)
            claim=role+identity.encode()+pin(raw).encode()
            frame("Q",[f"{op[0]}{key[0]}{status:03d}".encode(),body,b"\0",raw],
                  reason if stop in (45,46) else (b"R" if op=="read" else b"C")+claim)
            if stop in (45,46):
                return
            output=answers[key]
            child=key+"-launch"
            exit_code=rejected if output[0]>1048576 else 0
            receipt_data=receipt(identity,None if key=="stopped" else exit_code,output)
            if op!="read":
                frame("C",[b"001" if stop==47 else b"000",claim,claim],reason if stop==47 else role)
                if stop==47:
                    return
                known=s.artifacts.get(key,s.artifacts["delta"] if key=="stopped" else b"")
                tool="stage3" if role==b"B" else "partition"
                s.add(child,tool,raw,known,rc=output[0],size=output[1],digest=output[2],status=exit_code)
                executions.append(OP[key]+" "+key)
                frame("D",[op[0].encode(),claim,f"{exit_code:03d}".encode(),child],
                      reason if stop else b"P"+receipt_data)
            elif key=="stopped":
                frame("R",[claim,claim,b"000000---"],b"U"+receipt_data)
            else:
                observed=claim+(b"x" if name=="bad-claim" else b"")
                data=receipt_data+(b"x" if name=="bad-receipt" else b"")
                content=[child,b"x"] if name=="bad-output" else [child]
                if name=="unapproved":
                    data=receipt(identity,0,[1,1,pin(b"x")])
                    files["other.receipt"]=data
                    content=[b"x"]
                if name=="crosswired":
                    data=receipt(identity,0,answers["delta"])
                    files["swapped.receipt"]=data
                    content=["delta-launch"]
                command=b"L" if not exit_code and role==b"B" else b"T"
                frame("R",[claim,observed,f"{len(data):06d}{exit_code:03d}".encode(),data,*content],
                      reason if stop else command+receipt_data)
            if not stop:
                rc,response=evaluate("terminal",receipt_data)
                state=1 if key=="stopped" else 4 if exit_code else 5
                need(rc==16 and response==b"HIAJTV01"+pack("<Q",state),"terminal "+name)
                record("terminal","terminal",receipt_data,rc,response)
                journal.extend(receipt_data+b"\n")
        steps()
        journal.extend(f"{name} {stop}\n".encode())
        operations.append([name,op,key,start,len(s.rows),stop])

    operation("malformed","submit","alpha",42,badconfig=b"{}")
    operation("identity","submit","alpha",45,badwire=json_wire(dict(json.loads(files["alpha.wire"]),request_sha256="0"*64)))
    for name,status,args in (("catalog",45,dict(catalog="0"*64)),("target",46,dict(target="other")),
                             ("wrong-tool",46,dict(selector=PARTITION)),("unsupported",46,dict(selector="unknown"))):
        operation(name,"submit","alpha",status,badwire=message("alpha","B",partition,pin(config),**args)[0])
    operation("payload","submit","alpha",46,baddata=bytesum)
    lines.append("[ ! -e alpha.claim ] && [ ! -s executed ] || exit 140")
    for key in OP:
        if key=="stopped":
            operation(key,"interrupt",key,49)
            lines.append("[ ! -e stopped.out ] && [ ! -e stopped.receipt ] || exit 141")
        else:
            operation(key,"submit",key)
        operation(key+"-duplicate","submit",key,47)
        if key=="alpha":
            for name,tail,status in (("bad-claim","claim",50),("bad-output","out",52),("bad-receipt","receipt",52)):
                path="alpha."+tail
                lines.extend(["cp "+path+" backup","printf 'x' >> "+path])
                operation(name,"read",key,status)
                lines.append("mv backup "+path)
            lines.extend(["mv alpha.out backup","mv alpha.receipt backup2",
                          "printf 'x' > alpha.out","cp other.receipt alpha.receipt"])
            operation("unapproved","read",key,57)
            lines.extend(["[ ! -e alpha.artifact ] || exit 142","cp delta.artifact alpha.out",
                          "cp swapped.receipt alpha.receipt"])
            operation("crosswired","read",key,57)
            lines.extend(["[ ! -e alpha.artifact ] || exit 145","mv backup alpha.out","mv backup2 alpha.receipt"])
        operation(key+"-read","read",key)
        if key in s.artifacts:
            lines.append(f'[ -f {key}.artifact ] || exit 143')
        else:
            lines.append(f'[ ! -e {key}.artifact ] || exit 144')
            outputs.add(key+".artifact")
    operation("recover","read","stopped")
    lines.append("cat journal executed alpha.artifact delta.artifact effects")
    files["driver"]=("\n".join(lines)+"\n").encode()
    need(all(b"\x7fELF" not in raw for raw in files.values()),"no native images transferred to Android")
    s.package=files,outputs
    s.frames=frames
    s.journal=bytes(journal)+("\n".join(executions)+"\n").encode()
    s.delivery=b"".join(s.artifacts.values())
    s.linux=linux
    meta=dict(schema="hepta.hia.worker-delivery-plan.v1",catalog=pin(CATALOG),profile=pin(config),metadata=pin(metadata),
              tasks=s.rows,programs=s.docs,operations=operations,executions=executions,journal=journal.decode().splitlines(),
              product={key:[len(value),pin(value)] for key,value in s.artifacts.items()},driver=pin(files["driver"]),
              effects=len(frames),inventory=flow.inventory(s,files),runner=pin(files["runner"]))
    return s,meta


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print("plan",pin(canonical(meta)),meta["driver"],len(s.rows),len(s.frames))
    print(meta["programs"])
