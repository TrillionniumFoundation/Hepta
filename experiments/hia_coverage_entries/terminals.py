"""Exercise bounded in-memory requests and continuations. Never dispatch an action."""
import json
from drive import BOOT,MIB,digest,need,q,word

W=524288


def terminal(d):
    # Mirrors the original TerminalCases envelopes, preserving the exact nested response span.
    keys=('tool','request_sha256','profile_sha256','catalog_sha256','worker_sha256','backend_sha256')
    bindings={name:str(i)*64 for i,name in enumerate(keys)}
    bindings.update(tool='hia_slot_status',native_helpers_sha256='bound')
    args=dict(request_key='observe-1',target_slot='target-1')
    expected=dict(bindings,arguments=args)
    report=dict(bindings,schema='hia-agent-worker-report-v1',complete=True)
    dump=lambda v:json.dumps(v).encode()
    def wire(outcome):
        head=b'{"expected":'+dump(expected)+b',"exit_code":0,"report":'
        return head+dump(report)[:-1]+b',"response":'+outcome+b'}}'
    options=dict(out=MIB,work=MIB)
    for present in (True,False):
        result=dict(catalog_sha256=bindings['catalog_sha256'],**args,present=present,
                    current=dict(generation='7' if present else '0',epoch='9' if present else '0'),
                    active_artifact=dict(id='artifact-1',sha256='a'*64,uri='hia://artifacts/artifact-1') if present else None,
                    context='context-1' if present else None,in_flight_leases=0,
                    snapshot_is_adoption_authority=False,native_observation=dict(
                        observation_scope='original_request',journal=None,slot_ledger=None,
                        is_formal_proof=False,execution_authority_granted=False))
        outcome=json.dumps(dict(status='completed',result=result),indent=2).encode()
        d.expect(str(present),wire(outcome),outcome,**options)
        d.facts(unchanged=digest(d.prior[0][:len(outcome)]))
    for key in ('catalog_sha256','request_key','target_slot'):
        altered=dump(dict(status='completed',result=dict(result,**{key:'mismatch'})))
        status,_,_=d(key,wire(altered),denied=True,**options)
        need(status>=0xfffffff0,(key,'unexpected acceptance',status))
        d.facts(wrong=key)


def step(d,label,phase,op,args=(),mask=0,*,initial=(),result=None,patch=(),denied=False):
    extra=tuple(initial)+tuple(patch)
    if result is not None:
        extra+=((8,q(result)),)
    return d.policy(label,b'',W,phase,op,args,mask=mask,patch=extra,resume=not initial,denied=denied)


def enter(d,label,module,phase,*,initial=(),result=None,patch=(),denied=False):
    overlay=tuple(initial)+tuple(patch)
    if result is not None:
        overlay+=((8,q(result)),)
    status,_,state=d(label,b'',work=W,patch=overlay,resume=not initial,denied=denied)
    need(status==6 and state[:24]==q(phase,0,module),(label,status,state[:24]))
    d.facts(target=module,phase=phase)
    return state


def output(d):
    receipt=b'{"complete":true}\n'
    init=((0,q(900)),(704,q(36000,len(receipt),0)),(36000,receipt))
    step(d,'write',901,1,(1,36000,len(receipt)),12,initial=init)
    enter(d,'interrupted',0,900,result=-4)
    step(d,'retry',901,1,(1,36000,len(receipt)),12)
    w=enter(d,'short',0,900,result=5)
    need(word(w,720)==5,'write progress')
    step(d,'rest',901,1,(1,36005,len(receipt)-5),12)
    w=step(d,'done',999,60,(0,),result=len(receipt)-5)
    need(word(w,720)==len(receipt),'write extent')


def process(d):
    data=b'opaque-image'
    initial=((0,q(100)),(1800,q(11,0,49152,0,1)),(4096,q(26,len(data))))
    step(d,'retry',100,17,(26,49152,len(data),0),12,initial=initial,result=-4)
    step(d,'short',100,17,(26,49155,len(data)-3,3),12,result=3,patch=((49152,data[:3]),))
    w=enter(d,'return',3,11,result=len(data)-3,patch=((49155,data[3:]),))
    need(word(w,1816)==49152+len(data) and w[49152:49152+len(data)]==data,'image transfer')


