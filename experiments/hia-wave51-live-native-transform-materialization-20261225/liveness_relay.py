"""Exact proven standalone mechanical decoder and neutral packet framing. Source-only reuse: 98d6562b7c5847f56b748404ce1cd7350d9eadca71bf631538e5cdcb76e48a1a and 83150df8510e820e37e4dbbd8899a2057597415c4ddda25dfa3f056b010a0e83."""
import struct,copy
from hepta.hia_author_liveness_frame import TYPES,edges
MAGIC=int.from_bytes(b"HIALMR01","little"); OUT=int.from_bytes(b"HIALMO01","little")
pack=lambda *vs:struct.pack("<"+"Q"*len(vs),*vs)
ident=lambda v,p:id_num(v,p)

def id_num(value,prefix):
    assert value.startswith(prefix) and value[len(prefix):].isdigit();n=int(value[len(prefix):])+1;assert value==prefix+str(n-1);return n

def words(raw,pos,count):
    assert pos+8*count<=len(raw);return struct.unpack_from('<'+'Q'*count,raw,pos),pos+8*count

def typed_vals(block):
    return {id_num(v['name'],'v'):(v['name'],TYPES[v['type']]) for v in block['params']+[v for op in block['ops'] for v in op['out']]}

def ordered_subsequence(values,sequence):
    cursor=0
    for value in values:
        while cursor<len(sequence) and sequence[cursor]!=value:cursor+=1
        assert cursor<len(sequence);cursor+=1

def apply_native(fn,out):
    # Numeric returned records alone choose rows; host binds existing exact
    # names/types and writes graph fields. Never recompute mask/keep decision.
    blocks=fn['blocks'];blockmap={id_num(b['id'],'b'):b for b in blocks}
    head,pos=words(out,0,6);magic,version,fid,kept,bcount,ecount=head
    assert (magic,version,fid,bcount,ecount)==(OUT,1,id_num(fn['name'],'f'),len(blocks),sum(len(edges(b))for b in blocks))
    original_values={b['id']:typed_vals(b)for b in blocks};original_params={b['id']:copy.deepcopy(b['params'])for b in blocks};actual_total=0;resource=0
    for b in blocks:
        rec,pos=words(out,pos,2);bid,count=rec;assert bid==id_num(b['id'],'b')
        old=original_params[b['id']];mapping={id_num(p['name'],'v'):p for p in old};chosen=[]
        for _ in range(count):
            rec,pos=words(out,pos,2);vid,typ=rec;p=mapping[vid];assert TYPES[p['type']]==typ;chosen.append(p)
            resource+=int(6<=typ<=9)
        ordered_subsequence(chosen,old);assert len({p['name']for p in chosen})==count
        b['params']=chosen;actual_total+=count
    assert actual_total==kept
    all_edges=0
    for b in blocks:
        vals=original_values[b['id']]
        for j,e in enumerate(edges(b)):
            rec,pos=words(out,pos,4);bid,arm,target,count=rec
            assert (bid,arm,target)==(id_num(b['id'],'b'),j,id_num(e['target'],'b'))
            args=[]
            assert count==len(blockmap[target]['params'])
            for formal in blockmap[target]['params']:
                rec,pos=words(out,pos,2);vid,typ=rec;v,t=vals[vid];assert typ==t==TYPES[formal['type']];args.append(v)
            ordered_subsequence(args,e['args']);e['args']=args;all_edges+=count
    assert pos==len(out)
    return actual_total,all_edges,resource

def packet(fn,n,entry,frame,mask,blocks,params,edge_rows):
 return pack(MAGIC,1,fn,n,len(blocks),len(edge_rows),entry,len(frame),len(mask),0)+frame+mask+b''.join(pack(*b) for b in blocks)+b''.join(pack(*p) for p in params)+b''.join(pack(*e[:4])+b''.join(pack(*a) for a in e[4]) for e in edge_rows)

def actual_packet(fn,fr,mask):
 bs=fn['blocks'];index={b['id']:i for i,b in enumerate(bs)};blocks=[];params=[];es=[]
 for i,b in enumerate(bs):
  blocks.append((ident(b['id'],'b'),len(params),len(b['params']),len(edges(b))))
  for p in b['params']:params.append((ident(p['name'],'v'),TYPES[p['type']]))
  vals={p['name']:TYPES[p['type']] for p in b['params']+[p for op in b['ops'] for p in op['out']]}
  for j,e in enumerate(edges(b)):
   target=index[e['target']];args=[(ident(v,'v'),vals[v]) for v in e['args']];assert [t for _,t in args]==[TYPES[p['type']] for p in bs[target]['params']]
   es.append((i+1,j,target+1,len(args),args))
 return packet(ident(fn['name'],'f'),len(params),index[fn['entry']],fr,mask,blocks,params,es)
