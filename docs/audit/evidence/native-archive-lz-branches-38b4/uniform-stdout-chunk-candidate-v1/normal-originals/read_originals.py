"""Read all completed ordinary build bytes and preserve them; execute no product."""
from pathlib import Path
import hashlib,json,os,stat,struct,time,zipfile
HERE=Path(__file__).resolve().parent

def pin(raw):
    return dict(bytes=len(raw),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),sha256=hashlib.sha256(raw).hexdigest())

def rawjson(path):
    raw=path.read_bytes()
    return raw,json.loads(raw)

def physical(p):
    s=p.stat(follow_symlinks=False)
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def main():
    os.umask(0o077);started=time.monotonic();out=HERE/'attempt001'
    config_raw,config=rawjson(HERE/'INPUTS.json')
    outer_raw,outer=rawjson(out/'RESULT.json');phase_raw,phase=rawjson(out/'phase/RESULT.json')
    assert outer['status']==phase['status']=='NORMAL_DRIVER_COMPONENT_BUILD_PASS'
    assert pin(phase_raw)==outer['phase_result']
    for parent in (outer,phase):
        assert parent['complete_input_bytes_and_physical_identity_unchanged'] is True
        assert parent['inputs_before']==parent['inputs_after']
        for kind in ('inputs_before','inputs_after'):
            assert not parent[kind]['errors']
            for name,row in parent[kind]['files'].items():
                p=Path(name);assert physical(p)==row['physical']
                assert pin(p.read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
                assert physical(p)==row['physical']
    inputs={k:Path(v['path']).read_bytes() for k,v in config['inputs'].items()}
    for name,raw in inputs.items():assert pin(raw)=={k:config['inputs'][name][k] for k in ('bytes','sha256','git_blob')}
    assert len(inputs)==25 and sum(len(b) for b in inputs.values())==10646867
    owner_raw,owner_file=rawjson(out/'owner.json');owner=outer['owner']
    assert {k:v for k,v in owner.items() if k not in ('supervisor_returncode','receipt_sha256')}==owner_file
    assert owner['receipt_sha256']==hashlib.sha256(owner_raw).hexdigest()
    request_raw,request=rawjson(out/'owner.json.request.json')
    assert owner['request_sha256']==hashlib.sha256(request_raw).hexdigest()
    assert owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==owner['supervisor_returncode']==0
    assert not owner['timed_out'] and owner['qualification_seconds']==180 and owner['cleanup_seconds']==3
    assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and owner['cleanup']['leader_reaped']
    assert owner['cleanup']['remaining_direct_children']==[] and not owner['cleanup']['errors']
    assert len(phase['calls'])==8
    for row in phase['calls']:
        folder=out/'phase/calls'/row['label']
        assert json.loads((folder/'RESULT.json').read_bytes())==row
        for stream in ('stdin','stdout','stderr'):
            raw=(folder/(stream+'.bin')).read_bytes();assert pin(raw)==row[stream]
            assert physical(folder/(stream+'.bin'))==row[stream+'_observed']['physical']
        assert row['returncode']==0 and not row['timed_out'] and row['root_reaped']
        assert not row['group_present_after_cleanup'] and not row['group_present_after_wait'] and row['observation_error']=={}
        assert row['timeout_seconds']==30 and row['term_seconds']==row['kill_seconds']==3
        assert row['image_before']==row['image_after'] and physical(Path(row['image_path']))==row['image_before']['physical']
        assert pin(Path(row['image_path']).read_bytes())=={k:row['image_before'][k] for k in ('bytes','sha256','git_blob')}
        assert row['stderr']['bytes']==0
    relations={}
    for variant,offset in (('original',0),('candidate',4)):
        calls=phase['calls'][offset:offset+4]
        streams=[{s:(out/'phase/calls'/r['label']/(s+'.bin')).read_bytes() for s in ('stdin','stdout','stderr')} for r in calls]
        core,projected,flat,image=[s['stdout'] for s in streams]
        packet=b'HIAQDP01'+struct.pack('<QQ',len(flat),len(inputs['sha256']))+flat+inputs['sha256']
        assert streams[0]['stdin']==inputs[variant+'_hia'] and core==inputs[variant+'_core']
        assert streams[1]['stdin']==b'['+core+b',"f0",1]' and projected==inputs[variant+'_projected']
        assert list(struct.unpack_from('<8Q',projected))==config['projection_header_words'][variant]
        assert streams[2]['stdin']==projected and streams[3]['stdin']==packet
        assert inputs[variant+'_author_core']==core+b'\n'
        for name,b in (('core',core),('projection',projected),('flat',flat),('driver',image)):assert phase[variant][name]==pin(b)
        assert image[:4]==b'\x7fELF' and len(image)==827+len(flat)+len(inputs['sha256'])
        assert image[-len(flat)-len(inputs['sha256']):]==flat+inputs['sha256']
        assert (out/'phase'/(variant+'-policy.flat')).read_bytes()==flat
        assert (out/'phase'/(variant+'-driver.elf')).read_bytes()==image
        assert stat.S_IMODE((out/'phase'/(variant+'-driver.elf')).stat().st_mode)==0o600
        if variant=='original':
            assert flat==inputs['original_flat'] and packet==inputs['original_pack_input'] and image==inputs['original_driver']
        relations[variant]=dict(author_json=pin(inputs[variant+'_author_core']),canonical_json=pin(core),projection=pin(projected),flat=pin(flat),packet=pin(packet),driver=pin(image),author_is_complete_canonical_plus_one_lf=True)
    assert phase['driver_executed'] is False and phase['whole_cold_qualified'] is False and phase['performance_claimed'] is False
    capsule=HERE/'NORMAL_BUILD_ORIGINALS.zip';manifest=[];assigned={}
    for p in sorted(HERE.rglob('*')):
        if p.is_file() and p!=capsule:
            assert '__pycache__' not in p.parts
            assigned[str(p)]=('normal-build/'+str(p.relative_to(HERE)),p)
    for key,row in config['inputs'].items():
        p=Path(row['path'])
        if str(p) not in assigned:assigned[str(p)]=('inputs/'+key,p)
    for name in ('render_source_controls.py','trace_source_io.py','AUTHOR_INPUT_MAPS.json.gz','POLICY.diff'):
        p=HERE.parent/name
        if str(p) not in assigned:assigned[str(p)]=('source/'+name,p)
    with zipfile.ZipFile(capsule,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for relative,p in sorted(assigned.values()):
            before=physical(p);raw=p.read_bytes();assert physical(p)==before
            mode=stat.S_IMODE(before[2]);info=zipfile.ZipInfo(relative);info.create_system=3;info.external_attr=(stat.S_IFREG|mode)<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
            manifest.append(dict(path=relative,source_path=str(p),source_mode=mode,archive_mode=mode,physical=before,**pin(raw)))
    with zipfile.ZipFile(capsule) as z:
        assert len(z.infolist())==len(manifest) and len({r['path'] for r in manifest})==len(manifest)
        for row in manifest:
            info=z.getinfo(row['path']);raw=z.read(info)
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            assert stat.S_IMODE(info.external_attr>>16)==row['archive_mode']
    result=dict(schema='hepta.uniform-stdout-normal-complete-original-readback.v1',status='COMPLETE_ORIGINAL_READBACK_PASS',source_head=config['source_head'],
        outer=pin(outer_raw),phase=pin(phase_raw),owner=pin(owner_raw),owner_request=pin(request_raw),input_count=len(inputs),input_bytes=sum(len(b) for b in inputs.values()),
        native_calls_observed=8,native_calls_in_reader=0,driver_calls=0,source_and_stream_complete_bytes_and_physical_identity_checked=True,
        original_five_products_full_bytes_equal=True,both_complete_projections_equal_reference=True,serialization_and_products=relations,
        driver_outputs_remain_mode0600=True,outer_wall_ns=outer['wall_ns'],phase_wall_ns=phase['wall_ns'],owner_cleanup_ns=owner['cleanup']['elapsed_ns'],owner_echild=True,
        qualification_seconds=180,per_call_seconds=30,term_seconds=3,kill_seconds=3,cleanup_seconds=3,
        actual_op5_execution_qualified=False,whole_cold_qualified=False,performance_claimed=False,
        capsule=pin(capsule.read_bytes()),members=manifest,seconds=time.monotonic()-started)
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (HERE/'NORMAL_BUILD_READBACK.json').open('xb') as stream:stream.write(raw)
    print(json.dumps(dict(status=result['status'],readback=pin(raw),capsule=result['capsule'],members=len(manifest),expanded_bytes=sum(r['bytes'] for r in manifest),seconds=result['seconds'])))

if __name__=='__main__':main()
