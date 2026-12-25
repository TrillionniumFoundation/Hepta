"""Freeze independent neutral final postfold op packet corpus from verified raw Core."""
import collections,gzip,hashlib,json,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from generate import MAGIC,OP_NAMES,TYPE_NAMES,CLOSED_OPS
H=lambda b:hashlib.sha256(b).hexdigest()
CANON=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
OPS={k:i+1 for i,k in enumerate(OP_NAMES)};TYPES={k:i+1 for i,k in enumerate(TYPE_NAMES)}
ALLOWED_ARGS={1,2,4,5,6,7};NOOUT={43,49,53}
CORE='9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e'
def need(ok,msg):
 if not ok:raise ValueError(msg)
def ident(s,prefix,limit):
 need(type(s) is str and s.startswith(prefix) and s[len(prefix):].isascii() and s[len(prefix):].isdigit() and s==prefix+str(int(s[len(prefix):])),'exact numeric label')
 n=int(s[len(prefix):])+1;need(1<=n<=limit,'label bound');return n
def wire(fn,block,ord,opcode,result,typ,args=(),key=0,kind=0,value=0,res=0):
 return struct.pack('<13Q',MAGIC,1,fn,block,ord,opcode,result,typ,len(args),key,kind,value,res)+b''.join(struct.pack('<2Q',*a) for a in args)
def pack(fn,block,ordinal,op,types):
 args=[(ident(x,'v',2048),TYPES[types[x]]) for x in op['args']];out=op['out'];need(len(out)<=1,'closed out arity')
 result,typ=(ident(out[0]['name'],'v',2048),TYPES[out[0]['type']]) if out else (0,0)
 attrs=op['attrs'];need(len(attrs)<=1,'closed attr arity');k=kind=v=0
 if attrs:
  key,value=next(iter(attrs.items()))
  if key=='value':need(type(value) is int and 0<=value<2**64,'final canonical integer');k,kind,v=2,1,value
  elif key=='mode':need(value=='wrap','final static wrap');k,kind,v=1,3,1
  elif key=='function':k,kind,v=3,3,ident(value,'f',126)-1
  else:raise ValueError('unfamiliar final attribute')
 return wire(ident(fn,'f',126),ident(block,'b',256),ordinal,OPS[op['op']],result,typ,args,k,kind,v)
def decode(packet):
 if not 104<=len(packet)<=360 or len(packet)%8:return None
 m,ver,fn,blk,ordinal,op,result,t,n,key,kind,value,res=struct.unpack_from('<13Q',packet)
 if (m,ver,res)!=(MAGIC,1,0) or not (1<=fn<=126 and 1<=blk<=256 and 1<=ordinal<=256):return None
 if n>16 or len(packet)!=104+16*n or not 1<=op<=len(OP_NAMES) or OP_NAMES[op-1] not in CLOSED_OPS:return None
 if op in NOOUT:
  if t or result:return None
 elif not (1<=t<=5 and 1<=result<=2048):return None
 args=list(struct.iter_unpack('<2Q',packet[104:]))
 if any(not 1<=slot<=2048 or typ not in ALLOWED_ARGS or result and slot>=result for slot,typ in args):return None
 attrs={}
 if op==50:
  if key!=3 or kind!=3 or not 1<=value<=125:return None
  attrs={'function':'f'+str(value)}
 elif op==26:
  if (key,kind,value,n)!=(1,3,1,1):return None
  attrs={'mode':'wrap'}
 elif op==1:
  if key!=2 or kind!=1 or n or not 1<=t<=4 or (t==3 and value>2**32-1) or (t==4 and value>255):return None
  attrs={'value':value}
 elif key or kind or value:return None
 return CANON({'args':['v'+str(s-1) for s,_ in args],'attrs':attrs,'op':OP_NAMES[op-1],'out':[{'name':'v'+str(result-1),'type':TYPE_NAMES[t-1]}] if t else []})
