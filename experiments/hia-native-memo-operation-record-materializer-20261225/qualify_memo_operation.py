"""Prospective historical B3 exact numeric operation-record replay."""
import argparse,ctypes,gzip,hashlib,json,struct
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
CAP='f6917f1f6accc62b72b41cd4ba2a39211efe259b4c6f21e161c452d80c1554f3'
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBS='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
MAGIC=int.from_bytes(b'HIAOPR01','little');OUT=int.from_bytes(b'HIAOPO01','little');MEMO=int.from_bytes(b'HIACCH01','little')
INVALID=0xffffffff;LIMIT=INVALID-1;GUARD=bytes(range(32))
OP_NAMES=('const','int.add.checked','int.add.wrap','int.sub.checked','int.sub.wrap','int.mul.checked','int.mul.wrap','int.div.checked','int.rem.checked','int.shl.checked','int.shr.checked','bit.and','bit.or','bit.xor','bit.not','int.neg.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','bool.not','bool.and','bool.or','int.cast','select','buffer.new','buffer.try_new','buffer.len','chain.empty','chain.try_push','chain.pop','chain.is_empty','chain.head_read','chain.head_mut','borrow.read','borrow.mut','loan.end','owner.move','owner.drop','buffer.load','buffer.store','buffer.fill','buffer.copy','buffer.move_within','buffer.swap','buffer.copy_range','buffer.fill_range','call','buffer.load.u64.le','buffer.load.u64.be','buffer.store.u64.le','buffer.store.u64.be')
OPS={k:i+1 for i,k in enumerate(OP_NAMES)}
TYPES={k:i+1 for i,k in enumerate(('u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit'))}
def need(v,m):
 if not v:raise AssertionError(m)
def slot(name):
 need(type(name) is str and name.startswith('v') and name=='v'+str(int(name[1:])),'exact captured SSA')
 return int(name[1:])+1
def wire(nxt,hist,row,receipt):
 return struct.pack('<4Q',MAGIC,1,nxt,hist)+row+receipt
def answer(emit,block,hist,opcode,result,typ,args,attr=(0,0,0,0)):
 return struct.pack('<13Q',OUT,1,emit,block,hist,opcode,result,typ,len(args),*attr)+b''.join(struct.pack('<2Q',*v) for v in args)
def frames(data,ops):
 for r in data['actual_events']:
  # Input is exact captured prior native row and receipt, not observed raw op.
  row=bytes.fromhex(r['actual_memo_row_hex']);receipt=bytes.fromhex(r['actual_memo_receipt_hex'])
  need(H(receipt)==r['actual_memo_receipt_sha256'],'actual prior native receipt digest')
  hist=r['memo_ordinal']+1;block=int(r['block'][1:])+1
  packet=wire(r['before']['serial']+1,hist,row,receipt)
  raw=r['raw_operation']
  if raw is None:
   need(r['reuse'] and r['after']==r['before'],'captured original reuse no operation')
   name,t=r['result'];expected=answer(0,block,hist,0,slot(name),TYPES[t],[])
  else:
   need(not r['reuse'] and r['after']['operation_count']==r['before']['operation_count']+1,'captured original emitted op')
   # Expected is derived from independently joined actual raw Core op, not
   # reconstructed numeric memo row. Typed arg labels bound by observed type.
   args=[(slot(name),TYPES[t]) for name,(original,t) in zip(raw['args'],r['typed_args'],strict=True) if name==original]
   need(len(args)==len(raw['args']),'captured exact raw arg order/type')
   if raw['out']:
    need(len(raw['out'])==1,'one original output')
    v=raw['out'][0];result,typ=slot(v['name']),TYPES[v['type']]
   else:result=typ=0
   attrs=list(raw['attrs'].items());need(len(attrs)<=1,'closed actual attribute count')
   attr=(0,0,0,0)
   if attrs:
    key,value=attrs[0]
    if key=='value':
     need(type(value) in (bool,int) and value>=0,'actual static captured literal')
     attr=(2,2 if type(value) is bool else 1,0,int(value))
    else:
     need(len(r['ordered_attribute_ids'])==1 and r['ordered_attribute_ids'][0][0]==key and type(value) is str,'captured actual raw opaque attr')
     _,kid,vid=r['ordered_attribute_ids'][0];attr=(kid,3,0,vid)
   expected=answer(1,block,hist,ops[raw['op']],result,typ,args,attr)
  yield r,packet,expected
