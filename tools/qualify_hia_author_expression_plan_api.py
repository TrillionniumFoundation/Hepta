"""Actual source/isolated-installed native expression developer author chain qualification."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,sys,tempfile
from pathlib import Path
from collections import Counter
from copy import deepcopy
from unittest.mock import patch
R,PACKAGE,TM,MM,EM,LM,FM,CM,PRIOR,PREVIOUS,OUTPUT=map(lambda p:Path(p).resolve(),sys.argv[1:12]);sys.path[:0]=[str(PACKAGE),str(R)]
from hepta import hia_author_expression_plan_native as native
from hepta import hia_author_cache_native as memo
from hepta import hia_author_totality_native as totality
from hepta import hia_author_liveness_native as live
from hepta import hia_author_forwarding_native as forward
from hepta import hia_author_constant_fold_native as fold
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from hepta.hia_author_cache_native import _invoke
from tools import generate_hia_selfhost as gen
from tools.generate_hia_author_expression_plan import generate
from tests.test_hia_author_cache_native import builder_node,controls
sha=lambda b:hashlib.sha256(b).hexdigest();normalize=lambda a:json.loads(json.dumps(a))
for m in (native,memo,totality,live,forward,fold):assert Path(m.__file__).resolve().parent==PACKAGE/'hepta'
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and native.SOURCE.resolve()==PACKAGE/'hepta/hia_author_expression_plan.hepta' and not OUTPUT.exists()
with tempfile.TemporaryDirectory() as t:
 o=Path(t)/'new.hepta';g=generate(R,o);assert o.read_bytes()==native.SOURCE.read_bytes() and g['source_sha256']==native.SOURCE_SHA256 and g['core_sha256']==native.CORE_SHA256
rawprior=gzip.decompress(PRIOR.read_bytes());assert sha(rawprior)=='66084778580284548d052811acd322477ef68f6371d84a7006edd22f626d93a0';prior=json.loads(rawprior)
prevraw=gzip.decompress(PREVIOUS.read_bytes());assert sha(prevraw)=='ef38037d16e4e855ac12891e02a41446d8f27a244702adf85126ffd60b13ada8';prev=json.loads(prevraw)
args={k+'_manifest':p for k,p in zip(('totality','memo','expression','liveness','forward','fold'),(TM,MM,EM,LM,FM,CM))};args.update({k+'_manifest_sha256':sha(p.read_bytes()) for k,p in zip(('totality','memo','expression','liveness','forward','fold'),(TM,MM,EM,LM,FM,CM))});oldargs={k:v for k,v in args.items() if not k.startswith('expression_')}
rawdoc,names=gen.document(compact=False);reference=gen.document()[0];rawsha=verify_program(rawdoc).sha256
original_expr=gen.Builder.expr
def forbid(*a,**k):raise AssertionError('selected hosted author decision forbidden')
def only_original_control(self,e):
 if isinstance(e,native.SELECTED_AST):raise AssertionError('selected hosted opcode/cast expression forbidden')
 return original_expr(self,e)
with patch.multiple(gen.Builder,expr=only_original_control,total_scalar_expression=forbid,op=forbid,c=forbid),patch.multiple(gen,total_scalar_functions=forbid,compact_authoring_cfg=forbid,fold_authoring_constants=forbid):
 actual,actual_names,tr,mr,er,lr,fr,cr=gen.document_native_totality_memo_expression_liveness_forwarding_fold(**args)
assert actual==reference and actual_names==names and tr['raw_author_core_sha256']==rawsha==prior['all_original_raw_core_sha256'];assert normalize(tr)==prev['totality_receipt'] and normalize(mr)==prev['memo_receipt'] and normalize(fr)==prev['forward_receipt'] and normalize(cr)==prev['native_fold_receipt'] and len(lr)==126
assert er['actual_events']==4068 and er['actual_function_scopes']==126 and normalize(er['events'])==prior['actual_events'][:4068]
# Independent unchanged memo synthetic controls retain original 99/38 and actual prior identity.
with memo.AuthorMemoImage(manifest=MM,manifest_sha256=args['memo_manifest_sha256']) as mo:
 b=memo.make_memo_author_builder(gen.Builder,mo)(builder_node(),{},{});controls(b)
assert normalize(mo.receipt())==prev['synthetic_receipt']
# Exact synthetic original AST/typed argument transfer to native owner; no host plan recomputation.
with native.AuthorExpressionImage(manifest=EM,manifest_sha256=args['expression_manifest_sha256']) as engine:
 def sample(s,ts,ss=None):return engine.plan(ast.parse(s,mode='eval').body,[(f'v{i}',t) for i,t in enumerate(ts)],{} if ss is None else ss,'synthetic')
 for token in ('+','-','*','&','|','^','<<','>>','==','!=','<','<=','>','>='):
  for t in ('u8','u16','u32','u64','usize','i8','i16','i32','i64','isize'):sample('a'+token+'b',[t,t])
 for s,ts in [('length(a)',['readbuf']),('byte(a,b)',['readbuf','u32']),('store(a,b,c)',['mutbuf','u32','u64']),('load_word(a,b)',['readbuf','usize']),('store_word(a,b,c)',['mutbuf','u64','u32']),('fill_range(a,b,c,d)',['mutbuf','u64','u64','u64']),('choose(a,b,c)',['bool','u64','u64'])]:sample(s,ts)
 sample('callee(a,b,c)',['u32','readbuf','u64'],{'callee':(['u64','readbuf','u8'],'u32')});sample('a()',[],{'a':([],'u64')});sample('f('+','.join(['a']*16)+')',['u64']*16,{'f':(['u64']*16,'u64')})
synth=engine.receipt();assert synth['actual_events']==150 and normalize(synth['events'])==prior['actual_events'][4068:]
rendered=render_assembly(actual).encode();assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(rendered)==prior['author_sha256']
assert gen.document_native_totality_memo_liveness_forwarding_fold(**oldargs)[0]==reference
assert gen.document_native_totality_liveness_forwarding_fold(**{k:v for k,v in oldargs.items() if not k.startswith('memo_')})[0]==reference
assert gen.document_native_liveness_forwarding_fold(**{k:v for k,v in oldargs.items() if not k.startswith(('memo_','totality_'))})[0]==reference
assert gen.document_native_liveness_fold(liveness_manifest=LM,liveness_manifest_sha256=args['liveness_manifest_sha256'],fold_manifest=CM,fold_manifest_sha256=args['fold_manifest_sha256'])[0]==reference
assert gen.document_native_liveness(manifest=LM,manifest_sha256=args['liveness_manifest_sha256'])[0]==reference
# Exact raw independent malformed frame and all canaries + full capacity replay.
raw,image=native._admit(EM,args['expression_manifest_sha256']);raw_refusals=[];owner=native.NativeHiaJsonImage(image,native.IMAGE_SHA256)
try:
 owner._bind_manifest_source(native.SOURCE_SHA256)
 for b in prior['raw_transactional_refusals']:
  p=bytes.fromhex(b['frame_hex']);cap=b['capacity'];work=b['workspace'];status,out,w=_invoke(owner,image,p,cap,work)
  assert status==b['status']==native.INVALID and sha(out)==b['output_sha256'] and sha(w)==b['workspace_sha256'] and out==b'\xa5'*cap and w==b'\x6b'*work
  raw_refusals.append({'name':b['name'],'status':status,'frame_sha256':sha(p),'output_sha256':sha(out),'workspace_sha256':sha(w),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(raw_refusals)==41
refusals=[]
def refuse(name,fn):
 try:fn()
 except (ValueError,TypeError,OSError) as e:refusals.append({'name':name,'error_type':type(e).__name__,'message':str(e)})
 else:raise AssertionError('unexpected acceptance '+name)
def admission(p=EM,h=args['expression_manifest_sha256']):
 with native.AuthorExpressionImage(manifest=p,manifest_sha256=h):pass
with tempfile.TemporaryDirectory() as t:
 s=Path(t);m=s/'manifest.json';m.write_bytes(raw);x=s/native.IMAGE_NAME;x.write_bytes(image)
 with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission mapped image')):
  for k,v in json.loads(raw).items():
   bad=s/('bad-'+k+'.json');obj=deepcopy(json.loads(raw));obj[k]=0 if k=='matching_current_cold' else str(v)+'x';bad.write_text(json.dumps(obj));refuse('manifest-'+k,lambda:admission(bad,sha(bad.read_bytes())))
  refuse('missing-sha',lambda:admission(EM,None));refuse('wrong-sha',lambda:admission(EM,'a'*64));dup=s/'duplicate.json';dup.write_text(raw.decode().replace('{','{"schema":"duplicate",',1));refuse('duplicate-json',lambda:admission(dup,sha(dup.read_bytes())))
  wrong=s/'wrong.hepta';wrong.write_bytes(b'wrong source')
  with patch.object(native,'SOURCE',wrong):refuse('changed-source',admission)
  x.write_bytes(image[:-1]+bytes([image[-1]^1]));refuse('changed-image',lambda:admission(m,sha(raw)));x.write_bytes(image)
 unopened=native.AuthorExpressionImage(manifest=EM,manifest_sha256=sha(raw));refuse('incomplete-receipt',unopened.receipt);refuse('unopened-scope',lambda:unopened.plan(ast.parse('a+b',mode='eval').body,[],{},'f'))
 with unopened as o:
  refuse('unknown-call',lambda:o.plan(ast.parse('missing(a)',mode='eval').body,[('v0','u64')],{},'f'));refuse('empty-scope',lambda:o.plan(ast.parse('a+b',mode='eval').body,[('v0','u64'),('v1','u64')],{},''))
 refuse('owner-reuse',unopened.__enter__)
assert len(refusals)==18 and sha(EM.read_bytes())==args['expression_manifest_sha256']
report={'status':'SCOPED_EXPLICIT_DEVELOPER_NATIVE_AUTHOR_EXPRESSION_PLAN_API_PASS','actual_package_origin':'source' if PACKAGE==R else 'isolated-installed','current_source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'package_source_sha256':sha(native.SOURCE.read_bytes()),'package_api_sha256':sha(Path(native.__file__).read_bytes()),'package_frame_sha256':sha(Path(sys.modules['hepta.hia_author_expression_plan_frame'].__file__).read_bytes()),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'expression_manifest_sha256':args['expression_manifest_sha256'],'prior_2033_raw_report_sha256':sha(rawprior),'prior_wave16_raw_sha256':sha(prevraw),'author_sha256':sha(rendered),'author_bytes':len(rendered),'actual_author_functions':126,'actual_author_expression_events':4068,'actual_synthetic_expression_events':150,'actual_author_memo_events':mr['actual_events'],'actual_synthetic_memo_events':mo.receipt()['actual_events'],'actual_liveness_receipts':len(lr),'actual_forward_receipts':fr['actual_native_functions'],'actual_fold_blocks':cr['actual_native_blocks'],'selected_totality_queries':len(tr['selected_builder_expression_queries']),'default_and_prior_routes_equal':True,'prior_2033_raw_expression_events_exact':True,'prior_wave16_native_five_stage_receipts_exact':True,'selected_hosted_opcode_cast_totality_memo_compaction_fold_forbidden':True,'expression_receipt':er,'synthetic_expression_receipt':synth,'raw_transactional_refusals':raw_refusals,'api_refusals':refusals,'matching_current_cold':False,'default_changed':False,'runtime_effect_execution':False}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('expression_receipt','synthetic_expression_receipt','raw_transactional_refusals')},sort_keys=True))
