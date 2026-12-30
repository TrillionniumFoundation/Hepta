"""Use the existing chunked observer with expanded test-only external buffers."""
from functools import lru_cache
from types import SimpleNamespace
from unittest.mock import patch
from struct import unpack_from
import sys
import json
import business as d
from business import need,MIB

OBSERVER='11a827b8e9d615806e50ae30477c93096fcf773bb9ea1daa8a611bc1819bbc24'
CAT_A='96718468897a64b9518bb886ce846f23319c9f446d4f87f97e67d57607abe771'
CAT_B='faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74'


@lru_cache(maxsize=1)
def observer():
    base=d.e.exp/'hia_scaled_entries'
    d.e.pin(base/'wire_scaled.py',OBSERVER)
    sys.path.insert(0,str(base))
    # Supply this experiment's pre-verified body and provenance helpers.
    binding=SimpleNamespace(need=need,digest=d.e.digest,MIB=MIB,rs=SimpleNamespace(e=d.e.entry,pin=d.e.pin))
    with patch.dict(sys.modules,drive=binding):
        import wire_scaled
        return wire_scaled


def probe(i,domain,label,packet,o,w,seeds=(),deny=False):
    need(0<len(packet)<=65536 and 0<o<=17*MIB and 0<w<=32*MIB,'capacity')
    t=d.trial(i,domain)
    name,=t.symbols
    need(t.kind=='flat' and not hasattr(t,'linked'),'flat only')
    obs=observer()
    digest=d.e.digest
    before=bytearray(w)
    spans=[]
    for offset,data in seeds:
        need(0<=offset<offset+len(data)<=w,'overlay')
        before[offset:offset+len(data)]=data
        spans.append((1,offset,data))
    spans.append((2,0,packet))
    n,(_,a,b),steps=t.reference(name,[packet,bytes(o),before],3_000_000)
    header=SimpleNamespace(elf=True,body=t.body,name='business-'+str(i))
    r=obs.compare(header,packet,spans,n,a,b)
    c=dict(symbol=name,case=label,denied=deny,capacity=[o,w],budget=3_000_000,
           steps=steps,bytes_sent=r['wire_bytes'],packet_bytes=len(packet),initial=r['seed_wire'],
           initial_work=digest(before),packet=digest(packet),readback=r['full'],adapter=r['elf'],
           bytes_compared=r['compared'],result=n,output=digest(a),state=digest(b),rlimit_as=r['rlimit_as'])
    t.checks.append(c)
    (d.e.entry.SCRATCH/(header.name+'-'+r['elf'])).unlink()
    return n,a,b,c


def wire(obj):
    return json.dumps(obj,sort_keys=True,separators=(',',':')).encode()


def links():
    # A verified ET_REL size helper supplies a nontrivial section as plain data.
    from check_link import parts
    if d.base.tools is None:
        d.base.tools=d.base.allocator_tools()
    obj=d.base.tools[3]
    text,symbols,reloc=parts(obj)
    need(len(text)==1096 and symbols=={'hia_alloc_size':978,'hia_alloc_check':1037}
         and not reloc,'object fixture')
    symbol=b'hia_alloc_size'
    packet=b'HIALNK01'+d.q(1,len(symbol),0)+symbol+d.q(len(obj))+obj
    for i in (637,646,677,741,755):
        n,a,b,c=probe(i,'link-image','packed',packet,65536,16*MIB)
        # Check the declared entry, call target, exact section and alignment.
        need(n==4096 and a[:7]==b'\x7fELF\2\1\1' and d.word(a,24)==0x400000+232
             and d.word(a,96)==256+len(text) and a[256:256+len(text)]==text
             and a[238]==0xe8 and unpack_from('<i',a,239)[0]+243==256+symbols[symbol.decode()]
             and not any(a[256+len(text):]),('link',i,n,a[:32]))
        c['payload']=d.e.digest(text)


def diagnostic():
    for i in (37,101,440):
        cat=CAT_B if i==101 else CAT_A
        seeds=[(0,d.q(1)+cat.encode())]
        for invalid in (False,True):
            section='unknown' if invalid else 'manifest'
            n,a,b,c=probe(i,'input-schema',section,wire(dict(section=section)),8389120,32*MIB,seeds,invalid)
            need((0<n<1024 and json.loads(a[:n])['code']==-32602 and b'section' in a[:n])
                 if invalid else n==0,('section',i,n))
            c.update(catalog=cat)


