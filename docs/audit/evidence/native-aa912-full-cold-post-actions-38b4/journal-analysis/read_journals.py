"""Data-only decoder of the one original aa912 failed cold artifact; no native execution."""
import ast,collections,gzip,hashlib,json,os,stat,struct,sys,time,traceback,zipfile
from pathlib import Path

BASE=Path(__file__).resolve().parent
ROOT=Path(os.environ["HIA_READBACK_OUTPUT"])
ZIP=Path(os.environ["HIA_ORIGINAL_ARCHIVE"])
READBACK=BASE/"inputs"
EXPECTED={"archive":{"bytes":307922874,"sha256":"edbe89b65492ff567a65cc7a0f691418ecf2bff62c39f13643a7c60f4d20b31c","git_blob":"8c07fc4841a19389df3fea55576a872384e96e98"},"manifest":{"bytes":731187,"sha256":"f1f95f508131163999de667067f07e293d4a9bf52c00072756a2925068e13885","git_blob":"20ef61ad37a548d39676b0174e2d8410e0cf7558"},"phases":{"bytes":30779,"sha256":"500d6ec63c51f86e3f5de42a8e7520cfe6c1c2f588c11d5d511a1bc28cb58e93","git_blob":"c4c84dabe9784a34f398b57c53029f37a06dce1d"},"codec":{"bytes":15956,"sha256":"d5efd66650d918b44b3592f060aa3bca553a86be9c5ac9b0d738ae88eecbc273","git_blob":"5ee1ef7bf39559a083ce61c1777e4104442356b9"}}
U64=(1<<64)-1
AZ01=b"HIAQAZ01";AZ02=b"HIAQAZ02";AZ03=b"HIAQAZ03"
MAGIC=int.from_bytes(b"HIAQJL01","little")
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def require(ok,reason):
 if not ok: raise ValueError(reason)
def save(name,value):
 raw=(json.dumps(value,sort_keys=True,indent=2,ensure_ascii=True)+"\n").encode()
 p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def fingerprint(raw):
 value=14695981039346656037;n=len(raw)//8*8
 for (word,) in struct.iter_unpack("<Q",raw[:n]):value=((value^word)*1099511628211)&U64
 for byte in raw[n:]:value=((value^byte)*1099511628211)&U64
 return value
def load_decoder():
 p=BASE/"original_codec.py";raw=p.read_bytes()
 require(pin(raw)["git_blob"]=="5ee1ef7bf39559a083ce61c1777e4104442356b9","exact original pure-codec source")
 tree=ast.parse(raw);nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=="decode"]
 require(len(nodes)==1,"unique original decode")
 scope={"struct":struct,"MAX_ENCODED":65536,"MAX_RAW":65504,"OLD":AZ01,"NEW":AZ02}
 exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),"exec"),scope)
 return scope["decode"],pin(raw)

def plan_rows(raw):
 require(raw[:8]==b"HIAQPL01" and len(raw)>=32,"plan header")
 count,reserved0,reserved1=struct.unpack_from("<3Q",raw,8)
 require(0<count<=65536 and reserved0==reserved1==0,"plan cardinality")
 rows=[];at=32
 for i in range(count):
  require(len(raw)-at>=32,"plan node header")
  op,ident,argc,psize=struct.unpack_from("<4Q",raw,at);at+=32
  require(1<=op<=17 and ident<=4096 and argc<=128 and psize<=1048576,"plan domains")
  end=at+argc*8+psize;require(end<=len(raw),"plan body")
  body=raw[at:end];args=struct.unpack_from("<"+"Q"*argc,body) if argc else ()
  payload=body[argc*8:]
  rows.append({"op":op,"id":ident,"argc":argc,"payload_bytes":psize,"args":args,
               "body_sha256":hashlib.sha256(body).hexdigest(),"payload_prefix_hex":payload[:128].hex()})
  at=end
 require(at==len(raw),"complete plan extent")
 return rows

