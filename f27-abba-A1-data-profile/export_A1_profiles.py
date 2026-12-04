"""Read and preserve existing A1 profiles/trace as data; execute no artifacts."""
from pathlib import Path
import base64
from collections import Counter
import gzip
import hashlib
import io
import json
import os
import re
import stat
import struct
import tarfile
import time

BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f27-paired-cold-a0c846c577cc-v1')
NATIVE=BASE/'results/A1/runtime/hia-cold.native-cold'
OUT=BASE/'data-A1-profile-export-v1'
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
TARGET_PIDS={2319475,2319476,2349390,2350462,2350629}

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def stamp(value):
    return tuple(getattr(value,k) for k in FIELDS)

def fixed(path,limit=16777216):
    with path.open('rb') as f:
        before=os.fstat(f.fileno())
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1 and not path.is_symlink()
        assert before.st_size<=limit
        raw=f.read(limit+1)
        assert len(raw)==before.st_size
        assert stamp(before)==stamp(os.fstat(f.fileno()))==stamp(path.lstat())
        return raw

def save(path,value):
    raw=(json.dumps(value,sort_keys=True,indent=2)+'\n').encode()
    with path.open('xb') as f:f.write(raw)
    return pin(raw)

def main():
    started=time.monotonic_ns()
    OUT.mkdir(mode=0o700)
    first=BASE/'data-A1-journal-read-v1'
    rest=BASE/'data-A1-journal-read-remaining-v1'
    summaries=[json.loads(fixed(p/'SUMMARY.json')) for p in (first,rest)]
    assert [s['selected_phases'] for s in summaries]==[3,25]
    phase_rows=[row for summary in summaries for row in summary['phase_reports']]
    assert len({r['phase'] for r in phase_rows})==28
    assert all(r['whole_plan_consumed'] and r['complete_records']==r['planned_records'] for r in phase_rows)
    assert sum(r['complete_records'] for r in phase_rows)==276094
    paths={
        'reader/read_A1_journal_streams.py':BASE/'inputs/read_A1_journal_streams.py',
        'reader/export_A1_profiles.py':Path(__file__),
        'original/source-A.json':BASE/'source-A.json',
        'original/expected-phases.json':BASE/'inputs/expected-phases.json',
        'original/journal-metadata.json':BASE/'data-A1-native-evidence-metadata.json',
        'original/cold-process-owner.receipt':NATIVE/'cold/process-owner.receipt',
        'original/toolchain-process-owner.receipt':NATIVE/'toolchain/process-owner.receipt',
        'original/native-owner.exec.trace':BASE/'results/A1/runtime/hia-cold.native-cold.observer/native-owner.exec.trace',
        'original/observer-build.json':BASE/'results/A1/runtime/hia-cold.native-cold.observer/build.json',
        'profiles/three-summary.json':first/'SUMMARY.json',
        'profiles/remaining-summary.json':rest/'SUMMARY.json',
    }
    assert pin(fixed(paths['reader/read_A1_journal_streams.py']))['sha256']=='2f7a515fd7b410c85459a8ebb3b899701025a95e606b1a273719f6a94d1b7171'
    source=json.loads(fixed(paths['original/source-A.json']))
    bysha={}
    for row in source:bysha.setdefault(row['sha256'],[]).append(row)
    profiles=[]
    all_longest=[]
    for directory,summary in zip((first,rest),summaries):
        for item in summary['phase_reports']:
            phase=item['phase']
            report_path=directory/(phase+'.json')
            raw=fixed(report_path)
            assert pin(raw)==item['report']
            report=json.loads(raw)
            process_path=directory/(phase+'.processes.ndjson')
            process_raw=fixed(process_path)
            assert pin(process_raw)==report['process_report']
            assert report['status_counts']=={'0':report['planned_records']}
            calls=[]
            ordinary=[]
            for line in process_raw.splitlines():
                p=json.loads(line)
                calls.append(p)
                if p['owner_kind']==0:
                    words=struct.unpack('<16Q',base64.b64decode(p['receipt_capture_base64']))
                    assert words[0]==3544423351558687048
                    assert words[14]==p['recorded_elapsed_ns']
                    ordinary.append(p)
                else:
                    assert p['owner_kind']==1
            assert len(calls)==item['process_calls']
            assert sum(p['recorded_elapsed_ns'] for p in ordinary)==item['sum_recorded_ordinary_process_elapsed_ns']
            reduced=[]
            for p in ordinary:
                reduced.append({k:p[k] for k in ('sequence','returncode','timed_out','recorded_elapsed_ns',
                    'request_deadline_ns','request_construction_time_ns','global_deadline_clamped','image_origin','input_origin')})
            profiles.append({'phase':phase,'call_count':len(calls),
                'ordinary_call_count':len(ordinary),'owned_call_count':len(calls)-len(ordinary),
                'complete_records':report['complete_records'],
                'clamped_count':sum(p['global_deadline_clamped'] for p in ordinary),
                'ordinary_returncodes':dict(Counter(str(p['returncode']) for p in ordinary)),
                'ordinary_timed_out_calls':sum(p['timed_out'] for p in ordinary),
                'all_ordinary_capture_complete':all(p['capture_complete'] for p in ordinary),
                'all_ordinary_reaped':all(p['reaped'] for p in ordinary),
                'first_call':reduced[0] if reduced else None,'last_call':reduced[-1] if reduced else None,
                'longest_calls':sorted(reduced,key=lambda p:p['recorded_elapsed_ns'],reverse=True)[:5],
                'ordinary_elapsed_sum_ns':sum(p['recorded_elapsed_ns'] for p in ordinary)})
            all_longest.extend(dict(p,phase=phase) for p in reduced)
            paths['profiles/'+phase+'.json']=report_path
            paths['profiles/'+phase+'.processes.ndjson']=process_path
            plan=bysha[report['expected_phase']['plan_sha256']][0]
            actual=NATIVE/'cold/source'/plan['path']
            assert pin(fixed(actual))=={k:plan[k] for k in ('bytes','sha256','git_blob')}
            paths['original/plans/'+phase+'.hiacases']=actual
    trace_raw=fixed(paths['original/native-owner.exec.trace'])
    assert pin(trace_raw)=={'bytes':6549640,'sha256':'03c645ec8b6ad7fa55bb9e3a78cc5604e18d8496ef4007700e9f0f9788e3474a',
                          'git_blob':hashlib.sha1(b'blob 6549640\0'+trace_raw).hexdigest()}
    bypid={str(pid):[] for pid in TARGET_PIDS}
    line_count=0
    exec_counts=Counter()
    master_execs=[]
    for line in trace_raw.decode('utf-8').splitlines():
        line_count+=1
        match=re.match(r'^(\d+)\s+',line)
        if match:
            pid=match.group(1)
            if pid in bypid:bypid[pid].append({'line':line_count,'text':line})
        if 'execveat(' in line:
            exec_counts['execveat_lines']+=1
            if 'hia-cold-master' in line:master_execs.append({'line':line_count,'text':line})
        elif 'execve(' in line:exec_counts['execve_lines']+=1
    report={'schema':'hepta.A1.original-phase-data-profile.v1','native_executed':False,
        'original_gate_reclassified':False,'original_cold_status':5,
        'planned_all_phases':60,'planned_all_records':479882,'present_phases':28,
        'complete_records':276094,'all_present_phase_inputs_equal_original_plan':True,
        'all_present_phase_plans_complete':True,'other_32_phases_not_observed':True,
        'no_claim_that_journal_completion_implies_driver_or_archive_exit':True,
        'global_deadline_ns':445711010280769,'cold_start_ns':445531010280769,
        'phase_call_profiles':profiles,
        'sum_ordinary_child_elapsed_not_wall_ns':sum(p['ordinary_elapsed_sum_ns'] for p in profiles),
        'longest_ordinary_calls':sorted(all_longest,key=lambda p:p['recorded_elapsed_ns'],reverse=True)[:25],
        'trace':pin(trace_raw),'trace_lines':line_count,'trace_exec_counts':dict(exec_counts),
        'target_pid_all_original_trace_lines':bypid,'all_master_argv_exec_lines':master_execs,
        'timing_inference_rule':'unclamped request deadline minus original plan seconds; never infer clamped start',
        'profile_packet_excludes_raw_encoded_journals_and_archives':True,
        'raw_encoded_journals_remain_at_original_paths_with_full_SHA_Git_in_individual_reports':True,
        'reader_elapsed_ns':time.monotonic_ns()-started}
    report_pin=save(OUT/'profile.json',report)
    paths['profiles/profile.json']=OUT/'profile.json'
    members=[]
    packet=OUT/'profiles-original-plans-and-trace.tar.gz'
    with packet.open('xb') as raw_packet,gzip.GzipFile(filename='',mode='wb',fileobj=raw_packet,mtime=0,compresslevel=6) as zipped,tarfile.open(fileobj=zipped,mode='w|') as tar:
        for name,path in sorted(paths.items()):
            raw=fixed(path)
            entry=tarfile.TarInfo(name);entry.size=len(raw);entry.mode=0o600;entry.mtime=0
            tar.addfile(entry,io.BytesIO(raw))
            members.append({'path':name,**pin(raw)})
    packet_pin=pin(fixed(packet,67108864))
    index={'schema':'hepta.A1.profile-data-packet.v1','native_executed':False,
           'raw_encoded_journals_included':False,'qualification_granted':False,
           'members':members,'member_count':len(members),'raw_bytes':sum(m['bytes'] for m in members),
           'packet':packet_pin,'profile':report_pin,'reader_elapsed_ns':time.monotonic_ns()-started}
    index_pin=save(OUT/'INDEX.json',index)
    print(json.dumps({'output':str(OUT),'index':index_pin,'packet':packet_pin,'profile':report_pin,
                      'member_count':len(members),'native_executed':False},sort_keys=True),flush=True)

if __name__=='__main__':main()
