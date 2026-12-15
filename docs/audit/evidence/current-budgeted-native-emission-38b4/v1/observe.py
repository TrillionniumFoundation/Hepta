"""Actual HIA compilation of three budgeted module owners; produced code is inert."""
from pathlib import Path
import hashlib, json, os, platform, signal, subprocess, time, zipfile

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent
HIA_ROOT=BASE/'platform-38b4/current-budgeted-object-002/source/examples/hia_bootstrap'
CORE_ROOT=BASE/'platform-38b4/current-budgeted-object-003/capture-attempt001'
ARCHIVE=BASE/'normal61-original-review-001/ORIGINAL_ARTIFACT.zip'
IMAGES={
 'assembly':('fresh-preseed/bootstrap/hia-seed-assembly',2253647,'671a968198e651e79e87a17a1ca3cf2fddcfaaf37572666479b9057ff670968c'),
 'projector':('fresh-preseed/bootstrap/hia-seed-projector',418284,'bded06c364aa15811da6f3d005b31e06342df6261705db636692d73f41e37369'),
 'backend':('fresh-preseed/products/seed-cold-bulk-word.tool',223747,'fb872fb28a1a34163c4138a2dbd5f8666310270fa1c746e715405937c6d0dc51')}
HIA_PINS={
 'frontend':(203000,'51e54b8bbe1a9a563aa115638b15a9ce4fdf0aa33f175cdfe01437f27ea2fe08'),
 'object':(265435,'627958246957ab92399823bd439f9e5912652f314fedac72535545904aa85b0d'),
 'linker':(127320,'82f26b9f4a5587404210c964825876c2cd8555255796cdffe4462b32499b954f')}
CORE_PINS={
 'frontend':(509962,'1a10045d9a3bc45942e01a5528c134276230074b8d382001390cbf51ebdfd6fa'),
 'object':(665664,'10419f9e48ae8317872306d0b40a6a7837816bd4afdf87fdf37b6a2a948e191c'),
 'linker':(317513,'3e64031edfde1e4d714620e39ed26e5c1877d3061b04542ad727a89a27241efa')}

def pin(raw):
 return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest())
def save(name,raw):
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);return pin(raw)
def stamp(path):
 s=path.stat();return dict(device=s.st_dev,inode=s.st_ino,mode=s.st_mode,mtime_ns=s.st_mtime_ns,ctime_ns=s.st_ctime_ns,**pin(path.read_bytes()))
