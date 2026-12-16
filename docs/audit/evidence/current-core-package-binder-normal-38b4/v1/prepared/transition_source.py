"""Transition only six fixed paths from retained 15cb content to d241 input.
This restores exact public Git bytes and never runs a project module or product.
"""
from pathlib import Path
import os,stat,json,hashlib,subprocess,time,traceback
ROOT=Path('/tmp/hia-current-core-package-binder-normal-001')
SOURCE=Path('/tmp/hia-current-core-package-domain-001/checkout')
RECOVERY=ROOT/'input-recovery-001'
OLD=Path('/workspace/scratch/38b49c2e4241/platform-38b4/current-core-package-normal-001')
OUT=ROOT/'source-transition-001'
HEAD='d241027c698f06225dbbc3f788a2546f2bdd2073'
TREE='c2f78bac9cb02d62d2d21af184a29df1968a8c4e'
OLD_HEAD='e9ea19974eaf98f2837f21970270e56ac69a416f'
CHANGED={
'docs/HIA_WORKER_RELEASE_SUBJECT_V1.md',
'tests/test_hia_worker_release_subject.py',
'tools/bind_hia_installed_worker_provider.py',
'tools/hia_build_profile_current_package.py',
'tests/fixtures/hia_build_profile_current_package_v1.json',
'tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'}
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def stamp(s):
 return {'device':s.st_dev,'inode':s.st_ino,'mode':stat.S_IMODE(s.st_mode),'uid':s.st_uid,'gid':s.st_gid,'nlink':s.st_nlink,'bytes':s.st_size,'mtime_ns':s.st_mtime_ns,'ctime_ns':s.st_ctime_ns}
def read(path):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  s=os.fstat(fd);assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
  parts=[]
  while True:
   raw=os.read(fd,1048576)
   if not raw:break
   parts.append(raw)
  raw=b''.join(parts)
  assert stamp(s)==stamp(os.fstat(fd))==stamp(path.lstat())
  return raw,{**pin(raw),**stamp(s)}
 finally:os.close(fd)
def save(path,value):
 raw=(json.dumps(value,indent=2,sort_keys=True)+'\n').encode()
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
 try:
  view=memoryview(raw)
  while view:
   n=os.write(fd,view);assert n>0;view=view[n:]
  os.fsync(fd)
 finally:os.close(fd)
 return pin(raw)
def snap():
 files,errors={},{}
 def walk_error(e):errors[str(e.filename)]=repr(e)
 for directory,dirs,names in os.walk(SOURCE,followlinks=False,onerror=walk_error):
  if Path(directory)==SOURCE and '.git' in dirs:dirs.remove('.git')
  for n in list(dirs):
   p=Path(directory)/n
   try:assert stat.S_ISDIR(p.lstat().st_mode)
   except BaseException:errors[p.relative_to(SOURCE).as_posix()]=traceback.format_exc();dirs.remove(n)
  for n in names:
   p=Path(directory)/n
   try:files[p.relative_to(SOURCE).as_posix()]=read(p)[1]
   except BaseException:errors[p.relative_to(SOURCE).as_posix()]=traceback.format_exc()
 return {'files':files,'errors':errors}
def require_map(observed,index):
 assert not observed['errors'],observed['errors']
 expected={x['path']:x for x in index['entries']}
 assert set(observed['files'])==set(expected)
 for name,row in expected.items():
  r=observed['files'][name]
  assert (r['git_blob'],r['bytes'],r['mode'])==(row['sha'],row['size'],int(row['mode'][-3:],8)),name
def git(args,input=None,check=True):
 r=subprocess.run(['git',*args],cwd=SOURCE,input=input,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=30)
 if check:assert r.returncode==0,(args,r.returncode,r.stderr.decode(errors='replace'))
 return r
def git_trees(entries):
 top={}
 for row in entries:
  cur=top;parts=row['path'].split('/')
  for component in parts[:-1]:cur=cur.setdefault(component,{})
  cur[parts[-1]]=(row['mode'],row['sha'])
 records=[]
 def rec(cur):
  data=b''
  for name,value in sorted(cur.items(),key=lambda item:item[0].encode()+(b'/' if type(item[1]) is dict else b'')):
   mode,sha=('40000',rec(value)) if type(value) is dict else value
   data+=mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)
  expected=hashlib.sha1(b'tree '+str(len(data)).encode()+b'\0'+data).hexdigest()
  got=git(['hash-object','-w','-t','tree','--stdin'],data).stdout.decode().strip();assert got==expected
  records.append({'sha':expected,'bytes':len(data)})
  return expected
 result=rec(top)
 return result,records
