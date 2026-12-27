"""Run only the pinned host logic and synthetic fixtures, under a private work tree."""
from collections import Counter
from dataclasses import asdict,replace
import argparse
import json
import os
from pathlib import Path
import resource
import sys
from tempfile import TemporaryDirectory
import traceback

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from owner_store import Claim,Issued,NotOwned,implementation,digest,stage_name

RECOVERY="cfffd27f3d3de555b96bd3b45f37b8f795d8c1deafef9a102596a7003901f09d"
FIXTURE="41e17a179545d48f5787e2614bd627b39032fdde663042320862a6ee19b3f738"
OWNER1,OWNER2="1"*32,"2"*32
STEPS=("anonymous_synced","receipt_synced","grant_synced","stage_synced","replaced","readback")
TRIAL=["anonymous_synced","first_committed",*STEPS*8]


def save(folder,name,record):
    data=json.dumps(asdict(record),sort_keys=True).encode()
    path=folder/name
    with path.open("xb") as f:
        f.write(data)
        f.flush()
        os.fchmod(f.fileno(),0o400)
        os.fsync(f.fileno())
    fd=os.open(folder,os.O_RDONLY|os.O_DIRECTORY)
    try:
        os.fsync(fd)
        assert path.read_bytes()==data
    finally:
        os.close(fd)


class Ledger:
    """Separate, trusted test host. The store never treats directory names as grants."""
    def __init__(self,folder):
        self.folder=folder
        folder.mkdir(mode=0o700,exist_ok=True)

    def new(self,claim):
        save(self.folder,"owner",claim)

    def claim(self):
        return Claim(**json.loads((self.folder/"owner").read_bytes()))

    def issue(self,grant):
        assert grant.claim==self.claim()
        save(self.folder,"slot-"+str(grant.slot),grant)

    def grants(self):
        rows=[]
        for file in sorted(self.folder.glob("slot-*")):
            row=json.loads(file.read_bytes())
            claim=Claim(**row.pop("claim"))
            assert claim==self.claim()
            rows.append(Issued(claim=claim,**row))
        return tuple(sorted(rows,key=lambda g:g.slot))


def stamp(path):
    st=path.stat()
    return (st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns,st.st_mode,path.read_bytes())


def image(folder):
    return {p.name:stamp(p) for p in folder.iterdir()}


def reject(f,error=NotOwned):
    try:
        f()
    except error:
        return
    raise AssertionError("unexpected authorization")


def isolated(base,m,P):
    root=Path(base)/"store"
    root.mkdir(mode=0o700)
    ledger=Ledger(Path(base)/"first")
    with m.RecoveryStore(root) as s:
        s.initialize(P)
    for name,data in [(".tmp-"+"8"*32,P),("unrelated.bin",b"retain"),
                      (stage_name("9"*32,0,"e"*32),P),(".wsp-v2-unregistered.part",b"")]:
        (root/name).write_bytes(data)
    return root,ledger,{p.name:stamp(p) for p in root.iterdir() if p.name not in ("WRITER.lock","ACTIVE.safetensors")}


def assert_kept(root,preexisting):
    assert all(stamp(root/name)==v for name,v in preexisting.items())


def owned_parts(root,ledger):
    claim=ledger.claim()
    issued={}
    for grant in ledger.grants():
        body=(root/f".wsp-v2-{claim.transaction}-{grant.slot:03d}.receipt").read_bytes()
        assert digest(body)==grant.receipt_sha256
        t=json.loads(body)
        slot=stage_name(claim.transaction,grant.slot,t["nonce"])
        if (root/slot).exists():
            st=(root/slot).stat()
            assert [st.st_dev,st.st_ino]==t["node"] and digest((root/slot).read_bytes())==t["sha256"]
            issued[slot]=stamp(root/slot)
    return issued


def stop_at(Store,root,owner,ledger,f,steps,stop):
    pid=os.fork()
    if pid==0:
        class Stop(Store):
            pos=0
            def _checkpoint(self,point):
                assert steps[self.pos]==point,(self.pos,point)
                self.pos+=1
                if self.pos==stop:
                    os._exit(73)
        try:
            with Stop(root,owner,ledger.issue) as s:
                f(s)
        except BaseException:
            traceback.print_exc()
        os._exit(74)
    child,result=os.waitpid(pid,0)
    assert child==pid and os.waitstatus_to_exitcode(result)==73,(stop,result)


