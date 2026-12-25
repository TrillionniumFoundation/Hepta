"""Exact proven standalone forwarding decoder 8e31b2a5bcea7cc1ae7d4b3c03b35a50d181be08d461c4e068e497f721dd8202; constants 9f21c725b5ee309d740c35d2c025d1c067762fe43f2dca1ef6e0ecf34c6fa889."""
import struct
from copy import deepcopy
MAGIC=int.from_bytes(b'HIAFWM01','little');OUT=int.from_bytes(b'HIAFWO01','little')
TYPES=('u64','usize','u32','u8','bool','readbuf','mutbuf')
Q=lambda *x:struct.pack("<"+"Q"*len(x),*x)

def unpack(x,p,n):return struct.unpack_from('<'+'Q'*n,x,p)

def slotname(n,t,types):
    assert n>0 and 1<=t<=len(TYPES);name='v'+str(n-1);assert types[name]==TYPES[t-1];return name

def edges(b):
    t=b['term'];return [t] if t['op']=='jump' else [t['then'],t['else']] if t['op']=='branch' else []

def decode(x,f,fn):
    magic,version,z,ni,no,ne,entry,zero=unpack(x,0,8);assert (magic,version,z,ni,zero)==(OUT,1,fn,len(f['blocks']),0)
    originals={b['id']:b for b in f['blocks']};indices={b['id']:i for i,b in enumerate(f['blocks'])}
    p=64;blocks=[];previous=-1;ec=0
    for _ in range(no):
        bid,n=unpack(x,p,2);p+=16;name='b'+str(bid-1)
        assert previous<indices[name];previous=indices[name]
        b=deepcopy(originals[name]);es=edges(b);assert n==len(es)
        types={v['name']:v['type'] for v in b['params']+[v for o in b['ops'] for v in o['out']]}
        for k,edge in enumerate(es,1):
            arm,target,argc=unpack(x,p,3);p+=24;assert arm==k
            assert 'b'+str(target-1) in originals
            args=[]
            for _ in range(argc):
                args.append(slotname(*unpack(x,p,2),types));p+=16
            edge.update(target='b'+str(target-1),args=args);ec+=1
        blocks.append(b)
    assert p==len(x) and ec==ne and f['entry']=='b'+str(entry-1)
    out=deepcopy(f);out['blocks']=blocks
    return out
def tag(v,p):
    assert v.startswith(p) and v==p+str(int(v[1:]));return int(v[1:])+1
def typed(x):return Q(tag(x['name'],'v'),TYPES.index(x['type'])+1)
def packet(f,fp,rp):
    from hepta.hia_author_forwarding_frame import frame
    q,names,rs,oe=frame(f);assert q==fp
    blockmeta=[];slotmeta=[]
    for i,bl in enumerate(f['blocks']):
        vs=bl['params']+[v for o in bl['ops'] for v in o['out']];assert [v['name']for v in vs]==names[i]
        blockmeta.append(Q(tag(bl['id'],'b'),len(slotmeta),len(vs)));slotmeta.extend(typed(v)for v in vs)
    return Q(MAGIC,1,tag(f['name'],'f'),len(fp),len(rp),len(f['blocks']),len(slotmeta),0)+fp+rp+b''.join(blockmeta)+b''.join(slotmeta)
