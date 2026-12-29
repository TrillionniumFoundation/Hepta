"""Regenerate only the two historical relocatable inputs. Never execute a built object."""
from pathlib import Path
from hashlib import sha256
import sys,subprocess,json
if not __debug__: raise RuntimeError("support input checks require assertions")
root=Path(sys.argv[1]).resolve()
work=Path(sys.argv[2]).resolve()
clang=Path(sys.argv[3]).resolve()
assert not work.is_relative_to(root)
assert subprocess.check_output(["git","-C",root,"rev-parse","HEAD"]).decode().strip()=="1d4bfcaea9e2799c140d08c49f7ac9e2e4c31283"
assert not subprocess.check_output(["git","-C",root,"status","--porcelain"])
static=root/"experiments/hia_a64_static"
sys.path[:0]=[str(root/"experiments/hia_v9_arm64"),str(root)]
import qualify
sys.path.insert(0,str(static))
import prepare
record=json.loads((static/"prepared.json").read_bytes())
def pin(raw):return sha256(raw).hexdigest()
assert pin(clang.read_bytes())==record["tools"]["clang"]
work.mkdir(mode=0o700)
for name in ("observer.S","hia_linux_proc_maps.h"):
 (work/name).write_bytes((root/"tools"/prepare.link.prior.COPIES[name]).read_bytes())
payload=prepare.source(False)
assert pin(payload)==record["observers"]["runtime"]
(work/"runtime.c").write_bytes(payload)
commands=[["--target=aarch64-linux-gnu","-c","observer.S","-o","start.o"],
          [*prepare.link.prior.CFLAGS,"-c","runtime.c","-o","runtime.o"]]
assert commands[1]==record["runtime_commands"][0]
for cmd in commands:
 subprocess.run([clang,*cmd],cwd=work,check=True,timeout=35)
 name=cmd[-1]
 data=(work/name).read_bytes()
 assert pin(data)==record["files"][name]
 print(name,len(data),pin(data))
