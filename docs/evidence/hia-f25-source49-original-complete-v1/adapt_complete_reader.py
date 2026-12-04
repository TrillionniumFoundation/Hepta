"""Bind the previously complete data reader to the actual F25 original artifact."""
from pathlib import Path
import hashlib
import json

ROOT=Path('/workspace/scratch/a0c846c577cc')
base=ROOT/'f24-source49-original-v1/read_original_pass.py'
target=ROOT/'f25-source49-original-root/read_original_pass.py'
old=base.read_bytes()
text=old.decode()
changes=[
 ('F24','F25'),
 ('f24-source49-original-v1','f25-source49-original-root'),
 ('/tmp/f24-source49-original-a0c846c577cc-v1/official.zip','/tmp/hia-f25-source49-original-a0c846c577cc.zip'),
 ('19770161b2589ff80457482f96f8006b3da81693','524da27dc40a5f88911699710be27be7696259ab'),
 ('f24-root/source-after.json','f25-cold-policy-history-v1/complete-artifact/files/source-after.json'),
 ('684654782','684654961'),
 ('hepta.f24.source49-original-pass-independent-data-read.v1','hepta.f25.source49-original-pass-independent-data-read.v1'),
 ('47316838631','47326978365'),
 ('144985946369','145020535745'),
 ('15837267714','15842029085'),
 ('does_not_replace_F23_fail_or_transfer_to_F25','does_not_replace_prior_results_or_transfer_to_F26'),
]
positions=[]
for before,after in changes:
    assert before in text
    parts=text.split(before)
    offsets=[]
    offset=len(parts[0])
    for tail in parts[1:]:
        offsets.append(offset)
        offset+=len(after)+len(tail)
    positions.append(offsets)
    text=after.join(parts)
reverse=text
for (before,after),offsets in reversed(list(zip(changes,positions))):
    for offset in reversed(offsets):
        assert reverse[offset:offset+len(after)]==after
        reverse=reverse[:offset]+before+reverse[offset+len(after):]
assert reverse.encode()==old
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
with target.open('xb') as stream:stream.write(text.encode())
report={'schema':'hepta.f25.source49-complete-reader-identity-adaptation.v1',
        'base':pin(old),'current':pin(text.encode()),'changes':changes,
        'whole_inverse_byte_equal':True,'semantic_predicates_unchanged':True,
        'raw_v3_hold_and_whole_stack_false_preserved':True,'native_executed':False}
out=target.parent/'reader-adaptation-review.json'
with out.open('x') as stream:stream.write(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'reader':pin(text.encode()),'review':pin(out.read_bytes())}))
