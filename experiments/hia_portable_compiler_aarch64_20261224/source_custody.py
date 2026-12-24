"""Pinned historical git checkout and explicit exact Dot-1547 archive profile."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
import hashlib,json,os,stat,subprocess,sys
from pathlib import Path

HISTORICAL="historical-1533"
CURRENT="dot-1547"
PROFILES={
 HISTORICAL:("b087fad13647e93f6029e77a05475b8426cc5005","54b843a4cdd87487411b4a23dc34c807e05dbe8f","d6a700ade5614a24bccbebb2c2add1b717fbe088cf38c9587893e02a33d3225b"),
 CURRENT:("602a667de5125103ae3155b8437ac2fd89a03887","962612386ae81e0de91d56c3e659bf860b413adc","785ccf846a83e1a8dffecdbaca431ba0b2bd7d57a3b6b48a5b258b2067bcaa04"),
}
SOURCE="30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
CORE="9f64aa36469582c5dd8671c5f54d63aee9cd5ce52025a2577914eeeef7b5539e"
sha=lambda b:hashlib.sha256(b).hexdigest()

def need(ok,reason):
    if not ok:raise ValueError(reason)

def owner_guard():
    need(not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ),"hosted compiler only: native manifest selection")
    from hepta.hia_native_helpers import native_helpers_scope_active
    from hepta.hia_producer_scope_state import COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE
    need(not native_helpers_scope_active(),"hosted compiler only: native helper selection")
    need(all(x.get() is None for x in (COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE)),"hosted compiler only: private producer state")

def argument(parser):
    parser.add_argument("--source-profile",choices=tuple(PROFILES),default=HISTORICAL)

def exact_archive_tree(root):
    """Canonical Git tree identity from all bytes, symlink targets, executable modes and names. No path omissions."""
    count=0
    def oid(kind,raw):return hashlib.sha1(kind+b" "+str(len(raw)).encode()+b"\0"+raw).digest()
    def directory(path):
        nonlocal count
        entries=[]
        for p in path.iterdir():
            s=p.lstat();name=os.fsencode(p.name)
            if stat.S_ISLNK(s.st_mode):
                mode=b"120000";digest=oid(b"blob",os.fsencode(os.readlink(p)));count+=1
            elif stat.S_ISDIR(s.st_mode):
                mode=b"40000";digest=directory(p)
                need(digest is not None,"unexpected empty archive directory")
            elif stat.S_ISREG(s.st_mode):
                mode=b"100755" if s.st_mode&stat.S_IXUSR else b"100644";digest=oid(b"blob",p.read_bytes());count+=1
            else:raise ValueError("unexpected archive path type")
            entries.append((name+(b"/" if mode==b"40000" else b""),mode+b" "+name+b"\0"+digest))
        if not entries:return None
        return oid(b"tree",b"".join(v for _,v in sorted(entries)))
    return directory(root).hex(),count

def verify_checkout(repo,profile):
    head,tree,contract_sha=PROFILES[profile]
    if profile==HISTORICAL:
        def git(*args):return subprocess.check_output(["git","-C",str(repo),*args],timeout=15).decode().strip()
        need(git("rev-parse","HEAD","HEAD^{tree}").splitlines()==[head,tree] and not git("status","--porcelain=v1","--untracked-files=all"),"exact historical clean checkout")
        archive_count=None
    else:
        observed,archive_count=exact_archive_tree(repo)
        need((observed,archive_count)==(tree,5263),"exact complete Dot source archive tree")
    contract=(repo/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
    need(sha(contract)==contract_sha,"exact selected full support contract")
    files=json.loads(contract)["source_identity"]["files"]
    need(all(sha((repo/k).read_bytes())==v for k,v in files.items()),"all support members exact")
    return {"source_profile":profile,"source_head":head,"source_tree":tree,"contract_sha256":contract_sha,"source_files":len(files),"archive_files":archive_count}

def admit_source(repo,profile):
    # Disable caches before the immutable checkout is imported; no hidden pyc.
    sys.dont_write_bytecode=True
    identity=verify_checkout(repo,profile)
    sys.path.insert(0,str(repo))
    owner_guard()
    from hepta.hia_agent_assembly import assemble_program
    source=(repo/"examples/hia_bootstrap/selfhost.hepta").read_bytes()
    need(sha(source)==SOURCE,"exact original compiler source")
    program=assemble_program(source)
    need(program.sha256==CORE,"exact original verified compiler Core")
    owner_guard()
    return program,identity
