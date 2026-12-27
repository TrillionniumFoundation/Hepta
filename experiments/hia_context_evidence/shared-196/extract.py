from pathlib import Path
import hashlib,json,sys
def read(p): return json.loads(p.read_bytes())
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
from collections import Counter
def inspect_run(r,n):
    p=r/('single-'+str(n));l=p/'observation'
    q=p/'summary.json'
    report=read(q)
    jobs=[read(w) for w in (p/'controller-state/jobs').glob("*.json") if w.is_file()]
    remote=p/'owner-state/jobs'
    missing=[z for z in jobs if not (remote/z['id']).exists()]
    exits=[read(w) for w in remote.glob('*/exit.json')]
    log=(l/'private-local-sshd.stderr').read_text(errors='replace').splitlines()
    drops=[x for x in log if 'drop connection' in x.lower()]
    rows=[json.loads(z) for z in (l/'journal.jsonl').read_bytes().splitlines()]
    received=[z['reply'] for z in rows if z.get('event') in ('received','observe_original','resume_original')]
    pending=[z for z in received if z['status']=='unknown']
    return dict(trial=n,summary=report,summary_sha256=digest(q),journal_sha256=digest(l/'journal.jsonl'),
        launches=Counter(z['launch_state'] for z in jobs),missing=Counter(z['launch_state'] for z in missing),
        remote_exits=Counter(str(z['exit_code']) for z in exits),drop_count=len(drops),
        maxstartups_drops=sum("maxstartups" in x.lower() for x in drops),
        sent=sum(z.get('event')=='before_send' for z in rows),
        statuses=Counter(z['status'] for z in received),unknown_codes=Counter(z["error"]["code"] for z in pending),
        unknown_absent=sum(not (remote/z['operation']['job_id']).exists() for z in pending))

if __name__=="__main__":
    print(json.dumps([inspect_run(Path(sys.argv[1]),int(n)) for n in sys.argv[2:]],indent=2,sort_keys=True))
