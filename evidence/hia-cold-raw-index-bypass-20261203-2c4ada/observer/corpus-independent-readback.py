"""Independent data-only readback of six already completed native corpus slots.
No native image is instantiated, no old request is submitted, no sample is replaced.
"""
import os,sys,pathlib,hashlib,json,stat,struct,time,copy,traceback,subprocess,importlib
os.umask(0o077);SPEC=json.load(sys.stdin)
ROOT=pathlib.Path("/home/qian-qi/HeptaRuntimeTasks/hia-R14-cold-raw-index-candidate-20261203-2c4ada-v1")
SRC=ROOT/"source";BUILD=ROOT/"native-construction-continuation-v2";OUT=ROOT/"corpus-independent-readback-v1"
OUT.mkdir(mode=0o700,exist_ok=False);START=time.monotonic_ns()
PLAN_SHA="df32696152983a98e778d2a14bd099f544453f68bdc0cd4c53ddb788df1b255a"
PLAN_BLOB="6f0d2040c0b7e9980a4af5b88a4d73824ccb3268"
OBS_SHA="8c02959983590183371c703aab129f695cadde583c5d8a1d303deae7d3fec1a6"
OBS_BLOB="92f2daccab6eba5de476647559d7b4e94c82d7aa"
TREE="6d41d1ff129223e4f4991413b24e446437cfd5fb";SOURCE="8ed4ae3d9eba26f6a660b84f1fe75170be2469af"
JOBS=[
 ("functional-A","old","functional","1a23e6abed5-e37d-6d2d","059b9f9e7f8edab3863b8c185cd7ad3b9d57ca5ed5b8396702a43d7be940a796",14003,"9976ae71e8d266a96df6db4a1afba308fac7bebaf30093fe270062150efbeb51"),
 ("functional-B","new","functional","1a23e6b62a4-e37d-6d34","93823baad83bad6c0764651a7067507a137fbd259f6165a8c47a1f695083c6a4",14020,"1f6ad605938cd7ac2bee3102938a41c6ca0df1c5ef9b77a27ca5fa95dad06be9"),
 ("01-A","old","timing","1a23e6c59b4-e37d-6d3a","f28f505cc03a303df680165088642aca3ffdc6a7021a0b18a5e52ec7227d5ecd",13885,"10dc3dcb61d66bbb963c05692d4f478827ac7927d80254ae2f9b7048a40d9191"),
 ("02-B","new","timing","1a23e6d949c-e37d-6d3e","1d282e9b0936517713106eacc221f8cb44f2c1c6e01d6ebd0daeeedf712d06a5",13911,"4b4426f85fcf8d45aa45648119e1e9495209357fd5a220c3a52389e5805abe8b"),
 ("03-B","new","timing","1a23e6e9023-e37d-6d43","5670280b508a009019dcf565f06ec07f36633a9feb209d8f2444425bac4ec230",13929,"2e509c22be9570cdb2c74432d7e3194084f91264f2a76cc615b68a122361bf5f"),
 ("04-A","old","timing","1a23e6fd8b7-e37d-6d4c","e1faab03cde99fc47704b3d55c2bea1cca6b7732ba89e08578af722eaa609629",13873,"95228956b9359af0d69107b9df3fe3c4693d42e00629e1bf58d655acb2059279")]
INPUTS={}
def need(x,m):
 if not x:raise ValueError(m)
def sha(b):return hashlib.sha256(b).hexdigest()
def gitblob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def capture(p,size=None,digest=None):
 p=pathlib.Path(p);fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,"regular single-link "+str(p))
  chunks=[]
  while True:
   b=os.read(fd,1048576)
   if not b:break
   chunks.append(b)
  b=b"".join(chunks);need(ident(st)==ident(os.fstat(fd))==ident(os.stat(p,follow_symlinks=False)),"input changed")
  need(size is None or len(b)==size,"input size "+str(p));need(digest is None or sha(b)==digest,"input SHA "+str(p))
  pin={"path":str(p),"bytes":len(b),"sha256":sha(b),"identity":ident(st)};INPUTS[str(p)]=pin
  return b,pin
 finally:os.close(fd)
