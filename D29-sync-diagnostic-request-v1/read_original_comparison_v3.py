"""Read only recorded cold receipts, manifests and original A1 process streams."""
from pathlib import Path
import base64, hashlib, json, re, struct, zipfile, zlib

OUT=Path('/workspace/scratch/a0c846c577cc/cold-tail-diagnostic-v1')
A1=Path('/tmp/hia-A1-original-profile-data-a0c846c577cc-v1')
F26=Path('/workspace/scratch/a0c846c577cc/f26-original-five-v2-complete/identity')
F29=Path('/tmp/f29-original-positive-workflows-v1/formal')
MASTER_SOURCE='66a9d1d9eaaaf99e92ed1ccef3fddde907a9125d'

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def save(name,raw):
    path=OUT/name
    if path.exists():assert path.read_bytes()==raw
    else:
        with path.open('xb') as stream:stream.write(raw)
    return pin(raw)

def read_json(path):
    raw=path.read_bytes()
    return json.loads(raw),pin(raw)

def manifest(raw):
    assert raw[:8]==b'HIASXM01'
    count,version,reserved=struct.unpack_from('<3Q',raw,8)
    assert version==1 and reserved==0
    at=32;rows={}
    for _ in range(count):
        assert at+48<=len(raw)
        n,size=struct.unpack_from('<2Q',raw,at)
        assert n and at+48+n<=len(raw)
        name=raw[at+48:at+48+n].decode('ascii')
        assert name not in rows
        rows[name]={'bytes':size,'sha256':raw[at+16:at+48].hex()}
        at+=48+n
    assert at==len(raw) and list(rows)==sorted(rows)
    return rows

def master(raw,report,expected):
    assert raw[:8]==b'HIAQMR01' and len(raw)==11648
    h=struct.unpack_from('<16Q',raw)
    assert h[1]==len(report['phases'])==len(expected)==60
    assert h[2]<h[3] and h[4:8]==(2,1,2,4) and h[13:]==(0,0,0)
    rows=[]
    for i,(phase,plan) in enumerate(zip(report['phases'],expected)):
        at=128+i*192;w=struct.unpack_from('<12Q',raw,at)
        assert w[0]==i and w[4]==phase['node_count']==plan['node_count']
        assert phase['id']==plan['id'] and w[11]==0
        assert raw[at+96:at+128].hex()==phase['plan_sha256']==plan['plan_sha256']
        assert raw[at+128:at+160].hex()==phase['journal_sha256']
        assert raw[at+160:at+192].hex()==phase['archive_sha256']
        assert h[2]<=w[6]<=w[7]<=w[8]<=h[3] and w[9]>=240 and 1<=w[10]<=4096
        assert phase['returncode']==0 and phase['sealed'] and phase['cleanup_complete']
        rows.append({'id':phase['id'],'kind_code':w[1],'label_code':w[2],
          'family_code':w[3],'node_count':w[4],'plan_bytes':w[5],
          'plan_sha256':phase['plan_sha256'],'journal_sha256':phase['journal_sha256'],
          'archive_sha256':phase['archive_sha256'],'archive_bytes':w[9],'archive_files':w[10],
          'launch_ns':w[6],'driver_done_observed_ns':w[7],'archive_done_observed_ns':w[8],
          'start_relative_ns':w[6]-h[2],'driver_span_ns':w[7]-w[6],
          'after_driver_to_archive_done_ns':w[8]-w[7],'phase_span_ns':w[8]-w[6],
          'archive_done_relative_ns':w[8]-h[2]})
    assert sum(row['node_count'] for row in rows)==479882
    return {'raw':pin(raw),'header_u64':list(h),'phase_count':60,'nodes':479882,
        'master_span_ns':h[3]-h[2],'actual_owner_elapsed_ns':report['nested_wall_elapsed_ns'],
        'actual_cleanup_elapsed_ns':report['cleanup_wall_elapsed_ns'],
        'original_budget_seconds':[report['qualification_wall_limit_seconds'],report['cleanup_wall_limit_seconds']],
        'all_60_row_index_plan_node_journal_archive_pins_match_original_report':True,
        'clock_semantics':'master CLOCK_MONOTONIC observations; after-driver span includes queueing and scheduling; it is not pure archive CPU or fsync duration',
        'phases':rows}

