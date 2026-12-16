"""Read existing failed-cold clocks and resource samples; execute no product."""
from pathlib import Path
import bisect, collections, gzip, hashlib, importlib.util, json, re, struct, time, zipfile

HERE = Path(__file__).resolve().parent
ANALYSIS = HERE.parent
ROOT = ANALYSIS.parent
REFERENCE = Path('/tmp/hepta-current-cold-wide-chunks-001/reference/tools')
HEAD = '1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0'

def pin(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())

def save(name, obj):
    raw=(json.dumps(obj,sort_keys=True,indent=2)+'\n').encode()
    with (HERE/name).open('xb') as f:f.write(raw)
    return pin(raw)

def module(name, path, sha):
    raw=path.read_bytes();assert pin(raw)['git_blob']==sha
    spec=importlib.util.spec_from_file_location(name,path)
    obj=importlib.util.module_from_spec(spec);spec.loader.exec_module(obj)
    return obj

def one(z, manifest, phase, decoder, headers, pidrows, owner):
    raw=z.read(phase['journal_member']);assert pin(raw)==phase['journal']
    plan=z.read(phase['plan_member']);assert pin(plan)==phase['plan']
    nodes=decoder.plan(plan);reader=headers.Headers(nodes)
    windows=[]
    for row in phase['op5_header_rows']:
        for region in row['regions']:
            if region['name'] in ('receipt','request'):
                windows.append(dict(begin=region['begin'],end=region['end'],
                    node=row['node_index'],kind=region['name'],buffer=bytearray()))
    windows.sort(key=lambda r:r['begin'])
    assert len(windows)==2352 and all(a['end']<=b['begin'] for a,b in zip(windows,windows[1:]))
    cache=[None]*8192;physical=chunks=decoded_count=skipped=wi=0
    while physical<len(raw):
        assert len(raw)-physical>=32
        magic,size,payload,mode=struct.unpack_from('<4Q',raw,physical)
        signature=raw[physical:physical+8];assert 1<=size<=65504
        if signature==b'HIAQAZ03':
            assert payload==8 and mode==3 and len(raw)-physical>=40
            prior=decoder.q(raw,physical+32)
            assert prior<physical and physical-prior>=64
            assert raw[prior:prior+8] in (b'HIAQAZ01',b'HIAQAZ02')
            encoded=decoder.q(raw,prior+16)+32
            assert 64<=encoded<=65536 and encoded<=physical-prior
            body=raw[prior:prior+encoded];assert decoder.q(body,8)==size
            fp=decoder.fingerprint(body);assert cache[fp&8191]==(fp,prior+1,encoded)
            advance=40
        else:
            assert signature in (b'HIAQAZ01',b'HIAQAZ02') and 1<=payload<=65504
            encoded=payload+32;assert encoded<=len(raw)-physical
            body=raw[physical:physical+encoded];advance=encoded
            if encoded>=64:
                fp=decoder.fingerprint(body);cache[fp&8191]=(fp,physical+1,encoded)
        begin=reader.logical;end=begin+size
        while wi<len(windows) and windows[wi]['end']<=begin:
            w=windows[wi];assert len(w['buffer'])==w['end']-w['begin'];wi+=1
        intersects=wi<len(windows) and windows[wi]['begin']<end
        if reader.can_skip(size) and not intersects:
            reader.skip(size);skipped+=1
        else:
            decoded=decoder.decode(body);assert len(decoded)==size
            index=wi
            while index<len(windows) and windows[index]['begin']<end:
                w=windows[index];lo=max(begin,w['begin']);hi=min(end,w['end'])
                if hi>lo:w['buffer'].extend(decoded[lo-begin:hi-begin])
                index+=1
            reader.feed(decoded);decoded_count+=1
        assert reader.logical==end
        physical+=advance;chunks+=1
    assert physical==len(raw) and chunks==phase['physical_chunks']==120933
    assert reader.logical==1171748223 and reader.index==22544 and reader.current is None and not reader.header
    assert reader.rows==phase['op5_header_rows']
    for w in windows:assert len(w['buffer'])==w['end']-w['begin']
    captured={(w['node'],w['kind']):bytes(w['buffer']) for w in windows}
    expected_driver={'original-signed':17966,'modified-signed':17965}[phase['phase']]
    rows=[];previous_deadline=0;previous_finish_lower=None
    for row in phase['op5_header_rows']:
        index=row['node_index'];receipt=captured[index,'receipt'];request=captured[index,'request']
        assert len(receipt)==128 and receipt[:8]==b'HIASBR01' and request[:8]==b'HIASUB01' and len(request)>=128
        q=struct.unpack_from('<16Q',request);r=struct.unpack('<16Q',receipt)
        assert q[1]==expected_driver and q[2]<=owner['deadline_ns'] and q[2]>=previous_deadline
        assert r[2]==0 and r[12:14]==(1,1) and r[15]==1
        assert r[5:12]==(row['header_words'][1],row['header_words'][1],row['header_words'][2],row['header_words'][2],0,0,0)
        assert nodes[index]['args']==row['arguments'] and len(row['arguments'])>=5
        seconds=row['arguments'][2];assert seconds in (15,20,180)
        assert 0<r[14]<seconds*1_000_000_000
        target=pidrows[str(r[4])];assert len(target['sigchld'])==1
        termination=target['termination'];status=target['sigchld'][0]['status']
        if termination['signal'] is None:
            assert termination['exit_code']==0 and status=='0' and r[1]==r[3]==0
        else:
            assert termination['exit_code'] is None and termination['signal']=='SIGILL' and status=='SIGILL'
            assert r[1]==(1<<64)-4 and r[3] in (4,132)
        child_owner=pidrows[str(target['sigchld'][0]['parent'])]
        assert len(child_owner['sigchld'])==1 and child_owner['sigchld'][0]['parent']==expected_driver
        assert target['execs'][-1]['role']=='child' and child_owner['execs'][-1]['role']=='hia-cold-child'
        exact=q[2]<owner['deadline_ns']
        clock_lower=q[2]-seconds*1_000_000_000
        assert clock_lower>=owner['started_ns']
        if exact and previous_finish_lower is not None:assert clock_lower>=previous_finish_lower
        start_lower=max(clock_lower,previous_finish_lower or clock_lower)
        finish_lower=start_lower+r[14]
        assert finish_lower<owner['cleanup_finished_ns']
        stdout_prefix=bytes.fromhex(row['stdout_prefix_hex'])
        native_elapsed=None
        if stdout_prefix[:8]==b'HIAOBR02':
            assert len(stdout_prefix)==24;native_elapsed=struct.unpack_from('<Q',stdout_prefix,16)[0]
            assert native_elapsed<=r[14]
        rows.append(dict(node=index,seconds=seconds,driver_pid=q[1],target_pid=r[4],subprocess_owner_pid=child_owner['pid'],
            receipt=pin(receipt),request=pin(request),receipt_words=[str(v) for v in r],request_words=[str(v) for v in q],
            job_deadline_ns=q[2],deadline_capped=not exact,request_clock_exact_ns=clock_lower if exact else None,
            request_clock_lower_ns=clock_lower,sequential_request_clock_lower_ns=start_lower,
            receipt_interval_ns=r[14],receipt_interval_end_lower_ns=finish_lower,native_elapsed_ns=native_elapsed,
            stdout_protocol=row['stdout_magic'],target_terminal_status=status,target_exec_trace_line=target['execs'][-1]['line'],
            target_terminal_trace_line=target['termination']['line'],owner_terminal_trace_line=child_owner['termination']['line']))
        previous_deadline=q[2];previous_finish_lower=finish_lower
    assert len(rows)==1176 and collections.Counter(r['target_terminal_status'] for r in rows)=={'0':1076,'SIGILL':100}
    uncapped=[i for i,r in enumerate(rows) if not r['deadline_capped']];assert uncapped
    last_uncapped=uncapped[-1]
    assert all(r['deadline_capped'] for r in rows[last_uncapped+1:])
    tail=json.loads((ANALYSIS/(phase['phase']+'-diagnostic-v4.json')).read_bytes())
    assert tail['journal']==pin(raw) and tail['complete_records']==22544 and tail['logical_bytes']==reader.logical
    assert len(tail['tail'])==12 and tail['tail'][0]['index']==22532 and tail['tail'][-1]['index']==22543
    info=z.getinfo(phase['journal_member'])
    return dict(phase=phase['phase'],driver_pid=expected_driver,plan=pin(plan),journal=pin(raw),
        physical_chunks=chunks,decoded_chunks=decoded_count,skipped_nonselected_body_chunks=skipped,
        all_22544_record_headers_inputs_and_1176_result_headers_equal_prior_reader=True,
        all_1176_complete_receipts_and_requests_read=True,all_targets_and_owners_match_original_trace=True,
        uncapped_requests=len(uncapped),capped_requests=len(rows)-len(uncapped),first_request_clock_ns=rows[0]['request_clock_exact_ns'],
        last_uncapped=rows[last_uncapped],last_target=rows[-1],
        final_receipt_interval_end_lower_ns=rows[-1]['receipt_interval_end_lower_ns'],
        tail_window_upper_ns=owner['cleanup_finished_ns']-rows[-1]['receipt_interval_end_lower_ns'],
        sum_receipt_elapsed_ns=sum(r['receipt_interval_ns'] for r in rows),
        sum_receipt_elapsed_from_last_uncapped_ns=sum(r['receipt_interval_ns'] for r in rows[last_uncapped:]),
        last_op5_node=22531,remaining_record_nodes=12,remaining_logical_bytes_after_last_op5=reader.logical-(phase['op5_header_rows'][-1]['result_start']+phase['op5_header_rows'][-1]['result_bytes']),
        zip_member_date_time=list(info.date_time),zip_extra_hex=info.extra.hex(),
        zip_timestamp_used_as_monotonic_observation=False,
        tail_records=tail['tail'],rows=rows)

