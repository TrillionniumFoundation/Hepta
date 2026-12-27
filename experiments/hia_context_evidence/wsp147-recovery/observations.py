"""Check the real filesystem steps of the pinned RecoveryStore without changing its logic."""
import json
import os
import re
import stat
from fixtures import P,C,identity

ACTIVE="ACTIVE.safetensors"
JOURNAL="JOURNAL.json"
EVENTS="EVENTS.jsonl"
LOCK="WRITER.lock"
NAMES={"S.P":"parent-"+identity(P)["sha256"]+".snapshot",
       "S.C":"candidate-"+identity(C)["sha256"]+".snapshot"}
SNAPSHOT_STEPS=("file_sync","stage_directory_sync","stage_readback")
ATOMIC_STEPS=("temp_open",*SNAPSHOT_STEPS,"replace","commit_directory_sync","commit_readback")
EXIT=73


def parse_snap(role,data):
    key="S.P" if role=="parent" else "S.C"
    assert data==dict(file=NAMES[key],**identity(P if role=="parent" else C))


def role_of(name,body):
    if name in NAMES.values():
        assert body==(P if name==NAMES["S.P"] else C)
        return "S.P" if body==P else "S.C"
    if body in (P,C):
        assert name==ACTIVE or name.startswith(".tmp-")
        return "A.P" if body==P else "A.C"
    rows=[json.loads(line) for line in body.splitlines()]
    assert rows and body.endswith(b"\n")
    last=rows[-1]
    if "event" in last:
        assert name==EVENTS or name.startswith(".tmp-")
        return "E."+last["event"]+("."+last["backend"] if "backend" in last else "")
    assert len(rows)==1 and (name==JOURNAL or name.startswith(".tmp-"))
    parse_snap("parent",last["parent"])
    parse_snap("candidate",last["candidate"])
    return "J."+last["phase"]+("."+last["last_recovery_backend"] if last["last_recovery_backend"] else "")


def file_stamp(path):
    s=path.lstat()
    return (s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,path.read_bytes())


def observe(root):
    assert stat.S_IMODE(root.stat().st_mode)==0o700 and root.stat().st_uid==os.getuid()
    names={p.name for p in root.iterdir()}
    assert {LOCK,ACTIVE}<=names
    temporary={}
    for p in root.iterdir():
        name=p.name
        s=p.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==os.getuid()
        assert stat.S_IMODE(s.st_mode)==(0o400 if name in NAMES.values() else 0o600)
        assert s.st_size<=1<<20
        if name.startswith(".tmp-"):
            assert re.fullmatch(r"\.tmp-[0-9a-f]{32}",name)
            temporary[name]=file_stamp(p)
        else:
            assert name in (ACTIVE,JOURNAL,EVENTS,LOCK,*NAMES.values())
    assert (root/LOCK).read_bytes()==b""
    for name in NAMES.values():
        if name in names:
            role_of(name,(root/name).read_bytes())
    snapshots=sum(n in names for n in NAMES.values())
    assert snapshots!=1 or NAMES["S.P"] in names
    live=role_of(ACTIVE,(root/ACTIVE).read_bytes())[2:]
    phase,owner,backend="none",None,None
    if JOURNAL in names:
        raw=(root/JOURNAL).read_bytes()
        role_of(JOURNAL,raw)
        j=json.loads(raw)
        phase,owner,backend=j["phase"],j["transaction_id"],j["last_recovery_backend"]
        assert re.fullmatch("[0-9a-f]{32}",owner) and snapshots==2
        assert (backend is None)==(phase!="rolled_back")
    events=[]
    if EVENTS in names:
        raw=(root/EVENTS).read_bytes()
        role_of(EVENTS,raw)
        for line in raw.splitlines():
            row=json.loads(line)
            assert row["transaction_id"]==owner
            op=row["event"]
            if op=="prepared":
                assert row["parent"]==identity(P) and row["candidate"]==identity(C)
            elif op=="published":
                assert row["active"]==identity(C)
            else:
                assert op=="parent_restored" and row["active"]==identity(P)
                assert row["complete_parent_bytes_equal"] and row["status"]=="rolled_back"
                op+="."+row["backend"]
            events.append(op)
    return (phase,live,snapshots),owner,backend,events,temporary


def schedule(actions):
    return [(action,step) for action in actions
            for step in (SNAPSHOT_STEPS if action.startswith("S.") else ATOMIC_STEPS)]


class Watch:
    """Transparent proxy for this module's os name only. Every operation is real."""
    def __init__(self,actions,stop=None):
        self.expected=schedule(actions)
        self.index=0
        self.stop=stop
        self.file=None
        self.pending=None
        self.retry=None
        self.buf=bytearray()

    def __getattr__(self,k):
        return getattr(os,k)

    def advance(self,step,label=None):
        action,expected=self.expected[self.index]
        assert step==expected and (label is None or label==action),(action,expected,step,label)
        self.index+=1
        if self.index==self.stop:
            os._exit(EXIT)  # only the newly forked, isolated child can take this path

    def open(self,path,flags,*a,**kw):
        fd=os.open(path,flags,*a,**kw)
        if flags & os.O_EXCL:
            assert self.file is self.pending is self.retry is None
            assert flags&os.O_CREAT and flags&os.O_WRONLY and flags&os.O_NOFOLLOW
            self.file=fd
            self.filename=path
            self.mode=None
            self.buf.clear()
            if path.startswith(".tmp-"):
                assert re.fullmatch(r"\.tmp-[0-9a-f]{32}",path)
                self.advance("temp_open")
            else:
                assert path in NAMES.values()
        elif self.retry:
            expected,which=self.retry
            assert path==expected and not flags&os.O_WRONLY
            self.retry=None
            self.readfd=fd
            self.after=which
            self.received=bytearray()
        return fd

    def write(self,fd,data):
        assert fd==self.file and data
        n=os.write(fd,data)
        self.buf.extend(data[:n])
        return n

    def fchmod(self,fd,mode):
        assert self.file==fd
        self.mode=mode
        return os.fchmod(fd,mode)

    def fsync(self,fd):
        os.fsync(fd)
        if fd==self.file:
            mode=0o400 if self.filename in NAMES.values() else 0o600
            assert self.mode==mode and stat.S_IMODE(os.fstat(fd).st_mode)==mode
            self.advance("file_sync",role_of(self.filename,bytes(self.buf)))
            self.pending=(self.filename,"stage")
        else:
            assert stat.S_ISDIR(os.fstat(fd).st_mode) and self.file is None
            name,which=self.pending
            self.pending=None
            self.retry=(name,which)
            self.advance(which+"_directory_sync")

    def read(self,fd,n):
        data=os.read(fd,n)
        if fd==getattr(self,"readfd",None):
            self.received.extend(data)
        return data

    def close(self,fd):
        os.close(fd)
        if fd==self.file:
            assert self.pending is not None
            self.file=None
        if fd==getattr(self,"readfd",None):
            assert self.received==self.buf
            self.readfd=None
            self.advance(self.after+"_readback")

    def replace(self,src,dst,**options):
        assert src==self.filename and src.startswith(".tmp-") and dst in (ACTIVE,JOURNAL,EVENTS)
        assert options["src_dir_fd"]==options["dst_dir_fd"]
        label=role_of(dst,bytes(self.buf))
        os.replace(src,dst,**options)
        self.pending=(dst,"commit")
        self.advance("replace",label)

    def finish(self):
        assert self.stop is None and self.index==len(self.expected)
        assert self.pending is self.file is self.retry is getattr(self,"readfd",None) is None
