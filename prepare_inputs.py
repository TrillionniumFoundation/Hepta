"""Materialize the fixed data index and observe the four-file runner; no project imports."""
from pathlib import Path, PurePosixPath
import argparse,gzip,hashlib,json,os,stat,subprocess,traceback

HEAD = '8c1110bf213b781b6104ce942bcfaf3d8981448a'
TREE = 'd84dc364740f51810fcff02592fd512474bb36d1'
FILES = 11493
SOURCE_BYTES = 714664222
INDEX_PIN = {'bytes': 2114974,
 'git_blob': '8326cbfe266bad9f388185f183b0bab6dc1440d0',
 'sha256': 'ccce2c93fa087d1d41b9b9228f712b5c37fa7a1b90d1d9755a1322fa30a54479'}
PACKED_PIN = {'bytes': 442208,
 'git_blob': '1637cf9c1ee0043ea4ae2b363753679b07e104b8',
 'sha256': '767acccd17668715f4d0918fbb979d628b1cbcb4da388e3aadf312a91483eb08'}
RETAINED_HEAD='d869ec9e0b24d858e50cf1d133604bcb1210e50b'
RETAINED_TREE='5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
WORKFLOW='.github/workflows/hia-current-emit64-package.yml'
RUNNER_NAMES=(WORKFLOW,'observe_normal.py','prepare_inputs.py','INPUT_TREE.json.gz')

def require(value,message):
 if not value:raise ValueError(message)

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def ordinary(path):
 require(path.is_absolute() and not any(p.is_symlink() for p in (path,*path.parents)),'symlink data path')
 before=path.lstat();require(stat.S_ISREG(before.st_mode) and before.st_nlink==1,'nonordinary data file')
 fields=('st_dev','st_ino','st_mode','st_size','st_nlink','st_mtime_ns','st_ctime_ns')
 raw=path.read_bytes();after=path.lstat()
 require(all(getattr(before,k)==getattr(after,k) for k in fields) and len(raw)==before.st_size,'data changed while read')
 return raw,{'pin':pin(raw),'physical':{k:getattr(before,k) for k in fields}}

def git(directory,*args):
 p=subprocess.run(['git','-C',str(directory),*args],stdin=subprocess.DEVNULL,capture_output=True,timeout=30)
 require(p.returncode==0,'Git data query failed: '+p.stderr.decode('utf-8','replace'))
 return p.stdout

def merkle(entries):
 root={}
 for r in entries:
  require(set(r)=={'path','sha','size','mode'} and r['mode'] in ('100644','100755'),'index entry shape')
  path=r['path'];require(not path.startswith('/') and all(p not in ('','.','..') for p in path.split('/')),'index relative path')
  require(type(r['size']) is int and r['size']>=0 and len(r['sha'])==40,'index extent/hash')
  at=root
  for p in PurePosixPath(path).parts[:-1]:
   at=at.setdefault(p,{});require(type(at) is dict,'index path conflict')
  leaf=PurePosixPath(path).name;require(leaf not in at,'duplicate index entry');at[leaf]=(r['mode'],r['sha'])
 def tree(node):
  raw=bytearray()
  for name,value in sorted(node.items(),key=lambda p:(p[0]+('/' if isinstance(p[1],dict) else '')).encode()):
   mode,sha=('40000',tree(value)) if isinstance(value,dict) else value
   raw.extend(mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha))
  return hashlib.sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 return tree(root)

def snapshot(audit):
 head=git(audit,'rev-parse','HEAD').decode().strip()
 require(head==os.environ['GITHUB_SHA'],'runner checkout does not match actual workflow commit')
 entries=[];records={}
 for row in git(audit,'ls-tree','-rz','--full-tree','HEAD').split(b'\0'):
  if not row:continue
  meta,name=row.split(b'\t',1);mode,kind,sha=meta.decode().split();name=name.decode()
  require(name in RUNNER_NAMES and kind=='blob' and mode=='100644','unexpected runner member')
  raw,record=ordinary(audit/name);require(record['pin']['git_blob']==sha and stat.S_IMODE(record['physical']['st_mode'])==0o644,'runner full source differs')
  records[name]=record;entries.append({'path':name,'mode':mode,'sha':sha,'size':len(raw)})
 require(set(records)==set(RUNNER_NAMES),'complete four-file runner')
 tree=git(audit,'rev-parse','HEAD^{tree}').decode().strip();require(merkle(entries)==tree,'runner independent tree')
 require(git(audit,'status','--porcelain','--untracked-files=all')==b'','runner source modified')
 return {'head':head,'tree':tree,'files':records}

