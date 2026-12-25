"""Independent actual native op-JSON fragment proof against frozen ordered raw Core."""
import argparse,ctypes,gzip,hashlib,json,runpy,struct
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
ordered=lambda v:json.dumps(v,separators=(',',':'),ensure_ascii=True).encode('ascii')
MAGIC=int.from_bytes(b'HIAOPJ01','little');RECORD=int.from_bytes(b'HIAOPO01','little')
INVALID=0xffffffff;LIMIT=0xfffffffe;GUARD=bytes(range(32))
CAP='f6917f1f6accc62b72b41cd4ba2a39211efe259b4c6f21e161c452d80c1554f3'
ROWS='f47fb0189e3bd44619220c3c11b5ac0d2a32133fec0c001f74b4f3921a662115'
CORE='12f2f4ef105f3ca1454a5a4d8664c1b97bd6a0020df1e6c3191cc68d7fa66b95'
B3='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96'
COLD='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
OBS='830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30'
def need(ok,m):
 if not ok:raise AssertionError(m)
def wire(record,key=0,ordinal=0):return struct.pack('<4Q',MAGIC,1,key,ordinal)+record
def record(emit,op,result,typ,args=(),attr=(0,0,0,0),block=1,hist=1):
 return struct.pack('<13Q',RECORD,1,emit,block,hist,op,result,typ,len(args),*attr)+b''.join(struct.pack('<2Q',*x) for x in args)
def frames(capture,replay,envelope,prior):
 raw=envelope['actual_raw_core_ordered_json'].encode('ascii');need(H(raw)==CORE and len(raw)==1434188,'frozen ordered Core')
 doc=json.loads(raw);need(ordered(doc)==raw,'exact ordered raw Core roundtrip')
 name_map={r['function']:r['name'] for r in envelope['actual_ordered_function_block_term_envelopes']}
 blocks={(f['name'],b['id']):b['ops'] for f in doc['functions'] for b in f['blocks']}
 all_ops={(f,b,i) for (f,b),ops in blocks.items() for i in range(len(ops))};seen=set()
 for (r,p,rec),x in zip(prior['frames'](capture,prior['OPS']),replay,strict=True):
  # Prior proof stored actual output hash; exact byte recovery is independently
  # bound to that real observed hash, not a replacement native execution.
  need(H(rec)==x['actual_output_sha256'] and H(p)==x['frame_sha256'] and r['coordinate']==x['coordinate'] and r['function']==x['function'] and r['block']==x['block'] and r['memo_ordinal']==x['memo_ordinal'],'prior actual native output identity')
  key=ordinal=0
  if r['reuse']:
   expected=b''
  else:
   coord=(name_map[r['function']],r['block'],r['before']['operation_count'])
   need(coord in all_ops and coord not in seen,'exact distinct original op coordinate');seen.add(coord)
   original=blocks[coord[:2]][coord[2]];need(original==r['raw_operation'] and tuple(original)==('op','args','out','attrs'),'independent original ordered operation')
   expected=ordered(original)
   if r['input_op']=='call':
    # Binding is the actual upstream memo event attribute spelling and opaque ID,
    # not the independently read original ordered Core expected output.
    need(len(r['ordered_attrs'])==len(r['ordered_attribute_ids'])==1,'single actual opaque call binding')
    k,v=r['ordered_attrs'][0];k2,kid,key=r['ordered_attribute_ids'][0]
    need(k==k2=='function' and kid==3 and v=='f'+str(int(v[1:])),'neutral opaque function spelling')
    ordinal=int(v[1:]);need(1<=ordinal<=125,'closed original ordinal')
  yield r,x,wire(rec,key,ordinal),expected
 need(seen==all_ops and len(seen)==8227,'all original operations exactly once')
