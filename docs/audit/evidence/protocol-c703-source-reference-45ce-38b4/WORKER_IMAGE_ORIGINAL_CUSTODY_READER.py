import base64,hashlib,io,json,sys,tarfile,termios
flags=termios.tcgetattr(0);flags[3]&=~(termios.ECHO|termios.ICANON);termios.tcsetattr(0,termios.TCSANOW,flags)
print("READY",flush=True)
header=json.loads(sys.stdin.buffer.readline())
def sha(b):return hashlib.sha256(b).hexdigest()
chunks=[]
for p in header["index"]["parts"]:
 raw=sys.stdin.buffer.readline().strip()
 assert len(raw)==p["encoded_bytes"] and sha(raw)==p["encoded_sha256"]
 data=base64.b64decode(raw,validate=True)
 assert len(data)==p["bytes"] and sha(data)==p["sha256"]
 chunks.append(data)
archive=b"".join(chunks)
assert len(archive)==header["index"]["bytes"] and sha(archive)==header["index"]["sha256"]
wanted={r["path"]:r for r in header["copy_pins"]}
selected={}
with tarfile.open(fileobj=io.BytesIO(archive),mode="r:xz") as tf:
 for m in tf:
  assert m.isfile()
  if m.name in wanted:
   raw=tf.extractfile(m).read();pin=wanted[m.name]
   assert len(raw)==pin["bytes"] and sha(raw)==pin["sha256"]
   selected[m.name]={"bytes":len(raw),"sha256":sha(raw),"value":json.loads(raw)}
assert set(selected)==set(wanted)
hits=[]
def walk(v,path):
 if isinstance(v,dict):
  if any(isinstance(x,str) and ("hia-agent-worker"==x or x.endswith("/hia-agent-worker")) for x in v.values()):hits.append({"location":path,"row":v})
  for k,x in v.items():
   if k=="hia-agent-worker" or k.endswith("/hia-agent-worker"):hits.append({"location":path+"/"+k,"value":x})
   walk(x,path+"/"+k)
 elif isinstance(v,list):
  for i,x in enumerate(v):walk(x,path+"/"+str(i))
for name,item in selected.items():walk(item["value"],name)
print(json.dumps({"schema":"hepta.audit.original-copy-worker-identity-readback.v1","public_commit":"5f1b73f9f5139a49c9d31cdf05495b1de55595c6","archive_sha256":sha(archive),"copied_records":[{"path":k,"bytes":v["bytes"],"sha256":v["sha256"],"keys":list(v["value"]) if isinstance(v["value"],dict) else None} for k,v in selected.items()],"worker_rows":hits,"binary_executed":False,"files_written":False},sort_keys=True),flush=True)
