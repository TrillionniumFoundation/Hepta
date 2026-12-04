"""One original D29 cold diagnostic. Preparation is separate; no automatic retry."""
from pathlib import Path
import base64,gzip,hashlib,json,os,resource,stat,struct,subprocess,sys,time,traceback

BASE=Path('/home/qian-qi/HeptaRuntimeTasks/hia-d29-cold-sync-diagnostic-a0c846c577cc-v1')
INPUTS=BASE/'inputs'
SOURCE=BASE/'source'
OBJECTS=BASE/'source-objects.git'
REFERENCE_OBJECTS=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f27-paired-cold-a0c846c577cc-v1/source-objects.git')
VENV=Path('/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/package-venv-v1/bin')
D29='e8a5be5ee8da35f89abd7205ca7da2af1e03c105'
D29_TREE='b013f5220880fd9b579a657f894378d23d454f06'
HEAD='52116449269c3d86307ba71d661dce05d5cc5f14'
TREE='d583d3c28e8a1bc0ce5115f4e9ec757cf459f0dc'
F26='3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
FIELDS=('st_dev','st_ino','st_mode','st_nlink','st_uid','st_gid','st_size','st_mtime_ns','st_ctime_ns')
GIT_ENV={'PATH':'/usr/bin:/bin','LANG':'C','LC_ALL':'C','HOME':str(BASE),'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0','GIT_TERMINAL_PROMPT':'0'}

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def physical(path):
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
  with os.fdopen(fd,'rb',closefd=False) as f:raw=f.read(before.st_size+1)
  stamp=lambda s:tuple(getattr(s,n) for n in FIELDS)
  assert len(raw)==before.st_size and stamp(before)==stamp(os.fstat(fd))==stamp(path.lstat())
  return raw,stamp(before)
 finally:os.close(fd)