def controls():
 def ok(name,p,expected,cap=513):return name,p,len(expected),expected,cap
 def bad(name,p,rc=INVALID,cap=513):return name,p,rc,b'',cap
 def const(v,t=1,k=1):
  return wire(record(1,1,3,t,attr=(2,k,0,v)))
 def exp_const(v,t='u64'):
  return ordered({'op':'const','args':[],'out':[{'name':'v2','type':t}],'attrs':{'value':v}})
 for v in (0,1,9,10,99,100,127,255,256,2047,2**32-1,2**32,10**19-1,10**19,2**64-1):
  yield ok('decimal-'+str(v),const(v),exp_const(v))
 for v in (0,1):yield ok('bool-'+str(v),const(v,5,2),exp_const(bool(v),'bool'))
 p=wire(record(0,0,1,1));yield ok('reuse-no-row-cap0',p,b'',0);yield ok('reuse-no-row-cap513',p,b'')
 p=const(2**64-1);e=exp_const(2**64-1);yield ok('exact-cap',p,e,len(e));yield bad('short-cap',p,LIMIT,len(e)-1);yield bad('zero-cap',p,LIMIT,0)
 p=wire(record(1,50,2048,1,[(2047,1),(1,2)]*8,(3,3,0,2048)),2048,125)
 e=ordered({'op':'call','args':['v2046','v0']*8,'out':[{'name':'v2047','type':'u64'}],'attrs':{'function':'f125'}})
 yield ok('max-arity-opaque-alias',p,e)
 p=wire(record(1,50,0,0,[(2048,7)],(3,3,0,3)),3,1)
 yield ok('no-result-call',p,ordered({'op':'call','args':['v2047'],'out':[],'attrs':{'function':'f1'}}))
 p=wire(record(1,26,3,1,[(1,2)],(1,3,0,1)))
 yield ok('mode-wrap',p,ordered({'op':'int.cast','args':['v0'],'out':[{'name':'v2','type':'u64'}],'attrs':{'mode':'wrap'}}))
 for name,p in [
  ('truncated',const(1)[:-1]),('trailing',const(1)+b'\0'),('wrong-envelope',b'WRONG!!!'+const(1)[8:]),
  ('wrong-record',const(1)[:32]+b'WRONG!!!'+const(1)[40:]),
  ('wrong-version',const(1)[:8]+struct.pack('<Q',2)+const(1)[16:]),
  ('invalid-emit',wire(record(2,1,3,1))),('reuse-result-zero',wire(record(0,0,0,1))),
  ('reuse-with-op',wire(record(0,1,1,1))),('reuse-with-args',wire(record(0,0,2,1,[(1,1)]))),
  ('reuse-with-attr',wire(record(0,0,1,1,attr=(1,3,0,1)))),('noncall-opaque-key',wire(record(1,1,3,1,attr=(2,1,0,1)),3,1)),
  ('call-id-mismatch',wire(record(1,50,3,1,attr=(3,3,0,3)),4,1)),('call-zero-ordinal',wire(record(1,50,3,1,attr=(3,3,0,3)),3,0)),
  ('call-too-large-ordinal',wire(record(1,50,3,1,attr=(3,3,0,3)),3,126)),('unknown-op',wire(record(1,2,3,1))),
  ('no-result-nonzero',wire(record(1,50,3,0,attr=(3,3,0,3)),3,1)),('typed-zero-result',wire(record(1,1,0,1,attr=(2,1,0,1)))),
  ('wrong-type',wire(record(1,1,3,17,attr=(2,1,0,1)))),('unknown-argument-type',wire(record(1,3,3,1,[(1,17)]))),
  ('future-argument',wire(record(1,3,3,1,[(3,1)]))),('arg-zero',wire(record(1,3,3,1,[(0,1)]))),
  ('signed-outside',wire(record(1,1,3,1,attr=(2,1,1,1)))),('const-missing-attr',wire(record(1,1,3,1))),
  ('bool-outside',const(2,5,2)),('const-wrong-bool-type',const(1,1,2)),('checked-mode-outside',wire(record(1,26,3,1,[(1,2)],(1,3,0,2)))),
  ('unexpected-ordinary-attr',wire(record(1,3,3,1,[(1,1)],(1,3,0,1)))),('result-overcap',wire(record(1,3,2049,1,[(1,1)]))),
  ('block-overcap',wire(record(1,1,3,1,attr=(2,1,0,1),block=257))),('history-overcap',wire(record(1,1,3,1,attr=(2,1,0,1),hist=2049)))]:yield bad(name,p)