def provider(d):
    for i,identity in enumerate((None,'d'*64)):
        extra=((33024,q(35000,64)),(35000,identity.encode())) if identity else ()
        init=((0,q(12,0)),)+extra
        raw=json.dumps(dict(native_helpers_sha256=identity,schema='hepta.hia.agent.proof-native-selection.v1'),
                       separators=(',',':')).encode()
        n,out,w=d('body'+str(i),b'',work=W,patch=init)
        need(n==3 and word(out)==len(raw)+1 and word(w)==13 and
             w[131072:131073+len(raw)]==b'\1'+raw,('selection',n,word(out),len(raw),w[131072:131150]))
        d.facts(serialized=digest(raw))
        n,out,w=d('finalize'+str(i),b'',work=W,resume=True,patch=((8,q(0)),))
        need(n==3 and word(out)==1 and word(w)==14 and w[131072]==2,'finalization descriptor')
        d.facts(command=2)
        step(d,'wrong-length'+str(i),None,0,result=31,denied=True)


def bootstrap(d):
    # Enter after an in-memory configuration capture, before the close observation.
    init=((0,q(11)),(304,q(12)),(1112,q(768,0,20480)))
    w=step(d,'config-captured',12,3,(12,),initial=init)
    need(word(w,320)==768 and word(w,336)==20480,'capture metadata')
    step(d,'close-failure',None,0,result=-9,denied=True)


def setup(d):
    for size in (31,1048576):
        status,out,w=d(str(size),b'',work=W,patch=((0,q(10,size)),))
        expected=q(2,112*MIB,size,96*MIB,8*MIB,128*MIB,23085120)
        need(status==5 and word(w)==11 and out[:56]==expected,('canonical',status,out[:56]))
        d.facts(length=size,role=2)
    step(d,'oversize',None,0,initial=((0,q(10,1048577)),),denied=True)


def audit_transport(d):
    init=((0,q(81)),(1856,q(11,14)),(1904,q(101)),(1992,q(3,70)))
    step(d,'await',82,61,(101,50264),12,initial=init)
    step(d,'interrupted',82,61,(101,50264),12,result=-4)
    w=enter(d,'observed',9,83,result=101)
    need(word(w,1904)==0,'finished process observation')
    step(d,'close-first',84,3,(11,))
    step(d,'close-last',84,3,(14,),result=0)
    w=enter(d,'return',3,70,result=0)
    need(w[1856:1872]==q(-1,-1),'handle close order')


def index(d):
    frame=65536+4096
    init=((0,q(0,0,17,1000,1)),(frame,q(16,44,0)),(262144+256,q(12,7)))
    step(d,'check-clock',900,228,(1,frame+2048),12,initial=init)
    w=enter(d,'expired',16,44,result=0,patch=((frame+2048,q(12,7)),),denied=True)
    need(word(w,96)==37 and w[48:56]==q(-1) and word(w,32)==0,'expired deadline')


def batch(d):
    for key,rc in (('ok',0),('fail',-9)):
        init=((0,q(1001,rc,18)),(240,q(1)))
        w=enter(d,key+'-unlock',18,1002,initial=init,denied=rc!=0)
        need(word(w,240)==0 and word(w,96)==(38 if rc else 0),'unlock result')
        step(d,key+'-time',1003,228,(1,22*MIB+8896),12)


def tests():
    names=dict(terminal_admission=terminal,job_bridge_bootstrap=output,job_bridge_process=process,
               job_bridge_provider=provider,service_bootstrap=bootstrap,service_setup=setup,
               service_audit_transport=audit_transport,request_audit_index=index,request_audit_batch=batch)
    return {BOOT+'mcp_'+k+'.hepta':fn for k,fn in names.items()}
