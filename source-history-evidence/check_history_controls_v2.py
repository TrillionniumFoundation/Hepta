from pathlib import Path
import copy, ctypes, fcntl, hashlib, importlib.util, json, os, signal, stat, struct, subprocess, sys, time, traceback

BASE=Path('/tmp/u15-source-failures-readback-a0c846c577cc/source-review')
COMP=BASE/'component';ROOT=COMP/'source';OUT=BASE/'history-controls-v2';OUT.mkdir(mode=0o700)
sys.path.insert(0,str(ROOT))
path=BASE/'after/tools/generate_hia_cold_toolchain_build.py'
spec=importlib.util.spec_from_file_location('history_candidate',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
from tools.generate_hia_cold_qualification_plan import Plan
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
FIELDS=('st_dev','st_ino','st_size','st_mode','st_nlink','st_uid','st_mtime_ns','st_ctime_ns')
def identity(p):return [getattr(p.stat(),k) for k in FIELDS]
watched={p:(p.read_bytes(),identity(p)) for p in [path,Path(__file__),ROOT/'tools/generate_hia_cold_qualification_plan.py',ROOT/'tools/hia_cold_qualification_plan_parts.py',*(ROOT/(m.BOOT+r+'.hepta') for r in m.FRONTEND_SOURCE_HISTORY),*(BASE/'before'/(m.BOOT+r+'.hepta') for r in m.FRONTEND_SOURCE_HISTORY),*(COMP/'bootstrap'/r for r in ('hia-seed-assembly','hia-seed-projector','hia-seed-backend','hia-seed-filter-pack','hia-independent-subprocess','hia-cold-process-owner','hia-cold-qualification-driver','tmp-seed-word','tmp-seed-cold-bulk-word'))]}
report={'schema':'hepta.current-frontend-history.actual-refusal-controls.v1','passed':False,'whole_cold_qualified':False,'source_controls':[],'native_controls':[],'inputs_before':{str(p):{**pin(b),'identity':s} for p,(b,s) in watched.items()}}
def save():(OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n')
def refuse(name,fn):
 try:fn()
 except (ValueError,KeyError) as e:report['source_controls'].append({'name':name,'refused':True,'reason':str(e)})
 else:raise AssertionError('accepted '+name)
started=time.monotonic_ns()
try:
 assert ctypes.CDLL(None).prctl(36,1,0,0,0)==0
 for role,row in m.FRONTEND_SOURCE_HISTORY.items():
  raw=(ROOT/(m.BOOT+role+'.hepta')).read_bytes();original=(BASE/'before'/(m.BOOT+role+'.hepta')).read_bytes();restored,fn=m.frontend_source_predecessor(raw,role);assert restored==original
  report['source_controls'].append({'name':role+':exact-whole-source-inverse','passed':True,'current':pin(raw),'historical':pin(restored)})
  for label,at in [('prefix',0),('function',row['offset']+100),('suffix',len(raw)-1)]:
   changed=bytearray(raw);changed[at]^=1;refuse(role+':changed-'+label,lambda b=bytes(changed),r=role:m.frontend_source_predecessor(b,r))
  refuse(role+':truncated',lambda b=raw[:-1],r=role:m.frontend_source_predecessor(b,r))
  refuse(role+':old-as-current',lambda b=original,r=role:m.frontend_source_predecessor(b,r))
  for key,value in [('offset',row['offset']+1),('historical_sha256','0'*64),('historical_function_sha256','0'*64)]:
   previous=row[key];row[key]=value
   try:refuse(role+':wrong-'+key,lambda b=raw,r=role:m.frontend_source_predecessor(b,r))
   finally:row[key]=previous
 # The documentation successor must emit the exact already executed native plan.
 build=m.Build(ROOT);m.stage_semantic(build);assert build.stages[0].p.pack()==(COMP/'stage0.hiacases').read_bytes()
 report['documentation_only_successor_same_complete_plan']=True
 def prefix_plan(role):
  stage=m.Build(ROOT).stage('source-history-control').semantic_roots()
  stage.seeds['word']=stage.bind('word-backend',2,0);stage.seeds['cold-bulk-word']=stage.bind('cold-word-backend',2,1)
  stage.frontend_pair(role,'word')
  nodes=stage.p.nodes;cut=next(i for i,(_,r) in enumerate(nodes) if r['label']==role+':complete-historical-source-identity')
  p=Plan();p.nodes=copy.deepcopy(nodes[:cut+1]);p.live=set();maximum=0
  for _,r in p.nodes:
   if r['id']:assert r['id'] not in p.live;p.live.add(r['id']);maximum=max(maximum,r['id'])
   if r['operation']==11:p.live.difference_update(r['args'])
  p.next_id=maximum+1
  predecessor=next(r['id'] for _,r in p.nodes if r['label']==role+':source-predecessor-from-current')
  current=next(r['id'] for _,r in p.nodes if r['label'].startswith('import:source-'))
  p.publish(predecessor,'historical.hepta');p.publish(current,'current.hepta');p.drop(*sorted(p.live))
  return p,stage.bindings
 def sealed(name,b,fds):
  fd=os.memfd_create(name,os.MFD_ALLOW_SEALING|os.MFD_CLOEXEC);fds.append(fd);at=0
  while at<len(b):at+=os.write(fd,b[at:])
  os.lseek(fd,0,0);fcntl.fcntl(fd,1033,15);assert fcntl.fcntl(fd,1034)==15;return fd
 def native(name,role,mutation=None):
  folder=OUT/name;folder.mkdir(mode=0o700);p,bindings=prefix_plan(role);original=(BASE/'before'/(m.BOOT+role+'.hepta')).read_bytes();current=(ROOT/(m.BOOT+role+'.hepta')).read_bytes();row=m.FRONTEND_SOURCE_HISTORY[role]
  if mutation in ('prefix','function','suffix'):
   changed=bytearray(current);at={'prefix':0,'function':row['offset']+100,'suffix':len(current)-1}[mutation];changed[at]^=1;current=bytes(changed)
  if mutation=='historical-function':
   i=next(i for i,(_,r) in enumerate(p.nodes) if r['label']==role+':historical-function-source');raw,meta=p.nodes[i];changed=bytearray(raw);changed[32+100]^=1;p.nodes[i]=(bytes(changed),meta)
  if mutation in ('historical-digest','current-digest'):
   marker=role+(':complete-historical-source-identity' if mutation=='historical-digest' else ':complete-current-source-identity');i=next(i for i,(_,r) in enumerate(p.nodes) if r['label']==marker)-1;raw,meta=p.nodes[i];assert meta['operation']==2 and len(raw)==64;changed=bytearray(raw);changed[-1]^=1;p.nodes[i]=(bytes(changed),meta)
  if mutation=='suffix-boundary':
   i=next(i for i,(_,r) in enumerate(p.nodes) if r['label']==role+':source-predecessor-from-current')-1;raw,meta=p.nodes[i];assert meta['operation']==3;changed=bytearray(raw);offset,size=struct.unpack_from('<2Q',raw,40);struct.pack_into('<2Q',changed,40,offset+1,size-1);p.nodes[i]=(bytes(changed),meta)
  plan=p.pack();(folder/'plan.hiacases').write_bytes(plan);fds=[]
  try:
   directory=os.open(folder,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW);fds.append(directory);imports=[]
   for binding in bindings:
    alias=binding['alias']
    if alias=='fast':b=watched[COMP/'bootstrap/hia-independent-subprocess'][0]
    elif alias=='cold':b=watched[COMP/'bootstrap/hia-cold-process-owner'][0]
    elif alias.startswith('bootstrap-'):b=watched[COMP/'bootstrap'/('hia-seed-assembly','hia-seed-projector','hia-seed-backend','hia-seed-filter-pack')[binding['index']]][0]
    elif alias=='word-backend':b=watched[COMP/'bootstrap/tmp-seed-word'][0]
    elif alias=='cold-word-backend':b=watched[COMP/'bootstrap/tmp-seed-cold-bulk-word'][0]
    else:assert binding['source']==m.BOOT+role+'.hepta';b=current
    imports.append((alias,sealed(alias,b,fds),b))
   pf=sealed('plan',plan,fds);journal=folder/'evidence.hiaqj';jf=os.open(journal,os.O_CREAT|os.O_EXCL|os.O_RDWR,0o600);fds.append(jf)
   words=[int.from_bytes(b'HIAQDR01','little'),os.getpid(),time.monotonic_ns()+20_000_000_000,directory,imports[0][1],imports[1][1],pf,jf,len(imports),len(plan),len(p.nodes)];request=struct.pack('<11Q',*words)+hashlib.sha256(plan).digest()+bytes(8)
   for alias,fd,b in imports:request+=struct.pack('<4Q',fd,len(b),len(alias),0)+hashlib.sha256(b).digest()+alias.encode().ljust(128,b'\0')
   rf=sealed('request',request,fds);(folder/'request.bin').write_bytes(request);begin=time.monotonic_ns();child=subprocess.Popen([str(COMP/'bootstrap/hia-cold-qualification-driver')],stdin=rf,stdout=subprocess.PIPE,stderr=subprocess.PIPE,pass_fds=fds,env={'PATH':'','LANG':'C','LC_ALL':'C'},start_new_session=True)
   try:stdout,stderr=child.communicate(timeout=20)
   except subprocess.TimeoutExpired:
    os.killpg(child.pid,signal.SIGKILL);child.communicate(timeout=3);raise
   elapsed=time.monotonic_ns()-begin;physical=journal.read_bytes();(folder/'stdout.bin').write_bytes(stdout);(folder/'stderr.bin').write_bytes(stderr)
   try:os.waitpid(-1,os.WNOHANG)
   except ChildProcessError:terminal='ECHILD'
   else:raise AssertionError('unexpected remaining child')
   assert not stderr
   if mutation is None:
    assert child.returncode==0 and len(stdout)==64 and stdout[:8]==b'HIAQOK01' and stdout[32:]==hashlib.sha256(physical).digest();assert (folder/'historical.hepta').read_bytes()==original and (folder/'current.hepta').read_bytes()==current
   else:assert child.returncode==1 and stdout==b'' and not (folder/'historical.hepta').exists() and not (folder/'current.hepta').exists()
   result={'name':name,'mutation':mutation,'role':role,'expected_exit':0 if mutation is None else 1,'actual_exit':child.returncode,'elapsed_ns':elapsed,'budget_seconds':20,'cleanup_terminal':terminal,'plan':pin(plan),'journal':pin(physical),'stdout':pin(stdout),'stderr':pin(stderr),'passed':True};report['native_controls'].append(result);save();print(json.dumps(result),flush=True)
  finally:
   for fd in reversed(fds):os.close(fd)
 for role in m.FRONTEND_SOURCE_HISTORY:native(role.rsplit('/',1)[1]+'-positive',role)
 role='seed_front_bulk/core_admission'
 for mutation in ('prefix','function','suffix','historical-function','historical-digest','current-digest','suffix-boundary'):native('reject-'+mutation,role,mutation)
 for p,(b,s) in watched.items():assert p.read_bytes()==b and identity(p)==s
 report.update(passed=True,all_inputs_full_bytes_and_8_stat_unchanged=True,source_control_count=len(report['source_controls']),native_control_count=len(report['native_controls']))
except BaseException:report['error']=traceback.format_exc();raise
finally:report['elapsed_ns']=time.monotonic_ns()-started;save();print(json.dumps({k:v for k,v in report.items() if k not in ('inputs_before','source_controls','native_controls')}),flush=True)
