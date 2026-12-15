"""Normal source generation; no native preseed, contract producer, or cold execution."""
import difflib,gzip,hashlib,importlib.metadata,io,json,os,stat,subprocess,sys,time,traceback,zipfile
from pathlib import Path
A=Path('/workspace/scratch/38b49c2e4241/native-1913-38b4/normal-small-record-9029-v2')
S=Path('/tmp/native1913-small-record-9029-v2/source')
P=A/'short-arguments-v1'
O=Path('/tmp/native1913-short-arguments-normal-v1')
BASE='9029e1172bee41697bb856a20b7b763e3b18bd82'
DRIVER='examples/hia_bootstrap/cold_qualification_driver.hepta'
PACKER='examples/hia_bootstrap/cold_qualification_driver_packer.hepta'
AUTH='docs/HIA_NATIVE_SOURCE_AUTHORITY.json'
CONTRACT='docs/HIA_SELFHOST_CORE_SUPPORT.json'
PRESEED_ZIP=Path('/workspace/scratch/38b49c2e4241/hia-audit-38b4/normal-df7/original-normal-prepare.zip')
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def save(p,v):p.write_text(json.dumps(v,sort_keys=True,indent=2)+'\n')
def wire(v):return (json.dumps(v,sort_keys=True,separators=(',',':'))+'\n').encode()
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(p):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1,str(p)
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  assert ident(os.fstat(fd))==ident(a);parts=[]
  while True:
   b=os.read(fd,1048576)
   if not b:break
   parts.append(b)
  assert ident(os.fstat(fd))==ident(a)==ident(p.lstat())
 finally:os.close(fd)
 b=b''.join(parts);assert len(b)==a.st_size
 return b,a
assert not O.exists(),'new output required; never replay unknown'
O.mkdir(mode=0o700);T=O/'tmp';T.mkdir(mode=0o700)
started=time.monotonic_ns();before=None
report=dict(schema='hepta.audit.current1913.short-arguments-normal-source.v1',status='RUNNING',passed=False,source_head=BASE,native_executed=False,preseed_executed=False,normal_native_prepare_executed=False,source_tests_executed=False,new_native_contract_produced=False,whole_native_qualified=False,calls=[])
env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',TMPDIR=str(T),GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
for k in ('PYTHONPATH','PYTHONHOME'):env.pop(k,None)
sys.dont_write_bytecode=True;sys.path.insert(0,str(S))
def git(*args,input=None,extra=None):return subprocess.check_output(['git',*args],cwd=S,env=dict(env,**(extra or {})),input=input,timeout=30)
def persist():
 report['elapsed_ns']=time.monotonic_ns()-started;save(O/'RESULT.json',report)
stage=json.loads((P/'STAGE.json').read_bytes())
base=json.loads(gzip.decompress((A/'SOURCE_BASE.json.gz').read_bytes()))
names=sorted(set(base)|set(stage['changes']))
def capture(label):
 assert git('rev-parse','HEAD').decode().strip()==BASE
 assert set(git('ls-files','-z').decode().split('\0')[:-1])==set(base)
 index=read(S/'.git/index')[0];table={}
 for n in names:
  b,st=read(S/n);table[n]={**pin(b),'mode':stat.S_IMODE(st.st_mode),'git_mode':'100755' if st.st_mode&0o111 else '100644','nlink':1,'physical':ident(st)}
 unknown=set(git('ls-files','--others','--exclude-standard','-z').decode().split('\0')[:-1])
 assert unknown==set(names)-set(base),sorted(unknown)
 assert len(table)==11246 and read(S/'.git/index')[0]==index
 raw=wire(table);packed=gzip.compress(raw,mtime=0);(O/(label+'.json.gz')).write_bytes(packed)
 commit=git('cat-file','commit','HEAD');(O/(label+'.commit')).write_bytes(commit)
 report[label.lower()]={'files':len(table),'bytes':sum(r['bytes'] for r in table.values()),'map':pin(raw),'compressed':pin(packed),'index':pin(index),'commit':pin(commit)}
 return table