class Logical:
 def __init__(self,plan):
  self.plan=plan;self.pending=bytearray();self.row=None;self.offset=0;self.count=0
  self.sha=hashlib.sha256();self.op_counts=collections.Counter();self.last=collections.deque(maxlen=12)
  self.failures=[];self.runs=[];self.partial=None;self.current_start=0
 def new_header(self,raw):
  h=struct.unpack("<8Q",raw);require(h[0]==MAGIC and h[1]==self.count,"journal magic/index")
  require(h[1]<len(self.plan),"journal within original plan")
  p=self.plan[h[1]]
  require(tuple(h[2:6])==(p["op"],p["id"],p["argc"],p["payload_bytes"]),"journal original plan header")
  require(1<=h[2]<=17 and h[3]<=4096 and h[4]<=128 and h[5]<=1048576 and h[6]<=9223372036853726207,"journal domains")
  self.row={"index":h[1],"op":h[2],"id":h[3],"argument_count":h[4],"payload_bytes":h[5],
            "result_bytes":h[6],"failure_u64":str(h[7]),"logical_offset":self.current_start,
            "header_hex":raw.hex(),"args_u64_decimal":[str(v) for v in p["args"]],
            "payload_prefix_hex":p["payload_prefix_hex"]}
  self.body_left=h[4]*8+h[5];self.result_left=h[6];self.body_sha=hashlib.sha256();self.result_sha=hashlib.sha256()
  self.prefix=bytearray();self.tail=bytearray();self.stage="body"
 def finish(self):
  row=self.row;p=self.plan[self.count]
  require(self.body_sha.hexdigest()==p["body_sha256"],"complete journal args+payload equal original plan")
  row["args_payload_sha256"]=self.body_sha.hexdigest();row["result_sha256"]=self.result_sha.hexdigest()
  if row["op"]==5:
   run=dict(row);raw=bytes(self.prefix)
   require(len(raw)>=64 and raw[:8]==b"HIAQRR01","op5 original result header")
   magic,out_n,err_n,receipt_n,shared_n,mode,request_n,reserved=struct.unpack_from("<8Q",raw)
   require(mode in (0,1) and reserved==0 and 64+out_n+err_n+receipt_n+shared_n+request_n==row["result_bytes"],"op5 result full extent")
   require(64+receipt_n<=len(raw) and request_n<=len(self.tail),"bounded complete receipt/request capture")
   receipt=raw[64:64+receipt_n];request=bytes(self.tail[-request_n:]) if request_n else b""
   run.update(stdout_bytes=out_n,stderr_bytes=err_n,receipt=pin(receipt),receipt_hex=receipt.hex(),
              shared_bytes=shared_n,mode=mode,request=pin(request),request_prefix_hex=request[:128].hex(),
              seconds=p["args"][2],result_header_hex=raw[:64].hex())
   require(len(request)>=128,"complete request header")
   if mode==0:
    require(receipt_n==128 and receipt[:8]==b"HIASBR01" and request[:8]==b"HIASUB01","mode0 real receipt/request")
    q=struct.unpack("<16Q",receipt)
    run.update(exit_code=q[1] if q[1]<(1<<63) else q[1]-(1<<64),reason=q[2],
               raw_wait=q[3],pid=q[4],output_complete=q[12],fsync_complete=q[13],
               elapsed_ns=q[14],leader_reaped=q[15],request_deadline_ns=struct.unpack_from("<Q",request,16)[0],
               receipt_u64_decimal=[str(v) for v in q])
   else:
    require(receipt[:8]==b"HIACOR01" and request[:8]==b"HIACOW01","mode1 real receipt/request")
    run.update(request_start_ns=struct.unpack_from("<Q",request,16)[0],
               request_deadline_ns=struct.unpack_from("<Q",request,24)[0])
   self.runs.append(run)
   row["run_ordinal"]=len(self.runs)-1
  self.op_counts[row["op"]]+=1;self.last.append(row)
  if row["failure_u64"]!="0":self.failures.append(row)
  self.count+=1;self.row=None
 def feed(self,raw):
  self.sha.update(raw);at=0
  while at<len(raw) or (self.row is not None and self.body_left==0 and self.result_left==0):
   if self.row is None:
    n=min(64-len(self.pending),len(raw)-at)
    if not self.pending:self.current_start=self.offset
    self.pending.extend(raw[at:at+n]);at+=n;self.offset+=n
    if len(self.pending)<64:break
    head=bytes(self.pending);self.pending.clear();self.new_header(head)
   if self.body_left:
    n=min(self.body_left,len(raw)-at);part=raw[at:at+n]
    self.body_sha.update(part);self.body_left-=n;at+=n;self.offset+=n
    if self.body_left:break
   if self.result_left:
    n=min(self.result_left,len(raw)-at);part=raw[at:at+n]
    self.result_sha.update(part)
    if self.row["op"]==5:
     if len(self.prefix)<4096:self.prefix.extend(part[:4096-len(self.prefix)])
     self.tail.extend(part)
     if len(self.tail)>65536:del self.tail[:-65536]
    self.result_left-=n;at+=n;self.offset+=n
    if self.result_left:break
   self.finish()
 def report(self):
  partial=None
  if self.row is not None:
   partial=dict(self.row);partial.update(remaining_args_payload_bytes=self.body_left,remaining_result_bytes=self.result_left)
  elif self.pending:
   partial={"logical_offset":self.current_start,"partial_header_bytes":len(self.pending),"partial_header_hex":self.pending.hex()}
  nxt=None
  if self.count<len(self.plan):
   p=self.plan[self.count];nxt={"index":self.count,**{k:v for k,v in p.items() if k!="args"},
                            "args_u64_decimal":[str(x) for x in p["args"]]}
  return {"complete_nodes":self.count,"expected_nodes":len(self.plan),"logical_bytes":self.offset,
          "logical_sha256":self.sha.hexdigest(),"operation_counts":dict(self.op_counts),"last_complete_nodes":list(self.last),
          "nonzero_journal_failures":self.failures,"partial_logical_record":partial,"next_expected_plan_node":nxt}

