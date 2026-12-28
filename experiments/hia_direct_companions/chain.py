"""Read the complete single-seed execution trace and bind it to prior build inventories."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def need(value,name):
    if not value:
        raise ValueError(name)


def inspect(work):
    cold=work/"cold"
    spec=work/"source/experiments"
    records=work/"processes.log"
    host=Counter()
    native=Counter()
    need(not (work/"err").read_bytes(),"stderr")
    for line in records.read_text().splitlines():
        need("connect(" not in line and "execveat(" not in line,"unexpected syscall")
        if "execve(" not in line:
            continue
        match=re.match(r'^\s*\d+\s+execve\("([^"]+)",',line)
        need(match,"trace format")
        path=match[1]
        name=Path(path).name
        if path in ("/bin/"+name,"/usr/bin/"+name):
            host[name]+=1
        else:
            need(path.startswith(("./","control/native/store/",str(cold)+"/")) and
                 ".." not in Path(path).parts,"command path")
            native[name]+=1
    receipts={p.name:pin(p) for p in (cold/"store").glob("*/*") if p.is_file()}
    need(len(receipts)==8 and pin(cold/"package")==pin(cold/"again"),"Store")
    names={"hia_direct_companions":["install.sh","build.sh","units.list","inputs.sha256",
                "adapter_filter.hepta","link_filter.hepta","packer_filter.hepta","companion.hepta"],
           "hia_direct_store":["build.sh","units.list","inputs.sha256","modules.list",
                "store_frame.hepta","store_filter.hepta"],
           "hia_direct_controller":["combined.sh","build.sh","release.sh","members.list","roles.list",
                "frame.hepta","manifest.hepta","sources.list","packers.list"],
           "hia_seed_release":["cold.sh"]}
    sources={folder+"/"+file:pin(spec/folder/file) for folder,files in names.items() for file in files}
    return dict(host=dict(host),native=dict(native),products=receipts,source=sources,
                trace=pin(records),log=pin(work/"cold.log"),observer=pin(Path(__file__)),
                package=pin(cold/"package"),connections=0,execveat=0,
                receipts={p.name:pin(p) for p in cold.glob("*.json")})


if __name__=="__main__":
    print(json.dumps(inspect(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
