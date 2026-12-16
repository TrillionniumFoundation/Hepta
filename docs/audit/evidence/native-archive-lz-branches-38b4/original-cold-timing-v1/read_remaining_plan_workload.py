"""Count every actual frozen cold plan as data; do not run any plan or target."""
from pathlib import Path
import base64,collections,hashlib,json,struct,time,zipfile
R=Path(__file__).resolve().parent;A=R.parent;ROOT=A.parent
def pin(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def scan(raw):
    assert raw[:8]==b'HIAQPL01';magic,count,a,b=struct.unpack_from('<4Q',raw);assert a==b==0
    at=32;ops=collections.Counter();budgets=collections.Counter();modes=collections.Counter();images=collections.Counter();handles={};op2=op5=0;first=None
    for i in range(count):
        op,target,argc,n=struct.unpack_from('<4Q',raw,at);assert 1<=op<=17 and argc<=128 and n<=1048576
        end=at+32+argc*8+n;assert end<=len(raw);args=struct.unpack_from('<'+'Q'*argc,raw,at+32);payload=raw[at+32+argc*8:end];ops[op]+=1
        if op==1:handles[target]='import:'+payload.decode('ascii')
        elif op==11:
            for arg in args:handles.pop(arg,None)
        elif target:handles[target]='derived-op'+str(op)
        if op==2:op2+=n
        if op==5:
            assert len(args)>=5 and args[2] in (15,20,180) and args[4] in (0,1)
            op5+=1;budgets[args[2]]+=1;modes[args[4]]+=1;images[handles.get(args[0],'derived-or-unknown')]+=1
            if first is None:first=dict(node=i,seconds=args[2],mode=args[4],arguments=list(args))
        at=end
    assert at==len(raw)
    return dict(nodes=count,opcode_counts={str(k):v for k,v in sorted(ops.items())},op5=op5,
        declared_op5_seconds_counts={str(k):v for k,v in sorted(budgets.items())},owned_modes={str(k):v for k,v in sorted(modes.items())},
        op5_image_origins=dict(images),inline_op2_payload_bytes=op2,first_op5=first)
def main():
    started=time.monotonic();manifest_raw=(ROOT/'readback/MANIFEST.json').read_bytes();assert pin(manifest_raw)['git_blob']=='e3dacee79405a11a14ac7580feb82e9b21aef29c'
    manifest=json.loads(manifest_raw);m={r['path']:r for r in manifest['members']}
    plans_raw=(A/'ACTUAL_PHASE_PLANS.json').read_bytes();assert pin(plans_raw)['git_blob']=='bb783bba344be7add9b5a90de52af6ee2fc9dac0';plans=json.loads(plans_raw)
    costs_raw=(A/'PROCESS_COSTS.json').read_bytes();costs=json.loads(costs_raw);cost={r['phase']:r for r in costs['phase_rows']}
    prefixes_raw=(A/'PHASE_PREFIX_MAP.json').read_bytes();assert pin(prefixes_raw)['git_blob']=='c9cfd8a0c0e1f0b98bc49ff83ffde5ad8a64262f';prefixes=json.loads(prefixes_raw);prefix={r['phase']:r for r in prefixes['rows']}
    owner=json.loads((R/'TAIL_TIMING_READBACK.json').read_bytes())['owner']
    rows=[]
    with zipfile.ZipFile(ROOT/'original.zip') as z:
        for item in plans['rows']:
            raw=z.read(item['path']);assert pin(raw)==item['pin']=={k:m[item['path']][k] for k in ('bytes','sha256','git_blob')}
            row=dict(phase=item['label'],plan_member=item['path'],plan=pin(raw),**scan(raw))
            assert row['nodes']==item['nodes']
            journal='chain/cold/qualification/'+item['label']+'/evidence.hiaqj';archive='chain/cold/qualification/'+item['label']+'.hiaqar'
            row['actual_journal_present']=journal in m;row['actual_archive_present']=archive in m
            row['execution_state']='archive_present' if archive in m else 'recording_finished_but_phase_unqualified' if journal in m else 'not_started'
            if journal in m:
                c=cost[item['label']];assert c['targets']['observed_processes']==c['subprocess_owners']['observed_processes']==row['op5']
                row['actual_process_costs']=c;row['actual_journal_pin']={k:m[journal][k] for k in ('bytes','sha256','git_blob')}
                p=prefix[item['label']];qraw=base64.b64decode(p['request_base64']);assert pin(qraw)==p['request'] and qraw[:8]==b'HIASUB01'
                q=struct.unpack_from('<16Q',qraw);limit=row['first_op5']['seconds']*1000000000
                assert q[1]==c['driver_pid'] and q[2]<=owner['deadline_ns']
                row['first_request_clock_exact_ns']=q[2]-limit if q[2]<owner['deadline_ns'] else None
                row['first_request_clock_is_exact']=q[2]<owner['deadline_ns']
            if archive in m:row['actual_archive_pin']={k:m[archive][k] for k in ('bytes','sha256','git_blob')}
            rows.append(row)
    assert len(rows)==60 and sum(r['nodes'] for r in rows)==479890
    assert sum(r['actual_journal_present'] for r in rows)==24 and sum(r['actual_archive_present'] for r in rows)==22
    assert {r['phase'] for r in rows if r['actual_journal_present']}==set(cost)==set(prefix)
    groups={}
    for label,subset in [('all',rows),('archive_present',[r for r in rows if r['actual_archive_present']]),('started',[r for r in rows if r['actual_journal_present']]),('unqualified_signed',[r for r in rows if r['actual_journal_present'] and not r['actual_archive_present']]),('not_started',[r for r in rows if not r['actual_journal_present']])]:
        counts=collections.Counter();budgets=collections.Counter()
        for r in subset:
            counts.update(r['opcode_counts']);budgets.update(r['declared_op5_seconds_counts'])
        groups[label]=dict(phases=len(subset),nodes=sum(r['nodes'] for r in subset),op5=sum(r['op5'] for r in subset),opcode_counts=dict(counts),declared_op5_seconds_counts=dict(budgets),plan_bytes=sum(r['plan']['bytes'] for r in subset),inline_op2_payload_bytes=sum(r['inline_op2_payload_bytes'] for r in subset))
    assert groups['started']['op5']==9947 and groups['not_started']['phases']==36
    result=dict(schema='hepta.failed-cold-complete-plan-workload.v1',source_head=plans['source_head'],run_id=49752910836,actual_native_executions=0,new_fault_runs=0,
        all60_original_plans_full_pin_and_parse=True,original_limits_unchanged=True,whole_cold_qualified=False,
        groups=groups,phases=rows,original_inputs=dict(manifest=pin(manifest_raw),actual_plans=pin(plans_raw),process_costs=pin(costs_raw),prefixes=pin(prefixes_raw)),
        observed_completed_gate=False,
        simple_proportional_planning_scenarios=dict(
            basis='Hypothetical constant mean elapsed cost per planned operation across different phases; not a measurement, lower bound, performance promise or qualification.',
            reference_owner_seconds=180,started_node_fraction=groups['started']['nodes']/groups['all']['nodes'],started_op5_fraction=groups['started']['op5']/groups['all']['op5'],
            same_mean_cost_per_node_full_seconds=180*groups['all']['nodes']/groups['started']['nodes'],
            same_mean_cost_per_op5_full_seconds=180*groups['all']['op5']/groups['started']['op5']),
        limitations=['Archive presence and trace terminal states do not replace full final cold admission.','The two last signed journals are complete but their drivers were killed before phase qualification.','New phase composition and dependency scheduling can change cost; node and op5 counts alone do not determine a wall-time lower bound.','Declared per-call limits are maximum windows, not expected durations.','A local finalization improvement still leaves all 36 unstarted plans and their full original work.'],seconds=time.monotonic()-started)
    raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
    with (R/'REMAINING_PLAN_WORKLOAD.json').open('xb') as f:f.write(raw)
    print(json.dumps(dict(report=pin(raw),groups=groups,scenarios=result['simple_proportional_planning_scenarios'],seconds=result['seconds'])))
if __name__=='__main__':main()
