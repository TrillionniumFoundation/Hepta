from pathlib import Path
import os,sys,json,hashlib,gzip,subprocess,time,traceback
os.umask(0o077);started=time.monotonic_ns()
root=Path("/home/qian-qi/HeptaRuntimeTasks/hia-common-E-originals-20261203-2c4ada-v1")
source=root/"campaign-E-originals.tar.gz";target=root/"campaign-E-originals.tar.zst";partial=root/"campaign-E-originals.tar.zst.partial"
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
def fp(p):
 h=hashlib.sha256();n=0
 with p.open("rb") as f:
  while True:
   b=f.read(1<<20)
   if not b:break
   h.update(b);n+=len(b)
 return {"bytes":n,"sha256":h.hexdigest()}
r={"schema":"hepta.current-native-E-lossless-tar-reencoding.v1","status":"HOLD","original_gzip_retained":True,"original_parent_status":"HOLD","product_reexecuted":False}
try:
 raw=(root/"READBACK-v2.json").read_bytes();assert pin(raw)["sha256"]=="c093963fdc68b78327800c90a11bee90cc5d47985811858ede7fb6a93ef6976b";seal=json.loads(raw);r["original_readback"]=pin(raw)
 r["source"]=fp(source);assert r["source"]=={"bytes":3018213476,"sha256":"6200211acf598090cfc18045603ceebbe5adcfcb09909fece400edde8e39c7fb"}
 s=source.stat();before=(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 binary=Path("/usr/bin/zstd");r["compressor"]={"path":str(binary),**fp(binary)}
 v=subprocess.run([str(binary),"--version"],capture_output=True,timeout=10);assert v.returncode==0;r["version"]=v.stdout.decode().strip()
 argv=[str(binary),"-10","-T1","--long=27","--stdout"];r["argv"]=argv
 h=hashlib.sha256();n=0;encoding_started=time.monotonic_ns()
 with partial.open("xb") as out:
  p=subprocess.Popen(argv,stdin=subprocess.PIPE,stdout=out,stderr=subprocess.PIPE)
  try:
   with gzip.open(source,"rb") as inp:
    while True:
     b=inp.read(1<<20)
     if not b:break
     h.update(b);n+=len(b);p.stdin.write(b)
   p.stdin.close();err=p.stderr.read();rc=p.wait(timeout=30)
  except BaseException:
   p.kill();p.wait(timeout=3);raise
  out.flush();os.fsync(out.fileno())
 assert rc==0,err.decode(errors="replace")
 (root/"zstd-encode.stderr").write_bytes(err)
 r["encode_wall_ns"]=time.monotonic_ns()-encoding_started
 r["original_tar"]={"bytes":n,"sha256":h.hexdigest()}
 assert n==seal["uncompressed_archive_bytes"]
 decoded=hashlib.sha256();dn=0
 argv2=[str(binary),"-d","--long=27","--stdout",str(partial)]
 p=subprocess.Popen(argv2,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 while True:
  b=p.stdout.read(1<<20)
  if not b:break
  decoded.update(b);dn+=len(b)
 err=p.stderr.read();rc=p.wait(timeout=30);(root/"zstd-decode.stderr").write_bytes(err)
 assert rc==0 and {"bytes":dn,"sha256":decoded.hexdigest()}==r["original_tar"],"decoded tar bytes differ"
 s=source.stat();assert before==(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 os.rename(partial,target);r["zstd"]={"path":str(target),**fp(target)}
 r.update(status="PASS_IDENTICAL_ORIGINAL_TAR_BYTES",same_tar_eof_sha256_verified=True,original_gzip_crc_eof_verified=True)
except Exception as e:
 r["error"]=type(e).__name__+": "+str(e);r["traceback"]=traceback.format_exc()
r["wall_ns"]=time.monotonic_ns()-started
raw=(json.dumps(r,sort_keys=True,indent=2)+"\n").encode()
with (root/"REENCODING-v3.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
print(json.dumps({"status":r["status"],"report":str(root/"REENCODING-v3.json"),"pin":pin(raw),"source":r.get("source"),"original_tar":r.get("original_tar"),"zstd":r.get("zstd"),"error":r.get("error"),"wall_ns":r["wall_ns"]},sort_keys=True))
raise SystemExit(0 if r["status"]=="PASS_IDENTICAL_ORIGINAL_TAR_BYTES" else 1)
