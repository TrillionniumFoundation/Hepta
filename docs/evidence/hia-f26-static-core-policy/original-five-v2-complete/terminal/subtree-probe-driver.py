"""Bounded read-only metadata of one admitted original-five process tree."""
import base64
import hashlib
import json
import os
from pathlib import Path
import time
import traceback

ROOT_PID = 1684090
ROOT_JOB = '1a241a2b71a-e37d-a291'
UNIT = 'hepta-runtime-job-' + ROOT_JOB
MAX_NODES = 64
MAX_FIELD_BYTES = 16384
MAX_TOTAL_BYTES = 524288
MAX_SECONDS = 10
started = time.monotonic_ns()
deadline = started + MAX_SECONDS * 10**9
used = 0
uid = os.geteuid()
report = {'schema':'hepta.original-five-owned-subtree-observation.v1',
          'job':ROOT_JOB,'root_pid':ROOT_PID,'unit':UNIT,
          'bounds':{'nodes':MAX_NODES,'field_bytes':MAX_FIELD_BYTES,'total_bytes':MAX_TOTAL_BYTES,'seconds':MAX_SECONDS},
          'read_only':True,'signals_sent':False,'ptrace_used':False,'environment_read':False,
          'native_executed':False,'qualification_result_changed':False,
          'complete_observation':False,'nodes':[],'vanished':[]}

def read(pid, leaf):
    global used
    assert time.monotonic_ns() < deadline, 'observation deadline'
    path = Path('/proc') / str(pid)
    assert path.stat(follow_symlinks=False).st_uid == uid, ('uid',pid)
    fd = os.open(path / leaf, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW)
    try:
        raw = os.read(fd, MAX_FIELD_BYTES + 1)
        assert len(raw) <= MAX_FIELD_BYTES, ('field bound',pid,leaf)
    finally:
        os.close(fd)
    used += len(raw)
    assert used <= MAX_TOTAL_BYTES, 'total byte bound'
    return raw

def raw_record(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'base64':base64.b64encode(raw).decode('ascii')}

def stat_record(raw):
    prefix, tail = raw.rsplit(b')',1)
    pid_text, comm = prefix.split(b'(',1)
    f = tail.split()
    assert len(f) >= 22
    return {'pid':int(pid_text),'comm':comm.decode('utf-8','backslashreplace'),
            'state':f[0].decode('ascii'),'ppid':int(f[1]),'pgrp':int(f[2]),'session':int(f[3]),
            'utime_ticks':int(f[11]),'stime_ticks':int(f[12]),'threads':int(f[17]),
            'starttime_ticks':int(f[19]),'raw':raw_record(raw)}

def admitted_group(raw):
    rows = raw.decode('utf-8').splitlines()
    return any(UNIT + '.service' in line.split(':',2)[-1].split('/') for line in rows)

try:
    first_raw = read(ROOT_PID, 'stat')
    first = stat_record(first_raw)
    assert first['pid'] == ROOT_PID
    root_group = read(ROOT_PID, 'cgroup')
    assert admitted_group(root_group), 'root does not belong to the exact admitted unit'
    report['initial_root_identity'] = {'pid':first['pid'],'starttime_ticks':first['starttime_ticks']}
    report['initial_root_cgroup'] = raw_record(root_group)
    pending = [(ROOT_PID,None)]
    visited = set()
    while pending:
        assert len(visited) < MAX_NODES, 'node bound'
        pid, expected_parent = pending.pop(0)
        assert pid not in visited, 'duplicate/cycle in current children relation'
        visited.add(pid)
        try:
            before = stat_record(read(pid,'stat'))
            assert before['pid'] == pid
            group_before = read(pid,'cgroup')
            assert admitted_group(group_before), ('outside admitted unit',pid)
            assert expected_parent is None or before['ppid'] == expected_parent, ('parent changed',pid)
            data = {leaf:read(pid,leaf) for leaf in ('comm','wchan','cmdline')}
            children_raw = read(pid, 'task/'+str(pid)+'/children')
            child_ids = [int(x) for x in children_raw.split()]
            assert len(child_ids) == len(set(child_ids)) and all(x > 1 for x in child_ids)
            assert len(visited)+len(pending)+len(child_ids) <= MAX_NODES, 'subtree node bound'
            after = stat_record(read(pid,'stat'))
            group_after = read(pid,'cgroup')
            assert (before['pid'],before['starttime_ticks']) == (after['pid'],after['starttime_ticks']), ('PID reused',pid)
            assert before['ppid'] == after['ppid'] and group_before == group_after
            assert admitted_group(group_after)
            record = {'identity':{'pid':pid,'starttime_ticks':before['starttime_ticks']},
                      'observed_parent':expected_parent,'before':before,'after':after,
                      'cgroup':raw_record(group_before),'raw':{k:raw_record(v) for k,v in data.items()},
                      'children_raw':raw_record(children_raw),'children':child_ids,
                      'argv_utf8':None,'comm_utf8':None,'wchan_ascii':None}
            try:
                record['argv_utf8'] = [a.decode('utf-8') for a in data['cmdline'].split(b'\0') if a]
                record['comm_utf8'] = data['comm'].decode('utf-8')
                record['wchan_ascii'] = data['wchan'].decode('ascii')
            except UnicodeError:
                record['text_decode_complete'] = False
            else:
                record['text_decode_complete'] = True
            report['nodes'].append(record)
            pending.extend((child,pid) for child in child_ids)
        except (FileNotFoundError,ProcessLookupError):
            report['vanished'].append({'pid':pid,'expected_parent':expected_parent})
    final = stat_record(read(ROOT_PID,'stat'))
    final_group = read(ROOT_PID,'cgroup')
    assert (final['pid'],final['starttime_ticks']) == (first['pid'],first['starttime_ticks']), 'root PID reused'
    assert final_group == root_group
    report['final_root'] = final
    report['complete_observation'] = not report['vanished']
except BaseException:
    report['error'] = traceback.format_exc()
finally:
    report['elapsed_ns'] = time.monotonic_ns() - started
    report['bytes_read'] = used
    print(json.dumps(report,sort_keys=True,indent=2),flush=True)
