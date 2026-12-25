"""Freeze the exact pre-build package membership/byte deltas from approved source paths.
No actual package results are used to select the expected file sets.
"""
from pathlib import Path
import hashlib,json,subprocess,os,tomllib,sys
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave53-joint-flat-native-author-package/source')
OLD=ROOT/'hia-wave41-immutable-byte-author-joint-prep';G=ROOT/'hia-wave17-recovered/repo/.git'
h=lambda b:hashlib.sha256(b).hexdigest()
# The union builder must write exact path/sha rows and actual source-only tree before this command.
union=json.loads((W/'FROZEN-JOINT-SOURCE-TREE.json').read_bytes());assert union['status']=='EXACT_JOINT_SOURCE_TREE_PRE_RUNTIME_QUALIFICATION'
expected_paths={r['path']:r['sha256'] for r in union['changed_paths']};assert len(expected_paths)==len(union['changed_paths'])
for n,d in expected_paths.items():assert h((R/n).read_bytes())==d
oldsd=json.loads((OLD/'sdist-wheel/SDIST-READBACK.json').read_bytes());oldwh=json.loads((OLD/'sdist-wheel/REPORT.json').read_bytes());assert oldsd['regular']==3487 and oldwh['wheel_members']==663
assert oldsd['archive']['sha256']=='a26f7777a4caad293be05bb0eee942b216843a56e8b0b764e3314ac5396e002d' and oldwh['wheel']['sha256']=='44b04d871aceb8b981d5f82d891cc9a507d526e55a0a268f7187c779fd8a933e'
# Exact new package source/resource paths frozen as part of reviewed union, not inferred from build.
new_selected=union['new_explicit_sdist_include_paths'];assert len(new_selected)==len(set(new_selected))
for n in new_selected:assert n in expected_paths and (R/n).is_file()
oldsm=oldsd['member_details'];oldwm=oldwh['wheel_members_detail'];assert all((R/n).is_file() for n,r in oldsm.items() if r.get('checkout_exact'));new_s=set(new_selected)-set(oldsm)
assert all(n in new_selected for n in new_s);assert all(n not in oldsm for n in new_selected),'explicit include list should describe only new source paths'
changed_s={n for n,r in oldsm.items() if (R/n).is_file() and h((R/n).read_bytes())!=r['sha256']}
changed_s.add('hia_core.egg-info/SOURCES.txt')
# Direct package Python/data resources, not experiment/corpus or historical manifests.
pd=tomllib.loads((R/'pyproject.toml').read_text())['tool']['setuptools']['package-data']['hepta'];assert len(pd)==len(set(pd))==42
old_source=ROOT/'hia-wave41-immutable-byte-author-joint-prep/source-index'
env={**os.environ,'GIT_INDEX_FILE':str(old_source),'GIT_NO_LAZY_FETCH':'1'}
old_pd=tomllib.loads(subprocess.check_output(['git','--git-dir='+str(G),'show',':pyproject.toml'],env=env).decode())['tool']['setuptools']['package-data']['hepta'];assert len(old_pd)==34 and pd[:34]==old_pd
assert len(set(pd)-set(old_pd))==8 and all('hepta/'+n in expected_paths for n in pd[34:])
new_w=set('hepta/'+n for n in pd[34:])|{n for n in new_s if n.startswith('hepta/') and n.endswith('.py')}
assert not (new_w & set(oldwm))
changed_w=set()
for n,r in oldwm.items():
 if n in {'hepta/'+q for q in pd}:f=R/n
 elif n.startswith('hepta/_data/'):f=R/n.removeprefix('hepta/_data/')
 elif n.startswith('hepta/'):f=R/n
 else:continue
 assert f.is_file(),n
 if h(f.read_bytes())!=r['sha256']:changed_w.add(n)
changed_w.add('hia_core-0.3.0.dist-info/RECORD')
contract=(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes();support=json.loads(contract)['source_identity']['files'];assert h(contract)==union['source_support_sha256'] and len(support)==union['source_support_pins']
members=set(oldsm)|new_s;present=set(support)&members
report={'status':'FROZEN_EXACT_PRE_BUILD_SOURCE_AND_PACKAGE_DELTA','source_tree':union['tree'],'source_support_sha256':h(contract),'source_support_pins':len(support),'old_direct_resource_count':34,'new_direct_resource_count':42,'original_agent_resources_unchanged':205,'exact_direct_resource_paths':pd,'current_default_changed':False,'changed_source_file_sha256':expected_paths,'expected_sdist_added_paths':sorted(new_s),'expected_sdist_changed_existing_paths':sorted(changed_s),'expected_sdist_members':len(members),'expected_sdist_support_present':len(present),'expected_sdist_support_missing':len(support)-len(present),'new_selected_developer_paths':sorted(new_s),'expected_wheel_added_paths':sorted(new_w),'expected_wheel_changed_existing_paths':sorted(changed_w),'expected_wheel_members':len(oldwm)+len(new_w),'actual_package_outputs_consulted':False}
(W/'EXPECTED-PACKAGE-DELTA.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in report.items() if k!='changed_source_file_sha256'},sort_keys=True))