def present(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return False
 return True
def run(label,image,arguments,payload,result):
 start=time.monotonic_ns();proc=None
 rec=dict(label=label,image=image,arguments=arguments,input=save('calls/'+label+'.stdin.bin',payload),timeout_seconds=60,cleanup_grace_seconds=[3,3],timed_out=False,returncode=None,root_reaped=False,group_present_after_cleanup=None,historical_descendant_inventory_complete=False)
 result['calls'].append(rec)
 try:
  proc=subprocess.Popen([str(ROOT/'images'/image),*arguments],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,cwd=ROOT/'work',start_new_session=True,close_fds=True,env={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','TMPDIR':str(ROOT/'work')})
  rec['pid']=proc.pid
  try:out,err=proc.communicate(payload,timeout=60)
  except subprocess.TimeoutExpired:
   rec['timed_out']=True;os.killpg(proc.pid,signal.SIGTERM)
   try:out,err=proc.communicate(timeout=3)
   except subprocess.TimeoutExpired:
    os.killpg(proc.pid,signal.SIGKILL);out,err=proc.communicate(timeout=3)
  rec.update(returncode=proc.returncode,root_reaped=proc.returncode is not None,stdout=save('calls/'+label+'.stdout.bin',out),stderr=save('calls/'+label+'.stderr.bin',err),group_present_after_cleanup=present(proc.pid))
  if rec['group_present_after_cleanup']:
   os.killpg(proc.pid,signal.SIGKILL);raise RuntimeError('unexpected remaining compiler process group')
  if rec['timed_out'] or proc.returncode!=0 or err:raise RuntimeError('native source build failed: '+label)
  return out
 finally:
  if proc is not None and proc.poll() is None:
   os.killpg(proc.pid,signal.SIGKILL);proc.wait(timeout=3)
  rec['wall_ns']=time.monotonic_ns()-start
def main():
 started=time.monotonic_ns()
 if any((ROOT/n).exists() for n in ('RESULT.json','calls','images')):raise RuntimeError('unique unused observation directory required')
 assert platform.machine()=='x86_64'
 assert pin(ARCHIVE.read_bytes())['sha256']=='22a670975e5588853dc6d3aef19a1536c247e28c5cdc35a54a2a45e349567c21'
 result=dict(schema='hepta.current-budgeted-owner-actual-hia-emission.v1',status='STARTED',source_candidate='3dafdf1b1fbe8839121d961bf23e2c81563598a1',canonical_capture='platform-38b4/current-budgeted-object-003/capture-attempt001',seed_source_basis='1c4823c96d1223ced35020124fc4467e92bdf9c5',original_seed_run=49641799235,original_seed_artifact=16929791598,calls=[],programs={},images={},output_code_executed=False,installed_entry_executed=False,whole_cold_qualified=False,performance_claimed=False,host=dict(system=platform.system(),machine=platform.machine(),release=platform.release()))
 (ROOT/'images').mkdir(mode=0o700);(ROOT/'work').mkdir(mode=0o700);inputs={}
 with zipfile.ZipFile(ARCHIVE) as z:
  for key,(member,size,digest) in IMAGES.items():
   raw=z.read(member);assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
   p=ROOT/'images'/key;p.write_bytes(raw);p.chmod(0o700)
   result['images'][key]=dict(original_member=member,pin=pin(raw));inputs['image:'+key]=p
 for label,(size,digest) in HIA_PINS.items():
  p=HIA_ROOT/('current_budgeted_word_'+label+'.hepta');raw=p.read_bytes();assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
  inputs['hia:'+label]=p
  c=CORE_ROOT/('canonical_'+label+'.json');cr=c.read_bytes()
  assert (len(cr),hashlib.sha256(cr).hexdigest())==CORE_PINS[label]
  inputs['core:'+label]=c
 before={k:stamp(p) for k,p in inputs.items()};result['inputs_before']=before;error=None
 try:
  for label in ('frontend','object','linker'):
   assembly=inputs['hia:'+label].read_bytes()
   core=run(label+'-core','assembly',['--agent-compact'],assembly,result)
   assert core==inputs['core:'+label].read_bytes(),'native Core differs from complete canonical capture bytes'
   projected=run(label+'-project','projector',[],b'['+core+b',"f0",1]',result)
   assert projected[:8]==b'HIAERW02'
   machine=run(label+'-flat','backend',[],projected,result)
   assert machine and len(machine)<(1<<20)
   result['programs'][label]=dict(hia=pin(assembly),native_core=pin(core),native_core_equals_portable_canonical_bytes=True,projected=pin(projected),flat_machine_code=pin(machine))
  after={k:stamp(p) for k,p in inputs.items()};result['inputs_after']=after
  assert after==before,'compiler or source physical identity changed'
  result.update(complete_input_bytes_and_physical_identity_unchanged=True,status='NATIVE_HIA_EMISSION_PASS')
 except BaseException as exc:
  result.update(status='FAIL',error=type(exc).__name__+': '+str(exc));error=exc
 finally:
  result['wall_ns']=time.monotonic_ns()-started;save('RESULT.json',(json.dumps(result,indent=2)+'\n').encode())
 print(json.dumps(dict(status=result['status'],calls=len(result['calls']),programs=result['programs'],wall_ns=result['wall_ns'],error=result.get('error'))))
 if error:raise error
if __name__=='__main__':main()
