"""Bind original data-only normal reader to the actual new run; no product execution."""
import ast, hashlib, json
from pathlib import Path
HERE=Path(__file__).resolve().parent
source=HERE.parent/'normal53-original-data-unbound-001/read_normal53_original.py'
raw=source.read_bytes()
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
assert pin(raw)['git_blob']=='5774699d65c4599bb428e6195e5029bdd229ff24'
values={'RUN':49664052864,'JOB':152970173406,'HEAD':'27cf72205df9af0c740f13c1f54acc078ee2b0df',
 'TREE':'21d6514982d9a055a45e321b7de81a98d41835b2','RUNNER':'2bb46e57de27a865df47e6c839f31cb52b2d06f1',
 'RUNNER_TREE':'078101e958f8e5e9eb6bd20a5e948e6c0b438f42',
 'OBSERVER_SHA':'ace6a496e07a0fc474c8a94b6fb2765a2f0dbcd6e5a070204458e035acf7182f',
 'OBSERVER_BLOB':'f665e5917a66792980fd34953da0cb08631f77ba','OBSERVER_BYTES':52497}
before=raw.decode(); after=before
edits=[('\n'+k+' = None\n','\n'+k+' = '+repr(v)+'\n') for k,v in values.items()]
edits.append(('COUNT, TOTAL = None, None','COUNT, TOTAL = 11344, 722051693'))
for old,new in edits:
    assert after.count(old)==1
    after=after.replace(old,new,1)
restored=after
for old,new in reversed(edits):
    assert restored.count(new)==1
    restored=restored.replace(new,old,1)
assert restored==before
fn=lambda s:[(n.name,ast.get_source_segment(s,n)) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)]
assert fn(before)==fn(after) and len(fn(before))==7
(HERE/'read_normal_original.py').write_text(after)
report={'schema':'hepta.normal61-original-local-data-reader-binding.v1','status':'BOUND_NOT_EXECUTED',
 'original_reader':pin(raw),'bound_reader':pin(after.encode()),'bindings':{**values,'COUNT':11344,'TOTAL':722051693},
 'original_seven_functions_whole_bytes_equal':True,'complete_inverse_equal':True,
 'actual_artifact_not_yet_bound':True,'actual_member_count_not_assumed':True,
 'actual_changed_files_not_assumed':True,'reader_executed':False,'product_executed':False,
 'whole_cold_qualified':False}
(HERE/'READER_BINDING_REVIEW.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'reader':pin(after.encode()),'review':pin((HERE/'READER_BINDING_REVIEW.json').read_bytes())}))
