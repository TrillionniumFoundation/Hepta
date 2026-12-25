"""One detached fixed false source transformation chain after reviewed approval."""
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
D=W/'actual-original-pure-source-first';wraw=(W/'FROZEN-STAGE-WITNESSES.json').read_bytes();assert H(wraw)=='f3403e51de71e0dee67eeaa9b3c468f12ed507d55ba04ae5a0f0fdf02d4304d2';w=json.loads(wraw)
table=(W/'AUTHENTIC-KEYWORD-CONSTANT-TABLE.bin').read_bytes();assert H(table)=='b796a0afb3c8709b0ea60a111ea0e1be45af4220e7f69e24468bf41e826661de' and len(table)==6096
def source(f,sha):
 b=gzip.decompress((D/f).read_bytes());assert H(b)==sha;return b
prev=source('RAW-SOURCE-TEMPLATE.bin.gz','762382a2becccafec6c2e96baecd1edfa697248453ac854a26a413b8057a026e');body=source('ACTUAL-KEYWORD-PRODUCER.bin.gz','ca9eb99769e0be65562297fc4138ec16288fff591c712bc411db4bfa789cfd89')
assert len(prev)==101031 and len(body)==8716
prm=json.loads(source('ACTUAL-PARAMETERS.json.gz','cd0208275d30ca3581ea53fb09c32a920682f06620b648473c3911d09312b7aa'))
assert b''.join(struct.pack('<2Q32s',v,len(k.encode('ascii')),k.encode('ascii'))for k,v in prm['keyword_order']+prm['numeric_constant_order'])==table
br=(B/'BUILD.json').read_bytes();built=json.loads(br);image=(B/'first.image.bin').read_bytes();src=S.read_bytes()
assert image==(B/'repeat.image.bin').read_bytes() and H(image)==built['actual_image_sha256'] and H(src)==built['source_sha256'] and built['matching_current_cold'] is False and built['development_only'] and built['new_source_absent_historical_cold']
assert built['original_full_historical_admit_cold_build_before_after'] and built['historical_full_source_map_count']==5418 and built['historical_full_source_map_sha256']=='e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c' and built['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and built['historical_cold_sha256']=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f'
assert built['comparison_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380' and built['comparison_support_files']==5557
M=int.from_bytes(b'HIASTX01','little')
def packet(stage,text):
 b=body if stage==0 else b''
 return struct.pack('<16Q',M,1,stage,len(text),len(b),103,24,48,6096,*([0]*7))+table+b+text
def persist(p,b):
 with p.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
O.mkdir();obs=O/'ACTUAL-OBSERVATIONS.jsonl.gz';owner=NativeHiaJsonImage(image,H(image));last=None;ordinal=0;stages=[];controls=[];bases={};changes=0;matches=0
def observe(x):
 z=gzip.compress(pack(x)+b'\n',mtime=0)
 with obs.open('ab')as f:f.write(z);f.flush();os.fsync(f.fileno())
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
 needed={x['base_stage']for x in w['controls']}
 for i,x in enumerate(w['stages']):
  p=packet(i,prev);assert x['stage']==i and H(prev)==x['input_previous_text_sha256'] and H(p)==x['input_packet_sha256'] and len(p)==x['input_bytes']
  if i in needed:bases[i]=p
  cap=131136+17;status,out,m=call('stage:'+str(i),p,cap,16)
  assert status>=64 and status<=cap and out[status:]==b'\xa5'*(cap-status)
  raw=out[:status];magic,ver,stage,nxt,n,count,final,z=struct.unpack_from('<8Q',raw);assert (magic,ver,stage,nxt,n,final,z)==(M,1,i,i+1,status-64,int(i==172),0)
  new=raw[64:];assert H(raw)==x['expected_native_output_sha256'] and status==x['expected_native_output_bytes'] and H(new)==x['expected_next_text_sha256'] and n==x['expected_next_text_bytes'] and count==x['expected_matched_occurrences']
  changes+=int(new!=prev);matches+=count
  stages.append(m|{'stage':i,'next_text_sha256':H(new),'next_text_bytes':len(new),'actual_match_count':count,'actual_text_changed':new!=prev,'actual_prior_text_sha256':H(prev)})
  prev=new # solely actual prior native result; never witness bytes.
 assert len(stages)==173 and changes==154 and matches==709 and H(prev)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
 persist(O/'ACTUAL-FINAL-FALSE.bin',prev)
 for x in w['controls']:
  p=bytearray(bases[x['base_stage']])
  for off,z in x['patches']:
   z=bytes.fromhex(z);p[off:off+len(z)]=z
  if x['cut']:del p[-x['cut']:]
  p=bytes(p)+bytes.fromhex(x['extra_hex']);assert H(p)==x['packet_sha256'] and len(p)==x['packet_bytes']
  status,out,m=call(x['label'],p,x['capacity'],x['workspace'])
  assert status==x['expected_status'] and H(out)==x['expected_full_output_sha256'] and m['actual_workspace_sha256']==x['expected_workspace_sha256']
  if x['positive']:assert H(out[:status])==x['expected_output_sha256'] and out[status:]==b'\xa5'*(len(out)-status)
  else:assert status==4294967293 and out==b'\xa5'*len(out)
  controls.append(m)
 assert len(controls)==37 and ordinal==210
except BaseException as err:
 if last is not None:
  label,p,cap,work,status,out,wk=last;persist(O/'FIRST-FAILURE-PACKET.bin',p)
  if out is not None:persist(O/'FIRST-FAILURE-OUTPUT.bin',out);persist(O/'FIRST-FAILURE-WORKSPACE.bin',wk)
  persist(O/'FIRST-FAILURE.json',pack({'last_invocation_ordinal':ordinal,'last_invocation_label':label,'packet_sha256':H(p),'capacity':cap,'workspace':work,'native_status':status,'returned_buffers':out is not None,'error_type':type(err).__name__,'error':str(err)}))
 raise
finally:owner._mapping.close()
report={'status':'PASS_ACTUAL_DETACHED_FIXED_ORIGINAL_FALSE_SOURCE_RULES','source_sha256':H(src),'image_sha256':H(image),'actual_build_report_sha256':H(br),'comparison_support_sha256':built['comparison_support_sha256'],'frozen_witness_sha256':H(wraw),'actual_table_sha256':H(table),'actual_stages':stages,'actual_controls':controls,'actual_immediate_observation_records':ordinal,'actual_observation_gzip_sha256':H(obs.read_bytes()),'actual_changed_states':changes,'actual_total_matches':matches,'actual_final_source_sha256':H(prev),'previous_native_output_is_only_selected_next_text':True,'keyword_effect_producers_still_hosted':True,'legacy_true_untouched':True,'native_live_source_construction':False,'matching_current_cold':False,'default_changed':False}
raw=pack(report);persist(O/'REPORT.json.gz',gzip.compress(raw,mtime=0));print(json.dumps({'status':report['status'],'raw_sha256':H(raw),'gzip_sha256':H((O/'REPORT.json.gz').read_bytes()),'observations':ordinal},sort_keys=True))
