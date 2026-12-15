"""Retain the exact original ZIP in smaller complete transport parts."""
from pathlib import Path
import hashlib,json
BASE=Path(__file__).resolve().parent
OUT=BASE/'transport-3m'
PREFIX='docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-normal61-original-v1/transport-3m/'
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def physical(s):
    return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')]
raw=(BASE/'ORIGINAL_ARTIFACT.zip').read_bytes()
assert pin(raw)==dict(bytes=13275428,sha256='8c2ed4b400388619665ca93bf4b1a031c4549d325280916468581a5c399b693d',git_blob='37f5a51f49244080229b695944f682227be00e9f')
OUT.mkdir(mode=0o700,exist_ok=False)
parts=[]
for number,offset in enumerate(range(0,len(raw),3*1024*1024)):
    body=raw[offset:offset+3*1024*1024]
    name='actions-original.zip.part%02d'%number
    p=OUT/name;p.write_bytes(body);p.chmod(0o400)
    parts.append(dict(index=number,offset=offset,path=name,**pin(body)))
assert len(parts)==5 and b''.join((OUT/p['path']).read_bytes() for p in parts)==raw
assert all(0<p['bytes']<=3*1024*1024 for p in parts)
current=json.loads((BASE/'CUSTODY_IDENTITY.json').read_bytes())
current['ordered_parts']=parts
current['maximum_part_bytes']=3*1024*1024
current['original_six_mib_transport']={
    'prepared_commit':'bcc278fdaa66afacd580a5a4d3dc6228d79dd738',
    'parts_count':3,'replaced_for_active_consumer':True,
    'complete_git_readback_claimed':False,
    'observed_failure':'github.fetch_file on each attempted six-MiB part returned Transport closed; no security rejection and no product execution.',
    'preservation':'The prepared commit and original three part objects are retained as parent evidence. The active consumer binds only the five fully read-back three-MiB parts.'}
(OUT/'CURRENT_CUSTODY_IDENTITY.json').write_text(json.dumps(current,sort_keys=True,indent=2)+'\n')
selected={p['path']:OUT/p['path'] for p in parts}
selected['CURRENT_CUSTODY_IDENTITY.json']=OUT/'CURRENT_CUSTODY_IDENTITY.json'
selected['prepare_3m_publication.py']=Path(__file__)
for name in ('derive_capture_inventory_3m.py','CAPTURE_INVENTORY_3M_DERIVATION.json'):
    selected[name]=BASE.parent/'construct-data-count-unbound-001'/name
records=[]
for name,p in sorted(selected.items()):
    before=physical(p.lstat());body=p.read_bytes();after=physical(p.lstat())
    assert before==after
    records.append(dict(path=PREFIX+name,local_path=str(p),pin=pin(body),physical=after))
manifest={'schema':'hepta.audit.fixed-local-data-publication-inputs.v1','prefix':PREFIX,
    'full_original_zip':pin(raw),'prior_prepared_commit':'bcc278fdaa66afacd580a5a4d3dc6228d79dd738',
    'records':records}
data=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
(OUT/'PUBLICATION_INPUTS.json').write_bytes(data)
print(json.dumps({'parts':parts,'records':len(records),'manifest':pin(data)},sort_keys=True))
