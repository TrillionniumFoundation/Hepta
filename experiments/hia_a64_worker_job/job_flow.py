"""Run a fixed one-tool queue, including fresh-process readback and stop controls."""
import json
from pathlib import Path
from struct import pack
import sys
from types import FunctionType, SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from job_plan import (schedule, IMAGES, LABELS, REQUEST, TERMINAL, PART, CATALOG, ORIGINAL,
                      flow, cold, pin, need, canonical, envelope, json_wire)


def runner(images,config,metadata,linux):
    raw=(HERE/"job_runner.sh").read_text()
    replacements={**images,"profile":pin(config),"metadata":pin(metadata),"catalog":pin(CATALOG),
                  "audit":"" if linux else "--audit","reject":"2" if linux else "75"}
    for tag,value in replacements.items():
        raw=raw.replace("@"+tag.upper()+"@",value)
    need("@" not in raw,"rendered runner")
    return raw.encode()


def make(root,host_images=None):
    linux=host_images is not None
    rejected=2 if linux else 75
    s,config,metadata,entries,evaluate=schedule(root)
    images=host_images or {k:s.docs[k][-1] for k in IMAGES}
    need(set(images)==set(IMAGES),"exactly four programs")
    files,outputs=flow.recipe(s)
    lines=[files["driver"].decode()] if not linux else ["set -eu","umask 077","export LC_ALL=C"]
    # A Linux comparison starts its own prebuilt images in a private directory.
    if linux:
        files={}
    files.update(catalog=CATALOG,profile=config,runner=runner(images,config,metadata,linux))
    outputs.update(("reply","required","staged","journal","executed","backup"))
    for e in entries:
        label=e["label"]
        files[label+".wire"]=e["wire"]
        files[label+".input"]=e["input"]
        outputs.update(label+"."+suffix for suffix in ("claim","out","exit","receipt","unknown"))
    lines.extend([": > journal",": > executed"])
    journal=bytearray()
    operations=[]

    def call(tag,mode,raw,expected,rc=None,n=None,digest=None):
        if rc is None:
            rc=len(expected)
        status=(3 if linux and mode=="admit" else rejected) if rc>1048576 else 0
        s.add(tag,mode,raw,expected,rc=rc,size=n,digest=digest,status=status)

    def operation(name,e,op,stop,wire=None,payload=None,settings=None):
        i=len(s.rows)
        key=e["label"]
        def source(value,default):
            if value is None:
                return default
            path="bad-"+name
            files[path]=value
            return path
        profile=source(settings,"profile")
        message=source(wire,key+".wire")
        data=source(payload,key+".input")
        lines.extend(["result=0",f"sh runner {op} {key} {i} {profile} {message} {data} || result=$?",
                      f'if [ "$result" != {stop} ]; then [ "$result" = 0 ] || exit "$result"; exit {100+len(operations)}; fi',
                      f"printf '{name} %d\\n' \"$result\" >> journal"])
        tag=name+"-"
        raw=files[profile]
        rc,answer=evaluate("config",raw) if settings is not None else (len(metadata),metadata)
        call(tag+"profile","config",raw,answer,rc)
        if stop!=42:
            raw=files[message]
            rc,answer=evaluate("admit",raw) if wire is not None else (len(e["accepted"]),e["accepted"])
            call(tag+"request","admit",raw,answer,rc)
            need((rc>1048576)==(stop==45),"digest admission "+name)
        code=rejected if key=="invalid" else 0
        if op in ("submit","interrupt") and stop in (0,49):
            rc,n,digest=e["answer"]
            call(tag+"dispatch","partition",files[data],b"",rc,n,digest)
        if not stop:
            if key=="stopped":
                doc=dict(cancelled=False,effect_outcome="unknown",exit_code=None,output_complete=False,
                         output_durable=False,timed_out=False)
                state=1
            else:
                _,n,digest=e["answer"]
                doc=dict(cancelled=False,exit_code=code,output_complete=True,output_bytes=n,
                         output_sha256=digest,timed_out=False)
                state=4 if code else 5
            doc["request_sha256"]=pin(e["accepted"])
            raw=json_wire(doc)
            rc,output=evaluate("terminal",raw)
            need(rc==16 and output==b"HIAJTV01"+pack("<Q",state),"terminal classification "+name)
            call(tag+"status","terminal",raw,output)
            journal.extend(raw+b"\n")
        journal.extend((name+" "+str(stop)+"\n").encode())
        operations.append([name,op,key,i,len(s.rows),stop])

    first=entries[0]
    base=json.loads(first["wire"])
    operation("malformed",first,"submit",42,settings=b"{}")
    operation("identity",first,"submit",45,wire=json_wire(dict(base,request_sha256="0"*64)))
    operation("schema",first,"submit",45,wire=json_wire(dict(base,schema="other")))
    def new(**kwargs):
        return envelope(kwargs.pop("profile",pin(config)),"alpha",first["input"],**kwargs)[0]
    operation("stale",first,"submit",45,wire=new(catalog="0"*64))
    operation("profile",first,"submit",46,wire=new(profile="0"*64))
    operation("unsupported",first,"submit",46,wire=new(tool="unsupported"))
    operation("mismatch",first,"submit",46,payload=b"\x04x")
    lines.append('[ ! -e alpha.claim ] && [ ! -s executed ] || exit 140')
    for e in entries:
        key=e["label"]
        if key=="stopped":
            operation(key,e,"interrupt",49)
            lines.append('[ ! -e stopped.out ] && [ ! -e stopped.receipt ] || exit 141')
        else:
            operation(key,e,"submit",0)
        operation(key+"-repeat",e,"submit",47)
        operation(key+"-reopen",e,"read",0)
    operation("read-again",entries[2],"read",0)
    for field,reason in (("claim",50),("out",52),("receipt",52)):
        path="alpha."+field
        lines.extend(["cp "+path+" backup","printf 'x' >> "+path])
        operation("bad-"+field,first,"read",reason)
        lines.append("mv backup "+path)
    operation("restored",first,"read",0)
    executed="".join(label+"\n" for label in LABELS).encode()
    lines.extend(["cat journal executed"])
    files["driver"]=("\n".join(lines)+"\n").encode()
    need(all(b"\x7fELF" not in x for x in files.values()),"no native uploads")
    s.package=files,outputs
    s.suffix=bytes(journal)+executed
    meta=dict(schema="hepta.hia.worker-job-schedule.v1",worker=ORIGINAL,admit=REQUEST,terminal=TERMINAL,
              partition=PART,catalog=pin(CATALOG),profile=pin(config),runtime=pin(metadata),programs=s.docs,
              tasks=s.rows,operations=operations,journal=journal.decode().splitlines(),executed=executed.decode().splitlines(),
              inventory=flow.inventory(s,files),runner=pin(files["runner"]),suffix=pin(s.suffix))
    return s,meta


def verify(s,raw):
    need(raw.endswith(s.suffix),"complete journal, observed statuses and exactly four launches")
    f=flow.verify
    check=FunctionType(f.__code__,dict(f.__globals__,EXPORT=()))
    return check(s,raw[:-len(s.suffix)])


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=flow.report)


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print("schedule",pin(canonical(meta)),len(s.rows),len(meta["operations"]))
    print("driver",meta["inventory"]["driver"])
