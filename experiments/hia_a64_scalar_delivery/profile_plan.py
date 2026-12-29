"""Small private queue for implicit byte counts and explicit unsigned scalar entries."""
from pathlib import Path
from struct import pack
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import author_profile as policy
from author_profile import previous,need,pin,cold,canonical,job,message,receipt
from scalar_plan import flow

PRIOR="260a58868460334626534707651582ce0f16d354196290a6d393e179cf864879"
CASES={"a":("A",None),"b":("A","u32le"),"c":("B",None),"d":("B","u32le")}


def inputs(root):
    s,legacy=previous.make(root)
    need(pin(canonical(legacy))==PRIOR,"same direct entries")
    import cli
    from plan import r
    jobs={}
    for label,(key,mode) in CASES.items():
        src=s.stage.src[key]
        prepared=s.typed.sources[key] if mode else src
        output=(s.typed.images if mode else s.stage.products)[key][0]
        jobs[label]=(src,prepared,output)
    catalog=canonical(dict(schema="hepta.hia.private-test-catalog.v3",tools=[dict(
        name=policy.author.COMPILE,program_sha256=cold.IMAGE,target="arm64-v8a",allowed=[
            dict(request_key=k,arguments={} if not CASES[k][1] else dict(result="u32le"),
                 input_sha256=pin(src),prepared_sha256=pin(prepared),output_sha256=pin(out))
            for k,(src,prepared,out) in jobs.items()])]))
    admit=policy.gate(root,catalog)
    admission=cli.product(admit)
    config=canonical(dict(hia_worker=dict(host="local",artifact_roots=["/fixture"],
        worker_sha256=pin(admission[0]),backend_sha256=cold.IMAGE,catalog_sha256=pin(catalog),
        native_helpers_sha256=s.docs["terminal"][-1]),hosts=dict(local=dict(native_jobs=dict(scope="private")))))
    model=r.wide.admit(s.subjects["config"])
    rc,metadata,ticks=r.resume.evaluate.evaluate(model,config)
    need(rc==len(metadata)==536 and metadata[:8]==b"HIAWCM01","private configuration")
    rows={}
    files={"q-config":config,"q-catalog":catalog}
    for label,(src,prepared,out) in jobs.items():
        fields={} if not CASES[label][1] else dict(result="u32le")
        wire,body=message(label,src,config,catalog,**fields)
        files[label+".wire"]=wire
        rows[label]=(body,src,prepared,out)
    control=policy.program(rows,metadata,config,catalog)
    images={"q-gate":admission,"q-control":cli.product(control)}
    sources={"q-gate":admit,"q-control":control}
    files.update({k+".hepta":v for k,v in sources.items()})
    return s,SimpleNamespace(files=files,rows=rows,images=images,sources=sources,
                             config=config,metadata=metadata,catalog=catalog)


def adapter(pins):
    source=(HERE/"queue.sh").read_text()
    for k,v in pins.items():
        source=source.replace("@"+k.upper()+"@",v)
    need("@" not in source,"bound queue adapter")
    return source.encode()


