"""Data-only decoder of the one original aa912 failed cold artifact; no native execution."""
import ast,collections,gzip,hashlib,json,os,struct,sys,time,zipfile
from pathlib import Path

ROOT=Path("/tmp/hia-aa912-journal-readback-38b4-v1")
ZIP=Path("/tmp/hia-aa912-full-cold-original-38b4-v1/original.zip")
READBACK=Path("/tmp/hia-aa912-full-cold-readback-38b4-v1")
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
 p=ROOT/"original_codec.py";raw=p.read_bytes()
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

def main():
 ROOT.mkdir(exist_ok=True);decode,codec_pin=load_decoder()
 before=os.stat(ZIP,follow_symlinks=False)
 manifest=json.loads((READBACK/"MANIFEST.json").read_text());rows={r["path"]:r for r in manifest["members"]}
 phases=json.loads((READBACK/"PHASE_FILES.json").read_text())
 wanted=sys.argv[1:] or ["modified-multi","modified-cli","original-cli"]
 all_summaries=[]
 with zipfile.ZipFile(ZIP) as z:
  owner=z.read("chain/cold/process-owner.receipt");owner_words=struct.unpack_from("<32Q",owner);global_deadline=owner_words[5]
  for name in wanted:
   start=time.monotonic_ns();phase=next(r for r in phases if r["id"]==name)
   path=phase["journal"]["path"];raw=z.read(path)
   require(all(pin(raw)[k]==rows[path][k] for k in ("bytes","sha256","git_blob")),"full original physical journal pin")
   pp="chain/cold/source/examples/hia_bootstrap/cold_plans/"+name+".hiacases";pr=z.read(pp)
   require(all(pin(pr)[k]==rows[pp][k] for k in ("bytes","sha256","git_blob")),"full original plan pin")
   plan=plan_rows(pr);require(len(plan)==phase["expected_nodes"],"original declared node count")
   logical=Logical(plan);stats=physical(raw,decode,logical);result=logical.report()
   for run in logical.runs:
    deadline=run["request_deadline_ns"]
    if run["mode"]==0 and deadline<global_deadline:
     run["driver_request_clock_ns_if_shared_owner_deadline"]=deadline-run["seconds"]*1000000000
    elif run["mode"]==0 and deadline==global_deadline:
     run["driver_request_clock_lower_bound_ns_if_shared_owner_deadline"]=deadline-run["seconds"]*1000000000
   runs_pin=save(name+"/OP5.json",logical.runs)
   mode0=[r for r in logical.runs if r["mode"]==0]
   summary={"phase":name,"original_artifact_id":16853137678,"source_head":"aa91273099b1b7e4b358d7e4e19bb2b3263753d3",
            "physical_journal":phase["journal"],"original_plan":dict(path=pp,**pin(pr)),
            "archive_present":phase["archive"] is not None,"codec_source":codec_pin,"physical":stats,"logical":result,
            "op5_report":runs_pin,"op5_count":len(logical.runs),"mode0_count":len(mode0),
            "mode0_elapsed_ns_sum":sum(r["elapsed_ns"] for r in mode0),
            "mode0_elapsed_ns_max":max((r["elapsed_ns"] for r in mode0),default=0),
            "mode0_reason_counts":dict(collections.Counter(r["reason"] for r in mode0)),
            "mode0_nonzero_exit_count":sum(r["exit_code"]!=0 for r in mode0),
            "first_op5":logical.runs[:2],"last_op5":logical.runs[-2:],
            "owner_start_ns":owner_words[4],"owner_deadline_ns":global_deadline,
            "original_fullcold_passed":False,"readback_native_execution_performed":False,
            "phase_start_timestamp_not_present":True,"readback_elapsed_ns":time.monotonic_ns()-start}
   summary_pin=save(name+"/RESULT.json",summary);all_summaries.append({"phase":name,"summary":summary_pin})
   print(json.dumps({"phase":name,"summary":summary_pin,"nodes":result["complete_nodes"],"expected":len(plan),"op5":len(logical.runs),
                     "op5_elapsed_seconds_sum":sum(r["elapsed_ns"] for r in mode0)/1e9,
                     "last_node":result["last_complete_nodes"][-1] if result["last_complete_nodes"] else None,
                     "next_node":result["next_expected_plan_node"],"physical_partial":stats["partial_physical_tail"],
                     "logical_partial":result["partial_logical_record"],"nonzero_journal_failure_count":len(result["nonzero_journal_failures"]),
                     "elapsed_seconds":summary["readback_elapsed_ns"]/1e9}),flush=True)
 after=os.stat(ZIP,follow_symlinks=False)
 stamp=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 require(stamp(before)==stamp(after),"original ZIP physical stamp unchanged")
 print(json.dumps({"status":"DATA_ONLY_JOURNAL_READBACK_COMPLETE","phases":all_summaries,"zip_unchanged":True,"product_rerun":False}),flush=True)

if __name__=="__main__":main()
