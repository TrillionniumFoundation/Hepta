"""Actual selected native author forwarding, source or isolated installed package."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import gzip,hashlib,json,struct,sys,tempfile
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
R,PACKAGE,LM,FM,CM,PRIOR,OUTPUT=map(lambda x:Path(x).resolve(),sys.argv[1:8]);sys.path[:0]=[str(PACKAGE),str(R)]
from hepta import hia_author_forwarding_native as native
from hepta import hia_author_liveness_native as live
from hepta import hia_author_constant_fold_native as fold
from hepta.hia_author_forwarding_frame import frame,apply
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program,HIAProgramRejected
from tools import generate_hia_selfhost as gen
from tools.generate_hia_author_forwarding import generate
from tests.test_hia_author_forwarding_native import controls
sha=lambda b:hashlib.sha256(b).hexdigest()
for m in (native,live,fold):assert Path(m.__file__).resolve().parent==PACKAGE/'hepta'
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py' and native.SOURCE.resolve()==PACKAGE/'hepta/hia_author_forwarding.hepta' and not OUTPUT.exists()
with tempfile.TemporaryDirectory() as t:
 out=Path(t)/'forward.hepta';g=generate(R,out);assert out.read_bytes()==native.SOURCE.read_bytes() and g['source_sha256']==native.SOURCE_SHA256 and g['core_sha256']==native.CORE_SHA256
prior_raw=gzip.decompress(PRIOR.read_bytes());prior=json.loads(prior_raw);assert sha(prior_raw)=='20239bd0488e718fd62c91661bcf89747849fd1e46eb35c3db15f6a4e4f708ea'
ld,fd,cd=map(lambda p:sha(p.read_bytes()),(LM,FM,CM));raw,image=native._admit(FM,fd);expected=json.loads(raw)
assert ld==prior['actual_rows'][0]['native_liveness_receipt']['manifest_sha256'] and cd==prior['native_fold_receipt']['manifest_sha256']
rawdoc,names=gen.document(compact=False);reference=gen.document()[0];compact=gen.compact_authoring_cfg(rawdoc);synth=controls();reference_synth=gen.compact_authoring_cfg(synth)
# Neither original hosted compact nor fold may be called by explicitly selected route.
with patch.multiple(gen,compact_authoring_cfg=lambda *a,**k: (_ for _ in ()).throw(AssertionError('selected hosted compact forbidden')),fold_authoring_constants=lambda *a,**k: (_ for _ in ()).throw(AssertionError('selected hosted fold forbidden'))):
 actual,actual_names,lr,fr,cr=gen.document_native_liveness_forwarding_fold(liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd,fold_manifest=CM,fold_manifest_sha256=cd)
 got,synth_lr,synth_fr=native.compact_authoring_cfg_native_forwarding(synth,liveness_manifest=LM,liveness_manifest_sha256=ld,forward_manifest=FM,forward_manifest_sha256=fd)
assert actual==reference and actual_names==names and got==reference_synth and len(lr)==126 and len(synth_lr)==10
rendered=render_assembly(actual).encode();assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes() and sha(rendered)==prior['final_author_sha256']
rows=fr['functions']+synth_fr['functions'];assert len(rows)==len(prior['actual_rows'])==136
for a,b,l in zip(rows,prior['actual_rows'],[*lr,*synth_lr],strict=True):
 assert l==b['native_liveness_receipt']
 assert (a['function'],a['frame_sha256'],a['result_sha256'],a['workspace_sha256'],a['native_return'],a['blocks_before'],a['edges_before'],a['removed'],a['blocks_after'])==(b['function'],b['frame_sha256'],b['actual_output_sha256'],b['actual_workspace_sha256'],b['native_return'],b['blocks_before'],b['edges_before'],b['removed'],b['blocks_after'])
assert cr==prior['native_fold_receipt']
assert gen.document_native_liveness(manifest=LM,manifest_sha256=ld)[0]==reference
assert gen.document_native_liveness_fold(liveness_manifest=LM,liveness_manifest_sha256=ld,fold_manifest=CM,fold_manifest_sha256=cd)[0]==reference
invalid=[]
def refused(label,action):
 try:action()
 except (ValueError,TypeError,OSError) as e:invalid.append({'name':label,'error_type':type(e).__name__,'message':str(e)})
 else:raise AssertionError('unexpected native forwarding API acceptance '+label)
def candidate(p=FM,h=fd,doc=synth):return native.forward_authoring_cfg_native(doc,manifest=p,manifest_sha256=h)
with tempfile.TemporaryDirectory() as t:
 selection=Path(t);negative_manifest=selection/'manifest.json';negative_manifest.write_bytes(raw);(selection/native.IMAGE_NAME).write_bytes(image)
 with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached native mapping')):
  for k,v in expected.items():
   bad=selection/('bad-'+k+'.json');m=deepcopy(expected);m[k]=0 if k=='matching_current_cold' else str(v)+'x';bad.write_text(json.dumps(m));refused('manifest-'+k,lambda:candidate(bad,sha(bad.read_bytes())))
  refused('manifest-missing-sha',lambda:candidate(FM,None));refused('manifest-wrong-sha',lambda:candidate(FM,'a'*64))
  duplicate=selection/'duplicate.json';duplicate.write_text(raw.decode().replace('{','{"schema":"duplicate",',1));refused('duplicate-json-field',lambda:candidate(duplicate,sha(duplicate.read_bytes())))
  bad=selection/'changed.hepta';bad.write_bytes(b'wrong source')
  with patch.object(native,'SOURCE',bad):refused('changed-package-source',candidate)
  (selection/native.IMAGE_NAME).write_bytes(image[:-1]+bytes([image[-1]^1]));refused('changed-image',lambda:candidate(negative_manifest,fd));(selection/native.IMAGE_NAME).write_bytes(image)
  bad=deepcopy(synth);f=next(f for f in bad['functions'] if f['name']=='entry_preserved');f['blocks'][0]['term']['target']='start';refused('invalid-original-entry',lambda:candidate(doc=bad))
# Host relay guards checked independently with structural injected malformed neutral-plan bytes.
f=synth['functions'][0];packet,names0,br,er=frame(f);n=len(br);e=len(er)
neutral=struct.pack('<4Q',int.from_bytes(b'HIAFWD01','little'),n,e,0)+struct.pack('<'+'Q'*n,*([1]*n))+b''.join(struct.pack('<19Q',*v) for v in er)
assert apply(f,names0,br,er,neutral)==(f,0)
for label,offset,value in [('bad-result-magic',0,0),('bad-result-count',8,999),('bad-result-active-entry',32,0),('bad-result-edge-source',32+8*n,999),('bad-result-target',32+8*n+8,n)]:
 b=bytearray(neutral);struct.pack_into('<Q',b,offset,value);refused(label,lambda:apply(f,names0,br,er,bytes(b)))
raw_refusals=[];owner=native.NativeHiaJsonImage(image,native.IMAGE_SHA256)
try:
 owner._bind_manifest_source(native.SOURCE_SHA256)
 for b in prior['actual_raw_refusals']:
  packet=bytes.fromhex(b['packet_hex']);cap=b['output_bytes'];work=b['workspace_bytes'];status,out,ws=native._invoke(owner,image,packet,cap,work)
  assert status==b['actual_status'] and out==b'\xa5'*cap and ws==b'\x6b'*work and sha(out)==b['output_sha256'] and sha(ws)==b['workspace_sha256']
  raw_refusals.append({'name':b['name'],'actual_status':status,'frame_sha256':sha(packet),'output_sha256':sha(out),'workspace_sha256':sha(ws),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(raw_refusals)==29 and sha(FM.read_bytes())==fd and sha((FM.parent/native.IMAGE_NAME).read_bytes())==native.IMAGE_SHA256
report={'status':'SCOPED_EXPLICIT_DEVELOPER_NATIVE_FORWARDING_API_PASS','actual_package_origin':'source' if PACKAGE==R else 'isolated-installed','current_source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'package_source_sha256':sha(native.SOURCE.read_bytes()),'package_api_sha256':sha(Path(native.__file__).read_bytes()),'package_frame_sha256':sha(Path(sys.modules['hepta.hia_author_forwarding_frame'].__file__).read_bytes()),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'prior_2007_raw_report_sha256':sha(prior_raw),'forward_manifest_sha256':fd,'author_bytes':len(rendered),'author_sha256':sha(rendered),'actual_liveness_receipts':len(lr)+len(synth_lr),'actual_native_forwarding_receipts':len(rows),'actual_native_fold_blocks':cr['actual_native_blocks'],'default_and_prior_routes_equal':True,'prior_full_native_raw_result_equivalence':True,'selected_hosted_compaction_and_fold_forbidden':True,'refusals':invalid,'actual_raw_transactional_refusals':raw_refusals,'forward_receipt':fr,'synthetic_forward_receipt':synth_fr,'native_fold_receipt':cr,'matching_current_cold':False,'default_changed':False,'target_execution':False}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('forward_receipt','synthetic_forward_receipt','native_fold_receipt')},sort_keys=True))