def save(path,value):
 with path.open('x') as stream:stream.write(json.dumps(value,indent=2,sort_keys=True)+'\n')

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');args=parser.parse_args()
 root=Path(os.environ['HIA_CORE_PACKAGE_NORMAL_OBSERVATION_ROOT']).absolute();source=Path(os.environ['HIA_CORE_PACKAGE_NORMAL_SOURCE']).absolute();audit=Path(__file__).resolve().parent
 require(not any(p.is_symlink() for p in (root,root.parent,*root.parent.parents)),'nonordinary result path')
 if not args.check:root.mkdir(mode=0o700,exist_ok=False)
 report={'status':'FAIL','schema':'hepta.audit.emit64-package-index-transport.v1','check':args.check,'project_imports':0,'native_calls':0,'historical_code_executed':False}
 try:
  current=snapshot(audit)
  packed,packed_record=ordinary(audit/'INPUT_TREE.json.gz');require(packed_record['pin']==PACKED_PIN,'whole compressed index differs')
  raw=gzip.decompress(packed);require(pin(raw)==INDEX_PIN,'whole decompressed index differs')
  index=json.loads(raw);require(set(index)=={'schema','head','tree','entries'} and index['schema']=='hepta.audit.fixed-normal-package-input-tree.v1' and index['head']==HEAD and index['tree']==TREE,'fixed index provenance')
  entries=index['entries'];require(len(entries)==FILES and [r['path'] for r in entries]==sorted({r['path'] for r in entries}) and sum(r['size'] for r in entries)==SOURCE_BYTES and merkle(entries)==TREE,'entire original input index/Merkle')
  require(git(source,'rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE],'actual source checkout identity')
  old_commit=git(source,'cat-file','commit',RETAINED_HEAD)
  require(hashlib.sha1(b'commit '+str(len(old_commit)).encode()+b'\0'+old_commit).hexdigest()==RETAINED_HEAD and old_commit.split(b'\n',1)[0]==b'tree '+RETAINED_TREE.encode(),'fixed retained Git data endpoint')
  target=root/'input-recovery-001'/'INPUT_TREE.json'
  if args.check:
   before=json.loads((root/'RUNNER_BEFORE.json').read_bytes());require(current==before,'runner physical/content changed during normal observation')
   actual,record=ordinary(target);require(actual==raw,'materialized input index changed')
   initial=json.loads((root/'INPUT_DATA_BEFORE.json').read_bytes());require(record==initial['index'],'input index physical/content changed')
   save(root/'RUNNER_AFTER.json',current)
  else:
   require(git(source,'status','--porcelain','--untracked-files=all')==b'','original source checkout is not clean')
   target.parent.mkdir(mode=0o700)
   with target.open('xb') as stream:stream.write(raw)
   target.chmod(0o600);actual,record=ordinary(target);require(actual==raw,'index materialization differs')
   save(root/'RUNNER_BEFORE.json',current);save(root/'INPUT_DATA_BEFORE.json',{'index':record,'packed':packed_record,'retained_commit':{'head':RETAINED_HEAD,'tree':RETAINED_TREE,'bytes':len(old_commit),'sha256':hashlib.sha256(old_commit).hexdigest()}})
   originals=root/'runner';originals.mkdir(mode=0o700)
   for name in RUNNER_NAMES:
    q=originals/name;q.parent.mkdir(mode=0o700,parents=True,exist_ok=True);q.write_bytes(ordinary(audit/name)[0]);q.chmod(0o600)
  report.update(status='PASS',source_head=HEAD,source_tree=TREE,source_files=FILES,source_bytes=SOURCE_BYTES,index=INDEX_PIN,index_gzip=PACKED_PIN,runner=current,retained_data_head=RETAINED_HEAD)
 except BaseException:report['error']=traceback.format_exc()
 finally:
  save(root/('INPUT_DATA_AFTER_RESULT.json' if args.check else 'INPUT_DATA_BEFORE_RESULT.json'),report)
  print(json.dumps({k:report[k] for k in ('status','check','source_head','source_tree','error') if k in report},sort_keys=True))
 return 0 if report['status']=='PASS' else 1

if __name__=='__main__':raise SystemExit(main())
