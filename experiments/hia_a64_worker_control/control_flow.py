"""Apply the HIA supervisor to the previous physical queue's exact command sequence."""
from pathlib import Path
from struct import pack,unpack_from
from types import SimpleNamespace
import sys

HERE=Path(__file__).resolve().parent
JOB=HERE.parent/"hia_a64_worker_job"
sys.path[:0]=[str(HERE),str(JOB)]
from author_control import build
import job_flow as prior
from job_plan import CLI,IMAGES,CATALOG,need,pin,canonical,cold,flow

BASE="46ed19357dea3309e70b61caa2663768da9bb0a2a635e0c238e6a98a74f30c4e"
CONTROL="86728618dd06da610748e54385f08878189c2e891bf39256b70ccf6bb691a740"


def make(root,local=None):
    linux=local is not None
    s,base=prior.make(root,{k:local[k] for k in IMAGES} if linux else None)
    if not linux:
        need(pin(canonical(base))==BASE,"same phone job and negative controls")
    import cli
    from plan import r
    src=build(base["runtime"],base["profile"],base["catalog"])
    need(pin(src)==CONTROL,"reviewed controller assembly")
    model=r.wide.admit(src)
    code=r.n.encoding.reference(model)
    image=cli.standalone(code)
    files,outputs=s.package
    seen=local["controller"] if linux else pin(image)
    preamble=files["runner"].decode().split("make_receipt() {",1)[0]
    adapter=(HERE/"effects.sh").read_text().replace("@CONTROL@",seen).replace("@AUDIT@","" if linux else "--audit")
    files["runner"]=(preamble+adapter).encode()
    driver=files["driver"].decode()
    need(driver.count(": > journal")==1 and driver.endswith("cat journal executed\n"),"original framing")
    setup=": > effects\n"
    if not linux:
        files["control.hepta"]=src
        setup+=f"""check control.hepta {pin(src)} 76
check ../source/stage3 {cold.IMAGE} 77
../source/stage3 --audit < control.hepta > controller 2> audit
check controller {pin(image)} 78
chmod 500 controller
cat audit controller >> effects
"""
    files["driver"]=(driver.replace(": > journal",setup+": > journal")+"cat effects\n").encode()
    outputs.update(("controller","audit","effects","frame","instruction","operand","request"))
    need(all(b"\x7fELF" not in raw for raw in files.values()),"source-only inputs")
    s.control=SimpleNamespace(base=base,src=src,image=image,code=code,linux=linux)
    return s,dict(schema="hepta.hia.worker-control-schedule.v1",job=pin(canonical(base)),
                  inventory=flow.inventory(s,files),adapter=pin(files["runner"]),
                  controller=[len(src),pin(src),model.core,len(code),pin(code),len(image),pin(image)])


def frames(s,products):
    """Derive the complete wire and every HIA instruction from independent expectations."""
    base=s.control.base
    rows={r[0]:r for r in s.rows}
    records=[]
    def emit(name,raw,expected):
        records.append((name+"-"+chr(raw[0]),raw,expected))
    for name,op,label,first,last,stop in base["operations"]:
        tag=name+"-"
        reason=f"!{stop}".encode()
        profile=tag+"profile"
        observed=s.expected[profile]
        rc=rows[profile][5]
        profile_wire=f"A{rc:03d}{pin(s.raw[profile])}{pin(CATALOG)}".encode()+observed
        emit(name,profile_wire,reason if stop==42 else b"Q")
        if stop==42:
            continue
        key=tag+"request"
        if name=="mismatch":
            payload=b"\x04x"
        else:
            payload=s.raw[label+"-dispatch"]
        request=s.expected[key]
        admission=f"Q{op[0]}{label[0]}{rows[key][5]:03d}".encode()+request+b"\0"+payload
        identity=pin(request).encode()
        emit(name,admission,reason if stop in (45,46) else (b"R" if op=="read" else b"C")+identity)
        if stop in (45,46):
            continue
        launch=label+"-dispatch"
        child=products[launch] if launch in products else s.expected[launch]
        status=rows[launch][5]
        if op!="read":
            exclusive=b"C001" if stop==47 else b"C000"
            emit(name,exclusive+identity*2,reason if stop==47 else b"D")
            if stop==47:
                continue
            effects=b"D"+op[0].encode()+identity+f"{status:03d}".encode()+child
            emit(name,effects,reason if stop==49 else b"P"+s.raw[tag+"status"])
        elif label=="stopped":
            emit(name,b"R"+identity*2+b"000000---",b"U"+s.raw[tag+"status"])
        else:
            claim=identity+(b"x" if name=="bad-claim" else b"")
            data=s.raw[label+"-status"]+(b"x" if name=="bad-receipt" else b"")
            observed=child+(b"x" if name=="bad-out" else b"")
            message=b"R"+identity+claim+f"{len(data):06d}{status:03d}".encode()+data+observed
            emit(name,message,reason if stop else b"T"+data)
    need(len(records)==68,"complete command sequence")
    return records


