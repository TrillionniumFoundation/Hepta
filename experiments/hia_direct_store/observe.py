"""Observe the native Store build independently of the shell driver."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HERE=Path(__file__).resolve().parent
HOST={"bash":1,"cat":49,"chmod":13,"cmp":6,"cp":30,"dirname":1,"install":5,
      "mkdir":2,"realpath":4,"sha256sum":139,"stat":8,"tail":4,"timeout":110}
HIA={"add_header":1,"commands/bundle_packer":4,"commands/packer":1,"commands/word_filter":25,
     "direct":2,"filter":3,"frame":31,"g0":2,"g1":2,"g2":2,"g3":28,"hash":4,"seed":2,"transport":3}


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
    for f in ("build.sh","store_frame.hepta","store_filter.hepta","inputs.sha256","units.list","modules.list"):
        need(pin(work/f)==pin(HERE/f),"driver input "+f)
    for row in (HERE/"inputs.sha256").read_text().splitlines():
        expected,file=row.split()
        need(pin(out/"sources"/file)==expected,"source "+file)
    for row in (HERE/"units.list").read_text().splitlines():
        tag,key,file,raw,packet,image=row.split()
        need(pin(out/"flat"/key)==raw and pin(out/"images"/key)==image,"unit "+key)
    stages=[(pin(out/("g"+str(i))),pin(out/("g"+str(i)+".flat"))) for i in range(4)]
    need(stages[0]!=stages[1]==stages[2]==stages[3],"successors")
    sizes={}
    products={}
    for f in [*sorted((out/"modules").iterdir()),out/"manifest",out/"hia-agent-store"]:
        products[f.name]=pin(f)
        sizes[f.name]=f.stat().st_size
    return dict(observer=pin(Path(__file__)),trace=pin(trace),log=pin(work/"build.log"),
                host=dict(hosts),native=dict(native),connections=0,execveat=0,
                generations=stages,sizes=sizes,products=products)


if __name__=="__main__":
    print(json.dumps(inspect(*(Path(v).resolve(strict=True) for v in sys.argv[1:])),sort_keys=True,indent=2))
