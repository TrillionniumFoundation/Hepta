"""Freeze a narrow distinct repaired source candidate. Never mutate W53."""
from pathlib import Path
import hashlib,json,os,shutil,stat,subprocess
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave57-residual-plan-compatibility-joint/source');G=ROOT/'hia-wave17-recovered/repo/.git';OLD=ROOT/'hia-wave53-joint-flat-native-author-package-prep'; donor=ROOT/'hia-wave57-residual-plan-observer-compatibility-prep'; delta=json.loads((donor/'DELTA.json').read_bytes()); fixed='hepta/hia_author_residual_expression_native.py';assert delta['path']==fixed and delta['source_sha256']=='8de81b49513945d71231b2b53fbb02fe3380272de1c37f6f673dc31d0c6f4fca'
h=lambda b:hashlib.sha256(b).hexdigest(); index=W/'source-index';assert not index.exists();shutil.copyfile(OLD/'source-index',index);env={**os.environ,'GIT_INDEX_FILE':str(index),'GIT_NO_LAZY_FETCH':'1'}
def git(*a):return subprocess.check_output(['git','--git-dir='+str(G),*a],env=env)
base='07445d74c6c08fa2f0f4766a092e488be4d767e8';assert git('write-tree','--missing-ok').decode().strip()==base
def rows():
 out={}
 for r in git('ls-files','-s','-z').split(b'\0'):
  if not r:continue
  meta,n=r.split(b'\t',1);m,oid,s=meta.decode().split();assert s=='0';out[os.fsdecode(n)]=(m,oid)
 return out
old=rows();actual={}
for d,dirs,files in os.walk(R,followlinks=False):
 for n in files+[n for n in dirs if (Path(d)/n).is_symlink()]:
  p=Path(d)/n;rel=p.relative_to(R).as_posix();mode=p.lstat().st_mode
  if stat.S_ISLNK(mode):b=os.fsencode(os.readlink(p));gm='120000'
  elif stat.S_ISREG(mode):b=p.read_bytes();gm='100755' if mode&0o100 else '100644'
  else:raise AssertionError((rel,mode))
  oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();actual[rel]=(gm,oid,h(b),len(b))
assert set(old)==set(actual) and len(actual)==10633
changed={n for n,x in actual.items() if old[n]!=x[:2]};allowed={fixed,'docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json','docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json','docs/HIA_SELFHOST_CORE_SUPPORT.json'};assert fixed in changed and 'docs/HIA_SELFHOST_CORE_SUPPORT.json' in changed and changed<=allowed,changed
assert actual[fixed][2]==delta['source_sha256'];assert h((Path('/tmp/hia-wave53-joint-flat-native-author-package/source')/fixed).read_bytes())==delta['base_sha256'];assert h((donor/'delta'/fixed).read_bytes())==delta['source_sha256']
items=[]
for n in sorted(changed):
 m,oid,sha,size=actual[n];p=R/n;assert m=='100644';assert git('hash-object','-w',str(p)).decode().strip()==oid;git('update-index','--add','--cacheinfo',f'{m},{oid},{n}');items.append({'path':n,'git_blob':oid,'sha256':sha,'bytes':size,'base_git_blob':old[n][1]})
assert rows()=={n:x[:2] for n,x in actual.items()}; tree=git('write-tree','--missing-ok').decode().strip();contract=(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes();support=json.loads(contract)['source_identity']['files'];assert len(support)==5557 and all(n in actual and actual[n][2]==sha for n,sha in support.items());assert actual['hepta/hia_agent_contract.py'][2]=='7a89735911e2756f13a81bdd75df5e839ae6e95632187a63dd7f8c3216118a16' and actual['setup.py'][2]=='e2920080a1716784a550888e7372b9a2b44b2fbe8838d87def10894f7460bd24'
rec={'status':'EXACT_W57_COMPATIBILITY_REPAIR_SOURCE_TREE_PRE_RUNTIME','base_tree':base,'tree':tree,'source_leaves':10633,'source_support_pins':5557,'source_support_sha256':h(contract),'all_actual_source_leaves_and_modes_exact':True,'changed_paths':items,'donor_delta_sha256':h((donor/'DELTA.json').read_bytes()),'first_W53_failures_retained':True,'current_runtime_qualified':False,'default_changed':False,'whole_native_delivery':False};(W/'FROZEN-REPAIR-SOURCE-TREE.json').write_text(json.dumps(rec,indent=2,sort_keys=True)+'\n')
ref=json.loads((OLD/'EXPECTED-PACKAGE-DELTA.json').read_bytes()); sd=json.loads((OLD/'sdist-wheel/SDIST-READBACK.json').read_bytes());wh=json.loads((OLD/'sdist-wheel/REPORT.json').read_bytes());sdchanged=sorted(changed&set(sd['member_details'])); wheelchanged=sorted({n for n in changed if n in wh['wheel_members_detail']}|{'hepta/_data/'+n for n in changed if 'hepta/_data/'+n in wh['wheel_members_detail']}|{'hia_core-0.3.0.dist-info/RECORD'});assert fixed in sdchanged and fixed in wheelchanged and 'docs/HIA_SELFHOST_CORE_SUPPORT.json' in sdchanged and 'hepta/_data/docs/HIA_SELFHOST_CORE_SUPPORT.json' in wheelchanged
expected={**ref,'source_tree':tree,'source_support_sha256':h(contract),'changed_source_file_sha256':{x['path']:x['sha256'] for x in items},'old_direct_resource_count':42,'new_direct_resource_count':42,'expected_sdist_added_paths':[],'expected_sdist_changed_existing_paths':sdchanged,'expected_wheel_added_paths':[],'expected_wheel_changed_existing_paths':wheelchanged,'actual_package_outputs_consulted':False};(W/'EXPECTED-PACKAGE-DELTA.json').write_text(json.dumps(expected,indent=2,sort_keys=True)+'\n');print(json.dumps(rec,sort_keys=True));print(json.dumps({'expected_sdist_changed':sdchanged,'expected_wheel_changed':wheelchanged},sort_keys=True))
