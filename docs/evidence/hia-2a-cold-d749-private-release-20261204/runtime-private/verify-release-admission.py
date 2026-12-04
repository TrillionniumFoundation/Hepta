import pathlib,hashlib,json,tarfile,io,types,sys,stat
D=pathlib.Path('/dev/shm/runtime-d749-private-release-20261204-b1359-v1')
HEAD='d7498afe6257cdd4f70a0eaf382f8f442e77d526'
TREE='c8adf235f449e7dee1be086ab6abdc12c145c117'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def gitblob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def treehash(rows):
    body=b''.join((('40000' if row['mode']=='040000' else row['mode']).encode()+b' '+row['path'].encode()+b'\0'+bytes.fromhex(row['sha'])) for row in sorted(rows,key=lambda r:(r['path']+('/' if r['type']=='tree' else '')).encode()))
    return hashlib.sha1(b'tree '+str(len(body)).encode()+b'\0'+body).hexdigest()
raws={p.name:p.read_bytes() for p in D.iterdir() if p.is_file()}
commit=json.loads(raws['source-commit.json']);root=json.loads(raws['source-root-tree.json']);deploy=json.loads(raws['source-deploy-tree.json'])
assert commit['sha']==HEAD and commit['tree']['sha']==TREE and [x['sha'] for x in commit['parents']]==['902be9991f200ffe6b6d3d6a6f8394954c08fbc6']
assert root['sha']==TREE and root['truncated'] is False and treehash(root['tree'])==TREE
rr={x['path']:x for x in root['tree']}
assert rr['deploy']['sha']==deploy['sha']=='51d954d08e7d41e04da4778853def2eb7a93aeff' and deploy['truncated'] is False
entries={x['path']:x for x in deploy['tree']}
assert len(entries)==len(deploy['tree'])
for directory,sha in [('',deploy['sha'])]+[(p,x['sha']) for p,x in entries.items() if x['type']=='tree']:
    prefix=directory+'/' if directory else ''
    children=[{**x,'path':p[len(prefix):]} for p,x in entries.items() if p.startswith(prefix) and '/' not in p[len(prefix):]]
    assert treehash(children)==sha, directory
lock=raws['source-Cargo.lock'];assert gitblob(lock)==rr['Cargo.lock']['sha']=='b66ea794c5880070025755926241382fe2486989'
def captured(name,blob):
    b=raws[name]
    assert gitblob(b)==blob
    m=types.ModuleType('d749_'+name.replace('.','_'));m.__file__=str(D/name)
    sys.modules[m.__name__]=m
    exec(compile(b,str(D/name),'exec'),m.__dict__)
    return m
