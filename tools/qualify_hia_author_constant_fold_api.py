"""Direct explicit package author fold candidate and independently recorded native witness."""
if not __debug__:raise SystemExit('qualification requires active assertions')
import json,gzip,hashlib,sys,struct,shutil
from pathlib import Path
from copy import deepcopy
from unittest.mock import patch
R,PACKAGE,LIVEMANIFEST,SELECTED,PRIOR,OUTPUT=map(lambda x:Path(x).resolve(),sys.argv[1:7]);sys.path[:0]=[str(PACKAGE),str(R)]
# Bind actual package owner before author tools add their own checkout root.
from hepta import hia_author_constant_fold_native as native
from hepta import hia_author_liveness_native as live_native
from hepta.hia_author_constant_fold_frame import frame,apply
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_program import verify_program
from tools import generate_hia_selfhost as gen
from tools.generate_hia_author_constant_fold import generate
from tests.test_hia_author_constant_fold_native import controls
sha=lambda b:hashlib.sha256(b).hexdigest()
assert Path(gen.__file__).resolve()==R/'tools/generate_hia_selfhost.py'
assert Path(native.__file__).resolve()==PACKAGE/'hepta/hia_author_constant_fold_native.py'
assert Path(live_native.__file__).resolve()==PACKAGE/'hepta/hia_author_liveness_native.py'
assert native.SOURCE.resolve()==PACKAGE/'hepta/hia_author_constant_fold.hepta' and sha(native.SOURCE.read_bytes())==native.SOURCE_SHA256
assert not OUTPUT.exists()
import tempfile
with tempfile.TemporaryDirectory() as t:
    regenerated=Path(t)/'fold.hepta';authored=generate(R,regenerated)
    assert regenerated.read_bytes()==native.SOURCE.read_bytes() and authored['source_sha256']==native.SOURCE_SHA256 and authored['core_sha256']==native.CORE_SHA256
prior=json.loads(gzip.decompress(PRIOR.read_bytes()));assert sha(gzip.decompress(PRIOR.read_bytes()))=='1d35f8340e36bf5041f2f50ab703e87ac0e91cd56ffcd09a9b6a17436ed1c33b'
# Only copy exact independently pinned external image for negative fixture mutations;
# original selected positive route uses the caller-owned manifest unchanged.
digest=sha(SELECTED.read_bytes());assert digest=='860682152f8314e50b2d6df72f81984a920fbacb982b980c7bfdbac325ff36bc'
ld=sha(LIVEMANIFEST.read_bytes());assert ld==prior['native_liveness_manifest_sha256']
raw,image=native._admit(SELECTED,digest)
expected=json.loads(raw);manifest=SELECTED
negative_tmp=tempfile.TemporaryDirectory();selection=Path(negative_tmp.name);negative_manifest=selection/'manifest.json';negative_manifest.write_bytes(raw);(selection/native.IMAGE_NAME).write_bytes(image)
original=gen.fold_authoring_constants
raw,names=gen.document(compact=False);compact=gen.compact_authoring_cfg(raw);reference=original(compact);synthetic=controls();ref_synthetic=original(synthetic)
# Any selected hosted fold fallback, including on invalid input, is an error.
with patch.object(gen,'fold_authoring_constants',side_effect=AssertionError('selected hosted fold forbidden')):
 actual,actual_names,liveness,receipt=gen.document_native_liveness_fold(liveness_manifest=LIVEMANIFEST,liveness_manifest_sha256=ld,fold_manifest=manifest,fold_manifest_sha256=digest)
 got,synthetic_receipt=native.fold_authoring_constants_native(synthetic,manifest=manifest,manifest_sha256=digest)
assert actual==reference and actual_names==names and got==ref_synthetic and len(liveness)==126
rendered=render_assembly(actual).encode();assert rendered==(R/'examples/hia_bootstrap/selfhost.hepta').read_bytes()
# Independently compare all native frame/output/workspace bytes from #1992.
rows=receipt['blocks']+synthetic_receipt['blocks'];assert len(rows)==len(prior['actual_decisions'])==1626
for a,b in zip(rows,prior['actual_decisions'],strict=True):
 assert (a['function'],a['block'],a['frame_sha256'],a['result_sha256'],a['workspace_sha256'],a['native_return'],a['counts'])==(b['function'],b['block'],b['frame_sha256'],b['actual_output_sha256'],b['actual_workspace_sha256'],b['actual_return'],b['counts'])
assert gen.document()[0]==reference and gen.document_native_liveness(manifest=LIVEMANIFEST,manifest_sha256=ld)[0]==reference
invalid=[]
def refused(label,action):
 try:action()
 except (ValueError,OSError,TypeError) as e:invalid.append({'name':label,'error_type':type(e).__name__,'message':str(e)})
 else:raise AssertionError('unexpected native author API acceptance: '+label)
