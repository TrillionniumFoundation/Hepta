"""Read existing cold journals only; native programs are never executed."""
import hashlib,importlib.util,json,pathlib,struct,time,types,zipfile
ROOT=pathlib.Path(__file__).resolve().parent
FROZEN=ROOT/'frozen_journal_reader.py'
READER_PIN='2c1352da0155689e598f73d7f95003aad5675747619aa1652100a5a2f837a462'
assert hashlib.sha256(FROZEN.read_bytes()).hexdigest()==READER_PIN
spec=importlib.util.spec_from_file_location('fixed_journal_reader',FROZEN)
reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
controls=reader.control_tests()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(raw):return {'bytes':len(raw),'sha256':sha(raw)}
def inner_clock(row,head):
 packet=(row.get('source_origin') or {}).get('native_byte_abi')
 if not packet or row['returncode']!=0:return None
 h=struct.unpack_from('<8Q',head)
 expected=24+packet['source_bytes']+packet['capacity']+packet['workspace_size']
 if h[1]!=expected:raise ValueError('native stdout complete extent differs')
 offset=64+h[3]
 if len(head)<offset+24:raise ValueError('native stdout clock header incomplete')
 magic,status,elapsed=struct.unpack_from('<8s2Q',head,offset)
 if magic!=b'HIAOBR02' or elapsed>row['elapsed_ns']:
  raise ValueError('native inner clock header/domain differs')
 return {'return_value':status,'elapsed_ns':elapsed,'image_sha256':packet['image_sha256'],
         'image_bytes':packet['image_bytes'],'source_sha256':packet['source_sha256'],
         'source_bytes':packet['source_bytes']}
def clock_controls():
 packet=dict(source_bytes=4,capacity=8,workspace_size=8,image_bytes=12,image_sha256='a'*64,source_sha256='b'*64)
 row={'returncode':0,'elapsed_ns':12345,'source_origin':{'native_byte_abi':packet}}
 raw=struct.pack('<8s7Q',b'HIAQRR01',44,0,128,0,0,0,0)+b'\0'*128+struct.pack('<8s2Q',b'HIAOBR02',7,6789)+b'x'*20
 assert inner_clock(row,raw)['elapsed_ns']==6789
 assert inner_clock(dict(row,returncode=-4),raw) is None
 for bad in (raw[:200],raw[:192]+b'badmagic'+raw[200:],raw[:8]+struct.pack('<Q',45)+raw[16:],raw[:208]+struct.pack('<Q',12346)+raw[216:]):
  try:inner_clock(row,bad)
  except (ValueError,struct.error):pass
  else:raise AssertionError('clock mutation admitted')
 return {'positive':2,'negative':4,'passed':True}
class TimedRecords(reader.Records):
 def finish_record(self):
  active=self.active
  observed_head=bytes(active['result_head']) if active['h'][2]==5 else None
  super().finish_record()
  if observed_head is not None:
   value=inner_clock(self.runs[-1],observed_head)
   if value is not None:self.runs[-1]['native_inner_clock']=value
analyze=types.FunctionType(reader.analyze.__code__,dict(reader.analyze.__globals__,Records=TimedRecords),reader.analyze.__name__,reader.analyze.__defaults__,reader.analyze.__closure__)
def signed(x):return x-(1<<64) if x>>63 else x
def owner(raw):
 assert 256<=len(raw)<=1048576 and raw[:8]==b'HIACOR01'
 w=struct.unpack_from('<32Q',raw)
 assert w[16]<=16384 and w[18]<=4096 and len(raw)==256+w[18]*48+w[16]*40
 assert w[6:8]==(180,3000000000) and w[5]==w[4]+180000000000
 assert w[19]>=w[4] and w[23]>=w[19] and w[20]==w[19]+3000000000
 assert w[25:32]==(4096,16384,65536,1,0,0,0)
 at=256;children=[]
 for i in range(w[18]):
  vals=struct.unpack_from('<6Q',raw,at);at+=48
  children.append(dict(zip(('pid','start_ticks','pgid','sid','ppid','flags'),vals)))
 events=[]
 for i in range(w[16]):
  kind,clock,pid,a,b=struct.unpack_from('<5Q',raw,at);at+=40
  assert kind in (1,2,3,4,5) and w[4]<=clock<=w[23]
  events.append({'kind':kind,'monotonic_ns':clock,'since_start_ns':clock-w[4],'pid':pid,'a':a,'b':signed(b) if kind==5 else b})
 assert at==len(raw)
 return dict(**pin(raw),header_words=list(w),status=w[1],returncode=signed(w[9]),work_ns=w[19]-w[4],
             cleanup_ns=w[23]-w[19],timed_out=bool(w[10]),echild=bool(w[13]),remaining=w[24],
             children=children,events=events,table_order='header, children, events')

ZIP=ROOT/'artifact.zip'
before=ZIP.stat()
h=hashlib.sha256()
with ZIP.open('rb') as f:
 while chunk:=f.read(1<<20):h.update(chunk)