def physical(raw,decode,consumer):
 at=0;normal={};slots={};cached=collections.OrderedDict();stats=collections.Counter()
 while at<len(raw):
  if len(raw)-at<32:
   return {**dict(stats),"complete_physical_bytes":at,"partial_physical_tail":{"offset":at,"bytes":len(raw)-at,"hex":raw[at:].hex()}}
  magic,size,payload,mode=struct.unpack_from("<8s3Q",raw,at)
  require(magic in (AZ01,AZ02,AZ03) and 0<size<=65504,"physical magic/raw size")
  end=at+32+payload
  if end>len(raw):
   return {**dict(stats),"complete_physical_bytes":at,"partial_physical_tail":{"offset":at,"declared_payload_bytes":payload,"available_payload_bytes":len(raw)-at-32,"header_hex":raw[at:at+32].hex()}}
  if magic==AZ03:
   require(payload==8 and mode==3,"backref full wire")
   prior=struct.unpack_from("<Q",raw,at+32)[0]
   require(prior in normal and prior<at and at-prior>=64,"backref actual previous normal boundary")
   prior_end,prior_size,fp=normal[prior];require(prior_end<=at and prior_size==size,"backref extent/size")
   require(slots[fp&8191]==(fp,prior+1,prior_end-prior),"original bounded cache prior identity")
   if prior in cached:decoded=cached.pop(prior);cached[prior]=decoded;stats["decode_cache_hits"]+=1
   else:decoded=decode(raw[prior:prior_end])
   stats["back_reference_chunks"]+=1
  else:
   require(mode<=(1 if magic==AZ01 else 2) and 0<payload<=65504,"normal encoded domain")
   decoded=decode(raw[at:end]);fp=fingerprint(raw[at:end]) if end-at>=64 else None
   normal[at]=(end,size,fp)
   if fp is not None:slots[fp&8191]=(fp,at+1,end-at)
   cached[at]=decoded
   if len(cached)>128:cached.popitem(last=False)
   stats["normal_chunks"]+=1
  require(len(decoded)==size,"physical declared decoded size")
  consumer.feed(decoded);stats["chunks"]+=1;stats["logical_bytes"]+=size;at=end
 return {**dict(stats),"complete_physical_bytes":at,"partial_physical_tail":None}

