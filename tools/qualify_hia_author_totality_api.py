"""Actual explicit native author totality through final compiler author source."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import ast,gzip,hashlib,json,struct,sys,tempfile
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
R,PACKAGE,TM,LM,FM,CM,PRIOR,OUTPUT=map(lambda x:Path(x).resolve(),sys.argv[1:9]);sys.path[:0]=[str(PACKAGE),str(R)]
from hepta import hia_author_totality_native as native
from hepta import hia_author_liveness_native as live
from hepta import hia_author_forwarding_native as forward
from hepta import hia_author_constant_fold_native as fold
from hepta.hia_author_totality_frame import frame
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
from tools.generate_hia_author_totality import generate
from tests.test_hia_author_totality_native import modules
sha=lambda b:hashlib.sha256(b).hexdigest()
for m in (native,live,forward,fold):assert Path(m.__file__).resolve().parent==PACKAGE/'hepta'
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and native.SOURCE.resolve()==PACKAGE/'hepta/hia_author_totality.hepta' and not OUTPUT.exists()
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'total.hepta';g=generate(R,out);assert out.read_bytes()==native.SOURCE.read_bytes() and g['source_sha256']==native.SOURCE_SHA256 and g['core_sha256']==native.CORE_SHA256
prior_raw=gzip.decompress(PRIOR.read_bytes());prior=json.loads(prior_raw);assert sha(prior_raw)=='47a0330c08e2fe3db6b2d451061f952c09795127aff699f785bbe65b812e1aff'
td,ld,fd,cd=map(lambda p:sha(p.read_bytes()),(TM,LM,FM,CM));raw,image=native._admit(TM,td);expected=json.loads(raw)
assert fd==prior['native_forwarding_receipt']['manifest_sha256'] and cd==prior['native_fold_receipt']['manifest_sha256']
rawdoc,names=gen.document(compact=False);reference=gen.document()[0];raw_sha=verify_program(rawdoc).sha256
prior_rows={r['label']:r for r in prior['actual_ast_rows']}
def check_receipt(r,p):
 assert (r['module_ast_sha256'],r['frame_sha256'],r['frame_bytes'],r['node_count'],r['child_refs'],r['identifier_count'],r['result_sha256'],r['workspace_sha256'],r['actual_membership'],r['actual_flags_counts'],r['fixed_point_rounds'],r['native_return'])==(p['module_ast_sha256'],p['frame_sha256'],p['frame_bytes'],p['node_count'],p['child_refs'],p['identifier_count'],p['actual_output_sha256'],p['actual_workspace_sha256'],p['actual_membership'],p['actual_flags_counts'],p['fixed_point_rounds'],p['actual_return_bytes'])
# Direct native AST results versus actual prior raw flags and independent original
# final function membership and expression predicate on every projected node.
def check_module(module,label):
 total,flags,binding,r=native.plan_author_scalar_totality(module,manifest=TM,manifest_sha256=td);p=prior_rows[label];check_receipt(r,p)
 packet,names0,objects,*_=frame(module);assert total==gen.total_scalar_functions(module.body)
 ref=object.__new__(gen.Builder);ref.total_calls=total
 assert all((v==1)==ref.total_scalar_expression(obj) for v,obj in zip(flags,objects,strict=True));return r
actual_direct=[check_module(ast.parse(gen.source_program()),'author')]+[check_module(m,label) for label,m in modules().items()]
# Selected route must never invoke any original hosted predicate/compaction/fold.
with patch.object(gen.Builder,'total_scalar_expression',side_effect=AssertionError('hosted expression predicate forbidden')),patch.multiple(gen,total_scalar_functions=lambda *a,**k: (_ for _ in ()).throw(AssertionError('hosted totality forbidden')),compact_authoring_cfg=lambda *a,**k: (_ for _ in ()).throw(AssertionError('hosted compaction forbidden')),fold_authoring_constants=lambda *a,**k: (_ for _ in ()).throw(AssertionError('hosted fold forbidden'))):
 actual,actual_names,tr,lr,fr,cr=gen.document_native_totality_liveness_forwarding_fold(totality_manifest=TM,totality_manifest_sha256=td,liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd,fold_manifest=CM,fold_manifest_sha256=cd)
assert actual==reference and actual_names==names and tr['raw_author_core_sha256']==raw_sha and tr['selected_builder_expression_queries']==prior['actual_selected_builder_expression_queries'];check_receipt(tr,prior_rows['author']);assert len(lr)==126 and fr==prior['native_forwarding_receipt'] and cr==prior['native_fold_receipt']
rendered=render_assembly(actual).encode();assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(rendered)==prior['final_author_sha256']
assert gen.document_native_liveness(manifest=LM,manifest_sha256=ld)[0]==reference
assert gen.document_native_liveness_fold(liveness_manifest=LM,liveness_manifest_sha256=ld,fold_manifest=CM,fold_manifest_sha256=cd)[0]==reference
assert gen.document_native_liveness_forwarding_fold(liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd,fold_manifest=CM,fold_manifest_sha256=cd)[0]==reference
invalid=[]
def refused(label,action):
 try:action()
 except (ValueError,TypeError,OSError) as e:invalid.append({'name':label,'error_type':type(e).__name__,'message':str(e)})
 else:raise AssertionError('unexpected native totality API acceptance '+label)
module=ast.parse('def f(x:u64)->u64:\n    return x\n')
def candidate(p=TM,h=td,doc=module):return native.plan_author_scalar_totality(doc,manifest=p,manifest_sha256=h)
with tempfile.TemporaryDirectory() as t:
 selection=Path(t);negative_manifest=selection/'manifest.json';negative_manifest.write_bytes(raw);(selection/native.IMAGE_NAME).write_bytes(image)
 with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached mapping')):
  for k,v in expected.items():
   bad=selection/('bad-'+k+'.json');m=deepcopy(expected);m[k]=0 if k=='matching_current_cold' else str(v)+'x';bad.write_text(json.dumps(m));refused('manifest-'+k,lambda:candidate(bad,sha(bad.read_bytes())))
  refused('manifest-missing-sha',lambda:candidate(TM,None));refused('manifest-wrong-sha',lambda:candidate(TM,'a'*64))
  duplicate=selection/'duplicate.json';duplicate.write_text(raw.decode().replace('{','{"schema":"duplicate",',1));refused('duplicate-json-field',lambda:candidate(duplicate,sha(duplicate.read_bytes())))
  bad=selection/'changed.hepta';bad.write_bytes(b'wrong source')
  with patch.object(native,'SOURCE',bad):refused('changed-package-source',candidate)
  (selection/native.IMAGE_NAME).write_bytes(image[:-1]+bytes([image[-1]^1]));refused('changed-image',lambda:candidate(negative_manifest,td));(selection/native.IMAGE_NAME).write_bytes(image)
  refused('non_module_ast',lambda:candidate(doc=ast.Name(id='x')))
  refused('top129',lambda:candidate(doc=ast.parse('\n'.join(f'def f{i}(x:u64)->u64:\n    return x' for i in range(129)))))
raw_refusals=[];owner=native.NativeHiaJsonImage(image,native.IMAGE_SHA256)
try:
 owner._bind_manifest_source(native.SOURCE_SHA256)
 for b in prior['actual_raw_refusals']:
  packet=bytes.fromhex(b['packet_hex']);cap=b['output_bytes'];work=b['workspace_bytes'];status,out,ws=native._invoke(owner,image,packet,cap,work)
  assert status==b['actual_status'] and out==b'\xa5'*cap and ws==b'\x6b'*work and sha(out)==b['output_sha256'] and sha(ws)==b['workspace_sha256']
  raw_refusals.append({'name':b['name'],'actual_status':status,'frame_sha256':sha(packet),'output_sha256':sha(out),'workspace_sha256':sha(ws),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(raw_refusals)==29 and sha(TM.read_bytes())==td and sha((TM.parent/native.IMAGE_NAME).read_bytes())==native.IMAGE_SHA256
report={'status':'SCOPED_EXPLICIT_DEVELOPER_NATIVE_TOTALITY_API_PASS','actual_package_origin':'source' if PACKAGE==R else 'isolated-installed','current_source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'package_source_sha256':sha(native.SOURCE.read_bytes()),'package_api_sha256':sha(Path(native.__file__).read_bytes()),'package_frame_sha256':sha(Path(sys.modules['hepta.hia_author_totality_frame'].__file__).read_bytes()),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'prior_2016_raw_report_sha256':sha(prior_raw),'totality_manifest_sha256':td,'author_bytes':len(rendered),'author_sha256':sha(rendered),'actual_direct_ast_calls':len(actual_direct),'actual_author_nodes':tr['node_count'],'actual_author_membership':tr['actual_membership'],'selected_expression_queries':len(tr['selected_builder_expression_queries']),'actual_liveness_receipts':len(lr),'actual_forward_receipts':fr['actual_native_functions'],'actual_fold_blocks':cr['actual_native_blocks'],'default_and_prior_routes_equal':True,'prior_full_native_raw_result_equivalence':True,'selected_hosted_totality_expression_compaction_and_fold_forbidden':True,'refusals':invalid,'actual_raw_transactional_refusals':raw_refusals,'direct_ast_receipts':actual_direct,'totality_receipt':tr,'forward_receipt':fr,'native_fold_receipt':cr,'matching_current_cold':False,'default_changed':False,'target_execution':False}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('direct_ast_receipts','totality_receipt','forward_receipt','native_fold_receipt')},sort_keys=True))
