"""Inventory exact retained data for public custody; execute no product code."""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PREFIX = 'docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/construct-export-originals-v1/'

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def encoded(value):
    return (json.dumps(value,sort_keys=True,indent=2)+'\n').encode()

reader = json.loads((ROOT/'readback-v1/RESULT.json').read_bytes())
assert reader['status'] == 'PASS'
paths = ['RUN_API.json','JOBS_API.json','ARTIFACTS_API.json','JOBLOG.txt',
         'DOWNLOAD_READBACK.json','ACTUAL_METADATA.json','download_original.py',
         'read_original.py','bind_reader.py','READER_BINDING.json','READER_BINDING.diff',
         'READER_STDOUT.txt','READER_STDERR.txt','prepare_custody.py']
paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'readback-v1').rglob('*')) if p.is_file()]
paths += [str(p.relative_to(ROOT)) for p in sorted((ROOT/'original-sources').rglob('*')) if p.is_file()]
assert len(paths) == len(set(paths))
rows = [dict(path=PREFIX+p, local=str(ROOT/p), mode='100644', **pin((ROOT/p).read_bytes())) for p in paths]
draft=Path('/tmp/runtime-private-header-construct1919-001/read-original-draft')
for p in ['RETAINED_READ_ORIGINAL.py','prepare_reader.py','read_original_unbound.py','SOURCE.diff','EDITS.json','STATIC.json','RESTORE.json']:
    rows.append(dict(path=PREFIX+'reader-prepared/'+p,local=str(draft/p),mode='100644',**pin((draft/p).read_bytes())))
archive=ROOT/'original.zip'
raw=archive.read_bytes()
assert pin(raw)==reader['archive']
parts=[]
size=3*1024*1024
for i,at in enumerate(range(0,len(raw),size)):
    part=raw[at:at+size]
    parts.append(dict(path=PREFIX+f'artifact/ORIGINAL.zip.part{i:02d}',local=str(archive),offset=at,mode='100644',**pin(part)))
index=dict(schema='hepta.audit.original-construct-export-public-data-index.v1',
           product_source=reader['source_head'],product_tree=reader['source_tree'],
           run_id=reader['run_id'],job_id=reader['job_id'],attempt=reader['attempt'],
           artifact_id=reader['artifact_id'],archive=reader['archive'],
           member_count=reader['member_count'],expanded_bytes=reader['expanded_bytes'],
           full_member_readback=reader['status'],parts=[{k:v for k,v in p.items() if k not in ('local','mode')} for p in parts],
           publication_complete=False,whole_cold_qualified=False,whole_native_delivery_qualified=False)
(ROOT/'PARTS_PREPARED.json').write_bytes(encoded(index))
rows.append(dict(path=PREFIX+'PARTS_PREPARED.json',local=str(ROOT/'PARTS_PREPARED.json'),mode='100644',**pin(encoded(index))))
(ROOT/'PUBLIC_FILES.json').write_bytes(encoded(dict(prefix=PREFIX,files=rows,parts=parts)))
print(json.dumps(dict(files=len(rows),bytes=sum(r['bytes'] for r in rows),parts=len(parts),archive=pin(raw))))