assert before.st_size==409870008 and h.hexdigest()=='ddf257e0fee81bb0107d204e5d95cdd44d22960fa963084795537cf8a0ea349f'
report={'schema':'hepta.hia.91-original-cold-receipt-diagnostic.v1','qualification':False,'native_programs_executed':0,'reader':pin(FROZEN.read_bytes()),'reader_controls':controls,'clock_controls':clock_controls(),'artifact':{'bytes':before.st_size,'sha256':h.hexdigest()},'elapsed_sums_are_not_wall_time':True,'phases':[]}
began=time.monotonic()
def save():
 (ROOT/'ANALYSIS.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
with zipfile.ZipFile(ZIP) as z:
 names=z.namelist();assert len(names)==len(set(names))
 catalog_name='hia-formal-cold.native-cold/cold/source/docs/HIA_COLD_PLAN_CATALOG.json'
 cat_raw=z.read(catalog_name);catalog=json.loads(cat_raw)
 expected={p['id']:p for p in catalog};assert len(expected)==60
 report['catalog']=dict(member=catalog_name,**pin(cat_raw))
 report['source_identity']={'commit':'91bb753d88420e29250000c80e75b2e45da6d7c4','basis':'original exact-head CI outside observer plus independently read Git tree/catalog'}
 report['outside_observer']=json.loads(z.read('hia-formal-cold.native-cold.observer/build.json'))
 assert report['outside_observer']['source_head']==report['source_identity']['commit']
 import subprocess
 git=['git','--no-replace-objects','-C','/workspace/scratch/b1359c98bba6/hepta-decoder']
 assert subprocess.check_output(git+['show',report['source_identity']['commit']+':docs/HIA_COLD_PLAN_CATALOG.json'])==cat_raw
 report['source_identity']['tree']=subprocess.check_output(git+['rev-parse',report['source_identity']['commit']+'^{tree}'],text=True).strip()
 (ROOT/'HIA_COLD_PLAN_CATALOG.json').write_bytes(cat_raw)
 report['owners']={s:owner(z.read('hia-formal-cold.native-cold/'+s+'/process-owner.receipt')) for s in ('toolchain','cold')}
 report['tools']={n:pin(z.read(n)) for n in names if '/toolchain/roots/' in n}
 report['physical_archives']=[n for n in names if '/cold/qualification/' in n and n.endswith('.hiaqar')]
 entries=[i for i in z.infolist() if i.filename.endswith('/evidence.hiaqj')]
 order=['base','reference-signed','reference-scalar-casts','original-signed','modified-signed','original-scalar-casts','modified-scalar-casts']
 entries.sort(key=lambda i:(0 if '/cold/' in i.filename else 1,order.index(i.filename.split('/')[-2]) if i.filename.split('/')[-2] in order else len(order),i.filename))
 report['physical_cold_journals']=sum('/cold/' in i.filename for i in entries)
 report['physical_toolchain_journals']=sum('/toolchain/' in i.filename for i in entries)
 save()
 print(json.dumps({'owners':{s:{k:v[k] for k in ('work_ns','cleanup_ns','returncode','timed_out','echild','remaining')} for s,v in report['owners'].items()},'cold_journals':report['physical_cold_journals'],'archives':len(report['physical_archives'])}),flush=True)
 for info in entries:
  phase=info.filename.split('/')[-2];scope='cold' if '/cold/' in info.filename else 'toolchain'
  start=time.monotonic();raw=z.read(info);assert len(raw)==info.file_size
  row={'phase':phase,'scope':scope,'member':info.filename}
  try:
   row.update(analyze(raw))
   if scope=='cold':
    row['expected_node_count']=expected[phase]['node_count']
    row['complete_expected_records']=row['diagnostic_complete'] and row['complete_records']==row['expected_node_count']
  except Exception as error:
   row.update(diagnostic_error=type(error).__name__+': '+str(error),diagnostic_complete=False,physical_bytes=len(raw),physical_sha256=sha(raw))
  runs=row.pop('runs',[])
  runraw=(json.dumps(runs,sort_keys=True,separators=(',',':'))+'\n').encode()
  runname=scope+'-'+phase+'-runs.json';(ROOT/runname).write_bytes(runraw);row['runs_file']=dict(name=runname,**pin(runraw))
  groups={}
  for run in runs:
   clock=run.get('native_inner_clock')
   if clock is None:continue
   key=clock['image_sha256'];g=groups.setdefault(key,{'calls':0,'native_elapsed_ns':0,'outer_elapsed_ns':0,'image_bytes':clock['image_bytes']})
   g['calls']+=1;g['native_elapsed_ns']+=clock['elapsed_ns'];g['outer_elapsed_ns']+=run['elapsed_ns']
  row['native_image_groups']=dict(sorted(groups.items(),key=lambda kv:kv[1]['native_elapsed_ns'],reverse=True))
  row['complete_native_inner_elapsed_ns']=sum(g['native_elapsed_ns'] for g in groups.values())
  row['analysis_seconds']=time.monotonic()-start
  report['phases'].append(row);save()
  print(json.dumps({k:row[k] for k in ('phase','scope','complete_records','expected_node_count','complete_run_records','complete_target_elapsed_ns','complete_native_inner_elapsed_ns','diagnostic_complete','complete_expected_records','partial_record','partial_physical_chunk','diagnostic_error') if k in row}),flush=True)
after=ZIP.stat();assert (before.st_dev,before.st_ino,before.st_size,before.st_mtime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)
report['input_unchanged']=True;report['analysis_seconds']=time.monotonic()-began;report['completed']=True;save()
print(json.dumps({'completed':True,'analysis_seconds':report['analysis_seconds']}),flush=True)

