"""Neutral metadata + exact captured native original receipt, expected independent later graph."""
import base64,gzip,hashlib,json,struct,sys,collections
from pathlib import Path
from generate import MAGIC,OUT,TYPES
H=lambda b:hashlib.sha256(b).hexdigest();Q=lambda *x:struct.pack('<'+'Q'*len(x),*x);enc=lambda b:base64.b64encode(b).decode()
W=Path(__file__).resolve().parent;ROOT=W.parent
root,output=map(Path,sys.argv[1:3]);sys.path.insert(0,str(root))
from hepta.hia_program import verify_program
from hepta.hia_author_forwarding_frame import frame,edges
z=(ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz').read_bytes();assert H(z)=='0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1'
raw=gzip.decompress(z);assert H(raw)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f';d=json.loads(raw)
def data(r):
 b=base64.b64decode(d['actual_byte_objects'][r['sha256']]['base64'],validate=True);assert len(b)==r['bytes'] and H(b)==r['sha256'];return b
b,a=[data(d['graphs'][k]) for k in ('after_liveness','after_forwarding')]
assert verify_program(b).canonical_bytes==b and verify_program(a).canonical_bytes==a
gm,hm=({f['name']:f for f in json.loads(x)['functions']} for x in (b,a))
def tag(v,p):
 assert v.startswith(p) and v==p+str(int(v[1:]));return int(v[1:])+1
def typed(x):return Q(tag(x['name'],'v'),TYPES.index(x['type'])+1)
rows=[];seen=set();counts=collections.Counter();maxima=collections.Counter()
for rec in d['records']['forward']:
 name=rec['function'];assert name not in seen;seen.add(name);f,g=gm[name],hm[name]
 fp,rp=data(rec['frame']),data(rec['native_result']);q,names,rs,oe=frame(f);assert q==fp
 blockmeta=[];slotmeta=[];oldblocks={}
 for i,bl in enumerate(f['blocks']):
  vs=bl['params']+[v for o in bl['ops'] for v in o['out']];assert [v['name'] for v in vs]==names[i]
  blockmeta.append(Q(tag(bl['id'],'b'),len(slotmeta),len(vs)));slotmeta.extend(typed(v) for v in vs)
  oldblocks[bl['id']]=bl
 ni=len(f['blocks']);no=len(g['blocks']);ec=sum(len(edges(bl)) for bl in g['blocks'])
 p=Q(MAGIC,1,tag(name,'f'),len(fp),len(rp),ni,len(slotmeta),0)+fp+rp+b''.join(blockmeta)+b''.join(slotmeta)
 # Expected active block IDs/arm coordinates/typed slot contents solely separate verified final graph.
 e=Q(OUT,1,tag(name,'f'),ni,no,ec,tag(g['entry'],'b'),0)
 for bl in g['blocks']:
  old=oldblocks[bl['id']]
  assert old['params']==bl['params'] and old['ops']==bl['ops'] and old['term']['op']==bl['term']['op']
  vs={v['name']:v for v in bl['params']+[v for o in bl['ops'] for v in o['out']]}
  es=edges(bl);e+=Q(tag(bl['id'],'b'),len(es))
  for arm,edge in enumerate(es,1):
   e+=Q(arm,tag(edge['target'],'b'),len(edge['args']))+b''.join(typed(vs[v]) for v in edge['args'])
 rows.append({'function':name,'packet':enc(p),'expected':enc(e),'packet_sha256':H(p),'expected_sha256':H(e),'frame_sha256':H(fp),'result_sha256':H(rp)})
 counts.update(input_blocks=ni,output_blocks=no,removed_blocks=ni-no,retained_edges=ec)
 for k,v in [('packet',len(p)),('output',len(e)),('slots',len(slotmeta))]:maxima[k]=max(maxima[k],v)
assert seen==gm.keys()==hm.keys() and len(rows)==126 and counts=={'input_blocks':1777,'output_blocks':1520,'removed_blocks':257,'retained_edges':1796}
out={'schema':'HIAFWM01-frozen-actual-original-forwarding-v1','capture_sha256':H(z),'before_graph_sha256':H(b),'after_graph_sha256':H(a),'rows':rows,'counts':dict(counts),'maxima':dict(maxima)}
raw=json.dumps(out,sort_keys=True,separators=(',',':')).encode();zz=gzip.compress(raw,mtime=0);output.write_bytes(zz)
print(json.dumps({'gzip_sha256':H(zz),'raw_sha256':H(raw),'gzip_bytes':len(zz),'functions':len(rows),'counts':dict(counts),'maxima':dict(maxima)},sort_keys=True))
