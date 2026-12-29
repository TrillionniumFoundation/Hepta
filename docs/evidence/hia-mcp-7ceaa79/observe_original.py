"""Read one original terminal report after a transient observation failure."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path.cwd()))
from replay_private import report_for, encode, digest, require
from hia_agent_native_transport import MCPStdio
from checked_controller import sha,save
root=Path.cwd()/'r3-word'
binary=Path.cwd().parent/'controller5/candidate-binary'
cfg=root/'runtime-config.json'
require(sha(binary)=='6cec0b7b23f08c774ece5c25dd6c9a270dfc699ddf4ba61ccc0e2e767eb7a423'
        and sha(cfg)=='2669c98d802dbf059963f84b3e7da8207339132c125bb18344e8558f9c0e8335','input pins')
rows=[json.loads(x) for x in (root/'controller.jsonl').read_bytes().splitlines()]
last=rows[-1]
res=last['response']
error=res['error']
op=res['operation']
profile=json.loads(cfg.read_bytes())['hia_worker']
key=digest(encode(dict(schema='hia-agent-worker-request-v1',tool=last['tool'],arguments=last['arguments'],
              profile_sha256=digest(encode(profile)),catalog_sha256=profile['catalog_sha256'])))
require(len(rows)==44 and all(row['tool']!='hia_adopt' for row in rows)
        and last['tool']=='hia_read' and last['phase']=='response' and op['host']==profile['host']
        and op['request_sha256']==key and res['status']=='unknown'
        and error['code']=='HIA_OBSERVATION_UNAVAILABLE' and error['retry_action']=='observe_original',
        'original observation failure')
def inventory():
    return {p.name:sha(p) for p in (root/'controller/jobs').glob('*.json')}
before=inventory()
require(len(before)==19,'initial job count')
with MCPStdio([str(binary),'mcp','--runtime-config',str(cfg)],cwd=root) as server:
    raw=report_for(server,dict(host=op['host'],job_id=op['job_id']))
report=json.loads(raw)
require(server.process.returncode==0 and inventory()==before and report['complete'] is True
        and report['request_sha256']==key and report['tool']=='hia_read'
        and report['response']['status']=='completed'
        and report['profile_sha256']==digest(encode(profile))
        and all(report[k]==profile[k] for k in ('worker_sha256','backend_sha256','catalog_sha256')),
        'terminal job binding')
out=Path.cwd()/'observation.json'
save(out,dict(schema='hepta.audit.checked-read-observation.v1',status='unknown',
              operation='hia_read',original_terminal='completed',adoption_attempts=0,
              code=error['code'],retry_action=error['retry_action'],terminal_sha256=digest(raw),
              journal_sha256=sha(root/'controller.jsonl'),binary_sha256=sha(binary),config_sha256=sha(cfg),
              preserved_jobs=len(before),additional_jobs=0,production=False))
print(sha(out),digest(raw))
