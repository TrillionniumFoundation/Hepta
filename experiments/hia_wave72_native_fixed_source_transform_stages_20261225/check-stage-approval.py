"""Exact review-bound source and input custody only."""
if not __debug__:raise SystemExit('active assertions required')
import hashlib,json,sys
from pathlib import Path
W=Path(sys.argv[1]);H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=W/'PROPOSED-STAGE-ACTUAL-PREREG.json';r=json.loads(p.read_bytes());a=json.loads((W/'APPROVED-STAGE-ACTUAL-PREREG.json').read_bytes())
assert a['status']=='PARENT_APPROVED_EXACT_W72_FIXED_SOURCE_TRANSFORM' and a['reviewed_prereg_sha256']==H(p) and a['historical_lower_and_two_build_approved'] is True and a['actual_detached_original_173_approved'] is True
for k,v in r['files'].items():assert H(W/k)==v,k
for k,v in r['authentic_files'].items():assert H(W/k)==v,k
print('PASS_EXACT_W72_REVIEW_BOUND_SOURCE_AND_INPUT_CUSTODY')
