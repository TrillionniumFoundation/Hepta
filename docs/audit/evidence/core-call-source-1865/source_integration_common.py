"""Identity helpers for a new source-only integration; no product execution."""
from __future__ import annotations
import hashlib, json, os, stat
from pathlib import Path
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
MAX_FILE = 128 << 20
def require(ok, message):
    if not ok: raise AssertionError(message)
def digest(raw): return hashlib.sha256(raw).hexdigest()
def identity(info): return [getattr(info, name) for name in FIELDS]
def canonical(value):
    return (json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def stable(path, maximum=MAX_FILE):
    path=Path(path).absolute(); before=path.lstat()
    require(stat.S_ISREG(before.st_mode) and not path.is_symlink(),"ordinary file required: "+str(path))
    require(0<=before.st_size<=maximum,"file exceeds capture bound: "+str(path))
    require(path.resolve(strict=True)==path,"resolved physical path required: "+str(path))
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    try:
        require(identity(os.fstat(fd))==identity(before),"file changed while opening")
        h=hashlib.sha256(); g=hashlib.sha1(b"blob "+str(before.st_size).encode()+b"\0"); n=0
        while True:
            raw=os.read(fd,min(1<<20,maximum+1-n))
            if not raw: break
            n+=len(raw); require(n<=maximum,"file grew beyond bound"); h.update(raw); g.update(raw)
        require(n==before.st_size and identity(os.fstat(fd))==identity(before),"file changed during capture")
    finally: os.close(fd)
    require(identity(path.lstat())==identity(before) and path.resolve(strict=True)==path,"file changed after capture")
    return {"path":str(path),"bytes":n,"sha256":h.hexdigest(),"git_blob":g.hexdigest(),"physical":identity(before)}
def recheck(row):
    require(stable(row["path"])==row,"captured file changed: "+row["path"])
def put(path, value):
    raw=value if type(value) is bytes else canonical(value)
    with Path(path).open("xb") as f: f.write(raw); f.flush(); os.fsync(f.fileno())
    return stable(path)
def snapshot(root):
    root=Path(root).resolve(strict=True); st=root.lstat()
    require(stat.S_ISDIR(st.st_mode),"source root must be a directory")
    binding=[st.st_dev,st.st_ino,st.st_mode,st.st_uid]; files={}; directories={}
    for parent,names,leaves in os.walk(root,topdown=True,followlinks=False):
        parent=Path(parent)
        if parent==root: names[:]=[n for n in names if n!=".git"]
        names.sort(); leaves.sort()
        for name in names:
            p=parent/name; s=p.lstat()
            require(stat.S_ISDIR(s.st_mode) and not p.is_symlink(),"nonordinary source directory")
            directories[p.relative_to(root).as_posix()]=[s.st_dev,s.st_ino,s.st_mode,s.st_uid]
        for name in leaves:
            p=parent/name
            require(not(parent==root and name==".git"),"independent .git directory required")
            files[p.relative_to(root).as_posix()]=stable(p)
    st=root.lstat()
    require(binding==[st.st_dev,st.st_ino,st.st_mode,st.st_uid],"source root changed")
    return {"root":str(root),"root_binding":binding,"directories":directories,"files":files,
            "file_count":len(files),"total_bytes":sum(r["bytes"] for r in files.values())}
def compare_sources(before,after,writable=(),same_bytes=()):
    require(before["root_binding"]==after["root_binding"] and before["directories"]==after["directories"],"source directory custody changed")
    require(set(before["files"])==set(after["files"]),"source inventory changed")
    writable=set(writable); same_bytes=set(same_bytes); differences={}
    require(writable<=set(before["files"]),"declared output absent from source")
    for name,old in before["files"].items():
        new=after["files"][name]
        require(old["physical"][2]==new["physical"][2],"source file mode changed: "+name)
        if old!=new:
            require(name in writable,"undeclared source mutation: "+name)
            differences[name]={"before":old,"after":new}
        if name in same_bytes:
            require((old["bytes"],old["sha256"],old["git_blob"])==(new["bytes"],new["sha256"],new["git_blob"]),"same-byte output changed: "+name)
    return {"before_sha256":digest(canonical(before)),"after_sha256":digest(canonical(after)),
            "files":after["file_count"],"total_bytes":after["total_bytes"],"allowed_writes":sorted(writable),"differences":differences}
def read_json(path, maximum=16<<20):
    row=stable(path,maximum); raw=Path(path).read_bytes()
    require(digest(raw)==row["sha256"],"JSON changed while reading"); recheck(row)
    return json.loads(raw),row
