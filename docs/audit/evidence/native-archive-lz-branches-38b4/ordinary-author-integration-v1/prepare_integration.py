from pathlib import Path
import ast,difflib,hashlib,json,shutil
root=Path('/workspace/scratch/38b49c2e4241/native-1913-38b4/archive-lz-normal-author-v1')
dest=root/'integration'
def pin(raw):return dict(bytes=len(raw),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())
files={}
for name in ('tools/generate_hia_cold_master_archive.py','tools/hia_cold_archive_lz_branches.py'):
    before=(root/'source-original'/name).read_bytes() if (root/'source-original'/name).exists() else None
    after=(root/'after'/name).read_bytes();files[name]=(before,after)
name='examples/hia_bootstrap/cold_master_archive.hepta'
files[name]=((root/'source-original'/name).read_bytes(),(root/'source-candidate'/name).read_bytes())
registrations={
'MANIFEST.in':(dest/'before/MANIFEST.in').read_bytes(),
'tools/hia_selfhost_contract.py':(root/'source-original/tools/hia_selfhost_contract.py').read_bytes()}
for name,before in registrations.items():
    needle=b'include tools/hia_cold_small_record_coalescing.py\n' if name=='MANIFEST.in' else b"    'tools/hia_cold_small_record_coalescing.py',\n"
    added=b'include tools/hia_cold_archive_lz_branches.py\n' if name=='MANIFEST.in' else b"    'tools/hia_cold_archive_lz_branches.py',\n"
    assert before.count(needle)==1 and added not in before
    after=before.replace(needle,needle+added)
    assert after.replace(added,b'')==before
    files[name]=(before,after)
delta=''
table={}
for name,(before,after) in sorted(files.items()):
    for side,raw in [('before',before),('after',after)]:
        if raw is None:continue
        path=dest/side/name;path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():assert path.read_bytes()==raw
        else:
            with path.open('xb') as f:f.write(raw)
    delta+=''.join(difflib.unified_diff([] if before is None else before.decode().splitlines(keepends=True),after.decode().splitlines(keepends=True),fromfile='/dev/null' if before is None else 'a/'+name,tofile='b/'+name))
    table[name]={'before':None if before is None else pin(before),'after':pin(after)}
(dest/'INTEGRATION.diff').write_text(delta)
report={'schema':'native.archive-lz.ordinary-author-integration.v1','base_commit':'307db4c5cc79d931f86914a502f2dde0895095b8','base_tree':'39b5a497fcc637141674e1d05c0ac973175a1c37','files':table,'diff':pin(delta.encode()),'new_repository_paths':['tools/hia_cold_archive_lz_branches.py'],'registrations':{'MANIFEST.in':'one explicit include; exact complete inverse','tools/hia_selfhost_contract.py':'one SOURCE_FILES literal; exact complete inverse'},'native_source_inventory_count_changed':False,'native_source_changed':['examples/hia_bootstrap/cold_master_archive.hepta'],'normal_main_evidence':{'result':pin((root/'run-v1/RESULT.json').read_bytes()),'scope':'author+helper actual full module main and generated HIA; registration-only additions prepared after that run and not executed'},'tests':'13 exact source/data controls and sole matched47+10 retained in public evidence; no rerun here','default_native_contract_regenerated':False,'native_qualification_transferred':False,'next':'freeze final combined source, run its own original61-call preseed and11-step prepare, then original7-stage build/export under original budgets'}
(dest/'INTEGRATION_REVIEW.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'files':table,'diff':report['diff'],'new_paths':report['new_repository_paths']},sort_keys=True))
