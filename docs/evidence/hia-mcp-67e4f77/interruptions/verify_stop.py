"""Verify durable cancellation and timeout without resubmitting either request."""
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import sys


def require(ok,label):
    if not ok:
        raise ValueError(label)


def read(f):
    return json.loads(f.read_bytes())


def wire(v):
    return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()


def sha(b):
    return sha256(b).hexdigest()


def pin(p):
    return sha(p.read_bytes())


def check(home):
    case=home.name
    require(case in ('cancel','timeout'),'case')
    timeout=4 if case=='timeout' else 120
    [job] = (home/'owner/jobs').iterdir()
    cfg = home/'prepared/runtime-config.json'
    profile = read(cfg)['hia_worker']
    require(profile['timeout_seconds']==timeout and profile['state_root']==str(home/'state')
            and profile['native_helpers_sha256']=='87e46f15eb3696a3a8826baa21d8a487ac0c74ca9e2afb71594f7bb4c53fad62',
            'isolated configuration')
    payload = read(job/'stdin.bin')
    tool = 'hia_slot_status'
    sig = payload.pop('request_sha256')
    args = dict(catalog_sha256=profile['catalog_sha256'],target_slot='private/fault-control',
                request_key='local-lifecycle/fault/'+case)
    require(payload==dict(schema='hia-agent-worker-request-v1',tool=tool,arguments=args,
                    catalog_sha256=profile['catalog_sha256'],profile_sha256=sha(wire(profile)))
            and sig==sha(wire(payload)),'worker input')
    stop = job/'cancel-request.json'
    request,start,intent,end,witness = [read(job/n) for n in
                 ('request.json','started.json','owner-intent.json','exit.json','exit.witness.json')]
    require(all(v['job_id']==job.name and v['launch_nonce']==request['launch_nonce']
                for v in (request,start,intent,end,witness)) and request['job_dir']==str(job)
            and request['timeout_seconds']==timeout and request['execution_mode']=='operator'
            and all(start[k]==intent[k] for k in ('invocation_id','supervisor_pid','supervisor_uid','supervisor_identity'))
            and (job/'child.json').is_file(),'single supervisor')
    lock = read(home/'lock-result.json')
    require(witness['terminal_publication_protocol']==end['terminal_publication_protocol']==1
            and witness['exit_sha256']==pin(job/'exit.json')==lock['exit_sha256']
            and lock['config_sha256']==pin(cfg) and lock['case']==case and lock['held_through_exit'] is True,
            'original terminal witness')
    require(end['output_complete'] is end['output_durable'] is True
            and end['cancelled'] is (case=='cancel') and end['timed_out'] is (case=='timeout')
            and all(not (job/(name+'.log')).read_bytes() and end['log_bytes'][name]==dict(seen=0,stored=0)
                    and end['log_synced'][name] and not end['log_truncated'][name] for name in ('stdout','stderr')),
            'no terminal domain output')
    if case=='cancel':
        recorded=read(stop)
        require(recorded['job_id']==job.name and recorded['launch_nonce']==request['launch_nonce']
                and start['at_unix_ms']<=recorded['at_unix_ms']<=end['at_unix_ms'],'bound cancellation')
    else:
        require(not stop.exists(),'deadline without a cancel request')
    db=home/'state/state.sqlite3'
    before=pin(db)
    require(list(db.parent.glob('state.sqlite3*'))==[db],'closed state')
    cx=sqlite3.connect(db.as_uri()+'?mode=ro&immutable=1',uri=True)
    try:
        require(cx.execute('pragma quick_check').fetchone()==('ok',),'original journal integrity')
        counts={k:cx.execute('SELECT COUNT(*) FROM '+k).fetchone()[0] for k in
                ('slots','versions','leases','requests','costs')}
    finally:
        cx.close()
    require(not any(counts.values()) and counts==lock['counts'] and before==pin(db),'no durable operation')
    op=dict(host=profile['host'],job_id=job.name,request_sha256=sig,report_artifact=None)
    return dict(schema='hepta.audit.observation-stop-worker.v1',case=case,production=False,tool=tool,
                config_sha256=pin(cfg),profile_sha256=payload['profile_sha256'],job_sha256=sha(job.name.encode()),
                request_sha256=sig,operation_sha256=sha(wire(op)),owner_count=1,
                owner_key=sha(wire(dict(tool=tool,key=args['request_key']))),
                timeout_seconds=timeout,exit_code=end['exit_code'],cancelled=end['cancelled'],
                timed_out=end['timed_out'],cancel_request_sha256=pin(stop) if stop.exists() else None,
                complete=True,durable=True,terminal_publication_confirmed=True,exit_sha256=pin(job/'exit.json'),
                witness_sha256=pin(job/'exit.witness.json'),stdout_bytes=0,stderr_bytes=0,
                database_sha256=before,counts=counts,lock_sha256=pin(home/'lock-result.json'))


if __name__=='__main__':
    print(json.dumps(check(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