def trial(s,ledger,src,dst):
    with s.owned_trial(src,dst,ledger.new):
        assert s.active()==dst and s.journal()["phase"]=="published"


def check_cleanup(s,claim,ledger,count,P):
    assert s.active()==P and s.journal()["phase"]=="rolled_back"
    before=image(s.root)
    allowed=owned_parts(s.root,ledger)
    assert len(allowed)==count
    assert s.cleanup(claim,())==0 and image(s.root)==before
    grants=ledger.grants()
    assert grants
    wrong=replace(grants[0],receipt_sha256="0"*64)
    reject(lambda:s.cleanup(claim,(wrong,)))
    assert image(s.root)==before
    assert s.cleanup(claim,grants)==count
    assert image(s.root)=={n:stamp for n,stamp in before.items() if n not in allowed}
    assert s.cleanup(claim,grants)==0
    return count


def sweep(base,m,Store,P,C):
    rows=[]
    for i,point in enumerate(TRIAL,1):
        with TemporaryDirectory(dir=base) as case:
            root,ledger,keep=isolated(case,m,P)
            stop_at(Store,root,OWNER1,ledger,lambda s:trial(s,ledger,P,C),TRIAL,i)
            claim=ledger.claim()
            # Even the new syntax with this transaction ID grants no authority.
            other=stage_name(claim.transaction,250,"7"*32)
            (root/other).write_bytes(P)
            keep[other]=stamp(root/other)
            pending=int(point=="stage_synced")
            assert len(owned_parts(root,ledger))==pending
            with Store(root,OWNER1,ledger.issue) as s:
                j=s.journal()
                if j is None:
                    assert i==1 and s.active()==P
                    reject(lambda:s.resume(claim))
                    rows.append([i,point,"none","P",0])
                else:
                    phase=j["phase"]
                    active={P:"P",C:"C"}[s.active()]
                    s.resume(claim)
                    reject(lambda:s.cleanup(claim,ledger.grants()))
                    r=s.recover()
                    assert r["active"]==m.identity(P)
                    n=check_cleanup(s,claim,ledger,pending,P)
                    rows.append([i,point,phase,active,n])
            assert_kept(root,keep)
    return rows


def repeated(base,m,Store,P,C):
    root,ledger,keep=isolated(base,m,P)
    forward=lambda s:trial(s,ledger,P,C)
    stop_at(Store,root,OWNER1,ledger,forward,TRIAL,18)
    claim=ledger.claim()
    assert len(owned_parts(root,ledger))==1
    # Stop three more times in the recovery path with distinct registered stages.
    def retry(s):
        s.resume(claim)
        s.recover()
    for i in range(3):
        stop_at(Store,root,OWNER1,ledger,retry,STEPS,4)
        assert len(owned_parts(root,ledger))==i+2
    # An unmodified reader still uses the original journal and snapshots.
    original=owned_parts(root,ledger)
    with m.RecoveryStore(root) as legacy:
        assert legacy.journal()["phase"]=="prepared" and legacy.active()==C
        assert legacy.recover()["backend"]=="host_snapshot" and legacy.active()==P
    assert original==owned_parts(root,ledger)
    with Store(root,OWNER2,ledger.issue) as s:
        reject(lambda:s.resume(claim))
        reject(lambda:s.cleanup(claim,ledger.grants()))
    with Store(root,OWNER1,ledger.issue) as s:
        reject(lambda:s.resume(replace(claim,record_sha256="f"*64)))
        s.resume(claim)
        reject(lambda:s.cleanup(claim,ledger.grants()))
        def contend():
            with Store(root,OWNER2,ledger.issue):
                raise AssertionError("second writer unexpectedly acquired lock")
        reject(contend,m.LockBusy)
    assert original==owned_parts(root,ledger)
    def clean(s):
        retry(s)
        s.cleanup(claim,ledger.grants())
    # Each retry first re-establishes an exact rolled-back status, which writes
    # two metadata files, then stops at one later unlink checkpoint.
    counts=[4]
    for n in (13,14):
        stop_at(Store,root,OWNER1,ledger,clean,[*STEPS,*STEPS,"unlinked","unlink_synced"],n)
        counts.append(len(owned_parts(root,ledger)))
    with Store(root,OWNER1,ledger.issue) as s:
        retry(s)
        assert check_cleanup(s,claim,ledger,2,P)==2
        counts.append(len(owned_parts(root,ledger)))
        assert s.recover()["backend"]=="already_parent"
        assert s.cleanup(claim,ledger.grants())==0
    reject(lambda:s.cleanup(claim,ledger.grants()))
    assert_kept(root,keep)
    assert counts==[4,3,2,0]
    return counts


