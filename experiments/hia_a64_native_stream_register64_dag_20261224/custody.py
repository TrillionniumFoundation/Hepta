"""Exact source archive and hosted owner check for the isolated long frontier profile."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import hashlib,json,os,stat,sys
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE_HEAD="ca9cf1d76c7354cdfd33c379a4d352f497a9dcd8"
SOURCE_TREE="ac9702d82442c958e5cd6f88747c6a38a2ef6600"
SOURCE_SUPPORT="aa69308687f30147b26a0cd0e8d12b0f0e180ff6f32539dd7367c2e6d572e0ee"
def exact_tree(root):
    count=0
    def oid(kind,raw):return hashlib.sha1(kind+b" "+str(len(raw)).encode()+b"\0"+raw).digest()
    def scan(path):
        nonlocal count
        entries=[]
        for q in path.iterdir():
            s=q.lstat();name=os.fsencode(q.name)
            if stat.S_ISLNK(s.st_mode):mode=b"120000";d=oid(b"blob",os.fsencode(os.readlink(q)));count+=1
            elif stat.S_ISDIR(s.st_mode):mode=b"40000";d=scan(q);assert d is not None
            elif stat.S_ISREG(s.st_mode):mode=b"100755" if s.st_mode&stat.S_IXUSR else b"100644";d=oid(b"blob",q.read_bytes());count+=1
            else:raise ValueError("unexpected source archive path")
            entries.append((name+(b"/" if mode==b"40000" else b""),mode+b" "+name+b"\0"+d))
        return oid(b"tree",b"".join(v for _,v in sorted(entries))) if entries else None
    return scan(root).hex(),count
def owner_guard():
    assert not any(k.startswith("HEPTA_HIA_") and k.endswith("_MANIFEST") for k in os.environ)
    from hepta.hia_native_helpers import native_helpers_scope_active
    from hepta.hia_producer_scope_state import COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE
    assert not native_helpers_scope_active() and all(x.get() is None for x in (COMPILER_PRODUCER,HOSTED_SCALAR_PRODUCER,MODULE_CORE_JSON_OWNER,MODULE_CORE_JSON_INTAKE))
def source_guard(root):
    root=root.resolve();sys.dont_write_bytecode=True
    assert exact_tree(root)==(SOURCE_TREE,7237),"exact complete source archive"
    contract=(root/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes();assert sha(contract)==SOURCE_SUPPORT
    files=json.loads(contract)["source_identity"]["files"]
    assert len(files)==3733 and all(sha((root/k).read_bytes())==v for k,v in files.items())
    sys.path.insert(0,str(root));owner_guard()
    return {"head":SOURCE_HEAD,"tree":SOURCE_TREE,"archive_files":7237,"source_files":len(files),"support_sha256":SOURCE_SUPPORT}