def save(name,b):
 p=OUT/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(b);f.flush();os.fsync(f.fileno())
 return {"path":str(p),"bytes":len(b),"sha256":sha(b)}
def jsave(name,x):return save(name,(json.dumps(x,indent=2,sort_keys=True)+"\n").encode())
def validate(expected,request,stdin,started,terminal,witness,exit_raw,result,stdout,stderr,observer,plan,previous_exit=0):
 slot,arm,mode,jid,rdigest,rsize,rsha=expected
 jobdir="/home/qian-qi/.local/state/hepta-runtime-mac-worker/jobs/"+jid
 need(request["job_id"]==jid and request["job_dir"]==jobdir and request["stdin_path"]==jobdir+"/stdin.bin","job identity")
 need(request["request_digest"]==rdigest and request["request_fingerprint"]==rdigest,"original observed request digest")
 need(request["args"]==["-I","-B","-c",observer] and request["executable"]=="/home/qian-qi/hia-compiler-gates-20261202-a0c846c577cc-env/bin/python","exact approved executable/args")
 need(request["timeout_seconds"]==183 and request["env"]=={} and request["execution_mode"]=="operator" and request["nice"]==0,"original launcher bounds/env")
 spec=json.loads(stdin)
 need(set(spec)=={"slot","arm","mode","output","observer_source","frozen_plan","frozen_plan_sha256"},"exact spec keys")
 need((spec["slot"],spec["arm"],spec["mode"])==(slot,arm,mode),"fixed slot/arm/mode")
 need(spec["output"]==str(ROOT/"corpus-replay-v1"/slot),"unique output")
 need(spec["observer_source"]==observer and spec["frozen_plan"]==plan and spec["frozen_plan_sha256"]==PLAN_SHA,"complete published source and plan")
 need((started["job_id"],terminal["job_id"],witness["job_id"])==(jid,jid,jid),"owner job")
 nonce=request["launch_nonce"];need(all(x["launch_nonce"]==nonce for x in(started,terminal,witness)),"owner nonce")
 need(terminal["terminal_publication_protocol"]==1 and witness["terminal_publication_protocol"]==1,"owner protocol")
 need(sha(exit_raw)==witness["exit_sha256"] and json.loads(exit_raw)==terminal,"exact exit witness")
 need(terminal["exit_code"]==0 and terminal["timed_out"] is False and terminal["cancelled"] is False,"actual owner status")
 need(terminal["output_complete"] is True and terminal["output_durable"] is True,"complete durable output")
 for name,data in(("stdout",stdout),("stderr",stderr)):
  need(terminal["log_bytes"][name]=={"seen":len(data),"stored":len(data)} and terminal["log_errors"][name] is None and terminal["log_synced"][name] is True and terminal["log_truncated"][name] is False,"complete original stream")
 need(stderr==b"","original stderr")
 start=started["at_unix_ms"];end=terminal["at_unix_ms"]
 need(type(start)is int and type(end)is int and previous_exit<=start<end and end-start<180000,"whole owner wall strictly below work limit")
 need(result["passed"] is True and result["whole_cold_qualified"] is False and result["historical_jobs_replayed"]==0,"component scope")
 need((result["slot"],result["arm"],result["mode"])==(slot,arm,mode),"result slot")
 need(result["work_limit_seconds"]==180 and result["overall_H_limit_seconds"]==183 and 0<result["worker_ns_until_final_report"]<180_000_000_000,"actual whole worker within 180")
 need(result["source_commit"]==SOURCE and result["source_tree"]==TREE,"source content identity")
 for key in("source_before","source_after"):
  v=result[key];need(v["files"]==8599 and v["computed_content_tree"]==TREE and v["content_commit"]==SOURCE and v["all_files_hash_mode_identity"] is True and v["inventory"]["sha256"]=="a8295995468de812c2cf4d72e62f49ea3870b20f5c1c7b9b3689417d9c212995","full source map")
 need(result["source_before"]==result["source_after"] and result["inputs_before_after_equal"] is True,"unchanged full source")
 need([p["phase"] for p in result["phases"]]==["base","modified-cli","original-cli"],"full three phases")
 need(sum(p["counts"]["chunks"] for p in result["phases"])==44140 and sum(p["counts"]["raw_bytes"] for p in result["phases"])==531282292,"complete corpus extent")
 need(all(p["complete_original_wire_equal"] is True and p["complete_native_rolling_SHA_equal"] is True and p["four_canaries_equal"] is True for p in result["phases"]),"original physical bytes/native rolling SHA")
 return {"owner_span_ms":end-start,"worker_ns_until_final_report":result["worker_ns_until_final_report"],"previous_exit_to_start_ms":start-previous_exit if previous_exit else None,"started_unix_ms":start,"ended_unix_ms":end}
