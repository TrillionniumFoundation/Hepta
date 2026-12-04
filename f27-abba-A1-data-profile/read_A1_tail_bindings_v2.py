"""Data-only exact PID and unfinished archive binding for the original A1."""
from pathlib import Path
import base64
import hashlib
import json
import os
import re
import stat
import struct

BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f27-paired-cold-a0c846c577cc-v1')
NATIVE=BASE/'results/A1/runtime/hia-cold.native-cold'
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def read(path,expected_sha):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        before=os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size<67108864
        with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(before.st_size+1)
        stamp=lambda s:tuple(getattr(s,k) for k in FIELDS)
        assert len(raw)==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat())
        if expected_sha is not None:assert hashlib.sha256(raw).hexdigest()==expected_sha
        return raw,before
    finally:os.close(fd)

def main():
    out=BASE/'data-A1-tail-bindings-v2.json'
    assert not out.exists()
    profile_raw,_=read(BASE/'data-A1-profile-export-v1/profile.json','1035870576566408848f6605421fd9dc6b41b743baaa0df27f51b984197d2d32')
    profile=json.loads(profile_raw)
    trace_raw,_=read(BASE/'results/A1/runtime/hia-cold.native-cold.observer/native-owner.exec.trace',profile['trace']['sha256'])
    assert pin(trace_raw)==profile['trace']
    child_parents={}
    for line in trace_raw.decode('utf-8').splitlines():
        match=re.match(r'^(\d+)\s+--- SIGCHLD .*?si_pid=(\d+)',line)
        if match:child_parents.setdefault(int(match[2]),set()).add(int(match[1]))
    parent_children={pid:{int(re.search(r'si_pid=(\d+)',line['text']).group(1))
                         for line in rows if 'si_pid=' in line['text']}
                     for pid,rows in profile['target_pid_all_original_trace_lines'].items()}
    bindings=[]
    for phase,expected in [('original-names','8af044e943ea7bc37626d363cbbbc2b8a29eda038ce25e82f132e0c9841752b5'),
                           ('modified-names','0ce9495a513b08bae7f72e97161787a0f672a05c8066972a9673cb3afb8f031b')]:
        raw,_=read(BASE/'data-A1-journal-read-v1'/(phase+'.processes.ndjson'),expected)
        children=[]
        for line in raw.splitlines():
            p=json.loads(line)
            assert p['receipt_capture_complete']
            receipt=base64.b64decode(p['receipt_capture_base64'],validate=True)
            words=struct.unpack_from('<'+'Q'*min(32,len(receipt)//8),receipt)
            if p['owner_kind']==0:
                assert len(receipt)==128 and words[0]==3544423351558687048
                leaf=words[4]
                parents=child_parents[leaf]
                assert len(parents)==1
                child=next(iter(parents))
            else:
                assert p['owner_kind']==1 and len(receipt)>=256 and receipt[:8]==b'HIACOR01'
                child=words[2]
            children.append(child)
        assert len(children)==len(set(children))==884
        matches=[pid for pid,pids in parent_children.items() if pids==set(children)]
        assert len(matches)==1
        bindings.append({'phase':phase,'process_stream':pin(raw),'driver_pid':int(matches[0]),
                         'all_883_ordinary_two_hop_edges_and_1_owned_direct_edge_match':True,
                         'child_pids_in_plan_order':children,
                         'terminal_original_trace_lines':profile['target_pid_all_original_trace_lines'][matches[0]][-3:]})
    metadata_raw,_=read(BASE/'data-A1-native-evidence-metadata.json','cf482d6b75001c9d68998cce9b72bd990a88de4c7754520eb39e2b7ce78dc24a')
    meta=json.loads(metadata_raw)
    archive_rel='cold/qualification/modified-scalar-casts.hiaqar'
    expected=next(row for row in meta['phase_journal_and_archive_metadata'] if row['path']==archive_rel)
    archive,before=read(NATIVE/archive_rel,None)
    for name,field in [('dev','st_dev'),('ino','st_ino'),('bytes','st_size'),('nlink','st_nlink'),('mtime_ns','st_mtime_ns'),('ctime_ns','st_ctime_ns')]:
        assert expected[name]==getattr(before,field)
    assert expected['mode']==stat.S_IMODE(before.st_mode)==0o600
    journal_report_raw,_=read(BASE/'data-A1-journal-read-remaining-v1/modified-scalar-casts.json',None)
    journal_report=json.loads(journal_report_raw)
    summary_raw,_=read(BASE/'data-A1-journal-read-remaining-v1/SUMMARY.json','14323e2df3a8c63acbe9afb5c0b764d86e0f58219fbc14022fe6bc647386c90b')
    summary=json.loads(summary_raw)
    assert pin(journal_report_raw)==next(row['report'] for row in summary['phase_reports'] if row['phase']=='modified-scalar-casts')
    assert archive[:8]==b'HIAQAR01'
    files,nodes,planbytes=struct.unpack_from('<3Q',archive,8)
    assert files==1 and nodes==23768 and planbytes==journal_report['plan']['bytes']
    assert archive[32:64].hex()==journal_report['plan']['sha256']
    namesize,size=struct.unpack_from('<2Q',archive,64)
    name=archive[112:112+128]
    assert name[:namesize]==b'evidence.hiaqj' and name[namesize:]==bytes(128-namesize)
    assert len(archive)==64+176+size
    body=archive[240:]
    assert pin(body)==journal_report['journal']['encoded']
    assert archive[80:112].hex()==hashlib.sha256(body).hexdigest()
    result={'schema':'hepta.A1.original-tail-binding.v1','native_executed':False,
        'qualification_granted':False,'original_timeout_cleanup_failure_unchanged':True,
        'profile':pin(profile_raw),'trace':pin(trace_raw),'driver_bindings':bindings,
        'archive':{'path':archive_rel,'pin':pin(archive),'mode':stat.S_IMODE(before.st_mode),
                   'whole_archive_exact_one_record_no_trailing_bytes':True,
                   'full_original_plan_header_and_embedded_journal_pin_equal':True,
                   'all_23768_embedded_journal_records_already_independently_verified':True,
                   'original_metadata_identity_unchanged':True,
                   'archive_content_complete_does_not_grant_seal_or_exit':True,
                   'journal':pin(body),'journal_report':pin(journal_report_raw)},
        'observation_limit':'exec-only original trace cannot identify fsync or hashing as the interrupted operation'}
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with out.open('xb') as f:f.write(raw)
    print(json.dumps({'path':str(out),'pin':pin(raw),'driver_bindings':[{'phase':r['phase'],'pid':r['driver_pid']} for r in bindings],
                      'archive':result['archive'],'native_executed':False},sort_keys=True),flush=True)

if __name__=='__main__':main()
