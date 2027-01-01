import ast
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path('/tmp/hia-root-recovered-a79e-r23')
BASE = 'a568484798b8236f026b3cb557c928326d7aef75'
CORE = 'b9319740f37d115735655490a5f3a89a5132cd19'
CORE_TREE = 'a12e52ce85da0ad483b8fc8b68351335323bb7b7'
def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def dump(node): return ast.dump(node, include_attributes=False)
def defs(tree): return {n.name:n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))}
def assignments(tree):
    return {n.targets[0].id:n.value for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name)}
old_raw=(ROOT/'same-core-base-factory.py').read_bytes()
new_raw=(ROOT/'same-core-final-factory.py').read_bytes()
assert pin(old_raw)['git_blob']=='49645b5d6fd582a111c5dbf537fe01c4d66ef605'
assert pin(new_raw)['git_blob']=='b424929c1b3064c1813dd1ec1193807a76a15d97'
old_tree,new_tree=ast.parse(old_raw),ast.parse(new_raw)
compile(new_raw,'same-core-final-factory.py','exec')
old,new=defs(old_tree),defs(new_tree)
assert set(new)-set(old)=={'child_refresh_same_core','outer_refresh_same_core'}
assert not set(old)-set(new)
changed=[k for k in old if dump(old[k])!=dump(new[k])]
assert set(changed)=={'child_controls','main'},changed
oa,na=assignments(old_tree),assignments(new_tree)
assert oa.keys()==na.keys()
assert {k for k in oa if dump(oa[k])!=dump(na[k])}=={'BASE','SEED_PARENT','CONTROL_COUNTS'}
assert ast.literal_eval(na['BASE'])==ast.literal_eval(na['SEED_PARENT'])==BASE
assert ast.literal_eval(na['CORE'])==CORE and ast.literal_eval(na['CORE_TREE'])==CORE_TREE
assert ast.literal_eval(na['CONTROL_COUNTS'])=={**ast.literal_eval(oa['CONTROL_COUNTS']),'source-import-controls':141}
controls=copy.deepcopy(new['child_controls'])
commands=controls.body[0].value
assert isinstance(commands,ast.List) and len(commands.elts)==6
assert ast.literal_eval(commands.elts[-1])==('source-import-controls',['tests/test_hia_native_helper_mcp_integration.py','-v'])
commands.elts.pop(); assert dump(controls)==dump(old['child_controls'])
main=copy.deepcopy(new['main']); rewritten=[]
for node in ast.walk(main):
    if isinstance(node,ast.Name) and node.id in ('child_refresh_same_core','outer_refresh_same_core'):
        rewritten.append(node.id); node.id={'child_refresh_same_core':'child_generate','outer_refresh_same_core':'outer'}[node.id]
assert sorted(rewritten)==['child_refresh_same_core','outer_refresh_same_core']
assert dump(main)==dump(old['main'])
outer=copy.deepcopy(new['outer_refresh_same_core']); outer.name='outer'
def publication_try(fn):
    found=[n for n in ast.walk(fn) if isinstance(n,ast.Try) and n.body and isinstance(n.body[0],ast.Assign) and isinstance(n.body[0].targets[0],ast.Name) and n.body[0].targets[0].id=='changed']
    assert len(found)==1; return found[0]
