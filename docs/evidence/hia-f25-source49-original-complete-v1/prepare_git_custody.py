"""Retain the complete actual original ZIP as bounded canonical data carriers."""
from pathlib import Path
import base64
import hashlib
import json

ROOT=Path('/workspace/scratch/a0c846c577cc/f25-source49-original-root')
ZIP=Path('/tmp/hia-f25-source49-original-a0c846c577cc.zip')
DEST=Path('/tmp/hia-f25-source49-git-carriers-a0c846c577cc-v1')
REPO='docs/evidence/hia-f25-source49-original-complete-v1'
DEST.mkdir(mode=0o700,exist_ok=False)
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
raw=ZIP.read_bytes()
readback=json.loads((ROOT/'all-members-readback.json').read_bytes())
assert {k:pin(raw)[k] for k in ('bytes','sha256')}==readback['archive']
assert pin(raw)['bytes']==11022236 and len(readback['members'])==178
chunks=[]
for number,offset in enumerate(range(0,len(raw),524288)):
    decoded=raw[offset:offset+524288]
    carrier=base64.b64encode(decoded)+b'\n'
    path=DEST/('original-zip.part-%03d.b64'%number)
    with path.open('xb') as stream:stream.write(carrier)
    assert base64.b64decode(path.read_bytes(),validate=False)==decoded
    chunks.append({'path':REPO+'/carriers/'+path.name,'local_path':str(path),
                   'offset':offset,'decoded':pin(decoded),**pin(carrier)})
files=[]
for name in ('read_all_members.py','all-members-readback.json','read_original_pass.py',
             'original-pass-read.json','adapt_complete_reader.py','reader-adaptation-review.json',
             'download-result.json','prepare_git_custody.py'):
    path=ROOT/name;content=path.read_bytes()
    files.append({'path':REPO+'/'+name,'local_path':str(path),**pin(content)})
manifest={'schema':'hepta.f25.source49-complete-original-zip-custody.v1',
          'original_archive':pin(raw),'artifact_id':15842029085,'source_commit':'524da27dc40a5f88911699710be27be7696259ab',
          'run':47326978365,'source_job':145020535745,'step':49,
          'complete_original_members':178,'complete_original_decoded_bytes':684654961,
          'complete_raw_public_records':23466,'original_budget_seconds':1800,
          'actual_complete_gate_seconds':1649.7651370619997,
          'original_v4_gate_pass':True,'raw_v3_status':'HOLD','original_v1_qualified':False,
          'whole_stack_qualified':False,'prior_result_replaced':False,
          'archive_carriers':chunks,'reader_and_reports':files,
          'fresh_git_custody_status':'PENDING',
          'source_fixture_identity':'Exact F25 source inventory and original248/derived7574/oracle whole files are independently pinned by the complete reader; inputs remain exact product commit files.'}
out=ROOT/'git-custody-manifest.json'
with out.open('x') as stream:stream.write(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
print(json.dumps({'carrier_count':len(chunks),'carrier_bytes':sum(r['bytes'] for r in chunks),'archive':pin(raw),'manifest':pin(out.read_bytes())}))