def queue(s,q,host=None):
    files=dict(q.files)
    files.update({"delta.input":s.stage.src["A"],"candidate.hepta":s.stage.src["B"]})
    outputs={"q-audit","q-decision","q-operand","q-publish","q-frame","q-reply","q-request",
             "q-stored","q-record","q-content","profile.stream"}
    steps=[]
    operations=[]
    pins=host or dict(config=pin(s.images["config"][0]),terminal=pin(s.images["terminal"][0]),
                      gate=pin(q.images["q-gate"][0]),control=pin(q.images["q-control"][0]),
                      audit="--audit",builder=cold.IMAGE,compiler="../source/stage3")
    files["q-worker"]=adapter(pins)
    lines=["set -eu","umask 077","export LC_ALL=C",": > profile.stream"]
    def run(tag,key,raw,body):
        steps.append((tag,key,raw,body))
    def exact(body):
        run("","",b"",body)
    if host is None:
        for name,src in q.sources.items():
            image=q.images[name][0]
            outputs.add(name)
            lines.extend([f"../source/stage3 --audit < {name}.hepta > {name} 2> q-audit",
                          f"chmod 500 {name}",f"printf '000' >> profile.stream",
                          f"cat {name}.hepta q-audit {name} >> profile.stream"])
            run("compile-"+name,"stage3",src,image)
    claims={}
    records={}
    for label,(body,src,prepared,image) in q.rows.items():
        claims[label]=(label+pin(body)+pin(src)).encode()
        records[label]=receipt(pin(body),0,[len(image),len(image),pin(image)])
        outputs.update(label+"."+tail for tail in ("claim","receipt","exit","out","build","artifact"))
    def action(name,command,status):
        lines.extend(["status=0",f"sh q-worker {command} || status=$?",
                      f'[ "$status" = {status} ] || exit 196',"printf '%03d' \"$status\" >> profile.stream"])
        exact(f"{status:03d}".encode())
        operations.append([name,command,status])

    def test(name,op,label,status=0,wire=None,source=None,claim=None,record=None,image=None):
        orig,raw,prepared,out=q.rows[label]
        selected=CASES[label][0]
        payload=source or ("delta.input" if selected=="A" else "candidate.hepta")
        path=label+".wire"
        admitted=orig
        if wire is not None:
            path="q-"+name+".wire"
            files[path],admitted=wire
        def invoke(tool,exc,request,reply):
            run(name+"-"+exc,tool,request,reply)
        reject=f"!{status:02d}".encode()
        def control(frame,reply):
            invoke("q-control",chr(frame[0]),frame,reply)
        def sequence():
            invoke("config","config",q.config,q.metadata)
            control(("A000"+pin(q.config)+pin(q.catalog)).encode()+q.metadata,b"Q")
            invoke("q-gate","admit",files[path],admitted)
            lock=claims[label]
            data=files[payload]
            control(("Q"+op[0]+label+"000").encode()+admitted+b"\0"+data,
                    reject if status==46 else (b"C" if op=="submit" else b"R")+lock)
            if status==46:
                return
            if op=="submit":
                control((b"C001" if status else b"C000")+lock+lock+data,
                        reject if status else b"B"+prepared)
                if status:
                    return
                invoke("stage3","build",prepared,out)
                control(b"D"+lock+b"000"+out,b"P"+records[label])
            else:
                stored=record or records[label]
                control(b"R"+lock+(claim or lock)+f"{len(stored):06d}000".encode()+stored+(image or out),
                        reject if status else b"L"+records[label])
                if status:
                    return
            invoke("terminal","terminal",records[label],b"HIAJTV01"+pack("<Q",5))
            if op=="read":
                exact(out)
        sequence()
        action(name,f"{op} {label} {path} {payload}",status)
    a=q.rows["a"][1]
    for name,label,args in (("unknown-order","b",dict(result="u32be")),
                            ("missing-result","b",{}),("added-result","a",dict(result="u32le")),
                            ("wrong-target","b",dict(result="u32le",target="other"))):
        test(name,"submit",label,46,wire=message(label,a,q.config,q.catalog,**args))
    test("wrong-source","submit","b",46,source="candidate.hepta")
    test("wrong-job","submit","d",46,wire=(files["b.wire"],q.rows["b"][0]))
    lines.append("[ ! -e a.claim ] && [ ! -e b.claim ] && [ ! -e d.claim ] || exit 197")
    for label in CASES:
        test("submit-"+label,"submit",label)
        test("duplicate-"+label,"submit",label,47)
    def probe(name,tag,files_to_cat,data,status):
        lines.extend([f"printf '{tag}' > q-frame","cat "+files_to_cat+" >> q-frame"])
        run(name,"q-control",tag.encode()+data,f"!{status}".encode())
        action(name,"probe",status)
    probe("post-claim-source","C000","b.claim b.claim candidate.hepta",
          claims["b"]*2+q.rows["c"][1],58)
    lines.append("printf '000' > q-stored")
    for name,label,other in (("implicit-as-u32le","b","a"),("u32le-as-implicit","a","b"),
                             ("wrong-version","b","d")):
        wrong=q.rows[other][3]
        probe("publish-"+name,"D",label+".claim q-stored "+other+".out",
              claims[label]+b"000"+wrong,57)
        record=receipt(pin(q.rows[label][0]),0,[len(wrong),len(wrong),pin(wrong)])
        files["q-"+name+".receipt"]=record
        lines.extend([f"mv {label}.out q-content",f"mv {label}.receipt q-record",
                      f"cp {other}.out {label}.out",f"cp q-{name}.receipt {label}.receipt"])
        test("recover-"+name,"read",label,57,record=record,image=wrong)
        lines.extend([f"[ ! -e {label}.artifact ] || exit 198",f"mv q-content {label}.out",
                      f"mv q-record {label}.receipt"])
    for tail,attr,code in (("claim","claim",50),("receipt","record",52)):
        lines.extend([f"mv b.{tail} q-record",f"cp d.{tail} b.{tail}"])
        test("stale-"+tail,"read","b",code,**{attr:claims["d"] if tail=="claim" else records["d"]})
        lines.extend(["[ ! -e b.artifact ] || exit 199",f"mv q-record b.{tail}"])
    for label in CASES:
        test("deliver-"+label,"read",label)
    lines.extend(["[ -f a.artifact ] && [ -f b.artifact ] && [ -f c.artifact ] && [ -f d.artifact ] || exit 200",
                  "sh q-worker verify > q-operand","cat q-operand >> profile.stream"])
    good=[pin(v[3]) for v in q.rows.values()]
    frame=("V"+"".join(good)).encode()
    selected=(good[0]+good[2]).encode()
    run("paired","q-control",frame,selected)
    exact(selected)
    if host is None:
        lines.append("cat b.build b.artifact d.build d.artifact >> u32.stream")
    files["q-driver"]=("\n".join(lines)+"\n").encode()
    return files,outputs,steps,operations