def record(label,p,e,offset=None,kind='actual'):
 return {'label':label,'kind':kind,'packet_hex':p.hex(),'packet_sha256':H(p),'expected_hex':e.hex(),'expected_sha256':H(e),'expected_bytes':len(e),'raw_fragment_offset':offset}
def controls():
 def const(v,t=1):return wire(1,1,1,1,3,t,key=2,kind=1,value=v)
 good=[]
 for v in (0,1,9,10,99,100,127,255,256,2047,2**32-1,2**32,10**19-1,10**19,2**64-1):good.append(('u64-'+str(v),const(v)))
 good.extend([('u32-max',const(2**32-1,3)),('u8-max',const(255,4)),('usize-max',const(2**64-1,2)),
  ('max-args-alias',wire(126,256,256,50,2048,1,[(2047,1),(1,7)]*8,3,3,125)),
  ('zero-args-call',wire(1,1,1,50,2048,1,(),3,3,1)),
  ('no-output-kind',wire(126,256,256,43,0,0,[(2048,7),(1,1),(2,4)])),
  ('cast-wrap',wire(1,1,1,26,3,1,[(1,2)],1,3,1))])
 positive=[]
 for label,p in good:
  e=decode(p);need(e is not None,'positive format');positive.append(record(label,p,e,None,'format-boundary'))
 bad=[]
 def refusal(label,p,cap=4096,work=32,rc=0xffffffff):
  need(decode(p) is None or cap>4096 or work>4096 or rc==0xfffffffe,'frozen refusal domain')
  bad.append({'label':label,'packet_hex':p.hex(),'packet_sha256':H(p),'output_capacity':cap,'workspace_capacity':work,'expected_status':rc,'expected_untouched':True})
 def mutate(p,i,v):b=bytearray(p);struct.pack_into('<Q',b,8*i,v);return bytes(b)
 base=good[-4][1];c=const(1)
 for name,i,vs in [('magic',0,[0,MAGIC^1]),('version',1,[0,2]),('function',2,[0,127]),('block',3,[0,257]),('op-ordinal',4,[0,257]),('opcode',5,[0,2,55]),('result',6,[0,2049]),('result-type',7,[0,6,16]),('argument-count',8,[17,2**64-1]),('attribute-key',9,[0,1,2]),('attribute-kind',10,[0,1,4]),('target-ordinal',11,[0,126]),('reserved',12,[1,2**64-1]),('argument-slot',13,[0,2048,2049]),('argument-type',14,[0,3,8,16])]:
  for v in vs:refusal(name+'-'+str(v),mutate(base,i,v))
 for name,p in [('u8-overflow',const(256,4)),('u32-overflow',const(2**32,3)),('bool-const-outside',const(1,5)),('const-with-args',wire(1,1,1,1,3,1,[(1,1)],2,1,1)),('const-wrong-kind',wire(1,1,1,1,3,1,(),2,2,1)),('mode-checked-outside',wire(1,1,1,26,3,1,[(1,1)],1,3,2)),('cast-no-args',wire(1,1,1,26,3,1,(),1,3,1)),('typed-store-outside',wire(1,1,1,43,3,1,[(1,7)])),('no-output-call-outside',wire(1,1,1,50,0,0,(),3,3,1)),('unexpected-attr',wire(1,1,1,3,3,1,[(1,1)],2,1,0)),('missing-call-attribute',wire(1,1,1,50,3,1,[(1,1)])),('truncated',base[:-1]),('trailing-word',c+b'\0'*8),('trailing-byte',c+b'\0'),('empty',b''),('short-header',c[:103])]:refusal(name,p)
 refusal('output-over-cap',c,4097);refusal('workspace-over-cap',c,4096,4097)
 for x in positive:
  p=bytes.fromhex(x['packet_hex']);e=bytes.fromhex(x['expected_hex'])
  for cap in (0,len(e)-1):refusal(x['label']+'-short-'+str(cap),p,cap,0,0xfffffffe)
 return positive,bad
