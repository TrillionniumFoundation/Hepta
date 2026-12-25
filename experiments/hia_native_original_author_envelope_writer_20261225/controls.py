"""Explicit bounded byte-fragment controls; no generated program execution."""
import struct
from schema import frame,LIMIT,TYPES
LAYOUT=int.from_bytes(b'HIALYO01','little')
def lraw(op,nxt,blocks,target,rows):
 return struct.pack('<7Q',LAYOUT,1,op,nxt,blocks,len(rows),target)+b''.join(struct.pack('<3Q',*r) for r in rows)
def mutate(p,pos,v):
 b=bytearray(p);struct.pack_into('<Q',b,pos,v);return bytes(b)
def ordered(x):
 import json
 return json.dumps(x,separators=(',',':'),ensure_ascii=True).encode('ascii')
def positives():
 # Existing type vocabulary and slot/label boundaries, not runtime behavior.
 params=tuple(lraw(2,0,0,0,[(0,i+1,t)]) for i,t in enumerate(TYPES.values()))
 expected=b'{"id":"b0","params":'+ordered([{'name':'v'+str(i),'type':t} for i,t in enumerate(TYPES)])+b',"ops":['
 yield 'all-existing-types-and-max-param-vector',frame('initial',ordinal=1,block=1,params=params),expected
 yield 'empty-entry',frame('initial',ordinal=1,block=1),b'{"id":"b0","params":[],"ops":['
 yield 'empty-fresh',frame('fresh',ordinal=1,a=lraw(3,1,2,2,[])),b'{"id":"b1","params":[],"ops":['
 yield 'max-numeric-block-and-slot',frame('fresh',ordinal=128,a=lraw(3,2049,256,256,[(512,2048,1)])),b'{"id":"b255","params":[{"name":"v2047","type":"u64"}],"ops":['
 yield 'empty-jump-args',frame('jump',ordinal=1,block=1,a=lraw(4,2,2,2,[])),b'],"term":{"op":"jump","target":"b1","args":[]}}'
 a=lraw(4,2049,256,256,[(1,2048,1),(2,2048,1)]);b=lraw(4,2049,256,1,[])
 yield 'paired-branch-preserve-alias-and-empty',frame('branch',ordinal=1,block=2,slot=1,typ=5,a=a,b=b),b'],"term":{"op":"branch","cond":"v0","then":{"target":"b255","args":["v2047","v2047"]},"else":{"target":"b0","args":[]}}}'
def negatives(actual_frames):
 samples={}
 for label,p,expected,op in actual_frames():
  k=struct.unpack_from('<Q',p,8)[0]
  if k not in samples:samples[k]=(p,expected)
  if k==1 and struct.unpack_from('<Q',p,72)[0]>0:samples[1]=(p,expected)
  if k==3 and struct.unpack_from('<Q',p,128+40)[0]>=2:samples[3]=(p,expected)
  if len(samples)==10 and struct.unpack_from('<Q',samples[1][0],72)[0]>0 and struct.unpack_from('<Q',samples[3][0],168)[0]>=2:break
 p,expected=samples[1];h=struct.unpack_from('<16Q',p);ha=128+h[6];ta=ha+h[7];pa=ta+40*h[8]
 def m(label,p,pos,v):return label,mutate(p,pos,v),1024,16
 for label,pos,v in [('magic',0,0),('mode',8,11),('reserved',112,1),('ordinal-zero',16,0),('source-cap',48,LIMIT+1),('token-count-cap',64,35),('param-count-cap',72,17),('header-magic',ha,0),('duplicate-token',ta+40,struct.unpack_from('<Q',p,ta)[0]),('token-span-outside',ta+16,((h[6]+1)<<32)),('B1-declared-count',ha+64+384*(h[2]-1)+64,17)]:
  yield m(label,p,pos,v)
 if h[9]:
  old=struct.unpack_from('<Q',p,pa+72)[0];yield m('function-param-type-mismatch',p,pa+72,1 if old!=1 else 2)
 q,expected3=samples[3]
 for label,pos,v in [('layout-magic',128,0),('layout-version',136,2),('layout-op',144,4),('fresh-target',176,0),('layout-slot-zero',192,0),('layout-type',200,17),('layout-key-zero',184,0),('duplicate-fresh-slot',216,struct.unpack_from('<Q',q,192)[0])]:
  yield m(label,q,pos,v)
 b,expectedb=samples[6];bh=struct.unpack_from('<16Q',b);other=128+bh[10]
 for label,pos,v in [('branch-cond-type',40,1),('branch-cond-zero',32,0),('branch-state-mismatch',other+24,1),('branch-source-outside',24,257),('branch-target-zero',128+48,0)]:
  yield m(label,b,pos,v)
 t,expectedt=samples[4]
 for label,pos,v in [('ret-action-kind',128+8,8),('ret-action-row',128+16,0),('ret-type-mismatch',40,5 if struct.unpack_from('<Q',t,40)[0]!=5 else 1)]:
  yield m(label,t,pos,v)
 yield 'truncated',q[:-1],1024,16
 yield 'trailing',q+b'\0',1024,16
 yield 'input-cap',q+b'\0'*LIMIT,1024,16
 for cap in (0,len(expected3)-1,LIMIT+1):yield 'capacity-'+str(cap),q,cap,16
 for work in (0,15,65):yield 'workspace-'+str(work),q,1024,work
