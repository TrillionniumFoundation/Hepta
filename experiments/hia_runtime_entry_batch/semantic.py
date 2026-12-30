"""Independent fields and transforms for a subset of the bounded control sweep."""
from pathlib import Path
from struct import unpack_from
import json
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import batch
from batch import need,pair,prior_state

PING=b'{"id":"echo-3","jsonrpc":"2.0","method":"ping"}'
FRONT=(28,29,190,211,216,219,426,427,429,432,445,449,450,454,459,464,469,471,478,484,524)
PACK={290:1761,365:489,543:489,588:663,607:489,611:2204}
BYTES=(686,717,735)
JSON=(687,714,718,722,750)
SDK=(140,443)
MAPS=(231,236,240,246)
STAGES=(238,242,247)
ACTIVE=sorted((*MAPS,*STAGES,*FRONT,*PACK,*BYTES,*JSON,*SDK,420,431,530,564,589))


def front(t):
    # A valid JSON-RPC request becomes a parser request. No external component is called.
    n,a,b,c=pair(t,'ping',PING)
    parser=b'HRJPRQ02'+q(0,len(PING),0)+PING
    expect=b'HRMCFS02'+q(1,1,len(PING),65536,65536)
    need(n==0xfffffff0 and b[:48]==expect and b[256:272]==b'HRMCFA02'+q(1)
         and b[288:320]==q(4288,len(parser),4096,192) and b[4288:4288+len(parser)]==parser,
         ('handoff',t.idx,n,b[:48],b[288:320]))
    c.update(parser=e.digest(parser),phase=1)
    n,_,after,c=prior_state(t,'changed-length',PING+b'\n',a,b)
    need(n==0xffffffff and after==b,'packet extent on resume')
    c.update(rejected=True)
    return 'parser-request'


def packer(t):
    # A marker is data only. Check header, virtual address, declared extent and exact suffix.
    payload=b'example:abc'
    raw=b'HIAFLT01'+q(len(payload))+payload
    n,a,b,c=pair(t,'payload',raw)
    size=PACK[t.idx]+len(payload)
    need(n==size and a[:7]==b'\x7fELF\2\1\1' and unpack_from('<HHIQQ',a,16)==(2,62,1,0x4000b0,64)
         and unpack_from('<IIQQQQ',a,64)==(1,5,0,0x400000,0x400000,n)
         and a[n-len(payload):n]==payload,('packing',t.idx,n,a[64:112],a[n-18:n]))
    c.update(offset=PACK[t.idx],suffix=e.digest(payload))
    for label,data,cap,rc in [('short',raw[:-1],65536,0xffffffff),('capacity',raw,n-1,0xfffffffe)]:
        n,a,b,c=pair(t,label,data,o=cap)
        need(n==rc and not any(a),'packing refusal')
        c.update(rejected=True)
    return 'image-bytes'


def json_fields(t):
    txt='{"a":1}'
    data=txt.encode('utf-32-le')
    if t.idx in BYTES:
        sample='{"name":"湖"}'
        encoded=sample.encode('utf-32-le')
        for label,body,kind in [('utf8',sample.encode(),1),('wide',encoded,4)]:
            n,a,b,c=pair(t,label,body)
            expected=b'HPYDER01'+q(0,kind,len(sample),0,0,0,len(encoded))+encoded
            need(n==len(expected) and a[:n]==expected,('decode',t.idx,n,a[:64]))
        return 'unicode'
    for kind in (1,2,3):
        raw=b'HPYJSQ01'+q(kind,len(txt),0,64,64,0,len(data))+data
        n,a,b,c=pair(t,'method-'+str(kind),raw)
        if kind==1:
            expected=q(0,7,1,0,len(txt),1,len(data))+data
        elif kind==2:
            msg=b"KeyError: ''"
            expected=q(3,13,0,0,0,2,len(msg))+msg
            c.update(rejected=True)
        else:
            normalized=json.dumps(json.loads(txt)).encode()
            expected=q(1,7,1,0,len(normalized),2,len(normalized))+normalized
        need(n==8+len(expected) and a[:n]==b'HPYJSR01'+expected,('json',t.idx,kind,n,a[:78]))
    return 'json-value'


def with_allocation(t):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    facts=[]
    def balanced(name,args,budget):
        machine=_Machine(t.program,budget,1<<20,None,128)
        buf=[bytearray(x) for x in args]
        views=[_View(_Owner(-i-1,b),i!=0) for i,b in enumerate(buf)]
        n,=machine.invoke(machine.functions[name],views)
        f=machine.resources()
        need(f['allocation_attempts']==f['allocations']==f['frees'] and
             f['owners_created']==f['owners_dropped'] and f['loans_started']==f['loans_ended'] and
             not any(v for k,v in f.items() if k.startswith('live_')) and buf[0]==args[0],
             'balanced allocation')
        facts.append(f)
        return n,buf,machine.steps
    t.reference=balanced
    return facts


