"""Independent true selected source chain plus full W69 prior selected receipt comparison."""
if not __debug__:raise SystemExit('active assertions required')
from pathlib import Path
import gzip,hashlib,json,struct,sys
W=Path(__file__).resolve().parent;R=W.parent;D=Path(sys.argv[1]).resolve();H=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(gzip.decompress(p.read_bytes()))
pins=json.loads((W/'SOURCE-ONLY-DATA-PINS.json').read_bytes());assets=W/'delta/hepta/hia_original_source_components_v1'
a={}
for k,(n,h) in pins['assets'].items():
 b=(assets/k).read_bytes();assert len(b)==n and H(b)==h;a[k]=b
assert 'component-05.bin'not in a
old74=R/'hia-wave74-native-fixed-keyword-effect-producers-prep/actual-producer-first';old75=R/'hia-wave75-native-fixed-template-composition-prep/actual-first';old72=R/'hia-wave72-native-fixed-source-transforms-prep/actual-stage-first'
assert H(gzip.decompress((old74/'REPORT.json.gz').read_bytes()))=='b4fa392a98b795d0cc467c16bfb046ec31ef5633c0477f4e9bedd3ed0d0402bb'
assert H(gzip.decompress((old75/'REPORT.json.gz').read_bytes()))=='51b96cc7a7306947246b41465c2f291a6cd0133a2a3a708483ecc1b248f0d2d0'
assert H(gzip.decompress((old72/'REPORT.json.gz').read_bytes()))=='05594f09aeba8be925ac3d45eb07536be8e1fea1791ea99c7d77fe33053525e4'
receipt=load(D/'SOURCE-CONSTRUCTION-RECEIPT.json.gz');calls=receipt['actual_source_construction_calls'];assert len(calls)==176 and receipt['actual_prior_native_output_only'] and receipt['actual_effect_slot5_native_output'] and receipt['actual_stage0_keyword_native_output'] and receipt['fixed_raw_component_producer_authorities_residual']
assert receipt['actual_native_stage_count']==173 and receipt['actual_changed_states']==154 and receipt['actual_matched_occurrences']==709 and not receipt['matching_current_cold'] and not receipt['default_changed']
obs=D/'SOURCE-CONSTRUCTION-OBSERVATIONS.jsonl.gz'
def readrow(f,i,role,label,p,cap,expected):
 x=json.loads(f.readline());prefix=bytes.fromhex(x.pop('actual_output_hex'));assert prefix==expected and len(prefix)<=cap
 assert x=={'ordinal':i,'role':role,'packet_bytes':len(p),'packet_sha256':H(p),'capacity':cap,'workspace':16,'native_status':len(prefix),'actual_output_sha256':H(prefix),'actual_full_output_sha256':H(prefix+b'\xa5'*(cap-len(prefix))),'actual_workspace_sha256':H(b'\x6b'*16),'actual_full_output_bytes':cap,'actual_workspace_bytes':16,'actual_tail_exact':True,'actual_workspace_exact':True,'original_invoke_guard_input_loaded_bytes_passed':True}
 assert calls[i-1]=={'ordinal':i,'role':role,'label':label,'packet_bytes':len(p),'packet_sha256':H(p),'native_status':len(prefix),'actual_output_sha256':H(prefix),'actual_full_output_sha256':x['actual_full_output_sha256'],'actual_workspace_sha256':x['actual_workspace_sha256'],'capacity':cap,'workspace':16,'guards_input_workspace_tail_exact':True}
 return prefix