def main():
 p=argparse.ArgumentParser()
 for n in ('compiler','cold','observer','source','capture','replay','envelope','prior-harness','output'):p.add_argument('--'+n,type=lambda x:Path(x).resolve(),required=True)
 a=p.parse_args();D=a.output;D.mkdir()
 from tools import qualify_hia_selfhost as build
 from tools.build_hia_json_preflight import admit_cold_build
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 for f,pin in ((a.compiler,B3),(a.cold,COLD),(a.observer,OBS)):need(H(f.read_bytes())==pin,'exact historical artifact')
 cr=gzip.decompress(a.capture.read_bytes());rr=gzip.decompress(a.replay.read_bytes());er=gzip.decompress(a.envelope.read_bytes())
 need(H(cr)==CAP and H(rr)==ROWS,'exact original ledger and actual prior native records')
 prior=runpy.run_path(str(a.prior_harness));capture,replay,envelope=map(json.loads,(cr,rr,er))
 admitted=admit_cold_build(a.compiler.read_bytes(),a.cold.read_bytes());need(len(admitted)==5418,'historical exact source admission')
 build.NATIVE_OBSERVER=a.observer;src=a.source.read_bytes()
 first,_=build.compile_stage(D,'first',a.compiler,src);second,_=build.compile_stage(D,'second',a.compiler,src,workspace_fill=255)
 image=first.read_bytes();need(image==second.read_bytes(),'two exact image builds')
 native=NativeHiaJsonImage(image,H(image));rows=[];cs=[];emit=0;reuse=0;encoded=[];maxrow=0
 def rx():
  need(ctypes.string_at(native._image_address,native._image_size)==image,'exact mapped image')
  found=[]
  for l in Path('/proc/self/maps').read_text().splitlines():
   lo,hi=(int(v,16) for v in l.split()[0].split('-'))
   if lo<=native._image_address and native._image_address+native._image_size<=hi:found.append(l.split()[1])
  need(len(found)==1 and found[0].startswith('r-x'),'actual RX mapping')
 def call(p,rc,e,cap=513):
  init=(p,b'\xa5'*cap,b'\x6b'*32);buf=[ctypes.create_string_buffer(GUARD+x+GUARD) for x in init];addr=[ctypes.addressof(x)+32 for x in buf]
  status=int(native._entry(addr[0],len(p),addr[1],cap,addr[2],32))
  actual=[bytes(x.raw[:-1]) for x in buf];need(all(x[:32]==GUARD and x[-32:]==GUARD for x in actual),'outer guard')
  s,o,w=(x[32:-32] for x in actual);need(s==p and w==init[2],'unchanged input/workspace');need(status==rc and o==e+b'\xa5'*(cap-len(e)),('exact output/canary',status,rc))
  return {'packet_sha256':H(p),'native_return':status,'actual_output_sha256':H(o[:len(e)]),'output_bytes':len(e),'output_cap':cap},o[:len(e)]
 rx()
 try:
  for r,x,p,e in frames(capture,replay,envelope,prior):
   y,b=call(p,len(e),e);y.update(coordinate=r['coordinate'],function=r['function'],block=r['block'],memo_ordinal=r['memo_ordinal'],prior_actual_record_sha256=x['actual_output_sha256']);rows.append(y)
   if r['reuse']:reuse+=1
   else:emit+=1;encoded.append(b);maxrow=max(maxrow,len(b))
  need((len(rows),emit,reuse,maxrow)==(9052,8227,825,159),'complete observed rows')
  for name,p,rc,e,cap in controls():
   y,b=call(p,rc,e,cap);y.update(case=name,packet_hex=p.hex(),expected_hex=e.hex());cs.append(y)
  rx()
 finally:native._mapping.close()
 raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(D/'ROWS.json.gz').write_bytes(gzip.compress(raw,mtime=0))
 out=b''.join(encoded);(D/'OP-ROWS.bin.gz').write_bytes(gzip.compress(out,mtime=0))
 report={'status':'PASS_NATIVE_ORIGINAL_ORDERED_OPERATION_JSON_FRAGMENT','source_sha256':H(src),'image_sha256':H(image),'two_builds_exact':True,'historical_admitted_sources':len(admitted),'original_capture_raw_sha256':H(cr),'prior_native_record_rows_sha256':H(rr),'original_envelope_raw_sha256':H(er),'ordered_raw_core_sha256':CORE,'actual_records':len(rows),'actual_emit_rows':emit,'actual_reuse_no_row':reuse,'maximum_actual_fragment_bytes':maxrow,'native_fragment_concat_bytes':len(out),'native_fragment_concat_sha256':H(out),'rows_raw_sha256':H(raw),'controls':cs,'all_guard_and_no_write_exact':True,'opaque_id_mapping_source':'actual original memo event relay binding, no runtime interpretation','memo_decision_recomputed':False,'default_changed':False,'matching_current_cold':False,'generated_program_execution':False}
 (D/'REPORT.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({**{k:v for k,v in report.items() if k!='controls'},'controls':len(cs)},sort_keys=True))
if __name__=='__main__':main()
