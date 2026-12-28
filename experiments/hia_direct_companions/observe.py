"""Observe the Store companion build independently of the shell driver."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
HOST={"bash":1,"cat":6,"chmod":7,"cp":16,"dirname":1,"mkdir":2,
      "realpath":4,"sha256sum":44,"stat":10,"timeout":38}
HIA={"adapter_filter":1,"commands/adapters":2,"commands/batch":1,"commands/embed":1,
     "commands/init":1,"commands/link":1,"companion":8,"direct":4,"link_filter":1,
     "packer_filter":3,"seed":10,"transport":5}


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def pin(path):
    need(path.is_file() and not path.is_symlink(),path.name)
    return sha256(path.read_bytes()).hexdigest()


def inspect(work,out):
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
            native[path[2:]]+=1
        else:
            name=Path(path).name
            need(path in ("/bin/"+name,"/usr/bin/"+name),"host path")
            hosts[name]+=1
    need(native==HIA and hosts==HOST,"execution counts")
    need(pin(work/"build.log")==pin(HERE/"build.log") and not (work/"err").read_bytes(),"build output")
    for f in ("build.sh","adapter_filter.hepta","packer_filter.hepta","link_filter.hepta",
              "companion.hepta","inputs.sha256","units.list"):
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
    for f in sorted([*out.glob("*.in"),*out.glob("*.o"),*out.glob("hia-*")]):
        products[f.name]=pin(f)
        sizes[f.name]=f.stat().st_size
    return dict(observer=pin(Path(__file__)),trace=pin(trace),log=pin(work/"build.log"),
                host=dict(hosts),native=dict(native),connections=0,execveat=0,
                sizes=sizes,products=products)


if __name__=="__main__":
    print(json.dumps(inspect(*(Path(v).resolve(strict=True) for v in sys.argv[1:])),sort_keys=True,indent=2))
