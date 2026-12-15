"""Correlate original aa912 data. No product import or subprocess execution."""
import collections, gzip, hashlib, json, re, struct, zipfile
from pathlib import Path
R=Path('/tmp/runtime-aa912-full34-38b4-r24/reports')
O=Path('/tmp/runtime-aa912-full34-38b4-r24/COST-READBACK.json')
def pin(b):
    return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def check(b,p):
    q=pin(b);assert q=={k:p[k] for k in q},(q,p);return q
def u(b,n):return struct.unpack_from('<Q',b,n)[0]
top_raw=(R/'RESULT.json').read_bytes();top=json.loads(top_raw)
assert top['before']==top['after'] and not top['errors'] and not top['after_errors']
assert top['original_run_id']==49483320956 and len(top['phases'])==34
raw={};pins={x['path']:x for x in top['raw_copies']}
with zipfile.ZipFile(R.parent/'original.zip') as z:
    for n in ['chain/full-cold.exec.trace','chain/cold/process-owner.receipt','chain/full-cold.resources.jsonl']:
        m='original/'+n+'.gz';b=z.read(m);check(b,pins[m]['gzip']);raw[n]=gzip.decompress(b);check(raw[n],pins[m]['original'])
owner=raw['chain/cold/process-owner.receipt'];start=u(owner,32);deadline=u(owner,40)
assert owner[:8]==b'HIACOR01' and u(owner,8)==2 and u(owner,72)==124
assert (start,deadline)==(92868178694,272868178694)
ex={};cpu={};cpulines={};reporters={};duplicates=collections.Counter()
for i,line in enumerate(raw['chain/full-cold.exec.trace'].decode().splitlines(),1):
    m=re.match(r'^(\d+)\s+(.*)$',line);assert m,(i,line)
    pid=int(m[1]);s=m[2]
    if re.match(r'execve(?:at)?\(',s):
        a=re.search(r'\["([^"]*)"',s);f=re.match(r'execveat\((\d+),',s);assert pid not in ex
        ex[pid]=dict(pid=pid,argv0=a[1] if a else None,exec_fd=int(f[1]) if f else None,line=i,raw=line)
    m=re.search(r'SIGCHLD .*si_pid=(\d+).*si_status=([^,}]+), si_utime=(\d+)(?: /\*.*?\*/)?, si_stime=(\d+)',s)
    if m:
        ch=int(m[1]);v=[int(m[3]),int(m[4])];assert ch not in cpu or cpu[ch]==v
        cpu[ch]=v;cpulines.setdefault(ch,[]).append(dict(line=i,raw=line));reporters.setdefault(ch,set()).add(pid);duplicates[ch]+=1
groups={}
for pid,e in ex.items():
    role={3:'phase_driver',4:'archive',7:'scheduler'}[e['exec_fd']] if e['argv0']=='hia-cold-master' else e['argv0'];e['role']=role
    g=groups.setdefault(role,dict(exec_count=0,cpu_rows=0,user_ticks=0,system_ticks=0,missing=[]));g['exec_count']+=1
    if pid in cpu:g['cpu_rows']+=1;g['user_ticks']+=cpu[pid][0];g['system_ticks']+=cpu[pid][1]
    else:g['missing'].append(pid)
