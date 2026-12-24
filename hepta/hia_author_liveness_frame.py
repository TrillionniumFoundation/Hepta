"""Exact author typed parameter graph framing, separate original fixed point."""
import struct,hashlib
MAGIC=int.from_bytes(b'HIA_LIV1','little');OUT_MAGIC=int.from_bytes(b'HIA_LVO1','little')
MAX_SLOTS=4096;MAX_USES=32768;MAX_ARCS=32768;LIMIT=1<<20
INVALID=0xffffffff;NO_SPACE=0xfffffffe
TYPES={'u64':1,'usize':2,'u32':3,'u8':4,'bool':5,'readbuf':6,'mutbuf':7,'buffer':8,'chain':9,'u16':10,'i64':11,'isize':12,'i32':13,'i8':14,'i16':15,'unit':16}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pack(slots,uses,arcs):
    need(len(slots)<=MAX_SLOTS and len(uses)<=MAX_USES and len(arcs)<=MAX_ARCS,'bounded typed frame')
    raw=struct.pack('<QQQQQ',MAGIC,1,len(slots),len(uses),len(arcs))+b''.join(struct.pack('<QQ',*x) for group in (slots,uses,arcs) for x in group)
    need(len(raw)<=LIMIT,'bounded source frame');return raw
def edges(block):
    t=block['term'];return [t] if t['op']=='jump' else [t['then'],t['else']] if t['op']=='branch' else []
def build(function):
    blocks={b['id']:b for b in function['blocks']};slots=[];index={};binding=[]
    for b in function['blocks']:
        for p in b['params']:
            key=(b['id'],p['name']);need(key not in index and type(p['type']) is str and p['type'] in TYPES,'exact bounded built-in author parameter')
            index[key]=len(slots);slots.append((TYPES[p['type']],int(b['id']==function['entry'])));binding.append(key)
    uses=[];arcs=[]
    for b in function['blocks']:
        bid=b['id'];t=b['term']
        for op in b['ops']:
            for arg in op['args']:
                if (bid,arg) in index:uses.append((index[bid,arg],1))
        if t['op']=='ret':
            for arg in t['values']:
                if (bid,arg) in index:uses.append((index[bid,arg],2))
        if t['op']=='branch' and (bid,t['cond']) in index:uses.append((index[bid,t['cond']],3))
        for e in edges(b):
            for actual,formal in zip(e['args'],blocks[e['target']]['params'],strict=True):
                if (bid,actual) in index:arcs.append((index[e['target'],formal['name']],index[bid,actual]))
    raw=pack(slots,uses,sorted(arcs))
    return raw,binding
def parse(raw):
    need(40<=len(raw)<=LIMIT,'frame length')
    magic,v,n,u,m=struct.unpack_from('<QQQQQ',raw)
    need(magic==MAGIC and v==1 and n<=MAX_SLOTS and u<=MAX_USES and m<=MAX_ARCS,'header')
    need(len(raw)==40+16*(n+u+m),'exact length')
    records=list(struct.iter_unpack('<QQ',raw[40:]));slots=records[:n];uses=records[n:n+u];arcs=records[n+u:]
    need(all(1<=t<=16 and e in (0,1) for t,e in slots),'slot record')
    need(all(p<n and 1<=k<=3 for p,k in uses),'use record')
    need(all(a<n and b<n for a,b in arcs) and arcs==sorted(arcs),'arc record')
    return slots,uses,arcs
def reference(raw,cap,workspace):
    try:slots,uses,arcs=parse(raw)
    except ValueError:return INVALID,None
    n=len(slots)
    if not 32+n<=cap<=LIMIT or not (2*n+1)*8<=workspace<=LIMIT:return NO_SPACE,None
    live={i for i,(t,e) in enumerate(slots) if e or 6<=t<=9};live.update(p for p,k in uses)
    while True:
        old=set(live)
        live.update(b for a,b in arcs if a in live)
        if live==old:break
    result=struct.pack('<QQQQ',OUT_MAGIC,1,n,len(live))+bytes(i in live for i in range(n))
    return len(result),result
