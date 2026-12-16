"""Retain and independently read both actual source/data observations."""
from pathlib import Path
import hashlib
import json
import stat
import zipfile

ROOT = Path(__file__).resolve().parent

def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
        'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}

def physical(path):
    s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
    return {k:getattr(s,k) for k in ('st_dev','st_ino','st_nlink','st_size',
        'st_mode','st_mtime_ns','st_ctime_ns')}

def retain(base, expected):
    out=base/'source-data-attempt001'
    result=json.loads((out/'RESULT.json').read_bytes())
    before,after=result['before'],result['after']
    assert before==after and len(before)==171 and result['all_inputs_unchanged']
    assert result['passed'] is expected and not result['unexpected_project_files']
    assert not result['forbidden_events'] and result['native_component_calls']==0
    assert result['vm_calls']==result['external_assembler_calls']==0
    bodies, modes = {}, {}
    for absolute,row in before.items():
        p=Path(absolute);raw=p.read_bytes()
        assert pin(raw)==row['pin'] and physical(p)==row['physical']
        relative=p.relative_to(base).as_posix()
        name='inputs/'+relative
        bodies[name]=raw;modes[name]=stat.S_IMODE(p.stat().st_mode)
    for p in sorted(out.rglob('*')):
        if p.is_file():
            name='originals/'+p.relative_to(out).as_posix()
            bodies[name]=p.read_bytes();modes[name]=stat.S_IMODE(p.stat().st_mode)
    for name,expected_pin in result['products'].items():
        assert pin(bodies['originals/'+name])==expected_pin
    for call in result['calls']:
        for stream in ('stdout','stderr'):
            assert pin(bodies['originals/'+call['name']+'.'+stream])==call[stream]
        if expected or call['name']!='hia-requests':
            assert call['returncode']==0
    if expected:
        assert [c['name'] for c in result['calls']]==[
            'generate','check','hia-requests','hia-requests-check','core-requests','core-requests-check']
        a=json.loads(bodies['originals/hia-requests/requests.json'])
        b=json.loads(bodies['originals/core-requests/requests.json'])
        assert a['module_requests']==b['module_requests']
        assert bodies['originals/hia-requests/complete.core.json']==bodies['originals/core-requests/complete.core.json']
        relation=json.loads(bodies['originals/INLINE_RELATION.json'])
        assert relation['expanded_calls']==179 and relation['whole_predecessor_restored']
        assert relation['module_operations']==[4917,3807] and relation['module_imports']==[52,0]
        assert not relation['finite_budget_equivalence_claimed'] and not relation['stack_frame_equivalence_claimed']
    else:
        assert [c['name'] for c in result['calls']]==['generate','check','hia-requests']
        assert result['error']=='GenericBudgetedCoreRejected: mutually recursive domain is outside this explicit profile'
        assert result['calls'][-1]['returncode'] is None
    folder=base/'source-custody-v1';folder.mkdir(mode=0o700)
    manifest={name:dict(pin(raw),mode=modes[name]) for name,raw in sorted(bodies.items())}
    mraw=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    (folder/'MANIFEST.json').write_bytes(mraw)
    with zipfile.ZipFile(folder/'ORIGINALS.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
        for name,raw in sorted(bodies.items()):
            info=zipfile.ZipInfo(name)
            info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=(stat.S_IFREG|modes[name])<<16
            z.writestr(info,raw)
    with zipfile.ZipFile(folder/'ORIGINALS.zip') as z:
        assert z.testzip() is None and len(z.infolist())==len(bodies)
        assert len({i.filename for i in z.infolist()})==len(bodies)
        for info in z.infolist():
            assert z.read(info.filename)==bodies[info.filename]
            assert stat.S_IMODE(info.external_attr>>16)==modes[info.filename]
    record={'status':'COMPLETE_ORIGINAL_CUSTODY_READBACK_PASS',
        'observation_passed':expected,'original_result':pin((out/'RESULT.json').read_bytes()),
        'archive':pin((folder/'ORIGINALS.zip').read_bytes()),'manifest':pin(mraw),
        'fixed_inputs':len(before),'original_calls':len(result['calls']),
        'members':len(bodies),'expanded_bytes':sum(map(len,bodies.values())),
        'all_input_physical_records_equal':True,'all_original_bytes_read':True,
        'all_zip_members_read_and_crc_checked':True,'native_calls':0,
        'new_product_executions':0,'source_and_data_only':True,
        'elapsed_ns_original':result['elapsed_ns']}
    (folder/'READBACK.json').write_text(json.dumps(record,sort_keys=True,indent=2)+'\n')
    return record

if __name__=='__main__':
    records=[retain(Path('/tmp/hia-private-header-inline-core-001'),False),retain(ROOT,True)]
    print(json.dumps(records,sort_keys=True))