def observe_file(path,expected=None):
 fd=os.open(path,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW)
 try:
  a=os.fstat(fd);require(stat.S_ISREG(a.st_mode) and a.st_nlink==1,"ordinary single-link input")
  sh=hashlib.sha256();gh=hashlib.sha1(b"blob "+str(a.st_size).encode()+b"\0");total=0
  while True:
   raw=os.read(fd,1<<20)
   if not raw:break
   sh.update(raw);gh.update(raw);total+=len(raw)
  b=os.fstat(fd)
  stamp=lambda x:[str(x.st_dev),str(x.st_ino),str(x.st_size),str(x.st_mtime_ns),str(x.st_ctime_ns),str(x.st_mode)]
  require(stamp(a)==stamp(b) and total==a.st_size,"input unchanged while reading")
  result={"bytes":total,"sha256":sh.hexdigest(),"git_blob":gh.hexdigest(),"physical_stamp":stamp(a)}
  if expected:require(all(result[k]==expected[k] for k in ("bytes","sha256","git_blob")),"exact complete input pin: "+path.name)
  return result
 finally:os.close(fd)

def checked_member(z,rows,name):
 raw=z.read(name);actual=pin(raw)
 require(all(actual[k]==rows[name][k] for k in ("bytes","sha256","git_blob")),"complete original ZIP member: "+name)
 return raw

def copy_gzip(name,raw):
 out=gzip.compress(raw,compresslevel=6,mtime=0);p=ROOT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(out);f.flush();os.fsync(f.fileno())
 return {"path":name,"original":pin(raw),"gzip":pin(out)}

def archive_bytes(raw,phase,plan,rows):
 require(len(raw)>=64 and raw[:8]==b"HIAQAR01","archive fixed header")
 count,nodes,plan_n=struct.unpack_from("<3Q",raw,8)
 require(nodes==phase["expected_nodes"] and plan_n==len(plan) and raw[32:64]==hashlib.sha256(plan).digest(),"archive source plan pin")
 require(0<count<=4096,"archive inventory bound")
 at=64;entries=[];seen=set()
 for i in range(count):
  require(len(raw)-at>=176,"archive entry header")
  name_n,size=struct.unpack_from("<2Q",raw,at);digest=raw[at+16:at+48];name_raw=raw[at+48:at+176]
  require(0<name_n<=128 and name_raw[name_n:]==bytes(128-name_n),"archive name extent")
  name=name_raw[:name_n].decode("ascii");require(name not in seen and "/" not in name and name not in (".",".."),"archive flat unique name")
  seen.add(name);at+=176;end=at+size;require(end<=len(raw),"archive payload extent")
  actual=pin(raw[at:end]);require(actual["sha256"]==digest.hex(),"complete archive payload SHA")
  member="chain/cold/qualification/"+phase["id"]+"/"+name
  require(member in rows and all(actual[k]==rows[member][k] for k in ("bytes","sha256","git_blob")),"archive payload equals original persisted member")
  entries.append(dict(name=name,**actual));at=end
 require(at==len(raw),"whole archive byte extent; no assumed footer")
 return {"original_archive":phase["archive"],"complete_entries":entries,"byte_complete":True,
         "separately_persisted_master_success_receipt_observed":False,
         "zip_mode_is_not_original_host_mode_proof":True,"archive_seal_or_master_acceptance_not_proved":True}

