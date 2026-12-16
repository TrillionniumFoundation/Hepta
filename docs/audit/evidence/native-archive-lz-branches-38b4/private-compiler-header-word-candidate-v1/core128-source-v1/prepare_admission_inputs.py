"""Materialize only fixed source inputs for a portable data-only profile observation."""
from pathlib import Path
import hashlib,json,os
P=Path(__file__).resolve().parent
BASE=Path('/tmp/hia-native-frame-opt-001')
SOURCE=P/'admission-source'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
metadata=(BASE/'RENDER_DEPENDENCIES.json').read_bytes()
assert pin(metadata)['git_blob']=='a443485bb8c2deb29c5c90809efc7b6c0fbbd16a'
old=json.loads(metadata);assert len(old['files'])==78
rows=[]
for row in old['files']:
 raw=(BASE/'render-source'/row['path']).read_bytes()
 assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
 target=SOURCE/row['path'];target.parent.mkdir(parents=True,exist_ok=True)
 with target.open('xb') as stream:stream.write(raw)
 os.chmod(target,0o644)
 rows.append({'path':str(target),'pin':pin(raw),'source_ref':old['source_head'],'source_path':row['path']})
bound=json.loads((P/'ORIGINAL_14_BINDINGS.json').read_bytes())
for row in bound:
 raw=(P/'original'/row['path']).read_bytes();assert pin(raw)['git_blob']==row['git_blob']
 if row['path'] in ('hepta/hia_admitted_core_projection.py','hepta/hia_current_budgeted_core_contract.py','hepta/hia_current_budgeted_word_contract.py'):
  target=SOURCE/row['path']
  with target.open('xb') as stream:stream.write(raw)
  os.chmod(target,0o644)
  rows.append({'path':str(target),'pin':pin(raw),'source_ref':row['source_ref'],'source_path':row['path']})
for rel in ('hepta/hia_private_header_core_contract.py','tools/prepare_hia_private_header_core_requests.py'):
 raw=(P/'candidate-v2'/rel).read_bytes();target=SOURCE/rel
 with target.open('xb') as stream:stream.write(raw)
 os.chmod(target,0o644)
 rows.append({'path':str(target),'pin':pin(raw),'candidate':True,'source_path':rel})
for path in (P/'candidate-v2/examples/hia_bootstrap/selfhost_private_header_word.hepta',
 BASE/'private-state/render-observation-001/original.hepta',
 BASE/'private-state/render-observation-001/original.canonical.core.json',
 BASE/'private-state/render-observation-001/candidate.canonical.core.json',
 P/'PARTITION_ANALYSIS.json',P/'HEADER_INITIALIZATION.json',
 *[P/(v+'.'+m+'.request-data.json') for v in ('original','candidate') for m in ('compiler_core_frontend','compiler_core_helpers')]):
 rows.append({'path':str(path),'pin':pin(path.read_bytes()),'data_only':True})
result={'schema':'hepta.audit.private-header-core128-inputs.v1','source_root':str(SOURCE),
 'current_contract_source_ref':'4a53fcfef34719ba55cb6491a5e1b84117e1d40f',
 'portable_dependencies_source_ref':old['source_head'],'inputs':rows,
 'scope':'portable complete Core and explicit source request data; no native image load or call'}
out=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
with (P/'ADMISSION_INPUTS.json').open('xb') as stream:stream.write(out)
print(json.dumps({'file_count':len(rows),'total_bytes':sum(x['pin']['bytes'] for x in rows),'manifest':pin(out)},sort_keys=True))