def candidate(p=manifest,h=digest,doc=synthetic):return native.fold_authoring_constants_native(doc,manifest=p,manifest_sha256=h)
# Admission controls forbid native map construction; exact input is unmodified.
with patch.object(native,'NativeHiaJsonImage',side_effect=AssertionError('invalid admission reached native mapping')):
 for k,v in expected.items():
  bad=selection/('bad-'+k+'.json');m=deepcopy(expected);m[k]=0 if k=='matching_current_cold' else str(v)+'x'; bad.write_text(json.dumps(m));refused('manifest-'+k,lambda:candidate(bad,sha(bad.read_bytes())))
 refused('manifest-missing-sha',lambda:candidate(manifest,None));refused('manifest-wrong-sha',lambda:candidate(manifest,'a'*64))
 duplicate=selection/'duplicate.json';duplicate.write_text(manifest.read_text().replace('{','{"schema":"duplicate",',1));refused('duplicate-json-field',lambda:candidate(duplicate,sha(duplicate.read_bytes())))
 bad=selection/'bad-core.hepta';bad.write_bytes(b'wrong source');
 with patch.object(native,'SOURCE',bad):refused('changed-package-source',candidate)
 (selection/native.IMAGE_NAME).write_bytes(image[:-1]+bytes([image[-1]^1]));refused('changed-image',lambda:candidate(negative_manifest,digest));(selection/native.IMAGE_NAME).write_bytes(image)
 # The original full verifier must refuse before native selection.
 doc=deepcopy(synthetic);doc['functions'][0]['blocks'][0]['ops'][0]['attrs']['value']=256
 refused('invalid-original-core',lambda:candidate(doc=doc))
# Native-result structural guards also fail closed, independent of assertions.
packet,names0,records=frame(synthetic['functions'][0]['blocks'][0]);priorrow=next(r for r in prior['actual_decisions'] if (r['function'],r['block'])==(synthetic['functions'][0]['name'],synthetic['functions'][0]['entry']))
actual_out=bytes.fromhex(priorrow['actual_output_hex']);block=synthetic['functions'][0]['blocks'][0]
for label,offset,value in [('bad-result-magic',0,0),('bad-result-count',8,999),('bad-result-kind',32,99),('bad-result-alias',32+16*len(records)+8,999)]:
 b=bytearray(actual_out);struct.pack_into('<Q',b,offset,value);refused(label,lambda:apply(block,names0,records,bytes(b)))
# Reobserve each original malformed raw call with the same exact loaded image
# via the package mapping owner; complete output and workspace untouched.
raw,image=native._admit(manifest,digest);owner=native.NativeHiaJsonImage(image,native.IMAGE_SHA256)
raw_refusals=[]
try:
 owner._bind_manifest_source(native.SOURCE_SHA256)
 for b in prior['actual_refusals']:
  packet=bytes.fromhex(b['packet_hex']);cap=b['output_bytes'];work=b['workspace_bytes']
  status,out,ws=native._invoke(owner,image,packet,cap,work)
  assert status==b['actual_status'] and out==b'\xa5'*cap and ws==b'\x6b'*work
  assert sha(out)==b['actual_output_sha256'] and sha(ws)==b['actual_workspace_sha256']
  raw_refusals.append({'name':b['name'],'actual_status':status,'frame_sha256':sha(packet),'output_sha256':sha(out),'workspace_sha256':sha(ws),'input_and_guards_unchanged':True})
finally:owner._mapping.close()
assert len(raw_refusals)==26
assert sha((selection/native.IMAGE_NAME).read_bytes())==native.IMAGE_SHA256 and sha(manifest.read_bytes())==digest and sha((manifest.parent/native.IMAGE_NAME).read_bytes())==native.IMAGE_SHA256
negative_tmp.cleanup()
report={'status':'SCOPED_EXPLICIT_DEVELOPER_NATIVE_FOLD_API_PASS','current_source_support_sha256':sha((R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()),'actual_package_origin':'source' if PACKAGE==R else 'isolated-installed','fixed_selected_manifest_sha256':digest,'package_source_sha256':sha(native.SOURCE.read_bytes()),'package_api_sha256':sha(Path(native.__file__).read_bytes()),'package_frame_sha256':sha(Path(sys.modules['hepta.hia_author_constant_fold_frame'].__file__).read_bytes()),'author_api_sha256':sha(Path(gen.__file__).read_bytes()),'prior_1992_report_sha256':sha(gzip.decompress(PRIOR.read_bytes())),'author_bytes':len(rendered),'author_sha256':sha(rendered),'actual_liveness_receipts':len(liveness),'native_actual_blocks':len(rows),'original_default_equal':True,'prior_full_native_raw_result_equivalence':True,'selected_hosted_fold_forbidden':True,'refusals':invalid,'actual_raw_transactional_refusals':raw_refusals,'receipt':receipt,'synthetic_receipt':synthetic_receipt,'matching_current_cold':False,'default_changed':False,'target_execution':False}
OUTPUT.write_bytes(gzip.compress(json.dumps(report,sort_keys=True,separators=(',',':')).encode(),mtime=0));print(json.dumps({k:v for k,v in report.items() if k not in ('receipt','synthetic_receipt')},sort_keys=True))
