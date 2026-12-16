"""Independent standard-library source relation; no project import."""
import ast, difflib, hashlib, json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'
OLD=Path('/workspace/scratch/38b49c2e4241/platform-38b4/owned-native-input-contract-001/source')
NEW=['docs/HIA_OWNED_NATIVE_INPUT_NORMAL_STAGE.md','tests/test_hia_owned_native_input_stage.py','tools/hia_owned_native_input_stage.py']
CHANGED=['MANIFEST.in','tools/hia_selfhost_contract.py','tools/hia_native_cold_chain.py','tools/hia_native_cold_export.py']
def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def definitions(raw):
 text=raw.decode();return {n.name:ast.get_source_segment(text,n) for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.ClassDef))}
def old(path):
 return (ROOT/'retained/hia_native_cold_export.py').read_bytes() if path=='tools/hia_native_cold_export.py' else (OLD/path).read_bytes()
def tree_changes():
 rows=[];diff=[]
 for path in sorted(NEW+CHANGED):
  before=b'' if path in NEW else old(path)
  after=(SOURCE/path).read_bytes()
  assert before!=after,path
  rows.append(dict(path=path,before=None if path in NEW else pin(before),after=pin(after)))
  diff.extend(difflib.unified_diff(before.decode().splitlines(True),after.decode().splitlines(True),fromfile='/dev/null' if path in NEW else 'a/'+path,tofile='b/'+path))
 (ROOT/'SOURCE.diff').write_text(''.join(diff));return rows
rows=tree_changes()
for path in ('tools/hia_owned_native_input_inventory.py','tests/test_hia_owned_native_input_inventory.py','docs/HIA_OWNED_NATIVE_INPUT_INVENTORY.md'):
 assert (SOURCE/path).read_bytes()==old(path),path
chain_old=definitions(old('tools/hia_native_cold_chain.py'))
chain_new=definitions((SOURCE/'tools/hia_native_cold_chain.py').read_bytes())
assert set(chain_old)==set(chain_new)
same_chain=[n for n in chain_old if chain_old[n]==chain_new[n]]
assert set(chain_old)-set(same_chain)=={'main'}
main=ast.parse(chain_new['main']).body[0]
added=[n for n in main.body if isinstance(n,ast.If) and any(isinstance(c,ast.Call) and isinstance(c.func,ast.Name) and c.func.id=='run_owned_stage' for c in ast.walk(n))]
assert len(added)==1
assert main.body[-1] is added[0]
prior=main.body[-2]
assert isinstance(prior,ast.Try) and 'report[\'error\']' in ast.unparse(prior.handlers[0])
assert 'run_owned_stage' not in ast.unparse(prior)
assert 'installed_whole_source_rebuild_passed=True' in chain_old['main']
for path in ('tools/hia_native_cold_chain.py','tools/hia_native_cold_export.py','tools/hia_owned_native_input_stage.py','tests/test_hia_owned_native_input_stage.py'):
 ast.parse((SOURCE/path).read_bytes())
contract_old=definitions(old('tools/hia_selfhost_contract.py'))
contract_new=definitions((SOURCE/'tools/hia_selfhost_contract.py').read_bytes())
assert contract_old==contract_new
for path in ('MANIFEST.in','tools/hia_selfhost_contract.py'):
 before,after=old(path).decode(),(SOURCE/path).read_text()
 if path=='MANIFEST.in': addition=''.join('include '+p+'\n' for p in NEW)
 else: addition='    # Optional normal installed-input consumer; prior receipts remain immutable.\n'+''.join('    '+repr(p)+',\n' for p in NEW)
 assert after.count(addition)==1 and after.replace(addition,'')==before
result=dict(schema='hepta.owned-normal-stage-source-relation.v1',status='SOURCE_RELATION_PASS',
 source_parent='dba1b679f22878118256252924d4ef29997c922a',changes=rows,
 original_chain_definitions_unchanged=same_chain,original_owner=pin(chain_old['capture_chain_command'].encode()),
 original_contract_functions_unchanged=sorted(contract_old),
 original_inventory_and_eight_test_source_unchanged=True,
 separate_stage_after_original_final_receipt_and_exception_handler=True,
 native_authority_unchanged=True,generated_support_unchanged=True,
 default_profile='external',new_profile='owned-native-inputs-v1',
 product_executed=False,source_data_controls_executed=False,
 source_diff=pin((ROOT/'SOURCE.diff').read_bytes()))
(ROOT/'STATIC.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,sort_keys=True))
