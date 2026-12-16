from pathlib import Path
from hashlib import sha1, sha256
import json, stat, struct, subprocess, zipfile

SOURCE = Path('/workspace/scratch/38b49c2e4241/root-vm-current-profile-001/source')
ORIGINAL = Path('/tmp/root-current-base-normal11-38b4-attempt004')
DEST = Path('/tmp/root-current-base-normal11-38b4-originals004')
HEAD = 'ae7d172e194509b1a5e2dfe5dc20de14db4c236d'
FIELDS = ('st_dev','st_ino','st_mode','st_size','st_nlink','st_mtime_ns','st_ctime_ns')
CALLS = ('release-source-dependencies','release-stage-recipes','worker-native-authority','source-qualification-phases','native-contract-producer','worker-native-authority-check','source_release_cold_admit-check','cold_report_admit-check','release-stage-recipes-check','source-qualification-phases-check','release-contract-check')

def pin(raw):
    return {'bytes':len(raw),'sha256':sha256(raw).hexdigest(),'git_blob':sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def read(path):
    a=path.stat(follow_symlinks=False)
    assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
    raw=path.read_bytes(); b=path.stat(follow_symlinks=False)
    assert all(getattr(a,k)==getattr(b,k) for k in FIELDS)
    return raw,{**pin(raw),'physical':{k:getattr(b,k) for k in FIELDS}}

def value(path):
    return json.loads(read(path)[0])

def small(raw):
    return {k:v for k,v in pin(raw).items() if k!='git_blob'}

def main():
    DEST.mkdir(mode=0o700,exist_ok=False)
    outer=value(ORIGINAL/'RESULT.json'); inner=value(ORIGINAL/'preparation/report.json')
    before,after=(value(ORIGINAL/(n+'.json')) for n in ('SOURCE_BEFORE','SOURCE_AFTER'))
    ib,ia=(value(ORIGINAL/(n+'.json')) for n in ('INPUTS_BEFORE','INPUTS_AFTER'))
    assert not before['errors'] and not after['errors'] and not ib['errors']
    assert ib==ia and outer['inputs_unchanged']
    assert outer['passed'] is False and inner['passed'] is True and outer.get('error') is None
    assert outer['source_head']==inner['base_commit']==HEAD
    owner=outer['owner']
    assert owner['returncode']==0 and owner['cleanup']['observed_echild'] and owner['cleanup']['complete']
    assert owner['qualification_seconds']==180 and owner['cleanup_seconds']==3 and not owner['timed_out']
    assert tuple(c['label'] for c in inner['calls'])==CALLS
    for c in inner['calls']:
        o=c['process_ownership']
        assert c['returncode']==o['returncode']==0 and o['preparation_completed'] and not o['timed_out']
        assert o['cleanup']['complete'] and o['cleanup']['observed_echild']
        for stream in ('stdout','stderr'):
            assert small(read(ORIGINAL/'preparation'/(c['label']+'.'+stream))[0])==c[stream]
    public=value(Path('/tmp/root-current-base-prepare-caller-38b4/SOURCE_MAP.json'))
    assert len(before['files'])==len(after['files'])==len(public)==11353
    for rel,row in public.items():
        old=before['files'][str(SOURCE/rel)]
        assert all(old[k]==row[k] for k in ('bytes','sha256','git_blob'))
        assert row['mode']==('100755' if old['physical']['st_mode'] & 0o111 else '100644')
    for path,row in {**after['files'],**ia['files']}.items():
        assert read(Path(path))[1]==row
    authority=value(SOURCE/'docs/HIA_NATIVE_SOURCE_AUTHORITY.json')['paths']
    assert len(authority)==1914 and authority==sorted(set(authority))
    nb,na=(value(ORIGINAL/'preparation'/(n+'-source-pins.json')) for n in ('before','after'))
    extras={'examples/hia_bootstrap/cold_build_plans/build-plan.json','examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json'}
    assert set(nb)==set(na)==set(authority)|extras
    for name in nb:
        for a,b in ((nb,before),(na,after)):
            row=b['files'][str(SOURCE/name)]
            assert a[name]=={k:row[k] for k in ('bytes','sha256')}
    changes=[]; physical=[]
    for path,old in before['files'].items():
        new=after['files'][path]; rel=str(Path(path).relative_to(SOURCE))
        if any(old[k]!=new[k] for k in ('bytes','sha256','git_blob')): changes.append(rel)
        if old!=new: physical.append(rel)
    assert changes==outer['actual_changed_sources'] and len(changes)==14
    assert physical==outer['physically_changed_sources']
    gate='examples/hia_bootstrap/cold_report_admit.hepta'
    assert set(changes)-set(inner['changed_sources'])-set(inner['changed_development_artifacts'])=={gate}
    assert read(SOURCE/gate)[0]==read(SOURCE/'examples/hia_bootstrap/source_release_cold_admit.hepta')[0]
    assert set(changes)<=set(authority)|extras|{gate}
    assert set(physical)<=set(authority)|extras|set(outer['retained_development_metadata_rewrite_paths'])|{gate}
    assert outer['retained_development_metadata_rewrites_exact']
    contract_path='docs/HIA_SELFHOST_CORE_SUPPORT.json'; raw=read(SOURCE/contract_path)[0]
    assert raw==read(ORIGINAL/'preparation/native-contract-producer.stdout')[0]
    assert small(raw)==inner['native_contract']
    expected={n:after['files'][str(SOURCE/n)]['sha256'] for n in authority if n!=contract_path}
    assert json.loads(raw)['source_identity']['files']==expected
    manifest=read(ORIGINAL/'preparation/source-manifest.hiasxm')[0]
    assert manifest[:8]==b'HIASXM01' and struct.unpack_from('<3Q',manifest,8)==(1914,1,0)
    at=32; rows={}
    for _ in range(1914):
        length,size=struct.unpack_from('<2Q',manifest,at)
        digest=manifest[at+16:at+48].hex(); name=manifest[at+48:at+48+length].decode('ascii')
        assert name not in rows
        rows[name]={'bytes':size,'sha256':digest}; at+=48+length
    assert at==len(manifest) and list(rows)==authority
    assert rows=={n:{k:after['files'][str(SOURCE/n)][k] for k in ('bytes','sha256')} for n in authority}
    assert value(ORIGINAL/'preparation/source-manifest.json')=={n:r['sha256'] for n,r in rows.items()}
    sources=[(p,'original/'+str(p.relative_to(ORIGINAL))) for p in sorted(ORIGINAL.rglob('*')) if p.is_file()]
    sources += [(SOURCE/n,'generated/'+n) for n in changes]
    sources += [(Path('/tmp/root-current-base-normal11-38b4-observer')/n,'observer/'+n) for n in ('observe_prepare_metadata_bound004.py','BINDING_004.json')]
    captured=[]; archive_path=DEST/'ORIGINALS.zip'
    with zipfile.ZipFile(archive_path,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
        for path,name in sources:
            raw,row=read(path); archive.writestr(name,raw); captured.append({'path':name,**row})
            if name.startswith('generated/'):
                dest=DEST/name; dest.parent.mkdir(parents=True,exist_ok=True); dest.write_bytes(raw)
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.testzip() is None and len(archive.infolist())==len(captured)
        for row in captured: assert pin(archive.read(row['path']))=={k:row[k] for k in ('bytes','sha256','git_blob')}
    git_rows=subprocess.check_output(['/usr/bin/git','-C',str(SOURCE),'ls-files','--stage','-z']).split(b'\0')
    modes={r.split(b'\t',1)[1].decode():r.split(b' ',1)[0].decode() for r in git_rows if r}
    generated=[{'path':n,'mode':modes[n],**pin(read(SOURCE/n)[0])} for n in changes]
    report={'schema':'hepta.normal11-004-complete-puredata-readback.v1','status':'READBACK_PASS_OUTER_FAILURE_PRESERVED','source_head':HEAD,'outer_passed':False,'inner_passed':True,'normal_calls':11,'additional_normal_output':gate,'same_source_release_gate_bytes':True,'all_11353_source_bytes_modes_physical_fields_checked':True,'all_frozen_inputs_checked':len(ia['files']),'all_eleven_original_stdout_stderr_checked':True,'contract_source_identity_inputs':len(expected),'native_manifest_paths':len(rows),'source_bytes_after':sum(r['bytes'] for r in after['files'].values()),'whole_cold_qualified':False,'normal_same_head_fresh_preseed_qualified':False,'project_imported':False,'new_native_calls':0,'members':captured,'generated':generated,'archive':pin(read(archive_path)[0])}
    (DEST/'READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    (DEST/'GENERATED_OUTPUTS.json').write_text(json.dumps(generated,indent=2,sort_keys=True)+'\n')
    print(json.dumps({k:report[k] for k in ('status','source_head','normal_calls','source_bytes_after','archive')},sort_keys=True))

if __name__=='__main__': main()
