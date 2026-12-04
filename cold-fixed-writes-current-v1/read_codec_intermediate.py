"""Read exact original/candidate intermediate author views; no native execution."""
from pathlib import Path
import hashlib,importlib.util,json,sys
from unittest.mock import patch
sys.dont_write_bytecode=True
BASE=Path('/workspace/scratch/a0c846c577cc/cold-fixed-writes-current-v1')
ROOT=Path('/tmp/hia-cold-fixed-writes-codec-controls-a0c846c577cc-v1/source')
sys.path.insert(0,str(ROOT))
from tools import generate_hia_cold_qualification_driver as current
from tools import hia_cold_fixed_write_groups as fixed
before=BASE/'before/tools/generate_hia_cold_qualification_driver.py'
spec=importlib.util.spec_from_file_location('pinned_original_cold_policy_author',before)
original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
assert pin(before.read_bytes())['git_blob']=='eda61b122aff1cfc5423c4971a4e6340ebc5f55f'
with patch.object(original,'specialize',lambda source,**kwargs:source):
 historical_original=original.policy_source()
with patch.object(current,'specialize',lambda source,**kwargs:source):
 with patch.object(fixed,'guarded_literal_write_groups',lambda source:(source,())):
  historical_candidate=current.policy_source()
assert historical_original==historical_candidate
complete_current=current.policy_source()
complete_prior=fixed.original_source(complete_current)
assert complete_prior==original.policy_source()
assert pin(complete_prior.encode())['sha256']==fixed.ORIGINAL_POLICY_SHA256
for name,text in [('codec-unspecialized-historical.py.txt',historical_original),('codec-specialized-historical.py.txt',complete_prior)]:
 with (BASE/name).open('xb') as f:f.write(text.encode())
 assert (BASE/name).read_bytes()==text.encode()
report=dict(schema='hepta.cold-fixed-write.codec-intermediate-source-relation.v1',
 original_author=pin(before.read_bytes()),
 current_author=pin((ROOT/'tools/generate_hia_cold_qualification_driver.py').read_bytes()),
 fixed_helper=pin((ROOT/'tools/hia_cold_fixed_write_groups.py').read_bytes()),
 exact_unspecialized_original_equals_explicit_candidate_intermediate=True,
 unspecialized_original=pin(historical_original.encode()),
 exact_specialized_original_equals_complete_inverse=True,
 specialized_original=pin(complete_prior.encode()),complete_current=pin(complete_current.encode()),
 native_executed=False,whole_cold_qualified=False)
with (BASE/'codec-intermediate-relation.json').open('x') as f:f.write(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps(report,sort_keys=True))
