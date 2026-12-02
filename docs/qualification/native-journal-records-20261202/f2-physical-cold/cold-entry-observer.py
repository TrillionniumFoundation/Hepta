from pathlib import Path
from hashlib import sha256
import json,os,sys,subprocess,time,struct,traceback
source=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-unified-source-v2')
derivation=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-exact-source-derivation-v1')
root=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-source-derived-full-cold-v2')
root.mkdir(mode=0o700,exist_ok=False)
control=root/'observer';control.mkdir(mode=0o700)
output=root/'native-cold'
head='e606ffaf8d46599650770ad7acd4bf50bbe79865';tree='afadb0c5085db6cd15e3ce1cc2263fea120bbf20'
def pin(path):
 raw=Path(path).read_bytes();return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def git(*args):
 return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=source).decode().strip()
assert git('rev-parse','HEAD')==head and git('rev-parse','HEAD^{tree}')==tree and git('status','--porcelain=v1')==''
assert pin(derivation/'local-observer.json')['sha256']=='779fe1cd90a9fac21880e16121559a4ef27b3453497ab51e91bdd418feca2f5a'
derived=json.loads((derivation/'local-observer.json').read_bytes())
assert derived['passed'] and derived['source_before']==derived['source_after']=={'head':head,'tree':tree,'tracked_status':''}
assert derived['whole_cold_qualified'] is False and len(derived['files'])==13
for name,row in derived['reports'].items():assert pin(derivation/name)==row and json.loads((derivation/name).read_bytes())['passed']
sys.path.insert(0,str(source))
from tools import build_hia_native_distribution as bridge
from tools.hia_native_cold_chain import manifest
captured={}
for name,row in derived['files'].items():
 bridge._read_bound_file({'path':str(derivation/'delivery'/name),'bytes':row['bytes'],'sha256':row['sha256'],'mode':row['mode']},captured)
