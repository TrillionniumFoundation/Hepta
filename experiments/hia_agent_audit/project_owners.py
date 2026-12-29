"""Verify actual per-process records in a private Worker chain and project timing data."""
from pathlib import Path
from hashlib import sha256
import json
import sys


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(p):
    return sha256(p.read_bytes()).hexdigest()


def project(folder):
    chain=folder/'chain.json'
    report=json.loads(chain.read_bytes())
    need(report['status']=='LOCAL_M3_DEVELOPMENT_CHAIN_PASS','complete chain')
    stages={}
    for step in report['steps'][-3:]:
        key=step['step']
        path=folder/key/'report.json'
        need(pin(path)==step['sha256'],'worker report')
        rows=[]
        for i,row in enumerate(json.loads(path.read_bytes())['worker_calls']):
            label='worker-%03d'%i
            need(row['directory']==label,'directory')
            base=path.parent/label
            owner=base/'owner.json'
            rec=json.loads(owner.read_bytes())
            need(row['owner']==dict(rec,supervisor_returncode=0,receipt_sha256=pin(owner)) and
                 rec['request_sha256']==pin(base/'owner.json.request.json'),'owner')
            for stem,suffix in [('stdin','bin'),('stdout','raw'),('stderr','raw')]:
                need(pin(base/(stem+'.'+suffix))==row[stem+'_sha256'],'stream '+stem)
            need(rec['status']=='OWNED_PROCESS_COMPLETED' and rec['cleanup']['complete']
                 and rec['cleanup']['leader_reaped'] and rec['exit_observed_before_deadline']
                 and rec['returncode']==0 and rec['qualification_seconds']==45 and
                 not rec['timed_out'] and not rec['event_overflow'],'owner completion')
            events=rec['events']
            def mark(kind):
                point,=[v['monotonic_ns'] for v in events if v['kind']==kind]
                return point
            started=mark('qualification_started')
            elapsed=mark('qualification_exit_observed')-started
            need(0<elapsed<45_000_000_000,'elapsed')
            rows.append(dict(name=row['name'],owner_sha256=pin(owner),elapsed_ns=elapsed))
        stages[key]=rows
    return dict(head=report['head'],chain_sha256=pin(chain),stages=stages)


if __name__=='__main__':
    print(json.dumps(project(Path(sys.argv[1])),indent=2,sort_keys=True))