def selection(s,q):
    good=[pin(v[3]) for v in q.rows.values()]
    steps=[]
    for name,frame,action,code,sample,value in s.stage.rows:
        identities=good.copy()
        if frame[-64:]==pin(b"x"):
            identities[3]=pin(b"x")
        steps.append(("pair-"+name,"q-control",("V"+"".join(identities)).encode(),frame[3:].encode()))
    return steps


def events(steps):
    return [[name,tool,len(raw),pin(raw),len(out),pin(out)] for name,tool,raw,out in steps if name]


def make(root):
    s,q=inputs(root)
    files,outputs=s.package
    extra,more,q.steps,operations=queue(s,q)
    q.steps+=selection(s,q)
    for name,value in extra.items():
        need(name not in files or files[name]==value,"local input "+name)
        files[name]=value
    outputs.update(more)
    for key in "AB":
        del files["entry-"+key+".hepta"]
        outputs.remove("entry-"+key)
    driver=files["driver"]
    a=driver.index(b"check entry-A.hepta ")
    b=driver.index(b"check entry-W.hepta ")
    command=f"check ../source/stage3 {cold.IMAGE} 201\nsh q-driver\ncheck ../source/stage3 {cold.IMAGE} 202\n"
    driver=driver[:a]+command.encode()+driver[b:]
    driver=driver.replace(b"mv candidate candidate.good\nprintf x > candidate\n",
                          b"mv d.artifact candidate.good\nprintf x > d.artifact\n")
    driver=driver.replace(b"mv candidate.good candidate\n",b"mv candidate.good d.artifact\n")
    slot=files["slot.sh"]
    before=b'printf \x27%s%s\x27 "$(digest delta.artifact)" "$(digest candidate)" >> slot.input'
    need(slot.count(before)==1 and driver.count(b"printf x > d.artifact")==1,"paired slot and fault")
    slot=slot.replace(before,b"sh q-worker verify >> slot.input")
    slot=slot.replace(b"executable=delta.artifact;",b"executable=a.artifact;")
    slot=slot.replace(b"executable=candidate;",b"executable=c.artifact;")
    for key,label in ((b"A",b"b"),(b"B",b"d")):
        driver=driver.replace(b"call_entry entry-"+key,b"call_entry "+label+b".artifact")
        slot=slot.replace(b"call_entry entry-"+key,b"call_entry "+label+b".artifact")
    files["slot.sh"]=slot
    files["driver"]=driver+b"cat profile.stream\n"
    need(all(raw not in files.values() for raw in (s.typed.sources["A"],s.typed.sources["B"])) and
         all(b"\x7fELF" not in raw for raw in files.values()),"no entry source or ELF transfer")
    s.q=q
    return s,dict(schema="hepta.hia.scalar-delivery-plan.v1",prior=PRIOR,catalog=pin(q.catalog),
                  config=pin(q.config),metadata=pin(q.metadata),inventory=flow.inventory(s,files),
                  programs={k:[len(src),pin(src),len(q.images[k][1]),pin(q.images[k][1]),
                            len(q.images[k][0]),pin(q.images[k][0])] for k,src in q.sources.items()},
                  deliveries={k:[*CASES[k],pin(body),pin(src),pin(prepared),len(image),pin(image)]
                              for k,(body,src,prepared,image) in q.rows.items()},
                  queue=pin(files["q-driver"]),adapter=pin(files["q-worker"]),slot=pin(slot),
                  events=events(q.steps),operations=operations)


if __name__=="__main__":
    s,plan=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(plan)),plan["inventory"]["driver"],len(plan["events"]),len(plan["operations"]))
    print(plan["deliveries"])