def mkrow(c,block,op,t,args=(),attr=(),ck=0,sign=0,val=0,reserved=0):
 a=[(slot<<8)|typ for slot,typ in args];p=list(attr)
 return struct.pack('<42Q',c,block,op,t,len(args),len(p)//4,ck,sign,val,reserved,*a,*([0]*(16-len(a))),*p,*([0]*(16-len(p))))
def syn():
 def pkt(row,nxt=3,hist=1,reuse=0,result=3,receipt_hist=None,magic=MEMO):
  return wire(nxt,hist,row,struct.pack('<4Q',magic,reuse,result,hist if receipt_hist is None else receipt_hist))
 def ok(name,p,e,cap=377):return name,p,len(e),e,cap
 def bad(name,p,rc=INVALID,cap=377):return name,p,rc,b'',cap
 const=mkrow(1,1,1,1,ck=1,val=(1<<64)-1);p=pkt(const);e=answer(1,1,1,1,3,1,[],(2,1,0,(1<<64)-1))
 yield ok('constant-max-u64',p,e);yield ok('constant-exact-output',p,e,len(e));yield bad('output-short',p,LIMIT,len(e)-1);yield bad('output-zero',p,LIMIT,0)
 yield ok('reuse-constant',pkt(const,reuse=1,result=1),answer(0,1,1,0,1,1,[]))
 for v in (0,1):yield ok('static-bool-'+str(v),pkt(mkrow(1,1,1,5,ck=2,val=v)),answer(1,1,1,1,3,5,[],(2,2,0,v)))
 args=[(2,1),(1,1),(2,1)]
 row=mkrow(0,2,3,1,args);yield ok('alias-order',pkt(row),answer(1,2,1,3,3,1,args))
 yield ok('alias-reuse',pkt(row,reuse=1,result=2),answer(0,2,1,0,2,1,[]))
 for t in range(1,17):
  row=mkrow(0,1,3,t,[(1,t)]);yield ok('typed-slot-'+str(t),pkt(row),answer(1,1,1,3,3,t,[(1,t)]))
 args=[(2047,1)]*16;row=mkrow(0,256,3,1,args)
 yield ok('max-args-block-slot-history',pkt(row,nxt=2048,hist=2048,result=2048),answer(1,256,2048,3,2048,1,args))
 row=mkrow(0,1,26,1,[(1,3)],(1,3,0,1));yield ok('cast-wrap',pkt(row),answer(1,1,1,26,3,1,[(1,3)],(1,3,0,1)))
 row=mkrow(0,1,26,1,[(1,3)],(1,3,0,2));yield ok('cast-checked-neutral',pkt(row),answer(1,1,1,26,3,1,[(1,3)],(1,3,0,2)))
 row=mkrow(0,1,50,1,[(1,3)],(3,3,0,2048));yield ok('call-opaque-id',pkt(row),answer(1,1,1,50,3,1,[(1,3)],(3,3,0,2048)))
 row=mkrow(0,1,50,0,[(1,3)],(3,3,0,3));yield ok('no-result-opaque-call',pkt(row,result=0),answer(1,1,1,50,0,0,[(1,3)],(3,3,0,3)))
 for name,p in [
  ('reuse-new-result',pkt(const,reuse=1,result=3)),('reuse-zero-result',pkt(const,reuse=1,result=0)),
  ('emit-wrong-result',pkt(const,result=1)),('invalid-action',pkt(const,reuse=2)),
  ('receipt-history-mismatch',pkt(const,receipt_hist=2)),('wrong-receipt-magic',pkt(const,magic=1)),
  ('bad-constant-kind',pkt(mkrow(1,1,1,1,ck=3,val=1))),
  ('signed-constant-outside-scope',pkt(mkrow(1,1,1,1,ck=1,sign=1,val=1))),
  ('bool-value-outside-domain',pkt(mkrow(1,1,1,5,ck=2,val=2))),
  ('ordinary-literal-fields',pkt(mkrow(0,1,3,1,ck=1,val=1))),
  ('future-arg',pkt(mkrow(0,1,3,1,[(3,1)]))),
  ('wrong-arg-type',pkt(mkrow(0,1,3,1,[(1,17)]))),
  ('unexpected-attr',pkt(mkrow(0,1,3,1,[(1,1)],(1,3,0,1)))),
  ('missing-cast-attr',pkt(mkrow(0,1,26,1,[(1,1)]))),
  ('wrong-cast-attr',pkt(mkrow(0,1,26,1,[(1,1)],(3,3,0,3)))),
  ('call-wrong-string-id',pkt(mkrow(0,1,50,1,[],(3,3,0,2)))),
  ('call-no-result-reuse',pkt(mkrow(0,1,50,0,[],(3,3,0,3)),reuse=1,result=1)),
  ('call-no-result-nonzero',pkt(mkrow(0,1,50,0,[],(3,3,0,3)),result=3)),
  ('reserved-row',pkt(mkrow(0,1,3,1,[(1,1)],reserved=8))),
  ('arg-padding',pkt(const)[:112]+struct.pack('<Q',257)+pkt(const)[120:]),
  ('attr-padding',pkt(const)[:240]+struct.pack('<Q',1)+pkt(const)[248:]),
  ('truncated',pkt(const)[:-1]),('trailing',pkt(const)+b'\0'),('wrong-magic',b'WRONG!!!'+pkt(const)[8:])]:yield bad(name,p)
 # Counts checked before fixed array scans; malformed overcap never writes.
 yield bad('argument-count-over16',pkt(const)[:64]+struct.pack('<Q',17)+pkt(const)[72:],LIMIT)
 yield bad('attribute-count-over1',pkt(const)[:72]+struct.pack('<Q',2)+pkt(const)[80:],LIMIT)
def main():
 p=argparse.ArgumentParser()
 for n in ('compiler','cold','observer','source','capture','output'):p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
 a=p.parse_args();D=a.output;D.mkdir()
 from tools import qualify_hia_selfhost as build
 from tools.build_hia_json_preflight import admit_cold_build
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS)):need(H(f.read_bytes())==pin,'exact historical artifact')
 raw=gzip.decompress(a.capture.read_bytes());need(H(raw)==CAP,'exact observed original complete memo ledger')
 data=json.loads(raw);admitted=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());need(len(admitted)==5418,'historical source admission')
 build.NATIVE_OBSERVER=a.observer;src=a.source.read_bytes()
 first,_=build.compile_stage(D,'first',a.compiler,src);second,_=build.compile_stage(D,'second',a.compiler,src,workspace_fill=255)
 image=first.read_bytes();need(image==second.read_bytes(),'two identical actual images')
 native=NativeHiaJsonImage(image,H(image));rows=[];controls=[];counts={};shapes={}
 def rx():
  need(ctypes.string_at(native._image_address,native._image_size)==image,'exact mapped image')
  found=[]
  for l in Path('/proc/self/maps').read_text().splitlines():
   lo,hi=(int(v,16) for v in l.split()[0].split('-'))
   if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(l.split()[1])
  need(len(found)==1 and found[0].startswith('r-x'),'actual RX mapping')
 def call(p,rc,e,cap=377):
  initial=(p,b'\xa5'*cap,b'\x6b'*32)
  b=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in initial];addr=[ctypes.addressof(x)+32 for x in b]
  status=int(native._entry(addr[0],len(p),addr[1],cap,addr[2],32))
  actual=[bytes(x.raw[:-1]) for x in b];need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guard')
  s,o,w=(x[32:-32] for x in actual);need(s==p and w==initial[2],'unchanged input/workspace')
  need(status==rc and o==e+b'\xa5'*(cap-len(e)),('exact output/canary',status,rc))
  return {'frame_sha256':H(p),'actual_output_sha256':H(e),'native_return':status,'output_cap':cap}
 rx()
 try:
  for r,p,e in frames(data,OPS):
   x=call(p,len(e),e);x.update({'coordinate':r['coordinate'],'function':r['function'],'block':r['block'],'memo_ordinal':r['memo_ordinal']});rows.append(x)
   k='reuse-no-row' if r['reuse'] else 'emit-typed' if r['result'] is not None else 'emit-no-output';counts[k]=counts.get(k,0)+1
   if r['raw_operation'] is not None:
    k=str(tuple(r['raw_operation']['attrs']));shapes[k]=shapes.get(k,0)+1
  need(counts==data['actual_event_counts'] and shapes==data['attribute_shape_counts'] and len(rows)==9052,'complete original captured materialization rows and attributes')
  for name,p,rc,e,cap in syn():
   x=call(p,rc,e,cap);x.update({'case':name,'packet_hex':p.hex(),'expected_hex':e.hex()});controls.append(x)
  rx()
 finally:native._mapping.close()
 b=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(D/'ROWS.json.gz').write_bytes(gzip.compress(b,mtime=0))
 report={'status':'PASS_NATIVE_MEMO_NUMERIC_OPERATION_RECORD_REPLAY','counts':counts,'attribute_shapes':shapes,'original_capture_raw_sha256':CAP,'rows_raw_sha256':H(b),
 'source_sha256':H(src),'image_sha256':H(image),'historical_admitted_sources':len(admitted),'two_builds_exact':True,'controls':controls,
 'complete_actual_original_operations_joined':8227,'memo_reuse_decision_recomputed':False,'all_guard_and_no_write_exact':True,
 'live_materializer_integration_tested':False,'default_changed':False,'matching_current_cold':False,'generated_program_execution':False}
 (D/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({**{k:v for k,v in report.items() if k!='controls'},'controls':len(controls)},sort_keys=True))
if __name__=='__main__':main()
