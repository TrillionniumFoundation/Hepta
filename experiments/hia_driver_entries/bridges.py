"""State-only policies. The first argument is empty. All events are in memory."""
import struct
from drive import BOOT,MIB,need,q,word

W=131072
PATH=b'/fixture'
ACK=b'{"id":1,"jsonrpc":"2.0","result":{}}\n'


def request(d,label,phase,op,args=(),mask=0,*,result=None,patch=(),**opts):
    if result is not None:
        patch=((8,q(result)),)+patch
        opts['resume']=True
    return d.policy(label,b'',W,phase,op,args,mask=mask,patch=patch,**opts)


def handoff(d,label,module,phase,*,result=None,patch=(),**opts):
    if result is not None:
        patch=((8,q(result)),)+patch
        opts['resume']=True
    status,_,state=d(label,b'',work=W,patch=patch,**opts)
    need(status==6 and state[:24]==q(phase,0,module),(label,status,state[:24]))
    d.facts(target_module=module,target_phase=phase)
    return state


def regular(fd_mode=0o100600,uid=1000):
    return q(1)+struct.pack('<II',fd_mode,uid)


def territory(d):
    setup=((24,q(1000)),(50000,PATH))
    if 'fence' in d.path:
        handoff(d,'unconfigured',2,60)
        branch=[(0,6,1,0)]
        slot=32880
    else:
        slot=32848
        branch=[(0,2,1,1),(1,2,100,0)]
    for acquire,mod,stage,create in branch:
        state=handoff(d,f'walk-{acquire}',7,0,patch=setup+((slot,q(50000,len(PATH))),(264,q(acquire))))
        need(state[1000:1040]==q(mod,stage,0,50000,len(PATH)) and word(state,1064)==create,'walk descriptor')
    if 'fence' in d.path:
        # Pass this exact HIA frame to the path walker after the VM comparison.
        files.fence=state


def files(d):
    common=((24,q(1000)),(50000,PATH),(1000,q(6,1,0,50000,len(PATH))))
    opts=dict(patch=common) if 'service' in d.path else dict(initial=files.fence)
    state=request(d,'open-root',1,257,(-100,12288,720896),12,**opts)
    need(state[12288:12290]==b'/\0','root component')
    state=request(d,'open-component',2,257,(23,12288,720896),12,result=23)
    need(state[12288:12296]==b'fixture\0','path component')
    request(d,'release-prior',3,3,(23,),result=24)
    state=request(d,'probe',4,5,(24,9216),12,result=0)
    patch=((9240,struct.pack('<II',0o40700,1000)),)
    settled=handoff(d,'private-owner',6,1,result=0,patch=patch)
    need(word(settled,1040)==24,'owner fd')
    request(d,'owner-mismatch',None,None,initial=state,patch=((8,q(0)),(9240,struct.pack('<II',0o40700,2000))),denied=True)


def root_state(d):
    request(d,'root',1,257,(-100,12288,589824),12,patch=((32976,q(50000,len(PATH))),(50000,PATH)))
    state=request(d,'segment',2,257,(23,12288,589824),12,result=23)
    need(state[12288:12296]==b'fixture\0','state root')
    request(d,'missing',3,258,(23,12288,448),12,result=-2)
    request(d,'already-created',4,257,(23,12288,589824),12,result=-17)
    request(d,'release-parent',5,3,(23,),result=24)
    request(d,'stat',10,5,(24,9216),12,result=0)
    request(d,'wrong-type',None,None,result=0,patch=((9232,regular()),),denied=True)


def audit(d):
    st=request(d,'audit',1,257,(23,16384,589824),12,patch=((1200,q(23)),))
    need(st[16384:16390]==b'audit\0','audit path')
    request(d,'missing',2,258,(23,16384,448),12,result=-2)
    request(d,'sync',3,74,(23,),result=0)
    request(d,'retry',1,257,(23,16384,589824),12,result=0)
    st=request(d,'open-log',4,257,(24,16448,658497,384),12,result=24)
    need(st[16448:16461]==b'events.jsonl\0','events path')
    request(d,'stat',5,5,(25,9216),12,result=25)
    request(d,'invalid-mode',None,None,result=0,patch=((9232,regular(0o40700)),),denied=True)


def replay(d):
    handoff(d,'no-cache',2,83)
    st=request(d,'seals',1,72,(27,1034),patch=((24,q(1000)),(272,q(27)),(1304,q(43))))
    request(d,'stat',2,5,(27,9216),12,result=7)
    request(d,'cache-dir',3,5,(43,15360),12,result=0,patch=((9232,q(0)+regular()[8:]),(9264,q(8*MIB))))
    request(d,'incomplete-seals',None,None,initial=st,patch=((8,q(3)),),denied=True)


def transaction(d):
    host,key=b'fixture',b'job-1'
    patch=((24,q(1000)),(264,q(1)),(1200,q(23)),(1216,q(45)),(32912,q(50000,len(host))),(50000,host),
           (33328,q(50100,len(key))),(50100,key))
    state=request(d,'open',1,257,(23,60000,657474,384),12,patch=patch)
    need(state[60000:].startswith(b'.hia-start-fixture.job-1\0'),'lane name')
    request(d,'probe',2,5,(24,60256),12,result=24)
    state=request(d,'confirm',3,262,(23,60000,60256,256),60,result=0,patch=((60272,regular()),))
    request(d,'lock',6,72,(45,6,60544),48,result=0)
    request(d,'stamp-change',None,None,initial=state,patch=((8,q(0)),(60264,q(2)),),denied=True)