prior_pub=publication_try(old['outer']); refresh_pub=publication_try(outer)
expected_fixed=ast.parse('fixed_inputs = set(JSON_PINS) | set(LITERALS) | {ARM_EXPORTER, ARM_QUALIFICATION, REGISTRY_INPUTS, REGISTRY_AUTHOR}').body[0]
assert dump(refresh_pub.body[1])==dump(expected_fixed)
fixed_check=refresh_pub.body[2]
assert isinstance(fixed_check,ast.Expr) and isinstance(fixed_check.value,ast.Call) and fixed_check.value.func.id=='require'
fields=[ast.literal_eval(n) for n in ast.walk(fixed_check) if isinstance(n,ast.Tuple) and all(isinstance(v,ast.Constant) for v in n.elts)]
assert fields==[('bytes','sha256','git_blob','actual_git_blob')]*2,fields
refresh_pub.body[1:3]=[copy.deepcopy(prior_pub.body[1])]
assert dump(outer)==dump(old['outer'])
def source(fn,raw): return ast.get_source_segment(raw.decode(),fn)
old_child=source(old['child_generate'],old_raw); new_child=source(new['child_refresh_same_core'],new_raw)
old_prefix=old_child.split('    require(pair["hepta_source_sha"]',1)[0].replace('def child_generate(', 'def child_refresh_same_core(',1)
assert new_child.startswith(old_prefix)
tail_start='    for action in ("--write", "--check"):\n'
old_tail=old_child.split(tail_start,1)[1].split('    create(output / "GENERATION.json"',1)[0]
new_tail=new_child.split(tail_start,1)[1].split('    for name, raw in originals.items():\n',1)[0]
assert old_tail==new_tail
assert 'create(output / "PIN_PROJECTIONS.json", encoded([]))' in new_child
assert '_replace_if_different' not in new_child
assert 'require((root / name).read_bytes() == raw,' in new_child
assert 'and pair["default_worker_installation"] == worker' in new_child
assert 'and release["core"]["tree"] == CORE_TREE' in new_child
fixed_names=set(ast.literal_eval(na['LITERALS']))|{'config/hia-source-pair.json','deploy/contracts/hia-release-pair.json','deploy/contracts/hia-release-formal.json','tests/hia_arm64_subject_export.py','tests/hia_arm64_github_qualification.py','hia/authoring/current_registry_source_v2/INPUTS.json','hia/authoring/current_registry_source_v2/integrate_source.py'}
assert len(fixed_names)==13
trees=json.loads((ROOT/'runtime-a568-refresh-base-trees.json').read_bytes())
def tree_sha(rows):
    parts=[]
    for row in sorted(rows,key=lambda x:(x['path']+('/' if x['type']=='tree' else '')).encode()):
        mode=row['mode'].lstrip('0'); assert mode in ('100644','100755','40000')
        parts.append(mode.encode()+b' '+row['path'].encode()+b'\0'+bytes.fromhex(row['sha']))
    payload=b''.join(parts); return hashlib.sha1(b'tree '+str(len(payload)).encode()+b'\0'+payload).hexdigest()
for key,value in trees.items(): assert value['truncated'] is False and tree_sha(value['tree'])==value['sha'],key
assert trees['root']['sha']=='8853c7fa2fd36475ab0c6ff096c6632c48f7d225'
changes=[
 ('.github/scripts/hia_cloud_source_pair.py','scripts','hia_cloud_source_pair.py','49645b5d6fd582a111c5dbf537fe01c4d66ef605',new_raw),
 ('.github/scripts/test_hia_cloud_source_pair_env.py','scripts','test_hia_cloud_source_pair_env.py','011b762c204a97dbdbfa74ef9cce404e6c80dbcc',(ROOT/'factory-environment-controls-after.py').read_bytes()),
 ('tests/test_hia_native_helper_mcp_integration.py','tests','test_hia_native_helper_mcp_integration.py','c1272930c69eddc19e7a7ca5723924e82709fabd',(ROOT/'helper-after.py').read_bytes())]
revised=copy.deepcopy(trees); elements=[]
for path,key,name,before,raw in changes:
    entries=[row for row in revised[key]['tree'] if row['path']==name]
    assert len(entries)==1 and entries[0]['sha']==before and entries[0]['mode']=='100644'
    entries[0]['sha']=pin(raw)['git_blob']; elements.append({'path':path,'mode':'100644','type':'blob','sha':pin(raw)['git_blob']})
scripts_sha=tree_sha(revised['scripts']['tree']); tests_sha=tree_sha(revised['tests']['tree'])
for row in revised['github']['tree']:
    if row['path']=='scripts':row['sha']=scripts_sha
github_sha=tree_sha(revised['github']['tree'])
for row in revised['root']['tree']:
    if row['path']=='.github':row['sha']=github_sha
    if row['path']=='tests':row['sha']=tests_sha
review={'schema':'hepta.runtime.same-core-refresh-seed-root-review.v1','status':'PASS_SOURCE_REVIEW','base':BASE,'base_tree':trees['root']['sha'],'core':CORE,'core_tree':CORE_TREE,
 'tree':tree_sha(revised['root']['tree']),'tree_elements':elements,'factory_before':pin(old_raw),'factory_after':pin(new_raw),
 'prior_function_class_bodies_unchanged':len(old)-len(changed),'changed_existing_functions':changed,'new_functions':['child_refresh_same_core','outer_refresh_same_core'],
 'original_writer_and_check_tail_unchanged':True,'original_outer_preserved':True,'same_core_fixed_inputs':sorted(fixed_names),'public_controls_original':119,'public_controls_added':141,
 'owner_seconds':180,'cleanup_seconds':3,'whole_seconds':570,'generated_child_published':False,'native_or_release_qualified':False}
(ROOT/'same-core-seed-root-review.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps(review,indent=2))