rust=captured('source-rust-acceptance.py','3beba23c8c7ad53cf089916573ff60010911c9b8')
outer=captured('source-rust-campaign.py','fb2d888e302ff28d2c5102ccaa568c476c1df975')
public=captured('source-public-reader.py','75923cb00c543307dc090f1e620f9069ee984e0c')
manifest_raw=public.ordinary(D/'manifest.json',16<<20)
archive_raw=public.ordinary(D/'hepta-runtime-release.tar.gz',512<<20)
zip_raw=public.ordinary(D/'original-artifact.zip',512<<20)
assert pin(zip_raw)=={'bytes':11060941,'sha256':'0e1d3e28071d7db22e562bfaaf3cc389640193d42cc6d8e4f6fea16514f07d7d'}
run=json.loads(raws['workflow-run.json']);jobs=json.loads(raws['workflow-jobs.json'])['jobs'];artifacts=json.loads(raws['workflow-artifacts.json'])['artifacts']
assert run['id']==47305035909 and run['head_sha']==HEAD
job=next(x for x in jobs if x['id']==144945763734)
assert job['run_id']==run['id'] and job['name']=='verify-release' and job['status']=='completed' and job['conclusion']=='success'
assert all(x['status']=='completed' and x['conclusion']=='success' for x in job['steps'])
artifact=next(x for x in artifacts if x['id']==15828302150)
assert artifact['workflow_run']['head_sha']==HEAD and artifact['workflow_run']['id']==run['id'] and artifact['digest']=='sha256:'+pin(zip_raw)['sha256'] and artifact['size_in_bytes']==len(zip_raw) and artifact['expired'] is False
manifest=rust.strict_json(manifest_raw)
deploy_files={'deploy/'+p:x for p,x in entries.items() if x['type']=='blob'}
assert all(x['mode'] in ('100644','100755') for x in deploy_files.values())
files=rust.private_rust_release(manifest,{'commit':HEAD,'tree':TREE},pin(lock)['sha256'],sorted(deploy_files))
assert len(deploy_files)==114 and len(files)==116
outmanifest,extracted=outer.unpack_release(archive_raw,manifest_raw,files,D/'admitted')
before=outer.release_inventory(D/'admitted',extracted,public.ordinary)
matched={}
for name,row in deploy_files.items():
    data=public.ordinary(outmanifest.parent/name,512<<20,mode=int(row['mode'],8)&0o777)
    assert len(data)==row['size'] and gitblob(data)==row['sha']
    matched[name]={**pin(data),'git_blob':gitblob(data),'git_mode':row['mode']}
catalog=public.strict_json(public.ordinary(outmanifest.parent/'deploy/contracts/hepta-hia-agent-native-v1.json',1<<20))
after=outer.release_inventory(D/'admitted',extracted,public.ordinary)
assert before==after
assert public.ordinary(D/'manifest.json',16<<20)==manifest_raw and public.ordinary(D/'hepta-runtime-release.tar.gz',512<<20)==archive_raw and public.ordinary(D/'original-artifact.zip',512<<20)==zip_raw
for name,raw in raws.items():assert public.ordinary(D/name,max(1,len(raw)))==raw,name
report={
'schema':'hepta.runtime.private-release-full-source-readback.v1','passed':True,
'scope':'complete artifact and source admission; no Rust/native/SSH/MCP image was executed',
'source':{'commit':HEAD,'tree':TREE,'parent':commit['parents'][0]['sha'],'deploy_tree':deploy['sha'],'cargo_lock':pin(lock)},
'authority':{'run_id':run['id'],'run_conclusion':run['conclusion'],'verify_release_job':job,'artifact':artifact},
'zip':pin(zip_raw),'archive':pin(archive_raw),'manifest':pin(manifest_raw),
'original_readers':{name:{**pin(raws[name]),'git_blob':gitblob(raws[name])} for name in ('source-rust-acceptance.py','source-rust-campaign.py','source-public-reader.py')},
'checks':{'root_and_all_deploy_trees_merkle_reconstructed':True,'complete_manifest_original_private_rust_release_called':True,'complete_archive_original_unpack_release_called':True,'all_114_deploy_full_bytes_match_source_git_blobs_and_modes':True,'inside_outside_manifest_bytes_equal':True,'all_extracted_full_bytes_modes_physical_before_after_equal':True,'all_acquisition_source_authority_input_full_bytes_unchanged':True},
'deploy_members':matched,'extracted_inventory':before,'images':{x:files[x] for x in ('bin/hepta-runtime','bin/hepta-runtime-jobctl')},
'qualification':{'actual_same_pair_native_installation':False,'all_eleven_mcp':False,'fresh_agent':False,'lifecycle_recovery':False}}
raw=json.dumps(report,indent=2,sort_keys=True,allow_nan=False).encode()+b'\n'
with (D/'ADMISSION-READBACK.json').open('xb') as f:f.write(raw)
print(json.dumps({'report':pin(raw),'source':report['source'],'zip':report['zip'],'archive':report['archive'],'manifest':report['manifest'],'images':report['images'],'deploy_count':len(matched),'regular_count':len(before),'checks':report['checks'],'whole_campaign_qualified':False}))