sources=bridge._capture_native_sources(source,captured)
assert len(sources)==1882
bootstrap=derivation/'delivery/native/bootstrap/linux-x86_64/bin'
frontend=derivation/'delivery/native/frontend/linux-x86_64/bin'
front_doc=json.loads((frontend.parent/'manifest.json').read_bytes())
front_source_row=front_doc['source_manifest']
assert front_source_row['path']=='sources.hiasxm'
front_source_raw=bridge._read_bound_file({'path':str(frontend.parent/'sources.hiasxm'),**bridge._content_pin(front_source_row)},captured,maximum=1048576)
front_sources=manifest(front_source_raw)
assert front_sources==front_doc['native_sources']
required_front_sources={'examples/hia_bootstrap/'+name+'.hepta' for name in ('native_distribution_entry','native_distribution_entry_packer','native_distribution_entry_bind','subprocess_wheel','subprocess_wheel_packer')}
assert required_front_sources<=set(front_sources)
assert all(sources.get(name)==row for name,row in front_sources.items())
entry=frontend/'hia-native-distribution'
argv=[entry,'--source',source,'--bootstrap',bootstrap,'--frontend',frontend,'--output',output,'--cold-only']
timeout=bridge.native_distribution_observer_timeout(cold_only=True)
assert timeout==756 and bridge.NATIVE_STAGES[:2]==(('bootstrap',360),('cold',360))
report={'schema':'hepta.hia.source-derived-native-cold-observation.v1','passed':False,'native_owner_passed':False,'whole_cold_readback_complete':False,'public_committed_delivery_qualified':False,'whole_native_distribution_qualified':False,'source_head':head,'source_tree':tree,'scope':'fresh explicit source-derived F2 entry and all original cold phases; committed D2 public package is separate','derivation':{'path':str(derivation/'local-observer.json'),**pin(derivation/'local-observer.json')},'calls':[],'original_internal_work_seconds':180,'original_internal_cleanup_seconds':3,'original_observer_seconds':timeout,'source_count':len(sources),'historical_qualification_reused':False}
hardware={'cpuinfo':Path('/proc/cpuinfo').read_text(),'memory':Path('/proc/meminfo').read_text(),'affinity':sorted(os.sched_getaffinity(0)),'load_average':os.getloadavg(),'clock_ticks':os.sysconf('SC_CLK_TCK'),'python':sys.version}
(root/'host-before.json').write_text(json.dumps(hardware,indent=2)+'\n')
bridge._save(control/'build.json',report)
print('START_F2_ORIGINAL_FULL_COLD',str(entry),timeout,flush=True)
started=time.monotonic_ns()
try:
 raw=bridge._native_call(control,'native-owner',argv,timeout,report)
 assert 0<len(raw)<=262144 and raw.endswith(b'\n')
 receipt_raw=bridge._read_bound_file({'path':str(output/'distribution.json'),**bridge._pin(raw)},captured,maximum=262144,within=output)
 assert receipt_raw==raw
 receipt=bridge._json(raw)
 assert receipt['schema']=='hepta.hia.native-distribution-cold.v1' and receipt['passed'] is True and receipt['scope']=='cold_only'
 assert receipt['cold_fresh'] is True and receipt['native_distribution_qualified'] is False and receipt['source_and_inputs_unchanged'] is True
 assert receipt['whole_worker_or_public_qualification_claimed'] is False
 assert (receipt['source'],receipt['bootstrap'],receipt['frontend'],receipt['output'])==tuple(map(str,(source,bootstrap,frontend,output)))
 cold_dir=output/'cold'
 assert Path(receipt['cold_directory'])==cold_dir and Path(receipt['cold']['path'])==cold_dir/'final-cold.json'
 cold_raw=bridge._read_bound_file(receipt['cold'],captured,within=output)
 cold=bridge._json(cold_raw)
 source_raw=bridge._read_bound_file(receipt['source_manifest'],captured,maximum=1048576,within=output)
 assert sha256(source_raw).hexdigest()=='988606e4750ced7e01deeb0060da0d944224b7b4250da85cd52b986f6fb642bd'
 assert manifest(source_raw)==sources and receipt['source_count']==1882
 bridge._read_bound_file(receipt['toolchain_manifest'],captured,maximum=1048576,within=output)
 assert len(receipt['stages'])==2
 for stage,(name,seconds)in zip(receipt['stages'],bridge.NATIVE_STAGES[:2]):
  assert stage['name']==name and stage['executed'] is True and stage['wall_limit_seconds']==seconds and stage['cleanup_wall_limit_seconds']==3
  for stream in ('stdout','stderr','receipt'):bridge._read_bound_file(stage[stream],captured,within=output)
  assert stage['stderr']['bytes']==0
 assert len(receipt['generations'])==3
 generations={}
 for number,row in enumerate(receipt['generations'],1):
  assert row['name']=='B'+str(number)
  path=cold_dir/'qualification/base'/('B'+str(number)+'.flat')
  assert Path(row['artifact']['path'])==path
  data=bridge._read_bound_file(row['artifact'],captured,maximum=1048576,within=output)
  generations[row['name']]=bridge._pin(data)
 assert len({(v['bytes'],v['sha256'])for v in generations.values()})==1
 owner_path=cold_dir/'process-owner.receipt';owner=owner_path.read_bytes()
 words=struct.unpack_from('<32Q',owner)
 assert owner[:8]==b'HIACOR01' and len(owner)==256+words[16]*40+words[18]*48
 assert words[6:8]==(180,3000000000) and words[1]==0 and words[9]==0 and words[11:14]==(1,1,1)
 assert words[10]==words[14]==words[15]==words[17]==0 and words[21]==0 and words[22]==1 and words[24]==0
 assert words[16]<=16384 and words[18]<=4096 and words[25:32]==(4096,16384,65536,1,0,0,0)
 assert words[5]==words[4]+180000000000 and words[4]<=words[19]<=words[5]
 assert words[20]==words[19]+3000000000 and words[19]<=words[23]<=words[20]
 phase_rows=cold.get('phases')
 assert isinstance(phase_rows,list) and len(phase_rows)==60
 bridge._unchanged(captured)
 bridge._committed_source(source,head)
 assert git('status','--porcelain=v1')==''
 report.update(native_owner_passed=True,cold_native_owner={'path':str(owner_path),**pin(owner_path),'work_ns':words[19]-words[4],'cleanup_ns':words[23]-words[19],'raw_header_words':words},native_receipt={'path':str(output/'distribution.json'),**pin(output/'distribution.json')},cold_report={'path':str(cold_dir/'final-cold.json'),**pin(cold_dir/'final-cold.json')},generation_images=generations,phase_count=len(phase_rows),cold_keys=list(cold),phase_first=phase_rows[0],phase_last=phase_rows[-1],source_and_inputs_unchanged=True,source_manifest={'path':str(receipt['source_manifest']['path']),**pin(receipt['source_manifest']['path'])})
except BaseException:
 report['error']=traceback.format_exc();raise
finally:
 report['whole_elapsed_ns']=time.monotonic_ns()-started
 bridge._save(control/'build.json',report)
 print(json.dumps({key:report.get(key)for key in('passed','native_owner_passed','whole_cold_readback_complete','phase_count','generation_images','cold_native_owner','cold_report','cold_keys','phase_first','phase_last','whole_elapsed_ns','error')}),flush=True)
