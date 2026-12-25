"""Actual new explicit versioned canonical AST author package qualification."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,sys
from pathlib import Path
from unittest.mock import patch
R,PACKAGE,MAP,PRIOR_CANONICAL,PRIOR_LEGACY,OUT=map(lambda p:Path(p).resolve(),sys.argv[1:7]);sys.path[:0]=[str(PACKAGE),str(R)];from tools import generate_hia_selfhost as gen
from hepta.hia_author_canonical_ast import canonical,digest,CanonicalASTError,SCHEMA,CanonicalAuthorExpressionImage
from hepta import hia_author_canonical_ast as canon
from hepta import hia_author_totality_native as totality
from hepta import hia_author_expression_plan_native as expr
from hepta import hia_author_cache_native as memo
from hepta.hia_program import verify_program
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_author_cache_native import _invoke
from tests.test_hia_author_cache_native import builder_node,controls
sha=lambda b:hashlib.sha256(b).hexdigest();norm=lambda x:json.loads(json.dumps(x));pack=lambda x:json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode('ascii')
assert not OUT.exists();OUT.mkdir();m=json.loads(MAP.read_bytes());assert m['all_six_fixed_manifest_and_image_hashes_exact']
for module in (totality,expr,memo,canon):assert Path(module.__file__).resolve().parent==PACKAGE/'hepta'
args={};for_receipt={}
for k,v in m['selections'].items():
 p=Path(v['manifest']);assert sha(p.read_bytes())==v['manifest_sha256'] and sha(Path(v['image_path']).read_bytes())==v['image_sha256'];args[k+'_manifest']=p;args[k+'_manifest_sha256']=v['manifest_sha256'];for_receipt[k]={'manifest_sha256':v['manifest_sha256'],'image_sha256':v['image_sha256']}
prior_raw=gzip.decompress(Path(m['prior_wave16_source_report']).read_bytes());assert sha(prior_raw)=='ef38037d16e4e855ac12891e02a41446d8f27a244702adf85126ffd60b13ada8';prior=json.loads(prior_raw);oldexpr_raw=gzip.decompress(Path(m['prior_expression_2033_report']).read_bytes());assert sha(oldexpr_raw)=='66084778580284548d052811acd322477ef68f6371d84a7006edd22f626d93a0';oldexpr=json.loads(oldexpr_raw)
support=R/'docs/HIA_SELFHOST_CORE_SUPPORT.json';support_sha=sha(support.read_bytes());support_obj=json.loads(support.read_bytes());assert support_obj['native_author_canonical_ast_receipt_v1']['schema']==SCHEMA and support_obj['source_identity']['files']['hepta/hia_author_canonical_ast.py']==sha(Path(canon.__file__).read_bytes())
reference=gen.document()[0];oldraw,names=gen.document(compact=False);rawsha=verify_program(oldraw).sha256
original_expr=gen.Builder.expr
def refuse_host(*a,**k):raise AssertionError('selected host author decision forbidden')
def control_only(self,e):
 if isinstance(e,expr.SELECTED_AST):raise AssertionError('selected host expression forbidden')
 return original_expr(self,e)
with patch.multiple(gen.Builder,expr=control_only,total_scalar_expression=refuse_host,op=refuse_host,c=refuse_host),patch.multiple(gen,total_scalar_functions=refuse_host,compact_authoring_cfg=refuse_host,fold_authoring_constants=refuse_host):
 actual,actual_names,tr,mr,er,lr,fr,cr,canonical_api=gen.document_native_totality_memo_expression_canonical_ast_liveness_forwarding_fold(**args)
assert actual==reference and actual_names==names and tr['raw_author_core_sha256']==rawsha==oldexpr['all_original_raw_core_sha256'];assert len(lr)==126 and norm(mr)==prior['memo_receipt'] and norm(fr)==prior['forward_receipt'] and norm(cr)==prior['native_fold_receipt']
module_receipt=canonical_api['module'];expression_receipt=canonical_api['expression'];assert module_receipt['legacy_receipt_retained_separately'] and expression_receipt['legacy_receipt_retained_separately'];canonical_module=module_receipt['canonical_module_ascii'].encode('ascii');module_nodes=module_receipt['canonical_module_nodes'];assert module_nodes==30514 and sha(canonical_module)==module_receipt['canonical_module_sha256']=='f9d7a8839e586479ed6bf9bcad43966d00c787e9c12691c0bf7c4ed54f150bf6';event_records=expression_receipt['canonical_event_ledger'];assert len(event_records)==4068
# Preserve the complete original receipts. Operational subrecord equality is separate from old receipt acceptance.
keys=('frame_sha256','frame_bytes','node_count','child_refs','identifier_count','result_sha256','workspace_sha256','native_return','actual_membership','actual_flags_counts','fixed_point_rounds','selected_builder_expression_queries','raw_author_core_sha256');tot_op={k:tr[k] for k in keys};assert norm(tot_op)=={k:prior['totality_receipt'][k] for k in keys}
with memo.AuthorMemoImage(manifest=args['memo_manifest'],manifest_sha256=args['memo_manifest_sha256']) as mo:
 b=memo.make_memo_author_builder(gen.Builder,mo)(builder_node(),{},{});controls(b)
assert norm(mo.receipt())==prior['synthetic_receipt']
with CanonicalAuthorExpressionImage(manifest=args['expression_manifest'],manifest_sha256=args['expression_manifest_sha256']) as engine:
 def sample(s,ts,ss=None):return engine.plan(ast.parse(s,mode='eval').body,[(f'v{i}',t) for i,t in enumerate(ts)],{} if ss is None else ss,'synthetic')
 for token in ('+','-','*','&','|','^','<<','>>','==','!=','<','<=','>','>='):
  for t in ('u8','u16','u32','u64','usize','i8','i16','i32','i64','isize'):sample('a'+token+'b',[t,t])
 for s,ts in [('length(a)',['readbuf']),('byte(a,b)',['readbuf','u32']),('store(a,b,c)',['mutbuf','u32','u64']),('load_word(a,b)',['readbuf','usize']),('store_word(a,b,c)',['mutbuf','u64','u32']),('fill_range(a,b,c,d)',['mutbuf','u64','u64','u64']),('choose(a,b,c)',['bool','u64','u64'])]:sample(s,ts)
 sample('callee(a,b,c)',['u32','readbuf','u64'],{'callee':(['u64','readbuf','u8'],'u32')});sample('a()',[],{'a':([],'u64')});sample('f('+','.join(['a']*16)+')',['u64']*16,{'f':(['u64']*16,'u64')})
synth=engine.receipt();synthetic_canon=engine.canonical_receipt();assert synthetic_canon['actual_expression_events']==150;event_records=event_records+[{**e,'coordinate':4068+e['coordinate']} for e in synthetic_canon['canonical_event_ledger']];all_actual=norm(er['events']+synth['events']);assert len(all_actual)==len(event_records)==4218 and er['actual_events']==4068 and synth['actual_events']==150;opkeys=('scope','arg_ids_types','frame_hex','receipt_hex','plan');
for i,(legacy,new_canon,historical) in enumerate(zip(all_actual,event_records,oldexpr['actual_events'],strict=True)):
 assert legacy['scope']==new_canon['scope'];op={k:legacy[k] for k in opkeys};assert op=={k:historical[k] for k in opkeys};assert new_canon['coordinate']==i and norm(new_canon['actual_native_operation'])==op
legacy_totality_exact=norm(tr)==prior['totality_receipt'];legacy_expression_exact=all_actual==oldexpr['actual_events'];legacy_ast_differences=sum(x['ast']!=y['ast'] for x,y in zip(all_actual,oldexpr['actual_events'],strict=True));assert legacy_expression_exact==(legacy_ast_differences==0)
version=sys.version_info[:2];assert version in ((3,12),(3,14));assert (legacy_totality_exact,legacy_expression_exact)==((True,True) if version==(3,12) else (False,False));assert sha(render_assembly(actual).encode())==oldexpr['author_sha256']=='30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35'
# Exact prior native no-write controls replayed independently, never translated from text.
raw,image=expr._admit(args['expression_manifest'],args['expression_manifest_sha256']);owner=expr.NativeHiaJsonImage(image,expr.IMAGE_SHA256);neg=[]
try:
 owner._bind_manifest_source(expr.SOURCE_SHA256)
 for b in oldexpr['raw_transactional_refusals']:
  packet=bytes.fromhex(b['frame_hex']);status,out,work=_invoke(owner,image,packet,b['capacity'],b['workspace']);assert status==expr.INVALID==b['status'] and sha(out)==b['output_sha256'] and sha(work)==b['workspace_sha256'] and out==b'\xa5'*b['capacity'] and work==b'\x6b'*b['workspace'];neg.append({'name':b['name'],'status':status,'frame_sha256':sha(packet),'out_sha256':sha(out),'workspace_sha256':sha(work)})
finally:owner._mapping.close()
assert len(neg)==41
# Canonical custody controls retain types, order, source positions, declared optional fields and closed runtime schema.
base=ast.parse('x=1');same=ast.parse('x=1');assert canonical(base)==canonical(same);different=[];refused=[]
def distinct(label,node):
 assert digest(node)['sha256']!=digest(base)['sha256'];different.append(label)
def refuse(label,node):
 try:canonical(node)
 except CanonicalASTError:refused.append(label)
 else:raise AssertionError('unexpected canonical AST acceptance '+label)
distinct('tag-bool-vs-int',ast.parse('x=True'));distinct('integer-value',ast.parse('x=2'));distinct('name-spelling',ast.parse('y=1'));changed=ast.parse('x=1');changed.body[0].value.col_offset+=1;changed.body[0].value.end_col_offset+=1;distinct('source-position',changed);changed=ast.parse('x=1');changed.body[0].type_comment='u64';distinct('optional-field',changed);assert canonical(ast.parse('x=1\ny=2'))!=canonical(ast.parse('y=2\nx=1'));different.append('list-order');changed=ast.parse('x=1');del changed.body[0].type_comment;refuse('missing-optional-field',changed);changed=ast.parse('x=1');changed.body[0].unexpected='x';refuse('extra-field',changed);refuse('unknown-node-kind',ast.parse('x=-1'));changed=ast.parse('x=1');changed.body.append(changed);refuse('active-cycle',changed);changed=ast.parse('x=1');changed.body[0].value.value=1<<64;refuse('integer-width',changed);changed=ast.parse('x=1');changed.body[0].value.value='x'*4097;refuse('string-bound',changed);changed=ast.parse('x=1');changed.body[0].value.lineno=0;refuse('position-invalid',changed);changed=ast.parse('x=1');changed.body*=(65537);refuse('list-extent',changed);refuse('root-not-ast',None)
assert sha(support.read_bytes())==support_sha
original={'runtime':sys.version,'original_legacy_totality_full_receipt_exact':legacy_totality_exact,'original_legacy_expression_full_receipt_exact':legacy_expression_exact,'legacy_expression_ast_text_differing_events':legacy_ast_differences,'native_totality':tr,'native_memo':mr,'native_memo_synthetic':mo.receipt(),'native_expression':er,'native_expression_synthetic':synth,'native_liveness':lr,'native_forwarding':fr,'native_fold':cr,'historical_full_receipt_not_retagged_or_replaced':True}
new={'schema':SCHEMA,'canonical_module_sha256':sha(canonical_module),'canonical_module_bytes':len(canonical_module),'canonical_module_nodes':module_nodes,'actual_expression_events':4068,'actual_synthetic_events':150,'canonical_event_ledger':event_records,'actual_totality_operational_fields':tot_op,'actual_memo_receipt':mr,'actual_synthetic_memo_receipt':mo.receipt(),'actual_liveness_receipts':lr,'actual_forward_receipt':fr,'actual_fold_receipt':cr,'actual_native_raw_refusals':neg,'canonical_distinct_controls':different,'canonical_refusal_controls':refused,'original_raw_core_sha256':rawsha,'author_sha256':oldexpr['author_sha256'],'source_support_sha256':support_sha,'selection_hashes':for_receipt,'default_changed':False,'runtime_effect_execution':False,'current_admission_inherited':False}
# A separate new canonical profile must equal actual #2044 canonical raw evidence except current source support pin.
prior_new_raw=gzip.decompress(PRIOR_CANONICAL.read_bytes());assert sha(prior_new_raw)=='75b33bfdf9b3df68565794eac4bed5b9677f3305e612dbf0a0c8136c5492182c';prior_new=json.loads(prior_new_raw);expected=norm(new);changes={k for k in set(expected)|set(prior_new) if expected.get(k)!=prior_new.get(k)};assert changes=={'source_support_sha256'}
prior_legacy=gzip.decompress(PRIOR_LEGACY.read_bytes());assert sha(prior_legacy)==('ebb16741b6111f871271b7ac2ac28a319e7ba39a7724de3890754401d4a7be83' if version==(3,12) else 'd40bd7855f12f4eebb68cb7f777b681a823162895360f09c4ed49256f525be89');assert pack(original)==prior_legacy
# Original default path remains verified reference; original explicit legacy route remains separate.
assert gen.document()[0]==reference
for filename,raw in [('canonical-module.json.gz',canonical_module),('canonical-receipt.json.gz',pack(new)),('original-legacy-receipts.json.gz',pack(original))]:
 out=OUT/filename;out.write_bytes(gzip.compress(raw,mtime=0))
summary={'status':'SCOPED_EXPLICIT_CANONICAL_AST_PACKAGE_ACTUAL_NATIVE_PASS','runtime':sys.version,'actual_package_origin':'source' if PACKAGE==R else 'installed','canonical_module_sha256':sha(canonical_module),'canonical_module_nodes':module_nodes,'canonical_receipt_raw_sha256':sha(pack(new)),'original_legacy_receipts_raw_sha256':sha(pack(original)),'legacy_totality_full_receipt_exact':legacy_totality_exact,'legacy_expression_full_receipt_exact':legacy_expression_exact,'legacy_expression_ast_text_differing_events':legacy_ast_differences,'native_expression_events':4218,'native_memo_events':9151,'native_totality_queries':332,'native_liveness_receipts':126,'native_forward_receipts':126,'native_fold_blocks':1520,'raw_refusals':41,'canonical_distinct_controls':len(different),'canonical_refusal_controls':len(refused),'raw_core_sha256':rawsha,'author_sha256':oldexpr['author_sha256'],'old_314_complete_profile_not_admitted':True,'new_profile_whole_admission':False,'current_source_support_sha256':support_sha,'prior_2044_canonical_receipt_exact_except_support':True,'prior_2044_original_legacy_receipt_exact':True,'package_api_sha256':sha(Path(canon.__file__).read_bytes())};(OUT/'summary.json').write_text(json.dumps(summary,sort_keys=True,indent=2)+'\n');print(json.dumps(summary,sort_keys=True))
