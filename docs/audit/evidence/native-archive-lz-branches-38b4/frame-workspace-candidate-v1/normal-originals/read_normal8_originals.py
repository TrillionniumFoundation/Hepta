"""Independently reread complete ordinary compiler artifacts; no project imports."""
from pathlib import Path
import ast,hashlib,json,os,stat,struct,time,zipfile
HERE=Path(__file__).resolve().parent
ROOT=HERE/'attempt001'
OUT=HERE/'originals-readback-001'

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def jb(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(path):
    st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and st.st_nlink==1 and not path.is_symlink()
    raw=path.read_bytes()
    assert stamp(st)==stamp(path.lstat()) and len(raw)==st.st_size
    return raw,st
def match(raw,expected):assert pin(raw)=={k:expected[k] for k in ('bytes','sha256','git_blob')}
def observed(path,expected):
    raw,st=read(path);match(raw,expected)
    assert stamp(st)==expected['physical'] and stat.S_IMODE(st.st_mode)==expected['mode']
    parents={}
    for parent in path.parents:
        s=parent.lstat();assert stat.S_ISDIR(s.st_mode)
        parents[str(parent)]=[s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
    assert parents==expected['parents']
    return raw

def main():
    start=time.monotonic_ns();os.umask(0o077);OUT.mkdir(mode=0o700)
    cfgraw,_=read(HERE/'INPUTS.json');cfg=json.loads(cfgraw)
    obraw,_=read(HERE/'observe.py')
    node=next(n for n in ast.parse(obraw).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='INPUT_PIN' for t in n.targets))
    match(cfgraw,ast.literal_eval(node.value))
    outer_raw,_=read(ROOT/'RESULT.json');phase_raw,_=read(ROOT/'phase/RESULT.json');owner_raw,_=read(ROOT/'owner.json')
    outer,phase,owner=map(json.loads,(outer_raw,phase_raw,owner_raw))
    for record in (outer,phase):
        assert record['status']=='NORMAL_DRIVER_COMPONENT_BUILD_PASS'
        assert record['complete_input_bytes_and_physical_identity_unchanged']
        assert record['inputs_before']==record['inputs_after'] and not record['inputs_before']['errors']
    assert outer['native_driver_execution'] is False and phase['driver_executed'] is False
    assert not outer['whole_cold_qualified'] and not phase['whole_cold_qualified'] and not phase['budget_equivalence_claimed']
    match(phase_raw,outer['phase_result'])
    assert owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==0 and not owner['timed_out']
    assert owner['qualification_seconds']==180 and owner['cleanup_seconds']==3
    assert owner['exit_observed_before_deadline'] and owner['cleanup']['complete']
    assert owner['cleanup']['observed_echild'] and not owner['cleanup']['errors']
    assert not owner['cleanup']['remaining_direct_children'] and not owner['cleanup']['deadline_exceeded']
    assert owner['historical_descendant_inventory_complete'] is False
    assert outer['owner']['receipt_sha256']==pin(owner_raw)['sha256']
    assert {k:outer['owner'][k] for k in owner}==owner
    assert outer['owner']['supervisor_returncode']==0
    assert set(outer['inputs_after']['files'])=={str(HERE/n) for n in ('INPUTS.json','observe.py','phase.py','phase_entry.py','process_owner.py','observation_io.py')}|{r['path'] for r in cfg['inputs'].values()}
    assert set(phase['inputs_after']['files'])=={str(HERE/n) for n in ('INPUTS.json','phase.py','observation_io.py')}|{r['path'] for r in cfg['inputs'].values()}
    for record in (outer,phase):
        for name,row in record['inputs_after']['files'].items():observed(Path(name),row)
    raw={name:read(Path(row['path']))[0] for name,row in cfg['inputs'].items()}
    for name,row in cfg['inputs'].items():match(raw[name],row)
    for name,row in cfg['sources'].items():match(read(HERE/name)[0],row)
    producer=json.loads(raw['producer_report']);assert producer['passed'] and len(producer['invocations'])==61
    calls=phase['calls'];assert len(calls)==8
    all_calls=[]
    for i,(variant,stage) in enumerate((v,s) for v in ('original','candidate') for s in ('core','project','flat','pack')):
        call=calls[i];label=f'{i+1:02d}-{variant}-{stage}';assert call['label']==label
        folder=ROOT/'phase/calls'/label
        cr=json.loads(read(folder/'RESULT.json')[0]);assert cr==call
        assert call['returncode']==0 and not call['timed_out'] and call['root_reaped']
        assert not call['group_present_after_wait'] and not call['group_present_after_cleanup']
        assert call['timeout_seconds']==30 and call['term_seconds']==call['kill_seconds']==3
        assert call['image_unchanged'] and call['image_before']==call['image_after']
        assert not call['observation_error']
        image=('assembly','projector','backend','packer')[i%4]
        assert call['image_path']==cfg['inputs'][image]['path']
        assert call['argv']==[cfg['inputs'][image]['path']]+(['--agent-compact'] if stage=='core' else [])
        assert observed(Path(call['image_path']),call['image_after'])==raw[image]
        streams={s:observed(folder/(s+'.bin'),call[s+'_observed']) for s in ('stdin','stdout','stderr')}
        for s,r in streams.items():match(r,call[s])
        assert streams['stderr']==b''
        if stage=='core':
            assert streams['stdin']==raw[variant+'_hia'] and streams['stdout']==raw[variant+'_core']
        elif stage=='project':
            assert streams['stdin']==b'['+raw[variant+'_core']+b',"f0",1]'
            assert streams['stdout']==raw[variant+'_projected']
            assert list(struct.unpack_from('<8Q',streams['stdout']))==cfg['projection_header_words'][variant]
        elif stage=='flat':
            assert streams['stdin']==raw[variant+'_projected']
            assert streams['stdout']==read(ROOT/'phase'/(variant+'-policy.flat'))[0]
            if variant=='original':assert streams['stdout']==raw['original_flat']
        else:
            flat=read(ROOT/'phase'/(variant+'-policy.flat'))[0]
            packet=b'HIAQDP01'+struct.pack('<QQ',len(flat),len(raw['sha256']))+flat+raw['sha256']
            assert streams['stdin']==packet
            image_raw,st=read(ROOT/'phase'/(variant+'-driver.elf'))
            assert streams['stdout']==image_raw and stat.S_IMODE(st.st_mode)==0o600
            assert len(image_raw)==827+len(flat)+len(raw['sha256']) and image_raw[:4]==b'\x7fELF'
            if variant=='original':assert packet==raw['original_pack_input'] and image_raw==raw['original_driver']
        all_calls.append({'label':label,'image':pin(raw[image]),'stdin':pin(streams['stdin']),
                          'stdout':pin(streams['stdout']),'stderr':pin(streams['stderr']),
                          'wall_ns':call['wall_ns'],'returncode':call['returncode']})
    entries={}
    for path in sorted(ROOT.rglob('*')):
        if path.is_file():
            entries['attempt001/'+str(path.relative_to(ROOT))]=(path,*read(path))
        else:assert path.is_dir() and not path.is_symlink()
    for name,row in cfg['inputs'].items():
        path=Path(row['path']);entries['inputs/'+name]=(path,*read(path))
    for name in ('INPUTS.json','observe.py','phase.py','phase_entry.py','observation_io.py','process_owner.py',
                 'prepare_harness.py','SOURCE.diff','OBSERVER.diff','BINDING_REVIEW.json','TRANSFORMATIONS.json',
                 'observe_portable_wire.py','RESTORED_ORIGINALS.json','PORTABLE_WIRE_READBACK.json'):
        path=HERE/name;entries['harness/'+name]=(path,*read(path))
    manifest={name:{**pin(data),'mode':stat.S_IMODE(st.st_mode),'original_path':str(path)}
              for name,(path,data,st) in entries.items()}
    archive=OUT/'NORMAL8_ORIGINALS.zip'
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,(_,data,st) in entries.items():
            info=zipfile.ZipInfo(name,date_time=(1980,1,1,0,0,0));info.create_system=3
            info.external_attr=st.st_mode<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,data)
    with zipfile.ZipFile(archive) as z:
        assert len(z.namelist())==len(entries) and set(z.namelist())==set(entries)
        for name,(_,data,st) in entries.items():
            assert z.read(name)==data and z.getinfo(name).external_attr>>16==st.st_mode
    after={name:read(path)[0] for name,(path,_,_) in entries.items()}
    assert all(after[name]==data and stamp(read(path)[1])==stamp(st) for name,(path,data,st) in entries.items())
    report={'status':'COMPLETE_NORMAL8_ORIGINALS_READBACK_PASS','native_calls_in_reader':0,'project_imports':0,
        'original_observed_native_calls':8,'driver_outputs_remain_mode_0600_unexecuted':True,
        'original_calls':all_calls,'original_owner':pin(owner_raw),'original_phase':pin(phase_raw),'original_outer':pin(outer_raw),
        'full_input_bytes_physical_and_parents_still_equal':True,
        'original_full_five_products_reproduced':True,'both_complete_core_and_projection_equal':True,
        'source_head':cfg['source_head'],'whole_cold_qualified':False,'budget_equivalence_claimed':False,'performance_claimed':False,
        'archive':pin(read(archive)[0]),'member_count':len(entries),'expanded_bytes':sum(len(x[1]) for x in entries.values()),
        'manifest':pin(jb(manifest)),'reader':pin(read(Path(__file__))[0]),
        'elapsed_ns':time.monotonic_ns()-start}
    (OUT/'MANIFEST.json').write_bytes(jb(manifest));(OUT/'READBACK.json').write_bytes(jb(report))
    print(json.dumps({k:v for k,v in report.items() if k!='original_calls'}))
if __name__=='__main__':main()