def fields(raw):
    return {line.split()[0]:int(line.split()[1]) for line in raw.splitlines()}

def pressure(raw, kind):
    line=next(x for x in raw.splitlines() if x.startswith(kind+' '))
    return int(dict(x.split('=',1) for x in line.split()[1:])['total'])

def resources(samples):
    out=[]
    for index,(a,b) in enumerate(zip(samples,samples[1:])):
        span=b['monotonic_ns']-a['monotonic_ns'];assert span>0
        ca=a.get('child_cgroup_counters');cb=b.get('child_cgroup_counters')
        cpu=None
        if ca is not None and cb is not None:
            x,y=fields(ca['cpu.stat']),fields(cb['cpu.stat'])
            cpu={k:y[k]-x[k] for k in x.keys()&y.keys()}
            assert all(v>=0 for v in cpu.values())
        x=[int(v) for v in a['disk_counters'][0].split()[3:]]
        y=[int(v) for v in b['disk_counters'][0].split()[3:]]
        out.append(dict(index=index,begin_ns=a['monotonic_ns'],end_ns=b['monotonic_ns'],span_ns=span,
            shared_cgroup_cpu_delta=cpu,shared_cgroup_usage_core_equivalent=None if cpu is None else cpu['usage_usec']*1000/span,
            host_io_full_pressure_delta_usec=pressure(b['io_pressure'],'full')-pressure(a['io_pressure'],'full'),
            host_cpu_some_pressure_delta_usec=pressure(b['cpu_pressure'],'some')-pressure(a['cpu_pressure'],'some'),
            host_memory_full_pressure_delta_usec=pressure(b['memory_pressure'],'full')-pressure(a['memory_pressure'],'full'),
            disk_sectors_read_delta=y[2]-x[2],disk_sectors_written_delta=y[6]-x[6],disk_write_milliseconds_delta=y[7]-x[7],
            begin_memory=a['memory'],end_memory=b['memory'],begin_storage=a['storage'],end_storage=b['storage'],
            shared_cgroup_cpu_quota_before=None if ca is None else ca['cpu.max'],shared_cgroup_cpu_quota_after=None if cb is None else cb['cpu.max']))
    return out

