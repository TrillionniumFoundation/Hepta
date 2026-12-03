"""Frozen finite ABBA for the complete Store module loader, without Store queries."""
import hashlib,importlib.util,json,os,pathlib,re,resource,stat,struct,sys,time,traceback
root=pathlib.Path(sys.argv[1]);out=pathlib.Path(sys.argv[2]);out.mkdir(mode=0o700);prep=root/"ABBA-preparation-v1"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def physical(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def capture(p,*,system_executable=False):
 p=pathlib.Path(p);s=p.lstat()
 if system_executable:assert str(p)=="/usr/bin/strace"and s.st_uid==0 and s.st_mode&0o111
 else:assert s.st_uid==os.getuid()
 assert stat.S_ISREG(s.st_mode)and s.st_nlink==1 and not s.st_mode&0o022
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  assert physical(os.fstat(fd))==physical(s)
  with os.fdopen(os.dup(fd),"rb")as f:b=f.read()
  assert len(b)==s.st_size and physical(os.fstat(fd))==physical(s)==physical(p.lstat())
 finally:os.close(fd)
 return b,(physical(s),pin(b))
def unchanged(p,v,*,system_executable=False):
 b,s=capture(p,system_executable=system_executable);assert s==v
def snapshot(folder):
 rows={}
 for p in sorted(folder.rglob("*")):
  s=p.lstat()
  assert s.st_uid==os.getuid()and not s.st_mode&0o022 and not stat.S_ISLNK(s.st_mode)
  if p.is_file():_,v=capture(p);rows[str(p)]=v
  else:assert p.is_dir()
 return rows
os.umask(0o077)
report={"status":"HOLD","scope":"finite complete four-module Store authentication and connection readiness; no query/adopt/whole-Worker qualification","automatic_retry":False,"timing_order":["A","B","B","A"],"limits":{"work_seconds":120,"cleanup_seconds":3},"native_calls":[],"prior_observer_HOLD":{"job_id":"1a23ccf559f-e37d-5e49","report_sha256":"eeaff8162f2404a258cc710251a4cce7068f27cfde22091546102cdf2e62995e","actual_native_calls":1,"timing_calls":0,"reason":"openat2 not selected by metadata trace"}}
start=time.monotonic()
try:
 raw,prep_custody=capture(prep/"REPORT.json");assert pin(raw)=={"bytes":19664,"sha256":"aa6a106b5921df1ab1b690f69a9a78a529fe3a91c5bca298e242585cc1cf04fa"};prepared=json.loads(raw);assert prepared["status"]=="PASS"and prepared["modules_total_bytes"]==4123767
 plan_raw,plan_custody=capture(root/"Store-ABBA-PLAN-v3.json");plan=json.loads(plan_raw);assert plan["source_commit"]=="d224b23e4b3455a6d659b7f031da784bfa10f4fe"and plan["timing_order"]==["A","B","B","A"]
 observer=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-evaluate-full-sha-inline-20261203-2c4ada-rog-v1/runtime-native-build-v1/original-owned-observer.py")
 obs,obs_custody=capture(observer);assert pin(obs)["sha256"]=="51166edccbec513783dbcbf3611761634edd2c4f2d72e4e70779810f5f635c1b"
 spec=importlib.util.spec_from_file_location("original_owned",observer);owner=importlib.util.module_from_spec(spec);sys.modules[spec.name]=owner;spec.loader.exec_module(owner)
 state=pathlib.Path(prepared["state_root"]);modules=pathlib.Path(prepared["module_root"]);state_before=snapshot(state);prototype=pathlib.Path(prepared["prototype"]);original_before=snapshot(prototype)
 captured={};images={}
 for label,entry in prepared["images"].items():
  p=pathlib.Path(entry["path"]);raw,captured[str(p)]=capture(p);assert pin(raw)=={k:entry[k]for k in("bytes","sha256")};images[label]=(p,raw)
 for name,entry in prepared["modules"].items():
  p=modules/name;raw,captured[str(p)]=capture(p);assert pin(raw)=={k:entry[k]for k in("bytes","sha256")}
 strace=pathlib.Path("/usr/bin/strace");trace_raw,trace_custody=capture(strace,system_executable=True)
 args=[str(state),prepared["namespace"],str(modules)]
 positive_outputs=[]
 def record(label,name,trace=False,module_root=None,negative=False):
  executable,image=images[label];arguments=list(args)
  if module_root is not None:arguments[-1]=str(module_root)
  usage=resource.getrusage(resource.RUSAGE_CHILDREN)
  if trace:
   tracefile=out/(name+".trace")
   actual_args=["-f","-qq","-ttt","-T","-s","256","-e","trace=execve,execveat,openat,openat2,dup3,close,read,write,pread64,pwrite64,mmap,mprotect,munmap,fcntl,memfd_create,fstat,newfstatat,exit,exit_group","-e","raw=read,write,pread64,pwrite64","-o",str(tracefile),str(executable),*arguments]
   stdout,r=owner.run_owned(trace_raw,actual_args,b"",out/name,installed_path=strace)
   trace_bytes=tracefile.read_bytes()
  else:
   stdout,r=owner.run_owned(image,arguments,b"",out/name,installed_path=executable,expected_rc=73 if negative else 0)
   trace_bytes=None
  after=resource.getrusage(resource.RUSAGE_CHILDREN)
  r.update(case=name,variant=label,timed=not trace and not negative,cpu_user_seconds=after.ru_utime-usage.ru_utime,cpu_system_seconds=after.ru_stime-usage.ru_stime)
  report["native_calls"].append(r);(out/"partial.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
  if negative:assert stdout==b""
  else:
   assert len(stdout)==80 and struct.unpack_from("<8s4Q",stdout)==(b"HIATXR01",1,0,0,0),(name,pin(stdout),stdout.hex())
   if positive_outputs:assert stdout==positive_outputs[0]
   positive_outputs.append(stdout)
  if trace_bytes is not None:
   text=trace_bytes.decode("utf-8")
   lines=text.splitlines();previous=-1;observed=[]
   number=r"(?:0x[0-9a-f]+|[0-9]+)"
   for module,expected in prepared["modules"].items():
    opens=[i for i,line in enumerate(lines)if 'openat2(20, "'+module+'", 'in line and re.search(r"\) = [0-9]+ <",line)]
    assert len(opens)==1 and opens[0]>previous,(name,module,opens)
    begin=opens[0];maps=[i for i in range(begin+1,len(lines))if "mmap(NULL, "+str(expected["bytes"])+", PROT_READ|PROT_EXEC, MAP_PRIVATE, 17, 0) = 0x"in lines[i]]
    assert len(maps)==1,(name,module,maps)
    end=maps[0];segment=lines[begin:end+1];read_bytes=written_bytes=eof_probes=0
    for line in segment:
     match=re.search(r"(pread64|pwrite64)\(("+number+r"), "+number+r", ("+number+r"), ("+number+r")\) = ("+number+r") <",line)
     if not match:continue
     op,descriptor,count,offset,result=match.groups();descriptor,count,offset,result=(int(v,0)for v in(descriptor,count,offset,result))
     if op=="pread64":
      if result==0:
       assert descriptor==16 and offset==read_bytes==expected["bytes"]and count==1,(name,line)
       eof_probes+=1
      else:
       assert descriptor==16 and offset==read_bytes and count==result and 0<result<=32768 and eof_probes==0,(name,line)
       read_bytes+=result
     else:
      assert descriptor==17 and offset==written_bytes and count==result and 0<result<=32768,(name,line)
      written_bytes+=result
    assert read_bytes==written_bytes==expected["bytes"]and eof_probes==1,(name,module,read_bytes,written_bytes,expected)
    assert sum("fcntl(17, F_GET_SEALS) = 0xf"in line for line in segment)==1
    observed.append({"name":module,"pread64_bytes":read_bytes,"pwrite64_bytes":written_bytes,"RX_bytes":expected["bytes"],"seals":15,"one_byte_exact_EOF_probes":eof_probes})
    previous=end
   assert sum("PROT_READ|PROT_EXEC"in line for line in lines)==4
   r["metadata_trace"]=pin(trace_bytes);r["observed_module_extents"]=observed
  assert snapshot(state)==state_before,"Store readiness changed copied state"
  (out/"partial.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
 for label in("A","B"):record(label,"untimed-complete-four-module-"+label,trace=True)
 for ordinal,label in enumerate(("A","B","B","A"),1):record(label,str(ordinal).zfill(2)+"-timed-"+label)
 badroot=out/"module-negatives";badroot.mkdir(mode=0o700)
 for module in prepared["modules"]:
  directory=badroot/module;directory.mkdir(mode=0o700)
  for name in prepared["modules"]:
   raw=(modules/name).read_bytes()
   if name==module:
    altered=bytearray(raw);altered[len(altered)//2]^=1;raw=bytes(altered)
   p=directory/name;p.write_bytes(raw);p.chmod(0o400)
  directory.chmod(0o500)
  for label in("A","B"):record(label,"reject-"+module+"-"+label,module_root=directory,negative=True)
 for p,v in captured.items():unchanged(p,v)
 unchanged(prep/"REPORT.json",prep_custody);unchanged(observer,obs_custody);unchanged(strace,trace_custody,system_executable=True);unchanged(root/"Store-ABBA-PLAN-v3.json",plan_custody)
 assert snapshot(prototype)==original_before and snapshot(state)==state_before
 timed=[r for r in report["native_calls"]if r["timed"]];assert len(timed)==4 and len(report["native_calls"])==14
 means={label:sum(r["work_seconds"]for r in timed if r["variant"]==label)/2 for label in("A","B")}
 report.update(status="PASS",prepared_inputs=prepared,all_four_modules_authenticated_each_call=True,all_four_payload_mutations_refused_by_both_images=True,all_original_inputs_and_copied_state_unchanged=True,finite_wall_means_seconds=means,finite_change_percent=(means["B"]/means["A"]-1)*100,statistical_superiority_claim=False,whole_Worker_qualified=False,whole_cold_qualified=False,plan=plan)
except BaseException as e:report["error"]={"type":type(e).__name__,"message":str(e),"traceback":traceback.format_exc()}
report["elapsed_seconds"]=time.monotonic()-start;b=json.dumps(report,sort_keys=True,indent=2).encode()+b"\n";(out/"REPORT.json").write_bytes(b)
print(json.dumps({"status":report["status"],"report":str(out/"REPORT.json"),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"calls":len(report["native_calls"]),"elapsed_seconds":report["elapsed_seconds"],"means":report.get("finite_wall_means_seconds"),"change_percent":report.get("finite_change_percent"),"error":report.get("error")},sort_keys=True),flush=True)
raise SystemExit(0 if report["status"]=="PASS"else 1)