R={"schema":"hepta.cold.raw-index-original-corpus-independent-readback.v1","passed":False,"native_executions":0,"historical_jobs_replayed":0,"whole_cold_qualified":False,"scope":"Original six jobs and every physical output; external fixed Git plan/observer and owner witnesses. Current import audit is separate from unavailable historical sys.modules.","slots":[]}
try:
 observer=SPEC["observer"];plan=SPEC["plan"]
 need(sha(observer.encode())==OBS_SHA and gitblob(observer.encode())==OBS_BLOB,"published observer pin")
 need(sha(plan.encode())==PLAN_SHA and gitblob(plan.encode())==PLAN_BLOB,"published plan pin")
 fixed=json.loads(plan);need(fixed["slots"]==[{"id":j[0],"arm":j[1],"mode":j[2]} for j in JOBS],"frozen full order")
 R["observer"]=save("frozen-original-observer.py",observer.encode());R["plan"]=save("FROZEN-PLAN.json",plan.encode())
 need(len(SPEC["jobs"])==6 and len({j[3] for j in JOBS})==6,"unique six jobs")
 previous=0;fixtures=[];reports=[]
 for expected,client in zip(JOBS,SPEC["jobs"]):
  slot,arm,mode,jid,dg,rs,rh=expected
  need((client["slot"],client["arm"],client["mode"],client["job_id"],client["request_digest"],client["report_bytes"],client["report_sha256"])==expected,"original client mapping")
  jd=pathlib.Path("/home/qian-qi/.local/state/hepta-runtime-mac-worker/jobs")/jid;out=ROOT/"corpus-replay-v1"/slot
  originals={};pins={}
  for name in("request.json","stdin.bin","started.json","owner-intent.json","exit.json","exit.witness.json","child.json","launch.json","stdout.log","stderr.log"):
   b,p=capture(jd/name);originals[name]=b;pins[name]=p;save("original-owner/"+slot+"/"+name,b)
  need(originals["stdin.bin"]==client["expected_stdin"].encode(),"exact original client stdin bytes")
  need(originals["started.json"]==originals["owner-intent.json"],"owner-intent unchanged")
  b,p=capture(out/"REPORT.json",rs,rh);result=json.loads(b);reports.append(result);save("original-results/"+slot+"/REPORT.json",b)
  req=json.loads(originals["request.json"]);st=json.loads(originals["started.json"]);ex=json.loads(originals["exit.json"]);wit=json.loads(originals["exit.witness.json"])
  stdout=originals["stdout.log"];message=json.loads(stdout)
  need(message["report"]=={"path":str(out/"REPORT.json"),"bytes":rs,"sha256":rh} and message["passed"] is True,"original stdout binds full report")
  args=[expected,req,originals["stdin.bin"],st,ex,wit,originals["exit.json"],result,stdout,originals["stderr.log"],observer,plan,previous]
  times=validate(*args);fixtures.append(args);previous=ex["at_unix_ms"]
  outputs=[]
  for key in("observer","frozen_plan","construction","corpus_manifest"):
   q=result[key];raw,pin=capture(q["path"],q["bytes"],q["sha256"]);outputs.append(pin)
  totals={}
  for phase in result["phases"]:
   wire,wp=capture(phase["physical_journal"]["path"],phase["physical_journal"]["bytes"],phase["physical_journal"]["sha256"])
   original,_=capture(ROOT/"original-corpus"/(phase["phase"]+".hiaqj"))
   need(wire==original,"independent entire journal bytes")
   raw,sp=capture(phase["chunk_statistics"]["path"],phase["chunk_statistics"]["bytes"],phase["chunk_statistics"]["sha256"])
   need(len(raw)==phase["counts"]["chunks"]*72,"statistics exact extent")
   sums={"chunks":0,"raw_bytes":0,"physical_writes":0,"policy_calls":0,"sha_calls":0,"physical_reads":0,"pack_calls":0,"bypassed_chunks":0}
   encoded=0
   for i,row in enumerate(struct.iter_unpack("<9Q",raw)):
    ordinal,size,extent,nc,sc,rc,pc,flag,ns=row
    need(ordinal==i and 0<size<=16384 and extent>0 and nc>0 and ns>0,"statistics exact row")
    need(flag==2 if arm=="old" else flag in(0,1,2),"flag domain")
    for k,v in(("chunks",1),("raw_bytes",size),("physical_writes",1),("policy_calls",nc),("sha_calls",sc),("physical_reads",rc),("pack_calls",pc),("bypassed_chunks",int(flag==0 and size>=64))):sums[k]+=v
    encoded+=extent
   need(sums==phase["counts"] and encoded==len(wire),"full statistics counters/extent")
   for k,v in sums.items():totals[k]=totals.get(k,0)+v
   outputs.extend((wp,sp))
  R["slots"].append({"slot":slot,"arm":arm,"mode":mode,"job_id":jid,"request_digest":dg,"report":p,"owners":pins,"outputs":outputs,"totals":totals,**times})
 # Meaningful negative mutations of retained data only.
 results=[]
 def reject(label,alter):
  values=copy.deepcopy(fixtures[2]);alter(values)
  try:validate(*values)
  except (ValueError,KeyError,TypeError):results.append(label);return
  raise ValueError("reader accepted negative "+label)
 reject("wrong executable",lambda a:a[1].update(executable="/usr/bin/python3"))
 reject("changed observer argv",lambda a:a[1].__setitem__("args",["-I","-B","-c",observer+"\n"]))
 reject("wrong request digest",lambda a:a[1].update(request_digest="0"*64))
 reject("wrong owner nonce",lambda a:a[3].update(launch_nonce="0"*32))
 reject("timeout 184",lambda a:a[1].update(timeout_seconds=184))
 reject("wrong stdin plan",lambda a:a.__setitem__(2,a[2].replace(PLAN_SHA.encode(),b"0"*64)))
 reject("different arm",lambda a:a[7].update(arm="new"))
 reject("changed witness",lambda a:a[5].update(exit_sha256="0"*64))
 reject("output incomplete",lambda a:a[4].update(output_complete=False))
 reject("owner 180 seconds",lambda a:a[3].update(at_unix_ms=a[4]["at_unix_ms"]-180000))
 reject("worker 180 seconds",lambda a:a[7].update(worker_ns_until_final_report=180000000000))
 reject("out of order owner",lambda a:a.__setitem__(12,a[3]["at_unix_ms"]+1))
 reject("wrong source tree",lambda a:a[7].update(source_tree="0"*40))
 reject("missing source member",lambda a:a[7]["source_before"].update(files=8598))
 reject("missing corpus chunk",lambda a:a[7]["phases"][0]["counts"].update(chunks=36893))
 reject("failed full native SHA",lambda a:a[7]["phases"][0].update(complete_native_rolling_SHA_equal=False))
 reject("claimed whole cold",lambda a:a[7].update(whole_cold_qualified=True))
 reject("truncated stream",lambda a:a[4]["log_bytes"]["stdout"].update(stored=1))
 R["reader_negative_controls"]={"count":len(results),"rejected":results,"new_native_calls":0}
 # Current filesystem/import observation; never relabel this as the original process module log.
 inventory,ip=capture(BUILD/"SOURCE-AFTER.json",4596094,"a8295995468de812c2cf4d72e62f49ea3870b20f5c1c7b9b3689417d9c212995")
 inv=json.loads(inventory);need(len(inv["files"])==8599,"complete inventory")
 filemap={r["path"]:r for r in inv["files"]};cached=[];extra=[]
 for base,dirs,names in os.walk(SRC,followlinks=False):
  if pathlib.Path(base)==SRC and ".git" in dirs:dirs.remove(".git")
  for name in names:
   p=pathlib.Path(base)/name;rel=str(p.relative_to(SRC))
   if name.endswith((".pyc",".pyo")):cached.append(rel)
   if rel not in filemap:extra.append(rel)
 R["current_cache_scan"]={"pyc_pyo":cached,"files_outside_inventory":extra,"historical_sys_modules_recorded":False,"historical_cache_open_trace_recorded":False}
 need(not cached and not extra,"current extra/import caches")
 # Same source import only; never instantiate NativeHiaJsonImage or execute native image.
 sys.path.insert(0,str(SRC));from hepta.hia_json_preflight_native import NativeHiaJsonImage
 module_rows=[]
 for name,module in sorted(sys.modules.copy().items()):
  path=getattr(module,"__file__",None)
  if not path:continue
  p=pathlib.Path(path)
  try:rel=str(p.relative_to(SRC))
  except ValueError:continue
  need(rel in filemap and p.suffix==".py","current imported source member")
  row=filemap[rel];b,pin=capture(p,row["bytes"],row["sha256"]);need(gitblob(b)==row["git_blob"],"current module Git blob")
  loader=getattr(getattr(module,"__spec__",None),"loader",None)
  need(type(loader).__name__=="SourceFileLoader","current loader domain")
  cache=getattr(module,"__cached__",None);need(not cache or not pathlib.Path(cache).exists(),"current imported cache absent")
  module_rows.append({"module":name,"source":pin,"loader":type(loader).__name__,"cached_path":cache,"cache_exists":False})
 need(module_rows,"observed import set")
 R["current_import_probe"]={"modules":module_rows,"native_image_instances":0,"historical_module_identity_proven":False,"scope":"Current same source import resolution, original exact -I -B argv and full source bytes are separately bound. No historical sys.modules or cache-open trace was captured."}
 for path,pin in list(INPUTS.items()):
  st=os.stat(path,follow_symlinks=False);need(ident(st)==pin["identity"],"original input final identity")
 R["all_original_inputs_final_identity_unchanged"]=True
 timing=[v for v in reports if v["mode"]=="timing"];means={a:sum(r["loop_wall_ns_sum"] for r in timing if r["arm"]==a)/2 for a in("old","new")}
 R["finite_measurement"]={"observations_per_arm":2,"loop_mean_ns":means,"relative_mean_reduction":1-means["new"]/means["old"],"whole_cold_estimate":False,"samples_replaced":0,"scope":"Frozen complete 44140-chunk native callback loop; includes Python callbacks, excludes original native syscall adapter and target compiler work."}
 R["original_observer_limitations"]=["Original worker checks deadline at chunk starts, not after final source/report publication. Every retained owner span and monotonic worker total is independently below 180 seconds.","Historical sys.modules/cache-open trace was not captured. Current full cache scan and import source pins are an additional current observation, not retroactive proof.","H owner UNIX span and worker monotonic elapsed are separate clocks, both independently bounded here."]
 R["passed"]=True
except BaseException as e:R.update(error=repr(e),traceback=traceback.format_exc())
R["elapsed_ns"]=time.monotonic_ns()-START;R["inputs"]=jsave("INPUTS.json",list(INPUTS.values()))
pin=jsave("REPORT.json",R)
print(json.dumps({"passed":R["passed"],"report":pin,"error":R.get("error"),"negative_controls":R.get("reader_negative_controls",{}).get("count"),"finite_measurement":R.get("finite_measurement")}),flush=True)
raise SystemExit(0 if R["passed"] else 1)