def turnover(base,m,Store,P,C):
    root,ledger,keep=isolated(base,m,P)
    other=Ledger(Path(base)/"second")
    stop_at(Store,root,OWNER1,ledger,lambda s:trial(s,ledger,P,C),TRIAL,18)
    first=ledger.claim()
    with Store(root,OWNER1,ledger.issue) as s:
        s.resume(first)
        assert s.recover()["backend"]=="host_snapshot"
        assert s.cleanup(first,())==0
    prior=owned_parts(root,ledger)
    assert len(prior)==1
    with Store(root,OWNER2,other.issue) as s:
        trial(s,other,P,C)
        second=other.claim()
        assert first.transaction!=second.transaction
        reject(lambda:s.cleanup(first,ledger.grants()))
        reject(lambda:s.cleanup(second,ledger.grants()))
        assert s.cleanup(second,other.grants())==0
    # Current journal has moved on. Even the old owner can no longer delete.
    with Store(root,OWNER1,ledger.issue) as s:
        reject(lambda:s.resume(first))
        reject(lambda:s.cleanup(first,ledger.grants()))
    assert prior==owned_parts(root,ledger)
    assert_kept(root,keep)
    return len(prior)


def main(args):
    os.umask(0o077)
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    assert digest((args.recovery/"evidence.json").read_bytes())==RECOVERY
    assert digest((args.recovery/"fixtures.py").read_bytes())==FIXTURE
    sys.path.insert(0,str(args.recovery))
    from fixtures import P,C,pin_public,transition
    m,src=pin_public(args.runtime,args.proof)
    assert transition(P,C)==C and transition(C,P)==P
    Store=implementation(m)
    with TemporaryDirectory(dir=HERE) as base:
        rows=sweep(base,m,Store,P,C)
        with TemporaryDirectory(dir=base) as group:
            remaining=repeated(group,m,Store,P,C)
        with TemporaryDirectory(dir=base) as group:
            stale=turnover(group,m,Store,P,C)
    assert len(rows)==50 and sum(r[-1] for r in rows)==8
    return dict(schema="hia.wsp.owned-staging.prototype.v2",original_sha256=src["module_sha256"],
                recovery_receipt=RECOVERY,scripts={k:digest((HERE/k).read_bytes()) for k in
                                                ("replay.py","owner_store.py")},
                fields=["ordinal","after","journal","active","authorized_unlinks"],interruptions=rows,
                stages_checked=Counter(r[1] for r in rows),stages_removed=8,owner_turnover_preserved=stale,
                consecutive_orphans=remaining,
                controls=dict(no_grant_kept=True,wrong_receipt_refused=True,competing_owner_busy=True,
                              different_owner_refused=True,recovery_required_in_session=True,
                              old_store_recovered_new_journal=True,stale_owner_refused=True,
                              legacy_and_unregistered_files_kept=True,cleanup_idempotent=True),
                assumptions=dict(host_ledger_trusted=True,cooperating_writers=True,local_linux=True,
                                 native_execution=False,power_loss_verified=False,production_change=False))


if __name__=="__main__":
    if not (__debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode):
        raise SystemExit("use python3 -I -S -B")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--runtime",type=Path,required=True)
    p.add_argument("--proof",type=Path,default=HERE.parent/"wsp147-proof")
    p.add_argument("--recovery",type=Path,default=HERE.parent/"wsp147-recovery")
    print(json.dumps(main(p.parse_args()),sort_keys=True,indent=2))
