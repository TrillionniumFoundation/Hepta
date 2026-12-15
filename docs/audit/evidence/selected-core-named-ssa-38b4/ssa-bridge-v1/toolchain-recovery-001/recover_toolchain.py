"""Recover the previously locked official Lean archive and exact file subset."""
from pathlib import Path
import hashlib,json,os,ssl,stat,tarfile,time,traceback,urllib.request
import zstandard
ROOT=Path("/dev/shm/hia-selected-ssa-proof-38b4")
OUT=ROOT/"recovery-001"
URL="https://github.com/leanprover/lean4/releases/download/v4.19.0/lean-4.19.0-linux.tar.zst"
EXPECTED_BYTES=343842845
EXPECTED_SHA="6fe3ce97a58f44e2b3567d455b994eacec5bfe9ae7774f2a573444480ba813fe"
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def main():
 OUT.mkdir(mode=0o700,exist_ok=False)
 report={"schema":"hepta.audit.fixed-lean-toolchain-recovery.v1","passed":False,
         "url":URL,"archive":{"bytes":EXPECTED_BYTES,"sha256":EXPECTED_SHA},
         "Lean_executed":False,"HIA_executed":False,"files":{}}
 started=time.monotonic_ns()
 try:
  raw=(ROOT/"TOOLCHAIN.json").read_bytes()
  assert pin(raw)=={"bytes":164748,"sha256":"2ed4983afe0027c0c87086c504ad091f63f6d9a95d83f3860620e754d5da463e"}
  table=json.loads(raw)["files"];assert len(table)==781
  disk=os.statvfs(ROOT);available=disk.f_bavail*disk.f_frsize
  report["free_before"]=available
  assert available>EXPECTED_BYTES+789199536+268435456
  partial=ROOT/"lean-4.19.0-linux.tar.zst.part"
  archive=ROOT/"lean-4.19.0-linux.tar.zst"
  assert not partial.exists() and not archive.exists() and not (ROOT/"toolchain").exists()
  context=ssl.create_default_context(cafile="/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem")
  request=urllib.request.Request(URL,headers={"User-Agent":"HIA-fixed-proof-toolchain-recovery/1"})
  count=0;digest=hashlib.sha256()
  with urllib.request.urlopen(request,context=context,timeout=45) as response,partial.open("xb") as target:
   report["http_status"]=response.status
   while block:=response.read(1048576):
    count+=len(block);assert count<=EXPECTED_BYTES
    digest.update(block);target.write(block)
   target.flush();os.fsync(target.fileno())
  report["download"]={"bytes":count,"sha256":digest.hexdigest()}
  assert report["download"]==report["archive"]
  partial.rename(archive)
  destination=ROOT/"toolchain";destination.mkdir(mode=0o700)
  prefix="lean-4.19.0-linux/"
  with archive.open("rb") as compressed,zstandard.ZstdDecompressor().stream_reader(compressed) as decoded,tarfile.open(fileobj=decoded,mode="r|") as tar:
   for member in tar:
    if not member.name.startswith(prefix):continue
    name=member.name[len(prefix):]
    if name not in table:continue
    expected=table[name]
    assert name not in report["files"] and member.isfile()
    assert member.size==expected["bytes"] and member.mode==expected["archive_mode"]
    path=destination/name;path.parent.mkdir(parents=True,exist_ok=True)
    digest=hashlib.sha256();count=0
    stream=tar.extractfile(member);assert stream is not None
    with stream,path.open("xb") as output:
     while block:=stream.read(65536):
      count+=len(block);digest.update(block);output.write(block)
     output.flush();os.fsync(output.fileno())
    assert count==expected["bytes"] and digest.hexdigest()==expected["sha256"],name
    path.chmod(int(expected["mode"],8))
    current=path.lstat();assert stat.S_ISREG(current.st_mode) and current.st_nlink==1
    report["files"][name]={"bytes":count,"sha256":digest.hexdigest(),
                         "archive_mode":member.mode,"mode":oct(stat.S_IMODE(current.st_mode))}
  assert set(report["files"])==set(table)
  assert sum(x["bytes"] for x in report["files"].values())==789199536
  assert (ROOT/"TOOLCHAIN.json").read_bytes()==raw
  report["passed"]=True
 except BaseException as error:
  report["exception"]={"type":type(error).__name__,"message":str(error)}
  traceback.print_exc()
 finally:
  report["elapsed_ns"]=str(time.monotonic_ns()-started)
  (OUT/"RESULT.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
 print(json.dumps({"passed":report["passed"],"files":len(report["files"]),"output":str(OUT)}))
 return 0 if report["passed"] else 1
if __name__=="__main__":raise SystemExit(main())