rows=[];source_pins=[];leaf=set()
for ph in top['phases']:
    name=ph['phase'];sb=(R/name/'RESULT.json').read_bytes();sp=check(sb,ph['summary']);d=json.loads(sb);assert not d['errors']
    ob=(R/name/'OP5.json').read_bytes();op=check(ob,d['op5_report']);ops=json.loads(ob);assert len(ops)==ph['op5_count']==d['op5_count']
    pids=set();exact=[];gaps=[];mode1=[];elapsed=0
    for x in ops:
        req=bytes.fromhex(x['request_prefix_hex']);receipt=bytes.fromhex(x['receipt_hex']);check(receipt,x['receipt']);pids.add(u(req,8))
        if x['mode']==0:
            assert req[:8]==b'HIASUB01' and receipt[:8]==b'HIASBR01';assert u(receipt,112)==x['elapsed_ns'];elapsed+=x['elapsed_ns'];pid=u(receipt,32);assert pid==x['pid']
            assert u(req,16)==x['request_deadline_ns']
            if x['request_deadline_ns']<deadline:
                t=x['request_deadline_ns']-x['seconds']*10**9;assert t==x['driver_request_clock_ns_if_shared_owner_deadline'];exact.append(t)
            else:assert x['request_deadline_ns']==deadline and 'driver_request_clock_ns_if_shared_owner_deadline' not in x
        else:
            assert x['mode']==1 and req[:8]==b'HIACOW01' and receipt[:8]==b'HIACOR01';pid=u(receipt,64)
            assert u(req,16)==u(receipt,32)==x['request_start_ns']
            mode1.append(dict(node=x['index'],owner_pid=u(receipt,16),leader_pid=pid,start_ns=u(receipt,32),stop_ns=u(receipt,152),pre_publish_ns=u(receipt,184),pre_publish_is_not_terminal=True))
        assert pid not in leaf;leaf.add(pid)
    assert elapsed==d['mode0_elapsed_ns_sum']==ph['mode0_elapsed_ns_sum'] and len(pids)==1
    pid=pids.pop();assert ex[pid]['role']=='phase_driver'
    for a,b in zip(ops,ops[1:]):
        ta=a.get('driver_request_clock_ns_if_shared_owner_deadline');tb=b.get('driver_request_clock_ns_if_shared_owner_deadline')
        if ta is not None and tb is not None and a['mode']==0:
            n=tb-ta-a['elapsed_ns'];assert n>=0;gaps.append(dict(a=a['index'],b=b['index'],gap_ns=n,previous_result_bytes=a['result_bytes']))
    rows.append(dict(phase=name,pid=pid,cpu_ticks=cpu[pid],exec=ex[pid],sigchld=cpulines[pid],nodes=d['logical']['complete_nodes'],expected_nodes=d['logical']['expected_nodes'],operation_counts=d['logical']['operation_counts'],physical=d['physical'],archive_bytes_exist=d['archive'] is not None,op5=len(ops),mode0_elapsed_ns=elapsed,mode1=mode1,exact_request_count=len(exact),first_request_after_owner_ns=exact[0]-start if exact else None,last_request_after_owner_ns=exact[-1]-start if exact else None,observed_gap_count=len(gaps),observed_gap_ns=sum(x['gap_ns'] for x in gaps),largest_gaps=sorted(gaps,key=lambda x:x['gap_ns'],reverse=True)[:4]))
    source_pins.append(dict(phase=name,result=sp,op5=op))
assert len({x['pid'] for x in rows})==34
actual_leaf={p for p,e in ex.items() if e['role']=='child'};assert leaf<=actual_leaf and actual_leaf-leaf=={41002,41006}
resources=[json.loads(x) for x in raw['chain/full-cold.resources.jsonl'].splitlines()];within=[x for x in resources if start<=x['monotonic_ns']<=deadline]
result=dict(schema='aa912-original-cost-attribution.v1',status='READONLY_DATA_CORRELATION_COMPLETE_ORIGINAL_GATE_FAILED',source=top['source_head'],original_run=49483320956,original_job=152331927728,original_artifact=16853137678,reader_run=49492031551,reader_result=pin(top_raw),raw_pins={k:pin(v) for k,v in raw.items()},owner=dict(start_ns=start,deadline_ns=deadline,stop_ns=u(owner,152),status=2,exit_code=124,workers=2,wall_seconds=180,cleanup_seconds=3),product_execution=False,product_edits=False,role_source=dict(path='tools/generate_hia_cold_master.py',git_blob='66a9d1d9eaaaf99e92ed1ccef3fddde907a9125d',binding='actual fd3 driver; fd4 archive; fd7 scheduler'),exec_roles=groups,cpu_tick_units='Raw kernel SIGCHLD ticks retained. 100 USER_HZ conversion is illustrative, consistent with strace annotations, not a separately observed runner CLK_TCK measurement.',duplicate_cpu_reports={str(k):v for k,v in duplicates.items() if v>1},unrecorded_child_execs=[dict(pid=p,exec=ex[p],cpu_ticks=cpu.get(p),sigchld=cpulines.get(p),image_node_binding_not_recorded=True) for p in sorted(actual_leaf-leaf)],counts=dict(nodes=sum(x['nodes'] for x in rows),op5=sum(x['op5'] for x in rows),mode0_elapsed_ns=sum(x['mode0_elapsed_ns'] for x in rows),observed_between_request_gap_ns=sum(x['observed_gap_ns'] for x in rows),observed_gap_count=sum(x['observed_gap_count'] for x in rows)),limitations=['CPU sums and overlapping worker intervals are not phase wall times.','Only adjacent unclamped mode0 requests provide exact intervals.','Gap includes scheduling, launch, journal/hash/copy and intervening nodes; not isolated pack cost.','30/31 archives have CPU observations; pid40976 is missing.','CLI node100 has no completion record or actual image binding; extra execs do not supply it.','Zero CPU ticks is not proof of no CPU cost. No performance gain or qualification claimed.'],resources=dict(sample_count=len(resources),within_owner_window_count=len(within),not_exclusive_cold_counters=True,first_within=within[0],last_within=within[-1]),phases=rows,phase_input_pins=source_pins)
O.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(dict(result=str(O),pin=pin(O.read_bytes()),counts=result['counts'],exec_roles=groups),sort_keys=True))