def main():
 ROOT.mkdir(mode=0o700,exist_ok=True)
 paths=[("original_archive",ZIP,EXPECTED["archive"]),
        ("member_manifest",READBACK/"MANIFEST.json",EXPECTED["manifest"]),
        ("phase_inventory",READBACK/"PHASE_FILES.json",EXPECTED["phases"]),
        ("original_codec",BASE/"original_codec.py",EXPECTED["codec"]),
        ("data_reader",Path(__file__).resolve(),None)]
 report={"schema":"hia.aa912.original-failed-cold.journal-data-readback.v1",
         "original_run_id":49483320956,"original_job_id":152331927728,"original_artifact_id":16853137678,
         "source_head":"aa91273099b1b7e4b358d7e4e19bb2b3263753d3",
         "data_reader_run_id":os.environ.get("HIA_ACTIONS_RUN_ID"),
         "data_reader_attempt":os.environ.get("HIA_ACTIONS_RUN_ATTEMPT"),
         "native_or_product_execution":False,"original_fullcold_passed":False,
         "original_product_limits_unchanged":{"wall_seconds":180,"cleanup_seconds":3,"phase_workers":2},
         "before":{},"after":{},"after_errors":[],"phases":[],"errors":[],"raw_copies":[]}
 failure=None
 try:
  require("GITHUB_TOKEN" not in os.environ and "GH_TOKEN" not in os.environ,"no download token in data reader")
  require(report["data_reader_attempt"]=="1","one explicitly named data-reader attempt")
  for label,path,expected in paths:report["before"][label]=observe_file(path,expected)
  decode,codec_pin=load_decoder()
  manifest=json.loads((READBACK/"MANIFEST.json").read_text());rows={r["path"]:r for r in manifest["members"]}
  require(manifest["archive"]==EXPECTED["archive"] and len(rows)==2074,"frozen original inventory")
  phases=json.loads((READBACK/"PHASE_FILES.json").read_text())
  first=["modified-multi","modified-cli","original-cli"]
  wanted=first+[r["id"] for r in phases if r["journal"] is not None and r["id"] not in first]
  require(len(wanted)==34 and len(set(wanted))==34,"exact original journal inventory")
  with zipfile.ZipFile(ZIP) as z:
   infos=z.infolist();require(len(infos)==2074 and {i.filename for i in infos}==set(rows),"complete ZIP member inventory")
   for i in infos:
    r=rows[i.filename]
    require(i.file_size==r["bytes"] and i.compress_size==r["compressed_bytes"] and i.CRC==r["crc32"] and i.external_attr>>16==r["zip_mode"],"original ZIP member metadata")
   owner=checked_member(z,rows,"chain/cold/process-owner.receipt");owner_words=struct.unpack_from("<32Q",owner)
   require(owner[:8]==b"HIACOR01" and owner_words[1]==2 and owner_words[9]==124 and owner_words[10]==1,"original native deadline failure retained")
   global_deadline=owner_words[5]
   for name in ("chain/cold/process-owner.receipt","chain/qualification.json","chain/full-cold.exec.trace","chain/full-cold.resources.jsonl"):
    raw=checked_member(z,rows,name);report["raw_copies"].append(copy_gzip("original/"+name+".gz",raw))
   for name in wanted:
    started=time.monotonic_ns();phase=next(r for r in phases if r["id"]==name)
    summary={"phase":name,"original_journal":phase["journal"],"errors":[]}
    try:
     path=phase["journal"]["path"];raw=checked_member(z,rows,path)
     pp="chain/cold/source/examples/hia_bootstrap/cold_plans/"+name+".hiacases";pr=checked_member(z,rows,pp)
     plan=plan_rows(pr);require(len(plan)==phase["expected_nodes"],"original declared node count")
     if name in first:
      report["raw_copies"].append(copy_gzip("original/"+path+".gz",raw))
      report["raw_copies"].append(copy_gzip("original/"+pp+".gz",pr))
     logical=Logical(plan);stats=physical(raw,decode,logical);result=logical.report()
     for run in logical.runs:
      deadline=run["request_deadline_ns"]
      if run["mode"]==0 and deadline<global_deadline:
       run["driver_request_clock_ns_if_shared_owner_deadline"]=deadline-run["seconds"]*1000000000
      elif run["mode"]==0 and deadline==global_deadline:
       run["driver_request_clock_lower_bound_ns_if_shared_owner_deadline"]=deadline-run["seconds"]*1000000000
     runs_pin=save(name+"/OP5.json",logical.runs)
     mode0=[r for r in logical.runs if r["mode"]==0]
     clocks=[r["driver_request_clock_ns_if_shared_owner_deadline"] for r in mode0 if "driver_request_clock_ns_if_shared_owner_deadline" in r]
     archive=None
     if phase["archive"] is not None:
      ar=checked_member(z,rows,phase["archive"]["path"])
      try:archive=archive_bytes(ar,phase,pr,rows)
      except Exception as error:
       archive={"original_archive":phase["archive"],"byte_complete":False,
                "format_observation":{"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()},
                "archive_seal_or_master_acceptance_not_proved":True}
     summary.update(status="DATA_DECODED_ORIGINAL_GATE_REMAINS_FAIL",original_plan=dict(path=pp,**pin(pr)),
              archive=archive,codec_source=codec_pin,physical=stats,logical=result,op5_report=runs_pin,
              op5_count=len(logical.runs),mode0_count=len(mode0),
              mode0_elapsed_ns_sum=sum(r["elapsed_ns"] for r in mode0),
              mode0_elapsed_ns_max=max((r["elapsed_ns"] for r in mode0),default=0),
              mode0_reason_counts=dict(collections.Counter(r["reason"] for r in mode0)),
              mode0_nonzero_exit_count=sum(r["exit_code"]!=0 for r in mode0),
              first_op5=logical.runs[:2],last_op5=logical.runs[-2:],
              first_uncapped_driver_request_ns=min(clocks,default=None),
              last_uncapped_driver_request_ns=max(clocks,default=None),
              owner_start_ns=owner_words[4],owner_deadline_ns=global_deadline,
              phase_start_timestamp_not_present=True,
              archive_success_receipt_not_inferred_from_archive_bytes=True)
    except BaseException as error:
     summary["status"]="DATA_READ_ERROR";summary["errors"].append({"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()})
     report["errors"].append({"phase":name,**summary["errors"][-1]})
    finally:
     summary["readback_elapsed_ns"]=time.monotonic_ns()-started
     summary_pin=save(name+"/RESULT.json",summary)
     report["phases"].append({"phase":name,"summary":summary_pin,"status":summary["status"],
       "complete_nodes":summary.get("logical",{}).get("complete_nodes"),
       "expected_nodes":phase["expected_nodes"],"op5_count":summary.get("op5_count"),
       "mode0_elapsed_ns_sum":summary.get("mode0_elapsed_ns_sum"),
       "first_uncapped_driver_request_ns":summary.get("first_uncapped_driver_request_ns"),
       "last_uncapped_driver_request_ns":summary.get("last_uncapped_driver_request_ns")})
     print(json.dumps(report["phases"][-1],sort_keys=True),flush=True)
  require(not report["errors"],"one or more original journals could not be fully decoded")
 except BaseException as error:
  failure=error;report["exception"]={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()}
 finally:
  for label,path,expected in paths:
   try:
    current=observe_file(path,expected);report["after"][label]=current
    require(current==report["before"].get(label),"whole input bytes and physical stamp unchanged: "+label)
   except BaseException as error:
    report["after_errors"].append({"input":label,"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()})
  report["status"]="DATA_READBACK_PASS_ORIGINAL_GATE_FAIL" if failure is None and not report["after_errors"] else "DATA_READBACK_FAIL"
  result_pin=save("RESULT.json",report)
  print(json.dumps({"status":report["status"],"result":result_pin,"original_fullcold_passed":False,
                    "product_or_native_reexecution":False,"phases":len(report["phases"]),"after_errors":len(report["after_errors"])}),flush=True)
 if failure is not None:raise failure
 require(not report["after_errors"],"original inputs changed or could not all be reobserved")

if __name__=="__main__":main()