def main():
    expected,expected_pin=read_json(A1/'selected/original/expected-phases.json')
    report26,report26pin=read_json(F26/'cold-report.json')
    report29,report29pin=read_json(F29/'selected/hia-formal-cold.json')
    full29,full29pin=read_json(F29/'full-readback.json')
    inventory={r['path']:r for r in full29['all_members']}
    take={
      'master.receipt':'hia-formal-cold.native-cold/cold/master.receipt',
      'cold.process-owner.receipt':'hia-formal-cold.native-cold/cold/process-owner.receipt',
      'toolchain.process-owner.receipt':'hia-formal-cold.native-cold/toolchain/process-owner.receipt',
      'toolchain.manifest.hiasxm':'hia-formal-cold.native-cold/toolchain/toolchain.manifest.hiasxm',
      'source.manifest.hiasxm':'hia-formal-cold.native-cold/toolchain/source.manifest.hiasxm'}
    selected={}
    with zipfile.ZipFile(F29/'original.zip') as archive:
        for local,member in take.items():
            raw=archive.read(member);row=inventory[member]
            assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
            assert zlib.crc32(raw)&0xffffffff==row['crc32']==archive.getinfo(member).CRC
            save('F29-'+local,raw)
            selected[member]={**pin(raw),'crc32':row['crc32']}
    result={'schema':'hepta.original-cold-tail-comparison.v1',
      'native_executed':False,'qualification_granted':False,'original_A1_failure_unchanged':True,
      'F29_is_different_source_and_runner_not_performance_control':True,
      'inputs':{'expected':expected_pin,'F26_report':report26pin,'F29_report':report29pin,'F29_full_readback':full29pin,
        'F29_original_zip':full29['original_zip'],'F29_selected_complete_original_members':selected}}
    sourcepin=pin((OUT/'source/generate_hia_cold_master.py').read_bytes())
    assert sourcepin['git_blob']==MASTER_SOURCE
    result['master_receipt_author']=sourcepin
    manifests={}
    for label in ('F26','A1','F29'):
        toolsraw=(OUT/(label+'-toolchain.manifest.hiasxm')).read_bytes()
        sourceraw=(OUT/(label+'-source.manifest.hiasxm')).read_bytes()
        tools=manifest(toolsraw);sources=manifest(sourceraw)
        assert len(tools)==47 and len(sources)==1897
        report={'F26':report26,'F29':report29}.get(label)
        if report is not None:assert {k:v['sha256'] for k,v in sources.items()}==report['source_manifest']
        manifests[label]={'tools':tools,'sources':sources,'tools_pin':pin(toolsraw),'sources_pin':pin(sourceraw)}
    assert manifests['F26']==manifests['A1']
    author_heads,author_head_pin=read_json(OUT/'master-author-heads.full.json')
    assert {r['head'] for r in author_heads}=={'3e09c2e943706e049a8bfdc65a85aaa705ce9e6b','4cbb60195bc18eb7c9d82d08a5813b2e6b3de64f','ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9'}
    for r in author_heads:
        v=r['response']['structuredContent']
        assert v['sha']==MASTER_SOURCE and pin(v['content'].encode())==sourcepin
    result['master_author_exact_full_source_heads']=author_head_pin
    result['hosted_Python_author_outside_native_1897_manifest']=True
    result['same_F26_A1_complete_47_tool_and_1897_source_manifest_bytes']=True
    result['complete_manifests']=manifests
    result['F29_vs_F26_tools_changed']=[{'path':k,'F26':manifests['F26']['tools'][k],'F29':v}
        for k,v in manifests['F29']['tools'].items() if manifests['F26']['tools'][k]!=v]
    result['F29_vs_F26_sources_changed']=[{'path':k,'F26':manifests['F26']['sources'][k],'F29':v}
        for k,v in manifests['F29']['sources'].items() if manifests['F26']['sources'][k]!=v]
    result['F26']=master((OUT/'F26-ROG-v2-master.receipt').read_bytes(),report26,expected)
    result['F29']=master((OUT/'F29-master.receipt').read_bytes(),report29,expected)
    trace=(A1/'selected/original/native-owner.exec.trace').read_bytes()
    profile,profilepin=read_json(A1/'profile.json')
    assert pin(trace)==profile['trace']
    children={};parents={};terminal={};master_signals=[];execs={}
    for lineno,line in enumerate(trace.decode('utf-8').splitlines(),1):
        m=re.match(r'^(\d+)\s+--- SIGCHLD .*?si_pid=(\d+)',line)
        if m:
            parent,child=map(int,m.groups())
            children.setdefault(parent,set()).add(child);parents.setdefault(child,set()).add(parent)
            if parent==2319476:master_signals.append({'line':lineno,'text':line,'child':child})
        m=re.match(r'^(\d+)\s+(\+\+\+ (?:exited with|killed by).*)',line)
        if m:terminal.setdefault(int(m[1]),[]).append({'line':lineno,'text':line})
        m=re.match(r'^(\d+)\s+(?:execveat|execve)\(',line)
        if m:execs.setdefault(int(m[1]),[]).append({'line':lineno,'text':line})
    def actual_terminal(pid):
        signals=[r for r in master_signals if r['child']==pid]
        explicit=terminal.get(pid,[])
        assert len(signals)<=1 and len(explicit)<=1
        if signals:
            assert 'si_code=CLD_EXITED' in signals[0]['text'] and 'si_status=0,' in signals[0]['text'] and not explicit
            return {'status':'exited','returncode':0,'evidence':signals[0],'source':'actual parent SIGCHLD; original strace -qq suppresses successful +++ exit lines'}
        assert len(explicit)==1 and '+++ killed by SIGKILL +++' in explicit[0]['text']
        return {'status':'killed','signal':'SIGKILL','evidence':explicit[0],'source':'actual explicit trace termination'}
    rows=[]
    for plan in expected:
        phase=plan['id'];path=A1/'selected/profiles'/(phase+'.json')
        if not path.exists():continue
        summary,summarypin=read_json(path)
        assert summary['expected_phase']==plan and summary['whole_plan_consumed']
        stream=A1/'selected/profiles'/(phase+'.processes.ndjson')
        raw=stream.read_bytes();assert pin(raw)==summary['process_report']
        direct=[];drivers=[];ordinary=0;owned=0;unclamped=[];elapsed_sum=0
        for line in raw.splitlines():
            call=json.loads(line);b=base64.b64decode(call['receipt_capture_base64'],validate=True)
            assert call['receipt_capture_complete'] and pin(b)==call['parts']['receipt']
            w=struct.unpack_from('<'+'Q'*min(32,len(b)//8),b)
            if call['owner_kind']==0:
                assert len(b)==128 and w[0]==3544423351558687048 and len(parents[w[4]])==1
                child=next(iter(parents[w[4]]))
                assert len(parents[child])==1
                driver=next(iter(parents[child]));ordinary+=1;elapsed_sum+=call['recorded_elapsed_ns']
                if not call['global_deadline_clamped']:
                    assert call['request_construction_time_ns']==call['request_deadline_ns']-call['plan_seconds']*1000000000
                    unclamped.append((call['request_construction_time_ns'],call['request_construction_time_ns']+call['recorded_elapsed_ns']))
            else:
                assert call['owner_kind']==1 and b[:8]==b'HIACOR01'
                child=w[2];driver=w[3];owned+=1
                assert parents.get(child)=={driver}
            direct.append(child);drivers.append(driver)
        assert drivers and len(set(drivers))==1
        driver=drivers[0]
        assert children[driver]==set(direct) and len(set(direct))==len(direct)
        outcome=actual_terminal(driver)
        assert any('execveat(3, "", ["hia-cold-master"]' in r['text'] for r in execs[driver])
        row={'id':phase,'summary':summarypin,'process_stream':pin(raw),'driver_pid':driver,
            'all_process_parent_edges_exact':True,'ordinary_processes':ordinary,'owned_processes':owned,
            'driver_original_terminal':outcome,
            'master_SIGCHLD_for_driver':[r for r in master_signals if r['child']==driver],
            'driver_original_exec':execs.get(driver,[]),
            'all_planned_records_complete':True,'node_count':plan['node_count'],
            'journal_encoded':summary['journal']['encoded'],
            'journal_decoded_complete_bytes':summary['journal']['decoded_complete_chunks_bytes'],
            'ordinary_child_elapsed_sum_not_wall_ns':elapsed_sum,
            'first_unclamped_request_relative_ns':min((a for a,b in unclamped),default=profile['cold_start_ns'])-profile['cold_start_ns'] if unclamped else None,
            'latest_unclamped_process_completion_relative_ns':max((b for a,b in unclamped),default=profile['cold_start_ns'])-profile['cold_start_ns'] if unclamped else None,
            'driver_wall_span_unknown_no_original_timestamps':True,
            'archive_wall_span_unknown_no_original_master_receipt':True}
        rows.append(row)
    assert len(rows)==28 and sum(r['node_count'] for r in rows)==276094
    driverpids={r['driver_pid'] for r in rows}
    exactdrivers={pid for pid,records in execs.items() if any('execveat(3, "", ["hia-cold-master"]' in r['text'] for r in records)}
    assert exactdrivers==driverpids
    archivepids={pid for pid,records in execs.items() if any('execveat(4, "", ["hia-cold-master"]' in r['text'] for r in records)}
    assert len(archivepids)==25 and children[2319476] <= driverpids|archivepids
    result['A1']={'profile':profilepin,'trace':pin(trace),'phases':rows,
        'actual_28_driver_terminal_records_bound_to_original_process_receipts':True,
        'driver_exit0_count':sum(r['driver_original_terminal']['status']=='exited' for r in rows),
        'driver_killed_count':sum(r['driver_original_terminal']['status']=='killed' for r in rows),
        'archives':[{'pid':pid,'terminal':actual_terminal(pid),'master_SIGCHLD':[r for r in master_signals if r['child']==pid],
          'exec':execs.get(pid,[]),'phase_binding_not_claimed':True} for pid in sorted(archivepids)]}
    result['A1']['archive_exit0_count']=sum(actual_terminal(pid)['status']=='exited' for pid in archivepids)
    result['A1']['archive_killed_count']=sum(actual_terminal(pid)['status']=='killed' for pid in archivepids)
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    save('comparison.json',raw)
    small={'result':pin(raw),'manifest_byte_equality':True,
      'F26_master_ns':result['F26']['master_span_ns'],'F29_master_ns':result['F29']['master_span_ns'],
      'A1_drivers_exit0_killed':[result['A1']['driver_exit0_count'],result['A1']['driver_killed_count']],
      'A1_archives_exit0_killed':[result['A1']['archive_exit0_count'],result['A1']['archive_killed_count']],
      'F29_changed_tools':result['F29_vs_F26_tools_changed'],
      'phases':[{k:r[k] for k in ('id','driver_span_ns','after_driver_to_archive_done_ns','archive_bytes','archive_done_relative_ns')}
        for r in result['F26']['phases'][:28]]}
    print(json.dumps(small,sort_keys=True))

if __name__=='__main__':main()
