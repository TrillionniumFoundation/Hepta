"""Read and preserve completed ordinary op5 originals; execute no native product."""
from pathlib import Path
import hashlib,importlib.util,json,os,stat,struct,time,zipfile
HERE=Path(__file__).resolve().parent
OUT=Path('/workspace/scratch/38b49c2e4241/native-uniform-op5-pair-001/attempt001')
CUSTODY=OUT.parent/'readback003'
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def readjson(p):
    raw=p.read_bytes();return raw,json.loads(raw)
def stamp(p):
    s=p.stat(follow_symlinks=False);assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def load_module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module
def main():
    os.umask(0o077);started=time.monotonic();CUSTODY.mkdir(mode=0o700)
    cfgraw,cfg=readjson(HERE/'INPUTS.json');ar,outer=readjson(OUT/'RESULT.json');pr,phase=readjson(OUT/'phase/RESULT.json')
    assert outer['status']==phase['status']=='ORDINARY_OP5_JOURNAL_PAIR_PASS' and pin(pr)==outer['phase_result']
    assert len(phase['calls'])==6 and len(phase['pairs'])==3 and phase['normal_target_calls_verified']==192
    assert not phase['installed_entry_executed'] and not phase['whole_cold_qualified'] and not phase['statistical_speedup_claimed']
    for result in (outer,phase):
        assert result['complete_frozen_input_bytes_and_physical_identity_unchanged'] and result['inputs_before']==result['inputs_after']
        for name in ('inputs_before','inputs_after'):
            assert not result[name]['errors']
            for path,row in result[name]['files'].items():
                p=Path(path);assert stamp(p)==row['physical']
                assert pin(p.read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
                assert stamp(p)==row['physical']
    data={k:Path(r['path']).read_bytes() for k,r in cfg['inputs'].items()}
    assert len(data)==19 and sum(len(v) for v in data.values())==10526264
    for key,raw in data.items():assert pin(raw)=={k:cfg['inputs'][key][k] for k in ('bytes','sha256','git_blob')}
    for name,row in cfg['sources'].items():assert pin((HERE/name).read_bytes())==row
    owner_raw,owner_file=readjson(OUT/'owner.json');owner=outer['owner'];request_raw,request=readjson(OUT/'owner.json.request.json')
    assert {k:v for k,v in owner.items() if k not in ('supervisor_returncode','receipt_sha256')}==owner_file
    assert owner['receipt_sha256']==hashlib.sha256(owner_raw).hexdigest() and owner['request_sha256']==hashlib.sha256(request_raw).hexdigest()
    assert owner['status']=='OWNED_PROCESS_COMPLETED' and owner['returncode']==owner['supervisor_returncode']==0 and not owner['timed_out']
    assert owner['qualification_seconds']==request['qualification_seconds']==180 and owner['cleanup_seconds']==request['cleanup_seconds']==3
    assert request['deadline_ns']-request['started_ns']==180_000_000_000
    assert owner['cleanup']['complete'] and owner['cleanup']['observed_echild'] and owner['cleanup']['leader_reaped']
    assert not owner['cleanup']['errors'] and owner['cleanup']['remaining_direct_children']==[]
    assert pin(request_raw)==phase['actual_owner_request'] and request['deadline_ns']==phase['actual_owner_deadline_ns']
    decoder=load_module('retained_data_decoder',HERE/'retained_decoder_reader.py');relation=load_module('frozen_result_relation',HERE/'op5_journal_data.py')
    checks=[]
    for index,row in enumerate(phase['calls']):
        folder=OUT/'phase/calls'/row['label'];base={k:v for k,v in row.items() if k!='logical_comparison'}
        assert json.loads((folder/'RESULT.json').read_bytes())==base
        assert row['returncode']==0 and not row['timed_out'] and row['root_reaped']
        assert not row['group_present_after_wait'] and not row['group_present_after_cleanup'] and row['observation_errors']=={}
        assert row['image_unchanged'] and row['image_before']==row['image_after']
        assert row['global_deadline_ns']==request['deadline_ns'] and row['qualification_seconds']==180 and row['cleanup_seconds']==3 and row['per_target_seconds']==20
        assert row['target_execution_operations_planned']==32 and row['plan_nodes']==67 and not row['installed_entry_executed']
        image=Path(row['image_path']);assert stamp(image)==row['image_before']['physical'] and stat.S_IMODE(image.stat().st_mode)==0o500
        assert pin(image.read_bytes())=={k:row['image_before'][k] for k in ('bytes','sha256','git_blob')}
        streams={}
        for name in ('stdin.bin','stdout.bin','stderr.bin','evidence.hiaqj'):
            streams[name]=(folder/name).read_bytes();assert pin(streams[name])==row[name]
            assert stamp(folder/name)==row[name+'_observed']['physical']
        wire=streams['stdin.bin'];stdout=streams['stdout.bin'];physical=streams['evidence.hiaqj']
        assert len(wire)==896 and wire[:8]==b'HIAQDR01' and list(struct.unpack_from('<11Q',wire))==row['request_words']
        assert row['request_words'][2]==request['deadline_ns'] and row['request_words'][8:]==[4,len(data['plan']),67]
        assert wire[88:120]==hashlib.sha256(data['plan']).digest() and wire[120:128]==bytes(8)
        node=(28,78,299)[index//2];packet=data['node'+str(node)+'_request'];golden=data['node'+str(node)+'_golden'];target=data['target_observer']
        expected_imports={'fast':data['fast'],'cold':data['cold'],'target':target,'request':packet};assert len(row['imports'])==4
        for j,imp in enumerate(row['imports']):
            body=wire[128+j*192:128+(j+1)*192];fd,size,n,reserved=struct.unpack_from('<4Q',body)
            alias=body[64:64+n].decode('ascii');source=expected_imports[alias]
            assert body[64+n:]==bytes(128-n) and reserved==0
            assert (imp['alias'],imp['fd'],imp['source'],imp['seals'])==(alias,fd,pin(source),15)
            assert size==len(source) and body[32:64]==hashlib.sha256(source).digest()
        assert len(stdout)==64 and stdout[:8]==b'HIAQOK01' and not streams['stderr.bin']
        assert struct.unpack_from('<3Q',stdout,8)==(67,len(data['plan']),len(physical)) and stdout[32:]==hashlib.sha256(physical).digest()
        comparison=relation.compare_journal(physical,data['plan'],target,packet,golden,row,decoder)
        assert all(type(k) is int and k in (0,1,2,3) for k in comparison['chunk_modes'])
        comparison['chunk_modes']={str(k):v for k,v in comparison['chunk_modes'].items()}
        assert comparison==row['logical_comparison']==json.loads((folder/'LOGICAL_COMPARISON.json').read_bytes())
        assert comparison['normal_op5_records']==32 and comparison['all_record_statuses_zero']
        assert comparison['wide_chunks']==(0 if index%2==0 else 832)
        assert comparison['all_source_output_workspace_bytes_equal_original_golden'] and comparison['all_receipt_request_and_elapsed_fields_explicitly_checked']
        checks.append(dict(label=row['label'],node=node,native_elapsed_ns=row['native_elapsed_ns'],journal=pin(physical),receipt=pin(stdout),logical_bytes=comparison['logical_bytes'],logical_records=67,normal_compiler_calls=32,
            static_bytes_and_explicit_dynamic_fields_replayed=True,wide_chunks=comparison['wide_chunks'],physical_chunks=comparison['physical_chunks'],backreferences=comparison['backreferences']))
    assert sum(r['logical_bytes'] for r in checks)==416362182
    files={}
    for p in OUT.rglob('*'):
        if p.is_file():files[str(p)]=('actual/'+str(p.relative_to(OUT)),p)
    for p in HERE.rglob('*'):
        if p.is_file():
            assert '__pycache__' not in p.parts
            files[str(p)]=('source/'+str(p.relative_to(HERE)),p)
    for key,row in cfg['inputs'].items():
        p=Path(row['path'])
        if str(p) not in files:files[str(p)]=('retained-inputs/'+key,p)
    source_reader=HERE.parent/'prepare_actual_op5.py';files[str(source_reader)]=('source/original-reader/prepare_actual_op5.py',source_reader)
    capsule=CUSTODY/'ORIGINALS.zip';members=[]
    with zipfile.ZipFile(capsule,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,p in sorted(files.values()):
            before=stamp(p);raw=p.read_bytes();assert stamp(p)==before
            mode=stat.S_IMODE(before[2]);info=zipfile.ZipInfo(name);info.create_system=3;info.external_attr=(stat.S_IFREG|mode)<<16;info.compress_type=zipfile.ZIP_DEFLATED
            z.writestr(info,raw,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
            members.append(dict(path=name,source_path=str(p),source_mode=mode,archive_mode=mode,physical=before,**pin(raw)))
    with zipfile.ZipFile(capsule) as z:
        assert len(z.infolist())==len(members) and len({r['path'] for r in members})==len(members)
        for row in members:
            info=z.getinfo(row['path']);raw=z.read(info)
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')} and stat.S_IMODE(info.external_attr>>16)==row['archive_mode']
            assert stamp(Path(row['source_path']))==row['physical']
    result=dict(schema='hepta.uniform-stdout-ordinary-op5-full-original-readback.v1',status='COMPLETE_ORIGINAL_READBACK_AND_RELATION_REPLAY_PASS',source_head=cfg['source_head'],
        original_outer=pin(ar),original_phase=pin(pr),original_owner=pin(owner_raw),original_owner_request=pin(request_raw),input_count=19,input_bytes=10526264,
        actual_driver_calls=6,actual_normal_compiler_calls=192,reader_native_calls=0,installed_entry_calls=0,
        original_limits=dict(qualification_seconds=180,cleanup_seconds=3,per_target_seconds=20),owner_echild=True,owner_cleanup_ns=owner['cleanup']['elapsed_ns'],
        complete_input_bytes_and_physical_identity_unchanged=True,all_original_streams_complete_pins_and_modes_verified=True,
        full_416362182_logical_bytes_read=True,comparison_reuses_frozen_data_relation=True,independent_native_execution=False,
        all_fixed_result_bytes_and_defined_dynamic_fields_checked=True,all_2496_wide_chunks_inside_op5_stdout_and_8188_words_uniform=True,
        raw_logical_old_new_stream_equality_claimed=False,whole_cold_qualified=False,statistical_speedup_claimed=False,
        performance_decision='HOLD: two sequential pairs improved, one regressed; no sampling rerun or default adoption.',pairs=phase['pairs'],calls=checks,
        capsule=pin(capsule.read_bytes()),members=members,seconds=time.monotonic()-started)
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (CUSTODY/'READBACK.json').open('xb') as f:f.write(raw)
    print(json.dumps(dict(status=result['status'],readback=pin(raw),capsule=result['capsule'],members=len(members),expanded=sum(r['bytes'] for r in members),seconds=result['seconds'])))
if __name__=='__main__':main()
