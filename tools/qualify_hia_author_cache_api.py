"""Actual explicit native cache package and five-stage author chain qualification."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,sys,tempfile
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
R,PACKAGE,TM,MM,LM,FM,CM,PRIOR,OUTPUT=map(lambda x:Path(x).resolve(),sys.argv[1:10]);sys.path[:0]=[str(PACKAGE),str(R)]
from hepta import hia_author_cache_native as native
from hepta import hia_author_totality_native as totality
from hepta import hia_author_liveness_native as live
from hepta import hia_author_forwarding_native as forward
from hepta import hia_author_constant_fold_native as fold
from hepta.hia_author_cache_frame import Relay
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
from tools.generate_hia_author_cache import generate
from tests.test_hia_author_cache_native import builder_node,controls
sha=lambda b:hashlib.sha256(b).hexdigest()
for m in (native,totality,live,forward,fold):assert Path(m.__file__).resolve().parent==PACKAGE/'hepta'
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and native.SOURCE.resolve()==PACKAGE/'hepta/hia_author_cache.hepta' and not OUTPUT.exists()
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'cache.hepta';g=generate(R,out);assert out.read_bytes()==native.SOURCE.read_bytes() and g['source_sha256']==native.SOURCE_SHA256 and g['core_sha256']==native.CORE_SHA256
prior_raw=gzip.decompress(PRIOR.read_bytes());prior=json.loads(prior_raw);assert sha(prior_raw)=='44df87ff8c0d337db58b8c4d6fcc4380719dbfe536459ffba738f4cc8ab51beb'
td,md,ld,fd,cd=map(lambda p:sha(p.read_bytes()),(TM,MM,LM,FM,CM));raw,image=native._admit(MM,md);expected=json.loads(raw)
assert td==prior['native_totality_receipt']['manifest_sha256'] and fd==prior['native_forwarding_receipt']['manifest_sha256'] and cd==prior['native_fold_receipt']['manifest_sha256']
rawdoc,names=gen.document(compact=False);reference=gen.document()[0];raw_sha=verify_program(rawdoc).sha256
# Explicit selected path must not exercise any hosted original author decisions.
forbidden=lambda *a,**k: (_ for _ in ()).throw(AssertionError('selected hosted author pass forbidden'))
with patch.multiple(gen.Builder,total_scalar_expression=forbidden,op=forbidden,c=forbidden),patch.multiple(gen,total_scalar_functions=forbidden,compact_authoring_cfg=forbidden,fold_authoring_constants=forbidden):
 actual,actual_names,tr,mr,lr,fr,cr=gen.document_native_totality_memo_liveness_forwarding_fold(totality_manifest=TM,totality_manifest_sha256=td,memo_manifest=MM,memo_manifest_sha256=md,liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd,fold_manifest=CM,fold_manifest_sha256=cd)
 engine=native.AuthorMemoImage(manifest=MM,manifest_sha256=md)
 with engine:
  b=native.make_memo_author_builder(gen.Builder,engine)(builder_node(),{},{});controls(b)
 synth=engine.receipt()
assert actual==reference and actual_names==names and tr['raw_author_core_sha256']==raw_sha and tr['selected_builder_expression_queries']==prior['native_totality_queries']
assert {k:v for k,v in tr.items() if k not in ('selected_builder_expression_queries','raw_author_core_sha256')}==prior['native_totality_receipt']
assert len(lr)==126 and fr==prior['native_forwarding_receipt'] and cr==prior['native_fold_receipt']
assert mr['actual_function_scopes']==126 and mr['actual_events']==9052 and mr['actual_reuses']==825 and synth['actual_events']==99 and synth['actual_reuses']==38
assert {**mr['events'],**synth['events']}==prior['actual_event_rows']
rendered=render_assembly(actual).encode();assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(rendered)==prior['final_author_sha256']
assert gen.document_native_totality_liveness_forwarding_fold(totality_manifest=TM,totality_manifest_sha256=td,liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd,fold_manifest=CM,fold_manifest_sha256=cd)[0]==reference
assert gen.document_native_liveness_forwarding_fold(liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd,fold_manifest=CM,fold_manifest_sha256=cd)[0]==reference
assert gen.document_native_liveness_fold(liveness_manifest=LM,liveness_manifest_sha256=ld,fold_manifest=CM,fold_manifest_sha256=cd)[0]==reference
assert gen.document_native_liveness(manifest=LM,manifest_sha256=ld)[0]==reference
invalid=[]
def refused(label,action):
 try:action()
 except (ValueError,TypeError,OSError) as e:invalid.append({'name':label,'error_type':type(e).__name__,'message':str(e)})
 else:raise AssertionError('unexpected native cache API acceptance '+label)
def admission(p=MM,h=md):
 with native.AuthorMemoImage(manifest=p,manifest_sha256=h):pass
with tempfile.TemporaryDirectory() as t:
 selection=Path(t);negative_manifest=selection/'manifest.json';negative_manifest.write_bytes(raw);(selection/native.IMAGE_NAME).write_bytes(image)
 with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached mapping')):
  for k,v in expected.items():
   bad=selection/('bad-'+k+'.json');m=deepcopy(expected);m[k]=0 if k=='matching_current_cold' else str(v)+'x';bad.write_text(json.dumps(m));refused('manifest-'+k,lambda:admission(bad,sha(bad.read_bytes())))
  refused('manifest-missing-sha',lambda:admission(MM,None));refused('manifest-wrong-sha',lambda:admission(MM,'a'*64))
  duplicate=selection/'duplicate.json';duplicate.write_text(raw.decode().replace('{','{"schema":"duplicate",',1));refused('duplicate-json-field',lambda:admission(duplicate,sha(duplicate.read_bytes())))
  bad=selection/'changed.hepta';bad.write_bytes(b'wrong source')
  with patch.object(native,'SOURCE',bad):refused('changed-package-source',admission)
  (selection/native.IMAGE_NAME).write_bytes(image[:-1]+bytes([image[-1]^1]));refused('changed-image',lambda:admission(negative_manifest,md));(selection/native.IMAGE_NAME).write_bytes(image)
 unopened=native.AuthorMemoImage(manifest=MM,manifest_sha256=md);refused('incomplete_owner_receipt',unopened.receipt)
 refused('unopened_scope',lambda:unopened.scope('f'))
 relay=Relay();refused('unknown_opcode',lambda:relay.event('b0','bad',[],'u64',{}));refused('block_bounds',lambda:relay.event('b256','const',[],'u64',{},1,True));refused('history_bounds',lambda:relay.packet(b'',2049))
 with unopened as o:
  scope=o.scope('f');refused('duplicate_function_scope',lambda:o.scope('f'));refused('wrong_relay_scope',lambda:o.decide('f',Relay(),'b0','const',[],'u64',{},1,constant=1,is_constant=True))
raw_refusals=[];owner=native.NativeHiaJsonImage(image,native.IMAGE_SHA256)
try:
 owner._bind_manifest_source(native.SOURCE_SHA256)
 for b in prior['actual_raw_refusals']:
  packet=bytes.fromhex(b['packet_hex']);cap=b['output_bytes'];work=b['workspace_bytes'];status,out,ws=native._invoke(owner,image,packet,cap,work)
  assert status==b['actual_status'] and out==b'\xa5'*cap and ws==b'\x6b'*work and sha(out)==b['output_sha256'] and sha(ws)==b['workspace_sha256']
  raw_refusals.append({'name':b['name'],'actual_status':status,'frame_sha256':sha(packet),'output_sha256':sha(out),'workspace_sha256':sha(ws),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(raw_refusals)==36 and sha(MM.read_bytes())==md and sha((MM.parent/native.IMAGE_NAME).read_bytes())==native.IMAGE_SHA256
report={'status':'SCOPED_EXPLICIT_DEVELOPER_NATIVE_AUTHOR_CACHE_API_PASS','actual_package_origin':'source' if PACKAGE==R else 'isolated-installed','current_source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'package_source_sha256':sha(native.SOURCE.read_bytes()),'package_api_sha256':sha(Path(native.__file__).read_bytes()),'package_frame_sha256':sha(Path(sys.modules['hepta.hia_author_cache_frame'].__file__).read_bytes()),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'prior_2024_raw_report_sha256':sha(prior_raw),'memo_manifest_sha256':md,'author_bytes':len(rendered),'author_sha256':sha(rendered),'actual_author_events':mr['actual_events'],'actual_author_reuses':mr['actual_reuses'],'actual_synthetic_events':synth['actual_events'],'actual_synthetic_reuses':synth['actual_reuses'],'selected_expression_queries':len(tr['selected_builder_expression_queries']),'actual_liveness_receipts':len(lr),'actual_forward_receipts':fr['actual_native_functions'],'actual_fold_blocks':cr['actual_native_blocks'],'default_and_prior_routes_equal':True,'prior_full_native_raw_result_equivalence':True,'selected_hosted_cache_totality_compaction_fold_forbidden':True,'refusals':invalid,'actual_raw_transactional_refusals':raw_refusals,'memo_receipt':mr,'synthetic_receipt':synth,'totality_receipt':tr,'forward_receipt':fr,'native_fold_receipt':cr,'matching_current_cold':False,'default_changed':False,'target_execution':False}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('memo_receipt','synthetic_receipt','totality_receipt','forward_receipt','native_fold_receipt')},sort_keys=True))
