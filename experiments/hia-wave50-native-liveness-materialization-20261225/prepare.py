"""Exact original liveness projection numeric corpus and explicit controls."""
from pathlib import Path
import base64,gzip,hashlib,json,struct,sys
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave41-immutable-byte-author-joint/source');sys.path.insert(0,str(R))
from hepta.hia_program import verify_program
from hepta.hia_author_liveness_frame import build,edges,verify_native_witness,TYPES,pack as frame_pack,OUT_MAGIC
MAGIC=int.from_bytes(b'HIALMR01','little');OUT=int.from_bytes(b'HIALMO01','little');INVALID=0xffffffff;LIMIT=0xfffffffe
h=lambda b:hashlib.sha256(b).hexdigest()
pack=lambda *vs:struct.pack('<'+'Q'*len(vs),*vs)
z=(ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz').read_bytes();assert h(z)=='0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1';raw=gzip.decompress(z);assert h(raw)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f';x=json.loads(raw)
def data(r):
 b=base64.b64decode(x['actual_byte_objects'][r['sha256']]['base64'],validate=True);assert h(b)==r['sha256'] and len(b)==r['bytes'];return b
before=verify_program(data(x['graphs']['input_verified'])).as_dict();after=verify_program(data(x['graphs']['after_liveness'])).as_dict()
ident=lambda v,p:1+int(v.removeprefix(p)) if v.startswith(p) and v.removeprefix(p).isdigit() else (_ for _ in ()).throw(ValueError(v))
def row(kind,label,packet,desired):
 return {'kind':kind,'label':label,'packet_hex':packet.hex(),'packet_sha256':h(packet),'expected_hex':desired.hex(),'expected_sha256':h(desired),'expected_status':len(desired)}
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
def expected(fn):
 bs=fn['blocks'];n=sum(len(b['params']) for b in bs);es=[(b,j,e) for b in bs for j,e in enumerate(edges(b))];out=bytearray(pack(OUT,1,ident(fn['name'],'f'),n,len(bs),len(es)))
 for b in bs:
  out.extend(pack(ident(b['id'],'b'),len(b['params'])))
  for p in b['params']:out.extend(pack(ident(p['name'],'v'),TYPES[p['type']]))
 for b,j,e in es:
  vals={p['name']:TYPES[p['type']] for p in b['params']+[p for op in b['ops'] for p in op['out']]}
  out.extend(pack(ident(b['id'],'b'),j,ident(e['target'],'b'),len(e['args'])))
  for v in e['args']:out.extend(pack(ident(v,'v'),vals[v]))
 return bytes(out)
rows=[]
for old,new,r in zip(before['functions'],after['functions'],x['records']['liveness'],strict=True):
 fr,binding=build(old);assert fr==data(r['frame']);mask=data(r['native_result']);assert verify_native_witness(fr,mask,data(r['workspace']))
 a=actual_packet(old,fr,mask);b=expected(new);assert len(a)<=262144 and len(b)<=262144;rows.append(row('actual',old['name'],a,b))
assert len(rows)==126
# Format-only controls with explicit bounded typed masks. Existing original witness
# remains mandatory for the actual original graph; these are not semantic programs.
def syn(label,slots,mask,blocks,params,es,after_blocks,after_es,fn=1):
 arcs=[];frame=frame_pack(slots,[],arcs);res=pack(OUT_MAGIC,1,len(slots),sum(mask))+bytes(mask)
 a=packet(fn,len(slots),0,frame,res,blocks,params,es)
 b=bytearray(pack(OUT,1,fn,sum(mask),len(blocks),len(es)))
 for bid,ps in after_blocks:
  b.extend(pack(bid,len(ps)));b.extend(b''.join(pack(*q) for q in ps))
 for bid,arm,target,args in after_es:
  b.extend(pack(bid,arm,target,len(args)));b.extend(b''.join(pack(*q) for q in args))
 r=row('format-boundary',label,a,bytes(b));rows.append(r);return a,bytes(b)
minimal=syn('empty',[],[],[(1,0,0,0)],[],[],[(1,[])],[])
drop=syn('dead-scalar-edge',[(1,1),(1,0)],[1,0],[(1,0,1,1),(2,1,1,0)],[(1,1),(2,1)],[(1,0,2,1,[(1,1)])],[(1,[(1,1)]),(2,[])],[(1,0,2,[])])
resource=syn('retained-resource-edge',[(6,1),(6,0)],[1,1],[(1,0,1,1),(2,1,1,0)],[(2048,6),(2047,6)],[(1,0,2,1,[(2048,6)])],[(1,[(2048,6)]),(2,[(2047,6)])],[(1,0,2,[(2048,6)])])
branch=syn('two-ordered-arms',[(1,1),(1,0),(1,0)],[1,1,0],[(1,0,1,2),(2,1,1,0),(256,2,1,0)],[(1,1),(2,1),(3,1)],[(1,0,2,1,[(1,1)]),(1,1,3,1,[(1,1)])],[(1,[(1,1)]),(2,[(2,1)]),(256,[])],[(1,0,2,[(1,1)]),(1,1,256,[])],fn=126)
controls=[]
def refuse(label,a,cap=262144,work=4096,status=INVALID):
 controls.append({'label':label,'packet_hex':a.hex(),'packet_sha256':h(a),'output_capacity':cap,'workspace_capacity':work,'expected_status':status,'expected_untouched':True})
def word(a,offset,v):
 q=bytearray(a);struct.pack_into('<Q',q,offset,v);return bytes(q)
def byt(a,offset,v):
 q=bytearray(a);q[offset]=v;return bytes(q)
a=drop[0];frlen=struct.unpack_from('<Q',a,56)[0];mlen=struct.unpack_from('<Q',a,64)[0];r=80+frlen;b=r+mlen;pp=b+64;ep=pp+32
for off,vals,name in [(0,[0,MAGIC^1],'magic'),(8,[0,2],'version'),(16,[0,127],'function'),(24,[4097,2**64-1],'slots'),(32,[0,257],'blocks'),(40,[513],'edges'),(48,[2,2**64-1],'entry'),(56,[39,200001,2**64-1],'frame_size'),(64,[31,2**64-1],'mask_size'),(72,[1],'reserved'),(80,[0],'frame_magic'),(88,[2],'frame_version'),(96,[3],'frame_count'),(104,[32769],'uses_count'),(112,[32769],'arcs_count'),(120,[0,17],'param_type'),(128,[2],'entry_flag'),(r,[0],'mask_magic'),(r+8,[2],'mask_version'),(r+16,[3],'mask_count'),(r+24,[3,0],'mask_live_count'),(b,[0,257],'block_id'),(b+8,[1],'block_first'),(b+16,[17],'block_count'),(b+24,[3],'block_edges'),(b+32,[1],'block_repeat'),(pp,[0,2049],'param_slot'),(pp+8,[2],'param_type_mismatch'),(ep,[0,2],'edge_source'),(ep+8,[1],'edge_arm'),(ep+16,[0,3],'edge_target'),(ep+24,[0,17],'edge_count'),(ep+32,[0,2049],'edge_arg_slot'),(ep+40,[2],'edge_arg_type')]:
 for v in vals:refuse(name+'-'+str(v),word(a,off,v))
refuse('mask-bit-invalid',byt(a,r+32,2));refuse('root-dead-mask',word(byt(a,r+32,0),r+24,0))
a2=resource[0];r2=80+struct.unpack_from('<Q',a2,56)[0];refuse('resource-dead-mask',word(byt(a2,r2+33,0),r2+24,1))
for n in (0,1,183,len(a)-1):refuse('truncated-'+str(n),a[:n])
refuse('trailing-byte',a+b'\0');refuse('output-cap-over-max',a,262145,0);refuse('work-cap-over-max',a,4096,4097);refuse('insufficient-output',a,len(drop[1])-1,0,LIMIT)
corpus={'status':'SOURCE_ONLY_ORIGINAL_LIVENESS_MATERIALIZATION_CORPUS','input_graph_sha256':x['graphs']['input_verified']['sha256'],'after_liveness_sha256':x['graphs']['after_liveness']['sha256'],'actual_capture_gzip_sha256':h(z),'actual_rows':126,'rows':rows,'controls':controls}
b=json.dumps(corpus,sort_keys=True,separators=(',',':')).encode();gz=gzip.compress(b,compresslevel=9,mtime=0);(W/'CORPUS.json.gz').write_bytes(gz)
summary={'status':corpus['status'],'actual_rows':126,'synthetic_positive':len(rows)-126,'synthetic_refusals':len(controls),'actual_max_packet':max(len(bytes.fromhex(r['packet_hex'])) for r in rows[:126]),'actual_max_output':max(r['expected_status'] for r in rows[:126]),'corpus_raw_sha256':h(b),'corpus_gzip_sha256':h(gz),'native_execution':False}
(W/'CORPUS-SUMMARY.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n');print(json.dumps(summary,sort_keys=True))
