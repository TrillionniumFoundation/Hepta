from pathlib import Path
import collections,struct,base64,gzip,json,hashlib,sys
H=lambda b:hashlib.sha256(b).hexdigest()
W=Path(__file__).resolve().parent;ROOT=W.parent
root=Path('/tmp/hia-wave41-immutable-byte-author-joint/source')
sys.path.insert(0,str(root))
from hepta.hia_program import verify_program
from hepta.hia_author_forwarding_frame import frame,apply,edges,MAGIC
z=(ROOT/'hia-wave48-native-transform-materialization-capture/ACTUAL-CAPTURE.json.gz').read_bytes();raw=gzip.decompress(z)
assert H(z)=='0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1' and H(raw)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f'
d=json.loads(raw)
def data(r):
 x=base64.b64decode(d['actual_byte_objects'][r['sha256']]['base64'],validate=True);assert len(x)==r['bytes'] and H(x)==r['sha256'];return x
b,a=[data(d['graphs'][k]) for k in ('after_liveness','after_forwarding')]
assert verify_program(b).canonical_bytes==b and verify_program(a).canonical_bytes==a
before,after=map(json.loads,(b,a));bm={f['name']:f for f in before['functions']};am={f['name']:f for f in after['functions']}
assert bm.keys()==am.keys()
counts=collections.Counter();maxima=collections.Counter();types=collections.Counter();seen=set();details=[]
for r in d['records']['forward']:
 name=r['function'];assert name not in seen;seen.add(name);f,g=bm[name],am[name]
 p,v=data(r['frame']),data(r['native_result']);q,names,rows,orig=frame(f);assert p==q
 result,removed=apply(f,names,rows,orig,v);assert result==g
 _,n,ec,er=struct.unpack_from('<4Q',v);assert (n,ec,er)==(len(rows),len(orig),removed)
 mask=struct.unpack_from('<'+'Q'*n,v,32);base=32+8*n
 counts.update(functions=1,input_blocks=n,output_blocks=n-removed,removed_blocks=removed,input_edges=ec)
 ids=[b['id'] for b in f['blocks']];gids=[b['id'] for b in g['blocks']];assert gids==[bid for i,bid in enumerate(ids) if mask[i]]
 for i,block in enumerate(f['blocks']):
  slots=block['params']+[v for o in block['ops'] for v in o['out']]
  assert [v['name'] for v in slots]==names[i]
  types.update(x['type'] for x in slots)
  maxima['local_slots']=max(maxima['local_slots'],len(slots))
  maxima['raw_block_id']=max(maxima['raw_block_id'],int(block['id'][1:]))
  maxima['raw_ssa_id']=max(maxima['raw_ssa_id'],max((int(v['name'][1:]) for v in slots),default=0))
  if not mask[i]:continue
  for k,edge in enumerate(edges(block)):
   j=rows[i][4]+k;src,target,argc,*args=struct.unpack_from('<19Q',v,base+152*j)
   old=orig[j];assert src==i
   counts['retained_edges']+=1
   if target!=old[1]:counts['rewritten_targets']+=1
   if (argc,args)!=(old[2],list(old[3:])):counts['rewritten_arguments']+=1
   if tuple((src,target,argc,*args))==old:counts['unchanged_edges']+=1
   else:counts['rewritten_edges']+=1
   counts['retained_argument_slots']+=argc
   counts['original_retained_edge_arg_slots']+=old[2]
  # all retained non-edge fields unaffected by original materializer
 for k,sz in [('frame',len(p)),('result',len(v)),('blocks',n),('edges',ec),('total_slots',sum(len(x) for x in names))]:maxima[k]=max(maxima[k],sz)
 details.append({'function':name,'input_blocks':n,'removed_blocks':removed,'input_edges':ec,'frame_sha256':H(p),'result_sha256':H(v)})
assert seen==bm.keys()
counts['removed_source_edges']=counts['input_edges']-counts['retained_edges']
out={'status':'ACTUAL_ORIGINAL_FORWARDING_FRAME_RESULT_GRAPH_AUDIT','capture_sha256':H(z),'before_graph_sha256':H(b),'after_graph_sha256':H(a),'all_original_frame_reconstruction_exact':True,'all_original_apply_full_graph_exact':True,'all_original_graph_verifier_exact':True,'counts':dict(counts),'maxima':dict(maxima),'slot_types':dict(types),'functions':details}
(W/'AUDIT.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in out.items() if k!='functions'},sort_keys=True))
