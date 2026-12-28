"""Check the traced combined build before accepting the separate installed tests."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

HOST = set("bash cat chmod cmp cp dd dirname echo find head install mkdir od realpath sha256sum stat tail timeout tr wc xargs".split())
PROGRAMS = set("""
audit.cmd audit_filter.bin bounded1 bounded2 bounded3 bridge.cmd bridge_filter.bin compiler
compiler-1 compiler-2 compiler-3 direct exec flat frame frame-1 frame-2 frame-3 framer.cmd
framer_filter.bin hash.cmd hash_filter.bin hia-compiler hia-directory-package-build hia-native
hia-pack hia-release hia-select ipack manifest packer rframe seed selector selector-again
service.cmd service_filter.bin shim1 spack transport.bin wide1 wide2 wide3
""".split())
HERE=Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def run(work):
    trace=work/"processes.log"
    log=work/"cold.log"
    need(not (work/"err").read_bytes() and digest(log)==digest(HERE/"combined.log"),"cold log")
    hosts=Counter()
    native=Counter()
    packers=set(json.loads((HERE/"products.json").read_bytes())["commands"])
    for line in trace.read_text().splitlines():
        need("execveat(" not in line and "connect(" not in line,"nonlocal execution")
        if "execve(" not in line:
            continue
        m=re.match(r'^\s*\d+\s+execve\("([^"]+)",',line)
        need(m is not None,"execve record")
        path=m[1]
        name=Path(path).name
        if path in ("/bin/"+name, "/usr/bin/"+name):
            need(name in HOST,"host "+name)
            hosts[name]+=1
        else:
            need(path.startswith(("./","control/native/store/",str(work/"cold")+"/"))
                 and ".." not in Path(path).parts and name in PROGRAMS|packers,"native "+name)
            native[name]+=1
    need(set(native)==PROGRAMS|packers and set(hosts)==HOST,"execution domain")
    need(sum(native[k] for k in packers)==22 and native["hash.cmd"]==21 and
         native["manifest"]==native["direct"]==22 and native["hia-directory-package-build"]==3,
         "installed command counts")
    for file,expected in [("observe/service.json","service.json"),("compare.json","schema-40f.json"),
                          ("actual/original.json","stdio.json")]:
        need(digest(work/file)==digest(HERE/expected),"installed "+file)
    cold=work/"cold"
    controller=json.loads((HERE/"install-40e.json").read_bytes())
    key=controller["package"]
    need(digest(cold/"control/package")==digest(cold/"repacked")==digest(cold/"control/again")==key,
         "package")
    for folder in [cold/"control/controller"/key,cold/"repro"/key]:
        entries={p.name:digest(p) for p in folder.iterdir() if p.is_file() and not p.is_symlink()}
        need(entries=={**controller["roles"],"hia-controller.json":controller["manifest"]},"inventory")
    sources=work/"source/experiments/hia_direct_controller"
    for name in ("release.sh","build.sh","combined.sh","boundaries.sh","manifest.hepta","frame.hepta",
                 "roles.list","members.list","sources.list","packers.list"):
        need(digest(sources/name)==digest(HERE/name),"release input "+name)
    return dict(native_attempts=dict(native),host_attempts=dict(hosts),total_attempts=sum(hosts.values())+sum(native.values()),
                executable_descriptors=0,connections=0,private_trace=digest(trace),log=digest(log),package=key,
                suite=digest(work/"actual/original.json"),schema=digest(work/"compare.json"),
                service=digest(work/"observe/service.json"),observer=digest(Path(__file__)))


if __name__=="__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()),sort_keys=True,indent=2))