def main():
 OUT.mkdir(exist_ok=False);report={'schema':'hepta.exact-source-transition.v1','status':'RUNNING','source_input':HEAD,'source_tree':TREE,'previous_content_source':'15cb0b810d486a7ce7db404d99159450d35dec4a','normal_author_started':False,'project_imports':0,'native_vm_installed_worker_executions':0,'retained_originals_root':str(OLD/'normal-author-001'),'prior_qualification_transferred':False,'git_fetch_original_status':'exit130 SSL EOF after explicit interrupt; no product run'}
 started=time.monotonic_ns()
 try:
  free=os.statvfs('/tmp').f_bavail*os.statvfs('/tmp').f_frsize;assert free>=96*1024*1024
  report['tmp_free_before']=free
  assert git(['rev-parse','HEAD']).stdout.decode().strip()==OLD_HEAD
  assert git(['symbolic-ref','-q','HEAD'],check=False).returncode==1,'expected isolated detached HEAD'
  old_index=json.loads((RECOVERY/'PREVIOUS_GENERATED_TREE.json').read_bytes())
  new_index=json.loads((RECOVERY/'INPUT_TREE.json').read_bytes())
  assert old_index['tree']=='3a109c931f52cb750da3502a33966f048e1415f9' and new_index['tree']==TREE
  before=snap();save(OUT/'SOURCE_BEFORE.json',before);require_map(before,old_index)
  expected={x['path']:x for x in new_index['entries']}
  old_expected={x['path']:x for x in old_index['entries']}
  delta={x for x in expected.keys()|old_expected.keys() if expected.get(x)!=old_expected.get(x)}
  assert delta==CHANGED
  original_index=json.loads((OLD/'publication-data/ORIGINAL_FILES.json').read_bytes())
  original_before={}
  for row in original_index['members']:
   raw,item=read(OLD/'normal-author-001'/row['path'])
   assert {k:item[k] for k in ('bytes','sha256','git_blob')}=={k:row[k] for k in ('bytes','sha256','git_blob')}
   original_before[row['path']]=item
  save(OUT/'ORIGINALS_BEFORE.json',original_before)
  for name in sorted(CHANGED):
   raw,item=read(SOURCE/name);assert item==before['files'][name]
   if name.startswith('tools/hia_build_profile_current_package.py') or '/hia_build_profile_current_package_' in name:
    original_path=OLD/'normal-author-001/outputs'/name
    assert read(original_path)[0]==raw
   else:
    retained=OUT/'previous'/name;retained.parent.mkdir(parents=True,exist_ok=True);retained.write_bytes(raw)
  staged={}
  for name in sorted(CHANGED & expected.keys()):
   raw,item=read(RECOVERY/'blobs'/name);row=expected[name]
   assert item['bytes']==row['size'] and item['git_blob']==row['sha']
   assert git(['hash-object','-w','--stdin'],raw).stdout.decode().strip()==row['sha']
   staged[name]=raw
  batch=b''.join((r['sha']+'\n').encode() for r in new_index['entries'])
  lines=git(['cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)'],batch).stdout.decode().splitlines()
  assert len(lines)==len(new_index['entries'])
  for row,line in zip(new_index['entries'],lines,strict=True):assert line==row['sha']+' blob '+str(row['size']),row['path']
  root,trees=git_trees(new_index['entries']);assert root==TREE
  commit_raw=(RECOVERY/'commit.raw').read_bytes()
  assert hashlib.sha1(b'commit '+str(len(commit_raw)).encode()+b'\0'+commit_raw).hexdigest()==HEAD
  assert git(['hash-object','-w','-t','commit','--stdin'],commit_raw).stdout.decode().strip()==HEAD
  assert git(['cat-file','commit',HEAD]).stdout==commit_raw
  assert git(['rev-parse',HEAD+'^{tree}']).stdout.decode().strip()==TREE
  report['recovered_git_trees']=trees;report['complete_blob_inventory']=len(lines);report['raw_commit']=pin(commit_raw)
  for name in sorted(CHANGED):
   path=SOURCE/name;raw,item=read(path);assert item==before['files'][name]
   if name in staged:
    temp=path.with_name(path.name+'.d241-transition-tmp')
    fd=os.open(temp,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o644)
    try:
     view=memoryview(staged[name])
     while view:
      n=os.write(fd,view);assert n>0;view=view[n:]
     os.fsync(fd)
    finally:os.close(fd)
    assert read(temp)[0]==staged[name]
    os.replace(temp,path)
   else:path.unlink()
   fd=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
   try:os.fsync(fd)
   finally:os.close(fd)
  git(['read-tree',HEAD])
  git(['update-ref','--no-deref','HEAD',HEAD,OLD_HEAD])
  assert git(['rev-parse','HEAD','HEAD^{tree}']).stdout.decode().splitlines()==[HEAD,TREE]
  assert git(['status','--porcelain=v1','--untracked-files=all']).stdout==b''
  after=snap();save(OUT/'SOURCE_AFTER.json',after);require_map(after,new_index)
  actual_changed=sorted(x for x in before['files'].keys()|after['files'].keys() if before['files'].get(x)!=after['files'].get(x));assert set(actual_changed)==CHANGED
  original_after={row['path']:read(OLD/'normal-author-001'/row['path'])[1] for row in original_index['members']}
  save(OUT/'ORIGINALS_AFTER.json',original_after);assert original_after==original_before
  report.update(status='PASS',actual_changed=actual_changed,source_files=len(after['files']),source_bytes=sum(x['bytes'] for x in after['files'].values()),all_other_source_content_and_physical_same=True,original_twenty_content_and_physical_same=True,new_head_actual=HEAD,new_tree_actual=TREE)
 except BaseException:
  report['status']='FAIL';report['exception']=traceback.format_exc()
  try:save(OUT/'SOURCE_AFTER_FAILURE.json',snap())
  except BaseException:report['after_failure_error']=traceback.format_exc()
 finally:
  report['wall_ns']=time.monotonic_ns()-started;report['tmp_free_after']=os.statvfs('/tmp').f_bavail*os.statvfs('/tmp').f_frsize
  save(OUT/'RESULT.json',report)
  print(json.dumps({k:v for k,v in report.items() if k!='recovered_git_trees'},sort_keys=True))
 return 0 if report['status']=='PASS' else 1
if __name__=='__main__':raise SystemExit(main())