def original_keep(function):
    blocks={b['id']:b for b in function['blocks']};scalar=set(TYPES)-{'readbuf','mutbuf','buffer','chain'};live=set()
    for b in function['blocks']:
        used={a for op in b['ops'] for a in op['args']};t=b['term']
        used.update(t['values'] if t['op']=='ret' else [t['cond']] if t['op']=='branch' else [])
        for p in b['params']:
            if b['id']==function['entry'] or not isinstance(p['type'],str) or p['type'] not in scalar or p['name'] in used:live.add((b['id'],p['name']))
    while True:
        old=set(live)
        for b in function['blocks']:
            params={p['name'] for p in b['params']}
            for e in edges(b):
                for a,f in zip(e['args'],blocks[e['target']]['params'],strict=True):
                    if (e['target'],f['name']) in live and a in params:live.add((b['id'],a))
        if old==live:break
    return {b['id']:[i for i,p in enumerate(b['params']) if (b['id'],p['name']) in live] for b in function['blocks']}
def native_keep(function,binding,raw):
    magic,v,n,m=struct.unpack_from('<QQQQ',raw)
    need(magic==OUT_MAGIC and v==1 and n==len(binding) and len(raw)==32+n and all(x in (0,1) for x in raw[32:]) and sum(raw[32:])==m,'native output exact typed mask')
    live={b for b,x in zip(binding,raw[32:],strict=True) if x}
    result={}
    for b in function['blocks']:result[b['id']]=[i for i,p in enumerate(b['params']) if (b['id'],p['name']) in live]
    return result

def workspace_reference(raw,capacity):
    from bisect import bisect_left
    from collections import deque
    slots,uses,arcs=parse(raw);n=len(slots)
    live=set();queue=[];pending=deque()
    def add(p):
        if p not in live:live.add(p);queue.append(p);pending.append(p)
    for i,(t,e) in enumerate(slots):
        if e or 6<=t<=9:add(i)
    for p,k in uses:add(p)
    starts=[a for a,b in arcs]
    offsets=[bisect_left(starts,i) for i in range(n+1)]
    while pending:
        a=pending.popleft()
        for _,b in arcs[offsets[a]:offsets[a+1]]:add(b)
    result=bytearray(b'\x6b'*capacity)
    for i,q in enumerate(queue):struct.pack_into('<Q',result,i*8,q)
    for i,j in enumerate(offsets):struct.pack_into('<Q',result,(n+i)*8,j)
    return bytes(result)

def verify_native_witness(raw,result,workspace):
    """Check returned reachability certificate without hosted fixed point/BFS.
    A live set containing all roots and closed under all arcs is a superset
    of reachability. Each queued non-root has an earlier queued predecessor,
    so queue order proves every live slot reachable. Thus equality follows.
    """
    from bisect import bisect_left
    slots,uses,arcs=parse(raw);n=len(slots)
    need(type(result) is bytes and len(result)==32+n,'native witness result extent')
    magic,v,count,live_count=struct.unpack_from('<QQQQ',result)
    mask=result[32:]
    need(magic==OUT_MAGIC and v==1 and count==n and live_count<=n and all(x in (0,1) for x in mask) and sum(mask)==live_count,'native witness header/mask')
    need(type(workspace) is bytes and (2*n+1)*8<=len(workspace)<=LIMIT,'native witness scratch extent')
    live={i for i,x in enumerate(mask) if x}
    roots={i for i,(t,e) in enumerate(slots) if e or 6<=t<=9}
    roots.update(p for p,k in uses)
    need(roots<=live,'native witness omitted root')
    queue=tuple(struct.unpack_from('<Q',workspace,i*8)[0] for i in range(live_count))
    need(len(set(queue))==live_count and set(queue)==live,'native witness queue inventory')
    rank={p:i for i,p in enumerate(queue)}
    predecessor=set(roots)
    for a,b in arcs:
        if a in live:
            need(b in live,'native witness not closed under transfer')
            if rank[a]<rank[b]:predecessor.add(b)
    need(predecessor==live,'native witness missing earlier reachable predecessor')
    starts=[a for a,b in arcs]
    for i in range(n+1):
        need(struct.unpack_from('<Q',workspace,(n+i)*8)[0]==bisect_left(starts,i),'native witness CSR offset differs')
    need(workspace[live_count*8:n*8]==b'\x6b'*((n-live_count)*8) and workspace[(2*n+1)*8:]==b'\x6b'*(len(workspace)-(2*n+1)*8),'native witness scratch padding differs')
    return True
