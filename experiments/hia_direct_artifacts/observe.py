"""Observe the compatibility release independently of the shell driver."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
HOST={"bash":1,"cat":5,"chmod":7,"cmp":4,"cp":16,"dirname":1,"install":2,"mkdir":2,
      "realpath":4,"sha256sum":41,"stat":8,"timeout":40}
HIA={"adapter_filter":1,"hia-directory-package-build":2,"hia-release":1,"hia-select":3,
     "direct":2,"frame":7,"g3":8,"hash":3,"link_filter":1,"manifest":1,"packer_filter":2,
     "programs/adapters":2,"programs/embed":1,"programs/link":1,"programs/publish":1,"transport":4}
PACKAGE="9029492b82f6edc177804ca1dcbb729f9b887dec8caa7505be0a8900efb139a8"


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(path):
    need(path.is_file() and not path.is_symlink(),path.name)
    return sha256(path.read_bytes()).hexdigest()


def inspect(work,out,base):
    trace=work/"processes.log"
    hosts=Counter()
    native=Counter()
    for line in trace.read_text().splitlines():
        need("execveat(" not in line and "connect(" not in line,"unexpected syscall")
        if "execve(" not in line:
            continue
        entry=re.match(r'^\s*\d+\s+execve\("([^"]+)",',line)
        need(entry,"trace format")
        path=entry[1]
        if path.startswith("./"):
            need(".." not in Path(path).parts,"relative path")
            native[path[2:]]+=1
        elif path.startswith(str(base/"base")+"/"):
            need(".." not in Path(path).parts and Path(path).name in ("hia-directory-package-build","hia-select","hia-release"),"release tool")
            native[Path(path).name]+=1
        else:
            name=Path(path).name
            need(path in ("/bin/"+name,"/usr/bin/"+name),"host path")
            hosts[name]+=1
    need(native==HIA and hosts==HOST,"execution counts")
    need(pin(work/"build.log")==pin(HERE/"build.log") and not (work/"err").read_bytes(),"build output")
    for f in ("build.sh","artifact_frame.hepta","helper.hepta","inputs.sha256","units.list"):
        need(pin(work/f)==pin(HERE/f),"driver input "+f)
    for row in (HERE/"inputs.sha256").read_text().splitlines():
        expected,file=row.split()
        need(pin(out/"sources"/Path(file).name)==expected,"source "+file)
    for row in (HERE/"units.list").read_text().splitlines():
        name,file,size,raw=row.split()
        item=out/"flat"/name
        need(pin(item)==raw and item.stat().st_size==int(size),"unit "+name)
    sizes={}
    products={}
    need(pin(out/"package")==pin(out/"again")==PACKAGE,"repack")
    for f in sorted([*(out/"store"/PACKAGE).iterdir(),*(out/"request").iterdir(),out/"package"]):
        products[f.name]=pin(f)
        sizes[f.name]=f.stat().st_size
    return dict(observer=pin(Path(__file__)),trace=pin(trace),log=pin(work/"build.log"),
                host=dict(hosts),native=dict(native),connections=0,execveat=0,
                sizes=sizes,products=products)


if __name__=="__main__":
    print(json.dumps(inspect(*(Path(v).resolve(strict=True) for v in sys.argv[1:])),sort_keys=True,indent=2))
