"""Build and pin the journal, slot ledger and managed transition in one explicit bundle."""
from hashlib import sha256
from pathlib import Path
import json,sys,os,subprocess
def sha(p):
    return sha256(p.read_bytes()).hexdigest()
def require(ok,why):
    if not ok:
        raise ValueError(why)
h,d,cold=map(Path,sys.argv[1:4])
cold_pin=sys.argv[4]
require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,'Python -IB')
sys.path.insert(0,str(h))
from tools.build_hia_slot_ledger import build as ledger
from tools.build_hia_json_preflight import build as journal
from tools.build_hia_owned_lease_transition import build as transition
from hepta import hia_native_helpers as nh
from tools.build_hia_core_workspace_pipeline import current_sources
data=json.loads(cold.read_bytes())
require(data['source_manifest']==current_sources() and sha(cold)==cold_pin
        and data['status']=='COLD_SELFHOST_REPLAY_PASS' and len(data['checks'])==11
        and all(x is True for x in data['checks'].values()),'cold')
compiler=Path(json.load(open(data['nested_report']))['generations'][-1]['produced_image'])
require(data['generation_sha256']==[sha(compiler)]*3,'compiler')
d.mkdir(mode=0o700)
entries=[]
pins={}
for role,operation,kw in [('agent_journal',journal,{'candidate':'agent-journal'}),
                          ('slot_ledger',ledger,{}),('owned_lease_transition',transition,{})]:
    path=operation(d/role,compiler,cold,**kw)
    manifest=json.loads(path.read_bytes())
    image=path.parent/manifest['image_path']
    require(sha(image)==manifest['image_sha256'] and manifest['compiler_sha256']==sha(compiler),
            'built image')
    selector='HEPTA_HIA_'+role.upper()+'_MANIFEST'
    entries.append(dict(selector=selector,manifest_path=str(path.relative_to(d)),manifest_sha256=sha(path)))
    pins[role]=dict(manifest_sha256=sha(path),source_sha256=manifest['source_sha256'],
                    image_sha256=sha(image),image_bytes=image.stat().st_size)
    print(role,sha(path),sha(image),flush=True)
bundle=d/'bundle.json'
bundle.write_bytes(json.dumps(dict(schema=nh.SCHEMA,target=nh.TARGET,abi=nh.ABI,helpers=entries),
                       sort_keys=True,indent=2).encode()+b'\n')
cmd=[sys.executable,'-B','-E','-s','-m','hepta.hia_agent_worker','--installation-manifest',
     '--native-helpers-manifest',str(bundle),'--expected-native-helpers-sha256',sha(bundle)]
out=subprocess.run(cmd,cwd=h,capture_output=True)
require(out.returncode==0 and not out.stderr,'Worker refused native helpers')
identity=json.loads(out.stdout)
require(identity['native_helpers_sha256']==sha(bundle) and current_sources()==data['source_manifest']
        and sha(cold)==cold_pin,'pinned final identity')
summary=dict(schema='hepta.audit.owned-helper-bundle.v1',members=pins,installation=identity,
             compiler_sha256=sha(compiler),cold_report_sha256=sha(cold),source_files=len(data['source_manifest']),
             cold_checks=11,production=False)
(d/'selection.json').write_bytes(json.dumps(summary,sort_keys=True,indent=2).encode()+b'\n')
print(sha(bundle),sha(d/'selection.json'),identity)