def observe(s,raw):
    """Verify each observed command and result, including the code on both sides of the call."""
    linux=s.control.linux
    offset=0
    products={}
    if linux:
        for i,row in enumerate(s.rows[4:],4):
            name,key,n,digest,cap,status,rc,size,expected,plain=row
            need(raw[offset:offset+7]==f"{i:04d}{status:03d}".encode(),"Linux invocation "+name)
            offset+=7
            data=raw[offset:offset+size]
            need(len(data)==size and pin(data)==expected,"Linux response "+name)
            if s.expected[name] is None:
                products[name]=data
            offset+=size
        need(raw[offset:offset+len(s.suffix)]==s.suffix,"Linux journal")
        offset+=len(s.suffix)
        clocks=[]
    else:
        for row in s.rows:
            name,key,n,digest,cap,status,rc,size,expected,plain=row
            offset+=31+2*len(s.images[key][1])
            if s.expected[name] is None:
                products[name]=raw[offset:offset+size]
            offset+=size
        offset+=len(s.suffix)
        clocks,_=prior.verify(s,raw[:offset])
    need(len(products)==3,"three planner responses")
    start=offset
    events=[]
    samples=[]
    def output(name,code,value):
        nonlocal offset
        if not linux:
            need(raw[offset:offset+len(code)]==code,"before "+name)
            offset+=len(code)
            count,ns,flag=unpack_from("<3Q",raw,offset)
            need(count==len(value) and 0<ns<20000000000 and flag in (0,1),"return "+name)
            samples.append([ns,flag])
            offset+=24
            need(raw[offset:offset+len(code)]==code,"after "+name)
            offset+=len(code)
        need(raw[offset:offset+len(value)]==value,"controller output "+name)
        offset+=len(value)

    if not linux:
        output("controller",s.images["stage3"][1],s.control.image)
    for label,wire,expected in frames(s,products):
        prefix=f"{len(wire):07d}".encode()+wire
        need(raw[offset:offset+len(prefix)]==prefix,"controller input "+label)
        offset+=len(prefix)
        output(label,s.control.code,expected)
        command=expected.decode() if expected[:1]==b"!" else chr(expected[0])
        events.append([label,len(wire),pin(wire),command,len(expected),pin(expected)])
    need(offset==len(raw),"no unobserved bytes")
    s.control.observation=dict(events=events,samples=samples,bytes=offset-start,digest=pin(raw[start:]))
    return clocks,products


def rebuild(s,doc,products):
    data=flow.rebuild(s,doc["samples"],products)+s.suffix
    effects=bytearray()
    samples=iter(doc["control"]["samples"])
    def add(code,output):
        effects.extend(code+pack("<3Q",len(output),*next(samples))+code+output)
    add(s.images["stage3"][1],s.control.image)
    for name,wire,answer in frames(s,products):
        effects.extend(f"{len(wire):07d}".encode()+wire)
        add(s.control.code,answer)
    need(next(samples,None) is None,"entire audit")
    return data+effects


def verify(s,raw):
    clocks,_=observe(s,raw)
    return clocks,{}


def report(s,files,clocks,exports):
    return dict(flow.report(s,files,clocks,exports),control=s.control.observation)


def hooks():
    return SimpleNamespace(recipe=lambda s:s.package,verify=verify,report=report)


if __name__=="__main__":
    s,meta=make(Path(sys.argv[1]).resolve())
    print(pin(canonical(meta)),meta)