def responses():
    data=b'{"z":4, "name" : "alice"}'
    n,a,b,c=probe(99,'canonical-json','order',data,8*MIB,23085120)
    need(a[:n]==wire(json.loads(data)) and n<256,'canonical')
    payload=dict(complete=True,samples=[1,2])
    frame=wire(dict(id=17,kind=1,modern=False,payload=payload,uri=None))
    n,a,b,c=probe(149,'rpc-response','reply',frame,8389120,28311616)
    need(0<n<256 and a[n-1]==10 and json.loads(a[:n])==dict(jsonrpc='2.0',id=17,result=payload),'reply')
    ping=wire(dict(id='echo-3',jsonrpc='2.0',method='ping'))
    def span(value):
        at=ping.index(value)
        return at+1+((at+len(value))<<24)
    sdk=b'HIASDK01'+d.q(1,3,span(b'"echo-3"'),span(b'"ping"'),0,0,0,2,0,0,0,0,3)+bytes(48)
    need(len(sdk)==160,'ping layout')
    for i in (153,439):
        n,a,b,c=probe(i,'rpc-session','ping',ping,16*MIB+512,27263296,
                      [(27263040,d.q(0,len(sdk))+sdk)])
        need(0<n<256 and json.loads(a[:n])==dict(jsonrpc='2.0',id='echo-3',result={}),('ping',i,n,a[:72]))


def configuration():
    # Fictional configuration is projected as JSON only. No host is contacted.
    host=dict(platform='linux',execution_mode='isolated',ssh_target='synthetic.invalid',
              allow_execute=True,allow_write=True,allow_job_network=False,
              remote_state_dir='/demo/remote',allowed_read_path_prefixes=['/demo'],
              allowed_write_path_prefixes=['/demo/state'],allowed_cwd_prefixes=['/demo/work'])
    profile=dict(host='sim',catalog_sha256=CAT_B,python_executable='/demo/py',working_directory='/demo/work',
                 state_root='/demo/state',worker_sha256='b'*64,backend_sha256='c'*64)
    cfg=dict(configuration=dict(hosts={'sim':host},hia_worker=profile),catalog_sha256=CAT_B,
             default_state_dir='/demo/local')
    n,a,b,c=probe(144,'configuration','project',wire(cfg),4*MIB,28311616)
    need(0<n<8192,'configuration')
    ctx=json.loads(a[:n])
    need(ctx['profile']['host']=='sim' and ctx['profile']['catalog_sha256']==CAT_B and
         ctx['aliases']==[['sim','synthetic.invalid']] and ctx['state_dir']=='/demo/local','projection')
    for i in (141,434):
        for bad in (False,True):
            args=dict(uri='hia://artifacts/test-entry',max_bytes=12 if bad else 2048)
            raw=wire(dict(tool=12,context=ctx,arguments=args))
            n,a,b,c=probe(i,'admission','request-'+str(int(bad)),raw,524288,27263040,deny=bad)
            need(n==4294967267 if bad else n==len(wire(args)) and a[:n]==wire(args),('resource',i,n))
            c.update(context=d.e.digest(wire(ctx)))


def config_input():
    name=b'/demo/runtime.conf'
    initial=b'HRCFGC01'+d.q(0,len(name),0,0,0,0,0)+name
    expected=b'HRCFSQ01'+d.q(3,len(name))+name
    for i in (27,220,286,288,292,305,316,632):
        n,a,b,c=probe(i,'config-owner','start',initial,65536,8388864)
        head=b'HIACAL01'+d.q(1,1,2,MIB,len(expected),2,4*MIB,MIB)
        need(n==0xffffffe0 and b[:24]==b'HRCFGO01'+d.q(10,1) and d.word(b,80)==len(name)
             and b[65536:65536+len(name)]==name and b[MIB:MIB+len(expected)]==expected
             and b[8*MIB:8*MIB+len(head)]==head,('configuration request',i,n))
        c.update(next_packet=d.e.digest(expected))

    for i in (289,291):
        n,a,b,c=probe(i,'config-descriptor','in-memory',expected,9*MIB,28*MIB)
        need(n==0xfffffff0 and b[:32]==b'HRCFSM01'+d.q(60,1,len(name))
             and b[512:536]==b'HRCFSA01'+d.q(1,12) and b[552:568]==d.q(8454144,len(name))
             and b[8454144:8454144+len(name)]==name and not any(a),
             ('observation request',i,n))
        c.update(phase=60,descriptor=12)
