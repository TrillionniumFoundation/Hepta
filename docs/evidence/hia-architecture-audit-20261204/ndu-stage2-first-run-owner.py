"""Unexecuted matching-stage2 ordinary source/preparation owner review template.
The complete source specification and three reviewed inputs are fixed below.
No current compiler/cold/installed qualification follows from source preparation.
"""
from __future__ import annotations
import ast,base64,ctypes,difflib,hashlib,json,os,signal,stat,struct,subprocess,sys,tempfile,time,traceback
from pathlib import Path
def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def identity(st):
    return {name: getattr(st, name) for name in (
        "st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid",
        "st_size", "st_mtime_ns", "st_ctime_ns")}

def file_pin(path, *, expected=None, owner=None, expected_nlink=1):
    path = Path(path)
    require(path.is_absolute() and path.resolve() == path, "noncanonical input")
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == expected_nlink,
                "input regular-file/link-count identity changed")
        require(owner is None or before.st_uid == owner, "input owner changed")
        digest = hashlib.sha256()
        count = 0
        while block := os.read(fd, 1024 * 1024):
            digest.update(block)
            count += len(block)
        require(identity(os.fstat(fd)) == identity(before)
                and identity(os.stat(path, follow_symlinks=False)) == identity(before),
                "input changed during complete read")
        result = {"path": str(path), "bytes": count, "sha256": digest.hexdigest(),
                  "physical": identity(before)}
        require(expected is None or all(result[k] == v for k, v in expected.items()),
                "input differs from expected complete pin")
        return result
    finally:
        os.close(fd)

def proc_row(pid):
    raw = Path(f"/proc/{pid}/stat").read_text()
    end = raw.rfind(")")
    columns = raw[end + 2:].split()
    return {"pid": pid, "ppid": int(columns[1]), "start_ticks": int(columns[19]),
            "state": columns[0], "pgrp": int(columns[2])}

def direct_children():
    rows = []
    for path in Path("/proc").iterdir():
        if path.name.isdecimal():
            try:
                row = proc_row(int(path.name))
            except (FileNotFoundError, ProcessLookupError):
                continue
            if row["ppid"] == os.getpid():
                rows.append(row)
    return rows

def sha(raw):return hashlib.sha256(raw).hexdigest()

def write_new(path,raw,mode=0o600):
 path=Path(path);path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode)
 try:
  with os.fdopen(fd,"wb",closefd=False) as f:f.write(raw);f.flush();os.fsync(fd)
 finally:os.close(fd)
 return file_pin(path,owner=os.getuid())

