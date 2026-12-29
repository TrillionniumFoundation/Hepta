"""Check private cold artifacts against a trusted source checkout. Emit paths only as digests."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

def require(ok, what):
    if not ok:
        raise ValueError(what)

def digest(data):
    return sha256(data).hexdigest()

root, report = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
def git(*args):
    return subprocess.check_output(['git','-C',root,*args]).decode().strip()

head = git('rev-parse','HEAD')
require(not git('status','--porcelain'), 'source')
data = report.read_bytes()
r = json.loads(data)
require(r['status']=='COLD_SELFHOST_REPLAY_PASS' and r['returncode']==0, 'outer status')
raw = Path(r['nested_report']).read_bytes()
require(digest(raw)==r['nested_report_sha256'], 'nested report')
n = json.loads(raw)
require(n['status']=='SELF_HOSTED_FIXED_CORE_PASS', 'inner status')
for part in (r,n):
    require(part['checks'] and all(v is True for v in part['checks'].values()), 'incomplete checks')
for name, pin in r['source_manifest'].items():
    require((root/name).resolve(strict=True).is_relative_to(root) and
            digest((root/name).read_bytes())==pin, 'source input '+name)

def generations(items, expected):
    signatures = []
    files = []
    for row, pin in zip(items, expected, strict=True):
        image = Path(row['produced_image']).read_bytes()
        require(row['abi_status']==0 and row['forbidden_compiler_modules_loaded']==[], 'producer')
        require(digest(image)==pin==row['produced_sha256'] and len(image)==row['produced_bytes'], 'file')
        signatures.append(dict(case=row['case'], sha256=pin, bytes=len(image), input_bytes=row['input_bytes']))
        files.append(image)
    return signatures, files

base, (a,b,c) = generations(n['generations'], r['generation_sha256'])
modified, (x,y,z) = generations(n['modified_generations'], r['modified_generation_sha256'])
require(a==b==c and x!=y and y==z and z!=c, 'fixed points')
require(not git('status','--porcelain') and git('rev-parse','HEAD')==head, 'source changed')
print(json.dumps(dict(head=head, tree=git('rev-parse','HEAD^{tree}'), status=r['status'],
      base=base, modified=modified, source_inputs=len(r['source_manifest']), outer_checks=len(r['checks']),
      inner_checks=len(n['checks']),wall_elapsed_ns=r['wall_elapsed_ns'],
      limit_seconds=r['qualification_wall_limit_seconds'],private_report_sha256=digest(data),
      nested_report_sha256=digest(raw), seed_sha256=r['seed_sha256']),sort_keys=True,indent=2))
