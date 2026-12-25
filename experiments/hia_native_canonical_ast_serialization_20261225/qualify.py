"""Actual standalone native canonical byte serializer over the complete real author AST corpus."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys
from pathlib import Path
from unittest.mock import patch
from wire import (MAGIC,HEADER,MAX_INPUT,MAX_OUTPUT,State,neutral_ast_tokens,chunks,frame,decode,marker,text,integer,boolean,START,END,TEXT,INTEGER_STRING,BOOLEAN_NUMBER,WireError)
R,MAP,IMAGE,SOURCE,REFERENCE,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:7]);sys.path.insert(0,str(R));from hepta.hia_json_preflight_native import NativeHiaJsonImage
from hepta.hia_author_cache_native import _invoke
from hepta import hia_author_totality_native as totality
from hepta import hia_author_expression_plan_native as expr
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from tools import generate_hia_selfhost as gen
# Independent prior exact canonical serializer is an oracle only after native bytes emitted.
sys.path.insert(0,str(REFERENCE));from canonical_ast import canonical
sha=lambda b:hashlib.sha256(b).hexdigest();pack=lambda v:json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii');norm=lambda v:json.loads(json.dumps(v));assert not OUT.exists();OUT.mkdir();m=json.loads(MAP.read_bytes());args={};
for k,v in m['selections'].items():
 p=Path(v['manifest']);assert sha(p.read_bytes())==v['manifest_sha256'] and sha(Path(v['image_path']).read_bytes())==v['image_sha256'];args[k+'_manifest']=p;args[k+'_manifest_sha256']=v['manifest_sha256']
prior=json.loads(gzip.decompress(Path(m['prior_wave16_source_report']).read_bytes()));oldexpr=json.loads(gzip.decompress(Path(m['prior_expression_2033_report']).read_bytes()));assert prior['author_sha256']==oldexpr['author_sha256']=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
image=IMAGE.read_bytes();source=SOURCE.read_bytes();owner=NativeHiaJsonImage(image,sha(image));owner._bind_manifest_source(sha(source));records=[];negative=[]
def native_token_stream(tokens,split=False):
 state=State();body=[];receipts=[]
 if split:
  # Deliberate one-token chunk boundaries, independent control only.
  seq=list(tokens);batches=((tuple([t]),i+1==len(seq)) for i,t in enumerate(seq))
 else:batches=chunks(tokens)
 for rows,final in batches:
  packet=frame(state,rows,final);assert len(packet)<=MAX_INPUT
  cap=min(MAX_OUTPUT,HEADER+6*len(packet)+24);status,out,w=_invoke(owner,image,packet,cap,16)
  assert HEADER<=status<=cap and out[status:]==b'\xa5'*(cap-status) and w==b'\x6b'*16,(state,final,status,len(packet))
  receipt=out[:status];next_state,payload=decode(receipt,state,len(rows),final);body.append(payload);receipts.append({'prior_state':[state.depth,state.top,state.root,state.sequence],'packet_hex':packet.hex(),'actual_receipt_hex':receipt.hex(),'actual_output_sha256':sha(receipt),'next_state':[next_state.depth,next_state.top,next_state.root,next_state.sequence],'actual_payload_sha256':sha(payload),'capacity':cap,'workspace_sha256':sha(w),'input_and_guards_unchanged':True});state=next_state
 assert state.root==2 and state.depth==state.top==0;return b''.join(body),receipts

def serialize(node,scope,split=False):
 actual,receipts=native_token_stream(neutral_ast_tokens(node),split);expected,n=canonical(node);assert actual==expected,(scope,len(actual),len(expected),sha(actual),sha(expected));assert len(actual)<=16*1024*1024
 record={'scope':scope,'canonical_sha256':sha(actual),'canonical_bytes':len(actual),'canonical_nodes':n,'native_chunks':receipts};records.append(record);return actual
orig_totality=totality.plan_author_scalar_totality;orig_plan=expr.AuthorExpressionImage.plan;canonical_module=[];event_records=[]
def observe_totality(module,*a,**kw):
 raw=serialize(module,'module');out=orig_totality(module,*a,**kw);assert canonical(module)[0]==raw;canonical_module.append(raw);return out
def observe_plan(self,node,args,sigs,scope):
 raw=serialize(node,'expression:'+scope);out=orig_plan(self,node,args,sigs,scope);assert canonical(node)[0]==raw;event_records.append({'scope':scope,'canonical_sha256':sha(raw),'canonical_bytes':len(raw)});return out
reference=gen.document()[0];oldraw,names=gen.document(compact=False);rawsha=verify_program(oldraw).sha256
try:
 with patch.object(totality,'plan_author_scalar_totality',observe_totality),patch.object(expr.AuthorExpressionImage,'plan',observe_plan):
  actual,actual_names,tr,mr,er,lr,fr,cr=gen.document_native_totality_memo_expression_liveness_forwarding_fold(**args)
 assert actual==reference and actual_names==names and tr['raw_author_core_sha256']==rawsha==oldexpr['all_original_raw_core_sha256'] and len(lr)==126 and norm(mr)==prior['memo_receipt'] and norm(fr)==prior['forward_receipt'] and norm(cr)==prior['native_fold_receipt'];assert len(canonical_module)==1 and sha(canonical_module[0])=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6';assert len(event_records)==4068
 with patch.object(expr.AuthorExpressionImage,'plan',observe_plan),expr.AuthorExpressionImage(manifest=args['expression_manifest'],manifest_sha256=args['expression_manifest_sha256']) as engine:
  def sample(s,ts,ss=None):return engine.plan(ast.parse(s,mode='eval').body,[(f'v{i}',t) for i,t in enumerate(ts)],{} if ss is None else ss,'synthetic')
  for token in ('+','-','*','&','|','^','<<','>>','==','!=','<','<=','>','>='):
   for t in ('u8','u16','u32','u64','usize','i8','i16','i32','i64','isize'):sample('a'+token+'b',[t,t])
  for s,ts in [('length(a)',['readbuf']),('byte(a,b)',['readbuf','u32']),('store(a,b,c)',['mutbuf','u32','u64']),('load_word(a,b)',['readbuf','usize']),('store_word(a,b,c)',['mutbuf','u64','u32']),('fill_range(a,b,c,d)',['mutbuf','u64','u64','u64']),('choose(a,b,c)',['bool','u64','u64'])]:sample(s,ts)
  sample('callee(a,b,c)',['u32','readbuf','u64'],{'callee':(['u64','readbuf','u8'],'u32')});sample('a()',[],{'a':([],'u64')});sample('f('+','.join(['a']*16)+')',['u64']*16,{'f':(['u64']*16,'u64')})
 synth=engine.receipt();all_actual=norm(er['events']+synth['events']);assert len(all_actual)==len(event_records)==4218
 canonical_prior=json.loads(gzip.decompress((REFERENCE/'actual312/canonical-receipt.json.gz').read_bytes()));assert sha(gzip.decompress((REFERENCE/'actual312/canonical-receipt.json.gz').read_bytes()))=='75b33bfdf9b3df68565794eac4bed5b9677f3305e612dbf0a0c8136c5492182c';
 for i,(item,actual_item,prior_item) in enumerate(zip(event_records,all_actual,canonical_prior['canonical_event_ledger'],strict=True)):
  assert item['scope']==prior_item['scope'] and item['canonical_sha256']==prior_item['canonical_ast_sha256'] and item['canonical_bytes']==prior_item['canonical_ast_bytes'];assert {k:actual_item[k] for k in ('scope','arg_ids_types','frame_hex','receipt_hex','plan')}==prior_item['actual_native_operation']
 assert sha(render_assembly(actual).encode())==oldexpr['author_sha256']
 # Separate serializer boundary and Unicode/decimal controls; no represented code executed.
 before=len(records)
 for v in ('', ''.join(chr(i) for i in range(128)), 'é Ω 中文', '𝄞😀\U0010ffff', '\u0080\u07ff\u0800\ud7ff\ue000\uffff\U00010000', 'a'*4096, 0,1,-1,9,10,99,100,(1<<63)-1,1<<63,(1<<64)-1,-((1<<64)-1),True,False,None):
  n=ast.parse('x=1');n.body[0].value.value=v;serialize(n,'primitive:'+str(type(v).__name__))
 serialize(ast.parse('x=1'), 'one-token-chunks', True)
 big=ast.parse('\n'.join('x=1' for _ in range(1024)));serialize(big,'large-multi-chunk')
 assert len(records)-before==22
 # Negative native raw frames, complete output/workspace/guard transactionality independently observed.
 def rawframe(rows,final=1,d=0,t=0,r=0,seq=0,n=None,res=0,magic=MAGIC):return struct.pack('<8Q',magic,len(rows) if n is None else n,d,t,r,final,seq,res)+b''.join(rows)
 start=marker(START);end=marker(END);valid=rawframe([start,text('a'),end]);
 def refuse(name,p,cap=256,work=16):
  status,out,w=_invoke(owner,image,p,cap,work);assert status==0xfffffffd and out==b'\xa5'*cap and w==b'\x6b'*work,(name,status);negative.append({'name':name,'packet_hex':p.hex(),'capacity':cap,'workspace':work,'status':status,'output_sha256':sha(out),'work_sha256':sha(w),'input_and_guards_unchanged':True})
 for name,kw in [('magic',{'magic':0}),('count-zero',{'n':0}),('count-high',{'n':2049}),('count-short',{'n':2}),('reserved',{'res':1}),('depth-initial',{'d':1}),('top-high',{'t':2}),('root-initial',{'r':1}),('final-high',{'final':2}),('sequence-high',{'seq':65536}),('sequence-root-absent',{'seq':1}),('finished-nonfinal',{'final':0})]:refuse(name,rawframe([start,text('a'),end],**kw))
 for name,p in [('truncated-header',valid[:63]),('truncated-token',valid[:-1]),('trailing',valid+b'\0'),('root-primitive',rawframe([text('a')])),('root-end',rawframe([end])),('root-incomplete',rawframe([start])),('root-duplicate',rawframe([start,end,start,end])),('unknown-token',rawframe([start,struct.pack('<3Q',99,0,0),end])),('invalid-marker',rawframe([struct.pack('<3Q',START,1,0),end])),('negative-zero',rawframe([start,struct.pack('<3Q',INTEGER_STRING,1,0),end])),('integer-sign-high',rawframe([start,struct.pack('<3Q',INTEGER_STRING,2,1),end])),('bool-high',rawframe([start,struct.pack('<3Q',BOOLEAN_NUMBER,0,2),end])),('string-extra-arg',rawframe([start,struct.pack('<3Q',TEXT,1,1)+b'a',end])),('string-too-large',rawframe([start,struct.pack('<3Q',TEXT,4097,0)+b'a'*4097,end])),('depth-exceeds',rawframe([start],final=0,d=512,t=1,r=1,seq=1)),('input-cap',valid+b'\0'*65536)]:refuse(name,p)
 for i,v in enumerate((b'\x80',b'\xc0\x80',b'\xc2',b'\xe0\x80\xaf',b'\xed\xa0\x80',b'\xef\xbf',b'\xf0\x80\x80\x80',b'\xf4\x90\x80\x80',b'\xf5\x80\x80\x80',b'\xc2\x41')):refuse('invalid-utf8-'+str(i),rawframe([start,struct.pack('<3Q',TEXT,len(v),0)+v,end]))
 for c in (0,63,64,68,MAX_OUTPUT+1):refuse('capacity-'+str(c),valid,c)
 for w in (0,15,65):refuse('workspace-'+str(w),valid,256,w)
finally:owner._mapping.close()
# Full actual input/output evidence; per-runtime original AST dump metadata kept separate without retagging.
report={'status':'SCOPED_NATIVE_CANONICAL_AST_BYTE_SERIALIZATION_ACTUAL_PASS','source_sha256':sha(source),'image_sha256':sha(image),'current_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'canonical_module_sha256':sha(canonical_module[0]),'canonical_module_bytes':len(canonical_module[0]),'actual_author_functions':126,'actual_expression_events':4218,'actual_serializer_controls':22,'actual_native_chunks':sum(len(r['native_chunks']) for r in records),'all_prior_expression_native_packets_outputs_exact':True,'all_prior_native_memo_forward_fold_exact':True,'author_sha256':oldexpr['author_sha256'],'raw_core_sha256':rawsha,'actual_records':records,'actual_raw_refusals':negative,'current_cold_admission_inherited':False,'default_changed':False,'runtime_effect_execution':False};raw=pack(report);(OUT/'REPORT.json.gz').write_bytes(gzip.compress(raw,mtime=0));(OUT/'canonical-module.json.gz').write_bytes(gzip.compress(canonical_module[0],mtime=0));legacy={'runtime':sys.version,'actual_legacy_totality_module_ast_sha256':tr['module_ast_sha256'],'actual_legacy_expression_ast_text_differing_events':sum(x['ast']!=y['ast'] for x,y in zip(all_actual,oldexpr['actual_events'],strict=True)),'old_profile_not_retagged':True,'new_serializer_does_not_grant_old_profile_admission':True};(OUT/'legacy-profile.json').write_text(json.dumps(legacy,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in report.items() if k not in ('actual_records','actual_raw_refusals')},sort_keys=True));print('raw_refusals',len(negative),'raw_sha256',sha(raw),'gzip_sha256',sha((OUT/'REPORT.json.gz').read_bytes()))
