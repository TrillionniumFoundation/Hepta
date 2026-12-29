"""Separate stop acknowledgement from confirmed termination in the original macOS records."""
import json
from hashlib import sha256
from pathlib import Path
import runpy
import sys


def require(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return sha256(raw).hexdigest()


def digest(o):
    return pin(json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode())


def check(d,runtime,case):
    src = runtime/'tests/hia_native_helper_mcp_integration.py'
    require(pin(src.read_bytes())=='b147a9876430608bd6e847c9b456396819dbb2dbf2f844c13468b90432e15216','validator')
    conflict = runpy.run_path(str(src))['validate_owner_conflict']
    summary = d/(case+'_controller.json')
    c = json.loads(summary.read_bytes())
    home = d/case
    log = home/'cancel-timeout.jsonl'
    require(pin(log.read_bytes())==c['journal_sha256'] and pin((home/'runtime-config.json').read_bytes())
            ==c['config_sha256'],'original journal')
    records = [json.loads(t) for t in log.read_bytes().splitlines()]
    def take(phase):
        r = records.pop(0)
        require(r['phase']==phase,'missing '+phase)
        return r['value']
    accepted = take('accepted')
    op = accepted['operation']
    [owner] = (home/'controller/jobs').glob('*.json')
    require(pin(owner.read_bytes())==c['owner_file_sha256'] and owner.stem==op['job_id']
            and digest(op)==c['operation_sha256'] and op['request_sha256']==c['request_sha256']
            and accepted['status']=='accepted','original handle')
    running = take('running')
    require(running['job_id']==op['job_id'] and running['state']=='running','observed before stop')
    if case=='cancel':
        ack = take('cancel_ack')
        require(digest(ack)==c['ack_sha256'] and ack['job_id']==op['job_id']
                and ack['result']=='stop_requested' and ack['reconcile_via']=='process_status'
                and ack['atomic_identity'] is ack['audit_recorded'] is True
                and ack['termination_confirmed'] is ack['automatic_retry'] is False,'identity-bound stop request')
    statuses = []
    while records and records[0]['phase']=='status':
        statuses.append(take('status'))
    last = statuses[-1]
    require(all(x['job_id']==op['job_id'] and x['audit_recorded'] is True for x in statuses)
            and all(not x.get('terminal_publication_confirmed') for x in statuses[:-1])
            and last['terminal_publication_confirmed'] is last['output_complete'] is last['output_durable'] is True
            and last['automatic_retry'] is False and last['terminal_publication_protocol']==1
            and all(last[k]==c[k] for k in ('exit_code','state','cancelled','timed_out')),'durable status')
    body = take('terminal-read')
    require(body['job_id']==op['job_id'] and all(body[k]['size']==0 and not body[k]['bytes_hex']
            and body[k]['eof'] for k in ('stdout','stderr')),'empty streams')
    first,second = take('first'),take('second')
    args = dict(catalog_sha256=json.loads((home/'runtime-config.json').read_bytes())['hia_worker']['catalog_sha256'],
                target_slot='private/fault-other',request_key='local-lifecycle/fault/'+case)
    refused = conflict(take('conflict'),'hia_slot_status',args)
    third = take('third')
    require(not records and first==second==third and digest(first)==c['response_sha256']
            and first['operation']==op and first['status']=='unknown'
            and first['error']['code']=='HIA_WORKER_TERMINATED'
            and first['error']['retry_action']=='observe_original','original terminal outcome')
    return dict(case=case,controller_sha256=pin(summary.read_bytes()),status_count=len(statuses),
                terminal_sha256=digest(last),conflict_sha256=digest(refused),streams_empty=True,
                retry=False,acknowledgement=({'result':ack['result'],'termination_confirmed':False,
                      'atomic_identity':True,'reconcile_via':'process_status'} if case=='cancel' else None))


if __name__=='__main__':
    d,runtime = [Path(s).resolve() for s in sys.argv[1:]]
    print(json.dumps({case:check(d,runtime,case) for case in ('cancel','timeout')},sort_keys=True,indent=2))
