"""Read the fixed source Git, generated originals, and complete current bytes."""
from pathlib import Path
import base64,gzip,hashlib,json,os,shutil,stat,subprocess,time,traceback
ROOT=Path(__file__).resolve().parent
SOURCE=ROOT/'source'
OUT=ROOT/'input-recovery-001'
ORIGINAL=Path('/tmp/runtime-private-header-normal1919-result-49834292719')
HEAD='33ef0d377ebc55139013836de906d718ae2c94f9'
TREE='2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a'
BASE='d869ec9e0b24d858e50cf1d133604bcb1210e50b'

def identity(raw,kind='blob'):
 return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pin(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=identity(raw))
def canonical(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def save(p,v):p.write_bytes(canonical(v))
def git(*args):return subprocess.run(['/usr/bin/git','-C',str(SOURCE),*args],capture_output=True,check=True,timeout=30).stdout
def rows(head):
 result=[]
 for item in git('ls-tree','-rzl','--full-tree',head).split(b'\0'):
  if item:
   fields,name=item.split(b'\t',1);mode,kind,sha,size=fields.decode().split()
   assert kind=='blob' and mode in ('100644','100755')
   result.append(dict(path=name.decode(),mode=mode,type=kind,sha=sha,size=int(size)))
 return sorted(result,key=lambda r:r['path'])
def tree(rows):
 root={}
 for row in rows:
  parts=row['path'].split('/');node=root
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1] not in node;node[parts[-1]]=(row['mode'],row['sha'])
 def walk(node):
  values=[]
  for name,value in node.items():
   if isinstance(value,dict):mode,sha='40000',walk(value);key=name.encode()+b'/'
   else:mode,sha=value;key=name.encode()
   values.append((key,mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
  return identity(b''.join(v for _,v in sorted(values)),'tree')
 return walk(root)
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]

def main():
 report=dict(schema='hepta.private-header-package-source-preflight.v1',status='FAIL',project_imports=0,product_calls=0)
 physical={};started=time.monotonic_ns()
 try:
  assert git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines()==[HEAD,TREE]
  assert git('status','--porcelain')==b''
  current=rows(HEAD);old=rows(BASE)
  assert len(current)==11463 and sum(r['size'] for r in current)==714015979
  assert tree(current)==TREE and tree(old)=='5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
  original_after=json.loads((ORIGINAL/'SOURCE_AFTER_ROWS.json').read_bytes())
  expected=sorted([dict(path=r['path'],mode=r['mode'],type='blob',sha=r['git_blob'],size=r['bytes']) for r in original_after],key=lambda r:r['path'])
  assert expected==current
  delta=json.loads((ORIGINAL/'SOURCE_CHANGED.json').read_bytes())
  assert delta['before_tree']=='74bf6f836d1ea6b94f4cef349d5264c8f8bd14ac' and delta['after_tree']==TREE
  assert len(delta['changes'])==14
  for r in delta['changes']:
   raw=(ORIGINAL/'generated'/r['path']).read_bytes();p=pin(raw)
   assert all(p[k]==r['after'][k] for k in ('bytes','sha256','git_blob'))
  actual_names=[]
  for directory,dirs,names in os.walk(SOURCE,followlinks=False):
   if Path(directory)==SOURCE:dirs.remove('.git')
   for name in dirs:assert stat.S_ISDIR((Path(directory)/name).lstat().st_mode)
   for name in names:actual_names.append((Path(directory)/name).relative_to(SOURCE).as_posix())
  assert sorted(actual_names)==[r['path'] for r in current]
  for r in current:
   p=SOURCE/r['path'];s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
   raw=p.read_bytes();assert stamp(s)==stamp(p.lstat()) and len(raw)==s.st_size
   assert len(raw)==r['size'] and identity(raw)==r['sha'] and stat.S_IMODE(s.st_mode)==int(r['mode'][-3:],8),r['path']
   physical[r['path']]={**pin(raw),'mode':stat.S_IMODE(s.st_mode),'physical':stamp(s)}
  index=dict(schema='hepta.private-header-pipeline-package-complete-git-input-index.v1',source_head=HEAD,source_tree=TREE,
             files=len(current),bytes=sum(r['size'] for r in current),entries=current)
  save(OUT/'INPUT_TREE.json',index)
  save(OUT/'SOURCE_DELTA.json',delta)
  raw=canonical(physical);(OUT/'PHYSICAL_SOURCE_PREFLIGHT.json.gz').write_bytes(gzip.compress(raw,mtime=0))
  report.update(input_index=pin((OUT/'INPUT_TREE.json').read_bytes()),source_delta=pin((OUT/'SOURCE_DELTA.json').read_bytes()),
                physical_raw=pin(raw),physical_gzip=pin((OUT/'PHYSICAL_SOURCE_PREFLIGHT.json.gz').read_bytes()))
  cm={r['path']:r for r in current};om={r['path']:r for r in old}
  endpoints=[n for n in om if n not in cm or (om[n]['sha'],om[n]['mode'])!=(cm[n]['sha'],cm[n]['mode'])]
  commit=git('cat-file','commit',HEAD);assert identity(commit,'commit')==HEAD
  record=dict(head=HEAD,tree=TREE,entries={r['path']:dict(mode=r['mode'],kind='blob',blob=r['sha']) for r in current},commit_base64=base64.b64encode(commit).decode())
  skeleton=dict(schema='hepta.hia.build-profile-current-package.v1.history',current_git=record,
                prior_buffers={n:dict(base64='',bytes=om[n]['size'],sha256='0'*64,git_blob=om[n]['sha']) for n in endpoints})
  history_size=len(canonical(skeleton))+sum(4*((om[n]['size']+2)//3) for n in endpoints)
  assert history_size<=67108864
  reader=(SOURCE/'tools/hia_build_profile_current_package.py').read_bytes()
  assert reader.count(b'\nPROFILE_PIN = None\n')==1
  assert not (SOURCE/'tests/fixtures/hia_build_profile_current_package_v1.json').exists()
  assert not (SOURCE/'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz').exists()
  assert shutil.disk_usage(ROOT).free>=384*1024*1024
  report.update(status='FIXED_INPUT_COMPLETE_READ_PASS',source_head=HEAD,source_tree=TREE,files=len(current),bytes=index['bytes'],
    original_normal_run=49834292719,generated_files=14,unchanged_other_files=11449,
    source_commit=pin(commit),old_endpoint_count=len(endpoints),old_endpoint_bytes=sum(om[n]['size'] for n in endpoints),
    history_raw_expected_bytes=history_size,history_original_cap_bytes=67108864,
    history_size_from_encoding_lengths_only=True,history_bytes_not_generated=True,
    fresh_physical_observation=True,old_qualification_inherited=False,free_bytes=shutil.disk_usage(ROOT).free)
 except BaseException:report['exception']=traceback.format_exc()
 finally:
  report['wall_ns']=time.monotonic_ns()-started;save(OUT/'SOURCE_PREFLIGHT.json',report);print(json.dumps(report,sort_keys=True))
 return 0 if report['status']=='FIXED_INPUT_COMPLETE_READ_PASS' else 1
if __name__=='__main__':raise SystemExit(main())