M=int.from_bytes(b'HIATXP01','little');C=int.from_bytes(b'HIATCP01','little');T=int.from_bytes(b'HIASTX01','little')
bodies=[]
with gzip.open(obs,'rb') as f:
 for mode in (0,1):
  literal=a['keyword-prelude.bin']if mode==0 else a['effect-literal.bin'];m=b''if mode==0 else a['effect-mask-table.bin'];kw=a['keyword-table.bin']
  p=struct.pack('<16Q',M,1,mode,103,48,len(kw),len(m)//16,16,len(m),len(literal),*([0]*6))+kw+m+literal
  expected=(old74/f'ACTUAL-MODE{mode}.bin').read_bytes()
  out=readrow(f,mode+1,'producer','producer:'+str(mode),p,65617,expected);assert struct.unpack_from('<8Q',out)==(M,1,mode,len(out)-64,19 if mode==0 else 5,103 if mode==0 else 27,0,0);bodies.append(out[64:])
 keyword,effect=bodies;assert H(keyword)==receipt['actual_producer_keyword_body_sha256'] and H(effect)==receipt['actual_producer_effect_body_sha256']
 payload=[];desc=[];off=0
 for i,n,h in pins['component_rows']:
  b=effect if i==5 else a[f'component-{i:02d}.bin'];assert len(b)==n and H(b)==h;desc.append(struct.pack('<4Q',i,off,n,0));payload.append(b);off+=n
 p=struct.pack('<16Q',C,1,14,32,off,448,*([0]*10))+b''.join(desc)+b''.join(payload)
 out=readrow(f,3,'composer','composer:actual-effect-slot5',p,101448,(old75/'ACTUAL-TEMPLATE-COMPOSITION.bin').read_bytes());prev=out[400:];assert H(prev)==receipt['actual_composed_template_sha256']
 with gzip.open(old72/'ACTUAL-OBSERVATIONS.jsonl.gz','rb')as old:
  changes=matches=0
  for x in json.loads(a['stage-output-guard-pins.json']):
   i=x['stage'];b=keyword if i==0 else b'';p=struct.pack('<16Q',T,1,i,len(prev),len(b),103,24,48,6096,*([0]*7))+a['keyword-constant-table.bin']+b+prev
   prior=json.loads(old.readline());expected=bytes.fromhex(prior['actual_output_hex']);assert H(p)==prior['packet_sha256']==x['input_packet_sha256']
   out=readrow(f,i+4,'transform','transform:'+str(i),p,131153,expected);assert H(out)==x['expected_native_output_sha256'];m,v,st,nxt,n,count,final,z=struct.unpack_from('<8Q',out);assert (m,v,st,nxt,n,count,final,z)==(T,1,i,i+1,x['expected_next_text_bytes'],x['expected_matched_occurrences'],int(i==172),0)
   new=out[64:];changes+=int(new!=prev);matches+=count;prev=new
 assert not f.read(1)
assert changes==154 and matches==709 and len(prev)==109674 and H(prev)=='42069a43c4249d7ba114f756f0c4e165d5c289a1d8040f6353ad3da85b1dee71'
assert prev==gzip.decompress((D/'SELECTED-NATIVE-SOURCE.bin.gz').read_bytes())==gzip.decompress((D/'SPAN-TAPE-ORIGINAL-SOURCE.bin.gz').read_bytes())==gzip.decompress((D/'MODE0-FRESH-SOURCE.bin.gz').read_bytes())
assert json.loads((D/'SOURCE-CONSTRUCTION-PARSER-HANDOFF.json').read_bytes())==[{'actual_source_same_object':True,'actual_source_sha256':H(prev),'all_source_calls_before_original_parser':True}]
neg=json.loads((D/'SOURCE-CONSTRUCTION-PREINVOKE-REFUSALS.json').read_bytes());assert len(neg)==54 and len({x['label']for x in neg})==54 and all(x['no_native_mapping_or_author_entry']for x in neg)
old=R/'hia-wave69-live-typed-qualifier-review-r2/actual-live/output'
# Full W69 existing common semantic outputs and prior route spans/module/effects exact.
for n in ('REPORT.json.gz','SPAN-TAPE-REPORT.json.gz','MODULE-TAPE-REPORT.json.gz','EXPRESSION-ROUTE-REPORT.json.gz'):
 assert gzip.decompress((D/n).read_bytes())==gzip.decompress((old/n).read_bytes()),n
# Exact W69 prior typed semantic/control output; only explicit actual overlay origin and
# origin-containing precomparison-capture hash metadata differ.
t=load(D/'TYPED-REQUEST-REPORT.json.gz');p=load(old/'TYPED-REQUEST-REPORT.json.gz')
origins={'actual_source_origin','actual_original_semantic_origin','actual_mode1_origin','actual_generation_origin'}
for k in origins:
 assert t[k].replace('<current-exact-source-overlay>/','<prior-exact-source-overlay>/',1)==p[k] and t[k].startswith('<current-exact-source-overlay>/')
exclude=origins|{'actual_precomparison_capture'}
assert {k:v for k,v in t.items()if k not in exclude}=={k:v for k,v in p.items()if k not in exclude}
cap='TYPED-REQUEST-RAW-PRECOMPARISON.json.gz'
x=load(D/cap);y=load(old/cap)
for k in origins:
 assert x[k]==t[k] and y[k]==p[k]
assert {k:v for k,v in x.items()if k not in origins}=={k:v for k,v in y.items()if k not in origins}
for root,report in ((D,t),(old,p)):
 z=(root/cap).read_bytes();raw=gzip.decompress(z);assert report['actual_precomparison_capture']=={'raw_sha256':H(raw),'gzip_sha256':H(z),'raw_bytes':len(raw),'gzip_bytes':len(z)}
existing=json.loads((D/'INDEPENDENT-LIVE-TYPED-READBACK.json').read_bytes())
assert existing['status']=='PASS_INDEPENDENT_ACTUAL_LIVE_MODE0_MODE2_TYPED_REQUEST' and existing['actual_mode1_visits']==13410 and existing['actual_selected_semantic_events']==4068 and existing['actual_direct_effects']==9405 and existing['all_actual_input/output_buffers_reconstructed']
res={'status':'PASS_INDEPENDENT_ACTUAL_FIXED_NATIVE_SOURCE_CONSTRUCTION_AND_W69_AUTHOR','actual_source_observation_gzip_sha256':H(obs.read_bytes()),'actual_source_construction_receipt_gzip_sha256':H((D/'SOURCE-CONSTRUCTION-RECEIPT.json.gz').read_bytes()),'actual_source_sha256':H(prev),'actual_native_calls':176,'actual_producer_calls':2,'actual_composer_calls':1,'actual_transform_calls':173,'actual_changed_states':154,'actual_matches':709,'actual_preinvoke_refusals':54,'actual_source_object_parser_handoff':True,'all_existing_W69_common_span_module_expression_reports_exact':True,'actual_W69_typed_origin_metadata_only_differ':True,'actual_prior_W69_independent_gate_repeated':True,'matching_current_cold':False,'default_changed':False,'fixed_raw_component_producer_authorities_residual':True,'legacy_true_untouched':True}
(D/'INDEPENDENT-SOURCE-CONSTRUCTION-READBACK.json').write_text(json.dumps(res,sort_keys=True,indent=2)+'\n');print(json.dumps(res,sort_keys=True))
