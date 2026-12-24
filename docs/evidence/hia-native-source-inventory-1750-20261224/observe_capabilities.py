"""Exact source-only ordinary capability census, no build/dispatch/install."""
from pathlib import Path
import hashlib,json,subprocess,sys
H,R,O=map(Path,sys.argv[1:4]);sys.path.insert(0,str(H.resolve()))
from hepta.hia_core_api import build_profiles
from hepta.hia_language_registry import language_registry
from hepta.hia_opcodes import TYPES,OPCODES
from hepta.hia_routes import route_inventory
sha=lambda b:hashlib.sha256(b).hexdigest()
def g(root,*a):return subprocess.check_output(['git','-C',str(root),*a]).decode().strip()
assert g(H,'rev-parse','HEAD')=='87b25b5fff3c53f53fcf95fdd427c6c39100dd1d' and not g(H,'status','--porcelain')
assert g(R,'rev-parse','HEAD')=='2f19849a778c52dac79965df31a2a41c11750e21' and not g(R,'status','--porcelain')
b=build_profiles();r=language_registry();routes=route_inventory()
assert r==json.loads((H/'docs/HIA_LANGUAGE_REGISTRY.json').read_bytes())
cat=(R/'src/mcp/hia_tool_catalog.json').read_bytes();c=json.loads(cat);pair=json.loads((R/'config/hia-source-pair.json').read_bytes());assert pair['catalog_sha256']==sha(cat)==r['mcp']['catalog_sha256']
out={'schema':'hepta.audit.ordinary-capability-census-1750.v1','hepta':{'commit':g(H,'rev-parse','HEAD'),'tree':g(H,'rev-parse','HEAD^{tree}'),'registry_sha256':r['registry_sha256'],'actual_generated_registry_equal':True,'ordinary_types':sorted(TYPES),'ordinary_opcode_count':len(OPCODES),'ordinary_build_profiles':[{ 'name':k,'target':v['target'],'native_execution_qualified':v.get('native_execution_qualified'),'whole_native_delivery_qualified':v.get('whole_native_delivery_qualified')} for k,v in b.items()],'distinct_targets':sorted({v['target'] for v in b.values()}),'ordinary_machine_proof_profiles':r['machine_proof_profiles'],'ordinary_tool_names':r['mcp']['tool_names'],'route_inventory_source_only_sha256':sha(json.dumps(routes,sort_keys=True,separators=(',',':')).encode())},'runtime':{'commit':g(R,'rev-parse','HEAD'),'tree':g(R,'rev-parse','HEAD^{tree}'),'catalog_sha256':sha(cat),'ordinary_tool_names':[x['name'] for x in c['tools']],'selected_core_source_sha':pair['hepta_source_sha'],'selected_source_support_sha256':pair['selfhost_support_sha256'],'production_activated':pair['production_activated'],'qualification':pair['qualification']},'actual_route_execution':False,'actual_installed_worker':False,'actual_physical_qualification':False}
O.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in out['hepta'].items() if k not in ('ordinary_machine_proof_profiles','ordinary_build_profiles')},sort_keys=True))
