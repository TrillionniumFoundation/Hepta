"""Replay retained raw journal chunks through actual old/new native actor and SHA.
This is a component callback measurement, not the complete cold product or disk
adapter. No target program, compiler invocation, or historical job is replayed.
"""
import os,sys,pathlib,hashlib,json,struct,ctypes,collections,ast,time,stat,subprocess,traceback,resource
os.umask(0o077)
SPEC=json.load(sys.stdin)
ROOT=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-R14-cold-raw-index-candidate-20261203-2c4ada-v1/source")
BUILD=ROOT.parent/"native-construction-continuation-v2";CORPUS=ROOT.parent/"original-corpus"
OUT=pathlib.Path(SPEC["output"]);OUT.mkdir(mode=0o700,parents=True,exist_ok=False)
started=time.monotonic_ns();work_deadline=started+180_000_000_000
BASE="351fd211a4100cecc44702c5c3f98ad32bbe092f";SOURCE="8ed4ae3d9eba26f6a660b84f1fe75170be2469af";TREE="6d41d1ff129223e4f4991413b24e446437cfd5fb"
MASK=(1<<64)-1;AZ1=b"HIAQAZ01";AZ2=b"HIAQAZ02";AZ3=b"HIAQAZ03";JM=int.from_bytes(b"HIAQJL01","little")
GUARD=bytes.fromhex("91d34a68")*8
def require(ok,msg):
 if not ok:raise ValueError(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def capture_fixed(path,size=None,sha=None):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);require(stat.S_ISREG(st.st_mode)and st.st_nlink==1,"regular single-link input")
  chunks=[]
  while True:
   b=os.read(fd,1048576)
   if not b:break
   chunks.append(b)
  b=b"".join(chunks)
  require(ident(st)==ident(os.fstat(fd))==ident(os.stat(path,follow_symlinks=False)),"input identity changed")
  require(size is None or len(b)==size,"input size");require(sha is None or digest(b)==sha,"input hash")
  return b,{"path":str(path),"bytes":len(b),"sha256":digest(b),"identity":ident(st)}
 finally:os.close(fd)
def save(name,b):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb")as f:f.write(b);f.flush();os.fsync(f.fileno())
 return {"path":str(p),"bytes":len(b),"sha256":digest(b)}
def jsonsave(name,v):return save(name,(json.dumps(v,sort_keys=True,indent=2)+"\n").encode())
def check_source():
 raw,pin=capture_fixed(BUILD/"SOURCE-AFTER.json",4596094,"a8295995468de812c2cf4d72e62f49ea3870b20f5c1c7b9b3689417d9c212995")
 inv=json.loads(raw);require(inv["head"]==BASE and len(inv["files"])==8599,"full expected source extent")
 names=subprocess.check_output(["/usr/bin/git","-C",str(ROOT),"ls-files","-z"]).split(b"\0")
 names+=subprocess.check_output(["/usr/bin/git","-C",str(ROOT),"ls-files","--others","--exclude-standard","-z"]).split(b"\0")
 require(set(n.decode()for n in names if n)=={r["path"]for r in inv["files"]},"actual source set")
 require(subprocess.check_output(["/usr/bin/git","-C",str(ROOT),"rev-parse","HEAD"]).decode().strip()==BASE,"physical base head")
 require(subprocess.check_output(["/usr/bin/git","-C",str(ROOT),"status","--porcelain=v1","--untracked-files=all"]).decode()==inv["status"],"physical source changes")
 tree={};total=0
 for row in inv["files"]:
  b,p=capture_fixed(ROOT/row["path"],row["bytes"],row["sha256"])
  s=row["stat"];want=[s[k]for k in("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")]
  require(p["identity"]==want,"complete source stat "+row["path"])
  blob=hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest();require(blob==row["git_blob"],"source Git blob")
  parts=row["path"].split("/");require(all(x not in("","..",".")for x in parts),"source path")
  branch=tree
  for name in parts[:-1]:branch=branch.setdefault(name,{})
  require(parts[-1]not in branch,"duplicate source path")
  branch[parts[-1]]=("100755"if s["st_mode"]&0o111 else"100644",blob);total+=len(b)
 def tree_hash(d):
  pieces=[]
  for name,item in sorted(d.items(),key=lambda r:(r[0]+("/"if isinstance(r[1],dict)else"")).encode()):
   if isinstance(item,dict):mode="40000";sha=tree_hash(item)
   else:mode,sha=item
   pieces.append(mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha))
  body=b"".join(pieces);return hashlib.sha1(b"tree "+str(len(body)).encode()+b"\0"+body).hexdigest()
 actual=tree_hash(tree);require(actual==TREE,"complete physical source to committed candidate tree")
 return {"inventory":pin,"files":len(inv["files"]),"bytes":total,"physical_head":BASE,"physical_status":inv["status"],"content_commit":SOURCE,"computed_content_tree":actual,"all_files_hash_mode_identity":True}
