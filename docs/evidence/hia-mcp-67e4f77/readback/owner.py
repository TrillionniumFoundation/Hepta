"""Verify the closed Linux transaction. Emit only a private read plan and public commitments."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sqlite3
import sys
import os


def require(ok,why):
    if not ok:
        raise ValueError(why)


def read(p):
    return json.loads(p.read_bytes())


def wire(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def sha(raw):
    return sha256(raw).hexdigest()


def save(p,o):
    with p.open('xb') as f:
        f.write(wire(o)+b'\n')


def snapshot(d):
    state = d/'cross/state'
    db = state/'state.sqlite3'
    require(list(state.glob('state.sqlite3*'))==[db],'quiescent service')
    before = sha(db.read_bytes())
    cx = sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
    cx.row_factory = sqlite3.Row
    try:
        require(tuple(cx.execute('pragma quick_check').fetchone())==('ok',),'store check')
        def rows(table):
            return [dict(r) for r in cx.execute('SELECT * FROM '+table+' ORDER BY rowid')]
        tables = {name:rows(name) for name in ('slots','versions','leases','artifacts','execution_budgets',
                    'hia_owned_lease_owners_v1','hia_owned_leases_v1','hia_owned_lease_calls_v1')}
        [owner] = tables['hia_owned_lease_owners_v1']
        [lease] = tables['hia_owned_leases_v1']
        [call] = tables['hia_owned_lease_calls_v1']
        binding = json.loads(owner['binding'])
        held = json.loads(lease['lease'])
        request = json.loads(call['request'])
        result = json.loads(call['result'])
        worker = read(d/'cross_worker.json')
        q = read(d/'cross/trial/qualification.json')
        evidence = read(d/'cross_managed.json')
        require(binding['schema']=='hepta.hia.owned-slot-leases.v1' and
                owner['owner']==lease['owner']==call['owner']=='f0-session' and
                (owner['state'],lease['state'],call['state'])==('closed','released','complete') and
                lease['request_id']==call['acquire_request_id']=='hold' and call['request_id']=='call1'
                and lease['lease_id']==held['id'] and request==dict(acquire_request_id='hold',lease=held,
                    arguments=binding['session']['arguments'],function='f0')
                and held['generation']==result['generation']=='1' and result['values']==[361]
                and result['artifact']==held['artifact']==binding['session']['artifact']==q['candidate_build']['native_artifact']
                and binding['session']['slot']==held['slot']==q['adoption']['target_slot']
                and binding['session']['evaluation']==q['evaluation']['evaluation_receipt']
                and binding['session']['config_sha256']==worker['config_sha256']==evidence['config_sha256']
                and binding['implementation']==q['installation']==worker['installation']
                and result['termination_confirmed'] is True and result['status']=='returned'
                and sha(wire(binding['session']))==evidence['binding_sha256']
                and sha(wire(result))==evidence['result_sha256']
                and sha((d/'cross_worker.json').read_bytes())==evidence['worker_report_sha256']
                and worker['qualification_sha256']==sha((d/'cross/trial/qualification.json').read_bytes()),
                'exact managed call and binding')
        ordinary = q['consumer_invocation']
        by_id = {item['id']:item for item in tables['artifacts']}
        for index,item in enumerate(result['buffers']):
            ref = item['artifact']
            row = by_id[ref['id']]
            require(row['kind']=='invocation-buffer' and item['argument']==index
                    and ref['sha256']==item['sha256']==ordinary['buffers'][index]['sha256']
                    and ref['id']!=ordinary['buffers'][index]['artifact']['id']
                    and json.loads(row['metadata'])==dict(argument=index,artifact=held['artifact'],function='f0',
                        generation='1',lease=held['id'],termination_confirmed=True),
                    'managed invocation buffer lineage')
        selected = {'core':q['verification']['verification_receipt'],'encoding':q['encoding']['verification_receipt'],
                    'lowering':q['independent_machine_refinement']['verification_receipt'],
                    'build':q['candidate_build']['build_receipt'],'evaluation':q['evaluation']['evaluation_receipt'],
                    'adoption':q['adoption']['adoption_receipt'],'rollback':q['rollback']['rollback_receipt'],
                    'compiler':result['artifact'],**{label:item['artifact'] for label,item in
                                 zip(('input','output','scratch'),result['buffers'])}}
        sizes = {}
        for label,ref in selected.items():
            row = by_id[ref['id']]
            data = (state/'artifacts'/row['sha256']).read_bytes()
            require(ref=={key:row[key] for key in ('id','sha256','uri')} and sha(data)==ref['sha256'],
                    'retained bytes '+label)
            sizes[label]=len(data)
        plan = dict(schema='hepta.audit.private-managed-read-plan.v1',config_sha256=worker['config_sha256'],
                    profile_sha256=worker['profile_sha256'],qualification_sha256=worker['qualification_sha256'],
                    binding_sha256=evidence['binding_sha256'],transaction_sha256=sha(wire(tables)),
                    result_sha256=evidence['result_sha256'],refs=selected,sizes=sizes,slot=held['slot'],
                    installation=q['installation'],native_transition=binding['native_transition'])
    finally:
        cx.close()
    require(before==sha(db.read_bytes()),'offline read changed state')
    return plan,before


def jobs(d):
    source = d/'ordinary_audit.py'
    require(sha(source.read_bytes())=='a5b92d226a3a984d58f6bc06ece8c173c0df047ef6115288028506d7a00d1554','checker')
    check = runpy.run_path(str(source))['check_record']
    receipts = {}
    w = read(d/'cross_worker.json')
    for folder in (d/'cross/owner/jobs').iterdir():
        info,parts,_,status = check(folder)
        receipt = read(folder/'stdout.log')
        require(receipt['profile_sha256']==w['profile_sha256'] and
                all(receipt[k]==v for k,v in w['installation'].items()),'selected report')
        key = receipt['request_sha256']
        require(key not in receipts,'duplicate original job')
        receipts[key] = dict(raw=parts,status=status,tool=receipt['tool'],job_id=info['job_id'])
    return receipts


def start(d):
    plan,db = snapshot(d)
    require(db==read(d/'cross_managed.json')['database_sha256'],'pre-read database')
    original = jobs(d)
    require(len(original)==28 and sorted(x['raw'][2] for x in original.values())
            ==sorted(set(x['report_sha256'] for x in read(d/'cross_worker.json')['sequence'])),'lifecycle inventory')
    save(d/'initial.json',original)
    save(d/'read-plan.json',plan)
    print(sha((d/'read-plan.json').read_bytes()))


def finish(d):
    plan,db = snapshot(d)
    require(plan==read(d/'read-plan.json'),'managed state, budgets, leases, artifacts and slot stable')
    original = read(d/'initial.json')
    after = jobs(d)
    require(all(after[k]==v for k,v in original.items()),'original jobs unchanged')
    extra = {k:v for k,v in after.items() if k not in original}
    records = {}
    for key,row in extra.items():
        root = d/'cross/owner/jobs'/row['job_id']
        args = read(root/'stdin.bin')['arguments']
        reply = read(root/'stdout.log')['response']
        records[key] = dict(report_sha256=row['raw'][2],job_sha256=sha(row['job_id'].encode()),
                            arguments_sha256=sha(wire(args)),response_sha256=sha(wire(reply)),
                            tool=row['tool'],status=row['status'])
    summary = dict(schema='hepta.audit.managed-reader-worker.v1',plan_sha256=sha((d/'read-plan.json').read_bytes()),
                   transaction_sha256=plan['transaction_sha256'],result_sha256=plan['result_sha256'],
                   binding_sha256=plan['binding_sha256'],profile_sha256=plan['profile_sha256'],
                   database_before=read(d/'cross_managed.json')['database_sha256'],database_after=db,
                   original_jobs=len(original),original_unchanged=True,new_jobs=len(extra),records=records,
                   original_reports=sorted(v['raw'][2] for v in original.values()),
                   retained_sha256={k:v['sha256'] for k,v in plan['refs'].items()},sizes=plan['sizes'],
                   raw_terminal_set_sha256=sha(wire(extra)),production=False)
    save(d/'reader-worker.json',summary)
    print(len(extra),sha((d/'reader-worker.json').read_bytes()))


if __name__=='__main__':
    os.umask(0o077)
    if sys.argv[1]=='begin':
        start(Path(sys.argv[2]).resolve())
    elif sys.argv[1]=='finish':
        finish(Path(sys.argv[2]).resolve())
    else:
        raise SystemExit('begin or finish')
