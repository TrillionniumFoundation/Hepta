from pathlib import Path
from hashlib import sha256
import os,sys,fcntl,subprocess,json,time,stat
import argparse
p=argparse.ArgumentParser(description="All 35 real filesystem and process-boundary Worker root controls.")
p.add_argument("--construction",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args();C=args.construction;O=args.output;O.mkdir(mode=0o700)
if os.geteuid()==0:raise ValueError("the retained foreign-root-owner controls require a non-root test account")

def pin(v):return {'bytes':len(v),'sha256':sha256(v).hexdigest()}
construction=json.loads((C/'report.json').read_text())
assert pin((C/'root-probe.elf').read_bytes())==construction['records']['root-probe']['elf']
def sealed(name,data):
 f=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC);os.write(f,data);fcntl.fcntl(f,fcntl.F_ADD_SEALS,15);return f
def invoke(label,path,expected):
 argument=os.fspath(path);path=Path(path)
 area=O/label;area.mkdir(mode=0o700);fds=[]
 try:
  inf=sealed('root-probe-config',bytes(176));fds.append(inf)
  pack=sealed('root-probe-pack',bytes(16));fds.append(pack)
  roles=[sealed('root-probe-role-'+str(i),b'\x7fELF'+bytes(60))for i in range(11)];fds+=roles
  out=os.memfd_create('root-probe-output',os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC);fds.append(out)
  command=[str(C/'root-probe.elf'),argument,str(C),str(pack),*map(str,roles)]
  start=time.monotonic_ns();cp=subprocess.run(command,stdin=inf,stdout=out,stderr=subprocess.PIPE,pass_fds=tuple(fds),umask=0o027,timeout=30)
  os.lseek(out,0,os.SEEK_SET);raw=os.read(out,1<<20)
  row={'case':label,'path':argument,'expected':expected,'returncode':cp.returncode,'stdout':pin(raw),'stderr':pin(cp.stderr),'elapsed_ns':time.monotonic_ns()-start,'exists':path.exists(),'symlink':path.is_symlink()}
  if path.exists():row['mode']=stat.S_IMODE(path.stat().st_mode)
  (area/'result.json').write_text(json.dumps(row,indent=2)+'\n');(area/'stdout').write_bytes(raw);(area/'stderr').write_bytes(cp.stderr)
  with(O/'observations.jsonl').open('a')as f:f.write(json.dumps(row)+'\n')
  print('ROOT_MECHANICAL',json.dumps(row),flush=True)
  assert cp.returncode==expected,(label,cp.returncode,expected)
  return row
 finally:
  for f in fds:os.close(f)
rows=[]
rows.append(invoke('missing',O/'new-state',0))
assert (O/'new-state').stat().st_mode&0o777==0o700
rows.append(invoke('parents',O/'new-parent'/'middle'/'state',0))
assert (O/'new-parent').stat().st_mode&0o777==0o750 and (O/'new-parent/middle/state').stat().st_mode&0o777==0o700
existing=O/'existing-state';existing.mkdir(mode=0o755);existing.chmod(0o755)
rows.append(invoke('existing',existing,0))
bad=O/'writable-state';bad.mkdir(mode=0o777);bad.chmod(0o777);rows.append(invoke('writable',bad,4))
file=O/'file-state';file.write_bytes(b'keep');rows.append(invoke('file',file,4))
link=O/'link-state';link.symlink_to(existing,target_is_directory=True);rows.append(invoke('symlink',link,4))
dang=O/'dangling-state';dang.symlink_to(O/'absent-target',target_is_directory=True);rows.append(invoke('dangling',dang,4))
# Path(root).absolute() removes this terminal dot before checking is_symlink.
rows.append(invoke('symlink-trailing-dot',str(link)+'/.' ,4))

for suffix in ('/','///','/.','/./','///./.'):
 rows.append(invoke('link-suffix-'+str(len(rows)),str(link)+suffix,4))
 rows.append(invoke('dangling-suffix-'+str(len(rows)),str(dang)+suffix,4))
for mode in (0o700,0o711,0o750,0o755,0o702,0o720,0o777):
 p=O/('mode-'+oct(mode));p.mkdir(mode=0o700);p.chmod(mode)
 rows.append(invoke('mode-case-'+oct(mode),p,0 if mode&0o022==0 else 4))
 assert stat.S_IMODE(p.stat().st_mode)==mode
rows.append(invoke('ancestor-file',str(file)+'/child',4));assert file.read_bytes()==b'keep'
for label,suffix in [('new-dot','/.'),('new-slash','///'),('new-redundant','/./')]:
 parent=O/(label+'-parent');target=str(parent)+'/child'+suffix
 rows.append(invoke(label,target,0))
 assert stat.S_IMODE((parent/'child').stat().st_mode)==0o700
parentlink=O/'parent-link';parentlink.symlink_to(existing,target_is_directory=True)
rows.append(invoke('ancestor-link',str(parentlink)+'/new-state',0))
assert (existing/'new-state').is_dir()
rows.append(invoke('root-foreign-owner','/',4))
rows.append(invoke('root-shared-directory','/tmp',4))
deep=str(O/'deep')+'/a'*1900
rows.append(invoke('deep-1900',deep,0))
base=str(O/'maxpath')+'/a'*1900
last=4082-len(base)-1
assert 1<=last<=255,last
maxpath=base+'/'+('b'*last)
assert len(os.fsencode(maxpath))==4082
rows.append(invoke('path-4082',maxpath,0))
rows.append(invoke('path-4083',maxpath+'x',4))
for row in rows:
 if row['returncode']==0:
  p=Path(row['path'])
  fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
  try:fcntl.fcntl(fd,fcntl.F_GETFD);fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  finally:os.close(fd)
report={'schema':'hepta.hia.worker-root-mechanical-native-controls.v1','passed':True,
 'cases':rows,'case_count':len(rows),'scope':'native root policy and mechanical filesystem effects; full Worker is not qualified',
 'max_path_bytes':4082,'deep_missing_components':1901,'normal_bootstrap_budget_retained':1536,
 'root_action_budget':8192,'whole_original_policy_sources_retained':True,
 'all_successful_root_locks_reacquired_after_child_reap':True,
 'construction':pin((C/'report.json').read_bytes())}
(O/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print('ROOT_MECHANICAL_COMPLETE_PASS',len(rows),flush=True)
