"""Replay the frozen sessions on the *verified Core VM* with the new HIA entry."""
from pathlib import Path
import sys
import json
import lzma
from struct import pack,pack_into
sys.path.insert(0,str(Path(__file__).resolve().parent))
import pin
from pin import need,sha,PAGE,ENTRY,HEAP_LIMIT,VM_LIMIT,HERE

def material(e,kind):
    record=json.loads((pin.folder(e,"resume")/(kind+".json")).read_bytes())["records"][kind]
    if kind=="general":
        import offline
        raw=offline.load()[0]
    else:
        packed=pin.checked((HERE/"control.json.xz").read_bytes(),
                           "726ac71fa9c05c235b44dbb8e02ec43c19e481c80d612821c37a1cc2f4e7c02b","archive")
        raw=lzma.decompress(packed,memlimit=32<<20)
    return pin.checked(raw,record["source"],"pinned canonical source"),record

def request(raw,session):
    import relay
    reply=session["reply"][3]
    t=relay.ticket(raw,**session)
    need(len(t)==296 and len(session["prev"])==262400 and len(reply)<65536 and len(raw)+PAGE//2<=4*PAGE,"request")
    lead=pack("<QQ",len(raw),len(reply))+t+session["prev"]+reply
    return lead.ljust(PAGE//2,b"\0")+raw.ljust(4*PAGE-PAGE//2,b"\0")

def unpack(code,output):
    from relay import q,SIZE
    need(code in (0,1,2,3) and len(output)==4*PAGE and q(output,96)==code,"publication")
    cut=SIZE+q(output,72)
    end=cut+q(output,80)
    need(end<=4*PAGE,"bounded payloads")
    return output[:SIZE],output[SIZE:cut],output[cut:end],end

def transact(ctrl,data,*,short=-1,fail=None,full=False):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    need(ctrl.sha256==pin.CORE and len(data)==4*PAGE,"fixed VM")
    initial=data+bytes([0xa5])*(4*PAGE)
    extents=[PAGE-int(i==short) for i in range(8)]
    roots=tuple(_Owner(-1-i,bytearray(initial[i*PAGE:i*PAGE+n])) for i,n in enumerate(extents))
    args=[_View(r,i>=4) for i,r in enumerate(roots)]
    vm=_Machine(ctrl,VM_LIMIT,HEAP_LIMIT,fail,256)
    result=vm.invoke(vm.functions[ENTRY],args)
    trace=vm.report(ENTRY,"returned",result,external_roots=roots)
    need(all(v.active and v.parent is roots[i] and v.mutable==(i>=4) and len(roots[i].data)==n
             and (i>=4 or roots[i].data==initial[i*PAGE:i*PAGE+n])
             for i,(v,n) in enumerate(zip(args,extents,strict=True))) and
         not vm.owners and not vm.chains and vm.live_bytes==0 and vm.loans_started==vm.loans_ended,
         "input and loan/owner accounting")
    code,=result
    output=b"".join(bytes(r.data) for r in roots[4:])
    if code in (0,1,2,3):
        checkpoint,a,b,end=unpack(code,output)
        need(len(output)==4*PAGE,"complete frame")
    else:
        checkpoint,a,b,end=None,b"",b"",0
    need(output[end:]==b"\xa5"*(len(output)-end),"write set")
    if full:
        need(short==-1 and fail is None,"full VM record")
        return pack("<Q",code)+output
    return code,checkpoint,a,b,dict(ticks=trace["steps"],heap=vm.peak_bytes,allocs=vm.allocation_attempts,loans=vm.loans_started)

def controls(ctrl,frame):
    tests={}
    def test(name,code,source=frame,**kw):
        c,state,a,b,report=transact(ctrl,source,**kw)
        need(c==code and state is None and not (a or b),"control "+name+" "+str(c))
        tests[name]=[c,report["allocs"]]
    for i in range(8):
        test("short_"+str(i),100,short=i)
    def changed(at,value):
        updated=bytearray(frame)
        pack_into("<Q",updated,at,value)
        return bytes(updated)
    for name,pos,value,code in (("source",0,0,101),("reply",8,65536,101),("workspace",376,131073,101),
                                 ("sequence",16,77,41),("owner",24,0,41),("source_ticket",32,0,43),
                                 ("checkpoint_pin",96,0,42)):
        test(name,code,changed(pos,value))
    for i in range(1,11):
        test("allocation_"+str(i),102,changed(8,1),fail=i)
    return tests

def replay(e,ctrl,kind,verbose):
    import relay
    from relay import q
    raw,record=material(e,kind)
    sess=relay.start(relay.ZERO,record["job"])
    rows=[]
    services=[]
    rejected=controls(ctrl,request(raw,sess))
    for i,expected in enumerate(record["ledger"],1):
        data=request(raw,sess)
        code,state,a,b,trace=transact(ctrl,data)
        need(code==expected[2] and state is not None and sha(state)==expected[7],"state "+str(i)+" status "+str(code))
        need([i,q(state,16),code]==expected[:3] and [q(state,k) for k in (40,48,56)]==expected[4:7],"counters")
        if i==3:
            frozen=lzma.decompress((pin.folder(e,"resume")/(kind+".checkpoint.xz")).read_bytes(),memlimit=32<<20)
            need(state==frozen,"byte-identical checkpoint")
            state=frozen
        sess=relay.install(sess,code,state,a,b,raw)
        if code in (2,3):
            response=sess["reply"][3]
            services.append(dict(code=code,ordinal=i,payloads=[sha(v) for v in (a,b)],
                                 sizes=[len(a),len(b)],reply=sha(response),reply_size=len(response)))
        else:
            need(not a and not b,"no extra service")
        rows.append([i,code,trace["ticks"],trace["heap"],trace["allocs"],trace["loans"],
                     sha(data),sha(state),sha(state+a+b)])
        if verbose:
            print(kind,*rows[-1][:6],file=sys.stderr,flush=True)
    need(code==0 and sha(state)==record["terminal"] and services==record["service"],"terminal and all service bytes")
    return dict(provenance=pin.PINS["resume"],source=sha(raw),core=ctrl.sha256,job=record["job"],services=services,
                steps=sum(row[2] for row in rows),step_delta=sum(row[2] for row in rows)-record["steps"],
                peak_ticks=max(row[2] for row in rows),peak_heap=max(row[3] for row in rows),terminal=sha(state),
                columns=["ordinal","result","ticks","heap","allocs","loans","request","state","written_prefix"],
                ledger=rows,refusals=rejected,objects_loaded=False,objects_executed=False)

def main():
    p=pin.parser()
    p.add_argument("kind",choices=["general","control"])
    p.add_argument("--verbose",action="store_true")
    args=p.parse_args()
    e,base,ctrl,text=pin.setup(args)
    report=replay(e,ctrl,args.kind,args.verbose)
    pin.verify()
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=="__main__":
    main()