REPORT={"schema":"hepta.cold.raw-index-bypass-original-corpus-native.v1","passed":False,"whole_cold_qualified":False,"historical_jobs_replayed":0,
 "scope":"Complete original raw chunk stream replay through real native actor and full SHA with mechanical Python callbacks. Retains original physical bytes and all independent native encoding/decoding checks. This excludes the native syscall adapter and target program execution; no full cold performance claim.",
 "source_commit":SOURCE,"source_tree":TREE,"slot":SPEC["slot"],"arm":SPEC["arm"],"mode":SPEC["mode"],"work_limit_seconds":180,"overall_H_limit_seconds":183,
 "timing_scope":"loop_wall_ns includes all input copies, native policy/SHA entries, Python callback dispatch, physical bytearray pread/pwrite handling, and per-chunk bookkeeping. Full decode preparation, source checking, final byte comparison, output fsync, and report publication are separately retained, never represented as product cold wall.",
 "phases":[]}
try:
 require(set(SPEC)=={"output","slot","arm","mode","observer_source","frozen_plan","frozen_plan_sha256"},"spec fields")
 require(SPEC["arm"]in("old","new")and SPEC["mode"]in("functional","timing"),"explicit arm/scope")
 report_source=SPEC["observer_source"].encode();REPORT["observer"]=save("observer.py",report_source)
 plan=SPEC["frozen_plan"].encode();require(digest(plan)==SPEC["frozen_plan_sha256"],"frozen plan bytes")
 frozen=json.loads(plan);require(frozen["source_commit"]==SOURCE and frozen["source_tree"]==TREE,"plan source")
 require(hashlib.sha1(b"blob "+str(len(report_source)).encode()+b"\0"+report_source).hexdigest()==frozen["observer_git_blob"],"frozen observer bytes")
 require(any(s["id"]==SPEC["slot"]and s["arm"]==SPEC["arm"]and s["mode"]==SPEC["mode"]for s in frozen["slots"]),"frozen slot")
 REPORT["frozen_plan"]=save("FROZEN-PLAN.json",plan)
 REPORT["source_before"]=check_source()
 rb,rp=capture_fixed(BUILD/"REPORT.json",6955,"35252434028631a997216dc0dfe6b2823e45687c2603a595beed46e70f23ee40");build=json.loads(rb)
 require(build["passed"]and build["old_product_exact_actual_D14"]and build["source_inputs_unchanged"],"actual construction")
 REPORT["construction"]=save("construction-report.json",rb)
 manifest,mp=capture_fixed(CORPUS/"MANIFEST.json",1620,"11bbb8474a8c0f4e1fd3d66af09794abdf857823df26aecbf5ebdff094557fd3");REPORT["corpus_manifest"]=save("corpus-manifest.json",manifest)
 files={x["name"]:x for x in json.loads(manifest)["files"]};require(set(files)=={"base.hiaqj","modified-cli.hiaqj","original-cli.hiaqj","reader.py","prior-reader.py"},"exact corpus files")
 raw_files={}
 for name,item in files.items():
  b,p=capture_fixed(CORPUS/name,item["bytes"],item["sha256"]);raw_files[name]=b
 prior=raw_files["prior-reader.py"];current=raw_files["reader.py"]
 require(digest(prior)=="e29749e3e9c37f9093510619049cb9a23d22d2ef92a8d3e0215c42b08aad67ec"and digest(current)=="26e82be2fde0ff2c0b831189bdc87212a2eb13dc554f0901339240c5a5251733","reader code")
 # Load only bounded data functions. Retain this script's file writer/require.
 allowed={"fingerprint","unpack","encoded","controls"}
 exec(compile(ast.Module(body=[n for n in ast.parse(prior).body if isinstance(n,ast.FunctionDef)and n.name in allowed],type_ignores=[]),"fixed-prior-reader.py","exec"),globals())
 exec(compile(ast.Module(body=[n for n in ast.parse(current).body if isinstance(n,ast.FunctionDef)and n.name=="physical"],type_ignores=[]),"fixed-physical-reader.py","exec"),globals())
 REPORT["reader_controls"]=controls()
 prepstart=time.monotonic_ns();deadline=time.monotonic()+180
 chunks={};corpus_summary=[];total_chunks=0;total_raw=0
 for phase in("base","modified-cli","original-cli"):
  wire=raw_files[phase+".hiaqj"];pstat={"chunks":collections.Counter(),"decoded_bytes":0};rows=[];h=hashlib.sha256()
  for raw,off in physical(wire,pstat):
   require(0<len(raw)<=16384,"original native chunk bound")
   size,payload,mode=struct.unpack_from("<3Q",wire,off+8);extent=40 if wire[off:off+8]==AZ3 else 32+payload
   require(size==len(raw),"raw size")
   rows.append((raw,off,extent));h.update(struct.pack("<Q",len(raw)));h.update(raw)
  require(pstat["physical_complete"],"complete original physical stream")
  chunks[phase]=rows;total_chunks+=len(rows);total_raw+=pstat["decoded_bytes"]
  corpus_summary.append({"phase":phase,"chunks":len(rows),"raw_bytes":pstat["decoded_bytes"],"wire":files[phase+".hiaqj"],"framed_raw_sha256":h.hexdigest(),"physical":pstat})
 require(total_chunks==44140 and total_raw==531282292,"complete frozen original corpus")
 REPORT["corpus"]=corpus_summary;REPORT["decode_preparation_ns"]=time.monotonic_ns()-prepstart
 # Import only after all 8599 actual source bytes/modes map to public SOURCE/TREE.
 sys.path.insert(0,str(ROOT))
 from hepta.hia_json_preflight_native import NativeHiaJsonImage
 native={}
 for label,pin in(("policy",build["products"][SPEC["arm"]]["policy"]),("sha",build["sha256_flat"])):
  b,p=capture_fixed(pin["path"],pin["bytes"],pin["sha256"]);native[label]=NativeHiaJsonImage(b,pin["sha256"])
 REPORT["native_images"]={label:build["products"][SPEC["arm"]]["policy"]if label=="policy"else build["sha256_flat"]for label in native}
 REPORT["host"]={"uname":list(os.uname()),"affinity":sorted(os.sched_getaffinity(0)),"cpu_model":next((x.split(":",1)[1].strip()for x in pathlib.Path("/proc/cpuinfo").read_text().splitlines()if x.startswith("model name")),"unknown"),"loadavg_before":pathlib.Path("/proc/loadavg").read_text().strip()}
 for phase in("base","modified-cli","original-cli"):
  sr=bytearray(320);struct.pack_into("<Q",sr,56,9);source=ctypes.create_string_buffer(GUARD+sr+GUARD)
  output=ctypes.create_string_buffer(GUARD+bytes(128)+GUARD);work=ctypes.create_string_buffer(GUARD+bytes(4194304)+GUARD);a=ctypes.addressof(work)+32
  def put(at,v):ctypes.memmove(a+at,struct.pack("<Q",v),8)
  def get(at):return struct.unpack("<Q",ctypes.string_at(a+at,8))[0]
  journal=bytearray();counters=collections.Counter();phase_counts=collections.Counter();stats=bytearray()
  usage0=resource.getrusage(resource.RUSAGE_SELF);tick=time.monotonic_ns();native_ns=0;sha_ns=0
  for ordinal,(raw,off,extent)in enumerate(chunks[phase]):
   require(time.monotonic_ns()<work_deadline,"original 180-second component work limit")
   require(len(journal)==off,"original physical boundary before chunk")
   put(0,1101);put(8,0);put(1500288,len(raw));put(1500272,len(raw));put(1500264,0);put(1500256,0);put(1500280,9998)
   ctypes.memmove(a+700000,raw,len(raw));writes=0;ncall=0;scall=0;rcall=0;packed=0;flag=2;loopstart=time.monotonic_ns()
   for step in range(2000):
    ph=get(0)
    if ph==1100 and get(1500272)==0:break
    phase_counts[ph]+=1
    if ph==1140:packed+=1
    t=time.monotonic_ns();action=native["policy"]._entry(ctypes.byref(source,32),320,ctypes.byref(output,32),128,a,4194304);native_ns+=time.monotonic_ns()-t;ncall+=1
    if ph==1101 and SPEC["arm"]=="new":flag=get(1501288);require(flag in(0,1),"private flag")
    cmd=struct.unpack("<16Q",output.raw[32:160])
    if action==4:continue
    if action==3:
     require(1<=cmd[0]<=65537,"native SHA request bound")
     t=time.monotonic_ns();result=native["sha"]._entry(a+65536,cmd[0],a+4096,32,a+4160,1184);sha_ns+=time.monotonic_ns()-t;scall+=1;put(8,result);continue
    require(action==1,"native action")
    op,fd,buffer,count,pos=cmd[:5]
    require(op!=60,"native actor refused at "+phase+"/"+str(ordinal)+" code="+str(fd))
    require(fd==9 and cmd[7]==12 and 0<count<=65536 and buffer<=4194304-count,"mechanical journal effect bounds")
    if op==17:
     require(pos<len(journal)and count<=len(journal)-pos,"complete original physical read")
     data=bytes(journal[pos:pos+count]);ctypes.memmove(a+buffer,data,len(data));put(8,len(data));rcall+=1;continue
    require(op==18 and pos==len(journal)and writes==0,"one append-only encoded block")
    data=ctypes.string_at(a+buffer,count);journal.extend(data);put(8,count);writes+=1
   else:raise ValueError("native callback transition bound")
   require(writes==1 and len(journal)==off+extent,"original physical block extent")
   require(get(1500128)==len(journal),"native physical length")
   elapsed=time.monotonic_ns()-loopstart
   stats.extend(struct.pack("<9Q",ordinal,len(raw),extent,ncall,scall,rcall,packed,flag,elapsed))
   counters.update(chunks=1,raw_bytes=len(raw),policy_calls=ncall,sha_calls=scall,physical_reads=rcall,physical_writes=writes,pack_calls=packed,bypassed_chunks=int(flag==0 and len(raw)>=64))
  loop_ns=time.monotonic_ns()-tick;usage1=resource.getrusage(resource.RUSAGE_SELF)
  require(source.raw[:-1]==GUARD+sr+GUARD and work.raw[:32]==GUARD and work.raw[32+4194304:-1]==GUARD and output.raw[:32]==GUARD and output.raw[160:-1]==GUARD,"four canaries/full control source")
  require(bytes(journal)==raw_files[phase+".hiaqj"],"complete original physical journal equality")
  require(get(1500240)==sum(len(r[0])for r in chunks[phase]),"native total raw extent")
  # Finalize a copy of the actual rolling SHA state through the same native companion.
  ctypes.memmove(a+4160,a+1008000,1184);finish=ctypes.create_string_buffer(bytes([2]))
  size=native["sha"]._entry(finish,1,a+4096,32,a+4160,1184)
  require(size==32 and ctypes.string_at(a+4096,32)==hashlib.sha256(journal).digest(),"complete native rolling journal SHA")
  pstart=time.monotonic_ns();journal_pin=save(phase+"/journal.hiaqj",bytes(journal));stats_pin=save(phase+"/chunks-9u64le.bin",bytes(stats));publish_ns=time.monotonic_ns()-pstart
  result={"phase":phase,"counts":dict(counters),"native_state_calls":dict(phase_counts),"loop_wall_ns":loop_ns,"native_policy_calls_ns_sum":native_ns,"native_sha_calls_ns_sum":sha_ns,
   "self_user_seconds":usage1.ru_utime-usage0.ru_utime,"self_system_seconds":usage1.ru_stime-usage0.ru_stime,"physical_journal":journal_pin,"chunk_statistics":stats_pin,
   "chunk_statistics_fields":["ordinal","raw_bytes","encoded_bytes","policy_calls","sha_calls","physical_reads","pack_calls","private_index_flag_2_means_baseline","chunk_loop_wall_ns"],
   "complete_original_wire_equal":True,"complete_native_rolling_SHA_equal":True,"four_canaries_equal":True,"output_files_fsync_ns":publish_ns}
  REPORT["phases"].append(result);jsonsave(phase+"/REPORT.json",result)
 REPORT["source_after"]=check_source()
 for name,item in files.items():capture_fixed(CORPUS/name,item["bytes"],item["sha256"])
 REPORT["inputs_before_after_equal"]=True;REPORT["loop_wall_ns_sum"]=sum(x["loop_wall_ns"]for x in REPORT["phases"])
 REPORT["native_policy_ns_sum"]=sum(x["native_policy_calls_ns_sum"]for x in REPORT["phases"]);REPORT["native_sha_ns_sum"]=sum(x["native_sha_calls_ns_sum"]for x in REPORT["phases"])
 REPORT["host"]["loadavg_after"]=pathlib.Path("/proc/loadavg").read_text().strip()
 REPORT["passed"]=True
except BaseException as e:REPORT.update(error=repr(e),traceback=traceback.format_exc())
REPORT["worker_ns_until_final_report"]=time.monotonic_ns()-started
rp=jsonsave("REPORT.json",REPORT)
print(json.dumps({"passed":REPORT["passed"],"report":rp,"slot":SPEC["slot"],"arm":SPEC["arm"],"mode":SPEC["mode"],"loop_ns":REPORT.get("loop_wall_ns_sum"),"error":REPORT.get("error"),"traceback":REPORT.get("traceback")}),flush=True)
raise SystemExit(0 if REPORT["passed"]else 1)