def pages(d):
    for begin,total in [(4,6),(2,12)]:
        count=min(4,total-begin)
        st=request(d,f'page-{total}',1,319,(31300,3),3,patch=((2040,q(total,begin)),(2088,q(begin))))
        need(st[2704:2720]==q(begin,count) and word(st,2048)==begin+count and word(st,2064)==1,'page size')
        for i in range(count):
            label=f'failed-fd-{total}-{i}'
            if i+1==count:
                st=handoff(d,label,10,10,result=-24,denied=True)
            else:
                st=request(d,label,1,319,(31300,3),3,result=-24,denied=True)
            need(st[36016+i*64:36032+i*64]==q(1,65<<8),'slot failure')


def task_poll(d):
    if 'result' in d.path:
        task_poll.pending=handoff(d,'await-status',9,90,patch=((2360,q(2)),))
        for mark,cause in [(1,4),(3,13)]:
            st=handoff(d,f'missing-proof-{mark}',5,700,patch=((1904,q(mark)),),denied=True)
            need(st[2200:2216]==q(cause,5),'terminal proof missing')
    else:
        st=handoff(d,'nonterminal',3,200,initial=task_poll.pending)
        need(st[1904:1920]==q(1,2),'nonterminal flags')
        st=handoff(d,'already-requested',5,600,patch=((0,q(90)),(1904,q(1))))
        st=handoff(d,'still-pending',5,700,patch=((0,q(90)),(1904,q(3))),denied=True)
        need(st[2200:2216]==q(13,6),'terminal request pending')


def transport(d):
    service='service' in d.path
    source=(224 if service else 32)*MIB
    packet=q(20 if service else 1,87,1024,256,100000)
    request(d,'frame',1,319,(65536,3),3,patch=((528,packet),))
    request(d,'start',2,1,(24,source,87),12,result=24)
    request(d,'partial',2,1,(24,source+19,68),12,result=19)
    request(d,'interrupted',2,1,(24,source+19,68),12,result=-4)
    request(d,'finish',3,8,(24,0,0),result=68)
    request(d,'bind',4,72,(24,1033,15),result=0)
    request(d,'confirm',5,72,(24,1034),result=0)
    request(d,'mismatch',None,None,result=7,denied=True)


def scheduler(d):
    st=request(d,'prepare',1,319,(12288,3),3,patch=((32,q(101)),(36864,q(1))))
    need(word(st,1560)==36864+128 and word(st,1664)==101 and st[12288:].startswith(b'hia-mcp-response\0'),'schedule')
    st=request(d,'fallback',2,319,(12288,3),3,result=27)
    need(word(st,1568)==27 and st[12288:].startswith(b'hia-mcp-failure\0'),'failure descriptor')
    status,out,state=d('sdk-input',b'',work=W,resume=True,patch=((8,q(29)),(200,q(160)),(35856,q(19,108))))
    need(status==5 and word(state)==210 and out[:56]==q(9,32*MIB+19,108,112*MIB,8389120,128*MIB,32768),'SDK descriptor')
    d.facts(phase=210,role=9,start=19,length=108)
    request(d,'oversized-sdk',None,None,initial=st,patch=((8,q(29)),(200,q(160)),(35856,q(19,142))),denied=True)
    handoff(d,'no-vacancy',6,101,patch=tuple((36864+128*i,q(1)) for i in range(32)))


def response(d):
    response.ready=handoff(d,'encoded',2,19,patch=((0,q(1,len(ACK))),))
    need(response.ready[232:256]==q(48*MIB,len(ACK),0),'response range')
    request(d,'too-long',None,None,patch=((0,q(1,8389121)),),denied=True)


def stream(d):
    request(d,'get-flags',50,72,(0,3))
    request(d,'nonblock',51,72,(0,4,2049),result=1)
    handoff(d,'await-input',6,100,result=0)
    request(d,'read',1,0,(0,94*MIB,65536),12,patch=((0,q(2)),))
    handoff(d,'would-block',6,100,result=-11)
    at=48*MIB
    request(d,'reply',20,1,(1,at,len(ACK)),12,initial=response.ready)
    request(d,'reply-part',20,1,(1,at+6,len(ACK)-6),12,result=6)
    st=request(d,'retry',20,1,(1,at+6,len(ACK)-6),12,result=-4)
    handoff(d,'reply-done',2,30,result=len(ACK)-6)
    request(d,'reply-overrun',None,None,initial=st,patch=((8,q(len(ACK))),),denied=True)


def dispatcher(d):
    handoff(d,'audit-confirmed',3,7,patch=((0,q(6)),(2016,q(0))))
    for n,kind in [(4294967265,2),(4294967266,3),(0,1)]:
        st=handoff(d,f'admission-error-{n}',5,100,patch=((0,q(3,n)),(264,q(10))),denied=True)
        need(word(st,288)==kind,'admission error detail')
    st=handoff(d,'oversize',5,100,patch=((0,q(1,524289)),(264,q(10))),denied=True)
    need(word(st,288)==4,'oversized admission detail')


def tests():
    cases=dict(job_bridge_fence=territory,job_bridge_registry=territory,job_bridge_files=files,
               service_files=files,service_state=root_state,job_bridge_audit=audit,job_bridge_replay=replay,
               job_bridge_transactions=transaction,job_bridge_pages=pages,job_bridge_result=task_poll,
               job_bridge_status=task_poll,job_bridge_transport=transport,service_transport=transport,
               service_scheduler=scheduler,service_response=response,service_stream=stream,service_dispatch=dispatcher)
    return {BOOT+'mcp_'+k+'.hepta':v for k,v in cases.items()}
