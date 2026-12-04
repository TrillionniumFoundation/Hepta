import hashlib,json,os,sys,time,subprocess
from pathlib import Path
BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f22-core-package-a0c846c577cc-v1')
ROOT=BASE/'frozen-source'; ORIGINAL=BASE/'original-five-steps-v1'; TEMP=ORIGINAL/'runtime'
OUT=BASE/'package-tail-original-five-v2'; PACKAGE=TEMP/'agent-store-package'
DIGEST='c5db702a1e240ec9891842d3d436f0a28e9c25ad43d059f42786fdb9b3ae2ffd'
RELEASE=PACKAGE/'reinstalled'/DIGEST
HEAD='11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9'
def pin(p):
 b=p.read_bytes(); return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*args):return subprocess.check_output(['/usr/bin/git','-C',str(ROOT),*args],timeout=30).decode().strip()
assert git('rev-parse','HEAD')==HEAD and git('status','--porcelain')==''
assert sys.version_info[:3]==(3,14,4)
assert (PACKAGE/'store.sha256').read_text().strip()==DIGEST
before={p.name:pin(p) for p in sorted(RELEASE.iterdir())}
assert len(before)==101 and sum(x['bytes'] for x in before.values())==83206275
OUT.mkdir(mode=0o700); test_root=OUT/'test-root';test_root.mkdir(mode=0o700)
env=json.loads((ORIGINAL/'request.json').read_text())['environment']
for line in (ORIGINAL/'github-env').read_text().splitlines():
 k,v=line.split('=',1);env[k]=v
python='/usr/bin/python3'
commands=[('sqlite-pager',[python,'-B','-m','tests.test_hia_sqlite_pager_runtime','--executable',str(RELEASE/'hia-sqlite-pager'),'--component-root',str(RELEASE),'--test-root',str(test_root),'--migration-publisher'],{}),
 ('nominal-packet',[python,'-B','-m','tests.test_hia_nominal_packet_runtime',str(RELEASE/'hia-nominal-packet')],{}),
 ('verified-shared-linker',[python,'-B','-m','unittest','-v','tests.test_hia_elf_verified_linker_native.StandaloneVerifiedLinkerTests'],{'HEPTA_HIA_VERIFIED_LINKER_EXECUTABLE':str(RELEASE/'hia-elf-link-shared')}),
 ('direct-shared-linker',[python,'-B','-m','tools.run_hia_unittest_gate','tests.test_hia_elf_linker.StandaloneDirectSharedLinkerTests'],{'HEPTA_HIA_DIRECT_SHARED_LINKER_EXECUTABLE':str(RELEASE/'hia-elf-link-direct-shared'),'HEPTA_HIA_DIRECT_SHARED_CORE_CLI':str(RELEASE/'hia')}),
 ('nominal-constructor',[python,'-B','-m','tests.test_hia_nominal_constructor_runtime',str(RELEASE/'hia-nominal-constructor'),'--oracle-images',str(TEMP/'core-edit/nominal-constructor'),'--ordinary',str(RELEASE/'hia')],{})]
names=['tests/test_hia_sqlite_pager_runtime.py','tests/test_hia_nominal_packet_runtime.py','tests/test_hia_elf_verified_linker_native.py','tests/test_hia_elf_linker.py','tools/run_hia_unittest_gate.py','tests/test_hia_nominal_constructor_runtime.py','tools/hia_selfhost_process_owner.py']
source_before={name:pin(ROOT/name) for name in names}
report={'schema':'hepta.hia.f22-original-package-tail.diagnostic.v1','head':HEAD,'tree':git('rev-parse','HEAD^{tree}'),'original_failure_job':'1a23fb6d127-e37d-80f6','installed_package_sha256':DIGEST,'installed_file_bytes':83206275,'encoded_package_bytes':83210893,'python':python,'python_version':sys.version,'original_interpreter_path_preserved':False,'interpreter_reason':'original F18 venv no longer exists; explicit current system Python3.14.4 diagnostic only','original_test_bodies_and_per_call_timeouts_unchanged':True,'fresh_test_root':str(test_root),'whole_original_package_qualified':False,'whole_worker_qualified':False,'diagnostic_single_total_seconds':900,'diagnostic_each_command_cap_seconds':180,'cleanup_seconds':3,'package_before':before,'source_before':source_before,'results':[]}
sys.path.insert(0,str(ROOT))
from tools.hia_selfhost_process_owner import run_owned
started=time.monotonic_ns();deadline=time.monotonic()+900
for name,command,extra in commands:
 print(json.dumps({'stage':'started','name':name,'command':command},sort_keys=True),flush=True)
 remaining=int(deadline-time.monotonic());assert remaining>0
 owned=run_owned(command,cwd=str(ROOT),env={**env,**extra},stdout_path=OUT/(name+'.stdout'),stderr_path=OUT/(name+'.stderr'),receipt_path=OUT/(name+'.owner.json'),qualification_seconds=min(180,remaining),cleanup_seconds=3)
 row={'name':name,'command':command,'extra_environment':extra,'owner':owned,'stdout':pin(OUT/(name+'.stdout')),'stderr':pin(OUT/(name+'.stderr')),'passed':owned['status']=='OWNED_PROCESS_COMPLETED' and owned['returncode']==0 and not owned['timed_out'] and owned['cleanup']['complete'] and owned['cleanup']['observed_echild']}
 report['results'].append(row);(OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
 print(json.dumps({'stage':'completed','name':name,'passed':row['passed'],'returncode':owned['returncode'],'stdout':row['stdout'],'stderr':row['stderr']},sort_keys=True),flush=True)
 if not row['passed']:break
report.update(elapsed_ns=time.monotonic_ns()-started,source_after={name:pin(ROOT/name) for name in names},package_after={p.name:pin(p) for p in sorted(RELEASE.iterdir())},source_head_unchanged=git('rev-parse','HEAD')==HEAD,source_git_clean=git('status','--porcelain')=='')
report['source_and_installed_package_unchanged']=report['source_after']==source_before and report['package_after']==before
report['passed']=len(report['results'])==5 and all(r['passed'] for r in report['results']) and report['source_and_installed_package_unchanged']
(OUT/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:report[k] for k in ('passed','elapsed_ns','source_and_installed_package_unchanged','whole_original_package_qualified')},sort_keys=True),flush=True)
raise SystemExit(0 if report['passed'] else 1)