def main(root,rawpath,output):
 root,rawpath,output=map(Path,(root,rawpath,output));sys.path.insert(0,str(root.resolve()))
 from hepta.hia_program import verify_program
 raw=gzip.decompress(rawpath.read_bytes());need(H(raw)==CORE and len(raw)==1170914,'exact final Core');doc=json.loads(raw);need(CANON(doc)==raw and verify_program(raw).canonical_bytes==raw,'original complete verifier and exact canonical wire')
 rows=[];counts=collections.Counter();attrs=collections.Counter();outtypes=collections.Counter();argtypes=collections.Counter();pos=0;recomposed=bytearray();blocks=0;typed=0;noout=0
 for f in doc['functions']:
  ty={v['name']:v['type'] for v in f['params']}
  for b in f['blocks']:
   for v in b['params']+[v for o in b['ops'] for v in o['out']]:
    if v['name'] in ty:need(ty[v['name']]==v['type'],'existing SSA typed identity')
    ty[v['name']]=v['type']
  for b in f['blocks']:
   blocks+=1;blockbytes=CANON(b);start=raw.find(blockbytes,pos);need(start>=pos,'exact original canonical block coordinate')
   local=start+len(b'{"id":'+CANON(b['id'])+b',"ops":[');need(raw[start:local]==b'{"id":'+CANON(b['id'])+b',"ops":[','exact canonical block prefix')
   for i,o in enumerate(b['ops'],1):
    want=CANON(o);need(raw[local:local+len(want)]==want,'exact original raw op byte coordinate')
    p=pack(f['name'],b['id'],i,o,ty);need(decode(p)==want,'independent neutral format reference')
    recomposed.extend(raw[pos:local]);recomposed.extend(want);pos=local+len(want);local=pos
    if i<len(b['ops']):need(raw[local:local+1]==b',','exact op row comma');local+=1
    else:need(raw[local:local+1]==b']','exact op list end')
    rows.append(record(f['name']+'/'+b['id']+'/'+str(i),p,want,pos-len(want)))
    counts[o['op']]+=1;attrs[str(tuple(o['attrs']))]+=1;argtypes.update(ty[a] for a in o['args'])
    if o['out']:typed+=1;outtypes.update(v['type'] for v in o['out'])
    else:noout+=1
 recomposed.extend(raw[pos:]);need(bytes(recomposed)==raw,'exact source-only original op recomposition')
 need((len(rows),blocks,len(doc['functions']),typed,noout)==(8057,1520,126,8020,37),'complete final original operation corpus')
 positive,bad=controls()
 report={'status':'SOURCE_ONLY_NEUTRAL_FINAL_OPERATION_CORPUS_NO_NATIVE_EXECUTION','input_final_core_sha256':H(raw),'input_final_core_bytes':len(raw),'full_original_public_verifier_canonical_exact':True,'actual_functions':126,'actual_blocks':1520,'actual_operation_rows':len(rows),'actual_typed_output_rows':typed,'actual_no_output_rows':noout,'actual_operation_counts':dict(counts),'actual_attribute_counts':dict(attrs),'actual_output_types':dict(outtypes),'actual_argument_types':dict(argtypes),'actual_fragment_bytes':sum(x['expected_bytes'] for x in rows),'max_actual_fragment_bytes':max(x['expected_bytes'] for x in rows),'max_actual_packet_bytes':max(len(bytes.fromhex(x['packet_hex'])) for x in rows),'exact_original_op_offsets_and_recomposition':True,'bounded_packet_bytes':360,'bounded_output_workspace_bytes':4096,'positive_format_controls':len(positive),'refusal_controls':len(bad),'rows':rows+positive,'controls':bad}
 b=CANON(report);z=gzip.compress(b,mtime=0);(output/'CORPUS.json.gz').write_bytes(z);small={k:v for k,v in report.items() if k not in ('rows','controls')};small.update(corpus_raw_sha256=H(b),corpus_gzip_sha256=H(z),corpus_gzip_bytes=len(z));(output/'CORPUS-SUMMARY.json').write_text(json.dumps(small,sort_keys=True,indent=2)+'\n');print(json.dumps(small,sort_keys=True))
if __name__=='__main__':main(*sys.argv[1:4])
