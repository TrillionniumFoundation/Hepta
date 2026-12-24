"""Raw verified typed Core graph framing and native result-only relay."""
from copy import deepcopy
import struct
MAGIC=int.from_bytes(b'HIAFWD01','little')
def edges(b):
 t=b['term'];return [t] if t['op']=='jump' else [t['then'],t['else']] if t['op']=='branch' else []
def _require(ok,reason):
 if not ok:raise ValueError("author forwarding frame: "+reason)
def frame(f):
 _require(0<len(f["blocks"])<=256,"block bounds")
 blocks=f['blocks'];ids=[b['id'] for b in blocks];lookup={n:i for i,n in enumerate(ids)};rows=[];edge_rows=[];names=[]
 for i,b in enumerate(blocks):
  _require(len(b['params'])<=16 and len(b['ops'])<=8192,'parameter/operation bounds')
  ns=[p['name'] for p in b['params']]+[p['name'] for op in b['ops'] for p in op['out']];_require(len(ns)<=2048,'local slot bounds');names.append(ns)
  es=edges(b);kind=len(es)
  rows.append((len(b['params']),len(ns),len(b['ops']),kind,len(edge_rows),kind))
  for e in es:
   _require(len(e['args'])<=16,'edge argument bounds');args=[ns.index(a)+1 for a in e['args']];edge_rows.append((i,lookup[e['target']],len(args),*args,*([0]*(16-len(args)))))
 n=len(rows);e=len(edge_rows);_require(0<n<=256 and e<=512 and all(len(x)==19 for x in edge_rows),"edge bounds")
 h=struct.pack('<8Q',MAGIC,n,e,lookup[f['entry']],0,0,0,0)
 return h+b''.join(struct.pack('<6Q',*x) for x in rows)+b''.join(struct.pack('<19Q',*x) for x in edge_rows),names,rows,edge_rows

def apply(f,names,rows,original,output):
 n=len(rows);ec=len(original);size=32+8*n+152*ec
 _require(len(output)==size,"result extent")
 magic,nn,ee,removed=struct.unpack_from('<4Q',output);_require((magic,nn,ee)==(MAGIC,n,ec),"result identity")
 active=struct.unpack_from('<'+'Q'*n,output,32);_require(all(x in (0,1) for x in active) and active[[b['id'] for b in f['blocks']].index(f['entry'])]==1 and sum(1-x for x in active)==removed,'active mask')
 # Structural witness guard only: native cannot remove operation/branch/entry,
 # or rewrite a non-edge. Host never chooses a forwarding candidate.
 _require(all(active[i] or (rows[i][2]==0 and rows[i][3]==1 and original[rows[i][4]][1]!=i) for i in range(n)),'non-forwarding block removal')
 out=deepcopy(f);base=32+8*n
 for i,b in enumerate(out['blocks']):
  if not active[i]:continue
  for k,edge in enumerate(edges(b)):
   j=rows[i][4]+k;source,target,argc,*args=struct.unpack_from('<19Q',output,base+152*j)
   _require(source==i and 0<=target<n and active[target] and argc==rows[target][0] and all(1<=v<=len(names[i]) for v in args[:argc]) and not any(args[argc:]),'retained edge geometry')
   if active[original[j][1]]:_require((source,target,argc,*args)==original[j],'unaltered active-target edge')
   edge['target']=f['blocks'][target]['id'];edge['args']=[names[i][v-1] for v in args[:argc]]
 out['blocks']=[b for i,b in enumerate(out['blocks']) if active[i]]
 return out,removed