def module(label,name,args):
 from tools.hia_native_prepare_process import capture as owned
 code='import sys,runpy;sys.path.insert(0,'+repr(str(S))+');sys.argv=['+repr(name)+']+ '+repr(args)+';runpy.run_module('+repr(name)+",run_name='__main__')"
 command=[sys.executable,'-I','-B','-c',code];begin=time.monotonic_ns()
 child,owner=owned(command,cwd=S,env=env,output=O,label=label,timeout=120,started_ns=begin)
 report['calls'].append({'label':label,'argv':command,'timeout_seconds':120,'returncode':child.returncode,'stdout':pin(child.stdout),'stderr':pin(child.stderr),'process_ownership':owner,'elapsed_ns':time.monotonic_ns()-begin});persist()
 assert owner.get('preparation_completed') is True and child.returncode==0,label
try:
 cpus=sorted(os.sched_getaffinity(0));assert cpus;os.sched_setaffinity(0,{cpus[0]})
 nice=os.getpriority(os.PRIO_PROCESS,0)
 if nice<10:os.nice(10-nice)
 report['environment']={'provider':'local shared executor, not Actions or AI395','python':sys.version,'executable':sys.executable,'actual_cpu':cpus[0],'nice':os.getpriority(os.PRIO_PROCESS,0),'dependencies':{n:importlib.metadata.version(n) for n in ('jsonschema','setuptools')}}
 before=capture('SOURCE_BEFORE')
 for n,row in before.items():
  expected=stage['changes'].get(n,{}).get('after',base.get(n));assert all(row[k]==expected[k] for k in ('bytes','sha256','git_blob')),n
 oldcontract=read(S/CONTRACT)[0];oldauth=read(S/AUTH)[0];oldcold=read(S/'docs/HIA_COLD_NATIVE_SOURCE_FILES.json')[0]
 assert pin(oldcontract)==stage['old_source_contract_unchanged']
 report['observer']=pin(Path(__file__).read_bytes())
 report['process_sources']={n:pin(read(S/n)[0]) for n in ('tools/hia_native_prepare_process.py','tools/hia_reference_fixture_process_owner.py')}
 persist()
 module('normal-cold-driver-author','tools.generate_hia_cold_qualification_driver',[])
 assert read(S/DRIVER)[0]==(P/'EXPECTED_DRIVER.hepta').read_bytes()
 report['actual_normal_driver']=pin(read(S/DRIVER)[0]);report['actual_normal_packer']=pin(read(S/PACKER)[0])
 module('normal-source-authority','tools.hia_native_release_dependencies',['--source',str(S),'--write','--check-source-files'])
 assert read(S/AUTH)[0]==oldauth and read(S/'docs/HIA_COLD_NATIVE_SOURCE_FILES.json')[0]==oldcold
 assert len(json.loads(oldauth)['paths'])==1913
 report['native_authority']={**pin(oldauth),'paths':1913,'unchanged':True}
 from tools.hia_selfhost_contract import SOURCE_FILES,source_file_digests
 from tools.generate_hia_source_release_cold_admit import native_authority_contract
 manifest=read(S/'MANIFEST.in')[0]
 for n in ('tools/hia_cold_small_record_coalescing.py','tests/test_hia_cold_small_records.py'):
  assert SOURCE_FILES.count(n)==1 and manifest.count(('include '+n+'\n').encode())==1
 host=source_file_digests(S);raw=wire(host);(O/'HOST_SOURCE_FILES.json').write_bytes(raw)
 report['normal_host_source_inventory']={**pin(raw),'files':len(host),'new_helper_and_tests_registered':True}
 expected=native_authority_contract(S,S/AUTH);raw=(json.dumps(expected,sort_keys=True,indent=2)+'\n').encode()
 (O/'EXPECTED_NATIVE_CONTRACT_NOT_PRODUCED.json').write_bytes(raw)
 old=json.loads(oldcontract);ef=expected['source_identity']['files'];of=old['source_identity']['files']
 assert set(ef)==set(of) and len(ef)==1912
 changed=[n for n in ef if ef[n]!=of[n]];assert changed==[DRIVER],changed
 assert dict(old,source_identity=dict(old['source_identity'],files={}))==dict(expected,source_identity=dict(expected['source_identity'],files={}))
 assert read(S/CONTRACT)[0]==oldcontract
 report['expected_native_contract_only']={**pin(raw),'changed_source_inputs':changed,'metadata_equal':True,'actual_native_producer_executed':False,'product_contract_write_performed':False,'old_contract_unchanged':pin(oldcontract)}
 archive=read(PRESEED_ZIP)[0];assert pin(archive)['sha256']=='56e1c752dc13527553c60886380cbdff9622ffde00a58d001d696a2e80759037'
 with zipfile.ZipFile(io.BytesIO(archive)) as z:raw=z.read('inputs/preseed-original-report.json')
 assert pin(raw)['sha256']=='5f5fd895c51e4497f5ac167ddeaece3ec8a0089ff8b8361446703df657884d13'
 pre=json.loads(raw);assert pre['passed'] is True and len(pre['sources'])==16 and len(pre['invocations'])==61
 mismatch={}
 for n,want in pre['sources'].items():
  actual=pin(read(S/n)[0])
  if {k:actual[k] for k in ('bytes','sha256')}!=want:mismatch[n]={'old':want,'actual':actual}
 assert set(mismatch)=={DRIVER}
 report['preseed_dependency']={'original_report':pin(raw),'original_sources':16,'original_invocations':61,'mismatches':mismatch,'old_report_admissible_for_candidate':False,'new_native_preseed_required':True,'hosted_contract_writer_must_not_overwrite_native_contract':True}
 report.update(passed=True,status='SOURCE_GENERATION_PASS_NATIVE_CONTRACT_PENDING')
