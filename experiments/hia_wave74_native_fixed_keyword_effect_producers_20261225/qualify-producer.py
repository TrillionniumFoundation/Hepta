"""One exact fixed original compiler keyword/effect producer first actual."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import gzip,hashlib,json,os,struct,sys
R,W,B,S,O=map(lambda x:Path(x).resolve(),sys.argv[1:6]);assert sys.version_info[:3]==(3,12,16) and not O.exists()
sys.path.insert(0,str(R))
from hepta.hia_author_cache_native import _invoke
from hepta.hia_json_preflight_native import NativeHiaJsonImage
H=lambda b:hashlib.sha256(b).hexdigest();pack=lambda o:json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
assert H((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
assert Path(sys.modules[_invoke.__module__].__file__).resolve()==R/'hepta/hia_author_cache_native.py' and Path(sys.modules[NativeHiaJsonImage.__module__].__file__).resolve()==R/'hepta/hia_json_preflight_native.py'
wraw=(W/'FROZEN-PRODUCER-CONTROLS.json').read_bytes();assert H(wraw)=='d7c3b8c7f9f46e2de57cabfc784924df93b00f278fbef5a30f4bbac010b44ada';f=json.loads(wraw)
kw=(W/'RAW-ORIGINAL-KEYWORD-TABLE.bin').read_bytes();em=(W/'RAW-ORIGINAL-EFFECT-MASK-TABLE.bin').read_bytes();pre=(W/'FIXED-ORIGINAL-KEYWORD-PRELUDE.bin').read_bytes();ef=(W/'FIXED-ORIGINAL-EFFECT-LITERAL.bin').read_bytes()
assert (H(kw),H(em),H(pre),H(ef))==('1923c337f68372fbbb8cabaf402c779fa74ddfd39509febbf0d65643d813bce0','05338c2762b863082d608b9f4ee92a2a312b7650702af759b36478075ec46c63','c459de05b90bca44e8d8b26af61abb34ae3b9ad9293602919196765bbf7109f3','74acd3cdc7f012ffc35308d5bdc9d88028c1a0b6665986813585a6af1468f87f')
M=int.from_bytes(b'HIATXP01','little')
def packet(mode):
 b=pre if mode==0 else ef;m=b''if mode==0 else em
 return struct.pack('<16Q',M,1,mode,103,48,len(kw),len(m)//16,16,len(m),len(b),*([0]*6))+kw+m+b
br=(B/'BUILD.json').read_bytes();built=json.loads(br);image=(B/'first.image.bin').read_bytes();src=S.read_bytes()
assert image==(B/'repeat.image.bin').read_bytes() and H(image)==built['actual_image_sha256'] and H(src)==built['source_sha256'] and built['matching_current_cold'] is False and built['development_only'] and built['new_source_absent_historical_cold']
assert built['original_full_historical_admit_cold_build_before_after'] and built['historical_full_source_map_count']==5418 and built['historical_full_source_map_sha256']=='e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c' and built['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and built['historical_cold_sha256']=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
assert built['comparison_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380' and built['comparison_support_files']==5557
def persist(p,b):
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
O.mkdir();obs=O/'ACTUAL-OBSERVATIONS.jsonl';owner=NativeHiaJsonImage(image,H(image));last=None;ordinal=0;actual=[];controls=[];bases={}
def observe(x):
 with obs.open('ab')as f:f.write(pack(x)+b'\n');f.flush();os.fsync(f.fileno())
def call(label,p,cap,work):
 global last,ordinal
 ordinal+=1;last=(label,p,cap,work,None,None,None)
 try:status,out,wk=_invoke(owner,image,p,cap,work)
 except BaseException as err:
  observe({'ordinal':ordinal,'label':label,'packet_sha256':H(p),'packet_bytes':len(p),'capacity':cap,'workspace':work,'invoke_returned':False,'error_type':type(err).__name__,'error':str(err)});raise
 last=(label,p,cap,work,status,out,wk)
 prefix=out[:status]if 0<=status<=len(out)else b''
 meta={'ordinal':ordinal,'label':label,'packet_sha256':H(p),'packet_bytes':len(p),'capacity':cap,'workspace':work,'invoke_returned':True,'native_status':status,'actual_output_sha256':H(prefix),'actual_full_output_sha256':H(out),'actual_workspace_sha256':H(wk),'actual_full_output_bytes':len(out),'actual_workspace_bytes':len(wk),'actual_output_tail_fill_exact':out[len(prefix):]==b'\xa5'*(len(out)-len(prefix)),'actual_workspace_fill_exact':wk==b'\x6b'*work,'original_guard_input_loaded_bytes_passed':True}
 observe(meta|{'actual_output_hex':prefix.hex()})
 assert len(out)==cap and wk==b'\x6b'*work
 return status,out,meta
try:
 owner._bind_manifest_source(H(src))
 for mode,x in enumerate(f['actual_original_packets']):
  p=packet(mode);bases[mode]=p
  assert x['mode']==mode and p==(W/f'AUTHENTIC-MODE{mode}-PACKET.bin').read_bytes() and H(p)==x['packet_sha256'] and len(p)==x['packet_bytes']
  cap=65600+17;status,out,m=call('mode:'+str(mode),p,cap,16)
  assert status>=64 and status<=cap and out[status:]==b'\xa5'*(cap-status)
  raw=out[:status];persist(O/f'ACTUAL-MODE{mode}.bin',raw)
  # Only now read independent expected body and original actual output witness.
  expected=(W/f'INDEPENDENT-EXPECTED-MODE{mode}.bin').read_bytes()
  assert raw==expected and H(raw)==x['expected_output_sha256'] and status==x['expected_output_bytes']
  magic,ver,mm,n,groups,count,z,z2=struct.unpack_from('<8Q',raw);assert (magic,ver,mm,n,groups,count,z,z2)==(M,1,mode,status-64,19 if mode==0 else 5,103 if mode==0 else 27,0,0)
  D=W.parent/'hia-wave72-native-fixed-source-transforms-prep/actual-original-pure-source-first';original=gzip.decompress((D/('ACTUAL-KEYWORD-PRODUCER.bin.gz'if mode==0 else 'ACTUAL-EFFECT-PRODUCER.bin.gz')).read_bytes());assert raw[64:]==original and H(original)==x['expected_body_sha256']
  actual.append(m|{'mode':mode,'actual_body_sha256':H(raw[64:]),'actual_body_bytes':n,'actual_group_count':groups,'actual_record_count':count})
 for x in f['controls']:
  p=bytearray(bases[x['mode']])
  for off,z in x['patches']:
   z=bytes.fromhex(z);p[off:off+len(z)]=z
  if x['cut']:del p[-x['cut']:]
  p=bytes(p)+bytes.fromhex(x['extra_hex']);assert H(p)==x['packet_sha256'] and len(p)==x['packet_bytes']
  status,out,m=call(x['label'],p,x['capacity'],x['workspace'])
  assert status==x['expected_status'] and H(out)==x['expected_full_output_sha256'] and m['actual_workspace_sha256']==x['expected_workspace_sha256']
  if x['positive']:assert H(out[:status])==x['expected_output_sha256'] and out[status:]==b'\xa5'*(len(out)-status)
  else:assert status==4294967293 and out==b'\xa5'*len(out)
  controls.append(m)
 assert len(actual)==2 and len(controls)==65 and ordinal==67
except BaseException as err:
 if last is not None:
  label,p,cap,work,status,out,wk=last;persist(O/'FIRST-FAILURE-PACKET.bin',p)
  if out is not None:persist(O/'FIRST-FAILURE-OUTPUT.bin',out);persist(O/'FIRST-FAILURE-WORKSPACE.bin',wk)
  persist(O/'FIRST-FAILURE.json',pack({'last_invocation_ordinal':ordinal,'last_invocation_label':label,'packet_sha256':H(p),'capacity':cap,'workspace':work,'native_status':status,'returned_buffers':out is not None,'error_type':type(err).__name__,'error':str(err)}))
 raise
finally:owner._mapping.close()
report={'status':'PASS_ACTUAL_DETACHED_FIXED_ORIGINAL_KEYWORD_EFFECT_TEXT_PRODUCERS','source_sha256':H(src),'image_sha256':H(image),'actual_build_report_sha256':H(br),'comparison_support_sha256':built['comparison_support_sha256'],'frozen_witness_sha256':H(wraw),'actual_modes':actual,'actual_controls':controls,'actual_immediate_observation_records':ordinal,'actual_observation_sha256':H(obs.read_bytes()),'native_live_source_assembly':False,'literal_components_still_fixed_raw_inputs':True,'legacy_true_untouched':True,'matching_current_cold':False,'default_changed':False}
raw=pack(report);persist(O/'REPORT.json.gz',gzip.compress(raw,mtime=0));print(json.dumps({'status':report['status'],'raw_sha256':H(raw),'gzip_sha256':H((O/'REPORT.json.gz').read_bytes()),'observations':ordinal},sort_keys=True))
