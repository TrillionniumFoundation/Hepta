"""Independently freeze exact W53 common source after reviewed additive donor union and original derived tools."""
from pathlib import Path
import hashlib,json,os,shutil,stat,subprocess
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave53-joint-flat-native-author-package/source');G=ROOT/'hia-wave17-recovered/repo/.git';OLD=ROOT/'hia-wave41-immutable-byte-author-joint-prep'
proposal=json.loads((W/'REVIEWED-JOINT-UNION.json').read_bytes());assert proposal['status']=='REVIEWED_EXACT_SOURCE_UNION_FOR_FREEZE'
h=lambda b:hashlib.sha256(b).hexdigest()
index=W/'source-index';assert not index.exists();shutil.copyfile(OLD/'source-index',index)
env={**os.environ,'GIT_INDEX_FILE':str(index),'GIT_NO_LAZY_FETCH':'1'}
def git(*a):return subprocess.check_output(['git','--git-dir='+str(G),*a],env=env)
assert git('write-tree','--missing-ok').decode().strip()=='6e8abc278df6a687f5867f3125dba4bfe66153e5'
def rows():
 out={}
 for r in git('ls-files','-s','-z').split(b'\0'):
  if not r:continue
  meta,n=r.split(b'\t',1);mode,oid,s=meta.decode().split();assert s=='0';out[os.fsdecode(n)]=(mode,oid)
 return out
old=rows();changes=proposal['changed_source_paths'];assert len(changes)==len({r['path'] for r in changes})
actual={}
for d,dirs,files in os.walk(R,followlinks=False):
 for n in files+[n for n in dirs if (Path(d)/n).is_symlink()]:
  p=Path(d)/n;name=p.relative_to(R).as_posix();mode=p.lstat().st_mode
  if stat.S_ISLNK(mode):b=os.fsencode(os.readlink(p));gm='120000'
  elif stat.S_ISREG(mode):b=p.read_bytes();gm='100755' if mode&0o100 else '100644'
  else:raise AssertionError((name,mode))
  oid=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest();actual[name]=(gm,oid,h(b),len(b))
missing=set(old)-set(actual);assert not missing,missing
different={n for n,a in actual.items() if old.get(n)!=a[:2]}
allowed={r['path'] for r in changes}|{'docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json','docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json','docs/HIA_SELFHOST_CORE_SUPPORT.json'}
assert different<=allowed,(different-allowed)
for r in changes:
 n=r['path'];assert n in actual and actual[n][2]==r['sha256'],n
 assert old.get(n,(None,None))[1]==r['base_git_blob'],n
 assert n in different,n
out=[]
for n in sorted(different):
 m,oid,d,size=actual[n];p=R/n;assert m=='100644'
 assert git('hash-object','-w',str(p)).decode().strip()==oid
 git('update-index','--add','--cacheinfo',f'{m},{oid},{n}')
 out.append({'path':n,'git_blob':oid,'sha256':d,'bytes':size,'base_git_blob':old.get(n,(None,None))[1]})
assert {n:r[:2] for n,r in actual.items()}==rows()
tree=git('write-tree','--missing-ok').decode().strip()
contract=(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes();support=json.loads(contract)['source_identity']['files'];assert all(n in actual and actual[n][2]==d for n,d in support.items())
assert actual['hepta/hia_agent_contract.py'][2]=='7a89735911e2756f13a81bdd75df5e839ae6e95632187a63dd7f8c3216118a16' and actual['setup.py'][2]=='e2920080a1716784a550888e7372b9a2b44b2fbe8838d87def10894f7460bd24'
result={'status':'EXACT_JOINT_SOURCE_TREE_PRE_RUNTIME_QUALIFICATION','base_tree':'6e8abc278df6a687f5867f3125dba4bfe66153e5','tree':tree,'source_leaves':len(actual),'source_support_pins':len(support),'source_support_sha256':h(contract),'all_actual_source_leaves_and_modes_exact':True,'changed_paths':out,'new_explicit_sdist_include_paths':proposal['new_explicit_sdist_include_paths'],'reviewed_source_union_sha256':h((W/'REVIEWED-JOINT-UNION.json').read_bytes()),'current_runtime_qualified':False,'default_changed':False,'whole_native_delivery':False}
(W/'FROZEN-JOINT-SOURCE-TREE.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('changed_paths','new_explicit_sdist_include_paths')},sort_keys=True))