def write(path,raw):
 assert path.is_relative_to(BASE) and not any(p.is_symlink() for p in (path,*path.parents))
 path.parent.mkdir(parents=True,exist_ok=True)
 with path.open('xb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
 assert path.read_bytes()==raw

def save(path,value):write(path,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def git(root,*args,data=None,timeout=60):
 return subprocess.check_output(['/usr/bin/git','--no-replace-objects','-C',str(root),*args],env=GIT_ENV,input=data,timeout=timeout)

def check_source(rows):
 assert git(SOURCE,'rev-parse','HEAD').decode().strip()==HEAD
 assert git(SOURCE,'rev-parse','HEAD^{tree}').decode().strip()==TREE
 assert git(SOURCE,'status','--porcelain','--untracked-files=all').strip()==b''
 assert len(rows)==8603
 stamps=[]
 for row in rows:
  raw,stamp=physical(SOURCE/row['path'])
  assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')},row['path']
  assert stat.S_IMODE(stamp[2])=={'100644':0o644,'100755':0o755}[row['mode']],row['path']
  stamps.append({'path':row['path'],'stamp':stamp})
 actual=[]
 for entry in git(SOURCE,'ls-tree','-rlz','--full-tree','HEAD').split(b'\0'):
  if not entry:continue
  meta,name=entry.split(b'\t',1);mode,kind,oid,size=meta.decode().split();assert kind=='blob'
  actual.append((name.decode(),mode,oid,int(size)))
 assert sorted(actual)==sorted((r['path'],r['mode'],r['git_blob'],r['bytes']) for r in rows)
 return stamps

def resources():
 paths=['/proc/sys/kernel/random/boot_id','/proc/pressure/cpu','/proc/pressure/io','/proc/pressure/memory','/proc/meminfo','/proc/self/cgroup']
 files={}
 for name in paths:
  p=Path(name)
  if p.is_file():files[name]=p.read_text()
 for name in ('cpu.max','cpu.stat','cpu.pressure','io.stat','io.pressure','memory.current','memory.max','memory.pressure'):
  p=Path('/sys/fs/cgroup')/name
  if p.is_file():files[str(p)]=p.read_text()
 v=os.statvfs(BASE)
 return {'wall_ns':time.time_ns(),'monotonic_ns':time.monotonic_ns(),'cpu_count':os.cpu_count(),
  'cpu_affinity':sorted(os.sched_getaffinity(0)),'load_average':os.getloadavg(),
  'cpu_model':next((s.split(':',1)[1].strip() for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')),None),
  'statvfs_available_bytes':v.f_bavail*v.f_frsize,'statvfs_available_inodes':v.f_favail,
  'read_only_resources':files,'IO_and_CPU_observations_not_causal_attribution':True}

def tool_identity(expected):
 actual={}
 for name in ('python','clang','strace','git','bash'):
  wanted=expected[name];path=Path(wanted['requested']);resolved=path.resolve(strict=True)
  raw,stamp=physical(resolved)
  assert str(resolved)==wanted['resolved'] and pin(raw)==wanted['pin'],name
  actual[name]={'requested':str(path),'resolved':str(resolved),'pin':pin(raw),'stamp':stamp}
 raw,stamp=physical(VENV.parent/'pyvenv.cfg')
 assert pin(raw)==expected['pyvenv']['pin']
 actual['pyvenv']={'pin':pin(raw),'stamp':stamp}
 script="import importlib.metadata,json,sys;print(json.dumps({'version':sys.version,'executable':sys.executable,'base_executable':sys._base_executable,'prefix':sys.prefix,'packages':{n:importlib.metadata.version(n) for n in ('setuptools','wheel','z3-solver','jsonschema')}},sort_keys=True))"
 result=subprocess.check_output([str(VENV/'python'),'-I','-B','-c',script],timeout=15)
 actual['runtime']=json.loads(result);assert actual['runtime']==expected['runtime']
 return actual

def manifest(raw):
 assert raw[:8]==b'HIASXM01'
 count,version,reserved=struct.unpack_from('<3Q',raw,8);assert version==1 and reserved==0
 rows={};at=32
 for _ in range(count):
  assert at+48<=len(raw)
  n,size=struct.unpack_from('<2Q',raw,at);assert 0<n<=4095 and at+48+n<=len(raw)
  name=raw[at+48:at+48+n].decode('ascii');assert name not in rows
  rows[name]={'bytes':size,'sha256':raw[at+16:at+48].hex()};at+=48+n
 assert at==len(raw) and list(rows)==sorted(rows)
 return rows

def owner(raw):
 assert raw[:8]==b'HIACOR01' and len(raw)>=256
 w=struct.unpack_from('<32Q',raw)
 assert w[18]<=4096 and w[16]<=16384 and len(raw)==256+w[18]*48+w[16]*40
 assert w[6:8]==(180,3000000000) and w[5]-w[4]==180000000000 and w[20]-w[19]==3000000000
 assert w[25:]==(4096,16384,65536,1,0,0,0)
 children=[struct.unpack_from('<6Q',raw,256+i*48) for i in range(w[18])]
 events=[struct.unpack_from('<5Q',raw,256+w[18]*48+i*40) for i in range(w[16])]
 keys={(c[0],c[1]):c for c in children};assert len(keys)==len(children)
 assert all(c[4]==w[2] and c[5]<=3 for c in children)
 for i,e in enumerate(events):
  assert 1<=e[0]<=5 and w[4]<=e[1]<=w[23] and (i==0 or events[i-1][1]<=e[1])
  if e[0] in (2,4,5):assert (e[2],e[3]) in keys
 for c in children:
  assert sum(e[0]==2 and e[2:4]==c[:2] and e[4]==c[2] for e in events)==1
  assert sum(e[0]==4 and e[2:4]==c[:2] and e[4]==9 for e in events)==bool(c[5]&1)
  assert sum(e[0]==5 and e[2:4]==c[:2] for e in events)==bool(c[5]&2)
 derived=0
 if w[9]!=0 or w[11]!=1 or w[22]!=1:derived=1
 if w[10]!=0:derived=2
 if w[15]!=0:derived=3
 if w[14]!=0:derived=4
 if w[12]!=1 or w[13]!=1 or w[21]!=0 or w[17]!=0:derived=5
 assert w[1]==derived
 return {'raw':pin(raw),'header_u64_decimal':list(map(str,w)),'children_u64_decimal':[list(map(str,c)) for c in children],
  'events_u64_decimal':[list(map(str,e)) for e in events],'status':w[1],
  'request_to_cleanup_ns':w[19]-w[4],'cleanup_to_report_ns':w[23]-w[19],
  'request_budget_ns':w[5]-w[4],'cleanup_budget_ns':w[20]-w[19],
  'cleanup_within_original_budget':w[23]<=w[20],'kernel_echild':w[13]==1,'final_scan_empty':w[12]==1,
  'leader_reaped':w[22]==1,'all_recorded_PID_start_identities_reaped':all(c[5]&2 for c in children),
  'qualification_granted':False,'failure_never_reclassified_by_reader':True}

def load_inputs(spec):
 inputs={}
 for row in spec['inputs']:
  name=row['name'];assert '/' not in name and name not in inputs
  raw,unused=physical(INPUTS/name);assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
  inputs[name]=raw
 source=gzip.decompress(inputs['candidate-source.json.gz'])
 assert pin(source)==spec['candidate_inventory'];rows=json.loads(source)
 assert len(rows)==8603 and sum(r['bytes'] for r in rows)==563976755
 native=manifest(inputs['expected-source.manifest.hiasxm'])
 assert len(native)==1897 and 'tools/build_hia_native_distribution.py' not in native
 mapping={r['path']:r for r in rows}
 assert all(mapping[n]['bytes']==v['bytes'] and mapping[n]['sha256']==v['sha256'] for n,v in native.items())
 phases=json.loads(inputs['expected-phases.json'])
 assert len(phases)==60 and sum(r['node_count'] for r in phases)==479882
 return inputs,rows,native,phases

def prepare(spec,spec_pin):
 assert not SOURCE.exists() and not OBJECTS.exists() and not (BASE/'prepare-result.json').exists()
 inputs,rows,native,phases=load_inputs(spec)
 assert REFERENCE_OBJECTS.is_dir() and not REFERENCE_OBJECTS.is_symlink()
 reference_refs=git(REFERENCE_OBJECTS,'for-each-ref','--format=%(refname) %(objectname)')
 assert git(REFERENCE_OBJECTS,'rev-parse','refs/heads/pin-4cbb60195bc18eb7c9d82d08a5813b2e6b3de64f').decode().strip()=='4cbb60195bc18eb7c9d82d08a5813b2e6b3de64f'
 before=resources();save(BASE/'resources-before-materialization.json',before)
 started=time.monotonic_ns()
 r=subprocess.run(['/usr/bin/git','init','--bare','--object-format=sha1',str(OBJECTS)],env=GIT_ENV,capture_output=True,timeout=30)
 write(BASE/'git-init.stdout',r.stdout);write(BASE/'git-init.stderr',r.stderr);assert r.returncode==0
 write(OBJECTS/'objects/info/alternates',(str(REFERENCE_OBJECTS/'objects')+'\n').encode())
 write(OBJECTS/'shallow',('\n'.join(sorted((F26,D29)))+'\n').encode())
 pack=b''.join(inputs[row['name']] for row in spec['pack_parts'])
 assert pin(pack)==spec['pack'] and pack[:4]==b'PACK' and hashlib.sha1(pack[:-20]).digest()==pack[-20:]
 result=git(OBJECTS,'index-pack','--strict','--stdin',data=pack,timeout=60);write(BASE/'index-pack.stdout',result)
 for record in spec['commits']:
  raw=git(OBJECTS,'cat-file','commit',record['head'])
  assert pin(raw)==record['raw'] and raw.startswith(('tree '+record['tree']+'\nparent '+record['parent']+'\n').encode())
 git(OBJECTS,'update-ref','refs/heads/owned-diagnostic',HEAD)
 git(OBJECTS,'symbolic-ref','HEAD','refs/heads/owned-diagnostic')
 r=subprocess.run(['/usr/bin/git','--git-dir='+str(OBJECTS),'worktree','add','--detach',str(SOURCE),HEAD],
  env=GIT_ENV,capture_output=True,timeout=120,umask=0o022)
 write(BASE/'checkout.stdout',r.stdout);write(BASE/'checkout.stderr',r.stderr);assert r.returncode==0
 stamps=check_source(rows);save(BASE/'prepared-source-stamps.json',stamps)
 assert git(REFERENCE_OBJECTS,'for-each-ref','--format=%(refname) %(objectname)')==reference_refs
 r=subprocess.run(['/usr/bin/git','--git-dir='+str(OBJECTS),'fsck','--full','--strict','--no-reflogs'],
  env=GIT_ENV,capture_output=True,timeout=60)
 write(BASE/'fsck.stdout',r.stdout);write(BASE/'fsck.stderr',r.stderr);assert r.returncode==0
 after=resources();save(BASE/'resources-after-materialization.json',after)
 report={'schema':'hepta.D29.sync-diagnostic-preparation.v1','passed':True,'native_executed':False,
  'spec':spec_pin,'head':HEAD,'tree':TREE,'base_head':D29,'base_tree':D29_TREE,'files':len(rows),
  'bytes':sum(r['bytes'] for r in rows),'whole_source_bytes_Git_SHA_modes_verified':True,
  'private_shallow_boundaries':[F26,D29],'full_history_claimed':False,
  'reference_bare_refs_unchanged':True,'only_private_bare_and_new_worktree_written':True,
  'elapsed_ns':time.monotonic_ns()-started,'new_source_logical_bytes_written':sum(r['bytes'] for r in rows),
  'original_historical_failures_unchanged':True}
 save(BASE/'prepare-result.json',report);print(json.dumps(report,sort_keys=True),flush=True)

def usage():
 r=resource.getrusage(resource.RUSAGE_CHILDREN)
 return {n:getattr(r,n) for n in ('ru_utime','ru_stime','ru_maxrss','ru_inblock','ru_oublock','ru_nvcsw','ru_nivcsw')}

def execute(spec,spec_pin):
 prep=json.loads(physical(BASE/'prepare-result.json')[0]);assert prep['passed'] and prep['spec']==spec_pin
 inputs,rows,native,phases=load_inputs(spec)
 out=BASE/'execution';assert not out.exists();out.mkdir(mode=0o700);(out/'runtime').mkdir(mode=0o700)
 before=check_source(rows);save(out/'source-before.json',before)
 expected_tools=json.loads(inputs['original-A1-tools-before.json']);tools=tool_identity(expected_tools);save(out/'tools-before.json',tools)
 write(out/'original-cold.sh',inputs['original-cold.sh']);write(out/'github-env',b'')
 env={'PATH':str(VENV)+':/usr/bin:/bin','HOME':str(out),'LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC',
  'PYTHONDONTWRITEBYTECODE':'1','RUNNER_TEMP':str(out/'runtime'),'GITHUB_ENV':str(out/'github-env'),
  'GITHUB_WORKSPACE':str(SOURCE),'CLANG':'/usr/bin/clang-20','HEPTA_CLANG':'/usr/bin/clang-20',
  'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
 command=['/bin/bash','--noprofile','--norc','-e','-o','pipefail',str(out/'original-cold.sh')]
 request={'schema':'hepta.D29.sync-diagnostic-native-invocation.v1','head':HEAD,'tree':TREE,'base_D29':D29,
  'command':command,'cwd':str(SOURCE),'environment':env,'original_script':pin(inputs['original-cold.sh']),
  'original_nested_cold_seconds':180,'original_nested_cleanup_seconds':3,'original_observer_seconds':756,
  'original_coordinator_bootstrap_and_cold_envelopes_seconds':[360,360],'coordinator_each_cleanup_seconds':3,
  'phase_workers':2,'archive_workers':1,'phases':60,'planned_records':479882,
  'observation_only_strace_argv_delta':['-ttt','-T','fsync','fdatasync'],'native_source_count':1897,
  'not_original_qualification':'Observer instrumentation may perturb runtime; no qualification or performance gain is granted.',
  'resource_before':resources(),'usage_before':usage(),'wall_started_ns':time.time_ns(),'monotonic_started_ns':time.monotonic_ns()}
 save(out/'request.json',request);print(json.dumps({'stage':'STARTED_ORIGINAL_COLD_DIAGNOSTIC','head':HEAD},sort_keys=True),flush=True)
 start=time.monotonic_ns();returncode=None;failure=None
 try:
  with (out/'stdout.bin').open('xb') as stdout,(out/'stderr.bin').open('xb') as stderr:
   child=subprocess.run(command,cwd=SOURCE,env=env,stdout=stdout,stderr=stderr,check=False)
   returncode=child.returncode;stdout.flush();stderr.flush();os.fsync(stdout.fileno());os.fsync(stderr.fileno())
 except BaseException:failure=traceback.format_exc()
 elapsed=time.monotonic_ns()-start
 report={'schema':'hepta.D29.sync-diagnostic-result.v1','source_head':HEAD,'source_tree':TREE,'base_D29':D29,
  'returncode':returncode,'original_command_elapsed_ns':elapsed,'original_qualification_granted':False,
  'performance_gain_claimed':False,'native_was_invoked':True,'source_and_custody_error':failure,
  'resource_after':resources(),'usage_after':usage(),'usage_maxrss_is_cumulative_child_high_water_not_per_case_peak':True}
 try:
  selected={}
  for rel in ['stdout.bin','stderr.bin','runtime/hia-cold.native-cold.observer/build.json',
   'runtime/hia-cold.native-cold.observer/native-owner.stdout','runtime/hia-cold.native-cold.observer/native-owner.stderr',
   'runtime/hia-cold.native-cold.observer/native-owner.exec.trace',
   'runtime/hia-cold.native-cold/toolchain/process-owner.receipt','runtime/hia-cold.native-cold/cold/process-owner.receipt',
   'runtime/hia-cold.native-cold/toolchain/toolchain.manifest.hiasxm','runtime/hia-cold.native-cold/toolchain/source.manifest.hiasxm',
   'runtime/hia-cold.native-cold/00-bootstrap.receipt','runtime/hia-cold.native-cold/01-cold.receipt',
   'runtime/hia-cold.native-cold/cold/master.receipt','runtime/hia-cold.json','runtime/hia-cold.generations.json']:
   path=out/rel
   if path.exists():selected[rel]=pin(physical(path)[0])
  report['retained_selected_original_files']=selected
  report['owners']={}
  for stage in ('toolchain','cold'):
   path=out/'runtime/hia-cold.native-cold'/stage/'process-owner.receipt'
   if path.exists():report['owners'][stage]=owner(physical(path)[0])
  observation=out/'runtime/hia-cold.native-cold.observer/build.json'
  if observation.exists():
   value=json.loads(physical(observation)[0]);assert value['source_head']==HEAD
   assert len(value['calls'])==1 and value['calls'][0]['timeout_seconds']==756
   report['observer']=value
  toolmanifest=out/'runtime/hia-cold.native-cold/toolchain/toolchain.manifest.hiasxm'
  if toolmanifest.exists():assert physical(toolmanifest)[0]==inputs['expected-toolchain.manifest.hiasxm']
  sourcemanifest=out/'runtime/hia-cold.native-cold/toolchain/source.manifest.hiasxm'
  if sourcemanifest.exists():assert physical(sourcemanifest)[0]==inputs['expected-source.manifest.hiasxm']
  if returncode==0:
   raw=physical(out/'runtime/hia-cold.json')[0];cold=json.loads(raw)
   assert raw==physical(out/'runtime/hia-cold.native-cold/cold/final-cold.json')[0]
   assert cold['status']=='NATIVE_COLD_SELFHOST_REPLAY_PASS' and cold['returncode']==0
   assert (cold['qualification_wall_limit_seconds'],cold['cleanup_wall_limit_seconds'])==(180,3)
   assert all(v is True for v in cold['checks'].values())
   fields=('id','kind','family','label','plan_sha256','node_count')
   assert [{k:r[k] for k in fields} for r in cold['phases']]==phases
   assert all(r['nodes_retained']==r['node_count'] and r['returncode']==0 and r['sealed'] and r['cleanup_complete'] for r in cold['phases'])
   assert {k:cold['scheduler'][k] for k in ('phase_workers','archive_workers','max_pending_archives','max_unsealed_phases')}=={'phase_workers':2,'archive_workers':1,'max_pending_archives':2,'max_unsealed_phases':4}
   assert cold['source_manifest']=={n:v['sha256'] for n,v in native.items()}
   assert set(report['owners'])=={'toolchain','cold'} and all(r['status']==0 for r in report['owners'].values())
   report['all_original_plan_rows_and_checks_observed_passing_with_instrumentation']=True
  assert check_source(rows)==before and tool_identity(expected_tools)==tools
  report['all_source_bytes_modes_nine_field_stamps_and_tools_unchanged']=True
 except BaseException:
  report['source_and_custody_error']=traceback.format_exc()
 report['no_retry_or_continuation']=True;report['all_raw_outputs_remain_in_owned_execution_directory']=True
 save(out/'result.json',report)
 print(json.dumps({'stage':'TERMINAL_DIAGNOSTIC','returncode':returncode,'custody_error':report['source_and_custody_error'] is not None,
  'original_command_elapsed_ns':elapsed,'qualification_granted':False},sort_keys=True),flush=True)
 raise SystemExit(2 if report['source_and_custody_error'] else (returncode if returncode is not None else 2))

def main():
 assert len(sys.argv)==4 and Path(__file__).resolve()==INPUTS/'run_diagnostic.py'
 mode=sys.argv[1];assert mode in ('prepare','execute')
 raw,unused=physical(INPUTS/'spec.json');assert len(raw)==int(sys.argv[2]) and pin(raw)['sha256']==sys.argv[3]
 spec=json.loads(raw);assert spec['head']==HEAD and spec['tree']==TREE and spec['base_head']==D29
 assert spec['native_execution_before_root_GO'] is False and spec['original_cold_budget']==[180,3]
 assert BASE.is_dir() and not BASE.is_symlink()
 if mode=='prepare':prepare(spec,pin(raw))
 else:execute(spec,pin(raw))
if __name__=='__main__':main()
