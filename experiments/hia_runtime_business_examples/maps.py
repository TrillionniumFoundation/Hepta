"""Small v3 source maps. No source file or network lookup is required."""
import json
import business as d
from business import call,need,MIB

MAP=dict(version=3,sources=['in.ts'],names=[],mappings='AAAA')
INDEX=dict(version=3,sections=[dict(offset=dict(line=0,column=0),map=MAP)])


def frame(value):
    return json.dumps(value,separators=(',',':')).encode()


def packet(data,query):
    return b'HSRQ0001'+d.q(1,1,len(data),0,0,16,0,0,query,query,0,0,0,0,0)+data


def bound(t,input_data,heap):
    from hepta.hia_program_runtime import _Machine,_Owner,_View,_underlying,HIAProgramBudgetExceeded
    class Observe(_Machine):
        def invoke(self,fn,args,depth=0):
            # Capture the report frame of this one known case before rendering.
            if t.idx==247 and depth>0 and fn['name']=='f20':
                buf=bytes(_underlying(args[0]).data)
                need(buf[:8]==b'HSRP0001' and len(buf)==d.word(buf,16)<=4096,'indexed frame')
                t.inner=buf
            return super().invoke(fn,args,depth)

    def paired(name,args,budget,limit=heap):
        m=Observe(t.program,budget,limit,None,128)
        buf=[bytearray(b) for b in args]
        views=[_View(_Owner(-1-k,b),k!=0) for k,b in enumerate(buf)]
        status,=m.invoke(m.functions[name],views)
        f=m.resources()
        need(f['peak_bytes']<=limit and f['allocation_attempts']==f['allocations']==f['frees']
             and f['owners_created']==f['owners_dropped'] and f['loans_started']==f['loans_ended']
             and not any(v for k,v in f.items() if k.startswith('live_')) and args[0]==buf[0],
             'balanced VM memory')
        t.facts=f
        return status,buf,m.steps

    if heap>MIB:
        try:
            paired('f0',[input_data,bytes(65536),bytes(65536)],3_000_000,MIB)
        except HIAProgramBudgetExceeded as exc:
            need(exc.code=='heap','unexpected baseline')
            t.blocked=dict(cap=MIB,request=d.e.digest(input_data),vm='E_HIA_BUDGET_HEAP',native=False)
        else:
            raise ValueError('expected baseline stop')
    t.reference=paired


def linked(i,label,raw,*,deny=False):
    cap={238:3*MIB,242:2*MIB,247:MIB}[i]
    name='source-map-linked'
    t=d.trial(i,name)
    if not t.checks:
        bound(t,raw,cap)
    n,a,b,c=call(i,name,label,raw,deny=deny)
    c.update(heap_limit=cap,vm_resources=t.facts)
    return n,a,b,c


def stage(i,raw,src):
    n,a,b,c=linked(i,'one-position',raw)
    tag=b'HSRP0001' if i==238 else b'HSIX0001'
    at=d.word(a,64)
    length=d.word(a,16)
    digest=d.e.digest(src)
    need(n==0 and a[:16]==tag+d.q(1) and 640<=length<4096 and not any(a[length:])
         and a[at:at+8]==b'HSRO0001' and a[at+64:at+128]==digest.encode(),
         ('stage',i,n,a[:48],b[:28]))
    c.update(input_map=digest,span=length,frame=d.e.digest(a[:length]))
    error,x,y,other=linked(i,'cut',raw[:127],deny=True)
    need(error==14*65536+2 and not any(x) and y[:24]==b'HSPERR01'+d.q(14,2),'cut map')
    return bytes(a[:length])


def render(i,stage_data,src,section):
    if i==247:
        n,a,b,c=linked(i,'indexed',stage_data)
    else:
        n,a,b,c=call(i,'source-map-report','report',stage_data,w=8192)
    extent=d.word(a,16)
    need(n==0 and a[:16]==b'HSRJ0001'+d.q(1) and 0<extent<len(a)-32,
         ('render',i,n,extent,b[:32]))
    value=json.loads(a[32:32+extent])
    query=value['query']
    hit,=query['mappings']
    need(value['map_sha256']==d.e.digest(src) and value['map_bytes']==len(src) and
         value['counts']['mappings']==1 and value['counts']['sources']==1 and
         value['counts']['sections']==int(section) and value['indexed'] is section and
         value['network_requests']==0 and value['javascript_executed'] is False and
         query['requested']==query['matched_generated_position']==dict(line=1,column=0) and
         query['status']=='mapped' and hit['mapped'] and hit['original']['source']=='in.ts' and
         hit['original']['line']==1 and hit['original']['column']==0 and
         hit['section_pointer']==('/sections/0/map' if section else ''),
         ('position',i,query,value['counts']))
    c.update(report=d.e.digest(a[32:32+extent]),source='in.ts',line=1,column=0,indexed=section)
    return a[:32+extent]


def exercise():
    q=d.q
    simple,nested=frame(MAP),frame(INDEX)
    repeat=packet(simple,0)
    for i in (238,242):
        n,a,b,c=linked(i,'previous-budget-case',repeat)
        expected=b'HSRP0001' if i==238 else b'HSIX0001'
        need(n==0 and a[:8]==expected and d.word(a,16)>640 and c['vm_resources']['peak_bytes']>MIB,
             ('repeat',i,n,a[:32],b[:28]))
    plain=stage(238,packet(simple,1),simple)
    container=stage(242,packet(nested,1),nested)
    render(229,plain,simple,False)
    rendered=render(247,container,nested,True)
    raw=d.tests[247].inner
    for i in (230,245):
        need(render(i,raw,nested,True)==rendered,'indexed report projection')
    fixtures=[
        ((224,232),b'SMADIN01'+q(1,len(simple),0,0,0,0,0)+simple,1442170,1327868,plain,80),
        ((226,239),b'SMIXIN01'+q(1,len(nested),0,0,0,0,0)+nested,61824,1471488,container,80),
        ((227,234),b'SMAPIN01'+q(1,2,1,0,0,0,0,0,0,4,0)+b'AAAA',80,304,plain,96),
        ((228,235,244),b'SMQIN001'+q(1,1,1,0,1,0,0,0,0,0,0,0,-1),112,64,plain,112),
    ]
    for group,data,o,w,frame_data,offset in fixtures:
        start,size=d.word(frame_data,offset),d.word(frame_data,offset+8)
        expected=frame_data[start:start+size]
        for i in group:
            n,a,b,c=call(i,'source-map-component','leaf',data,o,w)
            need(n==size and a[:size]==expected and size>0,('component',i,n,a[:36],expected[:36]))
            c.update(span=size,reference=d.e.digest(expected))
