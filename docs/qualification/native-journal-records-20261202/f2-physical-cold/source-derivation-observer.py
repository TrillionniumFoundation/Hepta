from pathlib import Path
from hashlib import sha1,sha256
import json,os,subprocess,sys,time,traceback,stat,tarfile
source=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-unified-source-v2')
output=Path('/home/qian-qi/hia-common-3e6458ec0f3a/f2-exact-source-derivation-v1')
expected='e606ffaf8d46599650770ad7acd4bf50bbe79865'
tree='afadb0c5085db6cd15e3ce1cc2263fea120bbf20'
root_receipt=Path('/home/qian-qi/hia-common-3e6458ec0f3a/original-seven-roots-readback-v1/root-receipt.json')
root_receipt_sha='b0913a2bb0208a7f5917fd69809353c97da3cbf92ddfc3e3094d9c969d55f3bd'
output.mkdir(mode=0o700,exist_ok=False)
started=time.monotonic_ns()
def pin(path):
 raw=Path(path).read_bytes();return {'bytes':len(raw),'sha256':sha256(raw).hexdigest()}
def git(*args):
 return subprocess.check_output(['/usr/bin/git','--no-replace-objects',*args],cwd=source)
def current():
 return {'head':git('rev-parse','HEAD').decode().strip(),'tree':git('rev-parse','HEAD^{tree}').decode().strip(),'tracked_status':git('status','--porcelain=v1','--untracked-files=no').decode()}
identity=current()
assert identity=={'head':expected,'tree':tree,'tracked_status':''},identity
assert git('status','--porcelain=v1')==b''
assert not list(source.rglob('*.pyc')) and not list(source.rglob('*.pyo'))
assert pin(root_receipt)['sha256']==root_receipt_sha
root_doc=json.loads(root_receipt.read_bytes())
assert root_doc['schema']=='hepta.hia.native-cold-bootstrap-inputs.v1' and root_doc['historical_qualification_reused'] is False
assert len(root_doc['bootstrap'])==7
for row in root_doc['bootstrap']:
 path=Path(row['path']);info=path.lstat()
 assert stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_mode&0o777==0o500
 assert pin(path)=={k:row[k] for k in ('bytes','sha256')}
