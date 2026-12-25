"""Counterfactual pure descriptor/state controls, not runtime branch tests."""
import struct
from schema import frame,LIMIT
def mutate(p,idx,value):
 p=bytearray(p);struct.pack_into('<Q',p,8*idx,value);return bytes(p)
def offset(p):
 h=struct.unpack_from('<16Q',p);ta=128+h[5];ma=ta+40*h[6];sa=ma+384*h[7];ca=sa+128*h[8];ga=ca+32*h[9];fa=ga+h[10];ea=fa+h[11];return h,ta,ma,sa,ca,ga,fa,ea
def patch_flag(p,id,value):
 h,ta,ma,sa,ca,ga,fa,ea=offset(p);b=bytearray(p);b[fa+id-1]=value;return bytes(b)
def event(q,action):return next(v for v in q.r['actual_visits'] if v['action']==action)
def from_visit(q,v,env=None,term=None,mode=1):
 state=v['before'] if mode==1 else v['while_continuation']['state']
 return frame(q.structs[v['function']],q.r['native_function_headers'][v['function']]['ordinal'],v['statement_ref']['row'],state['terminated'] if term is None else term,state['ordered_env'] if env is None else env,mode)
def positives(q):
 # Raw counterfactual termination and flag inputs; original trace labels not transmitted.
 v=event(q,'WHILE');p=from_visit(q,v,term=True,mode=2)
 yield 'terminal-while-continuation',p,'WHILE_DONE',[]
 v=event(q,'IF_ASSIGN_SELECT');base=from_visit(q,v);id=q.r['actual_global_totality_queries'][v['classifier_queries'][0]]['node']
 yield 'assign-arm-totality-false',patch_flag(base,id,0),'IF_BRANCH',[(id,False)]
 v=event(q,'IF_RETURN_SELECT');base=from_visit(q,v);ids=[q.r['actual_global_totality_queries'][j]['node'] for j in v['classifier_queries']]
 yield 'return-first-false-short-circuit',patch_flag(base,ids[0],0),'IF_BRANCH',[(ids[0],False)]
 yield 'return-second-false',patch_flag(base,ids[1],0),'IF_BRANCH',[(ids[0],True),(ids[1],False)]
 v=event(q,'IF_GUARD_HELPER');base=from_visit(q,v);h,ta,ma,sa,ca,ga,fa,ea=offset(base)
 # Replace guard signature's first declared annotation with its own u64 return token:
 # a syntactically valid counterfactual header row, explicit expected ordinary branch.
 raw=bytearray(base);guard=None
 for j in range(h[7]):
  p=ma+384*j;t=struct.unpack_from('<Q',base,p+8)[0]
  for i in range(h[6]):
   tid,a,b,c,x=struct.unpack_from('<5Q',base,ta+40*i)
   if tid==t and base[128+(b&0xffffffff):128+(b>>32)]==b'guard_failure':guard=p
 assert guard is not None
 struct.pack_into('<Q',raw,guard+136,struct.unpack_from('<Q',base,guard+16)[0])
 yield 'guard-signature-mismatch',bytes(raw),'IF_BRANCH',[]
 # A stopped valid IF row must not query any totality predicate.
 yield 'terminated-if',mutate(base,4,1),'STOP',[]
def negatives(q):
 v=event(q,'IF_RETURN_SELECT');p=from_visit(q,v);h,ta,ma,sa,ca,ga,fa,ea=offset(p)
 def m(label,idx,value):return (label,mutate(p,idx,value),145,16)
 for x in [('magic',0,0),('mode',1,3),('function-zero',2,0),('statement-zero',3,0),('term-domain',4,2),('source-over-cap',5,LIMIT+1),('token-count-zero',6,0),('module-over-cap',7,129),('statement-over-cap',8,513),('catalog-over-cap',9,513),('flag-over-cap',11,24577),('env-over-cap',12,257),('reserved',14,1),('resume-nonwhile',1,2)]:
  yield m(*x)
 def at(label,pos,value):
  b=bytearray(p);struct.pack_into('<Q',b,pos,value);return label,bytes(b),145,16
 yield at('duplicate-token',ta+40,struct.unpack_from('<Q',p,ta)[0])
 yield at('duplicate-catalog',ca+32,struct.unpack_from('<Q',p,ca)[0])
 yield at('graph-root-outside',ga+16,129)
 yield at('graph-child-count',ga+64+40,18)
 yield at('bad-statement-kind',sa,0)
 b=bytearray(p);b[fa]=3;yield 'bad-totality-flag',bytes(b),145,16
 yield 'truncate',p[:-1],145,16
 yield 'trailing',p+b'\0',145,16
 yield 'input-cap',p+b'\0'*LIMIT,145,16
 for cap in (0,127,LIMIT+1):yield 'capacity-'+str(cap),p,cap,16
 for work in (0,15,65):yield 'workspace-'+str(work),p,145,work