def main():
    started=time.monotonic();HERE.mkdir(mode=0o700,exist_ok=True)
    manifest_raw=(ROOT/'readback/MANIFEST.json').read_bytes();assert pin(manifest_raw)['git_blob']=='e3dacee79405a11a14ac7580feb82e9b21aef29c'
    manifest=json.loads(manifest_raw);members={r['path']:r for r in manifest['members']}
    partition_raw=(ANALYSIS/'RESULT_PARTITION_HEADERS.json').read_bytes();assert pin(partition_raw)['git_blob']=='3b59c40c9ead0cafbc7d6fe874d0631037f16692'
    partition=json.loads(partition_raw);assert partition['passed'] and partition['source_head']==HEAD
    pidraw=(ANALYSIS/'PID_ROWS.json').read_bytes();assert pin(pidraw)['git_blob']=='eb5169a2869599f787eec12964af7c8761792444'
    pidrows=json.loads(pidraw)
    decoder=module('exact_original_decoder',ANALYSIS/'read_journals_actual.py','cabc5dcbc1cb7e9837d2700b7c8904bdb17f1164')
    headers=module('exact_original_header_reader',ANALYSIS/'read_result_partition_headers.py','e145b497b471b549f76c975813b549437e9c1e02')
    with zipfile.ZipFile(ROOT/'original.zip') as z:
        read_inputs={}
        def get(name):
            raw=z.read(name);assert pin(raw)=={k:members[name][k] for k in ('bytes','sha256','git_blob')}
            read_inputs[name]=pin(raw);return raw
        owner_raw=get('chain/cold/process-owner.receipt');assert len(owner_raw)==720 and owner_raw[:8]==b'HIACOR01'
        ow=struct.unpack_from('<32Q',owner_raw);assert len(owner_raw)==256+ow[16]*40+ow[18]*48
        assert ow[6:8]==(180,3000000000) and ow[5]-ow[4]==180000000000
        assert ow[1]==2 and ow[9]==124 and ow[10]==1 and ow[22]==1 and ow[24]==0
        assert ow[19]>=ow[5] and ow[19]<=ow[23]<=ow[20] and ow[20]-ow[19]==3000000000
        owner=dict(started_ns=ow[4],deadline_ns=ow[5],cleanup_started_ns=ow[19],cleanup_deadline_ns=ow[20],cleanup_finished_ns=ow[23],raw=pin(owner_raw),raw_header_words=[str(x) for x in ow])
        source_map_raw=gzip.decompress(get('observation/SOURCE_BEFORE.json.gz'))
        source_map={r['path']:r for r in json.loads(source_map_raw)};assert len(source_map)==11353
        source_pins={}
        for name in ('generate_hia_subprocess.py','generate_hia_cold_qualification_driver.py','generate_hia_cold_master.py','hia_native_cold_chain.py'):
            raw=(REFERENCE/name).read_bytes();row=source_map['tools/'+name]
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            source_pins['tools/'+name]=pin(raw)
        subprocess=(REFERENCE/'generate_hia_subprocess.py').read_text()
        driver=(REFERENCE/'generate_hia_cold_qualification_driver.py').read_text()
        assert 'put(w, at + 16, minimum(uint(s, 16), now(w) + get(w, 544) * 1000000000))' in driver
        assert 'if now(w) >= uint(s, 16) or job_request(s, w) == 0:' in driver
        assert 'put(w, 4208, get(w, 128) * 1000000000 + get(w, 136) - get(w, 24))' in subprocess
        assert 'return call(o, w, 112, 61, r, 600, 0, 0, 0, 0, 12)' in driver
        resource_raw=get('chain/full-cold.resources.jsonl');samples=[json.loads(x) for x in resource_raw.splitlines()];assert len(samples)==42
        outer_resource_raw=get('observation/original-full-cold-post-chain.resources.jsonl');outer_samples=[json.loads(x) for x in outer_resource_raw.splitlines()];assert len(outer_samples)==42
        chain=get('chain/qualification.json');chain_report=json.loads(chain)
        assert chain_report['source_head']==HEAD and not chain_report['passed'] and len(chain_report['commands'])==1
        trace=get('chain/full-cold.exec.trace');assert trace==(ANALYSIS/'full-cold.exec.trace').read_bytes()
        assert chain_report['commands'][0]['trace_argv'][5]=='trace=execve,execveat'
        phases=[one(z,members,p,decoder,headers,pidrows,owner) for p in partition['phases']]
        for p in phases:
            read_inputs[next(x['journal_member'] for x in partition['phases'] if x['phase']==p['phase'])]=p['journal']
        intervals=resources(samples);outer_intervals=resources(outer_samples)
        original_data=HERE/'original-data';original_data.mkdir(mode=0o700)
        for name,raw in [('process-owner.receipt',owner_raw),('full-cold.resources.jsonl',resource_raw),('outer.resources.jsonl',outer_resource_raw),('qualification.json',chain)]:
            with (original_data/name).open('xb') as f:f.write(raw)
    all_rows={p['phase']:p.pop('rows') for p in phases}
    rows_pin=save('TIMING_ROWS.json',dict(schema='hepta.failed-cold-original-op5-clock-rows.v1',source_head=HEAD,phases=all_rows))
    first=min(p['first_request_clock_ns'] for p in phases)
    result=dict(schema='hepta.failed-cold-tail-existing-observation.v1',source_head=HEAD,run_id=49752910836,artifact_id=16978330555,
        native_executions=0,project_imports=0,original_data_reader_modules_only=True,original_failure_unchanged=True,whole_cold_qualified=False,
        owner=owner,source_pins=source_pins,original_member_pins=read_inputs,partition_report=pin(partition_raw),pid_rows=pin(pidraw),timing_rows=rows_pin,
        phases=phases,resource_intervals=intervals,outer_resource_intervals=outer_intervals,
        intervals_intersecting_final_signed_execution=[r for r in intervals if r['end_ns']>=first],
        times_are_producer_monotonic_ns=True,exact_last_target_clock_available=False,
        exact_finish_fsync_sha_reread_durations_available=False,trace_has_only_exec_syscalls_no_timestamps_or_durations=True,
        final_record_alone_proves_final_digest_receipt=False,zip_times_are_unqualified_two_second_archive_metadata=True,
        sequential_lower_bound_rule='Start clock is exact only while min(global_deadline, clock+limit) is uncapped. Once capped, start >= deadline-limit. Each recorded subprocess elapsed interval follows request creation and precedes driver wait completion; the same driver waits before the next node. Propagate max(prior interval-end lower bound, request lower bound)+receipt elapsed. This bounds final target completion from below, not its exact completion time.',
        tail_upper_bound_rule='Owner cleanup completion is an observed upper bound after both remaining drivers were killed. Subtract the last receipt interval-end lower bound. The difference includes unobserved gaps, remaining 12 ordinary nodes, finalization, interruption and owner cleanup; it is not a measured SHA or fsync duration.',
        resource_scope='Host and hosted-compute-agent cgroup aggregate observations. They do not isolate product CPU or a particular process or syscall.',
        seconds=time.monotonic()-started)
    result_pin=save('TAIL_TIMING_READBACK.json',result)
    print(json.dumps(dict(status='ORIGINAL_TIMING_AND_RESOURCE_DATA_READBACK_PASS',report=result_pin,rows=rows_pin,seconds=result['seconds'],
        phases=[{k:p[k] for k in ('phase','uncapped_requests','capped_requests','first_request_clock_ns','final_receipt_interval_end_lower_ns','tail_window_upper_ns','sum_receipt_elapsed_ns','sum_receipt_elapsed_from_last_uncapped_ns')} for p in phases])))

if __name__=='__main__':main()