except BaseException:
 report.update(status='FAIL',original_error=traceback.format_exc())
finally:
 try:
  after=capture('SOURCE_AFTER')
  if before is not None:
   changed=[n for n in names if any(before[n][k]!=after[n][k] for k in ('bytes','sha256','git_blob','mode','nlink'))]
   physical=[n for n in names if before[n]['physical']!=after[n]['physical']]
   report.update(actual_source_changes=changed,actual_physical_changes=physical)
   assert set(changed)<={DRIVER},changed
   assert set(physical)<={DRIVER,PACKER},physical
   report['unrelated_source_and_all_native_authority_bytes_preserved']=True
   if report['passed']:
    assert changed==[DRIVER]
    rows=[];diff=[]
    for n in sorted(set(stage['changes'])|set(changed)):
     b=read(S/n)[0];prior=git('show',BASE+':'+n) if n in base else b''
     rows.append({'path':n,'mode':after[n]['git_mode'],'before':pin(prior) if n in base else None,'after':pin(b)})
     diff.extend(difflib.unified_diff(prior.decode().splitlines(True),b.decode().splitlines(True),fromfile='a/'+n,tofile='b/'+n))
    (O/'SOURCE.diff').write_text(''.join(diff));save(O/'CHANGES.json',rows)
    index=O/'freeze.index';assert not index.exists();extra={'GIT_INDEX_FILE':str(index)}
    git('read-tree',BASE,extra=extra)
    for row in rows:
     sha=git('hash-object','-w','--stdin',input=read(S/row['path'])[0]).decode().strip();assert sha==row['after']['git_blob']
     git('update-index','--add','--cacheinfo',row['mode']+','+sha+','+row['path'],extra=extra)
    tree=git('write-tree',extra=extra).decode().strip();entries=[]
    for entry in git('ls-tree','-r','-z',tree).split(b'\0')[:-1]:
     meta,n=entry.split(b'\t',1);mode,kind,sha=meta.decode().split();n=n.decode()
     assert kind=='blob' and n in after and mode==after[n]['git_mode'] and sha==after[n]['git_blob']
     entries.append({'path':n,'mode':mode,'type':'blob','sha':sha,'bytes':after[n]['bytes']})
    assert len(entries)==len(after)==11246
    save(O/'TREE.json',{'tree':tree,'entries':entries})
    report['candidate']={'parent':BASE,'tree':tree,'files':len(entries),'bytes':sum(r['bytes'] for r in entries),'changed_paths':[r['path'] for r in rows],'native_contract_is_stale':True,'qualified_for_native_construction':False}
 except BaseException:
  report.update(passed=False,status='FAIL',after_error=traceback.format_exc())
 persist();print(json.dumps(report,sort_keys=True))
if not report['passed']:raise SystemExit(1)
