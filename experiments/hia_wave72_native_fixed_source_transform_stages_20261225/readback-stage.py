"""Independent fixed original text witness/readback; no project import or native calls."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import gzip,hashlib,json,struct,sys
W,B,S,O=map(lambda p:Path(p).resolve(),sys.argv[1:5]);D=W/'actual-original-pure-source-first';H=lambda b:hashlib.sha256(b).hexdigest()
assert sys.version_info[:3]==(3,12,16)
report=(D/'REPORT.json').read_bytes();assert H(report)=='a0af43967fb18bad026ea5f8dc2798e50d6808387c8ccfe19e01c6205aa36537';orig=json.loads(report)
raw=(D/'INDEPENDENT-TRACE-READBACK.json').read_bytes();assert H(raw)=='4a6269a58fcbbed340d2792e45feac4f1cf4199d2e83814ff841f790293d471f';wit=json.loads(raw)['actual_false']
def exact(meta):
 z=(D/meta['filename']).read_bytes();b=gzip.decompress(z);assert (len(z),H(z),len(b),H(b))==(meta['gzip_bytes'],meta['gzip_sha256'],meta['raw_bytes'],meta['raw_sha256']);return b
parts={k:exact(v)for k,v in orig['actual_raw_template_and_producer_parts'].items()}
trace=json.loads(exact(orig['actual_outputs']['false']['actual_trace']));template=parts['RAW-SOURCE-TEMPLATE.bin.gz'];body=parts['ACTUAL-KEYWORD-PRODUCER.bin.gz'];final=exact(orig['actual_outputs']['false']['actual_output'])
states={H(template):template}
for x in trace:
 b=x['text'].encode('ascii');assert H(b)==x['raw_sha256'] and len(b)==x['raw_bytes'];assert states.setdefault(H(b),b)==b
params=json.loads(parts['ACTUAL-PARAMETERS.json.gz']);table=b''.join(struct.pack('<2Q32s',v,len(k.encode('ascii')),k.encode('ascii'))for k,v in params['keyword_order']+params['numeric_constant_order'])
assert table==(W/'AUTHENTIC-KEYWORD-CONSTANT-TABLE.bin').read_bytes() and H(table)=='b796a0afb3c8709b0ea60a111ea0e1be45af4220e7f69e24468bf41e826661de'
fraw=(W/'FROZEN-STAGE-WITNESSES.json').read_bytes();assert H(fraw)=='f3403e51de71e0dee67eeaa9b3c468f12ed507d55ba04ae5a0f0fdf02d4304d2';f=json.loads(fraw)
z=(O/'REPORT.json.gz').read_bytes();raw=gzip.decompress(z);r=json.loads(raw)
assert r['status']=='PASS_ACTUAL_DETACHED_FIXED_ORIGINAL_FALSE_SOURCE_RULES' and r['frozen_witness_sha256']==H(fraw) and r['actual_table_sha256']==H(table) and r['actual_immediate_observation_records']==210 and r['comparison_support_sha256']=='81dadfa04e624305f6553b5e2934b107ec9c8032c27a73f9607d7da860fb5380'
br=(B/'BUILD.json').read_bytes();b=json.loads(br);image=(B/'first.image.bin').read_bytes();assert H(br)==r['actual_build_report_sha256'] and H(S.read_bytes())==r['source_sha256']==b['source_sha256'] and H(image)==r['image_sha256']==b['actual_image_sha256'] and image==(B/'repeat.image.bin').read_bytes()
assert b['first_receipt']['produced_sha256']==b['repeat_receipt']['produced_sha256']==H(image) and b['historical_cold_sha256']=='17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f' and b['historical_B3_sha256']=='b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96' and b['original_full_historical_admit_cold_build_before_after'] and b['historical_full_source_map_count']==5418 and b['historical_full_source_map_sha256']=='e975fbaab3644b71fd55c66c50aa93b61e484532fc1c4f710b6cac16ee2fb05c' and not b['matching_current_cold']
assert r['previous_native_output_is_only_selected_next_text'] and r['keyword_effect_producers_still_hosted'] and r['legacy_true_untouched'] and not r['native_live_source_construction'] and not r['matching_current_cold'] and not r['default_changed']
obs=O/'ACTUAL-OBSERVATIONS.jsonl.gz';assert H(obs.read_bytes())==r['actual_observation_gzip_sha256'] and not any(O.glob('FIRST-FAILURE*'))
M=int.from_bytes(b'HIASTX01','little')
def packet(i,p):
 v=body if i==0 else b''
 return struct.pack('<16Q',M,1,i,len(p),len(v),103,24,48,len(table),*([0]*7))+table+v+p
def row(line,meta,p,ordinal,label,cap,work,status,expected):
 x=json.loads(line);prefix=bytes.fromhex(x.pop('actual_output_hex'));assert prefix==expected
 assert status<=cap if status!=4294967293 else not prefix
 full=prefix+b'\xa5'*(cap-len(prefix))
 want={'ordinal':ordinal,'label':label,'packet_sha256':H(p),'packet_bytes':len(p),'capacity':cap,'workspace':work,'invoke_returned':True,'native_status':status,'actual_output_sha256':H(prefix),'actual_full_output_sha256':H(full),'actual_workspace_sha256':H(b'\x6b'*work),'actual_full_output_bytes':cap,'actual_workspace_bytes':work,'actual_output_tail_fill_exact':True,'actual_workspace_fill_exact':True,'original_guard_input_loaded_bytes_passed':True}
 assert x==want and all(meta[k]==v for k,v in want.items())
 return prefix
prev=template;changes=matches=0;actual_states=[];bases={};selected_outputs={};needed={x['base_stage']for x in f['controls']};assert len(r['actual_stages'])==173 and len(r['actual_controls'])==37
with gzip.open(obs,'rb') as inp:
 for i,(old,x,y)in enumerate(zip(wit['ordered_rule_witness'],f['stages'],r['actual_stages'],strict=True)):
  p=packet(i,prev);new=states[old['output_sha256']];expected=struct.pack('<8Q',M,1,i,i+1,len(new),old['matches'],int(i==172),0)+new
  assert H(prev)==old['input_sha256']==x['input_previous_text_sha256'] and H(p)==x['input_packet_sha256'] and len(p)==x['input_bytes'] and H(expected)==x['expected_native_output_sha256'] and len(expected)==x['expected_native_output_bytes'] and H(new)==x['expected_next_text_sha256'] and len(new)==x['expected_next_text_bytes'] and old['matches']==x['expected_matched_occurrences']
  raw=row(inp.readline(),y,p,i+1,'stage:'+str(i),131153,16,len(expected),expected)
  assert y['stage']==i and y['actual_prior_text_sha256']==H(prev) and y['next_text_sha256']==H(new) and y['next_text_bytes']==len(new) and y['actual_match_count']==old['matches'] and y['actual_text_changed']==(new!=prev)
  if i in needed:bases[i]=p;selected_outputs[i]=raw
  actual=raw[64:];changes+=int(actual!=prev);matches+=old['matches']
  if actual!=prev:actual_states.append(actual)
  prev=actual
 assert prev==final==(O/'ACTUAL-FINAL-FALSE.bin').read_bytes() and H(prev)==r['actual_final_source_sha256'];assert len(actual_states)==changes==r['actual_changed_states']==154 and matches==r['actual_total_matches']==709
 assert all(q==t['text'].encode('ascii')for q,t in zip(actual_states,trace,strict=True))
 for i,(x,y)in enumerate(zip(f['controls'],r['actual_controls'],strict=True),174):
  p=bytearray(bases[x['base_stage']])
  for off,h in x['patches']:
   b=bytes.fromhex(h);assert off+len(b)<=len(p);p[off:off+len(b)]=b
  if x['cut']:del p[-x['cut']:]
  p=bytes(p)+bytes.fromhex(x['extra_hex']);assert H(p)==x['packet_sha256'] and len(p)==x['packet_bytes']
  expected=selected_outputs[x['base_stage']]if x['positive']else b''
  row(inp.readline(),y,p,i,x['label'],x['capacity'],x['workspace'],x['expected_status'],expected)
  assert y['actual_full_output_sha256']==x['expected_full_output_sha256'] and y['actual_workspace_sha256']==x['expected_workspace_sha256']
  if x['positive']:assert H(expected)==x['expected_output_sha256'] and len(expected)==x['expected_status']
  else:assert x['expected_status']==4294967293
 assert not inp.read(1)
res={'status':'PASS_INDEPENDENT_ACTUAL_FIXED_SOURCE_TRANSFORM_READBACK','actual_report_raw_sha256':H(gzip.decompress(z)),'actual_report_gzip_sha256':H(z),'actual_observation_gzip_sha256':H(obs.read_bytes()),'all_173_actual_output_bytes_exact_original_trace_witness':True,'all_210_ordered_immediate_receipts_exact':True,'actual_changed_states':154,'actual_matched_occurrences':709,'actual_malformed':29,'actual_positive':8,'actual_final_false_source_sha256':H(prev),'legacy_true_unchanged':True,'keyword_effect_producers_still_hosted':True,'matching_current_cold':False,'native_live_source_construction':False,'default_changed':False}
(O/'INDEPENDENT-READBACK.json').write_text(json.dumps(res,sort_keys=True,indent=2)+'\n');print(json.dumps(res,sort_keys=True))
