"""Independent offline exact binary frame/receipt and historical build custody check."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,struct,sys
from pathlib import Path
from collections import Counter
D=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest();raw=gzip.decompress((D/'REPORT.json.gz').read_bytes());r=json.loads(raw);build=json.loads((D/'built/BUILD.json').read_bytes());m=int.from_bytes(b'HIAEXP01','little');typ=(None,'u64','usize','u32','u8','bool','readbuf','mutbuf','buffer','chain','u16','i64','isize','i32','i8','i16','unit');ops=(None,'int.add.wrap','int.sub.wrap','int.mul.wrap','bit.and','bit.or','bit.xor','int.shl.checked','int.shr.checked','compare.eq','compare.ne','compare.lt','compare.le','compare.gt','compare.ge','buffer.len','buffer.load','buffer.store','buffer.load.u64.le','buffer.store.u64.le','buffer.fill_range','select','call');counts=Counter();sources=set();synthetic=0;casts=0
assert r['status']=='SCOPED_NATIVE_TYPED_AST_EXPRESSION_PLAN_PASS' and r['prior_native_five_stage_receipts_exact'] and not r['matching_current_cold'] and not r['runtime_effect_execution'] and not r['default_changed']
for e in r['actual_events']:
 p=bytes.fromhex(e['frame_hex']);q=bytes.fromhex(e['receipt_hex']);magic,k,selector,n,present,sn,rt,nlen,flags,name,*rows=struct.unpack('<9Q64s32Q',p);magic2,op,t,post,n2,*out=struct.unpack('<23Q',q)
 assert magic==magic2==m and n==n2==len(e['arg_ids_types']) and not any(rows[n:16]) and not any(rows[16+sn:]) and not any(out[n:]);assert [typ[v] for v in rows[:n]]==[a[1] for a in e['arg_ids_types']]
 assert [ops[op],typ[t],typ[post],[typ[v] for v in out[:n]]]==e['plan'];assert all(not v or v!=rows[i] for i,v in enumerate(out[:n]));casts+=sum(v!=0 for v in out[:n])+int(post!=0)
 if k==1:assert op==selector and t==rows[0] and not post and not any(out) and e['ast'].startswith('BinOp(')
 elif k==2:assert op==selector+8 and t==5 and flags==1 and not post and not any(out) and e['ast'].startswith('Compare(')
 else:
  assert k==3 and selector==flags==0 and nlen>0 and not any(name[nlen:]) and e['ast'].startswith('Call(');nm=name[:nlen].decode('ascii');intr={'length':15,'byte':16,'store':17,'load_word':18,'store_word':19,'fill_range':20,'choose':21};assert op==intr.get(nm,22)
  if op==22:assert present==1 and sn==n and rt==t and not post and out[:n]==[0 if rows[i]==rows[16+i] else rows[16+i] for i in range(n)]
 if e['scope']=='synthetic':synthetic+=1
 else:counts[ops[op]]+=1;sources.add(e['scope'])
assert sum(counts.values())==r['actual_author_queries']==4068 and synthetic==r['actual_synthetic_queries']==150 and counts==r['actual_op_counts'];assert len(sources)<=126
for e in r['raw_transactional_refusals']:
 assert e['status']==0xfffffffd and sha(b'\xa5'*e['capacity'])==e['output_sha256'] and sha(b'\x6b'*e['workspace'])==e['workspace_sha256']
assert len(r['raw_transactional_refusals'])==41
im=(D/'built/first.image.bin').read_bytes();assert im==(D/'built/repeat.image.bin').read_bytes() and sha(im)==r['image_sha256']==build['actual_image_sha256'];assert sha((D/'opplan.hepta').read_bytes())==r['source_sha256']==build['source_sha256'];assert r['current_support_sha256']==build['current_support_sha256']
for n in ('first','repeat'):
 assert (D/'built'/f'{n}.input.bin').read_bytes()==(D/'opplan.hepta').read_bytes();assert (D/'built'/f'{n}.output.bin').read_bytes()[:len(im)]==im;assert build[f'{n}_receipt']['produced_sha256']==sha(im)
print(json.dumps({'status':'INDEPENDENT_RAW_EXPRESSION_PLAN_READBACK_PASS','raw_report_sha256':sha(raw),'gzip_sha256':sha((D/'REPORT.json.gz').read_bytes()),'native_events':4068,'synthetic_events':150,'actual_author_functions_with_plan_queries':len(sources),'typed_cast_steps':casts,'raw_refusals':41,'source_sha256':r['source_sha256'],'image_sha256':r['image_sha256'],'prior_native_five_stage_receipts_exact':True},sort_keys=True))
