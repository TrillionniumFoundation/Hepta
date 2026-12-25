"""Independent exact tracked-tree and support-pin readback after all original author and routes finish."""
import hashlib,json,os,stat,subprocess
from pathlib import Path
W=Path(__file__).resolve().parent;ROOT=W.parent;R=Path('/tmp/hia-wave57-residual-plan-compatibility-joint/source');G=ROOT/'hia-wave17-recovered/repo/.git'
frozen=json.loads((W/'FROZEN-REPAIR-SOURCE-TREE.json').read_bytes());tree=frozen['tree'];support=frozen['source_support_sha256']
sha=lambda b:hashlib.sha256(b).hexdigest()
def git(*args):return subprocess.check_output(['git','--git-dir='+str(G),*args],env={**os.environ,'GIT_INDEX_FILE':str(W/'source-index'),'GIT_NO_LAZY_FETCH':'1'})
listed=git('ls-files','-s','-z').split(b'\0');rows={}
for record in listed:
 if not record:continue
 meta,path=record.split(b'\t',1);mode,oid,stage=meta.decode().split();name=os.fsdecode(path);assert stage=='0' and name not in rows;rows[name]=(mode,oid)
assert len(rows)==10633
assert git('write-tree','--missing-ok').decode().strip()==tree
actual={}
for d,dirs,files in os.walk(R,followlinks=False):
 for n in files+[n for n in dirs if (Path(d)/n).is_symlink()]:
  p=Path(d)/n;rel=p.relative_to(R).as_posix();s=p.lstat()
  if stat.S_ISLNK(s.st_mode):data=os.fsencode(os.readlink(p));mode='120000'
  elif stat.S_ISREG(s.st_mode):data=p.read_bytes();mode='100755' if s.st_mode&0o100 else '100644'
  else:raise AssertionError((rel,s.st_mode))
  oid=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
  actual[rel]=(mode,oid,sha(data),len(data))
missing=sorted(set(rows)-set(actual));extras=sorted(set(actual)-set(rows));wrong=sorted(n for n in set(rows)&set(actual) if rows[n]!=actual[n][:2])
contract=(R/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes();assert sha(contract)==support;files=json.loads(contract)['source_identity']['files'];assert len(files)==5557
if isinstance(files,dict):
 bad=sorted(n for n,h in files.items() if n not in actual or actual[n][2]!=h)
else:raise AssertionError('unexpected source identity type')
report={'status':'ACTUAL_FINAL_SOURCE_EXACT_PASS' if not (missing or extras or wrong or bad) else 'ACTUAL_FINAL_SOURCE_EXACT_REFUSAL','source_tree':tree,'all_source_leaves':len(rows),'all_support_pins':len(files),'source_support_sha256':support,'tracked_source_changed':bool(missing or wrong),'all_files_and_modes_exact':not (missing or extras or wrong or bad),'missing':missing,'wrong':wrong,'extra':{n:{'mode':actual[n][0],'git_blob':actual[n][1],'sha256':actual[n][2],'bytes':actual[n][3]} for n in extras},'wrong_support':bad}
print(json.dumps(report,indent=2));assert report['all_files_and_modes_exact']
