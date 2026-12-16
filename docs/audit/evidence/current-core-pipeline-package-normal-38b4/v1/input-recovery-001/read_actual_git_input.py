"""Stdlib data-only full source/index readback before the normal package author."""
from pathlib import Path
import base64,hashlib,json,os,shutil,stat,subprocess,time,traceback
ROOT=Path('/tmp/hia-current-core-pipeline-package-normal-001')
SOURCE=ROOT/'source'
OUT=ROOT/'input-recovery-001'
HEAD='5851ea5204d12190c0ca5df701148313b8c89951'
TREE='d49631cbd321252e44278184564a51c81e5e48e6'
RETAINED='d869ec9e0b24d858e50cf1d133604bcb1210e50b'
INDEX_PIN={'bytes':2358370,'sha256':'e399d3939f24882fd4b6227090a0100181587f10678f4a07b5cb303616faea93','git_blob':'3d7e1260053a03fae67d3bc21f821a36e453861a'}
def pin(raw):return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
def dump(value):return (json.dumps(value,indent=2,sort_keys=True,ensure_ascii=False)+'\n').encode()
def git(*args):return subprocess.run(['/usr/bin/git','-C',str(SOURCE),*args],stdin=subprocess.DEVNULL,capture_output=True,check=True,timeout=30).stdout
def rows(head):
 result=[]
 for item in git('ls-tree','-rlz','--full-tree',head).split(b'\0'):
  if not item:continue
  fields,path=item.split(b'\t',1);mode,kind,sha,size=fields.decode().split()
  assert kind=='blob' and mode in ('100644','100755')
  result.append({'mode':mode,'path':path.decode(),'sha':sha,'size':int(size),'type':kind})
 return sorted(result,key=lambda x:x['path'])
def physical(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def main():
 result={'status':'FAIL','source_head':HEAD,'source_tree':TREE,'product_calls':0,'project_imports':0}
 observed={};started=time.monotonic_ns()
 try:
  actual=git('rev-parse','HEAD','HEAD^{tree}').decode().splitlines();assert actual==[HEAD,TREE]
  source_rows=rows(HEAD);old_rows=rows(RETAINED)
  assert len(source_rows)==11446 and sum(x['size'] for x in source_rows)==713342496
  index={'bytes':713342496,'entries':source_rows,'files':11446,'schema':'hepta.pipeline-package-complete-git-input-index.v1','source_head':HEAD,'source_tree':TREE}
  index_raw=dump(index);assert pin(index_raw)==INDEX_PIN
  (OUT/'INPUT_TREE.json').write_bytes(index_raw)
  wanted={x['path'] for x in source_rows};actual_paths=set()
  for directory,dirs,files in os.walk(SOURCE,followlinks=False):
   if Path(directory)==SOURCE:dirs.remove('.git')
   for name in dirs:assert stat.S_ISDIR((Path(directory)/name).lstat().st_mode)
   for name in files:actual_paths.add((Path(directory)/name).relative_to(SOURCE).as_posix())
  assert actual_paths==wanted
  for row in source_rows:
   p=SOURCE/row['path'];s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
   raw=p.read_bytes();assert physical(s)==physical(p.lstat())
   identity=pin(raw);assert identity['git_blob']==row['sha'] and len(raw)==row['size']
   assert stat.S_IMODE(s.st_mode)==int(row['mode'][-3:],8)
   observed[row['path']]={**identity,'mode':stat.S_IMODE(s.st_mode),'physical':physical(s)}
  assert all(physical((SOURCE/p).lstat())==row['physical'] for p,row in observed.items())
  old={r['path']:r for r in old_rows};new={r['path']:r for r in source_rows}
  changed=sorted(p for p in old.keys()&new.keys() if (old[p]['mode'],old[p]['sha'])!=(new[p]['mode'],new[p]['sha']))
  removed=sorted(old.keys()-new.keys());added=sorted(new.keys()-old.keys())
  prior=sorted(set(changed)|set(removed));prior_bytes=sum(old[p]['size'] for p in prior)
  # This conservative preflight bound includes the larger complete index,
  # each base64 body and at least 500 extra ASCII bytes per prior row.
  bound=len(index_raw)+sum(4*((old[p]['size']+2)//3)+500+2*len(p) for p in prior)+65536
  assert bound<=64<<20
  assert b'PROFILE_PIN = None\n' in (SOURCE/'tools/hia_build_profile_current_package.py').read_bytes()
  for p in ['tests/fixtures/hia_build_profile_current_package_v1.json','tests/fixtures/hia_build_profile_current_package_history_v1.json.gz']:
   assert not (SOURCE/p).exists()
  assert git('status','--porcelain=v1','--untracked-files=all')==b''
  result.update(status='FULL_FIXED_GIT_SOURCE_READBACK_PASS',index=INDEX_PIN,source_files=len(source_rows),source_bytes=sum(r['size'] for r in source_rows),old_source_files=len(old_rows),domain={'changed':len(changed),'removed':len(removed),'added':len(added)},old_endpoint_count=len(prior),old_endpoint_bytes=prior_bytes,conservative_raw_history_bound=bound,raw_history_bound_is_exact=False,original_raw_history_cap=64<<20,all_actual_source_bytes_modes_match_fixed_git=True,all_physical_unchanged=True,free_bytes_after=shutil.disk_usage(ROOT).free)
 except BaseException:result['exception']=traceback.format_exc()
 finally:
  data=dump(observed);(OUT/'PHYSICAL_SOURCE_PREFLIGHT.json').write_bytes(data)
  result['physical_inventory']=pin(data);result['elapsed_ns']=time.monotonic_ns()-started
  (OUT/'SOURCE_PREFLIGHT.json').write_bytes(dump(result))
 print(json.dumps(result,sort_keys=True),flush=True)
 return 0 if result['status']=='FULL_FIXED_GIT_SOURCE_READBACK_PASS' else 1
if __name__=='__main__':raise SystemExit(main())