(output/'source-identity.json').write_text(json.dumps(identity,indent=2)+'\n')
hardware={'host':'rog','python':sys.version,'python_executable':sys.executable,'cpuinfo':Path('/proc/cpuinfo').read_text(),'memory':Path('/proc/meminfo').read_text(),'cpu_count':os.cpu_count(),'affinity':sorted(os.sched_getaffinity(0)),'load_average':os.getloadavg(),'clock_ticks':os.sysconf('SC_CLK_TCK'),'source':identity,'root_receipt':{'path':str(root_receipt),**pin(root_receipt)},'original_native_work_seconds':180,'original_native_cleanup_seconds':3,'original_construct_outer_seconds':360,'original_workflow_aggregate_seconds':1200,'workflow':pin(source/'.github/workflows/hia-native-source-derivation.yml')}
(output/'host-before.json').write_text(json.dumps(hardware,indent=2)+'\n')
report={'schema':'hepta.hia.local-exact-source-derivation-observer.v1','passed':False,'host':'rog','source_before':identity,'source_after':None,'root_receipt':{'path':str(root_receipt),**pin(root_receipt)},'commands':[],'whole_cold_qualified':False,'whole_native_delivery_qualified':False,'historical_qualification_reused':False,'original_budgets_unchanged':True}
def save():
 (output/'local-observer.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
def run(label,args):
 row={'label':label,'argv':[str(x)for x in args],'started_monotonic_ns':time.monotonic_ns()}
 report['commands'].append(row);save()
 print('START_STAGE',label,flush=True)
 with (output/(label+'.stdout')).open('xb') as stdout,(output/(label+'.stderr')).open('xb') as stderr:
  r=subprocess.run([str(x)for x in args],cwd=source,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr)
 row.update(returncode=r.returncode,wall_ns=time.monotonic_ns()-row['started_monotonic_ns'],stdout=pin(output/(label+'.stdout')),stderr=pin(output/(label+'.stderr')))
 save();print('FINISH_STAGE',label,r.returncode,row['wall_ns'],flush=True)
 assert r.returncode==0,label
def native_tool(name,*args):
 return [sys.executable,'-I','-B',source/'tools'/name,*args]
try:
 run('trace-preflight',['/usr/bin/strace','-D','-f','--seccomp-bpf','-qq','-e','trace=execve,execveat','-o',output/'trace-preflight.trace','/usr/bin/true'])
 assert not(output/'trace-preflight.stderr').read_bytes()
 assert b'execve("/usr/bin/true"' in(output/'trace-preflight.trace').read_bytes()
 run('preseed',native_tool('hia_native_cold_preseed.py','--source',source,'--output',output/'preseed','--root-receipt',root_receipt))
 run('preparation',native_tool('hia_native_cold_prepare.py','--source',source,'--base',expected,'--preseed',output/'preseed','--output',output/'preparation'))
 seeds=json.loads((output/'preseed/report.json').read_bytes());prep=json.loads((output/'preparation/report.json').read_bytes())
 assert seeds['passed'] and len(seeds['sources'])==14 and len(seeds['invocations'])==53
 assert prep['passed'] and not prep['changed_sources'] and prep['source_count']==1882
 assert prep['phase_count']==60 and prep['qualification_nodes']==479882
 assert pin(output/'preparation/source-manifest.hiasxm')['sha256']=='988606e4750ced7e01deeb0060da0d944224b7b4250da85cd52b986f6fb642bd'
 assert current()==identity and git('status','--porcelain=v1')==b''
 run('authoring',native_tool('author_hia_native_distribution_frontend.py','--source',source,'--expected-head',expected,'--expected-tree',tree,'--output',output/'authoring'))
 snapshot={'cpu_count':os.cpu_count(),'affinity':sorted(os.sched_getaffinity(0)),'load_average':os.getloadavg(),'pressure':{name:(Path('/proc/pressure')/name).read_text()for name in('cpu','memory','io')},'memory':Path('/proc/meminfo').read_text()}
 (output/'construction-hardware-before.json').write_text(json.dumps(snapshot,indent=2)+'\n')
 run('construction',native_tool('hia_native_cold_construct.py','--source',source,'--head',expected,'--preparation',output/'preparation','--preseed',output/'preseed','--output',output/'build'))
 run('bootstrap',native_tool('export_hia_native_cold_bootstrap.py','--source',source,'--expected-head',expected,'--expected-tree',tree,'--preseed',output/'preseed','--preseed-sha256',pin(output/'preseed/report.json')['sha256'],'--preparation',output/'preparation','--preparation-sha256',pin(output/'preparation/report.json')['sha256'],'--build',output/'build','--build-sha256',pin(output/'build/qualification.json')['sha256'],'--output',output/'bootstrap'))
 run('frontend',native_tool('construct_hia_native_distribution_frontend.py','--source',source,'--bootstrap',output/'bootstrap/bin','--bootstrap-manifest',output/'bootstrap/manifest.json','--bootstrap-manifest-sha256',pin(output/'bootstrap/manifest.json')['sha256'],'--initial-root-receipt',root_receipt,'--initial-root-receipt-sha256',root_receipt_sha,'--expected-head',expected,'--expected-tree',tree,'--authoring-report',output/'authoring/report.json','--authoring-report-sha256',pin(output/'authoring/report.json')['sha256'],'--output',output/'frontend'))
 reports=('preseed/report.json','preparation/report.json','authoring/report.json','build/qualification.json','bootstrap.export.json','frontend/qualification.json')
 for name in reports:assert json.loads((output/name).read_bytes())['passed'] is True,name
 frontend=json.loads((output/'frontend/qualification.json').read_bytes())
 assert frontend['source_before']==frontend['source_after']==identity
 assert frontend['independent_rebuilds']==2 and frontend['complete_product_bytes_equal']
 delivery=output/'delivery';delivery.mkdir(mode=0o700);files={}
 for original,relative in((output/'bootstrap','native/bootstrap/linux-x86_64'),(output/'frontend/frontend','native/frontend/linux-x86_64')):
  for path in sorted(original.rglob('*')):
   if path.is_dir():continue
   info=path.lstat();assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
   name=relative+'/'+path.relative_to(original).as_posix();raw=path.read_bytes()
   target=delivery/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   with target.open('xb')as stream:stream.write(raw)
   target.chmod(stat.S_IMODE(info.st_mode));assert target.read_bytes()==raw
   files[name]={**pin(target),'mode':stat.S_IMODE(info.st_mode),'git_mode':'100755' if info.st_mode&0o100 else '100644','git_blob':sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
 assert len(files)==13 and sum('/bootstrap/'in name for name in files)==9 and sum('/frontend/'in name for name in files)==4
 assert current()==identity and git('status','--porcelain=v1')==b''
 report.update(passed=True,source_after=current(),source_count=1882,phase_count=60,qualification_nodes=479882,source_derivation_only=True,files=files,reports={name:pin(output/name)for name in reports})
except BaseException:
 report['error']=traceback.format_exc()
 raise
finally:
 report['elapsed_ns']=time.monotonic_ns()-started
 save()
 print(json.dumps({'passed':report['passed'],'source_head':expected,'elapsed_ns':report['elapsed_ns'],'stage_count':len(report['commands']),'whole_cold_qualified':False,'output':str(output),'observer':pin(output/'local-observer.json')}),flush=True)
