import hashlib,json,os,signal,stat,time
from pathlib import Path
started=time.monotonic_ns()
signal.signal(signal.SIGALRM,lambda a,b:(_ for _ in ()).throw(TimeoutError("fixed metadata reader")))
signal.alarm(20)
root=Path("/tmp/hia-maintenance-client-config-desktop-20261205-b1359-v1")
report={"schema":"hepta.client-startup-fixed-metadata.v1","native_executions":0,"model_requests":0,
"credential_files_read":0,"filesystem_writes":0,"environment_values_returned":False,"directories":{}}
for parent in reversed(root.parents):
 if not stat.S_ISDIR(parent.lstat().st_mode):raise ValueError("noncanonical ancestor")
if root.resolve(strict=True)!=root:raise ValueError("fixed directory differs")
for label in ("logs","state","cwd"):
 directory=root/label;st=directory.lstat()
 if not stat.S_ISDIR(st.st_mode):raise ValueError("expected owned directory")
 names=sorted(os.listdir(directory))
 if len(names)>64:raise ValueError("bounded private entries exceeded")
 rows=[]
 for name in names:
  path=directory/name;s=path.lstat()
  row={"name":name,"bytes":s.st_size,"mode":s.st_mode,"mtime_ns":str(s.st_mtime_ns)}
  if label=="logs" and stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_size<=4<<20:
   fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
   try:
    before=os.fstat(fd);raw=b""
    while True:
     b=os.read(fd,65536)
     if not b:break
     raw+=b
     if len(raw)>4<<20:raise ValueError("log extent")
    after=os.fstat(fd)
    if (before.st_ino,before.st_size,before.st_mtime_ns)!=(after.st_ino,after.st_size,after.st_mtime_ns):
     raise ValueError("log changed")
    row["sha256"]=hashlib.sha256(raw).hexdigest()
    lowered=raw.lower()
    row["literal_counts"]={x:lowered.count(x.encode()) for x in
     ("timed out","timeout","connection refused","unauthorized","forbidden","requirements","tls","proxy","error","warn")}
    row["raw_content_returned"]=False
   finally:os.close(fd)
  rows.append(row)
 report["directories"][label]=rows
report["network_environment_names_present"]=[k for k in
 ("HTTP_PROXY","HTTPS_PROXY","ALL_PROXY","NO_PROXY","http_proxy","https_proxy","all_proxy","no_proxy",
  "SSL_CERT_FILE","SSL_CERT_DIR","REQUESTS_CA_BUNDLE","CURL_CA_BUNDLE") if k in os.environ]
report["elapsed_ns"]=str(time.monotonic_ns()-started)
signal.alarm(0);print(json.dumps(report,sort_keys=True,indent=2))