def json_new(path,value):
 return write_new(path,(json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode())

def usage(v):
 return {n:getattr(v,n) for n in ("ru_utime","ru_stime","ru_maxrss","ru_inblock","ru_oublock","ru_minflt","ru_majflt","ru_nvcsw","ru_nivcsw")}

def send_owned(row,sig,events):
 fd=os.pidfd_open(row["pid"],0)
 try:
  now=proc_row(row["pid"])
  require(now["ppid"]==os.getpid() and now["start_ticks"]==row["start_ticks"],"owned child identity changed")
  signal.pidfd_send_signal(fd,sig);events.append({**row,"signal":int(sig),"monotonic_ns":time.monotonic_ns()})
 finally:os.close(fd)

def cleanup(deadline,leader,record,child):
 started=time.monotonic_ns();reaped=[];signals=[];sent=set()
 while True:
  try:pid,status,ru=os.wait4(-1,os.WNOHANG)
  except ChildProcessError:return {"complete":True,"observed_echild":True,"elapsed_ns":time.monotonic_ns()-started,"reaped":reaped,"signals":signals,"remaining":[]}
  if pid:
   item={"pid":pid,"wait_status":status,"returncode":os.waitstatus_to_exitcode(status),"rusage":usage(ru),"observed_ns":time.monotonic_ns()};reaped.append(item)
   if pid==leader:record["wait4"]=item;record["returncode"]=item["returncode"];child.returncode=item["returncode"]
   continue
  now=time.monotonic_ns()
  if now>=deadline:return {"complete":False,"observed_echild":False,"elapsed_ns":now-started,"reaped":reaped,"signals":signals,"remaining":direct_children()}
  sig=signal.SIGKILL
  for row in direct_children():
   key=(row["pid"],row["start_ticks"])
   if key in sent:continue
   try:send_owned(row,sig,signals);sent.add(key)
   except (ProcessLookupError,FileNotFoundError):continue
  time.sleep(min(.005,max(0,(deadline-time.monotonic_ns())/1e9)))

def run(name,argv,timeout,*,cwd=None,check=True):
 row={"name":name,"argv":list(map(str,argv)),"cwd":str(cwd or ROOT),"timeout_seconds":timeout,"automatic_retry":False,"environment":dict(ENV)}
 child=None;deadline_cleanup=None;started=None
 stdout=ROOT/(name+".stdout");stderr=ROOT/(name+".stderr")
 print(json.dumps({"phase":name,"argv":row["argv"],"timeout_seconds":timeout}),flush=True)
 with stdout.open("xb") as out,stderr.open("xb") as err:
  try:
   started=time.monotonic_ns();deadline=started+int(timeout*1e9);row["started_ns"]=started;row["deadline_ns"]=deadline
   child=subprocess.Popen(row["argv"],cwd=row["cwd"],env=ENV,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True)
   row["original_child"]=proc_row(child.pid)
   require(row["original_child"]["ppid"]==os.getpid() and row["original_child"]["pgrp"]==child.pid,"original child ownership")
   while True:
    pid,status,ru=os.wait4(child.pid,os.WNOHANG);now=time.monotonic_ns()
    if pid:
     record={"pid":pid,"wait_status":status,"returncode":os.waitstatus_to_exitcode(status),"rusage":usage(ru),"observed_ns":now}
     row["wait4"]=record;row["returncode"]=record["returncode"];child.returncode=record["returncode"];row["timed_out"]=False;break
    if now>=deadline:
     row["timed_out"]=True;deadline_cleanup=now+3000000000;row["deadline_signal"]=[]
     try:send_owned(row["original_child"],signal.SIGKILL,row["deadline_signal"])
     except (ProcessLookupError,FileNotFoundError):pass
     break
    time.sleep(min(.002,max(0,(deadline-now)/1e9)))
   row["observed_wall_ns"]=now-started
  except BaseException:row["observer_error"]=traceback.format_exc();deadline_cleanup=deadline_cleanup or time.monotonic_ns()+3000000000
  finally:
   deadline_cleanup=deadline_cleanup or time.monotonic_ns()+3000000000
   row["cleanup"]=cleanup(deadline_cleanup,child.pid if child else None,row,child)
   out.flush();err.flush();os.fsync(out.fileno());os.fsync(err.fileno())
 row["stdout"]=file_pin(stdout,owner=os.getuid());row["stderr"]=file_pin(stderr,owner=os.getuid())
 if row["stdout"]["bytes"]<=65536:row["stdout_utf8"]=stdout.read_text(errors="backslashreplace")
 if row["stderr"]["bytes"]<=65536:row["stderr_utf8"]=stderr.read_text(errors="backslashreplace")
 row["passed"]=row.get("returncode")==0 and not row.get("timed_out",True) and not row.get("observer_error") and row["cleanup"]["observed_echild"]
 row["receipt"]=json_new(ROOT/(name+".command.json"),row);REPORT["commands"].append(row)
 require(row["cleanup"]["observed_echild"],"owned child cleanup incomplete")
 if check:require(row["passed"],"command failed: "+name)
 return row

def git(root,*args):
 return subprocess.check_output(["git","-C",str(root),*args],env=ENV,timeout=30)

def exact_file(path,n,digest):
 return file_pin(path,owner=os.getuid(),expected={"bytes":n,"sha256":digest})

BASE='8b284fb584bf9c414b509a1511430e924aed9137'
TREE='cbb035d88910457f1ad2f663ae0efc75ef462cf1'
CED5=Path('/home/qq/.cache/hia-audit/function-lookup-stage2-b97a4df5-w0o0wg6q')
CLONE_SEED=CED5/'s'
ORIGIN=Path('/home/qq/.cache/hia-audit/f31d-cold-b97a4df5-fmmxn4nu')
SEED=ORIGIN/'s'
PRESEED=ORIGIN/'out/preseed'
PY='/home/qq/.cache/hia-audit/agent-proof-eb8c-b97a4df5-19j59qlx/venv/bin/python'
CONTRACT='docs/HIA_SELFHOST_CORE_SUPPORT.json'
EXPECTED_NEW={
 'tools/hia_source_preimage_spans.py',
 'tests/test_hia_source_preimage_spans.py',
}
GENERATED={
 'examples/hia_bootstrap/ndu_package_members.hepta',
 'examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd',
 CONTRACT,
}
PORTABLE_PIN=('hepta/hia_default_native_pin.py',97,
 '5cc6c54f6f380372159bc19c605c86313ac308a3bb0929dd77484c4f1e6c2448')
ROOT=None
ENV=None
REPORT={}
# Filled only after the independent matching-stage2 source bundle is complete.
REVIEWED={
  "spec": {
    "path": "/home/qq/.cache/hia-audit/stage2-matching-fusion-inputs-b97a4df5-v1.json",
    "bytes": 50296,
    "sha256": "348f9412afe7682c4ebf27953e8c833a5c753a8e408c26c240bb69361ea5a845",
    "name": "fusion-inputs.json"
  },
  "controls": {
    "path": "/home/qq/.cache/hia-audit/stage2-matching-source-controls-b97a4df5-v1.py",
    "bytes": 9590,
    "sha256": "8333b6a4705a921f398a9c348e1cd48486296fc64bc6585ffc3b39162a5c876c",
    "name": "source-controls.py"
  },
  "original21": {
    "path": "/home/qq/.cache/hia-audit/stage1-semantic-controls-b97a4df5-v3.py",
    "bytes": 21697,
    "sha256": "36ba51aa5f6f67f7e2cb575c0e6e4375f9abe9f31349af448d7548c143988805",
    "name": "original21-controls.py"
  }
}

def unique_object(pairs):
 result={}
 for key,value in pairs:
  require(key not in result,'duplicate JSON key')
  result[key]=value
 return result

def decode_json(raw):
 return json.loads(raw,object_pairs_hook=unique_object)

def content_pin(record):
 return {'bytes':record['bytes'],'sha256':record['sha256']}

def source_inventory(source,*,clean,new_paths):
 require(git(source,'rev-parse','HEAD').strip().decode()==BASE
         and git(source,'rev-parse','HEAD^{tree}').strip().decode()==TREE,
         'exact source Git identity')
 require(new_paths in (set(),EXPECTED_NEW),'only two exact new source paths')
 if clean:
  require(not new_paths and git(source,'status','--porcelain=v1','--untracked-files=all')==b'',
          'fresh source not pristine')
 rows={}
 for item in git(source,'ls-tree','-rz','--full-tree','HEAD').split(b'\0'):
  if not item:continue
  meta,name=item.split(b'\t',1)
  mode,kind,blob=meta.split()
  relative=name.decode('utf-8')
  require(mode in (b'100644',b'100755') and kind==b'blob'
          and relative not in rows and not relative.startswith('/')
          and all(x not in ('','.','..') for x in relative.split('/')),
          'source Git entry domain')
  path=source/relative
  pin=file_pin(path,owner=os.getuid())
  require(stat.S_IMODE(pin['physical']['st_mode'])==(0o755 if mode==b'100755' else 0o644),
          'source physical mode: '+relative)
  raw=path.read_bytes()
  require(content_pin(pin)=={'bytes':len(raw),'sha256':sha(raw)}
          and file_pin(path,owner=os.getuid())==pin,'source complete stable read: '+relative)
  actual_blob=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
  if clean:require(actual_blob==blob.decode(),'source full Git blob: '+relative)
  rows[relative]={'bytes':len(raw),'sha256':sha(raw),'actual_git_blob':actual_blob,
                  'base_git_blob':blob.decode(),'git_mode':mode.decode()}
 require(len(rows)==8700,'complete exact F8b tracked inventory')
 for relative in sorted(new_paths):
  require(relative not in rows,'new source path was already tracked')
  pin=file_pin(source/relative,owner=os.getuid())
  require(stat.S_IMODE(pin['physical']['st_mode'])==0o644,'new source physical mode')
  raw=(source/relative).read_bytes()
  require(content_pin(pin)=={'bytes':len(raw),'sha256':sha(raw)}
          and file_pin(source/relative,owner=os.getuid())==pin,'new source stable read')
  rows[relative]={'bytes':len(raw),'sha256':sha(raw),
                  'actual_git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),
                  'base_git_blob':None,'git_mode':'100644'}
 actual=set()
 for directory,dirs,files in os.walk(source,followlinks=False):
  here=Path(directory)
  if here==source:dirs[:]=[name for name in dirs if name!='.git']
  for name in dirs:
   require(not (here/name).is_symlink(),'source directory alias')
  for name in files:actual.add((here/name).relative_to(source).as_posix())
 require(actual==set(rows),'source inventory has a missing, ignored or untracked file')
 unknown=set(x.decode('utf-8') for x in
             git(source,'ls-files','--others','--exclude-standard','-z').split(b'\0') if x)
 require(unknown==new_paths,'untracked source domain differs')
 require(len(rows)==8700+len(new_paths),'complete source physical inventory')
 return rows

def retained_inputs():
 require(type(REVIEWED) is dict and set(REVIEWED)=={'spec','controls','original21'},
         'final matching source inputs have not been frozen')
 result={};raws={}
 for name,row in REVIEWED.items():
  before=exact_file(row['path'],row['bytes'],row['sha256'])
  raw=Path(row['path']).read_bytes()
  require(content_pin(before)=={'bytes':len(raw),'sha256':sha(raw)}
          and file_pin(row['path'],owner=os.getuid())==before,'reviewed input drift')
  copy=write_new(ROOT/'reviewed'/row['name'],raw,0o400)
  require(content_pin(copy)==content_pin(before),'reviewed input copy')
  result[name]={'original':before,'retained':copy};raws[name]=raw
 return result,raws

def input_bundle(spec,reviewed):
 copies={}
 require(len(spec['source_bundles'])==2,'exact two matching source bundles')
 for index,row in enumerate(spec['source_bundles']):
  before=exact_file(row['path'],row['bytes'],row['sha256'])
  raw=Path(row['path']).read_bytes()
  require(content_pin(before)=={'bytes':len(raw),'sha256':sha(raw)}
          and file_pin(row['path'],owner=os.getuid())==before,'source bundle drift')
  copy=write_new(ROOT/'reviewed'/('source-bundle-%02d.json'%index),raw,0o400)
  value=decode_json(raw)
  require(value['schema']=='hepta.hia.ndu.matching-stage2.complete-source-part.v1'
          and value['variant']=='matching-ced5-stage2-v1' and value['base_commit']==BASE
          and value['scope']=='COMPLETE_REVIEWABLE_SOURCE_CANDIDATE_NOT_EXECUTED'
          and value['total_files']==27 and value['parts']==2 and value['part']==index+1,
          'complete matching source bundle provenance')
  require(type(value.get('files')) is list and len(value['files'])==row['source_entries'],
          'source bundle files domain')
  names=[entry['path'] for entry in value['files']]
  require(len(names)==len(set(names)),'duplicate source bundle file')
  copies[index]={'original':before,'retained':copy,'value':value}
 REPORT['source_bundle_inputs']={str(k):{key:value[key] for key in ('original','retained')}
                                  for k,value in copies.items()}
 return copies

def stage2_inputs(spec):
 expected=spec['retained_compiler_source']
 require(expected['job']=='ai395:1a24415436e-e37d-ced5'
         and expected['request_sha256']=='7832bd9c911e441eed53bfd0ff53d4398495f8c69deccb0a65ea160db88be56a',
         'actual stage2 source producer identity')
 result={};raws={}
 for row in expected['files']:
  relative=row['path'];path=CLONE_SEED/relative
  require(relative in {'tools/generate_hia_selfhost.py','tools/hia_selfhost_names.py',
                        'examples/hia_bootstrap/selfhost.hepta'},'retained compiler source domain')
  before=exact_file(path,row['current']['bytes'],row['current']['sha256'])
  raw=path.read_bytes()
  require(content_pin(before)=={'bytes':len(raw),'sha256':sha(raw)}
          and file_pin(path,owner=os.getuid())==before,'retained compiler source drift')
  result[relative]=before;raws[relative]=raw
 require(len(result)==3,'complete retained stage2 source domain')
 producer=expected['producer_report']
 before=exact_file(producer['path'],producer['bytes'],producer['sha256'])
 raw=Path(producer['path']).read_bytes()
 require(content_pin(before)=={'bytes':len(raw),'sha256':sha(raw)}
         and file_pin(producer['path'],owner=os.getuid())==before,'producer report drift')
 REPORT['retained_compiler_source_inputs']=result
 REPORT['retained_compiler_source_report']={'original':before,
         'retained':write_new(ROOT/'reviewed'/'ced5-author-driver-report.json',raw,0o400)}
 return result,raws

def overlay_sources(source,before,spec,bundles,compiler_raw):
 overlays=spec['overlays']
 names=[row['path'] for row in overlays]
 require(len(names)==30 and len(set(names))==30,'exact matching thirty overlays')
 require({row['path'] for row in overlays if row['before'] is None}==EXPECTED_NEW,
         'only two new source files')
 require(not set(names).intersection(GENERATED),'normal generated outputs cannot be overlaid')
 selected={};complete_raw={}
 for row in overlays:
  relative=row['path']
  require(not relative.startswith('/') and all(x not in ('','.','..') for x in relative.split('/')),
          'unsafe overlay path')
  target=source/relative
  require(target.parent.resolve(strict=True)==target.parent,'overlay parent alias')
  if row['before'] is None:
   require(relative not in before and not os.path.lexists(target),'new source already exists')
  else:
   require(relative in before and content_pin(before[relative])==content_pin(row['before'])
           and before[relative]['actual_git_blob']==row['before']['git_blob'],
           'complete actual F8b predecessor: '+relative)
  if row['origin']=='retained-ced5':
   raw=compiler_raw[relative]
  else:
   require(row['origin']=='reviewed-source-bundle','unknown overlay origin')
   entries=bundles[row['bundle_index']]['value']['files']
   entry=entries[row['entry_index']]
   require(entry['path']==relative and entry['before']==row['before']
           and content_pin(entry['current'])==content_pin(row['current']),
           'reviewed complete bundle entry')
   raw=entry['source'].encode('utf-8')
  require({'bytes':len(raw),'sha256':sha(raw)}==content_pin(row['current']),
          'reviewed whole overlay bytes: '+relative)
  mode=0o644 if row['before'] is None else int(before[relative]['git_mode'],8)&0o777
  if row['before'] is None:
   prior=os.umask(0o022)
   try:write_new(target,raw,mode)
   finally:os.umask(prior)
  else:
   flags=os.O_WRONLY|os.O_TRUNC|os.O_NOFOLLOW|os.O_CLOEXEC
   descriptor=os.open(target,flags)
   with os.fdopen(descriptor,'wb') as output:
    output.write(raw);output.flush();os.fsync(output.fileno())
  observed=file_pin(target,owner=os.getuid(),expected=content_pin(row['current']))
  require(stat.S_IMODE(observed['physical']['st_mode'])==mode,'overlay mode changed')
  selected[relative]=content_pin(observed)
  complete_raw[relative]=raw
 return selected,complete_raw

def portable_source_profile(source):
 path,size,digest=PORTABLE_PIN
 observed=exact_file(source/path,size,digest)
 require((source/path).read_bytes()==b'"""Build-derived native default pin; None is the portable source profile."""\n\nRELEASE_PIN = None\n',
         'portable default pin declaration')
 require(not (source/'hepta/_data/native/default/full_cost').exists(),
         'fresh source unexpectedly contains an installed native-default bundle')
 require(not any(name.startswith('HEPTA_') for name in ENV)
         and set(ENV)=={'PATH','LANG','LC_ALL','TZ','TMPDIR'},
         'source-control environment selectors')
 return {'pin':observed,'explicit_hepta_environment_selectors':[],
         'default_package_directory_present':False,
         'scope':'original portable source selection; Python Core VM fixtures, not successor ELF execution'}

def check_control_report(name,path,expected,row):
 if path.exists():
  observed=file_pin(path,owner=os.getuid())
  raw=path.read_bytes()
  require(content_pin(observed)=={'bytes':len(raw),'sha256':sha(raw)}
          and file_pin(path,owner=os.getuid())==observed,'control report changed')
  value=decode_json(raw)
  REPORT.setdefault('control_reports',{})[name]={'record':observed,'value':value}
 else:
  value=None
 require(row['passed'],'owned source control command failed: '+name)
 require(value is not None and value['status']=='PASSED'
         and value['tests_run']==expected and value['expected_methods']==expected
         and value['selected_test_ids']==REPORT['spec_batches'][name]
         and not value['errors'] and not value['failures'] and not value['skipped']
         and not value['expected_failures'] and not value['unexpected_successes'],
         'complete exact source-control result: '+name)

def source_batch(name,source,spec,reviewed):
 batch=spec['control_batches'][name]
 output=ROOT/(name+'.json')
 row=run(name,[PY,'-I','-B',reviewed['controls']['retained']['path'],
         '--source',str(source),'--spec',reviewed['spec']['retained']['path'],
         '--batch',name,'--report',str(output)],batch['timeout_seconds'],cwd=source,check=False)
 check_control_report(name,output,batch['expected_methods'],row)

def normal_module(source,name,args,label):
 code=("import sys,runpy;sys.path.insert(0,"+repr(str(source))+
       ");sys.argv=["+repr(name)+"]+"+repr(args)+
       ";runpy.run_module("+repr(name)+",run_name='__main__')")
 return run(label,[PY,'-I','-B','-c',code],120,cwd=source)

def validate_prepare(source,output,before,overlayed,spec,overlay_raw):
 raw=(output/'report.json').read_bytes()
 prep=decode_json(raw)
 pin=file_pin(output/'report.json',owner=os.getuid(),expected={'bytes':len(raw),'sha256':sha(raw)})
 REPORT['normal_preparation_report']={'record':pin,'value':prep}
 require(prep['passed'] is True and prep['source_count']==1910
         and prep['frontend_vm_profile']=='inline-read-guarded-word-c2-v1'
         and prep['phase_count']==60 and prep['qualification_nodes']==479882
         and prep['plan_regeneration_twice_exact'] is True,'normal complete source preparation domain')
 require(prep['whole_cold_qualified'] is False and prep['whole_native_delivery_qualified'] is False
         and prep['target_or_successor_compiler_used'] is False,'normal source preparation qualification scope')
 producer=[row for row in prep['calls'] if row['label']=='native-contract-producer']
 require(len(producer)==1 and producer[0]['returncode']==0,'actual fixed native contract producer observation')
 REPORT['native_contract_producer_invocation_observed']=producer[0]
 after=source_inventory(source,clean=False,new_paths=EXPECTED_NEW)
 extra={name for name in after if after[name]!=overlayed[name]}
 if extra!=GENERATED:
  capture={'schema':'hia.audit.unexpected-normal-source-drift.v1',
           'expected_changed_paths':sorted(GENERATED),'actual_changed_paths':sorted(extra),
           'unexpected_changed_paths':sorted(extra-GENERATED),
           'expected_but_unchanged_paths':sorted(GENERATED-extra),'files':[]}
  try:
   REPORT['normal_preparation_observed_source_inventory']=json_new(
       ROOT/'source-prepared-observed.json',after)
   for name in sorted(extra.symmetric_difference(GENERATED)):
    left=overlay_raw[name] if name in overlay_raw else git(source,'show',BASE+':'+name)
    right=(source/name).read_bytes()
    require(content_pin(overlayed[name])=={'bytes':len(left),'sha256':sha(left)},
            'unexpected normal drift predecessor differs: '+name)
    require(content_pin(after[name])=={'bytes':len(right),'sha256':sha(right)},
            'unexpected normal drift current source differs: '+name)
    prefix=ROOT/'unexpected-normal-source-drift'
    left_copy=write_new(prefix/'before'/name,left,0o400)
    right_copy=write_new(prefix/'after'/name,right,0o400)
    require(file_pin(source/name,owner=os.getuid(),expected=content_pin(after[name]))[
            'physical']['st_mode'] & 0o7777 == int(after[name]['git_mode'],8)&0o777,
            'unexpected normal drift current mode differs: '+name)
    capture['files'].append({'path':name,'before':{
       'complete_bytes_origin':'reviewed_overlay' if name in overlay_raw else 'base_f8b',
       'base_commit':None if name in overlay_raw else BASE,
       'expected_overlay_pin':overlayed[name],'physical_mode':int(overlayed[name]['git_mode'],8)&0o777,
       'complete_bytes':left_copy},'after':{
       'source_pin':after[name],'physical_mode':int(after[name]['git_mode'],8)&0o777,
       'complete_bytes':right_copy}})
   REPORT['unexpected_normal_source_drift']=json_new(
       ROOT/'unexpected-normal-source-drift.json',capture)
  except BaseException:
   REPORT['unexpected_normal_source_drift_capture_error']=traceback.format_exc()
 require(extra==GENERATED,'normal author changed an unexpected source domain: '+repr(sorted(extra)))
 contract=decode_json((source/CONTRACT).read_bytes())
 prior=decode_json(git(source,'show',BASE+':'+CONTRACT))
 pins=contract['source_identity']['files']
 require(len(pins)==1909 and set(pins)==set(prior['source_identity']['files']),
         'complete native source identity domain')
 for name,want in pins.items():
  require(after[name]['sha256']==want,'actual complete source contract pin: '+name)
 cold=contract['native_cold_qualification']
 require(cold==prior['native_cold_qualification']
         and cold['qualification_wall_limit_seconds']==180
         and cold['cleanup_wall_limit_seconds']==3
         and len(cold['phase_plan_catalog'])==60
         and sum(row['node_count'] for row in cold['phase_plan_catalog'])==479882,
         'complete unchanged native cold domain and budget')
 restored=dict(contract);restored['source_identity']=dict(contract['source_identity'])
 restored['source_identity']['files']=prior['source_identity']['files']
 require(restored==prior,'contract differs beyond actual source identity pins')
 plan_paths=[name for name in before if name.endswith('.hiacases')]
 require(len(plan_paths)==68 and all(before[name]==after[name] for name in plan_paths),
         'all retained complete plan files must remain unchanged')
 changed_pins={name for name in pins if pins[name]!=prior['source_identity']['files'][name]}
 actual_changes={name for name in before if before[name]!=after[name]}
 require(changed_pins==actual_changes.intersection(pins),'contract actual source change coverage')
 require(actual_changes==set(row['path'] for row in spec['overlays'] if row['before'] is not None)|GENERATED,
         'complete final matching source changes')
 REPORT['changed_native_source_pins']={name:{'before':prior['source_identity']['files'][name],
                   'after':pins[name]} for name in sorted(changed_pins)}
 REPORT['normal_generated_paths']=sorted(extra)
 REPORT['unchanged_plan_files']=len(plan_paths)
 REPORT['complete_contract_source_pins_checked']=len(pins)
 REPORT['source_manifest']=file_pin(output/'source-manifest.hiasxm',owner=os.getuid())
 return after

def retain_source_pairs(source,before,after,spec):
 names=sorted({row['path'] for row in spec['overlays']}|GENERATED)
 entries=[]
 for name in names:
  left=None if name not in before else git(source,'show',BASE+':'+name)
  right=(source/name).read_bytes()
  require(content_pin(after[name])=={'bytes':len(right),'sha256':sha(right)},'final source pair pin')
  entries.append({'path':name,'before':None if left is None else {
     'bytes':len(left),'sha256':sha(left),'git_blob':before[name]['actual_git_blob'],
     'data_base64':base64.b64encode(left).decode('ascii')},
    'after':{'bytes':len(right),'sha256':sha(right),'git_blob':after[name]['actual_git_blob'],
             'git_mode':after[name]['git_mode'],'data_base64':base64.b64encode(right).decode('ascii')}})
 REPORT['complete_source_pairs']=json_new(ROOT/'complete-source-pairs.json',
         {'schema':'hia.audit.matching-stage2.complete-source-pairs.v1','base_commit':BASE,
          'base_tree':TREE,'files':entries,'normal_generated_only':sorted(GENERATED)})
 return entries

def preseed_inputs(source):
    report_path=PRESEED/'report.json'
    root_path=ORIGIN/'out/original-roots/original-roots.json'
    report_pin=exact_file(report_path,53923,'692e2e393a6d248316c43d506e52d5ebce7a2590e8ae6f9c240109b94bb1e1b2')
    root_pin=exact_file(root_path,2017,'436d2f83b660d99057f13a0c1110d8f4e1bcdb09e86a35e6ccb7f00d9dfad852')
    pre=json.loads(report_path.read_bytes());roots=json.loads(root_path.read_bytes())
    require(pre['passed'] is True and pre['target_or_successor_compiler_used'] is False and pre['whole_cold_qualified'] is False and pre['whole_native_delivery_qualified'] is False,'preseed producer scope')
    require(pre['source']==str(SEED) and len(pre['sources'])==14 and len(pre['invocations'])==53,'preseed source/invocation domain')
    require(len(roots['bootstrap'])==len(pre['historical_bootstrap_inputs'])==len(pre['initial_roots'])==7 and roots['historical_qualification_reused'] is False,'original seven roots')
    records={'report':report_pin,'original_root_receipt':root_pin,'source_bytes':{},'products':{},'root_inputs':{}}
    for name,want in pre['sources'].items():
        raw=(source/name).read_bytes()
        require({'bytes':len(raw),'sha256':sha(raw)}==want and (SEED/name).read_bytes()==raw,'all fourteen normal preseed sources: '+name)
        records['source_bytes'][name]=want
    for group,entries in [('original',roots['bootstrap']),('historical',pre['historical_bootstrap_inputs']),('current',pre['initial_roots'])]:
        for row in entries:
            records['root_inputs'][group+'/'+row['name']]=exact_file(row['path'],row['bytes'],row['sha256'])
    for name,row in pre['products'].items():
        records['products'][name]=exact_file(row['path'],row['bytes'],row['sha256'])
    require(set(records['products'])=={'hia-source-contract','tmp-build-entry-packer','tmp-build-entry-policy','tmp-cold-sha256-flat','tmp-source-bootstrap-entry-packer','tmp-source-bootstrap-entry-policy'},'preseed exact product inventory')
    return records

def main():
 global ROOT,ENV
 os.umask(0o077)
 os.sched_setaffinity(0,{8,9})
 require(ctypes.CDLL(None).prctl(36,1,0,0,0)==0,'subreaper')
 ROOT=Path(tempfile.mkdtemp(prefix='matching-stage2-ndu-b97a4df5-',dir='/home/qq/.cache/hia-audit'))
 tmp=Path(tempfile.mkdtemp(prefix='.ms2-',dir='/home/qq'))
 ENV={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC','TMPDIR':str(tmp)}
 REPORT.update(schema='hia.audit.matching-stage2-source-normal-owner.v1',
  scope='CURRENT_SOURCE_CONTROLS_AND_NORMAL_PREPARATION_ONLY',root=str(ROOT),status='RUNNING',
  source_base=BASE,source_base_tree=TREE,commands=[],started_ns=time.time_ns(),
  short_tmp=str(tmp),cpu_affinity=[8,9],outer_runtime_timeout_seconds=600,cleanup_seconds=3,
  source_authority_profile='inline-read-guarded-word-c2-1910',
  frontend_vm_profile='inline-read-guarded-word-c2-v1',
  target_compiler_execution_planned=False,target_compiler_executed=False,
  whole_cold_qualified=False,whole_native_delivery_qualified=False,public_install_qualified=False,
  performance_improvement_proved=False,all_input_correctness_proved=False,
  normal_prepare_started=False,normal_prepare_completed=False,
  native_contract_producer_invocation_observed=None,
  original21_started=False,original21_completed=False,
  original_unknown_jobs_replayed=False,protected_source_change_planned=False)
 source=ROOT/'s';before=None;overlayed=None;after=None
 retained=None;spec=None;preseed_before=None;stage2_before=None;bundles=None
 try:
  probe=tmp/'write-fsync-preflight'
  write_new(probe,b'matching-stage2-source-preflight\n'*32768);probe.unlink()
  retained,raws=retained_inputs()
  REPORT['reviewed_inputs']=retained
  spec=decode_json(raws['spec'])
  require(spec['schema']=='hia.audit.matching-stage2.fusion-inputs.v1'
          and spec['ready_for_review'] is True and spec['base_commit']==BASE and spec['base_tree']==TREE,
          'complete matching source input specification')
  require(spec['ndu_source_profile']['compiler_source']=={
          'bytes':473360,'sha256':'23009d890a5589bd7a676f31b8916d2cb64077e29bf51e7f91af4aa7604ddfe4'},
          'NDU profile must match the actual stage2 compiler source')
  require(spec['native_qualification_domain']=={
          'source_count':1910,'source_pins_excluding_self':1909,'phase_count':60,
          'qualification_nodes':479882,'paired_families':19,'wall_seconds':180,'cleanup_seconds':3},
          'unchanged complete native qualification domain')
  batches=spec['control_batches']
  require(set(batches)=={'added-source-data-custody','actual-component-and-retained-source-controls',
                        'ndu-source-after-normal-prepare'},'complete explicit control batches')
  require([(batches[n]['expected_methods'],batches[n]['timeout_seconds']) for n in
          ('added-source-data-custody','actual-component-and-retained-source-controls',
           'ndu-source-after-normal-prepare')]==[(17,120),(82,120),(43,60)],
          'original control counts and budgets')
  REPORT['spec_batches']={name:row['method_ids'] for name,row in batches.items()}
  REPORT['control_order']=['added-source-data-custody','actual-component-and-retained-source-controls',
                         'normal-evaluator-recipe','normal-evaluator-recipe-check',
                         'normal-front-word-c2-prepare','original-compiler21','ndu-source-after-normal-prepare']
  bundles=input_bundle(spec,retained)
  stage2_before,compiler_raw=stage2_inputs(spec)
  run('00-source-clone',['git','clone','--local','--no-hardlinks','--no-checkout',str(CLONE_SEED),str(source)],90)
  os.umask(0o022)
  try:run('01-source-checkout',['git','-C',str(source),'checkout','--detach',BASE],60)
  finally:os.umask(0o077)
  before=source_inventory(source,clean=True,new_paths=set())
  REPORT['source_inventory_before']=json_new(ROOT/'source-before.json',before)
  preseed_before=preseed_inputs(source)
  REPORT['preseed_before']=json_new(ROOT/'preseed-before.json',preseed_before)
  require(set(spec['preseed_products'])==set(preseed_before['products']),
          'complete original six preseed product roles')
  for name,expected in spec['preseed_products'].items():
   actual=preseed_before['products'][name]
   require(content_pin(actual)==content_pin(expected)
           and stat.S_IMODE(actual['physical']['st_mode'])==expected['mode'],
           'complete retained preseed product role: '+name)
  selected,overlay_raw=overlay_sources(source,before,spec,bundles,compiler_raw)
  REPORT['overlays']=selected
  overlayed=source_inventory(source,clean=False,new_paths=EXPECTED_NEW)
  require({name for name in before if before[name]!=overlayed[name]}
          =={row['path'] for row in spec['overlays'] if row['before'] is not None},
          'exact source overlay change domain')
  REPORT['source_inventory_overlayed']=json_new(ROOT/'source-overlayed.json',overlayed)
  REPORT['portable_source_profile']=portable_source_profile(source)
  for name in ('added-source-data-custody','actual-component-and-retained-source-controls'):
   source_batch(name,source,spec,retained)
   require(source_inventory(source,clean=False,new_paths=EXPECTED_NEW)==overlayed,
           'source controls changed the actual current source')
  normal_module(source,'tools.generate_hia_ndu_evaluator_recipe',[],'normal-evaluator-recipe')
  normal_module(source,'tools.generate_hia_ndu_evaluator_recipe',['--check'],'normal-evaluator-recipe-check')
  output=ROOT/'preparation'
  REPORT['normal_prepare_started']=True
  row=run('normal-front-word-c2-prepare',[PY,'-I','-B',str(source/'tools/hia_native_front_word_c2_prepare.py'),
    '--source',str(source),'--base',BASE,'--preseed',str(PRESEED),
    '--output',str(output),'--frontend-vm-profile','inline-read-guarded-word-c2-v1'],300,cwd=source,check=False)
  if (output/'report.json').exists():
   REPORT['normal_preparation_partial_report']=file_pin(output/'report.json',owner=os.getuid())
  require(row['passed'],'normal source preparation failed')
  after=validate_prepare(source,output,before,overlayed,spec,overlay_raw)
  REPORT['normal_prepare_completed']=True
  REPORT['source_inventory_prepared']=json_new(ROOT/'source-prepared.json',after)
  portable_source_profile(source)
  baseline=CED5/'base8b-selfhost.hepta'
  baseline_before=exact_file(baseline,474960,
    '4280fe2c1b14ee1345e92dd55927b5f4dc2cca35f34da02cca85832151a61359')
  REPORT['original21_started']=True
  control_report=ROOT/'original-compiler21.json'
  row=run('original-compiler21',[PY,'-I','-B',retained['original21']['retained']['path'],
    '--source',str(source),'--baseline',str(baseline),'--report',str(control_report),
    '--suite','original'],180,cwd=source,check=False)
  if control_report.exists():
   record=file_pin(control_report,owner=os.getuid())
   raw=control_report.read_bytes()
   require(content_pin(record)=={'bytes':len(raw),'sha256':sha(raw)}
           and file_pin(control_report,owner=os.getuid())==record,'original21 report changed')
   value=decode_json(raw)
   REPORT['original21_report']={'record':record,'value':value}
  else:value=None
  require(row['passed'] and value is not None and value['status']=='PASS'
          and value['suite']=='original' and value['tests_run']==21 and value['expected_tests']==21
          and not value['skipped'] and not value['errors'] and not value['failures'],
          'original21 did not pass completely')
  require(file_pin(baseline,owner=os.getuid())==baseline_before,'original21 retained baseline changed')
  REPORT['original21_completed']=True
  require(source_inventory(source,clean=False,new_paths=EXPECTED_NEW)==after,
          'original21 changed actual current source or contract')
  source_batch('ndu-source-after-normal-prepare',source,spec,retained)
  require(source_inventory(source,clean=False,new_paths=EXPECTED_NEW)==after,
          'post-prepare source controls changed actual source')
  REPORT['source_inventory_after']=json_new(ROOT/'source-after.json',after)
  retain_source_pairs(source,before,after,spec)
  require(source_inventory(source,clean=False,new_paths=EXPECTED_NEW)==after,
          'terminal source pair collection drift')
  REPORT['status']='SOURCE_PREPARED_AND_FINITE_CONTROLS_PASSED'
 except BaseException:
  REPORT['status']='FAILED';REPORT['error']=traceback.format_exc()
 finally:
  terminal_errors=[]
  if retained is not None:
   for name,row in retained.items():
    try:
     require(file_pin(row['original']['path'],owner=os.getuid())==row['original']
             and file_pin(row['retained']['path'],owner=os.getuid())==row['retained'],
             'reviewed input changed after use')
    except BaseException:terminal_errors.append({'input':name,'error':traceback.format_exc()})
  if bundles is not None:
   for index,row in bundles.items():
    try:
     require(file_pin(row['original']['path'],owner=os.getuid())==row['original']
             and file_pin(row['retained']['path'],owner=os.getuid())==row['retained'],
             'source bundle input changed after use')
    except BaseException:terminal_errors.append({'bundle':index,'error':traceback.format_exc()})
  if stage2_before is not None:
   for name,row in stage2_before.items():
    try:require(file_pin(row['path'],owner=os.getuid())==row,'original stage2 source changed after use')
    except BaseException:terminal_errors.append({'stage2_input':name,'error':traceback.format_exc()})
  if 'retained_compiler_source_report' in REPORT:
   for label,record in REPORT['retained_compiler_source_report'].items():
    try:require(file_pin(record['path'],owner=os.getuid())==record,'original producer report changed')
    except BaseException:terminal_errors.append({'producer_report':label,'error':traceback.format_exc()})
  captured_reports={name:row['record'] for name,row in REPORT.get('control_reports',{}).items()}
  for name in ('original21_report','normal_preparation_report'):
   if name in REPORT:captured_reports[name]=REPORT[name]['record']
  if 'source_manifest' in REPORT:captured_reports['source_manifest']=REPORT['source_manifest']
  for name,record in captured_reports.items():
   try:require(file_pin(record['path'],owner=os.getuid())==record,'admitted report changed after use')
   except BaseException:terminal_errors.append({'report':name,'error':traceback.format_exc()})
  if preseed_before is not None:
   try:
    terminal=preseed_inputs(source)
    REPORT['preseed_after']=json_new(ROOT/'preseed-after.json',terminal)
    require(terminal==preseed_before,'original preseed inputs changed')
   except BaseException:terminal_errors.append({'input':'preseed','error':traceback.format_exc()})
  REPORT['terminal_errors']=terminal_errors
  if terminal_errors:REPORT['status']='FAILED'
  REPORT['ended_ns']=time.time_ns()
  REPORT['cleanup']=cleanup(time.monotonic_ns(),None,{},None)
  if not REPORT['cleanup']['observed_echild']:REPORT['status']='FAILED'
  result=json_new(ROOT/'normal-source-owner-report.json',REPORT)
  print(json.dumps({'phase':'complete','status':REPORT['status'],'report':result,
      'whole_cold_qualified':False,'whole_native_delivery_qualified':False}),flush=True)
 return 0 if REPORT['status']=='SOURCE_PREPARED_AND_FINITE_CONTROLS_PASSED' else 1

if __name__=='__main__':
 raise SystemExit(main())
