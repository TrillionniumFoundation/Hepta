"""Exact fixed source-only prereg review gate; no native/build invocation."""
from pathlib import Path
import json,hashlib,sys
if not __debug__:raise SystemExit('active assertions required')
D=Path(sys.argv[1]).resolve();H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
p=D/'REVIEWED-PROPOSED-ACTUAL-PREREG.json';review=json.loads(p.read_text())
assert review['status']=='SOURCE_ONLY_REVIEWED_PROPOSED_MODE2_ACTUAL_NOT_APPROVED_NOT_RUN'
a=json.loads((D/'APPROVED-ACTUAL-PREREG.json').read_text())
assert a['status']=='PARENT_APPROVED_EXACT_MODE2_ORIGINAL_COMPILER_DETACHED_ACTUAL' and a['reviewed_prereg_sha256']==H(p)
assert a['historical_lower_and_two_build_approved'] is True and a['actual_detached_original_corpus_approved'] is True
for name,digest in review['files'].items():assert H(D/name)==digest,name
W=D.parent
for rec in json.loads((D/'SOURCE-ONLY-PREREG.json').read_text())['authentic_pins']:
 f=W/rec['path'];assert f.stat().st_size==rec['bytes'] and H(f)==rec['sha256'],f
print('PASS_EXACT_MODE2_REVIEW_BOUND_SOURCE_INPUT_CUSTODY')
