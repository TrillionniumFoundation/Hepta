import sys,termios,json,base64,hashlib,io,tarfile
if sys.stdin.isatty():
 a=termios.tcgetattr(sys.stdin.fileno());a[3]&=~(termios.ECHO|termios.ICANON);termios.tcsetattr(sys.stdin.fileno(),termios.TCSANOW,a)
def emit(v):print(json.dumps(v,sort_keys=True,separators=(",",":")),flush=True)
def sha(b):return hashlib.sha256(b).hexdigest()
def check(b,p):assert len(b)==p["bytes"] and sha(b)==p["sha256"],p
def shape(v):
 if isinstance(v,dict):return {k:({"length":len(x),"first_keys":list(x[0])[:25] if x and isinstance(x[0],dict) else None} if isinstance(x,list) else {"keys":list(x)[:25]} if isinstance(x,dict) else x if len(str(x))<140 else {"type":type(x).__name__,"chars":len(str(x))}) for k,x in v.items()}
 return {"type":type(v).__name__,"length":len(v)}
emit({"ready":True,"readonly":True,"native_execution":False})
head=json.loads(sys.stdin.readline())
for key,pin in head["metadata_pins"].items():check(head[key].encode(),pin)
index=json.loads(head["index_text"]);manifest=json.loads(head["manifest_text"]);projection=json.loads(head["projection_text"]);chain=json.loads(head["chain_text"])
chunks=[]
for p in index["parts"]:
 line=sys.stdin.readline().encode('ascii');check(line,p);b=base64.b64decode(line.strip(),validate=True)
 assert len(b)==p["decoded_bytes"] and sha(b)==p["decoded_sha256"];chunks.append(b)
archive=b"".join(chunks);check(archive,index["archive"])
expected={m["path"]:m for m in manifest["members"]};assert len(expected)==len(manifest["members"])==237
raw={}
with tarfile.open(fileobj=io.BytesIO(archive),mode="r:xz") as tf:
 members=tf.getmembers();assert len(members)==len(expected) and {x.name for x in members}==set(expected)
 for member in members:
  assert member.isfile() and member.name not in raw;m=expected[member.name];assert member.size==m["bytes"] and member.mode==m["mode"]
  data=tf.extractfile(member).read();check(data,m);raw[member.name]=data
assert sum(map(len,raw.values()))==index["member_bytes"]
report=json.loads(raw["original/hia-common-native/report.json"])
workers=[];checkdicts=[];stack=[([],report)];nodes=0
while stack:
 path,v=stack.pop();nodes+=1;assert nodes<4000000
 if isinstance(v,dict):
  if "worker_pid" in v and ("observations" in v or "loaded_before" in v or "schema" in v):workers.append((path,v))
  if "checks" in v:checkdicts.append((path+["checks"],v["checks"]))
  stack.extend((path+[k],x) for k,x in v.items() if isinstance(x,(dict,list)))
 elif isinstance(v,list):stack.extend((path+[i],x) for i,x in enumerate(v) if isinstance(x,(dict,list)))
emit({"phase":"original_archive_and_shapes","archive":index["archive"],"member_count":len(raw),"uncompressed_bytes":sum(map(len,raw.values())),"report_sha256":sha(raw["original/hia-common-native/report.json"]),"top_keys":list(report),"worker_candidates":[{"path":p,"pid":v.get("worker_pid"),"schema":v.get("schema"),"keys":list(v)} for p,v in workers[:50]],"worker_candidates_count":len(workers),"checks":[{"path":p,"count":len(v)} for p,v in checkdicts[:4]]})
while True:
 line=sys.stdin.readline()
 if not line:raise SystemExit("input ended")
 cmd=json.loads(line)
 if cmd["operation"]=="inspect":
  v=report
  for part in cmd["path"]:v=v[part]
  emit({"path":cmd["path"],"shape":shape(v),"sample":v[:2] if isinstance(v,list) else None})
 elif cmd["operation"]=="review_code":
  assert cmd["code_sha256"]==sha(cmd["code"].encode())
  exec(compile(cmd["code"],"<root-authored-readonly-review>","exec"),globals())
  break
 else:raise ValueError("unknown operation")
