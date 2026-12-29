"""Independent compilation jobs and receipt readback for the four original ARM64 encoder stages."""
from pathlib import Path
from struct import pack
import json
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author_tools as author
from author_tools import TOOLS,gate,message,receipt,need,pin,cold,canonical,job,CLI,flow


def prepare(root):
    sys.path.insert(0,str(root))
    from cli_cases import Schedule
    from plan import r
    import cli
    def fresh():
        s=Schedule.__new__(Schedule)
        for name in ("images","subjects","raw","expected","products","sources","docs","trials","objects"):
            setattr(s,name,{})
        s.rows=[]
        s.saved=set()
        s.role_pin=job.REQUEST
        return s
    s=fresh()
    s.images={"stage3":cli.product(cli.source())}
    need(pin(s.images["stage3"][0])==cold.IMAGE,"verified compiler")
    tools=s.tools=fresh()
    jobs={}
    known=json.loads((CLI/"subjects.json").read_bytes())
    for label,(tool,cap) in TOOLS.items():
        source=(root/"examples/hia_bootstrap"/(tool+".hepta")).read_bytes()
        tools.subjects[tool]=source
        image,code=tools.images[tool]=cli.product(source)
        tools.docs[tool]=known[tool]
        need([len(source),pin(source),known[tool][2],len(code),pin(code),len(image),pin(image)]==known[tool],
             "unchanged source and compiler "+tool)
        jobs[label]=source,image
    tools.scalar()
    old=json.loads((CLI/"tasks.json").read_bytes())
    need(tools.rows==[row for row in old if row[1] in tools.images] and len(tools.objects)==11,
         "unaltered packet, lowering, encoding and object cases")
    catalog=canonical(dict(schema="hepta.hia.private-test-catalog.v4",tools=[dict(
        name=author.prior.author.COMPILE,program_sha256=cold.IMAGE,target="arm64-v8a",allowed=[
            dict(request_key=label,program=tool,capacity=cap,input_sha256=pin(jobs[label][0]),
                 output_sha256=pin(jobs[label][1])) for label,(tool,cap) in TOOLS.items()])]))
    corpus,_=r.resume.roster(root)
    s.build("config",job.programs(root)["native"])
    s.build("q-gate",gate(root,catalog))
    s.build("terminal",corpus["job_terminal_receipt"])
    need(pin(s.subjects["terminal"])==job.TERMINAL,"original receipt classifier")
    config=canonical(dict(hia_worker=dict(host="local",artifact_roots=["/fixture"],worker_sha256=s.docs["q-gate"][-1],
           backend_sha256=cold.IMAGE,catalog_sha256=pin(catalog),native_helpers_sha256=s.docs["terminal"][-1]),
           hosts=dict(local=dict(native_jobs=dict(scope="private")))))
    rc,metadata,_=r.resume.evaluate.evaluate(r.wide.admit(s.subjects["config"]),config)
    need(rc==len(metadata)==536 and metadata[:8]==b"HIAWCM01","private configuration")
    rows={}
    files={"q-config":config,"q-catalog":catalog}
    for label,(tool,cap) in TOOLS.items():
        src,image=jobs[label]
        files[label+".hepta"]=src
        files[label+".wire"],body=message(label,src,config,catalog,program=tool,capacity=cap)
        rows[label]=(body,src,image)
    s.build("q-control",author.controller(rows,metadata,config,catalog))
    s.q=SimpleNamespace(rows=rows,files=files,metadata=metadata,config=config,catalog=catalog)
    return s


