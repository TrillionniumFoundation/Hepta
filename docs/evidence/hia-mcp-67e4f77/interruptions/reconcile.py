"""Reconcile each interrupted mutation against the controller or the original Linux store."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sqlite3
import sys

TOOLS = [('hia_adopt',23),('hia_rollback',26)]
CHECKER = 'b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216'


def require(ok,why):
    if not ok:
        raise ValueError(why)


def read(p):
    return json.loads(p.read_bytes())


def wire(o):
    return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def sha(b):
    return sha256(b).hexdigest()


def pin(p):
    return sha(p.read_bytes())


def lines(p):
    return [json.loads(row) for row in p.read_bytes().splitlines()]


def commitment(tool,args,reply,job,report):
    return dict(tool=tool,job_sha256=sha(job.encode()),report_sha256=sha(report),
        request_sha256=json.loads(report)['request_sha256'],
        owner_key=sha(wire(dict(tool=tool,key=args['request_key']))),
        arguments_sha256=sha(wire(dict(tool=tool,arguments=args))),response_sha256=sha(wire(reply)),
        previous=reply['result']['previous'],current=reply['result']['current'])


def controller(home,runtime):
    checker = runtime/'tests/hia_native_helper_mcp_integration.py'
    require(pin(checker)==CHECKER,'official conflict validator')
    validate = runpy.run_path(str(checker))['validate_owner_conflict']
    summary = read(home/'controller-summary.json')
    ledger = home/'controller.jsonl'
    journal = home/'recovery.jsonl'
    require(pin(ledger)==summary['journal_sha256'],'controller receipt')
    ordered = [x for x in lines(ledger) if x['phase']=='response']
    require(len(ordered)==29 and ordered[22]['response']==ordered[23]['response'],'duplicate adoption')
    entries = lines(journal)
    stamps = [r['at'] for r in entries]
    require(stamps==sorted(set(stamps)),'monotonic record order')
    retained = {p.name:pin(p) for p in (home/'controller/jobs').glob('*.json')}
    require(len(retained)==28,'final inventory')
    root = home/'prepared' if summary['environment']=='private-local-ssh-v1' else home
    require(pin(root/'runtime-config.json')==summary['config_sha256'],'prepared configuration')
    profile = read(root/'runtime-config.json')['hia_worker']
    require(sha(wire(profile))==summary['profile_sha256'],'same profile')
    reports = []
    last = None
    generations = set()
    for tool,index in TOOLS:
        obs = ordered[index-1]
        require(obs['tool']==tool and obs['sequence']==index,'matching mutation')
        args,reply = obs['arguments'],obs['response']
        params = dict(name=tool,arguments=args)
        sig = sha(wire(dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                           profile_sha256=summary['profile_sha256'],catalog_sha256=profile['catalog_sha256'])))
        def take(event):
            row = entries.pop(0)
            require(row['event']==event and row.get('tool',tool)==tool,'missing '+event)
            return row
        start,initial,intent,lost = [take(k) for k in ('begin','accepted','observe-intent','observation-lost')]
        first,status,conflict = [take(k) for k in ('restart','status','conflict')]
        raw = initial['record']
        first_request = raw['request']
        accepted = raw['response']['result']['structuredContent']
        op = accepted['operation']
        job = op['job_id']
        owner = read(home/'controller/jobs'/(job+'.json'))
        bound = sha(wire(dict(tool=tool,key=args['request_key'])))
        require(first_request['params']==params and first_request['method']=='tools/call'
                and raw['response']['id']==first_request['id'] and raw['response']['result']['isError'] is False
                and intent['request']==dict(first_request,id=first_request['id']+1)
                and start['args']==args and accepted['status']=='accepted'
                and accepted['request_id']=='hia_'+sig and sig==op['request_sha256']==start['request_sha256']
                and op['report_artifact'] is None and op['host']==owner['host']==profile['host']
                and job==owner['id'] and owner['idempotency_key']=='hia-agent-'+bound,'admitted original')
        stable = initial['inventory']
        before = start['before']
        require(len(before)==(22 if index==23 else 24)
                and stable==dict(before,**{job+'.json':retained[job+'.json']})
                and all(retained.get(k)==v for k,v in stable.items()),'one durable owner')
        require(lost['exit']==-9 and lost['direct_ssh'] is True and lost['reply_received'] is False
                and start['pid']==intent['pid']==lost['pid']!=lost['child']
                and first['where']=='ssh' and status['first']['job_id']==job,'original observer was disconnected')
        changed = deepcopy(args)
        changed['expected_current']['epoch']=str(int(args['expected_current']['epoch'])+1)
        err = validate(conflict['record'],tool,changed)
        pending = []
        while entries and entries[0]['event']=='pending':
            r = take('pending')['record']
            observed = r['response']['result']['structuredContent']
            require(r['request']['params']==params and r['request']['id']==r['response']['id']
                    and observed['operation']==op and observed['request_id']==accepted['request_id']
                    and observed['status'] in ('accepted','unknown'),'original in-flight handle')
            if observed['status']=='unknown':
                require(observed['error']['retry_action']=='observe_original','unknown operation')
            pending.append(observed['status'])
        withheld,second,final = [take(k) for k in ('undelivered','restart','recovered')]
        require(first['pid']==withheld['pid'] and second['where']=='delivery'
                and second['pid']==final['pid'] and final['inventory']==stable
                and withheld['answer_sha256']==sha(wire(reply)) and final['response']==reply
                and (last is None or last==start['pid']),'lost application delivery and second restart')
        generations.update([start['pid'],first['pid'],second['pid']])
        last = second['pid']
        original = (home/'retained'/(sig+'.json')).read_bytes()
        receipt = json.loads(original)
        require(sha(original)==final['report_sha256']==summary['sequence'][index-1]['report_sha256']
                and receipt['request_sha256']==sig and receipt['response']==reply
                and receipt['tool']==tool and receipt['complete'] is True,'controller retained result')
        reports.append(dict(commitment(tool,args,reply,job,original),first_state=status['first']['state'],
            pending_counts={k:pending.count(k) for k in ('accepted','unknown')},
            conflict_code=err['data']['code'],conflict_error=err['code'],
            conflict_sha256=sha(wire(conflict['record'])),accepted_sha256=sha(wire(raw)),
            undelivered_sha256=withheld['answer_sha256'],owner_file_sha256=stable[job+'.json'],
            direct_ssh=lost['direct_ssh'],disconnect_exit=lost['exit'],restarts=2,owners_before=len(before),
            owners_after=len(stable),same_inventory=True))
    require(not entries and len(generations)==5,'all interruptions')
    return dict(schema='hepta.audit.interrupted-controller.v1',production=False,
                controller_sha256=pin(home/'controller-summary.json'),runtime_validator_sha256=pin(checker),
                recovery_sha256=pin(journal),initial_and_restarted_controllers=len(generations),
                journal_sha256=pin(ledger),reports=reports)


def worker(home):
    d = home/'trial'
    worker_file = home.parent/(home.name+'_worker.json')
    report = read(worker_file)
    managed = d/'managed'
    q = read(d/'qualification.json')
    db = home/'state/state.sqlite3'
    before = pin(db)
    require(list(db.parent.glob('state.sqlite3*'))==[db]
            and pin(d/'qualification.json')==report['qualification_sha256'],'quiescent store')
    rows = [r for r in lines(d/'tool-transcript.jsonl') if r['phase']=='response']
    folders = list((home/'owner/jobs').iterdir())
    require(len(folders)==28 and len(rows)==29 and rows[22]['response']==rows[23]['response'],'original inventory')
    records = []
    cx = sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
    cx.row_factory = sqlite3.Row
    try:
        require(tuple(cx.execute('pragma quick_check').fetchone())==('ok',),'database integrity')
        [slot] = cx.execute('SELECT * FROM slots').fetchall()
        require(slot['generation']=='0' and slot['epoch']=='2' and
                cx.execute('SELECT COUNT(*) FROM leases WHERE active!=0').fetchone()[0]==0,'final slot')
        versions = {r['generation']:json.loads(r['artifact']) for r in cx.execute('SELECT * FROM versions')}
        require(versions=={'0':q['baseline_build']['native_artifact'],'1':q['candidate_build']['native_artifact']},
                'retained versions')
        for tool,index in TOOLS:
            row = rows[index-1]
            args,reply = row['arguments'],row['response']
            [request] = cx.execute('SELECT * FROM requests WHERE tool=?',(tool,)).fetchall()
            [cost] = cx.execute('SELECT * FROM costs WHERE tool=?',(tool,)).fetchall()
            [f] = [p for p in folders if read(p/'stdin.bin')['tool']==tool]
            raw = (f/'stdout.log').read_bytes()
            receipt = json.loads(raw)
            terminal = read(f/'exit.json')
            require(row['tool']==tool and read(f/'stdin.bin')['arguments']==args
                    and terminal['exit_code']==0 and terminal['job_id']==f.name
                    and terminal['output_complete'] is terminal['output_durable'] is True
                    and not terminal['timed_out'] and not terminal['cancelled']
                    and receipt['response']==reply and receipt['complete'] is True
                    and sha(raw)==report['sequence'][index-1]['report_sha256'],'original Linux report')
            item = commitment(tool,args,reply,f.name,raw)
            require(request['key']==item['owner_key'] and request['digest']==item['arguments_sha256']
                    and request['state']==cost['status']==reply['status']=='completed'
                    and json.loads(request['response'])==reply and cost['request_id']==reply['request_id']
                    and slot['name']==reply['result']['target_slot']==args['target_slot']
                    and reply['result']['active_artifact']==versions[item['current']['generation']],
                    'exactly one original request, cost entry and resulting version')
            label = 'adoption' if index==23 else 'rollback'
            ref = reply['result'][label+'_receipt']
            artifact = home/'state/artifacts'/ref['sha256']
            issued = cx.execute('SELECT * FROM artifacts WHERE id=?',(ref['id'],)).fetchone()
            data = read(artifact)
            require(issued['kind']==label+'-receipt' and issued['uri']==ref['uri']
                    and issued['sha256']==pin(artifact)==ref['sha256']
                    and data['schema']=='hepta.hia.agent.'+label+'.v1'
                    and all(data[k]==reply['result'][k] for k in ('previous','current','target_slot','active_artifact'))
                    and data['future_calls_only'] is True,'sealed mutation receipt')
            if label=='rollback':
                require(data['past_effects_reversed'] is False and
                        read(managed/'invoke.json')['result']['generation']=='1'
                        and q['snapshots']['restored']['in_flight_leases']==2,'retained generation after rollback')
            records.append(dict(item,request_rows=1,cost_rows=1,terminal_jobs=1,receipt_sha256=pin(artifact),
                                raw_exit_sha256=pin(f/'exit.json'),cancelled=False,timed_out=False))
    finally:
        cx.close()
    require(pin(db)==before,'read-only audit')
    return dict(schema='hepta.audit.interrupted-worker.v1',production=False,worker_sha256=pin(worker_file),
                database_sha256=before,retained_versions=2,remaining_leases=0,reports=records)


if __name__=='__main__':
    role = sys.argv[1]
    p = Path(sys.argv[2]).resolve()
    if role=='controller':
        result = controller(p,Path(sys.argv[3]).resolve())
    elif role=='worker':
        result = worker(p)
    else:
        raise SystemExit('controller or worker')
    print(json.dumps(result,sort_keys=True,indent=2))
