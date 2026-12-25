"""Frozen same-host explicit developer native compiler timing. Separate from any cold admission."""
import argparse,hashlib,json,os,resource,struct,sys,time
from pathlib import Path
from contextlib import nullcontext
T=Path(__file__).resolve().parent; R=T.parent; W=R.parent.parent; S=W/'hia-wave21-native-ingress-layout-joint/source'; D=R/'timing-corpus'; Q=T/'quality-publish'; H=W/'hia-wave17-recovered'; O=R.parent/'wave19-scalar-diagnostic/inputs/native-observer.elf'
P='7b16763c7ff75efd631b6aeac3a274b0bad8d13a8f4736e61071f664a57bb698'
def h(b):return hashlib.sha256(b).hexdigest()
def read(path):return json.loads(path.read_bytes())
def j(path,x):path.write_text(json.dumps(x,sort_keys=True,indent=2)+'\n')
def host():
 x={'boot_id':Path('/proc/sys/kernel/random/boot_id').read_text().strip(),'uname':list(os.uname()),'cpu_count':os.cpu_count(),'affinity':sorted(os.sched_getaffinity(0))}
 for k,p in {'proc_stat':'/proc/stat','cpu_pressure':'/proc/pressure/cpu','cpu_max':'/sys/fs/cgroup/cpu.max','cpu_stat':'/sys/fs/cgroup/cpu.stat'}.items():
  try:x[k]=Path(p).read_text()
  except OSError:x[k]='unavailable'
 return x
def usage():
 r=resource.getrusage(resource.RUSAGE_CHILDREN);return int(round((r.ru_utime+r.ru_stime)*1e9))
def inside(out,arm):
 sys.path.insert(0,str(S));from tools import hia_selfhost_native_observer as no
 p=(T/'prereg.json').read_bytes();assert h(p)==P;f=json.loads(p);kind=f['arm_order'][arm];img=(H/'recovered-historical-B3.image.bin' if kind=='A' else Q/'C3.image.bin').read_bytes();exe=O.read_bytes()
 assert h(img)==f['image_'+kind+'_sha256'] and h(exe)==f['observer_sha256']
 before=host();j(out/'host-before.json',before);results=[]
 store=T/'timing-content-addressed';store.mkdir(exist_ok=True)
 for rep in range(f['repeat_each_arm']):
  for row in f['cases']:
   label=f"{rep}-{row['label']}";verify_start=time.perf_counter_ns();paths={s:D/(row['label']+s) for s in row['files']};raw={s:path.read_bytes() for s,path in paths.items()}
   for s,b in raw.items():assert len(b)==row['files'][s]['bytes'] and h(b)==row['files'][s]['sha256']
   src=raw['.input.bin'];prior=raw['.output.bin'];q=json.loads(raw['.request.json']);prior_r=json.loads(raw['.receipt.json']);cap=row['capacity'];n=row['workspace_size'];fill=row['fill'];initial=b'\xa5'*cap
   if 'output_initial_sha256' in q:assert h(initial)==q['output_initial_sha256']
   else:
    assert row['label']=='selfhost-042' and prior[prior_r['core_u32']:]==initial[prior_r['core_u32']:]
   pre_verify=time.perf_counter_ns()-verify_start
   with no.shared_output(initial,q.get('shared_output_fd') is not None) as fd:
    frame=no.frame(img,src,cap,n,fill,fd);cpu0=usage();w0=time.perf_counter_ns()
    process=no.execute(exe,frame,cwd=out,output_fd=fd)
    wall=time.perf_counter_ns()-w0;cpu=usage()-cpu0
    verify_start=time.perf_counter_ns()
    capture=no.read_capture(fd,cap) if fd is not None else None
   response=process.stdout
   # Preserve exact raw response and stderr first, before evaluating quality.
   key=h(response[24:]);target=store/key
   try:
    with target.open('xb') as z:z.write(response[24:])
   except FileExistsError:assert target.read_bytes()==response[24:]
   (out/(label+'.header.bin')).write_bytes(response[:24]);(out/(label+'.stderr.bin')).write_bytes(process.stderr)
   rec={'label':label,'family':row['family'],'rep':rep,'arm':arm,'kind':kind,'image_sha256':h(img),'source_sha256':h(src),'frame_sha256':h(frame),'response_sha256':h(response),'response_payload_sha256':key,'response_payload_bytes':len(response[24:]),'returncode':process.returncode,'stderr_sha256':h(process.stderr),'child_cpu_ns':cpu,'invocation_wall_ns':wall,'pre_verify_wall_ns':pre_verify,'original_receipt_sha256':h(raw['.receipt.json'])}
   try:
    assert process.returncode==0 and not process.stderr and len(response)==24+len(src)+cap+n and response[:8]==b'HIAOBR02'
    ret,entry=struct.unpack_from('<2Q',response,8)
    actual_src=response[24:24+len(src)];actual=response[24+len(src):24+len(src)+cap];workspace=response[24+len(src)+cap:]
    assert ret==row['status_u64'] and actual_src==src and actual==prior
    assert {k:int.from_bytes(workspace[int(k):int(k)+8],'little') for k in prior_r['workspace_header']}==prior_r['workspace_header']
    if capture is not None:assert capture==actual
    rec.update(native_entry_ns=entry,status_u64=ret,output_sha256=h(actual),workspace_sha256=h(workspace),source_unchanged=True)
    # Exact full semantic response (header excludes actual elapsed), against original
    # first arm same case; no subsequent mismatch is silently normalized.
    baseline=T/'timing-baseline';baseline.mkdir(exist_ok=True);pin=baseline/(label+'.json');semantic={'status_u64':ret,'payload_sha256':key,'payload_bytes':len(response[24:])}
    if arm==0:
     with pin.open('x') as z:json.dump(semantic,z,sort_keys=True)
    else:assert read(pin)==semantic
    assert O.read_bytes()==exe and (H/'recovered-historical-B3.image.bin' if kind=='A' else Q/'C3.image.bin').read_bytes()==img
    rec['quality']='PASS'
   except BaseException:
    rec['quality']='FAIL';j(out/(label+'.receipt.json'),rec);raise
   rec['post_verify_wall_ns']=time.perf_counter_ns()-verify_start;j(out/(label+'.receipt.json'),rec);results.append(rec)
 after=host();j(out/'host-after.json',after)
 assert before['boot_id']==after['boot_id'] and before['uname']==after['uname'] and before['affinity']==after['affinity']
 j(out/'arm.json',{'status':'PASS','arm':arm,'kind':kind,'prereg_sha256':P,'calls':len(results),'boot_id':before['boot_id'],'host':before['uname'],'affinity':before['affinity'],'results':results})
def main():
 a=argparse.ArgumentParser();a.add_argument('--arm',required=True,type=int,choices=range(8));a.add_argument('--out',required=True,type=Path);a.add_argument('--inside',action='store_true');x=a.parse_args();out=x.out.resolve()
 if x.inside:inside(out,x.arm);return
 sys.path.insert(0,str(S));from tools.hia_selfhost_process_owner import run_owned
 out.mkdir()
 r=run_owned([sys.executable,'-I','-S','-B',str(Path(__file__).resolve()),'--arm',str(x.arm),'--out',str(out),'--inside'],cwd=str(out),env={'PATH':'/usr/bin:/bin','HOME':str(out),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},stdout_path=out/'stdout.raw',stderr_path=out/'stderr.raw',receipt_path=out/'owner.json',qualification_seconds=180,cleanup_seconds=3)
 print(r['returncode'],r['cleanup'])
if __name__=='__main__':main()