def source_maps(t):
    from hepta.hia_program_runtime import HIAProgramBudgetExceeded
    data=b'{"version":3,"sources":["in.ts"],"names":[],"mappings":"AAAA"}'
    def packet(limit):
        return b'HSRQ0001'+q(1,1,len(data),0,0,limit)+bytes(72)+data
    if t.idx in MAPS:
        n,a,b,c=pair(t,'request',packet(16))
        need(n==0 and a[:64]==b'HSRO0001'+q(1,1,len(data),0,0,16,0) and
             a[64:128]==e.digest(data).encode(),'map digest and lengths')
        n,a,b,c=pair(t,'zero-limit',packet(0))
        need(n==17 and not any(a),'map limit')
        c.update(rejected=True)
        return 'map-request'
    facts=with_allocation(t)
    if t.idx==247:
        # Correct stage header and extents, deliberately missing inner frames.
        raw=b'HSIX0001'+q(1,704,1,0,0,0,0,256,192,448,256)+bytes(608)
        group,code,count=14,6,0
    else:
        raw=packet(0)
        group,code,count=1,17,2
    n,a,b,c=pair(t,'inner-refusal',raw)
    need(n==(group<<16)+code and b[:48]==b'HSPERR01'+q(group,code,-1,-1,-1)
         and not any(a) and facts[-1]['allocations']==count,'staged map refusal')
    c.update(vm_resources=facts[-1],rejected=True)
    if t.idx!=247:
        # The larger valid request reaches the protected heap limit. No native
        # call for this packet, and no relaxation of the ordinary profile.
        try:
            t.reference('f0',[packet(16),bytes(65536),bytes(65536)],3_000_000)
        except HIAProgramBudgetExceeded as err:
            need(err.code=='heap','different VM failure')
            t.blocked=dict(vm='E_HIA_BUDGET_HEAP',request=e.digest(packet(16)),native=False)
        else:
            raise ValueError('expected heap guard')
    return 'map-inner-refusal'


def allocated(t):
    # No shell process. These are two in-memory serialization requests only.
    facts=with_allocation(t)
    for mode,want,count in [(1,q(0,0,0,0),6),(2,q(0,357,1,14),1)]:
        raw=b'HSHOUT01'+q(mode)+bytes(96)
        n,a,b,c=pair(t,'outcome-'+str(mode),raw)
        need(n==40 and a[:40]==b'HSHOUR01'+want and facts[-1]['allocations']==count,
             ('outcome',mode,n,a[:40]))
        c.update(vm_resources=facts[-1])
    return 'allocated-outcome'


def normal(t):
    if t.idx in SDK:
        n,a,b,c=pair(t,'ping',PING,160,32768)
        def span(token):
            start=PING.index(token)
            return 1+start+((start+len(token))<<24)
        need(n==160 and a[:40]==b'HIASDK01'+q(1,3,span(b'"echo-3"'),span(b'"ping"')),
             ('sdk',t.idx,a[:40]))
        n,a,b,c=pair(t,'small',PING,159,32768)
        need(n==0xfffffffd and not any(a),'sdk extent')
        c.update(rejected=True)
        return 'sdk-fields'
    if t.idx==530:
        for label,raw,resp in [
            ('ping',PING,dict(id='echo-3',result={})),
            ('request',b'{}',dict(id=None,error=dict(code=-32600,message='Invalid Request'))),
            ('syntax',b'\0'*64,dict(id=None,error=dict(code=-32700,message='Parse error'))),
        ]:
            n,a,b,c=pair(t,label,raw)
            need(0<n<=len(a) and json.loads(a[:n])==dict(jsonrpc='2.0',**resp),'JSON-RPC')
            c.update(rejected='error' in resp)
        return 'json-rpc'
    if t.idx==431:
        for i,raw in enumerate((b'{}',b'{"a":1}')):
            n,a,b,c=pair(t,'digest-'+str(i),raw)
            need(n==64 and a[:n]==e.digest(raw).encode(),'config digest')
        return 'config-digest'
    if t.idx==589:
        for i,raw in enumerate((b'blue-red',b'blue\x1b[31m-red\x1b[0m\n')):
            n,a,b,c=pair(t,'terminal-'+str(i),raw)
            need(n==8 and a[:n]==b'blue-red','color removal')
        return 'terminal-clean'
    need(t.idx==420,'frame')
    for i,raw in enumerate((b'{"a":1}',b'row 1\nrow 2')):
        n,a,b,c=pair(t,'page-'+str(i),raw)
        expected=dict(resultType='complete',content=[dict(type='text',text=raw.decode())],isError=False)
        need(0<n<=len(a) and json.loads(a[:n])==expected,'page JSON')
    return 'page-wire'


def one(i,r):
    t=batch.prepare(i,r)
    fn=front if i in FRONT else packer if i in PACK else json_fields if i in BYTES+JSON else (
        source_maps if i in MAPS+STAGES else allocated if i==564 else normal)
    kind=fn(t)
    rec=t.report()
    if hasattr(t,'blocked'):
        rec.update(blocked=t.blocked)
    if hasattr(t,'linked'):
        rec.update(format='elf-object',linked=t.linked)
    for c in rec['checks']:
        c.pop('denied')
    rec.update(category=kind)
    return rec


def main():
    global e,q
    args=batch.parse()
    failed=[]
    with batch.setup(args) as rows:
        e=batch.e
        q=e.q
        for i in ACTIVE:
            if i%args.of!=args.part:
                continue
            try:
                result=one(i,rows[i])
            except Exception as err:
                result=dict(index=i,error=repr(err)[:240])
                failed.append(i)
            print(json.dumps(result,sort_keys=True,separators=(',',':')),flush=True)
    need(not failed,failed)


if __name__=='__main__':
    main()
