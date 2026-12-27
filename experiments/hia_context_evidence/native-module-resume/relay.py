"""Host primitives. The public experiment accepts only the two frozen source snapshots."""
import sys,subprocess,json
from struct import pack,unpack_from
from pathlib import Path
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
import context
from context import need,sha,HERE

SIZE=262400
ZERO=bytes(SIZE)
FIXED=bytes(32)
NO_REPLY=(0,0,0,b"",FIXED,FIXED)


def q(buf,pos):
    return unpack_from("<Q",buf,pos)[0]


def digest(buf):
    return sha256(buf).digest()


def ticket(raw,prev,anchor,job,reply):
    seq,pin=anchor
    ack,owner,kind,data,a,b=reply
    size=q(prev,64)
    need(size<=131072,"bounded requested temporary storage")
    return (pack("<QQ",seq,job)+digest(raw)+digest(prev)+pin+digest(prev[256:256+size])+
            digest(prev[131328:])+pack("<QQQ",ack,owner,kind)+digest(data)+a+b)


def vm(ctrl,raw,prev,t,data):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    need(ctrl.sha256==context.PIN,"only verified control")
    size=q(prev,64) or 131072
    need(size<=131072 and len(data)<65536,"scratch bound")
    inputs=(raw,raw+bytes(64),t,prev,data)
    output=bytes([0xA5])*SIZE
    sizes=(size,131072,4194304,4194304)
    roots=tuple(_Owner(-i-1,bytearray(v)) for i,v in enumerate((*inputs,output,*sizes)))
    args=[_View(owner,i>=len(inputs)) for i,owner in enumerate(roots)]
    engine=_Machine(ctrl,10_000_000,16<<20,None,256)
    result=engine.invoke(engine.functions["advance"],args)
    observation=engine.report("advance","returned",result,external_roots=roots)
    need(all(o.data==buf for o,buf in zip(roots,inputs)) and not engine.owners and not engine.chains
         and engine.loans_started==engine.loans_ended==0 and
         all(v.active and v.parent is roots[i] and v.mutable==(i>=len(inputs)) for i,v in enumerate(args)),
         "isolated borrowed roots")
    code,=result
    checkpoint=bytes(roots[5].data)
    if code not in (0,1,2,3):
        need(checkpoint==output,"no checkpoint on refusal")
        return code,None,b"",b"",observation["steps"]
    a,b=q(checkpoint,72),q(checkpoint,80)
    need(max(a,b)<=4194304 and q(checkpoint,96)==code,"service extents")
    return code,checkpoint,bytes(roots[-2].data[:a]),bytes(roots[-1].data[:b]),observation["steps"]


def digest_service(data):
    # Generic length-prefixed hashing. Preserves supplied job IDs and order;
    # knows nothing about JSON, functions, declarations or digest offsets.
    reply=bytearray()
    pos=0
    while pos<len(data):
        need(pos+16<=len(data),"job framing")
        size=q(data,pos+8)
        nextpos=pos+16+size
        need(nextpos<=len(data) and len(reply)<65536,"digest request extent")
        reply.extend(data[pos:pos+8])
        reply.extend(digest(data[pos+16:nextpos]))
        pos=nextpos
    return bytes(reply)


def approval_service(raw,a,b):
    from hepta.hia_program import verify_program
    import bridge
    approved=[verify_program(page) for page in (a,b)]
    need([v.canonical_bytes for v in approved]==[a,b] and all(v.structured_bytes is None for v in approved),
         "official approval readback")
    return (bridge.receipt(json.loads(raw),approved),*[bytes.fromhex(v.sha256) for v in approved])


def answer(code,checkpoint,a,b,raw):
    if code==1:
        return NO_REPLY
    if code==2:
        return q(checkpoint,8),q(checkpoint,24),2,digest_service(a),FIXED,FIXED
    need(code==3,"closed service inventory")
    return q(checkpoint,8),q(checkpoint,24),3,*approval_service(raw,a,b)


def start(archive,job):
    # Independent trusted state for the one serialized host session.
    return dict(prev=archive,anchor=(0,digest(archive)),job=job,reply=NO_REPLY)


def advance(ctrl,raw,session):
    t=ticket(raw,**session)
    return vm(ctrl,raw,session["prev"],t,session["reply"][3])


def install(session,code,out,a,b,raw):
    # Private single-owner journal. Not a production transaction service.
    old,previous=session["anchor"]
    need(digest(session["prev"])==previous and q(out,8)==old+1 and out[128:160]==previous
         and q(out,24)==session["job"] and out[160:192]==digest(raw),"install only successor")
    response=NO_REPLY if code==0 else answer(code,out,a,b,raw)
    return dict(prev=out,anchor=(old+1,digest(out)),job=session["job"],reply=response)


def separate(params,raw,session):
    # One real handover to a fresh interpreter. Only a frozen immutable source
    # and a reachable early continuation with no pending response are sent.
    need(session["reply"]==NO_REPLY,"plain handover")
    prev=session["prev"]
    payload=pack("<QQ",session["job"],session["anchor"][0])+session["anchor"][1]+prev+raw
    proc=subprocess.run([sys.executable,"-I","-B",str(HERE/"relay.py"),*params],
                        input=payload,stdout=subprocess.PIPE,check=True)
    need(len(proc.stdout)==16+SIZE,"one successor")
    return q(proc.stdout,0),proc.stdout[16:],b"",b"",q(proc.stdout,8)


def child():
    _,c,records=context.init()
    ctrl,_=context.build(records)
    buf=sys.stdin.buffer.read(SIZE+4194304+49)
    prev=buf[48:48+SIZE]
    raw=buf[48+SIZE:]
    need(sha(raw) in {r["source"] for r in records} and len(prev)==SIZE,"fixed source")
    session=dict(prev=prev,anchor=(q(buf,8),buf[16:48]),job=q(buf,0),reply=NO_REPLY)
    code,out,a,b,cost=advance(ctrl,raw,session)
    need(code==1 and not a and not b,"plain continuation")
    c.parent.checkout(c.h)
    sys.stdout.buffer.write(pack("<QQ",code,cost)+out)


if __name__=="__main__":
    child()
