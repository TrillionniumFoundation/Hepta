import sys,json,io,urllib.request,urllib.parse,zipfile,hashlib,os,time,collections
from pathlib import Path
request=json.load(sys.stdin)
url=request["download_url"]
assert urllib.parse.urlparse(url).hostname.endswith(".oaiusercontent.com")
SIZE=131519965
BASE=Path("/home/qian-qi/HeptaRuntimeTasks/hia-f23-source72-data-a0c846c577cc-v1")
BASE.mkdir(mode=0o700,parents=False,exist_ok=False)
class RangeFile(io.RawIOBase):
 def __init__(self):
  self.position=0;self.cache={};self.etag=None;self.requests=[];self.total=0
 def readable(self):return True
 def seekable(self):return True
 def tell(self):return self.position
 def seek(self,offset,whence=0):
  if whence==0:self.position=offset
  elif whence==1:self.position+=offset
  elif whence==2:self.position=SIZE+offset
  else:raise ValueError("bad whence")
  if self.position<0:raise ValueError("negative seek")
  return self.position
 def block(self,index):
  if index not in self.cache:
   start=index*65536;end=min(SIZE,start+65536)-1
   headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"}
   if self.etag is not None:headers["If-Match"]=self.etag
   req=urllib.request.Request(url,headers=headers)
   with urllib.request.urlopen(req,timeout=20) as response:
    if response.status!=206:raise RuntimeError("server did not preserve bounded range")
    if response.headers.get("Content-Range")!=f"bytes {start}-{end}/{SIZE}":raise RuntimeError("range identity differs")
    etag=response.headers.get("ETag")
    if not etag or self.etag is not None and etag!=self.etag:raise RuntimeError("source ETag changed")
    self.etag=etag;data=response.read(65537)
   if len(data)!=end-start+1:raise RuntimeError("range length differs")
   self.cache[index]=data;self.total+=len(data)
   self.requests.append({"offset":start,"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
  return self.cache[index]
 def read(self,count=-1):
  if count<0:count=SIZE-self.position
  count=min(count,SIZE-self.position)
  if count>2097152:raise ValueError("one read exceeds bounded diagnostic range")
  pieces=[]
  while count:
   index,offset=divmod(self.position,65536);chunk=self.block(index)[offset:offset+count]
   if not chunk:raise EOFError("short range")
   pieces.append(chunk);self.position+=len(chunk);count-=len(chunk)
  return b"".join(pieces)
remote=RangeFile()
prefix="component/source-10866-1796380891463341341/"
names=["suite.start.json","suite.result.json","suite.stderr.log","suite.stdout.log","suite/events.jsonl","suite.tree-start.json","suite.tree-terminal.json"]
for label in ("basis-first","basis-second","complete-first","complete-second"):
 for suffix in (".start.json",".result.json"):
  names.append(prefix+"originals/"+label+suffix)
names += [prefix+"originals/complete-first/report.json",prefix+"originals/complete-second/report.json",prefix+"originals/complete-inputs.json",prefix+"originals/complete-first/progress.jsonl",prefix+"complete-vm/candidate.start.json",prefix+"complete-vm/candidate/progress.jsonl",prefix+"complete-vm/candidate/entry-counts.jsonl",prefix+"complete-vm/candidate/case-terminals.jsonl"]
members=[]
with zipfile.ZipFile(remote) as archive:
 inventory=[{"path":i.filename,"bytes":i.file_size,"compressed_bytes":i.compress_size,"crc32":i.CRC} for i in archive.infolist()]
 for name in names:
  info=archive.getinfo(name)
  if info.compress_size>2097152 or info.file_size>16777216:raise ValueError("selected member outside declared small bound")
  raw=archive.read(info)
  path=BASE/"raw"/name;path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
  with path.open("xb") as stream:stream.write(raw)
  os.chmod(path,0o600)
  members.append({"path":name,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"crc32":info.CRC})
def value(name):
 return json.loads((BASE/"raw"/name).read_bytes())
cases=value(prefix+"originals/complete-inputs.json")["cases"]
summary={"schema":"hepta.f23.source72-original-range-diagnostic.v1","artifact_id":15835071174,"artifact_whole_bytes":SIZE,"artifact_expected_whole_sha256":"d4dd89b5837f56698a565673d969d5b1832998f34bc5202b0384f6314e76500b","remote_scope":"bounded existing ZIP members only; no native or test execution; whole archive SHA previously verified on local full original","whole_remote_archive_read":False,"exact_source":"9bc700ad066756e89f02071f6796804fd7fb21d9","complete_input_count":len(cases),"suite_result":value("suite.result.json"),"child_results":{},"progress":{}}
for label in ("basis-first","basis-second","complete-first","complete-second"):
 summary["child_results"][label]=value(prefix+"originals/"+label+".result.json")
summary["candidate_start"]=value(prefix+"complete-vm/candidate.start.json")
for label,name in (("original",prefix+"originals/complete-first/progress.jsonl"),("candidate",prefix+"complete-vm/candidate/progress.jsonl")):
 counts=collections.Counter();last=[];number=0;starts=[];stops=[]
 with (BASE/"raw"/name).open("rb") as stream:
  for line in stream:
   row=json.loads(line);number+=1;counts[row["event"]]+=1;last=(last+[row])[-4:]
   if row["event"]=="start":starts.append(row)
   elif row["event"]=="stop":stops.append(row)
 assert [r["id"] for r in starts]==[c["id"] for c in cases[:len(starts)]]
 assert [r["id"] for r in stops]==[c["id"] for c in cases[:len(stops)]]
 summary["progress"][label]={"rows":number,"events":dict(counts),"last":last,"last_started_input":cases[starts[-1]["ordinal"]] if starts else None,"planned_prefix_verified":True}
for key,name in (("entry_counts",prefix+"complete-vm/candidate/entry-counts.jsonl"),("case_terminals",prefix+"complete-vm/candidate/case-terminals.jsonl")):
 number=0;last=[];entries=0
 with (BASE/"raw"/name).open("rb") as stream:
  for line in stream:
   row=json.loads(line);number+=1;last=(last+[row])[-3:];entries+=row.get("entries",0)
 summary[key]={"rows":number,"last":last,"sum_entries":entries}
summary["raw_members"]=members
summary["range_transport"]={"bytes":remote.total,"requests":remote.requests,"etag":remote.etag}
(BASE/"inventory.json").write_text(json.dumps(inventory,sort_keys=True,indent=2)+"\n")
(BASE/"report.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
small={k:v for k,v in summary.items() if k not in ("raw_members","range_transport","child_results")}
small["child_times"]={k:{"seconds":v.get("elapsed_seconds"),"returncode":v.get("returncode"),"timeout":v.get("timeout")} for k,v in summary["child_results"].items()}
print(json.dumps(small,sort_keys=True,indent=2))
print(json.dumps({"report_path":str(BASE/"report.json"),"report_sha256":hashlib.sha256((BASE/"report.json").read_bytes()).hexdigest(),"report_bytes":(BASE/"report.json").stat().st_size,"range_bytes":remote.total,"raw_members":len(members)}))
