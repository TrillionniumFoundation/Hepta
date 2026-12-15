"""Prepare fixed original data for Git custody; no product imports or execution."""
from pathlib import Path
import hashlib, json

BASE=Path(__file__).resolve().parent
PREFIX='docs/audit/evidence/native-archive-lz-branches-38b4/coherent-source-normal61-original-v1/'

def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),
        git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def physical(s):
    return [getattr(s,k) for k in ('st_dev','st_ino','st_mode','st_uid','st_gid','st_nlink','st_size','st_mtime_ns','st_ctime_ns')]

def load(path):
    return json.loads(path.read_bytes())

readback=load(BASE/'readback/READBACK.json')
assert readback['status']=='READBACK_PASS' and readback['member_count']==343 and readback['expanded_bytes']==51544387
assert readback['original_preseed_calls']==61 and readback['original_preparation_calls']==11
assert readback['source_head']=='27cf72205df9af0c740f13c1f54acc078ee2b0df'
assert readback['before_tree']==readback['after_tree']=='21d6514982d9a055a45e321b7de81a98d41835b2'
assert readback['changed_files']==0 and readback['prepared_source_freeze_permitted'] is True
run=load(BASE/'RUN_API.json'); jobs=load(BASE/'JOBS_API.json'); artifacts=load(BASE/'ARTIFACTS_API.json')
assert run['id']==49664052864 and run['run_attempt']==1 and run['status']=='completed' and run['conclusion']=='success'
assert run['head_sha']=='2bb46e57de27a865df47e6c839f31cb52b2d06f1'
assert jobs['total_count']==len(jobs['jobs'])==1
job=jobs['jobs'][0]
assert job['id']==152970173406 and job['status']=='completed' and job['conclusion']=='success'
assert all(s['status']=='completed' and s['conclusion']=='success' for s in job['steps'])
assert artifacts['total_count']==len(artifacts['artifacts'])==1
artifact=artifacts['artifacts'][0]
assert artifact['id']==16939965597 and artifact['workflow_run']['id']==run['id'] and not artifact['expired']
archive_path=BASE/'ORIGINAL_ARTIFACT.zip'
before=physical(archive_path.lstat()); archive=archive_path.read_bytes()
assert before==physical(archive_path.lstat())
assert pin(archive)==readback['artifact'] and len(archive)==artifact['size_in_bytes']==13275428
assert 'sha256:'+pin(archive)['sha256']==artifact['digest']
partdir=BASE/'parts';partdir.mkdir(mode=0o700,exist_ok=False)
parts=[]
for number,offset in enumerate(range(0,len(archive),6*1024*1024)):
    raw=archive[offset:offset+6*1024*1024]
    p=partdir/('actions-original.zip.part%02d'%number)
    p.write_bytes(raw);p.chmod(0o400)
    parts.append(dict(index=number,offset=offset,path=p.name,**pin(raw)))
assert b''.join((partdir/p['path']).read_bytes() for p in parts)==archive
assert len(parts)==3 and all(0<p['bytes']<=6*1024*1024 for p in parts)
prep=load(BASE/'readback/members/preparation/report.json')
seed=load(BASE/'readback/members/fresh-preseed/report.json')
outer=load(BASE/'readback/members/RESULT.json')
assert outer['changed_sources']==prep['changed_sources']==prep['changed_development_artifacts']==[]
assert prep['base_commit']==outer['source_head']==seed['current_root_derivations']['hia-cold-process-owner']['helper_source_head']==readback['source_head']
identity=dict(schema='hepta.audit.coherent-source-normal61-local-custody.v1',
    original_run_id=run['id'],original_job_id=job['id'],original_run_attempt=1,
    original_run_success=True,original_job_success=True,artifact_id=artifact['id'],
    source_head=readback['source_head'],source_tree=readback['source_tree'],
    source_files=readback['source_files'],source_bytes=readback['source_bytes_after'],
    source_changes=[],preparation_source_changes=[],preparation_development_changes=[],
    helper_head=seed['current_root_derivations']['hia-cold-process-owner']['helper_source_head'],
    preparation_base=prep['base_commit'],source_freeze_reused_without_new_commit=True,
    full_original_zip=pin(archive),ordered_parts=parts,maximum_part_bytes=6*1024*1024,
    all_original_members_retained_in_complete_zip=True,original_member_count=343,
    original_expanded_bytes=51544387,local_reader=pin((BASE/'read_normal_original.py').read_bytes()),
    original_preseed_calls=61,original_preparation_calls=11,
    original_outer_calls=outer['calls'],original_wall_seconds=outer['wall_seconds'],
    whole_cold_qualified=False,whole_native_delivery_qualified=False,
    construct_execution_not_yet_performed=True)
(BASE/'CUSTODY_IDENTITY.json').write_text(json.dumps(identity,sort_keys=True,indent=2)+'\n')
selected={
    'normal/'+p['path']:partdir/p['path'] for p in parts}
for name in ('RUN_API.json','JOBS_API.json','ARTIFACTS_API.json','ORIGINAL_JOB_LOG.txt','DOWNLOAD_READBACK.json',
    'CUSTODY_IDENTITY.json','read_normal_original.py','prepare_reader.py','READER_BINDING_REVIEW.json','prepare_publication.py'):
    selected['custody/'+name]=BASE/name
for name in ('READBACK.json','PREPARED_SOURCE.json'):
    selected['normal/'+name]=BASE/'readback'/name
selected['normal/ARTIFACT_MANIFEST.json']=BASE/'readback/ARTIFACT_MANIFEST.json'
for name in ('RESULT.json','preparation/report.json','fresh-preseed/report.json',
    'preparation/source-manifest.json','preparation/source-manifest.hiasxm','preparation/after-source-pins.json'):
    selected['original/'+name]=BASE/'readback/members'/name
for name in ('read_original_unbound.py','STATIC_REVIEW.json','SOURCE.diff','prepare_count_slot.py',
    'derive_capture_inventory.py','CAPTURE_INVENTORY_DERIVATION.json','OLD_CAPTURE_PATHS.json'):
    selected['construct-capture-domain/'+name]=BASE.parent/'construct-data-count-unbound-001'/name
records=[]
for relative,p in sorted(selected.items()):
    before=physical(p.lstat()); raw=p.read_bytes(); after=physical(p.lstat())
    assert before==after and not p.is_symlink()
    records.append(dict(path=PREFIX+relative,local_path=str(p),pin=pin(raw),physical=after))
manifest=dict(schema='hepta.audit.fixed-local-data-publication-inputs.v1',prefix=PREFIX,
    source_head=readback['source_head'],original_run_id=run['id'],original_job_id=job['id'],
    full_original_zip=pin(archive),records=records)
raw=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
(BASE/'PUBLICATION_INPUTS.json').write_bytes(raw)
print(json.dumps({'record_count':len(records),'bytes':sum(r['pin']['bytes'] for r in records),'manifest':pin(raw),'identity':pin((BASE/'CUSTODY_IDENTITY.json').read_bytes())},sort_keys=True))
