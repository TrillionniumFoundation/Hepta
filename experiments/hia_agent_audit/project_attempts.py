"""Project a timed-out cold attempt and a retry, including all completed phases."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def require(ok, what):
    if not ok:
        raise ValueError(what)


def digest(data):
    return sha256(data).hexdigest()


def collect(path):
    raw = path.read_bytes()
    d = json.loads(raw)
    where = path.with_suffix('.cold').resolve(strict=True)
    owner_data = (where/'process-owner.json').read_bytes()
    owner = json.loads(owner_data)
    owner.update(receipt_sha256=digest(owner_data), supervisor_returncode=int(owner['timed_out']))
    require(owner == d['process_owner'] and owner['cleanup']['complete'], 'owner or cleanup')
    index = json.loads((where/'qualification.evidence/phase-index.json').read_bytes())
    phases = {}
    for p in index['phases']:
        label = p['family']+'/'+p['compiler_label']
        require(label not in phases, 'duplicate phase')
        phases[label] = None
        if p['state'] == 'pending':
            continue
        require(p['state']=='completed' and p.get('report_status')=='PASS', label)
        for key in ('process_receipt', 'report'):
            require(Path(p[key]).resolve(strict=True).is_relative_to(where), key)
        r = json.loads(Path(p['process_receipt']).read_bytes())
        data = Path(p['report']).read_bytes()
        t = json.loads(data)
        require(digest(data)==r['report_sha256'] and t['status']=='PASS' and r['returncode']==0
                and all(v is True for v in t['checks'].values()) and t['checks']
                and all(p[k]==t[k]==r[k] for k in ('family','compiler_label')), label)
        phases[label] = r['wall_elapsed_ns']
    require(index['completed']==sum(v is not None for v in phases.values()) and
            not index['exceptions'] and len(phases)==38, 'inventory')
    return dict(sha256=digest(raw), passed_checks=sum(v is True for v in d['checks'].values()),
                checks=len(d['checks']), status=d['status'], returncode=d['returncode'],
                elapsed_ns=d['wall_elapsed_ns'], limit=d['qualification_wall_limit_seconds'],
                timed_out=owner['timed_out'], owner=owner['status'], completed=index['completed'],
                phase_wall_ns=phases), d['source_manifest']


def project(first, second):
    a, left = collect(first)
    b, right = collect(second)
    require(a['timed_out'] and not b['timed_out'] and a['status']=='FAIL'
            and b['status']=='COLD_SELFHOST_REPLAY_PASS' and a['limit']==b['limit']==180
            and left==right and left and a['phase_wall_ns'].keys()==b['phase_wall_ns'].keys(),
            'different inputs, inventories, limits or outcomes')
    return dict(schema='hia.audit.cold-timeout-retry.v1', inputs=len(left),
                manifest_sha256=digest(json.dumps(left,sort_keys=True,separators=(',',':')).encode()),
                attempt=a,retry=b)


if __name__ == '__main__':
    print(json.dumps(project(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
