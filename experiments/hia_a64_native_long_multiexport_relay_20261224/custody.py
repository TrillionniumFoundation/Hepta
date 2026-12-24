"""Exact source archive and hosted owner check for the isolated long frontier profile."""
if not __debug__:
    raise SystemExit("qualification requires active assertions")
from pathlib import Path
import hashlib,json,os,stat,sys
sha=lambda b:hashlib.sha256(b).hexdigest()
SOURCE_HEAD="4f2afdfda99fc69fe6559401e92c5d86c10b506e"
SOURCE_TREE="f1c2cd725c4874eb8cb31fe829b3e4f16b38221a"
SOURCE_SUPPORT="68edf1fbb289fe4d3b624e337ee04d2f29de910dc559404f9f04b536c61a6e64"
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
    assert exact_tree(root)==(SOURCE_TREE,7254),"exact complete source archive"
    contract=(root/"docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes();assert sha(contract)==SOURCE_SUPPORT
    files=json.loads(contract)["source_identity"]["files"]
    assert len(files)==3745 and all(sha((root/k).read_bytes())==v for k,v in files.items())
    sys.path.insert(0,str(root));owner_guard()
    return {"head":SOURCE_HEAD,"tree":SOURCE_TREE,"archive_files":7254,"source_files":len(files),"support_sha256":SOURCE_SUPPORT}
