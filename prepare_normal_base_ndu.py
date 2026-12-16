"""Prepare a private full Git inventory for the bounded NDU package observer."""
from pathlib import Path
import hashlib, json, os, stat, subprocess, sys
HEAD = "5a624b9a50498f0cab64b102f21e18c034012fb7"
TREE = "d907038a8da49694e9ea4b1512e23c5765739827"
COUNT = 11353
TOTAL = 722503442
ROOT = Path(os.environ['HIA_PACKAGE_OBSERVATION_ROOT']).absolute()
SOURCE = Path(os.environ['HIA_PACKAGE_SOURCE']).absolute()
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def main():
 assert type(HEAD) is str and len(HEAD)==40 and type(TREE) is str and len(TREE)==40, 'unbound source'
 assert type(COUNT) is int and COUNT>0 and type(TOTAL) is int and TOTAL>0, 'unbound extent'
 assert not ROOT.exists()
 ROOT.mkdir(mode=0o700);(ROOT/'tmp').mkdir(mode=0o700)
 env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}
 def git(*args):
  return subprocess.run(['/usr/bin/git','--no-replace-objects','-C',str(SOURCE),*args],env=env,check=True,capture_output=True,timeout=30).stdout
 assert git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE]
 assert git('status','--porcelain=v1')==b'' and git('ls-files','--others','-z')==b''
 rows=[]
 for entry in git('ls-tree','-r','-l','-z','--full-tree',HEAD).split(b'\0'):
  if not entry:continue
  metadata,name=entry.split(b'\t',1);mode,kind,sha,size=metadata.decode('ascii').split()
  name=name.decode('utf-8')
  assert kind=='blob' and mode in ('100644','100755')
  assert not Path(name).is_absolute() and '..' not in Path(name).parts and str(Path(name))==name
  rows.append({'path':name,'mode':mode,'type':kind,'sha':sha,'size':int(size)})
 assert len(rows)==COUNT and len({r['path'] for r in rows})==COUNT and sum(r['size'] for r in rows)==TOTAL
 raw=(json.dumps({'source_head':HEAD,'source_tree':TREE,'entries':rows},sort_keys=True,indent=2)+'\n').encode()
 (ROOT/'INPUT_TREE.json').write_bytes(raw)
 evidence={'schema':'hepta.audit.current-base-ndu-package-preflight.v1','status':'SOURCE_INVENTORY_READY',
  'source_head':HEAD,'source_tree':TREE,'source_files':COUNT,'source_bytes':TOTAL,'input_tree':pin(raw),
  'python':sys.version,'runtime':dict(zip(('sysname','nodename','release','version','machine'),os.uname())),
  'runner':{k:os.environ.get(k) for k in ('GITHUB_RUN_ID','GITHUB_RUN_ATTEMPT','GITHUB_SHA','GITHUB_JOB','RUNNER_OS','RUNNER_ARCH')},
  'native_constructor_replayed':False,'product_executed':False}
 (ROOT/'PREFLIGHT.json').write_text(json.dumps(evidence,sort_keys=True,indent=2)+'\n')
 print(json.dumps(evidence,sort_keys=True))
if __name__=='__main__':main()
