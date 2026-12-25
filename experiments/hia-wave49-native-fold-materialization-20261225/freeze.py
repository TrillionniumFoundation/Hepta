"""Bind neutral full original receipt inputs to independent actual after-fold graph."""
import base64,collections,gzip,hashlib,json,struct,sys
from pathlib import Path
from generate import MAGIC,OUT,FOLD,OP_NAMES,TYPE_NAMES,CLOSED_OPS
H=lambda b:hashlib.sha256(b).hexdigest()
Q=lambda *v:struct.pack('<'+'Q'*len(v),*v)
def tcode(x):return TYPE_NAMES.index(x)+1
def label(s):assert s[0]=='v' and str(int(s[1:]))==s[1:];return int(s[1:])+1
def slot(o):return (label(o['name']),tcode(o['type']))
def attrs(o):
 a=o['attrs']
 if not a:return (0,0,0)
 if set(a)=={'value'}:
  assert type(a['value']) is int and 0<=a['value']<2**64
  return (2,1,a['value'])
 if a=={'mode':'wrap'}:return (1,3,1)
 assert set(a)=={'function'} and 1<=int(a['function'][1:])<=125 and a['function']=='f'+str(int(a['function'][1:]))
 return (3,3,int(a['function'][1:]))
def termrefs(b):
 t=b['term'];k=t['op']
 if k=='ret':return t['values']
 if k=='jump':return t['args']
 if k=='branch':return [t['cond']]+t['then']['args']+t['else']['args']
 assert k=='trap';return []
def b64(x):return base64.b64encode(x).decode()
def main():
 root,source,output=map(Path,sys.argv[1:4]);sys.path.insert(0,str(root.resolve()))
 from hepta.hia_program import verify_program
 from hepta.hia_author_constant_fold_frame import frame
 z=source.read_bytes();raw=gzip.decompress(z)
 assert H(z)=='0f6f31e41778d2734960b01334087c0c8238d49a89f11d819a18143cae59cad1' and H(raw)=='1074c404c80a1e7d40a4bf153cf3bd7ad1e0174bbca562d75ee1e969ed4a059f'
 d=json.loads(raw)
 def data(r):
  b=base64.b64decode(d['actual_byte_objects'][r['sha256']]['base64'],validate=True);assert len(b)==r['bytes'] and H(b)==r['sha256'];return b
 before=data(d['graphs']['after_forwarding']);after=data(d['graphs']['after_fold'])
 assert verify_program(before).canonical_bytes==before and verify_program(after).canonical_bytes==after
 g,h=map(json.loads,(before,after));bm={(f['name'],b['id']):b for f in g['functions'] for b in f['blocks']};am={(f['name'],b['id']):b for f in h['functions'] for b in f['blocks']}
 assert bm.keys()==am.keys() and len(bm)==1520
 rows=[];counts=collections.Counter();seen=set();maxima=collections.Counter()
 for rec in d['records']['fold']:
  c=(rec['function'],rec['block']);assert c not in seen;seen.add(c)
  b,a=bm[c],am[c];f,r=data(rec['frame']),data(rec['native_result'])
  fresh,names,oldrows=frame(b);assert f==fresh
  _,np,nr,ns,nrefs,nt,z0,z1=struct.unpack_from('<8Q',f);assert z0==z1==0
  assert struct.unpack_from('<4Q',r)==(FOLD,nr,ns,nt)
  assert struct.unpack_from('<'+'Q'*(ns+1),r,32+16*nr)==tuple(range(ns+1))
  slots=b['params']+[v for o in b['ops'] for v in o['out']];assert [v['name'] for v in slots]==names
  types={v['name']:v for v in slots}
  metadata=b''.join(Q(*slot(v)) for v in slots)+b''.join(Q(OP_NAMES.index(o['op'])+1,*attrs(o)) for o in b['ops'])
  fn,bl=int(c[0][1:])+1,int(c[1][1:])+1
  p=Q(MAGIC,1,fn,bl,len(f),len(r),nr,ns)+f+r+metadata
  live=[]
  for i in range(nr):
   action,value=struct.unpack_from('<2Q',r,32+16*i);assert action in (0,1,3);counts[action]+=1
   if action!=3:live.append(i)
  assert len(live)==len(a['ops']) and b['params']==a['params'] and b['term']==a['term']
  # Expected values/args/attrs strictly from separate verified after-fold graph.
  e=Q(OUT,1,fn,bl,nr,len(live),nt,0)
  for i,o in zip(live,a['ops'],strict=True):
   assert o['op'] in CLOSED_OPS
   out=slot(o['out'][0]) if o['out'] else (0,0)
   e+=Q(i+1,OP_NAMES.index(o['op'])+1,*out,len(o['args']),*attrs(o))
   e+=b''.join(Q(*slot(types[v])) for v in o['args'])
  tr=termrefs(a);assert len(tr)==nt;e+=b''.join(Q(*slot(types[v])) for v in tr)
  rows.append({'function':c[0],'block':c[1],'ordinal':rec['ordinal'],'packet':b64(p),'expected':b64(e),'frame_sha256':H(f),'result_sha256':H(r),'packet_sha256':H(p),'expected_sha256':H(e)})
  for k,v in [('packet',len(p)),('output',len(e)),('rows',nr),('slots',ns),('refs',nrefs),('term',nt)]:maxima[k]=max(maxima[k],v)
 assert seen==bm.keys() and counts=={0:4568,1:3489,3:170}
 out={'schema':'HIAFMR01-frozen-original-fold-materialization-corpus-v1','capture_sha256':H(z),'before_graph_sha256':H(before),'after_graph_sha256':H(after),'counts':dict(counts),'maxima':dict(maxima),'rows':rows}
 raw=json.dumps(out,sort_keys=True,separators=(',',':')).encode();outz=gzip.compress(raw,mtime=0);output.write_bytes(outz)
 print(json.dumps({'gzip_sha256':H(outz),'raw_sha256':H(raw),'gzip_bytes':len(outz),'rows':len(rows),'input_ops':sum(counts.values()),'output_ops':counts[0]+counts[1],'counts':dict(counts),'maxima':dict(maxima)},sort_keys=True))
if __name__=='__main__':main()