def queue(s,host=None):
    q=s.q
    pins=host or dict(config=pin(s.images["config"][0]),gate=pin(s.images["q-gate"][0]),
                      terminal=pin(s.images["terminal"][0]),control=pin(s.images["q-control"][0]),
                      compiler="../source/stage3",builder=cold.IMAGE,audit="--audit")
    files=dict(q.files)
    files["q-worker"]=author.adapter(pins)
    outputs={"q-audit","q-frame","q-request","q-operand","q-decision","q-reply","q-publish",
             "q-saved","q-receipt","profile.stream"}
    lines=["set -eu","umask 077","export LC_ALL=C",": > profile.stream"]
    steps=[]
    operations=[]
    def exact(raw):
        steps.append(("","",b"",raw))
    def operation(name,op,label,code=0,badwire=None,source=None,replacement=None,record=None):
        body,src,image=q.rows[label]
        wire=label+".wire"
        if badwire is not None:
            wire=name+".wire"
            files[wire],body=badwire
        path=(source or label)+".hepta"
        raw=files[path]
        claim=(label+pin(body)+pin(raw)).encode()
        command=f"{op} {label} {wire} {path}"
        lines.extend(["status=0","sh q-worker "+command+" || status=$?",
                      f'[ "$status" = {code} ] || exit {100+len(operations)}',"printf '%03d' \"$status\" >> profile.stream"])
        reject=f"!{code:02d}".encode()
        def invoke(tag,key,data,out):
            steps.append((name+"-"+tag,key,data,out))
        def control(data,out):
            invoke(chr(data[0]),"q-control",data,out)
        def sequence():
            invoke("config","config",q.config,q.metadata)
            control(("A000"+pin(q.config)+pin(q.catalog)).encode()+q.metadata,b"Q")
            invoke("admit","q-gate",files[wire],body)
            control(("Q"+op[0]+label+"000").encode()+body+b"\0"+raw,
                    reject if code==46 else (b"C" if op=="submit" else b"R")+claim)
            if code==46:
                return
            saved=receipt(pin(body),0,[len(image),len(image),pin(image)])
            if op=="submit":
                control((b"C001" if code else b"C000")+claim+claim+raw,reject if code else b"B"+src)
                if code:
                    return
                invoke("compile","stage3",src,image)
                control(b"D"+claim+b"000"+image,b"P"+saved)
            else:
                data=record or saved
                control(b"R"+claim+claim+f"{len(data):06d}000".encode()+data+(replacement or image),
                        reject if code else b"L"+saved)
                if code:
                    return
            invoke("terminal","terminal",saved,b"HIAJTV01"+pack("<Q",5))
            if op=="read":
                exact(image)
        sequence()
        exact(f"{code:03d}".encode())
        operations.append([name,op,label,code])
    for label,(tool,cap) in TOOLS.items():
        outputs.update(label+"."+tail for tail in ("claim","receipt","exit","out","build","artifact"))
        bad=message(label,q.rows[label][1],q.config,q.catalog,program=tool,capacity=cap+1)
        operation("capacity-"+label,"submit",label,46,badwire=bad)
    operation("source","submit","a",46,source="b")
    lines.append("[ ! -e a.claim ] && [ ! -e b.claim ] && [ ! -e c.claim ] && [ ! -e d.claim ] || exit 205")
    for label in TOOLS:
        operation("build-"+label,"submit",label)
        operation("duplicate-"+label,"submit",label,47)
    for label in TOOLS:
        operation("deliver-"+label,"read",label)
        lines.append(f"cmp {label}.artifact {label}.out || exit 206")
    # After publication, restoration uses only the recorded claim, receipt
    # and delivered bytes. Discard the separate staging copy first.
    lines.append("rm a.out b.out c.out d.out")
    labels=list(TOOLS)
    for i,label in enumerate(labels):
        other=labels[(i+1)%len(labels)]
        wrong=q.rows[other][2]
        fake=receipt(pin(q.rows[label][0]),0,[len(wrong),len(wrong),pin(wrong)])
        files[label+".mismatch"]=fake
        lines.extend([f"mv {label}.artifact q-saved",f"mv {label}.receipt q-receipt",
                      f"cp {other}.artifact {label}.artifact",f"cp {label}.mismatch {label}.receipt"])
        operation("replace-"+label,"restore",label,57,replacement=wrong,record=fake)
        lines.extend([f"mv q-saved {label}.artifact",f"mv q-receipt {label}.receipt"])
        operation("restart-"+label,"restore",label)
    lines.append("cat profile.stream")
    files["q-driver"]=("\n".join(lines)+"\n").encode()
    return files,outputs,steps,operations


def events(steps):
    return [[name,key,len(request),pin(request),len(out),pin(out)] for name,key,request,out in steps if name]


if __name__=="__main__":
    s=prepare(Path(sys.argv[1]).resolve())
    files,out,steps,ops=queue(s)
    print(s.docs["q-control"],len(s.tools.rows),len(s.tools.objects),len(events(steps)),len(ops))
